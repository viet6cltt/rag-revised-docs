"""Chay buoc truy xuat tren bo cau hoi FAA ban 2 (build_faa_v2.py).

- Cau applies: do co tim duoc AD dang hoi trong top 1 / top 5 khong. Buoc truy xuat CHUA cho biet tra loi
  dung hay sai, vi AD can tim giong nhau cho ca serial trong dai va ngoai dai. Can LLM doc roi tra loi yes/no.
- Cau which  : AD co nhan dau tien trong top 5 la dung hay sai.
- Moi cap serial trong/ngoai dai: top 5 co giong het nhau khong.

Cach chay:
    python run_faa_v2.py --corpus faa_corpus_v2.jsonl --questions faa_questions_v2.jsonl --out ket_qua.json
                         [--dense] [--timely <thu_muc_TimelyRAG>]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from run_all import K, QUERY_TIME, Bm25Scorer, DenseScorer, TimelyReranker, load_jsonl, score  # noqa: E402
from run_faa import load_docs  # noqa: E402


def summarize(rows, questions):
    by = {(r["method"], r["qid"]): r for r in rows}
    ap = [q for q in questions if q["qtype"] == "applies"]
    wh = [q for q in questions if q["qtype"] == "which"]
    pairs = {}
    for q in ap:
        pairs.setdefault(q["source_ad"], []).append(q["qid"])
    print(f"{len(ap)} cau applies ({len(pairs)} cap), {len(wh)} cau which")
    for m in dict.fromkeys(r["method"] for r in rows):
        get = {q["qid"]: by[(m, q["qid"])]["ranked"] for q in questions}
        top1 = sum(get[q["qid"]][0] == q["source_ad"] for q in ap)
        top5 = sum(q["source_ad"] in get[q["qid"]][:5] for q in ap)
        same = sum(get[a][:5] == get[b][:5] for a, b in pairs.values())
        same1 = sum(get[a][0] == get[b][0] for a, b in pairs.values())
        res = [by[(m, q["qid"])]["top1"] for q in wh]
        print(f"{m:13}| applies top1 {top1}/{len(ap)}, top5 {top5}/{len(ap)} | cap giong het top5 {same}, "
              f"giong top1 {same1} /{len(pairs)} | which {res.count('dung')} dung, {res.count('sai')} sai")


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
