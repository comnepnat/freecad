"""2D drawing (A3, 1:10) + load / mass sheet of the door closer push-through rack on 2 sloped
sheet strips (lib/dc_sheet_rack.py). Also writes docs/<code>_tinh_tai.md.

Usage:
  freecadcmd scripts/draw_dc_sheet.py
"""

import math
import os
import pickle
import subprocess
import sys
import tempfile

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
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402

from lib import rack_loads as rl  # noqa: E402
from lib.dc_sheet_rack import SheetRackBuilder, SheetRackSpec, liner_size  # noqa: E402

dfr.SCALE = 10.0
SCALE_TXT = "1:10"
MONO = dpr.MONO
GREEN, BLUE, RED = "#2e7d32", "#1565c0", "#c0392b"


def project_view(comps, name):
    """Hidden-line projection of one view in model units: (bodies, frame) polylines."""
    d, f = dfr.VIEWS[name]
    groups = (("crate",), ("pipe", "joint", "foot", "cap", "sheet", "trim"))
    return [dfr.project([c["shape"] for c in comps if c["group"] in g], d, f) for g in groups]


def project_all():
    """The 3 views, each in its own FreeCAD process (a forked OCCT process hangs)."""
    exe = os.environ.get("FREECADCMD") or os.readlink("/proc/self/exe")
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        jobs = {}
        for name in dfr.VIEWS:
            path = os.path.join(tmp, f"{name}.pkl")
            env = dict(os.environ, DCS_VIEW=name, DCS_OUT=path)
            jobs[name] = (path, subprocess.Popen([exe, os.path.abspath(__file__)], env=env, stdout=subprocess.DEVNULL))
        for name, (path, p) in jobs.items():
            if p.wait() or not os.path.exists(path):
                raise RuntimeError(f"projection of view {name} failed")
            with open(path, "rb") as fh:
                out[name] = pickle.load(fh)
    return out


def sheet_drawing(s, b):
    sh = dfr.Sheet()
    W = s.width
    origins = {"side": (45.0, 150.0), "front": (262.0 + W / dfr.SCALE, 150.0), "top": (45.0, 40.0)}
    for name, (bodies, frame) in project_all().items():
        tp = sh.view(origins[name])
        for segs, color, lw in ((bodies, dfr.CRATE, 0.25), (frame, dfr.FRAME, 0.3)):
            sh.lines([[tp(*p) for p in seg] for seg in segs], color, lw)
    lp, ro = s.lp, 16.5
    top = s.post_top
    # ------------------------------------------------------------ side view (H = X, V = Z)
    P = sh.view(origins["side"])
    sh.dim(P(-ro, top), P(lp + ro, top), 12, text=f"{lp + 2 * ro:.0f}")
    sh.dim(P(0, top), P(lp, top), 6, text=f"{lp:.0f}")
    sh.dim(P(-ro, 0), P(-ro, top), -24, vertical=True, text=f"{top:.0f}")
    x_in, x_out = s.sheet_end_clear, s.s_front * math.cos(s.a)
    for z, lab in ((s.surface("A", x_in), f"{s.surface('A', x_in):.0f} mặt trượt đầu vào"),
                   (s.surface("A", x_out), f"{s.surface('A', x_out):.0f} mặt trượt đầu ra"),
                   (s.bottom_beam_z, f"{s.bottom_beam_z:.0f} giằng đáy")):
        x, y = P(-ro - 1, z)
        sh.level(x - 1.5, y, lab, size=5.2)
    for z, lab in ((s.z_g, f"{s.z_g:.0f} thanh G (đầu vào, HJ-90)"), (s.z_p, f"{s.z_p:.0f} thanh P (đầu ra) + thanh dọc")):
        x, y = P(lp + ro + 1, z)
        sh.level(x + 1.5, y, lab, side="right", size=5.0)
    sh.text(*P(lp / 2, 600), f"làn A: đầu 1 → đầu 2, dốc {s.slope_deg:g}°", size=5.8, ha="center", color=GREEN)
    sh.text(*P(lp / 2, 500), f"làn B: đầu 2 → đầu 1, dốc {s.slope_deg:g}°", size=5.8, ha="center", color=BLUE)
    sh.ax.annotate("", P(lp - 150, 570), P(150, 570), arrowprops=dict(arrowstyle="-|>", color=GREEN, lw=0.8,
                                                                     mutation_scale=8))
    sh.ax.annotate("", P(150, 470), P(lp - 150, 470), arrowprops=dict(arrowstyle="-|>", color=BLUE, lw=0.8,
                                                                     mutation_scale=8))
    sh.text(*P(-ro, -80), "← ĐẦU 1", size=6.5, ha="left", weight="bold")
    sh.text(*P(lp + ro, -80), "ĐẦU 2 →", size=6.5, ha="right", weight="bold")
    sh.text(*P(lp / 2, top + 190), "HÌNH CHIẾU CẠNH", size=8, ha="center", weight="bold")
    # ------------------------------------------------------------ end view (H = -Y, V = Z)
    F = sh.view(origins["front"])
    sh.dim(F(-W - ro, top), F(ro, top), 12, text=f"{W + 2 * ro:.0f}")
    sh.dim(F(-W, top), F(0, top), 6, text=f"{W:.0f}")
    sh.dim(F(-W, 0), F(-s.half_w, 0), -8, text=f"{s.half_w:g}")
    sh.dim(F(-s.half_w, 0), F(0, 0), -8, text=f"{s.half_w:g}")
    for lane, col in (("A", GREEN), ("B", BLUE)):
        sh.text(*F(-s.lane_center(lane), s.z_p - 200), f"làn {lane}", size=6, ha="center", weight="bold", color=col)
    sh.text(*F(-W / 2, -190), f"lòng làn {s.lane_clear:.0f} (viền → nẹp V), khe giữa 2 làn {s.lane_gap:.0f}",
            size=5.4, ha="center")
    sh.text(*F(-W / 2, top + 190), "HÌNH CHIẾU ĐỨNG (nhìn từ đầu 1)", size=8, ha="center", weight="bold")
    # ------------------------------------------------------------ top view (H = X, V = Y)
    T = sh.view(origins["top"])
    sh.dim(T(-ro, -ro), T(lp + ro, -ro), -7, text=f"{lp + 2 * ro:.0f}")
    sh.dim(T(lp + ro, 0), T(lp + ro, W), 5, vertical=True, text=f"{W:.0f}")
    x0 = s.sheet_end_clear * math.cos(s.a)
    sh.dim(T(x0, W + ro), T(x0 + s.sheet_l * math.cos(s.a), W + ro), 4, text=f"tấm {s.sheet_l:g} (theo dốc)", size=5.2)
    sh.text(*T(lp / 2, W + 150), "HÌNH CHIẾU BẰNG", size=8, ha="center", weight="bold")
    for lane, col in (("A", GREEN), ("B", BLUE)):
        sh.text(*T(-ro - 30, s.lane_center(lane)), lane, size=6, ha="right", va="center", color=col, weight="bold")

    dpr.sheet_frame(sh, f"GIÁ FIFO DOOR CLOSER {s.code}  (tờ 1/2)",
                    f"2 làn tấm inox dốc ngược nhau, đẩy nối đuôi; khay {s.sheet_l:g}×{s.tray_w:g} viền {s.rim_h:g} cắt đôi.\n"
                    f"Thân {s.body_l:g}×{s.body_w:g}×{s.body_h:g} nằm ngang làn, {s.per_lane} thân/làn. Ống inox Ø28×0.8, "
                    "khớp VMC-HJ-2/4/10/90", scale=SCALE_TXT)
    # notes (right column)
    xn, yy = 352, 262
    sh.text(xn, yy, "GHI CHÚ GIA CÔNG", size=7, weight="bold")
    LL, LW = liner_size(s)
    for ln in [f"1. Cắt dọc khay {s.sheet_l:g}×{s.tray_w:g} chính giữa",
               f"   → 2 dải {s.sheet_l:g}×{s.strip_w:.1f}; mài mép cắt.",
               "   Giữ viền 2 đầu + cạnh dài ngoài.",
               f"2. Mép cắt: tán rive nẹp V{s.edge_v[0]:g}×{s.edge_v[1]:g},",
               f"   L={s.sheet_l:g}, làm thành trong của làn.",
               f"3. Đầu thấp: nẹp V{s.stop_v[0]:g}×{s.stop_v[1]:g}, L={s.stop_len:g},",
               "   áp mặt trong viền, 4 rive/vít đầu",
               "   chìm xuống tấm = chặn đầu ra.",
               f"4. Tấm gác lên 2 ống đỡ (cách {abs(s.supports_y('A')[1] - s.supports_y('A')[0]):.0f}), bắt",
               "   4 vít/rive đầu chìm xuống ống.",
               f"5. Lót UHMW-PE {LL:g}×{LW:g}×{s.liner_t:g} phủ lên",
               "   đầu vít, bằng mặt chân nẹp V chặn.",
               "6. Trước đầu vào / đầu ra không có",
               "   thanh nào cao hơn mặt trượt.",
               "7. Bulông M4 xuyên ống ở mọi tay khớp."]:
        yy -= 4.1
        sh.text(xn, yy, ln, size=5.2)
    rows = {}
    for tag, L in b.cut_list:
        rows[L] = rows.get(L, 0) + 1
    y0 = 118
    sh.text(250, y0 + 4, "BẢNG CẮT ỐNG INOX Ø28", size=7, weight="bold")
    for k, (L, n) in enumerate(sorted(rows.items(), key=lambda kv: -kv[0])):
        sh.text(250, y0 - 3 - 3.6 * k, f"L ={L:7.1f}  ×{n:3d}", size=5.2, family=MONO)
    codes = [c for c in ("HJ-10", "HJ-2", "HJ-4", "VMC-HJ-90W", "VMC-LFM-60-12-100S", "VMC-BS-2808S-M12", "VMC-EC-D28", "TS-0440", "NU-0400")
             if c in b.counts]
    sh.text(330, y0 + 4, "PHỤ KIỆN", size=7, weight="bold")
    for k, code in enumerate(codes):
        sh.text(330, y0 - 3 - 3.6 * k, f"{code[:18]:18s} ×{b.counts[code]:3d}", size=5.0, family=MONO)
    k = len(codes)
    for lab, q in (("Tấm inox 840×610", 1), (f"Nẹp V{s.edge_v[0]:g}×{s.edge_v[1]:g} L={s.sheet_l:g}", 2),
                   (f"Nẹp V{s.stop_v[0]:g}×{s.stop_v[1]:g} L={s.stop_len:g}", 2), (f"PE {LL:g}×{LW:g}×{s.liner_t:g}", 2)):
        sh.text(330, y0 - 3 - 3.6 * k, f"{lab:18s} ×{q:3d}", size=5.0, family=MONO)
        k += 1
    return sh


def sheet_loads(s, res):
    sh = dfr.Sheet()
    a = rl.ASSUME
    m = res["m"]
    sh.text(20, 276, f"KHỐI LƯỢNG VÀ TẢI AN TOÀN — {s.code}", size=11, weight="bold")
    sh.text(20, 268, f"Thân door closer {m:g} kg (giả định, {s.body_l:g}×{s.body_w:g}×{s.body_h:g}) nằm ngang làn, "
                     f"{s.per_lane} thân/làn, 2 làn. Thân chạy qua mọi vị trí (1 → {s.per_lane} thân nối đuôi).", size=6.5)
    sh.text(20, 262.5, f"Hệ số tải động ×{a['dyn']:g}. Ứng suất cho phép = giới hạn chảy / {a['sf']:g}. "
                       f"Độ võng ống đỡ ≤ nhịp / {a['defl']:g}. Tấm dày {s.sheet_t:g} mm (giả định).", size=6.5)
    y = 252
    cols = (20, 150, 186, 210, 234)
    for x, h in zip(cols, ("Cấu kiện / kiểm tra", f"Giá trị ({m:g} kg)", "Cho phép", "Tỉ số", "Thân tối đa")):
        sh.text(x, y, h, size=6.5, weight="bold")
    sh.ax.plot([20, 270], [y - 1.5, y - 1.5], lw=0.4, color="black")
    y -= 5.2
    for c in res["checks"]:
        col = "black" if c.ratio <= 1.0 else RED
        sh.text(cols[0], y, c.name + (f"  ({c.note})" if c.note else ""), size=5.6, color=col)
        sh.text(cols[1], y, f"{c.value:8.1f} {c.unit}", size=5.6, family=MONO, color=col)
        sh.text(cols[2], y, f"{c.limit:7.1f}", size=5.6, family=MONO, color=col)
        sh.text(cols[3], y, f"{c.ratio:5.2f}", size=5.6, family=MONO, color=col)
        sh.text(cols[4], y, f"{min(c.m_allow, 999):5.1f} kg", size=5.6, family=MONO, color=col)
        y -= 4.0
    g = res["governing"]
    y -= 2
    sh.text(20, y, f"Quyết định: {g.name} → mỗi thân tối đa {min(g.m_allow, 999):.1f} kg.", size=7, weight="bold")
    y -= 9
    sh.text(20, y, f"LỰC ĐẨY KHI LÀN ĐẦY ({s.per_lane} thân × {m:g} kg, dốc {s.slope_deg:g}°)", size=7, weight="bold")
    for lab, lo, hi, f_lo, f_hi in res["push"]:
        y -= 4.6
        sh.text(24, y, f"{lab} (ma sát {lo:g}–{hi:g}): ≈ {f_lo / rl.G:.1f}–{f_hi / rl.G:.1f} kgf", size=6.2)
    y -= 4.6
    sh.text(24, y, f"Ma sát < tan {s.slope_deg:g}° = {res['tan_a']:.3f} thì thân tự trượt xuống chặn: phải thử với thân thật.", size=6.2, color=RED)
    y -= 9
    tip = res["tip"]
    sh.text(20, y, "LẬT NGANG (đẩy ngang ở độ cao mặt trượt đầu vào)", size=7, weight="bold")
    y -= 5
    sh.text(20, y, f"Lực làm nhấc chân 1 bên ở {tip['h']:.0f} mm: giá rỗng ≈ {tip['empty_N'] / rl.G:.0f} kgf, "
                   f"đầy ({tip['full_kg']:.0f} kg) ≈ {tip['full_N'] / rl.G:.0f} kgf.", size=6.2)
    y -= 4.2
    sh.text(20, y, "→ Giá đặt tự do: không kéo / đẩy ngang mạnh khi giá rỗng.", size=6.2, color=RED)
    dpr.draw_mass(sh, 20, y - 12, res["mass"], [(f"Đầy tải ({res['full_kg'] / m:.0f} thân × {m:g} kg)", tip["full_kg"])])
    x0, yy = 300, 276
    sh.text(x0, yy, "GIẢ ĐỊNH", size=7, weight="bold")
    for ln in [f"Thân door closer {m:g} kg: CHƯA CÂN, cần số thật",
               f"Tấm inox {s.sheet_t:g} mm: fy {rl.SHEET['fy']:g} MPa (chưa đo dày)",
               f"Ống inox SUS201 Ø28×0.8: fy {a['pipe_fy']:g} MPa",
               f"Nẹp V nhôm 6063-T5: fy {rl.SHEET['angle_fy']:g} MPa",
               "Ống đỡ tựa khớp 2 đầu; G / P tựa 2 cột",
               f"Chặn: tay đẩy {rl.SHEET['push_N'] / rl.G:.0f} kgf + cả làn trượt xuống",
               "Cột K = 2 (công-xôn từ sàn), hệ số 3 Euler",
               "",
               "CHƯA TÍNH (không có số của hãng):",
               "  sức kẹp khớp HJ, rive giữ nẹp V chặn."]:
        yy -= 4.3
        sh.text(x0, yy, ln, size=5.8)
    yy -= 8
    sh.text(x0, yy, "THỬ TRƯỚC KHI DÙNG", size=7, weight="bold")
    for ln in ["1. Cân 1 thân thật, đo dày tấm.",
               "2. Xếp đầy 1 làn có lót PE, đẩy thử thân cuối:",
               "   cả cột phải đi đều, không dồn cong lên.",
               "3. Đẩy mạnh thân cuối 10 lần: thân đầu không",
               "   lật qua chặn, nẹp V chặn không cong.",
               "4. Để đầy 2 làn 4 giờ; vạch dấu sát mỗi khớp.",
               "5. Đạt nếu: khớp không lệch vạch, tấm không",
               "   võng / bung góc, bulông không lỏng."]:
        yy -= 4.3
        sh.text(x0, yy, ln, size=5.8)
    dpr.sheet_frame(sh, f"KHỐI LƯỢNG + TẢI {s.code}  (tờ 2/2)", f"Thân tham chiếu {m:g} kg; xem docs/{s.code}_tinh_tai.md",
                    scale=SCALE_TXT)
    return sh


def write_md(s, res, path):
    a = rl.ASSUME
    m = res["m"]
    L = [f"# Khối lượng và tải an toàn {s.code}", "",
         f"Giá door closer 2 làn tấm inox dốc ngược nhau, đẩy nối đuôi (`lib/dc_sheet_rack.py`). Script: "
         f"`freecadcmd scripts/draw_dc_sheet.py` (tính trong `lib/rack_loads.py`, hàm `dcs_run`). Bản vẽ: "
         f"`docs/drawings/{s.code}_2D.pdf` (tờ 1 bản vẽ A3 {SCALE_TXT}, tờ 2 khối lượng + tải).", ""]
    L += dpr.mass_md(res["mass"], [(f"Đầy tải ({res['full_kg'] / m:.0f} thân × {m:g} kg)", res["tip"]["full_kg"])])
    L += ["## Cách tính tải", "",
          f"- Thân door closer **{m:g} kg (giả định, chưa cân)**, {s.body_l:g}×{s.body_w:g}×{s.body_h:g}, nằm ngang làn, "
          f"{s.per_lane} thân/làn, 2 làn.",
          "- Mỗi làn 1 dải tấm gác trên 2 ống đỡ Ø28 tựa khớp HJ-10 ở 2 đầu (nửa thanh ngang G, P); tải làn chia cho 2 ống "
          "theo đòn bẩy quanh tâm thân.",
          "- Tấm giữa 2 ống đỡ: coi thân mềm, tải trải đều theo chiều dài thân (bảo thủ: thân cứng thì gác lên 2 ống).",
          f"- Ống chặn: lực tay đẩy {rl.SHEET['push_N'] / rl.G:.0f} kgf + trọng lượng cả làn theo dốc (bỏ qua ma sát), "
          "đặt ở mép trên nẹp V40 (bất lợi nhất), không kể viền tấm phía sau đỡ.",
          "- Cột giữa nhận phần tải của cả 2 làn.",
          f"- Hệ số tải động ×{a['dyn']:g}; ứng suất cho phép = giới hạn chảy / {a['sf']:g}.", "",
          f"## Kết quả (thân {m:g} kg)", "",
          "| Cấu kiện / kiểm tra | Giá trị | Cho phép | Tỉ số | Thân tối đa |", "|---|---:|---:|---:|---:|"]
    for c in res["checks"]:
        L.append(f"| {c.name}{' (' + c.note + ')' if c.note else ''} | {c.value:.1f} {c.unit} | {c.limit:.1f} | "
                 f"{c.ratio:.2f} | {min(c.m_allow, 999):.1f} kg |")
    g, tip = res["governing"], res["tip"]
    L += ["", f"**Quyết định:** {g.name} → mỗi thân tối đa **{min(g.m_allow, 999):.1f} kg**.", "",
          f"## Lực đẩy khi làn đầy ({s.per_lane} thân, dốc {s.slope_deg:g}°)", ""]
    for lab, lo, hi, f_lo, f_hi in res["push"]:
        L.append(f"- {lab} (ma sát {lo:g}–{hi:g}): ≈ {f_lo / rl.G:.1f}–{f_hi / rl.G:.1f} kgf.")
    L += [f"- Ma sát nhỏ hơn tan {s.slope_deg:g}° = {res['tan_a']:.3f} thì thân tự trượt xuống chặn: phải thử với thân thật.", "",
          "## Lật ngang", "",
          f"Đẩy ngang ở {tip['h']:.0f} mm: giá rỗng ≈ {tip['empty_N'] / rl.G:.0f} kgf, đầy ({tip['full_kg']:.0f} kg) ≈ "
          f"{tip['full_N'] / rl.G:.0f} kgf là nhấc chân 1 bên. Giá đặt tự do: không kéo / đẩy ngang mạnh khi rỗng.", "",
          "## Chưa tính / phải thử", "",
          "- Khối lượng thân thật, độ dày tấm thật (đang giả định).",
          "- Sức kẹp khớp HJ, rive giữ nẹp V chặn.",
          "- Thử: xếp đầy, đẩy thử thân cuối; đẩy mạnh 10 lần (thân đầu không lật qua chặn); để đầy 4 giờ."]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


def main():
    s = SheetRackSpec()
    b = SheetRackBuilder(s)
    comps = b.build()
    if os.environ.get("DCS_VIEW"):  # worker process, see project_all
        with open(os.environ["DCS_OUT"], "wb") as fh:
            pickle.dump(project_view(comps, os.environ["DCS_VIEW"]), fh)
        return
    rows = dpr.mass_table(comps)
    kg = sum(v for _, v in rows)
    res = rl.dcs_run(s, s.body_kg, kg)
    res["mass"] = rows
    for c in res["checks"]:
        print(f"  {c.name}: {c.value:.1f}/{c.limit:.1f} {c.unit} -> {c.m_allow:.1f} kg", flush=True)
    out_dir = os.path.join(REPO_ROOT, "docs", "drawings")
    os.makedirs(out_dir, exist_ok=True)
    s1 = sheet_drawing(s, b)
    s2 = sheet_loads(s, res)
    pdf = os.path.join(out_dir, f"{s.code}_2D.pdf")
    with PdfPages(pdf) as pp:
        pp.savefig(s1.fig)
        pp.savefig(s2.fig)
    s1.fig.savefig(os.path.join(out_dir, f"{s.code}_2D.png"), dpi=150)
    s2.fig.savefig(os.path.join(out_dir, f"{s.code}_2D_tai.png"), dpi=150)
    write_md(s, res, os.path.join(REPO_ROOT, "docs", f"{s.code}_tinh_tai.md"))
    print(f"  frame {kg:.1f} kg, governing {res['governing'].name}: {res['governing'].m_allow:.1f} kg", flush=True)
    print(f"  written {os.path.relpath(pdf, REPO_ROOT)} (+ PNG, md)", flush=True)


if __name__ in ("__main__", "draw_dc_sheet"):
    try:
        main()
    except Exception:
        import traceback

        traceback.print_exc()
        sys.exit(1)
