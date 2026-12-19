
## qwen2.5-7b

| Dieu kien | Sai o cau trong dai | trong do tu choi vi thieu mo ta su co | Sai o cau ngoai dai |
|---|---|---|---|
| top5/plain | 0 | 0 | 47 |
| top5/range | 1 | 0 | 15 |
| top5/extract | 0 | 0 | 9 |
| oracle/plain | 3 | 0 | 33 |
| oracle/range | 5 | 0 | 12 |
| oracle/extract | 0 | 0 | 13 |
| appl/plain | 5 | 1 | 9 |
| gold/plain | 2 | 0 | 9 |
| gold/neg | 3 | 0 | 71 |

gold/neg: 71 cau ngoai dai bi cham 'ap dung', trong do 66 cau lap luan da noi ngoai dai.

## qwen2.5-32b

| Dieu kien | Sai o cau trong dai | trong do tu choi vi thieu mo ta su co | Sai o cau ngoai dai |
|---|---|---|---|
| top5/plain | 3 | 0 | 7 |
| top5/range | 1 | 0 | 5 |
| top5/extract | 0 | 0 | 0 |
| oracle/plain | 2 | 1 | 1 |
| oracle/range | 0 | 0 | 1 |
| oracle/extract | 0 | 0 | 0 |
| appl/plain | 26 | 23 | 1 |
| gold/plain | 9 | 6 | 0 |
| gold/neg | 3 | 1 | 1 |

gold/neg: 1 cau ngoai dai bi cham 'ap dung', trong do 0 cau lap luan da noi ngoai dai.

## qwen2.5-7b-topic

| Dieu kien | Sai o cau trong dai | trong do tu choi vi thieu mo ta su co | Sai o cau ngoai dai |
|---|---|---|---|
| appl/plain | 3 | 1 | 19 |
| gold/plain | 4 | 0 | 12 |
| gold/neg | 2 | 0 | 70 |

gold/neg: 70 cau ngoai dai bi cham 'ap dung', trong do 65 cau lap luan da noi ngoai dai.

## qwen2.5-32b-topic

| Dieu kien | Sai o cau trong dai | trong do tu choi vi thieu mo ta su co | Sai o cau ngoai dai |
|---|---|---|---|
| appl/plain | 2 | 0 | 0 |
| gold/plain | 1 | 0 | 0 |
| gold/neg | 2 | 0 | 1 |

gold/neg: 1 cau ngoai dai bi cham 'ap dung', trong do 0 cau lap luan da noi ngoai dai.

## McNemar chinh xac tren 71 cap

| A | B | Cap dung A | Cap dung B | Chi A dung | Chi B dung | p |
|---|---|---|---|---|---|---|
| qwen2.5-7b top5/plain | qwen2.5-7b oracle/plain | 24 | 36 | 7 | 19 | 0.029 |
| qwen2.5-7b top5/plain | qwen2.5-7b top5/range | 24 | 55 | 2 | 33 | 3.7e-08 |
| qwen2.5-7b top5/plain | qwen2.5-7b top5/extract | 24 | 62 | 3 | 41 | 1.6e-09 |
| qwen2.5-7b oracle/plain | qwen2.5-7b oracle/range | 36 | 55 | 2 | 21 | 6.6e-05 |
| qwen2.5-7b oracle/plain | qwen2.5-7b oracle/extract | 36 | 58 | 9 | 31 | 0.00068 |
| qwen2.5-7b oracle/range | qwen2.5-7b oracle/extract | 55 | 58 | 11 | 14 | 0.69 |
| qwen2.5-32b top5/plain | qwen2.5-32b top5/extract | 61 | 71 | 0 | 10 | 0.002 |
| qwen2.5-32b oracle/plain | qwen2.5-32b oracle/extract | 68 | 71 | 0 | 3 | 0.25 |
| qwen2.5-7b top5/plain | qwen2.5-32b top5/plain | 24 | 61 | 2 | 39 | 7.8e-10 |
| qwen2.5-7b oracle/plain | qwen2.5-32b oracle/plain | 36 | 68 | 1 | 33 | 4.1e-09 |
| qwen2.5-7b top5/extract | qwen2.5-32b top5/extract | 62 | 71 | 0 | 9 | 0.0039 |
| qwen2.5-7b appl/plain | qwen2.5-7b-topic appl/plain | 57 | 49 | 9 | 1 | 0.021 |
| qwen2.5-7b gold/plain | qwen2.5-7b-topic gold/plain | 60 | 56 | 6 | 2 | 0.29 |
| qwen2.5-7b oracle/plain | qwen2.5-7b-topic gold/plain | 36 | 56 | 2 | 22 | 3.6e-05 |
| qwen2.5-32b top5/plain | qwen2.5-32b-topic gold/plain | 61 | 70 | 1 | 10 | 0.012 |
| qwen2.5-32b oracle/plain | qwen2.5-32b-topic gold/plain | 68 | 70 | 1 | 3 | 0.62 |
| qwen2.5-7b-topic gold/plain | qwen2.5-32b-topic gold/plain | 56 | 70 | 1 | 15 | 0.00052 |

## Them mo ta su co: so cau doi ket qua (cung cau, cung dieu kien)

| Mo hinh | Dieu kien | Loai cau | Dung thanh sai | Sai thanh dung | p |
|---|---|---|---|---|---|
| qwen2.5-7b | appl/plain | trong dai | 0 | 2 | 0.5 |
| qwen2.5-7b | appl/plain | ngoai dai | 10 | 0 | 0.002 |
| qwen2.5-7b | gold/plain | trong dai | 3 | 1 | 0.62 |
| qwen2.5-7b | gold/plain | ngoai dai | 4 | 1 | 0.38 |
| qwen2.5-7b | gold/neg | trong dai | 2 | 3 | 1 |
| qwen2.5-7b | gold/neg | ngoai dai | 0 | 1 | 1 |
| qwen2.5-32b | appl/plain | trong dai | 0 | 24 | 1.2e-07 |
| qwen2.5-32b | appl/plain | ngoai dai | 0 | 1 | 1 |
| qwen2.5-32b | gold/plain | trong dai | 1 | 9 | 0.021 |
| qwen2.5-32b | gold/plain | ngoai dai | 0 | 0 | 1 |
| qwen2.5-32b | gold/neg | trong dai | 1 | 2 | 1 |
| qwen2.5-32b | gold/neg | ngoai dai | 0 | 0 | 1 |
