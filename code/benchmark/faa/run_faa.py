"""Chay BM25, BGE-M3 va TimelyRAG tren cau hoi FAA AD (kieu 2, pham vi theo serial).

Phuong phap:
- bm25_all / bge_all       : tim tren tat ca AD
- bm25_active / bge_active : bo cac AD da bi AD khac trong tap thay the
- timely_bm25 / timely_bge : TimelyRAG auto-alpha rerank tren tat ca AD. Cau hoi khong ghi ngay,
                             thoi diem hoi la 21/11/2026

Nhom cau hoi:
- "AD dung moi hon": AD ap dung cho serial ban hanh sau AD bay -> uu tien ban moi se dung
- "AD dung cu hon" : nguoc lai -> uu tien ban moi se sai

Cach chay:
    python run_faa.py --corpus faa_corpus.jsonl --questions faa_questions.jsonl --out ket_qua.json
                      [--dense] [--timely <thu_muc_TimelyRAG>]
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from run_all import K, QUERY_TIME, Bm25Scorer, DenseScorer, TimelyReranker, load_jsonl, score  # noqa: E402

GROUPS = ["AD dung moi hon", "AD dung cu hon"]


def load_docs(path):
    docs = load_jsonl(path)
    for d in docs:
        d["dit"] = datetime.strptime(d["publication_date"], "%Y-%m-%d")
        d["det"] = datetime.strptime(d["effective_date"], "%Y-%m-%d")
    return docs


def summarize(rows, questions):
    by = {(r["method"], r["qid"]): r for r in rows}
    methods = list(dict.fromkeys(r["method"] for r in rows))
    groups = {g: [q for q in questions if (q["correct_is_newer"] == (g == GROUPS[0]))] for g in GROUPS}
    head = "".join(f"| {g} ({len(groups[g])} cau)".ljust(28) for g in GROUPS)
    print(f"{'phuong phap':14}{head}| tong")
    for m in methods:
        cells, tot_ok, tot_bad = [], 0, 0
        for g in GROUPS:
            rs = [by[(m, q["qid"])] for q in groups[g]]
            ok = sum(r["top1"] == "dung" for r in rs)
            bad = sum(r["top1"] == "sai" for r in rs)
            tot_ok, tot_bad = tot_ok + ok, tot_bad + bad
            cells.append(f"| {ok} dung, {bad} sai".ljust(28))
        print(f"{m:14}{''.join(cells)}| {tot_ok} dung, {tot_bad} sai / {len(questions)}")


def main():
    ap = argparse.ArgumentParser()
    for name in ("corpus", "questions", "out"):
        ap.add_argument(f"--{name}", required=True)
    ap.add_argument("--dense", action="store_true")
    ap.add_argument("--timely", default=None)
    args = ap.parse_args()

    docs = load_docs(args.corpus)
    ids = [d["doc_id"] for d in docs]
    questions = load_jsonl(args.questions)
    print(f"{len(docs)} AD, {len(questions)} cau hoi")
    masks = {"all": np.ones(len(docs), dtype=bool),
             "active": np.array([not d["superseded"] for d in docs])}

    scorers = {"bm25": Bm25Scorer(docs)}
    if args.dense:
        scorers["bge"] = DenseScorer(docs)
    timely = TimelyReranker(args.timely, docs) if args.timely else None

    rows = []
    for q in questions:
        for name, scorer in scorers.items():
            for scope, mask in masks.items():
                s = scorer.scores(q["query"], mask)
                ranked = [ids[i] for i in np.argsort(-s)[:K]]
                rows.append({"method": f"{name}_{scope}", "qid": q["qid"], "ranked": ranked, **score(q, ranked)})
            if timely is not None:
                base = scorer.scores(q["query"], masks["all"])
                ranked_idx, dbg = timely.rerank(base, q["query"], QUERY_TIME, None)
                ranked = [ids[i] for i in ranked_idx[:K]]
                rows.append({"method": f"timely_{name}", "qid": q["qid"], "ranked": ranked, **dbg,
                             **score(q, ranked)})

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1, default=str)
    summarize(rows, questions)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
