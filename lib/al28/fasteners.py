"""Socket-head bolts and hex nuts for the AJ aluminium joints.

WB-0620 / WB-0625 (catalogue also: BT-0620 / BT-0625, Vimetco VMC-BN-M6x20) are M6 socket
head cap screws; ACS-70 uses an M8 × 35 (BT-0835) with an M8 nut (NT-0800).
Geometry follows lib/fasteners.make_bolt_wb0625 (ISO 4762) and ISO 4032 nuts.
"""

import math

from FreeCAD import Vector
import Part

# d: (head Ø, head height, socket AF, nut AF, nut height, socket depth)
ISO_DIMS = {
    6: (10.0, 6.0, 5.0, 10.0, 5.0, 3.2),
    8: (13.0, 8.0, 6.0, 13.0, 6.8, 4.0),
}


def _hex_prism(af: float, z0: float, h: float) -> Part.Shape:
    r = af / math.sqrt(3.0)
    pts = [Vector(r * math.cos(k * math.pi / 3.0), r * math.sin(k * math.pi / 3.0), z0) for k in range(6)]
    return Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(Vector(0, 0, h))


def make_socket_bolt(d: int = 6, length: float = 25.0) -> Part.Shape:
    """ISO 4762 M<d> × length. Local frame: seat at Z = 0, head Z < 0, shank Z ∈ [0, length]."""
    hd, hh, sk, _, _, depth = ISO_DIMS[d]
    rh, rs = hd / 2.0, d / 2.0
    ch = 0.1 * d
    pts = [
        Vector(0.0, 0.0, -hh), Vector(rh - 0.4, 0.0, -hh), Vector(rh, 0.0, -hh + 0.4),
        Vector(rh, 0.0, 0.0), Vector(rs, 0.0, 0.0), Vector(rs, 0.0, length - ch),
        Vector(rs - ch, 0.0, length), Vector(0.0, 0.0, length), Vector(0.0, 0.0, -hh),
    ]
    body = Part.Face(Part.makePolygon(pts)).revolve(Vector(0, 0, 0), Vector(0, 0, 1), 360.0)
    return body.cut(_hex_prism(sk, -hh - 0.5, 0.5 + depth))


def make_bolt_m6(length: float = 25.0) -> Part.Shape:
    return make_socket_bolt(6, length)


def make_hex_nut(d: int = 6) -> Part.Shape:
    """ISO 4032 M<d> nut. Local frame: seat at Z = 0, body Z ∈ [0, m], vertex on +X."""
    _, _, _, af, m, _ = ISO_DIMS[d]
    r_hex = af / math.sqrt(3.0)
    r_flat = af / 2.0
    prism = _hex_prism(af, -0.5, m + 1.0)
    dz = (r_hex - r_flat) * math.tan(math.radians(30.0)) + 0.05
    env = Part.Face(Part.makePolygon([
        Vector(0, 0, 0), Vector(r_flat, 0, 0), Vector(r_hex + 0.5, 0, dz),
        Vector(r_hex + 0.5, 0, m - dz), Vector(r_flat, 0, m), Vector(0, 0, m), Vector(0, 0, 0),
    ])).revolve(Vector(0, 0, 0), Vector(0, 0, 1), 360.0)
    bore = Part.makeCylinder(d / 2.0 + 0.02, m + 2.0, Vector(0, 0, -1.0), Vector(0, 0, 1))
    return prism.common(env).cut(bore)
