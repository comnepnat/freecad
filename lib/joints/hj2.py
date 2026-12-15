"""Parametric HJ-2 3-way 90-degree corner metal joint set (H-2 + H-3 + hardware).

Engineering Datum:
  - Origin (0, 0, 0) is the intersection of all 3 orthogonal pipe axes:
    * Vertical through-pipe: Z axis
    * Horizontal branch 1: +X axis (pipe starts at x = pipe_stop_x = 35 mm)
    * Horizontal branch 2: +Y axis (pipe starts at y = pipe_stop_x = 35 mm)
  - H-2 sits in the inner corner (+X, +Y).
  - H-3 wraps the outer 270 deg corner and opposite halves of +X and +Y arms.
"""

import math
from typing import Dict, List, Tuple

import FreeCAD
from FreeCAD import Rotation, Vector
import Part

from lib.config import LeanPipeConfig
from lib.fasteners import make_bolt_wb0625, make_nut_nu0600
from lib.pipe import make_lean_pipe


def _filleted_corner_arc(
    p_prev: Tuple[float, float],
    p_corner: Tuple[float, float],
    p_next: Tuple[float, float],
    radius: float,
) -> Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]]:
    """Compute tangent entry, arc midpoint, and tangent exit for a 2D corner fillet."""
    dx1 = p_prev[0] - p_corner[0]
    dy1 = p_prev[1] - p_corner[1]
    l1 = math.hypot(dx1, dy1)
    u1 = (dx1 / l1, dy1 / l1)

    dx2 = p_next[0] - p_corner[0]
    dy2 = p_next[1] - p_corner[1]
    l2 = math.hypot(dx2, dy2)
    u2 = (dx2 / l2, dy2 / l2)

    dot = max(-0.9999, min(0.9999, u1[0] * u2[0] + u1[1] * u2[1]))
    alpha = math.acos(dot)
    tan_dist = radius / math.tan(alpha / 2.0)

    t1 = (p_corner[0] + u1[0] * tan_dist, p_corner[1] + u1[1] * tan_dist)
    t2 = (p_corner[0] + u2[0] * tan_dist, p_corner[1] + u2[1] * tan_dist)

    bis_x = u1[0] + u2[0]
    bis_y = u1[1] + u2[1]
    bis_l = math.hypot(bis_x, bis_y)
    bx, by = bis_x / bis_l, bis_y / bis_l
    center_dist = radius / math.sin(alpha / 2.0)
    cx = p_corner[0] + bx * center_dist
    cy = p_corner[1] + by * center_dist

    # Midpoint on the arc faces toward the corner along -bisector
    mid = (cx - bx * radius, cy - by * radius)
    return t1, mid, t2


def _make_xy_plan_solid(
    x_start: float,
    x_end: float,
    y_back: float,
    y_neck: float,
    x_bot: float,
    x_ext: float,
    y_ext: float,
    side_sign: int,
    z_min: float,
    z_max: float,
    blend_r: float = 1.5,
) -> Part.Shape:
    """Extrude the 2D XY plan profile of the +X arm (with optional corner fillets)."""
    p0 = (x_start, side_sign * y_back)
    p1 = (x_end, side_sign * y_back)
    p2 = (x_end, side_sign * y_ext)
    p3 = (x_ext, side_sign * y_ext)
    p4 = (x_bot, side_sign * y_neck)
    p5 = (x_start, side_sign * y_neck)

    edges: List[Part.Edge] = []
    if blend_r > 0.1 and (x_ext - x_bot) > 2.5:
        t3a, m3, t3b = _filleted_corner_arc(p2, p3, p4, blend_r)
        t4a, m4, t4b = _filleted_corner_arc(p3, p4, p5, blend_r)
        pts_chain = [p0, p1, p2, t3a]
        for a, b in zip(pts_chain[:-1], pts_chain[1:]):
            edges.append(Part.makeLine(Vector(a[0], a[1], z_min), Vector(b[0], b[1], z_min)))
        edges.append(
            Part.Arc(
                Vector(t3a[0], t3a[1], z_min),
                Vector(m3[0], m3[1], z_min),
                Vector(t3b[0], t3b[1], z_min),
            ).toShape()
        )
        edges.append(
            Part.makeLine(Vector(t3b[0], t3b[1], z_min), Vector(t4a[0], t4a[1], z_min))
        )
        edges.append(
            Part.Arc(
                Vector(t4a[0], t4a[1], z_min),
                Vector(m4[0], m4[1], z_min),
                Vector(t4b[0], t4b[1], z_min),
            ).toShape()
        )
        edges.append(Part.makeLine(Vector(t4b[0], t4b[1], z_min), Vector(p5[0], p5[1], z_min)))
        edges.append(Part.makeLine(Vector(p5[0], p5[1], z_min), Vector(p0[0], p0[1], z_min)))
    else:
        pts = [p0, p1, p2, p3, p4, p5, p0]
        for a, b in zip(pts[:-1], pts[1:]):
            edges.append(Part.makeLine(Vector(a[0], a[1], z_min), Vector(b[0], b[1], z_min)))

    wire = Part.Wire(edges)
    face = Part.Face(wire)
    return face.extrude(Vector(0.0, 0.0, z_max - z_min))


def _make_arm_x_outer(cfg: LeanPipeConfig, side_sign: int) -> Part.Shape:
    """Build outer half-sleeve + recessed clamping neck along +X for one side."""
    r_out = cfg.r_out
    ang_rad = math.radians(cfg.flare_angle_deg)
    y_ext = r_out + 2.0
    x_ext = cfg.flare_x_out_top + (y_ext - r_out) / math.tan(ang_rad)

    plan = _make_xy_plan_solid(
        x_start=-1.0,
        x_end=cfg.arm_length + 2.0,
        y_back=-0.5,
        y_neck=cfg.neck_outer_y,
        x_bot=cfg.flare_x_out_bot,
        x_ext=x_ext,
        y_ext=y_ext,
        side_sign=side_sign,
        z_min=-(r_out + 2.0),
        z_max=+(r_out + 2.0),
        blend_r=cfg.flare_blend_r,
    )
    cyl_x = Part.makeCylinder(
        r_out, cfg.arm_length, Vector(0.0, 0.0, 0.0), Vector(1.0, 0.0, 0.0)
    )
    return cyl_x.common(plan)


def _make_arm_x_inner(cfg: LeanPipeConfig, side_sign: int) -> Part.Shape:
    """Build inner bore cutout (pocket + 60 deg pipe stop + Ø28 sleeve bore) along +X."""
    r_in = cfg.pipe_r
    ang_rad = math.radians(cfg.flare_angle_deg)
    y_ext = r_in + 2.0
    x_ext = cfg.pipe_stop_x + (y_ext - r_in) / math.tan(ang_rad)
    end_x = cfg.arm_length + 4.0

    plan = _make_xy_plan_solid(
        x_start=-1.0,
        x_end=end_x,
        y_back=-2.0,
        y_neck=cfg.neck_inner_y,
        x_bot=cfg.flare_x_in_bot,
        x_ext=x_ext,
        y_ext=y_ext,
        side_sign=side_sign,
        z_min=-(r_in + 2.0),
        z_max=+(r_in + 2.0),
        blend_r=max(0.5, cfg.flare_blend_r - 0.5),
    )
    cyl_neck_bore = Part.makeCylinder(
        r_in, end_x, Vector(0.0, 0.0, 0.0), Vector(1.0, 0.0, 0.0)
    )
    neck_cut = cyl_neck_bore.common(plan)

    # Exact analytical Ø28 bore from pipe_stop_x to beyond arm end
    pipe_bore = Part.makeCylinder(
        r_in,
        end_x - cfg.pipe_stop_x,
        Vector(cfg.pipe_stop_x, 0.0, 0.0),
        Vector(1.0, 0.0, 0.0),
    )
    return neck_cut.fuse(pipe_bore)


def _rot_z_90(shape: Part.Shape) -> Part.Shape:
    """Rotate shape +90 deg around Z axis (maps +X arm to +Y arm, preserving solid orientation)."""
    s = shape.copy()
    s.rotate(Vector(0.0, 0.0, 0.0), Vector(0.0, 0.0, 1.0), 90.0)
    return s


def _make_box_bounds(
    xmin: float, xmax: float, ymin: float, ymax: float, zmin: float, zmax: float
) -> Part.Shape:
    return Part.makeBox(
        xmax - xmin, ymax - ymin, zmax - zmin, Vector(xmin, ymin, zmin)
    )


def make_h2(cfg: LeanPipeConfig) -> Part.Shape:
    """Build inner corner plate H-2 (confined to +X/+Y inner quadrant with clamping setback)."""
    r_out = cfg.r_out
    half_z = cfg.collar_height / 2.0

    vert_outer = Part.makeCylinder(
        r_out, cfg.collar_height, Vector(0.0, 0.0, -half_z), Vector(0.0, 0.0, 1.0)
    )
    arm_x_out = _make_arm_x_outer(cfg, side_sign=+1)
    # Rotating +X(-Y side) by +90 deg around Z yields +Y(+X side), i.e., inner corner +Y arm
    arm_y_out = _rot_z_90(_make_arm_x_outer(cfg, side_sign=-1))

    outer = vert_outer.fuse([arm_x_out, arm_y_out])

    # Confine H-2 strictly to x >= +split_half AND y >= +split_half
    quad_box = _make_box_bounds(cfg.split_half, 100.0, cfg.split_half, 100.0, -30.0, 30.0)
    outer = outer.common(quad_box)

    vert_bore = Part.makeCylinder(
        cfg.pipe_r, cfg.collar_height + 6.0, Vector(0.0, 0.0, -(half_z + 3.0)), Vector(0.0, 0.0, 1.0)
    )
    arm_x_in = _make_arm_x_inner(cfg, side_sign=+1)
    arm_y_in = _rot_z_90(_make_arm_x_inner(cfg, side_sign=-1))
    inner = vert_bore.fuse([arm_x_in, arm_y_in])

    shell = outer.cut(inner)

    # M6 clearance holes (Ø6.5 mm) along Y on +X arm and along X on +Y arm
    hole_r = cfg.bolt_hole_d / 2.0
    bolt_hole_x_arm = Part.makeCylinder(
        hole_r, 40.0, Vector(cfg.bolt_x, -20.0, 0.0), Vector(0.0, 1.0, 0.0)
    )
    bolt_hole_y_arm = Part.makeCylinder(
        hole_r, 40.0, Vector(-20.0, cfg.bolt_x, 0.0), Vector(1.0, 0.0, 0.0)
    )
    cuts: List[Part.Shape] = [bolt_hole_x_arm, bolt_hole_y_arm]

    if cfg.include_reinforce_holes:
        rh_r = cfg.reinforce_hole_d / 2.0
        # Penetrate only outer sleeve wall on +Y side of +X arm and +X side of +Y arm
        cuts.append(
            Part.makeCylinder(
                rh_r, 20.0, Vector(cfg.reinforce_hole_x, 5.0, 0.0), Vector(0.0, 1.0, 0.0)
            )
        )
        cuts.append(
            Part.makeCylinder(
                rh_r, 20.0, Vector(5.0, cfg.reinforce_hole_x, 0.0), Vector(1.0, 0.0, 0.0)
            )
        )

    shell = shell.cut(cuts)
    try:
        cleaned = shell.removeSplitter()
        if cleaned.isValid() and len(cleaned.Solids) == 1:
            shell = cleaned
    except Exception:
        pass
    return shell


def make_h3(cfg: LeanPipeConfig) -> Part.Shape:
    """Build outer corner plate H-3 (wraps 270 deg around vertical pipe + outer arm halves)."""
    r_out = cfg.r_out
    half_z = cfg.collar_height / 2.0

    vert_outer = Part.makeCylinder(
        r_out, cfg.collar_height, Vector(0.0, 0.0, -half_z), Vector(0.0, 0.0, 1.0)
    )
    arm_x_out = _make_arm_x_outer(cfg, side_sign=-1)
    # Rotating +X(+Y side) by +90 deg around Z yields +Y(-X side), i.e., outer -X side of +Y arm
    arm_y_out = _rot_z_90(_make_arm_x_outer(cfg, side_sign=+1))

    outer = vert_outer.fuse([arm_x_out, arm_y_out])

    # Remove inner quadrant box x >= -split_half AND y >= -split_half -> >=2.4 mm gap from H-2
    trim_box = _make_box_bounds(-cfg.split_half, 100.0, -cfg.split_half, 100.0, -30.0, 30.0)
    outer = outer.cut(trim_box)

    vert_bore = Part.makeCylinder(
        cfg.pipe_r, cfg.collar_height + 6.0, Vector(0.0, 0.0, -(half_z + 3.0)), Vector(0.0, 0.0, 1.0)
    )
    arm_x_in = _make_arm_x_inner(cfg, side_sign=-1)
    arm_y_in = _rot_z_90(_make_arm_x_inner(cfg, side_sign=+1))
    inner = vert_bore.fuse([arm_x_in, arm_y_in])

    shell = outer.cut(inner)

    hole_r = cfg.bolt_hole_d / 2.0
    bolt_hole_x_arm = Part.makeCylinder(
        hole_r, 40.0, Vector(cfg.bolt_x, -20.0, 0.0), Vector(0.0, 1.0, 0.0)
    )
    bolt_hole_y_arm = Part.makeCylinder(
        hole_r, 40.0, Vector(-20.0, cfg.bolt_x, 0.0), Vector(1.0, 0.0, 0.0)
    )
    cuts: List[Part.Shape] = [bolt_hole_x_arm, bolt_hole_y_arm]

    if cfg.include_reinforce_holes:
        rh_r = cfg.reinforce_hole_d / 2.0
        # Outer sleeve walls on -Y side of +X arm, -X side of +Y arm, and 225 deg back
        cuts.append(
            Part.makeCylinder(
                rh_r, 20.0, Vector(cfg.reinforce_hole_x, -25.0, 0.0), Vector(0.0, 1.0, 0.0)
            )
        )
        cuts.append(
            Part.makeCylinder(
                rh_r, 20.0, Vector(-25.0, cfg.reinforce_hole_x, 0.0), Vector(1.0, 0.0, 0.0)
            )
        )
        d = 1.0 / math.sqrt(2.0)
        cuts.append(
            Part.makeCylinder(
                rh_r,
                20.0,
                Vector(-5.0 * d, -5.0 * d, 0.0),
                Vector(-d, -d, 0.0),
            )
        )

    shell = shell.cut(cuts)
    try:
        cleaned = shell.removeSplitter()
        if cleaned.isValid() and len(cleaned.Solids) == 1:
            shell = cleaned
    except Exception:
        pass
    return shell


def _place_shape(shape: Part.Shape, pos: Vector, rot: Rotation) -> Part.Shape:
    placed = shape.copy()
    placed.Placement = FreeCAD.Placement(pos, rot)
    return placed


def build_hj2_assembly_components(
    cfg: LeanPipeConfig, include_pipes: bool = False
) -> List[Dict]:
    """Build positioned B-Rep components for the complete HJ-2 joint assembly."""
    h2 = make_h2(cfg)
    h3 = make_h3(cfg)
    bolt_base = make_bolt_wb0625()
    nut_base = make_nut_nu0600()

    # Local +Z -> +Y rotation: Rotation(Vector(1, 0, 0), -90)
    # Local +Z -> +X rotation: Rotation(Vector(0, 1, 0), +90)
    rot_z_to_y = Rotation(Vector(1.0, 0.0, 0.0), -90.0)
    rot_z_to_x = Rotation(Vector(0.0, 1.0, 0.0), 90.0)

    bolt_x = _place_shape(
        bolt_base, Vector(cfg.bolt_x, -cfg.neck_outer_y, 0.0), rot_z_to_y
    )
    nut_x = _place_shape(
        nut_base, Vector(cfg.bolt_x, +cfg.neck_outer_y, 0.0), rot_z_to_y
    )
    bolt_y = _place_shape(
        bolt_base, Vector(-cfg.neck_outer_y, cfg.bolt_x, 0.0), rot_z_to_x
    )
    nut_y = _place_shape(
        nut_base, Vector(+cfg.neck_outer_y, cfg.bolt_x, 0.0), rot_z_to_x
    )

    components: List[Dict] = [
        {
            "name": "H_2",
            "label": "H-2 (Inner Corner)",
            "shape": h2,
            "color": (0.19, 0.21, 0.25),
            "explode_vec": (22.0, 22.0, 0.0),
            "group": "joint",
        },
        {
            "name": "H_3",
            "label": "H-3 (Outer Corner)",
            "shape": h3,
            "color": (0.27, 0.29, 0.34),
            "explode_vec": (-18.0, -18.0, 0.0),
            "group": "joint",
        },
        {
            "name": "WB_0625_X",
            "label": "WB-0625 M6x25 Bolt (X-Arm)",
            "shape": bolt_x,
            "color": (0.58, 0.62, 0.68),
            "explode_vec": (0.0, -36.0, 0.0),
            "group": "fastener",
        },
        {
            "name": "Nu_0600_X",
            "label": "Nu-0600 M6 Nut (X-Arm)",
            "shape": nut_x,
            "color": (0.74, 0.77, 0.80),
            "explode_vec": (0.0, 36.0, 0.0),
            "group": "fastener",
        },
        {
            "name": "WB_0625_Y",
            "label": "WB-0625 M6x25 Bolt (Y-Arm)",
            "shape": bolt_y,
            "color": (0.58, 0.62, 0.68),
            "explode_vec": (-36.0, 0.0, 0.0),
            "group": "fastener",
        },
        {
            "name": "Nu_0600_Y",
            "label": "Nu-0600 M6 Nut (Y-Arm)",
            "shape": nut_y,
            "color": (0.74, 0.77, 0.80),
            "explode_vec": (36.0, 0.0, 0.0),
            "group": "fastener",
        },
    ]

    if include_pipes:
        pipe_z = _place_shape(
            make_lean_pipe(140.0, cfg.pipe_od, cfg.pipe_wall),
            Vector(0.0, 0.0, -70.0),
            Rotation(),
        )
        pipe_x = _place_shape(
            make_lean_pipe(95.0, cfg.pipe_od, cfg.pipe_wall),
            Vector(cfg.pipe_stop_x, 0.0, 0.0),
            rot_z_to_x,
        )
        pipe_y = _place_shape(
            make_lean_pipe(95.0, cfg.pipe_od, cfg.pipe_wall),
            Vector(0.0, cfg.pipe_stop_x, 0.0),
            rot_z_to_y,
        )
        components.extend(
            [
                {
                    "name": "Pipe_Z_28mm",
                    "label": "Pipe Ø28mm (Z-Vertical)",
                    "shape": pipe_z,
                    "color": (0.88, 0.86, 0.78),
                    "explode_vec": (0.0, 0.0, 0.0),
                    "group": "pipe",
                },
                {
                    "name": "Pipe_X_28mm",
                    "label": "Pipe Ø28mm (+X Branch)",
                    "shape": pipe_x,
                    "color": (0.88, 0.86, 0.78),
                    "explode_vec": (45.0, 0.0, 0.0),
                    "group": "pipe",
                },
                {
                    "name": "Pipe_Y_28mm",
                    "label": "Pipe Ø28mm (+Y Branch)",
                    "shape": pipe_y,
                    "color": (0.88, 0.86, 0.78),
                    "explode_vec": (0.0, 45.0, 0.0),
                    "group": "pipe",
                },
            ]
        )

    return components
