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
| `H-2` | Mảnh góc trong (`+X`, `+Y`) | Nhánh `65 mm`, dày `2.3 mm`, khe hở `2.4 mm` | `87.10 g` |
| `H-3` | Mảnh bao góc ngoài (`270°`) | Nhánh `65 mm`, cao cổ `32.6 mm`, dày `2.3 mm` | `114.86 g` |
| `WB-0625` (×2) | Bu-lông lục giác chìm M6×25 | ISO 4762, đầu `Ø10 × 6 mm`, chìm `5 mm` | `8.66 g × 2` |
| `Nu-0600` (×2) | Đai ốc M6 | ISO 4032, `s = 10 mm`, dày `5 mm` | `2.26 g × 2` |
| **Tổng bộ `HJ-2`** | **Cụm lắp hoàn chỉnh** | **Bao ngoài `81.3 × 81.3 × 32.6 mm`** | **`223.80 g`** |

- **Kiểm tra va chạm B-Rep (17 cặp cận kề kể cả 3 ống Ø28 mm):** `0.0000 mm³` (không cấn/chồng lấn).
- **Lỗ gia cường:** Khoan sẵn lỗ `Ø4.2 mm` tại `x / y = 50 mm` và mặt lưng `225°` của `H-3` để bắt vít tự khoan tăng cứng khi cần.

## 3. Cấu trúc thư mục

```text
├── lib/
│   ├── config.py          # Tham số ống Ø28, độ dày tôn t, khe siết, điểm chặn
│   ├── fasteners.py       # Bu-lông WB-0625 (M6×25) & đai ốc Nu-0600 (M6)
│   ├── pipe.py            # Ống thép bọc nhựa Ø28 mm
│   ├── export_utils.py    # Kiểm tra B-Rep/va chạm, xuất FCStd/STEP/STL, render PNG
│   ├── joints/
│   │   └── hj2.py         # Dựng hình H-2, H-3 và cụm lắp HJ-2
│   └── al28/              # Hệ ống nhôm định hình Ø28 (xem mục 6)
│       ├── config.py      # Thông số ống/khớp nhôm + bảng mã ống ASP/ACP/AJ-3143
│       ├── profiles.py    # Mặt cắt 5 loại ống nhôm Ø28
│       ├── fasteners.py   # Bulông M6×20 / M6×25 (WB-0620 / WB-0625)
│       └── joints.py      # Các bộ khớp nhôm AJ (AJA-01, 04, 08, 08A, 09, 13, 13B, 45R/L)
├── scripts/
│   ├── build_hj2.py       # Script chạy headless tạo toàn bộ file CAD & ảnh HJ-2
│   ├── build_pblsn4.py    # Script dựng tham số hóa đầy đủ lịch sử PartDesign cho PBLSN4
│   └── build_al28.py      # Dựng + kiểm tra + xuất toàn bộ thư viện ống/khớp nhôm Ø28
├── models/
│   ├── hj2/               # File xuất sẵn: H-2, H-3, bulông/đai ốc, HJ-2_Assembly
│   ├── pblsn4/            # File PBLSN4.FCStd (đầy đủ lịch sử + Params) & bản vẽ gốc pblsn4.dxf
│   └── al28/              # Ống nhôm (pipes/), bulông (fasteners/), mỗi bộ khớp một thư mục AJA-xx/ (và VMC-xx/)
└── docs/images/
    ├── hj2_views.png      # Ảnh kiểm tra 4 góc nhìn HJ-2
    ├── pblsn4_iso.png     # Ảnh xem trước mô hình 3D PBLSN4
    ├── al28_pipes.png     # Mặt cắt 5 loại ống nhôm Ø28
    └── al28_joints.png    # Ảnh 23 bộ khớp / phụ kiện nhôm lắp với ống
```

## 4. Tùy chỉnh độ dày tôn & dựng lại bằng FreeCAD

Mặc định thư viện dùng tôn dập **`2.3 mm`** (`< 2.5 mm`). Bạn có thể đổi sang `2.0 mm`, `2.5 mm` hoặc kích thước ống khác rồi chạy lại bằng `freecadcmd`:

```bash
# Mặc định (ống Ø28 mm, tôn dày 2.3 mm)
freecadcmd scripts/build_hj2.py

# Thử nghiệm với độ dày tôn 2.0 mm
WALL_THICKNESS=2.0 freecadcmd scripts/build_hj2.py
```

Các file `.FCStd`, `.step` (giữ nguyên cấu trúc cụm lắp ráp `App::Part`) và `.stl` sẽ được cập nhật tự động trong `models/hj2/`.

## 5. Khớp nối chữ thập 2 mảnh `PBLSN4` (tôn dập 2.75 mm, đầy đủ lịch sử PartDesign)

![PBLSN4 Isometric Preview](docs/images/pblsn4_iso.png)

- **File mô hình:** [`models/pblsn4/PBLSN4.FCStd`](models/pblsn4/PBLSN4.FCStd) (bản vẽ DXF gốc: [`models/pblsn4/pblsn4.dxf`](models/pblsn4/pblsn4.dxf), script dựng lại: [`scripts/build_pblsn4.py`](scripts/build_pblsn4.py)).
- **Thông số chính (liên kết bảng `Params` trong file `.FCStd`):**
  - Kích thước bao: `130 × 33 × 33 mm` (`Ø33 mm` ngoài, `Ø27.5 mm` trong, tôn dập `2.75 mm`).
  - Lỗ đứng xuyên suốt `Ø27.5 mm` tại tâm `X = 0`; 2 ống ngang lồng sâu `30 mm` mỗi đầu (`|X| = 35 → 65 mm`).
  - Hốc dập bắt bulông/đai ốc M6 (đáy tại `Y = ±10.5 mm`, lỗ bulông `Ø6.5 mm` tại `X = ±25.25 mm`), lỗ chốt ngang `Ø6.0 mm` tại `X = ±49.0 mm`, khe hở siết `2.1724 mm` tách 2 nửa đối xứng.

## 6. Hệ ống nhôm định hình Ø28 & khớp nhôm đúc AJ

Thư viện riêng cho **ống nhôm Ø28** (4 rãnh dọc ở góc 45°) và **khớp nhôm đúc AJ** (2 nửa kẹp + bulông M6 + đai ốc M6), theo catalogue Logiform/Leanway. Code trong `lib/al28/`, dựng lại bằng `scripts/build_al28.py`.

### 6.1 Ống nhôm (`models/al28/pipes/`)

![Mặt cắt ống nhôm Ø28](docs/images/al28_pipes.png)

| Mã | Mô tả | Dày | Khối lượng mô hình | Catalogue |
|---|---|---:|---:|---:|
| `ASP-1120` | Ống trơn 4 rãnh | 1.2 mm | 285 g/m | 347 g/m |
| `ASP-1200` | Ống trơn 4 rãnh | 2.0 mm | 459 g/m | 415 g/m |
| `ASP-1280` | Ống trơn 4 rãnh | 2.8 mm | 621 g/m | 476 g/m |
| `ACP-1120` | Ống có 16 gân răng trong | 1.2 mm | 474 g/m | 720 g/m |
| `AJ-3143` | Ống định hình có rãnh T + vách chữ thập | 1.5 mm | 582 g/m | 468 g/m |

- File `.FCStd` của ống là **Part::Extrusion** từ mặt cắt: mở FreeCAD, chọn `Pipe` → sửa `LengthFwd` để đổi chiều dài. Kèm `.step` dài 1000 mm.
- Khối lượng mô hình tính theo độ dày danh nghĩa nên **lệch catalogue** (catalogue không ghi kích thước rãnh/gân). Hình rãnh, gân răng ACP và rãnh T của AJ-3143 là **ước lượng từ ảnh sản phẩm**: cần đo mẫu thật để chỉnh trong `config.py` / `profiles.py`.

### 6.2 Các bộ khớp nhôm (`models/al28/AJA-xx/`)

![Các bộ khớp nhôm AJ](docs/images/al28_joints.png)

| Bộ | Chi tiết | Công dụng | Bulông | KL mô hình / catalogue (1 nửa) |
|---|---|---|---|---:|
| `AJA-01` | AJ-01 ×2 | Chữ T: đầu ống nhánh vào thân ống | M6×25 ×1 | 23.5 / 26.8 g |
| `AJA-04` | AJ-04 ×2 | Chữ thập: 2 ống nhánh đối diện qua thân ống (dài 104.7) | M6×25 ×2 | 52.0 / 61.3 g |
| `AJA-09` | AJ-09 ×2 | T kép: 2 ống nhánh song song bước 35 (cao 68) | M6×25 ×1 | 56.0 / 47.0 g |
| `AJA-13` | AJ-13 ×2 | Góc L 90° nối 2 đầu ống | M6×25 ×1 | 57.2 / 47.5 g |
| `AJA-13B` | AJ-13B ×2 | Góc L 90° chốt trong (ống lồng ngoài, phẳng Ø28, chốt dài 25) | M6×20 ×1 | 41.8 / 36.3 g |
| `AJA-45R` | AJ-45R + AJ-45L | Ống nhánh xiên 45° vào thân ống | M6×25 ×1 | 25.2 / 23.4 g |
| `AJA-08` | AJ-08 ×2 | Kẹp 2 ống song song, tâm cách 42 (bám rãnh trong) | M6×20 ×1 | 12.1 / 11.4 g |
| `AJA-08A` | AJ-08A ×2 | Kẹp 2 ống song song sát nhau, tâm cách 34.5 (bám rãnh ngoài) | M6×25 ×1 | 25.4 / 11.4 g |
| `AJA-01B` | AJ-01B ×2 | Chữ T chốt trong: ống nhánh lồng ngoài chốt dài 20, phẳng Ø28 | M6×20 ×1 | 17.1 / 16.9 g |
| `AJA-03` | AJ-03 + AJ-01 ×2 | Góc 3 chiều: thân ống + 2 ống nhánh vuông góc (+X, +Y) | M6×25 ×2 | AJ-03: 60.7 / 67.3 g |
| `AJA-05` | AJ-05 ×2 + AJ-06 ×2 | Khớp xoay chữ T, bản lề (xoay trong 1 mặt phẳng, ±80°) | M6×25 + M6×20 | 20.7 / 16.1 · 33.7 / 30.9 g |
| `AJA-05A` | AJ-05 ×2 + AJ-06A ×2 | Khớp xoay chữ T, cầu (nghiêng ~17° mọi hướng, xoay tròn) | M6×25 + M6×20 | 20.7 / 16.1 · 34.5 / 32.0 g |
| `AJA-06` | AJ-05A ×2 + AJ-06 ×2 | Khớp xoay nối thẳng 2 đầu ống, bản lề | M6×25 ×2 | 26.8 / 13.4 · 33.7 / 30.9 g |
| `AJA-06A` | AJ-05A ×2 + AJ-06A ×2 | Khớp xoay nối thẳng 2 đầu ống, cầu | M6×25 ×2 | 26.8 / 13.4 · 34.5 / 32.0 g |
| `AJA-07` | AJ-07 ×2 | Kẹp 2 ống bắt chéo vuông góc, tâm cách 42 | M6×25 ×1 | 14.0 / 13.6 g |
| `AJA-08W` | AJ-08W ×2 | Thanh nối 2 ống song song, tâm cách 82.2 | M6×20 ×2 | 32.6 / 28.9 g |
| `AJA-45W` | AJ-45W ×2 | Thanh giằng chéo 45° giữa ống đứng và ống ngang (demo kèm AJA-01 ở góc) | M6×20 ×2 | 44.1 / 47.8 g |
| `ACS-70` | ACS-70 ×1 | Đế bắt bánh xe giữa 2 ống song song tâm cách 55.5 | M8×35 + đai ốc M8 | 55.0 / 52.0 g |


Mỗi thư mục có: chi tiết rời (`.FCStd/.step/.stl`), `AJA-xx_Assembly` (2 nửa + bulông + đai ốc) và `AJA-xx_WithPipes_Demo` (lắp kèm ống `ASP-1120`). Bulông `WB-0620` / `WB-0625` (catalogue còn ghi `BT-0620` / `BT-0625`) và `BT-0835` (M8×35 cho ACS-70) ở `models/al28/fasteners/`; đai ốc dùng chung `Nu-0600`.

- **Gốc tọa độ:** `(0,0,0)` = giao điểm tâm ống (khớp xoay: tâm bi; AJA-07: tâm ống dưới); thân ống chạy theo **Z**, ống nhánh nằm trong mặt **XZ**; 2 nửa khớp tách theo mặt `y = 0` (khe hở 1 mm trước khi siết), bulông theo trục **Y**.
- **Kích thước lấy từ catalogue:** vỏ `Ø33`, lòng `Ø28`, ống lồng `23 mm`, điểm chặn ống `29.3 mm` từ tâm thân ống (AJ-01/04/09/13), AJ-04 dài `104.7`, AJ-08 tâm `42` × cao `27.7`, AJ-08A tâm `34.5` × `55.7 × 33`, AJ-09 cao `68`, AJ-13B `68 × 68` chốt `25`, AJ-01B dài `63.1` chốt `20`, AJ-07 tâm cách `42` rộng `27.6`, AJ-08W tâm `82.2`, ACS-70 tâm `55.5`, các kích thước tổng khớp xoay.
- **Ước lượng (chưa có bản vẽ):** vị trí bulông, độ sâu hốc lục giác, lõi rỗng đúc, góc gót AJ-45, điểm chặn ống AJ-45 (`36 mm` dọc trục nhánh), bi khớp xoay Ø18 / cổ Ø11, toàn bộ phụ kiện Vimetco (dựng theo ảnh). Khối lượng lệch catalogue chủ yếu do lõi rỗng đúc; lệch nhiều nhất: AJ-08A (25.4 / 11.4 g) và AJ-05A (26.8 / 13.4 g).
- **Kiểm tra tự động:** mọi chi tiết là 1 khối B-Rep kín hợp lệ; va chạm giữa 2 nửa khớp, bulông, đai ốc và ống = `0.0000 mm³` ở cả 23 bộ (`models/al28/al28_report.json`). Khớp xoay được kiểm ở góc demo (30°, 15°, 45°, 15°).

```bash
freecadcmd scripts/build_al28.py
# FreeCAD cài qua conda (gọi thẳng python của FreeCAD):
FREECAD_LIB=/duong/dan/FreeCAD/lib python scripts/build_al28.py
# Lắp demo với loại ống khác:
AL28_PIPE=ASP-1200 freecadcmd scripts/build_al28.py
```

> Lưu ý: `AJA-13B` dựng chốt vừa lòng ống của `AL28_PIPE` (mặc định `ASP-1120`); ống dày hơn cần build lại với `AL28_PIPE` tương ứng.

### 6.3 Phụ kiện tham khảo Vimetco

| Thư mục | Chi tiết | Công dụng | KL mô hình |
|---|---|---|---:|
| `VMC-AJ-10A-DL` | AJ-13 + đế VMC-AJ-10A-DL | Góc khung dolly nằm ngang, đế có lỗ Ø12.5 bắt cọc bánh xe (tâm 33, 33) | đế 131 g |
| `VMC-AJ-HC` | VMC-AJ-HC ×2 | Kẹp gắn mặt bàn (CLP-28): mặt bích phẳng, lỗ bắt vít gỗ Ø4.5 | 29.8 g/nửa |
| `VMC-EC-D28A` | 1 chi tiết nhựa | Nắp bịt lắp trong đầu ống, mũ 3 mm có rãnh | 3.4 g |
| `VMC-EC-D28N` | 1 chi tiết nhựa | Nắp chụp ngoài đầu ống | 6.6 g |
| `VMC-BS-2812A-M12` | 1 chi tiết | Bích ren M12 lắp trong ống D28×T1.2, bắt chân tăng chỉnh / bánh xe (ren vẽ bằng lỗ Ø10.6) | 30.9 g |

Bảng đối chiếu mã Vimetco ↔ AJ (theo ảnh sản phẩm trên vimetco.com.vn):

| Vimetco | Tương đương | | Vimetco | Tương đương |
|---|---|---|---|---|
| VMC-AJ-1A | AJ-01 (`AJA-01`) | | VMC-AJ-8A | AJ-08 (`AJA-08`) |
| VMC-AJ-1B | AJ-01B (`AJA-01B`) | | VMC-AJ-9A | gần AJ-08A (`AJA-08A`) |
| VMC-AJ-2A | AJ-13 (`AJA-13`) | | VMC-AJ-90A | AJ-45W (`AJA-45W`) |
| VMC-AJ-45A | AJ-45R/L (`AJA-45R`) | | Ống D28×T1.2 | `ASP-1120` |
| VMC-AJ-6A | AJ-07 (`AJA-07`) | | VMC-BN-M6x20 | bulông + đai ốc M6 |
| VMC-AJ-7A | khớp xoay AJ-05/06 (`AJA-05`…`AJA-06A`) | | VMC-BN-M8x40 | bulông M8 (ACS-70 dùng M8×35) |

Chưa dựng: khớp bánh xe VMC-CMB-100C/DL/M (phụ thuộc loại bánh xe).
