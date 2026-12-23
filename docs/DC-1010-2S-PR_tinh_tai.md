# Khối lượng và tải an toàn DC-1010-2S-PR

Giá door closer 2 làn tấm inox dốc ngược nhau, đẩy thùng A3 nối đuôi (`lib/dc_sheet_rack.py`). Script: `freecadcmd scripts/draw_dc_sheet.py` (tính trong `lib/rack_loads.py`, hàm `dcs_run`). Bản vẽ: `docs/drawings/DC-1010-2S-PR_2D.pdf` (tờ 1 bản vẽ A3 1:10, tờ 2 khối lượng + tải).

## Khối lượng giá

Tính từ thể tích model × khối lượng riêng (inox 7.93, thép 7.85, nhựa 1.2–1.4 g/cm³).

| Vật tư | kg |
|---|---:|
| Ống inox Ø28×0.8 | 7.80 |
| Khớp HJ (thép) | 4.34 |
| Chân inox + bích ren | 2.70 |
| Bulông, đai ốc | 0.60 |
| Nút bịt | 0.01 |
| Tấm inox (khay cắt đôi) | 4.36 |
| Nẹp V nhôm | 0.26 |
| **Tổng giá (rỗng)** | **20.08** |
| Đầy tải (4 thùng × 10.8 kg) | 63.4 |

## Cách tính tải

- Thùng A3 đầy **10.8 kg** = 5 thân × 2 kg (**giả định, chưa cân**, 240×50×70, xếp 1 lớp) + vỏ 0.83 kg; 2 thùng/làn, 2 làn.
- Mỗi làn 1 dải tấm gác trên 2 ống đỡ Ø28 tựa khớp HJ-1 ở 2 đầu (nửa thanh ngang G, P); tải làn chia cho 2 ống theo đòn bẩy khi thùng lệch hết về 1 bên lòng làn.
- Tấm giữa 2 ống đỡ: coi đáy thùng mềm, tải trải đều theo đáy (bảo thủ: đáy cứng thì gác lên 2 ống).
- Viền chặn: lực tay đẩy 15 kgf + trọng lượng cả làn theo dốc (bỏ qua ma sát), đặt ở mép viền.
- Cột giữa nhận phần tải của cả 2 làn.
- Hệ số tải động ×1.5; ứng suất cho phép = giới hạn chảy / 1.67.

## Kết quả (thùng đầy 10.8 kg)

| Cấu kiện / kiểm tra | Giá trị | Cho phép | Tỉ số | Thùng tối đa |
|---|---:|---:|---:|---:|
| Ống đỡ tấm (nhịp 984, 62 % tải làn): ứng suất (thùng lệch hết 1 bên) | 66.7 MPa | 164.7 | 0.41 | 26.7 kg |
| Ống đỡ tấm: độ võng | 1.7 mm | 3.3 | 0.51 | 21.3 kg |
| Tấm inox 1 mm giữa 2 ống đỡ (cách 184) (coi đáy thùng mềm, bảo thủ) | 53.6 MPa | 122.8 | 0.44 | 24.8 kg |
| Thanh ngang G / P (nhịp 360) | 23.0 MPa | 164.7 | 0.14 | 77.6 kg |
| Viền 15 mm chặn đầu ra (tay đẩy 15 kgf + cả làn trượt, đặt ở mép viền) | 82.6 MPa | 122.8 | 0.67 | 58.7 kg |
| Cột giữa: nén (ứng suất) | 4.2 MPa | 164.7 | 0.03 | 514.2 kg |
| Cột giữa: mất ổn định (Euler, hệ số 3) (chiều dài tính toán 1882 mm (K = 2)) | 285.3 N | 1134.7 | 0.25 | 49.8 kg |
| Chân M12: tải 1 chân (giới hạn 300 kg/chân giả định) | 29.1 kg | 300.0 | 0.10 | 132.8 kg |

**Quyết định:** Ống đỡ tấm: độ võng → mỗi thùng đầy tối đa **21.3 kg** (cả vỏ).

## Lực đẩy khi làn đầy (2 thùng, dốc 5°)

- đáy thùng PP trên inox trần (ma sát 0.25–0.35): ≈ 3.5–5.7 kgf.
- đáy thùng PP trên lót UHMW-PE (ma sát 0.15–0.25): ≈ 1.3–3.5 kgf.
- Ma sát nhỏ hơn tan 5° = 0.087 (mặt dính dầu / ướt) thì thùng tự trượt xuống chặn.
- Thùng đầu đã chạm chặn mà đẩy quá ≈ 12 kgf ở miệng thùng thì nó chúi qua viền: chạm chặn là dừng tay.

## Lật ngang

Đẩy ngang ở 933 mm: giá rỗng ≈ 8 kgf, đầy (63 kg) ≈ 24 kgf là nhấc chân 1 bên. Giá đặt tự do: không kéo / đẩy ngang mạnh khi rỗng.

## Chưa tính / phải thử

- Khối lượng thân thật, đáy thùng A3 thật, độ dày tấm thật (đang giả định).
- Sức kẹp khớp HJ, kể cả HJ-1, trên ống inox trơn: thử theo mục dưới trước khi lắp hết. Không thay HJ-1 bằng HJ-10: khớp xoay, siết hết vẫn tuột trên cột.
- Độ cứng đáy thùng.
- Thử: làn đầy, đẩy thùng cuối; đẩy vào chặn 10 lần (thùng đầu không chúi qua viền); vạch dấu lên ống sát mỗi khớp rồi để đầy 4 giờ, vạch không lệch mới đạt.
