"""Cho LLM doc tai lieu da truy xuat roi tra loi, cham dung/sai.

Dau vao la file ket qua truy xuat (run_all.py hoac run_faa_v2.py). Moi phuong phap lay top 5.
Them che do oracle de tach loi doc khoi loi truy xuat:
- FAA : dua dung AD can tim.
- UR5e: dua mot trang chua gia tri dung va mot trang chua gia tri sai.

Hai kieu nhac:
- plain: chi yeu cau tra loi theo tai lieu.
- scope: (chi UR5e) nhac LLM xet tai lieu co ap dung cho robot dang hoi khong.

Cham UR5e bang regex tren dong FINAL (answers_ur5e.json), cham FAA theo yes/no.
Nhan: dung, sai, lan (neu ca hai gia tri), khac (khong doc duoc hoac gia tri la).

Cach chay:
    python run_llm.py --task faa|ur5e --corpus ... --questions ... --results ... --out llm.jsonl
                      [--ecn ...] [--manuals ...] [--answers ...] [--model ...] [--dry]
"""
import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

TOP = 5
TODAY = "2026-11-21"
MAX_CHARS = {"faa": 3500, "ur5e": 7000}
SYSTEM = "You answer maintenance questions using only the documents provided by the user."
TAIL = {
    "applies": "Reason briefly, then write the last line exactly as 'FINAL: yes' or 'FINAL: no'.",
    "which": "Reason briefly, then write the last line as 'FINAL: <AD number>', naming only the AD that applies.",
    "value": "Reason briefly, then write the last line as 'FINAL: <answer>', giving only the answer that is valid "
             "for this question, with its unit. If the documents do not state it, write 'FINAL: not specified'.",
}
SCOPE_HINT = ("Before answering, check for each document whether it applies to the robot in question. A change limited "
              "to certain serial numbers applies only to robots in that range. A correction of an earlier error "
              "in the manual applies to all robots, also those running older software. If the question asks what a "
              "specific manual says, answer from that manual.")
FINAL = re.compile(r"FINAL\s*:\s*(.+)", re.I)
VERDICTS = ("dung", "sai", "lan", "khac")


def load_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def faa_docs(args):
    return {d["doc_id"]: (f"AD {d['doc_id']} (published {d['publication_date']}, effective {d['effective_date']})",
                          d["text"]) for d in load_jsonl(args.corpus)}


def ur5e_docs(args):
    with open(args.manuals, encoding="utf-8") as f:
        manuals = json.load(f)
    docs = {d["doc_id"]: (f"UR5e User Manual, software {d['version']}, released {manuals[d['version']]['date']}, "
                          f"PDF page {d['page']}", d["text"]) for d in load_jsonl(args.corpus)}
    for e in load_jsonl(args.ecn):
        docs[e["doc_id"]] = (e["doc_id"], e["text"].replace(" (SYNTHETIC, created for research benchmark)", ""))
    return docs


def pick_page(pages):
    """Uu tien ECN, roi trang cua ban moi nhat."""
    ecn = [p for p in pages if p.startswith("ECN")]
    new = [p for p in pages if p.startswith("5.24")]
    return (ecn or new or pages[-1:])[0]


def oracle_docs(task, q):
    if task == "faa":
        return [q["source_ad"]] if q["qtype"] == "applies" else sorted([q["correct"][0], q["wrong"][0]])
    return sorted({pick_page(q["correct"]), pick_page(q["wrong"])})


def build_prompt(task, q, doc_ids, docs, style):
    blocks = []
    for i, d in enumerate(doc_ids, 1):
        title, text = docs[d]
        body = re.sub(r"\s+", " ", text)[:MAX_CHARS[task]]
        blocks.append(f"[Document {i}] {title}\n{body}")
    kind = q["qtype"] if task == "faa" else "value"
    hint = SCOPE_HINT + "\n" if style == "scope" else ""
    return f"Today is {TODAY}.\n\n" + "\n\n".join(blocks) + f"\n\nQuestion: {q['query']}\n{hint}{TAIL[kind]}"


def final_of(text):
    found = FINAL.findall(text)
    return found[-1].strip().strip("*`").strip() if found else ""


def found_values(task, q, f, answers):
    """(co gia tri dung, co gia tri sai, gia tri dung duoc uu tien)."""
    if task == "faa":
        return any(a in f for a in q["correct"]), any(a in f for a in q["wrong"]), False
    a = answers[str(q["qid"])]
    return bool(re.search(a["gold"], f, re.I)), bool(re.search(a["wrong"], f, re.I)), a.get("gold_wins", False)


def grade(task, q, text, answers):
    f = final_of(text)
    if q["qtype"] == "applies":
        m = re.match(r"\W*(yes|no)\b", f, re.I)
        if not m:
            return "khac"
        return "dung" if m.group(1).lower() == q["answer"] else "sai"
    gold, bad, gold_wins = found_values(task, q, f, answers)
    if gold and (not bad or gold_wins):
        return "dung"
    if gold:
        return "lan"
    return "sai" if bad else "khac"


def make_jobs(args, questions, docs):
    """Moi job la mot prompt rieng. Cac phuong phap co cung top 5 (cung thu tu) dung chung mot lan sinh."""
    qs = {q["qid"]: q for q in questions}
    with open(args.results, encoding="utf-8") as f:
        rows = json.load(f)
    uses = [(r["method"], r["qid"], r["ranked"][:TOP]) for r in rows if r["qid"] in qs]
    uses += [("oracle", q["qid"], oracle_docs(args.task, q)) for q in questions]
    styles = ["plain"] if args.task == "faa" else ["plain", "scope"]
    jobs = defaultdict(list)
    for method, qid, ids in uses:
        for st in styles:
            jobs[build_prompt(args.task, qs[qid], ids, docs, st)].append((method, qid, st))
    return jobs


class Llm:
    def __init__(self, name):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(name, padding_side="left")
        kw = {"device_map": "auto"}
        if torch.cuda.device_count() >= 2:
            kw["torch_dtype"] = torch.float16
        else:
            kw["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                                           bnb_4bit_compute_dtype=torch.float16)
        self.model = AutoModelForCausalLM.from_pretrained(name, **kw).eval()

    def __call__(self, prompts):
        msgs = [[{"role": "system", "content": SYSTEM}, {"role": "user", "content": p}] for p in prompts]
        text = [self.tok.apply_chat_template(m, tokenize=False, add_generation_prompt=True) for m in msgs]
        enc = self.tok(text, return_tensors="pt", padding=True).to(self.model.device)
        with self.torch.no_grad():
            out = self.model.generate(**enc, max_new_tokens=350, do_sample=False)
        return self.tok.batch_decode(out[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)


def fake_llm(prompts):
    return ["FINAL: yes" if "FINAL: yes" in p else "FINAL: 20 Nm" for p in prompts]


def group(task, q):
    if task == "faa":
        return q["qtype"] + ("-" + q["answer"] if "answer" in q else "")
    if q["change_type"] == "scoped":
        return "K2 trong dai" if q["in_scope"] else "K2 ngoai dai"
    if q["qtype"] == "Q3":
        return "K1 dinh chinh"
    return "Theo ban" if q["qtype"] in ("Q2", "Q7") else "Hien hanh"


def summarize(task, recs, questions):
    g_of = {q["qid"]: group(task, q) for q in questions}
    groups = list(dict.fromkeys(g_of.values()))
    size = {g: sum(v == g for v in g_of.values()) for g in groups}
    print("nhan: " + "/".join(VERDICTS))
    print("phuong phap".ljust(24) + "".join(f"| {g} ({size[g]})".ljust(22) for g in groups))
    for key in dict.fromkeys((r["style"], r["method"]) for r in recs):
        mine = [r for r in recs if (r["style"], r["method"]) == key]
        line = f"{key[1]} [{key[0]}]".ljust(24)
        for g in groups:
            v = [r["verdict"] for r in mine if g_of[r["qid"]] == g]
            line += ("| " + "/".join(str(v.count(x)) for x in VERDICTS)).ljust(22)
        print(line)


def generate(llm, prompts, out, batch):
    """Sinh cau tra loi, ghi dan ra file de chay lai duoc khi bi ngat."""
    done = {r["prompt"]: r["text"] for r in load_jsonl(out)} if out.exists() else {}
    todo = [p for p in prompts if p not in done]
    with open(out, "a", encoding="utf-8") as f:
        for i in range(0, len(todo), batch):
            chunk = todo[i:i + batch]
            for p, t in zip(chunk, llm(chunk)):
                done[p] = t
                f.write(json.dumps({"prompt": p, "text": t}, ensure_ascii=False) + "\n")
            f.flush()
            if i % (batch * 25) == 0:
                print(f"  {i + len(chunk)}/{len(todo)}", flush=True)
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", choices=["faa", "ur5e"], required=True)
    for name in ("corpus", "questions", "results", "out"):
        ap.add_argument(f"--{name}", required=True)
    for name in ("ecn", "manuals", "answers"):
        ap.add_argument(f"--{name}")
    ap.add_argument("--model", default="Qwen/Qwen2.5-7B-Instruct")
    ap.add_argument("--batch", type=int, default=2)
    ap.add_argument("--dry", action="store_true", help="khong goi model, chi thu luong xu ly")
    args = ap.parse_args()

    questions, answers = load_jsonl(args.questions), {}
    if args.task == "ur5e":
        with open(args.answers, encoding="utf-8") as f:
            answers = json.load(f)
        questions = [q for q in questions if q["qtype"] != "Q5"]
    docs = faa_docs(args) if args.task == "faa" else ur5e_docs(args)
    jobs = make_jobs(args, questions, docs)
    prompts = sorted(jobs, key=len)
    print(f"{len(questions)} cau, {sum(map(len, jobs.values()))} luot tra loi, {len(prompts)} prompt khac nhau, "
          f"dai nhat {len(prompts[-1])} ky tu", flush=True)

    out = Path(args.out)
    done = generate(fake_llm if args.dry else Llm(args.model), prompts, out, args.batch)
    qs = {q["qid"]: q for q in questions}
    recs = [{"method": m, "qid": qid, "style": st, "verdict": grade(args.task, qs[qid], done[p], answers),
             "final": final_of(done[p]), "text": done[p]}
            for p, uses in jobs.items() for m, qid, st in uses]
    recs.sort(key=lambda r: (r["style"], r["method"], str(r["qid"])))
    with open(out.with_suffix(".graded.json"), "w", encoding="utf-8") as f:
        json.dump(recs, f, ensure_ascii=False, indent=1)
    summarize(args.task, recs, questions)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
