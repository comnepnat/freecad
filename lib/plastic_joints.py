"""Logiform PLASTIC JOINTS (PJ-xxx, PG-xxx, HG/UG handle guides) for Ø28 pipe.

Simplified models from the catalogue drawings (Leanway sheets on logiform.com.vn):
the dimensions written on the drawing are kept, wall thickness and small details
are assumptions. Unless stated otherwise the Ø28 pipe runs along X through the origin;
sockets of the corner joints point along +X, +Y and ±Z.
"""

import math

from FreeCAD import Vector
import Part

from lib.accessories import (
    Acc,
    B,
    arc_x,
    box,
    cyl,
    hole_x,
    hole_y,
    hole_z,
    revolve,
    ring_x,
    tube,
)

RI = 14.1  # socket bore (slip fit on Ø28)
RO = 17.0  # socket outside, wall 2.9 (assumed)


def _sock(d, length, stop):
    """Solid socket body from the origin along unit axis d, and its bore from `stop` outward."""
    v = Vector(*d)
    body = Part.makeCylinder(RO, length, Vector(0, 0, 0), v)
    bore = Part.makeCylinder(RI, length - stop + 1.0, v * stop, v)
    return body, bore


def _joint(socks, top_flat=False, round_corner=False):
    bodies, bores = zip(*[_sock(*s) for s in socks])
    s = bodies[0].fuse(list(bodies[1:]))
    if round_corner:
        s = s.fuse(Part.makeSphere(RO, Vector(0, 0, 0)))
    if top_flat:  # flat round top cap over the corner
        s = s.fuse(cyl(RO + 6.0, 3.0, (0, 0, RO - 3.0)))
    # hollow core (molded part): open inside, a 2.5 mm stop wall left in each socket
    cores = [Part.makeCylinder(RI, d[2] - 2.5, Vector(0, 0, 0), Vector(*d[0])) for d in socks if d[2] > 4.0]
    return s.cut(list(bores) + cores)


def _gusset(z, size=30.0, t=2.5):
    """Triangular web between the +X and +Y sockets, as in the PJ-104 drawings."""
    w = Part.makePolygon([Vector(RO - 1, RO - 1, z), Vector(RO + size, RO - 1, z), Vector(RO - 1, RO + size, z),
                          Vector(RO - 1, RO - 1, z)])
    return Part.Face(w).extrude(Vector(0, 0, t))


def pj104c():
    s = _joint([((1, 0, 0), 49.0, 19.0), ((0, 1, 0), 49.0, 19.0), ((0, 0, -1), 49.0, 19.0)], top_flat=True,
               round_corner=True)
    return s.fuse(_gusset(-6.0))


def pj104d():
    return _joint([((1, 0, 0), 49.0, 19.0), ((0, 1, 0), 49.0, 19.0), ((0, 0, 1), 33.0, 3.0),
                   ((0, 0, -1), 33.0, 3.0)], round_corner=True).fuse(_gusset(-1.25))


def pj105():
    return _joint([((1, 0, 0), 50.0, 20.0), ((0, 0, -1), 50.0, 20.0)], round_corner=True)


def pj118():
    s = tube(RO, RI, 66.0, (0, 0, -33.0))
    arm = Part.makeCylinder(RO, 47.0, Vector(0, 0, 0), Vector(1, 0, 0))
    return s.fuse(arm).cut([cyl(RI, 66.0 + 2, (0, 0, -34.0)), cyl(RI, 31.0, (17.0, 0, 0), (1, 0, 0))])


def sleeve(length, ro, slit, ribs):
    s = ring_x(RI - 0.05, ro - RI + 0.05, -length / 2, length / 2)
    if slit:
        s = s.cut(box(-B, B, -0.8, 0.8, -B, 0))
    for x in ribs:  # snap ribs on top
        s = s.fuse(box(x - 2.0, x + 2.0, -5.0, 5.0, ro - 0.5, ro + 1.5))
    return s


def pj141():
    t, h = 2.0, 12.0
    s = ring_x(RI - 0.05, t, -h / 2, h / 2).cut(box(-B, B, -B, B, -1.0, 1.0).common(box(-B, B, 0, B, -B, B)))
    s = s.cut(box(-B, B, RI - 1, B, -1.0, 1.0))  # split at +Y
    ears = [box(-h / 2, h / 2, RI, RI + 10.0, z0, z1) for z0, z1 in ((1.0, 4.0), (-4.0, -1.0))]
    return s.fuse(ears).cut(hole_z(0, RI + 6.0, 1.9))


def pj109():
    t, w, p = 2.4, 50.0, 34.0 / 2.0
    a = arc_x(RI - 0.05, t, -w / 2, w / 2, 130, 410, cz=p)  # opens upward
    b = arc_x(RI - 0.05, t, -w / 2, w / 2, -50, 230, cz=-p)  # opens downward
    web = box(-w / 2, w / 2, -4.0, 4.0, -p + RI - 0.5, p - RI + 0.5)
    return a.fuse([b, web])


def inner_cap(head_d, fin_d, ri_wall=1.2):
    s = revolve([(0, 0), (head_d / 2, 0), (head_d / 2, 2.0), (fin_d / 2 - 1.5, 2.5), (fin_d / 2 - 1.5, 19.0),
                 (fin_d / 2 - 1.5 - ri_wall, 19.0), (fin_d / 2 - 1.5 - ri_wall, 2.5), (0, 2.5)])
    for z in (6.0, 11.0, 16.0):
        s = s.fuse(revolve([(fin_d / 2 - 1.6, z), (fin_d / 2, z + 1.2), (fin_d / 2 - 1.6, z + 2.4)]))
    return s


def clip_tab(width, tab_y, tab_z, t=2.5, tab_t=3.5, open_deg=(210, 300)):
    """C clip on the X pipe with a flat tab out to y = tab_y at height tab_z."""
    a0, a1 = open_deg
    s = arc_x(RI - 0.05, t, -width / 2, width / 2, a1 - 360, a0)
    tab = box(-width / 2, width / 2, 0.0, tab_y, tab_z, tab_z + tab_t)
    return s.fuse(tab).cut([cyl(RI - 0.05, 2 * B, (-B, 0, 0), (1, 0, 0)), hole_z(0, tab_y - 9.0, 2.25)])


def pj138b():
    t, w = 1.6, 20.0
    s = arc_x(RI - 0.05, t, -w / 2, w / 2, -60, 240)
    tail = box(-w / 2, w / 2, -RI - t, -RI, -24.0, 0.0).fuse(box(-w / 2, w / 2, -RI - t, -RI + 4.0, -24.0, -22.4))
    return s.fuse(tail).cut(cyl(RI - 0.05, 2 * B, (-B, 0, 0), (1, 0, 0)))


def pj138c():
    s = revolve([(RI - 0.05, 0), (16.6, 0), (14.8, 17.0), (RI - 0.05, 17.0)])
    return s.cut(box(0, B, -1.5, 1.5, -B, B))


def pj138s():
    t, w = 1.5, 20.0
    s = arc_x(RI - 0.05, t, -w / 2, w / 2, -60, 240)
    top = box(-w / 2, w / 2, -16.0, 16.0, RI, RI + t).fuse(
        [box(-w / 2, w / 2, -16.0, -16.0 + t, -RI + 4.0, RI + t), box(-w / 2, w / 2, 16.0 - t, 16.0, -RI + 4.0, RI + t)])
    return s.fuse(top).cut([cyl(RI - 0.05, 2 * B, (-B, 0, 0), (1, 0, 0)), hole_x(12.0, RI - 4.0, 1.5),
                            hole_x(-12.0, RI - 4.0, 1.5)])


def pj146():
    t, w, zc = 2.5, 34.0, 2.5 + RI
    s = arc_x(RI - 0.05, t, -w / 2, w / 2, 180, 360, cz=zc)
    walls = [box(-w / 2, w / 2, RI - 0.05, RI + t, 0.0, 26.0), box(-w / 2, w / 2, -RI - t, -RI + 0.05, 0.0, 26.0)]
    feet = [box(-w / 2, w / 2, RI, RI + 14.0, 0.0, t), box(-w / 2, w / 2, -RI - 14.0, -RI, 0.0, t)]
    return s.fuse(walls + feet).cut([hole_z(0, RI + 8.0, 2.25), hole_z(0, -RI - 8.0, 2.25)])


def pj149():
    return revolve([(0, 0), (15.8, 0), (15.8, 20.0), (RI - 0.05, 20.0), (RI - 0.05, 2.0), (0, 2.0)])


def pj159():
    t = 2.5
    s = arc_x(RI - 0.05, t, -15.0, 15.0, -40, 220)
    top = 66.0 - (RI - 0.05 + t) * math.sin(math.radians(40))  # overall 66 from the clip's lowest point
    sock = tube(RI + t, RI - 0.05, top - RI, (0, 0, RI))
    base = cyl(RI + t, top - 30.0 - RI, (0, 0, RI))  # socket depth 30
    return s.fuse([sock, base]).cut(cyl(RI - 0.05, 2 * B, (-B, 0, 0), (1, 0, 0)))


def pj180():
    t = 3.0
    s = box(-24.5, 24.5, 0, t, 0, 60.0).fuse([box(-24.5, 24.5, 0, 8.0, 60.0, 63.0), box(-24.5, 24.5, 5.0, 8.0, 55.0, 63.0)])
    s = s.fuse(box(-17.0, 17.0, 0, t, -9.0, 0.0))
    return s.cut([hole_y(-12.0, 15.0, 5.0), hole_y(12.0, 15.0, 5.0), box(-1.5, 1.5, -B, B, 25.0, 50.0)])


def divider(width, height, t_clip, blade_t, blade_w, closed=False):
    """Clip on the X pipe with a flat blade standing up (PG-199, PG-202)."""
    if closed:
        s = ring_x(RI - 0.05, t_clip, -width / 2, width / 2)
        s = s.fuse(box(-width / 2, width / 2, -3.0, 3.0, -RI - t_clip - 6.0, -RI)).cut(
            [box(-B, B, -0.8, 0.8, -B, -RI + 1.0), hole_y(0, -RI - t_clip - 2.5, 1.6)])
    else:
        s = arc_x(RI - 0.05, t_clip, -width / 2, width / 2, -60, 240)
    zb = -RI - t_clip - 6.0 if closed else -(RI - 0.05 + t_clip) * math.sin(math.radians(60))
    blade = box(-width / 2, width / 2, -blade_w / 2, blade_w / 2, RI, zb + height)
    blade = blade.cut(box(-B, B, -blade_w / 2 + blade_t, blade_w / 2 - blade_t, RI + 6.0, zb + height - blade_t))
    return s.fuse(blade).cut(cyl(RI - 0.05, 2 * B, (-B, 0, 0), (1, 0, 0)))


def panel_guide(kind):
    t = 2.5
    s = box(0, 70, 0, 36, 0, t)
    if kind == "U":
        s = s.fuse(box(0, 70, 36 - t, 36, 0, 40.5))
        s = s.fuse([box(20, 50, 36 - t, 36, 40.5, 84), box(20, 50, 36 + 3.5, 36 + 3.5 + t, 40.5 - 6, 84),
                    box(20, 50, 36 - t, 36 + 3.5 + t, 40.5 - 6 - t, 40.5 - 6)])
        holes = [hole_y(29.0, 25.0, 2.55), hole_y(41.0, 25.0, 2.55)]
    else:
        s = s.fuse(box(0, 70, 36 - t, 36, 0, 34)).fuse(box(20, 50, 36 - t, 36, 34, 75))
        holes = [hole_y(29.0, 20.0, 2.55), hole_y(41.0, 20.0, 2.55)]
    return s.cut(holes)


def handle_guide(ring_w, ro, bar_w, bar_h):
    s = ring_x(RI - 0.05, ro - RI + 0.05, -ring_w / 2, ring_w / 2)
    y_end = 165.0 - ro
    bar = box(-bar_w / 2, bar_w / 2, ro - 3.0, y_end, -bar_h / 2, bar_h / 2)
    eye = Part.makeCylinder(bar_w / 2 + 1.0, bar_h, Vector(0, y_end, -bar_h / 2), Vector(0, 0, 1))
    bar = bar.fuse(eye).cut(hole_z(0, y_end, 3.1))
    return s.fuse(bar).cut(cyl(RI - 0.05, 2 * B, (-B, 0, 0), (1, 0, 0)))


A = "giữ kích thước ghi trên bản vẽ; thành nhựa ~2-3 mm và chi tiết nhỏ là giả định"
PJ = [
    Acc("PJ-104C", "plastic", 47.0, "abs", "Plastic joint top flat type: 3 sockets (X, Y, -Z), h 66, depth 30", pj104c, A),
    Acc("PJ-104D", "plastic", 45.51, "abs", "Plastic joint 3-way type: 4 sockets (X, Y, ±Z), h 66, depth 30", pj104d, A),
    Acc("PJ-104S", "plastic", 11.39, "abs", "Sleeve for HJ-10/11/20, Ø28 x 64", lambda: sleeve(64.0, 16.0, False, (-15.0, 0.0, 15.0)), A),
    Acc("PJ-105", "plastic", 33.10, "abs", "Plastic joint L type: 2 sockets, h 67, depth 30", pj105, A),
    Acc("PJ-109", "plastic", 22.43, "abs", "Double clip for 2 parallel pipes, 50 long, pitch 34", pj109, A),
    Acc("PJ-110C", "plastic", 3.08, "abs", "Pipe inner cap for Logiform pipe, head Ø27.6, h 19",
        lambda: inner_cap(27.6, 26.3), A + "; vây Ø26.3 (lòng ống LP-1100)"),
    Acc("PJ-110S", "plastic", 3.61, "abs", "Pipe inner cap for stainless pipe, head Ø28.5, h 19",
        lambda: inner_cap(28.5, 25.9), A + "; vây Ø25.9"),
    Acc("PJ-113", "plastic", 12.7, "abs", "Pipe clamp with top tab (66 x 34), hole Ø4.5",
        lambda: clip_tab(34.0, 66.0 - RI - 2.0, RI - 0.3), A),
    Acc("PJ-113B", "plastic", 12.7, "abs", "Plate support bracket: clip + side tab at pipe centre (66 x 34)",
        lambda: clip_tab(34.0, 66.0 - RI - 2.0, -1.25, open_deg=(120, 200)), A + "; tai ngang tâm ống"),
    Acc("PJ-118", "plastic", 28.92, "abs", "Plastic joint 2-way: through collar h 66 + 1 socket depth 30", pj118, A),
    Acc("PJ-138B", "plastic", 4.36, "abs", "Name plate hanger, width 20, h 38", pj138b, A),
    Acc("PJ-138C", "plastic", 3.29, "abs", "Tapered edge ring Ø28, h 17, split", pj138c, A),
    Acc("PJ-138S", "plastic", 4.25, "abs", "Horizontal holder 32 x 20 x 29", pj138s, A),
    Acc("PJ-140A", "plastic", 5.98, "abs", "Sleeve for HJ-10/11/20, Ø28 x 36, split", lambda: sleeve(36.0, 15.7, True, (-8.0, 8.0)), A),
    Acc("PJ-141", "plastic", 3.75, "abs", "Plastic sleeve ring for HJ-10/11/20, h 12, bolt ears", pj141, A),
    Acc("PJ-146", "plastic", 11.05, "abs", "Plastic hinge / cradle, width 34, h 26, 2 feet", pj146, A),
    Acc("PJ-149", "plastic", 5.09, "abs", "Pipe outer cap Ø28, h 20", pj149, A),
    Acc("PJ-159", "plastic", 19.32, "abs", "Plastic joint hook: socket on a clip, h 66, depth 30", pj159, A),
    Acc("PJ-180", "plastic", 12.69, "abs", "Band hook 49 x 69", pj180, A + "; không gắn trên ống"),
    Acc("PG-199", "plastic", 6.11, "abs", "Plastic divider: clip width 15 + blade, h 72",
        lambda: divider(15.0, 72.0, 1.6, 1.6, 26.0), A + "; bản vẽ ghi PJ-199", site_codes=("PJ-199",)),
    Acc("PG-202", "plastic", 18.25, "abs", "Plastic divider: ring clamp + blade, h 142",
        lambda: divider(15.0, 142.0, 2.5, 2.5, 26.0, closed=True), A + "; bản vẽ ghi PJ-202", site_codes=("PJ-202",)),
    Acc("PG-2870A", "plastic", 23.39, "abs", "Panel guide U type 70 x 36 x 84, 2 rivets Ø5.1", lambda: panel_guide("U"), A),
    Acc("PG-2870B", "plastic", 17.5, "abs", "Panel guide L type 70 x 36 x 75, 2 rivets Ø5.1", lambda: panel_guide("L"), A),
    Acc("HG-0165A", "plastic", 30.33, "elastomer", "Handle guide (elastomer): ring width 22, length 165, eye Ø6.2",
        lambda: handle_guide(22.0, 19.0, 12.0, 8.0), A),
    Acc("UG-0165", "plastic", 43.83, "urethane", "Urethane handle guide: ring width 25, length 165, eye Ø6.2",
        lambda: handle_guide(25.0, 20.0, 14.0, 10.0), A),
]

PJ_SKIPPED = {"AJ-01C": "chi tiết nhôm đúc cho nhôm định hình (ảnh catalogue), không phải khớp nhựa cho ống Ø28"}
