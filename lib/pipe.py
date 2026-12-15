"""Standard 28 mm ABS-coated steel lean pipe model."""

from FreeCAD import Vector
import Part


def make_lean_pipe(length: float, od: float = 28.0, wall: float = 1.6) -> Part.Shape:
    """Create a hollow Ø28 mm lean pipe along local +Z from z = 0 to z = length."""
    r_out = od / 2.0
    r_in = r_out - wall
    chamfer = min(0.4, wall * 0.35)

    pts = [
        Vector(r_in, 0.0, 0.0),
        Vector(r_out - chamfer, 0.0, 0.0),
        Vector(r_out, 0.0, chamfer),
        Vector(r_out, 0.0, length - chamfer),
        Vector(r_out - chamfer, 0.0, length),
        Vector(r_in, 0.0, length),
        Vector(r_in, 0.0, 0.0),
    ]
    face = Part.Face(Part.makePolygon(pts))
    return face.revolve(Vector(0.0, 0.0, 0.0), Vector(0.0, 0.0, 1.0), 360.0)
