"""Safe-load check of FR-2200-1L-PR (lib/flow_rack_pr.py): rails, support pipes, posts, feet, stops, tipping.

Hand-calculation level (beam theory), every member checked with the geometry of the spec, the
crates rolled over every position of each span (10 mm steps). Pure Python + numpy so the same
numbers feed docs/FR-2200-1L-PR_tinh_tai.md and the load table of the 2D drawing.

Assumptions (no manufacturer load data available here; see ASSUME):
  - Placon PL-401F channel: steel, fy 205 MPa, E 200 GPa; section measured on the model
    (A 140 mm2, I 19 858 mm4, neutral axis 12.66 mm above the underside, 34 mm high).
  - Pipe VMC-SUS-D2808: SUS201 Ø28 x 0.8, fy 275 MPa (0.2 % proof, JIS G4305), E 193 GPa.
  - Allowable stress fy / 1.67; crate load x 1.5 (placing, rolling); rail deflection <= L / 300
    under the static load.
  - Joint clamps (HJ, PM) and rollers: no published capacity here -> not calculated, load test.
"""

import math
from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np

G = 9.81
ASSUME = {
    "placon_fy": 205.0, "placon_E": 200e3, "placon_A": 139.9, "placon_I": 19858.0, "placon_c": 34.0 - 12.66,
    "pipe_fy": 275.0, "pipe_E": 193e3, "pipe_D": 28.0, "pipe_t": 0.8,
    "sf": 1.67, "dyn": 1.5, "defl": 300.0,
    "empty_crate_kg": 2.0,
    "roll_resist": 0.015,  # rolling resistance of the plastic rollers (fraction of the weight)
    "k_stop": (100.0, 300.0),  # N/mm, stop pipe + crate wall in series, assumed range (impact)
    "k_stop_dc": ((50.0, "có đệm cao su 3–5 mm"), (300.0, "ống trần, thân kim loại")),
}


def pipe_section(D=28.0, t=0.8) -> Tuple[float, float, float]:
    d = D - 2 * t
    A = math.pi / 4 * (D ** 2 - d ** 2)
    I = math.pi / 64 * (D ** 4 - d ** 4)
    return A, I, I / (D / 2)


# ----------------------------------------------------------------------------- beams
class Beam:
    """Rail on simple supports at 0 and L, optionally a rigid support at xm (continuous)."""

    def __init__(self, L: float, EI: float, xm: float = None, n: int = 1501):
        self.L, self.EI, self.xm = L, EI, xm
        self.x = np.linspace(0.0, L, n)
        self.dx = self.x[1] - self.x[0]
        if xm is not None:
            self.Mu, self.yu = self._ss(self._point(xm, 1.0))

    def _point(self, a, P):
        q = np.zeros_like(self.x)
        q[int(round(a / self.dx))] = P / self.dx
        return q

    def _ss(self, q):
        x, L, dx = self.x, self.L, self.dx
        R0 = np.trapezoid(q * (L - x), x) / L
        V = R0 - np.cumsum(q) * dx
        M = np.concatenate([[0.0], np.cumsum((V[:-1] + V[1:]) / 2) * dx])
        th = np.cumsum(M) * dx
        y = np.cumsum(th) * dx
        y = (y - x / L * y[-1]) / self.EI  # sagging positive (downwards)
        return M, y

    def solve(self, q) -> Dict[str, float]:
        """q: N/mm along the rail. Max |M|, max deflection, support reactions."""
        M, y = self._ss(q)
        total = np.trapezoid(q, self.x)
        R_end0 = np.trapezoid(q * (self.L - self.x), self.x) / self.L
        Rm = 0.0
        if self.xm is not None:
            k = int(round(self.xm / self.dx))
            Rm = y[k] / self.yu[k]
            M = M - Rm * self.Mu
            y = y - Rm * self.yu
            R_end0 -= Rm * (self.L - self.xm) / self.L
        return {"M": float(np.abs(M).max()), "y": float(np.abs(y).max()), "R0": float(R_end0),
                "R1": float(total - R_end0 - Rm), "Rm": float(Rm)}

    def envelope(self, w_per_mm: float, patches: List[Tuple[float, float]], step: float = 10.0):
        """Moving pattern of loaded patches (start, length relative to the pattern start), every position."""
        span = max(s + l for s, l in patches)
        out = {"M": 0.0, "y": 0.0, "R0": 0.0, "R1": 0.0, "Rm": 0.0}
        for t in np.arange(0.0, max(self.L - span, 0.0) + 1e-6, step):
            q = np.zeros_like(self.x)
            for s, l in patches:
                q[(self.x >= t + s) & (self.x <= t + s + l)] = w_per_mm
            r = self.solve(q)
            for k in out:
                out[k] = max(out[k], r[k])
        return out


@dataclass
class Check:
    name: str
    value: float  # at the reference crate mass
    limit: float
    unit: str
    m_allow: float  # crate mass (kg) that reaches the limit
    note: str = ""

    @property
    def ratio(self) -> float:
        return self.value / self.limit


def rail_checks(s, m: float) -> Tuple[List[Check], Dict]:
    """All rail spans of both levels, crates rolled over every position."""
    a = ASSUME
    EI = a["placon_E"] * a["placon_I"]
    Z = a["placon_I"] / a["placon_c"]
    allow = a["placon_fy"] / a["sf"]
    L_c, gap = s.crate_obj.L, 2.0
    checks, reac = [], {}
    w1 = m * G / 2.0 / L_c  # N/mm per rail (crate on 2 rails), static
    pats = [[(0.0, L_c)], [(0.0, L_c), (L_c + gap, L_c)]]
    for level, name in (("feed", "tiến"), ("return", "hồi")):
        for k, (x0, x1, ang) in enumerate(s.spans(level)):
            mids = [xm for xm in s.mid_lines if x0 < xm < x1]
            L = (x1 - x0) / math.cos(ang)
            xm = (mids[0] - x0) / math.cos(ang) if mids else None
            beam = Beam(L, EI, xm)
            env = {"M": 0.0, "y": 0.0, "R0": 0.0, "R1": 0.0, "Rm": 0.0}
            for p in pats:
                if sum(l for _, l in p) + (len(p) - 1) * gap <= L:
                    e = beam.envelope(w1, p)
                    for kk in env:
                        env[kk] = max(env[kk], e[kk])
            tag = f"Ray tầng {name} {x0:.0f}→{x1:.0f}" + (" (đỡ giữa)" if mids else "")
            sig = env["M"] * a["dyn"] / Z
            checks.append(Check(tag + ": ứng suất", sig, allow, "MPa", m * allow / sig))
            lim = (L / 2 if mids else L) / a["defl"]
            checks.append(Check(tag + ": độ võng", env["y"], lim, "mm", m * lim / env["y"]))
            reac[(level, k)] = env
            if mids:  # same span with the mid pipe not touching (foot not adjusted)
                e2 = {"M": 0.0, "y": 0.0}
                b2 = Beam(L, EI)
                for p in pats:
                    if sum(l for _, l in p) + (len(p) - 1) * gap <= L:
                        e = b2.envelope(w1, p)
                        e2 = {kk: max(e2[kk], e[kk]) for kk in e2}
                sig2 = e2["M"] * a["dyn"] / Z
                checks.append(Check(tag.replace(" (đỡ giữa)", "") + " nếu ống giữa không chạm: ứng suất", sig2, allow,
                                    "MPa", m * allow / sig2, "chân cột giữa chưa chỉnh"))
    return checks, reac


def pipe_beam_checks(s, m: float, reac: Dict) -> List[Check]:
    """Cross pipes between the two posts of a line: rail loads at 236 - offset from each post,
    simply supported (the T joints are clamps, taken as pins: conservative)."""
    a = ASSUME
    _, I, Z = pipe_section(a["pipe_D"], a["pipe_t"])
    allow = a["pipe_fy"] / a["sf"]
    span = s.ys[-1] - s.ys[0]
    out = []
    # mid supports: rails of the long span (rail_offset)
    for level, name in (("feed", "tiến"), ("return", "hồi")):
        for k, (x0, x1, ang) in enumerate(s.spans(level)):
            if not any(x0 < xm < x1 for xm in s.mid_lines):
                continue
            off = s.rail_offset if k % 2 == 0 else s.op_rail_offset
            P = reac[(level, k)]["Rm"] * a["dyn"]
            arm = span / 2 - off
            sig = P * arm / Z
            out.append(Check(f"Ống đỡ giữa nhịp tầng {name}", sig, allow, "MPa", m * allow / sig))
    # hook / stop pipes on the rail lines: every rail end on that line
    for level, name in (("feed", "tiến"), ("return", "hồi")):
        spans = s.spans(level)
        for x in s.rail_lines:
            M = 0.0
            for k, (x0, x1, ang) in enumerate(spans):
                off = s.rail_offset if k % 2 == 0 else s.op_rail_offset
                arm = span / 2 - off
                if abs(x - x0) < 1e-6:
                    M += reac[(level, k)]["R0"] * a["dyn"] * arm
                if abs(x - x1) < 1e-6:
                    M += reac[(level, k)]["R1"] * a["dyn"] * arm
            if M > 0:
                sig = M / Z
                out.append(Check(f"Ống đỡ đầu ray tầng {name} x = {x:.0f}", sig, allow, "MPa", m * allow / sig))
    return out


def stop_impact(s, m: float) -> Dict:
    """Crate rolling into the stop from the top of the slope (empty queue): energy method,
    force shared by the two PM-4010BR plates at the rails (rail_offset), stop pipe pinned."""
    a = ASSUME
    _, I, Z = pipe_section(a["pipe_D"], a["pipe_t"])
    L_roll = s.x_op - s.crate_obj.L
    drop = L_roll * (math.sin(s.a) - a["roll_resist"] * math.cos(s.a))
    v = math.sqrt(max(2 * G * drop / 1000.0, 0.0))
    E = 0.5 * m * v * v  # J
    arm = (s.ys[-1] - s.ys[0]) / 2 - s.rail_offset
    out = {"v": v, "E": E, "cases": []}
    for k in a["k_stop"]:
        F = math.sqrt(2 * E * 1000.0 * k)
        sig = F / 2 * arm / Z
        out["cases"].append((k, F, sig))
    return out


def post_checks(s, m: float, reac: Dict, frame_kg: float) -> List[Check]:
    a = ASSUME
    A, I, Z = pipe_section(a["pipe_D"], a["pipe_t"])
    allow = a["pipe_fy"] / a["sf"]
    # heaviest post line: sum of the rail reactions arriving on it, half to each post
    loads = {}
    for level in ("feed", "return"):
        for k, (x0, x1, ang) in enumerate(s.spans(level)):
            r = reac[(level, k)]
            loads[x0] = loads.get(x0, 0.0) + 2 * r["R0"]
            loads[x1] = loads.get(x1, 0.0) + 2 * r["R1"]
            for xm in s.mid_lines:
                if x0 < xm < x1:
                    loads[xm] = loads.get(xm, 0.0) + 2 * r["Rm"]
    n_posts = len(s.xs) * len(s.ys)
    P = max(loads.values()) / 2 * a["dyn"] + frame_kg * G / n_posts * 1.5
    Lk = 2.0 * s.post_top  # sway frame, post taken as a cantilever from the floor (conservative)
    Pcr = math.pi ** 2 * a["pipe_E"] * I / Lk ** 2
    out = [Check("Cột: nén (ứng suất)", P / A, allow, "MPa", m * (allow * A) / P),
           Check("Cột: mất ổn định (lực tới hạn Euler, hệ số 3)", P, Pcr / 3.0, "N", m * (Pcr / 3.0) / P,
                 f"chiều dài tính toán {Lk:.0f} mm (K = 2)")]
    foot = P  # VMC-LFM-60 M12 stud in compression: far below any limit, reported as load
    out.append(Check("Chân M12: tải 1 chân", foot / G, 300.0, "kg", m * 300.0 / (foot / G),
                     "giới hạn 300 kg/chân giả định, chưa có số của hãng"))
    return out


def tipping(s, frame_kg: float, m: float) -> Dict:
    """Side push (across the lane) at the top-level roller height that lifts one side of feet."""
    half = (s.ys[-1] - s.ys[0]) / 2
    h = s.rt("feed", s.lp)
    full = frame_kg + 3 * m + 3 * ASSUME["empty_crate_kg"]
    return {"h": h, "empty_N": frame_kg * G * half / h, "full_N": full * G * half / h, "full_kg": full}


def run(s, m: float, frame_kg: float) -> Dict:
    rails, reac = rail_checks(s, m)
    pipes = pipe_beam_checks(s, m, reac)
    posts = post_checks(s, m, reac, frame_kg)
    allc = rails + pipes + posts
    gov = min(allc, key=lambda c: c.m_allow)
    return {"m": m, "checks": allc, "reac": reac, "impact": stop_impact(s, m), "tip": tipping(s, frame_kg, m),
            "governing": gov, "frame_kg": frame_kg}


# ----------------------------------------------------------------------------- DC-xxxx-4L-PR
def dc_run(s, m: float, frame_kg: float) -> Dict:
    """Door closer FIFO rack (lib/dc_rack.py): one Placon per lane hanging in PM-4010BR at both
    ends (beams P and G), bodies of m kg each lying lengthwise on the one rail."""
    a = ASSUME
    EI = a["placon_E"] * a["placon_I"]
    Zr = a["placon_I"] / a["placon_c"]
    allow_r = a["placon_fy"] / a["sf"]
    A_p, I_p, Z_p = pipe_section(a["pipe_D"], a["pipe_t"])
    allow_p = a["pipe_fy"] / a["sf"]
    L = s.lp / math.cos(s.a)
    w = m * G / s.body_l  # N/mm on the single rail
    beam = Beam(L, EI)
    env = {"M": 0.0, "y": 0.0, "R0": 0.0, "R1": 0.0, "Rm": 0.0}
    for n in range(1, s.per_lane + 1):
        pat = [(k * (s.body_l + s.body_gap), s.body_l) for k in range(n)]
        e = beam.envelope(w, pat)
        env = {k: max(env[k], e[k]) for k in env}
    checks = []
    sig = env["M"] * a["dyn"] / Zr
    checks.append(Check(f"Ray làn (1 ray, nhịp {L:.0f}): ứng suất", sig, allow_r, "MPa", m * allow_r / sig))
    lim = L / a["defl"]
    checks.append(Check("Ray làn: độ võng", env["y"], lim, "mm", m * lim / env["y"]))
    # cross beams: one beam carries the BR ends of 2 lanes (P: exits, G: entries), pinned at the posts
    span = s.ys[-1] - s.ys[0]
    R = max(env["R0"], env["R1"]) * a["dyn"]
    for name, group in (("P (đầu ra, chặn)", "B"), ("G (đầu vào)", "A")):
        ycs = [yc for nm, yc in s.lanes() if nm.startswith(group)]
        M = max(sum(R * min(y, yc) * (span - max(y, yc)) / span for yc in ycs) for y in ycs)
        sig = M / Z_p
        checks.append(Check(f"Thanh ngang {name}", sig, allow_p, "MPa", m * allow_p / sig))
    lanes = s.lanes_a + s.lanes_b
    full = lanes * s.per_lane * m
    P = (full * G * a["dyn"] + frame_kg * G * 1.5) / 4
    Lk = 2.0 * s.post_top
    Pcr = math.pi ** 2 * a["pipe_E"] * I_p / Lk ** 2
    checks.append(Check("Cột: nén (ứng suất)", P / A_p, allow_p, "MPa", m * allow_p * A_p / max(P - frame_kg * G * 1.5 / 4, 1e-9)))
    checks.append(Check("Cột: mất ổn định (Euler, hệ số 3)", P, Pcr / 3.0, "N",
                        m * (Pcr / 3.0 - frame_kg * G * 1.5 / 4) / max(P - frame_kg * G * 1.5 / 4, 1e-9),
                        f"chiều dài tính toán {Lk:.0f} mm (K = 2)"))
    checks.append(Check("Chân M12: tải 1 chân", P / G, 300.0, "kg", m * (300.0 - frame_kg * 1.5 / 4) / max(P / G - frame_kg * 1.5 / 4, 1e-9),
                        "giới hạn 300 kg/chân giả định"))
    # impact of one body at the exit stop (empty lane, from the entry end)
    L_roll = s.lp - s.entry_x - s.exit_clear - s.body_l
    drop = L_roll * (math.sin(s.a) - a["roll_resist"] * math.cos(s.a))
    v = math.sqrt(max(2 * G * drop / 1000.0, 0.0))
    E = 0.5 * m * v * v
    yc = min((yc for nm, yc in s.lanes()), key=lambda y: abs(y - span / 2))
    cases = []
    for k, lab in a["k_stop_dc"]:
        F = math.sqrt(2 * E * 1000.0 * k)
        cases.append((k, F, F * yc * (span - yc) / span / Z_p, lab))
    half = span / 2
    h = s.rt("A", 0.0)
    tip = {"h": h, "empty_N": frame_kg * G * half / h, "full_kg": frame_kg + full,
           "full_N": (frame_kg + full) * G * half / h}
    gov = min(checks, key=lambda c: c.m_allow)
    return {"m": m, "checks": checks, "impact": {"v": v, "E": E, "cases": cases}, "tip": tip, "governing": gov,
            "frame_kg": frame_kg, "full_kg": full, "rail_env": env}


# ----------------------------------------------------------------------------- DC-xxxx-2S-PR (sheet lanes)
SHEET = {"fy": 205.0,  # stainless sheet (SUS201/304 annealed, conservative)
         "mu": (("đáy thùng PP trên inox trần", 0.25, 0.35), ("đáy thùng PP trên lót UHMW-PE", 0.15, 0.25)),
         "push_N": 150.0}  # max hand push on the last bin (assumed 15 kgf)


def dcs_run(s, frame_kg: float) -> Dict:
    """Door closer rack, A3 bins pushed on 2 sloped sheet strips (lib/dc_sheet_rack.py).
    The load unit m is one full bin (gross kg); Check.m_allow is the largest gross bin mass."""
    a = ASSUME
    m = s.bin_gross_kg
    A_p, I_p, Z_p = pipe_section(a["pipe_D"], a["pipe_t"])
    allow_p = a["pipe_fy"] / a["sf"]
    n, L, H = s.per_lane, s.L, s.half_w
    lb, wb = s.bin_base
    sa, ca = math.sin(s.a), math.cos(s.a)
    checks = []
    # support pipes: lever rule with the bin shifted sideways as far as the lane walls allow
    ys = s.supports_y("B")  # lane B: Y counts from its outer post
    yc = s.lane_center("B")
    span = abs(ys[1] - ys[0])
    share = (max(abs(ys[1] - yc), abs(ys[0] - yc)) + s.side_play / 2.0) / span
    w = m * G * share / lb  # N/mm along the pipe under one bin
    beam = Beam(L, a["pipe_E"] * I_p)
    env = {"M": 0.0, "y": 0.0, "R0": 0.0, "R1": 0.0, "Rm": 0.0}
    for k in range(1, n + 1):
        e = beam.envelope(w, [(i * s.bin_pitch, lb) for i in range(k)])
        env = {kk: max(env[kk], e[kk]) for kk in env}
    sig = env["M"] * a["dyn"] / Z_p
    checks.append(Check(f"Ống đỡ tấm (nhịp {L:.0f}, {share * 100:.0f} % tải làn): ứng suất", sig, allow_p, "MPa",
                        m * allow_p / sig, "thùng lệch hết 1 bên"))
    lim = L / a["defl"]
    checks.append(Check("Ống đỡ tấm: độ võng", env["y"], lim, "mm", m * lim / env["y"]))
    # sheet between the 2 support pipes, bin load spread over its base (conservative: a stiff base bridges)
    allow_s = SHEET["fy"] / a["sf"]
    sig = m * G * a["dyn"] / (lb * wb) * span ** 2 / 8.0 / (s.sheet_t ** 2 / 6.0)
    checks.append(Check(f"Tấm inox {s.sheet_t:g} mm giữa 2 ống đỡ (cách {span:.0f})", sig, allow_s, "MPa",
                        m * allow_s / sig, "coi đáy thùng mềm, bảo thủ"))
    # half cross beam (G or P): the 2 pipe reactions of one lane end, pinned at its 2 posts
    R1 = max(env["R0"], env["R1"]) * a["dyn"]
    R2 = R1 * (1 - share) / share
    loads = ((R2, ys[0]), (R1, ys[1]))  # bins shifted towards the middle post
    M = max(sum(r * min(y, yy) * (H - max(y, yy)) / H for r, yy in loads) for y in ys)
    checks.append(Check(f"Thanh ngang G / P (nhịp {H:.0f})", M / Z_p, allow_p, "MPa", m * allow_p / (M / Z_p)))
    # exit rim as the stop: hand push + lane weight down the slope (friction ignored) at the rim top
    arm = s.rim_h - s.sheet_t
    F = (SHEET["push_N"] + n * m * G * sa) * a["dyn"]
    Zr = wb * s.sheet_t ** 2 / 6.0
    checks.append(Check(f"Viền {s.rim_h:g} mm chặn đầu ra", F * arm / Zr, allow_s, "MPa",
                        (allow_s * Zr / (a["dyn"] * arm) - SHEET["push_N"]) / (n * G * sa),
                        f"tay đẩy {SHEET['push_N'] / G:.0f} kgf + cả làn trượt, đặt ở mép viền"))
    # posts: the middle post takes its share of both lanes
    full = 2 * n * m
    Pf = frame_kg * G * 1.5 / 6
    P = 2 * sum(r * yy / H for r, yy in loads) + Pf
    Lk = 2.0 * s.post_top
    Pcr = math.pi ** 2 * a["pipe_E"] * I_p / Lk ** 2
    checks.append(Check("Cột giữa: nén (ứng suất)", P / A_p, allow_p, "MPa", m * (allow_p * A_p - Pf) / (P - Pf)))
    checks.append(Check("Cột giữa: mất ổn định (Euler, hệ số 3)", P, Pcr / 3.0, "N", m * (Pcr / 3.0 - Pf) / (P - Pf),
                        f"chiều dài tính toán {Lk:.0f} mm (K = 2)"))
    checks.append(Check("Chân M12: tải 1 chân", P / G, 300.0, "kg", m * (300.0 - Pf / G) / ((P - Pf) / G),
                        "giới hạn 300 kg/chân giả định"))
    push = []
    for lab, lo, hi in SHEET["mu"]:
        f = [max(n * m * G * (mu * ca - sa), 0.0) for mu in (lo, hi)]
        push.append((lab, lo, hi, f[0], f[1]))
    # first bin tipping over the exit rim, pushed at the lip by the bin behind (slope included)
    front = s._bin_wall(arm)[0] / 2.0
    lip, zc = s.bin_top, s.bin_cog
    f_tip = m * G * (ca * front - sa * (zc - arm)) / (lip - arm)
    h = s.surface("A", s.sheet_end_clear)
    half = s.width / 2
    tip = {"h": h, "empty_N": frame_kg * G * half / h, "full_kg": frame_kg + full,
           "full_N": (frame_kg + full) * G * half / h}
    gov = min(checks, key=lambda c: c.m_allow)
    return {"m": m, "checks": checks, "push": push, "tan_a": math.tan(s.a), "tip": tip, "governing": gov,
            "frame_kg": frame_kg, "full_kg": full, "stop_F": F, "bin_tip_N": f_tip}
