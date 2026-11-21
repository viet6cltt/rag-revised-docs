"""Trich thong tin tu FAA AD va dung cau hoi kieu 2 (pham vi theo serial).

Moi AD lay: so AD, hang, ngay hieu luc, AD bi thay the, ma JASC, muc Applicability,
cac dai serial ghi ro trong Applicability.

Cau hoi: hai AD A va B cung ma JASC, cung nhac model trong cau hoi, B co dai serial cung tien to voi A.
Chon serial S nam trong dai cua A nhung ngoai moi dai cua B.
  - dung: A va cac AD cung JASC khac co dai chua S
  - sai : B va cac AD cung JASC khac co dai cung tien to nhung khong chua S
  - AD cung JASC ma pham vi khong ro (dan toi Service Bulletin) thi khong gan nhan

Cach chay:
    python -I parse_ads.py <thu_muc_tai_ve> <thu_muc_ra>
"""
import html
import json
import re
import sys
from datetime import datetime
from pathlib import Path

PRE = re.compile(r"<pre>(.*?)</pre>", re.S | re.I)
HEADER = re.compile(r"\n(\d{4}-\d{2}-\d{2})\s+((?:[^\n:]+\n?){1,4}?):\s+Amendment\s+39-", re.S)
RANGE = re.compile(r"(?<![\w-])([A-Z0-9]*[A-Z-])?(\d+)\s+(?:through|thru)\s+([A-Z0-9]*[A-Z-])?(\d+)")
OPEN = re.compile(r"(?<![\w-])([A-Z0-9]*[A-Z-])?(\d+)\s+and\s+(?:subsequent|later)")
MODEL = re.compile(r"Models?\s+([A-Z0-9][A-Z0-9-]*[A-Z0-9])")
JASC = re.compile(r"Code[,:]?\s+(\d{2,4})[,:;]?\s+(.+?)\.(?:\s|$)", re.S)
REPLACES = re.compile(r"(?:replaces|supersedes)\s+AD\s+(\d{4}-\d{2}-\d{2})", re.I)
DATE = re.compile(r"([A-Z][a-z]+ \d{1,2}, \d{4})")
QUERY_TEMPLATE = ("Our {mfr} Model {model} has serial number {serial}. Which airworthiness "
                  "directive applies to its {subject} and what does it require?")


def squash(s):
    s = re.sub(r"\s+", " ", s).strip()
    return re.sub(r"(?<=[A-Z0-9])- (?=[A-Z0-9])", "-", s)


def section(text, title):
    """Lay noi dung muc '(x) Title' den muc tiep theo, khong phu thuoc chu cai cua muc."""
    m = re.search(r"\n\s*\(\s*[a-z]\s*\)\s*" + title + r"\s*\n(.*?)(?=\n\s*\(\s*[a-z]\s*\)\s*[A-Z][^\n]{0,60}\n|\Z)",
                  text, re.S)
    return squash(m.group(1)) if m else ""


def part_serial(app, pos):
    """Dai serial dung sau 'part number' hoac 'P/N' la serial cua linh kien, khong phai cua may bay."""
    return bool(re.search(r"(P/ ?N|part number)", app[max(0, pos - 120):pos], re.I))


def parse_ranges(app):
    out = []
    for m in RANGE.finditer(app):
        p1, a, p2, b = m.group(1) or "", m.group(2), m.group(3) or "", m.group(4)
        if p1 in ("", "-") and p2 not in ("", "-"):
            continue
        if p1 == "-" or (p2 and p2 != p1):
            continue
        lo, hi = int(a), int(b)
        if lo <= hi and len(a) == len(b) and not part_serial(app, m.start()):
            out.append({"prefix": p1, "lo": lo, "hi": hi, "width": len(a), "start": m.start()})
    for m in OPEN.finditer(app):
        p1 = m.group(1) or ""
        if p1 != "-" and not part_serial(app, m.start()):
            out.append({"prefix": p1, "lo": int(m.group(2)), "hi": 10 ** 12,
                        "width": len(m.group(2)), "start": m.start()})
    return out


def parse_ad(path, meta):
    raw = path.read_text(encoding="utf-8", errors="replace")
    pre = PRE.search(raw)
    text = html.unescape(pre.group(1) if pre else raw)
    text = re.sub(r"\[\[Page \d+\]\]", "", text)
    h = HEADER.search(text)
    if not h:
        return None
    body = text[h.start():]
    app = section(body, "Applicability")
    subj = section(body, "Subject")
    affected = section(body, "Affected ADs") + " " + section(body, "Effective Date")
    eff = DATE.search(section(body, "Effective Date"))
    jm = JASC.search(subj)
    if not app or not jm or not eff:
        return None
    return {
        "doc_id": h.group(1), "document_number": meta["document_number"],
        "manufacturer": squash(h.group(2)),
        "publication_date": meta["publication_date"],
        "effective_date": datetime.strptime(eff.group(1), "%B %d, %Y").strftime("%Y-%m-%d"),
        "replaces": sorted(set(REPLACES.findall(affected))),
        "jasc": jm.group(1), "subject": squash(jm.group(2)),
        "applicability": app,
        "all_serials": bool(re.search(r"all serial numbers", app, re.I)),
        "sb_scope": bool(re.search(r"(identified|listed|specified) in .{0,80}(Bulletin|Service)", app, re.I)),
        "ranges": parse_ranges(app),
        "text": squash(body)[:6000],
    }


def in_ranges(prefix, n, ranges):
    return any(r["prefix"] == prefix and r["lo"] <= n <= r["hi"] for r in ranges)


def model_near(app, pos):
    found = MODEL.findall(app[max(0, pos - 250):pos])
    if found:
        return found[-1]
    found = MODEL.findall(app)
    return found[0] if found else None


def mentions_model(ad, model):
    """AD co nhac dung model nay trong Applicability khong (khong tinh model dai hon, vd 206L-4 khac 206L)."""
    return bool(re.search(r"(?<![\w-])" + re.escape(model) + r"(?![\w-])", ad["applicability"]))


def scope_known(ad):
    return bool(ad["ranges"]) and not ad["all_serials"] and not ad["sb_scope"]


def make_questions(ads):
    by_key = {}
    for ad in ads:
        by_key.setdefault(ad["jasc"], []).append(ad)
    questions, seen = [], set()
    for group in by_key.values():
        if len(group) < 2:
            continue
        for a in group:
            if not scope_known(a):
                continue
            for r in a["ranges"]:
                if r["hi"] >= 10 ** 12:
                    continue
                n = (r["lo"] + r["hi"]) // 2
                serial = f"{r['prefix']}{str(n).zfill(r['width'])}"
                model = model_near(a["applicability"], r["start"])
                if not model:
                    continue
                correct, wrong = [], []
                for b in group:
                    if not mentions_model(b, model):
                        continue
                    same_prefix = any(x["prefix"] == r["prefix"] for x in b["ranges"])
                    if b["all_serials"]:
                        correct.append(b["doc_id"])
                    elif scope_known(b) and in_ranges(r["prefix"], n, b["ranges"]):
                        correct.append(b["doc_id"])
                    elif scope_known(b) and same_prefix:
                        wrong.append(b["doc_id"])
                if not wrong or (a["doc_id"], serial) in seen:
                    continue
                seen.add((a["doc_id"], serial))
                mfr = a["manufacturer"].split(" (")[0].split(":")[0]
                newest_correct = max(x["effective_date"] for x in group if x["doc_id"] in correct)
                newest_wrong = max(x["effective_date"] for x in group if x["doc_id"] in wrong)
                questions.append({
                    "qid": f"faa-{len(questions) + 1}", "qtype": "Q3", "change_type": "scoped",
                    "jasc": a["jasc"], "serial": serial, "source_ad": a["doc_id"],
                    "query": QUERY_TEMPLATE.format(mfr=mfr, model=model, serial=serial,
                                                   subject=a["subject"].lower()),
                    "correct": sorted(set(correct)), "wrong": sorted(set(wrong)),
                    "correct_is_newer": newest_correct > newest_wrong,
                })
    return questions


def main(src, out):
    src, out = Path(src), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    meta = {json.loads(l)["document_number"]: json.loads(l) for l in open(src / "meta.jsonl", encoding="utf-8")}
    ads, skipped = {}, 0
    for path in sorted((src / "html").glob("*.htm")):
        ad = parse_ad(path, meta[path.stem])
        if ad is None:
            skipped += 1
            continue
        ads[ad["doc_id"]] = ad
    ads = list(ads.values())
    replaced = {r for ad in ads for r in ad["replaces"]}
    for ad in ads:
        ad["superseded"] = ad["doc_id"] in replaced
    questions = make_questions(ads)
    with open(out / "faa_corpus.jsonl", "w", encoding="utf-8") as f:
        for ad in ads:
            f.write(json.dumps(ad, ensure_ascii=False) + "\n")
    with open(out / "faa_questions.jsonl", "w", encoding="utf-8") as f:
        for q in questions:
            f.write(json.dumps(q, ensure_ascii=False) + "\n")
    known = sum(scope_known(a) for a in ads)
    print(f"{len(ads)} AD doc duoc, bo qua {skipped}. Pham vi ro theo serial: {known}. "
          f"AD bi thay the trong tap: {sum(a['superseded'] for a in ads)}")
    print(f"{len(questions)} cau hoi, AD dung moi hon AD sai: {sum(q['correct_is_newer'] for q in questions)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv[1], sys.argv[2])
