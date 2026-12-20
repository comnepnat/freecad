# Vật tư 2 giá theo PR 20260822 "Vật tư sản xuất"

Dựng lại bằng `freecadcmd scripts/build_pr_racks.py`. Giá 1: `FR-2200-1L-PR` (giá con lăn thùng H150). Giá 2: `DC-1530-4L-PR` (giá FIFO thân door closer).

## Dùng so với số lượng trong PR

| Dòng PR | Vật tư | Có | FR-2200-1L-PR | DC-1530-4L-PR | Tổng dùng | Còn lại |
|---:|---|---:|---:|---:|---:|---:|
| 2 | Bảng tên A5 NP-0215 (`NP-0215`) | 40 cái | 0 | 0 | 0 | 40 |
| 3 | Placon 40 PL-401F_WM (thanh 4 m) (`PL-401F_WM`) | 40 m | 8.4 m | 5.9 m | 14.3 m (4 thanh 4 m) | 24 m (6 thanh) |
| 4 | Đầu đỡ PM-4010A (`PM-4010A`) | 40 cái | 10 | 0 | 10 | 30 |
| 5 | Đầu đỡ PM-4010BR (`PM-4010BR`) | 40 cái | 6 | 8 | 14 | 26 |
| 6 | Đầu nối PM-4011C (`PM-4011C`) | 40 cái | 0 | 0 | 0 | 40 |
| 7 | Placon 80 PL-801M_WL (thanh 4 m) (`PL-801M_WL`) | 8 m | 0 | 0 | 0 | 8.0 |
| 8 | Đầu đỡ PM-8010A (`PM-8010A`) | 6 cái | 0 | 0 | 0 | 6 |
| 9 | Đầu đỡ PM-8010BR (`PM-8010BR`) | 6 cái | 0 | 0 | 0 | 6 |
| 10 | Bích ren M12 cho ống inox D2808 (`VMC-BS-2808S-M12`) | 40 cái | 6 | 4 | 10 | 30 |
| 11 | Khớp xoay VMC-HJ-7W (`HJ-7`) | 20 bộ | 16 | 0 | 16 | 4 |
| 12 | Ống inox 201 Ø28 x 0.8 (cây 6 m) (`VMC-SUS-D2808`) | 180 m | 22.6 m | 20.6 m | 43.2 m (8 cây 6 m) | 132 m (22 cây) |
| 13 | Khớp nối VMC-HJ-10W (`HJ-10`) | 60 bộ | 16 | 12 | 28 | 32 |
| 14 | Khớp nối VMC-HJ-3W (`HJ-3`) | 60 bộ | 2 | 0 | 2 | 58 |
| 15 | Khớp nối VMC-HJ-4W (`HJ-4`) | 20 bộ | 0 | 0 | 0 | 20 |
| 16 | Khớp nối VMC-HJ-2W (`HJ-2`) | 20 bộ | 4 | 8 | 12 | 8 |
| 17 | Khớp 90° VMC-HJ-90W (`VMC-HJ-90W`) | 20 bộ | 0 | 4 | 4 | 16 |
| 18 | Chân inox đặc Ø60xM12xL100 (`VMC-LFM-60-12-100S`) | 40 cái | 6 | 4 | 10 | 30 |
| 19 | Nắp bịt đầu ống inox D28 (`VMC-EC-D28`) | 50 cái | 6 | 0 | 6 | 44 |

`VMC-HJ-90W` dùng ở đỉnh 4 cột DC (thanh G). Các cột FR không dùng được vì ngay dưới đỉnh cột có cổ HJ-7 (tay khớp góc ôm 65 mm đỉnh cột). `PM-4010BR` (đầu đỡ chìm) ở mọi đầu thấp của ray: ống đỡ nhô 25 mm trên mặt con lăn làm chặn. Không dùng: `PM-4011C` (đầu nối máng, không cần vì mỗi ray là 1 đoạn liền), Placon 80 `PL-801M_WL` + `PM-8010A/BR` (để dành, xem phương án trong README), `HJ-4`; bảng tên `NP-0215` không vẽ (treo tùy chỗ).

## Ốc vít ngoài PR (mua lẻ)

| Mã | Dùng cho | FR | DC | Tổng |
|---|---|---:|---:|---:|
| `NU-0400` | Đai ốc M4 | 30 | 36 | 66 |
| `NU-0600 (PM)` | Đai ốc M6 cho bulông PM | 20 | 0 | 20 |
| `TS-0440` | Bulông M4x40 xuyên ống (chống trượt) | 30 | 36 | 66 |
| `WB-0612` | Bulông M6x12 bắt máng Placon vào PM | 10 | 0 | 10 |
| `WB-0640` | Bulông M6x40 kẹp PM vào ống | 10 | 0 | 10 |

Bulông M6x25 + đai ốc M6 đi kèm bộ khớp HJ (không tính ở đây). Mã `WB-06xx`, `TS-0440` là mã giả định theo kiểu Logiform; bulông M4 xuyên có thể bỏ nếu kẹp chặt đủ, nhưng ống inox 0.8 mỏng nên nên giữ.

## Bảng cắt ống inox (cây 6 m, mạch cắt 3 mm)

- Cây 1: 1429.5 + 1429.5 + 1429.5 + 1429.5 (thừa 270)
- Cây 2: 1429.5 + 1429.5 + 1427 + 1427 (thừa 275)
- Cây 3: 1427 + 1427 + 1417 + 1417 (thừa 300)
- Cây 4: 1417 + 1417 + 1349.9 + 1349.9 + 402 (thừa 49)
- Cây 5: 1349.9 + 1349.9 + 841.2 + 841.2 + 841.2 + 737.9 (thừa 21)
- Cây 6: 841.2 + 775.7 + 775.7 + 737.9 + 726.2 + 726.2 + 610 + 610 (thừa 173)
- Cây 7: 542.4 + 542.4 + 542 + 542 + 496 + 496 + 496 + 496 + 496 + 496 + 402 + 402 (thừa 15)
- Cây 8: 402 + 402 + 402 + 402 + 402 + 402 (thừa 3570)

## Bảng cắt Placon PL-401F_WM (thanh 4 m)

- Thanh 1: 1467.9 (DC) + 1467.9 (DC) + 648.2 (FR) (thừa 407)
- Thanh 2: 1467.9 (DC) + 1467.9 (DC) + 648.2 (FR) (thừa 407)
- Thanh 3: 1455.9 (FR) + 1455.9 (FR) + 647 (FR) (thừa 432)
- Thanh 4: 1454.5 (FR) + 1454.5 (FR) + 647 (FR) (thừa 435)

## Chi tiết từng đoạn

### FR-2200-1L-PR

| Ống inox L (mm) | SL | Dùng cho |
|---:|---:|---|
| 1417 | 4 | thanh giằng dưới dọc, thanh giằng dọc giữa 2 tầng |
| 1349.9 | 4 | thanh dẫn hướng tầng hồi, thanh dẫn hướng tầng tiến |
| 775.7 | 2 | cột |
| 737.9 | 2 | cột |
| 726.2 | 2 | cột |
| 610 | 2 | thanh giằng dưới dọc |
| 542.4 | 2 | thanh dẫn hướng tầng hồi |
| 542 | 2 | thanh dẫn hướng tầng tiến |
| 402 | 9 | thanh giằng dưới ngang, thanh đỡ Placon tầng hồi nối 2 đoạn ray, thanh đỡ Placon tầng hồi sau + chặn (PM-4010BR), thanh đỡ Placon tầng hồi trước, thanh đỡ Placon tầng tiến nối OP, thanh đỡ Placon tầng tiến sau + chặn (PM-4010BR), thanh đỡ Placon tầng tiến trước + chặn (PM-4010BR) |

| Placon L (mm) | SL | Dùng cho |
|---:|---:|---|
| 1455.9 | 2 | Placon PL-401F_WM tầng hồi (đoạn 1) |
| 1454.5 | 2 | Placon PL-401F_WM tầng tiến (đoạn dốc) |
| 648.2 | 2 | Placon PL-401F_WM tầng tiến (đoạn phẳng OP) |
| 647 | 2 | Placon PL-401F_WM tầng hồi (đoạn 2) |

### DC-1530-4L-PR

| Ống inox L (mm) | SL | Dùng cho |
|---:|---:|---|
| 1429.5 | 6 | ống dẫn hướng làn A, ống dẫn hướng làn B |
| 1427 | 4 | thanh dọc giằng đáy, thanh dọc khung trên |
| 841.2 | 4 | cột |
| 496 | 6 | thanh ngang G đầu 1 (dẫn hướng làn vào, đỉnh cột HJ-90), thanh ngang G đầu 2 (dẫn hướng làn vào, đỉnh cột HJ-90), thanh ngang P đầu 1 (đầu ra + chặn + dẫn hướng làn ra), thanh ngang P đầu 2 (đầu ra + chặn + dẫn hướng làn ra), thanh ngang giằng đáy đầu 1, thanh ngang giằng đáy đầu 2 |

| Placon L (mm) | SL | Dùng cho |
|---:|---:|---|
| 1467.9 | 4 | Placon PL-401F_WM làn A1, Placon PL-401F_WM làn A2, Placon PL-401F_WM làn B1, Placon PL-401F_WM làn B2 |
