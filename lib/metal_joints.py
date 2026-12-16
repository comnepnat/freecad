"""Logiform / Leanway metal joints (H-xx parts, HJ-xx sets) for Ø28 lean pipe.

Simplified stamped-steel models built from the catalogue photos and the few
dimensions printed there (Ø33 OD, 65 arm, 30 insertion, part weights). Shapes
the catalogue does not dimension (neck width, bolt position, ears, pads, slots)
reuse the HJ-2 conventions and are marked as assumptions until real drawings
replace them.

Conventions (same as HJ-2):
  - Pipe Ø28, sheet 2.5 mm -> joint OD Ø33.
  - A joint made of two halves is split by the XZ plane with a 2.4 mm gap:
    piece(+1) is the y >= +1.2 half (the catalogue part), piece(-1) its partner.
  - Socket arms: flattened neck (|y| <= 9) from the joint centre to a 60 deg flare,
    full sleeve from the pipe stop to the arm end. Clamp bolt M6 along Y in the neck.
"""

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import FreeCAD
from FreeCAD import Placement, Rotation, Vector
import Part

from lib.config import LeanPipeConfig
from lib.fasteners import make_bolt_wb0625, make_nut_nu0600, make_socket_screw

CFG = LeanPipeConfig.from_env()  # WALL_THICKNESS / PIPE_OD / PIPE_WALL env overrides
T = CFG.wall_thickness  # 2.5
R_I = CFG.pipe_r  # 14.0
R_O = CFG.r_out  # 16.5
G2 = CFG.split_half  # 1.2 (half of the 2.4 split gap)
NECK_O = CFG.neck_outer_y  # 9.0
NECK_I = CFG.neck_inner_y  # 6.5
HOLE_R = CFG.bolt_hole_d / 2.0  # Ø6.5
CLEAR_R = 6.2  # clearance window around bolt head / nut
R_BUSH = 16.0  # PJ-140A bushing / Ø32 pipe: collar bore radius
B = 300.0
STEEL_DENSITY = CFG.steel_density_g_per_mm3
PLASTIC_DENSITY = 1.4e-3
TAN60 = math.tan(math.radians(60.0))
TAN30 = math.tan(math.radians(30.0))

ROT_Z_TO_Y = Rotation(Vector(1, 0, 0), -90.0)
ROT_Z_TO_X = Rotation(Vector(0, 1, 0), 90.0)
ROT_Z_TO_MZ = Rotation(Vector(1, 0, 0), 180.0)


# --------------------------------------------------------------------------- helpers


def _fuse(shapes: List[Part.Shape]) -> Part.Shape:
    if len(shapes) == 1:
        return shapes[0]
    return shapes[0].fuse(shapes[1:])


def _clean(shape: Part.Shape) -> Part.Shape:
    try:
        c = shape.removeSplitter()
        if c.isValid():
            return c
    except Exception:
        pass
    return shape


def tf(shape: Part.Shape, pl: Placement) -> Part.Shape:
    s = shape.copy()
    s.transformShape(pl.toMatrix())
    return s


def rot_y(deg: float) -> Rotation:
    """Rotation about Y mapping +X to (cos a, 0, sin a) for a = deg (XZ-plane direction)."""
    return Rotation(Vector(0, 1, 0), -deg)


def _prism_xy(pts, z0, z1) -> Part.Shape:
    w = Part.makePolygon([Vector(x, y, z0) for x, y in pts] + [Vector(pts[0][0], pts[0][1], z0)])
    return Part.Face(w).extrude(Vector(0, 0, z1 - z0))


def _box(x0, x1, y0, y1, z0, z1) -> Part.Shape:
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, Vector(x0, y0, z0))


def _stadium_y(x0, x1, rz, y0, y1, round_start=False, round_end=True) -> Part.Shape:
    """Flat plate parallel to XZ (thickness along Y) from x0 to x1, half-width rz, round ends."""
    s = _box(x0, x1, y0, y1, -rz, rz)
    if round_end:
        s = s.fuse(Part.makeCylinder(rz, y1 - y0, Vector(x1, y0, 0), Vector(0, 1, 0)))
    if round_start:
        s = s.fuse(Part.makeCylinder(rz, y1 - y0, Vector(x0, y0, 0), Vector(0, 1, 0)))
    return s


def arm_x(stop: float, length: float, start: float = 0.0, r_i: float = R_I) -> Tuple[Part.Shape, Part.Shape]:
    """Socket arm along +X: (outer, bore). Pipe end stops at `stop`, sleeve ends at `length`."""
    r_o = r_i + T
    x_top = stop - T * TAN30
    x_bot = x_top - (r_o - NECK_O) / TAN60
    ye = r_o + 2.0
    xe = x_top + 2.0 / TAN60
    plan = _prism_xy(
        [(start - 1, -NECK_O), (x_bot, -NECK_O), (xe, -ye), (length + 1, -ye),
         (length + 1, ye), (xe, ye), (x_bot, NECK_O), (start - 1, NECK_O)],
        -ye, ye,
    )
    outer = Part.makeCylinder(r_o, length - start, Vector(start, 0, 0), Vector(1, 0, 0)).common(plan)
    xi_bot = stop - (r_i - NECK_I) / TAN60
    yi = r_i + 2.0
    xie = stop + 2.0 / TAN60
    bplan = _prism_xy(
        [(start - 3, -NECK_I), (xi_bot, -NECK_I), (xie, -yi), (length + 3, -yi),
         (length + 3, yi), (xie, yi), (xi_bot, NECK_I), (start - 3, NECK_I)],
        -yi, yi,
    )
    bore = Part.makeCylinder(r_i, length - start + 4, Vector(start - 2, 0, 0), Vector(1, 0, 0)).common(bplan)
    bore = bore.fuse(Part.makeCylinder(r_i, length - stop + 2, Vector(stop, 0, 0), Vector(1, 0, 0)))
    return outer, bore


def collar(center=(0, 0, 0), axis=(0, 0, 1), length: float = 2 * R_O, r_i: float = R_I):
    d = Vector(*axis)
    d.normalize()
    p = Vector(*center) - d * (length / 2.0)
    outer = Part.makeCylinder(r_i + T, length, p, d)
    bore = Part.makeCylinder(r_i, length + 40.0, p - d * 20.0, d)
    return outer, bore


def knuckle(r_o: float = R_O, r_i: float = R_I):
    """Rounded corner where flattened necks meet (disc around Y through the origin)."""
    outer = Part.makeCylinder(r_o, 2 * NECK_O, Vector(0, -NECK_O, 0), Vector(0, 1, 0))
    bore = Part.makeCylinder(r_i, 2 * NECK_I, Vector(0, -NECK_I, 0), Vector(0, 1, 0))
    return outer, bore


# --------------------------------------------------------------------------- data

M6_LENGTHS = (10, 12, 16, 20, 25, 30, 35, 40)  # ISO 4762 M6 preferred lengths
NUT_H = 5.0  # NU-0600
THREAD_OUT = 2.0  # thread past the nut (2 pitches of M6)


def pad_bolt_code(grip: float) -> str:
    """Shortest M6 socket screw (WB-06LL) for a clamped thickness `grip` + NU-0600 nut."""
    need = grip + NUT_H + THREAD_OUT
    length = next((n for n in M6_LENGTHS if n >= need - 1e-6), M6_LENGTHS[-1])
    return f"WB-06{length:02d}"


@dataclass
class Bolt:
    pos: Tuple[float, float, float]
    axis: str = "y"  # y: along Y, head at -seat, nut at +seat; "-z": vertical, head on top
    seat: float = NECK_O
    kind: str = "WB-0625"  # WB-0625 M6x25, WB-06LL M6xLL (WB-0610, WB-0612), TS-0408 M4x8
    nut: bool = True
    clear: bool = True


@dataclass
class Bushing:
    center: Tuple[float, float, float]
    axis: Tuple[float, float, float] = (0, 0, 1)
    length: float = 37.0


class Env:
    """Two-half joint: closed outer envelope minus bores, split by the XZ plane."""

    def __init__(self, code: str, weight_g: float, note: str, assumed: str = "",
                 codes: Optional[Dict[int, str]] = None, weights: Optional[Dict[int, float]] = None):
        self.code = code
        self.weight_g = weight_g
        self.note = note
        self.assumed = assumed
        self.codes = codes or {+1: code, -1: code}
        self.weights = weights or {+1: weight_g, -1: weight_g}
        self.outer: List[Part.Shape] = []
        self.bore: List[Part.Shape] = []
        self.adds: List[Part.Shape] = []
        self.cuts: List[Part.Shape] = []
        self.bolts: List[Bolt] = []
        self.bushings: List[Bushing] = []
        self._cache: Dict[int, Part.Shape] = {}

    def add(self, pair, pl: Optional[Placement] = None):
        o, b = pair
        if pl is not None:
            o, b = tf(o, pl), tf(b, pl)
        self.outer.append(o)
        self.bore.append(b)
        return self

    def bolt_cuts(self) -> List[Part.Shape]:
        out = []
        for bt in self.bolts:
            p = Vector(*bt.pos)
            r = 2.25 if bt.kind == "TS-0408" else HOLE_R
            if bt.axis == "y":
                out.append(Part.makeCylinder(r, 2 * B, p + Vector(0, -B, 0), Vector(0, 1, 0)))
                if bt.clear:
                    out.append(Part.makeCylinder(CLEAR_R, 40, p + Vector(0, bt.seat, 0), Vector(0, 1, 0)))
                    out.append(Part.makeCylinder(CLEAR_R, 40, p + Vector(0, -bt.seat - 40, 0), Vector(0, 1, 0)))
            else:
                out.append(Part.makeCylinder(r, 2 * B, p + Vector(0, 0, -B), Vector(0, 0, 1)))
        return out

    def piece(self, side: int) -> Part.Shape:
        if side in self._cache:
            return self._cache[side]
        shell = _fuse(self.outer).cut(_fuse(self.bore))
        hs = _box(-B, B, G2, B, -B, B) if side > 0 else _box(-B, B, -B, -G2, -B, B)
        s = shell.common(hs)
        adds = self.adds if side > 0 else [a.mirror(Vector(0, 0, 0), Vector(0, 1, 0)) for a in self.adds]
        if adds:
            s = s.fuse(adds)
        cuts = self.cuts + self.bolt_cuts()
        if side < 0:
            cuts = [c.mirror(Vector(0, 0, 0), Vector(0, 1, 0)) for c in self.cuts] + self.bolt_cuts()
        if cuts:
            s = s.cut(cuts)
        s = _clean(s)
        self._cache[side] = s
        return s


# --------------------------------------------------------------------------- joint families


def _arm(env: Env, deg: float = 0.0, stop: float = 35.0, length: float = 65.0, start: float = 0.0,
         r_i: float = R_I, origin=(0, 0, 0), bolt_at: Optional[float] = None):
    """Add a socket arm in the XZ plane at angle `deg` from +X, with its clamp bolt."""
    pl = Placement(Vector(*origin), rot_y(deg))
    env.add(arm_x(stop, length, start, r_i), pl)
    b = stop - 13.0 if bolt_at is None else bolt_at
    p = pl.multVec(Vector(b, 0, 0))
    env.bolts.append(Bolt((p.x, p.y, p.z)))


def tee(code, weight, note, collar_ri=R_I, arm_ri=R_I, arms=(0.0,), collar_len=2 * R_O,
        arm_len=65.0, assumed="", open_back=False, banded=False, bushing=False) -> Env:
    """Collar around the Z pipe plus socket arms in the XZ plane (H-1, H-4, H-10, H-17 ...)."""
    e = Env(code, weight, note, assumed)
    e.add(collar(length=collar_len, r_i=collar_ri))
    for a in arms:
        _arm(e, a, stop=arm_len - 30.0, length=arm_len, r_i=arm_ri)
    if open_back:  # snap-on collar: open slot at the back (narrower than the pipe)
        e.cuts.append(_box(-B, -R_I * 0.5, -B, B, -B, B))
    if banded:  # sliding collar made of two bands
        e.cuts.append(_box(-B, -4.0, -B, B, -4.0, 4.0))
    if bushing:
        e.bushings.append(Bushing((0, 0, 0), (0, 0, 1), collar_len + 4.0))
    return e


def elbow(code, weight, note, deg, assumed="") -> Env:
    """Two arms meeting at a rounded knuckle; `deg` is the angle between the pipes."""
    e = Env(code, weight, note, assumed)
    e.add(knuckle())
    _arm(e, 0.0)
    _arm(e, deg)
    return e


def radius_elbow(code, weight, note, rb=20.0, assumed="") -> Env:
    e = Env(code, weight, note, assumed)
    c = Vector(rb, 0, rb)
    to = Part.makeTorus(rb, R_O, c, Vector(0, 1, 0)).common(_box(-40, rb, -NECK_O, NECK_O, -40, rb))
    ti = Part.makeTorus(rb, R_I, c, Vector(0, 1, 0)).common(_box(-40, rb + 1, -NECK_I, NECK_I, -40, rb + 1))
    e.outer.append(to)
    e.bore.append(ti)
    _arm(e, 0.0, start=rb)
    _arm(e, 90.0, start=rb)
    return e


def straight(code, weight, note, total=85.0, assumed="") -> Env:
    e = Env(code, weight, note, assumed)
    half = total / 2.0
    e.add(arm_x(half - 30.0, half, 0.0))
    e.add(arm_x(half - 30.0, half, 0.0), Placement(Vector(), rot_y(180)))
    e.bolts.append(Bolt((0, 0, 0)))
    return e


def parallel(code, weight, note, pitch, length=33.0, ri_a=R_I, ri_b=R_I, axis="x", assumed="",
             bushings=()) -> Env:
    """Two parallel pipes joined by a flat web with one bolt between them (H-8, H-11, H-11B)."""
    e = Env(code, weight, note, assumed)
    h = pitch / 2.0
    if axis == "x":  # pipes along X, stacked in Z
        e.add(collar((0, 0, h), (1, 0, 0), length, ri_a))
        e.add(collar((0, 0, -h), (1, 0, 0), length, ri_b))
        e.outer.append(_box(-length / 2, length / 2, -NECK_O, NECK_O, -h, h))
        e.bore.append(_box(-length / 2 - 1, length / 2 + 1, -NECK_I, NECK_I, -h, h))
        e.bolts.append(Bolt((0, 0, 0)))
    else:  # pipes along Z, side by side in X
        e.add(collar((-h, 0, 0), (0, 0, 1), length, ri_a))
        e.add(collar((h, 0, 0), (0, 0, 1), length, ri_b))
        e.outer.append(_box(-h, h, -NECK_O, NECK_O, -length / 2, length / 2))
        e.bore.append(_box(-h, h, -NECK_I, NECK_I, -length / 2 - 1, length / 2 + 1))
        xa, xb = -h + ri_a + T, h - ri_b - T
        e.bolts.append(Bolt(((xa + xb) / 2.0, 0, 0)))
        for k in bushings:
            e.bushings.append(Bushing(((-h, h)[k], 0, 0), (0, 0, 1), length + 4.0))
    return e


def double_arm(code, weight, note, pitch=33.7, assumed="") -> Env:
    """Collar around Z with two parallel arms along +X (H-9)."""
    e = Env(code, weight, note, assumed)
    h = pitch / 2.0
    e.add(collar(length=pitch + 2 * R_O))
    for z in (h, -h):
        e.add(arm_x(35.0, 65.0, 0.0), Placement(Vector(0, 0, z), Rotation()))
    x_bot = 35.0 - T * TAN30 - (R_O - NECK_O) / TAN60
    e.outer.append(_box(0, x_bot, -NECK_O, NECK_O, -h, h))
    e.bore.append(_box(-2, x_bot, -NECK_I, NECK_I, -h, h))
    e.bolts.append(Bolt((22.0, 0, 0)))
    return e


def ear_collar(code, weight, note, pivots=(35.0,), assumed="") -> Env:
    """Half collar with flat pivot ears in the split plane (H-5, H-12)."""
    e = Env(code, weight, note, assumed)
    e.add(collar())
    for px in pivots:
        s = 1.0 if px > 0 else -1.0
        x0, x1 = sorted((s * 13.5, px))
        e.adds.append(_stadium_y(x0, x1, 9.0, 4.0, NECK_I, round_start=s < 0, round_end=s > 0))
        e.bolts.append(Bolt((px, 0, 0)))
    return e


def hinge_arm(code, weight, note, stop, length, inner_ear=False, assumed="") -> Env:
    """Socket arm along +X from a pivot at the origin (H-6 outer ear, H-6B inner ear)."""
    e = Env(code, weight, note, assumed)
    if inner_ear:  # joggled ear kept > 9 mm from the pivot so it clears the outer ears
        e.add(arm_x(stop, length, 12.0))
        e.adds.append(_stadium_y(0.0, 14.0, 9.0, 4.0, NECK_I, round_start=True, round_end=False))
        e.adds.append(_box(10.0, 14.0, 4.0, NECK_O, -9.0, 9.0))
    else:
        e.add(arm_x(stop, length, 10.0))
        e.adds.append(_stadium_y(0.0, 12.0, 9.0, NECK_I, NECK_O, round_start=True, round_end=False))
    e.bolts.append(Bolt((0, 0, 0)))
    e.bolts.append(Bolt((stop - 13.0, 0, 0)))
    return e


def flat_ear(code, weight, note, holes="slot", assumed="") -> Env:
    """Half collar around Z with a long flat ear (H-16 slotted, H-16B shelf hinge)."""
    e = Env(code, weight, note, assumed)
    e.add(collar())
    x_end = 76.0 - R_O
    e.adds.append(_box(14.0, x_end - 6.0, G2, G2 + T, -R_O, R_O)
                  .fuse(_box(x_end - 6.0, x_end, G2, G2 + T, -R_O + 6, R_O - 6))
                  .fuse([Part.makeCylinder(6.0, T, Vector(x_end - 6.0, G2, z), Vector(0, 1, 0))
                         for z in (R_O - 6, -R_O + 6)]))
    if holes == "slot":
        e.cuts.append(_stadium_y(27.0, 52.0, 3.25, -B, B, round_start=True, round_end=True))
    else:
        e.cuts.append(Part.makeCylinder(5.0, 2 * B, Vector(40.0, -B, 0), Vector(0, 1, 0)))
        for z in (9.0, -9.0):
            e.bolts.append(Bolt((52.0, 0, z), seat=G2 + T, kind="TS-0408", nut=False, clear=False))
    return e


def flange_arm(code, weight, note, assumed="") -> Env:
    """Socket arm with a flat end flange for aluminium profile (H-19)."""
    e = Env(code, weight, note, assumed)
    _arm(e, 0.0)
    flange = _box(-T, 0.5, G2, 22.0, -12.0, 12.0).fuse(
        Part.makeCylinder(12.0, T + 0.5, Vector(-T, 22.0, 0), Vector(1, 0, 0)))
    e.adds.append(flange.cut(Part.makeCylinder(3.5, 20, Vector(-10, 22.0, 0), Vector(1, 0, 0))))
    return e


class CrossClamp(Env):
    """Two identical straps for crossing (offset) pipes, bolted pad to pad (H-7, H-7B, H-14).

    Pipe A along X at z = 0; pipe B crosses at `angle` deg, 33 mm lower. The partner
    strap is the same part turned 180 deg about the obtuse bisector in the pad plane.
    """

    def __init__(self, code, weight, note, width, angle=90.0, assumed=""):
        super().__init__(code, weight, note, assumed)
        self.width, self.angle = width, angle
        beta = math.radians(90.0 + angle / 2.0)
        d = (R_O + 6.5) / math.cos(math.radians(angle / 2.0))
        self.hole = (d * math.cos(beta), d * math.sin(beta))
        self.axis_dir = Vector(math.cos(beta), math.sin(beta), 0)
        c = Vector(0, 0, -R_O)
        rot = Rotation(self.axis_dir, 180.0)
        self.partner_pl = Placement(c - rot.multVec(c), rot)
        # short bolt through the two stacked pads (2 x T) + nut, not the 25 mm arm bolt
        self.bolts.append(Bolt((self.hole[0], self.hole[1], -R_I), axis="-z", seat=0.0,
                               kind=pad_bolt_code(2 * T)))

    def piece(self, side: int) -> Part.Shape:
        if side in self._cache:
            return self._cache[side]
        w = self.width / 2.0
        ring = Part.makeCylinder(R_O, 2 * w, Vector(-w, 0, 0), Vector(1, 0, 0)).cut(
            Part.makeCylinder(R_I, 2 * w + 2, Vector(-w - 1, 0, 0), Vector(1, 0, 0)))
        s = ring.common(_box(-w, w, -B, B, 0, B))
        s = s.fuse([_box(-w, w, R_I, R_O, -R_I, 0.0), _box(-w, w, -R_O, -R_I, -R_I, 0.0)])
        hx, hy = self.hole
        pts = []
        for x, y in ((-w, -R_O), (w, -R_O), (w, R_O), (-w, R_O)):
            pts.append((x, y))
        for k in range(24):
            a = 2 * math.pi * k / 24
            pts.append((hx + 9.0 * math.cos(a), hy + 9.0 * math.sin(a)))
        pad = _prism_xy(_hull(pts), -R_O, -R_I)
        s = s.fuse(pad).cut(self.bolt_cuts())
        s = _clean(s)
        if side < 0:
            s = tf(s, self.partner_pl)
        self._cache[side] = s
        return s


def _hull(pts):
    pts = sorted(set((round(x, 6), round(y, 6)) for x, y in pts))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


class MountClamp(Env):
    """HJ-15: base plate H-15A (+1) and strap H-15B (-1) on a pipe along Y."""

    ZA = T + R_I  # pipe axis height above the base plate bottom

    def __init__(self):
        super().__init__("H-15", 43.0, "Mounting clamp: base plate H-15A + strap H-15B, 1 bolt WB-0610",
                         "plate 68 x 30, feet at x = ±(14..27.5), M6 threaded hole at x = 22, slot at x = -31.5",
                         codes={+1: "H-15A", -1: "H-15B"}, weights={+1: 43.0, -1: 38.0})
        self.bolts.append(Bolt((22.0, 0, 2 * T), axis="-z", seat=0.0, kind="WB-0610", nut=False))

    def piece(self, side: int) -> Part.Shape:
        if side in self._cache:
            return self._cache[side]
        if side > 0:  # H-15A base plate
            s = _box(-38.0, 30.0, -15.0, 15.0, 0.0, T)
            s = s.cut(Part.makeCylinder(3.0, 20, Vector(22.0, 0, -5), Vector(0, 0, 1)))  # M6 thread (major Ø)
            slot = _box(-34.25, -28.75, -3.25, 3.25, -5, 10).fuse(
                [Part.makeCylinder(3.25, 15, Vector(x, 0, -5), Vector(0, 0, 1)) for x in (-34.25, -28.75)])
            s = s.cut(slot)
        else:  # H-15B strap
            za, w = self.ZA, 10.0
            ring = Part.makeCylinder(R_O, 2 * w, Vector(0, -w, za), Vector(0, 1, 0)).cut(
                Part.makeCylinder(R_I, 2 * w + 2, Vector(0, -w - 1, za), Vector(0, 1, 0)))
            s = ring.common(_box(-B, B, -w, w, za, B))
            s = s.fuse([_box(R_I, R_O, -w, w, T, za), _box(-R_O, -R_I, -w, w, T, za),
                        _box(R_I, 27.5, -w, w, T, 2 * T), _box(-27.5, -R_I, -w, w, T, 2 * T)])
            s = s.cut([Part.makeCylinder(HOLE_R, 20, Vector(x, 0, -5), Vector(0, 0, 1)) for x in (22.0, -22.0)])
        s = _clean(s)
        self._cache[side] = s
        return s


class PlateClamp(Env):
    """VMC-HJ-11W (vimetco): base plate H-11W-02 (+1) and strap H-11W-01 (-1) on a pipe along Y."""

    TP = 4.0  # plate thickness (assumed)

    def __init__(self):
        super().__init__("VMC-H-11W", 0.0, "Pipe-to-plate clamp: strap H-11W-01 + plate H-11W-02, 1 bolt M6x12",
                         "chỉ có ảnh: đai rộng 33, tấm 67.5 x 40 x 4, lỗ Ø9 ở đầu tấm, vít M6 ren vào tấm",
                         codes={+1: "VMC-H-11W-02", -1: "VMC-H-11W-01"}, weights={+1: 0.0, -1: 0.0})
        self.ZA = self.TP + R_I
        self.bolts.append(Bolt((22.0, 0, self.TP + T), axis="-z", seat=0.0, kind="WB-0610", nut=False))

    def piece(self, side: int) -> Part.Shape:
        if side in self._cache:
            return self._cache[side]
        tp = self.TP
        if side > 0:  # plate
            s = _box(-27.5, 40.0, -20.0, 20.0, 0.0, tp)
            s = s.cut([Part.makeCylinder(3.0, 20, Vector(22.0, 0, -5), Vector(0, 0, 1)),
                       Part.makeCylinder(4.5, 20, Vector(-18.0, 0, -5), Vector(0, 0, 1))])
        else:  # strap
            za, w = self.ZA, 16.5
            ring = Part.makeCylinder(R_O, 2 * w, Vector(0, -w, za), Vector(0, 1, 0)).cut(
                Part.makeCylinder(R_I, 2 * w + 2, Vector(0, -w - 1, za), Vector(0, 1, 0)))
            s = ring.common(_box(-B, B, -w, w, za, B))
            s = s.fuse([_box(R_I, R_O, -w, w, tp, za), _box(-R_O, -R_I, -w, w, tp, za),
                        _box(R_I, 30.0, -w, w, tp, tp + T), _box(-27.5, -R_I, -w, w, tp, tp + T)])
            s = s.cut([Part.makeCylinder(HOLE_R, 20, Vector(22.0, 0, -5), Vector(0, 0, 1))])
        s = _clean(s)
        self._cache[side] = s
        return s


def base_foot(code, weight, note, assumed="") -> Env:
    """Socket pointing up (+Z) with a flat foot on each half, bent out along ±Y (VMC-H-12W)."""
    e = Env(code, weight, note, assumed)
    _arm(e, 90.0)  # arm along +Z, neck at the bottom, bolt at z = 22
    w = 91.5 / 2.0
    foot = _box(-12.0, 12.0, G2, w, 0.0, T).cut(Part.makeCylinder(3.25, 20, Vector(0, w - 9.0, -5), Vector(0, 0, 1)))
    e.adds.append(foot)
    return e


class Hj2Pair(Env):
    """HJ-2 corner pieces from lib/joints/hj2.py: H-2 inner corner (+1), H-3 outer 270° wrap (-1)."""

    def __init__(self):
        super().__init__("H-2", 98.0, "3-way 90° corner: H-2 inner corner + H-3 outer wrap (arms +X, +Y)",
                         "như models/hj2: bulông cách tâm 22, khe 2.4, lỗ Ø4.2 tại 50 mm",
                         codes={+1: "H-2", -1: "H-3"}, weights={+1: 98.0, -1: 136.0})

    def piece(self, side: int) -> Part.Shape:
        if side not in self._cache:
            from lib.joints.hj2 import make_h2, make_h3

            self._cache[side] = (make_h2 if side > 0 else make_h3)(CFG)
        return self._cache[side]


# --------------------------------------------------------------------------- catalogue


def _build_envs() -> Dict[str, Env]:
    A = "chưa có bản vẽ: cổ dẹt 18, bulông cách tâm 22, tôn 2.5"
    envs = [
        Hj2Pair(),
        tee("H-1", 73, "90° T/corner joint: collar + 1 arm (Ø33, 65, 30)", assumed=A),
        tee("H-1B", 0, "90° open joint (snap-on collar), set HJ-1B", open_back=True,
            assumed=A + "; mép hở sau cổ ôm (giả định)"),
        tee("H-4", 116, "Extender support, cross / 3-way: collar + 2 arms", arms=(0.0, 180.0), assumed=A),
        tee("H-10", 66, "90° hinge / sliding joint on PJ-140A bushing", collar_ri=R_BUSH, banded=True,
            bushing=True, assumed=A + "; cổ ôm Ø32 cho bạc PJ-140A, 2 đai"),
        tee("H-17", 71, "90° joint, oversized collar", collar_ri=R_BUSH,
            assumed=A + "; 'oversized' hiểu là cổ ôm Ø32"),
        tee("H-20", 97, "Extender support swivel joint on PJ-140A bushing", arms=(0.0, 180.0),
            collar_ri=R_BUSH, banded=True, bushing=True, assumed=A + "; cổ ôm Ø32 cho bạc PJ-140A"),
        tee("H-21", 104, "Extender support oversized T joint", arms=(0.0, 180.0), collar_ri=R_BUSH,
            assumed=A + "; 'oversized' hiểu là cổ ôm Ø32"),
        tee("H-22", 74.6, "90° interchangeable joint 28/28.6 (collar Ø28.6, arm Ø27.6)",
            collar_ri=14.3, arm_ri=13.8, arm_len=65.2, assumed=A + "; Ø27.6/Ø28.6 đọc từ hình"),
        tee("H-23", 75.7, "90° interchangeable joint 28/28.6 (collar Ø27.6, arm Ø28.6)",
            collar_ri=13.8, arm_ri=14.3, assumed=A + "; Ø27.6/Ø28.6 đọc từ hình"),
        elbow("H-108", 106, "108° joint to bend pipe", 108.0, assumed=A),
        elbow("H-162", 108, "162° joint to connect pipe", 162.0, assumed=A),
        radius_elbow("H-13", 97, "Radius 90° bend joint", assumed=A + "; bán kính uốn 20"),
        straight("H-18", 69, "Pipe extension joint (85 long, 30 insertion each side)", assumed=A),
        parallel("H-8", 0, "Parallel pipe joint (pitch 34.5, width 33), set HJ-8", 34.5, axis="x",
                 assumed="vách giữa 2 ống, bulông ở giữa"),
        parallel("H-11", 67, "Double hinge for parallel pipes on 2 PJ-140A (pitch 45, h 36)", 45.0, 36.0,
                 R_BUSH, R_BUSH, axis="z", bushings=(0, 1), assumed="cổ ôm Ø32 cho bạc PJ-140A"),
        parallel("H-11B", 67, "Single hinge for parallel pipes, 1 PJ-140A (pitch 41.9, h 36)", 41.9, 36.0,
                 R_BUSH, R_I, axis="z", bushings=(0,), assumed="1 cổ Ø32 (bạc) + 1 cổ Ø28"),
        double_arm("H-9", 0, "Double 90° parallel pipes to a single pipe (pitch 33.7), set HJ-9", assumed=A),
        ear_collar("H-5", 44, "Multi-angle extension: collar + pivot ear (35)", assumed="tai bản lề dày 2.5 ở y = 4..6.5"),
        ear_collar("H-12", 63, "Two-sided multi-angle: collar + 2 pivot ears (70)", pivots=(35.0, -35.0),
                   assumed="tai bản lề dày 2.5 ở y = 4..6.5"),
        hinge_arm("H-6", 57, "Multi-angle arm, outer ear (pivot to end 64)", 34.0, 64.0,
                  assumed="tai ngoài y = 6.5..9, bulông kẹp cách chốt 21"),
        hinge_arm("H-6B", 39, "Multi-angle arm, inner ear (pivot to end 63)", 33.0, 63.0, inner_ear=True,
                  assumed="tai trong y = 4..6.5, bulông kẹp cách chốt 20"),
        flat_ear("H-16", 54, "90° flat with slotted ear, pipe to plate (76)", "slot",
                 assumed="rãnh 6.5 x 31 trên tai"),
        flat_ear("H-16B", 54, "Flat shelf hinge (76, hole at 40)", "holes",
                 assumed="lỗ Ø10 tại 40, 2 lỗ Ø4.5 cho vít M4"),
        flange_arm("H-19", 64, "90° joint with flat end for aluminium profile", assumed=A + "; bích Ø7 1 lỗ/nửa"),
        CrossClamp("H-7", 52, "Intersect joint, double lock (offset cross 90°)", 25.0, 90.0,
                   assumed="dạng đai + đế, bulông ở đế chéo; kích thước 40/25 chưa rõ"),
        CrossClamp("H-7B", 47, "Intersect joint, single lock (offset cross 90°)", 22.0, 90.0,
                   assumed="như H-7, đai hẹp hơn"),
        CrossClamp("H-14", 81, "45° support joint (offset cross 45°, width 38)", 38.0, 45.0,
                   assumed="dạng đai + đế, ống chéo 45° lệch tâm"),
        MountClamp(),
    ]
    h45 = tee("H-45", 64, "45° support joint: collar + 45° arm (A/B mirror pair)", arms=(45.0,),
              assumed=A + "; tay 45° xuất phát từ tâm ống đứng")
    h45.codes = {+1: "H-45A", -1: "H-45B"}
    h45.weights = {+1: 64.0, -1: 64.0}
    envs.append(h45)
    # vimetco.com.vn sets with no Logiform equivalent (white zinc)
    V = "theo ảnh vimetco, cùng quy cách tay ống với HJ-2 (cổ 18, bulông cách 22, tôn 2.5); KL = 1/2 bộ"
    envs += [
        elbow("VMC-H-90W", 96, "Vimetco 90° elbow joint (set W81.5 x L81.5, 192 g)", 90.0, assumed=V),
        base_foot("VMC-H-12W", 70, "Vimetco base foot for vertical pipe (set W91.5 x L65, 140 g)",
                  assumed=V + "; chân rộng 24, lỗ Ø6.5 cách mép 9"),
        PlateClamp(),
    ]
    return {e.code: e for e in envs}


ENVS = _build_envs()

# Individual part code -> (env code, side)
PARTS: Dict[str, Tuple[str, int]] = {}
for _e in ENVS.values():
    PARTS.setdefault(_e.codes[+1], (_e.code, +1))
    PARTS.setdefault(_e.codes[-1], (_e.code, -1))

# Parts listed only inside sets on logiform.com.vn (no individual page / weight)
SET_ONLY_PARTS = {"H-1B", "H-8", "H-9", "VMC-H-90W", "VMC-H-12W", "VMC-H-11W-01", "VMC-H-11W-02"}


def part_shape(code: str) -> Part.Shape:
    env, side = PARTS[code]
    return ENVS[env].piece(side)


def part_info(code: str) -> Dict:
    env_code, side = PARTS[code]
    e = ENVS[env_code]
    return {"code": code, "weight_g": e.weights[side], "note": e.note, "assumed": e.assumed}


# --------------------------------------------------------------------------- sets

# Set code -> list of (env code, placement of its frame) and a description.
SETS: Dict[str, Dict] = {
    "HJ-1": {"groups": [("H-1", None)], "note": "2× H-1, 1 bolt"},
    "HJ-1B": {"groups": [("H-1B", None)], "note": "2× H-1B, 1 bolt"},
    "HJ-2": {"groups": [], "special": "hj2", "note": "H-2 + H-3, 2 bolts (3-way corner)"},
    "HJ-3": {"groups": [], "special": "hj3", "note": "2× H-2 + 1× H-4, 3 bolts (4-way outside corner)"},
    "HJ-4": {"groups": [("H-4", None)], "note": "2× H-4, 2 bolts"},
    "HJ-5": {"groups": [], "special": "hj5", "note": "4× H-2, 4 bolts (5-way)"},
    "HJ-6": {"groups": [("H-7", None)], "note": "2× H-7, 1 bolt"},
    "HJ-6B": {"groups": [("H-7B", None)], "note": "2× H-7B, 1 bolt"},
    "HJ-7": {"groups": [("H-5", None), ("H-6", Placement(Vector(35, 0, 0), rot_y(30)))],
             "note": "2× H-5 + 2× H-6, 2 bolts (shown at 30°)"},
    "HJ-7B": {"groups": [("H-6", None), ("H-6B", Placement(Vector(), rot_y(135)))],
              "note": "2× H-6 + 2× H-6B, 3 bolts (shown at 135°)"},
    "HJ-8": {"groups": [("H-8", None)], "note": "2× H-8, 1 bolt"},
    "HJ-9": {"groups": [("H-9", None)], "note": "2× H-9, 1 bolt"},
    "HJ-10": {"groups": [("H-10", None)], "note": "2× H-10 + PJ-140A, 1 bolt"},
    "HJ-11": {"groups": [("H-11", None)], "note": "2× H-11 + 2× PJ-140A, 1 bolt"},
    "HJ-11B": {"groups": [("H-11B", None)], "note": "2× H-11B + PJ-140A, 1 bolt"},
    "HJ-12": {"groups": [("H-12", None), ("H-6", Placement(Vector(35, 0, 0), rot_y(30))),
                         ("H-6", Placement(Vector(-35, 0, 0), rot_y(150)))],
              "note": "2× H-12 + 4× H-6, 4 bolts (shown at 30°)"},
    "HJ-13": {"groups": [("H-13", None)], "note": "2× H-13, 2 bolts"},
    "HJ-14": {"groups": [("H-14", None)], "note": "2× H-14, 1 bolt"},
    "HJ-15": {"groups": [("H-15", None)], "note": "H-15A + H-15B, 1 bolt WB-0610"},
    "HJ-16": {"groups": [("H-16", None)], "note": "2× H-16"},
    "HJ-16B": {"groups": [("H-16B", None)], "note": "2× H-16B, 2 screws TS-0408"},
    "HJ-17": {"groups": [("H-17", None)], "note": "2× H-17, 1 bolt"},
    "HJ-18": {"groups": [("H-18", None)], "note": "2× H-18, 1 bolt"},
    "HJ-19": {"groups": [("H-19", None)], "note": "2× H-19, 1 bolt"},
    "HJ-20": {"groups": [("H-20", None)], "note": "2× H-20 + PJ-140A, 2 bolts"},
    "HJ-21": {"groups": [("H-21", None)], "note": "2× H-21, 2 bolts"},
    "HJ-22": {"groups": [("H-22", None)], "note": "2× H-22, 1 bolt"},
    "HJ-23": {"groups": [("H-23", None)], "note": "2× H-23, 1 bolt"},
    "HJ-45": {"groups": [("H-45", None)], "note": "H-45A + H-45B, 1 bolt"},
    "HJ-108": {"groups": [("H-108", None)], "note": "2× H-108, 2 bolts"},
    "HJ-162": {"groups": [("H-162", None)], "note": "2× H-162, 2 bolts"},
    # vimetco.com.vn
    "VMC-HJ-90W": {"groups": [("VMC-H-90W", None)], "note": "Vimetco: 2× H-90W, 2 bolts M6x25 (192 g)"},
    "VMC-HJ-12W": {"groups": [("VMC-H-12W", None)], "note": "Vimetco: 2× H-12W, 1 bolt M6x25 (140 g)"},
    "VMC-HJ-11W": {"groups": [("VMC-H-11W", None)], "note": "Vimetco: H-11W-01 + H-11W-02, 1 bolt M6x12 (220 g)"},
}

JOINT_COLORS = ((0.19, 0.21, 0.25), (0.30, 0.32, 0.37))
BOLT_COLOR = (0.58, 0.62, 0.68)
NUT_COLOR = (0.74, 0.77, 0.80)
BUSH_COLOR = (0.92, 0.92, 0.88)


def _fastener_shapes(bt: Bolt, pl: Placement):
    p = Vector(*bt.pos)
    out = []
    if bt.kind == "WB-0625":
        bolt = make_bolt_wb0625()
    elif bt.kind.startswith("WB-06"):
        bolt = make_socket_screw(6.0, float(bt.kind[5:]))
    else:
        bolt = make_socket_screw(4.0, 8.0)
    if bt.axis == "y":
        out.append(("bolt", bt.kind, tf(bolt, pl.multiply(Placement(p + Vector(0, -bt.seat, 0), ROT_Z_TO_Y)))))
        if bt.nut:
            nut = make_nut_nu0600()
            out.append(("nut", "NU-0600", tf(nut, pl.multiply(Placement(p + Vector(0, bt.seat, 0), ROT_Z_TO_Y)))))
    else:  # vertical, head on top, shank pointing -Z
        out.append(("bolt", bt.kind, tf(bolt, pl.multiply(Placement(p, ROT_Z_TO_MZ)))))
        if bt.nut:
            nut = make_nut_nu0600()
            out.append(("nut", "NU-0600", tf(nut, pl.multiply(Placement(p + Vector(0, 0, -2 * T), ROT_Z_TO_MZ)))))
    return out


def make_bushing(b: Bushing) -> Part.Shape:
    d = Vector(*b.axis)
    d.normalize()
    p = Vector(*b.center) - d * (b.length / 2.0)
    return Part.makeCylinder(R_BUSH, b.length, p, d).cut(
        Part.makeCylinder(R_I, b.length + 2, p - d, d))


def _special(kind: str) -> List[Dict]:
    from lib.joints.hj2 import make_h2

    comps: List[Dict] = []
    if kind == "hj2":  # same layout as lib/joints/hj2.py (models/hj2): Y-arm bolt head on the H-3 side
        pair = ENVS["H-2"]
        for k, side in enumerate((+1, -1)):
            comps.append({"name": pair.codes[side].replace("-", "_"), "label": pair.codes[side], "group": "joint",
                          "color": JOINT_COLORS[k], "shape": pair.piece(side)})
        comps.extend(_fastener_comps(_fastener_shapes(Bolt((22, 0, 0)), Placement()), len(comps)))
        rz = Placement(Vector(), Rotation(Vector(0, 0, 1), -90))
        comps.extend(_fastener_comps(_fastener_shapes(Bolt((-22, 0, 0)), rz), len(comps)))
        return comps
    h2 = make_h2(CFG)
    if kind == "hj3":
        h4 = ENVS["H-4"].piece(-1)
        comps.append({"name": "H_4", "label": "H-4", "shape": h4, "color": JOINT_COLORS[1], "group": "joint"})
        quads = (0, 90)
        bolts = [Bolt((22, 0, 0)), Bolt((-22, 0, 0)), Bolt((0, 22, 0), axis="x")]
    else:
        quads = (0, 90, 180, 270)
        bolts = [Bolt((22, 0, 0)), Bolt((-22, 0, 0)), Bolt((0, 22, 0), axis="x"), Bolt((0, -22, 0), axis="x")]
    for k, a in enumerate(quads):
        comps.append({"name": f"H_2_{k + 1}", "label": "H-2", "group": "joint", "color": JOINT_COLORS[k % 2],
                      "shape": tf(h2, Placement(Vector(), Rotation(Vector(0, 0, 1), a)))})
    for bt in bolts:
        if bt.axis == "x":
            pl = Placement(Vector(), Rotation(Vector(0, 0, 1), 90))
            local = Bolt((bt.pos[1], -bt.pos[0], 0))
            fs = _fastener_shapes(local, pl)
        else:
            fs = _fastener_shapes(bt, Placement())
        comps.extend(_fastener_comps(fs, len(comps)))
    return comps


def _fastener_comps(fs, start):
    out = []
    for k, (kind, code, shape) in enumerate(fs):
        out.append({"name": f"{code.replace('-', '_')}_{start + k}", "label": code, "shape": shape,
                    "color": BOLT_COLOR if kind == "bolt" else NUT_COLOR, "group": "fastener"})
    return out


# Hinge sets: pivot of each H-6 arm (x on the ear, in the set frame)
HINGE_PIVOTS = {"HJ-7": (35.0,), "HJ-12": (35.0, -35.0)}


def hinge_groups(code: str, arm_deg: Tuple[float, ...]) -> List[Tuple[str, Placement]]:
    """Groups of a hinge set with its H-6 arm(s) turned to arm_deg (direction in the XZ plane,
    0 = +X, 180 = -X; one angle per pivot of HINGE_PIVOTS[code])."""
    pivots = HINGE_PIVOTS[code]
    if len(arm_deg) != len(pivots):
        raise ValueError(f"{code} needs {len(pivots)} arm angle(s)")
    base = [g for g in SETS[code]["groups"] if g[0] != "H-6"]
    return base + [("H-6", Placement(Vector(px, 0, 0), rot_y(d))) for px, d in zip(pivots, arm_deg)]


def build_set(code: str, arm_deg: Optional[Tuple[float, ...]] = None) -> List[Dict]:
    """Components of set `code`; for hinge sets (HJ-7, HJ-12) arm_deg sets the arm angles."""
    spec = SETS[code]
    if spec.get("special"):
        return _special(spec["special"])
    groups = spec["groups"] if arm_deg is None else hinge_groups(code, tuple(arm_deg))
    comps: List[Dict] = []
    seen: List[Tuple[Vector, float, Bolt, Placement]] = []
    for env_code, pl in groups:
        pl = pl or Placement()
        e = ENVS[env_code]
        for k, side in enumerate((+1, -1)):
            pc = e.codes[side]
            comps.append({"name": f"{pc.replace('-', '_')}_{len(comps) + 1}", "label": pc, "group": "joint",
                          "shape": tf(e.piece(side), pl), "color": JOINT_COLORS[k]})
        for bt in e.bolts:
            p = pl.multVec(Vector(*bt.pos))
            dup = next((s for s in seen if (s[0] - p).Length < 0.1), None)
            if dup is None:
                seen.append([p, bt.seat, bt, pl])
            elif bt.seat > dup[1]:
                dup[1], dup[2], dup[3] = bt.seat, bt, pl
        for b in e.bushings:
            comps.append({"name": f"PJ_140A_{len(comps) + 1}", "label": "PJ-140A (bushing, simplified)",
                          "shape": tf(make_bushing(b), pl), "color": BUSH_COLOR, "group": "bushing"})
    for _, seat, bt, pl in seen:
        b2 = Bolt(bt.pos, bt.axis, seat, bt.kind, bt.nut, bt.clear)
        comps.extend(_fastener_comps(_fastener_shapes(b2, pl), len(comps)))
    return comps
