"""2D drawing (A3, 1:7.5) + load / mass sheet of the door closer FIFO rack DC-xxxx-4L-PR.

Sheet 1: side / end / top hidden-line projections of the real assembly with dimensions, cut list
and parts. Sheet 2: rack mass by material, load checks (lib/rack_loads.dc_run), stop impact,
tipping, load test. Also writes docs/<code>_tinh_tai.md.

Usage:
  freecadcmd scripts/draw_dc_rack.py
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

sys._rack_draw_done = True
sys._pr_draw_import = True
import draw_flow_rack as dfr  # noqa: E402
import draw_pr_rack as dpr  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402

from lib import rack_loads as rl  # noqa: E402
from lib.dc_rack import DoorCloserRackBuilder, DoorCloserRackSpec  # noqa: E402

dfr.SCALE = 7.5  # the Sheet / dim helpers read it at call time
SCALE_TXT = "1:7.5"
MONO = dpr.MONO


def sheet_drawing(s, b, comps):
    frame = [c["shape"] for c in comps if c["group"] in ("pipe", "joint", "mount", "track", "foot", "cap")]
    bodies = [c["shape"] for c in comps if c["group"] == "crate"]
    sh = dfr.Sheet()
    W = s.width
    origins = {"side": (45.0, 128.0), "front": (300.0 + W / dfr.SCALE, 128.0), "top": (45.0, 30.0)}
    for name, (d, f) in dfr.VIEWS.items():
        to_paper = sh.view(origins[name])
        conv = lambda x, y, f=f, tp=to_paper: tp(*f(x, y))
        print(f"  projecting {name} ...", flush=True)
        sh.lines(dfr.project(bodies, d, conv), dfr.CRATE, 0.25)
        sh.lines(dfr.project(frame, d, conv), dfr.FRAME, 0.3)
    lp, ro = s.lp, 16.5
    top = s.post_top
    # ------------------------------------------------------------ side view (H = X, V = Z)
    P = sh.view(origins["side"])
    sh.dim(P(-ro, top), P(lp + ro, top), 12, text=f"{lp + 2 * ro:.0f}")
    sh.dim(P(0, top), P(lp, top), 6, text=f"{lp:.0f}")
    sh.dim(P(-ro, 0), P(-ro, top), -26, vertical=True, text=f"{top:.0f}")
    for z, lab in ((s.rt("A", 0), f"{s.rt('A', 0):.0f} mặt con lăn vào (A)"),
                   (s.exit_rt, f"{s.exit_rt:.0f} mặt con lăn ra (B), chặn +25"),
                   (s.bottom_beam_z, f"{s.bottom_beam_z:.0f} giằng đáy")):
        x, y = P(-ro - 1, z)
        sh.level(x - 1.5, y, lab, size=5.4)
    for z, lab in ((s.z_g, f"{s.z_g:.0f} thanh G (đỉnh cột HJ-90)"), (s.z_p, f"{s.z_p:.0f} thanh P (khung trên HJ-2)")):
        x, y = P(lp + ro + 1, z)
        sh.level(x + 1.5, y, lab, side="right", size=5.4)
    sh.text(*P(lp / 2, 600), f"làn A: đầu 1 → đầu 2, dốc {s.slope_deg:g}°", size=6, ha="center", color="#2e7d32")
    sh.text(*P(lp / 2, 540), f"làn B: đầu 2 → đầu 1, dốc {s.slope_deg:g}°", size=6, ha="center", color="#1565c0")
    sh.ax.annotate("", P(lp - 200, 580), P(200, 580), arrowprops=dict(arrowstyle="-|>", color="#2e7d32", lw=0.8,
                                                                     mutation_scale=8))
    sh.ax.annotate("", P(200, 520), P(lp - 200, 520), arrowprops=dict(arrowstyle="-|>", color="#1565c0", lw=0.8,
                                                                     mutation_scale=8))
    sh.text(*P(-ro, -70), "← ĐẦU 1", size=6.5, ha="left", weight="bold")
    sh.text(*P(lp + ro, -70), "ĐẦU 2 →", size=6.5, ha="right", weight="bold")
    sh.text(*P(lp / 2, top + 190), "HÌNH CHIẾU CẠNH", size=8, ha="center", weight="bold")
    # ------------------------------------------------------------ end view (H = -Y, V = Z)
    F = sh.view(origins["front"])
    ga, gb = s.guides_y()
    sh.dim(F(-W - ro, top), F(ro, top), 12, text=f"{W + 2 * ro:.0f}")
    sh.dim(F(-W, top), F(0, top), 6, text=f"{W:.0f}")
    gl = ga + gb
    yb = s.bottom_beam_z - 60
    for y0, y1 in zip(gl[:-1], gl[1:]):
        sh.dim(F(-y1, yb), F(-y0, yb), -2, text=f"{y1 - y0:.0f}", size=5.0)
    sh.dim(F(-gl[0], yb), F(0, yb), -2, text=f"{gl[0]:.0f}", size=5.0)
    sh.dim(F(-W, yb), F(-gl[-1], yb), -2, text=f"{W - gl[-1]:.0f}", size=5.0)
    for nm, yc in s.lanes():
        sh.text(*F(-yc, s.z_p - 150), nm, size=6, ha="center", weight="bold")
    sh.text(*F(-W / 2, -70), f"lòng làn {s.body_w + 2 * s.lane_clear:.0f} (thân {s.body_w:g} + {s.lane_clear:g} mỗi bên)",
            size=5.6, ha="center")
    sh.text(*F(-W / 2, top + 190), "HÌNH CHIẾU ĐỨNG (nhìn từ đầu 1)", size=8, ha="center", weight="bold")
    # ------------------------------------------------------------ top view (H = X, V = Y)
    T = sh.view(origins["top"])
    sh.dim(T(-ro, -ro), T(lp + ro, -ro), -7, text=f"{lp + 2 * ro:.0f}")
    sh.dim(T(lp + ro, 0), T(lp + ro, W), 5, vertical=True, text=f"{W:.0f}")
    sh.text(*T(lp / 2, W + 60), "HÌNH CHIẾU BẰNG", size=8, ha="center", weight="bold")
    for nm, yc in s.lanes():
        sh.text(*T(-ro - 30, yc), nm, size=5.6, ha="right", va="center")

    dpr.sheet_frame(sh, f"GIÁ FIFO DOOR CLOSER {s.code}  (tờ 1/2)",
                    f"{s.lanes_a + s.lanes_b} làn con lăn PL-401F_WM, 2 đầu treo PM-4010BR; thân {s.body_l:g}×{s.body_w:g}×"
                    f"{s.body_h:g}, {s.per_lane} con/làn.\nỐng inox Ø28×0.8, khớp VMC-HJ-2/10/90, chân VMC-LFM-60",
                    scale=SCALE_TXT)
    rows = {}
    for tag, L in b.cut_list:
        key = ("Placon PL-401F" if tag.startswith("Placon") else "Ống inox Ø28", L)
        rows[key] = rows.get(key, 0) + 1
    y0 = 108
    sh.text(300, y0 + 4, "BẢNG CẮT", size=7, weight="bold")
    for k, ((item, L), n) in enumerate(sorted(rows.items(), key=lambda kv: (kv[0][0], -kv[0][1]))):
        sh.text(300, y0 - 3 - 3.6 * k, f"{item:14s} L ={L:7.1f} ×{n:3d}", size=5.2, family=MONO)
    codes = [c for c in ("HJ-10", "HJ-2", "HJ-3", "HJ-4", "HJ-7", "VMC-HJ-90W", "PM-4010A", "PM-4010BR",
                         "VMC-LFM-60-12-100S", "VMC-BS-2808S-M12", "VMC-EC-D28", "TS-0440") if c in b.counts]
    sh.text(368, y0 + 4, "PHỤ KIỆN", size=7, weight="bold")
    for k, code in enumerate(codes):
        sh.text(368, y0 - 3 - 3.6 * k, f"{code[:18]:18s} ×{b.counts[code]:3d}", size=5.0, family=MONO)
    return sh


def sheet_loads(s, res):
    sh = dfr.Sheet()
    a = rl.ASSUME
    m = res["m"]
    sh.text(20, 276, f"KHỐI LƯỢNG VÀ TẢI AN TOÀN — {s.code}", size=11, weight="bold")
    sh.text(20, 268, f"Thân door closer {m:g} kg (giả định, {s.body_l:g}×{s.body_w:g}×{s.body_h:g}), nằm trên 1 ray/làn; "
                     f"{s.per_lane} thân/làn, {s.lanes_a + s.lanes_b} làn. Thân chạy qua mọi vị trí (1 → {s.per_lane} thân nối đuôi).",
            size=6.5)
    sh.text(20, 262.5, f"Hệ số tải động ×{a['dyn']:g}. Ứng suất cho phép = giới hạn chảy / {a['sf']:g}. "
                       f"Độ võng ray ≤ nhịp / {a['defl']:g}. Vật liệu như giá FR-2200-1L-PR (xem cột phải).", size=6.5)
    y = 252
    cols = (20, 150, 186, 210, 234)
    for x, h in zip(cols, ("Cấu kiện / kiểm tra", f"Giá trị ({m:g} kg)", "Cho phép", "Tỉ số", "Thân tối đa")):
        sh.text(x, y, h, size=6.5, weight="bold")
    sh.ax.plot([20, 270], [y - 1.5, y - 1.5], lw=0.4, color="black")
    y -= 5.2
    for c in res["checks"]:
        col = "black" if c.ratio <= 1.0 else "#c0392b"
        sh.text(cols[0], y, c.name + (f"  ({c.note})" if c.note else ""), size=5.6, color=col)
        sh.text(cols[1], y, f"{c.value:8.1f} {c.unit}", size=5.6, family=MONO, color=col)
        sh.text(cols[2], y, f"{c.limit:7.1f}", size=5.6, family=MONO, color=col)
        sh.text(cols[3], y, f"{c.ratio:5.2f}", size=5.6, family=MONO, color=col)
        sh.text(cols[4], y, f"{min(c.m_allow, 999):5.0f} kg", size=5.6, family=MONO, color=col)
        y -= 4.0
    g = res["governing"]
    y -= 2
    sh.text(20, y, f"Quyết định: {g.name} → mỗi thân tối đa {min(g.m_allow, 999):.0f} kg "
                   f"(lớn hơn nhiều so với {m:g} kg).", size=7, weight="bold")
    y -= 9
    imp = res["impact"]
    sh.text(20, y, "VA ĐẬP VÀO CHẶN (làn trống, 1 thân trôi từ đầu vào)", size=7, weight="bold")
    y -= 5
    sh.text(20, y, f"Vận tốc tới chặn ≈ {imp['v']:.2f} m/s (dốc {s.slope_deg:g}°, cản lăn {a['roll_resist'] * 100:g} %), "
                   f"năng lượng {imp['E']:.2f} J.", size=6.2)
    for k, F, sig, lab in imp["cases"]:
        y -= 4.2
        bad = sig > a["pipe_fy"] / a["sf"]
        sh.text(24, y, f"{lab}: độ cứng giả định {k:.0f} N/mm → lực {F:.0f} N ({F / rl.G:.0f} kgf) → ứng suất thanh P "
                       f"{sig:.0f} MPa (cho phép {a['pipe_fy'] / a['sf']:.0f}, chảy {a['pipe_fy']:.0f})", size=6.2,
                color="#c0392b" if bad else "black")
    y -= 4.2
    sh.text(24, y, "→ BẮT BUỘC dán đệm cao su 3–5 mm lên ống P / mặt PM-4010BR chỗ thân chạm (giảm lực, đỡ ồn, đỡ trầy).",
            size=6.2, color="#c0392b")
    y -= 9
    tip = res["tip"]
    sh.text(20, y, "LẬT NGANG (đẩy ngang ở độ cao mặt con lăn đầu vào)", size=7, weight="bold")
    y -= 5
    sh.text(20, y, f"Lực làm nhấc chân 1 bên ở {tip['h']:.0f} mm: giá rỗng ≈ {tip['empty_N']:.0f} N "
                   f"({tip['empty_N'] / rl.G:.0f} kgf), đầy ({tip['full_kg']:.0f} kg) ≈ {tip['full_N']:.0f} N "
                   f"({tip['full_N'] / rl.G:.0f} kgf).", size=6.2)
    y -= 4.2
    sh.text(20, y, "→ Đặt giá áp bàn / tường hoặc bắt chân xuống sàn.", size=6.2, color="#c0392b")
    dpr.draw_mass(sh, 20, y - 12, res["mass"],
                  [(f"Đầy tải ({res['full_kg'] / m:.0f} thân × {m:g} kg)", tip["full_kg"])])
    x0, yy = 300, 276
    sh.text(x0, yy, "GIẢ ĐỊNH", size=7, weight="bold")
    for ln in [f"Thân door closer {m:g} kg: CHƯA CÂN, cần số thật",
               f"Máng PL-401F: thép fy {a['placon_fy']:g} MPa (I {a['placon_I']:g} mm⁴)",
               f"Ống inox SUS201 Ø28×0.8: fy {a['pipe_fy']:g} MPa",
               "Thanh P / G tựa khớp 2 đầu, tải ở tâm làn",
               "Cột K = 2 (công-xôn từ sàn), hệ số 3 Euler",
               "",
               "CHƯA TÍNH (không có số của hãng):",
               "  sức kẹp khớp HJ, tải đầu đỡ PM-4010BR,",
               "  tải con lăn; con lăn chỉ dài 26 mm,",
               "  thân rộng 50 nằm trên 1 hàng con lăn."]:
        yy -= 4.3
        sh.text(x0, yy, ln, size=5.8)
    yy -= 8
    sh.text(x0, yy, "THỬ TRƯỚC KHI DÙNG", size=7, weight="bold")
    for ln in ["1. Cân 1 thân thật, kiểm tra lại bảng này.",
               "2. Đặt 1 thân ở đầu vào: phải tự trôi tới chặn.",
               "   Không trôi → tăng slope_deg (lib/dc_rack.py).",
               f"3. Xếp đầy {s.per_lane} thân / làn, cả 4 làn, để 4 giờ;",
               "   vạch dấu bút sát mỗi khớp trước khi thử.",
               "4. Thả 1 thân vào làn trống 10 lần.",
               "5. Đạt nếu: thân không lật / kẹt, khớp không",
               "   lệch vạch, ray không võng, bulông không lỏng."]:
        yy -= 4.3
        sh.text(x0, yy, ln, size=5.8)
    dpr.sheet_frame(sh, f"KHỐI LƯỢNG + TẢI {s.code}  (tờ 2/2)", f"Thân tham chiếu {m:g} kg; xem docs/{s.code}_tinh_tai.md",
                    scale=SCALE_TXT)
    return sh


def write_md(s, res, path):
    a = rl.ASSUME
    m = res["m"]
    L = [f"# Khối lượng và tải an toàn {s.code}", "",
         f"Script: `freecadcmd scripts/draw_dc_rack.py` (tính trong `lib/rack_loads.py`, hàm `dc_run`). Bản vẽ: "
         f"`docs/drawings/{s.code}_2D.pdf` (tờ 1 bản vẽ A3 {SCALE_TXT}, tờ 2 khối lượng + tải).", ""]
    L += dpr.mass_md(res["mass"], [(f"Đầy tải ({res['full_kg'] / m:.0f} thân × {m:g} kg)", res["tip"]["full_kg"])])
    L += ["## Cách tính tải", "",
          f"- Thân door closer **{m:g} kg (giả định, chưa cân)**, {s.body_l:g}×{s.body_w:g}×{s.body_h:g}, nằm dọc trên **1 ray** "
          f"PL-401F mỗi làn, {s.per_lane} thân/làn, {s.lanes_a + s.lanes_b} làn.",
          "- Ray tựa 2 đầu (PM-4010BR trên thanh P và G); 1 → 6 thân nối đuôi chạy qua mọi vị trí, lấy bất lợi nhất.",
          "- Thanh P / G: ống Ø28 tựa khớp 2 đầu tại 2 cột, phản lực của 2 làn đặt ở tâm làn.",
          f"- Hệ số tải động ×{a['dyn']:g}; ứng suất cho phép = giới hạn chảy / {a['sf']:g}; vật liệu như "
          f"`docs/FR-2200-1L-PR_tinh_tai.md`.", "",
          f"## Kết quả (thân {m:g} kg)", "",
          "| Cấu kiện / kiểm tra | Giá trị | Cho phép | Tỉ số | Thân tối đa |", "|---|---:|---:|---:|---:|"]
    for c in res["checks"]:
        L.append(f"| {c.name}{' (' + c.note + ')' if c.note else ''} | {c.value:.1f} {c.unit} | {c.limit:.1f} | "
                 f"{c.ratio:.2f} | {min(c.m_allow, 999):.0f} kg |")
    g, imp, tip = res["governing"], res["impact"], res["tip"]
    L += ["", f"**Quyết định:** {g.name} → mỗi thân tối đa **{min(g.m_allow, 999):.0f} kg**.", "",
          "## Va đập vào chặn", "",
          f"Làn trống, 1 thân trôi từ đầu vào: ≈ {imp['v']:.2f} m/s, {imp['E']:.2f} J."]
    for k, F, sig, lab in imp["cases"]:
        L.append(f"- {lab}: {k:.0f} N/mm (giả định) → {F:.0f} N ({F / rl.G:.0f} kgf), ứng suất thanh P {sig:.0f} MPa "
                 f"(cho phép {a['pipe_fy'] / a['sf']:.0f}, chảy {a['pipe_fy']:.0f}).")
    L += ["", "**Bắt buộc dán đệm cao su 3–5 mm** lên ống P / mặt PM-4010BR chỗ thân chạm: không đệm thì va đập có thể "
          "làm cong ống P theo thời gian (và ồn, trầy thân).", "",
          "## Lật ngang", "",
          f"Đẩy ngang ở {tip['h']:.0f} mm: giá rỗng ≈ {tip['empty_N'] / rl.G:.0f} kgf, đầy ({tip['full_kg']:.0f} kg) ≈ "
          f"{tip['full_N'] / rl.G:.0f} kgf là nhấc chân 1 bên. Đặt giá áp bàn / tường hoặc bắt chân xuống sàn.", "",
          "## Chưa tính / phải thử", "",
          "- Khối lượng thân thật (đang giả định).",
          "- Sức kẹp khớp HJ, tải đầu đỡ PM-4010BR, tải con lăn (không có số của hãng).",
          "- Con lăn PL-401F dài 26 mm: thân rộng 50 nằm trên 1 hàng con lăn, ống dẫn hướng giữ thân không lật.",
          f"- Thử: thân phải tự trôi hết làn ở {s.slope_deg:g}°; xếp đầy 4 làn để 4 giờ; thả vào làn trống 10 lần; "
          "kiểm tra khớp (vạch dấu), ray, bulông."]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


def main():
    s = DoorCloserRackSpec()
    b = DoorCloserRackBuilder(s)
    comps = b.build()
    rows = dpr.mass_table(comps)
    kg = sum(v for _, v in rows)
    res = rl.dc_run(s, s.body_kg, kg)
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


if __name__ in ("__main__", "draw_dc_rack"):
    try:
        main()
    except Exception:
        import traceback

        traceback.print_exc()
        sys.exit(1)
