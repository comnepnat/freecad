"""Ø28 grooved aluminium pipe and its die-cast joints (Vimetco VMC-AP-D2812, VMC-AJ-1A, VMC-AJ-2A).

The Vimetco pages give no drawing, so the shapes follow the Logiform drawings of the same joints:
AJA-01 (= AJ-1A, outer T) and AJA-13 (= AJ-2A, 90° bend). Printed there: sleeve Ø33 on the Ø28
pipe, pipe end 29.3 from the axis of the other pipe, 23 inserted, T body 43.5 long, bend 68.6
outside. Read off the drawing by scale: pipe profile (4 raised lobes at 90° with undercut sides),
45° nose of the T, bolt positions. Assumed: seats for the M6x20 bolt, bore of the bend.

The T hooks on one lobe of the other pipe, so it only sits at 0 / 90 / 180 / 270° and cannot be
turned to the 3° lane slope. Its nose is cut at 45°: two T joints fit on two adjacent faces of a
post at the same height.

Frames:
  AJ-1A: other pipe along Z through the origin, arm along +X, bolt along Y;
  AJ-2A: corner of the two pipe axes at the origin, arms along +X and +Z, bolt along Y.
"""

import math
from typing import Dict, List, Tuple

from FreeCAD import Placement, Rotation, Vector
import Part

from lib import metal_joints as mj
from lib.accessories import revolve, tube
from lib.fasteners import make_nut_nu0600, make_socket_screw

PIPE = "VMC-AP-D2812"
TEE = "VMC-AJ-1A"
BEND = "VMC-AJ-2A"
INSERT = "VMC-BS-2812A-M12"
CAP = "VMC-EC-D28A"
BOLT = "VMC-HSCB-M6x20"
NUT = "VMC-NUT-M6"

STOP = 29.3  # pipe end from the axis of the other pipe / from the corner
SOCKET = 23.0
ARM = STOP + SOCKET  # sleeve end from that axis
R = 14.0  # pipe, over the lobes
R_O = 16.5  # sleeve
R_WEB = 12.2  # outer radius between the lobes
LOBE_DEG = 27.0  # half angle of a lobe
NOSE_X = 8.6  # tip of the T from the axis of the other pipe
SPLIT = 0.4  # half gap between the two halves
SEAT = 7.5  # bolt head / nut seat from the split plane
ALU_JOINT = (0.66, 0.68, 0.71)
ALU_JOINT_2 = (0.60, 0.62, 0.65)
B = 100.0


def _profile(r_lobe: float, r_web: float, half_deg: float) -> Part.Face:
    """Closed 4-lobe outline in the XY plane (lobes on +X, +Y, -X, -Y)."""
    edges = []
    h = math.radians(half_deg)
    p = lambda r, a: Vector(r * math.cos(a), r * math.sin(a), 0)
    for k in range(4):
        a = k * math.pi / 2.0
        edges.append(Part.Arc(p(r_lobe, a - h), p(r_lobe, a), p(r_lobe, a + h)).toShape())
        edges.append(Part.makeLine(p(r_lobe, a + h), p(r_web, a + h)))
        b = a + math.pi / 4.0
        edges.append(Part.Arc(p(r_web, a + h), p(r_web, b), p(r_web, a + math.pi / 2.0 - h)).toShape())
        edges.append(Part.makeLine(p(r_web, a + math.pi / 2.0 - h), p(r_lobe, a + math.pi / 2.0 - h)))
    return Part.Face(Part.Wire(edges))


def pipe_face(wall: float) -> Part.Face:
    """Cross-section; the lobe sides get the same wall."""
    side = math.degrees(wall / R_WEB)
    return _profile(R, R_WEB, LOBE_DEG).cut(_profile(R - wall, R_WEB - wall, LOBE_DEG - side))


def section(wall: float) -> Dict[str, float]:
    """Area (mm2), second moment (mm4) about a lobe axis."""
    f = pipe_face(wall)
    return {"A": f.Area, "I": f.MatrixOfInertia.A11}


def make_pipe(p0: Vector, p1: Vector, wall: float) -> Part.Shape:
    d = p1 - p0
    body = pipe_face(wall).extrude(Vector(0, 0, d.Length))
    return mj.tf(body, Placement(p0, Rotation(Vector(0, 0, 1), d)))


def _cyl(r, length, p, d) -> Part.Shape:
    return Part.makeCylinder(r, length, Vector(*p), Vector(*d))


def _bolt_cuts(x: float, z: float) -> List[Part.Shape]:
    """M6 hole along Y at (x, z) with the pockets of the head (-Y) and the nut (+Y)."""
    nut = Part.Face(Part.makePolygon([Vector(x + 6.1 * math.cos(math.radians(60 * k)), SEAT,
                                             z + 6.1 * math.sin(math.radians(60 * k))) for k in range(7)]))
    return [_cyl(3.3, 2 * B, (x, -B, z), (0, 1, 0)), _cyl(5.6, B, (x, -SEAT, z), (0, -1, 0)),
            nut.extrude(Vector(0, B, 0))]


def _halves(body: Part.Shape) -> List[Part.Shape]:
    lo = body.common(Part.makeBox(2 * B, B, 2 * B, Vector(-B, -B - SPLIT, -B)))
    hi = body.common(Part.makeBox(2 * B, B, 2 * B, Vector(-B, SPLIT, -B)))
    return [lo, hi]


def _tee_body() -> Part.Shape:
    body = _cyl(R_O, ARM - NOSE_X, (NOSE_X, 0, 0), (1, 0, 0))
    y = NOSE_X - 0.7  # 45° nose: |y| <= x - 0.7
    nose = Part.Face(Part.makePolygon([Vector(NOSE_X, -y, -B), Vector(NOSE_X + B, -y - B, -B),
                                       Vector(NOSE_X + B, y + B, -B), Vector(NOSE_X, y, -B),
                                       Vector(NOSE_X, -y, -B)])).extrude(Vector(0, 0, 2 * B))
    post = _profile(R + 0.05, R_WEB + 0.05, LOBE_DEG + 0.3).extrude(Vector(0, 0, 2 * B))
    post.translate(Vector(0, 0, -B))
    return body.common(nose).cut([post, _cyl(R + 0.02, B, (STOP, 0, 0), (1, 0, 0))] + _bolt_cuts(22.2, 0.0))


def _bend_body() -> Part.Shape:
    def swept(r_bend, r_arm, x0):
        c = Vector(STOP, 0, STOP)  # bend centre: centre line radius = STOP
        circle = Part.Face(Part.Wire(Part.makeCircle(r_bend, Vector(STOP, 0, 0), Vector(1, 0, 0))))
        bend = circle.revolve(c, Vector(0, 1, 0), 90.0)
        return [bend, _cyl(r_arm, B if x0 else SOCKET, (STOP, 0, 0), (1, 0, 0)),
                _cyl(r_arm, B if x0 else SOCKET, (0, 0, STOP), (0, 0, 1))]

    outer, inner = swept(R_O, R_O, 0), swept(10.0, R + 0.02, 1)
    return outer[0].fuse(outer[1:]).cut(inner + _bolt_cuts(11.9, 11.9))


_CACHE: Dict[str, List[Dict]] = {}


def build_set(code: str) -> List[Dict]:
    """Components of a joint set in its own frame."""
    if code not in _CACHE:
        body, (x, z) = {TEE: (_tee_body, (22.2, 0.0)), BEND: (_bend_body, (11.9, 11.9))}[code]
        comps = [{"label": f"{code} (nửa {k + 1})", "group": "joint", "color": col, "shape": sh}
                 for k, (sh, col) in enumerate(zip(_halves(body()), (ALU_JOINT, ALU_JOINT_2)))]
        up = Rotation(Vector(0, 0, 1), Vector(0, 1, 0))
        comps += [{"label": BOLT, "group": "fastener", "color": mj.BOLT_COLOR,
                   "shape": mj.tf(make_socket_screw(6.0, 20.0), Placement(Vector(x, -SEAT, z), up))},
                  {"label": NUT, "group": "fastener", "color": mj.NUT_COLOR,
                   "shape": mj.tf(make_nut_nu0600(), Placement(Vector(x, SEAT, z), up))}]
        _CACHE[code] = comps
    return _CACHE[code]


def make_insert() -> Part.Shape:
    """VMC-BS-2812A-M12: M12 insert for the grooved pipe (flange Ø28 x 1.5, simplified round body)."""
    return revolve([(5.1, 0), (14.0, 0), (14.0, 1.5), (10.9, 1.5), (10.9, 21.5), (5.1, 21.5)])


def make_cap() -> Part.Shape:
    """VMC-EC-D28A: end plug for the grooved pipe (assumed shape, flange face at Z = 0)."""
    s = revolve([(0, 0), (14, 0), (14, 3), (0, 3)])
    return s.fuse(tube(10.8, 9.0, 15.0, (0, 0, 2.5)))


def end_points(a: Vector, b: Vector) -> Tuple[Vector, Vector]:
    """Pipe ends between two joints whose axes / corners are at a and b."""
    d = b - a
    d.normalize()
    return a + d * STOP, b - d * STOP
