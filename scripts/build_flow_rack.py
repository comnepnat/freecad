"""Build, check and export the two-level flow rack (top feed, bottom return).

Usage:
  freecadcmd scripts/build_flow_rack.py
  RACK_LENGTH=2200 RACK_LANES=1 RACK_SLOPE=2 freecadcmd scripts/build_flow_rack.py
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

import numpy as np
import Part
from FreeCAD import Vector

from lib.export_utils import _rasterize_panel, _write_png_rgb, export_assembly
from lib.flow_rack import FlowRackSpec, RackBuilder

# overlaps that are part of the design, not clashes
ALLOWED = {
    frozenset(("mount", "pipe")),  # PM clips are 27.6 wide on a Ø28 pipe (press fit)
    frozenset(("foot",)),  # leveling stud screwed into the cap nut thread
    frozenset(("foot", "pipe")),  # cap nut sleeve inside the pipe end
    frozenset(("cap", "pipe")),  # PJ-110C fins inside the pipe end
}


def check(comps):
    """Pairwise overlap check; returns (clashes, allowed) as lists of (a, b, mm3)."""
    clashes, allowed = [], []
    bbs = [c["shape"].BoundBox for c in comps]
    for i in range(len(comps)):
        for j in range(i + 1, len(comps)):
            a, b = bbs[i], bbs[j]
            if (a.XMax < b.XMin or b.XMax < a.XMin or a.YMax < b.YMin or b.YMax < a.YMin
                    or a.ZMax < b.ZMin or b.ZMax < a.ZMin):
                continue
            ci, cj = comps[i], comps[j]
            if ci["group"] == "track" and cj["group"] == "track":
                continue  # channel / rollers / axles of one track touch by design
            v = ci["shape"].common(cj["shape"]).Volume
            if v <= 1.0:
                continue
            row = (ci["label"], cj["label"], round(v, 1))
            key = frozenset((ci["group"], cj["group"]))
            (allowed if key in ALLOWED else clashes).append(row)
    return clashes, allowed


def render(comps, path, eye, w, h):
    meshes = []
    for c in comps:
        for sol in c["shape"].Solids:
            v, t = sol.tessellate(1.5)
            if not t:
                continue
            meshes.append((np.array([[p.x, p.y, p.z] for p in v]), np.array(t, dtype=np.int32), c["color"], (0, 0, 0)))
    img = _rasterize_panel(meshes, w, h, eye, (0.0, 0.0, 1.0), pad_frac=0.05)
    _write_png_rgb(path, img)


def crop(comps, lo, hi):
    """Components around a detail: pipes and tracks cut to the box, other parts kept whole
    when their centre is inside it; crates left out."""
    box = Part.makeBox(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], Vector(*lo))
    bb = box.BoundBox
    out = []
    for c in comps:
        if c["group"] == "crate" or not c["shape"].BoundBox.intersect(bb):
            continue
        if c["group"] in ("pipe", "track"):
            sh = c["shape"].common(box)
            if sh.Volume < 1.0:
                continue
        elif bb.isInside(c["shape"].BoundBox.Center):
            sh = c["shape"]
        else:
            continue
        out.append(dict(c, shape=sh))
    return out


def panel(comps, eye, w, h):
    meshes = []
    for c in comps:
        for sol in c["shape"].Solids:
            v, t = sol.tessellate(0.3)
            if t:
                meshes.append((np.array([[p.x, p.y, p.z] for p in v]), np.array(t, dtype=np.int32), c["color"], (0, 0, 0)))
    return _rasterize_panel(meshes, w, h, eye, (0.0, 0.0, 1.0), pad_frac=0.06)


def render_details(s, b, comps, img_dir):
    """Front post of the top level (support + PM hook, guide hinge HJ-7, stopper, M4 through bolts)
    and the bottom frame joints (HJ-2 corner, HJ-3 middle post)."""
    y0 = s.ys[0]
    near = crop(comps, (-70, y0 - 60, b.zc["feed"][0.0] - 25), (190, y0 + 130, s.stop_z("feed") + 30))
    _write_png_rgb(os.path.join(img_dir, f"{s.code}_joint_pins.png"), panel(near, (-1.0, -1.1, 0.7), 1000, 1000))
    z = s.bottom_beam_z
    corner = crop(comps, (-70, y0 - 60, z - 50), (170, y0 + 170, z + 50))
    mid = crop(comps, (s.xs[1] - 170, y0 - 60, z - 50), (s.xs[1] + 170, y0 + 170, z + 50))
    img = np.hstack([panel(corner, (-1.0, -1.2, 0.9), 800, 800), panel(mid, (-1.0, -1.2, 0.9), 800, 800)])
    _write_png_rgb(os.path.join(img_dir, f"{s.code}_bottom_frame.png"), img)


def main():
    s = FlowRackSpec(
        length=float(os.environ.get("RACK_LENGTH", 2200)),
        lanes=int(os.environ.get("RACK_LANES", 1)),
        slope_deg=float(os.environ.get("RACK_SLOPE", 2.0)),
    )
    b = RackBuilder(s)
    comps = b.build()
    print(f"=== {s.code}: {len(comps)} components ===", flush=True)
    bad = [c["label"] for c in comps if not c["shape"].isValid()]
    print(f"  invalid shapes: {len(bad)} {bad[:5]}", flush=True)

    if os.environ.get("RACK_NO_CHECK") != "1":
        clashes, allowed = check(comps)
        print(f"  allowed overlaps (press fit / thread): {len(allowed)}", flush=True)
        for r in clashes:
            print(f"  [CLASH] {r[0]} <-> {r[1]}: {r[2]} mm3", flush=True)
        print(f"  clashes: {len(clashes)}", flush=True)
    else:
        clashes = []

    out_dir = os.path.join(REPO_ROOT, "models", "racks")
    export_assembly(s.code, comps, out_dir, export_stl=False)

    # bill of materials
    pipes = {}
    for tag, L in b.cut_list:
        key = (tag.split(" tầng")[0] if tag.startswith("Placon") else "LP-1100 Ø28", L)
        pipes.setdefault(key, []).append(tag)
    kg = s.crate_kg
    spans = [b - a for a, b in zip(s.xs[:-1], s.xs[1:])]
    load = {
        "crates_per_lane_feed": s.crates_per_lane,
        "load_feed_kg": s.lanes * s.crates_per_lane * kg,
        "load_per_track_kg": s.crates_per_lane * kg / 2,
        "track_support_span_mm": round(max(spans) / math.cos(s.a)),
        "track_supports_per_rail_return": len(s.xs),
        "post_lines_x_mm": [round(x, 1) for x in s.xs],
        "crossbar_span_mm": round(s.lane_pitch),
    }
    def level_info(level):
        g = s.guide_offsets(level)
        zs = s.guide_plan(level)[0]
        low_x = 0.0 if level == "feed" else s.lp
        return {"roller_top_front": round(s.rt(level, 0), 1),
                "roller_top_rear": round(s.rt(level, s.lp), 1),
                "guide_above_roller_mm": [round(g[0], 1), round(g[1], 1)],
                "guide_collar_z_front": round(zs[0], 1), "guide_collar_z_rear": round(zs[-1], 1),
                "stopper_z": round(s.stop_z(level), 1),
                "stopper_above_roller_mm": round(s.stop_z(level) - s.rt(level, low_x), 1)}

    rows = []
    for (code, L), tags in sorted(pipes.items(), key=lambda kv: (kv[0][0], -kv[0][1])):
        rows.append({"item": code, "length_mm": L, "qty": len(tags), "use": sorted(set(tags))})
    bom = {
        "code": s.code,
        "overall_mm": {"length": round(s.lp + 2 * 16.5), "width": round(s.ys[-1] - s.ys[0] + 33),
                       "height": round(s.post_top + 2)},
        "levels": {
            "feed (tầng trên, tiến)": level_info("feed"),
            "return (tầng dưới, hồi)": level_info("return"),
        },
        "guides": "Ống dẫn hướng Ø28 dốc song song mặt con lăn hai bên làn, mỗi nhịp 1 ống giữa 2 tay bản lề H-6: "
                  "HJ-7 ở cột đầu/cuối, HJ-12 ở cột giữa; thanh chặn đặt trên cổ khớp bản lề cùng cột",
        "bottom_frame": {"z": s.bottom_beam_z,
                         "note": "Khung giằng đáy kín: ống dọc + ống ngang trên mọi cột, HJ-2 ở 4 góc, HJ-3 ở cột giữa"},
        "op_station": ({"note": "Đoạn sau tầng tiến nằm phẳng: OP đặt thùng bỏ hàng, đầy thì đẩy qua chỗ nối (2 móc PM-4010A trên 1 thanh đỡ, ray OP ±90 / ray dốc ±140) "
                                "xuống đoạn dốc, trôi về vị trí bơm dầu ở đầu trước",
                        "flat_from_x": round(s.x_op, 1), "roller_top": round(s.rt("feed", s.lp), 1),
                        "rear_stopper_z": round(s.op_stop_z, 1)} if s.op_len > 0 else None),
        "slope_deg": s.slope_deg,
        "lanes": s.lanes,
        "crate": s.crate,
        "load": load,
        "cut_list": rows,
        "parts": dict(sorted(b.counts.items())),
        "pm_fasteners": {
            "note": "Chỉ có trong BOM, chưa dựng 3D (vị trí lỗ trên PM là giả định). Mỗi PM-4010A / PM-4010E: "
                    "1 bulông M6 + NU-0600 qua lỗ Ø6.5 hai chân kẹp ống; 1 bulông M6 + NU-0600 từ dưới lên qua đáy máng đỡ "
                    "(PM-4010E: khoan Ø6.5 mặt đỡ) và gân đáy Placon (khoan Ø6.5), đai ốc nằm trên gân dưới con lăn. "
                    "Chiều dài bulông = chiều dày kẹp + đai ốc 5 + 2 ren, lấy chiều dài chuẩn ISO 4762; mã WB-06xx giả định",
            "items": [{"mount": m, "fastener": f, "use": u, "qty": n}
                      for (m, f, u), n in sorted(b.pm_fasteners.items())],
        },
        "through_bolts": {
            "note": "Bulông M4 xuyên qua lỗ có sẵn trên tay khớp HJ-1/HJ-2/HJ-3/HJ-4 (Ø4.2, cách tâm 50 mm, cùng mặt bulông kẹp); "
                    "khoan ống Ø4.2 qua lỗ khớp sau khi lắp, cách đầu ống 15 mm. Khớp bản lề HJ-7/HJ-12 của ống dẫn hướng "
                    "không có bulông xuyên (chỉ bulông kẹp M6)",
            "bolts_M4x40": b.counts.get("TS-0440", 0),
            "holes_in_pipes": sum(c.get("holes", 0) for c in comps),
        },
    }
    with open(os.path.join(out_dir, f"{s.code}_BOM.json"), "w", encoding="utf-8") as f:
        json.dump(bom, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: bom[k] for k in ("overall_mm", "levels", "op_station", "load", "parts", "pm_fasteners", "through_bolts")},
                     ensure_ascii=False, indent=1))
    for r in rows:
        print(f"  {r['item']:14s} L={r['length_mm']:7.1f} x{r['qty']:2d}  {', '.join(r['use'])}")

    img_dir = os.path.join(REPO_ROOT, "docs", "images")
    render(comps, os.path.join(img_dir, f"{s.code}_iso.png"), (-1.0, -1.3, 0.75), 1400, 1000)
    render(comps, os.path.join(img_dir, f"{s.code}_side.png"), (0.0, -1.0, 0.0), 1400, 800)
    render_details(s, b, comps, img_dir)
    print("  images written", flush=True)
    if clashes or bad:
        raise RuntimeError("rack checks failed")


if __name__ in ("__main__", "build_flow_rack") and not getattr(sys, "_rack_build_done", False):
    sys._rack_build_done = True
    try:
        main()
    except Exception:
        import traceback

        traceback.print_exc()
        sys.exit(1)
