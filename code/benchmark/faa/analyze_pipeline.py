"""Phan tich ket qua chay lien mach (run_pipeline.py).

Cach chay:  python analyze_pipeline.py <thu muc out cua goi> [<thu muc applicability_a100>]
Thu muc thu hai (neu co) dung de:
- so top5/plain voi lan chay A100 truoc (kiem tinh lap lai);
- ghep offline: LLM chon AD (truong "ad" trong JSON cua top5/extract lan A100), code quyet dinh pham vi
  tu metadata trich luc nap tai lieu. Day la ghep hai lan chay da co, khong phai mot lan chay rieng.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_applicability import mcnemar, pair_correct  # noqa: E402
from run_pipeline import doc_applies  # noqa: E402

RUNS = (("qwen2.5-7b-pipe", "qwen2.5-7b"), ("qwen2.5-32b-pipe", "qwen2.5-32b"), ("qwen2.5-32b-awq-pipe", None))
CONDS = ("top5/plain", "loc/plain", "loc/tach")
TESTS = (("top5/plain", "loc/plain"), ("top5/plain", "loc/tach"), ("loc/plain", "loc/tach"))
# Cap nhap nhang: o cau ngoai dai, sau khi loc bo AD nguon van con mot AD khac ve CUNG su co ap dung cho may do
# (hoac ap dung neu may lap dung ma linh kien), nen tra loi "ap dung" cung co ly. Da doc tay muc Applicability
# va Unsafe Condition cua tung cap:
#   9  (faa2-18):  2023-22-11, an mon bu long clutch servo autopilot, ap dung EMB-505 theo AD cua ANAC
#   15 (faa2-30):  2019-11-05, pitch link mon, ap dung Model 429 co lap pitch link ma P/N cu the
#   29 (faa2-58):  2021-06-06, can collective nut, Model 505 tu S/N 65011 tro di
#   53 (faa2-106): 2016-20-01, van mot chieu dau nut hoac ri, Model 427 co lap van ma P/N cu the
AMBIGUOUS_PAIRS = {9, 15, 29, 53}
N_CLEAN = 71 - len(AMBIGUOUS_PAIRS)


def outside_errors(rows, cond):
    """Phan loai cau ngoai dai bi tra loi sai trong mot dieu kien."""
    c = Counter()
    for r in rows:
        if r["cond"] != cond or r["truth"] or r["pred"] is False:
            continue
        if r["pred"] is None:
            c["khong doc duoc"] += 1
        elif r["ad"] in (r["kept"] or []):
            c["bo loc giu nham AD nguon"] += 1
        else:
            c["AD nguon da bi loc, LLM van noi ap dung"] += 1
    return dict(c)


def inside_errors(rows, cond):
    c = Counter()
    for r in rows:
        if r["cond"] != cond or not r["truth"] or r["pred"] is True:
            continue
        if r["extra"].get("rong"):
            c["khong con AD nao (code noi khong)"] += 1
        elif r["ad"] not in (r["kept"] or []):
            c["bo loc bo nham AD nguon"] += 1
        elif r["pred"] is None:
            c["khong doc duoc"] += 1
        else:
            c["AD nguon con, LLM noi khong"] += 1
    return dict(c)


def report(base, name, old_base, old_name):
    run = base / name
    rows = json.loads((run / "graded.json").read_text(encoding="utf-8"))
    loc = json.loads((run / "summary.json").read_text(encoding="utf-8"))["loc"]
    pc = pair_correct(rows)
    print(f"\n## {name}\n")
    print(f"Buoc trich + loc: AD nguon duoc quyet dinh dung {loc['nguon_quyet_dinh_dung']}/142 "
          f"(khong chac {loc['nguon_khong_biet']}); trong dai giu AD nguon {loc['trong_dai_giu_nguon']}/71; "
          f"ngoai dai bo AD nguon {loc['ngoai_dai_bo_nguon']}/71; loi doc JSON {loc['loi_doc_json']}; "
          f"so AD con lai sau loc {loc['so_ad_con_lai']}\n")
    print(f"| Dieu kien | Trong dai dung | Ngoai dai dung | Cap dung | Cap dung (bo {len(AMBIGUOUS_PAIRS)} cap nhap nhang) |")
    print("|---|---|---|---|---|")
    for cond in CONDS:
        rs = [r for r in rows if r["cond"] == cond]
        ins = sum(r["pred"] is True for r in rs if r["truth"])
        outs = sum(r["pred"] is False for r in rs if not r["truth"])
        pairs = pc.get(cond, {})
        clean = sum(v for k, v in pairs.items() if k not in AMBIGUOUS_PAIRS)
        print(f"| {cond} | {ins}/71 | {outs}/71 | {sum(pairs.values())}/71 | {clean}/{N_CLEAN} |")
    print("\nMcNemar tren cap:")
    for a, b in TESTS:
        x, y, p = mcnemar(pc[a], pc[b])
        print(f"- {a} vs {b}: chi {a} dung {x}, chi {b} dung {y}, p = {p:.2g}")
    for cond in ("loc/plain", "loc/tach"):
        print(f"\nLoi o {cond}: ngoai dai {outside_errors(rows, cond)}; trong dai {inside_errors(rows, cond)}")
    if old_base and old_name and (old_base / old_name / "graded.json").exists():
        old = {r["qid"]: r["pred"] for r in json.loads((old_base / old_name / "graded.json").read_text(encoding="utf-8"))
               if r["cond"] == "top5/plain"}
        same = sum(old.get(r["qid"]) == r["pred"] for r in rows if r["cond"] == "top5/plain")
        print(f"\nTinh lap lai: top5/plain trung du doan voi lan A100 truoc o {same}/142 cau")


def load_meta(path):
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {d: (None if e is None else [{"models": x["models"], "all": x["all"], "bad": x["bad"],
                                         "ranges": {tuple(r) for r in x["ranges"]}} for x in e])
            for d, e in raw.items()}


def all_serial_rate(meta):
    ents = [e for m in meta.values() if m for e in m]
    return sum(e["all"] for e in ents), len(ents)


def combo(base, old_base):
    """LLM chon AD (tu top5/extract cua lan A100), code quyet dinh tu metadata trich luc nap tai lieu.

    Khong chac (metadata loi) tinh la sai."""
    metas = {n: load_meta(base / n / "metadata.json") for n, _ in RUNS if (base / n / "metadata.json").exists()}
    print("\n## Ghep offline: LLM chon AD, code quyet dinh tu metadata\n")
    for n, meta in metas.items():
        k, total = all_serial_rate(meta)
        print(f"- metadata {n}: {k}/{total} muc ghi 'ap dung moi serial'")
    print(f"\n| LLM chon AD | Metadata | Chon dung AD nguon | Cap dung | Cap dung (bo {len(AMBIGUOUS_PAIRS)} cap) |")
    print("|---|---|---|---|---|")
    results = {}
    for _, picker in RUNS:
        p = old_base / picker / "graded.json" if picker else None
        if not p or not p.exists():
            continue
        rows = [r for r in json.loads(p.read_text(encoding="utf-8")) if r["cond"] == "top5/extract"]
        for mname, meta in metas.items():
            pairs, right_pick = defaultdict(list), 0
            for r in rows:
                m = re.search(r"\d{4}-\d{2}-\d{2}", r["text"])
                pick = m.group(0) if m else None
                right_pick += pick == r["ad"]
                dec = doc_applies(meta.get(pick), r["model"], r["serial"]) if pick in meta else None
                pairs[(int(r["qid"].split("-")[1]) + 1) // 2].append(dec is not None and dec == r["truth"])
            pc = {k: all(v) for k, v in pairs.items()}
            results[(picker, mname)] = pc
            clean = sum(v for k, v in pc.items() if k not in AMBIGUOUS_PAIRS)
            print(f"| {picker} | {mname} | {right_pick}/142 | {sum(pc.values())}/71 | {clean}/{N_CLEAN} |")
    print("\nMcNemar (bo cap nhap nhang):")
    for picker, run_name in (("qwen2.5-7b", "qwen2.5-7b-pipe"), ("qwen2.5-32b", "qwen2.5-32b-pipe")):
        key32 = (picker, "qwen2.5-32b-pipe")
        if key32 not in results:
            continue
        old = pair_correct(json.loads((old_base / picker / "graded.json").read_text(encoding="utf-8")))
        new = pair_correct(json.loads((base / run_name / "graded.json").read_text(encoding="utf-8")))
        for label, other in ((f"{picker} top5/extract", old["top5/extract"]), (f"{picker} top5/plain", old["top5/plain"]),
                             (f"{run_name} loc/plain", new["loc/plain"])):
            a = {k: v for k, v in results[key32].items() if k not in AMBIGUOUS_PAIRS}
            b = {k: v for k, v in other.items() if k not in AMBIGUOUS_PAIRS}
            x, y, pv = mcnemar(a, b)
            print(f"- {picker} chon + metadata 32B vs {label}: chi ghep dung {x}, chi kia dung {y}, p = {pv:.2g}")


def main():
    base = Path(sys.argv[1])
    old_base = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    for name, old_name in RUNS:
        if (base / name / "graded.json").exists():
            report(base, name, old_base, old_name)
    if old_base:
        combo(base, old_base)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
