# Bàn giao: Giá FIFO inox nhiều làn cho thân door closer

Tài liệu này để Antigravity (hoặc người khác) làm tiếp. Mọi con số dưới đây là **ước tính / giả định**, chưa đo thực tế. Mục "Cần xác nhận" ghi những gì phải đo trước khi chốt thiết kế.

## 1. Bài toán

- Có 2 trạm làm việc sát nhau, giữa có 1 bàn thao tác. Sau 2 bàn cần 1 giá FIFO gồm **2 chiều ngược nhau** (nhóm làn A chạy Đầu 1 → Đầu 2, nhóm làn B chạy Đầu 2 → Đầu 1) để chứa thân door closer.
- Khung làm bằng **ống thép bọc nhựa Ø28** (hệ Logiform / Creform). Repo này đã có thư viện CAD khớp nối Ø28 (`lib/`, `models/hj2/`, xem `README.md` gốc).
- Chiều dài làn: **~1,5 m**. Cần chứa **~12 con mỗi chiều**.
- Người dùng muốn dùng **tấm phẳng (inox), không dùng con lăn**, công nhân **đẩy tay**, con sau đẩy con trước (push-through). Họ **chưa có tấm PE** và muốn test bằng tấm inox có sẵn trước.

## 2. Quyết định đã chốt (theo trao đổi)

| # | Quyết định | Lý do |
|---|---|---|
| 1 | Tấm phẳng inox, đẩy tay | Rẻ, đơn giản; người dùng đã có inox |
| 2 | **Thân xếp dọc** theo làn (không xếp ngang) | Xếp ngang 28 con/làn → lực đẩy 20–27 kgf trên inox, quá nặng; xếp dọc chỉ ~6 con/làn → ~5–7 kgf |
| 3 | **4 làn** (A1, A2, B1, B2) × 6 con = 12 con mỗi chiều, chia trên **1 tấm inox nằm ngang (0°)** | Lực đẩy nhỏ nên không cần dốc → 2 chiều dùng chung 1 tấm |
| 4 | Test inox trước; không đạt thì dán dải PE/UHMW mỏng lên inox | Tiết kiệm; PE không dán keo thường được, nên bắt vít/kẹp mép hoặc dùng băng keo 2 mặt chuyên cho PE |

Các hướng đã xét và **loại / để dành**:
- Trượt dốc 12–18° (tự chảy): loại, 2 đầu chênh 31–46 cm, va đập mạnh ở chặn.
- Con lăn thanh **P80** (bản rộng 80 mm): dùng được nếu bước con lăn ≤ ~25 mm khi xếp ngang; xếp dọc thì không lo bước. Để dành làm phương án nâng cấp nếu muốn hàng tự xuống đầu ra (dốc ~2–3°, mỗi làn 1 thanh P80). Chưa tìm được thông số P80 trên mạng → phải hỏi nhà cung cấp.

## 3. Thiết kế hiện tại (xem `images/gia_inox_nhieu_lan.png`)

- Khung: 4 cột Ø28, mặt inox cao ~**900 mm**, dài **1500 mm**, sâu ~**290 mm**. 2 ống dọc + 3 thanh ngang đỡ tấm.
- Làn rộng **60 mm** (thân rộng ~50 + hở ~5 mm mỗi bên), vách ngăn cao ~**35 mm**, bước làn **65 mm**. 5 vách; vách giữa tách nhóm A / nhóm B.
- Đầu ra mỗi làn: tấm chặn + **đệm PU/cao su**.
- Móc kéo treo ở mỗi đầu ra, dùng khi con kế tiếp lùi sâu trong làn (hàng không tự xuống đầu ra).
- Quy tắc FIFO: lấy hết làn này mới sang làn kia (A1 → A2 → A1…, B1 → B2 → B1…); làn nào vừa hết thì trạm trước làm đầy lại; mỗi lần bỏ vào đẩy cả hàng sát chặn.

## 4. Giả định dùng khi vẽ / tính (chưa đo)

- Thân door closer: **240 × 50 × 70 mm** (dài × rộng/dày × cao), **~2 kg**; model ngắn nhất ~180 mm.
- Ma sát nhôm trên inox khô μ ≈ 0,45–0,6 → lực đẩy 1 làn đầy (12 kg) ≈ **5–7 kgf**.
- Nhôm trơn trên nhôm μ ≈ 1,0–1,3; PE/UHMW μ ≈ 0,15–0,25 (dùng cho phương án dán PE).
- Thân dính dầu sẽ trơn hơn nhiều → đây là rủi ro cho kiểu "mặt phẳng, dốc nhỏ" (hàng có thể tự trượt nếu dốc lớn).

## 5. Cần xác nhận trước khi chốt (làm theo thứ tự)

1. **Kích thước thật** của các model door closer: dài / rộng / cao / khối lượng (ngắn nhất & dài nhất). Bề rộng quyết định bề rộng làn và việc sâu 290 mm có đủ 4 làn không.
2. Thân có **trục, van, ren, gân** nhô ra ở 2 đầu hoặc đáy không (ảnh hưởng chỗ 2 con chạm nhau và xước/kẹt).
3. **Đo góc trượt**: đặt 1 thân lên tấm inox, nâng dần 1 đầu tới khi trượt; đo cả khô và dính dầu. Dốc làm việc (nếu cần) = góc trượt nhỏ nhất − 3°.
4. **Chạy thử 1 làn đầy** (6 con) 1–2 ngày: đẩy có nhẹ không, có giật (stick-slip) không, đáy thân có xước, inox có bám vệt đen không.
5. Chiều cao bàn / tầm với của 2 trạm → xác nhận mặt inox ~900 mm hợp lý.
6. Số con cần chứa mỗi chiều: hiện 12 (có thể thêm làn hoặc làm sâu thêm).

## 6. Việc tiếp theo gợi ý cho Antigravity

1. Dựng **mô hình CAD thật bằng FreeCAD** của giá này, dùng thư viện Ø28 có sẵn (`lib/config.py`, `lib/pipe.py`, `lib/joints/`). Các hình trong `images/` chỉ là minh hoạ SVG, **không phải mô hình CAD** có kích thước chính xác.
2. Lập **BOM**: số ống Ø28 theo chiều dài, khớp nối (HJ-2, HJ-1…), chân tăng chỉnh, tấm inox (kích thước + độ dày), nẹp/vách ngăn (inox chấn chữ L hoặc thanh nhựa), tấm chặn + đệm, móc kéo.
3. Cập nhật bản vẽ sau khi có kích thước thật (mục 5). Các script trong `scripts/` có tham số ở đầu file (`BL, BW, BH`, `LANE_W`, `WALL_H`, `H`, `L`, `DEPTH`) để chỉnh rồi dựng lại.
4. Nếu test inox không đạt: thêm dải PE/UHMW 1–2 mm (ví dụ HDPE 2 mm, giá tham khảo ~0,3–0,4 triệu/tấm 1220×2440) kẹp mép bằng nẹp, bắt vít ở 2 đầu tấm.
5. Phương án nâng cấp: mỗi làn 1 thanh con lăn P80, dốc 2–3° để hàng tự xuống đầu ra (cần hỏi bước con lăn và tải trọng của P80).

## 7. Các file

```text
handoff/fifo-door-closer/
├── HANDOFF.md                  # file này
├── images/
│   ├── gia_inox_nhieu_lan.png  # THIẾT KẾ HIỆN TẠI: 4 làn xếp dọc, 12 con/chiều
│   ├── lan_day_inox.png        # làn đẩy xếp ngang trên inox (đã bị thay bằng xếp dọc)
│   ├── lan_p80_3_phuong_an.png # 3 cách bố trí thanh con lăn P80 (phương án nâng cấp)
│   └── fifo_minh_hoa.png       # bản đầu: so sánh trượt dốc 15° và con lăn 4°
└── scripts/                    # script Python → SVG, render PNG bằng playwright
    ├── build_all.sh            # dựng lại cả 4 hình
    ├── render.js
    ├── helpers_part.py         # hàm chiếu xiên + vẽ ống/hộp dùng chung
    └── make_*.py
```

Dựng lại hình: `bash scripts/build_all.sh` (cần `python3`, `node` và `playwright`).

## 8. Lưu ý

- Giá tham khảo tấm PE/HDPE tìm trên mạng là giá niêm yết cũ, chưa VAT; cần hỏi lại nhà cung cấp.
- Chưa commit/push gì lên git; thư mục `handoff/` mới chỉ nằm trong working tree.
