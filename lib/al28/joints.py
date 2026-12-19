"""AJ-series die-cast aluminium joints for Ø28 aluminium profile pipe.

Every set is two half-shells split on the XZ plane (y = 0), clamped by M6 socket bolts
along Y. The half-shells hook into the 45° grooves of the pipes (half-ridges on the
through pipe, full ridges inside the sleeves), which is what stops the joint rotating.

Catalogue dimensions used (Logiform/Leanway): outer Ø33, bore Ø28, sleeve 23 mm,
pipe stop 29.3 mm from the through-pipe axis (AJ-01/04/09/13), AJ-04 overall 104.7,
AJ-08 pipe pitch 42 / height 27.7, AJ-08A pitch 34.5 / 55.7 × 33, AJ-09 height 68,
AJ-13B 68 × 68 with 25 mm plugs. Everything else is an estimate.
"""

import math
from typing import Callable, Dict, List, Tuple

import FreeCAD
from FreeCAD import Matrix, Vector
import Part

from lib.al28.config import Al28Config
from lib.al28.fasteners import make_bolt_m6
from lib.al28.profiles import envelope_face, inner_face, make_al_pipe
from lib.fasteners import make_nut_nu0600

BIG = 400.0
O = Vector(0, 0, 0)
X = Vector(1, 0, 0)
Y = Vector(0, 1, 0)
Z = Vector(0, 0, 1)

COL_HALF_A = (0.80, 0.82, 0.85)
COL_HALF_B = (0.66, 0.70, 0.76)
COL_BOLT = (0.22, 0.24, 0.28)
COL_NUT = (0.52, 0.55, 0.60)
COL_PIPE = (0.62, 0.74, 0.86)


# ----------------------------------------------------------------------------- helpers
def _axis_matrix(d: Vector, origin: Vector = O) -> Matrix:
    """Rigid transform: local Z -> d, local Y -> global Y (d must lie in the XZ plane)."""
    z = Vector(d).normalize()
    y = Vector(Y)
    x = y.cross(z)
    if x.Length < 1e-9:
        raise ValueError("Axis must not be parallel to Y")
    x.normalize()
    return Matrix(
        x.x, y.x, z.x, origin.x,
        x.y, y.y, z.y, origin.y,
        x.z, y.z, z.z, origin.z,
        0, 0, 0, 1,
    )


def _placed(shape: Part.Shape, m: Matrix) -> Part.Shape:
    s = shape.copy()
    s.transformShape(m)
    return s


def _rotated(shape: Part.Shape, axis: Vector, angle: float, center: Vector = O) -> Part.Shape:
    s = shape.copy()
    s.rotate(center, axis, angle)
    return s


def _clean(shape: Part.Shape) -> Part.Shape:
    shape = shape.removeSplitter()
    if len(shape.Solids) != 1:
        vols = sorted((s.Volume for s in shape.Solids), reverse=True)
        raise RuntimeError(f"Joint half is not a single solid: volumes {vols}")
    return shape.Solids[0]


def cyl(r: float, d: Vector, s0: float, s1: float, origin: Vector = O) -> Part.Shape:
    d = Vector(d).normalize()
    return Part.makeCylinder(r, s1 - s0, origin + d * s0, d)


def pipe_envelope(cfg: Al28Config, d: Vector, s0: float, s1: float, origin: Vector = O) -> Part.Shape:
    """Pipe outer contour + fit clearance, extruded along d from s0 to s1."""
    sol = envelope_face(cfg, cfg.fit_clearance).extrude(Vector(0, 0, s1 - s0))
    sol.translate(Vector(0, 0, s0))
    return _placed(sol, _axis_matrix(d, origin))


def pipe_along(code: str, cfg: Al28Config, d: Vector, s0: float, s1: float, origin: Vector = O) -> Part.Shape:
    p = make_al_pipe(code, s1 - s0, cfg)
    p.translate(Vector(0, 0, s0))
    return _placed(p, _axis_matrix(d, origin))


def half_space(cfg: Al28Config) -> Part.Shape:
    """Region y >= split_gap / 2 (half-shell A)."""
    return Part.makeBox(2 * BIG, BIG, 2 * BIG, Vector(-BIG, cfg.g2, -BIG))


def xy_prism(pts: List[Tuple[float, float]], z0: float = -BIG, z1: float = BIG) -> Part.Shape:
    vs = [Vector(x, y, z0) for x, y in pts]
    return Part.Face(Part.makePolygon(vs + [vs[0]])).extrude(Vector(0, 0, z1 - z0))


def nose_prism(sign: float = 1.0) -> Part.Shape:
    """Region sign*x >= y: the joint nose stops on the radial line through the 45° groove."""
    pts = [(-1.0, -1.0), (2 * BIG, -1.0), (2 * BIG, BIG), (BIG, BIG)]
    if sign < 0:
        pts = [(-x, y) for x, y in reversed(pts)]
    return xy_prism(pts)


def bolt_cut(cfg: Al28Config, bx: float, bz: float, y_seat: float, hex_angle: float = 0.0) -> Part.Shape:
    """Ø6.6 through hole along Y + hex pocket (nut / head seat) from y_seat outward (+Y)."""
    hole = cyl(cfg.bolt_hole_d / 2.0, Y, -BIG, BIG, Vector(bx, 0, bz))
    r_hex = cfg.hex_pocket_af / math.sqrt(3.0)
    pts = []
    for k in range(6):
        a = math.radians(hex_angle + 60.0 * k)
        pts.append(Vector(bx + r_hex * math.cos(a), y_seat, bz + r_hex * math.sin(a)))
    pocket = Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(Vector(0, 60.0, 0))
    return hole.fuse(pocket)


def dimple_cut(cfg: Al28Config, p: Vector) -> Part.Shape:
    """Small locating hole through the outer wall of a sleeve (along +Y)."""
    return cyl(cfg.dimple_d / 2.0, Y, 0.0, BIG, Vector(p.x, 0, p.z))


def fastener_pair(
    cfg: Al28Config, bx: float, bz: float, y_seat: float, length: float, hex_angle: float = 0.0
) -> Tuple[Part.Shape, Part.Shape]:
    """Bolt head seated at +y_seat (shank toward -Y) and nut seated at -y_seat."""
    if length < 2 * y_seat + 5.0 - 1e-6:
        raise ValueError(f"M6x{length} too short for seats at ±{y_seat} mm")
    bolt = make_bolt_m6(length)
    bolt.rotate(O, X, 90.0)
    bolt.translate(Vector(bx, y_seat, bz))
    nut = make_nut_nu0600()
    nut.rotate(O, Z, hex_angle)
    nut.rotate(O, X, 90.0)
    nut.translate(Vector(bx, -y_seat, bz))
    return bolt, nut


# ----------------------------------------------------------------------------- joint halves
def aj01_half(cfg: Al28Config) -> Part.Shape:
    """AJ-01: branch end onto the side of a through pipe (T). Two identical halves."""
    s0, s1 = cfg.pipe_stop, cfg.sleeve_end
    body = cyl(cfg.r_out, X, 0.0, s1).common(half_space(cfg)).common(nose_prism(+1))
    body = body.cut(pipe_envelope(cfg, Z, -BIG, BIG))
    body = body.cut(pipe_envelope(cfg, X, s0, s1 + 5.0))
    body = body.cut(bolt_cut(cfg, cfg.bolt_offset, 0.0, 9.0))
    body = body.cut(dimple_cut(cfg, Vector((s0 + s1) / 2.0, 0, 0)))
    return _clean(body)


def aj04_half(cfg: Al28Config) -> Part.Shape:
    """AJ-04: two coaxial branch ends on both sides of a through pipe (cross). 104.7 mm long."""
    s0, s1 = cfg.pipe_stop, cfg.sleeve_end
    body = cyl(cfg.r_out, X, -s1, s1).common(half_space(cfg))
    body = body.cut(pipe_envelope(cfg, Z, -BIG, BIG))
    for sgn in (1.0, -1.0):
        d = X * sgn
        body = body.cut(pipe_envelope(cfg, d, s0, s1 + 5.0))
        body = body.cut(bolt_cut(cfg, sgn * cfg.bolt_offset, 0.0, 9.0))
        body = body.cut(dimple_cut(cfg, d * ((s0 + s1) / 2.0)))
    return _clean(body)


def aj09_half(cfg: Al28Config) -> Part.Shape:
    """AJ-09: two parallel branch ends (pitch 35) onto one through pipe. Height 68."""
    s0, s1, r, p2 = cfg.pipe_stop, cfg.sleeve_end, cfg.r_out, cfg.aj09_pitch / 2.0
    body = cyl(r, X, 0.0, s1, Vector(0, 0, p2)).fuse(cyl(r, X, 0.0, s1, Vector(0, 0, -p2)))
    body = body.fuse(Part.makeBox(s0, r, 2 * p2, Vector(0, 0, -p2)))
    body = body.common(half_space(cfg)).common(nose_prism(+1))
    body = body.cut(pipe_envelope(cfg, Z, -BIG, BIG))
    for zc in (p2, -p2):
        body = body.cut(pipe_envelope(cfg, X, s0, s1 + 5.0, Vector(0, 0, zc)))
        body = body.cut(dimple_cut(cfg, Vector((s0 + s1) / 2.0, 0, zc)))
    body = body.cut(bolt_cut(cfg, cfg.bolt_offset, 0.0, 9.0))
    return _clean(body)


ELBOW_BOLT = (7.0, 7.0)  # est. bolt position (x, z) in the elbow corner


def aj13_half(cfg: Al28Config) -> Part.Shape:
    """AJ-13: 90° elbow joining two pipe ends (68.6 × 68.6 outer)."""
    s0, s1, r = cfg.pipe_stop, cfg.sleeve_end, cfg.r_out
    body = cyl(r, X, 0.0, s1).fuse(cyl(r, Z, 0.0, s1)).fuse(Part.makeSphere(r))
    body = body.common(half_space(cfg))
    for d in (X, Z):
        body = body.cut(pipe_envelope(cfg, d, s0, s1 + 5.0))
        body = body.cut(cyl(12.0, d, 13.0, s0 + 0.5))  # casting core behind the pipe stop
        body = body.cut(dimple_cut(cfg, d * ((s0 + s1) / 2.0)))
    bx, bz = ELBOW_BOLT
    body = body.cut(bolt_cut(cfg, bx, bz, 8.5, hex_angle=45.0))
    return _clean(body)


AJ13B_ARM = 29.0
AJ13B_PLUG = 25.0


def aj13b_half(cfg: Al28Config, pipe_wall: float = 1.2) -> Part.Shape:
    """AJ-13B: 90° elbow with internal plugs (pipe slides over the plug, flush Ø28 outside)."""
    r = cfg.pipe_r
    body = cyl(r, X, 0.0, AJ13B_ARM).fuse(cyl(r, Z, 0.0, AJ13B_ARM)).fuse(Part.makeSphere(r))
    plug_face = inner_face(cfg, pipe_wall).makeOffset2D(-0.15, join=0)
    plug = plug_face.extrude(Vector(0, 0, AJ13B_PLUG + 1.0))
    plug.translate(Vector(0, 0, AJ13B_ARM - 1.0))
    for d in (X, Z):
        body = body.fuse(_placed(plug, _axis_matrix(d)))
    body = body.common(half_space(cfg))
    for d in (X, Z):
        body = body.cut(cyl(9.8, d, 12.5, AJ13B_ARM + AJ13B_PLUG + 1.0))
    bx, bz = 6.0, 6.0
    body = body.cut(bolt_cut(cfg, bx, bz, 6.5, hex_angle=45.0))
    return _clean(body)


AJ45_STOP = 36.0  # est. pipe stop along the 45° branch axis
AJ45_BOLT_S = 26.9  # est. bolt position along the branch axis


def aj45r_half(cfg: Al28Config) -> Part.Shape:
    """AJ-45R: branch at 45° onto a through pipe (+Y half). AJ-45L is its mirror image."""
    d = Vector(math.sin(math.radians(45)), 0, math.cos(math.radians(45)))
    s1 = AJ45_STOP + cfg.sleeve_len
    body = cyl(cfg.r_out, d, 0.0, s1).common(half_space(cfg)).common(nose_prism(+1))
    body = body.cut(pipe_envelope(cfg, Z, -BIG, BIG))
    body = body.cut(pipe_envelope(cfg, d, AJ45_STOP, s1 + 5.0))
    b = d * AJ45_BOLT_S
    body = body.cut(bolt_cut(cfg, b.x, b.z, 9.0))
    body = body.cut(dimple_cut(cfg, d * (AJ45_STOP + cfg.sleeve_len / 2.0)))
    return _clean(body)


def _parallel_clamp(
    cfg: Al28Config, pitch: float, height: float, outline: List[Tuple[float, float]],
    y_seat: float, shell: float = 0.0,
) -> Part.Shape:
    """Plate between/over two parallel pipes (axes along Z at x = ±pitch/2)."""
    body = xy_prism(outline, -height / 2.0, height / 2.0)
    if shell > 0.0:
        keep = Part.makeBox(pitch, BIG, height, Vector(-pitch / 2.0, -1, -height / 2.0))
        for sx in (1.0, -1.0):
            keep = keep.fuse(cyl(cfg.pipe_r + cfg.fit_clearance + shell, Z, -height, height,
                                 Vector(sx * pitch / 2.0, 0, 0)))
        body = body.common(keep)
    body = body.common(half_space(cfg))
    for sx in (1.0, -1.0):
        body = body.cut(pipe_envelope(cfg, Z, -BIG, BIG, Vector(sx * pitch / 2.0, 0, 0)))
    body = body.cut(bolt_cut(cfg, 0.0, 0.0, y_seat))
    return _clean(body)


AJ08_PITCH, AJ08_H, AJ08_T = 42.0, 27.7, 11.0
AJ08A_PITCH, AJ08A_H, AJ08A_W = 34.5, 33.0, 55.7


def aj08_half(cfg: Al28Config) -> Part.Shape:
    """AJ-08: plate between two parallel pipes (pitch 42), gripping their inner grooves."""
    c2, g = AJ08_PITCH / 2.0, cfg.g2 - 0.5
    outline = [(-(c2 - g), g), (c2 - g, g), (c2 - AJ08_T, AJ08_T), (-(c2 - AJ08_T), AJ08_T)]
    return _parallel_clamp(cfg, AJ08_PITCH, AJ08_H, outline, y_seat=7.0)


def aj08a_half(cfg: Al28Config) -> Part.Shape:
    """AJ-08A: cap over two close parallel pipes (pitch 34.5), gripping their outer grooves."""
    c2, w2, top, g = AJ08A_PITCH / 2.0, AJ08A_W / 2.0, cfg.r_out, cfg.g2 - 0.5
    outline = [(-(c2 + g), g), (c2 + g, g), (w2, w2 - c2), (w2, top), (-w2, top), (-w2, w2 - c2)]
    return _parallel_clamp(cfg, AJ08A_PITCH, AJ08A_H, outline, y_seat=9.0, shell=2.0)


# ----------------------------------------------------------------------------- sets
def _comp(name: str, label: str, shape: Part.Shape, color, group: str, explode=(0, 0, 0)) -> Dict:
    return {"name": name, "label": label, "shape": shape, "color": color, "group": group,
            "explode_vec": explode}


def _rot180(axis: Vector) -> Callable[[Part.Shape], Part.Shape]:
    return lambda s: _rotated(s, axis, 180.0)


def _mirror_y(s: Part.Shape) -> Part.Shape:
    return s.mirror(O, Y)


# Each entry: part code(s), half builder, how to get half B, bolts [(x, z, y_seat, L, hex_angle)],
# demo pipes [(d, s0, s1, origin)], short description.
SET_DEFS: Dict[str, Dict] = {
    "AJA-01": {
        "parts": ("AJ-01", "AJ-01"), "half": aj01_half, "other": _rot180(X),
        "bolts": [(21.5, 0.0, 9.0, 25.0, 0.0)],
        "pipes": [(Z, -90.0, 90.0, O), (X, 29.3, 150.0, O)],
        "desc": "Khớp chữ T (đầu ống nhánh vào thân ống)",
    },
    "AJA-04": {
        "parts": ("AJ-04", "AJ-04"), "half": aj04_half, "other": _rot180(X),
        "bolts": [(21.5, 0.0, 9.0, 25.0, 0.0), (-21.5, 0.0, 9.0, 25.0, 0.0)],
        "pipes": [(Z, -90.0, 90.0, O), (X, 29.3, 150.0, O), (X * -1, 29.3, 150.0, O)],
        "desc": "Khớp chữ thập (2 đầu ống nhánh đối diện qua thân ống)",
    },
    "AJA-09": {
        "parts": ("AJ-09", "AJ-09"), "half": aj09_half, "other": _rot180(X),
        "bolts": [(21.5, 0.0, 9.0, 25.0, 0.0)],
        "pipes": [(Z, -100.0, 100.0, O), (X, 29.3, 150.0, Vector(0, 0, 17.5)),
                  (X, 29.3, 150.0, Vector(0, 0, -17.5))],
        "desc": "Khớp chữ T kép (2 ống nhánh song song, bước 35)",
    },
    "AJA-13": {
        "parts": ("AJ-13", "AJ-13"), "half": aj13_half,
        "other": _rot180(Vector(1, 0, 1)),
        "bolts": [(7.0, 7.0, 8.5, 25.0, 45.0)],
        "pipes": [(X, 29.3, 150.0, O), (Z, 29.3, 150.0, O)],
        "desc": "Khớp góc L 90° (nối 2 đầu ống)",
    },
    "AJA-13B": {
        "parts": ("AJ-13B", "AJ-13B"), "half": aj13b_half,
        "other": _rot180(Vector(1, 0, 1)),
        "bolts": [(6.0, 6.0, 6.5, 20.0, 45.0)],
        "pipes": [(X, AJ13B_ARM, 150.0, O), (Z, AJ13B_ARM, 150.0, O)],
        "desc": "Khớp góc L 90° chốt trong (ống lồng ngoài, phẳng Ø28)",
    },
    "AJA-45R": {
        "parts": ("AJ-45R", "AJ-45L"), "half": aj45r_half, "other": _mirror_y,
        "bolts": [(19.02, 19.02, 9.0, 25.0, 0.0)],
        "pipes": [(Z, -90.0, 110.0, O),
                  (Vector(math.sin(math.radians(45)), 0, math.cos(math.radians(45))), AJ45_STOP, 160.0, O)],
        "desc": "Khớp xiên 45° (AJ-45R + AJ-45L)",
    },
    "AJA-08": {
        "parts": ("AJ-08", "AJ-08"), "half": aj08_half, "other": _rot180(Z),
        "bolts": [(0.0, 0.0, 7.0, 20.0, 0.0)],
        "pipes": [(Z, -90.0, 90.0, Vector(21.0, 0, 0)), (Z, -90.0, 90.0, Vector(-21.0, 0, 0))],
        "desc": "Kẹp 2 ống song song cách nhau (tâm 42)",
    },
    "AJA-08A": {
        "parts": ("AJ-08A", "AJ-08A"), "half": aj08a_half, "other": _rot180(Z),
        "bolts": [(0.0, 0.0, 9.0, 25.0, 0.0)],
        "pipes": [(Z, -90.0, 90.0, Vector(17.25, 0, 0)), (Z, -90.0, 90.0, Vector(-17.25, 0, 0))],
        "desc": "Kẹp 2 ống song song sát nhau (tâm 34.5)",
    },
}


def build_set(set_code: str, cfg: Al28Config, include_pipes: bool = False,
              pipe_code: str = "ASP-1120") -> List[Dict]:
    """Components (dicts with name/label/shape/color/group/explode_vec) of one AJA set."""
    sd = SET_DEFS[set_code]
    if "custom" in sd:
        return sd["custom"](cfg, include_pipes, pipe_code)
    if set_code == "AJA-13B":
        from lib.al28.config import PIPE_SPECS
        half_a = sd["half"](cfg, PIPE_SPECS[pipe_code].wall)
    else:
        half_a = sd["half"](cfg)
    half_b = sd["other"](half_a)
    code_a, code_b = sd["parts"]
    tag_a, tag_b = ("_1", "_2") if code_a == code_b else ("", "")
    comps = [
        _comp(f"{code_a}{tag_a}".replace("-", "_"), f"{code_a}{tag_a}", half_a, COL_HALF_A, "joint", (0, 18, 0)),
        _comp(f"{code_b}{tag_b}".replace("-", "_"), f"{code_b}{tag_b}", half_b, COL_HALF_B, "joint", (0, -18, 0)),
    ]
    for i, (bx, bz, ys, length, ha) in enumerate(sd["bolts"], start=1):
        bolt, nut = fastener_pair(cfg, bx, bz, ys, length, ha)
        bcode = f"WB-06{int(length):02d}"
        comps.append(_comp(f"Bolt_{i}", f"{bcode}_M6x{int(length)}_{i}", bolt, COL_BOLT, "fastener", (0, 40, 0)))
        comps.append(_comp(f"Nut_{i}", f"Nu-0600_M6_{i}", nut, COL_NUT, "fastener", (0, -40, 0)))
    if include_pipes:
        for i, (d, s0, s1, origin) in enumerate(sd["pipes"], start=1):
            comps.append(_comp(f"Pipe_{i}", f"{pipe_code}_L{int(s1 - s0)}_{i}",
                               pipe_along(pipe_code, cfg, d, s0, s1, origin), COL_PIPE, "pipe"))
    return comps
