"""2D drawing (A3, 1:10) + safe-load sheet of FR-2200-1L-PR, and docs/FR-2200-1L-PR_tinh_tai.md.

Sheet 1: side / front / top hidden-line projections of the real assembly with dimensions,
cut list and parts. Sheet 2: load checks of lib/rack_loads.py (rails, support pipes, posts,
feet, stop impact, tipping) and the load test to do before use.

Usage:
  freecadcmd scripts/draw_pr_rack.py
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

sys._rack_draw_done = True  # import the helpers of draw_flow_rack without running it
import draw_flow_rack as dfr  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402

from typing import List, Tuple  # noqa: E402

from lib import rack_loads as rl  # noqa: E402
from lib.flow_rack_pr import FlowRackPRSpec, RackBuilderPR  # noqa: E402

DENSITY = {"pipe": 7.93e-6, "joint": 7.85e-6, "mount": 7.85e-6, "foot": 7.93e-6, "fastener": 7.85e-6,
           "cap": 1.2e-6}
CRATE_KG = 30.0  # reference crate mass for the load sheet
MONO = "DejaVu Sans Mono"
TEE_WARNING = ("HJ-1: kẹp thẳng vào ống Ø28.", "KHÔNG thay bằng HJ-10:", "khớp xoay, tuột trên cột.")


MASS_ROWS = (("pipe", "Ống inox Ø28×0.8"), ("joint", "Khớp HJ (thép)"), ("bush", "Bạc nhựa PJ-140A"),
             ("channel", "Máng Placon (thép)"), ("roller", "Con lăn (nhựa)"), ("axle", "Trục con lăn (thép)"),
             ("mount", "Đầu đỡ PM-4010A/BR"), ("foot", "Chân inox + bích ren"), ("fastener", "Bulông, đai ốc"),
             ("cap", "Nút bịt"), ("sheet", "Tấm inox (khay cắt đôi)"),
             ("trim", "Nẹp V nhôm"), ("liner", "Lót UHMW-PE"))
RHO = {"pipe": 7.93e-6, "joint": 7.85e-6, "bush": 1.2e-6, "channel": 7.85e-6, "roller": 1.4e-6, "axle": 7.85e-6,
       "mount": 7.85e-6, "foot": 7.93e-6, "fastener": 7.85e-6, "cap": 1.2e-6, "sheet": 7.93e-6,
       "trim": 2.7e-6, "liner": 0.94e-6}


def mass_table(comps) -> List[Tuple[str, float]]:
    """Mass of the rack (no crates / bodies) by kind: model volume x density."""
    kg = {k: 0.0 for k, _ in MASS_ROWS}
    for c in comps:
        g, lab = c["group"], c["label"]
        if g == "crate":
            continue
        if g == "track":
            k = "roller" if "Roller" in lab else ("axle" if "Axle" in lab else "channel")
        elif lab.startswith("PJ-140A"):
            k = "bush"
        else:
            k = g if g in kg else "joint"
        kg[k] += c["shape"].Volume * RHO[k]
    return [(name, kg[k]) for k, name in MASS_ROWS if kg[k] > 0.005]


def frame_mass(comps) -> float:
    return sum(v for _, v in mass_table(comps))


def draw_mass(sh, x0, yy, rows, extra):
    sh.text(x0, yy, "KHỐI LƯỢNG GIÁ (model × khối lượng riêng)", size=7, weight="bold")
    for name, kg in rows:
        yy -= 4.0
        sh.text(x0, yy, f"{name:24s}{kg:7.2f} kg", size=5.6, family=MONO)
    yy -= 4.6
    sh.text(x0, yy, f"{'Tổng giá (rỗng)':24s}{sum(v for _, v in rows):7.2f} kg", size=5.8, family=MONO, weight="bold")
    for lab, v in extra:
        yy -= 4.2
        sh.text(x0, yy, f"{lab:24s}{v:7.1f} kg", size=5.6, family=MONO)
    return yy


def mass_md(rows, extra) -> List[str]:
    L = ["## Khối lượng giá", "", "Tính từ thể tích model × khối lượng riêng (inox 7.93, thép 7.85, nhựa 1.2–1.4 g/cm³).", "",
         "| Vật tư | kg |", "|---|---:|"]
    L += [f"| {n} | {v:.2f} |" for n, v in rows]
    L += [f"| **Tổng giá (rỗng)** | **{sum(v for _, v in rows):.2f}** |"]
    L += [f"| {n} | {v:.1f} |" for n, v in extra]
    return L + [""]


def sheet_frame(sh, title, sub, scale="1:10"):
    ax = sh.ax
    ax.add_patch(plt.Rectangle((8, 8), 404, 281, fill=False, lw=0.8))
    tb = (300, 8)
    ax.add_patch(plt.Rectangle(tb, 112, 40, fill=False, lw=0.6))
    for yy in (13, 26):
        ax.plot([tb[0], tb[0] + 112], [tb[1] + yy, tb[1] + yy], lw=0.3, color="black")
    sh.text(tb[0] + 3, tb[1] + 33, title, size=9, weight="bold", va="center")
    sh.text(tb[0] + 3, tb[1] + 19.5, sub, size=5.6, va="center")
    sh.text(tb[0] + 3, tb[1] + 6.5, f"Đơn vị: mm    Tỉ lệ {scale} (A3)    Cao độ tính từ sàn", size=5.8, va="center")


def sheet_drawing(s, b, comps):
    frame = [c["shape"] for c in comps if c["group"] in ("pipe", "joint", "mount", "track", "foot", "cap")]
    crates = [c["shape"] for c in comps if c["group"] == "crate"]
    sh = dfr.Sheet()
    origins = {"side": (48.0, 150.0), "front": (345.0, 150.0), "top": (48.0, 80.0)}
    for name, (d, f) in dfr.VIEWS.items():
        to_paper = sh.view(origins[name])
        conv = lambda x, y, f=f, tp=to_paper: tp(*f(x, y))
        print(f"  projecting {name} ...", flush=True)
        sh.lines(dfr.project(crates, d, conv), dfr.CRATE, 0.25)
        sh.lines(dfr.project(frame, d, conv), dfr.FRAME, 0.3)

    # ------------------------------------------------------------ side view
    P = sh.view(origins["side"])
    lp, ro = s.lp, 16.5
    xs = s.xs
    top = s.post_top + 3.0
    rt_f0, rt_op = s.rt("feed", 0), s.rt("feed", lp)
    rt_r0, rt_r1 = s.rt("return", 0), s.rt("return", lp)
    sh.dim(P(-ro, top), P(lp + ro, top), 14, text=f"{lp + 2 * ro:.0f}")
    for x0, x1 in zip(xs[:-1], xs[1:]):
        sh.dim(P(x0, top), P(x1, top), 7, text=f"{x1 - x0:.1f}".rstrip("0").rstrip("."))
    sh.dim(P(-ro, 0), P(-ro, top), -31, vertical=True, text=f"{top:.0f} (đến nắp)")
    gf = s.guide_spans("feed")[0][3]
    gr = s.guide_spans("return")[0][3]
    st = lambda lv, x: f" (chặn BR +{s.stop_top_above(lv, x):.0f})"
    for z, lab in ((rt_f0, f"{rt_f0:.0f} mặt con lăn" + st("feed", 0)),
                   (gf, f"{gf:.0f} khớp dẫn hướng"), (gr, f"{gr:.0f} khớp dẫn hướng"),
                   (rt_r0, f"{rt_r0:.0f} mặt con lăn"), (s.bottom_beam_z, f"{s.bottom_beam_z:.0f} giằng")):
        x, y = P(-ro - 1, z)
        sh.level(x - 1.5, y, lab)
    for z, lab in ((rt_op, f"{rt_op:.0f} mặt con lăn OP" + st("feed", lp)),
                   (rt_r1, f"{rt_r1:.0f} mặt con lăn" + st("return", lp))):
        x, y = P(lp + ro + 1, z)
        sh.level(x + 1.5, y, lab, side="right")
    for xm in s.mid_lines:
        for lv in ("feed", "return"):
            z = s.mid_z(lv, xm)
            x, y = P(xm + ro + 1, z)
            sh.level(x + 1.5, y, f"{z:.0f} ống đỡ giữa", side="right", size=5.2)
    H = s.crate_obj.H
    sh.text(*P(lp - 330, rt_op + H - 40), f"miệng thùng {rt_op + H:.0f}", size=5.5, color=dfr.CRATE, ha="center")
    tracks = {}
    for t, L in b.cut_list:
        if t.startswith("Placon"):
            tracks.setdefault(t, L)
    t_slope = [L for t, L in tracks.items() if "dốc" in t][0]
    t_op = [L for t, L in tracks.items() if "OP" in t][0]
    sh.text(*P(s.x_op / 4, 600), f"TẦNG TIẾN: dốc {s.slope_deg:g}° (ray {t_slope:.0f}, đỡ giữa)", size=6, ha="center")
    sh.text(*P((s.x_op + lp) / 2, 600), f"VỊ TRÍ OP: phẳng (ray {t_op:.0f})", size=6, ha="center")
    sh.text(*P(s.x_op / 4, 470), f"TẦNG HỒI: dốc {s.slope_deg:g}°", size=6, ha="center")
    sh.text(*P(-ro, -60), "← VỊ TRÍ BƠM DẦU (trước)", size=6.5, ha="left", weight="bold")
    sh.text(*P(lp + ro, -60), "OP (sau) →", size=6.5, ha="right", weight="bold")
    sh.text(*P(lp / 2, top + 200), "HÌNH CHIẾU CẠNH", size=8, ha="center", weight="bold")
    for xa, xb, z in ((lp - 150, 150, 575), (150, lp - 700, 445)):
        sh.ax.annotate("", P(xb, z), P(xa, z), arrowprops=dict(arrowstyle="-|>", color="#2e7d32", lw=0.8,
                                                               mutation_scale=8))
    # ------------------------------------------------------------ front view (H = -Y)
    F = sh.view(origins["front"])
    ys = s.ys
    sh.dim(F(-ys[-1] - ro, top), F(-ys[0] + ro, top), 14, text=f"{ys[-1] - ys[0] + 2 * ro:.0f}")
    sh.dim(F(-ys[-1], top), F(-ys[0], top), 7, text=f"{ys[-1] - ys[0]:.0f}")
    rails = sorted(s.rails_y())
    sh.dim(F(-rails[-1], rt_f0), F(-rails[0], rt_f0), -22, text=f"{rails[-1] - rails[0]:.0f} ray dốc")
    opr = sorted(s.op_rails_y())
    sh.dim(F(-opr[-1], rt_op), F(-opr[0], rt_op), -14 - (rt_op - rt_f0) / dfr.SCALE, text=f"{opr[-1] - opr[0]:.0f} ray OP")
    clear = ys[1] - ys[0] - 2 * 14.0
    sh.dim(F(-(ys[1] - 14), 0), F(-(ys[0] + 14), 0), -8, text=f"{clear:.0f} lòng làn")
    sh.text(*F(0, top + 200), "HÌNH CHIẾU ĐỨNG (nhìn từ vị trí bơm dầu)", size=8, ha="center", weight="bold")
    # ------------------------------------------------------------ top view
    T = sh.view(origins["top"])
    sh.dim(T(-ro, ys[0] - ro), T(lp + ro, ys[0] - ro), -9, text=f"{lp + 2 * ro:.0f}")
    sh.dim(T(lp + ro, ys[0]), T(lp + ro, ys[-1]), 6, vertical=True, text=f"{ys[-1] - ys[0]:.0f}")
    for x0, x1 in zip(xs[:-1], xs[1:]):
        sh.dim(T(x0, ys[0] - ro), T(x1, ys[0] - ro), -4, text=f"{x1 - x0:.1f}".rstrip("0").rstrip("."))
    sh.text(*T(lp / 2, ys[-1] + 90), "HÌNH CHIẾU BẰNG", size=8, ha="center", weight="bold")

    sheet_frame(sh, f"GIÁ CON LĂN {s.code}  (tờ 1/2)",
                "Ống inox Ø28x0.8 VMC-SUS-D2808, khớp VMC-HJ-1/2/3/7/90 (+ bulông M4 xuyên),\n"
                "Placon PL-401F_WM, đầu đỡ PM-4010A / PM-4010BR (chặn), chân VMC-LFM-60")
    # cut list + parts
    rows = {}
    for tag, L in b.cut_list:
        key = ("Placon PL-401F" if tag.startswith("Placon") else "Ống inox Ø28", L)
        rows[key] = rows.get(key, 0) + 1
    y0 = 140
    sh.text(300, y0 + 4, "BẢNG CẮT", size=7, weight="bold")
    for k, ((item, L), n) in enumerate(sorted(rows.items(), key=lambda kv: (kv[0][0], -kv[0][1]))):
        sh.text(300, y0 - 3 - 3.6 * k, f"{item:14s} L ={L:7.1f} ×{n:3d}", size=5.2, family=MONO)
    codes = [c for c in ("HJ-1", "HJ-2", "HJ-3", "HJ-4", "HJ-7", "VMC-HJ-90W", "PM-4010A", "PM-4010BR",
                         "VMC-LFM-60-12-100S", "VMC-BS-2808S-M12", "VMC-EC-D28", "TS-0440") if c in b.counts]
    sh.text(368, y0 + 4, "PHỤ KIỆN", size=7, weight="bold")
    for k, code in enumerate(codes):
        sh.text(368, y0 - 3 - 3.6 * k, f"{code[:18]:18s} ×{b.counts[code]:3d}", size=5.0, family=MONO)
    yy = y0 - 3 - 3.6 * len(codes) - 3
    for ln in TEE_WARNING:
        sh.text(368, yy, ln, size=5.2, color="#c0392b")
        yy -= 3.9
    return sh


def sheet_loads(s, res):
    sh = dfr.Sheet()
    ax = sh.ax
    m = res["m"]
    sh.text(20, 276, f"TÍNH TẢI AN TOÀN — {s.code}", size=11, weight="bold")
    a = rl.ASSUME
    sh.text(20, 268, f"Thùng tham chiếu {m:g} kg (H150 610×420×150), 2 ray/làn. Thùng chạy qua mọi vị trí trên ray (bước 10 mm), "
                     f"lấy trường hợp bất lợi nhất.", size=6.5)
    sh.text(20, 262.5, f"Hệ số tải động ×{a['dyn']:g} (đặt / trôi thùng). Ứng suất cho phép = giới hạn chảy / {a['sf']:g}. "
                       f"Độ võng ray ≤ nhịp / {a['defl']:g} (tải tĩnh).", size=6.5)
    # table
    y = 252
    cols = (20, 178, 214, 238, 262)
    heads = ("Cấu kiện / kiểm tra", f"Giá trị ({m:g} kg)", "Cho phép", "Tỉ số", "Thùng tối đa")
    for x, h in zip(cols, heads):
        sh.text(x, y, h, size=6.5, weight="bold")
    ax.plot([20, 300], [y - 1.5, y - 1.5], lw=0.4, color="black")
    y -= 5.2
    for c in res["checks"]:
        ok = c.ratio <= 1.0
        col = "black" if ok else "#c0392b"
        sh.text(cols[0], y, c.name + (f"  ({c.note})" if c.note else ""), size=5.6, color=col)
        sh.text(cols[1], y, f"{c.value:8.1f} {c.unit}", size=5.6, family=MONO, color=col)
        sh.text(cols[2], y, f"{c.limit:7.1f}", size=5.6, family=MONO, color=col)
        sh.text(cols[3], y, f"{c.ratio:5.2f}", size=5.6, family=MONO, color=col)
        sh.text(cols[4], y, f"{min(c.m_allow, 999):5.0f} kg", size=5.6, family=MONO, color=col)
        y -= 4.0
    g = res["governing"]
    y -= 2
    sh.text(20, y, f"Quyết định: {g.name} → thùng tối đa {g.m_allow:.0f} kg.", size=7, weight="bold")
    normal = min((c for c in res["checks"] if "không chạm" not in c.name), key=lambda c: c.m_allow)
    y -= 4.6
    sh.text(20, y, f"Khi ống đỡ giữa chạm ray đúng: yếu nhất là {normal.name} → thùng tối đa {normal.m_allow:.0f} kg.",
            size=6.5)
    y -= 9
    imp = res["impact"]
    sh.text(20, y, "VA ĐẬP VÀO CHẶN (làn trống, thùng trôi từ cuối đoạn dốc)", size=7, weight="bold")
    y -= 5
    sh.text(20, y, f"Vận tốc tới chặn ≈ {imp['v']:.2f} m/s (dốc {s.slope_deg:g}°, cản lăn {a['roll_resist'] * 100:g} %), "
                   f"năng lượng {imp['E']:.1f} J ({m:g} kg).", size=6.2)
    for k, F, sig in imp["cases"]:
        y -= 4.2
        sh.text(24, y, f"độ cứng chặn giả định {k:.0f} N/mm → lực {F:.0f} N ({F / rl.G:.0f} kgf) → ứng suất ống chặn {sig:.0f} MPa "
                       f"(cho phép {a['pipe_fy'] / a['sf']:.0f}, chảy {a['pipe_fy']:.0f})", size=6.2,
                color="black" if sig <= a["pipe_fy"] / a["sf"] else "#c0392b")
    y -= 4.2
    sh.text(24, y, "→ Trường hợp bất lợi nhất của giá; số phụ thuộc độ cứng giả định: thử thật (xem dưới). "
                   "Khi làn đã có thùng, thùng sau đập vào thùng trước, nhẹ hơn nhiều.", size=6.2)
    y -= 9
    tip = res["tip"]
    sh.text(20, y, "LẬT NGANG (đẩy ngang làn ở độ cao mặt con lăn tầng trên)", size=7, weight="bold")
    y -= 5
    sh.text(20, y, f"Khối lượng khung ≈ {res['frame_kg']:.0f} kg. Lực đẩy làm nhấc chân 1 bên ở {tip['h']:.0f} mm: "
                   f"giá rỗng ≈ {tip['empty_N']:.0f} N ({tip['empty_N'] / rl.G:.0f} kgf), "
                   f"đầy ({tip['full_kg']:.0f} kg) ≈ {tip['full_N']:.0f} N ({tip['full_N'] / rl.G:.0f} kgf).", size=6.2)
    y -= 4.2
    sh.text(20, y, "→ Đặt giá áp tường / bàn thao tác hoặc bắt chân xuống sàn; không đẩy ngang giá khi rỗng.", size=6.2,
            color="#c0392b")
    # right column: assumptions + test
    x0, yy = 306, 276
    sh.text(x0, yy, "GIẢ ĐỊNH VẬT LIỆU", size=7, weight="bold")
    lines = [f"Máng PL-401F: thép, fy {a['placon_fy']:g} MPa, E {a['placon_E'] / 1000:g} GPa",
             f"  tiết diện đo trên model: A {a['placon_A']:g} mm², I {a['placon_I']:g} mm⁴",
             f"Ống inox SUS201 Ø28×0.8: fy {a['pipe_fy']:g} MPa, E {a['pipe_E'] / 1000:g} GPa",
             "  ống ngang: tựa khớp 2 đầu (thiên về an toàn)",
             "Cột: K = 2 (công-xôn từ sàn), hệ số 3 cho Euler",
             "Tầng hồi tính như tầng tiến (đề phòng để thùng đầy)",
             "",
             "CHƯA TÍNH (không có số của hãng):",
             "  sức kẹp khớp HJ, kể cả HJ-1 (trượt trên ống),",
             "  tải đầu đỡ PM-4010A/BR, tải con lăn,",
             "  bóp méo ống 0.8 mm tại chỗ kẹp."]
    for ln in lines:
        yy -= 4.3
        sh.text(x0, yy, ln, size=5.8)
    yy -= 8
    sh.text(x0, yy, "THỬ TẢI TRƯỚC KHI DÙNG", size=7, weight="bold")
    test = ["1. Chỉnh chân 2 cột giữa: ống đỡ vừa chạm đáy",
            "   ray (không hở, không kích ray lên).",
            "2. Vạch dấu bút lên ống sát mỗi khớp.",
            f"3. Đặt 3 thùng {m:g} kg tầng trên, để 4 giờ.",
            "4. Thả 1 thùng từ OP trôi vào chặn khi làn",
            "   trống, 10 lần.",
            "5. Đạt nếu: khớp không lệch vạch, ray không",
            "   võng vĩnh viễn, ống chặn không cong,",
            "   bulông không lỏng.",
            "Kiểm tra lại vạch dấu sau 1 tuần sử dụng."]
    for ln in test:
        yy -= 4.3
        sh.text(x0, yy, ln, size=5.8)
    draw_mass(sh, 20, 105, res["mass"], [(f"Đầy tải (3 thùng {m:g} kg + 3 rỗng)", res["tip"]["full_kg"])])
    sheet_frame(sh, f"TÍNH TẢI {s.code}  (tờ 2/2)",
                f"Thùng tham chiếu {m:g} kg; xem docs/{s.code}_tinh_tai.md")
    return sh


def write_md(s, res, path):
    a = rl.ASSUME
    m = res["m"]
    L = [f"# Tính tải an toàn {s.code}", "",
         f"Script: `freecadcmd scripts/draw_pr_rack.py` (tính trong `lib/rack_loads.py`). Bản vẽ: "
         f"`docs/drawings/{s.code}_2D.pdf` (tờ 1 bản vẽ, tờ 2 tính tải).", "",
         "## Cách tính", "",
         f"- Thùng H150 610×420×150, tham chiếu **{m:g} kg**, mỗi thùng nằm trên 2 ray (mỗi ray 1/2 tải, rải đều trên 610 mm).",
         "- Thùng (1 thùng hoặc 2 thùng nối đuôi) chạy qua mọi vị trí của từng nhịp ray, bước 10 mm; lấy mô-men, độ võng, phản lực lớn nhất.",
         "- Ray nhịp dài là dầm liên tục 2 nhịp gác trên ống đỡ giữa (gối cứng); kiểm tra thêm trường hợp ống giữa không chạm ray (chân cột giữa chưa chỉnh).",
         "- Ống ngang (đỡ giữa, đỡ đầu ray) tựa khớp 2 đầu tại 2 cột, tải ray đặt cách cột 236 − khoảng lệch ray.",
         f"- Hệ số tải động ×{a['dyn']:g}; ứng suất cho phép = giới hạn chảy / {a['sf']:g}; độ võng ray ≤ nhịp / {a['defl']:g} (tải tĩnh).",
         f"- Máng PL-401F: thép fy {a['placon_fy']:g} MPa, E {a['placon_E'] / 1000:g} GPa, A {a['placon_A']:g} mm², "
         f"I {a['placon_I']:g} mm⁴, thớ xa {a['placon_c']:.1f} mm (đo trên model). Ống SUS201 Ø28×0.8: fy {a['pipe_fy']:g} MPa, E {a['pipe_E'] / 1000:g} GPa.",
         "- Tầng hồi tính với thùng đầy như tầng tiến (thực tế chỉ chở thùng rỗng).", ""]
    L += mass_md(res["mass"], [(f"Đầy tải (3 thùng {m:g} kg + 3 thùng rỗng)", res["tip"]["full_kg"])])
    L += [
         f"## Kết quả (thùng {m:g} kg)", "",
         "| Cấu kiện / kiểm tra | Giá trị | Cho phép | Tỉ số | Thùng tối đa |", "|---|---:|---:|---:|---:|"]
    for c in res["checks"]:
        L.append(f"| {c.name}{' (' + c.note + ')' if c.note else ''} | {c.value:.1f} {c.unit} | {c.limit:.1f} | {c.ratio:.2f} | {min(c.m_allow, 999):.0f} kg |")
    g = res["governing"]
    imp, tip = res["impact"], res["tip"]
    L += ["", f"**Quyết định:** {g.name} → thùng tối đa **{g.m_allow:.0f} kg**. Khi ống đỡ giữa chạm ray đúng, "
          f"cấu kiện yếu nhất còn lại cho phép tới {min(c.m_allow for c in res['checks'] if 'không chạm' not in c.name):.0f} kg.", "",
          "## Va đập vào chặn", "",
          f"Làn trống, thùng trôi từ cuối đoạn dốc tới chặn: vận tốc ≈ {imp['v']:.2f} m/s (cản lăn {a['roll_resist'] * 100:g} %), "
          f"năng lượng {imp['E']:.1f} J. Lực va phụ thuộc độ cứng của ống chặn + thành thùng (giả định):", ""]
    for k, F, sig in imp["cases"]:
        L.append(f"- {k:.0f} N/mm → lực {F:.0f} N ({F / rl.G:.0f} kgf), ứng suất ống chặn {sig:.0f} MPa "
                 f"(cho phép {a['pipe_fy'] / a['sf']:.0f}, giới hạn chảy {a['pipe_fy']:.0f}).")
    L += ["", "Đây là trường hợp bất lợi nhất và phụ thuộc giả định độ cứng, nên phải thử thật. Khi làn đã có thùng, "
          "thùng sau đập vào thùng trước nên nhẹ hơn nhiều.", "",
          "## Lật ngang", "",
          f"Khối lượng khung ≈ {res['frame_kg']:.0f} kg. Lực đẩy ngang làn ở độ cao {tip['h']:.0f} mm làm nhấc chân 1 bên: "
          f"giá rỗng ≈ {tip['empty_N']:.0f} N ({tip['empty_N'] / rl.G:.0f} kgf), giá đầy ({tip['full_kg']:.0f} kg) ≈ "
          f"{tip['full_N']:.0f} N ({tip['full_N'] / rl.G:.0f} kgf). Đặt giá áp tường / bàn thao tác hoặc bắt chân xuống sàn.", "",
          "## Chưa tính (không có số của hãng)", "",
          "- Sức kẹp khớp HJ, kể cả HJ-1, trên ống inox trơn (cổ ôm trượt trên ống): thử theo mục dưới trước khi lắp hết. "
          "Không thay HJ-1 bằng HJ-10: khớp xoay, siết hết vẫn tuột trên cột.",
          "- Tải định mức đầu đỡ PM-4010A/BR, tải con lăn.",
          "- Bóp méo ống inox 0.8 mm tại chỗ kẹp nếu siết quá tay.", "",
          "## Thử tải trước khi dùng", "",
          "1. Chỉnh chân 2 cột giữa sao cho ống đỡ vừa chạm đáy ray (không hở, không kích ray lên).",
          "2. Vạch dấu bút lên ống sát mỗi khớp.",
          f"3. Đặt 3 thùng {m:g} kg ở tầng trên, để 4 giờ.",
          "4. Làn trống, thả 1 thùng từ vị trí OP cho trôi vào chặn, 10 lần.",
          "5. Đạt nếu: khớp không lệch vạch, ray không võng vĩnh viễn, ống chặn không cong, bulông không lỏng. "
          "Kiểm tra lại vạch dấu sau 1 tuần sử dụng."]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


def main():
    s = FlowRackPRSpec()
    b = RackBuilderPR(s)
    comps = b.build()
    rows = mass_table(comps)
    kg = sum(v for _, v in rows)
    res = rl.run(s, CRATE_KG, kg)
    res["mass"] = rows
    out_dir = os.path.join(REPO_ROOT, "docs", "drawings")
    os.makedirs(out_dir, exist_ok=True)
    s1 = sheet_drawing(s, b, comps)
    s2 = sheet_loads(s, res)
    pdf = os.path.join(out_dir, f"{s.code}_2D.pdf")
    with PdfPages(pdf) as pp:
        pp.savefig(s1.fig)
        pp.savefig(s2.fig)
    s1.fig.savefig(os.path.join(out_dir, f"{s.code}_2D.png"), dpi=150)
    s2.fig.savefig(os.path.join(out_dir, f"{s.code}_2D_tai.png"), dpi=150)
    write_md(s, res, os.path.join(REPO_ROOT, "docs", f"{s.code}_tinh_tai.md"))
    print(f"  frame {kg:.1f} kg, governing {res['governing'].name}: {res['governing'].m_allow:.0f} kg", flush=True)
    print(f"  written {os.path.relpath(pdf, REPO_ROOT)} (+ PNG, md)", flush=True)


if __name__ in ("__main__", "draw_pr_rack") and not getattr(sys, "_pr_draw_import", False):
    try:
        main()
    except Exception:
        import traceback

        traceback.print_exc()
        sys.exit(1)
