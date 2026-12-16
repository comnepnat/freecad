"""Giá inox nhiều làn, thân xếp dọc, đẩy tay, mặt inox nằm ngang. 12 con mỗi chiều."""
import math, sys
OUT = sys.argv[1]
L = 1500.0
H = 900.0
BL, BW, BH = 240.0, 50.0, 70.0
PIPE_D = 28.0
DEPTH = 290.0
WALL_T, LANE_W, WALL_H = 5.0, 60.0, 35.0
POST_TOP = 1000.0
LANES = []  # (name, y0, y1, dir)
for i, (nm, d) in enumerate((("A1", 1), ("A2", 1), ("B1", -1), ("B2", -1))):
    w0 = 12 + 65 * i
    LANES.append((nm, w0 + WALL_T, w0 + WALL_T + LANE_W, d))
WALLS = [12 + 65 * i for i in range(5)]

import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'helpers_part.py'), encoding='utf-8').read())
S = 0.55
OX, OY = 265.0, 752.0
CX, CY = 1.0*math.cos(math.radians(40)), 1.0*math.sin(math.radians(40))
D = (CX, -1.0, CY)
TH = 0.0

def box(x0, x1, y0, y1, z0, z1, color, stroke="#374151", bias=0.0, sw=0.8):
    add_box((x0, y0, z0), (1, 0, 0), (0, 1, 0), (0, 0, 1), (x1 - x0, y1 - y0, z1 - z0), color, stroke, bias, sw)

PIPE, PIPE_HL = "#4b5563", "#9ca3af"
# khung
for x in (0.0, L):
    for y in (0.0, DEPTH):
        add_pipe((x, y, 70), (x, y, POST_TOP), PIPE_D, PIPE, PIPE_HL)
        add_pipe((x, y, 10), (x, y, 70), 10, "#111827", cap="butt")
        add_pipe((x - 25, y, 8), (x + 25, y, 8), 16, "#111827", cap="butt")
        add_joint((x, y, POST_TOP), 34)
for y in (0.0, DEPTH):
    add_pipe((0, y, 220), (L, y, 220), PIPE_D, PIPE, PIPE_HL)
    add_joint((0, y, 220)); add_joint((L, y, 220))
for x in (0.0, L):
    add_pipe((x, 0, 220), (x, DEPTH, 220), PIPE_D, PIPE, PIPE_HL)
# đỡ tấm: 2 ống dọc + 3 thanh ngang
SUP = -400.0
for y in (0.0, DEPTH):
    add_pipe((0, y, H - 17), (L, y, H - 17), PIPE_D, PIPE, PIPE_HL, bias=SUP)
for x in (0.0, 750.0, L):
    add_pipe((x, 0, H - 45), (x, DEPTH, H - 45), PIPE_D, PIPE, PIPE_HL, bias=SUP)
    add_joint((x, 0, H - 45), bias=SUP + 6); add_joint((x, DEPTH, H - 45), bias=SUP + 6)
# tấm inox + vân xước
box(15, L - 15, 0, DEPTH, H - 3, H, "#d3d9df", stroke="#8b95a1", bias=-160)
for nm, y0, y1, d in LANES:
    for yy in (y0 + 15, y0 + 45):
        add_pipe((25, yy, H + 0.3), (L - 25, yy, H + 0.3), 1.4, "#eef2f5", cap="butt", chunk=60, bias=-159)
# vách ngăn (vách giữa A/B sơn màu)
for i, w in enumerate(WALLS):
    col = "#334155" if i == 2 else "#94a3b8"
    box(15, L - 15, w, w + WALL_T, H, H + WALL_H, col, bias=2)
BLUE, ORANGE = "#1d4ed8", "#c2410c"

def body(x0, y0):
    yb = y0 + (LANE_W - BW) / 2
    box(x0, x0 + BL, yb, yb + BW, H, H + BH, "#cfd6de", bias=5)
    box(x0 + 170, x0 + 200, yb + 10, yb + 40, H + BH, H + BH + 10, "#8b95a1", bias=7)

# chặn + đệm, nhãn số làn
for nm, y0, y1, d in LANES:
    if d > 0:
        box(L - 21, L - 15, y0, y1, H, H + 60, "#374151")
        box(L - 29, L - 21, y0 + 12, y1 - 12, H + 15, H + 50, "#f59e0b", stroke="#b45309", bias=3)
    else:
        box(15, 21, y0, y1, H, H + 60, "#374151")
        box(21, 29, y0 + 12, y1 - 12, H + 15, H + 50, "#f59e0b", stroke="#b45309", bias=3)
FA, FB = L - 29, 29.0
fills = {"A1": [FA - BL * (i + 1) for i in range(6)],
         "A2": [FA - BL * (i + 1) for i in range(3)],
         "B1": [FB + BL * (i + 1) for i in range(5)],
         "B2": [FB + BL * i for i in range(6)]}
for nm, y0, y1, d in LANES:
    for x0 in fills[nm]:
        body(x0, y0)

items.sort(key=lambda it: it[0])
scene = "\n".join(s for _, s in items)

def arrow2d(x0, y0, x1, y1, color, width=4, head=16):
    ang = math.atan2(y1 - y0, x1 - x0)
    a1 = (x1 - head * math.cos(ang - 0.45), y1 - head * math.sin(ang - 0.45))
    a2 = (x1 - head * math.cos(ang + 0.45), y1 - head * math.sin(ang + 0.45))
    return (f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1-0.6*head*math.cos(ang):.1f}" y2="{y1-0.6*head*math.sin(ang):.1f}" '
            f'stroke="{color}" stroke-width="{width}" stroke-linecap="round"/><polygon points="{x1:.1f},{y1:.1f} '
            f'{a1[0]:.1f},{a1[1]:.1f} {a2[0]:.1f},{a2[1]:.1f}" fill="{color}"/>')

def arrow3d(p0, p1, color, width=4, head=16):
    (x0, y0), (x1, y1) = P(p0), P(p1)
    return arrow2d(x0, y0, x1, y1, color, width, head)

ann = []
ycen = {nm: (y0 + y1) / 2 for nm, y0, y1, d in LANES}
ann.append(arrow3d((350, -50, H - 70), (1100, -50, H - 70), BLUE))
ann.append(arrow3d((1150, DEPTH + 40, H - 60), (400, DEPTH + 40, H - 60), ORANGE))
ann.append(arrow3d((-110, ycen["A2"], H + 35), (FA - 3 * BL - 8, ycen["A2"], H + 35), "#111827", 4, 15))
ann.append(arrow3d((FB + BL + 20, ycen["B1"], H + 110), (-170, ycen["B1"], H + 110), ORANGE, 3, 13))

callouts = {"L": [], "R": []}
def co(side, p, text, color="#111827", bold=False):
    x, y = P(p); callouts[side].append([y, x, text, color, bold])

co("L", (-150, ycen["B1"], H + 110), "B1: móc kéo con kế ra", ORANGE, True)
co("L", (-100, ycen["A2"], H + 35), "A2: bỏ vào + đẩy sát đầu ra", "#111827", True)
co("L", (600, -50, H - 70), "Làn A1, A2: Đầu 1 → Đầu 2", BLUE, True)
co("L", (300, 2, H - 1), "Tấm inox nằm ngang (0°)")
co("L", (0, 0, 520), "Ống thép bọc nhựa Ø28")
co("L", (0, 0, 20), "Chân tăng chỉnh")
co("R", (900, DEPTH + 40, H - 60), "Làn B1, B2: Đầu 2 → Đầu 1", ORANGE, True)
co("R", (1300, WALLS[2] + 2, H + WALL_H), "Vách giữa: tách nhóm A / nhóm B")
co("R", (1250, WALLS[1] + 2, H + WALL_H), "Vách ngăn cao ~35, làn rộng 60")
co("R", (L - 18, ycen["A1"], H + 50), "Chặn đầu ra làn A + đệm")
co("R", (1100, ycen["A1"], H + BH), "Thân xếp dọc, 6 con / làn")

TX = {"L": 245.0, "R": 1245.0}
for side, lst in callouts.items():
    lst.sort(key=lambda c: c[0]); prev = -1e9
    for c in lst:
        ty = max(c[0], prev + 33); prev = ty
        y, x, text, color, bold = c
        tx = TX[side]; anchor = "end" if side == "L" else "start"
        kx = tx + (6 if side == "L" else -6)
        ann.append(f'<polyline points="{x:.1f},{y:.1f} {kx:.1f},{ty:.1f} {tx:.1f},{ty:.1f}" fill="none" stroke="#6b7280"/>'
                   f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.8" fill="#111827"/>'
                   f'<text x="{tx+(-4 if side=="L" else 4):.1f}" y="{ty+5:.1f}" text-anchor="{anchor}" font-size="15" '
                   f'font-weight="{"700" if bold else "400"}" fill="{color}">{text}</text>')
d0, d1 = P((0, -45, 0)), P((L, -45, 0))
mx, my = (d0[0] + d1[0]) / 2, (d0[1] + d1[1]) / 2
ann.append(f'<line x1="{d0[0]:.1f}" y1="{d0[1]:.1f}" x2="{d1[0]:.1f}" y2="{d1[1]:.1f}" stroke="#374151" stroke-width="1.3" '
           f'marker-start="url(#arr)" marker-end="url(#arr)"/><text x="{mx:.1f}" y="{my+20:.1f}" text-anchor="middle" '
           f'font-size="15" font-weight="600">Dài 1500 · sâu ~290 · mặt inox cao ~900 mm</text>')
for x, name in ((0.0, "ĐẦU 1"), (L, "ĐẦU 2")):
    px, py = P((x, -45, 0))
    ann.append(f'<text x="{px:.1f}" y="{py+24:.1f}" text-anchor="middle" font-size="17" font-weight="800">{name}</text>')

# ---------- nhìn từ trên ----------
def top_panel(x0, y0):
    s = 0.40
    ox, oy = x0 + 45, y0 + 50
    X = lambda u: ox + u * s
    Y = lambda v: oy + v * s * 1.3   # kéo giãn chiều sâu cho dễ nhìn (ghi chú trong hình)
    g = [f'<text x="{x0}" y="{y0}" font-size="19" font-weight="700">Nhìn từ trên – thứ tự FIFO theo làn</text>',
         f'<rect x="{X(15):.1f}" y="{Y(0):.1f}" width="{(L-30)*s:.1f}" height="{DEPTH*s*1.3:.1f}" fill="#e5e9ee" stroke="#8b95a1"/>']
    for i, w in enumerate(WALLS):
        g.append(f'<rect x="{X(15):.1f}" y="{Y(w):.1f}" width="{(L-30)*s:.1f}" height="{WALL_T*s*1.3:.1f}" fill="{"#334155" if i==2 else "#94a3b8"}"/>')
    for nm, ya, yb, d in LANES:
        yb0 = ya + 5
        for k, x0b in enumerate(sorted(fills[nm], reverse=(d > 0))):
            g.append(f'<rect x="{X(x0b):.1f}" y="{Y(yb0):.1f}" width="{BL*s:.1f}" height="{BW*s*1.3:.1f}" fill="#cfd6de" stroke="#374151"/>'
                     f'<text x="{X(x0b+BL/2):.1f}" y="{Y(yb0+BW/2)+4:.1f}" text-anchor="middle" font-size="11" fill="#1f2937">{k+1}</text>')
        col = BLUE if d > 0 else ORANGE
        xs = X(L + 12) if d > 0 else X(-12)
        g.append(f'<text x="{xs:.1f}" y="{Y((ya+yb)/2)+5:.1f}" text-anchor="{"start" if d>0 else "end"}" font-size="13" font-weight="800" fill="{col}">{nm}</text>')
        xstop = X(L - 21) if d > 0 else X(15)
        g.append(f'<rect x="{xstop:.1f}" y="{Y(ya):.1f}" width="{6*s+1:.1f}" height="{LANE_W*s*1.3:.1f}" fill="#374151"/>')
    yb = Y(DEPTH) + 26
    g.append(arrow2d(X(300), yb, X(700), yb, BLUE, 2.5, 11) + f'<text x="{X(720):.1f}" y="{yb+5:.1f}" font-size="13" fill="{BLUE}">A ra ở Đầu 2</text>')
    g.append(arrow2d(X(1200), yb + 22, X(800), yb + 22, ORANGE, 2.5, 11) + f'<text x="{X(780):.1f}" y="{yb+27:.1f}" text-anchor="end" font-size="13" fill="{ORANGE}">B ra ở Đầu 1</text>')
    notes = ["• Số 1 = con ra trước. Lấy hết làn này mới sang làn kia (A1 → A2 → A1…)",
             "• Làn vừa lấy hết thì trạm trước làm đầy lại; mỗi lần bỏ vào đẩy sát chặn",
             "(Chiều sâu trong hình được giãn ra cho dễ nhìn)"]
    for i, n in enumerate(notes):
        g.append(f'<text x="{x0}" y="{yb+52+i*20:.1f}" font-size="{12.5 if i==2 else 14}" fill="{"#6b7280" if i==2 else "#1f2937"}" xml:space="preserve">{n}</text>')
    return "\n".join(g)

def section_panel(x0, y0):
    s = 1.12
    ox, base = x0 + 20, y0 + 165
    X = lambda v: ox + v * s
    Y = lambda w: base - w * s
    g = [f'<text x="{x0}" y="{y0}" font-size="19" font-weight="700">Mặt cắt ngang giá</text>']
    for v in (0, DEPTH):
        g.append(f'<circle cx="{X(v):.1f}" cy="{Y(-17):.1f}" r="{14*s:.1f}" fill="#4b5563"/>')
    g.append(f'<rect x="{X(0):.1f}" y="{Y(0):.1f}" width="{DEPTH*s:.1f}" height="{3*s+1:.1f}" fill="#b6bec7" stroke="#6b7280"/>')
    for i, w in enumerate(WALLS):
        g.append(f'<rect x="{X(w):.1f}" y="{Y(WALL_H):.1f}" width="{WALL_T*s:.1f}" height="{WALL_H*s:.1f}" fill="{"#334155" if i==2 else "#94a3b8"}" stroke="#374151" stroke-width="0.6"/>')
    for nm, ya, yb, d in LANES:
        g.append(f'<rect x="{X(ya+5):.1f}" y="{Y(BH):.1f}" width="{BW*s:.1f}" height="{BH*s:.1f}" rx="3" fill="#cfd6de" stroke="#374151"/>'
                 f'<text x="{X((ya+yb)/2):.1f}" y="{Y(BH)-8:.1f}" text-anchor="middle" font-size="13" font-weight="800" fill="{BLUE if d>0 else ORANGE}">{nm}</text>')
    ya, yb = LANES[0][1], LANES[0][2]
    g.append(f'<line x1="{X(ya):.1f}" y1="{Y(-45):.1f}" x2="{X(yb):.1f}" y2="{Y(-45):.1f}" stroke="#dc2626" marker-start="url(#arr)" marker-end="url(#arr)"/>'
             f'<text x="{X((ya+yb)/2):.1f}" y="{Y(-45)+17:.1f}" text-anchor="middle" font-size="12.5" font-weight="700" fill="#dc2626">làn 60</text>'
             f'<text x="{X(ya+5)+BW*s/2:.1f}" y="{Y(BH/2)+4:.1f}" text-anchor="middle" font-size="11">50</text>')
    g.append(f'<line x1="{X(0):.1f}" y1="{Y(-75):.1f}" x2="{X(DEPTH):.1f}" y2="{Y(-75):.1f}" stroke="#374151" marker-start="url(#arr)" marker-end="url(#arr)"/>'
             f'<text x="{X(DEPTH/2):.1f}" y="{Y(-75)+17:.1f}" text-anchor="middle" font-size="13" font-weight="700">~290 (4 làn × bước 65)</text>')
    g.append(f'<text x="{X(DEPTH)+10:.1f}" y="{Y(WALL_H)+4:.1f}" font-size="12.5">vách cao 35</text>'
             f'<text x="{X(DEPTH)+22:.1f}" y="{Y(0)+2:.1f}" font-size="12.5">tấm inox</text>'
             f'<text x="{X(DEPTH)+22:.1f}" y="{Y(-17)+8:.1f}" font-size="12.5">ống Ø28</text>')
    g.append(f'<text x="{x0}" y="{Y(-75)+50:.1f}" font-size="14" fill="#1f2937">Vách: inox chấn chữ L bắt vít, hoặc thanh nhựa</text>'
             f'<text x="{x0}" y="{Y(-75)+70:.1f}" font-size="14" fill="#1f2937">Hở ~5 mm mỗi bên thân</text>')
    return "\n".join(g)

def spec_panel(x0, y0):
    g = [f'<text x="{x0}" y="{y0}" font-size="19" font-weight="700">Thông số gợi ý</text>']
    rows = ["4 làn × 6 con → 12 con mỗi chiều", "Làn rộng 60, vách cao ~35, bước 65",
            "Mặt inox nằm ngang (0°)", "Lực đẩy 1 làn đầy (~12 kg):",
            "  khoảng 5–7 kgf, đẩy 1 tay được", "Thân xếp dọc: không xoay,",
            "  không cần thanh chặn trên", "Móc kéo treo sẵn ở mỗi đầu ra",
            "Thử 1–2 ngày: xước đáy? giật?", "  → nếu có thì dán PE dải mỏng"]
    for i, t in enumerate(rows):
        g.append(f'<text x="{x0}" y="{y0+34+i*23}" font-size="14.5" fill="#1f2937" xml:space="preserve">{"• " if not t.startswith("  ") else ""}{t}</text>')
    return "\n".join(g)

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1250" viewBox="0 0 1600 1250" font-family="Inter, DejaVu Sans, sans-serif">
<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#111827"/></marker></defs>
<rect width="100%" height="100%" fill="#ffffff"/>
<text x="40" y="52" font-size="30" font-weight="800">Giá inox nhiều làn – thân xếp dọc, đẩy tay, 12 con mỗi chiều</text>
<text x="40" y="82" font-size="16" fill="#4b5563">1 tấm inox nằm ngang chia 4 làn: A1, A2 chạy sang Đầu 2; B1, B2 chạy về Đầu 1. Mỗi làn 6 con, đầu ra có chặn + đệm.</text>
<rect x="30" y="96" width="1540" height="708" rx="14" fill="#f8fafc" stroke="#e5e7eb"/>
{scene}
{"".join(ann)}
<line x1="30" y1="815" x2="1570" y2="815" stroke="#e5e7eb" stroke-width="2"/>
{top_panel(40, 850)}
<line x1="745" y1="830" x2="745" y2="1200" stroke="#e5e7eb" stroke-width="2"/>
{section_panel(765, 850)}
<line x1="1215" y1="830" x2="1215" y2="1200" stroke="#e5e7eb" stroke-width="2"/>
{spec_panel(1235, 850)}
<text x="40" y="1232" font-size="13.5" fill="#6b7280">Giả định để vẽ: thân door closer ~240×50×70 mm, ~2 kg. Số liệu chỉ để tham khảo – chỉnh theo hàng và layout thực tế.</text>
</svg>'''
open(OUT, "w", encoding="utf-8").write(svg)
print("ok", len(items))
