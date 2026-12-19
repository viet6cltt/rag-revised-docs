
## qwen2.5-7b-pipe

Buoc trich + loc: AD nguon duoc quyet dinh dung 73/142 (khong chac 4); trong dai giu AD nguon 67/71; ngoai dai bo AD nguon 8/71; loi doc JSON {'JSON loi': 4}; so AD con lai sau loc {'5': 21, '2': 34, '1': 16, '0': 7, '3': 45, '4': 19}

| Dieu kien | Trong dai dung | Ngoai dai dung | Cap dung | Cap dung (bo 4 cap nhap nhang) |
|---|---|---|---|---|
| top5/plain | 70/71 | 25/71 | 25/71 | 24/67 |
| loc/plain | 65/71 | 37/71 | 32/71 | 31/67 |
| loc/tach | 67/71 | 14/71 | 10/71 | 10/67 |

McNemar tren cap:
- top5/plain vs loc/plain: chi top5/plain dung 8, chi loc/plain dung 15, p = 0.21
- top5/plain vs loc/tach: chi top5/plain dung 21, chi loc/tach dung 6, p = 0.0059
- loc/plain vs loc/tach: chi loc/plain dung 24, chi loc/tach dung 2, p = 1e-05

Loi o loc/plain: ngoai dai {'bo loc giu nham AD nguon': 34}; trong dai {'AD nguon con, LLM noi khong': 2, 'khong con AD nao (code noi khong)': 3, 'bo loc bo nham AD nguon': 1}

Loi o loc/tach: ngoai dai {'bo loc giu nham AD nguon': 57}; trong dai {'khong con AD nao (code noi khong)': 3, 'bo loc bo nham AD nguon': 1}

Tinh lap lai: top5/plain trung du doan voi lan A100 truoc o 138/142 cau

## qwen2.5-32b-pipe

Buoc trich + loc: AD nguon duoc quyet dinh dung 140/142 (khong chac 2); trong dai giu AD nguon 71/71; ngoai dai bo AD nguon 70/71; loi doc JSON {'JSON loi': 7}; so AD con lai sau loc {'5': 9, '1': 32, '0': 17, '3': 37, '2': 32, '4': 15}

| Dieu kien | Trong dai dung | Ngoai dai dung | Cap dung | Cap dung (bo 4 cap nhap nhang) |
|---|---|---|---|---|
| top5/plain | 68/71 | 64/71 | 61/71 | 57/67 |
| loc/plain | 69/71 | 66/71 | 64/71 | 64/67 |
| loc/tach | 69/71 | 64/71 | 63/71 | 63/67 |

McNemar tren cap:
- top5/plain vs loc/plain: chi top5/plain dung 6, chi loc/plain dung 9, p = 0.61
- top5/plain vs loc/tach: chi top5/plain dung 7, chi loc/tach dung 9, p = 0.8
- loc/plain vs loc/tach: chi loc/plain dung 3, chi loc/tach dung 2, p = 1

Loi o loc/plain: ngoai dai {'AD nguon da bi loc, LLM van noi ap dung': 5}; trong dai {'AD nguon con, LLM noi khong': 2}

Loi o loc/tach: ngoai dai {'AD nguon da bi loc, LLM van noi ap dung': 6, 'bo loc giu nham AD nguon': 1}; trong dai {'AD nguon con, LLM noi khong': 2}

Tinh lap lai: top5/plain trung du doan voi lan A100 truoc o 142/142 cau

## Ghep offline: LLM chon AD, code quyet dinh tu metadata

- metadata qwen2.5-7b-pipe: 489/529 muc ghi 'ap dung moi serial'
- metadata qwen2.5-32b-pipe: 151/378 muc ghi 'ap dung moi serial'

| LLM chon AD | Metadata | Chon dung AD nguon | Cap dung | Cap dung (bo 4 cap) |
|---|---|---|---|---|
| qwen2.5-7b | qwen2.5-7b-pipe | 134/142 | 4/71 | 4/67 |
| qwen2.5-7b | qwen2.5-32b-pipe | 134/142 | 66/71 | 63/67 |
| qwen2.5-32b | qwen2.5-7b-pipe | 142/142 | 4/71 | 4/67 |
| qwen2.5-32b | qwen2.5-32b-pipe | 142/142 | 70/71 | 66/67 |

McNemar (bo cap nhap nhang):
- qwen2.5-7b chon + metadata 32B vs qwen2.5-7b top5/extract: chi ghep dung 9, chi kia dung 4, p = 0.27
- qwen2.5-7b chon + metadata 32B vs qwen2.5-7b top5/plain: chi ghep dung 41, chi kia dung 1, p = 2e-11
- qwen2.5-7b chon + metadata 32B vs qwen2.5-7b-pipe loc/plain: chi ghep dung 34, chi kia dung 2, p = 1.9e-08
- qwen2.5-32b chon + metadata 32B vs qwen2.5-32b top5/extract: chi ghep dung 0, chi kia dung 1, p = 1
- qwen2.5-32b chon + metadata 32B vs qwen2.5-32b top5/plain: chi ghep dung 10, chi kia dung 1, p = 0.012
- qwen2.5-32b chon + metadata 32B vs qwen2.5-32b-pipe loc/plain: chi ghep dung 3, chi kia dung 1, p = 0.62
