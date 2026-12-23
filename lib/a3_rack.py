"""Two-level, 3-lane roller rack for A3 bins (< 5 kg), 4 posts only, built from grooved Ø28
aluminium pipe and its die-cast joints (lib/alu_joints.py: AJ-1A outer T, AJ-2A 90° bend), plus
the PL-401F Placon and PM-4010BR left from PR 20260822.

Layout (frame: X along the lanes, X = 0 front, X = lp rear; Y across, posts at Y = 0 / W; Z up):
  - 4 corner posts; closed bottom frame at z = 150 (two AJ-1A on two adjacent faces of each post);
  - on each side, at each level, one horizontal side pipe along X between the two posts (AJ-1A
    on the posts), at the height of the bin sides: it is both the outer guide of the outer lane
    and the longitudinal tie of the side frame. The posts stand close to the bins for that;
  - each level has one cross beam at each end (AJ-1A on the posts, full width, no inner posts):
    every lane hangs one PL-401F pair in PM-4010BR on the two beams. The Ø28 beam stands 25 mm
    above the rollers: stop at the low end, back wall at the high (loading) end;
  - lane dividers Ø28 between two lanes: on each beam an AJ-1A carries a short vertical riser, an
    AJ-2A on its top turns into the divider pipe. The joints hook into the pipe grooves, which
    only allows 90° steps, so the dividers are level (not parallel to the rollers) and the riser
    at the low end is longer. The two sleeves on the short riser need 2 x 52.3 mm, so the divider
    axis is >= ~105 mm above the high beam;

The two levels run in opposite directions, both carry full bins:
  top level:    loaded at the rear (high), picked at the front (low);
  bottom level: loaded at the front (high), picked at the rear (low).

A3 bin: 370 x 305 x 160 (Nhựa Bình Thuận), 370 along the lane, 2 bins per lane.
"""

import dataclasses
import math
from dataclasses import dataclass
from typing import Dict, List

from FreeCAD import Placement, Rotation, Vector

from lib import alu_joints as aj
from lib import flow_rack as fr
from lib import metal_joints as mj
from lib.accessories import ACC_BY_CODE, LFM60_PIPE_Z
from lib.crates import CRATES
from lib.flow_rack_pr import FOOT, FOOT_COLOR, PLUG_COLOR, RackBuilderPR, rot_cols
from lib.placon import STEEL_SPECS
from lib.placon_mounts import MOUNT_SPECS, cradle_floor_z, track_origin

ALU = (0.78, 0.80, 0.84)
LEVELS = ("top", "bottom")
UP, ACROSS = Vector(0, 0, 1), Vector(0, 1, 0)


@dataclass
class A3RackSpec:
    lanes: int = 3
    crate: str = "A3"
    crate_h: float = 160.0  # Bình Thuận A3 is 160 high (lib/crates.py A3 = Phú An, 150)
    crate_kg: float = 5.0
    crates_per_lane: int = 2
    crate_gap: float = 2.0  # rim to rim along the lane
    lane_clear: float = 8.0  # bin rim <-> divider pipe, each side
    side_clear: float = 8.0  # bin side <-> side pipe (outer guide), at its widest point
    rim_free: float = 15.0  # side pipe top this far under the bin rim
    bin_bottom_w: float = 255.0  # A3 tapered bottom across (crate model: ~292 x 255)
    divider_rise: float = 110.0  # high beam axis -> divider axis (>= 2 sleeves of 52.3)
    rail_offset: float = 85.0  # Placon centre from the lane centre (bin bottom ~255 wide)
    slope_deg: float = 3.0
    top_low_rt: float = 800.0  # top level: roller top at the front (low, pick) end
    bottom_low_rt: float = 420.0  # bottom level: roller top at the rear (low, pick) end
    bottom_beam_z: float = 150.0
    track: str = "PL-401F_WM"
    stop_mount: str = "PM-4010BR"
    pipe_wall: float = 1.2  # assumed: measure the leftover pipe
    foot_z: float = LFM60_PIPE_Z
    end_play: float = 15.0  # free length in each lane beyond 2 bins
    length: float = 0.0  # 0 = shortest length (step 10 mm) that holds crates_per_lane bins

    def __post_init__(self):
        if self.length <= 0:
            c = self.crate_obj
            need = self.entry_x + self.exit_clear + self.crates_per_lane * c.L \
                + (self.crates_per_lane - 1) * self.crate_gap + self.end_play
            self.length = math.ceil((need + 2 * mj.R_O) / 10.0) * 10.0

    # ---------------------------------------------------------------- derived
    @property
    def code(self) -> str:
        return f"A3R-{self.length:g}-{self.lanes}L"

    @property
    def crate_obj(self):
        c = next(c for c in CRATES if c.code == self.crate)
        return dataclasses.replace(c, H=self.crate_h) if self.crate_h else c

    @property
    def lp(self) -> float:
        return self.length - 2 * mj.R_O

    @property
    def a(self) -> float:
        return math.radians(self.slope_deg)

    @property
    def entry_x(self) -> float:
        """Bin back from the high-end beam axis: in front of the PM-4010BR plate."""
        m = MOUNT_SPECS[self.stop_mount]
        return m.gap / 2.0 + m.t + 1.0

    @property
    def exit_clear(self) -> float:
        """Bin front (rim) from the low-end beam axis: BR plate + lean of the rim on the slope."""
        return self.entry_x + self.crate_h * math.sin(self.a)

    @property
    def pitch(self) -> float:
        return self.crate_obj.W + 2 * self.lane_clear + 2 * fr.R

    def divider_z(self, level: str) -> float:
        """Axis of the level divider pipes: divider_rise above the high beam."""
        return max(self.beam_z(level, x) for x in self.xs) + self.divider_rise

    def divider_h(self, level: str, x: float) -> float:
        """Divider axis above the roller top at x."""
        return self.divider_z(level) - self.rt(level, x)

    def side_z(self, level: str) -> float:
        """Horizontal side pipe of a level: middle of the band where it clears the beam joints on
        the posts and lies on the bin side (>= 30 above the rollers, rim_free under the rim)
        over the whole lane."""
        rts = [self.rt(level, x) for x in self.xs]
        lo = max(max(self.beam_z(level, x) for x in self.xs) + 2 * (mj.R_BUSH + mj.T) + 3.0,
                 max(rts) + 30.0 + fr.R)
        hi = min(rts) + self.crate_h - self.rim_free - fr.R
        return float(round((lo + hi) / 2.0))

    def bin_half(self, h: float) -> float:
        """Half width of the tapered bin at h above the rollers."""
        return self.bin_bottom_w / 2.0 + (self.crate_obj.W - self.bin_bottom_w) / 2.0 * h / self.crate_h

    @property
    def outer_off(self) -> float:
        """Post / side pipe axis from the outer lane centre: widest bin side at the pipe axis
        + side_clear + pipe radius."""
        side = max(self.bin_half(self.side_z(lv) - self.rt(lv, x)) for lv in LEVELS for x in self.xs)
        return side + self.side_clear + fr.R

    def lane_centres(self) -> List[float]:
        return [self.outer_off + k * self.pitch for k in range(self.lanes)]

    def dividers_y(self) -> List[float]:
        """High dividers between two lanes."""
        return [c + self.pitch / 2.0 for c in self.lane_centres()[:-1]]

    def rails_y(self, yc: float) -> List[float]:
        """Placon pair of the lane centred at yc, both shifted inward if the outer one would hit
        the beam's AJ-1A on the post (sleeve 52.3 + half cradle 22 + 3)."""
        lim = aj.ARM + MOUNT_SPECS[self.stop_mount].cradle_w / 2.0 + 3.0
        ys = [yc - self.rail_offset, yc + self.rail_offset]
        sh = max(0.0, lim - ys[0]) - max(0.0, ys[1] - (self.width - lim))
        return [y + sh for y in ys]

    def guides_y(self) -> List[float]:
        """Lane boundaries across: side pipes on the post lines + dividers."""
        return [0.0] + self.dividers_y() + [self.width]

    @property
    def width(self) -> float:  # post axis to post axis across
        return self.lane_centres()[-1] + self.outer_off

    @property
    def ys(self) -> List[float]:
        return [0.0, self.width]

    @property
    def xs(self) -> List[float]:
        return [0.0, self.lp]

    @property
    def e(self) -> float:
        """BR beam axis above the roller-top plane (normal distance)."""
        m = MOUNT_SPECS[self.stop_mount]
        return -(cradle_floor_z(m) + STEEL_SPECS[self.track].top_h)

    def low_x(self, level: str) -> float:
        return 0.0 if level == "top" else self.lp

    def rt(self, level: str, x: float) -> float:
        """Roller top (vertical) at X: top level falls to the front, bottom level to the rear."""
        t = math.tan(self.a)
        if level == "top":
            return self.top_low_rt + x * t
        return self.bottom_low_rt + (self.lp - x) * t

    def ang(self, level: str) -> float:
        """Slope angle of the roller line going +X."""
        return self.a if level == "top" else -self.a

    def beam_z(self, level: str, x: float) -> float:
        return self.rt(level, x) + self.e / math.cos(self.a)

    def post_top(self, x: float) -> float:
        """Post pipe end above the highest joint on it."""
        return max([self.beam_z(lv, x) for lv in LEVELS] + [self.side_z(lv) for lv in LEVELS]) \
            + mj.R_BUSH + mj.T + 3.0

    def lane_usable(self) -> float:
        """Free length along the rollers between the two BR beams (pipe faces)."""
        return self.lp / math.cos(self.a) - 2 * fr.R

    def check(self) -> List[str]:
        out = []
        for x in self.xs:
            zs = sorted([self.bottom_beam_z] + [self.beam_z(lv, x) for lv in LEVELS]
                        + [self.side_z(lv) for lv in LEVELS])
            for z0, z1 in zip(zs[:-1], zs[1:]):
                if z1 - z0 < 2 * (mj.R_BUSH + mj.T) + 3.0:
                    out.append(f"khớp trên cột x = {x:.0f}: {z0:.0f} / {z1:.0f} quá sát")
        if self.divider_rise < 2 * aj.ARM + 3.0:
            out.append(f"ống đứng ngắn: 2 khớp chạm nhau (cần >= {2 * aj.ARM + 3.0:.0f})")
        clear = self.beam_z("top", 0.0) - mj.R_O - (self.rt("bottom", 0.0) + self.crate_h)
        if clear < 100.0:
            out.append(f"khe cấp thùng tầng dưới (phía trước) {clear:.0f} < 100 mm")
        for lv in LEVELS:
            if self.side_z(lv) + fr.R > min(self.rt(lv, x) for x in self.xs) + self.crate_h - 5.0:
                out.append(f"ống dọc bên tầng {lv} cao quá miệng thùng")
        return out

    def level_info(self, level: str) -> Dict:
        lo = self.low_x(level)
        hi = self.lp - lo
        return {
            "roller_top_low (lấy)": round(self.rt(level, lo), 1),
            "roller_top_high (cấp)": round(self.rt(level, hi), 1),
            "low_end": "trước (x = 0)" if lo == 0 else "sau (x = lp)",
            "beam_z_low": round(self.beam_z(level, lo), 1),
            "beam_z_high": round(self.beam_z(level, hi), 1),
            "stop_pipe_top_above_roller_mm": round(self.e + fr.R, 1),
            "divider_z": round(self.divider_z(level), 1),
            "divider_axis_above_roller_mm": {"đầu thấp": round(self.divider_h(level, lo), 1),
                                             "đầu cao": round(self.divider_h(level, hi), 1)},
            "side_pipe_z (giằng + dẫn hướng mép ngoài)": self.side_z(level),
            "side_pipe_axis_above_roller_mm": [round(self.side_z(level) - self.rt(level, x), 1) for x in self.xs],
            "bin_top_max": round(self.rt(level, hi) + self.crate_h, 1),
        }


class A3RackBuilder(RackBuilderPR):
    """Aluminium pipes and AJ joints; Placon mounts and tracks from the PR rack helpers."""

    def pipe(self, tag, p0: Vector, p1: Vector):
        L = (p1 - p0).Length
        self.cut_list.append((tag, round(L, 1)))
        self.add("Pipe", f"{aj.PIPE} ống nhôm Ø28 L={L:.1f} ({tag})", aj.make_pipe(p0, p1, self.s.pipe_wall), ALU, "pipe")

    def alu(self, code: str, at: Vector, rot: Rotation):
        for c in aj.build_set(code):
            self.add(c["label"].split(" ")[0].replace("-", "_"), c["label"], mj.tf(c["shape"], Placement(at, rot)),
                     c["color"], c["group"])
        self.count(code)

    def tee(self, at: Vector, arm: Vector, along: Vector):
        """AJ-1A on the pipe running along `along` through `at`, arm pointing to `arm`."""
        self.alu(aj.TEE, at, rot_cols(arm, along))

    def tie(self, tag: str, p0: Vector, p1: Vector, along: Vector):
        """Pipe between two parallel pipes (axes through p0 and p1, direction `along`), AJ-1A at both ends."""
        d = p1 - p0
        d.normalize()
        self.tee(p0, d, along)
        self.tee(p1, d * -1.0, along)
        self.pipe(tag, *aj.end_points(p0, p1))

    def frame(self):
        s = self.s
        foot = ACC_BY_CODE[FOOT].build()
        insert = aj.make_insert()
        cap = mj.tf(aj.make_cap(), Placement(Vector(), Rotation(Vector(1, 0, 0), 180)))
        for x in s.xs:
            top = s.post_top(x)
            for y in s.ys:
                self.pipe("cột", Vector(x, y, s.foot_z), Vector(x, y, top))
                self.add("LFM60", FOOT, mj.tf(foot, Placement(Vector(x, y, 0), Rotation())), FOOT_COLOR, "foot")
                self.add("BS2812A", aj.INSERT, mj.tf(insert, Placement(Vector(x, y, s.foot_z - 1.5), Rotation())),
                         FOOT_COLOR, "foot")
                self.add("EC_D28A", aj.CAP, mj.tf(cap, Placement(Vector(x, y, top + 3.0), Rotation())), PLUG_COLOR, "cap")
                for c in (FOOT, aj.INSERT, aj.CAP):
                    self.count(c)
        z = s.bottom_beam_z
        for y in s.ys:
            self.tie("giằng đáy dọc", Vector(0, y, z), Vector(s.lp, y, z), UP)
        for x in s.xs:
            self.tie("giằng đáy ngang", Vector(x, 0, z), Vector(x, s.width, z), UP)

    def level(self, level: str):
        s = self.s
        name = "trên" if level == "top" else "dưới"
        a = s.ang(level)
        z0, z1 = s.beam_z(level, 0.0), s.beam_z(level, s.lp)
        for x, z in ((0.0, z0), (s.lp, z1)):
            role = "chặn" if x == s.low_x(level) else "vách sau"
            end = "trước" if x == 0 else "sau"
            self.tie(f"thanh đỡ Placon tầng {name} {end} (PM-4010BR + {role})", Vector(x, 0, z), Vector(x, s.width, z), UP)
        zs = s.side_z(level)
        for y in s.ys:  # side pipe on the posts: tie of the side frame + outer guide
            self.tie(f"ống dọc bên tầng {name} (giằng + dẫn hướng mép ngoài)", Vector(0, y, zs), Vector(s.lp, y, zs), UP)
        zd = s.divider_z(level)
        for y in s.dividers_y():
            c0, c1 = Vector(0.0, y, zd), Vector(s.lp, y, zd)
            for x, z, c, sx in ((0.0, z0, c0, 1.0), (s.lp, z1, c1, -1.0)):
                base = Vector(x, y, z)
                self.tee(base, UP, ACROSS)
                self.alu(aj.BEND, c, rot_cols(Vector(sx, 0, 0), UP * -1.0))
                end = "đầu thấp" if x == s.low_x(level) else "đầu cao"
                self.pipe(f"ống đứng ngắn ống ngăn làn, {end}", *aj.end_points(base, c))
            self.pipe(f"ống ngăn làn tầng {name}", *aj.end_points(c0, c1))
        rot = fr.rot_slope(a)
        rot_rear = rot.multiply(fr.RZ180)
        m = MOUNT_SPECS[s.stop_mount]
        o = Vector(track_origin(m)[0], 0, cradle_floor_z(m))
        for yc in s.lane_centres():
            for y in s.rails_y(yc):
                c0, c1 = Vector(0.0, y, z0), Vector(s.lp, y, z1)
                self.mount(s.stop_mount, c0, rot)
                self.mount(s.stop_mount, c1, rot_rear)
                self.track(c0 + rot.multVec(o), c1 + rot_rear.multVec(o), a, f"tầng {name}")

    def bins(self, level: str):
        s = self.s
        c = s.crate_obj
        base = c.build()
        a = s.ang(level)
        rot = fr.rot_slope(a)
        lift = 0.3
        sx = 1.0 if level == "top" else -1.0  # from the low end towards the high end
        x_low = s.low_x(level)
        for yc in s.lane_centres():
            for i in range(s.crates_per_lane):
                u = s.exit_clear + c.L / 2.0 + i * (c.L + s.crate_gap)  # bin centre from the low beam, along X
                x = x_low + sx * u
                p = Vector(x, yc, s.rt(level, x)) + rot.multVec(Vector(0, 0, lift))
                self.add(f"{s.crate}_{level}", f"{s.crate} {c.L:g}x{c.W:g}x{c.H:g} (đầy, {s.crate_kg:g} kg)",
                         mj.tf(base, Placement(p, rot)), c.color, "crate")

    def build(self) -> List[Dict]:
        self.frame()
        for lv in LEVELS:
            self.level(lv)
            self.bins(lv)
        return self.comps
