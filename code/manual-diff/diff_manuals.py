"""So khác biệt giữa hai phiên bản manual PDF ở mức mục (section).

Cách làm:
1. Trích văn bản từng trang ở chế độ giữ bố cục để không mất khoảng trắng.
2. Tách mục theo dòng tiêu đề đánh số kiểu "4.2. Tên mục".
3. Ghép các mục trùng tên giữa hai phiên bản, đo độ giống nhau.
4. Ghi ra JSONL các mục bị sửa một phần (không giống hệt, cũng không khác hoàn toàn).

Cách dùng:
    python -I diff_manuals.py <bản cũ.pdf> <tên bản cũ> <bản mới.pdf> <tên bản mới> <file kết quả.jsonl>
"""
import difflib
import json
import re
import sys

import pypdf

HEADING = re.compile(r"^(\d+(?:\.\d+)+)\.?\s+([A-Z][^\n]{2,80})$")
NOISE = re.compile(r"(User\s*Manual\s+\d+\s+UR5e|Copyright.*reserved\.?)", re.IGNORECASE)
MIN_RATIO = 0.55
MAX_RATIO = 0.985
MIN_CHARS = 200


def page_lines(pdf_path: str):
    reader = pypdf.PdfReader(pdf_path)
    for page_no, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text(extraction_mode="layout")
        except Exception:  # trang lỗi định dạng thì bỏ qua, ghi nhận để không mất dấu
            print(f"Bỏ qua trang {page_no} của {pdf_path}", file=sys.stderr)
            continue
        for raw in text.splitlines():
            line = re.sub(r"\s+", " ", raw.replace("\xa0", " ")).strip()
            if line and not NOISE.search(line):
                yield page_no, line


def split_sections(pdf_path: str) -> dict:
    sections = {}
    current = None
    for page_no, line in page_lines(pdf_path):
        m = HEADING.match(line)
        if m:
            key = m.group(2).strip().lower()
            current = {"number": m.group(1), "title": m.group(2).strip(), "page": page_no, "lines": []}
            # Nếu một tiêu đề lặp lại (mục lục, đầu trang), giữ bản có nhiều nội dung hơn
            sections.setdefault(key, []).append(current)
            continue
        if current is not None:
            current["lines"].append(line)
    best = {}
    for key, candidates in sections.items():
        chosen = max(candidates, key=lambda s: len(s["lines"]))
        chosen["text"] = " ".join(chosen.pop("lines"))
        for other in candidates:
            other.pop("lines", None)
        best[key] = chosen
    return best


def squash(text: str) -> str:
    """Bỏ khoảng trắng, dấu câu và chữ hoa, vì trích PDF làm khoảng trắng giữa các từ không ổn định."""
    return re.sub(r"[^a-z0-9]", "", text.lower())


def changed_sentences(old: str, new: str):
    split = re.compile(r"(?<=[.!?])\s+")
    old_s, new_s = split.split(old), split.split(new)
    old_k, new_k = [squash(s) for s in old_s], [squash(s) for s in new_s]
    removed, added = [], []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old_k, new_k, autojunk=False).get_opcodes():
        if op in ("replace", "delete"):
            removed.extend(old_s[i1:i2])
        if op in ("replace", "insert"):
            added.extend(new_s[j1:j2])
    return removed, added


def main(old_pdf, old_ver, new_pdf, new_ver, out_path):
    old_secs, new_secs = split_sections(old_pdf), split_sections(new_pdf)
    common = sorted(set(old_secs) & set(new_secs))
    stats = {"old_sections": len(old_secs), "new_sections": len(new_secs), "common": len(common),
             "identical": 0, "partial": 0, "rewritten": 0, "too_short": 0}
    with open(out_path, "w", encoding="utf-8") as out:
        for key in common:
            o, n = old_secs[key], new_secs[key]
            if max(len(o["text"]), len(n["text"])) < MIN_CHARS:
                stats["too_short"] += 1
                continue
            ratio = difflib.SequenceMatcher(None, squash(o["text"]), squash(n["text"]), autojunk=False).ratio()
            if ratio >= MAX_RATIO:
                stats["identical"] += 1
                continue
            if ratio < MIN_RATIO:
                stats["rewritten"] += 1
                continue
            stats["partial"] += 1
            removed, added = changed_sentences(o["text"], n["text"])
            out.write(json.dumps({
                "title": o["title"], "ratio": round(ratio, 3),
                old_ver: {"number": o["number"], "page": o["page"]},
                new_ver: {"number": n["number"], "page": n["page"]},
                "removed": removed, "added": added,
            }, ensure_ascii=False) + "\n")
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    if len(sys.argv) != 6:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
