# Ket qua thi nghiem pham vi ap dung (71 cap FAA)

Cap dung ca hai = tra loi dung ca cau trong dai va cau ngoai dai. Cap 'ap dung' ca hai = noi AD ap dung cho ca hai serial (loi ap dung qua rong).

## Cap dung ca hai / 71

| Dieu kien | qwen2.5-32b-topic | qwen2.5-7b-topic |
|---|---|---|
| appl/plain | 69 | 49 |
| gold/plain | 70 | 56 |
| gold/neg | 68 | 1 |

## Ngoai dai tra loi dung / 71 (trong dai dung / 71)

| Dieu kien | qwen2.5-32b-topic | qwen2.5-7b-topic |
|---|---|---|
| appl/plain | 71 (69) | 52 (68) |
| gold/plain | 71 (70) | 59 (67) |
| gold/neg | 70 (69) | 1 (69) |

## Chi tiet

### qwen2.5-32b-topic
- appl/plain: {"khong_doc_duoc": 0, "ngoai_dai_dung[sat ngoai dai]": "40/40", "ngoai_dai_dung[trong AD khac]": "31/31"}
- gold/plain: {"khong_doc_duoc": 0, "ngoai_dai_dung[sat ngoai dai]": "40/40", "ngoai_dai_dung[trong AD khac]": "31/31"}
- gold/neg: {"khong_doc_duoc": 0, "ngoai_dai_dung[sat ngoai dai]": "40/40", "ngoai_dai_dung[trong AD khac]": "30/31"}

### qwen2.5-7b-topic
- appl/plain: {"khong_doc_duoc": 0, "ngoai_dai_dung[sat ngoai dai]": "29/40", "ngoai_dai_dung[trong AD khac]": "23/31"}
- gold/plain: {"khong_doc_duoc": 0, "ngoai_dai_dung[sat ngoai dai]": "33/40", "ngoai_dai_dung[trong AD khac]": "26/31"}
- gold/neg: {"khong_doc_duoc": 0, "ngoai_dai_dung[sat ngoai dai]": "1/40", "ngoai_dai_dung[trong AD khac]": "0/31"}
