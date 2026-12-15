"""Standard fasteners for 28 mm lean-pipe joints (WB-0625 bolt, Nu-0600 nut)."""

import math
import FreeCAD
from FreeCAD import Vector
import Part


def make_bolt_wb0625() -> Part.Shape:
    """ISO 4762 M6 x 25 mm socket head cap screw (WB-0625).

    Local coordinate frame:
      - Under-head seating plane at Z = 0.
      - Head (Ø10 x 6 mm, 5 mm hex socket) spans Z in [-6.0, 0.0].
      - Shank (Ø6 x 25 mm, chamfered tip) spans Z in [0.0, +25.0].
    """
    pts = [
        Vector(0.0, 0.0, -6.0),
        Vector(4.6, 0.0, -6.0),
        Vector(5.0, 0.0, -5.6),
        Vector(5.0, 0.0, 0.0),
        Vector(3.0, 0.0, 0.0),
        Vector(3.0, 0.0, 24.4),
        Vector(2.4, 0.0, 25.0),
        Vector(0.0, 0.0, 25.0),
        Vector(0.0, 0.0, -6.0),
    ]
    wire = Part.makePolygon(pts)
    face = Part.Face(wire)
    body = face.revolve(Vector(0.0, 0.0, 0.0), Vector(0.0, 0.0, 1.0), 360.0)

    # 5.0 mm across-flats hex socket, depth 3.2 mm from head top (z = -6.0 -> -2.8)
    r_hex = 5.0 / math.sqrt(3.0)
    hex_pts = [
        Vector(
            r_hex * math.cos(k * math.pi / 3.0),
            r_hex * math.sin(k * math.pi / 3.0),
            -6.5,
        )
        for k in range(6)
    ]
    hex_pts.append(hex_pts[0])
    hex_face = Part.Face(Part.makePolygon(hex_pts))
    socket = hex_face.extrude(Vector(0.0, 0.0, 3.7))

    bolt = body.cut(socket)
    return bolt


def make_nut_nu0600() -> Part.Shape:
    """ISO 4032 M6 hex nut (Nu-0600).

    Local coordinate frame:
      - Seating face at Z = 0.
      - Spans Z in [0.0, 5.0], across-flats s = 10.0 mm, bore Ø6.04 mm.
    """
    thickness = 5.0
    across_flats = 10.0
    r_hex = across_flats / math.sqrt(3.0)
    r_flat = across_flats / 2.0

    hex_pts = [
        Vector(
            r_hex * math.cos(k * math.pi / 3.0),
            r_hex * math.sin(k * math.pi / 3.0),
            -0.5,
        )
        for k in range(6)
    ]
    hex_pts.append(hex_pts[0])
    hex_prism = Part.Face(Part.makePolygon(hex_pts)).extrude(Vector(0.0, 0.0, thickness + 1.0))

    # 30 deg double-sided corner chamfer envelope
    chamfer_dz = (r_hex - r_flat) * math.tan(math.radians(30.0)) + 0.05
    env_pts = [
        Vector(0.0, 0.0, 0.0),
        Vector(r_flat, 0.0, 0.0),
        Vector(r_hex + 0.5, 0.0, chamfer_dz),
        Vector(r_hex + 0.5, 0.0, thickness - chamfer_dz),
        Vector(r_flat, 0.0, thickness),
        Vector(0.0, 0.0, thickness),
        Vector(0.0, 0.0, 0.0),
    ]
    env = Part.Face(Part.makePolygon(env_pts)).revolve(
        Vector(0.0, 0.0, 0.0), Vector(0.0, 0.0, 1.0), 360.0
    )

    nut_blank = hex_prism.common(env)

    # Bore Ø6.04 mm (0.04 mm clearance over nominal Ø6.00 bolt shank)
    bore = Part.makeCylinder(
        3.02, thickness + 2.0, Vector(0.0, 0.0, -1.0), Vector(0.0, 0.0, 1.0)
    )
    return nut_blank.cut(bore)


def make_socket_screw(d: float, length: float) -> Part.Shape:
    """Simplified ISO 4762 socket head cap screw Md x length (e.g. WB-0610 = M6x10, TS-0408 = M4x8).

    Same local frame as make_bolt_wb0625: seating plane at Z = 0, head below, shank along +Z.
    """
    head_d, head_h = 1.6 * d + 0.4, d
    af = {3: 2.5, 4: 3.0, 5: 4.0, 6: 5.0, 8: 6.0}.get(int(round(d)), 0.8 * d)
    r = d / 2.0
    ch = min(0.4, 0.1 * d)
    pts = [
        Vector(0.0, 0.0, -head_h),
        Vector(head_d / 2.0 - ch, 0.0, -head_h),
        Vector(head_d / 2.0, 0.0, -head_h + ch),
        Vector(head_d / 2.0, 0.0, 0.0),
        Vector(r, 0.0, 0.0),
        Vector(r, 0.0, length - ch),
        Vector(r - ch, 0.0, length),
        Vector(0.0, 0.0, length),
        Vector(0.0, 0.0, -head_h),
    ]
    body = Part.Face(Part.makePolygon(pts)).revolve(Vector(0, 0, 0), Vector(0, 0, 1), 360.0)
    r_hex = af / math.sqrt(3.0)
    hex_pts = [
        Vector(r_hex * math.cos(k * math.pi / 3.0), r_hex * math.sin(k * math.pi / 3.0), -head_h - 0.5)
        for k in range(6)
    ]
    hex_pts.append(hex_pts[0])
    socket = Part.Face(Part.makePolygon(hex_pts)).extrude(Vector(0, 0, 0.55 * head_h + 0.5))
    return body.cut(socket)
