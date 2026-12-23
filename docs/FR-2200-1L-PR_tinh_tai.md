# Tính tải an toàn FR-2200-1L-PR

Script: `freecadcmd scripts/draw_pr_rack.py` (tính trong `lib/rack_loads.py`). Bản vẽ: `docs/drawings/FR-2200-1L-PR_2D.pdf` (tờ 1 bản vẽ, tờ 2 tính tải).

## Cách tính

- Thùng H150 610×420×150, tham chiếu **30 kg**, mỗi thùng nằm trên 2 ray (mỗi ray 1/2 tải, rải đều trên 610 mm).
- Thùng (1 thùng hoặc 2 thùng nối đuôi) chạy qua mọi vị trí của từng nhịp ray, bước 10 mm; lấy mô-men, độ võng, phản lực lớn nhất.
- Ray nhịp dài là dầm liên tục 2 nhịp gác trên ống đỡ giữa (gối cứng); kiểm tra thêm trường hợp ống giữa không chạm ray (chân cột giữa chưa chỉnh).
- Ống ngang (đỡ giữa, đỡ đầu ray) tựa khớp 2 đầu tại 2 cột, tải ray đặt cách cột 236 − khoảng lệch ray.
- Hệ số tải động ×1.5; ứng suất cho phép = giới hạn chảy / 1.67; độ võng ray ≤ nhịp / 300 (tải tĩnh).
- Máng PL-401F: thép fy 205 MPa, E 200 GPa, A 139.9 mm², I 19858 mm⁴, thớ xa 21.3 mm (đo trên model). Ống SUS201 Ø28×0.8: fy 275 MPa, E 193 GPa.
- Tầng hồi tính với thùng đầy như tầng tiến (thực tế chỉ chở thùng rỗng).

## Khối lượng giá

Tính từ thể tích model × khối lượng riêng (inox 7.93, thép 7.85, nhựa 1.2–1.4 g/cm³).

| Vật tư | kg |
|---|---:|
| Ống inox Ø28×0.8 | 11.71 |
| Khớp HJ (thép) | 8.12 |
| Máng Placon (thép) | 9.11 |
| Con lăn (nhựa) | 4.46 |
| Trục con lăn (thép) | 2.06 |
| Đầu đỡ PM-4010A/BR | 2.13 |
| Chân inox + bích ren | 3.60 |
| Bulông, đai ốc | 1.07 |
| Nút bịt | 0.03 |
| **Tổng giá (rỗng)** | **42.29** |
| Đầy tải (3 thùng 30 kg + 3 thùng rỗng) | 138.3 |

## Kết quả (thùng 30 kg)

| Cấu kiện / kiểm tra | Giá trị | Cho phép | Tỉ số | Thùng tối đa |
|---|---:|---:|---:|---:|
| Ray tầng tiến 0→1487 (đỡ giữa): ứng suất | 25.1 MPa | 122.8 | 0.20 | 147 kg |
| Ray tầng tiến 0→1487 (đỡ giữa): độ võng | 0.2 mm | 2.5 | 0.07 | 453 kg |
| Ray tầng tiến 0→1487 nếu ống giữa không chạm: ứng suất (chân cột giữa chưa chỉnh) | 103.8 MPa | 122.8 | 0.85 | 35 kg |
| Ray tầng tiến 1487→2167: ứng suất | 22.2 MPa | 122.8 | 0.18 | 166 kg |
| Ray tầng tiến 1487→2167: độ võng | 0.2 mm | 2.3 | 0.07 | 408 kg |
| Ray tầng hồi 0→1487 (đỡ giữa): ứng suất | 25.1 MPa | 122.8 | 0.20 | 147 kg |
| Ray tầng hồi 0→1487 (đỡ giữa): độ võng | 0.2 mm | 2.5 | 0.07 | 453 kg |
| Ray tầng hồi 0→1487 nếu ống giữa không chạm: ứng suất (chân cột giữa chưa chỉnh) | 103.8 MPa | 122.8 | 0.85 | 35 kg |
| Ray tầng hồi 1487→2167: ứng suất | 22.2 MPa | 122.8 | 0.18 | 166 kg |
| Ray tầng hồi 1487→2167: độ võng | 0.2 mm | 2.3 | 0.07 | 407 kg |
| Ống đỡ giữa nhịp tầng tiến | 68.6 MPa | 164.7 | 0.42 | 72 kg |
| Ống đỡ giữa nhịp tầng hồi | 68.6 MPa | 164.7 | 0.42 | 72 kg |
| Ống đỡ đầu ray tầng tiến x = 0 | 24.6 MPa | 164.7 | 0.15 | 201 kg |
| Ống đỡ đầu ray tầng tiến x = 1487 | 63.3 MPa | 164.7 | 0.38 | 78 kg |
| Ống đỡ đầu ray tầng tiến x = 2167 | 39.3 MPa | 164.7 | 0.24 | 126 kg |
| Ống đỡ đầu ray tầng hồi x = 0 | 24.6 MPa | 164.7 | 0.15 | 201 kg |
| Ống đỡ đầu ray tầng hồi x = 1487 | 63.3 MPa | 164.7 | 0.38 | 78 kg |
| Ống đỡ đầu ray tầng hồi x = 2167 | 39.3 MPa | 164.7 | 0.24 | 126 kg |
| Cột: nén (ứng suất) | 10.6 MPa | 164.7 | 0.06 | 467 kg |
| Cột: mất ổn định (lực tới hạn Euler, hệ số 3) (chiều dài tính toán 1714 mm (K = 2)) | 723.4 N | 1366.9 | 0.53 | 57 kg |
| Chân M12: tải 1 chân (giới hạn 300 kg/chân giả định, chưa có số của hãng) | 73.7 kg | 300.0 | 0.25 | 122 kg |

**Quyết định:** Ray tầng tiến 0→1487 nếu ống giữa không chạm: ứng suất → thùng tối đa **35 kg**. Khi ống đỡ giữa chạm ray đúng, cấu kiện yếu nhất còn lại cho phép tới 57 kg.

## Va đập vào chặn

Làn trống, thùng trôi từ cuối đoạn dốc tới chặn: vận tốc ≈ 0.59 m/s (cản lăn 1.5 %), năng lượng 5.1 J. Lực va phụ thuộc độ cứng của ống chặn + thành thùng (giả định):

- 100 N/mm → lực 1014 N (103 kgf), ứng suất ống chặn 108 MPa (cho phép 165, giới hạn chảy 275).
- 300 N/mm → lực 1756 N (179 kgf), ứng suất ống chặn 186 MPa (cho phép 165, giới hạn chảy 275).

Đây là trường hợp bất lợi nhất và phụ thuộc giả định độ cứng, nên phải thử thật. Khi làn đã có thùng, thùng sau đập vào thùng trước nên nhẹ hơn nhiều.

## Lật ngang

Khối lượng khung ≈ 42 kg. Lực đẩy ngang làn ở độ cao 752 mm làm nhấc chân 1 bên: giá rỗng ≈ 130 N (13 kgf), giá đầy (138 kg) ≈ 426 N (43 kgf). Đặt giá áp tường / bàn thao tác hoặc bắt chân xuống sàn.

## Chưa tính (không có số của hãng)

- Sức kẹp khớp HJ, kể cả HJ-1, trên ống inox trơn (cổ ôm trượt trên ống): thử theo mục dưới trước khi lắp hết. Không thay HJ-1 bằng HJ-10: khớp xoay, siết hết vẫn tuột trên cột.
- Tải định mức đầu đỡ PM-4010A/BR, tải con lăn.
- Bóp méo ống inox 0.8 mm tại chỗ kẹp nếu siết quá tay.

## Thử tải trước khi dùng

1. Chỉnh chân 2 cột giữa sao cho ống đỡ vừa chạm đáy ray (không hở, không kích ray lên).
2. Vạch dấu bút lên ống sát mỗi khớp.
3. Đặt 3 thùng 30 kg ở tầng trên, để 4 giờ.
4. Làn trống, thả 1 thùng từ vị trí OP cho trôi vào chặn, 10 lần.
5. Đạt nếu: khớp không lệch vạch, ray không võng vĩnh viễn, ống chặn không cong, bulông không lỏng. Kiểm tra lại vạch dấu sau 1 tuần sử dụng.
