"""Build, check and export the two racks redesigned from the purchase request list only
(PR 20260822 "Vật tư sản xuất"): FR-2200-1L-PR (crate flow rack) and DC-1530-4L-PR
(door closer FIFO rack). Writes models/racks/<code>.FCStd/.step/_BOM.json, docs/images/<code>_*.png
and docs/PR_racks_BOM.md (usage of both racks against the PR quantities, cutting plans).

Usage:
  freecadcmd scripts/build_pr_racks.py
  PR_RACKS=DC freecadcmd scripts/build_pr_racks.py   # one rack only (FR or DC); MD table needs both
  RACK_NO_CHECK=1 ...                                 # skip the clash check (fast)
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
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

import numpy as np
import Part
from FreeCAD import Vector

from lib.dc_rack import DoorCloserRackBuilder, DoorCloserRackSpec
from lib.export_utils import _rasterize_panel, _write_png_rgb, export_assembly
from lib.flow_rack_pr import FlowRackPRSpec, RackBuilderPR

# --------------------------------------------------------------------------- PR list (available)
# code -> (PR line, description, qty, unit)
PR = {
    "VMC-SUS-D2808": (12, "Ống inox 201 Ø28 x 0.8 (cây 6 m)", 180.0, "m"),
    "HJ-10": (13, "Khớp nối VMC-HJ-10W", 60, "bộ"),
    "HJ-3": (14, "Khớp nối VMC-HJ-3W", 60, "bộ"),
    "HJ-4": (15, "Khớp nối VMC-HJ-4W", 20, "bộ"),
    "HJ-2": (16, "Khớp nối VMC-HJ-2W", 20, "bộ"),
    "HJ-7": (11, "Khớp xoay VMC-HJ-7W", 20, "bộ"),
    "VMC-HJ-90W": (17, "Khớp 90° VMC-HJ-90W", 20, "bộ"),
    "VMC-LFM-60-12-100S": (18, "Chân inox đặc Ø60xM12xL100", 40, "cái"),
    "VMC-BS-2808S-M12": (10, "Bích ren M12 cho ống inox D2808", 40, "cái"),
    "VMC-EC-D28": (19, "Nắp bịt đầu ống inox D28", 50, "cái"),
    "PL-401F_WM": (3, "Placon 40 PL-401F_WM (thanh 4 m)", 40.0, "m"),
    "PM-4010A": (4, "Đầu đỡ PM-4010A", 40, "cái"),
    "PM-4010BR": (5, "Đầu đỡ PM-4010BR", 40, "cái"),
    "PM-4011C": (6, "Đầu nối PM-4011C", 40, "cái"),
    "PL-801M_WL": (7, "Placon 80 PL-801M_WL (thanh 4 m)", 8.0, "m"),
    "PM-8010A": (8, "Đầu đỡ PM-8010A", 6, "cái"),
    "PM-8010BR": (9, "Đầu đỡ PM-8010BR", 6, "cái"),
    "NP-0215": (2, "Bảng tên A5 NP-0215", 40, "cái"),
}
PIPE_BAR, TRACK_BAR, KERF = 6000.0, 4000.0, 3.0
# joints and fasteners not in the PR (buy separately); the M6 bolts/nuts of the HJ sets come with them
EXTRA = {"HJ-1": "Khớp T VMC-HJ-1W (bộ), thay VMC-HJ-10W của PR",
         "TS-0440": "Bulông M4x40 xuyên ống (chống trượt)", "NU-0400": "Đai ốc M4",
         "WB-0612": "Bulông M6x12 bắt máng Placon vào PM", "WB-0640": "Bulông M6x40 kẹp PM vào ống"}

ALLOWED = {
    frozenset(("mount", "pipe")),  # PM clips are 27.6 wide on a Ø28 pipe (press fit)
    frozenset(("foot",)),  # stud in the insert thread
    frozenset(("foot", "pipe")),
    frozenset(("cap", "pipe")),  # plug fins inside the pipe end
}


def check(comps):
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
                continue
            v = ci["shape"].common(cj["shape"]).Volume
            if v <= 1.0:
                continue
            row = (ci["label"], cj["label"], round(v, 1))
            (allowed if frozenset((ci["group"], cj["group"])) in ALLOWED else clashes).append(row)
    return clashes, allowed


def panel(comps, eye, w, h, defl=1.5):
    meshes = []
    for c in comps:
        for sol in c["shape"].Solids:
            v, t = sol.tessellate(defl)
            if t:
                meshes.append((np.array([[p.x, p.y, p.z] for p in v]), np.array(t, dtype=np.int32), c["color"], (0, 0, 0)))
    return _rasterize_panel(meshes, w, h, eye, (0.0, 0.0, 1.0), pad_frac=0.05)


def crop(comps, lo, hi, keep_crates=False):
    box = Part.makeBox(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], Vector(*lo))
    bb = box.BoundBox
    out = []
    for c in comps:
        if (c["group"] == "crate" and not keep_crates) or not c["shape"].BoundBox.intersect(bb):
            continue
        if c["group"] in ("pipe", "track", "crate", "sheet", "trim", "liner"):
            sh = c["shape"].common(box)
            if sh.Volume < 1.0:
                continue
        elif bb.isInside(c["shape"].BoundBox.Center):
            sh = c["shape"]
        else:
            continue
        out.append(dict(c, shape=sh))
    return out


def nest(pieces, bar):
    """First-fit decreasing: list of bars, each a list of (length, tag)."""
    bars = []
    for L, tag in sorted(pieces, key=lambda p: -p[0]):
        if L + KERF > bar:
            raise ValueError(f"{tag}: {L} > bar {bar}")
        for b in bars:
            if sum(x[0] + KERF for x in b) + L + KERF <= bar:
                b.append((L, tag))
                break
        else:
            bars.append([(L, tag)])
    return bars


def split_counts(b):
    """Parts of a builder: (in PR, extra hardware, set hardware) dicts."""
    pm_nuts = sum(n for (m, f, u), n in b.pm_fasteners.items() if f == "NU-0600")
    pr, extra, sets = {}, {}, {}
    for k, n in b.counts.items():
        if k in PR:
            pr[k] = n
        elif k in EXTRA:
            extra[k] = n
        elif k == "NU-0600":
            if pm_nuts:
                extra["NU-0600 (PM)"] = pm_nuts
            if n - pm_nuts:
                sets["NU-0600"] = n - pm_nuts
        else:
            sets[k] = n
    return pr, extra, sets


def pipe_pieces(b):
    return [(L, tag) for tag, L in b.cut_list if not tag.startswith("Placon")]


def track_pieces(b):
    return [(L, tag) for tag, L in b.cut_list if tag.startswith("Placon")]


def cut_rows(pieces):
    rows = {}
    for L, tag in pieces:
        rows.setdefault(L, []).append(tag)
    return [{"length_mm": L, "qty": len(t), "use": sorted(set(t))} for L, t in sorted(rows.items(), key=lambda kv: -kv[0])]


def run_check(code, comps):
    bad = [c["label"] for c in comps if not c["shape"].isValid()]
    print(f"=== {code}: {len(comps)} components, invalid shapes: {len(bad)} {bad[:5]}", flush=True)
    clashes = []
    if os.environ.get("RACK_NO_CHECK") != "1":
        clashes, allowed = check(comps)
        print(f"  allowed overlaps (press fit / thread): {len(allowed)}", flush=True)
        for r in clashes:
            print(f"  [CLASH] {r[0]} <-> {r[1]}: {r[2]} mm3", flush=True)
        print(f"  clashes: {len(clashes)}", flush=True)
    return bad, clashes


# --------------------------------------------------------------------------- racks
def build_fr(out_dir, img_dir):
    s = FlowRackPRSpec()
    assert not s.check_collars(), s.check_collars()
    b = RackBuilderPR(s)
    comps = b.build()
    bad, clashes = run_check(s.code, comps)
    export_assembly(s.code, comps, out_dir, export_stl=False)
    pr, extra, sets = split_counts(b)

    def level(lv):
        low = 0.0 if lv == "feed" else s.lp
        return {"roller_top_front": round(s.rt(lv, 0), 1), "roller_top_rear": round(s.rt(lv, s.lp), 1),
                "guide_above_roller_mm": list(s.guide_offsets(lv)),
                "stopper_z": round(s.stop_z(lv), 1),
                "stopper": "ống đỡ ray PM-4010BR (đầu thấp)",
                "stopper_pipe_top_above_roller_mm": round(s.stop_top_above(lv, low), 1),
                "mid_support_z": [round(s.mid_z(lv, x), 1) for x in s.mid_lines]}

    bom = {
        "code": s.code,
        "based_on": "FR-2200-1L (models/racks/FR-2200-1L*): cùng quy trình, chiều cao, độ dốc, thùng H150",
        "overall_mm": {"length": round(s.lp + 33), "width": round(s.ys[-1] - s.ys[0] + 33), "height": round(s.post_top)},
        "post_top_mm": {f"{x:g}": round(s.post_top_at(x), 1) for x in s.xs},
        "post_lines_x_mm": [round(x, 1) for x in s.xs],
        "mid_support_lines_x_mm": [round(x, 1) for x in s.mid_lines],
        "levels": {"feed (tầng trên, tiến)": level("feed"), "return (tầng dưới, hồi)": level("return")},
        "op_station": {"flat_from_x": round(s.x_op, 1), "roller_top": round(s.rt("feed", s.lp), 1),
                       "rear_stopper_z": round(s.op_stop_z, 1),
                       "rear_stopper_pipe_top_above_roller_mm": round(s.stop_top_above("feed", s.lp), 1)},
        "slope_deg": s.slope_deg,
        "track_span_mm": round(max(x1 - x0 for x0, x1 in zip(s.rail_lines[:-1], s.rail_lines[1:])) / math.cos(s.a)),
        "changes_vs_FR-2200-1L": [
            "Ống LP-1100 -> ống inox VMC-SUS-D2808 Ø28x0.8",
            "Khớp T trên cột: VMC-HJ-1W, mua ngoài PR. Không dùng VMC-HJ-10W trong PR: khớp xoay ôm trên bạc nhựa, siết hết vẫn tuột trên cột",
            "Không có PM-4010E: ray nhịp 1.49 m (2 tầng) là 1 thanh liền, móc 2 đầu, giữa nhịp gác lên ống đỡ ngay dưới đáy máng "
            "trên hàng cột x = 743.5; cột giữa kết thúc bằng VMC-HJ-90W mang ống đỡ tầng tiến, ống đỡ tầng hồi trên VMC-HJ-1W",
            "Đầu thấp của ray (vị trí bơm dầu, cuối vị trí OP, cuối tầng hồi) treo PM-4010BR: ống đỡ nhô 25 mm trên mặt con lăn "
            "làm chặn, bỏ 3 thanh chặn riêng (trước cao 117 / 124 / 77 mm)",
            "Ray tầng hồi chia 2 đoạn, nối trên thanh đỡ x = 1487 bằng 2 móc PM-4010A đối đầu (ray ±140 phía trước, ±90 phía sau)",
            "Không có HJ-12: mỗi nhịp ống dẫn hướng có HJ-7 riêng ở 2 đầu; chỗ 2 nhịp gặp nhau trên 1 cột, 2 cổ HJ-7 xếp chồng, "
            "ống dẫn hướng xen kẽ 87 / 48 mm trên mặt con lăn (tầng tiến: dốc 87, OP 48; tầng hồi: 48 / 87 / 48)",
            "Chân AD-3012SS + CN-3010MS -> chân inox VMC-LFM-60-12-100S + bích ren VMC-BS-2808S-M12",
            "Nắp PJ-110C -> nút bịt VMC-EC-D28",
        ],
        "cut_list_pipe": cut_rows(pipe_pieces(b)),
        "cut_list_placon": cut_rows(track_pieces(b)),
        "parts_in_PR": dict(sorted(pr.items())),
        "hardware_not_in_PR": dict(sorted(extra.items())),
        "hardware_with_joint_sets": dict(sorted(sets.items())),
        "pm_fasteners": [{"mount": m, "fastener": f, "use": u, "qty": n} for (m, f, u), n in sorted(b.pm_fasteners.items())],
        "through_bolt_holes_in_pipes": sum(c.get("holes", 0) for c in comps),
    }
    with open(os.path.join(out_dir, f"{s.code}_BOM.json"), "w", encoding="utf-8") as f:
        json.dump(bom, f, ensure_ascii=False, indent=1)

    _write_png_rgb(os.path.join(img_dir, f"{s.code}_iso.png"), panel(comps, (-1.0, -1.3, 0.75), 1400, 1000))
    _write_png_rgb(os.path.join(img_dir, f"{s.code}_side.png"), panel(comps, (0.0, -1.0, 0.0), 1400, 800))
    y0, x = s.ys[0], s.rail_lines[1]
    near = crop(comps, (x - 260, y0 - 70, 240), (x + 260, y0 + 200, 900))
    _write_png_rgb(os.path.join(img_dir, f"{s.code}_junction.png"), panel(near, (-1.0, -1.2, 0.5), 1200, 1100, 0.3))
    rear = crop(comps, (s.lp - 260, y0 - 70, 680), (s.lp + 70, y0 + 230, s.post_top + 20))
    _write_png_rgb(os.path.join(img_dir, f"{s.code}_rear_stop.png"), panel(rear, (1.0, -1.2, 0.6), 1100, 1000, 0.3))
    front = crop(comps, (-70, y0 - 70, 600), (260, y0 + 230, s.post_top + 20))
    _write_png_rgb(os.path.join(img_dir, f"{s.code}_front_stop.png"), panel(front, (-1.0, -1.2, 0.6), 1100, 1000, 0.3))
    if s.mid_lines:
        xm = s.mid_lines[0]
        mid = crop(comps, (xm - 220, y0 - 70, 200), (xm + 220, y0 + 260, s.mid_z("feed", xm) + 60))
        _write_png_rgb(os.path.join(img_dir, f"{s.code}_mid.png"), panel(mid, (-1.0, -1.2, 0.5), 1100, 1100, 0.3))
    for x0, x1 in s.tie_spans()[:1]:
        z = s.tie_z(x0, x1)
        tie = crop(comps, (x0 - 70, y0 - 70, z - 330), (x0 + 330, y0 + 120, z + 200))
        _write_png_rgb(os.path.join(img_dir, f"{s.code}_tie.png"), panel(tie, (-1.0, -1.4, 0.4), 1100, 1100, 0.3))
    print("  images written", flush=True)
    return s, b, comps, bom, bad or clashes


def build_dc(out_dir, img_dir):
    s = DoorCloserRackSpec()
    assert not s.check(), s.check()
    b = DoorCloserRackBuilder(s)
    comps = b.build()
    bad, clashes = run_check(s.code, comps)
    export_assembly(s.code, comps, out_dir, export_stl=False)
    pr, extra, sets = split_counts(b)
    ga, gb = s.guides_y()
    bom = {
        "code": s.code,
        "based_on": "handoff/fifo-door-closer (giá inox 4 làn, thân xếp dọc, 12 con mỗi chiều)",
        "overall_mm": {"length": round(s.length), "width": round(s.width + 33), "height": round(s.post_top)},
        "body_assumed_mm_kg": [s.body_l, s.body_w, s.body_h, s.body_kg],
        "lanes": {n: round(y, 1) for n, y in s.lanes()},
        "lane_clear_width_mm": round(s.guide_pitch - 28, 1),
        "guides_y_mm": {"A": ga, "B": gb},
        "slope_deg": s.slope_deg,
        "roller_top_mm": {"exit (thấp)": round(s.exit_rt, 1), "entry (cao)": round(s.rt("A", 0), 1)},
        "beams_z_mm": {"P (đầu ra: PM-4010BR + chặn + dẫn hướng làn ra, khung trên HJ-2)": round(s.z_p, 1),
                       "G (đầu vào: PM-4010BR + vách sau + dẫn hướng làn vào, đỉnh cột HJ-90)": round(s.z_g, 1)},
        "stop": f"ống P (Ø28) cao hơn mặt con lăn {s.e + 14:.1f} mm ở đầu ra, tâm cao hơn {s.e:.1f} mm",
        "guide_above_roller_mm": round(s.e, 1),
        "capacity": {"per_lane": s.per_lane, "per_direction": s.per_lane * s.lanes_a,
                     "lane_usable_mm": round(s.lp - s.entry_x - s.exit_clear, 1)},
        "cut_list_pipe": cut_rows(pipe_pieces(b)),
        "cut_list_placon": cut_rows(track_pieces(b)),
        "parts_in_PR": dict(sorted(pr.items())),
        "hardware_not_in_PR": dict(sorted(extra.items())),
        "hardware_with_joint_sets": dict(sorted(sets.items())),
        "pm_fasteners": [{"mount": m, "fastener": f, "use": u, "qty": n} for (m, f, u), n in sorted(b.pm_fasteners.items())],
        "through_bolt_holes_in_pipes": sum(c.get("holes", 0) for c in comps),
    }
    with open(os.path.join(out_dir, f"{s.code}_BOM.json"), "w", encoding="utf-8") as f:
        json.dump(bom, f, ensure_ascii=False, indent=1)

    _write_png_rgb(os.path.join(img_dir, f"{s.code}_iso.png"), panel(comps, (-1.0, -1.3, 0.8), 1400, 1000))
    _write_png_rgb(os.path.join(img_dir, f"{s.code}_side.png"), panel(comps, (0.0, -1.0, 0.0), 1400, 700))
    _write_png_rgb(os.path.join(img_dir, f"{s.code}_top.png"), panel(comps, (0.0, -0.001, 1.0), 1400, 700))
    # End 1 close-up: B exit (BR stop on P) beside A entry (BR on G, guide T on G)
    z0 = s.exit_rt - 80
    near = crop(comps, (-60, ga[1] - 50, z0), (380, gb[1] + 50, s.z_g + 60), keep_crates=True)
    _write_png_rgb(os.path.join(img_dir, f"{s.code}_end1.png"), panel(near, (-1.0, -0.9, 0.7), 1300, 1100, 0.3))
    corner = crop(comps, (-70, -70, s.z_p - 60), (200, 200, s.post_top + 20))
    _write_png_rgb(os.path.join(img_dir, f"{s.code}_top_corner.png"), panel(corner, (-1.0, -1.2, 0.7), 1000, 1000, 0.3))
    print("  images written", flush=True)
    return s, b, comps, bom, bad or clashes


# --------------------------------------------------------------------------- summary
def write_md(results):
    (fs, fb, _, fbom, _), (ds, db, _, dbom, _) = results["FR"], results["DC"]
    pipes = [(L, f"{fs.code}: {t}") for L, t in pipe_pieces(fb)] + [(L, f"{ds.code}: {t}") for L, t in pipe_pieces(db)]
    tracks = [(L, f"{fs.code}: {t}") for L, t in track_pieces(fb)] + [(L, f"{ds.code}: {t}") for L, t in track_pieces(db)]
    pbars, tbars = nest(pipes, PIPE_BAR), nest(tracks, TRACK_BAR)
    use = {}
    for bom in (fbom, dbom):
        for k, n in bom["parts_in_PR"].items():
            use.setdefault(k, [0, 0])
    for k, n in fbom["parts_in_PR"].items():
        use[k][0] = n
    for k, n in dbom["parts_in_PR"].items():
        use[k][1] = n
    pipe_m = [sum(L for L, _ in pipe_pieces(x)) / 1000.0 for x in (fb, db)]
    track_m = [sum(L for L, _ in track_pieces(x)) / 1000.0 for x in (fb, db)]
    L = ["# Vật tư 2 giá theo PR 20260822 \"Vật tư sản xuất\"", "",
         f"Dựng lại bằng `freecadcmd scripts/build_pr_racks.py`. Giá 1: `{fs.code}` (giá con lăn thùng H150). "
         f"Giá 2: `{ds.code}` (giá FIFO thân door closer).", "",
         "## Dùng so với số lượng trong PR", "",
         f"| Dòng PR | Vật tư | Có | {fs.code} | {ds.code} | Tổng dùng | Còn lại |", "|---:|---|---:|---:|---:|---:|---:|"]
    for code, (line, desc, qty, unit) in sorted(PR.items(), key=lambda kv: kv[1][0]):
        if code == "VMC-SUS-D2808":
            a, b_ = pipe_m
            used = f"{a + b_:.1f} m ({len(pbars)} cây 6 m)"
            a, b_ = f"{a:.1f} m", f"{b_:.1f} m"
            left = f"{qty - 6 * len(pbars):.0f} m ({int(qty // 6) - len(pbars)} cây)"
        elif code == "PL-401F_WM":
            a, b_ = track_m
            used = f"{a + b_:.1f} m ({len(tbars)} thanh 4 m)"
            a, b_ = f"{a:.1f} m", f"{b_:.1f} m"
            left = f"{qty - 4 * len(tbars):.0f} m ({int(qty // 4) - len(tbars)} thanh)"
        else:
            a, b_ = use.get(code, [0, 0])
            used = a + b_
            left = qty - used
            if used > qty:
                left = f"**THIẾU {used - qty}**"
        L.append(f"| {line} | {desc} (`{code}`) | {qty:g} {unit} | {a} | {b_} | {used} | {left} |")
    L += ["", "`VMC-HJ-90W` dùng ở đỉnh cột: 4 cột DC (thanh G) và 2 cột giữa nhịp FR (ống đỡ ray tầng tiến). Các cột "
          "khác của FR không dùng được vì ngay dưới đỉnh cột có cổ HJ-7 (tay khớp góc ôm 65 mm đỉnh cột). "
          "`PM-4010BR` (đầu đỡ chìm) ở mọi đầu thấp của ray: ống đỡ nhô 25 mm trên mặt con lăn làm chặn. "
          "**`HJ-7` dùng hết 20/20** (ống dẫn hướng tầng hồi chia 3 đoạn vì cột giữa nhịp): không còn dự phòng. "
          "Không dùng: `PM-4011C` (đầu nối máng, không cần vì mỗi ray là 1 đoạn liền), Placon 80 `PL-801M_WL` + "
          "`PM-8010A/BR` (để dành, xem phương án trong README), `HJ-4`; "
          "bảng tên `NP-0215` không vẽ (treo tùy chỗ).", "",
          "## Khớp HJ-1 và ốc vít ngoài PR (mua lẻ)", "", "| Mã | Dùng cho | FR | DC | Tổng |", "|---|---|---:|---:|---:|"]
    keys = sorted(set(fbom["hardware_not_in_PR"]) | set(dbom["hardware_not_in_PR"]))
    for k in keys:
        a, b_ = fbom["hardware_not_in_PR"].get(k, 0), dbom["hardware_not_in_PR"].get(k, 0)
        L.append(f"| `{k}` | {EXTRA.get(k, 'Đai ốc M6 cho bulông PM')} | {a} | {b_} | {a + b_} |")
    L += ["", "`HJ-1`: bảng này tính theo `DC-1530-4L-PR` (đã bỏ, giữ khớp cũ). Giá door closer đang làm là `DC-1010-2S-PR`, cần thêm 12 bộ `HJ-1`: tổng 2 giá 26 bộ, nên mua 30.", "",
          "Bulông M6x25 + đai ốc M6 đi kèm bộ khớp HJ (không tính ở đây). Mã `WB-06xx`, `TS-0440` là mã giả định "
          "theo kiểu Logiform; bulông M4 xuyên có thể bỏ nếu kẹp chặt đủ, nhưng ống inox 0.8 mỏng nên nên giữ.", "",
          f"## Bảng cắt ống inox (cây {PIPE_BAR / 1000:g} m, mạch cắt {KERF:g} mm)", ""]
    for i, bar in enumerate(pbars, 1):
        used = sum(x + KERF for x, _ in bar)
        L.append(f"- Cây {i}: " + " + ".join(f"{x:g}" for x, _ in bar) + f" (thừa {PIPE_BAR - used:.0f})")
    L += ["", f"## Bảng cắt Placon PL-401F_WM (thanh {TRACK_BAR / 1000:g} m)", ""]
    for i, bar in enumerate(tbars, 1):
        used = sum(x + KERF for x, _ in bar)
        L.append(f"- Thanh {i}: " + " + ".join(f"{x:g} ({t.split(': ')[0][:2]})" for x, t in bar) + f" (thừa {TRACK_BAR - used:.0f})")
    L += ["", "## Chi tiết từng đoạn", ""]
    for code, bom in ((fs.code, fbom), (ds.code, dbom)):
        L += [f"### {code}", "", "| Ống inox L (mm) | SL | Dùng cho |", "|---:|---:|---|"]
        L += [f"| {r['length_mm']:g} | {r['qty']} | {', '.join(r['use'])} |" for r in bom["cut_list_pipe"]]
        L += ["", "| Placon L (mm) | SL | Dùng cho |", "|---:|---:|---|"]
        L += [f"| {r['length_mm']:g} | {r['qty']} | {', '.join(r['use'])} |" for r in bom["cut_list_placon"]]
        L.append("")
    with open(os.path.join(REPO_ROOT, "docs", "PR_racks_BOM.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print("\n".join(L[:40]))


def main():
    out_dir = os.path.join(REPO_ROOT, "models", "racks")
    img_dir = os.path.join(REPO_ROOT, "docs", "images")
    which = os.environ.get("PR_RACKS", "FR,DC").split(",")
    results, failed = {}, False
    if "FR" in which:
        results["FR"] = build_fr(out_dir, img_dir)
        failed |= bool(results["FR"][4])
    if "DC" in which:
        results["DC"] = build_dc(out_dir, img_dir)
        failed |= bool(results["DC"][4])
    for k, r in results.items():
        print(json.dumps({kk: r[3][kk] for kk in ("code", "overall_mm", "parts_in_PR", "hardware_not_in_PR")},
                         ensure_ascii=False))
    if len(results) == 2:
        write_md(results)
    if failed:
        raise RuntimeError("rack checks failed")


if __name__ in ("__main__", "build_pr_racks") and not getattr(sys, "_pr_racks_done", False):
    sys._pr_racks_done = True
    try:
        main()
    except Exception:
        import traceback

        traceback.print_exc()
        sys.exit(1)
