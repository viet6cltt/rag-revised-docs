"""Tach tung trang cua cac manual UR5e thanh kho tai lieu JSONL.

Moi dong: {"doc_id": "5.24:p40", "version": "5.24", "page": 40, "text": "..."}
So trang la so thu tu trang trong file PDF (bat dau tu 1).

Cach chay:
    python -I build_corpus.py <thu_muc_manual> <file_ra.jsonl>
Ten file manual phai co dang ur5e_sw<phien_ban>.pdf.
"""
import json
import re
import sys
from pathlib import Path

import pypdfium2

NAME = re.compile(r"ur5e_sw(\d+\.\d+)\.pdf$", re.IGNORECASE)
JUNK = re.compile(r"[�￾   ]")


def clean(text):
    text = JUNK.sub(" ", text)
    return re.sub(r"[ \t]+", " ", text).strip()


def main(src_dir, out_path):
    files = sorted(
        (f for f in Path(src_dir).iterdir() if NAME.search(f.name)),
        key=lambda f: tuple(int(x) for x in NAME.search(f.name).group(1).split(".")),
    )
    count = 0
    with open(out_path, "w", encoding="utf-8") as out:
        for f in files:
            version = NAME.search(f.name).group(1)
            doc = pypdfium2.PdfDocument(str(f))
            for i in range(len(doc)):
                text = clean(doc[i].get_textpage().get_text_range())
                if not text:
                    continue
                rec = {"doc_id": f"{version}:p{i + 1}", "version": version, "page": i + 1, "text": text}
                out.write(json.dumps(rec, ensure_ascii=False) + "\n")
                count += 1
            print(f"{f.name}: {len(doc)} trang")
    print(f"Tong {count} trang co chu -> {out_path}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
