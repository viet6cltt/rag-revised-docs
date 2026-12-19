Pham vi trich tu van ban ECN (khop metadata): {'ECN-01': (20245000000, 20245099999), 'ECN-02': (20255000000, 20255999999), 'ECN-03': (20235100000, 20235199999), 'ECN-04': (20235000000, 20235009999)}
So tai lieu it nhat con lai sau khi loc: 6

## Theo nhom cau hoi (dung/tong, so cau sai)

| Phuong phap | Hien hanh (Q1) | K1 dinh chinh (Q3) | K2 ngay khop | K2 ngay lech | Theo ban (Q2/Q7) |
|---|---|---|---|---|---|
| bm25_all | 2/4 (2 sai) | 3/3 (0 sai) | 2/7 (4 sai) | 1/5 (4 sai) | 2/5 (3 sai) |
| bm25_all + loc | 2/4 (2 sai) | 3/3 (0 sai) | 4/7 (1 sai) | 2/5 (1 sai) | 2/5 (3 sai) |
| bm25_latest | 4/4 (0 sai) | 3/3 (0 sai) | 2/7 (4 sai) | 2/5 (3 sai) | 1/5 (4 sai) |
| bm25_latest + loc | 4/4 (0 sai) | 3/3 (0 sai) | 5/7 (1 sai) | 4/5 (0 sai) | 1/5 (4 sai) |
| bm25_filter | 4/4 (0 sai) | 0/3 (3 sai) | 2/7 (4 sai) | 2/5 (3 sai) | 5/5 (0 sai) |
| bm25_filter + loc | 4/4 (0 sai) | 0/3 (3 sai) | 5/7 (1 sai) | 4/5 (0 sai) | 5/5 (0 sai) |
| timely_bm25 | 3/4 (1 sai) | 3/3 (0 sai) | 3/7 (2 sai) | 1/5 (4 sai) | 2/5 (3 sai) |
| timely_bm25 + loc | 3/4 (1 sai) | 3/3 (0 sai) | 3/7 (2 sai) | 2/5 (1 sai) | 2/5 (3 sai) |
| timelyv_bm25 | 3/4 (1 sai) | 0/3 (3 sai) | 3/7 (2 sai) | 1/5 (4 sai) | 5/5 (0 sai) |
| timelyv_bm25 + loc | 3/4 (1 sai) | 0/3 (3 sai) | 3/7 (2 sai) | 2/5 (1 sai) | 5/5 (0 sai) |
| bge_all | 3/4 (1 sai) | 1/3 (0 sai) | 3/7 (4 sai) | 2/5 (3 sai) | 0/5 (3 sai) |
| bge_all + loc | 3/4 (1 sai) | 1/3 (0 sai) | 5/7 (0 sai) | 4/5 (0 sai) | 0/5 (3 sai) |
| bge_latest | 3/4 (1 sai) | 3/3 (0 sai) | 3/7 (4 sai) | 2/5 (3 sai) | 1/5 (2 sai) |
| bge_latest + loc | 3/4 (1 sai) | 3/3 (0 sai) | 6/7 (0 sai) | 4/5 (0 sai) | 1/5 (2 sai) |
| bge_filter | 3/4 (1 sai) | 0/3 (1 sai) | 3/7 (4 sai) | 2/5 (3 sai) | 3/5 (0 sai) |
| bge_filter + loc | 3/4 (1 sai) | 0/3 (1 sai) | 6/7 (0 sai) | 4/5 (0 sai) | 3/5 (0 sai) |
| timely_bge | 3/4 (1 sai) | 1/3 (0 sai) | 6/7 (0 sai) | 2/5 (3 sai) | 0/5 (3 sai) |
| timely_bge + loc | 3/4 (1 sai) | 1/3 (0 sai) | 6/7 (0 sai) | 4/5 (0 sai) | 0/5 (3 sai) |
| timelyv_bge | 3/4 (1 sai) | 1/3 (1 sai) | 6/7 (0 sai) | 2/5 (3 sai) | 1/5 (2 sai) |
| timelyv_bge + loc | 3/4 (1 sai) | 1/3 (1 sai) | 6/7 (0 sai) | 4/5 (0 sai) | 1/5 (2 sai) |

## Kieu 2 tach trong dai / ngoai dai, va cau 27-29

| Phuong phap | Trong dai | Ngoai dai | Cau 27, 28, 29 |
|---|---|---|---|
| bm25_all | 3/5 (2 sai) | 0/7 (6 sai) | sai, sai, sai |
| bm25_all + loc | 3/5 (2 sai) | 3/7 (0 sai) | khac, khac, dung |
| bm25_latest | 4/5 (1 sai) | 0/7 (6 sai) | sai, sai, sai |
| bm25_latest + loc | 4/5 (1 sai) | 5/7 (0 sai) | dung, khac, dung |
| bm25_filter | 4/5 (1 sai) | 0/7 (6 sai) | sai, sai, sai |
| bm25_filter + loc | 4/5 (1 sai) | 5/7 (0 sai) | dung, khac, dung |
| timely_bm25 | 3/5 (2 sai) | 1/7 (4 sai) | sai, sai, sai |
| timely_bm25 + loc | 3/5 (2 sai) | 2/7 (1 sai) | khac, khac, dung |
| timelyv_bm25 | 3/5 (2 sai) | 1/7 (4 sai) | sai, sai, sai |
| timelyv_bm25 + loc | 3/5 (2 sai) | 2/7 (1 sai) | khac, khac, dung |
| bge_all | 5/5 (0 sai) | 0/7 (7 sai) | sai, sai, sai |
| bge_all + loc | 5/5 (0 sai) | 4/7 (0 sai) | khac, dung, dung |
| bge_latest | 5/5 (0 sai) | 0/7 (7 sai) | sai, sai, sai |
| bge_latest + loc | 5/5 (0 sai) | 5/7 (0 sai) | dung, dung, khac |
| bge_filter | 5/5 (0 sai) | 0/7 (7 sai) | sai, sai, sai |
| bge_filter + loc | 5/5 (0 sai) | 5/7 (0 sai) | dung, dung, khac |
| timely_bge | 5/5 (0 sai) | 3/7 (3 sai) | sai, sai, sai |
| timely_bge + loc | 5/5 (0 sai) | 5/7 (0 sai) | dung, dung, khac |
| timelyv_bge | 5/5 (0 sai) | 3/7 (3 sai) | sai, sai, sai |
| timelyv_bge + loc | 5/5 (0 sai) | 5/7 (0 sai) | dung, dung, khac |
