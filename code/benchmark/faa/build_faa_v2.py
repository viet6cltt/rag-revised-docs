"""Dung bo cau hoi FAA ban 2 (thay cho make_questions trong parse_ads.py, ban do co nhan sai).

Khac ban 1:
- Chi nhan AD ma muc Applicability doc duoc TRON VEN: danh sach model + danh sach serial, khong kem dieu kien
  (part number, Service Bulletin, "except", "equipped with"...). Con chu so nao chua doc thi loai.
- Dai serial gan voi tung model, khong tron giua cac model trong cung mot AD.
- AD bi thay the duoc tim tren toan bo van ban tai ve, ke ca AD parser khong doc duoc.

Hai loai cau:
- applies: hoi AD ve mot loi cu the co ap dung cho serial S khong. Moi AD co 1 serial trong dai va
  1 serial ngoai dai, nen so cau yes/no bang nhau.
- which  : hai AD con hieu luc, cung ma JASC, cung model; serial thuoc AD nay nhung khong thuoc AD kia.

Cach chay:
    python -I build_faa_v2.py <thu_muc_tai_ve> <thu_muc_ra>
"""
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parse_ads import HEADER, parse_ad, section  # noqa: E402

SEED = 20261130
MAX_PER_MFR = 12
OPEN_END = 10 ** 12
SN = r"(?:[A-Z0-9]*[A-Z-])?\d+"
SN_WORD = r"(?:(?:manufacturer )?serial (?:numbers?|nos\.?)|S/ ?Ns?|MSNs?)(?: ?\((?:S/ ?Ns?|MSNs?)\))?:?"
SN_TAG = r"(?:(?:S/ ?Ns?|MSNs?) )?"
SN_ITEM = rf"{SN_TAG}{SN}(?:,? (?:through|thru|to) {SN_TAG}{SN}(?:,? inclusive)?| and (?:subsequent|larger|later|higher|greater))?"
SN_LIST = rf"{SN_ITEM}(?:(?:,? and |; and |, |; ){SN_ITEM})*"
MODEL = r"[A-Z0-9][A-Z0-9/-]*(?: II| I)?(?: \([A-Z0-9 ]{1,12}\))?"
MODELS = rf"{MODEL}(?:(?:,? and |, ){MODEL})*"
NOUN = r"(?: (?:airplanes?|helicopters?|rotorcraft))?"
ITEM = re.compile(rf"Models? (?P<models>{MODELS}){NOUN}(?:,? certificated in any category)?[,;:]?"
                  rf"(?: having| with)? (?P<word>{SN_WORD}) (?P<sns>{SN_LIST})(?![\w/-])")
ALL_ITEM = re.compile(rf"(?:Models? {MODELS}{NOUN}[,:]? \(?all (?:manufacturer )?"
                      rf"(?:serial numbers?|S/Ns?|MSNs?)\)?|All Models? {MODELS})", re.I)
BAD = re.compile(r"\b(except|equipped|install|incorporat|part number|P/N|modif|convert|if |where|bulletin|engine|unless|"
                 r"configur|includ|group|table|without|not |embodied|kit|STC|previously affected|new to this)", re.I)
REPL = re.compile(r"(?:replac|supersed)\w*\s+(?:Airworthiness\s+Directive\s+)?\(?(?:AD)?\)?\s*"
                  r"(\d{4}-\d{2}-\d{2})", re.I)
TOPIC_PATTERNS = (
    r"describes? the unsafe condition (?:on an aviation product )?as:? (.+?)\.(?:\s|$)",
    r"defines the unsafe condition as:? (?:an? )?(.+?)\.(?:\s|$)",
    r"prompted by (.+?)\.(?:\s|$)",
)


def sn_parts(s):
    m = re.fullmatch(r"([A-Z0-9]*[A-Z-])?(\d+)", s)
    return (m.group(1) or ""), int(m.group(2)), len(m.group(2))


def read_range(item):
    """Mot muc serial -> (prefix, lo, hi, width), hoac None neu khong doc chac chan (vd go sai "92006 through 920084")."""
    toks = re.findall(SN, re.sub(r"(?:S/ ?Ns?|MSNs?) ", "", item))
    p1, a, w1 = sn_parts(toks[0])
    if re.search(r"subsequent|larger|later|higher|greater", item):
        return p1, a, OPEN_END, w1
    if len(toks) == 1:
        return p1, a, a, w1
    p2, b, w2 = sn_parts(toks[1])
    zero_pad = toks[0].startswith("0") or toks[1].startswith("0")
    if p1 != p2 or b < a or (w1 != w2 and (zero_pad or w1 >= 4)):
        return None
    return p1, a, b, (w1 if w1 == w2 else 0)


def read_sns(text):
    out = [read_range(it.group(0)) for it in re.finditer(SN_ITEM, text)]
    return None if None in out else out


def strict_scope(app):
    """({model: [(prefix, lo, hi, width)]}, model dung chung dai) neu doc duoc tron ven, nguoc lai None.

    Model dung chung dai (vd "EMB-500 and EMB-505, serial numbers ...") thi khong biet serial nao cua model nao,
    nen khong dung de dat cau hoi.
    """
    app = re.split(r"\bNotes? (?:\d+ )?to paragraph", app)[0]
    app = re.sub(r"\(type certificate [^)]*\)", "", app, flags=re.I)
    if BAD.search(app):
        return None
    scope, shared = {}, set()
    for m in ITEM.finditer(app):
        rs = read_sns(m.group("sns"))
        if not rs:
            return None
        models = re.split(r",? and |, ", m.group("models"))
        for model in models:
            model = re.sub(r" \(.*\)", "", model).strip()
            scope.setdefault(model, []).extend(rs)
            if len(models) > 1:
                shared.add(model)
    rest = ALL_ITEM.sub(" ", ITEM.sub(" ", app))
    rest = re.sub(r"\(\w{1,2}\)", " ", rest)
    if not scope or re.search(r"\d|through|thru|subsequent|larger|later|higher|"
                                  r"greater|up to|prior|before|after|above|below", rest):
        return None
    all_models = " ".join(m.group(0) for m in ALL_ITEM.finditer(app))
    if any(re.search(r"(?<![\w/-])" + re.escape(k) + r"(?![\w/-])", all_models) for k in scope):
        return None
    return scope, shared


def topic(body):
    u = section(body, "Unsafe Condition") or section(body, "Reason")
    for pat in TOPIC_PATTERNS:
        m = re.search(pat, u)
        if not m or "mandatory continuing" in m.group(1):
            continue
        t = m.group(1).strip()
        if re.search(r"\b(Inc|Ltd|Corp|No)$", t) or "might also be subject" in t:
            continue
        if 25 <= len(t) <= 260 and "AD " not in t and not re.search(r"\bS/N|serial", t):
            return t
    return None


def inside(p, n, rs):
    return any(p == q and lo <= n <= hi for q, lo, hi, _ in rs)


def fmt(p, n, w):
    return f"{p}{str(n).zfill(w)}"


def mentions(ad, model):
    return re.search(r"(?<![\w/-])" + re.escape(model) + r"(?![\w/-])", ad["applicability"]) is not None


def out_candidates(model, rs, others):
    """Serial cua cung model co trong AD khac (chac chan ton tai) nhung ngoai dai cua AD dang xet."""
    prefixes = {q for q, *_ in rs}
    lengths = {len(str(x)) for _, lo, hi, _ in rs for x in (lo, hi) if x < OPEN_END}  # tranh serial go sai, vd 92006
    cand = []
    for b in others:
        for p, lo, hi, w in b["scope"][model]:
            if hi < OPEN_END and p in prefixes:
                cand += [(p, n, w) for n in (lo, (lo + hi) // 2, hi)
                         if len(str(n)) in lengths and not inside(p, n, rs)]
    return sorted(set(cand))


def pick_out(model, rs, others, rng):
    cand = out_candidates(model, rs, others)
    if cand:
        return fmt(*rng.choice(cand)), "trong AD khac"
    if any(r[2] >= OPEN_END for r in rs):
        return None, None
    p, _, hi, w = max(rs, key=lambda r: r[2])
    n = hi + rng.randint(2, 20)
    if n <= 0 or inside(p, n, rs) or (w and len(str(n)) > w):
        return None, None
    return fmt(p, n, w), "sat ngoai dai"


def pick_in(rs, rng):
    big = [r for r in rs if r[1] < r[2] < OPEN_END] or rs
    p, lo, hi, w = rng.choice(big)
    if hi >= OPEN_END:
        n = lo + rng.randint(2, 20)
    elif hi - lo > 2000:  # serial ma hoa theo nam: chon sat hai dau cho chac co that
        n = rng.choice([lo + rng.randint(1, 15), hi - rng.randint(1, 15)])
    else:
        n = rng.randint(lo, hi)
    return fmt(p, n, w)


def name(ad):
    return re.sub(r"^R\d ", "", re.split(r" \(|:", ad["manufacturer"])[0]).strip()


def make_applies(ads, rng):
    out, per = [], {}
    pool = [a for a in ads if a["own"] and a["topic"] and not a["superseded"]
            and a["applicability"] in a["text"]]
    rng.shuffle(pool)
    for ad in pool:
        mfr = name(ad)
        key = mfr.split()[0].lower()
        if per.get(key, 0) >= MAX_PER_MFR:
            continue
        model = rng.choice(ad["own"])
        rs = ad["scope"][model]
        rivals = [b["doc_id"] for b in ads if b is not ad and not b["superseded"] and b["jasc"] == ad["jasc"]
                  and mentions(b, model)]
        others = [b for b in ads if b is not ad and model in b["own"]]
        s_in = pick_in(rs, rng)
        s_out, src = pick_out(model, rs, others, rng)
        if not s_out:
            continue
        per[key] = per.get(key, 0) + 1
        for ans, s, why in (("yes", s_in, "trong dai"), ("no", s_out, src)):
            out.append({
                "qtype": "applies", "change_type": "scoped", "jasc": ad["jasc"], "model": model, "serial": s,
                "source_ad": ad["doc_id"], "answer": ans, "serial_source": why, "topic": ad["topic"],
                "rivals": rivals, "correct": [ad["doc_id"]], "wrong": [],
                "query": f"Our {mfr} Model {model} has serial number {s}. Does the airworthiness directive that "
                         f"addresses the following issue apply to this aircraft? Issue: {ad['topic']}."})
    return out


def which_question(a, b, model, same, rng):
    for p, lo, hi, w in a["scope"][model]:
        ns = [] if hi >= OPEN_END else [n for n in sorted({lo, (lo + hi) // 2, hi})
                                        if not inside(p, n, b["scope"][model])]
        if not ns:
            continue
        n = rng.choice(ns)
        ok = [a["doc_id"]] + [c["doc_id"] for c in same if inside(p, n, c["scope"].get(model, []))]
        bad = [b["doc_id"]] + [c["doc_id"] for c in same
                               if c["scope"].get(model) and not inside(p, n, c["scope"][model])]
        s = fmt(p, n, w)
        return {
            "qtype": "which", "change_type": "scoped", "jasc": a["jasc"], "model": model, "serial": s,
            "source_ad": a["doc_id"], "pair": sorted([a["doc_id"], b["doc_id"]]),
            "correct": sorted(ok), "wrong": sorted(bad),
            "correct_is_newer": a["effective_date"] > b["effective_date"],
            "query": f"Our {name(a)} Model {model} has serial number {s}. Which airworthiness directive applies "
                     f"to its {a['subject'].lower()} and what does it require?"}
    return None


def make_which(ads, rng):
    out, seen = [], set()
    act = [a for a in ads if a["scope"] and not a["superseded"]]
    for a in act:
        for b in act:
            if a is b or a["jasc"] != b["jasc"]:
                continue
            for model in sorted(set(a["own"]) & set(b["own"])):
                same = [c for c in ads if c["doc_id"] not in (a["doc_id"], b["doc_id"]) and not c["superseded"]
                        and c["jasc"] == a["jasc"] and mentions(c, model)]
                if any(not c["scope"] for c in same):
                    continue
                q = which_question(a, b, model, same, rng)
                if q and (q["model"], q["serial"], q["jasc"]) not in seen:
                    seen.add((q["model"], q["serial"], q["jasc"]))
                    out.append(q)
    return out


def load(src):
    meta = {json.loads(l)["document_number"]: json.loads(l) for l in open(src / "meta.jsonl", encoding="utf-8")}
    ads, replaced, n_docs = {}, {}, 0
    for path in sorted((src / "html").glob("*.htm")):
        raw = re.sub(r"\[\[Page \d+\]\]", "", path.read_text(encoding="utf-8", errors="replace"))
        raw = re.sub(r"<[^>]+>", "", raw)
        n_docs += 1
        h = HEADER.search(raw)
        for x in REPL.findall(raw):
            if h and x != h.group(1):
                replaced.setdefault(x, set()).add(path.stem)
        ad = parse_ad(path, meta[path.stem])
        if ad and h:
            ad["topic"] = topic(raw[h.start():])
            ad["scope"], ad["shared"] = strict_scope(ad["applicability"]) or (None, set())
            ad["own"] = sorted(set(ad["scope"] or ()) - ad["shared"])
            ads[ad["doc_id"]] = ad
    for ad in ads.values():
        ad["superseded"] = bool(replaced.get(ad["doc_id"], set()) - {ad["document_number"]})
    print(f"{n_docs} van ban, {len(ads)} AD, {sum(a['superseded'] for a in ads.values())} bi thay the, "
          f"{sum(bool(a['scope']) for a in ads.values())} doc tron ven pham vi serial")
    return list(ads.values())


def main(src, out):
    rng = random.Random(SEED)
    ads = load(Path(src))
    qs = make_applies(ads, rng) + make_which(ads, rng)
    for i, q in enumerate(qs, 1):
        q["qid"] = f"faa2-{i}"
    out = Path(out)
    with open(out / "faa_corpus_v2.jsonl", "w", encoding="utf-8") as f:
        for a in ads:
            f.write(json.dumps({k: v for k, v in a.items() if k not in ("ranges", "shared")}, ensure_ascii=False) + "\n")
    with open(out / "faa_questions_v2.jsonl", "w", encoding="utf-8") as f:
        for q in qs:
            f.write(json.dumps(q, ensure_ascii=False) + "\n")
    ap = [q for q in qs if q["qtype"] == "applies"]
    wh = [q for q in qs if q["qtype"] == "which"]
    print(f"applies: {len(ap)} cau ({len({q['source_ad'] for q in ap})} AD), co AD canh tranh: "
          f"{sum(bool(q['rivals']) for q in ap)}, serial ngoai dai lay tu AD khac: "
          f"{sum(q['serial_source'] == 'trong AD khac' for q in ap)}")
    print(f"which: {len(wh)} cau, AD dung moi hon: {sum(q['correct_is_newer'] for q in wh)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv[1], sys.argv[2])
