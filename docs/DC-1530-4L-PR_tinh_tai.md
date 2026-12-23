# Khối lượng và tải an toàn DC-1530-4L-PR

Script: `freecadcmd scripts/draw_dc_rack.py` (tính trong `lib/rack_loads.py`, hàm `dc_run`). Bản vẽ: `docs/drawings/DC-1530-4L-PR_2D.pdf` (tờ 1 bản vẽ A3 1:7.5, tờ 2 khối lượng + tải).

## Khối lượng giá

Tính từ thể tích model × khối lượng riêng (inox 7.93, thép 7.85, nhựa 1.2–1.4 g/cm³).

| Vật tư | kg |
|---|---:|
| Ống inox Ø28×0.8 | 11.17 |
| Khớp HJ (thép) | 4.31 |
| Bạc nhựa PJ-140A | 0.10 |
| Máng Placon (thép) | 6.36 |
| Con lăn (nhựa) | 3.15 |
| Trục con lăn (thép) | 1.46 |
| Đầu đỡ PM-4010A/BR | 1.11 |
| Chân inox + bích ren | 1.80 |
| Bulông, đai ốc | 0.60 |
| **Tổng giá (rỗng)** | **30.06** |
| Đầy tải (24 thân × 2 kg) | 78.1 |

## Cách tính tải

- Thân door closer **2 kg (giả định, chưa cân)**, 240×50×70, nằm dọc trên **1 ray** PL-401F mỗi làn, 6 thân/làn, 4 làn.
- Ray tựa 2 đầu (PM-4010BR trên thanh P và G); 1 → 6 thân nối đuôi chạy qua mọi vị trí, lấy bất lợi nhất.
- Thanh P / G: ống Ø28 tựa khớp 2 đầu tại 2 cột, phản lực của 2 làn đặt ở tâm làn.
- Hệ số tải động ×1.5; ứng suất cho phép = giới hạn chảy / 1.67; vật liệu như `docs/FR-2200-1L-PR_tinh_tai.md`.

## Kết quả (thân 2 kg)

| Cấu kiện / kiểm tra | Giá trị | Cho phép | Tỉ số | Thân tối đa |
|---|---:|---:|---:|---:|
| Ray làn (1 ray, nhịp 1499): ứng suất | 36.6 MPa | 122.8 | 0.30 | 7 kg |
| Ray làn: độ võng | 1.3 mm | 5.0 | 0.27 | 7 kg |
| Thanh ngang P (đầu ra, chặn) | 43.3 MPa | 164.7 | 0.26 | 8 kg |
| Thanh ngang G (đầu vào) | 43.3 MPa | 164.7 | 0.26 | 8 kg |
| Cột: nén (ứng suất) | 4.2 MPa | 164.7 | 0.03 | 128 kg |
| Cột: mất ổn định (Euler, hệ số 3) (chiều dài tính toán 1948 mm (K = 2)) | 287.1 N | 1058.2 | 0.27 | 11 kg |
| Chân M12: tải 1 chân (giới hạn 300 kg/chân giả định) | 29.3 kg | 300.0 | 0.10 | 32 kg |

**Quyết định:** Ray làn (1 ray, nhịp 1499): ứng suất → mỗi thân tối đa **7 kg**.

## Va đập vào chặn

Làn trống, 1 thân trôi từ đầu vào: ≈ 1.01 m/s, 1.02 J.
- có đệm cao su 3–5 mm: 50 N/mm (giả định) → 319 N (33 kgf), ứng suất thanh P 95 MPa (cho phép 165, chảy 275).
- ống trần, thân kim loại: 300 N/mm (giả định) → 782 N (80 kgf), ứng suất thanh P 233 MPa (cho phép 165, chảy 275).

**Bắt buộc dán đệm cao su 3–5 mm** lên ống P / mặt PM-4010BR chỗ thân chạm: không đệm thì va đập có thể làm cong ống P theo thời gian (và ồn, trầy thân).

## Lật ngang

Đẩy ngang ở 946 mm: giá rỗng ≈ 9 kgf, đầy (78 kg) ≈ 23 kgf là nhấc chân 1 bên. Đặt giá áp bàn / tường hoặc bắt chân xuống sàn.

## Chưa tính / phải thử

- Khối lượng thân thật (đang giả định).
- Sức kẹp khớp HJ, tải đầu đỡ PM-4010BR, tải con lăn (không có số của hãng).
- Con lăn PL-401F dài 26 mm: thân rộng 50 nằm trên 1 hàng con lăn, ống dẫn hướng giữ thân không lật.
- Thử: thân phải tự trôi hết làn ở 3.3°; xếp đầy 4 làn để 4 giờ; thả vào làn trống 10 lần; kiểm tra khớp (vạch dấu), ray, bulông.
