# Khối lượng và tải an toàn DC-1010-2S-PR

Giá door closer 2 làn tấm inox dốc ngược nhau, đẩy nối đuôi (`lib/dc_sheet_rack.py`). Script: `freecadcmd scripts/draw_dc_sheet.py` (tính trong `lib/rack_loads.py`, hàm `dcs_run`). Bản vẽ: `docs/drawings/DC-1010-2S-PR_2D.pdf` (tờ 1 bản vẽ A3 1:10, tờ 2 khối lượng + tải).

## Khối lượng giá

Tính từ thể tích model × khối lượng riêng (inox 7.93, thép 7.85, nhựa 1.2–1.4 g/cm³).

| Vật tư | kg |
|---|---:|
| Ống inox Ø28×0.8 | 10.66 |
| Khớp HJ (thép) | 5.37 |
| Bạc nhựa PJ-140A | 0.22 |
| Chân inox + bích ren | 1.80 |
| Bulông, đai ốc | 0.70 |
| Nút bịt | 0.03 |
| Tấm inox (khay cắt đôi) | 4.36 |
| **Tổng giá (rỗng)** | **23.14** |
| Đầy tải (30 thân × 2 kg) | 83.1 |

## Cách tính tải

- Thân door closer **2 kg (giả định, chưa cân)**, 240×50×70, nằm ngang làn, 15 thân/làn, 2 làn.
- Mỗi làn 1 dải tấm gác trên 2 ống đỡ Ø28 tựa khớp HJ-10 ở 2 đầu (thanh G, P); tải làn chia cho 2 ống theo đòn bẩy quanh tâm thân.
- Tấm giữa 2 ống đỡ: coi thân mềm, tải trải đều theo chiều dài thân (bảo thủ: thân cứng thì gác lên 2 ống).
- Ống chặn: lực tay đẩy 15 kgf + trọng lượng cả làn theo dốc (bỏ qua ma sát), công-xôn từ khớp HJ-10 trên ống dẫn hướng tới tâm thân.
- Hệ số tải động ×1.5; ứng suất cho phép = giới hạn chảy / 1.67.

## Kết quả (thân 2 kg)

| Cấu kiện / kiểm tra | Giá trị | Cho phép | Tỉ số | Thân tối đa |
|---|---:|---:|---:|---:|
| Ống đỡ tấm (nhịp 984, 57 % tải làn): ứng suất | 84.4 MPa | 164.7 | 0.51 | 3.9 kg |
| Ống đỡ tấm: độ võng | 2.1 mm | 3.3 | 0.63 | 3.2 kg |
| Tấm inox 1 mm giữa 2 ống đỡ (cách 194) (coi thân mềm, bảo thủ) | 68.9 MPa | 122.8 | 0.56 | 3.6 kg |
| Thanh ngang G / P (đỡ 2 ống của 1 làn) | 72.3 MPa | 164.7 | 0.44 | 4.6 kg |
| Ống chặn đầu ra (công-xôn từ ống dẫn hướng) (lực đẩy tay 15 kgf + cả làn trượt) | 96.9 MPa | 164.7 | 0.59 | 11.6 kg |
| Ống dẫn hướng (mô-men từ ống chặn) | 87.2 MPa | 164.7 | 0.53 | 14.2 kg |
| Cột: nén (ứng suất) | 4.5 MPa | 164.7 | 0.03 | 101.2 kg |
| Cột: mất ổn định (Euler, hệ số 3) (chiều dài tính toán 1966 mm (K = 2)) | 305.9 N | 1039.3 | 0.29 | 8.6 kg |
| Chân M12: tải 1 chân (giới hạn 300 kg/chân giả định) | 31.2 kg | 300.0 | 0.10 | 25.9 kg |

**Quyết định:** Ống đỡ tấm: độ võng → mỗi thân tối đa **3.2 kg**.

## Lực đẩy khi làn đầy (15 thân, dốc 5°)

- lót UHMW-PE (ma sát 0.12–0.18): ≈ 1.0–2.8 kgf.
- inox trần / thân nhôm (ma sát 0.3–0.4): ≈ 6.4–9.3 kgf.
- Ma sát nhỏ hơn tan 5° = 0.087 thì thân tự trượt: thử thật rồi chỉnh dốc.

## Lật ngang

Đẩy ngang ở 936 mm: giá rỗng ≈ 9 kgf, đầy (83 kg) ≈ 32 kgf là nhấc chân 1 bên. Giá đặt tự do: không kéo / đẩy ngang mạnh khi rỗng.

## Chưa tính / phải thử

- Khối lượng thân thật, độ dày tấm thật (đang giả định).
- Sức kẹp khớp HJ: khớp chặn trên ống dẫn hướng nhận lực dọc ống, giữ bằng bulông M4 xuyên ống.
- Thử: xếp đầy, đẩy thử (nặng → lót PE / tăng dốc; tự trượt → giảm dốc); đẩy mạnh 10 lần; để đầy 4 giờ.
