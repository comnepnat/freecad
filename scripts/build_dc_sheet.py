"""Build, check and export the door closer push-through rack on 2 sloped sheet strips
(lib/dc_sheet_rack.py): models/racks/<code>.FCStd/.step/_BOM.json and docs/images/<code>_*.png.

Usage:
  freecadcmd scripts/build_dc_sheet.py
  RACK_NO_CHECK=1 ...   # skip the clash check (fast)
"""

import json
import math
import os
import sys

if sys.__stdout__ is not None:
    sys.stdout = sys.__stdout__
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in (REPO_ROOT, os.path.join(REPO_ROOT, "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

sys._pr_racks_done = True
import build_pr_racks as bpr  # noqa: E402

from lib.dc_sheet_rack import SheetRackBuilder, SheetRackSpec, liner_size  # noqa: E402
from lib.export_utils import _write_png_rgb, export_assembly  # noqa: E402


def build(out_dir, img_dir):
    s = SheetRackSpec()
    assert not s.check(), s.check()
    b = SheetRackBuilder(s)
    comps = b.build()
    bad, clashes = bpr.run_check(s.code, comps)
    export_assembly(s.code, comps, out_dir, export_stl=False)
    pr, extra, sets = bpr.split_counts(b)
    bom = {
        "code": s.code,
        "based_on": "tấm inox có sẵn 840 x 610 viền 15 (bằng 2 thùng H150), cắt dọc làm 2 làn dốc ngược nhau, đẩy thùng A3 nối đuôi",
        "overall_mm": {"length": round(s.length), "width": round(s.width + 33), "height": round(s.post_top)},
        "body_assumed_mm_kg": [s.body_l, s.body_w, s.body_h, s.body_kg],
        "bin": {"code": "A3", "outer_mm": [370, 305, 150], "bodies_per_bin": s.per_bin,
                "gross_kg": round(s.bin_gross_kg, 1), "base_model_mm": [round(v) for v in s.bin_base]},
        "sheet": {"tray_mm": [s.sheet_l, s.tray_w], "strip_mm": [s.sheet_l, round(s.strip_w, 1)],
                  "thickness_assumed_mm": s.sheet_t, "rim_mm": s.rim_h,
                  "cut": "cắt dọc chính giữa khay; viền giữ ở 2 đầu + cạnh dài ngoài, mép cắt quay vào giữa giá"},
        "buy_outside_PR": {
            f"Nẹp V nhôm {s.edge_v[0]:g}x{s.edge_v[0]:g}x{s.edge_v[1]:g}, L={s.sheet_l:g} (mép cắt)": 2,
            "Tấm UHMW-PE {:g} x {:g} x 1-2 (chỉ khi đẩy nặng tay)".format(*liner_size(s)): 2},
        "slope_deg": s.slope_deg,
        "surface_mm": {"đầu ra": round(s.surface("A", s.s_front * math.cos(s.a)), 1),
                       "đầu vào": round(s.surface("A", s.sheet_end_clear), 1)},
        "beams_z_mm": {"P (đầu ra)": round(s.z_p, 1), "G (đầu vào, HJ-90)": round(s.z_g, 1)},
        "supports_y_mm": {"A": s.supports_y("A"), "B": s.supports_y("B")},
        "lane_clear_width_mm": round(s.lane_clear, 1),
        "capacity": {"bins_per_lane": s.per_lane, "bodies_per_lane": s.per_lane * s.per_bin, "lanes": 2, "lane_usable_mm": round(s.usable, 1)},
        "cut_list_pipe": bpr.cut_rows(bpr.pipe_pieces(b)),
        "parts_in_PR": dict(sorted(pr.items())),
        "hardware_not_in_PR": dict(sorted(extra.items())),
        "hardware_with_joint_sets": dict(sorted(sets.items())),
        "through_bolt_holes_in_pipes": sum(c.get("holes", 0) for c in comps),
    }
    with open(os.path.join(out_dir, f"{s.code}_BOM.json"), "w", encoding="utf-8") as f:
        json.dump(bom, f, ensure_ascii=False, indent=1)
    _write_png_rgb(os.path.join(img_dir, f"{s.code}_iso.png"), bpr.panel(comps, (-1.0, -1.3, 0.8), 1400, 1000))
    _write_png_rgb(os.path.join(img_dir, f"{s.code}_side.png"), bpr.panel(comps, (0.0, -1.0, 0.0), 1400, 700))
    # End 2 close-up: exit of lane A (rim stop) beside the entry of lane B
    near = bpr.crop(comps, (s.lp - 300, -60, s.z_p - 60), (s.lp + 60, s.width + 60, s.post_top + 10), keep_crates=True)
    _write_png_rgb(os.path.join(img_dir, f"{s.code}_end2.png"), bpr.panel(near, (1.0, -0.8, 0.9), 1300, 1100, 0.3))
    print("  images written", flush=True)
    print(json.dumps({k: bom[k] for k in ("code", "overall_mm", "parts_in_PR", "hardware_not_in_PR")}, ensure_ascii=False))
    if bad or clashes:
        raise RuntimeError("rack checks failed")
    return s, b, comps, bom


if __name__ in ("__main__", "build_dc_sheet"):
    try:
        build(os.path.join(REPO_ROOT, "models", "racks"), os.path.join(REPO_ROOT, "docs", "images"))
    except Exception:
        import traceback

        traceback.print_exc()
        sys.exit(1)
