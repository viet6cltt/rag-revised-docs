"""Tai FAA Airworthiness Directive (AD) cua mot so hang may bay nho va dong co.

- Danh sach AD lay tu API cua Federal Register (khong can key).
- Van ban day du lay tu GovInfo, vi trang full text cua federalregister.gov chan truy cap tu dong.
Van ban FAA AD thuoc pham vi cong cong (public domain).

Cach chay:
    python -I fetch_ads.py <thu_muc_ra>
Ket qua: <thu_muc_ra>/meta.jsonl va <thu_muc_ra>/html/<document_number>.htm
"""
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

TERMS = ["Piper", "Textron", "Cessna", "Beechcraft", "Lycoming", "Continental",
         "Cirrus", "Mooney", "Pilatus", "Robinson",
         "Bell", "Airbus Helicopters", "Sikorsky", "MD Helicopters", "Leonardo", "AgustaWestland",
         "Daher", "Viking", "Diamond", "Quest", "Air Tractor", "Embraer", "Hartzell", "McCauley",
         "Gulfstream", "Learjet", "Hawker", "Tecnam", "Honeywell", "Pratt"]
API = "https://www.federalregister.gov/api/v1/documents.json"
FIELDS = ["document_number", "title", "publication_date", "effective_on", "action"]
UA = {"User-Agent": "research-benchmark-script/1.0"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def list_docs(term):
    params = [("conditions[agencies][]", "federal-aviation-administration"),
              ("conditions[type][]", "RULE"),
              ("conditions[term]", f"Airworthiness Directives {term}"),
              ("conditions[publication_date][gte]", "2010-01-01"),
              ("per_page", "500"), ("order", "newest")] + [("fields[]", f) for f in FIELDS]
    url = API + "?" + urllib.parse.urlencode(params)
    out = []
    while url:
        data = json.loads(get(url))
        out.extend(data.get("results", []))
        url = data.get("next_page_url")
        time.sleep(0.5)
    return out


def main(out_dir):
    out = Path(out_dir)
    (out / "html").mkdir(parents=True, exist_ok=True)
    docs = {}
    for term in TERMS:
        for d in list_docs(term):
            if (d.get("title") or "").startswith("Airworthiness Directives;") and (d.get("action") or "").startswith("Final rule"):
                docs[d["document_number"]] = d
        print(f"{term}: tong {len(docs)} AD")
    with open(out / "meta.jsonl", "w", encoding="utf-8") as f:
        for d in docs.values():
            f.write(json.dumps(d) + "\n")
    for i, d in enumerate(docs.values(), 1):
        path = out / "html" / f"{d['document_number']}.htm"
        if path.exists():
            continue
        url = f"https://www.govinfo.gov/content/pkg/FR-{d['publication_date']}/html/{d['document_number']}.htm"
        try:
            path.write_bytes(get(url))
        except Exception as e:
            print(f"loi {d['document_number']}: {e}")
        time.sleep(0.4)
        if i % 100 == 0:
            print(f"da tai {i}/{len(docs)}")
    print("xong")


if __name__ == "__main__":
    main(sys.argv[1])
