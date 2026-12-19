"""Gop summary.json cua cac mo hinh trong mot thu muc thanh mot bang (SUMMARY.md).

Cach chay:
    python summarize_all.py out
"""
import json
import sys
from pathlib import Path


def main(root):
    root = Path(root)
    runs = sorted(p.parent for p in root.glob("*/summary.json") if p.parent.name != "dry")
    if not runs:
        print("khong thay summary.json nao")
        return 1
    lines = ["# Ket qua thi nghiem pham vi ap dung (71 cap FAA)", "",
             "Cap dung ca hai = tra loi dung ca cau trong dai va cau ngoai dai. "
             "Cap 'ap dung' ca hai = noi AD ap dung cho ca hai serial (loi ap dung qua rong).", ""]
    conds = None
    data = {}
    for run in runs:
        s = json.loads((run / "summary.json").read_text(encoding="utf-8"))
        name = run.name + (" (thinking)" if s["meta"]["thinking"] else "")
        data[name] = s["summary"]
        conds = conds or list(s["summary"])
    lines += ["## Cap dung ca hai / 71", "", "| Dieu kien | " + " | ".join(data) + " |",
              "|---|" + "---|" * len(data)]
    for c in conds:
        lines.append(f"| {c} | " + " | ".join(
            f"{d[c]['cap_dung_ca_hai']}" if c in d else "-" for d in data.values()) + " |")
    lines += ["", "## Ngoai dai tra loi dung / 71 (trong dai dung / 71)", "",
              "| Dieu kien | " + " | ".join(data) + " |", "|---|" + "---|" * len(data)]
    for c in conds:
        lines.append(f"| {c} | " + " | ".join(
            f"{d[c]['ngoai_dai_dung']} ({d[c]['trong_dai_dung']})" if c in d else "-" for d in data.values()) + " |")
    lines += ["", "## Chi tiet", ""]
    for name, d in data.items():
        lines.append(f"### {name}")
        for c, r in d.items():
            extra = {k: v for k, v in r.items() if "[" in k or k.startswith(("trich", "dung_khi", "loi", "khong"))}
            lines.append(f"- {c}: {json.dumps(extra, ensure_ascii=False)}")
        lines.append("")
    text = "\n".join(lines)
    (root / "SUMMARY.md").write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "out"))
