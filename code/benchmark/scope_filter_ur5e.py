"""Loc pham vi serial (hau ky) tren danh sach xep hang da co cua 10 phuong phap UR5e.

Bo ECN co dai serial khong chua serial trong cau hoi, roi cham lai top1 nhu run_bm25.py.
Pham vi lay tu van ban ECN bang regex, doi chieu voi metadata serial_from/serial_to.
Moi danh sach co 10 tai lieu, bo toi da 4 ECN nen con it nhat 6, du de cham top 5.

Dung: python scope_filter_ur5e.py <results_ur5e.json> <questions_ur5e.jsonl> <ecn_synthetic.jsonl>
"""
import collections
import json
import re
import sys

SERIAL_RANGE = re.compile(r"serial numbers (\d+) to (\d+)")
SERIAL_IN_QUERY = re.compile(r"serial number (\d+)")


def load_ecn_scope(path):
    scope = {}
    for line in open(path, encoding="utf-8"):
        d = json.loads(line)
        m = SERIAL_RANGE.search(d["text"])
        scope[d["doc_id"]] = (int(m.group(1)), int(m.group(2)))
        assert scope[d["doc_id"]] == (int(d["serial_from"]), int(d["serial_to"])), d["doc_id"]
    return scope


def serial_of(q):
    m = SERIAL_IN_QUERY.search(q["query"])
    return int(m.group(1)) if m else None


def top1(ranked, q):
    """Giong run_bm25.py: trang dau tien trong 5 trang dau co chua gia tri dung hay sai."""
    for d in ranked[:5]:
        if d in q["correct"]:
            return "dung"
        if d in q["wrong"]:
            return "sai"
    return "khac"


def cell(c):
    return f"{c['dung']}/{sum(c.values())} ({c['sai']} sai)"


def main(res_path, q_path, ecn_path):
    scope = load_ecn_scope(ecn_path)
    print("Pham vi trich tu van ban ECN (khop metadata):", scope)
    qs = {q["qid"]: q for q in map(json.loads, open(q_path, encoding="utf-8"))}

    def keep(doc, s):
        return s is None or doc not in scope or scope[doc][0] <= s <= scope[doc][1]

    groups = collections.OrderedDict()
    split = collections.OrderedDict()
    hard = collections.defaultdict(dict)
    min_left = 10
    for r in json.load(open(res_path, encoding="utf-8")):
        q = qs[r["qid"]]
        if "correct" not in q:
            continue
        assert top1(r["ranked"], q) == r["top1"], (r["method"], r["qid"])
        s = serial_of(q)
        filt = [d for d in r["ranked"] if keep(d, s)]
        min_left = min(min_left, len(filt))
        for name, rk in ((r["method"], r["ranked"]), (r["method"] + " + loc", filt)):
            t = top1(rk, q)
            groups.setdefault(name, collections.defaultdict(collections.Counter))[r["group"]][t] += 1
            if q.get("change_type") == "scoped":
                side = "trong dai" if q["in_scope"] else "ngoai dai"
                split.setdefault(name, collections.defaultdict(collections.Counter))[side][t] += 1
            if r["qid"] in (27, 28, 29):
                hard[name][r["qid"]] = t
    print("So tai lieu it nhat con lai sau khi loc:", min_left)

    gs = sorted({g for m in groups.values() for g in m})
    print("\n## Theo nhom cau hoi (dung/tong, so cau sai)\n")
    print("| Phuong phap | " + " | ".join(gs) + " |")
    print("|---|" + "---|" * len(gs))
    for name, m in groups.items():
        print(f"| {name} | " + " | ".join(cell(m[g]) for g in gs) + " |")

    print("\n## Kieu 2 tach trong dai / ngoai dai, va cau 27-29\n")
    print("| Phuong phap | Trong dai | Ngoai dai | Cau 27, 28, 29 |")
    print("|---|---|---|---|")
    for name, m in split.items():
        h = ", ".join(hard[name].get(k, "-") for k in (27, 28, 29))
        print(f"| {name} | {cell(m['trong dai'])} | {cell(m['ngoai dai'])} | {h} |")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main(*sys.argv[1:4])
