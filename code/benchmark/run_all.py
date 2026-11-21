"""So sanh BM25, BGE-M3 va TimelyRAG tren bo cau hoi UR5e (kieu 1 va kieu 2).

Phuong phap:
- bm25_all / bm25_latest / bm25_filter : BM25 voi 3 cach chon tai lieu
- bge_all / bge_latest / bge_filter    : BGE-M3 dense voi 3 cach chon tai lieu (can --dense)
- timely_bm25 / timely_bge             : TimelyRAG auto-alpha rerank tren tat ca tai lieu,
                                         thoi diem cau hoi lay tu ngay ghi trong cau hoi (can --timely)
- timelyv_bm25 / timelyv_bge           : nhu tren, them: cau hoi nhac phien ban phan mem thi
                                         lay ngay phat hanh manual cua phien ban do lam thoi diem

Cach chon tai lieu:
- all    : tat ca trang cua 6 ban manual va cac ECN
- latest : trang cua ban 5.24 va cac ECN
- filter : cau hoi nhac phien ban nao thi chi lay trang cua ban do, neu khong thi nhu latest

Cach chay:
    python run_all.py --corpus corpus.jsonl --ecn ecn_synthetic.jsonl --questions questions_ur5e.jsonl
                      --manuals manuals.json --out ket_qua.json [--dense] [--timely <thu_muc_TimelyRAG>]
"""
import argparse
import json
import re
import sys
from datetime import datetime

import numpy as np
from rank_bm25 import BM25Okapi

LATEST = "5.24"
QUERY_TIME = datetime(2026, 11, 21)
K = 10
TOKEN = re.compile(r"[a-z0-9]+(?:\.[0-9]+)?")


def tokenize(text):
    return TOKEN.findall(text.lower())


def load_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def to_date(s):
    return datetime.strptime(s, "%Y-%m-%d") if s else None


def load_docs(corpus_path, ecn_path, manuals):
    docs = load_jsonl(corpus_path)
    for d in docs:
        d["dit"] = d["det"] = to_date(manuals[d["version"]]["date"])
    for e in load_jsonl(ecn_path):
        docs.append({"doc_id": e["doc_id"], "version": "ECN", "text": e["text"],
                     "dit": to_date(e["issue_date"]), "det": to_date(e["effective_date"])})
    return docs


def scope_mask(docs, scope, q):
    if scope == "all":
        return np.ones(len(docs), dtype=bool)
    if scope == "filter" and q.get("filter_version"):
        return np.array([d["version"] == q["filter_version"] for d in docs])
    return np.array([d["version"] in (LATEST, "ECN") for d in docs])


class Bm25Scorer:
    """BM25 rieng cho tung tap tai lieu, de IDF chi tinh tren tap duoc chon."""

    def __init__(self, docs):
        self.tokens = [tokenize(d["text"]) for d in docs]
        self.cache = {}

    def scores(self, query, mask):
        key = mask.tobytes()
        if key not in self.cache:
            idx = np.flatnonzero(mask)
            self.cache[key] = (idx, BM25Okapi([self.tokens[i] for i in idx]))
        idx, bm25 = self.cache[key]
        out = np.full(len(mask), -np.inf)
        out[idx] = bm25.get_scores(tokenize(query))
        return out


class DenseScorer:
    def __init__(self, docs):
        import torch
        from FlagEmbedding import BGEM3FlagModel
        gpu = torch.cuda.is_available()
        self.model = BGEM3FlagModel("BAAI/bge-m3", use_fp16=gpu, devices="cuda:0" if gpu else "cpu")
        vecs = self.model.encode([d["text"] for d in docs], batch_size=16, max_length=1024)["dense_vecs"]
        self.doc_vecs = vecs / np.linalg.norm(vecs, axis=1, keepdims=True)

    def scores(self, query, mask):
        q = self.model.encode([query], max_length=256)["dense_vecs"][0]
        out = self.doc_vecs @ (q / np.linalg.norm(q))
        return np.where(mask, out, -np.inf)


class TimelyReranker:
    """Lap lai dung nhanh auto-alpha trong retrieval.evaluate_2stage cua TimelyRAG (commit 5213a0c)."""

    def __init__(self, repo_dir, docs):
        sys.path.insert(0, repo_dir)
        import alpha
        import config
        import time_scores
        import time_utils
        self.a, self.c, self.ts, self.tu = alpha, config, time_scores, time_utils
        self.dit = np.array([d["dit"] for d in docs], dtype=object)
        self.det = np.array([d["det"] for d in docs], dtype=object)

    def _valid_ratios(self, qit, qet, cand_idx):
        n = max(1, len(cand_idx))
        main = qit_dit = qit_det = qet_dit = 0
        for di in cand_idx:
            dit, det = self.dit[di], self.det[di]
            det_star = det if det is not None else dit
            qet_star = qet if qet is not None else qit
            main += (qet_star is not None) and (det_star is not None)
            qit_dit += (qit is not None) and (dit is not None)
            qit_det += (qit is not None) and (det is not None)
            qet_dit += (qet is not None) and (dit is not None)
        return {"QET_DET": main / n, "QIT_DIT": qit_dit / n, "QIT_DET": qit_det / n, "QET_DIT": qet_dit / n}

    def rerank(self, base_scores, q_text, qit, qet):
        tu, ts, a = self.tu, self.ts, self.a
        finite = np.isfinite(base_scores)
        order = np.argsort(np.where(finite, base_scores, -1e18))[::-1]
        cand_idx = order[:min(self.c.STAGE1_TOPN, int(finite.sum()))]
        qg = tu.infer_gran_from_query_text(q_text)
        dg = tu.infer_gran_from_docs(self.dit, self.det, cand_idx, threshold=0.7)
        gran = tu.stabilize_gran(tu.combine_granularity(qg, dg), qg, dg)
        delta = ts.compute_single_delta(qit, qet, self.dit, self.det, cand_idx, gran)
        delta_norm = ts.minmax_normalize(delta)
        time_aff = ts.time_affinity_from_delta(delta_norm, gamma=2.0)
        delta_pen = ts.build_delta_penalty(delta_norm, cand_idx)
        gap_avg = tu.compute_gap_avg(cand_idx, self.det, self.dit, gran)
        b = base_scores[cand_idx].astype(float)
        b = (b - np.min(b)) / (np.ptp(b) + 1e-9)
        ratios = self._valid_ratios(qit, qet, cand_idx)
        signals = {"qet_exists": float(qet is not None),
                   "gran_id": float({"year": 0, "month": 1, "day": 2, "hour": 3}.get(gran, 1)),
                   "gap_avg": float(gap_avg)}
        gate = a.compute_time_gate(signals, ratios, delta_pen)
        w_margin = ts.per_candidate_margin_weights(b, power=1.0)
        valid_aff = np.isfinite(time_aff) & (time_aff > 0.0)
        alpha_auto, _ = a.choose_alpha_from_signals(
            qet_exists=signals["qet_exists"], gran_id=signals["gran_id"], gap_avg=signals["gap_avg"],
            valid_ratio_terms=ratios, base_scores_norm=b, delta_pen=delta_pen,
            mix_finite_ratio=float(np.mean(np.isfinite(delta_norm))))
        w = np.where(valid_aff, (1.0 - alpha_auto) * gate * w_margin, 0.0)
        final = (1.0 - w) * b + w * time_aff
        ranked = cand_idx[np.argsort(final)[::-1]]
        return ranked, {"alpha": alpha_auto, "gate": gate, "gran": gran}


def query_times(q, manuals, use_version, extract_qet):
    qet = to_date(q.get("qet"))
    if qet is None and use_version and q.get("filter_version"):
        qet = to_date(manuals[q["filter_version"]]["date"])
    if qet is None and extract_qet is not None:
        qet, _ = extract_qet(q["query"], qit_hint=QUERY_TIME)
    return QUERY_TIME, qet


def score(q, ranked_ids):
    if q["qtype"] == "Q5":
        top10 = set(ranked_ids[:K])
        found = [v for v, pages in q["needed"].items() if top10 & set(pages)]
        return {"coverage": len(found) / len(q["needed"])}
    correct, wrong = set(q["correct"]), set(q["wrong"])
    first = next((d for d in ranked_ids[:5] if d in correct or d in wrong), None)
    verdict = "dung" if first in correct else "sai" if first in wrong else "khac"
    return {"top1": verdict, "first": first}


def time_agrees(q, ecn_dates):
    """Ngay giao robot co 'noi cung chieu' voi pham vi khong.

    Khop: robot trong pham vi va giao sau ngay ECN co hieu luc, hoac ngoai pham vi va giao truoc.
    Lech: nguoc lai, khi chi nhin ngay se chon sai tai lieu.
    """
    ecn = next(d for d in q["correct"] + q["wrong"] if d.startswith("ECN-"))
    after = to_date(q["qet"]) >= ecn_dates[ecn]
    return after == q["in_scope"]


def group_of(q, ecn_dates):
    if q["qtype"] == "Q5":
        return "Q5 thay doi"
    if q["change_type"] == "scoped":
        return "K2 ngay khop" if time_agrees(q, ecn_dates) else "K2 ngay lech"
    if q["qtype"] == "Q3":
        return "K1 dinh chinh (Q3)"
    if q["qtype"] in ("Q2", "Q7"):
        return "Theo ban (Q2/Q7)"
    return "Hien hanh (Q1)"


GROUPS = ["Hien hanh (Q1)", "Theo ban (Q2/Q7)", "K1 dinh chinh (Q3)",
          "K2 ngay khop", "K2 ngay lech", "Q5 thay doi"]


def summarize(rows, questions, ecn_dates):
    methods = list(dict.fromkeys(r["method"] for r in rows))
    by = {(r["method"], r["qid"]): r for r in rows}
    print(f"{'phuong phap':14}" + "".join(f"| {g:19}" for g in GROUPS))
    for m in methods:
        cells = []
        for g in GROUPS:
            qs = [q for q in questions if group_of(q, ecn_dates) == g]
            rs = [by[(m, q["qid"])] for q in qs]
            if g == "Q5 thay doi":
                cells.append(f"phu {np.mean([r['coverage'] for r in rs]):.2f}")
            else:
                ok = sum(r["top1"] == "dung" for r in rs)
                bad = sum(r["top1"] == "sai" for r in rs)
                cells.append(f"{ok}/{len(rs)} dung, {bad} sai")
        print(f"{m:14}" + "".join(f"| {c:19}" for c in cells))


def main():
    ap = argparse.ArgumentParser()
    for name in ("corpus", "ecn", "questions", "manuals", "out"):
        ap.add_argument(f"--{name}", required=True)
    ap.add_argument("--dense", action="store_true")
    ap.add_argument("--timely", default=None)
    args = ap.parse_args()

    with open(args.manuals, encoding="utf-8") as f:
        manuals = json.load(f)
    docs = load_docs(args.corpus, args.ecn, manuals)
    ids = [d["doc_id"] for d in docs]
    questions = sorted(load_jsonl(args.questions), key=lambda q: q["qid"])
    print(f"{len(docs)} tai lieu, {len(questions)} cau hoi")

    scorers = {"bm25": Bm25Scorer(docs)}
    if args.dense:
        scorers["bge"] = DenseScorer(docs)
    timely = TimelyReranker(args.timely, docs) if args.timely else None

    rows = []
    for q in questions:
        for name, scorer in scorers.items():
            for scope in ("all", "latest", "filter"):
                s = scorer.scores(q["query"], scope_mask(docs, scope, q))
                ranked = [ids[i] for i in np.argsort(-s)[:K]]
                rows.append({"method": f"{name}_{scope}", "qid": q["qid"], "ranked": ranked, **score(q, ranked)})
            if timely is None:
                continue
            base = scorer.scores(q["query"], scope_mask(docs, "all", q))
            for tag, use_version in (("timely", False), ("timelyv", True)):
                qit, qet = query_times(q, manuals, use_version, timely.tu.extract_qet_from_query)
                ranked_idx, dbg = timely.rerank(base, q["query"], qit, qet)
                ranked = [ids[i] for i in ranked_idx[:K]]
                rows.append({"method": f"{tag}_{name}", "qid": q["qid"], "ranked": ranked,
                             "qet": qet.strftime("%Y-%m-%d") if qet else None, **dbg, **score(q, ranked)})

    ecn_dates = {d["doc_id"]: d["det"] for d in docs if d["version"] == "ECN"}
    for q in questions:
        q["group"] = group_of(q, ecn_dates)
    for r in rows:
        r["group"] = next(q["group"] for q in questions if q["qid"] == r["qid"])
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1, default=str)
    summarize(rows, questions, ecn_dates)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
