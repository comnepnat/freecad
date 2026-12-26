"""Principle sketch of a crate separator (single-release escapement) for the exit of a body crate
FIFO lane (scripts/draw_body_fifo_layout.py): two blades on one rocker, one crate released at a time.

  python3 scripts/draw_body_fifo_separator.py out.svg
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draw_body_fifo_layout import CH, CL, CRATE, GREY, INK, KG, N, ORANGE, RED, SLOPE, Sheet

GAP = 60                      # crate 1 <-> crate 2, rim to rim
XA, XB = CL + GAP + 5, 2 * CL + GAP  # blade axes: in front of crate 2, between crates 2 and 3
UP, DOWN = 30, -10            # blade tip relative to the roller top
PIVOT = ((XA + XB) / 2, -150)
GREEN = "#1f7a3a"


def state(s, ox, oz, k, crates, a_up, title, lines, moving=()):
    X, Z = (lambda x: ox + x * k), (lambda z: oz - z * k)
    s.text(16, oz - 37, title, 4, bold=True)
    s.add(f'<g transform="rotate({-math.degrees(math.atan(SLOPE)):.3f} {X(0):.2f} {Z(0):.2f})">')
    s.rect(X(-45), Z(-12), 40 * k, 80 * k, ORANGE, "#8c3410", 0.2)  # front beam
    s.rect(X(-5), Z(-6), 1710 * k, 34 * k, "#d8dce1", GREY, 0.15)
    for j in range(28):
        s.circ(X(30 + 60 * j), Z(-14), 14 * k, "#fff", "#6b727b", 0.15)
    s.rect(X(-10), Z(20), 8 * k, 60 * k, INK, INK, 0.1)  # low exit stop with a roller on top
    s.circ(X(-6), Z(20), 9 * k, "#fff", INK, 0.35)
    for n, x in crates:
        hot = n in moving
        op = 0.55 if n == 1 else 0.3
        s.poly([(X(x + 11), Z(0)), (X(x + CL - 11), Z(0)), (X(x + CL - 6), Z(CH - 10)), (X(x + 6), Z(CH - 10))], CRATE, "#27548f", 0.25, f'fill-opacity="{op}"')
        s.rect(X(x), Z(CH), CL * k, 10 * k, CRATE, "#27548f", 0.25, 'fill-opacity="0.7"')
        s.rect(X(x + CL / 2 - 55), Z(128), 110 * k, 28 * k, "#fff", "#27548f", 0.15, 'rx="1.5"')
        s.text(X(x + CL / 2), Z(38), str(n), 5, "middle", "#17365f", True)
        if hot:
            s.arrow(X(x + CL / 2 + 120), Z(CH + 28), X(x + CL / 2 - 120), Z(CH + 28), GREEN, 0.8, 3)
    # rocker, guides, blades
    ha, hb = (UP, DOWN) if a_up else (DOWN, UP)
    px, pz = PIVOT
    la, lb = pz + ha - 10, pz + hb - 10
    slope = (lb - la) / (XB - XA)
    xe = -75  # the rocker runs on to the exit as the hand lever
    ze = la + slope * (xe - XA)
    s.line(X(xe), Z(ze), X(XB), Z(lb), "#444b54", 1.6)
    s.line(X(xe - 12), Z(ze), X(xe + 45), Z(ze + slope * 57), INK, 3, 'stroke-linecap="round"')
    s.text(X(xe + 75), Z(ze) + (6.5 if a_up else -3.5), "cần gạt", 3.2, "start")
    if not a_up:
        s.arrow(X(xe + 15), Z(ze + 100), X(xe + 15), Z(ze + 25), GREEN, 0.8, 2.6)
    xs, zs = XA + 95, la + slope * 95  # return spring, pulls blade A up
    pts = [(X(xs + (0 if i in (0, 9) else 9 * (-1) ** i)), Z(-40 + (zs + 40) * i / 9)) for i in range(10)]
    for p0, p1 in zip(pts[:-1], pts[1:]):
        s.line(*p0, *p1, "#5b626b", 0.35)
    s.text(X(xs + 18), Z(-80), "lò xo", 3, fill="#5b626b")
    for x, h, link, name in ((XA, ha, la, "A"), (XB, hb, lb, "B")):
        for d in (-1, 1):
            s.rect(X(x + d * 11 - 3), Z(-44), 6 * k, 42 * k, "#b9bfc7", "#5b626b", 0.15)  # guide
        col = RED if h == UP else GREEN
        s.rect(X(x - 5), Z(h), 10 * k, (h - link) * k, col, col, 0.1)
        s.circ(X(x), Z(link), 6 * k, "#fff", INK, 0.3)
        s.text(X(x + (-26 if name == "A" else 26)), Z(link) + (5 if name == "A" else 1.2), name, 4.2, "end" if name == "A" else "start", col, True)
    s.poly([(X(px), Z(pz)), (X(px - 16), Z(pz - 28)), (X(px + 16), Z(pz - 28))], "#444b54", "#444b54", 0.1)
    s.circ(X(px), Z(pz - 10), 7 * k, "#fff", INK, 0.35)
    s.add("</g>")
    y = oz - 29
    for ln in lines:
        s.text(303, y, ln, 3.3)
        y += 5.2
    return X, Z


def main(out):
    s, k = Sheet(), 1 / 7
    s.rect(7, 7, 406, 283, "none", INK, 0.5)
    s.text(16, 20, "CỮ TÁCH THÙNG Ở ĐẦU LẤY: NHẢ TỪNG THÙNG MỘT", 5.4, bold=True)
    s.text(16, 26.5, "Sơ đồ nguyên lý, nhìn từ hông. Hai lưỡi chặn A và B nối chung một đòn bập bênh: A lên thì B xuống và ngược lại.", 3.3)
    q = [(n, CL + GAP + (n - 2) * CL) for n in (2, 3, 4)]
    q = q[:2] + [(4, q[2][1])]
    ox = 30
    X, Z = state(s, ox, 74, k, [(1, 0)] + q[:2], True, "1. Bình thường: lấy thùng số 1", [
        "Lưỡi A (đỏ) giữ thùng 2 và cả hàng phía sau.",
        f"Thùng 1 đứng riêng, hở khoảng {GAP} mm,",
        "không bị đè. Nắm 2 tay nắm bên hông,",
        "nhấc hoặc kéo ra trước qua chặn thấp",
        "có con lăn.",
    ])
    s.dim_h(X(CL), X(CL + GAP), Z(CH) - 8, f"hở {GAP}", Z(CH) - 1)
    state(s, ox, 150, k, [(2, 175), (3, q[1][1] - 6)], False, "2. Gạt cần: chỉ thùng 2 được thả", [
        "B nhô lên giữ thùng 3 và cả hàng,",
        "đồng thời A tụt xuống.",
        "Một mình thùng 2 lăn vào vị trí lấy,",
        "nên va vào chặn rất nhẹ.",
        "Chỉ gạt khi vị trí lấy đã trống.",
        "Thùng 2 còn nằm trên A thì B chưa hạ được,",
        "không lo thả nhầm 2 thùng.",
    ], moving=(2,))
    state(s, ox, 226, k, [(2, 0), (3, CL + GAP), (4, 2 * CL + GAP)], True, "3. Buông cần: hàng tự dồn lên", [
        "Lò xo đưa A lên, B xuống.",
        "Thùng 3 và cả hàng tiến 1 bước,",
        "dừng ở A. Quay lại bước 1.",
    ], moving=(3, 4))
    push = (N - 1) * KG * SLOPE
    s.line(7, 262, 413, 262, INK, 0.3)
    s.text(16, 269, "Cần đo và thử trước khi làm", 3.6, bold=True)
    for i, t in enumerate((
            "Khe giữa 2 đáy thùng khi 2 miệng thùng chạm nhau: phải lọt lưỡi dày ~10 mm (trên model ~20 mm, chưa đo thùng thật).",
            f"Hai lưỡi phải trượt trong rãnh đứng, để lực đẩy của hàng (tĩnh tối đa ~{push:.0f} kgf, lúc dồn hàng còn thêm va đập) không tự mở cữ.",
            "Lưỡi và đòn nằm lọt giữa các ray. Làn dài thêm khoảng 50 mm so với layout hiện tại. Làm thử 1 đường rồi mới nhân ra 4 đường.")):
        s.text(16, 274.6 + 5 * i, "•  " + t, 3.2)
    with open(out, "w", encoding="utf-8") as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297" '
                'font-family="Inter, DejaVu Sans, sans-serif"><rect width="420" height="297" fill="#fff"/>\n'
                + "\n".join(s.o) + "\n</svg>\n")
    v = math.sqrt(2 * 9.81 * (SLOPE - 0.015) * (CL + GAP) / 1000)
    print("push kgf max/net", push, (N - 1) * KG * (SLOPE - 0.015), "v release", round(v, 2), "E", round(.5 * KG * v * v, 1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "docs/drawings/BODY-FIFO-cu-tach.svg")
