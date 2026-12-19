"""Thi nghiem pham vi ap dung (applicability) tren 71 cap cau FAA v2.

Moi cap hoi cung mot AD, cung model, chi khac so serial: mot serial trong dai (dap an yes),
mot serial ngoai dai (dap an no). Muc tieu la tim xem mo hinh sai o khau nao va cach nao sua duoc.

Thang bang chung (context), tu nhieu nhieu den sach nhat:
- top5  : 5 AD dau tien cua BM25 (giong RAG that)
- oracle: chi dung AD can tim (toi da MAX_CHARS ky tu)
- appl  : chi muc Applicability cua AD do
- gold  : chi mot cau "AD nay ap dung cho Model X, serial ...", dung dai serial cua dung model
Cach hoi (style):
- plain  : hoi thang, tra loi FINAL yes/no
- range  : bat nho lai dai serial roi so sanh tung buoc truoc khi ket luan
- extract: LLM chi trich dai serial ra JSON, code Python so sanh
- neg    : hoi nguoc ("may bay nay co NAM NGOAI pham vi khong?") de tach thien kien "yes"

Cach chay:
    python run_applicability.py --corpus ... --questions ... --results ... --out out/<ten> --model <hf id>
           [--engine vllm|hf|dry] [--thinking] [--tp 1] [--max-model-len 16384]
"""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

TODAY = "2026-11-21"
MAX_CHARS = 6000
TOP = 5
OPEN_END = 10 ** 12
SYSTEM = "You answer maintenance questions using only the documents provided by the user."
ASK = "Does the airworthiness directive that addresses the following issue apply to this aircraft?"
ASK_NEG = ("Is this aircraft outside the applicability of the airworthiness directive that addresses the following "
           "issue, so that the directive does not apply to it?")
TAIL = {
    "plain": "Reason briefly, then write the last line exactly as 'FINAL: yes' or 'FINAL: no'.",
    "neg": "Reason briefly, then write the last line exactly as 'FINAL: yes' or 'FINAL: no'.",
    "range": ("Work in three steps. Step 1: quote the text of the applicability section that covers Model {model}. "
              "Step 2: list every serial number range and every single serial number it gives for Model {model}. "
              "Step 3: compare serial number {serial} with each item and state whether it is below the first "
              "number, above the last number, or between them (both ends included). "
              "Then write the last line exactly as 'FINAL: yes' or 'FINAL: no'."),
    "extract": ("Do not decide whether the directive applies. Only extract the applicability of the directive that "
                "addresses the issue, for Model {model}. Answer with one JSON object and nothing else, in this form: "
                '{{"ad": "<AD number>", "model_listed": true or false, "all_serial_numbers": true or false, '
                '"serial_ranges": [["<first>", "<last>"]]}}. Copy serial numbers exactly as written in the document. '
                "For a single serial number, repeat it as first and last. For an open range such as "
                "'and subsequent', use null as last. Use an empty list if no serial numbers are given."),
}
CONDITIONS = [("top5", "plain"), ("top5", "range"), ("top5", "extract"),
              ("oracle", "plain"), ("oracle", "range"), ("oracle", "extract"),
              ("appl", "plain"), ("gold", "plain"), ("gold", "neg")]
FINAL = re.compile(r"FINAL\s*:\s*\**\s*(yes|no)\b", re.I)


def answer_part(text):
    """Bo phan suy nghi <think>...</think>. Bi cat giua phan suy nghi thi tra ve None."""
    if "</think>" in text:
        return text.rsplit("</think>", 1)[1]
    return None if "<think>" in text else text


def load_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


# ---------- serial ----------

def norm_prefix(p):
    return re.sub(r"[\s-]", "", p or "").upper()


def parse_serial(s):
    """'34-7450227' -> ('34', 7450227); 'E-937' -> ('E', 937); khong doc duoc -> None."""
    if s is None:
        return None
    s = re.sub(r"^(?:S/ ?N|MSN|SN|SERIAL(?: NUMBER)?)[\s:#.]*", "", str(s).strip().upper())
    m = re.fullmatch(r"([A-Z0-9]*[A-Z-])?\s*(\d+)", s.replace(" ", ""))
    return (norm_prefix(m.group(1)), int(m.group(2))) if m else None


def gold_set(scope):
    return {(norm_prefix(p), lo, hi) for p, lo, hi, _ in scope}


def fmt(p, n, w):
    return f"{p}{str(n).zfill(w)}"


def render_scope(scope):
    items = []
    for p, lo, hi, w in scope:
        if hi >= OPEN_END:
            items.append(f"{fmt(p, lo, w)} and subsequent")
        elif lo == hi:
            items.append(fmt(p, lo, w))
        else:
            items.append(f"{fmt(p, lo, w)} through {fmt(p, hi, w)}")
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + ", and " + items[-1]


def read_extract(text):
    """JSON cua LLM -> (dict da chuan hoa, None) hoac (None, ly do loi)."""
    t = answer_part(text)
    if t is None:
        return None, "cat ngang khi suy nghi"
    blobs = re.findall(r"\{.*\}", t, re.S)
    if not blobs:
        return None, "khong co JSON"
    try:
        d = json.loads(blobs[-1])
    except json.JSONDecodeError:
        return None, "JSON loi"
    if not isinstance(d, dict) or "serial_ranges" not in d:
        return None, "thieu truong"
    ranges = set()
    for r in d.get("serial_ranges") or []:
        if isinstance(r, str):
            r = [r, r]
        if not isinstance(r, (list, tuple)) or not r:
            return None, "dai loi"
        a = parse_serial(r[0])
        b = parse_serial(r[1]) if len(r) > 1 and r[1] is not None else None
        if not a or (len(r) > 1 and r[1] is not None and not b):
            return None, "serial khong doc duoc"
        if b is None and len(r) > 1:
            ranges.add((a[0], a[1], OPEN_END))
        elif b is None:
            ranges.add((a[0], a[1], a[1]))
        else:
            ranges.add((a[0], min(a[1], b[1]), max(a[1], b[1])))
    return {"model_listed": bool(d.get("model_listed", True)), "all": bool(d.get("all_serial_numbers", False)),
            "ranges": ranges}, None


def decide(ext, serial):
    s = parse_serial(serial)
    if not ext["model_listed"]:
        return "no"
    if ext["all"]:
        return "yes"
    return "yes" if any(p == s[0] and lo <= s[1] <= hi for p, lo, hi in ext["ranges"]) else "no"


# ---------- prompt ----------

def doc_block(i, d, body):
    return (f"[Document {i}] AD {d['doc_id']} (published {d['publication_date']}, effective {d['effective_date']})\n"
            f"{body}")


def context(kind, q, corpus, top5, with_topic=False):
    ad = corpus[q["source_ad"]]
    if kind == "top5":
        return "\n\n".join(doc_block(i, corpus[d], re.sub(r"\s+", " ", corpus[d]["text"])[:MAX_CHARS])
                           for i, d in enumerate(top5[q["qid"]], 1))
    if kind == "oracle":
        return doc_block(1, ad, re.sub(r"\s+", " ", ad["text"])[:MAX_CHARS])
    # appl va gold chi co doan pham vi. with_topic them cau mo ta su co de mo hinh noi duoc AD voi cau hoi.
    if kind == "appl":
        body = "(c) Applicability. " + re.sub(r"\s+", " ", ad["applicability"])
    else:
        body = (f"Applicability: this AD applies to Model {q['model']} aircraft, serial numbers "
                f"{render_scope(ad['scope'][q['model']])}.")
    if with_topic:
        body = f"{body.rstrip()} (e) Unsafe Condition. This AD was prompted by {ad['topic']}."
    return doc_block(1, ad, body)


def build_prompt(kind, style, q, corpus, top5, with_topic=False):
    query = q["query"]
    assert ASK in query, q["qid"]
    if style == "neg":
        query = query.replace(ASK, ASK_NEG)
    tail = TAIL[style].format(model=q["model"], serial=q["serial"])
    return f"Today is {TODAY}.\n\n{context(kind, q, corpus, top5, with_topic)}\n\nQuestion: {query}\n{tail}"


# ---------- cham ----------

def grade(style, q, text, scope):
    """Tra ve (pred_applies: True/False/None, ghi chu)."""
    if style == "extract":
        ext, err = read_extract(text)
        if not ext:
            return None, {"loi": err}
        exact = ext["model_listed"] and not ext["all"] and ext["ranges"] == gold_set(scope)
        return decide(ext, q["serial"]) == "yes", {"trich_dung": exact}
    t = answer_part(text)
    if t is None:
        return None, {"loi": "cat ngang khi suy nghi"}
    m = FINAL.findall(t)
    if not m:
        return None, {"loi": "khong co FINAL"}
    yes = m[-1].lower() == "yes"
    return (not yes if style == "neg" else yes), {}


def summarize(recs):
    """recs: list dict co cond, qid, ad, truth (True = trong dai), pred, src, extra."""
    out = {}
    by = defaultdict(list)
    for r in recs:
        by[r["cond"]].append(r)
    for cond, rs in by.items():
        ins = [r for r in rs if r["truth"]]
        outs = [r for r in rs if not r["truth"]]
        pairs = defaultdict(dict)
        for r in rs:
            pairs[r["ad"]][r["truth"]] = r["pred"]
        row = {
            "n": len(rs),
            "trong_dai_dung": sum(r["pred"] is True for r in ins), "n_trong": len(ins),
            "ngoai_dai_dung": sum(r["pred"] is False for r in outs), "n_ngoai": len(outs),
            "khong_doc_duoc": sum(r["pred"] is None for r in rs),
            "cap_dung_ca_hai": sum(p.get(True) is True and p.get(False) is False for p in pairs.values()),
            "cap_ap_dung_ca_hai": sum(p.get(True) is True and p.get(False) is True for p in pairs.values()),
            "n_cap": len(pairs),
        }
        for src in sorted({r["src"] for r in outs}):
            g = [r for r in outs if r["src"] == src]
            row[f"ngoai_dai_dung[{src}]"] = f"{sum(r['pred'] is False for r in g)}/{len(g)}"
        if cond.endswith("extract"):
            ok = [r for r in rs if r["extra"].get("trich_dung")]
            row["trich_dung_dai"] = f"{len(ok)}/{len(rs)}"
            row["dung_khi_trich_dung"] = f"{sum(r['pred'] == r['truth'] for r in ok)}/{len(ok)}"
            row["loi_doc_json"] = dict(Counter(r["extra"]["loi"] for r in rs if "loi" in r["extra"]))
        out[cond] = row
    return out


def table(summary):
    head = "| Dieu kien | Trong dai dung | Ngoai dai dung | Cap dung ca hai | Cap 'ap dung' ca hai | Khong doc duoc |"
    lines = [head, "|---|---|---|---|---|---|"]
    for cond, r in summary.items():
        lines.append(f"| {cond} | {r['trong_dai_dung']}/{r['n_trong']} | {r['ngoai_dai_dung']}/{r['n_ngoai']} | "
                     f"{r['cap_dung_ca_hai']}/{r['n_cap']} | {r['cap_ap_dung_ca_hai']}/{r['n_cap']} | "
                     f"{r['khong_doc_duoc']} |")
    return "\n".join(lines)


# ---------- sinh ----------

class VllmEngine:
    def __init__(self, args):
        from transformers import AutoTokenizer
        from vllm import LLM, SamplingParams
        self.tok = AutoTokenizer.from_pretrained(args.model)
        self.llm = LLM(model=args.model, max_model_len=args.max_model_len, tensor_parallel_size=args.tp,
                       gpu_memory_utilization=args.gpu_mem, enable_prefix_caching=True, seed=0)
        if args.thinking:
            self.sp = SamplingParams(temperature=0.6, top_p=0.95, top_k=20, max_tokens=args.max_tokens, seed=0)
        else:
            self.sp = SamplingParams(temperature=0, max_tokens=args.max_tokens)
        self.thinking = args.thinking
        self.limit = args.max_model_len - 64

    def __call__(self, prompts):
        texts = [self.tok.apply_chat_template([{"role": "system", "content": SYSTEM},
                                               {"role": "user", "content": p}],
                                              tokenize=False, add_generation_prompt=True,
                                              enable_thinking=self.thinking) for p in prompts]
        ok = [i for i, t in enumerate(texts) if len(self.tok(t).input_ids) <= self.limit]
        if len(ok) < len(texts):
            print(f"  CANH BAO: {len(texts) - len(ok)} prompt dai qua max-model-len, bo qua (tinh la khong doc duoc)",
                  flush=True)
        outs = self.llm.generate([texts[i] for i in ok], self.sp)
        res = [""] * len(texts)
        for i, o in zip(ok, outs):
            res[i] = o.outputs[0].text
        return res


class HfEngine:
    def __init__(self, args):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(args.model, padding_side="left")
        self.model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype="auto", device_map="auto").eval()
        self.args = args

    def __call__(self, prompts):
        out = []
        for i in range(0, len(prompts), self.args.batch):
            chunk = prompts[i:i + self.args.batch]
            text = [self.tok.apply_chat_template([{"role": "system", "content": SYSTEM},
                                                  {"role": "user", "content": p}], tokenize=False,
                                                 add_generation_prompt=True, enable_thinking=self.args.thinking)
                    for p in chunk]
            enc = self.tok(text, return_tensors="pt", padding=True).to(self.model.device)
            with self.torch.no_grad():
                gen = self.model.generate(**enc, max_new_tokens=self.args.max_tokens, do_sample=False)
            out += self.tok.batch_decode(gen[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)
            print(f"  {i + len(chunk)}/{len(prompts)}", flush=True)
        return out


def dry_engine(prompts):
    """Tra loi gia de thu luong xu ly: noi 'yes' cho moi cau, JSON lay dai so dau tien trong prompt."""
    out = []
    for p in prompts:
        if "Only extract" in p:
            m = re.search(r"([A-Z]*-?\d+) through ([A-Z]*-?\d+)", p)
            out.append(json.dumps({"ad": "x", "model_listed": True, "all_serial_numbers": False,
                                   "serial_ranges": [list(m.groups())] if m else []}))
        else:
            out.append("Some reasoning.\nFINAL: yes")
    return out


def key(p):
    return hashlib.sha1(p.encode("utf-8")).hexdigest()


def generate(engine, prompts, raw_path, chunk):
    done = {}
    if raw_path.exists():
        done = {r["key"]: r["text"] for r in load_jsonl(raw_path)}
    todo = [p for p in dict.fromkeys(prompts) if key(p) not in done]
    print(f"{len(set(prompts))} prompt khac nhau, con {len(todo)} chua chay", flush=True)
    todo.sort(key=len)
    with open(raw_path, "a", encoding="utf-8") as f:
        for i in range(0, len(todo), chunk):
            part = todo[i:i + chunk]
            for p, t in zip(part, engine(part)):
                done[key(p)] = t
                f.write(json.dumps({"key": key(p), "text": t}, ensure_ascii=False) + "\n")
            f.flush()
            print(f"  da xong {min(i + chunk, len(todo))}/{len(todo)}", flush=True)
    return done


def main():
    ap = argparse.ArgumentParser()
    for name in ("corpus", "questions", "results", "out"):
        ap.add_argument(f"--{name}", required=True)
    ap.add_argument("--model", default="Qwen/Qwen2.5-7B-Instruct")
    ap.add_argument("--engine", choices=["vllm", "hf", "dry"], default="vllm")
    ap.add_argument("--thinking", action="store_true", help="bat che do suy nghi (Qwen3)")
    ap.add_argument("--tp", type=int, default=1)
    ap.add_argument("--gpu-mem", type=float, default=0.90)
    ap.add_argument("--max-model-len", type=int, default=16384)
    ap.add_argument("--max-tokens", type=int, default=1024)
    ap.add_argument("--batch", type=int, default=4, help="chi dung cho --engine hf")
    ap.add_argument("--chunk", type=int, default=400)
    ap.add_argument("--conditions", default="all",
                    help="danh sach dieu kien cach nhau boi dau phay, vi du appl/plain,gold/plain. Mac dinh: ca 9")
    ap.add_argument("--with-topic", action="store_true",
                    help="them cau mo ta su co vao ngu canh appl va gold")
    args = ap.parse_args()

    names = [f"{k}/{s}" for k, s in CONDITIONS]
    chosen = names if args.conditions == "all" else [c.strip() for c in args.conditions.split(",") if c.strip()]
    unknown = [c for c in chosen if c not in names]
    if unknown:
        ap.error(f"dieu kien khong co: {unknown}. Chon trong: {names}")

    corpus = {d["doc_id"]: d for d in load_jsonl(args.corpus)}
    qs = [q for q in load_jsonl(args.questions) if q["qtype"] == "applies"]
    with open(args.results, encoding="utf-8") as f:
        top5 = {r["qid"]: r["ranked"][:TOP] for r in json.load(f) if r["method"] == "bm25_all"}

    jobs = []
    for kind, style in CONDITIONS:
        if f"{kind}/{style}" not in chosen:
            continue
        for q in qs:
            jobs.append((f"{kind}/{style}", style, q, build_prompt(kind, style, q, corpus, top5, args.with_topic)))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    lens = sorted(len(p) for *_, p in jobs)
    print(f"model {args.model}, {len(qs)} cau, {len(chosen)} dieu kien, {len(jobs)} luot, "
          f"them mo ta su co: {args.with_topic}, prompt dai nhat {lens[-1]} ky tu", flush=True)

    engine = {"vllm": VllmEngine, "hf": HfEngine}.get(args.engine)
    engine = engine(args) if engine else dry_engine
    done = generate(engine, [p for *_, p in jobs], out / "raw.jsonl", args.chunk)

    recs = []
    for cond, style, q, p in jobs:
        text = done[key(p)]
        pred, extra = grade(style, q, text, corpus[q["source_ad"]]["scope"][q["model"]])
        recs.append({"cond": cond, "qid": q["qid"], "ad": q["source_ad"], "model": q["model"], "serial": q["serial"],
                     "truth": q["answer"] == "yes", "src": q["serial_source"], "pred": pred, "extra": extra,
                     "text": text})
    summary = summarize(recs)
    meta = {"model": args.model, "engine": args.engine, "thinking": args.thinking, "max_chars": MAX_CHARS,
            "max_tokens": args.max_tokens, "with_topic": args.with_topic, "conditions": chosen}
    with open(out / "graded.json", "w", encoding="utf-8") as f:
        json.dump(recs, f, ensure_ascii=False, indent=1)
    with open(out / "summary.json", "w", encoding="utf-8") as f:
        json.dump({"meta": meta, "summary": summary}, f, ensure_ascii=False, indent=1)
    md = f"# {args.model}{' (thinking)' if args.thinking else ''}\n\n{table(summary)}\n"
    (out / "summary.md").write_text(md, encoding="utf-8")
    print(md)
    for cond, r in summary.items():
        extra = {k: v for k, v in r.items() if "[" in k or k.startswith(("trich", "dung_khi", "loi"))}
        if extra:
            print(cond, extra)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
