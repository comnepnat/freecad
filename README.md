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
│   └── joints/
│       └── hj2.py         # Dựng hình H-2, H-3 và cụm lắp HJ-2
├── scripts/
│   ├── build_hj2.py       # Script chạy headless tạo toàn bộ file CAD & ảnh HJ-2
│   └── build_pblsn4.py    # Script dựng tham số hóa đầy đủ lịch sử PartDesign cho PBLSN4
├── models/
│   ├── hj2/               # File xuất sẵn: H-2, H-3, bulông/đai ốc, HJ-2_Assembly
│   └── pblsn4/            # File PBLSN4.FCStd (đầy đủ lịch sử + Params) & bản vẽ gốc pblsn4.dxf
└── docs/images/
    ├── hj2_views.png      # Ảnh kiểm tra 4 góc nhìn HJ-2
    └── pblsn4_iso.png     # Ảnh xem trước mô hình 3D PBLSN4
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
