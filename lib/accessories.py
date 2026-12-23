"""Logiform accessories (MT-5xxx ...), adjusters / caps / insert nuts, and the extra
Ø28-pipe accessories found on vimetco.com.vn.

Simplified models from the catalogue drawings: outline dimensions and weights
come from the catalogue, sheet thickness and small features are assumptions.
Unless stated otherwise the Ø28 pipe runs along X through the origin.
"""

import math
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

from FreeCAD import Vector
import Part

STEEL = 7.85e-3
PLASTIC = 1.3e-3
RUBBER = 1.2e-3
DENSITY = {"steel": STEEL, "plastic": PLASTIC, "rubber": RUBBER, "steel+plastic": STEEL,
           "abs": 1.05e-3, "elastomer": 1.2e-3, "urethane": 1.2e-3}
R = 14.0  # pipe radius
RS = 14.1  # socket bore radius (slip fit on Ø28)
B = 1000.0


# --------------------------------------------------------------------------- primitives


def cyl(r, h, p=(0, 0, 0), d=(0, 0, 1)):
    return Part.makeCylinder(r, h, Vector(*p), Vector(*d))


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, Vector(x0, y0, z0))


def tube(ro, ri, h, p=(0, 0, 0), d=(0, 0, 1)):
    dv = Vector(*d)
    dv.normalize()
    return cyl(ro, h, p, d).cut(cyl(ri, h + 2, tuple(Vector(*p) - dv), d))


def ring_x(ri, t, x0, x1, cy=0.0, cz=0.0):
    return tube(ri + t, ri, x1 - x0, (x0, cy, cz), (1, 0, 0))


def sector_x(a0, a1, cy=0.0, cz=0.0, rr=400.0):
    """Wedge around an X-parallel axis; angles in the YZ plane from +Y toward +Z."""
    n = max(3, int(abs(a1 - a0) / 10) + 2)
    pts = [(cy, cz)] + [
        (cy + rr * math.cos(math.radians(a0 + (a1 - a0) * k / (n - 1))),
         cz + rr * math.sin(math.radians(a0 + (a1 - a0) * k / (n - 1))))
        for k in range(n)
    ]
    w = Part.makePolygon([Vector(-B, y, z) for y, z in pts] + [Vector(-B, pts[0][0], pts[0][1])])
    return Part.Face(w).extrude(Vector(2 * B, 0, 0))


def arc_x(ri, t, x0, x1, a0, a1, cy=0.0, cz=0.0):
    return ring_x(ri, t, x0, x1, cy, cz).common(sector_x(a0, a1, cy, cz))


def prism_xy(pts, z0, z1):
    w = Part.makePolygon([Vector(x, y, z0) for x, y in pts] + [Vector(pts[0][0], pts[0][1], z0)])
    return Part.Face(w).extrude(Vector(0, 0, z1 - z0))


def revolve(rz):
    """Closed (r, z) profile revolved about Z."""
    w = Part.makePolygon([Vector(r, 0, z) for r, z in rz] + [Vector(rz[0][0], 0, rz[0][1])])
    return Part.Face(w).revolve(Vector(0, 0, 0), Vector(0, 0, 1), 360.0)


def hole_z(x, y, r):
    return cyl(r, 2 * B, (x, y, -B))


def hole_y(x, z, r):
    return cyl(r, 2 * B, (x, -B, z), (0, 1, 0))


def hole_x(y, z, r):
    return cyl(r, 2 * B, (-B, y, z), (1, 0, 0))


def slot_z(x0, x1, y, w):
    r = w / 2.0
    return box(x0, x1, y - r, y + r, -B, B).fuse([hole_z(x0, y, r), hole_z(x1, y, r)])


def hexagon_prism(af, z0, z1, x=0.0, y=0.0):
    rh = af / math.sqrt(3.0)
    pts = [(x + rh * math.cos(k * math.pi / 3), y + rh * math.sin(k * math.pi / 3)) for k in range(6)]
    return prism_xy(pts, z0, z1)


def wire(points, r):
    """Round wire along a polyline: cylinders with spheres at the corners."""
    parts = []
    for a, b in zip(points[:-1], points[1:]):
        va, vb = Vector(*a), Vector(*b)
        d = vb - va
        parts.append(Part.makeCylinder(r, d.Length, va, d))
    for p in points[1:-1]:
        parts.append(Part.makeSphere(r, Vector(*p)))
    return parts[0].fuse(parts[1:]) if len(parts) > 1 else parts[0]


def mirror_x(s):
    return s.mirror(Vector(0, 0, 0), Vector(1, 0, 0))


def _clean(s):
    try:
        c = s.removeSplitter()
        if c.isValid():
            return c
    except Exception:
        pass
    return s


# --------------------------------------------------------------------------- accessories (Logiform)


def mt5100():
    w, t, half, leg, tab = 50.0, 5.0, 100.0, 100.0, 40.0
    s = box(-half - t, half + t, -w / 2, w / 2, -leg - t, -leg)  # bottom
    s = s.fuse([box(-half - t, -half, -w / 2, w / 2, -leg - t, 0), box(half, half + t, -w / 2, w / 2, -leg - t, 0),
                box(-half - tab, -half, -w / 2, w / 2, -t, 0), box(half, half + tab, -w / 2, w / 2, -t, 0)])
    return s.cut([hole_z(-half - tab / 2, 0, 5.5), hole_z(half + tab / 2, 0, 5.5)])


def caster_strap(length, width, center_hole=None, slot=None, t=2.3):
    """Strap under two parallel pipes (along X); ends wrap the outer side of each pipe."""
    yc = length / 2.0 - (R + t)
    w = width / 2.0
    s = box(-w, w, -yc, yc, -R - t, -R)
    s = s.fuse([arc_x(R, t, -w, w, -90, 90, cy=yc), arc_x(R, t, -w, w, 90, 270, cy=-yc)])
    cuts = []
    if center_hole:
        cuts.append(hole_z(0, 0, center_hole / 2))
    if slot:
        sl, sw = slot
        cuts.append(box(-sw / 2, sw / 2, -sl / 2, sl / 2, -B, B))
    cuts += [hole_z(0, y, 4.5) for y in (-yc + 22, yc - 22)]
    return s.cut(cuts)


def mt5110():
    s = ring_x(R, 2.3, -12.5, 12.5)
    s = s.fuse(box(-12.5, 12.5, -2.3, 2.3, -46.3, -15.0))
    return s.cut(hole_y(0, -36.0, 4.25))


def p_clip(width, t, both_legs, foot):
    w = width / 2.0
    if both_legs:
        s = arc_x(R, t, -w, w, 0, 180)
        sides = (1, -1)
    else:
        s = arc_x(R, t, -w, w, 0, 240)
        sides = (1,)
    for sg in sides:
        s = s.fuse([box(-w, w, *sorted((sg * R, sg * (R + t))), -R, 0.2),
                    box(-w, w, *sorted((sg * R, sg * (R + foot))), -R - t, -R)])
        s = s.cut(hole_z(0, sg * (R + foot - 7), 2.5))
    return s


def mt5113():
    w, t, zb = 12.5, 2.5, -5.1
    s = ring_x(R, t, -w, w).common(box(-B, B, -B, B, zb + 2.5, B))
    s = s.fuse([box(-w, w, 14.0, 46.5, zb, zb + 2.7), box(-w, w, -56.5, -14.0, zb, zb + 2.7)])
    return s.cut([hole_z(x, y, 2.25) for x in (-6, 6) for y in (38.0, -48.0)])


def mt5114():
    s = ring_x(R, 1.2, -10, 10).common(box(-B, B, -B, B, -11.0, B))
    return s.cut(hole_z(0, 0, 2.25))


def _bracket_side(xc, width, drop=24.0, t=2.3):
    """Lower half saddle on the X pipe around x = xc, plus a web down on its +Y side."""
    w = width / 2.0
    s = arc_x(R, t, xc - w, xc + w, 180, 360)
    return s.fuse(box(xc - w, xc + w, R, R + t, -drop, 0.2))


def mt5116():
    side = _bracket_side(60.0, 24.0)
    other = side.mirror(Vector(0, 0, 0), Vector(1, -1, 0))
    plate = prism_xy([(48, 14), (72, 14), (14, 72), (14, 48)], -26.3, -24.0)
    return side.fuse([other, plate]).cut(hole_z(31, 31, 2.75))


def mt5117():
    w, t, yc = 8.5, 2.3, 60.0
    s = arc_x(R, t, -w, w, 180, 360, cy=yc).fuse(arc_x(R, t, -w, w, 180, 360, cy=-yc))
    s = s.fuse([box(-w, w, yc - R - t, yc - R, -24.0, 0.2), box(-w, w, -yc + R, -yc + R + t, -24.0, 0.2),
                box(-w, w, -yc + R, yc - R, -26.3, -24.0)])
    return s.cut(hole_z(0, 0, 2.75))


def mt5118():
    t, l, h = 2.0, 84.0, 67.0
    s = box(0, l, 0, t, 0, h).fuse([box(0, t, 0, l, 0, h),
                                     box(20, 50, t, 22, 20, 22), box(t, 22, 20, 50, 20, 22)])
    return s.cut([hole_z(35, 12, 2.5), hole_z(12, 35, 2.5)])


def mt5119():
    return revolve([(0, 0), (40, 0), (40, 6), (36, 18), (28, 30), (16, 40), (16, 86), (RS, 86), (RS, 39),
                    (26.9, 29.1), (34.6, 17.6), (38.4, 6), (38.4, 1.6), (0, 1.6)])


def mt5119w():
    t = 1.6
    s = box(-50.5, 50.5, -50, 50, 0, 38).cut(box(-50.5 + t, 50.5 - t, -50 + t, 50 - t, -1, 38 - t))
    return s.cut(hole_z(0, 0, 4.5))


def mt5120():
    r = 1.5
    ring = Part.makeTorus(15 + r, r, Vector(0, 0, 0), Vector(0, 1, 0))
    stem = cyl(r, 7.0, (0, 0, -16.5 - 6.5))
    hook = Part.makeTorus(5.0, r, Vector(5, 0, -23.0), Vector(0, 1, 0)).common(box(-B, B, -B, B, -B, -23.0))
    tip = cyl(r, 4.0, (10, 0, -23.0))
    return ring.fuse([stem, hook, tip])


def mt5121():
    s = box(-46.75, 46.75, -32.25, 32.25, 0, 2.3).fuse(tube(16.0, RS, 50.0))
    s = s.cut(cyl(RS, 60, (0, 0, -5)))
    return s.cut([hole_z(x, y, 4.5) for x in (-36, 36) for y in (-22, 22)] + [hole_x(0, 35.0, 2.5)])


def connector(ro, t, length, slit):
    s = tube(ro, ro - t, length, (-length / 2, 0, 0), (1, 0, 0))
    if slit:
        s = s.cut(box(-B, B, -1.0, 1.0, 0, B))
    return s


def mt5125():
    s = arc_x(R, 2.3, -12.5, 12.5, 0, 180)
    loop = wire([(-17, 18, 1.0), (-17, 18, -40), (17, 18, -40), (17, 18, 1.0)], 2.0)
    return s.fuse([loop, box(-19, 19, 15.5, 20, -1.0, 1.5)])


def mt5126():
    s = arc_x(R, 2.0, -13, 13, 0, 180)
    s = s.fuse([box(-13, 13, R, R + 2.0, -26, 0.2), box(-8, 8, R + 2.0, R + 4.0, -40, -10)])
    return s.cut(hole_y(0, -18, 2.5))


def mt5127():
    s = tube(16.0, RS, 38.0)
    rod = wire([(15.0, 0, 10.0), (28.0, 0, 10.0)], 3.0)
    bend = Part.makeTorus(8.0, 3.0, Vector(28, 0, 18), Vector(0, 1, 0)).common(box(28, B, -B, B, -B, 18))
    up = cyl(3.0, 12.0, (36, 0, 18))
    return s.fuse([rod, bend, up]).cut(hole_x(0, 25, 2.5).common(box(-B, 0, -B, B, -B, B)))


def mt5130a():
    t = 1.6
    s = box(-25, 25, -17, 17, 0, t).fuse([box(-25, 25, -17, -17 + t, -4, t), box(-25, 25, 17 - t, 17, -4, t)])
    return s.cut([box(-15, 15, -10, -6, -B, B), box(-15, 15, 6, 10, -B, B), hole_z(-19, 0, 2.5), hole_z(19, 0, 2.5)])


def mt5130b():
    s = arc_x(R, 1.2, -25.5, 25.5, 0, 180)
    return s.cut([box(x - 2, x + 2, -10, 10, -B, B) for x in (-12, 12)] + [hole_z(0, 0, 2.5)])


def mt5138(left=False):
    t = 2.8
    s = box(0, 257, 0, 120, 0, t).fuse([box(0, 257, 0, t, 0, 30), box(257 - t, 257, 0, 120, 0, 30)])
    s = s.fuse(tube(16.0, RS, 65.0 + t, (30, 90, -65.0)))
    s = s.cut([box(100, 160, 40, 80, -B, B), slot_z(185, 235, 100, 8), hole_z(200, 40, 4.5), cyl(RS, 80, (30, 90, -70))])
    return mirror_x(s) if left else s


def mt5139(left=False):
    t, ro = 3.2, 16.0
    zc = t + ro
    s = box(0, 160, 0, 160, 0, t)
    s = s.fuse([tube(ro, RS, 144, (16, 16, zc), (1, 0, 0)), tube(ro, RS, 144, (16, 16, zc), (0, 1, 0)),
                tube(ro, RS, 128 - t, (16, 16, t))])
    s = s.cut([hole_z(x, y, 5.5) for x, y in ((70, 70), (130, 70), (70, 130), (130, 130), (100, 55))])
    return mirror_x(s) if left else s


def mt5151():
    t = 3.0
    s = box(0, 110, 0, t, 0, 125).fuse([box(-40, 150, 0, 30, 125 - t, 125),
                                         box(0, 110, t, 96, 0, t)])
    tri = Part.Face(Part.makePolygon([Vector(50, t, t), Vector(50, 96, t), Vector(50, t, 120), Vector(50, t, t)])).extrude(Vector(t, 0, 0))
    s = s.fuse(tri)
    return s.cut([hole_y(x, z, 4.5) for x in (20, 90) for z in (30, 100)])


def mt5211():
    t = 1.6
    return box(0, 3000, 0, 30, 0, t).fuse(box(0, 3000, 0, t, 0, 30))


def pipe_rest(kind):
    t, ro = 2.3, 16.0
    s = tube(ro, RS, 40.0, (0, 0, -40.0))
    s = s.fuse(box(-16.7, 16.7 if kind != "A" else 35.4, -17, 17, -0.2, t))
    if kind == "snap":
        s = s.fuse([box(14.4, 16.7, -17, 17, 0, 32.9), box(-16.7, -14.4, -17, 17, 0, 32.9)])
    elif kind == "A":
        s = s.fuse([box(-16.7, -14.4, -17, 17, 0, 33.4), box(-16.7, 16.7, -17, 17, 31.1, 33.4)])
    else:  # B
        s = s.fuse([box(-16.7, -14.4, -17, 17, 0, 40.0), box(14.4, 16.7, -17, 17, 0, 12.0)])
    return s.cut([cyl(RS, 50, (0, 0, -45)).common(box(-B, B, -B, B, -B, -0.2)), hole_x(0, -20, 2.5)])


def mt5311():
    t = 1.6
    s = box(-16.4, 16.4, -15, 15, 69.3, 71.7)
    s = s.fuse([box(-16.4, -14.0, -15, 15, 28, 71.7), box(14.0, 16.4, -15, 15, 0, 71.7),
                box(14.0, 14.0 + 44, -15, 15, 0, t)])
    return s.cut([hole_x(0, 50, 4.25), hole_z(45, 0, 4.25)])


def mt5320():
    t = 4.0
    s = box(-50, 50, -19, 19, 27.4 + 8, 27.4 + 8 + t)
    s = s.fuse([box(-19, 19, -13.7 - t, -13.7, 0, 27.4 + 8 + t), box(-19, 19, 13.7, 13.7 + t, 0, 27.4 + 8 + t)])
    return s.cut([hole_z(-35, 0, 4.25), hole_z(35, 0, 3.25), hole_y(0, 12, 3.25)])


def mt5321():
    t = 2.0
    a = box(0, 59.6, -13.7 - t, 13.7 + t, 108 - t, 108).fuse(
        [box(0, 59.6, -13.7 - t, -13.7, 0, 108), box(0, 59.6, 13.7, 13.7 + t, 0, 108)])
    b = box(70, 144, -13.7 - t, 13.7 + t, 92.5 - t, 92.5).fuse(
        [box(70, 144, -13.7 - t, -13.7, 37.5, 92.5), box(70, 144, 13.7, 13.7 + t, 37.5, 92.5)])
    return Part.makeCompound([a.cut(hole_y(30, 60, 4.25)), b.cut(hole_y(107, 70, 4.25))])


def ms4018():
    t = 1.2
    return box(-37.5, 37.5, -22, 22, 20, 20 + t).fuse(
        [box(-37.5, 37.5, -22, -22 + t, 0, 20 + t), box(-37.5, 37.5, 22 - t, 22, 0, 20 + t)])


def ms7318():
    t, rc, w = 0.9, 16.8, 29.0
    xe = 98.0 - rc
    s = box(-xe, xe, -w, w, 33.6 - t, 33.6)
    for sg in (1, -1):
        c = tube(rc, rc - t, 2 * w, (sg * xe, -w, 33.6 - rc), (0, 1, 0))
        c = c.common(box(*sorted((sg * xe, sg * B)), -B, B, -B, B))
        s = s.fuse(c)
    return s


def cg0150():
    t, l = 1.6, 156.5
    s = prism_xy([(0, 0), (l, 0), (0, l)], 0, t)
    ro = 15.7
    zc = t + ro - 0.6  # sockets sit slightly into the plate (no tangent contact)
    s = s.fuse([tube(ro, RS, 30, (l - 30, 16, zc), (1, 0, 0)), tube(ro, RS, 30, (16, l - 30, zc), (0, 1, 0))])
    holes = [hole_z(x, y, 4.5) for x, y in ((40, 40), (70, 30), (30, 70), (95, 25), (25, 95), (55, 55))]
    return s.cut(holes + [hole_z(30, 30, 7)])


def wg0230():
    r = 2.0
    s = wire([(-115, -35, 25), (-115, -35, 0), (115, -35, 0), (115, -35, 25)], r)
    s = s.fuse(wire([(-115, 35, 25), (-115, 35, 0), (115, 35, 0), (115, 35, 25)], r))
    return s.fuse([wire([(-115, -35, 0), (-115, 35, 0)], r), wire([(115, -35, 0), (115, 35, 0)], r)])


# --------------------------------------------------------------------------- adjusters / caps


def cn3010mp():
    return revolve([(5.25, 0), (16.8, 0), (16.8, 19), (14.2, 19), (14.2, 3), (8, 3), (8, 12), (5.25, 12)])


def ac3828():
    return revolve([(6, 0), (19, 0), (19, 9), (14, 9), (14, 2), (6, 2)])


def cn3010ms():
    return revolve([(4.25, 0), (15, 0), (15, 2.0), (13, 2.0), (13, 18.5), (12.2, 18.5), (12.2, 2.0),
                    (7, 2.0), (7, 12), (4.25, 12)])


def ad3012():
    base = revolve([(0, 0), (16, 0), (16, 4), (13, 8), (6, 10), (0, 10)])
    return base.fuse([cyl(5.0, 72.0, (0, 0, 8)), hexagon_prism(17, 40, 48)])


def ac3829():
    return revolve([(0, 0), (18, 0), (18, 8), (16.5, 42), (14, 42), (14, 4), (0, 4)])


def insert_nut(fin_d, flange_d=27.6):
    s = revolve([(4.25, 0), (flange_d / 2, 0), (flange_d / 2, 1.5), (7, 1.5), (7, 17), (4.25, 17)])
    ro = fin_d / 2
    fins = [box(6.5, ro, -0.6, 0.6, 1.4, 16.0).rotate(Vector(0, 0, 0), Vector(0, 0, 1), a) for a in (0, 90, 180, 270)]
    return s.fuse(fins)


INSERT_CORE_VOL = math.pi * (7.0 ** 2 - 4.25 ** 2) * 17.0  # steel nut inside the plastic body


def m10_leveler():
    base = revolve([(0, 0), (19, 0), (19, 3), (12, 8), (7, 10), (7, 14), (0, 14)])
    return base.fuse([cyl(5.0, 50.0, (0, 0, 13)), hexagon_prism(17, 14, 22)])


def sc3028():
    return revolve([(0, 0), (15.3, 0), (15.3, 17.2), (RS, 17.2), (RS, 1.2), (0, 1.2)])


# --------------------------------------------------------------------------- vimetco extras


def vmc_cmb100c():
    """Corner joint for a stem caster: sockets +X, +Y, +Z and an M12 boss underneath."""
    ro, a = 16.5, 18.0
    s = box(-a, a, -a, a, -a, a)
    s = s.fuse([tube(ro, RS, 30, (a - 1, 0, 0), (1, 0, 0)), tube(ro, RS, 30, (0, a - 1, 0), (0, 1, 0)),
                tube(ro, RS, 30, (0, 0, a - 1)), cyl(10.0, 8.0, (0, 0, -a - 8))])
    s = s.cut([box(-a + 3, a - 3, -a + 3, a - 3, -a + 3, a - 3), cyl(5.1, 40, (0, 0, -a - 20))])
    return s


def vmc_bs2820_m12():
    return revolve([(11.45, 0), (13.5, 0), (13.5, 1.5), (12.65, 1.5), (12.65, 20), (5.1, 20), (5.1, 12),
                    (11.45, 12)])


def vmc_bs2808s_m12():
    """Threaded insert M12x1.25 for Ø28 x 0.8 stainless pipe (bore 26.4): flange Ø28 x 1.5 under the
    pipe end, body Ø26.2 x 20 inside, M12 hole (core Ø10.2)."""
    return revolve([(5.1, 0), (14.0, 0), (14.0, 1.5), (13.1, 1.5), (13.1, 21.5), (5.1, 21.5)])


LFM60_PIPE_Z = 81.5  # pipe end above the floor with VMC-LFM-60-12-100S + VMC-BS-2808S-M12 (adjustable)


def vmc_lfm60():
    """Solid stainless leveling foot Ø60 x M12 x H100: pad Ø60 with a domed hub, M12 stud to z = 100,
    lock nut M12 (AF 19) under the insert flange (insert flange bottom at z = LFM60_PIPE_Z - 1.5)."""
    base = revolve([(0, 0), (30, 0), (30, 6), (26, 10), (12, 16), (12, 20), (0, 20)])
    nut_top = LFM60_PIPE_Z - 1.5
    return base.fuse([cyl(6.0, 85.0, (0, 0, 15)), hexagon_prism(19, nut_top - 10.0, nut_top)])


def vmc_ec_d28():
    s = revolve([(0, 0), (14, 0), (14, 3), (0, 3)])
    s = s.fuse(tube(10.0, 8.5, 18.0, (0, 0, 2.5)))
    for z in (6, 10, 14, 18):
        s = s.fuse(tube(13.3, 9.5, 1.5, (0, 0, z)))
    return s


def vmc_ec_d28n():
    return revolve([(0, 0), (15.6, 0), (15.6, 22), (RS, 22), (RS, 2), (0, 2)])


def vmc_cl28p():
    s = box(-17, 17, -32.5, 0, 0, 31).fuse(box(-17, 17, 0, 32.5, 0, 10))
    s = s.cut(cyl(R, 2 * B, (-B, -16.0, 16.0), (1, 0, 0)))
    return s.cut([hole_z(0, 20, 2.5), box(-B, B, -17.0, -15.0, 28.0, B)])


# --------------------------------------------------------------------------- registry


@dataclass
class Acc:
    code: str
    group: str  # accessories | adjusters | vimetco
    weight_g: Optional[float]
    material: str
    note: str
    build: Callable[[], Part.Shape]
    assumed: str = ""
    multi: bool = False
    site_codes: Tuple[str, ...] = ()
    steel_vol: float = 0.0  # steel part of a mixed steel+plastic body


SHEET = "tôn/dây và chi tiết nhỏ giả định, chỉ đúng kích thước bao"
ACC: List[Acc] = [
    Acc("MT-5100", "accessories", 908, "steel", "Forklift hook (U bar under frame)", mt5100,
        "không có bản vẽ: thanh 50x5, chữ U 210 x 100, tai 40"),
    Acc("MT-5109", "accessories", 95.5, "steel", "Caster strap 82 x 35 for 2 pipes", lambda: caster_strap(82, 35, center_hole=22), SHEET),
    Acc("MT-5109W", "accessories", 121, "steel", "Caster strap-W 126 x 30", lambda: caster_strap(126, 30, slot=(40, 8)), SHEET),
    Acc("MT-5110", "accessories", 66, "steel", "Pipe clamp-A: ring + tab", mt5110, SHEET),
    Acc("MT-5111", "accessories", 20, "steel", "Pipe clamp-B: one-foot clip (foot 24, width 16)", lambda: p_clip(16, 1.6, False, 24), SHEET),
    Acc("MT-5112", "accessories", 26, "steel", "Pipe clamp-C: omega clamp (foot 20, width 22)", lambda: p_clip(22, 1.6, True, 20), SHEET),
    Acc("MT-5113", "accessories", 62, "steel", "Board fixing-A: saddle + wings 40 / 30, h 21.6", mt5113, SHEET),
    Acc("MT-5114", "accessories", 14, "steel", "Board fixing-B: C clip with screw hole", mt5114, SHEET),
    Acc("MT-5116", "accessories", 110, "steel", "Board bracket-A: 90° corner, plate 24 below pipes", mt5116, SHEET),
    Acc("MT-5117", "accessories", 72, "steel", "Board bracket-B: straight, saddle 17, plate 24 below", mt5117,
        SHEET + "; khoảng cách 2 ống 120"),
    Acc("MT-5118", "accessories", 176, "steel", "Corner guard 84 x 84 x 67", mt5118, SHEET),
    Acc("MT-5119", "accessories", 226, "steel", "Overlap cap Ø80 / Ø32 x 86", mt5119, SHEET),
    Acc("MT-5119W", "accessories", 330, "steel", "Square cap 101 x 100 x 38 (for welding)", mt5119w, SHEET),
    Acc("MT-5120", "accessories", 8, "steel", "Pipe hanger, wire Ø3, ring Ø30, h 47", mt5120, SHEET),
    Acc("MT-5121", "accessories", 178, "steel", "Stanchion mount 93.5 x 64.5, socket Ø32 x 50", mt5121, SHEET),
    Acc("MT-5123", "accessories", 74, "steel", "Pipe connector (inside pipe), Ø26 x 100", lambda: connector(13.0, 1.2, 100, False),
        "Ø26 x 1.2 giả định (vừa trong ống LP-1100)"),
    Acc("MT-5123C", "accessories", 36.4, "steel", "Pipe connector C-type, Ø23.9 x 100, split", lambda: connector(11.95, 0.7, 100, True), SHEET),
    Acc("MT-5123S", "accessories", 45.1, "steel", "Pipe connector for stainless pipe, split", lambda: connector(12.6, 0.8, 100, True),
        "Ø25.2 x 0.8 giả định"),
    Acc("MT-5125", "accessories", 48, "steel", "Band hanger: saddle + wire loop 34 x 45", mt5125, SHEET),
    Acc("MT-5126", "accessories", 48, "steel", "Lock mount (toggle latch), simplified", mt5126, "chỉ dựng đế + tấm, không có cơ cấu khóa"),
    Acc("MT-5127", "accessories", 70, "steel", "Hanger U-type: sleeve Ø32 x 38 + hook 28", mt5127, SHEET),
    Acc("MT-5130A", "accessories", 22, "steel", "Handle fixing-A 50 x 34 x 4", mt5130a, SHEET),
    Acc("MT-5130B", "accessories", 22, "steel", "Handle fixing-B: saddle 51 long with strap slots", mt5130b, SHEET),
    Acc("MT-5138R", "accessories", 988, "steel", "Corner plate-R 257 x 120, flanges 30, post 65", lambda: mt5138(False), SHEET),
    Acc("MT-5138L", "accessories", 988, "steel", "Corner plate-L (mirror of R)", lambda: mt5138(True), SHEET,
        site_codes=("MT-5318L",)),
    Acc("MT-5139R", "accessories", 1268, "steel", "Caster corner plate-R 160 x 160, post 128", lambda: mt5139(False), SHEET),
    Acc("MT-5139L", "accessories", 1268, "steel", "Caster corner plate-L (mirror of R)", lambda: mt5139(True), SHEET),
    Acc("MT-5151", "accessories", 1268, "steel", "Slide modulator 190 / 110 / 125, simplified", mt5151,
        "dựng rất đơn giản; khối lượng catalogue có thể ghi nhầm"),
    Acc("MT-5211", "accessories", 2250, "steel", "Zn plating angle 30 x 30 x 1.6, 3 m", mt5211),
    Acc("MT-5301", "accessories", 140, "steel", "Pipe snap rest: socket Ø28 + U cradle 28.8", lambda: pipe_rest("snap"), SHEET),
    Acc("MT-5302", "accessories", 169, "steel", "Pipe rest-A: socket + C holder, lip 35.4", lambda: pipe_rest("A"), SHEET),
    Acc("MT-5303", "accessories", 140, "steel", "Pipe rest-B: socket + L holder", lambda: pipe_rest("B"), SHEET),
    Acc("MT-5311", "accessories", 70, "steel", "Caster fixing holder 32.8 x 71.7, foot 44", mt5311, SHEET),
    Acc("MT-5320", "accessories", 264, "steel", "Box stopper-A 100 x 38, clamp 27.4", mt5320, SHEET + "; không kèm bulông"),
    Acc("MT-5321", "accessories", 355, "steel", "Box stopper-B (2 brackets), clamp 27.4", mt5321, SHEET, multi=True),
    Acc("MS-4018SV", "accessories", 60, "steel", "40\" middle stopper for Placon 40", ms4018, "không có bản vẽ: nắp 44 x 75 x 21"),
    Acc("MS-7318SV", "accessories", 126, "steel", "73\" middle stopper 196 x 58 x 33.6", ms7318, SHEET),
    Acc("CG-0150BK", "accessories", 192.21, "steel", "Caster corner guide 156.5, sockets Ø28, M8", cg0150, SHEET),
    Acc("WG-0230", "accessories", None, "steel", "Wire guide 230 x 70", wg0230, "dây Ø4 giả định"),
    # adjusters / caps / insert nuts
    Acc("CN-3010MP", "adjusters", 14, "plastic", "Plastic cap nut M10, Ø33.6 x 19 (over pipe end)", cn3010mp, "lõi ren M10 vẽ Ø10.5"),
    Acc("CN-3010MS", "adjusters", 24, "steel", "Steel cap nut M10, Ø30 x 18.5", cn3010ms, "lỗ ren vẽ Ø8.5"),
    Acc("AC-3828RB", "adjusters", 8, "rubber", "Adjuster rubber cap Ø38 / Ø28 x 9", ac3828),
    Acc("AC-3829RB", "adjusters", 26, "rubber", "Rubber foot cap Ø36 x 42 (over pipe end)", ac3829, SHEET),
    Acc("AD-3012SS", "adjusters", None, "steel", "Leveling foot Ø32, M10 x 70", ad3012,
        "không có bản vẽ Logiform; lấy theo Vimetco VMC-LFR-32-10-70"),
    Acc("IN-1000AM", "adjusters", 16, "steel+plastic", "Insert nut M10 for aluminium pipe (body Ø22.9)", lambda: insert_nut(22.9),
        "lõi thép + vỏ nhựa gộp 1 khối", steel_vol=INSERT_CORE_VOL),
    Acc("IN-1000LM", "adjusters", 16, "steel+plastic", "Easy insert nut M10 for coated pipe LP-1100/1140 (Ø25.5)",
        lambda: insert_nut(25.5, 27.4), "lõi thép + vỏ nhựa gộp 1 khối", steel_vol=INSERT_CORE_VOL),
    Acc("IN-1000SM", "adjusters", 16, "steel+plastic", "Easy insert nut M10 for stainless pipe", lambda: insert_nut(26.0, 27.4),
        "không có bản vẽ: thân Ø26", steel_vol=INSERT_CORE_VOL),
    Acc("M10", "adjusters", None, "steel", "Standard metal leveler M10 x 50, base Ø38", m10_leveler, "không có bản vẽ"),
    Acc("SC-3028SV", "adjusters", 22, "steel", "Steel cap over pipe end, Ø30.6 x 17.2", sc3028, SHEET),
    # vimetco.com.vn extras for Ø28 steel pipe (no Logiform equivalent)
    Acc("VMC-CMB-100C", "vimetco", None, "steel", "Corner joint for stem caster: sockets X/Y/Z + M12 boss", vmc_cmb100c,
        "chỉ có ảnh nhỏ (mô tả trên trang bị chép nhầm): khối 36, ổ ống dài 30, lỗ ren M12 phía dưới"),
    Acc("VMC-BS-2820-M12", "vimetco", None, "steel", "Threaded insert M12 for Ø28 pipe, OD 25.3", vmc_bs2820_m12, "thành 1.2, dài 20 giả định"),
    Acc("VMC-EC-D28", "vimetco", None, "plastic", "Inner end plug for Ø28 pipe (ribbed)", vmc_ec_d28, "kích thước giả định"),
    Acc("VMC-EC-D28N", "vimetco", None, "plastic", "Outer end cap for Ø28 pipe", vmc_ec_d28n, "kích thước giả định"),
    Acc("VMC-CL-28P", "vimetco", None, "plastic", "Table-top clamp for Ø28 pipe, 65 x 34 x 31", vmc_cl28p, SHEET),
    Acc("VMC-BS-2808S-M12", "vimetco", None, "steel", "Threaded insert M12x1.25 for Ø28 x 0.8 stainless pipe",
        vmc_bs2808s_m12, "bích Ø28 x 1.5, thân Ø26.2 x 20 giả định (lòng ống inox 0.8 = Ø26.4)"),
    Acc("VMC-LFM-60-12-100S", "vimetco", None, "steel", "Solid stainless leveling foot Ø60 x M12 x H100 (1200 kg / 4 feet)",
        vmc_lfm60, "đế Ø60 có lõi Ø24, đai ốc khóa M12 (s19) giả định; KT Ø60xM12xH100 theo trang vimetco"),
]

ACC_BY_CODE: Dict[str, Acc] = {a.code: a for a in ACC}

# Listed on logiform.com.vn but not modelled: not a steel part for Ø28 pipe, or a bought-in mechanism.
SKIPPED = {
    "AJ-3143": "ống nhôm định hình", "SC-0200": "nẹp rãnh nhôm định hình", "UG-0125A": "dẫn hướng nhựa cho nhôm định hình",
    "UG-0125C": "dẫn hướng nhựa cho nhôm định hình", "PC-0200": "gioăng bảo vệ nhôm định hình",
    "PH-0300": "không tải được ảnh (ảnh trang hiện PC-0300, nẹp cạnh nhựa)", "PJ-1401BK": "chặn ngược nhựa cho Placon",
    "MT-5143": "lò xo khí (hàng mua ngoài)", "MT-5147": "ray trượt bi (hàng mua ngoài)",
    "MT-5148": "khóa sàn (hàng mua ngoài)", "FS-0200/ 0250/ 0300/ 0350": "giá gập (hàng mua ngoài)",
    "MT-5109L": "trang dùng nhầm ảnh MT-5139L, không có thông tin",
}
