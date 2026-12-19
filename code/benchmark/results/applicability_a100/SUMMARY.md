# Ket qua thi nghiem pham vi ap dung (71 cap FAA)

Cap dung ca hai = tra loi dung ca cau trong dai va cau ngoai dai. Cap 'ap dung' ca hai = noi AD ap dung cho ca hai serial (loi ap dung qua rong).

## Cap dung ca hai / 71

| Dieu kien | qwen2.5-32b | qwen2.5-7b |
|---|---|---|
| top5/plain | 61 | 24 |
| top5/range | 65 | 55 |
| top5/extract | 71 | 62 |
| oracle/plain | 68 | 36 |
| oracle/range | 70 | 55 |
| oracle/extract | 71 | 58 |
| appl/plain | 44 | 57 |
| gold/plain | 62 | 60 |
| gold/neg | 67 | 0 |

## Ngoai dai tra loi dung / 71 (trong dai dung / 71)

| Dieu kien | qwen2.5-32b | qwen2.5-7b |
|---|---|---|
| top5/plain | 64 (68) | 24 (71) |
| top5/range | 66 (70) | 56 (70) |
| top5/extract | 71 (71) | 62 (71) |
| oracle/plain | 70 (69) | 38 (68) |
| oracle/range | 70 (71) | 59 (66) |
| oracle/extract | 71 (71) | 58 (71) |
| appl/plain | 70 (45) | 62 (66) |
| gold/plain | 71 (62) | 62 (69) |
| gold/neg | 70 (68) | 0 (68) |

## Chi tiet

### qwen2.5-32b
- top5/plain: {"khong_doc_duoc": 0, "ngoai_dai_dung[sat ngoai dai]": "35/40", "ngoai_dai_dung[trong AD khac]": "29/31"}
- top5/range: {"khong_doc_duoc": 0, "ngoai_dai_dung[sat ngoai dai]": "39/40", "ngoai_dai_dung[trong AD khac]": "27/31"}
- top5/extract: {"khong_doc_duoc": 0, "ngoai_dai_dung[sat ngoai dai]": "40/40", "ngoai_dai_dung[trong AD khac]": "31/31", "trich_dung_dai": "121/142", "dung_khi_trich_dung": "121/121", "loi_doc_json": {}}
- oracle/plain: {"khong_doc_duoc": 0, "ngoai_dai_dung[sat ngoai dai]": "39/40", "ngoai_dai_dung[trong AD khac]": "31/31"}
- oracle/range: {"khong_doc_duoc": 0, "ngoai_dai_dung[sat ngoai dai]": "39/40", "ngoai_dai_dung[trong AD khac]": "31/31"}
- oracle/extract: {"khong_doc_duoc": 0, "ngoai_dai_dung[sat ngoai dai]": "40/40", "ngoai_dai_dung[trong AD khac]": "31/31", "trich_dung_dai": "118/142", "dung_khi_trich_dung": "118/118", "loi_doc_json": {}}
- appl/plain: {"khong_doc_duoc": 0, "ngoai_dai_dung[sat ngoai dai]": "40/40", "ngoai_dai_dung[trong AD khac]": "30/31"}
- gold/plain: {"khong_doc_duoc": 0, "ngoai_dai_dung[sat ngoai dai]": "40/40", "ngoai_dai_dung[trong AD khac]": "31/31"}
- gold/neg: {"khong_doc_duoc": 0, "ngoai_dai_dung[sat ngoai dai]": "40/40", "ngoai_dai_dung[trong AD khac]": "30/31"}

### qwen2.5-7b
- top5/plain: {"khong_doc_duoc": 0, "ngoai_dai_dung[sat ngoai dai]": "11/40", "ngoai_dai_dung[trong AD khac]": "13/31"}
- top5/range: {"khong_doc_duoc": 0, "ngoai_dai_dung[sat ngoai dai]": "32/40", "ngoai_dai_dung[trong AD khac]": "24/31"}
- top5/extract: {"khong_doc_duoc": 0, "ngoai_dai_dung[sat ngoai dai]": "36/40", "ngoai_dai_dung[trong AD khac]": "26/31", "trich_dung_dai": "90/142", "dung_khi_trich_dung": "90/90", "loi_doc_json": {}}
- oracle/plain: {"khong_doc_duoc": 0, "ngoai_dai_dung[sat ngoai dai]": "20/40", "ngoai_dai_dung[trong AD khac]": "18/31"}
- oracle/range: {"khong_doc_duoc": 0, "ngoai_dai_dung[sat ngoai dai]": "30/40", "ngoai_dai_dung[trong AD khac]": "29/31"}
- oracle/extract: {"khong_doc_duoc": 2, "ngoai_dai_dung[sat ngoai dai]": "31/40", "ngoai_dai_dung[trong AD khac]": "27/31", "trich_dung_dai": "88/142", "dung_khi_trich_dung": "88/88", "loi_doc_json": {"serial khong doc duoc": 2}}
- appl/plain: {"khong_doc_duoc": 0, "ngoai_dai_dung[sat ngoai dai]": "34/40", "ngoai_dai_dung[trong AD khac]": "28/31"}
- gold/plain: {"khong_doc_duoc": 0, "ngoai_dai_dung[sat ngoai dai]": "35/40", "ngoai_dai_dung[trong AD khac]": "27/31"}
- gold/neg: {"khong_doc_duoc": 0, "ngoai_dai_dung[sat ngoai dai]": "0/40", "ngoai_dai_dung[trong AD khac]": "0/31"}
