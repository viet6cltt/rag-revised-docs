# RAG cho tài liệu sản xuất có sửa đổi

Mã nguồn và dữ liệu của đề tài môn Dự án Công nghệ (INT3132), Trường Đại học Công nghệ, ĐHQGHN.

Đề tài xét bài toán phạm vi áp dụng theo dải số serial: một tài liệu sửa đổi có áp dụng cho chiếc máy đang được hỏi hay không. Thí nghiệm dùng hai bộ dữ liệu là manual robot UR5e kèm bốn ECN tự soạn, và chỉ thị đủ điều kiện bay (AD) của FAA.

## Cấu trúc

- `code/manual-diff/`: so sánh các bản manual UR5e để tìm thông số thay đổi.
- `code/timelyrag-kaggle/`: chạy lại TimelyRAG trên Kaggle, kèm log kết quả.
- `code/benchmark/`: bộ câu hỏi UR5e, ECN tự soạn, các cách truy xuất (BM25, BGE-M3, TimelyRAG) và bộ lọc phạm vi.
- `code/benchmark/faa/`: tải và xử lý FAA AD, tạo 71 cặp câu hỏi, thí nghiệm với Qwen2.5-7B và Qwen2.5-32B, quy trình lọc phạm vi.
- `code/benchmark/results/`: kết quả đã lưu. Các bảng trong báo cáo đều tính lại được từ thư mục này.
- `bao-cao/`: báo cáo và slide cuối kỳ (PDF).

## Dữ liệu

- Manual UR5e có bản quyền nên không có trong repo. `code/benchmark/manuals.json` ghi đường dẫn tải và mã SHA-256 của sáu bản. `build_corpus.py` tách từng trang thành kho tài liệu.
- FAA AD thuộc phạm vi công cộng, được tải từ Federal Register và GovInfo bằng `faa/fetch_ads.py`. Kho đã xử lý và bộ câu hỏi nằm ở `faa/faa_corpus_v2.jsonl` và `faa/faa_questions_v2.jsonl`.
- Bốn ECN trong `ecn_synthetic.jsonl` là dữ liệu tự soạn, không phải thông báo thật của hãng.

## Chạy lại

Thí nghiệm truy xuất trên UR5e chạy trên Kaggle, notebook nằm trong `code/benchmark/kaggle-kernel/`. Thí nghiệm với LLM trên FAA chạy bằng vLLM trên GPU A100 (`faa/run_applicability.py`, `faa/run_pipeline.py`), sau đó phân tích bằng `faa/analyze_applicability.py` và `faa/analyze_pipeline.py`. Cách chạy từng script được ghi ở đầu file.
