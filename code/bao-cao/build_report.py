"""Tạo file PDF báo cáo tiến độ gửi thầy hướng dẫn (kỳ 31/10 đến 14/11/2026).

Cách dùng: python build_report.py <đường dẫn file PDF đầu ra>
Cần thư viện reportlab và font Times New Roman của Windows.
"""
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

FONT_DIR = "C:/Windows/Fonts/"
pdfmetrics.registerFont(TTFont("TNR", FONT_DIR + "times.ttf"))
pdfmetrics.registerFont(TTFont("TNR-B", FONT_DIR + "timesbd.ttf"))
pdfmetrics.registerFont(TTFont("TNR-I", FONT_DIR + "timesi.ttf"))
pdfmetrics.registerFont(TTFont("TNR-BI", FONT_DIR + "timesbi.ttf"))
pdfmetrics.registerFontFamily("TNR", normal="TNR", bold="TNR-B", italic="TNR-I", boldItalic="TNR-BI")

BODY = ParagraphStyle("body", fontName="TNR", fontSize=12, leading=17, alignment=TA_JUSTIFY, spaceAfter=6)
CELL = ParagraphStyle("cell", fontName="TNR", fontSize=10.5, leading=13)
CELL_HEAD = ParagraphStyle("cellhead", parent=CELL, fontName="TNR-B")
H1 = ParagraphStyle("h1", fontName="TNR-B", fontSize=12.5, leading=17, spaceBefore=10, spaceAfter=4)
TITLE = ParagraphStyle("title", fontName="TNR-B", fontSize=15, leading=20, alignment=TA_CENTER, spaceAfter=2)
SUBTITLE = ParagraphStyle("subtitle", fontName="TNR", fontSize=12, leading=16, alignment=TA_CENTER)
CAPTION = ParagraphStyle("caption", fontName="TNR-I", fontSize=10.5, leading=13, alignment=TA_CENTER)
REF = ParagraphStyle("ref", parent=BODY, fontSize=11, leading=14.5, leftIndent=18, firstLineIndent=-18,
                     spaceAfter=3, alignment=0)
ITEM = ParagraphStyle("item", parent=BODY, leftIndent=18, firstLineIndent=-12, spaceAfter=4)


def p(text, style=BODY):
    return Paragraph(text, style)


def table(rows, widths, caption):
    # Tên bảng là dòng đầu tiên của bảng (gộp ô, không kẻ khung), nên luôn đi liền với bảng,
    # và bảng vẫn ngắt được sang trang sau với tên bảng và dòng tiêu đề lặp lại.
    caption_row = [p(caption, CAPTION)] + [""] * (len(widths) - 1)
    data = [caption_row, [p(c, CELL_HEAD) for c in rows[0]]] + [[p(c, CELL) for c in r] for r in rows[1:]]
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=2)
    t.setStyle(TableStyle([
        ("SPAN", (0, 0), (-1, 0)),
        ("GRID", (0, 1), (-1, -1), 0.5, colors.black),
        ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#E7E7E7")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
    ]))
    return [Spacer(1, 4), t, Spacer(1, 10)]


def header(s):
    s.append(p("BÁO CÁO TIẾN ĐỘ MÔN DỰ ÁN", TITLE))
    s.append(p("Đề tài: RAG cho tài liệu sản xuất có sửa đổi", SUBTITLE))
    s.append(p("Sinh viên: Phan Văn Việt (23020173)", SUBTITLE))
    s.append(p("Thời gian: 31/10/2026 đến 14/11/2026", SUBTITLE))
    s.append(Spacer(1, 10))


def section_problem(s):
    s.append(p("1. Bài toán", H1))
    s.append(p(
        "Tài liệu kỹ thuật trong sản xuất như manual máy hay quy trình vận hành thường được sửa nhiều lần. "
        "Mỗi lần sửa thường chỉ đổi vài mục, và có khi chỉ áp dụng cho một số máy. Nếu hệ thống RAG lấy nhầm "
        "nội dung cũ, hoặc lấy nội dung không áp dụng cho máy đang được hỏi, thì câu trả lời sẽ sai."))
    s.append(p(
        "Theo góp ý của thầy, đề tài xây dựng một bộ dữ liệu nhỏ cho tình huống này và so sánh các phương pháp "
        "RAG đã có trên bộ dữ liệu đó. Câu hỏi chính là: các phương pháp hiện có trả lời sai ở những trường hợp nào."))


def section_datasets(s):
    s.append(p("2. Dữ liệu của các bài báo liên quan", H1))
    s.append(p(
        "Bảng 1 tóm tắt dữ liệu của các bài gần với đề tài. Phần lớn là văn bản luật hoặc tài liệu phần mềm. "
        "Một số bộ có ghi ngày hiệu lực hoặc có nhiều phiên bản, nhưng chưa bộ nào ghi rõ một sửa đổi áp dụng cho "
        "đối tượng nào. Hai bài về sản xuất là SOPRAG và ManuRAG không có lịch sử sửa đổi và không công bố dữ liệu."))
    s.extend(table([
        ["Bộ dữ liệu", "Lĩnh vực", "Ghi ngày hiệu lực", "Có nhiều phiên bản", "Ghi đối tượng áp dụng",
         "Công khai"],
        ["FiscalQA Pro [3]", "Luật thuế Pháp, 209 câu hỏi", "Có", "Có", "Không", "Có"],
        ["TimelyQABench [2]", "Luật, quy chế, điều khoản dịch vụ (tiếng Hàn), 12.000 câu hỏi do LLM sinh",
         "Không, chỉ có thời điểm đưa vào", "Không", "Không", "Có"],
        ["VersionQA [1]", "Tài liệu phần mềm, 100 câu hỏi", "Không", "Có", "Không", "Có"],
        ["Prior et al. [5]", "Luật Đức, 312 câu hỏi", "Có", "Có", "Không", "Có"],
        ["CLARK-News [4]", "Tin tức, khoảng 1.400 câu hỏi", "Có", "Không", "Không", "Có"],
        ["SOPRAG [6]", "Quy trình vận hành, 1.000 câu hỏi", "Không", "Không", "Không", "Không"],
        ["ManuRAG [7]", "Giáo trình sản xuất, 1.515 câu hỏi", "Không", "Không", "Không", "Không"],
    ], [3.3, 4.6, 2.1, 1.9, 2.0, 1.6], "Bảng 1. Dữ liệu của các bài báo liên quan"))
    s.append(p(
        "Vì vậy dữ liệu chính cần tự xây dựng, từ hai nguồn công khai. Nguồn thứ nhất là manual robot UR5e, hãng "
        "cho tải nhiều phiên bản theo phiên bản phần mềm (đã tải thử các bản 5.5, 5.10, 5.18, 5.24). Nguồn thứ hai "
        "là văn bản yêu cầu sửa đổi kỹ thuật của FAA, lấy được qua API công khai. Mỗi văn bản ghi ngày hiệu lực, "
        "văn bản cũ mà nó thay thế, và các số serial máy bay phải áp dụng. Bộ FiscalQA Pro sẽ dùng để kiểm tra lại "
        "các phương pháp khi cài đặt, vì mỗi câu hỏi đã có sẵn phiên bản đúng."))


def section_manual(s):
    s.append(p("3. Thử so sánh các phiên bản manual UR5e", H1))
    s.append(p(
        "Ba phiên bản manual UR5e (phần mềm 5.10, 5.18 và 5.24) được tách theo mục rồi so sánh với nhau. Giữa bản "
        "5.18 và 5.24 có 61 mục cùng tên, trong đó 59 mục có thay đổi, nhưng phần lớn chỉ là sửa câu chữ hoặc "
        "chuyển chương. Bảng 2 là các thay đổi về nội dung kỹ thuật, đã kiểm tra lại trên file PDF gốc."))
    s.extend(table([
        ["Nội dung", "Bản 5.10", "Bản 5.18", "Bản 5.24"],
        ["Lực siết bu lông M8 ở chân đế", "10 Nm (tr. 40)",
         "20 Nm, có ghi chú giá trị đã được cập nhật (tr. 46)", "20 Nm, cùng ghi chú (tr. 40)"],
        ["Bu lông gắn dụng cụ", "M6, dài không quá 8 mm (tr. 41)", "M8, dài không quá 10 mm (tr. 49)",
         "M6, dài không quá 8 mm (tr. 97)"],
        ["Khoảng trống quanh tủ điều khiển", "50 mm mỗi bên (tr. 42)",
         "Tối thiểu 50 mm, nên để 200 mm (tr. 50)", "Nên để 200 mm mỗi bên (tr. 45)"],
        ["Dây nguồn", "Không ghi", "Không ghi", "Điện dưới 200 V dùng dây chịu 15 A, trên 200 V dùng dây 10 A "
         "(tr. 52)"],
    ], [4.0, 3.5, 4.5, 3.5], "Bảng 2. Một số thay đổi nội dung giữa các phiên bản manual UR5e"))
    s.append(p("Từ các ví dụ này, có thể thấy hai loại thay đổi:"))
    s.append(p(
        "a) Sửa lỗi: bản mới sửa chỗ sai của bản cũ, nên máy nào cũng phải theo bản mới. Ví dụ bu lông gắn dụng "
        "cụ: bản 5.10 và 5.24 đều ghi M6, chỉ bản 5.18 ghi M8, nhiều khả năng là lỗi (chưa có xác nhận của hãng).",
        ITEM))
    s.append(p(
        "b) Thay đổi theo máy: chỉ áp dụng cho một số máy, ví dụ theo dải số serial. Máy không thuộc diện đó vẫn "
        "theo nội dung cũ.", ITEM))
    s.append(p(
        "Hai loại này cần cách xử lý ngược nhau. Với loại a, nếu hệ thống chỉ lấy tài liệu đúng phiên bản của máy "
        "thì sẽ trả lời sai. Với loại b, nếu hệ thống chỉ lấy bản mới nhất thì sẽ trả lời sai. Nhận xét này mới "
        "dựa trên vài ví dụ nên cần kiểm tra thêm trên nhiều phiên bản hơn."))


def section_questions(s):
    s.append(p("4. Câu hỏi mẫu", H1))
    s.append(p(
        "Bảng 3 là một số câu hỏi dự kiến đưa vào bộ dữ liệu, kèm câu trả lời sai mà hệ thống dễ mắc phải. "
        "Câu cuối dùng một thông báo sửa đổi tự tạo."))
    s.extend(table([
        ["Câu hỏi", "Trả lời đúng", "Trả lời sai dễ gặp"],
        ["Bốn bu lông M8 ở chân đế robot cần siết bao nhiêu?", "20 Nm", "10 Nm, lấy từ bản 5.10"],
        ["Yêu cầu khoảng trống quanh tủ điều khiển đã thay đổi thế nào qua các phiên bản?",
         "50 mm, sau đó tối thiểu 50 mm và nên để 200 mm, sau đó nên để 200 mm", "Chỉ nêu một con số"],
        ["Theo manual bản 5.18, nơi dùng điện dưới 200 V thì dây nguồn phải chịu bao nhiêu ampe?",
         "Bản 5.18 không quy định, yêu cầu 15 A chỉ có từ bản 5.24", "15 A"],
        ["Một thông báo sửa đổi (tự tạo) yêu cầu robot có serial trong một khoảng nhất định siết chân đế 25 Nm. "
         "Robot nằm ngoài khoảng đó siết bao nhiêu?", "20 Nm, thông báo không áp dụng", "25 Nm"],
    ], [7.5, 4.5, 3.5], "Bảng 3. Một số câu hỏi mẫu"))


def section_references(s):
    s.append(p("Tài liệu tham khảo", H1))
    for ref in [
        "[1] D. Huwiler, K. Stockinger, J. Fürst. VersionRAG: Version-Aware Retrieval-Augmented Generation for "
        "Evolving Documents. arXiv:2510.08109, 2025.",
        "[2] Nam et al. TimelyRAG: Semantic-Temporal Hybrid Retrieval for Time-Critical QA in Overlapping-Evolving "
        "Documents. arXiv:2609.11572, 2026.",
        "[3] Cymbler, Guez, Fabre. Temporal Misgrounding in Legal RAG. ICML 2026 AI4Law Workshop, arXiv:2608.09393.",
        "[4] B. Z. Li et al. Language Modeling with Editable External Knowledge (ERASE). Findings of NAACL 2025.",
        "[5] Prior, Schultz, Grabmair. Asking For An Old Friend. ICAIL 2026, arXiv:2605.23497.",
        "[6] Lin et al. SOPRAG. arXiv:2602.01858, 2026.",
        "[7] Li et al. ManuRAG. arXiv:2601.15434, 2026.",
        "[8] Universal Robots. UR5e User Manual, các phiên bản phần mềm 5.10, 5.18 và 5.24.",
    ]:
        s.append(p(ref, REF))


def build(out_path):
    s = []
    header(s)
    section_problem(s)
    section_datasets(s)
    section_manual(s)
    section_questions(s)
    section_references(s)

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("TNR", 10)
        canvas.drawCentredString(A4[0] / 2, 1.2 * cm, str(doc.page))
        canvas.restoreState()

    doc = SimpleDocTemplate(out_path, pagesize=A4, leftMargin=2.5 * cm, rightMargin=2 * cm,
                            topMargin=2 * cm, bottomMargin=2 * cm,
                            title="Báo cáo tiến độ môn Dự án", author="Phan Văn Việt")
    doc.build(s, onFirstPage=footer, onLaterPages=footer)


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "bao-cao-tien-do.pdf")
