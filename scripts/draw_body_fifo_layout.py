"""Layout of the FIFO roller rack for H150 body crates: 2 lanes side by side,
2 levels, 8 crates per lane and level, all in the same direction.

Crate 610 x 420 x 150 (25 kg) turned across the lane: 420 along the travel, 610 across.
Boltless slotted posts + beams, roller track with its own beam hooks. Writes an A3 sheet 1:20
as SVG; scripts/render_svg.js turns it into PDF + PNG.

  python3 scripts/draw_body_fifo_layout.py out.svg
"""
import math
import sys

# ---- crate / lanes
CL, CW, CH, KG = 420, 610, 150, 25  # along the lane, across, height, mass
N, LANES = 8, 2
SIDE = 15        # crate rim <-> guide pipe
GUIDE = 25       # guide pipe diameter
PITCH = 740      # lane pitch (130 mm between crates: room for a hand on the handles)
OUTER = 75       # crate <-> post
SLOPE = 0.03
SLOPE_END = 0.02  # flatter last section, from the second post line to the exit
LEVELS = (500, 900)  # roller top at the exit, lower / upper level
Z_OUT = LEVELS[-1]
# ---- frame: VietPos Rack medium-duty sizes, 500 kg/level type (post 50 x 60, beam 35 x 75, bracing 20 x 40)
PW, PD, PH = 50, 60, 1250   # post: across, along, height
BH, BD = 75, 35             # beam
LINES = [30, 1190, 2350, 3510]
DEPTH = 3540
RAIL0, RAIL1 = 50, 3490     # roller track between the end beams
X0 = 60                     # stop face
TRACK_H = 40
SLOT = 50  # slot pitch of the posts
RAIL_Y = (-220, 0, 220)
GUIDE_Z = 40                # guide axis above the rollers
STOP_H = 25
AISLE = 1000
CLEAR = 2 * OUTER + CW + PITCH         # between the posts
WIDTH = CLEAR + 2 * PW
LANE_Y = [PW + OUTER + CW / 2 + i * PITCH for i in range(LANES)]
FREE = RAIL1 - X0 - N * CL
GAP = LEVELS[1] - 12 - BH - (LEVELS[0] + CH)  # lower crate rim <-> upper beam at the exit


def zr(x, z_out=Z_OUT):
    k = LINES[1]
    return z_out + SLOPE_END * (min(x, k) - X0) + SLOPE * max(x - k, 0)


def beam_top(i, z_out):
    """Top of the beam on post line i: on the 50 mm slot grid through the exit beam, at or below
    what the track needs; the adjustable track bracket takes up the rest."""
    need = zr(LINES[i], z_out) - (12 if i in (0, len(LINES) - 1) else TRACK_H)
    z0 = z_out - 12
    return z0 + SLOT * math.floor((need - z0) / SLOT + 1e-6) if i else z0


GAP_MIN = min(beam_top(i, LEVELS[1]) - BH - zr(x, LEVELS[0]) - CH for i, x in enumerate(LINES))


# ---- load numbers (Placon PL-401F section as reference: I 19858 mm4, c 21.34 mm, fy 205)
def loads():
    span = LINES[1] - LINES[0]
    w = KG * 9.81 / 2 / CL  # one rail takes up to half a crate
    sig = 1.5 * w * span ** 2 / 8 / (19858 / 21.34)
    sag = 5 * w * span ** 4 / (384 * 200e3 * 19858)
    # one crate from the entry down an empty lane, rolling resistance 1.5 % assumed
    cg0, cg1, kink = X0 + CL / 2, X0 + (N - 0.5) * CL, LINES[1]
    v = math.sqrt(2 * 9.81 * ((SLOPE - 0.015) * (cg1 - kink) + (SLOPE_END - 0.015) * (kink - cg0)) / 1000)
    beam = LANES * KG * span / CL
    return dict(span=span, sig=sig, sag=sag, v=v, beam=beam, level=LANES * N * KG, total=len(LEVELS) * LANES * N * KG)


BLUE, ORANGE, GREY, CRATE, RED, INK = "#1f3f9a", "#e2571e", "#8a9099", "#5b8fd6", "#c0392b", "#1b1f24"


class Sheet:
    def __init__(self):
        self.o = []

    def add(self, s):
        self.o.append(s)

    def rect(self, x, y, w, h, fill="none", stroke=INK, sw=0.18, extra=""):
        self.add(f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')

    def poly(self, pts, fill="none", stroke=INK, sw=0.18, extra=""):
        p = " ".join(f"{x:.3f},{y:.3f}" for x, y in pts)
        self.add(f'<polygon points="{p}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')

    def line(self, x0, y0, x1, y1, stroke=INK, sw=0.18, extra=""):
        self.add(f'<line x1="{x0:.3f}" y1="{y0:.3f}" x2="{x1:.3f}" y2="{y1:.3f}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')

    def circ(self, x, y, r, fill="none", stroke=INK, sw=0.18):
        self.add(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{r:.3f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def text(self, x, y, s, size=2.8, anchor="start", fill=INK, bold=False, rot=0):
        t = f' transform="rotate({rot} {x:.3f} {y:.3f})"' if rot else ""
        b = ' font-weight="700"' if bold else ""
        self.add(f'<text x="{x:.3f}" y="{y:.3f}" font-size="{size}" text-anchor="{anchor}" fill="{fill}"{b}{t}>{s}</text>')

    def arrow(self, x0, y0, x1, y1, stroke, sw, h=1.4):
        self.line(x0, y0, x1, y1, stroke, sw)
        a = math.atan2(y1 - y0, x1 - x0)
        self.poly([(x1, y1)] + [(x1 - h * math.cos(a + d), y1 - h * math.sin(a + d)) for d in (0.3, -0.3)], stroke, stroke, 0.05)

    def dim_h(self, x0, x1, y, label, y0=None, below=False):
        """Horizontal dimension; y0: where the extension lines start."""
        if y0 is not None:
            for x in (x0, x1):
                self.line(x, y0, x, y + (0.8 if y > y0 else -0.8), RED, 0.1)
        m = (x0 + x1) / 2
        if x1 - x0 > 5:
            self.arrow(m, y, x0, y, RED, 0.13), self.arrow(m, y, x1, y, RED, 0.13)
            self.text(m, y - 0.8, label, 2.6, "middle", RED)
        else:
            self.arrow(x0 - 3, y, x0, y, RED, 0.13, 1.0), self.arrow(x1 + 3, y, x1, y, RED, 0.13, 1.0)
            self.text(m, y - 1.6, label, 2.6, "middle", RED)

    def dim_v(self, y0, y1, x, label, x0=None):
        if x0 is not None:
            for y in (y0, y1):
                self.line(x0, y, x + (0.8 if x > x0 else -0.8), y, RED, 0.1)
        m = (y0 + y1) / 2
        self.arrow(x, m, x, y0, RED, 0.13), self.arrow(x, m, x, y1, RED, 0.13)
        self.text(x - 0.8, m, label, 2.6, "middle", RED, rot=-90)


def crate_end(s, cx, zb, k, X, Z):
    """Crate seen along the lane: 610 wide, bottom at zb, rim on top (k: mm on paper per mm)."""
    b, t = CW / 2 - 11, CW / 2 - 6
    s.poly([(X(cx - b), Z(zb)), (X(cx + b), Z(zb)), (X(cx + t), Z(zb + CH - 10)), (X(cx - t), Z(zb + CH - 10))],
           CRATE, "#27548f", 0.2, 'fill-opacity="0.35"')
    s.rect(X(cx - CW / 2), Z(zb + CH), CW * k, 10 * k, CRATE, "#27548f", 0.2, 'fill-opacity="0.6"')


def plan(s, ox, oy, k):
    X, Y = (lambda x: ox + x * k), (lambda y: oy + y * k)
    for x, t1, t2 in ((-AISLE, "LẤY THÙNG", "đầu thấp"), (DEPTH, "CẤP THÙNG", "đầu cao")):
        s.rect(X(x), Y(0), AISLE * k, WIDTH * k, "#f3f4f6", "#9aa1aa", 0.15, 'stroke-dasharray="1.5 1"')
        s.text(X(x + AISLE / 2), Y(WIDTH / 2) - 1, t1, 3, "middle", INK, True)
        s.text(X(x + AISLE / 2), Y(WIDTH / 2) + 3, t2, 2.6, "middle", "#555")
    for i, x in enumerate(LINES):  # beams
        s.rect(X(x - BD / 2), Y(PW), BD * k, CLEAR * k, ORANGE, "#8c3410", 0.12)
    for yc in LANE_Y:
        for d in RAIL_Y:
            s.rect(X(RAIL0), Y(yc + d - 20), (RAIL1 - RAIL0) * k, 40 * k, "#d8dce1", GREY, 0.1)
            for j in range(int((RAIL1 - RAIL0) / 60)):
                x = X(RAIL0 + 30 + j * 60)
                s.line(x, Y(yc + d - 14), x, Y(yc + d + 14), "#6b727b", 0.25)
        for e in (-1, 1):
            y = yc + e * (CW / 2 + SIDE + GUIDE / 2)
            s.rect(X(RAIL0), Y(y - GUIDE / 2), (RAIL1 - RAIL0) * k, GUIDE * k, ORANGE, "#8c3410", 0.1)
        s.rect(X(X0 - 8), Y(yc - 250), 8 * k, 500 * k, INK, INK, 0.1)
        for n in range(N):
            x = X0 + n * CL
            s.rect(X(x), Y(yc - CW / 2), CL * k, CW * k, CRATE, "#27548f", 0.2, 'fill-opacity="0.35" rx="1"')
            s.rect(X(x + 14), Y(yc - CW / 2 + 14), (CL - 28) * k, (CW - 28) * k, "none", "#27548f", 0.1, 'rx="0.8"')
            for e in (-1, 1):  # hand holes on the 420 sides
                s.rect(X(x + CL / 2 - 55), Y(yc + e * (CW / 2 - 7) - 5), 110 * k, 10 * k, "#fff", "#27548f", 0.12)
            s.text(X(x + CL / 2), Y(yc) - 5.5, str(n + 1), 3, "middle", "#17365f", True)
    for x in LINES:
        for y in (0, WIDTH - PW):
            s.rect(X(x - PD / 2), Y(y), PD * k, PW * k, BLUE, "#0f2358", 0.12)
    for i, yc in enumerate(LANE_Y):
        s.arrow(X(DEPTH + 160), Y(yc), X(DEPTH + 20), Y(yc), "#1f7a3a", 0.6, 2.4)
        s.arrow(X(-20), Y(yc), X(-160), Y(yc), "#1f7a3a", 0.6, 2.4)
        s.text(X(DEPTH + 190), Y(yc) + 1, f"LÀN {i + 1}", 2.8, "start", "#1f7a3a", True)
    y = Y(0)
    s.dim_h(X(-AISLE), X(0), y - 5, f"{AISLE}", y)
    s.dim_h(X(0), X(DEPTH), y - 5, f"{DEPTH}", y)
    s.dim_h(X(DEPTH), X(DEPTH + AISLE), y - 5, f"{AISLE}", y)
    s.dim_h(X(-AISLE), X(DEPTH + AISLE), y - 11, f"{DEPTH + 2 * AISLE} (cả lối thao tác)", y)
    y = Y(WIDTH)
    s.dim_h(X(X0), X(X0 + N * CL), y + 6, f"{N} thùng × {CL} = {N * CL}", y)
    s.dim_h(X(X0 + N * CL), X(RAIL1), y + 6, "", y)
    s.text(X(RAIL1) + 4, y + 7, f"dư {FREE:.0f}", 2.6, "start", RED)
    x = X(-AISLE)
    s.dim_v(Y(0), Y(WIDTH), x - 5, f"{WIDTH}", x)


def side(s, ox, oz, k):
    X, Z = (lambda x: ox + x * k), (lambda z: oz - z * k)
    s.line(X(-AISLE), Z(0), X(DEPTH + AISLE), Z(0), INK, 0.35)
    for a, b in zip(LINES[:-1], LINES[1:]):  # side bracing under the lanes
        for z in (120, PH - 50):
            s.rect(X(a), Z(z + 20), (b - a) * k, 40 * k, "#7f93cc", BLUE, 0.1)
    for i, (a, b) in enumerate(zip(LINES[:-1], LINES[1:])):
        z0, z1 = (135, PH - 65) if i % 2 == 0 else (PH - 65, 135)
        s.line(X(a), Z(z0), X(b), Z(z1), BLUE, 0.9)
    for zo in LEVELS:
        for i, x in enumerate(LINES):
            top = beam_top(i, zo)
            hang = zr(x, zo) - TRACK_H  # track underside
            if hang > top:
                s.rect(X(x - 12), Z(hang), 24 * k, (hang - top) * k, "#b9bfc7", "#5b626b", 0.12)
            s.rect(X(x - BD / 2), Z(top), BD * k, BH * k, ORANGE, "#8c3410", 0.12)
        xk = (RAIL0, LINES[1], RAIL1)

        def band(top, bot):
            return [(X(x), Z(zr(x, zo) + top)) for x in xk] + [(X(x), Z(zr(x, zo) + bot)) for x in xk[::-1]]
        s.poly(band(-6, -TRACK_H), "#d8dce1", GREY, 0.12)
        for j in range(int((RAIL1 - RAIL0) / 60)):
            x = RAIL0 + 30 + j * 60
            s.circ(X(x), Z(zr(x, zo) - 14), 14 * k, "#fff", "#6b727b", 0.12)
        for n in range(N):
            x0 = X0 + 4 + n * CL
            a = math.atan((zr(x0 + CL, zo) - zr(x0, zo)) / CL)

            def P(u, v, x0=x0, a=a):
                return X(x0 + u * math.cos(a) - v * math.sin(a)), Z(zr(x0, zo) + u * math.sin(a) + v * math.cos(a))
            s.poly([P(11, 0), P(CL - 11, 0), P(CL - 6, CH - 10), P(6, CH - 10)], CRATE, "#27548f", 0.2, 'fill-opacity="0.35"')
            s.poly([P(0, CH - 10), P(CL, CH - 10), P(CL, CH), P(0, CH)], CRATE, "#27548f", 0.2, 'fill-opacity="0.6"')
            s.poly([P(155, 88), P(265, 88), P(265, 118), P(155, 118)], "#fff", "#27548f", 0.12)
        s.poly(band(GUIDE_Z + 12, GUIDE_Z - 13), ORANGE, "#8c3410", 0.12)
        s.rect(X(X0 - 8), Z(zr(X0, zo) + STOP_H), 8 * k, (STOP_H + 40) * k, INK, INK, 0.1)
    for x in LINES:
        s.rect(X(x - PD / 2), Z(PH), PD * k, PH * k, BLUE, "#0f2358", 0.12, 'fill-opacity="0.85"')
        s.rect(X(x - 60), Z(6), 120 * k, 6 * k, BLUE, "#0f2358", 0.12)
    for x, sl, lab in ((X0 + 565, SLOPE_END, "đoạn cuối dốc"), (2350, SLOPE, "dốc")):
        s.arrow(X(x + 340), Z(PH + 90), X(x - 340), Z(PH + 90), "#1f7a3a", 0.6, 2.4)
        s.text(X(x), Z(PH + 130), f"{lab} {sl * 100:g}%", 2.8, "middle", "#1f7a3a", True)
    lo, hi = LEVELS
    zi = [zr(X0 + N * CL, z) for z in LEVELS]
    s.dim_v(Z(0), Z(lo), X(-120), f"{lo}", X(30))
    s.dim_v(Z(lo), Z(hi), X(-120), f"{hi - lo}", X(30))
    s.dim_v(Z(0), Z(hi + CH), X(-330), f"{hi + CH} miệng thùng tầng trên", X(0))
    s.dim_v(Z(0), Z(zi[0]), X(DEPTH + 180), f"{zi[0]:.0f}", X(DEPTH - 30))
    s.dim_v(Z(zi[0]), Z(zi[1]), X(DEPTH + 180), f"{zi[1] - zi[0]:.0f}", X(DEPTH - 30))
    s.dim_v(Z(0), Z(PH), X(DEPTH + 390), f"{PH} cột", X(DEPTH))
    y = Z(0)
    for a_, b_ in zip(LINES[:-1], LINES[1:]):
        s.dim_h(X(a_), X(b_), y + 6, f"{b_ - a_}", y)


def front(s, ox, oz, k, z_min=0, dims=True, detail=False):
    """Exit end view. detail: only the part above z_min, with the lane dimensions."""
    X, Z = (lambda y: ox + y * k), (lambda z: oz - (z - z_min) * k)
    if not detail:
        s.line(X(-150), Z(0), X(WIDTH + 150), Z(0), INK, 0.35)
    top_z = Z_OUT + 300 if detail else PH
    for zo in ((Z_OUT,) if detail else LEVELS):
        for yc in LANE_Y:
            crate_end(s, yc, zo, k, X, Z)
            for e in (-1, 1):
                y = yc + e * (CW / 2 + SIDE + GUIDE / 2)
                s.line(X(y), Z(zo + GUIDE_Z), X(y), Z(zo - 12), "#8c3410", 0.5)
                s.circ(X(y), Z(zo + GUIDE_Z), GUIDE / 2 * k, ORANGE, "#8c3410", 0.15)
            for d in RAIL_Y:
                s.rect(X(yc + d - 20), Z(zo - 6), 40 * k, (TRACK_H - 6) * k, "#d8dce1", GREY, 0.12)
                s.rect(X(yc + d - 14), Z(zo), 28 * k, 20 * k, "#fff", "#6b727b", 0.12)
        s.rect(X(PW), Z(zo - 12), CLEAR * k, BH * k, ORANGE, "#8c3410", 0.12, 'fill-opacity="0.75"')
        for yc in LANE_Y:
            s.rect(X(yc - 250), Z(zo + STOP_H), 500 * k, (STOP_H + 12) * k, INK, INK, 0.12, 'fill-opacity="0.55"')
            if detail:
                s.text(X(yc), Z(zo + STOP_H) - 1.6, f"gờ chặn cao {STOP_H}", 2.6, "middle", "#17365f", True)
    for y in (0, WIDTH - PW):
        s.rect(X(y), Z(top_z), PW * k, (top_z - max(z_min, 0)) * k, BLUE, "#0f2358", 0.12)
        if not detail:
            s.rect(X(y - 20), Z(6), (PW + 40) * k, 6 * k, BLUE, "#0f2358", 0.12)
    if not detail:
        s.dim_h(X(0), X(WIDTH), Z(PH) - 5, f"{WIDTH}", Z(PH))
        s.dim_h(X(PW), X(WIDTH - PW), Z(0) + 6, f"{CLEAR:.0f} lọt lòng (beam)", Z(0))
        lo, hi = LEVELS
        m = (LANE_Y[0] + LANE_Y[1]) / 2
        s.dim_v(Z(lo + CH), Z(hi - 12 - BH), X(m + 20), f"{GAP}", X(LANE_Y[0] + CW / 2))
        s.dim_v(Z(0), Z(lo), X(-110), f"{lo}", X(PW))
        s.dim_v(Z(lo), Z(hi), X(-110), f"{hi - lo}", X(PW))
        return
    a, b = LANE_Y
    top, bot = Z(Z_OUT + CH), Z(z_min)
    s.dim_h(X(a - CW / 2), X(a + CW / 2), top - 5, f"{CW}", top)
    s.dim_h(X(a + CW / 2), X(b - CW / 2), top - 5, f"{PITCH - CW}", top)
    s.dim_h(X(b - CW / 2), X(b + CW / 2), top - 5, f"{CW}", top)
    s.dim_h(X(b + CW / 2), X(WIDTH - PW), top - 5, f"{OUTER}", top)
    s.dim_h(X(a), X(b), bot + 10.5, f"bước làn {PITCH}", bot - 2)
    s.dim_h(X(b + RAIL_Y[0]), X(b + RAIL_Y[1]), bot + 5, "220", bot - 2)
    s.dim_h(X(b + RAIL_Y[1]), X(b + RAIL_Y[2]), bot + 5, "220", bot - 2)


def main(out):
    s, L = Sheet(), loads()
    s.rect(7, 7, 406, 283, "none", INK, 0.5)
    k = 1 / 20
    ox = 72
    s.text(16, 17, "MẶT BẰNG  (2 tầng trùng nhau)", 3.6, bold=True)
    plan(s, ox, 36, k)
    s.text(16, 140, "HÌNH CHIẾU CẠNH", 3.6, bold=True)
    side(s, ox, 200, k)
    s.text(16, 217, "CHI TIẾT ĐẦU LẤY THÙNG  (1:10, 2 tầng giống nhau)", 3.6, bold=True)
    front(s, 22, 272, 1 / 10, Z_OUT - 110, detail=True)
    y = 234
    for grp in ((f"Gờ chặn chỉ {STOP_H} mm, mép bo tròn: nâng nhẹ", "mép trước thùng rồi kéo ra, không phải nhấc bổng."),
                ("Tay nắm ở 2 cạnh 420, quay ngang", "thì nằm 2 bên trái/phải người lấy."),
                (f"Dẫn hướng thấp (đỉnh ~{GUIDE_Z + 12} mm trên con lăn),", f"khe {PITCH - CW} giữa 2 làn và {OUTER} sát cột", "để luồn tay vào tay nắm."),
                (f"Hở rìa thùng ↔ dẫn hướng {SIDE} mm mỗi bên,", "chỉnh lại sau khi chạy thử.")):
        for ln in grp:
            s.text(196, y, ln, 2.7)
            y += 4.2
        y += 1.8
    # right column
    rx = 308
    s.text(rx, 17, "NHÌN TỪ ĐẦU LẤY THÙNG", 3.6, bold=True)
    front(s, rx + 12, 90, k)
    y = 107

    def table(title, rows, y):
        s.text(rx, y, title, 3.4, bold=True)
        y += 2
        for a, b in rows:
            y += 4.9
            s.text(rx, y, a, 2.7)
            s.text(410, y, b, 2.7, "end", bold=True)
            s.line(rx, y + 1.5, 410, y + 1.5, "#d0d4d9", 0.12)
        return y + 9

    y = table("THÔNG SỐ", [
        ("Thùng (dọc làn × ngang × cao)", f"{CL} × {CW} × {CH}"),
        ("Sức chứa", f"{LANES} làn × {len(LEVELS)} tầng × {N} = {LANES * len(LEVELS) * N} thùng"),
        ("Tải thùng (25 kg/thùng)", f"{L['level']} kg/tầng, {L['total']} kg/giá"),
        ("Mặt con lăn đầu lấy", f"{LEVELS[0]} / {LEVELS[1]}"),
        ("Mặt con lăn đầu cấp", " / ".join(f"{zr(X0 + N * CL, z):.0f}" for z in LEVELS)),
        ("Khe miệng thùng tầng dưới ↔ beam trên", f"{GAP} đầu lấy, nhỏ nhất {GAP_MIN:.0f}"),
        ("Tải lớn nhất trên 1 beam", f"~{L['beam']:.0f} kg"),
        ("Tải đặt hàng đề nghị", "≥ 300 kg/beam"),
        ("Chênh cao 2 đầu làn", f"{zr(X0 + N * CL) - Z_OUT:.0f} mm"),
        ("Tốc độ thùng cuối làn trống (ước tính)", f"~{L['v']:.1f} m/s"),
    ], y)
    y = table("VẬT TƯ CHÍNH", [
        (f"Cột omega {PW}×{PD} H{PH}, chân đế", f"{2 * len(LINES)}"),
        (f"Beam {BD}×{BH}, lọt lòng {CLEAR:.0f}", f"{len(LINES) * len(LEVELS)}"),
        (f"Ray con lăn {LINES[1] - RAIL0} + {RAIL1 - LINES[1]}, móc cài beam", f"{LANES * len(RAIL_Y) * len(LEVELS)} bộ"),
        (f"Ống dẫn hướng Ø{GUIDE} L ≈ {RAIL1 - RAIL0}", f"{LANES * 2 * len(LEVELS)}"),
        (f"Gờ chặn đầu ra, cao {STOP_H} trên con lăn", f"{LANES * len(LEVELS)}"),
        ("Bộ giằng hông 20×40 (ngang + chéo)", "2 bên"),
        ("Bulông nở bắt sàn", "theo chân đế NCC"),
    ], y)
    s.text(rx, y, "GHI CHÚ", 3.4, bold=True)
    for t in ("Cột 50×60, beam 35×75, giằng 20×40 theo cỡ",
              "VietPos loại 500 kg/tầng. Ray vẽ giả định.",
              f"Beam đặt theo nấc lỗ {SLOT} mm; móc ray bù 0–{SLOT} mm.",
              "Chưa có số chịu tải của ray NCC: yêu cầu họ ghi",
              f"tải cho nhịp {L['span']} mm.",
              "Móc ray chỉnh cao thấp được 10–15 mm/nấc.",
              "Chạy thử thùng thật 25 kg trước khi chốt dốc."):
        y += 4.4
        s.text(rx, y, t, 2.7)
    s.line(rx - 4, 262, 413, 262, INK, 0.3)
    s.line(rx - 4, 7, rx - 4, 290, INK, 0.3)
    s.text(rx, 270, "GIÁ FIFO THÙNG BODY H150", 4.6, bold=True)
    s.text(rx, 276.5, f"{LANES} làn cạnh nhau × {len(LEVELS)} tầng × {N} thùng, cùng chiều", 3)
    s.text(rx, 284, "Đơn vị mm   Tỉ lệ 1:20 (A3)   LAYOUT SƠ BỘ", 3)
    body = "\n".join(s.o)
    with open(out, "w", encoding="utf-8") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297" '
                f'font-family="Inter, DejaVu Sans, sans-serif"><rect width="420" height="297" fill="#fff"/>\n{body}\n</svg>\n')
    print({k_: round(v, 2) for k_, v in L.items()}, "width", WIDTH, "free", FREE, "z_in", zr(X0 + N * CL))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "docs/drawings/BODY-FIFO-2L8.svg")
