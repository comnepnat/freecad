"""2D dimensioned drawing (A3, 1:10) of the flow rack: side, front and top views.

Hidden-line projections of the real 3D assembly (TechDraw.projectEx) plus dimensions
taken from the same FlowRackSpec, drawn with matplotlib to PDF + PNG.

Usage:
  freecadcmd scripts/draw_flow_rack.py
"""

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

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import Part
import TechDraw
from FreeCAD import Vector

from lib.flow_rack import FlowRackSpec, RackBuilder

SCALE = 10.0  # 1:10 on A3 (420 x 297 mm)
FRAME = "#111111"
CRATE = "#7a8fb8"
DIM = "#c0392b"

# view direction -> (H, V) on paper from the projectEx output (x, y)
VIEWS = {
    "side": (Vector(0, -1, 0), lambda x, y: (y, -x)),  # H = world X, V = world Z
    "front": (Vector(-1, 0, 0), lambda x, y: (y, -x)),  # H = -world Y, V = world Z
    "top": (Vector(0, 0, 1), lambda x, y: (x, y)),  # H = world X, V = world Y
}


class Sheet:
    def __init__(self):
        self.fig = plt.figure(figsize=(420 / 25.4, 297 / 25.4))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, 420)
        self.ax.set_ylim(0, 297)
        self.ax.set_aspect("equal")
        self.ax.axis("off")

    def view(self, origin):
        ox, oy = origin
        return lambda h, v: (ox + h / SCALE, oy + v / SCALE)

    def lines(self, segs, color, lw):
        for pts in segs:
            self.ax.plot([p[0] for p in pts], [p[1] for p in pts], color=color, lw=lw, solid_capstyle="round")

    def text(self, x, y, s, size=6.5, color="black", **kw):
        self.ax.text(x, y, s, fontsize=size, color=color, **kw)

    def dim(self, p1, p2, off, text=None, vertical=False, size=6.0):
        """Linear dimension between paper points p1, p2; off = offset of the dim line (mm on paper)."""
        (x1, y1), (x2, y2) = p1, p2
        if vertical:
            xd = max(x1, x2) + off if off > 0 else min(x1, x2) + off
            for x, y in ((x1, y1), (x2, y2)):
                self.ax.plot([x, xd + (1.5 if off > 0 else -1.5)], [y, y], color=DIM, lw=0.25)
            self.ax.annotate("", (xd, y1), (xd, y2), arrowprops=dict(arrowstyle="<->", color=DIM, lw=0.4,
                                                                     shrinkA=0, shrinkB=0, mutation_scale=5))
            val = text or f"{abs(y2 - y1) * SCALE:.0f}"
            self.ax.text(xd - 0.8, (y1 + y2) / 2, val, fontsize=size, color=DIM, rotation=90,
                         ha="right", va="center")
        else:
            yd = max(y1, y2) + off if off > 0 else min(y1, y2) + off
            for x, y in ((x1, y1), (x2, y2)):
                self.ax.plot([x, x], [y, yd + (1.5 if off > 0 else -1.5)], color=DIM, lw=0.25)
            self.ax.annotate("", (x1, yd), (x2, yd), arrowprops=dict(arrowstyle="<->", color=DIM, lw=0.4,
                                                                     shrinkA=0, shrinkB=0, mutation_scale=5))
            val = text or f"{abs(x2 - x1) * SCALE:.0f}"
            self.ax.text((x1 + x2) / 2, yd + 0.6, val, fontsize=size, color=DIM, ha="center", va="bottom")

    def level(self, x, y, label, side="left", size=5.8):
        """Height mark: small triangle + value."""
        self.ax.plot([x - 1.2, x + 1.2, x, x - 1.2], [y + 1.6, y + 1.6, y, y + 1.6], color=DIM, lw=0.35)
        ha = "right" if side == "left" else "left"
        dx = -1.6 if side == "left" else 1.6
        self.text(x + dx, y + 0.4, label, size=size, color=DIM, ha=ha, va="bottom")


def project(shapes, direction, to_hv):
    comp = Part.makeCompound(shapes)
    res = TechDraw.projectEx(comp, direction)
    segs = []
    for k in (0, 1, 3):  # visible: sharp, smooth, outline
        for e in res[k].Edges:
            pts = e.discretize(Deflection=0.3) if e.Length > 0.5 else [e.Vertexes[0].Point, e.Vertexes[-1].Point]
            segs.append([to_hv(p.x, p.y) for p in pts])
    return segs


def main():
    s = FlowRackSpec()
    b = RackBuilder(s)
    comps = b.build()
    frame = [c["shape"] for c in comps if c["group"] in ("pipe", "joint", "mount", "track", "foot", "cap")]
    crates = [c["shape"] for c in comps if c["group"] == "crate"]
    sh = Sheet()
    origins = {"side": (48.0, 150.0), "front": (345.0, 150.0), "top": (48.0, 80.0)}
    for name, (d, f) in VIEWS.items():
        to_paper = sh.view(origins[name])
        conv = lambda x, y, f=f, tp=to_paper: tp(*f(x, y))
        print(f"  projecting {name} ...", flush=True)
        sh.lines(project(crates, d, conv), CRATE, 0.25)
        sh.lines(project(frame, d, conv), FRAME, 0.3)

    # ------------------------------------------------------------------ side view dims
    P = sh.view(origins["side"])
    lp, ro = s.lp, 16.5
    xs = s.xs
    top = s.post_top + 2.0
    rt_f0, rt_op = s.rt("feed", 0), s.rt("feed", lp)
    rt_r0, rt_r1 = s.rt("return", 0), s.rt("return", lp)
    stop_f, stop_r = s.stop_z("feed"), s.stop_z("return")
    gz_f, gz_r = s.guide_plan("feed")[0][0], s.guide_plan("return")[0][0]
    sh.dim(P(-ro, top), P(lp + ro, top), 14, text=f"{lp + 2 * ro:.0f}")
    for x0, x1 in zip(xs[:-1], xs[1:]):
        sh.dim(P(x0, top), P(x1, top), 7, text=f"{x1 - x0:.1f}".rstrip("0").rstrip("."))
    sh.dim(P(-ro, 0), P(-ro, top), -31, vertical=True, text=f"{top:.0f}")
    # heights at the front (left)
    for z, lab in ((rt_f0, f"{rt_f0:.0f} mặt con lăn"), (stop_f, f"{stop_f:.0f} chặn"),
                   (gz_f, f"{gz_f:.0f} khớp dẫn hướng"),
                   (rt_r0, f"{rt_r0:.0f} mặt con lăn"), (gz_r, f"{gz_r:.0f} khớp dẫn hướng"),
                   (s.bottom_beam_z, f"{s.bottom_beam_z:.0f} giằng")):
        x, y = P(-ro - 1, z)
        sh.level(x - 1.5, y, lab)
    # heights at the rear (right)
    for z, lab in ((rt_op, f"{rt_op:.0f} mặt con lăn OP"), (s.op_stop_z, f"{s.op_stop_z:.0f} chặn"),
                   (rt_r1, f"{rt_r1:.0f} mặt con lăn"), (stop_r, f"{stop_r:.0f} chặn")):
        x, y = P(lp + ro + 1, z)
        sh.level(x + 1.5, y, lab, side="right")
    # crate tops
    H = s.crate_obj.H
    x, y = P(lp - 330, rt_op + H - 40)
    sh.text(x, y, f"miệng thùng {rt_op + H:.0f}", size=5.5, color=CRATE, ha="center")
    x, y = P(330, rt_f0 + H - 30)
    sh.text(x, y, f"miệng thùng ~{rt_f0 + H:.0f}", size=5.5, color=CRATE, ha="center")
    # OP flat / slope lengths along the top level
    tracks = {t: L for t, L in b.cut_list if t.startswith("Placon")}
    ycap = P(0, rt_r0 + 175)[1]
    t_slope = tracks[[t for t in tracks if "dốc" in t][0]]
    t_op = tracks[[t for t in tracks if "OP" in t][0]]
    t_ret = tracks[[t for t in tracks if "hồi" in t][0]]
    sh.text(*P(s.x_op / 2, 612), f"TẦNG TIẾN: đoạn dốc {s.slope_deg:g}° (ray {t_slope:.0f})", size=6, ha="center")
    sh.text(*P((s.x_op + lp) / 2, 612), f"VỊ TRÍ OP: phẳng (ray {t_op:.0f})", size=6, ha="center")
    sh.text(*P(lp / 2 - 250, 478), f"TẦNG HỒI: dốc {s.slope_deg:g}° (ray {t_ret:.0f})", size=6, ha="center")
    sh.text(*P(-ro, -60), "← VỊ TRÍ BƠM DẦU (trước)", size=6.5, ha="left", weight="bold")
    sh.text(*P(lp + ro, -60), "OP (sau) →", size=6.5, ha="right", weight="bold")
    sh.text(*P(lp / 2, top + 200), "HÌNH CHIẾU CẠNH", size=8, ha="center", weight="bold")
    # flow arrows: top level towards the oil pump (front), return level towards the OP (rear)
    for xa, xb, z in ((lp - 150, 150, 590), (150, lp - 700, 456)):
        sh.ax.annotate("", P(xb, z), P(xa, z), arrowprops=dict(arrowstyle="-|>", color="#2e7d32", lw=0.8,
                                                               mutation_scale=8))
    # ------------------------------------------------------------------ front view dims (H = -Y)
    F = sh.view(origins["front"])
    ys = s.ys
    sh.dim(F(-ys[-1] - ro, top), F(-ys[0] + ro, top), 14, text=f"{ys[-1] - ys[0] + 2 * ro:.0f}")
    sh.dim(F(-ys[-1], top), F(-ys[0], top), 7, text=f"{ys[-1] - ys[0]:.0f}")
    rails = sorted(s.rails_y())
    sh.dim(F(-rails[-1], rt_f0), F(-rails[0], rt_f0), -22, text=f"{rails[-1] - rails[0]:.0f} ray dốc")
    opr = sorted(s.op_rails_y())
    sh.dim(F(-opr[-1], rt_op), F(-opr[0], rt_op), -14 - (rt_op - rt_f0) / SCALE, text=f"{opr[-1] - opr[0]:.0f} ray OP")
    clear = ys[1] - ys[0] - 2 * 14.0
    sh.dim(F(-(ys[1] - 14), 0), F(-(ys[0] + 14), 0), -8, text=f"{clear:.0f} lòng làn")
    sh.text(*F(0, top + 200), "HÌNH CHIẾU ĐỨNG (nhìn từ vị trí bơm dầu)", size=8, ha="center", weight="bold")
    # ------------------------------------------------------------------ top view dims
    T = sh.view(origins["top"])
    sh.dim(T(-ro, ys[0] - ro), T(lp + ro, ys[0] - ro), -9, text=f"{lp + 2 * ro:.0f}")
    sh.dim(T(lp + ro, ys[0]), T(lp + ro, ys[-1]), 6, vertical=True, text=f"{ys[-1] - ys[0]:.0f}")
    sh.dim(T(xs[2], ys[0] - ro), T(xs[3], ys[0] - ro), -4, text=f"{xs[3] - xs[2]:.0f}")
    sh.text(*T(lp / 2, ys[-1] + 90), "HÌNH CHIẾU BẰNG", size=8, ha="center", weight="bold")

    # ------------------------------------------------------------------ frame + title block
    ax = sh.ax
    ax.add_patch(plt.Rectangle((8, 8), 404, 281, fill=False, lw=0.8))
    tb = (300, 8)
    ax.add_patch(plt.Rectangle(tb, 112, 52, fill=False, lw=0.6))
    for yy in (20, 32, 44):
        ax.plot([tb[0], tb[0] + 112], [tb[1] + yy, tb[1] + yy], lw=0.3, color="black")
    sh.text(tb[0] + 3, tb[1] + 47, f"GIÁ CON LĂN {s.code}", size=9, weight="bold", va="center")
    sh.text(tb[0] + 3, tb[1] + 38, "Tầng trên: OP (sau, phẳng) → dốc → vị trí bơm dầu (trước)", size=5.8, va="center")
    sh.text(tb[0] + 3, tb[1] + 26, f"Tầng dưới: hồi thùng rỗng về OP, dốc {s.slope_deg:g}°.  Thùng {s.crate} 610×420×150, {s.crate_kg:g} kg",
            size=5.8, va="center")
    sh.text(tb[0] + 3, tb[1] + 14, "Ống Ø28 LP-1100, khớp HJ-1/2/3/7/12 (+ bulông M4 xuyên), Placon PL-401F, PM-4010A/E",
            size=5.4, va="center")
    sh.text(tb[0] + 3, tb[1] + 5, "Đơn vị: mm    Tỉ lệ 1:10 (A3)    Cao độ tính từ sàn", size=5.8, va="center")
    # cut list
    rows = {}
    for tag, L in b.cut_list:
        key = ("Placon PL-401F" if tag.startswith("Placon") else "Ống Ø28", L)
        rows[key] = rows.get(key, 0) + 1
    y0 = 140
    sh.text(300, y0 + 4, "BẢNG CẮT", size=7, weight="bold")
    for k, ((item, L), n) in enumerate(sorted(rows.items(), key=lambda kv: (kv[0][0], -kv[0][1]))):
        sh.text(300, y0 - 4 - 4.2 * k, f"{item:16s} L = {L:7.1f}   × {n}", size=5.8, family="DejaVu Sans Mono")
    parts = b.counts
    codes = [c for c in ("HJ-1", "HJ-2", "HJ-3", "HJ-4", "HJ-7", "HJ-12", "PM-4010A", "PM-4010B", "PM-4010E",
                         "TS-0440", "AD-3012SS", "PJ-110C") if c in parts]
    sh.text(362, y0 + 4, "PHỤ KIỆN", size=7, weight="bold")
    for k, code in enumerate(codes):
        sh.text(362, y0 - 4 - 4.2 * k, f"{code:10s} × {parts[code]}", size=5.8, family="DejaVu Sans Mono")

    out_dir = os.path.join(REPO_ROOT, "docs", "drawings")
    os.makedirs(out_dir, exist_ok=True)
    pdf = os.path.join(out_dir, f"{s.code}_2D.pdf")
    png = os.path.join(out_dir, f"{s.code}_2D.png")
    sh.fig.savefig(pdf)
    sh.fig.savefig(png, dpi=150)
    print(f"  drawing: {os.path.relpath(pdf, REPO_ROOT)}, {os.path.relpath(png, REPO_ROOT)}", flush=True)


if __name__ in ("__main__", "draw_flow_rack") and not getattr(sys, "_rack_draw_done", False):
    sys._rack_draw_done = True
    sys._rack_build_done = True
    try:
        main()
    except Exception:
        import traceback

        traceback.print_exc()
        sys.exit(1)
