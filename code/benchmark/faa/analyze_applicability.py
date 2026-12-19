"""Phan tich ket qua run_applicability.py: phan loai loi va kiem dinh McNemar theo cap.

Dung: python analyze_applicability.py <thu muc ket qua co cac thu muc con theo mo hinh>
"""
import collections
import json
import re
import sys
from math import comb
from pathlib import Path

# Cau tra loi tu choi vi ngu canh khong mo ta su co (dieu kien appl, gold khong co doan su co).
REFUSE = re.compile(
    r"not (detailed|mentioned|specified|explicitly|described|addressed|included|provided)"
    r"|does not (specify|mention|detail|describe|address)"
    r"|cannot (definitively|confirm|conclusively|determine)"
    r"|without (additional|further|more|specific) (information|details)"
    r"|no (information|mention)|insufficient", re.I)
# Lap luan da ket luan "ngoai dai / khong ap dung" (dung de soi dieu kien cau hoi phu dinh).
OUTSIDE = re.compile(
    r"not (fall )?(with)?in|outside|does not fall|is not (in|within|included|listed|covered)"
    r"|not included|not covered|not listed|does not apply|exceeds|beyond", re.I)

TESTS = [
    ("qwen2.5-7b", "top5/plain", "qwen2.5-7b", "oracle/plain"),
    ("qwen2.5-7b", "top5/plain", "qwen2.5-7b", "top5/range"),
    ("qwen2.5-7b", "top5/plain", "qwen2.5-7b", "top5/extract"),
    ("qwen2.5-7b", "oracle/plain", "qwen2.5-7b", "oracle/range"),
    ("qwen2.5-7b", "oracle/plain", "qwen2.5-7b", "oracle/extract"),
    ("qwen2.5-7b", "oracle/range", "qwen2.5-7b", "oracle/extract"),
    ("qwen2.5-32b", "top5/plain", "qwen2.5-32b", "top5/extract"),
    ("qwen2.5-32b", "oracle/plain", "qwen2.5-32b", "oracle/extract"),
    ("qwen2.5-7b", "top5/plain", "qwen2.5-32b", "top5/plain"),
    ("qwen2.5-7b", "oracle/plain", "qwen2.5-32b", "oracle/plain"),
    ("qwen2.5-7b", "top5/extract", "qwen2.5-32b", "top5/extract"),
    # Lan chay lai co mo ta su co (thu muc *-topic), thay cho appl va gold cu.
    ("qwen2.5-7b", "appl/plain", "qwen2.5-7b-topic", "appl/plain"),
    ("qwen2.5-7b", "gold/plain", "qwen2.5-7b-topic", "gold/plain"),
    ("qwen2.5-7b", "oracle/plain", "qwen2.5-7b-topic", "gold/plain"),
    ("qwen2.5-32b", "top5/plain", "qwen2.5-32b-topic", "gold/plain"),
    ("qwen2.5-32b", "oracle/plain", "qwen2.5-32b-topic", "gold/plain"),
    ("qwen2.5-7b-topic", "gold/plain", "qwen2.5-32b-topic", "gold/plain"),
]
# Cung dieu kien, truoc va sau khi them mo ta su co: dem cau doi dung thanh sai va nguoc lai.
FLIPS = [("qwen2.5-7b", "qwen2.5-7b-topic"), ("qwen2.5-32b", "qwen2.5-32b-topic")]
MODELS = ("qwen2.5-7b", "qwen2.5-32b", "qwen2.5-7b-topic", "qwen2.5-32b-topic")


def load(base, model):
    return json.loads((base / model / "graded.json").read_text(encoding="utf-8"))


def pair_correct(rows):
    """Cau faa2-(2k-1) va faa2-(2k) la mot cap. Cap dung khi ca hai cau dung."""
    d = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in rows:
        k = (int(r["qid"].split("-")[1]) + 1) // 2
        d[r["cond"]][k].append(r["pred"] == r["truth"])
    return {c: {k: all(v) for k, v in m.items()} for c, m in d.items()}


def sign_p(x, y):
    """Kiem dinh dau hai phia (McNemar chinh xac) tren x va y cap bat dong."""
    n = x + y
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(x, y) + 1)) / 2 ** n)


def mcnemar(a, b):
    keys = a.keys() & b.keys()
    only_a = sum(a[k] and not b[k] for k in keys)
    only_b = sum(b[k] and not a[k] for k in keys)
    return only_a, only_b, sign_p(only_a, only_b)


def flip_table(data):
    print("\n## Them mo ta su co: so cau doi ket qua (cung cau, cung dieu kien)\n")
    print("| Mo hinh | Dieu kien | Loai cau | Dung thanh sai | Sai thanh dung | p |")
    print("|---|---|---|---|---|---|")
    for old_name, new_name in FLIPS:
        if old_name not in data or new_name not in data:
            continue
        old = {(r["cond"], r["qid"]): r for r in data[old_name]}
        for r in data[new_name]:
            r["_old"] = old.get((r["cond"], r["qid"]))
        for cond in ("appl/plain", "gold/plain", "gold/neg"):
            for truth, label in ((True, "trong dai"), (False, "ngoai dai")):
                rs = [r for r in data[new_name] if r["cond"] == cond and r["truth"] is truth and r["_old"]]
                to_wrong = sum(r["_old"]["pred"] == truth and r["pred"] != truth for r in rs)
                to_right = sum(r["_old"]["pred"] != truth and r["pred"] == truth for r in rs)
                print(f"| {old_name} | {cond} | {label} | {to_wrong} | {to_right} | {sign_p(to_wrong, to_right):.2g} |")


def error_table(model, rows):
    print(f"\n## {model}\n")
    print("| Dieu kien | Sai o cau trong dai | trong do tu choi vi thieu mo ta su co | Sai o cau ngoai dai |")
    print("|---|---|---|---|")
    by = collections.defaultdict(list)
    for r in rows:
        by[r["cond"]].append(r)
    for cond, rs in by.items():
        wrong_in = [r for r in rs if r["truth"] and r["pred"] is not True]
        wrong_out = [r for r in rs if not r["truth"] and r["pred"] is not False]
        refuse = sum(bool(REFUSE.search(r["text"])) for r in wrong_in)
        print(f"| {cond} | {len(wrong_in)} | {refuse} | {len(wrong_out)} |")
    out = [r for r in by.get("gold/neg", []) if not r["truth"] and r["pred"] is True]
    said = sum(bool(OUTSIDE.search(r["text"].rsplit("FINAL", 1)[0])) for r in out)
    print(f"\ngold/neg: {len(out)} cau ngoai dai bi cham 'ap dung', trong do {said} cau lap luan da noi ngoai dai.")


def main():
    base = Path(sys.argv[1])
    data = {m: load(base, m) for m in MODELS if (base / m / "graded.json").exists()}
    for m, rows in data.items():
        error_table(m, rows)
    pairs = {m: pair_correct(rows) for m, rows in data.items()}
    print("\n## McNemar chinh xac tren 71 cap\n")
    print("| A | B | Cap dung A | Cap dung B | Chi A dung | Chi B dung | p |")
    print("|---|---|---|---|---|---|---|")
    for m1, c1, m2, c2 in TESTS:
        if m1 not in pairs or m2 not in pairs:
            continue
        a, b = pairs[m1][c1], pairs[m2][c2]
        only_a, only_b, p = mcnemar(a, b)
        print(f"| {m1} {c1} | {m2} {c2} | {sum(a.values())} | {sum(b.values())} | {only_a} | {only_b} | {p:.2g} |")
    flip_table(data)


if __name__ == "__main__":
    main()
