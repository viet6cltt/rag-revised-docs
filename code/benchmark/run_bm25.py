"""Chay thu BM25 tren cau hoi UR5e voi 3 cach chon tai lieu.

- all:    tim tren trang cua ca 6 ban manual
- latest: chi tim tren ban moi nhat (5.24)
- filter: neu cau hoi nhac den phien ban thi chi tim tren ban do, neu khong thi dung ban moi nhat

Cham diem moi cau (tru cau Q5):
- top1 = xet trang co chua gia tri (dung hoac sai) xuat hien dau tien trong 5 trang dau.
  "dung" neu trang do cho gia tri dung, "sai" neu cho gia tri sai, "khac" neu 5 trang dau
  khong co trang nao chua gia tri
- hit5 = co trang dung trong 5 trang dau hay khong
Cau Q5 (hoi su thay doi qua cac ban): ty le so ban can co ma xuat hien trong 10 trang dau.

Cach chay:
    python -I run_bm25.py <corpus.jsonl> <questions.jsonl> <ket_qua.json>
"""
import json
import re
import sys

from rank_bm25 import BM25Okapi

LATEST = "5.24"
TOKEN = re.compile(r"[a-z0-9]+(?:\.[0-9]+)?")


def tokenize(text):
    return TOKEN.findall(text.lower())


def load_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


class Index:
    def __init__(self, docs):
        self.ids = [d["doc_id"] for d in docs]
        self.bm25 = BM25Okapi([tokenize(d["text"]) for d in docs])

    def search(self, query, k):
        scores = self.bm25.get_scores(tokenize(query))
        order = sorted(range(len(scores)), key=lambda i: -scores[i])[:k]
        return [self.ids[i] for i in order]


def score_point(q, ranked):
    correct, wrong = set(q["correct"]), set(q["wrong"])
    first = next((d for d in ranked[:5] if d in correct or d in wrong), None)
    top1 = "dung" if first in correct else "sai" if first in wrong else "khac"
    return {"top1": top1, "first": first, "hit5": any(d in correct for d in ranked[:5]),
            "ranked": ranked[:10]}


def score_change(q, ranked):
    top10 = set(ranked[:10])
    found = [v for v, pages in q["needed"].items() if top10 & set(pages)]
    return {"coverage": len(found) / len(q["needed"]), "found": found, "ranked": ranked[:10]}


def main(corpus_path, questions_path, out_path):
    docs = load_jsonl(corpus_path)
    questions = load_jsonl(questions_path)
    versions = sorted({d["version"] for d in docs})
    idx_all = Index(docs)
    idx_ver = {v: Index([d for d in docs if d["version"] == v]) for v in versions}

    def pick(method, q):
        if method == "all":
            return idx_all
        if method == "filter" and q.get("filter_version"):
            return idx_ver[q["filter_version"]]
        return idx_ver[LATEST]

    results = []
    for method in ("all", "latest", "filter"):
        for q in questions:
            ranked = pick(method, q).search(q["query"], 10)
            res = score_change(q, ranked) if q["qtype"] == "Q5" else score_point(q, ranked)
            results.append({"method": method, "qid": q["qid"], "qtype": q["qtype"],
                            "change_type": q["change_type"], **res})
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)
    print_summary(results, questions)


def print_summary(results, questions):
    qids = [q["qid"] for q in questions]
    by = {(r["method"], r["qid"]): r for r in results}
    print("cau  loai kieu        | all            | latest         | filter")
    for q in questions:
        cells = []
        for m in ("all", "latest", "filter"):
            r = by[(m, q["qid"])]
            if q["qtype"] == "Q5":
                cells.append(f"phu {r['coverage']:.2f}".ljust(14))
            else:
                cells.append(f"{r['top1']:4} {r['first'] or '-':>9}".ljust(14))
        print(f"{q['qid']:>3}  {q['qtype']}   {q['change_type']:11} | " + " | ".join(cells))
    print()
    for m in ("all", "latest", "filter"):
        pts = [by[(m, i)] for i in qids if "top1" in by[(m, i)]]
        chg = [by[(m, i)] for i in qids if "coverage" in by[(m, i)]]
        n_ok = sum(r["top1"] == "dung" for r in pts)
        n_bad = sum(r["top1"] == "sai" for r in pts)
        cov = sum(r["coverage"] for r in chg) / len(chg)
        print(f"{m:7} top1 dung {n_ok}/{len(pts)}, top1 sai {n_bad}/{len(pts)}, "
              f"hit5 {sum(r['hit5'] for r in pts)}/{len(pts)}, do phu cau Q5 {cov:.2f}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv[1], sys.argv[2], sys.argv[3])
