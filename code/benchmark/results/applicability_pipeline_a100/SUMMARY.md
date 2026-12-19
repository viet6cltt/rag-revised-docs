
## qwen2.5-7b-pipe

Buoc trich + loc: AD nguon duoc quyet dinh dung 73/142 (khong chac 4); trong dai giu AD nguon 67/71; ngoai dai bo AD nguon 8/71; loi doc JSON {'JSON loi': 4}; so AD con lai sau loc {'5': 21, '2': 34, '1': 16, '0': 7, '3': 45, '4': 19}

| Dieu kien | Trong dai dung | Ngoai dai dung | Cap dung | Cap dung (bo cap 29) |
|---|---|---|---|---|
| top5/plain | 70/71 | 25/71 | 25/71 | 25/70 |
| loc/plain | 65/71 | 37/71 | 32/71 | 31/70 |
| loc/tach | 67/71 | 14/71 | 10/71 | 10/70 |

McNemar tren cap:
- top5/plain vs loc/plain: chi top5/plain dung 8, chi loc/plain dung 15, p = 0.21
- top5/plain vs loc/tach: chi top5/plain dung 21, chi loc/tach dung 6, p = 0.0059
- loc/plain vs loc/tach: chi loc/plain dung 24, chi loc/tach dung 2, p = 1e-05

Loi o loc/plain: ngoai dai {'bo loc giu nham AD nguon': 34}; trong dai {'AD nguon con, LLM noi khong': 2, 'khong con AD nao (code noi khong)': 3, 'bo loc bo nham AD nguon': 1}

Loi o loc/tach: ngoai dai {'bo loc giu nham AD nguon': 57}; trong dai {'khong con AD nao (code noi khong)': 3, 'bo loc bo nham AD nguon': 1}

## qwen2.5-32b-pipe

Buoc trich + loc: AD nguon duoc quyet dinh dung 140/142 (khong chac 2); trong dai giu AD nguon 71/71; ngoai dai bo AD nguon 70/71; loi doc JSON {'JSON loi': 7}; so AD con lai sau loc {'5': 9, '1': 32, '0': 17, '3': 37, '2': 32, '4': 15}

| Dieu kien | Trong dai dung | Ngoai dai dung | Cap dung | Cap dung (bo cap 29) |
|---|---|---|---|---|
| top5/plain | 68/71 | 64/71 | 61/71 | 60/70 |
| loc/plain | 69/71 | 66/71 | 64/71 | 64/70 |
| loc/tach | 69/71 | 64/71 | 63/71 | 63/70 |

McNemar tren cap:
- top5/plain vs loc/plain: chi top5/plain dung 6, chi loc/plain dung 9, p = 0.61
- top5/plain vs loc/tach: chi top5/plain dung 7, chi loc/tach dung 9, p = 0.8
- loc/plain vs loc/tach: chi loc/plain dung 3, chi loc/tach dung 2, p = 1

Loi o loc/plain: ngoai dai {'AD nguon da bi loc, LLM van noi ap dung': 5}; trong dai {'AD nguon con, LLM noi khong': 2}

Loi o loc/tach: ngoai dai {'AD nguon da bi loc, LLM van noi ap dung': 6, 'bo loc giu nham AD nguon': 1}; trong dai {'AD nguon con, LLM noi khong': 2}
