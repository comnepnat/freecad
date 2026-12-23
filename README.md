# Thư viện CAD 3D Khớp nối Ống Thép Bọc Nhựa Ø28 mm (FreeCAD)

Thư viện CAD tham số chuẩn lắp ráp (Assembly-Ready) dành cho hệ **ống thép bọc nhựa Ø28 mm** (chuẩn **Logiform / Creform**), xây dựng bằng Python API của **FreeCAD** (`freecadcmd`) để dựng hình B-Rep chính xác, kiểm tra va chạm tự động và xuất đồng bộ các định dạng `.FCStd`, `.STEP`, `.STL`.

![HJ-2 4-View Technical Preview](docs/images/hj2_views.png)

## 1. Quy ước gốc tọa độ lắp ráp (Assembly Datum)

Mọi bộ khớp nối trong thư viện sử dụng chung hệ tọa độ chuẩn để khi chèn vào bản vẽ lắp ráp khung/kệ chỉ cần gắn theo tâm trục ống:

- **Gốc `(0, 0, 0)`**: giao điểm của 3 đường tâm ống vuông góc.
- **Trục Z**: tâm ống xuyên thẳng đứng (`Ø28.0 mm`).
- **Trục +X và +Y**: tâm hai nhánh ống ngang (`Ø28.0 mm`), bắt đầu từ điểm chặn ống **`x = 35.0 mm`** / **`y = 35.0 mm`** (độ sâu ngậm ống chuẩn **`30.0 mm`** tới đầu khớp `65.0 mm`).

## 2. Thông số mẫu đầu tiên: Bộ khớp góc 3 chiều HJ-2

Bộ **HJ-2** gồm 6 chi tiết thành phần được lắp sẵn theo đúng khe siết kẹp:

| Mã chi tiết | Mô tả | Kích thước chính | Khối lượng (thép) |
|---|---|---|---:|
| `H-2` | Mảnh góc trong (`+X`, `+Y`) | Nhánh `65 mm`, dày `2.5 mm`, khe hở `2.4 mm` | `95.40 g` |
| `H-3` | Mảnh bao góc ngoài (`270°`) | Nhánh `65 mm`, cao cổ `33.0 mm`, dày `2.5 mm` | `126.16 g` |
| `WB-0625` (×2) | Bu-lông lục giác chìm M6×25 | ISO 4762, đầu `Ø10 × 6 mm`, chìm `5 mm` | `8.66 g × 2` |
| `Nu-0600` (×2) | Đai ốc M6 | ISO 4032, `s = 10 mm`, dày `5 mm` | `2.26 g × 2` |
| **Tổng bộ `HJ-2`** | **Cụm lắp hoàn chỉnh** | **Bao ngoài `81.5 × 81.5 × 33.0 mm`** | **`243.40 g`** |

- **Kiểm tra va chạm B-Rep (17 cặp cận kề kể cả 3 ống Ø28 mm):** `0.0000 mm³` (không cấn/chồng lấn).
- **Đối chiếu catalogue Logiform/Leanway (logiform.com.vn, mục HJ-2, H-2, H-3):** thành phần bộ (`H-2`, `H-3`, `WB-0625` ×2, `NU-0600` ×2), nhánh `65 mm`, ngậm ống `30 mm` và đường kính ngoài `Ø33` khớp với catalogue. Khối lượng catalogue: `H-2` `98 g`, `H-3` `136 g`; model nhẹ hơn (`95.4 g`, `126.2 g`) vì chưa có gân dập và lớp sơn.
- **Chưa có trong catalogue (cần đo hàng thật):** vị trí bulông `22 mm` từ tâm, khe siết `2.4 mm`, lỗ gia cường `Ø4.2 mm`.
- **Lỗ gia cường:** Khoan sẵn lỗ `Ø4.2 mm` tại `x / y = 50 mm` và mặt lưng `225°` của `H-3` để bắt vít tự khoan tăng cứng khi cần.

## 3. Placon thép (con lăn) — 19 mã

![Placon thép](docs/images/placon_steel.png)

Dựng theo bản vẽ mặt cắt trong catalogue Logiform: bề rộng máng, chiều cao thành, chiều cao trục, đỉnh con lăn, đường kính × chiều dài con lăn, bước con lăn. Mỗi mã xuất `FCStd` + `STEP` dạng cụm 3 thành phần (`Channel`, `Rollers`, `Axles`), dài mặc định `1000 mm`, gốc tọa độ ở đầu máng, giữa bề rộng, mặt đáy máng (`X` dọc máng, `Z` hướng lên).

- Thông số từng mã: `models/placon/steel/specs.json`; bảng dữ liệu nằm trong `lib/placon.py` (`STEEL_SPECS`).
- **Giả định (chưa có trong catalogue, sẽ sửa khi có bản vẽ):** tôn máng dày `1.2 mm`, gờ mép trên `4 mm`, gân giữa đáy, trục `Ø6` (`Ø5`/`Ø4` khi không đủ chỗ), con lăn có lỗ và hốc hai đầu; chưa có lỗ bắt vít trên thành máng. Chiều cao thành của `PL-351G`, `PL-351M`, `PL-801F_WX`, `PL-801M` và cách chia bánh của các mã `M` là ước lượng.

```bash
freecadcmd scripts/build_placon.py                                    # cả 19 mã, dài 1000 mm
PLACON_LENGTH=2000 PLACON_CODES=PL-401F_WM freecadcmd scripts/build_placon.py
```

## 4. Đầu đỡ / đầu nối Placon (PM) khổ 40 & 80 và nắp bịt khổ 40 — 32 mã

![Đầu đỡ Placon](docs/images/placon_mounts.png)

30 mã đầu đỡ `PM-4010*`, `PM-4011*`, `PM-4012*` (ống Ø32), `PM-4020*` (Placon nhôm) và `PM-8010*`, cùng 2 nắp bịt `PJ-140ST`, `PJ-140AL`. Ảnh trên ghép kèm đoạn Placon và ống Ø28 chỉ để minh họa; file `STEP` chỉ chứa riêng chi tiết.

- Gốc tọa độ: trục ống nằm theo `Y` qua `(0, 0, 0)`, Placon chạy theo `+X` (loại đôi chạy cả hai phía). Loại nối máng (`C`, `D`) đặt giữa tại `X = 0`, mặt dưới đáy tại `Z = 0`.
- Kiểu dựng: `hook` (kẹp trên ống + máng đỡ, `B` thêm tấm chặn, `BP` thêm ống nối), `hang` (treo dưới ống, `BR`), `double` (đỡ 2 đầu máng qua ống, `BS`/`DA`), `splice` / `splice_tab` (nối máng, `C`/`D`), `saddle` (đỡ giữa trên ống, `E`), `endstop` (chặn cuối, `X`).
- **Chỉ đúng kích thước bao theo catalogue** (bề rộng, khe kẹp `27.6`/`31`/`32.8`, chiều cao, chiều dài máng đỡ). Độ dày tôn, chiều cao vách máng, vị trí lỗ là giả định; khối lượng model bằng khoảng 68–105 % catalogue (`models/placon/mounts/specs.json`). Sẽ chỉnh khi có bản vẽ.
- Khe kẹp `27.6 mm` nhỏ hơn ống Ø28 (kẹp ép), nên không tính là va chạm khi kiểm tra.

```bash
freecadcmd scripts/build_placon_mounts.py
MOUNT_CODES=PM-4010A,PM-8010A freecadcmd scripts/build_placon_mounts.py
```

Tiến độ toàn bộ danh mục: [`docs/catalogue_progress.md`](docs/catalogue_progress.md).

## 5. Khớp kim loại H-xx và bộ HJ-xx — 33 chi tiết, 31 bộ

![Chi tiết khớp kim loại](docs/images/metal_joint_parts.png)

![Bộ khớp kim loại](docs/images/metal_joint_sets.png)

Toàn bộ khớp kim loại trên logiform.com.vn: 33 chi tiết lẻ (`models/joints/parts/`, mỗi mã `FCStd` + `STEP`) và 31 bộ lắp sẵn kèm bulông/đai ốc (`models/joints/sets/`, `STEP` dạng cụm). `H-2`, `H-3` và bộ `HJ-2` dựng từ cùng `lib/joints/hj2.py` nên có mặt trong `parts/`, `sets/` và `specs.json` như các mã khác; `models/hj2/` vẫn giữ bản đầy đủ của `build_hj2.py` (thêm `STL`, ảnh 4 góc). `HJ-3` và `HJ-5` dùng lại `H-2`. Thêm `H-1B`, `H-8`, `H-9` là chi tiết của bộ `HJ-1B`, `HJ-8`, `HJ-9` (trang không có mã lẻ).

- **Mức độ chính xác: model đơn giản hóa.** Catalogue chỉ cho kích thước bao (`Ø33`, tay `65`, ngậm ống `30`, vài kích thước riêng như `85`, `130`, `34.5`, `45`, `76`, `68`) và khối lượng. Hình dáng dựng theo ảnh, dùng chung quy ước của HJ-2: tôn `2.5`, cổ dẹt rộng `18`, loe `60°`, bulông M6 cách điểm chặn ống `13 mm`, khe giữa 2 nửa `2.4`. Không có gân dập, chữ nổi.
- Khối lượng model so với catalogue: phần lớn trong khoảng ±12 %. Lệch nhiều: `H-6B` (+34 %), `H-7`/`H-7B` (+28 %), `H-12` (−26 %), `H-5` (−13 %). Số liệu từng mã trong `models/joints/specs.json`.
- Mã đoán nhiều nhất, cần bản vẽ: `H-7`, `H-7B`, `H-14` (kẹp ống chéo lệch tâm, dựng dạng đai + đế bắt bulông), `H-15A/B`, `H-19`, `H-22`/`H-23` (ý nghĩa `Ø27.6`/`Ø28.6`), "oversized" của `H-17`/`H-21` (hiểu là cổ ôm `Ø32`).
- Bạc nhựa `PJ-140A` trong `HJ-10`, `HJ-11`, `HJ-11B`, `HJ-20` chỉ là ống trơn `Ø32/Ø28` để minh họa.
- Bổ sung 3 bộ của **Vimetco** không có bên Logiform (mã có tiền tố `VMC-`): `VMC-HJ-90W` (cút 90°, 81.5 × 81.5), `VMC-HJ-12W` (đế chân ống đứng, rộng 91.5, cao 65), `VMC-HJ-11W` (đai ôm ống + tấm đế 67.5). Dựng theo ảnh trên vimetco.com.vn, cùng quy cách tay ống như trên. Khối lượng model so với trang: `HJ-90W` 244/192 g, `HJ-12W` 161/140 g, `HJ-11W` 152/220 g.
- Bộ kẹp ống chéo `HJ-6`, `HJ-6B`, `HJ-14` dùng bulông ngắn `WB-0612` (M6×12, mã giả định theo kiểu `WB-06xx`): kẹp 2 tai `2 × 2.5` + đai ốc `5`, thò `2 mm` (2 ren); chiều dài tự chọn theo độ dày tôn.
- Kiểm tra khi build: mọi chi tiết là 1 khối đặc hợp lệ; trong mỗi bộ không có chi tiết, bulông, đai ốc nào chồng lấn nhau. Bộ bản lề (`HJ-7`, `HJ-7B`, `HJ-12`) dựng ở một góc mẫu; `build_set("HJ-7", (góc,))` / `build_set("HJ-12", (góc phải, góc trái))` dựng ở góc tùy ý (giá con lăn dùng cho ống dẫn hướng dốc).
- Nhận `WALL_THICKNESS`, `PIPE_OD`, `PIPE_WALL` như mục 11; đã thử tôn `2.3` và `2.0`: cả 37 chi tiết và 34 bộ hợp lệ, không chồng lấn.

```bash
freecadcmd scripts/build_metal_joints.py
JOINT_CODES=H-1,HJ-1 freecadcmd scripts/build_metal_joints.py
WALL_THICKNESS=2.3 freecadcmd scripts/build_metal_joints.py   # tôn 2.3 mm (ghi đè models/joints/)
```

## 6. Phụ kiện thép, chân tăng chỉnh và phụ kiện bổ sung từ Vimetco — 54 mã

![Phụ kiện](docs/images/accessories.png)

![Chân tăng chỉnh, nắp, bích ren](docs/images/adjusters.png)

![Bổ sung từ Vimetco](docs/images/vimetco_extras.png)

- `models/accessories/accessories/`: 39 mã mục ACCESSORIES của Logiform (MT-5xxx, MS-4018SV, MS-7318SV, CG-0150BK, WG-0230). Các mã nhôm định hình, nhựa và hàng mua ngoài có cơ cấu (lò xo khí, ray trượt, khóa sàn, giá gập) không làm; danh sách và lý do trong `docs/catalogue_progress.md`.
- `models/accessories/adjusters/`: 10 mã mục ADJUSTERS (nắp ren CN-3010, chụp cao su AC-38xx, chân tăng chỉnh AD-3012SS và M10, bích ren IN-1000, nắp thép SC-3028SV).
- `models/accessories/vimetco/`: 5 phụ kiện ống D28 của Vimetco không có bên Logiform (`VMC-CMB-100C`, `VMC-BS-2820-M12`, `VMC-EC-D28`, `VMC-EC-D28N`, `VMC-CL-28P`).
- Mỗi mã có `FCStd` + `STEP`, là 1 chi tiết đơn (riêng `MT-5321` gồm 2 tấm chặn). Ống chạy theo trục X qua gốc tọa độ, trừ các chi tiết lắp đầu ống (trục Z).
- **Mức độ chính xác: model đơn giản hóa.** Kích thước bao lấy từ bản vẽ trên ảnh catalogue; độ dày tôn, lỗ, gân là giả định (ghi ở trường `assumed` trong `models/accessories/specs.json`). Không có ren, không có cơ cấu khóa.
- Khối lượng model so với catalogue phần lớn trong khoảng ±25 %. Lệch nhiều: `MT-5151` (−36 %, catalogue có thể ghi nhầm vì trùng số với `MT-5139`), `MT-5311` (+34 %), `MT-5116` (−30 %), `CN-3010MP` (−30 %), `MT-5125` (−26 %). Bích ren `IN-1000*` tính lõi thép + vỏ nhựa riêng. Vimetco không ghi khối lượng thật (chỉ có số mẫu `0.01 kg/m`).
- 23 ảnh trên logiform.com.vn không tải được; các mã đó dựng theo ảnh nhỏ / mô tả nên đoán nhiều hơn.

```bash
freecadcmd scripts/build_accessories.py
ACC_CODES=MT-5109,M10 freecadcmd scripts/build_accessories.py
```

## 7. Khớp nhựa — 25 mã

![Khớp nhựa](docs/images/plastic_joints.png)

25/26 mã mục PLASTIC JOINTS trên logiform.com.vn (`models/joints/plastic/`, mỗi mã `FCStd` + `STEP`): khớp góc `PJ-104C/D`, `PJ-105`, `PJ-118`, ống lót `PJ-104S`, `PJ-140A`, `PJ-141`, nắp bịt `PJ-110C/S`, `PJ-149`, kẹp và giá đỡ `PJ-109`, `PJ-113/113B`, `PJ-138B/C/S`, `PJ-146`, `PJ-159`, móc dây `PJ-180`, tấm chia `PG-199`, `PG-202`, dẫn hướng tấm `PG-2870A/B`, tay dẫn hướng `HG-0165A`, `UG-0165`. Không làm `AJ-01C` (chi tiết nhôm đúc).

- Kích thước ghi trên bản vẽ catalogue (Ø28, độ sâu ngậm ống `30`, chiều cao `66`/`67`, `64`, `36`, `34`, `165` …) được giữ đúng; thành nhựa `~2–3 mm`, vây nắp bịt, gân và lỗ nhỏ là giả định.
- Khối lượng tính với nhựa ABS `1.05 g/cm³` (`HG-0165A`, `UG-0165`: `1.2 g/cm³`). So với catalogue: 23/25 mã trong khoảng ±20 %; lệch nhiều hơn: `PJ-141` (−23 %), `PJ-138B` (−22 %). Số liệu từng mã trong `models/joints/plastic/specs.json`.

```bash
ACC_CODES=PJ-104C,PJ-105 freecadcmd scripts/build_accessories.py
```

## 8. Thùng nhựa đặc — 29 mã

![Thùng nhựa đặc](docs/images/crates.png)

Thùng nhựa đặc (sóng bít) và khay linh kiện, tách riêng khỏi catalogue Logiform (`models/crates/`, mỗi mã `FCStd` + `STEP`, thông số trong `specs.json`):

- 25 mã theo bảng trên [lamsachmoitruong.net](https://lamsachmoitruong.net/thung-nhua-dac-h150/): `D330`, `D350`, `D480`, `H42`, `H80`, `H100`, `H110`, `H115`, `H120`, `H125`, `H136`, `H150`, `H160`, `H170`, `H182`, `H190`, `H200`, `H202`, `H220`, `H235`, `H250`, `H252`, `H310`, `H390`, `H430` (có 5 bánh xe giản lược).
- Mã tương đương bên Nhựa Bình Thuận: `H182` = B3, `H120` = B2, `H170` = B4, `H252` = B6, `H125` = B7, `H220` = B8, `H115` = B9, `H235` = B10, `H136` = A7, `H80` = A4.
- Dòng A: `A2` 600×385×220 và `A6`, `A8` theo [nhuabinhthuan.com.vn](https://www.nhuabinhthuan.com.vn/vn/san-pham/nhua-cong-nghiep/thung-nhua/thung-a/a6/); `A3` 370×305×150 theo [phuanplastic.com.vn](https://www.phuanplastic.com.vn/m/san-pham/128/thung-nhua-dac-a3.html). `A6`, `A8` là khay linh kiện, mặt trước khoét thấp.
- 4 kiểu dựng: `ribbed` (thùng có gân, lỗ tay cầm), `tub` (thùng côn thành trơn), `tray` (khay thấp), `bin` (khay linh kiện). Kích thước bao đúng bảng; thành dày `2.5–3 mm`, gân, lỗ tay cầm là giả định. Không có quai thép (`H202`, `A2`) và nắp (`H430`). Khối lượng tính với HDPE `0.95 g/cm³`.

```bash
CRATE_CODES=A6,A8 freecadcmd scripts/build_crates.py
```

## 9. Giá con lăn 1 làn FR-2200-1L (OP phía sau → bơm dầu phía trước, tầng dưới hồi)

![Giá con lăn FR-2200-1L](docs/images/FR-2200-1L_iso.png)
![Hình chiếu cạnh](docs/images/FR-2200-1L_side.png)

Giá dài 2.2 m, 1 làn, thùng `H150` (610 dọc theo giá, 25 kg/thùng). Quy trình: OP đứng phía sau, đặt thùng rỗng lên **đoạn phẳng** tầng trên và bỏ hàng; đầy thì đẩy thùng qua mép xuống **đoạn dốc**, thùng trôi về **vị trí bơm dầu** ở đầu trước; thùng rỗng trả về theo tầng dưới về lại phía OP. File lắp `models/racks/FR-2200-1L.step` / `.FCStd`, bảng vật tư và chiều dài cắt ống trong `FR-2200-1L_BOM.json`.

- Kích thước bao: dài 2200 × rộng 505 × cao 865 mm (đến nắp cột), 8 cột (4 hàng cột: 0 / 743.5 / 1487 / 2167 mm). Hàng cột tự chia sao cho mỗi nhịp Placon ≤ `max_span` (750 mm) và luôn có 1 hàng ở chỗ nối OP.
- Khung giằng đáy kín ở `z = 150`: ống dọc + ống ngang ở cả 4 hàng cột, `HJ-2` ở 4 góc, `HJ-3` ở 4 cột giữa; 8 chân cột không còn đứng rời từ sàn đến tầng hồi.

![Khung giằng đáy: HJ-2 ở góc, HJ-3 ở cột giữa](docs/images/FR-2200-1L_bottom_frame.png)

- Tầng tiến, đoạn dốc (trên): mặt con lăn cao 700 ở vị trí bơm dầu → 752 ở chỗ nối (dốc 2°), miệng thùng ~850–871; thanh chặn phía trước cao 799.
- Tầng tiến, vị trí OP: đoạn phẳng dài 648 mm phía sau, mặt con lăn cao 752 (miệng thùng ~902), thanh chặn phía sau cao 846. Chỗ nối: 2 móc đơn `PM-4010A` trên cùng 1 thanh đỡ — ray dốc (y ±140) móc quay về phía trước, ray OP dời vào trong (y ±90) móc quay về phía sau; đáy thùng 420 nằm trên cả 2 cặp ray khi qua chỗ nối, chênh mặt con lăn < 1 mm.

![Chỗ nối đoạn phẳng – đoạn dốc](docs/images/FR-2200-1L_op_junction.png)

- Tầng hồi (dưới): mặt con lăn cao 360 phía trước, 284 phía sau (dốc 2° ngược lại), thanh chặn phía sau cao 384.
- Thanh dẫn hướng Ø28 hai bên làn chạy **dốc song song mặt con lăn** (đoạn OP nằm phẳng theo con lăn): tâm ống cao hơn mặt con lăn 58–62 mm dọc cả làn (cả 2 tầng), lệch quanh 60 mm vì mỗi cột giữa có 70 mm phẳng giữa 2 chốt bản lề. Mỗi nhịp 1 ống giữa 2 tay bản lề `H-6`: `HJ-7` ở cột đầu/cuối, `HJ-12` ở cột giữa. Khe thùng – ống 12 mm mỗi bên. Thanh chặn đặt ngay trên cổ khớp bản lề cùng cột (cách 3 mm), tâm cao hơn mặt con lăn ~100 mm.
- Nhịp Placon: ray tầng hồi dài 2136 có 4 gối đỡ, ray dốc tầng tiến 3 gối, nhịp lớn nhất 744 mm (theo phương dốc); đoạn OP 2 gối, nhịp 680 mm.
- Vật tư: ống LP-1100 (8 × 810.6 cột; 4 × 673.5 + 2 × 610 + 4 × 402 giằng đáy; 8 × 605.9 + 2 × 542.4 + 2 × 542.0 dẫn hướng; 11 × 402 thanh đỡ / thanh chặn), 22 bộ `HJ-1`, 4 bộ `HJ-2`, 4 bộ `HJ-3`, 8 bộ `HJ-7`, 8 bộ `HJ-12`; Placon `PL-401F_WM`: 2 × 1456 (đoạn dốc), 2 × 648 (đoạn OP), 2 × 2136 (tầng hồi); đầu đỡ `PM-4010A` × 12, `PM-4010E` × 6; 8 chân `AD-3012SS` + `CN-3010MS`, 8 nắp `PJ-110C`.
- Đầu thấp dùng `PM-4010A` như các đầu khác: đã có ống Ø28 chặn thùng nên bỏ `PM-4010B` (gờ chặn chỉ nhô 4.5 mm trên mặt con lăn).
- Ốc đầu đỡ PM (**chỉ có trong BOM, chưa dựng 3D**): mỗi `PM-4010A` / `PM-4010E` 1 bulông M6×40 (`WB-0640`) + `NU-0600` kẹp ống qua lỗ Ø6.5 hai chân, 1 bulông M6×12 (`WB-0612`) + `NU-0600` bắt máng từ dưới lên qua đáy máng đỡ và gân đáy Placon (khoan Ø6.5; `PM-4010E` khoan thêm mặt đỡ), đai ốc nằm trên gân, dưới con lăn — tổng 18 + 18 bulông, 36 đai ốc (`pm_fasteners` trong BOM). Mã `WB-0640` / `WB-0612` giả định. Vị trí lỗ trên PM chưa có bản vẽ: trong model, lỗ kẹp nằm ngang tâm ống (bulông sẽ xuyên ống) và chân sau sát đầu máng Placon, nên cần đối chiếu hàng thật trước khi đặt hàng.
- Bulông xuyên chống trượt: dùng lỗ có sẵn trên tay khớp `HJ-1` / `HJ-2` / `HJ-3` (bản vẽ HJ-1/HJ-4: lỗ nhỏ cùng mặt bulông kẹp; lấy theo HJ-2: Ø4.2 cách tâm 50 mm). Sau khi lắp, khoan ống Ø4.2 qua lỗ khớp (cách đầu ống 15 mm) rồi bắt bulông M4×40 (`TS-0440`) + đai ốc `NU-0400` (mã giả định), đầu bulông quay vào trong giá — tổng 42 bulông, 42 lỗ trên ống. Cổ ôm cột không có lỗ, giữ bằng bulông kẹp M6. Khớp bản lề `HJ-7` / `HJ-12` của ống dẫn hướng không có bulông xuyên (chỉ bulông kẹp M6).

![Cột trước tầng tiến: thanh đỡ + móc PM, bản lề HJ-7 của ống dẫn hướng dốc, thanh chặn, bulông xuyên](docs/images/FR-2200-1L_joint_pins.png)

- Kiểm tra: không va chạm giữa thùng, Placon, khớp, ống, bulông; chồng lấn chỉ ở chỗ kẹp PM ép lên ống và ren chân tăng chỉnh.
- Tham số trong `lib/flow_rack.py` (`FlowRackSpec`): chiều dài, số làn, độ dốc, chiều cao từng tầng, loại thùng, `max_span`, `guide_above_rt`.

```bash
RACK_LENGTH=2200 RACK_LANES=1 RACK_SLOPE=2 freecadcmd scripts/build_flow_rack.py
```

Bản vẽ 2D có kích thước (A3, tỉ lệ 1:10: hình chiếu cạnh, đứng, bằng + bảng cắt): [docs/drawings/FR-2200-1L_2D.pdf](docs/drawings/FR-2200-1L_2D.pdf), dựng lại bằng `freecadcmd scripts/draw_flow_rack.py` (~10–15 phút).


## 10. Cấu trúc thư mục

```text
├── lib/
│   ├── config.py          # Tham số ống Ø28, độ dày tôn t, khe siết, điểm chặn
│   ├── fasteners.py       # Bu-lông WB-0625 (M6×25), vít lục giác chìm M6/M4, đai ốc Nu-0600 (M6)
│   ├── metal_joints.py    # Khớp kim loại H-xx và bộ HJ-xx (+ bộ VMC-HJ của Vimetco)
│   ├── alu_joints.py      # Ống nhôm 4 gân Ø28 và khớp nhôm AJ-1A / AJ-2A (giá A3R-840-3L)
│   ├── accessories.py     # Phụ kiện MT-5xxx, chân tăng chỉnh, phụ kiện Vimetco
│   ├── plastic_joints.py  # Khớp nhựa PJ-xxx, PG-xxx, HG/UG
│   ├── crates.py          # Thùng nhựa đặc / khay linh kiện
│   ├── flow_rack.py       # Giá con lăn 2 tầng (tiến / hồi), khung đáy, dẫn hướng dốc
│   ├── flow_rack_pr.py    # FR-2200-1L dựng lại bằng vật tư PR (ống inox, HJ-1, đỡ giữa nhịp, chặn PM-4010BR)
│   ├── rack_loads.py      # Tính tải an toàn 2 giá PR (ray, ống ngang, cột, chân, va đập, lật)
│   ├── dc_rack.py         # Giá FIFO door closer 4 làn con lăn (vật tư PR)
│   ├── dc_sheet_rack.py   # Giá door closer 2 làn tấm inox dốc ngược nhau (đẩy nối đuôi)
│   ├── pipe.py            # Ống thép bọc nhựa Ø28 mm
│   ├── placon.py          # Placon thép: bảng thông số 19 mã + dựng máng/con lăn/trục
│   ├── placon_mounts.py   # Đầu đỡ PM khổ 40/80 + nắp bịt khổ 40
│   ├── export_utils.py    # Kiểm tra B-Rep/va chạm, xuất FCStd/STEP/STL, render PNG
│   └── joints/
│       └── hj2.py         # Dựng hình H-2, H-3 và cụm lắp HJ-2
├── scripts/
│   ├── build_hj2.py       # Script chạy headless tạo toàn bộ file CAD & ảnh
│   ├── build_placon.py    # Dựng, kiểm tra và xuất 19 mã Placon thép
│   ├── build_placon_mounts.py  # Dựng, kiểm tra và xuất đầu đỡ PM + nắp bịt
│   ├── build_metal_joints.py   # Dựng, kiểm tra và xuất khớp kim loại H-xx / HJ-xx
│   ├── build_accessories.py    # Dựng, kiểm tra và xuất phụ kiện / chân tăng chỉnh / khớp nhựa
│   ├── build_crates.py         # Dựng, kiểm tra và xuất thùng nhựa
│   ├── build_flow_rack.py      # Dựng, kiểm tra va chạm, xuất giá con lăn + BOM
│   ├── draw_flow_rack.py       # Bản vẽ 2D có kích thước (PDF/PNG) của giá con lăn
│   ├── draw_pr_rack.py         # Bản vẽ 2D + tờ tính tải của FR-2200-1L-PR
│   ├── draw_dc_rack.py         # Bản vẽ 2D + tờ khối lượng / tính tải của DC-1530-4L-PR
│   ├── build_dc_sheet.py       # Dựng + kiểm tra + xuất DC-1010-2S-PR (tấm inox)
│   ├── draw_dc_sheet.py        # Bản vẽ 2D + tờ khối lượng / tính tải của DC-1010-2S-PR
│   ├── build_pr_racks.py       # 2 giá theo vật tư PR + bảng vật tư / bảng cắt (docs/PR_racks_BOM.md)
│   └── build_pblsn4.py    # Script dựng tham số hóa đầy đủ lịch sử PartDesign cho PBLSN4
├── models/hj2/            # File xuất sẵn: H-2, H-3, bulông/đai ốc, HJ-2_Assembly
├── models/placon/steel/   # 19 mã Placon thép (FCStd + STEP) + specs.json
├── models/placon/mounts/  # 30 mã đầu đỡ PM (FCStd + STEP) + specs.json
├── models/placon/caps/    # Nắp bịt PJ-140ST, PJ-140AL
├── models/joints/parts/   # 33 chi tiết H-xx (kể cả H-2, H-3) + 4 chi tiết VMC-H (FCStd + STEP)
├── models/joints/sets/    # 31 bộ HJ-xx (kể cả HJ-2) + 3 bộ VMC-HJ kèm bulông/đai ốc (FCStd + STEP) + specs.json ở models/joints/
├── models/joints/plastic/ # 25 khớp nhựa (FCStd + STEP) + specs.json
├── models/accessories/    # accessories/ (39), adjusters/ (10), vimetco/ (5) + specs.json
├── models/crates/         # 29 thùng nhựa (FCStd + STEP) + specs.json
├── models/racks/          # Giá FR-2200-1L, FR-2200-1L-PR, DC-1530-4L-PR (FCStd + STEP) + BOM
├── models/pblsn4/         # File PBLSN4.FCStd (đầy đủ lịch sử + Params) & bản vẽ gốc pblsn4.dxf
└── docs/images/
    ├── hj2_views.png      # Ảnh kiểm tra 4 góc nhìn
    ├── placon_steel.png   # Ảnh tổng hợp 19 mã Placon thép
    ├── placon_mounts.png  # Ảnh tổng hợp đầu đỡ PM
    ├── metal_joint_parts.png  # Ảnh tổng hợp chi tiết H-xx
    ├── metal_joint_sets.png   # Ảnh tổng hợp bộ HJ-xx
    ├── accessories.png    # Ảnh tổng hợp phụ kiện
    ├── adjusters.png      # Ảnh tổng hợp chân tăng chỉnh / nắp / bích ren
    ├── vimetco_extras.png # Ảnh tổng hợp phụ kiện bổ sung từ Vimetco
    ├── plastic_joints.png # Ảnh tổng hợp khớp nhựa
    ├── crates.png         # Ảnh tổng hợp thùng nhựa
    ├── FR-2200-1L_*.png   # Ảnh giá con lăn 1 làn
    └── pblsn4_iso.png     # Ảnh xem trước mô hình 3D PBLSN4
```

## 11. Tùy chỉnh độ dày tôn & dựng lại bằng FreeCAD

Mặc định thư viện dùng tôn dập **`2.5 mm`** (cho đường kính ngoài `Ø33` như catalogue) và ống mẫu dày **`1.0 mm`** (Logiform `LP-1100`; `LP-1140` = `1.4 mm`, `LP-1200` = `2.0 mm`). Bạn có thể đổi độ dày tôn, đường kính hoặc độ dày ống rồi chạy lại bằng `freecadcmd`:

```bash
# Mặc định (ống Ø28 mm, tôn dày 2.5 mm, ống mẫu LP-1100 dày 1.0 mm)
freecadcmd scripts/build_hj2.py

# Thử nghiệm với độ dày tôn 2.3 mm và ống mẫu LP-1140 (1.4 mm)
WALL_THICKNESS=2.3 PIPE_WALL=1.4 freecadcmd scripts/build_hj2.py
```

Các file `.FCStd`, `.step` (giữ nguyên cấu trúc cụm lắp ráp `App::Part`) và `.stl` sẽ được cập nhật tự động trong `models/hj2/`.

File lưới xem trước WebGL (`hj2_preview_mesh.json`) được ghi vào thư mục `scratch/` (không đưa lên git); đổi chỗ ghi bằng biến `HJ2_PREVIEW_DIR`.

## 12. Khớp nối chữ thập 2 mảnh `PBLSN4` (tôn dập 2.75 mm, đầy đủ lịch sử PartDesign)

![PBLSN4 Isometric Preview](docs/images/pblsn4_iso.png)

- **File mô hình:** [`models/pblsn4/PBLSN4.FCStd`](models/pblsn4/PBLSN4.FCStd) (bản vẽ DXF gốc: [`models/pblsn4/pblsn4.dxf`](models/pblsn4/pblsn4.dxf), script dựng lại: [`scripts/build_pblsn4.py`](scripts/build_pblsn4.py)).
- **Thông số chính (liên kết bảng `Params` trong file `.FCStd`):**
  - Kích thước bao: `130 × 33 × 33 mm` (`Ø33 mm` ngoài, `Ø27.5 mm` trong, tôn dập `2.75 mm`).
  - Lỗ đứng xuyên suốt `Ø27.5 mm` tại tâm `X = 0`; 2 ống ngang lồng sâu `30 mm` mỗi đầu (`|X| = 35 → 65 mm`).
  - Hốc dập bắt bulông/đai ốc M6 (đáy tại `Y = ±10.5 mm`, lỗ bulông `Ø6.5 mm` tại `X = ±25.25 mm`), lỗ chốt ngang `Ø6.0 mm` tại `X = ±49.0 mm`, khe hở siết `2.1724 mm` tách 2 nửa đối xứng.

## 13. Hai giá dựng lại chỉ bằng vật tư trong PR 20260822 ("Vật tư sản xuất")

Chỉ dùng các mã có trong PR: ống inox `VMC-SUS-D2808` Ø28×0.8, khớp Vimetco `HJ-2/3/4/7/10/90`, chân inox `VMC-LFM-60-12-100S` + bích ren `VMC-BS-2808S-M12`, nút bịt `VMC-EC-D28`, Placon `PL-401F_WM` (+ `PL-801M_WL`), đầu đỡ `PM-4010A/BR`, `PM-4011C`, `PM-8010A/BR`. Bảng dùng/còn lại so với PR, bảng cắt ống 6 m và Placon 4 m: [`docs/PR_racks_BOM.md`](docs/PR_racks_BOM.md).

```bash
freecadcmd scripts/build_pr_racks.py      # cả 2 giá (~5 phút, có kiểm tra va chạm)
PR_RACKS=DC freecadcmd scripts/build_pr_racks.py
```

### 13.1 `FR-2200-1L-PR` — giá con lăn thùng H150 (thay cho FR-2200-1L)

![FR-2200-1L-PR](docs/images/FR-2200-1L-PR_iso.png)

Giữ nguyên quy trình, chiều dài 2200, chiều cao mặt con lăn (tầng tiến 700 → 752, OP phẳng 752; tầng hồi 360 → 284), dốc 2°, thùng H150. Thay đổi do thiếu vật tư:

- Khớp T trên cột: `VMC-HJ-1W` ×14, **mua ngoài PR**. Không dùng `VMC-HJ-10W` có trong PR: khớp xoay ôm trên bạc nhựa, siết hết vẫn tuột trên cột. Ống LP-1100 → ống inox 0.8; chân/nắp → chân inox Ø60 + bích ren, nút bịt D28.
- Không có `PM-4010E` (đỡ giữa) → ray nhịp 1.49 m (cả 2 tầng) là **1 thanh liền**, móc 2 đầu, **giữa nhịp gác lên ống đỡ** ngay dưới đáy máng (hở 0.2 mm) trên hàng cột x = 743.5 (8 cột). Cột giữa kết thúc bằng khớp góc `VMC-HJ-90W` mang ống đỡ tầng tiến, nên ống dẫn hướng tầng tiến chạy liền phía trên; ống đỡ tầng hồi gắn `VMC-HJ-1W`.
- Ray tầng hồi chia 2 đoạn, nối trên thanh đỡ x = 1487 bằng 2 móc `PM-4010A` đối đầu (ray ±140 phía trước, ±90 phía sau) như chỗ nối OP.
- **Chặn bằng đầu đỡ chìm `PM-4010BR`** ở mọi đầu thấp của ray (vị trí bơm dầu, cuối vị trí OP, cuối tầng hồi): ray treo dưới ống, ống Ø28 nhô **25 mm** trên mặt con lăn làm chặn. Bỏ 3 thanh chặn riêng (trước cao 117 / 124 / 77 mm); giá thấp còn 857 (trước 893).
- Không có `HJ-12` → mỗi nhịp ống dẫn hướng có `HJ-7` riêng 2 đầu; chỗ 2 nhịp gặp nhau trên 1 cột, 2 cổ `HJ-7` xếp chồng nên ống dẫn hướng xen kẽ **87 / 48 mm** trên mặt con lăn (tầng tiến: đoạn dốc 87, OP 48; tầng hồi 48 / 87 / 48, chia 3 đoạn vì cột giữa nhịp). `HJ-7` dùng hết 20/20.

![Cột giữa nhịp: HJ-90 mang ống đỡ ray tầng tiến, HJ-1 ống đỡ tầng hồi, 2 HJ-7 xếp chồng](docs/images/FR-2200-1L-PR_mid.png)
![Đầu bơm dầu: ray treo PM-4010BR, ống đỡ làm chặn](docs/images/FR-2200-1L-PR_front_stop.png)
![Cuối vị trí OP: PM-4010BR làm chặn](docs/images/FR-2200-1L-PR_rear_stop.png)

![Chỗ nối x = 1487: 2 HJ-7 xếp chồng, HJ-1 đỡ 2 móc PM-4010A](docs/images/FR-2200-1L-PR_junction.png)

**Bản vẽ 2D + tính tải:** [`docs/drawings/FR-2200-1L-PR_2D.pdf`](docs/drawings/FR-2200-1L-PR_2D.pdf) (tờ 1 bản vẽ A3 1:10, tờ 2 tính tải), bảng tính chi tiết [`docs/FR-2200-1L-PR_tinh_tai.md`](docs/FR-2200-1L-PR_tinh_tai.md). Tạo lại: `freecadcmd scripts/draw_pr_rack.py` (tính trong `lib/rack_loads.py`).

![Bản vẽ 2D](docs/drawings/FR-2200-1L-PR_2D.png)

### 13.2 `DC-1530-4L-PR` — giá FIFO thân door closer (thay cho giá tấm inox đẩy tay)

![DC-1530-4L-PR](docs/images/DC-1530-4L-PR_iso.png)
![Hình chiếu cạnh](docs/images/DC-1530-4L-PR_side.png)

PR không có tấm inox / vách ngăn nên làn chuyển sang **con lăn tự trôi**, giữ bố trí cũ (`handoff/fifo-door-closer` trên nhánh `claude/wonderful-volta-5qkyev`): 4 làn A1, A2 (Đầu 1 → Đầu 2), B1, B2 (Đầu 2 → Đầu 1), thân xếp dọc, 6 con/làn = 12 con mỗi chiều.

- Kích thước: dài 1530 × rộng 599 × cao 974, 4 cột. Mặt con lăn 860 ở đầu ra, ~946 ở đầu vào (dốc **3.3°**).
- Mỗi làn 1 thanh `PL-401F_WM`, **cả 2 đầu treo `PM-4010BR`**. Ở đầu ra chính ống Ø28 phía trên nhô 25 mm khỏi mặt con lăn làm chặn.
- Mỗi đầu giá 2 thanh ngang: **P** (z 871: đầu ra + chặn + dẫn hướng làn ra; cùng 2 thanh dọc hai bên thành khung trên, `HJ-2` ở góc) và **G** (z 958: đầu vào + dẫn hướng làn vào). **Thanh G nằm ngay đỉnh cột, nối bằng 4 khớp góc `VMC-HJ-90W`** — nhờ vậy bỏ được thanh Q (móc đầu vào) của bản trước cùng 4 `HJ-10` + 4 nút bịt. Khung giằng đáy z = 150, `HJ-2` ở góc.
- Ống dẫn hướng Ø28 hai bên mỗi làn, dốc song song mặt con lăn (tâm cao hơn 11.4 mm), gắn bằng `VMC-HJ-10W` xoay theo dốc trên thanh P / G. Làn rộng thông thủy 62 (thân 50 + 6 mỗi bên); 2 ống dẫn hướng giữa nhóm A / B cách nhau 34 vì chúng cắt chéo nhau khi nhìn cạnh.
- Độ dốc tối thiểu do khớp: tay HJ-90 dài 65 mm chĩa xuống từ G, cổ HJ-10 của P phải nằm dưới nó, nên dốc ≥ ~3.3°.
- **Giả định chưa đo:** thân 240 × 50 × 70, ~2 kg, đáy phẳng. Con lăn PL-401F chỉ dài 26 mm (thân rộng 50 nằm trên 1 hàng con lăn, ống dẫn hướng giữ thân không lật). Cần thử trượt thật: nếu 3.3° không tự trôi hết làn hoặc va đập mạnh ở chặn thì chỉnh `slope_deg` trong `lib/dc_rack.py`. Phương án dự phòng: làn bằng Placon 80 `PL-801M_WL` (8 m đủ 4 làn 1.45 m, `PM-8010A/BR` 6 cái đủ 4 làn) — thân nằm trên nhiều bánh hơn, nhưng làn phải rộng hơn (giá ~750).

![Đầu 1: làn B ra (BR + chặn trên P), làn A vào (BR trên G)](docs/images/DC-1530-4L-PR_end1.png)
![Góc trên: HJ-90 ở đỉnh cột](docs/images/DC-1530-4L-PR_top_corner.png)

**Bản vẽ 2D + khối lượng + tính tải:** [`docs/drawings/DC-1530-4L-PR_2D.pdf`](docs/drawings/DC-1530-4L-PR_2D.pdf) (tờ 1 bản vẽ A3 1:7.5, tờ 2 khối lượng + tải), chi tiết [`docs/DC-1530-4L-PR_tinh_tai.md`](docs/DC-1530-4L-PR_tinh_tai.md). Tạo lại: `freecadcmd scripts/draw_dc_rack.py`. **Dán đệm cao su 3–5 mm ở chỗ chặn** (ống P / mặt PM-4010BR): thân tới chặn ~1 m/s.

![Bản vẽ 2D DC](docs/drawings/DC-1530-4L-PR_2D.png)

### 13.3 `DC-1010-2S-PR` — giá door closer 2 làn tấm inox dốc ngược nhau (đẩy thùng A3)

Dùng tấm inox có sẵn: 1 khay 840 × 610 viền 15 mm gấp lên (bằng 2 thùng H150 xếp cạnh dài vào nhau), **cắt dọc làm đôi** → 2 dải 840 × 303.5, mỗi dải 1 làn, 2 làn dốc ngược nhau 5° (chữ X nhìn cạnh). Thân door closer nằm trong **thùng A3** (370 × 305 × 150, cạnh 370 dọc làn); thùng mới đặt vào đầu cao đẩy thùng trước xuống, thùng đầu tựa viền đầu thấp. Không dùng tấm thứ 2 và không dùng Placon. Code: `lib/dc_sheet_rack.py`, dựng: `freecadcmd scripts/build_dc_sheet.py`.

- Giá 1013 × 753 × 941 mm; mặt trượt cao 933 ở đầu vào, 860 ở đầu ra; 2 thùng/làn, 5 thân/thùng xếp 1 lớp (10 thân/làn).
- Thùng A3 thuôn: đáy (~257 rộng theo model, **chưa đo thùng thật**) chạy trong lòng làn 302, miệng 305 nằm trên thành làn. 2 làn cách nhau 54 mm để miệng thùng không va nhau khi thùng lệch hoặc xoay hết cỡ.
- Mỗi đầu giá có 3 cột (ngoài – giữa – ngoài). Mỗi đầu làn chỉ có **1 thanh ngang ngắn nửa bề rộng giá**: G (đầu cao, 2 khớp góc `HJ-90` trên đỉnh cột) hoặc P (đầu thấp). Trước đầu vào và đầu ra không có thanh nào cao hơn mép viền tấm.
- Mỗi dải gác trên 2 ống Ø28 dọc làn, khớp `HJ-1` xoay theo dốc rồi siết trên G / P.
- Mép cắt: tán rive nẹp V20×1.5 làm thành trong của làn. Chặn đầu ra: chính viền 15 mm (giữ đáy thùng). Mặt tấm để trần, đầu vít bắt tấm phải chìm; đẩy nặng tay thì lót UHMW-PE 836 × 300 dày 1–2.
- Vật tư PR: `HJ-2` ×6, `HJ-90` ×4, `HJ-4` ×2, 6 chân + 6 bích ren, 2 nút bịt, ống 14.4 m (3 cây 6 m); ngoài PR: `VMC-HJ-1W` ×12 (thay `HJ-10W`, khớp xoay bị tuột), 36 bộ bulông M4 xuyên ống, nẹp V, rive.
- Giả định chưa đo: tấm dày 1 mm, đáy thùng A3, thân 240 × 50 × 70, 2 kg (thùng đầy ~10.8 kg). Tải: yếu nhất là võng ống đỡ tấm → mỗi thùng đầy tối đa ~21 kg. Lực đẩy làn đầy trên inox trần ~3.5–5.7 kgf. Thùng đầu đã chạm chặn mà đẩy quá ~12 kgf ở miệng thùng thì nó chúi qua viền. Dốc 5° cố định (G − P phải ≥ 83.5 mm để khớp không chạm nhau).

**Bản vẽ 2D + khối lượng + tính tải:** [`docs/drawings/DC-1010-2S-PR_2D.pdf`](docs/drawings/DC-1010-2S-PR_2D.pdf) (tờ 1 bản vẽ A3 1:10 + ghi chú gia công, tờ 2 khối lượng + tải), chi tiết [`docs/DC-1010-2S-PR_tinh_tai.md`](docs/DC-1010-2S-PR_tinh_tai.md). Tạo lại: `freecadcmd scripts/draw_dc_sheet.py`. Bảng tổng vật tư PR (`docs/PR_racks_BOM.md`) vẫn tính theo bản con lăn `DC-1530-4L-PR`.

![DC-1010-2S-PR](docs/images/DC-1010-2S-PR_iso.png)

![Bản vẽ 2D DC tấm](docs/drawings/DC-1010-2S-PR_2D.png)

Ốc vít ngoài PR (mua lẻ): bulông M4×40 xuyên ống chống trượt (74 bộ) và bulông M6 bắt đầu đỡ PM-4010A ở FR (20 bộ) — chi tiết trong `docs/PR_racks_BOM.md`.

## 14. `A3R-840-3L` — giá con lăn 3 làn × 2 tầng ngược chiều cho thùng A3 (4 cột, ống nhôm định hình Ø28 + khớp nhôm AJ)

![A3R-840-3L](docs/images/A3R-840-3L_iso.png)

Bản vẽ 2D có kích thước (A3, tỉ lệ 1:10, hình chiếu cạnh / đứng / bằng + bảng cắt, vật tư): [docs/drawings/A3R-840-3L_2D.pdf](docs/drawings/A3R-840-3L_2D.pdf). File lắp `models/racks/A3R-840-3L.step` / `.FCStd`, vật tư + bảng cắt trong `A3R-840-3L_BOM.json`. Tham số trong `lib/a3_rack.py` (`A3RackSpec`).

```bash
freecadcmd scripts/build_a3_rack.py                       # dựng + kiểm tra va chạm + xuất + bản vẽ (vài phút)
A3_DRAW_ONLY=1 A3_PROJ_CACHE=/tmp/a3.pkl freecadcmd scripts/build_a3_rack.py   # chỉ vẽ lại 2D (dùng lại hình chiếu)
```

- **Vật tư:** ống nhôm Ø28 có 4 gân `VMC-AP-D2812` (17.3 m, 3 cây 6 m), 32 bộ khớp vuông `VMC-AJ-1A` (8 ở khung đáy, 8 thanh ngang, 8 ống dọc bên, 8 chân ống ngăn), 8 bộ khớp cong 90° `VMC-AJ-2A` (đầu ống ngăn), 4 bích ren `VMC-BS-2812A-M12`, 4 nắp `VMC-EC-D28A`. Placon `PL-401F_WM` (12 đoạn, 3 thanh 4 m) và 24 `PM-4010BR` lấy phần còn dư của PR 20260822. Bảng bóc có cột nhập số đang có: [`docs/A3R-840-3L_boc_vat_tu_nhom.xlsx`](docs/A3R-840-3L_boc_vat_tu_nhom.xlsx).
- **Khớp nhôm** (`lib/alu_joints.py`) vẽ theo bản vẽ Logiform `AJA-01` / `AJA-13` (Vimetco không có bản vẽ): đầu ống cách tâm ống kia **29.3 mm** (khớp thép HJ là 35), lồng vào khớp 23. Khớp móc vào gân ống nên chỉ lắp được 4 hướng cách nhau 90°, không nghiêng theo dốc làn được. Đầu khớp vát 45° nên 2 bộ lắp được cùng cao độ trên 2 mặt cột kề nhau (khung đáy). Không khoan ống, không có bulông M4 xuyên.
- **Kích thước:** dài 840 × rộng 1065 × cao 936 (đỉnh cột; khớp ống ngăn tầng trên cao 980). **Chỉ 4 cột ở 4 góc**, khoảng cột 807 × 1032: khung đáy kín z = 150. Mỗi tầng, mỗi bên có **1 ống dọc nằm ngang nối 2 cột** (z 532 tầng dưới, 912 tầng trên), cao ngang hông thùng: vừa là giằng dọc của khung bên, vừa là dẫn hướng mép ngoài của làn biên (cách hông thùng ≥ 8). Vì vậy cột đứng sát thùng và giá hẹp lại.
- **Làn tách biệt:** 3 làn bước 349. Giữa 2 làn có 1 ống ngăn Ø28 nằm ngang (2 ống mỗi tầng): tâm ống cao hơn mặt con lăn 164 ở đầu thấp, 121 ở đầu cao; lòng giữa 2 ống ngăn 321 (thùng 305 + 8 mỗi bên). Mép ngoài 2 làn biên dùng luôn ống dọc bên trên cột (không có làn bên cạnh nên không cần ống ngăn cao). 2 ray Placon mỗi làn, tâm cách 170 (đáy thùng côn ~255). Mỗi làn 2 thùng A3 370 × 305 × 160 (cạnh 370 dọc làn).
- **2 tầng ngược chiều, dốc 3°**, cả 2 tầng chứa thùng đầy (dưới 5 kg/thùng):
  - tầng trên: cấp ở phía sau (mặt con lăn 842), lấy ở phía trước (800);
  - tầng dưới: cấp ở phía trước (462), lấy ở phía sau (420). Khe cấp thùng phía trước: miệng thùng tầng dưới 620 → đáy ray tầng trên 757, hở ~137 mm.
- **Mỗi đầu mỗi tầng 1 thanh ngang** suốt bề ngang (`AJ-1A` trên 2 cột), ray treo `PM-4010BR`: thanh Ø28 nhô 25 mm trên mặt con lăn, là chặn ở đầu thấp và vách sau ở đầu cao. Mỗi đầu ống ngăn: `AJ-1A` trên thanh ngang → ống đứng ngắn (93.7 ở đầu thấp, 51.4 ở đầu cao) → `AJ-2A` → ống ngăn nằm ngang. Ống lồng của 2 khớp mỗi bên dài 52.3 mm, nên tâm ống ngăn phải cao hơn tâm thanh ngang đầu cao ít nhất ~108 mm (đang để 110, `divider_rise`).
- **Kiểm tra thanh ngang nhôm** (nhịp 973, 6 thùng × 5 kg / 2 đầu ≈ 147 N, ống dày 1.2): võng ~2.8 mm, ứng suất ~28 MPa. Nếu thùng nặng hơn hoặc ống mỏng hơn thì thêm cột giữa.
- **Cần kiểm tra trước khi cắt / lắp hết:** đo 29.3 và 23 trên khớp thật; độ dày ống; sức kẹp khớp AJ (chưa có số của hãng, lắp thử 1 thanh, chất tải gấp đôi, vạch dấu không lệch); ren M12x1.25 của bích ren với chân `VMC-LFM-60-12-100S`; thùng A3 côn theo mô hình (đáy ~292 × 255).

![Góc trước: thanh ngang 2 tầng, PM-4010BR, AJ-1A + ống đứng + AJ-2A của ống ngăn làn, ống dọc bên trên cột](docs/images/A3R-840-3L_front_detail.png)
