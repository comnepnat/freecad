import sys
OUT = sys.argv[1]
BLUE, RED, GREEN = "#1d4ed8", "#b91c1c", "#15803d"

def arrowdefs():
    return ('<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
            'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#111827"/></marker></defs>')

def section(ox, base, rails, tray=False):
    s = 1.25
    X = lambda v: ox + v * s
    Y = lambda w: base - w * s
    g = []
    # ống đỡ dưới thanh
    for v in (60, 240):
        g.append(f'<circle cx="{X(v):.1f}" cy="{Y(-40):.1f}" r="{14*s:.1f}" fill="#4b5563"/>')
    g.append(f'<rect x="{X(0):.1f}" y="{Y(-24):.1f}" width="{300*s:.1f}" height="{6*s:.1f}" fill="#9ca3af"/>')
    for a in rails:   # thanh P80: khung nhôm cao 24, con lăn Ø20
        g.append(f'<rect x="{X(a):.1f}" y="{Y(0):.1f}" width="{80*s:.1f}" height="{24*s:.1f}" fill="#cbd5e1" stroke="#475569"/>'
                 f'<rect x="{X(a+6):.1f}" y="{Y(4):.1f}" width="{68*s:.1f}" height="{8*s:.1f}" rx="4" fill="#64748b"/>'
                 f'<text x="{X(a+40):.1f}" y="{Y(-10):.1f}" text-anchor="middle" font-size="11" fill="#1f2937">P80</text>')
    lift = 0
    if tray:
        g.append(f'<rect x="{X(30):.1f}" y="{Y(16):.1f}" width="{250*s:.1f}" height="{16*s:.1f}" fill="#93c5fd" stroke="#1e40af"/>'
                 f'<rect x="{X(30):.1f}" y="{Y(40):.1f}" width="{6*s:.1f}" height="{40*s:.1f}" fill="#93c5fd" stroke="#1e40af"/>'
                 f'<rect x="{X(274):.1f}" y="{Y(40):.1f}" width="{6*s:.1f}" height="{40*s:.1f}" fill="#93c5fd" stroke="#1e40af"/>')
        lift = 4
    # chắn hông
    g.append(f'<rect x="{X(-8):.1f}" y="{Y(60):.1f}" width="{6*s:.1f}" height="{84*s:.1f}" fill="#475569"/>'
             f'<rect x="{X(302):.1f}" y="{Y(60):.1f}" width="{6*s:.1f}" height="{84*s:.1f}" fill="#475569"/>')
    # thân dài 240 + thân ngắn 180 (nét đứt)
    b0 = 36 if tray else 45
    g.append(f'<rect x="{X(b0):.1f}" y="{Y(70+lift):.1f}" width="{240*s:.1f}" height="{70*s:.1f}" rx="4" fill="#cfd6de" stroke="#374151"/>'
             f'<text x="{X(b0+120):.1f}" y="{Y(35+lift)+5:.1f}" text-anchor="middle" font-size="12.5">thân dài 240</text>')
    if not tray:
        g.append(f'<rect x="{X(285-180):.1f}" y="{Y(70)-0:.1f}" width="{180*s:.1f}" height="{70*s:.1f}" rx="4" fill="none" stroke="{RED}" stroke-dasharray="6 4" stroke-width="1.6"/>'
                 f'<text x="{X(285-180)+4:.1f}" y="{Y(70)-6:.1f}" font-size="11.5" fill="{RED}">model ngắn ~180 (ví dụ)</text>')
    g.append(f'<line x1="{X(0):.1f}" y1="{Y(-62):.1f}" x2="{X(300):.1f}" y2="{Y(-62):.1f}" stroke="#374151" marker-start="url(#arr)" marker-end="url(#arr)"/>'
             f'<text x="{X(150):.1f}" y="{Y(-62)+16:.1f}" text-anchor="middle" font-size="12.5" font-weight="700">làn 300</text>')
    return "\n".join(g)

def topview(ox, oy, rails, tray=False):
    s = 0.78
    X = lambda u: ox + u * s       # dọc làn
    Y = lambda v: oy + v * s       # ngang làn
    g = [f'<rect x="{X(0):.1f}" y="{Y(0):.1f}" width="{520*s:.1f}" height="{300*s:.1f}" fill="#f1f5f9" stroke="#94a3b8"/>']
    for a in rails:
        g.append(f'<rect x="{X(0):.1f}" y="{Y(a):.1f}" width="{520*s:.1f}" height="{80*s:.1f}" fill="#cbd5e1" stroke="#475569"/>')
        u = 6
        while u < 520:
            g.append(f'<line x1="{X(u):.1f}" y1="{Y(a+6):.1f}" x2="{X(u):.1f}" y2="{Y(a+74):.1f}" stroke="#475569" stroke-width="{18*s:.1f}" stroke-opacity="0.35"/>')
            u += 25
    if tray:
        for i in range(2):
            u0 = 20 + i * 210
            g.append(f'<rect x="{X(u0):.1f}" y="{Y(30):.1f}" width="{200*s:.1f}" height="{250*s:.1f}" fill="#bfdbfe" fill-opacity="0.75" stroke="#1e40af"/>')
            for j in range(3):
                g.append(f'<rect x="{X(u0+20+j*58):.1f}" y="{Y(36):.1f}" width="{50*s:.1f}" height="{240*s:.1f}" fill="#cfd6de" stroke="#374151"/>')
    else:
        for i in range(9):
            g.append(f'<rect x="{X(20+i*52):.1f}" y="{Y(45):.1f}" width="{50*s:.1f}" height="{240*s:.1f}" fill="#cfd6de" stroke="#374151"/>')
    g.append(f'<line x1="{X(150):.1f}" y1="{Y(300)+22:.1f}" x2="{X(370):.1f}" y2="{Y(300)+22:.1f}" stroke="#111827" stroke-width="2" marker-end="url(#arr)"/>'
             f'<text x="{X(380):.1f}" y="{Y(300)+27:.1f}" font-size="12.5">hướng chảy</text>')
    return "\n".join(g)

opts = [
    ("PA1 – 2 thanh P80", "NÊN THỬ TRƯỚC", GREEN, [80, 205], False,
     ["• Rẻ nhất, 2 thanh/làn", "• Đặt 2 thanh sao cho model ngắn nhất", "  vẫn nằm trên cả 2 thanh",
      "• Hợp khi các model chênh dài ít"]),
    ("PA2 – 3 thanh P80", "MỌI MODEL", BLUE, [0, 110, 220], False,
     ["• Phủ gần kín làn 300", "• Model ngắn, dài đều có ≥ 2 thanh đỡ", "• Tốn thêm 1 thanh/làn",
      "• Hợp khi model chênh dài nhiều"]),
    ("PA3 – 2 thanh P80 + khay", "KHI BƯỚC THƯA / THÂN ĐÃ SƠN", "#7c3aed", [40, 190], True,
     ["• Thân xếp ngang trong khay dài ~200", "• Khay luôn đè ≥ 3 con lăn → không chúi",
      "• Bảo vệ mặt sơn, không cần chặn trên", "• Tốn khay, phải hồi khay về"]),
]
parts = []
for i, (t, badge, col, rails, tray, notes) in enumerate(opts):
    x0 = 30 + i * 520
    parts.append(f'<rect x="{x0}" y="100" width="500" height="900" rx="14" fill="#ffffff" stroke="#e5e7eb"/>'
                 f'<text x="{x0+20}" y="140" font-size="22" font-weight="800">{t}</text>'
                 f'<rect x="{x0+20}" y="154" width="{len(badge)*8.6+24:.0f}" height="26" rx="13" fill="{col}"/>'
                 f'<text x="{x0+32}" y="172" font-size="13.5" font-weight="700" fill="#fff">{badge}</text>'
                 f'<text x="{x0+20}" y="215" font-size="15" font-weight="700" fill="#374151">Mặt cắt ngang làn</text>')
    parts.append(section(x0 + 62, 380, rails, tray))
    parts.append(f'<text x="{x0+20}" y="500" font-size="15" font-weight="700" fill="#374151">Nhìn từ trên (1 đoạn ~0,5 m)</text>')
    parts.append(topview(x0 + 47, 520, rails, tray))
    for j, n in enumerate(notes):
        parts.append(f'<text x="{x0+20}" y="{850+j*24}" font-size="15" fill="#1f2937" xml:space="preserve">{n}</text>')

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1140" viewBox="0 0 1600 1140" font-family="Inter, DejaVu Sans, sans-serif">
{arrowdefs()}<rect width="100%" height="100%" fill="#f8fafc"/>
<text x="30" y="52" font-size="30" font-weight="800">Làn 300 mm dùng thanh con lăn P80 (bản rộng 80) – 3 phương án</text>
<text x="30" y="82" font-size="16" fill="#4b5563">Thân door closer xếp ngang. Con lăn rất trơn → làn thành trôi tự do: dốc chỉ ~1–3° (thử với hàng thật), đầu ra giữ chặn + đệm.</text>
{"".join(parts)}
<rect x="30" y="1015" width="1540" height="100" rx="12" fill="#fef2f2" stroke="#fecaca"/>
<text x="50" y="1048" font-size="17" font-weight="800" fill="{RED}">Kiểm tra trước khi mua: bước con lăn của P80</text>
<text x="50" y="1074" font-size="15" fill="#1f2937">Thân xếp ngang chỉ dày ~50 mm dọc làn → cần ≥ 2 con lăn dưới mỗi thân, tức bước con lăn ≤ ~25 mm (PA1, PA2).</text>
<text x="50" y="1098" font-size="15" fill="#1f2937">Bước thưa hơn thì thân chúi vào khe giữa 2 con lăn → dùng PA3 (khay). Giả định để vẽ: thân ~240×50×70, model ngắn ~180 mm, bước con lăn 25 mm.</text>
</svg>'''
open(OUT, "w", encoding="utf-8").write(svg)
