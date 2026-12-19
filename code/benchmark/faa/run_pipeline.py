"""Chay lien mach quy trinh "RAG biet pham vi" tren 142 cau FAA (71 cap).

Buoc 1, luc nap tai lieu: LLM trich pham vi ap dung (model, dai serial) cua tung AD, khong biet cau hoi.
Buoc 2, luc hoi: lay 5 AD dau cua BM25, code loc theo model va serial dua tren metadata vua trich.
Buoc 3: LLM tra loi tu cac AD con lai.

Dieu kien tra loi:
- top5/plain     : moc so sanh, hoi thang tren 5 AD cua BM25 (giong run_applicability.py)
- loc/plain      : nhu tren nhung chi con cac AD qua bo loc, khong bao gi them cho LLM
- loc/tach       : nhu loc/plain, them cau bao rang pham vi da duoc chuong trinh kiem,
                   LLM chi can xet co AD nao noi ve su co duoc hoi khong
Loi cua buoc loc va loi cua buoc tra loi duoc tach ra khi phan tich (analyze_pipeline.py).
Khong con AD nao sau khi loc thi code tra loi "khong ap dung", khong goi LLM.

Cach chay:
    python run_pipeline.py --corpus ... --questions ... --results ... --out out/<ten> --model <hf id>
           [--engine vllm|hf|dry] [--tp 1] [--max-model-len 16384]
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_applicability as ra  # noqa: E402

EXTRACT_TASK = (
    "Task: extract the applicability of this airworthiness directive. Do not answer any other question. "
    "Answer with one JSON object and nothing else, in this form: "
    '{"ad": "<AD number>", "applicability": [{"models": ["<model>"], "all_serial_numbers": true or false, '
    '"serial_ranges": [["<first>", "<last>"]]}]}. '
    "Use one entry for each group of models that share the same serial numbers. "
    "Copy model designations and serial numbers exactly as written in the document. "
    "For a single serial number, repeat it as first and last. For an open range such as 'and subsequent', "
    "use null as last. If the directive applies to all serial numbers of the models, set all_serial_numbers "
    "to true and use an empty list.")
EXTRACT_MARK = "Task: extract the applicability"
HINT = ("Note: a program has already compared this aircraft's model and serial number with the applicability "
        "section of every directive. Directives that do not apply to this aircraft were removed, so every "
        "document above applies to this aircraft.")
TAIL_TACH = ("Decide only whether one of the documents above addresses the issue in the question. Reason briefly, "
             "then write the last line exactly as 'FINAL: yes' if one of them addresses the issue, "
             "or 'FINAL: no' if none does.")
CONDS = ("top5/plain", "loc/plain", "loc/tach")
EMPTY = "(khong con AD nao sau khi loc, code tra loi khong ap dung)"


# ---------- buoc 1: trich pham vi ----------

def extract_prompt(d):
    body = re.sub(r"\s+", " ", d["text"])[:ra.MAX_CHARS]
    return f"Today is {ra.TODAY}.\n\n{ra.doc_block(1, d, body)}\n\n{EXTRACT_TASK}"


def parse_range(r):
    """['A','B'] -> (prefix, lo, hi). Tra ve None neu khong doc duoc."""
    if isinstance(r, str):
        r = [r, r]
    if not isinstance(r, (list, tuple)) or not r:
        return None
    a = ra.parse_serial(r[0])
    if not a:
        return None
    if len(r) == 1:
        return a[0], a[1], a[1]
    if r[1] is None:
        return a[0], a[1], ra.OPEN_END
    b = ra.parse_serial(r[1])
    if not b:
        return None
    return a[0], min(a[1], b[1]), max(a[1], b[1])


def read_meta(text):
    """JSON trich pham vi -> (list entry, None) hoac (None, ly do loi)."""
    t = ra.answer_part(text)
    if t is None:
        return None, "cat ngang khi suy nghi"
    blobs = re.findall(r"\{.*\}", t, re.S)
    if not blobs:
        return None, "khong co JSON"
    try:
        d = json.loads(blobs[-1])
    except json.JSONDecodeError:
        return None, "JSON loi"
    items = d.get("applicability") if isinstance(d, dict) else None
    if not isinstance(items, list):
        return None, "thieu truong"
    entries = []
    for it in items:
        if not isinstance(it, dict):
            continue
        models = it.get("models") or it.get("model") or []
        models = [models] if isinstance(models, str) else [str(m) for m in models if m]
        ranges, bad = set(), False
        for r in it.get("serial_ranges") or []:
            pr = parse_range(r)
            if pr:
                ranges.add(pr)
            else:
                bad = True
        entries.append({"models": models, "all": bool(it.get("all_serial_numbers")), "ranges": ranges, "bad": bad})
    return entries, None


GENERIC = {"MODEL", "MODELS", "SERIES", "AIRPLANE", "AIRPLANES", "HELICOPTER", "HELICOPTERS", "AND"}


def model_tokens(s):
    """Cac cach viet cua mot model sau khi bo dau: tung tu, va ca chuoi noi lien (vd '560 XL' -> '560XL')."""
    toks = [re.sub(r"[^A-Z0-9]", "", t) for t in re.findall(r"[A-Z0-9][A-Z0-9\-/.]*", s.upper())]
    toks = [t for t in toks if t]
    return set(toks) | {"".join(t for t in toks if t not in GENERIC)}


def model_match(q_model, models):
    target = re.sub(r"[^A-Z0-9]", "", q_model.upper())
    return any(target in model_tokens(m) for m in models)


def doc_applies(entries, model, serial):
    """True / False theo metadata. None = khong chac, khi do giu tai lieu lai.

    Khong chac khi: metadata loi, serial khong doc duoc, hoac model co trong AD nhung khong co dai serial
    nao (vd AD ap dung theo ma linh kien)."""
    if entries is None:
        return None
    mine = [e for e in entries if model_match(model, e["models"])]
    if not mine:
        return False
    s = ra.parse_serial(serial)
    if s is None:
        return None
    for e in mine:
        if e["all"] or any(p == s[0] and lo <= s[1] <= hi for p, lo, hi in e["ranges"]):
            return True
    return None if any(e["bad"] or not e["ranges"] for e in mine) else False


# ---------- buoc 3: tra loi ----------

def answer_prompt(docs, q, corpus, tach):
    ctx = "\n\n".join(ra.doc_block(i, corpus[d], re.sub(r"\s+", " ", corpus[d]["text"])[:ra.MAX_CHARS])
                      for i, d in enumerate(docs, 1))
    if tach:
        return f"Today is {ra.TODAY}.\n\n{ctx}\n\n{HINT}\n\nQuestion: {q['query']}\n{TAIL_TACH}"
    return f"Today is {ra.TODAY}.\n\n{ctx}\n\nQuestion: {q['query']}\n{ra.TAIL['plain']}"


def make_dry_engine(corpus):
    """Tra loi gia: trich pham vi tu nhan chuan (de thu bo loc), moi cau hoi deu tra loi 'yes'."""
    def engine(prompts):
        out = []
        for p in prompts:
            if EXTRACT_MARK in p:
                doc_id = re.search(r"\[Document 1\] AD (\S+)", p).group(1)
                d = corpus[doc_id]
                items = []
                for model, sc in (d.get("scope") or {}).items():
                    if not sc:
                        items.append({"models": [model], "all_serial_numbers": bool(d.get("all_serials")),
                                      "serial_ranges": []})
                        continue
                    rng = [[ra.fmt(pre, lo, w), None if hi >= ra.OPEN_END else ra.fmt(pre, hi, w)]
                           for pre, lo, hi, w in sc]
                    items.append({"models": [f"Model {model}"], "all_serial_numbers": False, "serial_ranges": rng})
                out.append(json.dumps({"ad": doc_id, "applicability": items}))
            else:
                out.append("Some reasoning.\nFINAL: yes")
        return out
    return engine


def main():
    ap = argparse.ArgumentParser()
    for name in ("corpus", "questions", "results", "out"):
        ap.add_argument(f"--{name}", required=True)
    ap.add_argument("--model", default="Qwen/Qwen2.5-7B-Instruct")
    ap.add_argument("--engine", choices=["vllm", "hf", "dry"], default="vllm")
    ap.add_argument("--thinking", action="store_true")
    ap.add_argument("--tp", type=int, default=1)
    ap.add_argument("--gpu-mem", type=float, default=0.90)
    ap.add_argument("--max-model-len", type=int, default=16384)
    ap.add_argument("--max-tokens", type=int, default=2048)
    ap.add_argument("--batch", type=int, default=4, help="chi dung cho --engine hf")
    ap.add_argument("--chunk", type=int, default=400)
    args = ap.parse_args()

    corpus = {d["doc_id"]: d for d in ra.load_jsonl(args.corpus)}
    qs = [q for q in ra.load_jsonl(args.questions) if q["qtype"] == "applies"]
    with open(args.results, encoding="utf-8") as f:
        top5 = {r["qid"]: r["ranked"][:ra.TOP] for r in json.load(f) if r["method"] == "bm25_all"}
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    raw = out / "raw.jsonl"

    engine = {"vllm": ra.VllmEngine, "hf": ra.HfEngine}.get(args.engine)
    engine = engine(args) if engine else make_dry_engine(corpus)

    # Buoc 1
    docs = sorted({d for q in qs for d in top5[q["qid"]]})
    ex_prompts = {d: extract_prompt(corpus[d]) for d in docs}
    print(f"model {args.model}: buoc 1, trich pham vi {len(docs)} AD", flush=True)
    done = ra.generate(engine, list(ex_prompts.values()), raw, args.chunk)
    meta, meta_err = {}, Counter()
    for d, p in ex_prompts.items():
        entries, err = read_meta(done[ra.key(p)])
        meta[d] = entries
        if err:
            meta_err[err] += 1

    # Buoc 2
    jobs, kept_info = [], {}
    for q in qs:
        keep = [d for d in top5[q["qid"]] if doc_applies(meta[d], q["model"], q["serial"]) is not False]
        kept_info[q["qid"]] = {"loc": keep,
                               "nguon_theo_metadata": doc_applies(meta[q["source_ad"]], q["model"], q["serial"])}
        jobs.append(("top5/plain", q, ra.build_prompt("top5", "plain", q, corpus, top5)))
        for cond, tach in (("loc/plain", False), ("loc/tach", True)):
            jobs.append((cond, q, answer_prompt(keep, q, corpus, tach) if keep else None))
    prompts = [p for _, _, p in jobs if p]
    print(f"buoc 3: {len(prompts)} luot tra loi, {sum(p is None for *_, p in jobs)} luot rong (code tra loi)",
          flush=True)
    done = ra.generate(engine, prompts, raw, args.chunk)

    recs = []
    for cond, q, p in jobs:
        text = done[ra.key(p)] if p else EMPTY
        pred, extra = (ra.grade("plain", q, text, None) if p else (False, {"rong": True}))
        recs.append({"cond": cond, "qid": q["qid"], "ad": q["source_ad"], "model": q["model"], "serial": q["serial"],
                     "truth": q["answer"] == "yes", "src": q["serial_source"], "pred": pred, "extra": extra,
                     "kept": None if cond == "top5/plain" else kept_info[q["qid"]]["loc"],
                     "text": text})
    summary = ra.summarize(recs)

    src_dec = [(q, kept_info[q["qid"]]["nguon_theo_metadata"]) for q in qs]
    loc = {
        "so_ad_trich": len(docs),
        "loi_doc_json": dict(meta_err),
        "nguon_quyet_dinh_dung": sum(dec == (q["answer"] == "yes") for q, dec in src_dec),
        "nguon_khong_biet": sum(dec is None for _, dec in src_dec),
        "trong_dai_giu_nguon": sum(q["source_ad"] in kept_info[q["qid"]]["loc"] for q in qs if q["answer"] == "yes"),
        "ngoai_dai_bo_nguon": sum(q["source_ad"] not in kept_info[q["qid"]]["loc"] for q in qs if q["answer"] == "no"),
        "so_ad_con_lai": dict(Counter(len(v["loc"]) for v in kept_info.values())),
        "n_trong": sum(q["answer"] == "yes" for q in qs), "n_ngoai": sum(q["answer"] == "no" for q in qs),
    }
    meta_out = {d: (None if e is None else [{"models": x["models"], "all": x["all"], "bad": x["bad"],
                                              "ranges": sorted(list(r) for r in x["ranges"])} for x in e])
                for d, e in meta.items()}
    (out / "metadata.json").write_text(json.dumps(meta_out, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "graded.json").write_text(json.dumps(recs, ensure_ascii=False, indent=1), encoding="utf-8")
    run_meta = {"model": args.model, "engine": args.engine, "thinking": args.thinking, "max_chars": ra.MAX_CHARS,
                "max_tokens": args.max_tokens, "pipeline": True}
    (out / "summary.json").write_text(json.dumps({"meta": run_meta, "summary": summary, "loc": loc},
                                                 ensure_ascii=False, indent=1), encoding="utf-8")
    md = (f"# {args.model}: quy trinh lien mach\n\n{ra.table(summary)}\n\n"
          f"Buoc trich/loc: {json.dumps(loc, ensure_ascii=False)}\n")
    (out / "summary.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
