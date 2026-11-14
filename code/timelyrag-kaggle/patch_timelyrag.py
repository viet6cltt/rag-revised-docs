"""Sửa 3 lỗi của repo kaist-dmlab/TimelyRAG (commit 5213a0c) để chạy được.

1. config.py trỏ tới thư mục datasets, nhưng datasets.zip giải nén ra thư mục gốc. Script giải nén vào datasets.
2. config.py ghi tên file của miền đại học là 'yonsei', còn file trong zip tên 'university'. Script đổi tên trong config.
3. pipeline.py dùng import tương đối với metrics trong khi được chạy như module cấp cao nhất. Script đổi sang import tuyệt đối.

Cách dùng: python patch_timelyrag.py <đường dẫn repo>
"""
import pathlib
import sys
import zipfile


def patch(repo: pathlib.Path) -> None:
    data_dir = repo / "datasets"
    data_dir.mkdir(exist_ok=True)
    with zipfile.ZipFile(repo / "datasets.zip") as zf:
        for name in zf.namelist():
            if name.startswith("__MACOSX") or not name.endswith(".jsonl"):
                continue
            (data_dir / pathlib.Path(name).name).write_bytes(zf.read(name))

    cfg = repo / "config.py"
    cfg.write_text(
        cfg.read_text(encoding="utf-8").replace(
            "timelyrag_yonsei_dataset_v2", "timelyrag_university_dataset_v2"
        ),
        encoding="utf-8",
    )

    pipe = repo / "pipeline.py"
    pipe.write_text(
        pipe.read_text(encoding="utf-8").replace("from .metrics", "from metrics"),
        encoding="utf-8",
    )

    found = sorted(p.name for p in data_dir.glob("*.jsonl"))
    print("Đã giải nén:", found)
    if len(found) != 4:
        raise SystemExit("Thiếu file dữ liệu, kiểm tra lại datasets.zip")


if __name__ == "__main__":
    patch(pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "."))
