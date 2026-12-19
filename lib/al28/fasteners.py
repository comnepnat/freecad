"""M6 socket-head bolts for the AJ aluminium joints (WB-0620 / WB-0625, a.k.a. BT-0620 / BT-0625).

Same geometry as lib/fasteners.make_bolt_wb0625 (ISO 4762 head Ø10 × 6, 5 mm socket),
but with the shank length as a parameter. Nuts reuse lib.fasteners.make_nut_nu0600.
"""

import math

from FreeCAD import Vector
import Part


def make_bolt_m6(length: float = 25.0) -> Part.Shape:
    """ISO 4762 M6 × length socket head cap screw.

    Local frame: under-head seating plane at Z = 0, head in Z ∈ [-6, 0], shank in Z ∈ [0, length].
    """
    pts = [
        Vector(0.0, 0.0, -6.0),
        Vector(4.6, 0.0, -6.0),
        Vector(5.0, 0.0, -5.6),
        Vector(5.0, 0.0, 0.0),
        Vector(3.0, 0.0, 0.0),
        Vector(3.0, 0.0, length - 0.6),
        Vector(2.4, 0.0, length),
        Vector(0.0, 0.0, length),
        Vector(0.0, 0.0, -6.0),
    ]
    body = Part.Face(Part.makePolygon(pts)).revolve(Vector(0, 0, 0), Vector(0, 0, 1), 360.0)
    r_hex = 5.0 / math.sqrt(3.0)
    hex_pts = [
        Vector(r_hex * math.cos(k * math.pi / 3.0), r_hex * math.sin(k * math.pi / 3.0), -6.5)
        for k in range(6)
    ]
    socket = Part.Face(Part.makePolygon(hex_pts + [hex_pts[0]])).extrude(Vector(0, 0, 3.7))
    return body.cut(socket)
