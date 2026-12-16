"""Hình minh hoạ giá FIFO 2 làn ngược chiều, dài 1,5 m (SVG -> PNG)."""
import math
import sys

OUT = sys.argv[1]

# ---------------- tham số (giả định) ----------------
L = 1500.0          # chiều dài làn
TH = math.radians(4)  # dốc con lăn
H_MID = 950.0       # cao độ mặt con lăn ở giữa làn
YA, YB = 90.0, 270.0  # tâm làn A (trước), làn B (sau)
DEPTH = 360.0
PART = (240.0, 50.0, 70.0)  # dài, rộng, cao thân door closer (giả định)
PITCH = 60.0
ROLLER_D = 22.0
PIPE_D = 28.0

drop = L * math.tan(TH)


def top_A(x):
    return H_MID + drop / 2 - x * math.tan(TH)


def top_B(x):
    return H_MID - drop / 2 + x * math.tan(TH)


# ---------------- phép chiếu xiên (cabinet): mặt trước đúng tỉ lệ, dốc làn hiện đúng ----------------
KREC, ALPHA = 0.70, math.radians(45)
CX, CY = KREC * math.cos(ALPHA), KREC * math.sin(ALPHA)
D = (CX, -1.0, CY)   # hướng về phía người nhìn (trước - phải - trên)
S = 0.50
OX, OY = 300.0, 742.0


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def P(p):
    return (OX + S * (p[0] + CX * p[1]), OY - S * (p[2] + CY * p[1]))


def dep(p):
    return dot(p, D)


items = []  # (depth, svg)


def add_pipe(p0, p1, width_mm, color, hl=None, chunk=35.0, cap="round"):
    n = max(1, int(math.ceil(math.dist(p0, p1) / chunk)))
    w = width_mm * S
    for i in range(n):
        a = [p0[k] + (p1[k] - p0[k]) * i / n for k in range(3)]
        b = [p0[k] + (p1[k] - p0[k]) * (i + 1) / n for k in range(3)]
        m = [(a[k] + b[k]) / 2 for k in range(3)]
        (x0, y0), (x1, y1) = P(a), P(b)
        s = (f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" '
             f'stroke="{color}" stroke-width="{w:.1f}" stroke-linecap="{cap}"/>')
        if hl:
            dx, dy = x1 - x0, y1 - y0
            ln = math.hypot(dx, dy) or 1
            nx, ny = -dy / ln, dx / ln
            if ny > 0:
                nx, ny = -nx, -ny
            o = w * 0.22
            s += (f'<line x1="{x0+nx*o:.1f}" y1="{y0+ny*o:.1f}" x2="{x1+nx*o:.1f}" '
                  f'y2="{y1+ny*o:.1f}" stroke="{hl}" stroke-width="{w*0.28:.1f}" '
                  f'stroke-linecap="{cap}"/>')
        items.append((dep(m), s))


def add_joint(p, size=40.0):
    x, y = P(p)
    r = size * S / 2
    items.append((dep(p) + 6, f'<rect x="{x-r:.1f}" y="{y-r:.1f}" width="{2*r:.1f}" '
                  f'height="{2*r:.1f}" rx="2" fill="#1f2937"/>'))


LIGHT = (0.4, -0.55, 0.73)
ln = math.sqrt(sum(c * c for c in LIGHT))
LIGHT = tuple(c / ln for c in LIGHT)


def shade(hexcol, k):
    h = hexcol.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    f = 0.55 + 0.45 * k
    return "#%02x%02x%02x" % tuple(min(255, int(c * f)) for c in (r, g, b))


def add_box(origin, ex, ey, ez, size, color, stroke="#374151", bias=0.0):
    """Hộp theo hệ trục cục bộ (ex, ey, ez) đơn vị, kích thước size."""
    sx, sy, sz = size
    ox, oy, oz = origin

    def pt(a, b, c):
        return tuple(origin[k] + ex[k] * a + ey[k] * b + ez[k] * c for k in range(3))

    faces = [
        ([(0, 0, 0), (sx, 0, 0), (sx, 0, sz), (0, 0, sz)], tuple(-c for c in ey)),
        ([(0, sy, 0), (sx, sy, 0), (sx, sy, sz), (0, sy, sz)], ey),
        ([(0, 0, 0), (0, sy, 0), (0, sy, sz), (0, 0, sz)], tuple(-c for c in ex)),
        ([(sx, 0, 0), (sx, sy, 0), (sx, sy, sz), (sx, 0, sz)], ex),
        ([(0, 0, sz), (sx, 0, sz), (sx, sy, sz), (0, sy, sz)], ez),
        ([(0, 0, 0), (sx, 0, 0), (sx, sy, 0), (0, sy, 0)], tuple(-c for c in ez)),
    ]
    for corners, n in faces:
        if dot(n, D) <= 0:
            continue
        pts3 = [pt(*c) for c in corners]
        cen = [sum(p[k] for p in pts3) / 4 for k in range(3)]
        k = max(0.0, dot(n, LIGHT))
        poly = " ".join(f"{P(p)[0]:.1f},{P(p)[1]:.1f}" for p in pts3)
        items.append((dep(cen) + bias, f'<polygon points="{poly}" fill="{shade(color, k)}" '
                      f'stroke="{stroke}" stroke-width="0.8" stroke-linejoin="round"/>'))


# ---------------- khung ống Ø28 ----------------
PIPE, PIPE_HL = "#4b5563", "#9ca3af"
POST_TOP = 1060.0
FOOT = 70.0
for x in (0.0, L):
    for y in (0.0, 180.0, DEPTH):
        add_pipe((x, y, FOOT), (x, y, POST_TOP), PIPE_D, PIPE, PIPE_HL)
        # chân tăng chỉnh
        add_pipe((x, y, 10), (x, y, FOOT), 10, "#111827", cap="butt")
        add_pipe((x - 25, y, 8), (x + 25, y, 8), 16, "#111827", cap="butt")
        add_joint((x, y, POST_TOP), 34)
# giằng dưới
for y in (0.0, DEPTH):
    add_pipe((0, y, 220), (L, y, 220), PIPE_D, PIPE, PIPE_HL)
    add_joint((0, y, 220)); add_joint((L, y, 220))
for x in (0.0, L):
    add_pipe((x, 0, 220), (x, DEPTH, 220), PIPE_D, PIPE, PIPE_HL)
    add_joint((x, 180, 220))
# giằng dọc giữa ở trên

# ---------------- làn con lăn ----------------
def lane(yc, topf, flow_dir):
    ex = (math.cos(TH) * flow_dir, 0.0, -math.sin(TH))  # hướng chảy (xuống dốc)
    # ống đỡ dọc dốc + thanh ngang ở 2 đầu
    for dy in (-40.0, 40.0):
        add_pipe((0, yc + dy, topf(0) - 38), (L, yc + dy, topf(L) - 38), PIPE_D, PIPE, PIPE_HL)
    y0, y1 = (0.0, 180.0) if yc < 180 else (180.0, DEPTH)
    for x in (0.0, L):
        add_pipe((x, y0, topf(x) - 66), (x, y1, topf(x) - 66), PIPE_D, PIPE, PIPE_HL)
        add_joint((x, y0, topf(x) - 66)); add_joint((x, y1, topf(x) - 66))
        for dy in (-40.0, 40.0):
            add_joint((x, yc + dy, topf(x) - 52), 30)
    # khung ray nhôm 2 bên
    for dy in (-56.0, 56.0):
        add_pipe((0, yc + dy, topf(0) - 11), (L, yc + dy, topf(L) - 11), 26, "#9aa3ad",
                 "#d7dce1", cap="butt")
    # con lăn
    x = 30.0
    while x <= L - 30:
        z = topf(x) - ROLLER_D / 2
        add_pipe((x, yc - 52, z), (x, yc + 52, z), ROLLER_D, "#6b7280", "#e5e7eb",
                 chunk=26, cap="butt")
        x += PITCH
    # thanh chắn hông
    for dy in (-34.0, 34.0):
        for x in (60.0, L - 60):
            add_pipe((x, yc + dy, topf(x)), (x, yc + dy, topf(x) + 38), 8, "#94a3b8")
        add_pipe((40, yc + dy, topf(40) + 38), (L - 40, yc + dy, topf(L - 40) + 38), 9,
                 "#cbd5e1", cap="round")
    return ex


exA = lane(YA, top_A, +1)
exB = lane(YB, top_B, -1)
ey = (0.0, 1.0, 0.0)


def ez_of(ex):
    # pháp tuyến mặt con lăn
    return (math.sin(TH) * (1 if ex[0] > 0 else -1), 0.0, math.cos(TH))


def stopper(x_end, yc, topf, inward):
    z0 = topf(x_end) - 6
    th = 10.0
    xa = x_end if inward > 0 else x_end - th
    add_box((xa, yc - 55, z0), (1, 0, 0), (0, 1, 0), (0, 0, 1), (th, 110, 95),
            "#374151", bias=0)
    # đệm PU
    xp = x_end + th if inward > 0 else x_end - th - 14
    add_box((xp, yc - 30, z0 + 22), (1, 0, 0), (0, 1, 0), (0, 0, 1), (14, 60, 40),
            "#f59e0b", stroke="#b45309", bias=4)


stopper(L - 50, YA, top_A, -1)   # đầu ra làn A (phải)
stopper(50, YB, top_B, +1)       # đầu ra làn B (trái)


def place_parts(n, yc, topf, flow_dir, stop_x, color):
    ex = (math.cos(TH) * flow_dir, 0.0, -math.sin(TH))
    ez = ez_of(ex)
    pl = PART[0]
    # thân cuối cùng chạm đệm
    s_end = stop_x - (14 + 10) * flow_dir  # vị trí mặt đệm
    for i in range(n):
        lead = s_end - flow_dir * (i * (pl + 4))  # đầu thân theo hướng chảy
        tail = lead - flow_dir * pl
        x0 = min(lead, tail)
        # gốc hộp tại đuôi (theo hướng ex)
        ox = tail
        z = topf(ox)
        org = (ox, yc - PART[1] / 2, z)
        add_box(org, ex, ey, ez, PART, color, bias=8)
        # trục chốt (pinion) trên đỉnh
        cx = ox + ex[0] * pl * 0.78
        ztop = topf(cx) + PART[2]
        add_box((cx - 14, yc - 14, ztop - 1), (1, 0, 0), (0, 1, 0), (0, 0, 1), (28, 28, 14),
                "#8b95a1", bias=12)


place_parts(3, YA, top_A, +1, L - 50, "#cfd6de")
place_parts(2, YB, top_B, -1, 50, "#cfd6de")

items.sort(key=lambda it: it[0])
scene3d = "\n".join(s for _, s in items)


# ---------------- chú thích 3D ----------------
def lbl(p, text, dx, dy, anchor="start", color="#111827", size=15, bold=False):
    x, y = P(p)
    tx, ty = x + dx, y + dy
    w = "600" if bold else "400"
    return (f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{tx:.1f}" y2="{ty:.1f}" stroke="#6b7280" '
            f'stroke-width="1"/><circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="#111827"/>'
            f'<text x="{tx + (4 if anchor=="start" else -4):.1f}" y="{ty+5:.1f}" '
            f'text-anchor="{anchor}" font-size="{size}" font-weight="{w}" fill="{color}">{text}</text>')


def arrow3d(p0, p1, color, text, text_dy=-12):
    (x0, y0), (x1, y1) = P(p0), P(p1)
    ang = math.atan2(y1 - y0, x1 - x0)
    h = 16
    a1 = (x1 - h * math.cos(ang - 0.45), y1 - h * math.sin(ang - 0.45))
    a2 = (x1 - h * math.cos(ang + 0.45), y1 - h * math.sin(ang + 0.45))
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    deg = math.degrees(ang)
    if abs(deg) > 90:
        deg += 180
    return (f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{color}" '
            f'stroke-width="4" stroke-linecap="round"/>'
            f'<polygon points="{x1:.1f},{y1:.1f} {a1[0]:.1f},{a1[1]:.1f} {a2[0]:.1f},{a2[1]:.1f}" '
            f'fill="{color}"/>'
            f'<text x="{mx:.1f}" y="{my + text_dy:.1f}" text-anchor="middle" font-size="16" '
            f'font-weight="700" fill="{color}" transform="rotate({deg:.1f} {mx:.1f} {my + text_dy:.1f})">{text}</text>')


BLUE, ORANGE = "#1d4ed8", "#c2410c"
ann = []
ann.append(arrow3d((140, -50, top_A(140) - 70), (620, -50, top_A(620) - 70), BLUE, ""))
ann.append(arrow3d((1420, YB, top_B(1420) + 70), (780, YB, top_B(780) + 70), ORANGE, ""))

callouts = {"L": [], "R": []}
def co(side, p, text, color="#111827", bold=False):
    x, y = P(p)
    callouts[side].append([y, x, text, color, bold])

co("L", (50 - 10, YB - 20, top_B(50) + 60), "Chặn + đệm PU – đầu ra làn B")
co("L", (300, -50, top_A(300) - 70), "Làn A (phía trước): Đầu 1 → Đầu 2", BLUE, True)
co("L", (230, YA - 56, top_A(230) - 11), "Ray con lăn, dốc ~4°")
co("L", (0, 0, 520), "Ống thép bọc nhựa Ø28")
co("R", (1150, YB, top_B(1150) + 70), "Làn B (phía sau): Đầu 2 → Đầu 1", ORANGE, True)
co("R", (1380, YB + 34, top_B(1380) + 38), "Thanh chắn hông")
co("R", (L - 50 - 24 - 244 - 120, YA - 10, top_A(L - 50 - 24 - 244 - 120) + 72), "Thân door closer xếp hàng chờ")
co("R", (L - 50 + 14, YA + 20, top_A(L - 50) + 60), "Chặn + đệm PU – đầu ra làn A")
co("L", (0, 0, 20), "Chân tăng chỉnh")

TX = {"L": 262.0, "R": 1165.0}
for side, lst in callouts.items():
    lst.sort(key=lambda c: c[0])
    ys = []
    prev = -1e9
    for c in lst:
        ty = max(c[0], prev + 34)
        ys.append(ty)
        prev = ty
    for c, ty in zip(lst, ys):
        y, x, text, color, bold = c
        tx = TX[side]
        anchor = "end" if side == "L" else "start"
        kx = tx + (6 if side == "L" else -6)
        w = "700" if bold else "400"
        ann.append(f'<polyline points="{x:.1f},{y:.1f} {kx:.1f},{ty:.1f} {tx:.1f},{ty:.1f}" fill="none" '
                   f'stroke="#6b7280" stroke-width="1"/><circle cx="{x:.1f}" cy="{y:.1f}" r="2.8" fill="#111827"/>'
                   f'<text x="{tx + (-4 if side == "L" else 4):.1f}" y="{ty+5:.1f}" text-anchor="{anchor}" '
                   f'font-size="15" font-weight="{w}" fill="{color}">{text}</text>')

# ô thông số gợi ý
bx, by, bw, bh = 1235, 505, 315, 270
spec = ["Dốc ray: ~3–5° (thử với hàng thật)", "Chênh cao 2 đầu: ~8–13 cm / 1,5 m",
        "Bước con lăn ≤ L/3 (L = dài thân)", "Chắn hông: rộng hơn thân ~10 mm",
        "Đầu ra: chặn + đệm PU/cao su", "Thân đã sơn / đáy có gân: dùng khay"]
ann.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="10" fill="#ffffff" stroke="#d1d5db"/>'
           f'<text x="{bx+16}" y="{by+32}" font-size="17" font-weight="700">Thông số gợi ý (con lăn)</text>')
for i, t in enumerate(spec):
    ann.append(f'<text x="{bx+16}" y="{by+66+i*33}" font-size="14.5" fill="#1f2937">• {t}</text>')
# kích thước 1500
d0, d1 = P((0, -85, 0)), P((L, -85, 0))
e0, e1 = P((0, 0, 0)), P((L, 0, 0))
ang = math.degrees(math.atan2(d1[1] - d0[1], d1[0] - d0[0]))
mx, my = (d0[0] + d1[0]) / 2, (d0[1] + d1[1]) / 2
ann.append(f'<line x1="{e0[0]:.1f}" y1="{e0[1]:.1f}" x2="{d0[0]:.1f}" y2="{d0[1]+6:.1f}" stroke="#9ca3af"/>'
           f'<line x1="{e1[0]:.1f}" y1="{e1[1]:.1f}" x2="{d1[0]:.1f}" y2="{d1[1]+6:.1f}" stroke="#9ca3af"/>'
           f'<line x1="{d0[0]:.1f}" y1="{d0[1]:.1f}" x2="{d1[0]:.1f}" y2="{d1[1]:.1f}" stroke="#374151" '
           f'stroke-width="1.3" marker-start="url(#tick)" marker-end="url(#tick)"/>'
           f'<text x="{mx:.1f}" y="{my+20:.1f}" text-anchor="middle" font-size="15" font-weight="600" '
           f'transform="rotate({ang:.1f} {mx:.1f} {my+20:.1f})">Dài làn ≈ 1500 mm</text>')
for x, name in ((0.0, "ĐẦU 1"), (L, "ĐẦU 2")):
    px, py = P((x, -60, 0))
    ann.append(f'<text x="{px:.1f}" y="{py+36:.1f}" text-anchor="middle" font-size="17" '
               f'font-weight="800" fill="#111827">{name}</text>')
ann3d = "\n".join(ann)


# ---------------- hình chiếu đứng so sánh ----------------
def side_view(x0, y0, deg, title, verdict, ok, notes):
    s2 = 0.30
    W = L * s2
    th = math.radians(deg)
    dr = L * math.sin(th)
    hA0, hA1 = H_MID + dr / 2, H_MID - dr / 2
    ZMIN, ZMAX = 650.0, 1210.0
    top = y0 + 62
    def Y(z):
        return top + (ZMAX - z) * s2
    g = []
    g.append(f'<text x="{x0}" y="{y0}" font-size="19" font-weight="700">{title}</text>')
    col = "#15803d" if ok else "#b91c1c"
    bw = len(verdict) * 8.4 + 22
    g.append(f'<rect x="{x0}" y="{y0+12}" width="{bw:.0f}" height="26" rx="13" fill="{col}"/>'
             f'<text x="{x0+11}" y="{y0+30}" font-size="14" font-weight="700" fill="#fff">{verdict}</text>')
    lx = x0 + 52
    # vùng thao tác
    g.append(f'<rect x="{lx-14}" y="{Y(1050):.1f}" width="{W+28:.1f}" height="{(200*s2):.1f}" fill="#dcfce7"/>')
    # cột (cắt bớt phần dưới)
    for xx in (lx, lx + W):
        g.append(f'<line x1="{xx:.1f}" y1="{Y(ZMIN):.1f}" x2="{xx:.1f}" y2="{Y(1200):.1f}" stroke="#9ca3af" stroke-width="5"/>')
        yb = Y(ZMIN)
        g.append(f'<path d="M{xx-10:.1f},{yb-2:.1f} l5,-5 l5,9 l5,-9 l5,5" fill="none" stroke="#6b7280" stroke-width="1.5"/>')
    g.append(f'<text x="{lx + W/2:.1f}" y="{Y(ZMIN)+2:.1f}" text-anchor="middle" font-size="11.5" fill="#6b7280">(phần dưới cắt bớt – cùng tỉ lệ ngang/đứng)</text>')
    # 2 làn
    g.append(f'<line x1="{lx:.1f}" y1="{Y(hA0):.1f}" x2="{lx+W:.1f}" y2="{Y(hA1):.1f}" stroke="{BLUE}" stroke-width="5"/>')
    g.append(f'<line x1="{lx:.1f}" y1="{Y(hA1):.1f}" x2="{lx+W:.1f}" y2="{Y(hA0):.1f}" stroke="{ORANGE}" stroke-width="5" stroke-dasharray="14 6"/>')
    # mũi tên hướng chảy
    for (fa, fb, c, up) in ((0.22, 0.36, BLUE, -1), (0.78, 0.64, ORANGE, -1)):
        za = hA0 - dr * fa if c == BLUE else hA1 + dr * fa
        zb = hA0 - dr * fb if c == BLUE else hA1 + dr * fb
        ax, ay, bx, by = lx + W * fa, Y(za) - 13, lx + W * fb, Y(zb) - 13
        an = math.atan2(by - ay, bx - ax)
        g.append(f'<line x1="{ax:.1f}" y1="{ay:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke="{c}" stroke-width="2.2"/>'
                 f'<polygon points="{bx:.1f},{by:.1f} {bx-10*math.cos(an-0.5):.1f},{by-10*math.sin(an-0.5):.1f} '
                 f'{bx-10*math.cos(an+0.5):.1f},{by-10*math.sin(an+0.5):.1f}" fill="{c}"/>')
    def hl(xx, z, c, anc, off, tag):
        g.append(f'<circle cx="{xx:.1f}" cy="{Y(z):.1f}" r="4.5" fill="{c}"/>'
                 f'<text x="{xx+off:.1f}" y="{Y(z)+5:.1f}" text-anchor="{anc}" font-size="14" '
                 f'font-weight="700" fill="{c}">{tag} {z:.0f}</text>')
    hl(lx, hA0, BLUE, "end", -9, "A")
    hl(lx, hA1, ORANGE, "end", -9, "B")
    hl(lx + W, hA1, BLUE, "start", 9, "A")
    hl(lx + W, hA0, ORANGE, "start", 9, "B")
    dxp = lx + 16
    g.append(f'<line x1="{dxp}" y1="{Y(hA0)+3:.1f}" x2="{dxp}" y2="{Y(hA1)-3:.1f}" stroke="#111827" '
             f'stroke-width="1.3" marker-start="url(#arr)" marker-end="url(#arr)"/>'
             f'<text x="{dxp+8}" y="{((Y(hA0)+Y(hA1))/2+5) if dr>200 else (Y(hA0)-12):.1f}" font-size="14" font-weight="700">Δ ≈ {dr/10:.0f} cm</text>')
    yl = Y(ZMIN) + 24
    g.append(f'<text x="{lx}" y="{yl}" font-size="13" fill="#374151" text-anchor="middle">Đầu 1</text>'
             f'<text x="{lx+W:.1f}" y="{yl}" font-size="13" fill="#374151" text-anchor="middle">Đầu 2</text>')
    # chú giải
    ly = yl + 26
    g.append(f'<line x1="{x0}" y1="{ly-5}" x2="{x0+26}" y2="{ly-5}" stroke="{BLUE}" stroke-width="5"/>'
             f'<text x="{x0+32}" y="{ly}" font-size="13">Làn A</text>'
             f'<line x1="{x0+90}" y1="{ly-5}" x2="{x0+116}" y2="{ly-5}" stroke="{ORANGE}" stroke-width="5" stroke-dasharray="9 4"/>'
             f'<text x="{x0+122}" y="{ly}" font-size="13">Làn B</text>'
             f'<rect x="{x0+182}" y="{ly-12}" width="22" height="13" fill="#dcfce7" stroke="#86efac"/>'
             f'<text x="{x0+210}" y="{ly}" font-size="13">Vùng thao tác tốt ~850–1050 mm</text>')
    for i, n in enumerate(notes):
        g.append(f'<text x="{x0}" y="{ly+26+i*20}" font-size="14" fill="#1f2937">{n}</text>')
    return "\n".join(g)


sv1 = side_view(40, 850, 15, "So sánh 1 – Trượt trên UHMW, dốc ~15°", "KHÔNG NÊN với làn 1,5 m", False,
                ["• Mỗi đầu lệch nhau ~39 cm (1144 / 756 mm)",
                 "• Làn trống: thân tới chặn ~1,4–1,8 m/s",
                 "\u00a0\u00a0\u00a0≈ thả rơi 10–17 cm → dễ mẻ, bong sơn"])
sv2 = side_view(630, 850, 4, "So sánh 2 – Ray con lăn, dốc ~4°", "NÊN DÙNG", True,
                ["• Mỗi đầu lệch nhau ~10 cm (1002 / 898 mm)",
                 "• Cả 2 đầu nằm trong vùng thao tác tốt",
                 "• Hàng trôi chậm, đều; vẫn lắp chặn có đệm"])


# ---------------- chi tiết bước con lăn ----------------
def detail(x0, y0):
    g = [f'<text x="{x0}" y="{y0}" font-size="19" font-weight="700">Chi tiết – bước con lăn</text>']
    s3 = 0.95
    by = y0 + 120
    pl = 200 * s3
    px0 = x0 + 30
    g.append(f'<rect x="{px0}" y="{by-70*s3:.1f}" width="{pl:.1f}" height="{70*s3:.1f}" rx="5" '
             f'fill="#cfd6de" stroke="#374151"/>'
             f'<text x="{px0+pl/2:.1f}" y="{by-28:.1f}" text-anchor="middle" font-size="13">thân (L = 200)</text>')
    pitch = 62 * s3
    xs = [px0 - 18 + i * pitch for i in range(6)]
    for i, xx in enumerate(xs):
        under = px0 <= xx <= px0 + pl
        g.append(f'<circle cx="{xx:.1f}" cy="{by+11*s3:.1f}" r="{11*s3:.1f}" '
                 f'fill="{"#16a34a" if under else "#9ca3af"}" stroke="#374151"/>')
    g.append(f'<line x1="{xs[1]:.1f}" y1="{by+40}" x2="{xs[2]:.1f}" y2="{by+40}" stroke="#111827" '
             f'marker-start="url(#arr)" marker-end="url(#arr)"/>'
             f'<text x="{(xs[1]+xs[2])/2:.1f}" y="{by+58}" text-anchor="middle" font-size="13" font-weight="600">bước ≤ 65</text>')
    lines = ["Luôn có ≥ 3 con lăn (xanh) dưới thân", "→ bước con lăn ≤ L/3",
             "Đáy thân có gân/lỗ, hoặc thân đã sơn:", "đặt thân vào khay nhựa, cho khay chạy"]
    for i, t in enumerate(lines):
        g.append(f'<text x="{x0}" y="{by+92+i*20}" font-size="14" fill="#1f2937">{t}</text>')
    return "\n".join(g)


det = detail(1225, 850)

W_SVG, H_SVG = 1600, 1250
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W_SVG}" height="{H_SVG}" viewBox="0 0 {W_SVG} {H_SVG}"
 font-family="Inter, DejaVu Sans, sans-serif">
<defs>
 <marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">
  <path d="M0,0 L10,5 L0,10 z" fill="#111827"/></marker>
 <marker id="tick" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="10" markerHeight="10" orient="auto">
  <line x1="5" y1="0" x2="5" y2="10" stroke="#374151" stroke-width="1.5"/></marker>
</defs>
<rect width="100%" height="100%" fill="#ffffff"/>
<text x="40" y="52" font-size="30" font-weight="800" fill="#111827">Giá FIFO 2 làn ngược chiều – dài 1,5 m (hình minh hoạ)</text>
<text x="40" y="82" font-size="16" fill="#4b5563">Khung ống Ø28 + ray con lăn. Làn A và làn B đặt cạnh nhau, dốc ngược chiều nhau; đầu ra mỗi làn có chặn + đệm PU.</text>
<rect x="30" y="96" width="1540" height="708" rx="14" fill="#f8fafc" stroke="#e5e7eb"/>
{scene3d}
{ann3d}
<line x1="30" y1="815" x2="1570" y2="815" stroke="#e5e7eb" stroke-width="2"/>
{sv1}
{sv2}
<line x1="1205" y1="830" x2="1205" y2="1190" stroke="#e5e7eb" stroke-width="2"/>
<line x1="610" y1="830" x2="610" y2="1190" stroke="#e5e7eb" stroke-width="2"/>
{det}
<text x="40" y="1228" font-size="13.5" fill="#6b7280">Giả định để vẽ: thân door closer ~240×50×70 mm, mặt con lăn ở giữa làn cao 950 mm, 2 làn đặt cạnh nhau. Số liệu chỉ để tham khảo – chỉnh theo hàng và layout thực tế.</text>
</svg>'''

with open(OUT, "w", encoding="utf-8") as f:
    f.write(svg)
print("ok", len(items))
