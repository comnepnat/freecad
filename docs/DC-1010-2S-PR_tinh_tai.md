# Khối lượng và tải an toàn DC-1010-2S-PR

Giá door closer 2 làn tấm inox dốc ngược nhau, đẩy nối đuôi (`lib/dc_sheet_rack.py`). Script: `freecadcmd scripts/draw_dc_sheet.py` (tính trong `lib/rack_loads.py`, hàm `dcs_run`). Bản vẽ: `docs/drawings/DC-1010-2S-PR_2D.pdf` (tờ 1 bản vẽ A3 1:10, tờ 2 khối lượng + tải).

## Khối lượng giá

Tính từ thể tích model × khối lượng riêng (inox 7.93, thép 7.85, nhựa 1.2–1.4 g/cm³).

| Vật tư | kg |
|---|---:|
| Ống inox Ø28×0.8 | 7.75 |
| Khớp HJ (thép) | 4.32 |
| Bạc nhựa PJ-140A | 0.10 |
| Chân inox + bích ren | 2.70 |
| Bulông, đai ốc | 0.60 |
| Nút bịt | 0.01 |
| Tấm inox (khay cắt đôi) | 4.36 |
| Nẹp V nhôm | 0.51 |
| Lót UHMW-PE | 0.90 |
| **Tổng giá (rỗng)** | **21.25** |
| Đầy tải (32 thân × 2 kg) | 85.3 |

## Cách tính tải

- Thân door closer **2 kg (giả định, chưa cân)**, 240×50×70, nằm ngang làn, 16 thân/làn, 2 làn.
- Mỗi làn 1 dải tấm gác trên 2 ống đỡ Ø28 tựa khớp HJ-10 ở 2 đầu (nửa thanh ngang G, P); tải làn chia cho 2 ống theo đòn bẩy quanh tâm thân.
- Tấm giữa 2 ống đỡ: coi thân mềm, tải trải đều theo chiều dài thân (bảo thủ: thân cứng thì gác lên 2 ống).
- Ống chặn: lực tay đẩy 15 kgf + trọng lượng cả làn theo dốc (bỏ qua ma sát), đặt ở mép trên nẹp V40 (bất lợi nhất), không kể viền tấm phía sau đỡ.
- Cột giữa nhận phần tải của cả 2 làn.
- Hệ số tải động ×1.5; ứng suất cho phép = giới hạn chảy / 1.67.

## Kết quả (thân 2 kg)

| Cấu kiện / kiểm tra | Giá trị | Cho phép | Tỉ số | Thân tối đa |
|---|---:|---:|---:|---:|
| Ống đỡ tấm (nhịp 984, 53 % tải làn): ứng suất | 79.5 MPa | 164.7 | 0.48 | 4.1 kg |
| Ống đỡ tấm: độ võng | 2.0 mm | 3.3 | 0.60 | 3.3 kg |
| Tấm inox 1 mm giữa 2 ống đỡ (cách 174) (coi thân mềm, bảo thủ) | 55.7 MPa | 122.8 | 0.45 | 4.4 kg |
| Thanh ngang G / P (nhịp 350) | 27.7 MPa | 164.7 | 0.17 | 11.9 kg |
| Nẹp V40×2 chặn đầu ra (tay đẩy 15 kgf + cả làn trượt, đặt ở mép trên) | 50.5 MPa | 65.9 | 0.77 | 5.9 kg |
| Cột giữa: nén (ứng suất) | 4.9 MPa | 164.7 | 0.03 | 78.8 kg |
| Cột giữa: mất ổn định (Euler, hệ số 3) (chiều dài tính toán 1877 mm (K = 2)) | 336.3 N | 1140.1 | 0.30 | 7.7 kg |
| Chân M12: tải 1 chân (giới hạn 300 kg/chân giả định) | 34.3 kg | 300.0 | 0.11 | 20.3 kg |

**Quyết định:** Ống đỡ tấm: độ võng → mỗi thân tối đa **3.3 kg**.

## Lực đẩy khi làn đầy (16 thân, dốc 5°)

- lót UHMW-PE (ma sát 0.12–0.18): ≈ 1.0–2.9 kgf.
- inox trần / thân nhôm (ma sát 0.3–0.4): ≈ 6.8–10.0 kgf.
- Ma sát nhỏ hơn tan 5° = 0.087 thì thân tự trượt xuống chặn: phải thử với thân thật.

## Lật ngang

Đẩy ngang ở 933 mm: giá rỗng ≈ 8 kgf, đầy (85 kg) ≈ 32 kgf là nhấc chân 1 bên. Giá đặt tự do: không kéo / đẩy ngang mạnh khi rỗng.

## Chưa tính / phải thử

- Khối lượng thân thật, độ dày tấm thật (đang giả định).
- Sức kẹp khớp HJ, rive giữ nẹp V chặn.
- Thử: xếp đầy, đẩy thử thân cuối; đẩy mạnh 10 lần (thân đầu không lật qua chặn); để đầy 4 giờ.
