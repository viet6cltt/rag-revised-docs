"""Tao notebook Kaggle chay BM25, BGE-M3 va TimelyRAG tren bo cau hoi UR5e va FAA AD.

Notebook nhung san code va file cau hoi (khong co noi dung manual).
Manual duoc tai tu trang cua Universal Robots ngay tren Kaggle va kiem tra sha256.
Du lieu FAA AD (public domain) lay tu dataset Kaggle faa-ad-benchmark.
Cuoi notebook cho Qwen2.5-7B-Instruct doc top 5 roi tra loi (run_llm.py).

Cach chay:
    python -I make_notebook.py <thu_muc_benchmark> <file_notebook_ra.ipynb>
"""
import base64
import gzip
import json
import sys
from pathlib import Path

FILES = ["build_corpus.py", "run_all.py", "questions_ur5e.jsonl", "ecn_synthetic.jsonl", "manuals.json",
         "faa/run_faa.py", "run_llm.py", "answers_ur5e.json",
         "faa/run_faa_v2.py", "faa/faa_questions_v2.jsonl", "faa/v2_patch.json"]
FAA_GLOB = "/kaggle/input/**/faa_corpus.jsonl"


def code(src):
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": src}


def md(src):
    return {"cell_type": "markdown", "metadata": {}, "source": src}


def main(bench_dir, out_path):
    bench = Path(bench_dir)
    payload = {name: base64.b64encode(gzip.compress((bench / name).read_bytes())).decode() for name in FILES}
    cells = [
        md("# Benchmark UR5e: BM25, BGE-M3, TimelyRAG\n\n"
           "Chạy các phương pháp có sẵn trên bộ câu hỏi về manual UR5e: kiểu 1 (đính chính) "
           "và kiểu 2 (ECN tổng hợp, chỉ áp dụng cho một dải serial)."),
        code("!nvidia-smi -L\n"
             "!pip install -q rank_bm25 FlagEmbedding pypdfium2 bitsandbytes"),
        code("!git clone -q https://github.com/kaist-dmlab/TimelyRAG.git /kaggle/working/TimelyRAG\n"
             "!cd /kaggle/working/TimelyRAG && git checkout -q 5213a0c && git log -1 --format='%h %ci %s'"),
        code("import base64, gzip, os\n"
             "os.makedirs('/kaggle/working/bench/faa', exist_ok=True)\n"
             f"FILES = {json.dumps(payload)}\n"
             "for name, b64 in FILES.items():\n"
             "    with open(f'/kaggle/working/bench/{name}', 'wb') as f:\n"
             "        f.write(gzip.decompress(base64.b64decode(b64)))\n"
             "print(sorted(os.listdir('/kaggle/working/bench')))"),
        code("import hashlib, json, urllib.request\n"
             "os.makedirs('/kaggle/tmp/manuals', exist_ok=True)\n"
             "manuals = json.load(open('/kaggle/working/bench/manuals.json'))\n"
             "for ver, m in manuals.items():\n"
             "    path = f'/kaggle/tmp/manuals/ur5e_sw{ver}.pdf'\n"
             "    urllib.request.urlretrieve(m['url'], path)\n"
             "    h = hashlib.sha256(open(path, 'rb').read()).hexdigest()\n"
             "    assert h == m['sha256'], f'{ver}: sai sha256'\n"
             "    print(ver, 'ok', os.path.getsize(path))"),
        code("!cd /kaggle/working/bench && python build_corpus.py /kaggle/tmp/manuals /kaggle/tmp/corpus.jsonl"),
        code("!cd /kaggle/working/bench && python run_all.py --corpus /kaggle/tmp/corpus.jsonl "
             "--ecn ecn_synthetic.jsonl --questions questions_ur5e.jsonl --manuals manuals.json "
             "--out /kaggle/working/results_ur5e.json --dense --timely /kaggle/working/TimelyRAG"),
        code("# Corpus FAA ban 2: cung van ban voi dataset, cap nhat danh sach AD bi thay the\n"
             "import glob\n"
             "patch = json.load(open('/kaggle/working/bench/faa/v2_patch.json'))\n"
             f"src = (glob.glob('{FAA_GLOB}', recursive=True) or ['?'])[0]\n"
             "with open(src, encoding='utf-8') as f, open('/kaggle/tmp/faa_v2.jsonl', 'w', encoding='utf-8') as g:\n"
             "    for line in f:\n"
             "        d = json.loads(line)\n"
             "        if d['doc_id'] not in patch['drop']:\n"
             "            d['superseded'] = d['doc_id'] in patch['superseded']\n"
             "            g.write(json.dumps(d, ensure_ascii=False) + '\\n')"),
        code("!cd /kaggle/working/bench/faa && python run_faa_v2.py --corpus /kaggle/tmp/faa_v2.jsonl "
             "--questions faa_questions_v2.jsonl --out /kaggle/working/results_faa_v2.json "
             "--dense --timely /kaggle/working/TimelyRAG"),
        code("!cd /kaggle/working/bench && python run_llm.py --task ur5e --corpus /kaggle/tmp/corpus.jsonl "
             "--ecn ecn_synthetic.jsonl --manuals manuals.json --answers answers_ur5e.json "
             "--questions questions_ur5e.jsonl --results /kaggle/working/results_ur5e.json "
             "--out /kaggle/tmp/llm_ur5e.jsonl && cp /kaggle/tmp/llm_ur5e.graded.json /kaggle/working/"),
        code("!cd /kaggle/working/bench && python run_llm.py --task faa --corpus /kaggle/tmp/faa_v2.jsonl "
             "--questions faa/faa_questions_v2.jsonl --results /kaggle/working/results_faa_v2.json "
             "--out /kaggle/tmp/llm_faa.jsonl && cp /kaggle/tmp/llm_faa.graded.json /kaggle/working/"),
        code("# Xoa ban sao repo de output gon, giu lai file ket qua\n"
             "!rm -rf /kaggle/working/TimelyRAG /kaggle/working/test\n"
             "!ls -la /kaggle/working"),
    ]
    nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python",
                                                      "name": "python3"}},
          "nbformat": 4, "nbformat_minor": 5}
    for i, c in enumerate(nb["cells"]):
        c["id"] = f"cell{i}"
    Path(out_path).write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Da tao {out_path}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
