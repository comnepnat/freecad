"""Remaining AJ joints and Vimetco Ø28 aluminium accessories.

Logiform/Leanway codes: AJ-01B, AJ-03, AJ-05/05A/06/06A (swivels), AJ-07, AJ-08W, AJ-45W, ACS-70.
Vimetco-only items: VMC-AJ-10A-DL (dolly corner), VMC-AJ-HC (table-top clamp), VMC-EC-D28A
(inner end cap), VMC-EC-D28N (outer end cap), VMC-BS-2812A-M12 (M12 threaded insert).

Dimensions taken from the catalogue sheets: AJ-01B 63.1/29.3/20, AJ-03 45.9/68.9,
swivels 46/68.7/44.5/49.5/107.8 and 23/53.1/26.5/102.7, AJ-07 27.6/42, AJ-08W 82.2/64.5/37.8/27.6,
AJ-45W 79 × 79 / 31.1, ACS-70 55.5/69/32/26.6. Everything else is estimated from product photos.

Importing this module registers the extra sets in lib.al28.joints.SET_DEFS.
"""

import math
from typing import Dict, List

from FreeCAD import Vector
import Part

from lib.al28.config import Al28Config, PIPE_SPECS
from lib.al28.fasteners import make_hex_nut, make_socket_bolt
from lib.al28.joints import (
    BIG, COL_BOLT, COL_HALF_A, COL_HALF_B, COL_NUT, COL_PIPE, O, SET_DEFS, X, Y, Z,
    _axis_matrix, _clean, _comp, _placed, aj01_half, aj13_half, bolt_cut, cyl, dimple_cut,
    fastener_pair, half_space, nose_prism, pipe_along, pipe_envelope, xy_prism, ELBOW_BOLT,
)
from lib.al28.profiles import inner_face, make_al_pipe, outer_face

COL_PLASTIC = (0.93, 0.90, 0.80)
COL_WOOD = (0.82, 0.68, 0.48)
BISECTOR = Vector(1, 0, 1)


# ----------------------------------------------------------------------------- small helpers
def rot(s: Part.Shape, axis: Vector, ang: float, center: Vector = O) -> Part.Shape:
    s = s.copy()
    s.rotate(center, axis, ang)
    return s


def mv(s: Part.Shape, v: Vector) -> Part.Shape:
    s = s.copy()
    s.translate(v)
    return s


def box(x0, x1, y0, y1, z0, z1) -> Part.Shape:
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, Vector(x0, y0, z0))


def plug_solid(cfg: Al28Config, wall: float, s0: float, s1: float, d: Vector = X, origin: Vector = O,
               clearance: float = 0.15) -> Part.Shape:
    """Solid that fits inside a pipe of the given wall (inner profile minus clearance)."""
    f = inner_face(cfg, wall).makeOffset2D(-clearance, join=0)
    sol = f.extrude(Vector(0, 0, s1 - s0))
    sol.translate(Vector(0, 0, s0))
    return _placed(sol, _axis_matrix(d, origin))


def comps_pair(code_a: str, a: Part.Shape, code_b: str, b: Part.Shape) -> List[Dict]:
    ta, tb = ("_1", "_2") if code_a == code_b else ("", "")
    return [
        _comp(f"{code_a}{ta}".replace("-", "_"), f"{code_a}{ta}", a, COL_HALF_A, "joint", (0, 18, 0)),
        _comp(f"{code_b}{tb}".replace("-", "_"), f"{code_b}{tb}", b, COL_HALF_B, "joint", (0, -18, 0)),
    ]


def comps_fast(i: int, bolt: Part.Shape, nut: Part.Shape, d: int, length: float) -> List[Dict]:
    code = f"WB-06{int(length):02d}" if d == 6 else f"BT-08{int(length):02d}"
    nut_code = "Nu-0600" if d == 6 else "NT-0800"
    return [
        _comp(f"Bolt_{i}", f"{code}_M{d}x{int(length)}_{i}", bolt, COL_BOLT, "fastener", (0, 40, 0)),
        _comp(f"Nut_{i}", f"{nut_code}_M{d}_{i}", nut, COL_NUT, "fastener", (0, -40, 0)),
    ]


def comp_pipe(i: int, code: str, shape: Part.Shape, length: float) -> Dict:
    return _comp(f"Pipe_{i}", f"{code}_L{int(round(length))}_{i}", shape, COL_PIPE, "pipe")


def pipe_y(code: str, cfg: Al28Config, s0: float, s1: float) -> Part.Shape:
    """Pipe along +Y (built along X, turned +90° about Z)."""
    return rot(pipe_along(code, cfg, X, s0, s1), Z, 90.0)


def wall_of(pipe_code: str) -> float:
    return PIPE_SPECS[pipe_code].wall


# ============================================================================= AJ-01B
AJ01B_PLUG = 20.0


def aj01b_half(cfg: Al28Config, pipe_wall: float = 1.2) -> Part.Shape:
    """AJ-01B (Vimetco AJ-1B): T with internal plug – branch pipe slides over it, flush Ø28."""
    s0 = cfg.pipe_stop
    body = cyl(cfg.pipe_r, X, 0.0, s0).common(nose_prism(+1))
    body = body.fuse(plug_solid(cfg, pipe_wall, s0 - 1.0, s0 + AJ01B_PLUG))
    body = body.common(half_space(cfg))
    body = body.cut(pipe_envelope(cfg, Z, -BIG, BIG))
    body = body.cut(cyl(9.3, X, s0 + 2.0, s0 + AJ01B_PLUG + 1.0))
    body = body.cut(bolt_cut(cfg, cfg.bolt_offset, 0.0, 6.5))
    return _clean(body)


def set_aja01b(cfg, include_pipes, pipe_code):
    a = aj01b_half(cfg, wall_of(pipe_code))
    comps = comps_pair("AJ-01B", a, "AJ-01B", rot(a, X, 180))
    comps += comps_fast(1, *fastener_pair(cfg, cfg.bolt_offset, 0.0, 6.5, 20.0), 6, 20)
    if include_pipes:
        comps += [comp_pipe(1, pipe_code, pipe_along(pipe_code, cfg, Z, -90, 90), 180),
                  comp_pipe(2, pipe_code, pipe_along(pipe_code, cfg, X, cfg.pipe_stop, 150), 150 - cfg.pipe_stop)]
    return comps


# ============================================================================= AJ-03 (+ AJ-01 × 2)
SWAP_XY = Vector(1, -1, 0)  # normal of the plane x = y


def aj03_part(cfg: Al28Config) -> Part.Shape:
    """AJ-03: outer shell of a 3-way corner – wraps the through pipe and the outer halves of
    the +X and +Y branch sleeves; the inner halves are two AJ-01."""
    s0, s1, r, g = cfg.pipe_stop, cfg.sleeve_end, cfg.r_out, cfg.g2
    cx = cyl(r, X, 0.0, s1)
    body = cx.fuse(cx.mirror(O, SWAP_XY)).fuse(cyl(r, Z, -r, r))
    region = box(-BIG, BIG, -BIG, -g, -BIG, BIG).fuse(box(-BIG, -g, -BIG, BIG, -BIG, BIG))
    body = body.common(region)
    fx = pipe_envelope(cfg, X, s0, s1 + 5.0)
    fx = fx.fuse(cyl(cfg.dimple_d / 2.0, Y, -BIG, 0.0, Vector((s0 + s1) / 2.0, 0, 0)))
    fx = fx.fuse(bolt_cut(cfg, cfg.bolt_offset, 0.0, 9.0).mirror(O, Y))
    body = body.cut(pipe_envelope(cfg, Z, -BIG, BIG)).cut(fx).cut(fx.mirror(O, SWAP_XY))
    return _clean(body)


def set_aja03(cfg, include_pipes, pipe_code):
    a01 = aj01_half(cfg)
    a01_y = rot(rot(a01, X, 180), Z, 90)
    comps = comps_pair("AJ-01", a01, "AJ-01", a01_y)
    comps.append(_comp("AJ_03", "AJ-03", aj03_part(cfg), COL_HALF_B, "joint", (-14, -14, 0)))
    comps += comps_fast(1, *fastener_pair(cfg, cfg.bolt_offset, 0.0, 9.0, 25.0), 6, 25)
    b, n = fastener_pair(cfg, cfg.bolt_offset, 0.0, 9.0, 25.0)
    comps += comps_fast(2, rot(rot(b, X, 180), Z, 90), rot(rot(n, X, 180), Z, 90), 6, 25)
    if include_pipes:
        L = 150 - cfg.pipe_stop
        comps += [comp_pipe(1, pipe_code, pipe_along(pipe_code, cfg, Z, -90, 90), 180),
                  comp_pipe(2, pipe_code, pipe_along(pipe_code, cfg, X, cfg.pipe_stop, 150), L),
                  comp_pipe(3, pipe_code, pipe_y(pipe_code, cfg, cfg.pipe_stop, 150), L)]
    return comps


# ============================================================================= swivels AJ-05/05A/06/06A
BALL_R, NECK_R, DOME_R = 9.0, 5.5, 13.0
AJ05_BALL_X, AJ05_BODY_END = 44.0, 29.5
AJ05A_STOP, AJ05A_BODY_END = 30.1, 14.5
AJ06_STOP, AJ06_LEN, AJ06_BOLT, AJ06_SEAT = 26.5, 49.5, 14.0, 7.5
SOCKET_CONE = 55.0  # AJ-06A window half-angle -> ~17° free tilt for the Ø11 neck


def aj05_half(cfg: Al28Config) -> Part.Shape:
    """AJ-05: ball stud clamped to the side of a through pipe (T-swivel base)."""
    head = cyl(cfg.r_out, X, 0.0, AJ05_BODY_END).common(nose_prism(+1))
    body = head.fuse(cyl(NECK_R, X, AJ05_BODY_END - 1.5, AJ05_BALL_X))
    body = body.fuse(Part.makeSphere(BALL_R, Vector(AJ05_BALL_X, 0, 0)))
    body = body.common(half_space(cfg)).cut(pipe_envelope(cfg, Z, -BIG, BIG))
    body = body.cut(bolt_cut(cfg, cfg.bolt_offset, 0.0, 9.0))
    return _clean(body)


def aj05a_half(cfg: Al28Config) -> Part.Shape:
    """AJ-05A: ball stud on a pipe-end sleeve (inline swivel base). Ball centre at origin."""
    s_end = AJ05A_STOP + cfg.sleeve_len
    body = cyl(cfg.r_out, X, -s_end, -AJ05A_BODY_END).fuse(cyl(NECK_R, X, -AJ05A_BODY_END - 1.0, 0.0))
    body = body.fuse(Part.makeSphere(BALL_R)).common(half_space(cfg))
    body = body.cut(pipe_envelope(cfg, X * -1, AJ05A_STOP, s_end + 5.0))
    body = body.cut(bolt_cut(cfg, -21.5, 0.0, 9.0))
    body = body.cut(dimple_cut(cfg, Vector(-(AJ05A_STOP + s_end) / 2.0, 0, 0)))
    return _clean(body)


def aj06_half(cfg: Al28Config, round_window: bool = False) -> Part.Shape:
    """AJ-06 / AJ-06A: ball socket + pipe sleeve. Ball centre at origin, sleeve toward +X.

    AJ-06: slot window → swings ±80° in the XZ plane (hinge).
    AJ-06A: round cone window → tilts up to ~17° in any direction and spins on the ball.
    """
    body = Part.makeSphere(DOME_R).fuse(cyl(cfg.r_out, X, 0.0, AJ06_LEN)).common(half_space(cfg))
    body = body.cut(Part.makeSphere(BALL_R + 0.1))
    body = body.cut(pipe_envelope(cfg, X, AJ06_STOP, AJ06_LEN + 5.0))
    body = body.cut(bolt_cut(cfg, AJ06_BOLT, 0.0, AJ06_SEAT))
    body = body.cut(dimple_cut(cfg, Vector(AJ06_STOP + cfg.sleeve_len / 2.0, 0, 0)))
    if round_window:
        win = Part.makeCone(0.01, 40.0 * math.tan(math.radians(SOCKET_CONE)), 40.0, O, X * -1)
    else:
        win = box(-BIG, 2.0, -6.0, 6.0, -BIG, BIG)
    return _clean(body.cut(win))


def _swivel_set(cfg, include_pipes, pipe_code, t_mount: bool, round_window: bool,
                tilt: float, socket_bolt: float):
    if t_mount:
        ma, mcode, c, mb_x = aj05_half(cfg), "AJ-05", Vector(AJ05_BALL_X, 0, 0), cfg.bolt_offset
    else:
        ma, mcode, c, mb_x = aj05a_half(cfg), "AJ-05A", O, -21.5
    sa = aj06_half(cfg, round_window)
    scode = "AJ-06A" if round_window else "AJ-06"

    def place(s):  # socket frame -> global: tilt about Y, then move to the ball centre
        return mv(rot(s, Y, -tilt), c)

    comps = comps_pair(mcode, ma, mcode, rot(ma, X, 180))
    comps += [_comp(f"{scode}_1".replace("-", "_"), f"{scode}_1", place(sa), COL_HALF_A, "joint", (0, 18, 0)),
              _comp(f"{scode}_2".replace("-", "_"), f"{scode}_2", place(rot(sa, X, 180)), COL_HALF_B, "joint",
                    (0, -18, 0))]
    comps += comps_fast(1, *fastener_pair(cfg, mb_x, 0.0, 9.0, 25.0), 6, 25)
    b, n = fastener_pair(cfg, AJ06_BOLT, 0.0, AJ06_SEAT, socket_bolt)
    comps += comps_fast(2, place(b), place(n), 6, socket_bolt)
    if include_pipes:
        if t_mount:
            comps.append(comp_pipe(1, pipe_code, pipe_along(pipe_code, cfg, Z, -90, 90), 180))
        else:
            comps.append(comp_pipe(1, pipe_code, pipe_along(pipe_code, cfg, X * -1, AJ05A_STOP, 150), 150 - AJ05A_STOP))
        comps.append(comp_pipe(2, pipe_code, place(pipe_along(pipe_code, cfg, X, AJ06_STOP, 150)), 150 - AJ06_STOP))
    return comps


# ============================================================================= AJ-07 (crossing pipes)
AJ07_PITCH, AJ07_HW = 42.0, 13.8


def _xf07(s: Part.Shape) -> Part.Shape:
    """Local bolt frame (bolt along Y at origin) -> diagonal bolt at mid-height."""
    return mv(rot(s, Z, -135.0), Vector(0, 0, AJ07_PITCH / 2.0))


def aj07_half(cfg: Al28Config) -> Part.Shape:
    """AJ-07 (Vimetco AJ-6A): block between two crossing pipes (axes 42 apart), V-jaws in the
    grooves of both pipes, split on the vertical diagonal plane x = y."""
    w, h = AJ07_HW, AJ07_PITCH
    body = box(-w, w, -w, w, 0.0, h)
    low_v = Part.Face(Part.makePolygon([Vector(-BIG, 0, 0), Vector(-BIG, BIG, BIG), Vector(-BIG, -BIG, BIG),
                                        Vector(-BIG, 0, 0)])).extrude(Vector(2 * BIG, 0, 0))
    up_v = Part.Face(Part.makePolygon([Vector(0, -BIG, h), Vector(BIG, -BIG, h - BIG), Vector(-BIG, -BIG, h - BIG),
                                       Vector(0, -BIG, h)])).extrude(Vector(0, 2 * BIG, 0))
    split = rot(half_space(cfg), Z, -135.0)
    body = body.common(low_v).common(up_v).common(split)
    body = body.cut(pipe_envelope(cfg, X, -BIG, BIG))
    body = body.cut(mv(rot(pipe_envelope(cfg, X, -BIG, BIG), Z, 90), Vector(0, 0, h)))
    body = body.cut(_xf07(bolt_cut(cfg, 0.0, 0.0, 9.0)))
    return _clean(body)


def set_aja07(cfg, include_pipes, pipe_code):
    a = aj07_half(cfg)
    comps = comps_pair("AJ-07", a, "AJ-07", rot(a, Z, 180))
    b, n = fastener_pair(cfg, 0.0, 0.0, 9.0, 25.0)
    comps += comps_fast(1, _xf07(b), _xf07(n), 6, 25)
    if include_pipes:
        comps += [comp_pipe(1, pipe_code, pipe_along(pipe_code, cfg, X, -120, 120), 240),
                  comp_pipe(2, pipe_code, mv(pipe_y(pipe_code, cfg, -120, 120), Vector(0, 0, AJ07_PITCH)), 240)]
    return comps


# ============================================================================= AJ-08W
AJ08W_PITCH, AJ08W_R, AJ08W_BOLT = 82.2, 13.8, 18.9


def aj08w_half(cfg: Al28Config) -> Part.Shape:
    """AJ-08W: half-tube bridge between two parallel pipes 82.2 apart (inner grooves), 2 bolts."""
    c2 = AJ08W_PITCH / 2.0
    body = cyl(AJ08W_R, X, -c2, c2).common(half_space(cfg))
    body = body.common(xy_prism([(-(c2 + 1.0), -1.0), (c2 + 1.0, -1.0), (0.0, c2)]))  # |x| <= c2 - y
    for sx in (1.0, -1.0):
        body = body.cut(pipe_envelope(cfg, Z, -BIG, BIG, Vector(sx * c2, 0, 0)))
        body = body.cut(bolt_cut(cfg, sx * AJ08W_BOLT, 0.0, 7.5))
    body = body.cut(cyl(9.0, X, -11.5, 11.5))
    return _clean(body)


def set_aja08w(cfg, include_pipes, pipe_code):
    a = aj08w_half(cfg)
    comps = comps_pair("AJ-08W", a, "AJ-08W", rot(a, Z, 180))
    for i, sx in enumerate((1.0, -1.0), start=1):
        comps += comps_fast(i, *fastener_pair(cfg, sx * AJ08W_BOLT, 0.0, 7.5, 20.0), 6, 20)
    if include_pipes:
        for i, sx in enumerate((1.0, -1.0), start=1):
            comps.append(comp_pipe(i, pipe_code,
                                   pipe_along(pipe_code, cfg, Z, -90, 90, Vector(sx * AJ08W_PITCH / 2, 0, 0)), 180))
    return comps


# ============================================================================= AJ-45W (45° brace)
AJ45W_A, AJ45W_R, AJ45W_BOLT = 66.0, 15.55, 23.0
AJ45W_TRIM = (17.5, 53.3)  # clears an AJ-01 / AJ-13 at the frame corner


def aj45w_half(cfg: Al28Config) -> Part.Shape:
    """AJ-45W (Vimetco AJ-90A): 45° brace between a vertical (Z) and a horizontal (X) pipe.
    Each end hooks the 45° grooves of its pipe; one M6×20 per end."""
    a = AJ45W_A
    d = Vector(1, 0, -1).normalize()
    body = Part.makeCylinder(AJ45W_R, a * math.sqrt(2.0), Vector(0, 0, a), d)
    nose_x = Part.Face(Part.makePolygon([Vector(-BIG, -BIG, -BIG), Vector(-BIG, BIG, BIG), Vector(-BIG, -BIG, BIG),
                                         Vector(-BIG, -BIG, -BIG)])).extrude(Vector(2 * BIG, 0, 0))
    body = body.common(half_space(cfg)).common(nose_prism(+1)).common(nose_x)
    body = body.cut(pipe_envelope(cfg, Z, -BIG, BIG)).cut(pipe_envelope(cfg, X, -BIG, BIG))
    t0, t1 = AJ45W_TRIM
    body = body.cut(box(-BIG, t0, -BIG, BIG, -BIG, t1)).cut(box(-BIG, t1, -BIG, BIG, -BIG, t0))
    for bx, bz in ((AJ45W_BOLT, a - AJ45W_BOLT), (a - AJ45W_BOLT, AJ45W_BOLT)):
        body = body.cut(bolt_cut(cfg, bx, bz, 7.5, hex_angle=45.0))
    return _clean(body)


def set_aja45w(cfg, include_pipes, pipe_code):
    a = aj45w_half(cfg)
    comps = comps_pair("AJ-45W", a, "AJ-45W", rot(a, BISECTOR, 180))
    A = AJ45W_A
    for i, (bx, bz) in enumerate(((AJ45W_BOLT, A - AJ45W_BOLT), (A - AJ45W_BOLT, AJ45W_BOLT)), start=1):
        comps += comps_fast(i, *fastener_pair(cfg, bx, bz, 7.5, 20.0, 45.0), 6, 20)
    if include_pipes:
        # Frame corner closed by an AJA-01 (through pipe along X, branch up along Z) – demo only.
        t = lambda s: rot(s, Y, -90)  # noqa: E731
        c01 = aj01_half(cfg)
        comps += [_comp("AJ_01_1", "AJ-01_1", t(c01), COL_HALF_A, "joint"),
                  _comp("AJ_01_2", "AJ-01_2", t(rot(c01, X, 180)), COL_HALF_B, "joint")]
        b, n = fastener_pair(cfg, cfg.bolt_offset, 0.0, 9.0, 25.0)
        comps += comps_fast(3, t(b), t(n), 6, 25)
        comps += [comp_pipe(1, pipe_code, pipe_along(pipe_code, cfg, X, -90, 170), 260),
                  comp_pipe(2, pipe_code, pipe_along(pipe_code, cfg, Z, cfg.pipe_stop, 170), 170 - cfg.pipe_stop)]
    return comps


# ============================================================================= ACS-70 (caster seat)
ACS_PITCH = 55.5
ACS_BOLT_SEAT = -13.6  # under-head plane: 3 mm caster plate below the ACS-70


def acs70_part(cfg: Al28Config) -> Part.Shape:
    """ACS-70: one-piece caster seat dropped between two parallel pipes (pitch 55.5), lips on
    the pipe tops and jaws in the upper inner grooves; M8 bolt down to the caster plate."""
    c2 = ACS_PITCH / 2.0
    main = box(-13.6, 13.6, -10.6, 16.0, -16.0, 16.0)
    jaws = xy_prism([(-c2, 0.0), (c2, 0.0), (c2 - 12.0, 12.0), (-(c2 - 12.0), 12.0)], -16.0, 16.0)
    lips = box(-34.5, 34.5, 12.5, 16.0, -16.0, 16.0)
    body = main.fuse(jaws).fuse(lips)
    for sx in (1.0, -1.0):
        body = body.cut(pipe_envelope(cfg, Z, -BIG, BIG, Vector(sx * c2, 0, 0)))
    body = body.cut(box(-10.5, 10.5, 3.0, 30.0, -13.0, 13.0))  # open nut cavity
    body = body.cut(cyl(4.5, Y, -BIG, BIG))  # Ø9 bolt hole
    return _clean(body)


def set_acs70(cfg, include_pipes, pipe_code):
    comps = [_comp("ACS_70", "ACS-70", acs70_part(cfg), COL_HALF_A, "joint", (0, 18, 0))]
    bolt = mv(rot(make_socket_bolt(8, 35.0), X, -90), Vector(0, ACS_BOLT_SEAT, 0))
    nut = mv(rot(make_hex_nut(8), X, -90), Vector(0, 3.0, 0))
    comps += comps_fast(1, bolt, nut, 8, 35)
    if include_pipes:
        for i, sx in enumerate((1.0, -1.0), start=1):
            comps.append(comp_pipe(i, pipe_code,
                                   pipe_along(pipe_code, cfg, Z, -90, 90, Vector(sx * ACS_PITCH / 2, 0, 0)), 180))
    return comps


# ============================================================================= VMC-AJ-10A-DL (dolly corner)
DL_PLATE = (-16.5, 55.0, -20.5, -14.5)  # (min, max) in X and Z, then Y range
DL_STEM = (33.0, 33.0, 6.25)  # caster stem hole (x, z, r)


def dl_base(cfg: Al28Config) -> Part.Shape:
    """VMC-AJ-10A-DL base: lower elbow half (horizontal 90° corner) + caster plate with Ø12.5 hole."""
    lo, hi, y0, y1 = DL_PLATE
    lower = rot(aj13_half(cfg), BISECTOR, 180)
    plate = box(lo, hi, y0, y1, lo, hi)
    for d in (X, Z):
        plate = plate.cut(pipe_envelope(cfg, d, 0.0, BIG))
    bx, bz = ELBOW_BOLT
    plate = plate.cut(rot(bolt_cut(cfg, bx, bz, 8.5, hex_angle=45.0), BISECTOR, 180))
    body = lower.fuse(plate)
    for d in (X, Z):
        body = body.cut(pipe_envelope(cfg, d, cfg.pipe_stop, BIG))
    sx, sz, sr = DL_STEM
    body = body.cut(cyl(sr, Y, -BIG, BIG, Vector(sx, 0, sz)))
    return _clean(body)


def set_dolly(cfg, include_pipes, pipe_code):
    comps = [_comp("AJ_13", "AJ-13", aj13_half(cfg), COL_HALF_A, "joint", (0, 18, 0)),
             _comp("VMC_AJ_10A_DL", "VMC-AJ-10A-DL", dl_base(cfg), COL_HALF_B, "joint", (0, -18, 0))]
    bx, bz = ELBOW_BOLT
    comps += comps_fast(1, *fastener_pair(cfg, bx, bz, 8.5, 25.0, 45.0), 6, 25)
    if include_pipes:
        L = 150 - cfg.pipe_stop
        comps += [comp_pipe(1, pipe_code, pipe_along(pipe_code, cfg, X, cfg.pipe_stop, 150), L),
                  comp_pipe(2, pipe_code, pipe_along(pipe_code, cfg, Z, cfg.pipe_stop, 150), L)]
    return comps


# ============================================================================= VMC-AJ-HC (table-top clamp)
HC_FLANGE_X = (17.0, 21.0)
HC_BOLT_X = -21.0


def hc_half(cfg: Al28Config) -> Part.Shape:
    """VMC-AJ-HC / CLP-28: clamp on a pipe with a flat flange for screwing a table top (+X face)."""
    ring = cyl(17.5, Z, -16.0, 16.0)
    flange = box(HC_FLANGE_X[0], HC_FLANGE_X[1], -1.0, 20.0, -16.0, 16.0)
    web = box(10.0, HC_FLANGE_X[0] + 0.5, -1.0, 20.0, -16.0, 16.0)
    lug = box(-27.0, -15.0, -1.0, 11.0, -10.0, 10.0)
    body = ring.fuse(flange).fuse(web).fuse(lug).common(half_space(cfg))
    body = body.cut(pipe_envelope(cfg, Z, -BIG, BIG))
    body = body.cut(cyl(2.25, X, 0.0, 40.0, Vector(0, 14.0, 0)))  # Ø4.5 wood-screw hole
    body = body.cut(cyl(4.2, X, 0.0, HC_FLANGE_X[0] - 0.01, Vector(0, 14.0, 0)))  # screw-head clearance
    body = body.cut(bolt_cut(cfg, HC_BOLT_X, 0.0, 6.0))
    return _clean(body)


def set_hc(cfg, include_pipes, pipe_code):
    a = hc_half(cfg)
    comps = comps_pair("VMC-AJ-HC", a, "VMC-AJ-HC", rot(a, X, 180))
    comps += comps_fast(1, *fastener_pair(cfg, HC_BOLT_X, 0.0, 6.0, 20.0), 6, 20)
    if include_pipes:
        comps.append(comp_pipe(1, pipe_code, pipe_along(pipe_code, cfg, Z, -90, 90), 180))
        comps.append(_comp("Table_top", "Mat_ban_MDF_18", box(21.0, 39.0, -70.0, 70.0, -90.0, 90.0),
                           COL_WOOD, "pipe"))
    for c in comps:  # flange toward -X so the default preview view shows the clamp, not the board
        c["shape"] = rot(c["shape"], Z, 180)
    return comps


# ============================================================================= end caps & insert
def ec_d28a(cfg: Al28Config, wall: float = 1.2) -> Part.Shape:
    """VMC-EC-D28A: plastic inner end cap. Pipe end at z = 0, cap head z ∈ [0, 3]."""
    head = outer_face(cfg).extrude(Vector(0, 0, 3.0))
    plug = plug_solid(cfg, wall, -12.0, 0.5, Z, clearance=0.1)
    core = plug_solid(cfg, wall, -12.5, -1.0, Z, clearance=1.6)
    return _clean(head.fuse(plug).cut(core))


def ec_d28n(cfg: Al28Config) -> Part.Shape:
    """VMC-EC-D28N: plastic outer cap (cup) over the pipe end. Pipe end at z = 0."""
    cup = cyl(15.6, Z, -15.0, 2.5).fuse(Part.makeSphere(15.6, Vector(0, 0, 2.5)).common(box(-20, 20, -20, 20, 2.5, 6.0)))
    return _clean(cup.cut(pipe_envelope(cfg, Z, -20.0, 0.0)))


def bs2812a_m12(cfg: Al28Config, wall: float = 1.2) -> Part.Shape:
    """VMC-BS-2812A-M12: die-cast threaded insert (M12) for leveling feet and casters, for pipe
    D28×T1.2. Pipe end at z = 0 (pipe goes +Z), flange z ∈ [-3, 0]. Thread drawn as Ø10.6 core."""
    flange = cyl(cfg.pipe_r, Z, -3.0, 0.0)
    plug = plug_solid(cfg, wall, -0.5, 25.0, Z, clearance=0.1)
    return _clean(flange.fuse(plug).cut(cyl(5.3, Z, -10.0, 30.0)))  # Ø10.6 ≈ M12×1.25 minor Ø


def _single(code, shape, color, pipe_s0, pipe_s1):
    def build(cfg, include_pipes, pipe_code):
        comps = [_comp(code.replace("-", "_"), code, shape(cfg, wall_of(pipe_code)) if shape is not ec_d28n
                       else shape(cfg), color, "joint", (0, 0, 15))]
        if include_pipes:
            comps.append(comp_pipe(1, pipe_code, pipe_along(pipe_code, cfg, Z, pipe_s0, pipe_s1), pipe_s1 - pipe_s0))
        return comps
    return build


# ============================================================================= registry
EXTRA_SETS: Dict[str, Dict] = {
    "AJA-01B": {"custom": set_aja01b, "desc": "Chữ T chốt trong (VMC-AJ-1B), ống nhánh lồng ngoài"},
    "AJA-03": {"custom": set_aja03, "desc": "Góc 3 chiều: AJ-03 + 2× AJ-01"},
    "AJA-05": {"custom": lambda c, i, p: _swivel_set(c, i, p, True, False, 30.0, 20.0),
               "desc": "Khớp xoay chữ T: AJ-05 + AJ-06 (bản lề, demo nghiêng 30°)"},
    "AJA-05A": {"custom": lambda c, i, p: _swivel_set(c, i, p, True, True, 15.0, 20.0),
                "desc": "Khớp xoay chữ T: AJ-05 + AJ-06A (cầu, demo 15°)"},
    "AJA-06": {"custom": lambda c, i, p: _swivel_set(c, i, p, False, False, 45.0, 25.0),
               "desc": "Khớp xoay nối thẳng: AJ-05A + AJ-06 (demo 45°)"},
    "AJA-06A": {"custom": lambda c, i, p: _swivel_set(c, i, p, False, True, 15.0, 25.0),
                "desc": "Khớp xoay nối thẳng: AJ-05A + AJ-06A (demo 15°)"},
    "AJA-07": {"custom": set_aja07, "desc": "Kẹp 2 ống bắt chéo, tâm cách 42 (VMC-AJ-6A)"},
    "AJA-08W": {"custom": set_aja08w, "desc": "Thanh nối 2 ống song song, tâm cách 82.2"},
    "AJA-45W": {"custom": set_aja45w, "desc": "Thanh giằng chéo 45° (VMC-AJ-90A), demo kèm AJA-01"},
    "ACS-70": {"custom": set_acs70, "desc": "Đế lắp bánh xe giữa 2 ống (bulông M8×35)"},
    "VMC-AJ-10A-DL": {"custom": set_dolly, "desc": "Góc dolly Vimetco: AJ-13 + đế bánh xe"},
    "VMC-AJ-HC": {"custom": set_hc, "desc": "Khớp gắn mặt bàn Vimetco (CLP-28)"},
    "VMC-EC-D28A": {"custom": _single("VMC-EC-D28A", ec_d28a, COL_PLASTIC, -120, 0),
                    "desc": "Nắp bịt đầu ống nhựa (lắp trong)"},
    "VMC-EC-D28N": {"custom": _single("VMC-EC-D28N", ec_d28n, COL_PLASTIC, -120, 0),
                    "desc": "Nắp bịt đầu ống nhựa (chụp ngoài)"},
    "VMC-BS-2812A-M12": {"custom": _single("VMC-BS-2812A-M12", bs2812a_m12, (0.25, 0.25, 0.27), 0, 120),
                         "desc": "Bích ren M12 lắp chân tăng chỉnh / bánh xe"},
}
SET_DEFS.update(EXTRA_SETS)
