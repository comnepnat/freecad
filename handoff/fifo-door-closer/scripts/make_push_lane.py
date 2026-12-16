"""Hình minh hoạ làn FIFO đẩy tay trên tấm inox, 2 làn ngược chiều, dài 1,5 m."""
import math
import sys

OUT = sys.argv[1]

# ---------------- tham số (giả định) ----------------
L = 1500.0
TH = math.radians(5)
H_MID = 950.0
DROP = L * math.tan(TH)
BODY_LEN, BODY_T, BODY_H = 240.0, 50.0, 70.0   # dài (ngang làn), dày (dọc làn), cao
PITCH = BODY_T * math.cos(TH)                  # bước theo phương x
PIPE_D = 28.0
POST_TOP = 1080.0
POSTS_Y = (0.0, 340.0, 680.0)

LANES = {
    "A": dict(y0=20.0, y1=320.0, sgn=-1),   # cao ở Đầu 1 (x=0), chảy +x
    "B": dict(y0=360.0, y1=660.0, sgn=+1),  # cao ở Đầu 2 (x=L), chảy -x
}
for k, ln in LANES.items():
    y0 = ln["y0"]
    ln["lip"] = (y0 + 2, y0 + 8)            # gờ chặn mép trước
    ln["mov"] = (y0 + 34, y0 + 40)          # chắn hông di động
    ln["body"] = (y0 + 45, y0 + 45 + BODY_LEN)
    ln["fix"] = (y0 + 290, y0 + 296)        # chắn hông cố định
    ln["yc"] = y0 + 45 + BODY_LEN / 2


def zs(k, x):
    if k == "A":
        return H_MID + DROP / 2 - x * math.tan(TH)
    return H_MID - DROP / 2 + x * math.tan(TH)


def e1(k):
    s = LANES[k]["sgn"]
    return (math.cos(TH), 0.0, s * math.sin(TH))


def e3(k):
    a = e1(k)
    return (-a[2], 0.0, a[0])


def surf(k, x, y, w=0.0):
    n = e3(k)
    return (x + w * n[0], y, zs(k, x) + w * n[2])


# ---------------- phép chiếu xiên ----------------
KREC, ALPHA = 0.70, math.radians(45)
CX, CY = KREC * math.cos(ALPHA), KREC * math.sin(ALPHA)
D = (CX, -1.0, CY)
S = 0.44
OX, OY = 300.0, 742.0


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def P(p):
    return (OX + S * (p[0] + CX * p[1]), OY - S * (p[2] + CY * p[1]))


def dep(p):
    return dot(p, D)


items = []


def add_pipe(p0, p1, width_mm, color, hl=None, chunk=35.0, cap="round", bias=0.0):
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
        items.append((dep(m) + bias, s))


def add_joint(p, size=40.0, bias=6.0):
    x, y = P(p)
    r = size * S / 2
    items.append((dep(p) + bias, f'<rect x="{x-r:.1f}" y="{y-r:.1f}" width="{2*r:.1f}" '
                  f'height="{2*r:.1f}" rx="2" fill="#1f2937"/>'))


LIGHT = (0.4, -0.55, 0.73)
_l = math.sqrt(sum(c * c for c in LIGHT))
LIGHT = tuple(c / _l for c in LIGHT)


def shade(hexcol, k):
    h = hexcol.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    f = 0.58 + 0.42 * k
    return "#%02x%02x%02x" % tuple(min(255, int(c * f)) for c in (r, g, b))


def add_box(origin, ex, ey, ez, size, color, stroke="#374151", bias=0.0, sw=0.8):
    sx, sy, sz = size

    def pt(a, b, c):
        return tuple(origin[k] + ex[k] * a + ey[k] * b + ez[k] * c for k in range(3))

    neg = lambda v: tuple(-c for c in v)
    faces = [
        ([(0, 0, 0), (sx, 0, 0), (sx, 0, sz), (0, 0, sz)], neg(ey)),
        ([(0, sy, 0), (sx, sy, 0), (sx, sy, sz), (0, sy, sz)], ey),
        ([(0, 0, 0), (0, sy, 0), (0, sy, sz), (0, 0, sz)], neg(ex)),
        ([(sx, 0, 0), (sx, sy, 0), (sx, sy, sz), (sx, 0, sz)], ex),
        ([(0, 0, sz), (sx, 0, sz), (sx, sy, sz), (0, sy, sz)], ez),
        ([(0, 0, 0), (sx, 0, 0), (sx, sy, 0), (0, sy, 0)], neg(ez)),
    ]
    for corners, n in faces:
        if dot(n, D) <= 0:
            continue
        pts3 = [pt(*c) for c in corners]
        cen = [sum(p[k] for p in pts3) / 4 for k in range(3)]
        k = max(0.0, dot(n, LIGHT))
        poly = " ".join(f"{P(p)[0]:.1f},{P(p)[1]:.1f}" for p in pts3)
        items.append((dep(cen) + bias, f'<polygon points="{poly}" fill="{shade(color, k)}" '
                      f'stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"/>'))


def lane_box(k, xa, xb, ya, yb, wa, wb, color, stroke="#374151", bias=0.0, sw=0.8):
    add_box(surf(k, xa, ya, wa), e1(k), (0.0, 1.0, 0.0), e3(k),
            ((xb - xa) / math.cos(TH), yb - ya, wb - wa), color, stroke, bias, sw)


# ---------------- khung ống Ø28 ----------------
PIPE, PIPE_HL = "#4b5563", "#9ca3af"
FOOT = 70.0
for x in (0.0, L):
    for y in POSTS_Y:
        add_pipe((x, y, FOOT), (x, y, POST_TOP), PIPE_D, PIPE, PIPE_HL)
        add_pipe((x, y, 10), (x, y, FOOT), 10, "#111827", cap="butt")
        add_pipe((x - 25, y, 8), (x + 25, y, 8), 16, "#111827", cap="butt")
        add_joint((x, y, POST_TOP), 34)
for y in (0.0, POSTS_Y[-1]):
    add_pipe((0, y, 220), (L, y, 220), PIPE_D, PIPE, PIPE_HL)
    add_joint((0, y, 220)); add_joint((L, y, 220))
for x in (0.0, L):
    add_pipe((x, 0, 220), (x, POSTS_Y[-1], 220), PIPE_D, PIPE, PIPE_HL)
    add_joint((x, 340, 220))

SUP_BIAS, SHEET_BIAS = -400.0, -160.0
STEEL = "#d3d9df"


def build_lane(k):
    ln = LANES[k]
    y0, y1 = ln["y0"], ln["y1"]
    ya, yb = (0.0, 340.0) if k == "A" else (340.0, 680.0)
    # ống đỡ dọc dốc + thanh ngang 2 đầu
    for yy in (y0 + 60, y1 - 60):
        add_pipe(surf(k, 0, yy, -17), surf(k, L, yy, -17), PIPE_D, PIPE, PIPE_HL, bias=SUP_BIAS)
    for x in (0.0, L):
        add_pipe(surf(k, x, ya, -45), surf(k, x, yb, -45), PIPE_D, PIPE, PIPE_HL, bias=SUP_BIAS)
        add_joint(surf(k, x, ya, -45), bias=SUP_BIAS + 6)
        add_joint(surf(k, x, yb, -45), bias=SUP_BIAS + 6)
    # tấm inox + vân xước
    lane_box(k, 20, L - 20, y0, y1, -3, 0, STEEL, stroke="#8b95a1", bias=SHEET_BIAS)
    yy = y0 + 18
    while yy < y1 - 10:
        add_pipe(surf(k, 30, yy, 0.3), surf(k, L - 30, yy, 0.3), 1.4, "#eef2f5",
                 cap="butt", chunk=60, bias=SHEET_BIAS + 1)
        yy += 26
    # gờ mép trước, chắn hông di động, chắn hông cố định
    lane_box(k, 20, L - 20, *ln["lip"], 0, 25, "#9aa3ad", bias=2)
    lane_box(k, 40, L - 40, *ln["mov"], 0, 45, "#64748b", bias=2)
    lane_box(k, 20, L - 20, *ln["fix"], 0, 45, "#64748b", bias=2)
    # pát trượt có rãnh + núm khoá
    for x in (220.0, 750.0, 1280.0):
        lane_box(k, x, x + 30, ln["lip"][0], ln["mov"][1], 45, 49, "#94a3b8", bias=4)
        p = surf(k, x + 15, (ln["lip"][1] + ln["mov"][0]) / 2, 52)
        px, py = P(p)
        items.append((dep(p) + 10, f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{9*S*1.6:.1f}" '
                      f'fill="#111827" stroke="#f59e0b" stroke-width="1.4"/>'))
    # thanh chặn trên + tay đỡ
    yc = ln["yc"]
    fy = ln["fix"][0] + 3
    add_pipe(surf(k, 60, yc, 86), surf(k, L - 60, yc, 86), 12, "#475569", "#cbd5e1", bias=3)
    for x in (220.0, 750.0, 1280.0):
        add_pipe(surf(k, x, fy, 45), surf(k, x, fy, 86), 10, "#475569", bias=3)
        add_pipe(surf(k, x, fy, 86), surf(k, x, yc, 86), 10, "#475569", bias=3)


build_lane("A")
build_lane("B")


def body(k, xa, w_lift=0.0, bias=0.0):
    ln = LANES[k]
    lane_box(k, xa, xa + PITCH, ln["body"][0], ln["body"][1], w_lift, w_lift + BODY_H,
             "#cfd6de", bias=bias)
    # trục/bệ pinion trên đỉnh, gần phía chắn cố định
    by = ln["body"][1] - 70
    lane_box(k, xa + PITCH * 0.2, xa + PITCH * 0.8, by, by + 28, w_lift + BODY_H,
             w_lift + BODY_H + 10, "#8b95a1", bias=bias + 2)


def stopper(k, x_plate):
    ln = LANES[k]
    lane_box(k, x_plate, x_plate + 10, ln["body"][0] - 5, ln["body"][1] + 5, 0, 95, "#374151", bias=0)
    if LANES[k]["sgn"] < 0:   # làn A: đệm nằm phía -x của tấm chặn
        lane_box(k, x_plate - 14, x_plate, ln["yc"] - 60, ln["yc"] + 60, 20, 60, "#f59e0b",
                 stroke="#b45309", bias=4)
    else:
        lane_box(k, x_plate + 10, x_plate + 24, ln["yc"] - 60, ln["yc"] + 60, 20, 60, "#f59e0b",
                 stroke="#b45309", bias=4)


# Làn A: chặn ở Đầu 2, 27 con liền hàng, 1 con mới đang đặt vào ở Đầu 1
stopper("A", 1462)
FRONT_A = 1448.0
for i in range(27):
    body("A", FRONT_A - (i + 1) * PITCH)
TAIL_A = FRONT_A - 27 * PITCH
NEW_A_X = 30.0

# Làn B: chặn ở Đầu 1, con đầu vừa được lấy ra
stopper("B", 28)
FRONT_B = 52.0
for i in range(26):
    body("B", FRONT_B + (i + 1) * PITCH)

items.sort(key=lambda it: it[0])
scene3d = "\n".join(s for _, s in items)

# ---------------- chú thích 3D ----------------
BLUE, ORANGE = "#1d4ed8", "#c2410c"


def arrow2d(x0, y0, x1, y1, color, width=4, head=16):
    ang = math.atan2(y1 - y0, x1 - x0)
    a1 = (x1 - head * math.cos(ang - 0.45), y1 - head * math.sin(ang - 0.45))
    a2 = (x1 - head * math.cos(ang + 0.45), y1 - head * math.sin(ang + 0.45))
    return (f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1 - 0.6*head*math.cos(ang):.1f}" '
            f'y2="{y1 - 0.6*head*math.sin(ang):.1f}" stroke="{color}" stroke-width="{width}" '
            f'stroke-linecap="round"/><polygon points="{x1:.1f},{y1:.1f} {a1[0]:.1f},{a1[1]:.1f} '
            f'{a2[0]:.1f},{a2[1]:.1f}" fill="{color}"/>')


def arrow3d(p0, p1, color, width=4, head=16):
    (x0, y0), (x1, y1) = P(p0), P(p1)
    return arrow2d(x0, y0, x1, y1, color, width, head)


ann = []
# luồng làn A (phía trước, dưới làn) và làn B (trên làn B)
ann.append(arrow3d((380, -40, zs("A", 380) - 80), (1000, -40, zs("A", 1000) - 80), BLUE))
ann.append(arrow3d((1380, LANES["B"]["yc"], zs("B", 1380) + 150),
                   (720, LANES["B"]["yc"], zs("B", 720) + 150), ORANGE))
# đẩy ở Đầu 1 làn A
ycA = LANES["A"]["yc"]
ann.append(arrow3d((-110, ycA, zs("A", 0) + 35), (TAIL_A - 4, ycA, zs("A", 0) + 35), "#111827", 5, 18))
ycB = LANES["B"]["yc"]
ann.append(arrow3d(surf("B", FRONT_B + 25, ycB, 60), (-170, ycB, zs("B", 0) + 210), ORANGE, 4, 16))

callouts = {"L": [], "R": []}


def co(side, p, text, color="#111827", bold=False):
    x, y = P(p)
    callouts[side].append([y, x, text, color, bold])


lnA, lnB = LANES["A"], LANES["B"]
co("L", (-110, ycB, zs("B", 0) + 190), "Lấy con đầu ra (đầu ra làn B)", ORANGE, True)
co("L", surf("A", -90, ycA, 35), "Đặt vào + đẩy cả hàng (làn A)", "#111827", True)
co("L", surf("A", 520, lnA["lip"][1] + 13, 0), "Tấm inox nghiêng ~5°")
co("L", (500, -40, zs("A", 500) - 80), "Làn A: Đầu 1 → Đầu 2", BLUE, True)
co("L", (0, 0, 560), "Ống thép bọc nhựa Ø28")
co("L", (0, 0, 20), "Chân tăng chỉnh")
co("R", (1150, ycB, zs("B", 1150) + 150), "Làn B: Đầu 2 → Đầu 1", ORANGE, True)
co("R", surf("B", 1330, lnB["fix"][1], 40), "Chắn hông cố định")
co("R", surf("B", 1400, ycB, 92), "Thanh chặn trên – cách đỉnh thân ~10 mm")
co("R", surf("A", 1295, (lnA["lip"][1] + lnA["mov"][0]) / 2, 55), "Chắn hông di động + núm khoá")
co("R", surf("A", 1467, lnA["body"][1], 80), "Chặn đầu ra làn A + đệm")

TX = {"L": 250.0, "R": 1150.0}
for side, lst in callouts.items():
    lst.sort(key=lambda c: c[0])
    prev = -1e9
    for c in lst:
        ty = max(c[0], prev + 33)
        prev = ty
        y, x, text, color, bold = c
        tx = TX[side]
        anchor = "end" if side == "L" else "start"
        kx = tx + (6 if side == "L" else -6)
        w = "700" if bold else "400"
        ann.append(f'<polyline points="{x:.1f},{y:.1f} {kx:.1f},{ty:.1f} {tx:.1f},{ty:.1f}" fill="none" '
                   f'stroke="#6b7280" stroke-width="1"/><circle cx="{x:.1f}" cy="{y:.1f}" r="2.8" fill="#111827"/>'
                   f'<text x="{tx + (-4 if side == "L" else 4):.1f}" y="{ty+5:.1f}" text-anchor="{anchor}" '
                   f'font-size="15" font-weight="{w}" fill="{color}">{text}</text>')

# kích thước 1500 + tên đầu
d0, d1 = P((0, -85, 0)), P((L, -85, 0))
e0, e1p = P((0, 0, 0)), P((L, 0, 0))
mx, my = (d0[0] + d1[0]) / 2, (d0[1] + d1[1]) / 2
ann.append(f'<line x1="{e0[0]:.1f}" y1="{e0[1]:.1f}" x2="{d0[0]:.1f}" y2="{d0[1]+6:.1f}" stroke="#9ca3af"/>'
           f'<line x1="{e1p[0]:.1f}" y1="{e1p[1]:.1f}" x2="{d1[0]:.1f}" y2="{d1[1]+6:.1f}" stroke="#9ca3af"/>'
           f'<line x1="{d0[0]:.1f}" y1="{d0[1]:.1f}" x2="{d1[0]:.1f}" y2="{d1[1]:.1f}" stroke="#374151" '
           f'stroke-width="1.3" marker-start="url(#tick)" marker-end="url(#tick)"/>'
           f'<text x="{mx:.1f}" y="{my+20:.1f}" text-anchor="middle" font-size="15" font-weight="600">'
           f'Dài làn ≈ 1500 mm · mỗi làn rộng 300 mm</text>')
for x, name in ((0.0, "ĐẦU 1"), (L, "ĐẦU 2")):
    px, py = P((x, -60, 0))
    ann.append(f'<text x="{px:.1f}" y="{py+36:.1f}" text-anchor="middle" font-size="17" '
               f'font-weight="800" fill="#111827">{name}</text>')

bx, by, bw, bh = 1200, 470, 350, 300
spec = ["Làn rộng 300 mm, thân xếp ngang", "Dốc = góc trượt đo được − 3° (~3–6°)",
        "Chắn hông hở ~5 mm mỗi bên", "Thanh chặn trên cách đỉnh thân ~10 mm",
        "Làn đầy ≈ 28 con (thân dày 50 mm)", "Chỉ chạy tốt khi làn gần đầy",
        "Đẩy nặng / giật / xước → dán PE"]
ann.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="10" fill="#ffffff" stroke="#d1d5db"/>'
           f'<text x="{bx+16}" y="{by+32}" font-size="17" font-weight="700">Thông số gợi ý (làn đẩy, inox)</text>')
for i, t in enumerate(spec):
    ann.append(f'<text x="{bx+16}" y="{by+66+i*33}" font-size="14.5" fill="#1f2937">• {t}</text>')
ann3d = "\n".join(ann)


# ---------------- Hình chiếu cạnh làn A ----------------
def side_panel(x0, y0):
    s2 = 0.335
    W = L * s2
    lx = x0 + 70
    ZMIN, ZMAX = 790.0, 1140.0
    top = y0 + 60

    def X(x):
        return lx + x * s2

    def Y(z):
        return top + (ZMAX - z) * s2

    def SP(x, w):  # điểm trên làn A theo (x dọc, w vuông góc mặt tấm)
        p = surf("A", x, 0, w)
        return X(p[0]), Y(p[2])

    g = [f'<text x="{x0}" y="{y0}" font-size="19" font-weight="700">Hình chiếu cạnh – làn A (dốc ~5°)</text>']
    g.append(f'<rect x="{lx-14}" y="{Y(1050):.1f}" width="{W+28:.1f}" height="{200*s2:.1f}" fill="#dcfce7"/>')
    for xx in (0.0, L):
        g.append(f'<line x1="{X(xx):.1f}" y1="{Y(ZMIN):.1f}" x2="{X(xx):.1f}" y2="{Y(1110):.1f}" '
                 f'stroke="#9ca3af" stroke-width="5"/>'
                 f'<path d="M{X(xx)-10:.1f},{Y(ZMIN)-2:.1f} l5,-5 l5,9 l5,-9 l5,5" fill="none" stroke="#6b7280" stroke-width="1.5"/>')
    # tấm inox
    (ax, ay), (bx_, by_) = SP(20, -1.5), SP(L - 20, -1.5)
    g.append(f'<line x1="{ax:.1f}" y1="{ay:.1f}" x2="{bx_:.1f}" y2="{by_:.1f}" stroke="#8b95a1" stroke-width="4"/>')
    # thân
    for i in range(27):
        xa = FRONT_A - (i + 1) * PITCH
        pts = [SP(xa, 0), SP(xa + PITCH, 0), SP(xa + PITCH, BODY_H), SP(xa, BODY_H)]
        g.append('<polygon points="' + " ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in pts) +
                 '" fill="#cfd6de" stroke="#374151" stroke-width="0.8"/>')
    # thanh chặn trên
    (rx0, ry0), (rx1, ry1) = SP(60, 86), SP(L - 60, 86)
    g.append(f'<line x1="{rx0:.1f}" y1="{ry0:.1f}" x2="{rx1:.1f}" y2="{ry1:.1f}" stroke="#475569" stroke-width="4"/>')
    # chặn + đệm
    pts = [SP(1462, 0), SP(1472, 0), SP(1472, 95), SP(1462, 95)]
    g.append('<polygon points="' + " ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in pts) + '" fill="#374151"/>')
    pts = [SP(1448, 20), SP(1462, 20), SP(1462, 60), SP(1448, 60)]
    g.append('<polygon points="' + " ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in pts) + '" fill="#f59e0b"/>')
    # mũi tên đẩy
    (px0, py0), (px1, py1) = SP(-190, 45), SP(TAIL_A - 6, 45)
    g.append(arrow2d(px0, py0, px1, py1, "#111827", 3, 12))
    g.append(f'<text x="{px0+2:.1f}" y="{py0-10:.1f}" font-size="14" font-weight="700">Đẩy</text>')
    # vạch MIN
    xm = FRONT_A - 6 * PITCH
    (mx0, my0), (mx1, my1) = SP(xm, -14), SP(xm, 110)
    g.append(f'<line x1="{mx0:.1f}" y1="{my0:.1f}" x2="{mx1:.1f}" y2="{my1:.1f}" stroke="#dc2626" stroke-width="3"/>'
             f'<text x="{mx1:.1f}" y="{my1-6:.1f}" text-anchor="middle" font-size="13" font-weight="700" fill="#dc2626">MIN</text>')
    (Mx0, My0), (Mx1, My1) = SP(20, -14), SP(20, 110)
    g.append(f'<text x="{Mx1+4:.1f}" y="{My1-6:.1f}" font-size="13" font-weight="700" fill="#15803d">MAX = đầy</text>')
    # cao độ
    za, zb = zs("A", 0), zs("A", L)
    g.append(f'<text x="{X(0)-8:.1f}" y="{Y(za)+26:.1f}" text-anchor="end" font-size="14" font-weight="700" fill="{BLUE}">{za:.0f}</text>'
             f'<text x="{X(L)+8:.1f}" y="{Y(zb)+5:.1f}" font-size="14" font-weight="700" fill="{BLUE}">{zb:.0f}</text>'
             f'<text x="{X(L)+8:.1f}" y="{Y(zb)+24:.1f}" font-size="13" font-weight="700">Δ ≈ {DROP/10:.0f} cm</text>')
    yl = Y(ZMIN) + 22
    g.append(f'<text x="{X(0):.1f}" y="{yl:.1f}" font-size="13" fill="#374151" text-anchor="middle">Đầu 1 (vào)</text>'
             f'<text x="{X(L):.1f}" y="{yl:.1f}" font-size="13" fill="#374151" text-anchor="middle">Đầu 2 (ra)</text>'
             f'<rect x="{x0+150}" y="{yl-12:.1f}" width="20" height="12" fill="#dcfce7" stroke="#86efac"/>'
             f'<text x="{x0+176}" y="{yl:.1f}" font-size="12.5" fill="#374151">vùng thao tác tốt ~850–1050 mm</text>')
    notes = ["• Làn đầy ≈ 28 con → lực đẩy thật là đẩy cả 28 con",
             "• Đuôi hàng lùi tới vạch MIN → báo trạm trước",
             "• Làn vơi: dùng gậy đẩy (~1 m, đầu bọc nhựa) đẩy con mới tới nối hàng"]
    for i, n in enumerate(notes):
        g.append(f'<text x="{x0}" y="{yl+30+i*20:.1f}" font-size="14" fill="#1f2937">{n}</text>')
    return "\n".join(g)


# ---------------- Mặt cắt ngang làn ----------------
def section_panel(x0, y0):
    s3 = 1.18
    g = [f'<text x="{x0}" y="{y0}" font-size="19" font-weight="700">Mặt cắt ngang 1 làn</text>']
    ox = x0 + 40
    base = y0 + 175   # mặt tấm inox

    def X(v):
        return ox + v * s3

    def Y(w):
        return base - w * s3

    # ống đỡ
    for v in (90, 210):
        g.append(f'<circle cx="{X(v):.1f}" cy="{Y(-3-14):.1f}" r="{14*s3:.1f}" fill="#4b5563" stroke="#1f2937"/>')
    # tấm inox
    g.append(f'<rect x="{X(0):.1f}" y="{Y(0):.1f}" width="{300*s3:.1f}" height="{3*s3+1:.1f}" fill="#b6bec7" stroke="#6b7280"/>')
    # gờ trước, chắn di động, chắn cố định
    g.append(f'<rect x="{X(2):.1f}" y="{Y(25):.1f}" width="{6*s3:.1f}" height="{25*s3:.1f}" fill="#9aa3ad" stroke="#374151"/>')
    g.append(f'<rect x="{X(34):.1f}" y="{Y(45):.1f}" width="{6*s3:.1f}" height="{45*s3:.1f}" fill="#64748b" stroke="#1f2937"/>')
    g.append(f'<rect x="{X(290):.1f}" y="{Y(45):.1f}" width="{6*s3:.1f}" height="{45*s3:.1f}" fill="#64748b" stroke="#1f2937"/>')
    # pát có rãnh + núm
    g.append(f'<rect x="{X(2):.1f}" y="{Y(49):.1f}" width="{38*s3:.1f}" height="{4*s3:.1f}" fill="#94a3b8" stroke="#374151"/>'
             f'<rect x="{X(10):.1f}" y="{Y(49)+0.5:.1f}" width="{18*s3:.1f}" height="{4*s3-1:.1f}" rx="2" fill="#e5e7eb"/>'
             f'<rect x="{X(16)-5:.1f}" y="{Y(49)-14:.1f}" width="10" height="14" rx="2" fill="#111827" stroke="#f59e0b"/>')
    # thân
    g.append(f'<rect x="{X(45):.1f}" y="{Y(70):.1f}" width="{240*s3:.1f}" height="{70*s3:.1f}" rx="4" fill="#cfd6de" stroke="#374151"/>'
             f'<text x="{X(165):.1f}" y="{Y(35)+5:.1f}" text-anchor="middle" font-size="13">thân xếp ngang (dài 240)</text>')
    # thanh chặn trên + tay đỡ
    g.append(f'<path d="M{X(293):.1f},{Y(45):.1f} L{X(293):.1f},{Y(86):.1f} L{X(165):.1f},{Y(86):.1f}" fill="none" stroke="#475569" stroke-width="{10*s3:.1f}" stroke-linejoin="round"/>'
             f'<circle cx="{X(165):.1f}" cy="{Y(86):.1f}" r="{6*s3+1:.1f}" fill="#475569" stroke="#1f2937"/>')
    # kích thước nhỏ
    g.append(f'<line x1="{X(130):.1f}" y1="{Y(70):.1f}" x2="{X(130):.1f}" y2="{Y(80):.1f}" stroke="#dc2626" stroke-width="1.5"/>'
             f'<text x="{X(120):.1f}" y="{Y(80)-4:.1f}" text-anchor="end" font-size="12.5" fill="#dc2626" font-weight="700">~10 mm</text>')
    for v, anc, dx in ((42.5, "middle", 0), (287.5, "middle", 0)):
        g.append(f'<line x1="{X(v):.1f}" y1="{Y(58):.1f}" x2="{X(v):.1f}" y2="{Y(10):.1f}" stroke="#dc2626" stroke-width="1" stroke-dasharray="3 2"/>')
    g.append(f'<text x="{X(42.5):.1f}" y="{Y(-42):.1f}" text-anchor="middle" font-size="12.5" fill="#dc2626" font-weight="700">hở ~5</text>'
             f'<text x="{X(287.5):.1f}" y="{Y(-42):.1f}" text-anchor="middle" font-size="12.5" fill="#dc2626" font-weight="700">hở ~5</text>')
    # mũi tên chỉnh
    g.append(arrow2d(X(37), Y(105), X(5), Y(105), "#111827", 1.8, 9) + arrow2d(X(5), Y(105), X(60), Y(105), "#111827", 1.8, 9))
    g.append(f'<text x="{X(0):.1f}" y="{Y(105)-10:.1f}" font-size="12.5">chỉnh theo model</text>')
    # nhãn
    lab = [(X(300) + 12, Y(45) + 4, "Chắn hông cố định"), (X(300) + 12, Y(86) + 4, "Thanh chặn trên"),
           (X(300) + 12, Y(0) + 8, "Tấm inox"), (X(300) + 12, Y(-17) + 16, "Ống đỡ Ø28")]
    for tx, ty, t in lab:
        g.append(f'<text x="{tx:.1f}" y="{ty:.1f}" font-size="13" fill="#1f2937">{t}</text>')
    g.append(f'<text x="{X(0):.1f}" y="{Y(-60):.1f}" font-size="13" fill="#1f2937">Bên trái: chắn hông di động – pát có rãnh + núm khoá</text>')
    # kích thước 300
    yd = Y(-76)
    g.append(f'<line x1="{X(0):.1f}" y1="{yd:.1f}" x2="{X(300):.1f}" y2="{yd:.1f}" stroke="#374151" '
             f'marker-start="url(#arr)" marker-end="url(#arr)"/>'
             f'<text x="{X(150):.1f}" y="{yd+18:.1f}" text-anchor="middle" font-size="13.5" font-weight="700">300</text>')
    return "\n".join(g)


# ---------------- Test góc trượt ----------------
def test_panel(x0, y0):
    g = [f'<text x="{x0}" y="{y0}" font-size="19" font-weight="700">Test trước khi chạy</text>']
    hx, hy = x0 + 20, y0 + 120
    a = math.radians(22)
    ln = 200
    ex, ey = hx + ln * math.cos(a), hy - ln * math.sin(a)
    g.append(f'<line x1="{hx}" y1="{hy}" x2="{hx+ln+20}" y2="{hy}" stroke="#9ca3af" stroke-width="2"/>'
             f'<line x1="{hx}" y1="{hy}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="#8b95a1" stroke-width="5"/>'
             f'<circle cx="{hx}" cy="{hy}" r="5" fill="#374151"/>')
    # thân trên tấm
    bx0 = 95
    c, s = math.cos(a), math.sin(a)
    pts = [(bx0, 0), (bx0 + 34, 0), (bx0 + 34, 26), (bx0, 26)]
    poly = " ".join(f"{hx + u*c + v*s:.1f},{hy - u*s + v*(-c) - 3:.1f}" for u, v in pts)
    g.append(f'<polygon points="{poly}" fill="#cfd6de" stroke="#374151"/>')
    # cung góc
    r = 60
    g.append(f'<path d="M{hx+r},{hy} A{r},{r} 0 0 0 {hx + r*c:.1f},{hy - r*s:.1f}" fill="none" stroke="#dc2626" stroke-width="2"/>'
             f'<text x="{hx+r+6}" y="{hy-8}" font-size="15" font-weight="700" fill="#dc2626">α</text>')
    g.append(arrow2d(ex + 8, ey + 40, ex + 8, ey - 6, "#111827", 2, 9) +
             f'<text x="{ex+16:.1f}" y="{ey+24:.1f}" font-size="12.5">nâng dần</text>')
    steps = ["① Nâng tấm tới khi thân bắt đầu trượt", "    → α = góc trượt (đo khô + dính dầu)",
             "② Dốc làn = α nhỏ nhất − 3°",
             "③ Chạy thử với làn ĐẦY (~28 con):", "    đẩy 1 tay nhẹ, không giật, không bật",
             "④ Không đạt → dán tấm PE lên inox"]
    for i, t in enumerate(steps):
        g.append(f'<text x="{x0}" y="{hy+40+i*21}" font-size="14" fill="#1f2937" xml:space="preserve">{t}</text>')
    return "\n".join(g)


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
<text x="40" y="52" font-size="30" font-weight="800" fill="#111827">Làn FIFO đẩy tay trên tấm inox – 2 làn ngược chiều, dài 1,5 m</text>
<text x="40" y="82" font-size="16" fill="#4b5563">Thân xếp ngang, con sau đẩy con trước. Dốc nhỏ nên hàng không tự trôi; chắn hông chỉnh theo model, thanh chặn trên giữ thân không bật lên.</text>
<rect x="30" y="96" width="1540" height="708" rx="14" fill="#f8fafc" stroke="#e5e7eb"/>
{scene3d}
{ann3d}
<line x1="30" y1="815" x2="1570" y2="815" stroke="#e5e7eb" stroke-width="2"/>
{side_panel(40, 850)}
<line x1="660" y1="830" x2="660" y2="1190" stroke="#e5e7eb" stroke-width="2"/>
{section_panel(680, 850)}
<line x1="1215" y1="830" x2="1215" y2="1190" stroke="#e5e7eb" stroke-width="2"/>
{test_panel(1235, 850)}
<text x="40" y="1228" font-size="13.5" fill="#6b7280">Giả định để vẽ: thân door closer ~240×50×70 mm xếp ngang, mặt tấm ở giữa làn cao 950 mm, dốc 5°. Số liệu chỉ để tham khảo – chỉnh theo hàng và layout thực tế.</text>
</svg>'''

with open(OUT, "w", encoding="utf-8") as f:
    f.write(svg)
print("ok", len(items))
