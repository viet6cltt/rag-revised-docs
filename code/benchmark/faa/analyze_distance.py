"""Ti le sai o cau ngoai dai theo khoang cach tu serial toi bien dai gan nhat.

Dung: python analyze_distance.py <thu muc code faa> <thu muc ket qua>
"""
import json, sys, collections
sys.path.insert(0, sys.argv[1])
import run_applicability as ra
code, res = sys.argv[1], sys.argv[2]
corpus = {d["doc_id"]: d for d in ra.load_jsonl(code + "/faa_corpus_v2.jsonl")}
def dist(r):
    p, n = ra.parse_serial(r["serial"])
    best = None
    for pre, lo, hi, w in corpus[r["ad"]]["scope"][r["model"]]:
        if ra.norm_prefix(pre) != ra.norm_prefix(p):
            continue
        hi = hi if hi is not None else ra.OPEN_END
        d = 0 if lo <= n <= hi else min(abs(n - lo), abs(n - hi))
        best = d if best is None else min(best, d)
    return best
def bucket(d):
    if d is None: return "khac tien to"
    return "1-20" if d <= 20 else ("21-200" if d <= 200 else ">200")
runs = [("qwen2.5-7b", "top5/plain"), ("qwen2.5-7b", "oracle/plain"), ("qwen2.5-7b-topic", "gold/plain"),
        ("qwen2.5-32b", "top5/plain"), ("qwen2.5-32b", "oracle/plain")]
for m, c in runs:
    g = [r for r in json.load(open(f"{res}/{m}/graded.json", encoding="utf-8")) if r["cond"] == c and not r["truth"]]
    t = collections.defaultdict(lambda: [0, 0])
    for r in g:
        b = bucket(dist(r)); t[b][0] += r["pred"] is not False; t[b][1] += 1
    print(f"{m:17s} {c:13s}", "  ".join(f"{b}: sai {t[b][0]}/{t[b][1]}" for b in ("1-20", "21-200", ">200", "khac tien to") if t[b][1]))
