# Vật tư 2 giá theo PR 20260822 "Vật tư sản xuất"

Dựng lại bằng `freecadcmd scripts/build_pr_racks.py`. Giá 1: `FR-2200-1L-PR` (giá con lăn thùng H150). Giá 2: `DC-1520-4L-PR` (giá FIFO thân door closer).

## Dùng so với số lượng trong PR

| Dòng PR | Vật tư | Có | FR-2200-1L-PR | DC-1520-4L-PR | Tổng dùng | Còn lại |
|---:|---|---:|---:|---:|---:|---:|
| 2 | Bảng tên A5 NP-0215 (`NP-0215`) | 40 cái | 0 | 0 | 0 | 40 |
| 3 | Placon 40 PL-401F_WM (thanh 4 m) (`PL-401F_WM`) | 40 m | 8.4 m | 5.8 m | 14.2 m (4 thanh 4 m) | 24 m (6 thanh) |
| 4 | Đầu đỡ PM-4010A (`PM-4010A`) | 40 cái | 16 | 4 | 20 | 20 |
| 5 | Đầu đỡ PM-4010BR (`PM-4010BR`) | 40 cái | 0 | 4 | 4 | 36 |
| 6 | Đầu nối PM-4011C (`PM-4011C`) | 40 cái | 0 | 0 | 0 | 40 |
| 7 | Placon 80 PL-801M_WL (thanh 4 m) (`PL-801M_WL`) | 8 m | 0 | 0 | 0 | 8.0 |
| 8 | Đầu đỡ PM-8010A (`PM-8010A`) | 6 cái | 0 | 0 | 0 | 6 |
| 9 | Đầu đỡ PM-8010BR (`PM-8010BR`) | 6 cái | 0 | 0 | 0 | 6 |
| 10 | Bích ren M12 cho ống inox D2808 (`VMC-BS-2808S-M12`) | 40 cái | 6 | 4 | 10 | 30 |
| 11 | Khớp xoay VMC-HJ-7W (`HJ-7`) | 20 bộ | 16 | 0 | 16 | 4 |
| 12 | Ống inox 201 Ø28 x 0.8 (cây 6 m) (`VMC-SUS-D2808`) | 180 m | 21.3 m | 21.8 m | 43.0 m (8 cây 6 m) | 132 m (22 cây) |
| 13 | Khớp nối VMC-HJ-10W (`HJ-10`) | 60 bộ | 18 | 20 | 38 | 22 |
| 14 | Khớp nối VMC-HJ-3W (`HJ-3`) | 60 bộ | 2 | 0 | 2 | 58 |
| 15 | Khớp nối VMC-HJ-4W (`HJ-4`) | 20 bộ | 0 | 0 | 0 | 20 |
| 16 | Khớp nối VMC-HJ-2W (`HJ-2`) | 20 bộ | 4 | 8 | 12 | 8 |
| 17 | Khớp 90° VMC-HJ-90W (`VMC-HJ-90W`) | 20 bộ | 0 | 0 | 0 | 20 |
| 18 | Chân inox đặc Ø60xM12xL100 (`VMC-LFM-60-12-100S`) | 40 cái | 6 | 4 | 10 | 30 |
| 19 | Nắp bịt đầu ống inox D28 (`VMC-EC-D28`) | 50 cái | 6 | 4 | 10 | 40 |

Không dùng: `PM-4011C` (đầu nối máng, không cần vì mỗi ray là 1 đoạn liền), Placon 80 `PL-801M_WL` + `PM-8010A/BR` (để dành, xem phương án trong README), `VMC-HJ-90W`, `HJ-3` chỉ dùng 2, `HJ-4` không dùng; bảng tên `NP-0215` không vẽ (treo tùy chỗ).

## Ốc vít ngoài PR (mua lẻ)

| Mã | Dùng cho | FR | DC | Tổng |
|---|---|---:|---:|---:|
| `NU-0400` | Đai ốc M4 | 32 | 36 | 68 |
| `NU-0600 (PM)` | Đai ốc M6 cho bulông PM | 32 | 8 | 40 |
| `TS-0440` | Bulông M4x40 xuyên ống (chống trượt) | 32 | 36 | 68 |
| `WB-0612` | Bulông M6x12 bắt máng Placon vào PM | 16 | 4 | 20 |
| `WB-0640` | Bulông M6x40 kẹp PM vào ống | 16 | 4 | 20 |

Bulông M6x25 + đai ốc M6 đi kèm bộ khớp HJ (không tính ở đây). Mã `WB-06xx`, `TS-0440` là mã giả định theo kiểu Logiform; bulông M4 xuyên có thể bỏ nếu kẹp chặt đủ, nhưng ống inox 0.8 mỏng nên nên giữ.

## Bảng cắt ống inox (cây 6 m, mạch cắt 3 mm)

- Cây 1: 1419.5 + 1419.5 + 1419.5 + 1419.5 (thừa 310)
- Cây 2: 1419.5 + 1419.5 + 1417 + 1417 (thừa 315)
- Cây 3: 1417 + 1417 + 1417 + 1417 (thừa 320)
- Cây 4: 1349.9 + 1349.9 + 1349.9 + 1349.9 + 542.4 (thừa 43)
- Cây 5: 900.2 + 900.2 + 900.2 + 900.2 + 802.9 + 802.9 + 610 (thừa 162)
- Cây 6: 802.9 + 802.9 + 802.9 + 802.9 + 610 + 542.4 + 542 + 542 + 496 (thừa 29)
- Cây 7: 496 + 496 + 496 + 496 + 496 + 496 + 496 + 402 + 402 + 402 + 402 + 402 + 402 (thừa 77)
- Cây 8: 402 + 402 + 402 + 402 + 402 + 402 (thừa 3570)

## Bảng cắt Placon PL-401F_WM (thanh 4 m)

- Thanh 1: 1455.9 (FR) + 1455.9 (FR) + 648.4 (FR) (thừa 431)
- Thanh 2: 1455.9 (FR) + 1455.9 (FR) + 648.4 (FR) (thừa 431)
- Thanh 3: 1455.1 (DC) + 1455.1 (DC) + 648 (FR) (thừa 433)
- Thanh 4: 1455.1 (DC) + 1455.1 (DC) + 648 (FR) (thừa 433)

## Chi tiết từng đoạn

### FR-2200-1L-PR

| Ống inox L (mm) | SL | Dùng cho |
|---:|---:|---|
| 1417 | 2 | thanh giằng dưới dọc |
| 1349.9 | 4 | thanh dẫn hướng tầng hồi, thanh dẫn hướng tầng tiến |
| 802.9 | 6 | cột |
| 610 | 2 | thanh giằng dưới dọc |
| 542.4 | 2 | thanh dẫn hướng tầng hồi |
| 542 | 2 | thanh dẫn hướng tầng tiến |
| 402 | 12 | thanh chặn sau vị trí OP, thanh chặn tầng hồi, thanh chặn tầng tiến (vị trí bơm dầu), thanh giằng dưới ngang, thanh đỡ Placon tầng hồi nối 2 đoạn ray, thanh đỡ Placon tầng hồi sau, thanh đỡ Placon tầng hồi trước, thanh đỡ Placon tầng tiến nối OP, thanh đỡ Placon tầng tiến sau, thanh đỡ Placon tầng tiến trước |

| Placon L (mm) | SL | Dùng cho |
|---:|---:|---|
| 1455.9 | 4 | Placon PL-401F_WM tầng hồi (đoạn 1), Placon PL-401F_WM tầng tiến (đoạn dốc) |
| 648.4 | 2 | Placon PL-401F_WM tầng hồi (đoạn 2) |
| 648 | 2 | Placon PL-401F_WM tầng tiến (đoạn phẳng OP) |

### DC-1520-4L-PR

| Ống inox L (mm) | SL | Dùng cho |
|---:|---:|---|
| 1419.5 | 6 | ống dẫn hướng làn A, ống dẫn hướng làn B |
| 1417 | 4 | thanh dọc giằng đáy, thanh dọc khung trên |
| 900.2 | 4 | cột |
| 496 | 8 | thanh ngang G đầu 1 (dẫn hướng làn vào), thanh ngang G đầu 2 (dẫn hướng làn vào), thanh ngang P đầu 1 (đầu ra + chặn + dẫn hướng làn ra), thanh ngang P đầu 2 (đầu ra + chặn + dẫn hướng làn ra), thanh ngang Q đầu 1 (móc đầu vào), thanh ngang Q đầu 2 (móc đầu vào), thanh ngang giằng đáy đầu 1, thanh ngang giằng đáy đầu 2 |

| Placon L (mm) | SL | Dùng cho |
|---:|---:|---|
| 1455.1 | 4 | Placon PL-401F_WM làn A1, Placon PL-401F_WM làn A2, Placon PL-401F_WM làn B1, Placon PL-401F_WM làn B2 |
