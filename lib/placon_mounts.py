"""Placon mounts (PM-xxxx) and end caps for the 40 mm and 80 mm Placon tracks.

The Logiform catalogue gives only outline dimensions and weights for these
stamped sheet-metal parts, so they are modelled as simplified envelopes:
the catalogue dimensions are respected, everything else (sheet thickness,
cradle wall heights, hole layout) is an assumption until real drawings arrive.

Datum convention for mounts that clip onto a pipe:
  - The pipe axis runs along Y through (0, 0, 0).
  - The Placon track runs along +X (and -X for double mounts), centred on Y = 0.
Splices (C / D) are centred on X = 0 with the underside of the floor at Z = 0
(D: the pipe runs along Y under the splice, centre at Z = -pipe radius).
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from FreeCAD import Vector
import Part

STEEL_DENSITY = 7.85e-3  # g/mm^3
PLASTIC_DENSITY = 1.2e-3  # g/mm^3 (PA / ABS, assumed)
PLACON_H = {40: 41.5, 80: 44.5}  # roller top height of the matching Placon
PLACON_SIDE = {40: 34.0, 80: 36.0}


@dataclass
class MountSpec:
    code: str
    kind: str  # hook | hang | double | splice | splice_tab | saddle | endstop
    track_w: int  # Placon width the mount carries (40 or 80)
    weight_g: float  # catalogue weight
    t: float = 2.0  # sheet thickness (assumed)
    pipe_d: float = 28.0
    gap: float = 27.6  # inner span of the pipe clip (catalogue)
    front_w: float = 45.0  # width of the clip / front plate (catalogue)
    cradle_w: float = 45.0  # outer width of the cradle (catalogue)
    clip_h: float = 26.0  # height of the clip front plate (catalogue)
    cradle_len: float = 52.0  # cradle length (catalogue)
    cradle_len2: float = 0.0  # second cradle (double mounts)
    stop_h: float = 0.0  # stop plate above the clip (B types)
    tube_d: float = 0.0  # pipe stub on top (BP)
    total_h: float = 0.0  # overall height where the catalogue gives it
    length: float = 0.0  # splice length
    side_h: float = 0.0  # cradle side wall height (0 = flush with clip top)
    drop: float = 0.0  # extra lowering of the cradle floor (assumed)
    y_offset: float = 0.0  # clip offset across the track (8010L / R)
    leg_w: float = 30.0  # clip leg width for saddles / splice tabs
    note: str = ""
    assumed: List[str] = field(default_factory=list)


def _m(code, kind, w, g, **kw) -> MountSpec:
    return MountSpec(code, kind, w, g, **kw)


MOUNT_SPECS: Dict[str, MountSpec] = {
    s.code: s
    for s in [
        # --- 40 mm Placon (PL-401 / PL-4014), Ø28 pipe ---
        _m("PM-4010A", "hook", 40, 140),
        _m("PM-4010B", "hook", 40, 167, stop_h=22.0, note="Stop plate 22 mm above the clip."),
        _m("PM-4010BP", "hook", 40, 184, stop_h=0.0, tube_d=21.0,
           note="Pipe stub on top (21 mm).", assumed=["tube Ø21 x 1.6"]),
        _m("PM-4010BR", "hang", 40, 160, front_w=40.0, cradle_w=44.0, clip_h=25.0, t=1.8,
           cradle_len=53.0, total_h=70.5, side_h=26.0,
           note="Hangs under the pipe.", assumed=["total height", "cradle wall"]),
        _m("PM-4010BS", "double", 40, 243, cradle_len=53.0, cradle_len2=55.0,
           note="Joins two tracks across a pipe."),
        _m("PM-4010BW", "hook", 40, 170, front_w=40.0, cradle_w=44.0, cradle_len=53.0, t=1.8,
           drop=15.0, note="Same drawing as PM-4011BW.", assumed=["cradle drop"]),
        _m("PM-4010C", "splice", 40, 154, t=1.6, cradle_w=44.0, total_h=39.0, length=103.0,
           note="Same drawing as PM-4011C."),
        _m("PM-4010D", "splice_tab", 40, 190, t=1.8, cradle_w=44.0, total_h=39.0, length=103.0,
           note="Splice clipped on a pipe."),
        _m("PM-4010DA", "double", 40, 243, cradle_len=53.0, cradle_len2=53.0),
        _m("PM-4010E", "saddle", 40, 49, t=1.6, cradle_w=44.0, total_h=43.0,
           note="Intermediate support on a pipe."),
        _m("PM-4010X", "endstop", 40, 150, cradle_len=52.5, leg_w=38.0, total_h=65.5,
           clip_h=29.0, note="End stop 36.5 mm above, clip 29 mm below."),
        _m("PM-4011A", "hook", 40, 130, front_w=44.0, cradle_w=44.0, t=1.8),
        _m("PM-4011B", "hook", 40, 160, front_w=44.0, cradle_w=44.0, t=1.8, stop_h=23.0),
        _m("PM-4011BW", "hook", 40, 170, front_w=40.0, cradle_w=44.0, cradle_len=53.0, t=1.8,
           drop=15.0, assumed=["cradle drop"]),
        _m("PM-4011C", "splice", 40, 154, t=1.6, cradle_w=44.0, total_h=39.0, length=103.0),
        _m("PM-4011D", "splice_tab", 40, 163, t=1.6, cradle_w=44.0, total_h=39.0, length=103.0),
        _m("PM-4011DA", "double", 40, 267, front_w=43.5, cradle_w=43.5, t=1.6,
           cradle_len=53.0, cradle_len2=53.0, side_h=39.0),
        _m("PM-4012A", "hook", 40, 163, pipe_d=32.0, gap=32.8, clip_h=29.0, cradle_len=53.0,
           note="For Ø32 pipe."),
        _m("PM-4012B", "hook", 40, 195, pipe_d=32.0, gap=32.8, clip_h=29.0, cradle_len=53.0,
           stop_h=22.0, note="For Ø32 pipe."),
        _m("PM-4020A", "hook", 40, 177, clip_h=28.0, cradle_len=53.0,
           note="For aluminium Placon PL-402F."),
        _m("PM-4020B", "hook", 40, 182, clip_h=28.0, cradle_len=53.0, stop_h=22.0,
           note="For aluminium Placon PL-402F."),
        # --- 80 mm Placon (PL-801), Ø28 pipe ---
        _m("PM-8010A", "hook", 80, 208, gap=31.0, front_w=85.0, cradle_w=85.0),
        _m("PM-8010B", "hook", 80, 202, gap=31.0, front_w=85.0, cradle_w=85.0, t=1.6,
           stop_h=22.0, assumed=["stop height"]),
        _m("PM-8010BR", "hang", 80, 243, front_w=84.5, cradle_w=84.5, clip_h=28.0,
           total_h=75.5, side_h=26.0, t=1.6, assumed=["cradle wall"]),
        _m("PM-8010C", "splice", 80, 193, t=1.6, cradle_w=84.5, total_h=20.5, length=115.0),
        _m("PM-8010D", "splice_tab", 80, 192, t=1.4, cradle_w=84.5, total_h=20.5, length=115.0),
        _m("PM-8010E", "saddle", 80, 101, t=1.6, cradle_w=84.5, total_h=45.0, leg_w=40.0),
        _m("PM-8010L", "hook", 80, 176, gap=31.0, front_w=53.0, cradle_w=85.0, t=1.6,
           y_offset=-16.0, note="Clip on the left of the track."),
        _m("PM-8010R", "hook", 80, 176, gap=31.0, front_w=53.0, cradle_w=85.0, t=1.6,
           y_offset=16.0, note="Clip on the right of the track."),
        _m("PM-8010X", "endstop", 80, 220, front_w=84.5, cradle_w=84.5, cradle_len=53.0,
           leg_w=40.0, total_h=65.0, clip_h=29.0, t=1.6),
    ]
}


def _box(x0, x1, y0, y1, z0, z1) -> Part.Shape:
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, Vector(x0, y0, z0))


def _cyl(r, h, base, axis) -> Part.Shape:
    return Part.makeCylinder(r, h, Vector(*base), Vector(*axis))


def _cradle(s: MountSpec, x0: float, x1: float, zb: float, top: float) -> List[Part.Shape]:
    """U cradle (floor + two side walls) between x0 and x1, floor underside at zb."""
    hw = s.cradle_w / 2.0
    lo, hi = min(x0, x1), max(x0, x1)
    return [
        _box(lo, hi, -hw, hw, zb, zb + s.t),
        _box(lo, hi, -hw, -hw + s.t, zb, top),
        _box(lo, hi, hw - s.t, hw, zb, top),
    ]


def _hole_y(x, z, d, y0=-200.0, length=400.0):
    return _cyl(d / 2.0, length, (x, y0, z), (0, 1, 0))


def _hole_x(y, z, d, x0, length):
    return _cyl(d / 2.0, length, (x0, y, z), (1, 0, 0))


def _hole_z(x, y, d, z0, length):
    return _cyl(d / 2.0, length, (x, y, z0), (0, 0, 1))


def cradle_floor_z(s: MountSpec) -> float:
    """Height of the cradle floor top (where the Placon channel sits)."""
    r = s.pipe_d / 2.0
    top = r + s.t
    if s.kind == "hang":
        return top - s.total_h + s.t
    if s.kind in ("splice", "splice_tab"):
        return s.t
    if s.kind == "saddle":
        return r + s.t
    if s.kind == "endstop":
        return s.t
    side = s.side_h or s.clip_h
    return top - side - s.drop + s.t


def make_mount(s: MountSpec) -> Part.Shape:
    t = s.t
    r = s.pipe_d / 2.0
    g = s.gap / 2.0
    top = r + t
    fw = s.front_w / 2.0
    yo = s.y_offset
    pieces: List[Part.Shape] = []
    cuts: List[Part.Shape] = []

    if s.kind in ("hook", "hang", "double"):
        zb = cradle_floor_z(s) - t
        # clip: top plate, front plate, back plate (back plate runs down to the cradle floor)
        pieces.append(_box(-g - t, g + t, yo - fw, yo + fw, r, top))
        front_low = top - s.clip_h
        if s.kind == "double":
            front_low = zb
        pieces.append(_box(-g - t, -g, yo - fw, yo + fw, front_low, top + s.stop_h))
        pieces.append(_box(g, g + t, yo - fw, yo + fw, min(zb, top - s.clip_h), top))
        side_top = top if s.kind != "hang" else zb + s.side_h
        if s.kind == "double" and s.side_h:
            side_top = zb + s.side_h
        pieces += _cradle(s, g, g + t + s.cradle_len, zb, side_top)
        if s.kind == "double":
            pieces += _cradle(s, -g, -g - t - s.cradle_len2, zb, side_top)
        if s.tube_d:
            tr = s.tube_d / 2.0
            tz = top + tr - 0.5  # sunk 0.5 mm into the top plate (welded seam)
            tube = _cyl(tr, s.front_w, (0, yo - fw, tz), (0, 1, 0)).cut(
                _cyl(tr - 1.6, s.front_w, (0, yo - fw, tz), (0, 1, 0))
            )
            pieces.append(tube)
        # holes: Ø6.5 through the clip legs, Ø5 in the top plate, Ø5 in the cradle floor
        zh = top - min(s.clip_h, 26.0) / 2.0
        cuts.append(_hole_x(yo, zh, 6.5, -g - 3 * t, s.gap + 6 * t))
        cuts.append(_hole_z(0, yo, 5.0, r - 1, t + 2))
        cuts.append(_hole_z(g + t + s.cradle_len / 2.0, 0, 6.5, zb - 1, t + 2))

    elif s.kind in ("splice", "splice_tab"):
        hl = s.length / 2.0
        pieces += _cradle(s, -hl, hl, 0.0, s.total_h)
        hw = s.cradle_w / 2.0
        zs = min(s.total_h * 0.55, s.total_h - 6.0)
        for k in range(3):
            for sx in (-1, 1):
                x = sx * (hl - 9.0 - 11.0 * k)
                cuts.append(
                    Part.makeBox(8.0, s.cradle_w + 4, 4.5, Vector(x - 4.0, -hw - 2, zs - 2.25))
                )
        if s.kind == "splice_tab":
            for x0 in (-g - t, g):
                pieces.append(_box(x0, x0 + t, -s.leg_w / 2, s.leg_w / 2, -r - 4.0, 0.0))

    elif s.kind == "saddle":
        hw = s.cradle_w / 2.0
        lip = 8.0
        pieces.append(_box(-g - t, g + t, -hw, hw, r, top))
        pieces.append(_box(-g - t, g + t, -hw, -hw + t, r, top + lip))
        pieces.append(_box(-g - t, g + t, hw - t, hw, r, top + lip))
        leg_bottom = top + lip - s.total_h
        for x0 in (-g - t, g):
            pieces.append(_box(x0, x0 + t, -s.leg_w / 2, s.leg_w / 2, leg_bottom, top))
        cuts.append(_hole_x(0, leg_bottom + 6.0, 6.5, -g - 3 * t, s.gap + 6 * t))

    elif s.kind == "endstop":
        # cradle floor underside at z = 0, end plate at x in [-t, 0], clip legs below
        lw = s.leg_w / 2.0
        up = s.total_h - s.clip_h
        side_h = PLACON_SIDE[s.track_w] * 0.6
        pieces += _cradle(s, 0.0, s.cradle_len, 0.0, side_h)
        pieces.append(_box(-t, 0.0, -fw, fw, 0.0, up))
        pieces.append(_box(-t, 0.0, -lw, lw, -s.clip_h, 0.0))
        pieces.append(_box(s.gap, s.gap + t, -lw, lw, -s.clip_h, 0.0))
        cuts.append(_hole_x(0, -s.clip_h / 2.0 - 2.0, 6.5, -3 * t, s.gap + 6 * t))
    else:
        raise ValueError(s.kind)

    shape = pieces[0].fuse(pieces[1:]) if len(pieces) > 1 else pieces[0]
    if cuts:
        shape = shape.cut(cuts)
    try:
        cleaned = shape.removeSplitter()
        if cleaned.isValid() and len(cleaned.Solids) == 1:
            shape = cleaned
    except Exception:
        pass
    return shape


def pipe_for(s: MountSpec, length: float = 120.0) -> Optional[Tuple[Vector, float]]:
    """Pipe centre and radius for preview / fit checks (None for plain splices)."""
    r = s.pipe_d / 2.0
    if s.kind == "splice":
        return None
    if s.kind == "splice_tab":
        return Vector(0, 0, -r), r
    if s.kind == "endstop":
        return Vector(s.gap / 2.0, 0, -r), r
    return Vector(0, 0, 0), r


def track_origin(s: MountSpec) -> Tuple[float, float]:
    """(x, z) where the matching Placon channel starts / sits, for fit checks."""
    g = s.gap / 2.0
    zf = cradle_floor_z(s)
    if s.kind in ("hook", "hang", "double"):
        return g + s.t + 0.1, zf
    if s.kind in ("splice", "splice_tab"):
        return -s.length / 2.0 - 20.0, zf
    if s.kind == "saddle":
        return -60.0, zf
    return 0.1, zf


# --- end caps (plastic) ---------------------------------------------------


@dataclass
class CapSpec:
    code: str
    weight_g: float
    width: float
    height: float
    depth: float
    plate_t: float = 2.5
    note: str = ""


CAP_SPECS: Dict[str, CapSpec] = {
    "PJ-140ST": CapSpec("PJ-140ST", 3.7, 40.0, 34.0, 13.0,
                        note="40 type plastic cap, steel frame (PL-401)."),
    "PJ-140AL": CapSpec("PJ-140AL", 4.77, 40.0, 25.0, 23.0,
                        note="40 type plastic cap, aluminium frame (tongue 14.5 mm)."),
}


def make_cap(c: CapSpec) -> Part.Shape:
    """End plate in the YZ plane at x in [-plate_t, 0] with a tongue pushed into +X."""
    hw = c.width / 2.0
    plate = _box(-c.plate_t, 0.0, -hw, hw, 0.0, c.height)
    tongue_len = c.depth - c.plate_t
    if c.code == "PJ-140ST":
        # U-shaped rim that slips inside the steel channel (sheet 1.2 mm)
        inner = hw - 1.2 - 0.2
        rim_t = 1.6
        tongue = [
            _box(0, tongue_len, -inner, -inner + rim_t, 1.4, 20.0),
            _box(0, tongue_len, inner - rim_t, inner, 1.4, 20.0),
            _box(0, tongue_len, -inner, inner, 1.4, 1.4 + rim_t),
        ]
    else:
        tongue = [_box(0, tongue_len, -10.0, 10.0, 5.0, 19.5).cut(
            _box(1.5, tongue_len + 1, -8.5, 8.5, 6.5, 18.0))]
    return plate.fuse(tongue).removeSplitter()
