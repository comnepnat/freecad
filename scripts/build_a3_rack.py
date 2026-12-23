"""Build, check and export the 3-lane, 2-level A3 bin rack (lib/a3_rack.py) and draw its
2D dimensioned drawing (A3 sheet, 1:10).

Writes models/racks/<code>.FCStd/.step/_BOM.json, docs/images/<code>_*.png and
docs/drawings/<code>_2D.pdf/.png.

Usage:
  freecadcmd scripts/build_a3_rack.py
  RACK_NO_CHECK=1 freecadcmd scripts/build_a3_rack.py   # skip the clash check (fast)
  A3_DRAW_ONLY=1 ...                                     # 2D drawing only (no export / images)
  A3_PROJ_CACHE=/tmp/a3_proj.pkl ...                     # reuse the hidden-line projections (~20 min)
"""

import json
import math
import pickle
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

# reuse helpers of the other rack scripts without running them
sys._pr_racks_done = True
sys._rack_draw_done = True
sys._rack_build_done = True

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from build_pr_racks import cut_rows, crop, nest, panel, pipe_pieces, run_check, track_pieces
from draw_flow_rack import CRATE, DIM, FRAME, VIEWS, Sheet, project
from lib import alu_joints as aj
from lib.a3_rack import LEVELS, A3RackBuilder, A3RackSpec
from lib.export_utils import _write_png_rgb, export_assembly

PIPE_BAR, TRACK_BAR = 6000.0, 4000.0
RO = 16.5

# what each code is on this rack
NAMES = {
    aj.TEE: "Khớp vuông ngoài AJ-1A",
    aj.BEND: "Khớp cong 90° ngoài AJ-2A",
    "PM-4010BR": "Đầu đỡ Placon PM-4010BR (còn dư PR 20260822)",
    "PL-401F_WM": "Placon 40 PL-401F_WM (còn dư PR 20260822)",
    "VMC-LFM-60-12-100S": "Chân Ø60 M12 L100",
    aj.INSERT: "Bích ren M12 cho ống nhôm",
    aj.CAP: "Nắp bịt đầu ống nhôm",
}
JOINTS = (aj.TEE, aj.BEND)
WARN = "#c0392b"


def build(out_dir, img_dir):
    s = A3RackSpec()
    assert not s.check(), s.check()
    b = A3RackBuilder(s)
    comps = b.build()
    bad, clashes = run_check(s.code, comps)
    export_assembly(s.code, comps, out_dir, export_stl=False)
    pbars = nest(pipe_pieces(b), PIPE_BAR)
    tbars = nest(track_pieces(b), TRACK_BAR)
    c = s.crate_obj
    g = s.guides_y()
    load = s.lanes * s.crates_per_lane * s.crate_kg / 2.0 * 9.81  # N on one cross beam
    span = s.width - 2 * aj.STOP
    r_o, inertia = aj.R, aj.section(s.pipe_wall)["I"]
    sag = 5 * load * span ** 3 / (384 * 70000.0 * inertia)
    stress = load * span / 8.0 / (inertia / r_o)
    bom = {
        "code": s.code,
        "description": "Giá con lăn 3 làn, 2 tầng ngược chiều, mỗi làn 2 thùng A3 (370 dọc làn), 4 cột, "
                       "ống nhôm định hình Ø28 + khớp nhôm AJ, Placon PL-401F + PM-4010BR còn dư PR 20260822",
        "based_on": "DC-1530-4L-PR (lib/dc_rack.py): 4 cột, ray treo PM-4010BR trên thanh ngang 2 đầu; "
                    "ống ngăn giữa 2 làn nằm ngang trên AJ-1A + ống đứng ngắn + AJ-2A; "
                    "mỗi tầng 1 ống dọc bên trên 2 cột = giằng khung + dẫn hướng mép ngoài làn biên",
        "overall_mm": {"length": round(s.length), "width": round(s.width + 2 * RO),
                       "height": round(max(s.post_top(x) for x in s.xs) + 3)},
        "post_axis_mm": {"along_x": round(s.lp, 1), "across_y": round(s.width, 1)},
        "post_top_mm": {"trước (x = 0)": round(s.post_top(0.0), 1), "sau (x = lp)": round(s.post_top(s.lp), 1)},
        "posts": 4,
        "side_pipe_z": {lv: s.side_z(lv) for lv in LEVELS},
        "bin": {"code": s.crate, "size_mm": [c.L, c.W, s.crate_h], "kg_max": s.crate_kg, "per_lane": s.crates_per_lane,
                "per_level": s.crates_per_lane * s.lanes},
        "lanes": {"count": s.lanes, "pitch_mm": round(s.pitch, 1), "guides_y_mm": [round(y, 1) for y in g],
                  "clear_between_guides_mm": round(s.pitch - 28, 1),
                  "rail_centres_from_lane_centre_mm": s.rail_offset,
                  "rails_y_mm": [[round(y, 1) for y in s.rails_y(yc)] for yc in s.lane_centres()],
                  "usable_length_along_rollers_mm": round(s.lane_usable(), 1),
                  "needed_for_bins_mm": round(s.crates_per_lane * c.L + (s.crates_per_lane - 1) * s.crate_gap, 1)},
        "slope_deg": s.slope_deg,
        "levels": {"tầng trên (cấp ở sau, lấy ở trước)": s.level_info("top"),
                   "tầng dưới (cấp ở trước, lấy ở sau)": s.level_info("bottom")},
        "cross_beam_check": {"span_mm": round(span), "load_N": round(load), "sag_mm": round(sag, 1),
                             "stress_MPa": round(stress, 1), "pipe_wall_mm": s.pipe_wall,
                             "note": "tải rải đều, nhôm E = 70 GPa, tiết diện ống 4 gân đọc theo hình vẽ Logiform"},
        "assumptions": [
            f"Ống nhôm Ø28 dày {s.pipe_wall:g} mm (cần đo). Khớp vẽ theo bản vẽ Logiform AJA-01 / AJA-13: đầu ống cách tâm ống kia "
            f"{aj.STOP:g} mm, đo lại trên khớp thật trước khi cắt",
            "Sức kẹp khớp AJ trên ống: chưa có số của hãng, phải thử",
            "Thùng A3 370 x 305 x 160 (Nhựa Bình Thuận), đáy côn ~292 x 255 (mô hình)",
            f"Mỗi thùng dưới {s.crate_kg:g} kg: mỗi tầng 6 thùng ≤ {6 * s.crate_kg:g} kg",
            "Bích ren VMC-BS-2812A-M12 ghi ren M12x1.25: vặn thử với chân VMC-LFM-60-12-100S",
        ],
        "cut_list_pipe": cut_rows(pipe_pieces(b)),
        "cut_list_placon": cut_rows(track_pieces(b)),
        "pipe_bars_6m": [[x for x, _ in bar] for bar in pbars],
        "placon_bars_4m": [[x for x, _ in bar] for bar in tbars],
        "parts": {k: {"qty": n, "name": NAMES.get(k, k)} for k, n in sorted(b.counts.items())},
        "joint_bolts": "mỗi bộ khớp AJ kèm 1 bulông M6x20 + 1 đai ốc; không khoan ống, không có bulông M4 xuyên",
    }
    with open(os.path.join(out_dir, f"{s.code}_BOM.json"), "w", encoding="utf-8") as f:
        json.dump(bom, f, ensure_ascii=False, indent=1)

    _write_png_rgb(os.path.join(img_dir, f"{s.code}_iso.png"), panel(comps, (-1.0, -1.3, 0.75), 1400, 1100))
    _write_png_rgb(os.path.join(img_dir, f"{s.code}_iso_rear.png"), panel(comps, (1.0, -1.3, 0.75), 1400, 1100))
    _write_png_rgb(os.path.join(img_dir, f"{s.code}_side.png"), panel(comps, (0.0, -1.0, 0.0), 1200, 1000))
    zt = s.divider_z("top") + 40  # above the top-level bends
    front = crop(comps, (-70, -70, s.beam_z("bottom", 0.0) - 90), (330, g[1] + 60, zt), keep_crates=True)
    _write_png_rgb(os.path.join(img_dir, f"{s.code}_front_detail.png"), panel(front, (-1.0, -1.1, 0.6), 1200, 1100, 0.3))
    print("  images written", flush=True)
    return s, b, comps, bom, bad or clashes


# --------------------------------------------------------------------------- 2D drawing
def draw(s, b, comps):
    sh = Sheet()  # A3 landscape, 1:10 (draw_flow_rack.SCALE)
    frame = [c["shape"] for c in comps if c["group"] in ("pipe", "joint", "mount", "track", "foot", "cap")]
    crates = [c["shape"] for c in comps if c["group"] == "crate"]
    W = s.width
    origins = {"side": (40.0, 160.0), "front": (150.0 + W / 10.0, 160.0), "top": (40.0, 12.0)}
    # projections are cached on paper with the view origin at (0, 0): moving a view needs no new projection
    cache = os.environ.get("A3_PROJ_CACHE", "")
    segs = {}
    if cache and os.path.exists(cache):
        with open(cache, "rb") as f:
            segs = pickle.load(f)
        if segs.get("key") != repr(s):
            segs = {}
    segs["key"] = repr(s)
    for name, (d, f) in VIEWS.items():
        to_paper = sh.view((0.0, 0.0))
        conv = lambda x, y, f=f, tp=to_paper: tp(*f(x, y))
        if name not in segs:
            print(f"  projecting {name} ...", flush=True)
            segs[name] = (project(crates, d, conv), project(frame, d, conv))
        ox, oy = origins[name]
        for k, color, lw in ((0, CRATE, 0.25), (1, FRAME, 0.3)):
            sh.lines([[(x + ox, y + oy) for x, y in pts] for pts in segs[name][k]], color, lw)
    if cache:
        with open(cache, "wb") as f:
            pickle.dump(segs, f)

    lp, ro = s.lp, RO
    top_f, top_r = s.post_top(0.0) + 3, s.post_top(lp) + 3
    H = s.crate_h
    top = max(s.level_info(lv)["bin_top_max"] for lv in ("top", "bottom"))  # bins stand above the posts

    # ---------------------------------------------------------------- side view (H = X, V = Z)
    P = sh.view(origins["side"])
    sh.dim(P(-ro, top), P(lp + ro, top), 13, text=f"{lp + 2 * ro:.0f}")
    sh.dim(P(0, top), P(lp, top), 7, text=f"{lp:.0f}")
    sh.dim(P(-ro, 0), P(-ro, top_r), -24, vertical=True, text=f"{top_r:.0f}")
    sh.ax.plot([P(-ro, top_r)[0] - 25.5, P(lp + ro, top_r)[0]], [P(0, top_r)[1]] * 2, color=DIM, lw=0.25,
               ls=(0, (4, 2)))
    f0, f1 = s.rt("top", 0), s.rt("top", lp)
    r0, r1 = s.rt("bottom", 0), s.rt("bottom", lp)
    for z, lab in ((f0, f"{f0:.0f}"), (r0, f"{r0:.0f}"),
                   (s.bottom_beam_z, f"{s.bottom_beam_z:.0f}"), (top_f, f"{top_f:.0f}")):
        x, y = P(-ro - 1, z)
        sh.level(x - 1.5, y, lab)
    for z, lab in ((f1, f"{f1:.0f}"), (r1, f"{r1:.0f}"),
                   (s.side_z("top"), f"{s.side_z('top'):.0f} ống bên"),
                   (s.side_z("bottom"), f"{s.side_z('bottom'):.0f} ống bên"),
                   (s.divider_z("top"), f"{s.divider_z('top'):.0f} ống ngăn"),
                   (s.divider_z("bottom"), f"{s.divider_z('bottom'):.0f} ống ngăn")):
        x, y = P(lp + ro + 1, z)
        sh.level(x + 1.5, y, lab, side="right")
    sh.text(*P(lp / 2, 735), f"TẦNG TRÊN: dốc {s.slope_deg:g}°, trôi về TRƯỚC", size=5.5, ha="center")
    sh.text(*P(lp / 2, 330), f"TẦNG DƯỚI: dốc {s.slope_deg:g}°, trôi về SAU", size=5.5, ha="center")
    gr = "#2e7d32"
    for xa, xb, z in ((lp - 150, 150, 705), (150, lp - 150, 300)):
        sh.ax.annotate("", P(xb, z), P(xa, z), arrowprops=dict(arrowstyle="-|>", color=gr, lw=0.8, mutation_scale=7))
    sh.text(*P(-ro, -95), "TRƯỚC (x = 0)", size=5.8, ha="left", weight="bold")
    sh.text(*P(lp + ro, -95), "SAU", size=5.8, ha="right", weight="bold")
    sh.text(*P(lp / 2, top + 200), "HÌNH CHIẾU CẠNH", size=7.5, ha="center", weight="bold")

    # ---------------------------------------------------------------- front view (H = -Y, V = Z)
    F = sh.view(origins["front"])
    g = s.guides_y()
    sh.dim(F(-W - ro, top), F(ro, top), 13, text=f"{W + 2 * ro:.0f}")
    sh.dim(F(-W, top), F(0, top), 7, text=f"{W:.0f}")
    zl = s.beam_z("bottom", 0.0) - 75
    for y0, y1 in zip(g[:-1], g[1:]):
        sh.dim(F(-y1, zl), F(-y0, zl), -3, text=f"{y1 - y0:.0f}", size=5.2)
    gd = s.dividers_y()[0]
    sh.dim(F(-gd, s.rt("top", 0.0)), F(-gd, s.divider_z("top")), 19, vertical=True,
           text=f"{s.divider_h('top', 0.0):.0f}", size=5.0)
    yc = s.lane_centres()[1]
    sh.dim(F(-(g[2] - 14), zl - 65), F(-(g[1] + 14), zl - 65), -3, text=f"{s.pitch - 28:.0f} lòng làn", size=5.2)
    rails = (yc - s.rail_offset, yc + s.rail_offset)
    sh.dim(F(-rails[1], r0 + H + 90), F(-rails[0], r0 + H + 90), -3, text=f"{2 * s.rail_offset:.0f} tâm ray", size=5.2)
    for i, yy in enumerate(s.lane_centres()):
        sh.text(*F(-yy, -80), f"LÀN {i + 1}", size=5.5, ha="center", va="top", weight="bold")
    sh.text(*F(-W / 2, top + 200), "HÌNH CHIẾU ĐỨNG (nhìn từ phía trước)", size=7.5, ha="center", weight="bold")

    # ---------------------------------------------------------------- top view (H = X, V = Y)
    T = sh.view(origins["top"])
    sh.dim(T(lp + ro, -ro), T(lp + ro, W + ro), 6, vertical=True, text=f"{W + 2 * ro:.0f}")
    sh.text(*T(lp / 2, W + 45), "HÌNH CHIẾU BẰNG", size=7.5, ha="center", weight="bold")

    # ---------------------------------------------------------------- notes + title block + tables
    ax = sh.ax
    ax.add_patch(plt.Rectangle((8, 8), 404, 281, fill=False, lw=0.8))
    notes = [
        "QUY TRÌNH (2 tầng ngược chiều, cả 2 tầng chứa thùng đầy):",
        f"- Tầng trên: cấp thùng ở phía SAU (cao {f1:.0f}), thùng trôi về phía TRƯỚC (lấy ở {f0:.0f}).",
        f"- Tầng dưới: cấp thùng ở phía TRƯỚC (cao {r0:.0f}), thùng trôi về phía SAU (lấy ở {r1:.0f}).",
        f"- Mỗi làn 2 thùng A3 {s.crate_obj.L:g} x {s.crate_obj.W:g} x {H:g} (cạnh 370 dọc làn), dưới {s.crate_kg:g} kg/thùng.",
        f"- Đầu ray treo PM-4010BR ở cả 2 đầu: thanh ngang Ø28 nhô {s.e + 14:.0f} mm trên mặt con lăn = chặn (đầu thấp) / vách sau.",
        f"- Ống ngăn giữa 2 làn: AJ-1A trên thanh ngang + ống đứng ngắn + AJ-2A. Ống ngăn nằm ngang, tâm cao hơn mặt con lăn {s.divider_h('top', 0.0):.0f} (đầu thấp) / {s.divider_h('top', lp):.0f} (đầu cao).",
        f"- Mỗi tầng 1 ống dọc bên nối 2 cột (z {s.side_z('bottom'):.0f} / {s.side_z('top'):.0f}): giằng khung + dẫn hướng mép ngoài, cách thùng >= {s.side_clear:g}.",
        f"- 4 cột góc, khung đáy z {s.bottom_beam_z:.0f}. Mỗi góc đáy 2 bộ AJ-1A cùng cao độ trên 2 mặt cột. Lòng làn {s.lane_usable():.0f} dọc con lăn.",
        "- ▽ cao độ mặt con lăn / tâm ống / đỉnh cột, tính từ sàn.",
        "- Xoay ống cho gân ngay mặt lắp khớp rồi mới siết: khớp AJ móc vào gân ống, chỉ lắp được 4 hướng cách nhau 90°.",
        f"! Đo khớp thật trước khi cắt: bảng cắt tính đầu ống cách tâm ống kia {aj.STOP:g}, lồng vào khớp {aj.SOCKET:g}.",
        "! Chưa có số sức kẹp khớp AJ: lắp thử 1 thanh, chất tải gấp đôi, vạch dấu không lệch mới lắp hết.",
    ]
    for i, t in enumerate(notes):
        sh.text(165, 128 - 4.6 * i, t.replace("! ", "- ", 1), size=5.3, weight="bold" if i == 0 else "normal",
                color=WARN if t.startswith("! ") else "black")

    tb = (300, 8)
    ax.add_patch(plt.Rectangle(tb, 112, 40, fill=False, lw=0.6))
    for yy in (12, 24):
        ax.plot([tb[0], tb[0] + 112], [tb[1] + yy, tb[1] + yy], lw=0.3, color="black")
    sh.text(tb[0] + 3, tb[1] + 33, f"GIÁ CON LĂN {s.code}", size=9, weight="bold", va="center")
    sh.text(tb[0] + 3, tb[1] + 18, f"3 làn x 2 tầng, thùng A3, dốc {s.slope_deg:g}°, 4 cột, ống nhôm Ø28 {aj.PIPE}, khớp AJ-1A / AJ-2A", size=5.6,
            va="center")
    sh.text(tb[0] + 3, tb[1] + 6, "Đơn vị: mm    Tỉ lệ 1:10 (A3)    Cao độ tính từ sàn", size=5.8, va="center")

    rows = {}
    for tag, L in b.cut_list:
        key = ("Placon PL-401F" if tag.startswith("Placon") else "Ống nhôm Ø28", L)
        rows[key] = rows.get(key, 0) + 1
    y0 = 282
    sh.text(300, y0, "BẢNG CẮT", size=7, weight="bold")
    for k, ((item, L), n) in enumerate(sorted(rows.items(), key=lambda kv: (kv[0][0], -kv[0][1]))):
        sh.text(300, y0 - 6 - 3.9 * k, item, size=5.3)
        sh.text(324, y0 - 6 - 3.9 * k, f"L = {L:6.1f}  x {n}", size=5.3, family="DejaVu Sans Mono")
    y1 = y0 - 6 - 3.9 * len(rows) - 6
    sh.text(300, y1, "VẬT TƯ", size=7, weight="bold")
    order = list(JOINTS) + ["PM-4010BR", "VMC-LFM-60-12-100S", aj.INSERT, aj.CAP]
    k = 0
    for code in order:
        if code not in b.counts:
            continue
        name = NAMES.get(code, code).split(" (")[0]
        unit = "bộ" if code in JOINTS else "cái"
        sh.text(300, y1 - 6 - 3.9 * k, f"{code:18s} x {b.counts[code]:3d}", size=4.9, family="DejaVu Sans Mono")
        sh.text(342, y1 - 6 - 3.9 * k, f"{unit}  {name}", size=4.9)
        k += 1

    out_dir = os.path.join(REPO_ROOT, "docs", "drawings")
    os.makedirs(out_dir, exist_ok=True)
    pdf = os.path.join(out_dir, f"{s.code}_2D.pdf")
    png = os.path.join(out_dir, f"{s.code}_2D.png")
    sh.fig.savefig(pdf)
    sh.fig.savefig(png, dpi=150)
    print(f"  drawing: {os.path.relpath(pdf, REPO_ROOT)}, {os.path.relpath(png, REPO_ROOT)}", flush=True)


def main():
    if os.environ.get("A3_DRAW_ONLY") == "1":
        s = A3RackSpec()
        b = A3RackBuilder(s)
        draw(s, b, b.build())
        return
    out_dir = os.path.join(REPO_ROOT, "models", "racks")
    img_dir = os.path.join(REPO_ROOT, "docs", "images")
    s, b, comps, bom, failed = build(out_dir, img_dir)
    draw(s, b, comps)
    print(json.dumps({k: bom[k] for k in ("code", "overall_mm", "lanes", "levels")}, ensure_ascii=False, indent=1))
    if failed:
        raise RuntimeError("rack checks failed")


if __name__ in ("__main__", "build_a3_rack") and not getattr(sys, "_a3_rack_done", False):
    sys._a3_rack_done = True
    try:
        main()
    except Exception:
        import traceback

        traceback.print_exc()
        sys.exit(1)
