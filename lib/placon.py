"""Parametric Placon roller tracks (steel channel series) from the Logiform catalogue.

Datum convention:
  - X runs along the track, from x = 0 to x = length.
  - Y runs across the track, centred on the track axis.
  - Z = 0 is the underside of the channel; rollers stick up above the channel.

Dimensions marked "catalogue" come from the section drawings on logiform.com.vn
(channel width, side height, axle height, top height, roller diameter and length,
pitch). Everything else (sheet thickness, lip, axle, roller hub) is an assumption
until real drawings are available.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from FreeCAD import Vector
import Part

SHEET_T = 1.2  # assumed channel sheet thickness (mm)
LIP_W = 4.0  # assumed inward lip at the top of each side wall (mm)
AXLE_TOP_CLEARANCE = 0.3  # gap between axle and the underside of the lip (mm)
BORE_CLEARANCE = 0.1  # radial clearance of axle in roller bore / wall hole (mm)

ROLLER_COLORS = {
    "GM": (0.62, 0.64, 0.68),  # grey (GR); BK also available
    "WM": (0.93, 0.93, 0.91),
    "WL": (0.93, 0.93, 0.91),
    "WS": (0.93, 0.93, 0.91),
    "WX": (0.93, 0.93, 0.91),
    "YM": (0.96, 0.82, 0.12),
    "EM": (0.13, 0.13, 0.14),  # ESD black
    "EL": (0.13, 0.13, 0.14),
    "TL": (0.86, 0.86, 0.82),  # TPU-ESD
    "TS": (0.86, 0.86, 0.82),
}
CHANNEL_COLOR = (0.74, 0.76, 0.79)
AXLE_COLOR = (0.55, 0.57, 0.60)


@dataclass
class PlaconSpec:
    code: str
    old_code: str
    width: float  # channel outer width (catalogue)
    side_h: float  # channel side wall height (catalogue, assumed where noted)
    axle_z: float  # axle centre height above channel underside (catalogue)
    top_h: float  # top of roller above channel underside (catalogue)
    roller_d: float  # roller diameter (catalogue)
    roller_len: float  # roller length across the track (catalogue)
    pitch: float  # roller pitch along the track (catalogue)
    kind: str = "flat"  # flat | guide | multi | staggered
    flange_d: float = 0.0  # guide roller flange diameter
    wheels: int = 1  # wheels per axle (multi) or wheel slots (staggered)
    note: str = ""
    assumed: List[str] = field(default_factory=list)

    @property
    def color(self) -> Tuple[float, float, float]:
        return ROLLER_COLORS.get(self.code.split("_")[-1], (0.9, 0.9, 0.9))

    @property
    def axle_d(self) -> float:
        """Axle diameter: 6 mm where it fits under the lip, else smaller."""
        nominal = 4.0 if self.roller_d < 20.0 else 6.0
        room = 2.0 * (self.side_h - SHEET_T - AXLE_TOP_CLEARANCE - self.axle_z)
        return round(min(nominal, room), 1)


def _s(code, old, w, side, axle, top, d, length, pitch, **kw) -> PlaconSpec:
    return PlaconSpec(code, old, w, side, axle, top, d, length, pitch, **kw)


STEEL_SPECS: Dict[str, PlaconSpec] = {
    s.code: s
    for s in [
        _s("PL-351F_GM", "PL-3514GR", 35, 26, 22, 36, 28, 23.5, 33),
        _s("PL-351G_GM", "PL-3544GR", 35, 26, 22, 36, 28, 23.5, 66,
           kind="guide", flange_d=35.0, assumed=["side_h"],
           note="Guide roller: flange Ø35 derived from the 39.5 mm flange top."),
        _s("PL-351M_GM", "PL-3554GR", 35, 26, 22, 36, 26.5, 23.6, 33,
           kind="multi", wheels=2, assumed=["side_h", "wheel split"]),
        _s("PL-401F_EM", "PL-4014ED", 40, 34, 26.5, 41.5, 30, 26, 35.7, note="ESD"),
        _s("PL-401F_WM", "PL-4014WH", 40, 34, 26.5, 41.5, 30, 26, 35.7),
        _s("PL-401F_YM", "PL-4014YL", 40, 34, 26.5, 41.5, 30, 26, 35.7),
        _s("PL-401G_WM", "PL-4044_WH", 40, 34, 26.5, 41.5, 30, 26, 53.6,
           kind="guide", flange_d=46.0, note="Guide roller, flange Ø46."),
        _s("PL-401R_WL", "PL-4034WH", 40, 34, 26.5, 43.5, 34, 25, 35.7),
        _s("PL-601F_EM", "PL-6014ED", 60, 23, 19, 34, 30, 46, 37, note="ESD"),
        _s("PL-601F_WM", "PL-6014WH", 60, 23, 19, 34, 30, 46, 37),
        _s("PL-601F_WS", "PL-6014WS", 60, 23, 19, 27, 16, 46, 18.5, note="White small"),
        _s("PL-731F_EL", "PL-7314ED", 72.5, 30, 23.5, 40.5, 34, 55, 40, note="ESD"),
        _s("PL-731F_TL", "PL-7314TP", 72.5, 30, 23.5, 40.5, 34, 55, 40, note="TPU-ESD"),
        _s("PL-731F_TS", "PL-7314TS", 72.5, 30, 23.5, 32.5, 18, 55, 20, note="TPU-ESD small"),
        _s("PL-731F_WL", "PL-7314WH", 72.5, 30, 23.5, 40.5, 34, 55, 40),
        _s("PL-731F_WS", "PL-7314WS", 72.5, 30, 23.5, 32.5, 18, 55, 20, note="White small"),
        _s("PL-801F_WL", "", 80, 36, 27, 44.5, 35, 62.5, 37, note="White Ø35"),
        _s("PL-801F_WX", "", 80, 36, 28, 48, 40, 62.5, 43,
           assumed=["side_h"], note="White Ø40"),
        _s("PL-801M_WL", "", 80, 36, 28, 44.5, 33, 63.6, 21.5,
           kind="staggered", wheels=5, assumed=["side_h", "wheel layout"],
           note="Multi-wheel, wheels staggered on alternate axles."),
    ]
}


def _box(x0, x1, y0, y1, z0, z1) -> Part.Shape:
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, Vector(x0, y0, z0))


def make_channel(spec: PlaconSpec, length: float) -> Part.Shape:
    """U-channel with inward top lips, a raised centre rib and axle holes."""
    t = SHEET_T
    hw = spec.width / 2.0
    rib_hw = spec.width * 0.2
    rib_h = 1.5

    pieces = [
        _box(0, length, -hw, -rib_hw, 0, t),  # floor, left of rib
        _box(0, length, rib_hw, hw, 0, t),  # floor, right of rib
        _box(0, length, -rib_hw - t, -rib_hw, 0, t + rib_h),  # rib risers
        _box(0, length, rib_hw, rib_hw + t, 0, t + rib_h),
        _box(0, length, -rib_hw - t, rib_hw + t, rib_h, t + rib_h),  # rib top
        _box(0, length, -hw, -hw + t, 0, spec.side_h),  # side walls
        _box(0, length, hw - t, hw, 0, spec.side_h),
        _box(0, length, -hw + t, -hw + t + LIP_W, spec.side_h - t, spec.side_h),  # lips
        _box(0, length, hw - t - LIP_W, hw - t, spec.side_h - t, spec.side_h),
    ]
    channel = pieces[0].fuse(pieces[1:]).removeSplitter()

    hole_r = spec.axle_d / 2.0 + BORE_CLEARANCE
    holes = [
        Part.makeCylinder(
            hole_r, spec.width + 4.0, Vector(x, -hw - 2.0, spec.axle_z), Vector(0, 1, 0)
        )
        for x in axle_positions(spec, length)
    ]
    if holes:
        channel = channel.cut(holes)
    return channel


def axle_positions(spec: PlaconSpec, length: float) -> List[float]:
    """Axles at the catalogue pitch, keeping every roller inside the channel length."""
    r_max = max(spec.roller_d, spec.flange_d) / 2.0 + 0.5
    first = max(spec.pitch / 2.0, r_max)
    out = []
    x = first
    while x <= length - r_max + 1e-9:
        out.append(round(x, 4))
        x += spec.pitch
    return out


def _wheel(radius: float, width: float, y0: float, bore_r: float, flange_r: float = 0.0) -> Part.Shape:
    """Roller along +Y from y0, with a bore, end recesses (spoked look) and optional flange."""
    body = Part.makeCylinder(radius, width, Vector(0, y0, 0), Vector(0, 1, 0))
    chamfer = min(1.0, radius * 0.08)
    try:
        circ = [e for e in body.Edges if isinstance(e.Curve, Part.Circle)]
        body = body.makeChamfer(chamfer, circ)
    except Exception:
        pass
    if flange_r > radius:
        fl_t = 2.0
        body = body.fuse(
            Part.makeCylinder(flange_r, fl_t, Vector(0, y0, 0), Vector(0, 1, 0))
        )
    hub_r = bore_r + 2.5
    rec_r = radius - 1.5
    depth = min(4.0, width * 0.2)
    cuts = [Part.makeCylinder(bore_r, width + 2.0, Vector(0, y0 - 1.0, 0), Vector(0, 1, 0))]
    if rec_r - hub_r > 1.0:
        ring = Part.makeCylinder(rec_r, depth, Vector(0, 0, 0), Vector(0, 1, 0)).cut(
            Part.makeCylinder(hub_r, depth, Vector(0, 0, 0), Vector(0, 1, 0))
        )
        start = y0 + (2.0 if flange_r > radius else 0.0)
        for y in (start - 0.01, y0 + width - depth + 0.01):
            r = ring.copy()
            r.translate(Vector(0, y, 0))
            cuts.append(r)
    return body.cut(cuts)


def make_axle_rollers(spec: PlaconSpec, axle_index: int) -> List[Part.Shape]:
    """Rollers for one axle, built at the origin (axle along Y through (0, 0, 0))."""
    r = spec.roller_d / 2.0
    bore_r = spec.axle_d / 2.0 + BORE_CLEARANCE
    total = spec.roller_len
    if spec.kind == "flat":
        return [_wheel(r, total, -total / 2.0, bore_r)]
    if spec.kind == "guide":
        return [_wheel(r, total, -total / 2.0, bore_r, spec.flange_d / 2.0)]
    gap = 2.0
    w = (total - gap * (spec.wheels - 1)) / spec.wheels
    slots = [-total / 2.0 + i * (w + gap) for i in range(spec.wheels)]
    if spec.kind == "staggered":
        slots = slots[axle_index % 2 :: 2]
    return [_wheel(r, w, y0, bore_r) for y0 in slots]


def build_placon(spec: PlaconSpec, length: float) -> List[Dict]:
    """Return assembly components: channel, rollers (compound) and axles (compound)."""
    channel = make_channel(spec, length)
    rollers: List[Part.Shape] = []
    axles: List[Part.Shape] = []
    axle_r = spec.axle_d / 2.0
    for i, x in enumerate(axle_positions(spec, length)):
        for w in make_axle_rollers(spec, i):
            w = w.copy()
            w.translate(Vector(x, 0, spec.axle_z))
            rollers.append(w)
        axles.append(
            Part.makeCylinder(
                axle_r, spec.width, Vector(x, -spec.width / 2.0, spec.axle_z), Vector(0, 1, 0)
            )
        )
    return [
        {"name": "Channel", "label": f"{spec.code} Channel", "shape": channel,
         "color": CHANNEL_COLOR, "explode_vec": (0, 0, 0), "group": "channel"},
        {"name": "Rollers", "label": f"{spec.code} Rollers", "shape": Part.makeCompound(rollers),
         "color": spec.color, "explode_vec": (0, 0, 0), "group": "roller"},
        {"name": "Axles", "label": f"{spec.code} Axles", "shape": Part.makeCompound(axles),
         "color": AXLE_COLOR, "explode_vec": (0, 0, 0), "group": "axle"},
    ]


def check_against_catalogue(spec: PlaconSpec, comps: List[Dict]) -> List[str]:
    """Compare built geometry with the catalogue section dimensions."""
    problems = []
    ch = comps[0]["shape"].BoundBox
    ro = comps[1]["shape"].BoundBox
    if abs(ch.YLength - spec.width) > 0.01:
        problems.append(f"width {ch.YLength:.2f} != {spec.width}")
    if abs(ch.ZMax - spec.side_h) > 0.01:
        problems.append(f"side height {ch.ZMax:.2f} != {spec.side_h}")
    top = max(ro.ZMax, spec.axle_z + spec.roller_d / 2.0)
    expected_top = spec.top_h if spec.kind != "guide" else spec.axle_z + spec.flange_d / 2.0
    if abs(top - expected_top) > 1.0:
        problems.append(f"top {top:.2f} != {expected_top}")
    if ro.XMin < -0.01 or ro.XMax > ch.XMax + 0.01:
        problems.append(f"rollers stick out of the channel ends ({ro.XMin:.1f}..{ro.XMax:.1f})")
    if ro.YLength > spec.roller_len + 0.01:
        problems.append(f"roller length {ro.YLength:.2f} > {spec.roller_len}")
    opening = spec.width - 2 * (SHEET_T + LIP_W)
    if ro.YLength > opening:
        problems.append(f"rollers {ro.YLength:.1f} wider than lip opening {opening:.1f}")
    if spec.kind != "staggered" and spec.pitch <= max(spec.roller_d, spec.flange_d):
        problems.append("rollers overlap along the track")
    if spec.axle_d < 3.9:
        problems.append(f"axle only Ø{spec.axle_d}")
    return problems
