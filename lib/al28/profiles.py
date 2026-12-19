"""2D cross-sections and 3D bodies of the Ø28 mm aluminium profile pipes."""

import math
from typing import List

import FreeCAD
from FreeCAD import Vector
import Part

from lib.al28.config import Al28Config, PIPE_SPECS, PipeSpec


def _single_face(shape: Part.Shape) -> Part.Face:
    """Collapse a planar boolean result (in z = 0) into one face.

    2D fuses in OCC leave split faces, so the region is extruded, cleaned with
    removeSplitter() and its bottom face is taken back.
    """
    faces = shape.Faces
    if len(faces) == 1:
        return faces[0]
    solids = [f.extrude(Vector(0, 0, 1.0)) for f in faces]
    solid = solids[0].multiFuse(solids[1:]).removeSplitter()
    bottom = [
        f for f in solid.Faces
        if abs(f.CenterOfMass.z) < 1e-6 and abs(abs(f.normalAt(0, 0).z) - 1.0) < 1e-6
    ]
    if len(bottom) != 1:
        raise RuntimeError(f"Expected one planar region, got {len(bottom)}")
    return bottom[0]


def _polygon_face(pts: List[Vector]) -> Part.Face:
    return Part.Face(Part.makePolygon(pts + [pts[0]]))


def _rect(x0: float, y0: float, x1: float, y1: float) -> Part.Face:
    return _polygon_face(
        [Vector(x0, y0, 0), Vector(x1, y0, 0), Vector(x1, y1, 0), Vector(x0, y1, 0)]
    )


def groove_cutter(cfg: Al28Config, angle_deg: float) -> Part.Face:
    """Trapezoid notch of one longitudinal groove, at angle_deg in the XY section."""
    r = cfg.pipe_r
    d = cfg.groove_depth
    wo = cfg.groove_open / 2.0
    wb = cfg.groove_bottom / 2.0
    slope = (wo - wb) / d
    ext = 2.0
    a = math.radians(angle_deg)
    u = Vector(math.cos(a), math.sin(a), 0)
    v = Vector(-math.sin(a), math.cos(a), 0)

    def p(rr: float, tt: float) -> Vector:
        return u * rr + v * tt

    return _polygon_face(
        [
            p(r + ext, -(wo + ext * slope)),
            p(r + ext, wo + ext * slope),
            p(r - d, wb),
            p(r - d, -wb),
        ]
    )


def outer_face(cfg: Al28Config) -> Part.Face:
    """Outer contour of every Ø28 pipe: circle with 4 longitudinal grooves at 45° diagonals."""
    circle = Part.Face(Part.Wire(Part.makeCircle(cfg.pipe_r)))
    shape: Part.Shape = circle
    for ang in cfg.groove_angles_deg:
        shape = shape.cut(groove_cutter(cfg, ang))
    return _single_face(shape)


def envelope_face(cfg: Al28Config, clearance: float) -> Part.Face:
    """Pipe outer contour grown by a radial clearance (used to cut seats into joints)."""
    if abs(clearance) < 1e-9:
        return outer_face(cfg)
    return _single_face(outer_face(cfg).makeOffset2D(clearance, join=0))


def inner_face(cfg: Al28Config, wall: float) -> Part.Face:
    """Bore of a pipe with constant wall (follows the grooves on the inside)."""
    return _single_face(outer_face(cfg).makeOffset2D(-wall, join=0))


def profile_face(spec: PipeSpec, cfg: Al28Config = None) -> Part.Face:
    """Full 2D cross-section of a catalogue pipe."""
    cfg = cfg or Al28Config()
    outer = outer_face(cfg)
    bore = inner_face(cfg, spec.wall)
    section = outer.cut(bore)

    if spec.kind == "acp":
        # 16 internal teeth (between the groove bumps) – geometry estimated from photo.
        r_wall = cfg.pipe_r - spec.wall
        n_teeth, tooth_w, tooth_h = 16, 1.6, 3.0
        for k in range(n_teeth):
            a = math.radians(11.25 + 22.5 * k)
            u = Vector(math.cos(a), math.sin(a), 0)
            v = Vector(-math.sin(a), math.cos(a), 0)
            r0, r1 = r_wall - tooth_h, r_wall + 0.3
            tooth = _polygon_face(
                [u * r0 - v * (tooth_w / 2), u * r1 - v * (tooth_w / 2),
                 u * r1 + v * (tooth_w / 2), u * r0 + v * (tooth_w / 2)]
            )
            section = section.fuse(tooth.common(outer))

    elif spec.kind == "slot":
        # One T-slot on +Y (neck 6.2 mm) + internal cross web – geometry estimated from photo.
        t = spec.wall
        r_in = cfg.pipe_r - t
        chan = _rect(-6.0, 4.5, 6.0, r_in + 0.3)  # T-channel walls (outer)
        web_v = _rect(-t / 2, -r_in - 0.3, t / 2, 4.6)
        web_h = _rect(-r_in - 0.3, -t / 2, r_in + 0.3, t / 2)
        for f in (chan, web_v, web_h):
            section = section.fuse(f.common(outer))
        section = section.cut(_rect(-6.0 + t, 4.5 + t, 6.0 - t, r_in - 0.6))  # channel cavity
        section = section.cut(_rect(-3.1, 4.5 + t, 3.1, cfg.pipe_r + 2.0))  # slot neck
    return _single_face(section)


def make_al_pipe(code: str, length: float, cfg: Al28Config = None) -> Part.Shape:
    """Aluminium pipe solid along local +Z from z = 0 to z = length."""
    spec = PIPE_SPECS[code]
    face = profile_face(spec, cfg)
    return face.extrude(Vector(0, 0, length))


def pipe_g_per_m(code: str, cfg: Al28Config = None) -> float:
    cfg = cfg or Al28Config()
    return profile_face(PIPE_SPECS[code], cfg).Area * 1000.0 * cfg.density
