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


