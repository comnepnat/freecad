"""Two-level, 3-lane roller rack for A3 bins (< 5 kg), 4 posts only, built from leftover
aluminium Ø28 pipe and aluminium joints that match the stainless Vimetco HJ sets in function
and shape (HJ-2 / HJ-10), plus the PL-401F Placon and PM-4010BR left from PR 20260822.

Layout (frame: X along the lanes, X = 0 front, X = lp rear; Y across, posts at Y = 0 / W; Z up):
  - 4 corner posts; closed bottom frame at z = 150 (HJ-2 at the corners);
  - on each side, at each level, one horizontal side pipe along X between the two posts (HJ-10
    on the posts), at the height of the bin sides: it is both the outer guide of the outer lane
    and the longitudinal tie of the side frame. The posts stand close to the bins for that;
  - each level has one cross beam at each end (HJ-10 on the posts, full width, no inner posts):
    every lane hangs one PL-401F pair in PM-4010BR on the two beams. The Ø28 beam stands 25 mm
    above the rollers: stop at the low end, back wall at the high (loading) end;
  - lane dividers Ø28 between two lanes, parallel to the rollers, about as high as the bins:
    on each beam an HJ-10 T joint turned normal to the roller plane carries a short riser, a 90°
    L elbow (VMC-HJ-90W type) on its top turns into the divider pipe. Riser + elbow need
    2 x 65 mm of sleeves, so the divider axis is >= ~141 mm above the rollers;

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

from lib import flow_rack as fr
from lib import metal_joints as mj
from lib.accessories import ACC_BY_CODE, LFM60_PIPE_Z
from lib.crates import CRATES
from lib.dc_rack import TEE_CLEAR, DoorCloserRackBuilder
from lib.flow_rack_pr import ELBOW, ELBOW_ARM, FOOT, FOOT_COLOR, INSERT, PLUG, PLUG_COLOR, TEE, rot_cols
from lib.placon import STEEL_SPECS
from lib.placon_mounts import MOUNT_SPECS, cradle_floor_z, track_origin

ALU = (0.78, 0.80, 0.84)
PIPE_CODE = "AL-D28"  # leftover aluminium Ø28 pipe (wall to be measured)
LEVELS = ("top", "bottom")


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
    riser_gap: float = 5.0  # bare riser between the T joint sleeve and the elbow sleeve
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

    @property
    def riser(self) -> float:
        """Beam axis -> elbow corner (divider axis), normal to the roller plane."""
        return 2 * ELBOW_ARM + self.riser_gap

    @property
    def guide_h(self) -> float:
        """Divider axis above the roller-top plane (normal)."""
        return self.e + self.riser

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
        the beam's HJ-10 on the post (post arm 65 + half cradle 22 + 3)."""
        lim = 65.0 + MOUNT_SPECS[self.stop_mount].cradle_w / 2.0 + 3.0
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
        """Post pipe end: 3 mm above the highest collar on it (HJ-10 on its PJ-140A bushing)."""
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
                    out.append(f"cổ khớp trên cột x = {x:.0f}: {z0:.0f} / {z1:.0f} quá sát")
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
            "divider_axis_above_roller_mm": round(self.guide_h, 1),
            "divider_top_above_roller_mm": round(self.guide_h + fr.R, 1),
            "side_pipe_z (giằng + dẫn hướng mép ngoài)": self.side_z(level),
            "side_pipe_axis_above_roller_mm": [round(self.side_z(level) - self.rt(level, x), 1) for x in self.xs],
            "bin_top_max": round(self.rt(level, hi) + self.crate_h, 1),
        }


class A3RackBuilder(DoorCloserRackBuilder):
    """Reuses the PR rack helpers: HJ-10 with through bolts (joint / joint_at / beam_tee),
    Placon mounts and tracks, bottom frame, drilling."""

    def pipe(self, tag, p0: Vector, p1: Vector):
        sh = fr._pipe(p0, p1, self.s.pipe_wall)
        L = (p1 - p0).Length
        self.cut_list.append((tag, round(L, 1)))
        self.add("Pipe", f"{PIPE_CODE} ống nhôm Ø28 L={L:.0f} ({tag})", sh, ALU, "pipe")

    def beam(self, tag: str, x: float, z: float):
        """Cross beam along Y between the two posts of line x, HJ-10 on the posts."""
        ys = self.s.ys
        self.joint(TEE, (x, ys[0]), z, 90)
        self.joint(TEE, (x, ys[1]), z, -90)
        self.pipe(tag, Vector(x, ys[0] + fr.STOP, z), Vector(x, ys[1] - fr.STOP, z))

    def frame(self):
        s = self.s
        foot = ACC_BY_CODE[FOOT].build()
        insert = ACC_BY_CODE[INSERT].build()
        plug = mj.tf(ACC_BY_CODE[PLUG].build(), Placement(Vector(), Rotation(Vector(1, 0, 0), 180)))
        for x in s.xs:
            top = s.post_top(x)
            for y in s.ys:
                self.pipe("cột", Vector(x, y, s.foot_z), Vector(x, y, top))
                self.add("LFM60", FOOT, mj.tf(foot, Placement(Vector(x, y, 0), Rotation())), FOOT_COLOR, "foot")
                self.add("BS2808S", INSERT, mj.tf(insert, Placement(Vector(x, y, s.foot_z - 1.5), Rotation())),
                         FOOT_COLOR, "foot")
                self.add("EC_D28", PLUG, mj.tf(plug, Placement(Vector(x, y, top + 3.0), Rotation())), PLUG_COLOR, "cap")
                for c in (FOOT, INSERT, PLUG):
                    self.count(c)
        self.bottom_frame()

    def level(self, level: str):
        s = self.s
        name = "trên" if level == "top" else "dưới"
        a = s.ang(level)
        z0, z1 = s.beam_z(level, 0.0), s.beam_z(level, s.lp)
        for x, z in ((0.0, z0), (s.lp, z1)):
            role = "chặn" if x == s.low_x(level) else "vách sau"
            end = "trước" if x == 0 else "sau"
            self.beam(f"thanh đỡ Placon tầng {name} {end} (PM-4010BR + {role} + dẫn hướng)", x, z)
        d = Vector(math.cos(a), 0, math.sin(a))
        n = Vector(-math.sin(a), 0, math.cos(a))  # roller-plane normal, up
        zs = s.side_z(level)
        for y in s.ys:  # side pipe on the posts: tie of the side frame + outer guide
            self.joint(TEE, (0.0, y), zs, 0.0)
            self.joint(TEE, (s.lp, y), zs, 180.0)
            self.pipe(f"ống dọc bên tầng {name} (giằng + dẫn hướng mép ngoài)",
                      Vector(fr.STOP, y, zs), Vector(s.lp - fr.STOP, y, zs))
        for y in s.dividers_y():
            corners = []
            for x, z, dd in ((0.0, z0, d), (s.lp, z1, d * -1.0)):
                base = Vector(x, y, z)
                p = self.beam_tee(x, y, z, n)  # T on the beam, arm up along n
                c = base + n * s.riser
                self.joint_at(ELBOW, Placement(c, rot_cols(dd, n * -1.0)), Vector(0, s.width / 2.0 - y, 0))
                self.pipe(f"ống đứng ngắn ống ngăn làn tầng {name}", p, c - n * fr.STOP)
                corners.append((c, dd))
            (c0, d0), (c1, d1) = corners
            self.pipe(f"ống ngăn làn tầng {name}", c0 + d0 * fr.STOP, c1 + d1 * fr.STOP)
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
        self.drill_pipes()
        return self.comps
