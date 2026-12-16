"""Two-level lean-pipe flow rack (FIFO): top level feeds full crates forward,
bottom level returns empty crates to the back.

Built only from parts already in this library: Ø28 lean pipe, HJ-1 / HJ-4 joints,
HJ-2 / HJ-3 corner joints for the bottom frame, HJ-7 / HJ-12 hinge joints for the sloped
side guides, PL-401 Placon on PM-4010A (hooks) and PM-4010E (middle saddle), AD-3012SS
leveling feet with CN-3010MS cap nuts, PJ-110C top caps, H150 crates.

Frame (world):
  - X along the lanes, X = 0 is the front (picking side) post axis, X = LP the rear.
  - Y across the rack, centred; one post line per lane side. Post lines along X are spaced
    so that no Placon span is longer than max_span (and one line at the OP junction).
  - Z up from the floor.

Every number below is a parameter; defaults follow the request:
length 2.2 m, 1 lane, crate tops on the top level about 1.1 m, H150 crates (610 along the lane), 25 kg each.
"""

import math
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from FreeCAD import Placement, Rotation, Vector
import Part

from lib import accessories as acc
from lib import metal_joints as mj
from lib import plastic_joints as pj
from lib.crates import CRATES
from lib.fasteners import make_socket_screw
from lib.pipe import make_lean_pipe
from lib.placon import STEEL_SPECS, build_placon
from lib.placon_mounts import MOUNT_SPECS, cradle_floor_z, make_mount, track_origin

PIPE_COLOR = (0.93, 0.93, 0.90)  # ivory ABS-coated pipe
MOUNT_COLOR = (0.62, 0.65, 0.70)
FOOT_COLOR = (0.55, 0.57, 0.60)
CAP_COLOR = (0.15, 0.15, 0.16)
STOP = 35.0  # pipe end distance from the joint centre (HJ-1 / HJ-4 arm stop)
R = 14.0
# Through bolts in the joints' own holes (catalogue drawing: a small hole on each arm,
# on the same face as the clamp bolt; HJ-2 model: Ø4.2 at 50 mm from the centre).
# The pipe end is drilled through the joint after assembly and an M4 bolt goes across.
PIN_D = 4.2
PIN_LEN = 40.0  # M4 x 40 socket head screw
PIN_CODE = "TS-0440"
NUT_CODE = "NU-0400"
PIN_ARM_X = 50.0  # from the joint centre = 15 mm from the pipe end
# crates stop 2 mm from the M4 bolt heads on the stopper joint arms
STOP_CLEAR = 16.5 + 4.0 + 2.0
# Socket arms of each set in its own frame: (arm direction, through-bolt axis). The bolt
# crosses the arm on the clamp-bolt axis (normal to the split plane of that arm).
_X, _Y = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
_MX, _MY = (-1.0, 0.0, 0.0), (0.0, -1.0, 0.0)
ARMS = {
    "HJ-1": ((_X, _Y),),
    "HJ-4": ((_X, _Y), (_MX, _Y)),
    "HJ-2": ((_X, _Y), (_Y, _X)),
    "HJ-3": ((_X, _Y), (_MX, _Y), (_Y, _X)),
    "HJ-5": ((_X, _Y), (_MX, _Y), (_Y, _X), (_MY, _X)),
}
# Horizontal arm sets (bottom frame) by arm directions in the set frame, before turning about Z
CORNER_SETS = {
    "HJ-2": {(1, 0), (0, 1)},
    "HJ-3": {(1, 0), (-1, 0), (0, 1)},
    "HJ-5": {(1, 0), (-1, 0), (0, 1), (0, -1)},
}
HINGE_PIVOT = mj.HINGE_PIVOTS["HJ-7"][0]  # 35: ear pivot from the post axis (H-5 / H-12)
HINGE_STOP = 34.0  # H-6: pipe end 34 mm from the pivot (metal_joints.hinge_arm)
# PM fasteners (BOM only, see RackBuilder.mount): rib top of the PL-401 channel above its underside
PLACON_RIB_TOP = 2.7


@dataclass
class FlowRackSpec:
    length: float = 2200.0  # overall, joint collar to joint collar
    lanes: int = 1
    crate: str = "H150"
    crate_kg: float = 25.0
    crates_per_lane: int = 3
    lane_clear: float = 12.0  # gap crate <-> guide pipe on each side
    rail_offset: float = 140.0  # Placon centre from the lane centre
    slope_deg: float = 3.0
    feed_front_rt: float = 900.0  # top level: roller top at the front (low) end
    return_front_rt: float = 560.0  # bottom level: roller top at the front (high) end
    stop_above_rt: float = 60.0  # min. stopper pipe centre above the roller top (also kept above the guide collar)
    guide_above_rt: float = 60.0  # side guide pipe centre above the roller top, along the whole lane
    max_span: float = 750.0  # longest Placon span between supports (post lines along X)
    bottom_beam_z: float = 150.0
    pipe_wall: float = 1.0  # LP-1100
    track: str = "PL-401F_WM"
    hook_low: str = "PM-4010A"  # the Ø28 stopper pipe stops the crates: no PM-4010B stop plate
    hook_high: str = "PM-4010A"
    saddle: str = "PM-4010E"
    op_len: float = 680.0  # flat OP station at the rear of the top level (post spacing); 0 = none
    op_rail_offset: float = 90.0  # flat OP rails sit inside the sloped ones: both hooks share one pipe
    op_hook: str = "PM-4010A"  # single hooks at the slope / flat junction
    foot_z: float = 52.0  # pipe bottom above the floor (AD-3012SS + CN-3010MS)
    notes: List[str] = field(default_factory=list)

    # ------------------------------------------------------------------ derived
    @property
    def code(self) -> str:
        return f"FR-{self.length:g}-{self.lanes}L"

    @property
    def lp(self) -> float:  # post axis span along X
        return self.length - 2 * mj.R_O

    @property
    def crate_obj(self):
        return next(c for c in CRATES if c.code == self.crate)

    @property
    def lane_pitch(self) -> float:
        return self.crate_obj.W + 2 * self.lane_clear + 2 * R

    @property
    def ys(self) -> List[float]:  # post / guide lines across the rack
        n = self.lanes
        return [(-n / 2.0 + k) * self.lane_pitch for k in range(n + 1)]

    @property
    def x_op(self) -> float:
        """Post line where the top level turns flat (OP station behind it)."""
        return self.lp - self.op_len if self.op_len > 0 else self.lp

    @property
    def xs(self) -> List[float]:
        """Post lines along X: every Placon span <= max_span, a line at the OP junction."""
        segs = [(0.0, self.x_op), (self.x_op, self.lp)] if self.op_len > 0 else [(0.0, self.lp)]
        out = [0.0]
        for x0, x1 in segs:
            n = max(1, math.ceil((x1 - x0) / self.max_span - 1e-9))
            out += [x0 + (x1 - x0) * k / n for k in range(1, n)] + [x1]
        return out

    def op_geometry(self) -> Dict[str, float]:
        """Junction pipe at x_op: the sloped rails end on it with a hook facing the front,
        the flat OP rails (further in, op_rail_offset) start on it with a hook facing the rear."""
        m = MOUNT_SPECS[self.op_hook]
        h = cradle_floor_z(m) + STEEL_SPECS[self.track].top_h
        zc = self.feed_front_rt + self.x_op * math.tan(self.a) - h / math.cos(self.a)
        return {"zc": zc, "flat_rt": zc + h}

    def op_rails_y(self) -> List[float]:
        out = []
        for k in range(self.lanes):
            yc = (self.ys[k] + self.ys[k + 1]) / 2.0
            out += [yc - self.op_rail_offset, yc + self.op_rail_offset]
        return out

    @property
    def a(self) -> float:
        return math.radians(self.slope_deg)

    def rt(self, level: str, x: float) -> float:
        """Roller top height at X (feed rises to the rear, return falls to the rear)."""
        if level == "feed":
            if self.op_len > 0 and x > self.x_op:
                return self.op_geometry()["flat_rt"]
            return self.feed_front_rt + x * math.tan(self.a)
        return self.return_front_rt - x * math.tan(self.a)

    def sgn(self, level: str) -> float:
        return 1.0 if level == "feed" else -1.0

    def span_angle(self, level: str, x0: float) -> float:
        """Slope of the roller line in the span that starts at post line x0."""
        if level == "feed" and self.op_len > 0 and x0 >= self.x_op - 1e-6:
            return 0.0
        return self.a * self.sgn(level)

    def guide_plan(self, level: str) -> Tuple[List[float], List[float]]:
        """Side guides parallel to the rollers: hinge collar height on each post line and span angles.

        Each span is one pipe between two H-6 hinge arms whose pivots sit 35 mm from the posts,
        at the height of their collar. Pivots of one span lie on a line parallel to the roller
        line; the collar heights are shifted so the guide stays guide_above_rt (± a few mm,
        70 mm of flat between the two pivots of a post) above the roller top.
        """
        xs, p = self.xs, HINGE_PIVOT
        angs = [self.span_angle(level, x0) for x0 in xs[:-1]]
        z = [0.0]
        for (x0, x1), a in zip(zip(xs[:-1], xs[1:]), angs):
            z.append(z[-1] + (x1 - x0 - 2 * p) * math.tan(a))
        dev = [z[k] - (self.rt(level, x0 + p) + self.guide_above_rt) for k, x0 in enumerate(xs[:-1])]
        shift = -(max(dev) + min(dev)) / 2.0
        return [zk + shift for zk in z], angs

    def guide_offsets(self, level: str) -> Tuple[float, float]:
        """(min, max) height of the guide pipe centre above the roller top along the lane."""
        zs, _ = self.guide_plan(level)
        xs, p = self.xs, HINGE_PIVOT
        d = [zs[k] - self.rt(level, x0 + p) for k, x0 in enumerate(xs[:-1])]
        return min(d), max(d)

    def stop_z(self, level: str) -> float:
        """Stopper at the low end, above the guide hinge collar on the same post."""
        zs, _ = self.guide_plan(level)
        if level == "feed":
            x, zg = 0.0, zs[0]
        else:
            x, zg = self.lp, zs[-1]
        return max(self.rt(level, x) + self.stop_above_rt, zg + 2 * mj.R_O + 3.0)

    @property
    def op_stop_z(self) -> float:
        """Stopper behind the OP station, above the top guide collar."""
        zs, _ = self.guide_plan("feed")
        return max(self.rt("feed", self.lp) + self.stop_above_rt, zs[-1] + 2 * mj.R_O + 3.0)

    @property
    def post_top(self) -> float:
        tops = [self.stop_z("feed")] + self.guide_plan("feed")[0]
        if self.op_len > 0:
            tops.append(self.op_stop_z)
        return max(tops) + mj.R_O

    def rails_y(self) -> List[float]:
        out = []
        for k in range(self.lanes):
            yc = (self.ys[k] + self.ys[k + 1]) / 2.0
            out += [yc - self.rail_offset, yc + self.rail_offset]
        return out


def rot_slope(s: float) -> Rotation:
    """Maps +X to (cos s, 0, sin s)."""
    return Rotation(Vector(0, 1, 0), -math.degrees(s))


RZ180 = Rotation(Vector(0, 0, 1), 180)


def _pipe(p0: Vector, p1: Vector, wall: float) -> Part.Shape:
    d = p1 - p0
    shape = make_lean_pipe(d.Length, wall=wall)
    rot = Rotation(Vector(0, 0, 1), d)
    return mj.tf(shape, Placement(p0, rot))


class RackBuilder:
    def __init__(self, spec: FlowRackSpec):
        self.s = spec
        self.comps: List[Dict] = []
        self.cut_list: List[Tuple[str, float]] = []
        self.counts: Dict[str, int] = {}
        self._sets: Dict[str, Tuple[List[Dict], List[Part.Shape]]] = {}
        self.drills: List[Part.Shape] = []
        self._mounts: Dict[str, Part.Shape] = {}
        self.pm_fasteners: Dict[Tuple[str, str, str], int] = {}  # BOM only, not drawn

    # ------------------------------------------------------------------ helpers
    def add(self, name, label, shape, color, group):
        self.comps.append({"name": f"{name}_{len(self.comps) + 1:03d}", "label": label, "shape": shape,
                           "color": color, "group": group})

    def count(self, code, n=1):
        self.counts[code] = self.counts.get(code, 0) + n

    def _pins(self, code: str, flips: Tuple[bool, ...]):
        """Arm hole cylinders and M4 through bolts of a joint set, in the set frame.
        Per arm: head on the -axis side (+axis side when flipped), shank across the arm."""
        r, ro, L = PIN_D / 2.0, mj.R_O, 4 * mj.R_O
        holes, bolts, nuts = [], [], []
        for (d, u), flip in zip(ARMS[code], flips):
            c = Vector(*d) * PIN_ARM_X
            ax = Vector(*u) * (-1.0 if flip else 1.0)  # shank direction
            rot = Rotation(Vector(0, 0, 1), ax)
            holes.append(Part.makeCylinder(r, L, c - ax * (L / 2), ax))
            bolts.append(Placement(c - ax * ro, rot))
            nuts.append(Placement(c + ax * ro, rot))
        return holes, bolts, nuts

    def joint(self, code: str, post: Tuple[float, float], z: float, arm_deg: float):
        """HJ set with its collar on a post (axis Z), turned arm_deg about Z (set +X arm pointing
        at arm_deg in XY), with an M4 through bolt in each arm hole."""
        rot = Rotation(Vector(0, 0, 1), arm_deg)
        # bolt head towards the inside of the rack (it is lower than nut + thread end)
        inside = Vector(self.s.lp / 2.0 - post[0], -post[1], 0)
        if abs(inside.x) < 1.0 and abs(inside.y) < 1.0:
            inside = Vector(0, 1, 0)
        flips = tuple(rot.multVec(Vector(*u) * -1.0).dot(inside) < 0 for _, u in ARMS[code])
        key = (code, flips)
        if key not in self._sets:
            holes, bolts, nuts = self._pins(code, flips)
            comps = []
            for c in mj.build_set(code):
                c = dict(c)
                if c["group"] == "joint":
                    c["shape"] = c["shape"].cut(holes)
                comps.append(c)
            bolt, nut = make_socket_screw(4.0, PIN_LEN), _nut_m4()
            comps += [{"label": PIN_CODE, "group": "fastener", "color": mj.BOLT_COLOR, "shape": mj.tf(bolt, b)}
                      for b in bolts]
            comps += [{"label": NUT_CODE, "group": "fastener", "color": mj.NUT_COLOR, "shape": mj.tf(nut, n)}
                      for n in nuts]
            self._sets[key] = (comps, holes)
        comps, holes = self._sets[key]
        pl = Placement(Vector(post[0], post[1], z), rot)
        for c in comps:
            grp = "joint" if c["group"] == "joint" else "fastener"
            self.add(c["label"].split(" ")[0].replace("-", "_"), c["label"], mj.tf(c["shape"], pl), c["color"], grp)
            if grp == "fastener":
                self.count(c["label"])
        self.drills += [mj.tf(h, pl) for h in holes]
        self.count(code)

    def drill_pipes(self):
        """Cut the through-bolt holes into the posts and pipe ends."""
        for c in self.comps:
            if c["group"] != "pipe":
                continue
            bb = c["shape"].BoundBox
            hits = [h for h in self.drills if h.BoundBox.intersect(bb)]
            hits = [h for h in hits if c["shape"].common(h).Volume > 1e-3]
            if hits:
                c["shape"] = c["shape"].cut(hits)
                c["holes"] = len(hits)

    def pipe(self, tag, p0: Vector, p1: Vector):
        sh = _pipe(p0, p1, self.s.pipe_wall)
        L = (p1 - p0).Length
        self.cut_list.append((tag, round(L, 1)))
        self.add("Pipe", f"LP-1100 Ø28 L={L:.0f} ({tag})", sh, PIPE_COLOR, "pipe")

    def bottom_frame(self):
        """Bottom frame at bottom_beam_z: pipes along X and Y on every post, HJ-2 at the corners,
        HJ-3 where three arms meet (HJ-5 for four)."""
        s = self.s
        z, xs, ys = s.bottom_beam_z, s.xs, s.ys
        for i, x in enumerate(xs):
            for j, y in enumerate(ys):
                need = set()
                if i < len(xs) - 1:
                    need.add((1, 0))
                if i > 0:
                    need.add((-1, 0))
                if j < len(ys) - 1:
                    need.add((0, 1))
                if j > 0:
                    need.add((0, -1))
                code, deg = _corner_set(need)
                self.joint(code, (x, y), z, deg)
        for y in ys:
            for x0, x1 in zip(xs[:-1], xs[1:]):
                self.pipe("thanh giằng dưới dọc", Vector(x0 + STOP, y, z), Vector(x1 - STOP, y, z))
        for x in xs:
            for y0, y1 in zip(ys[:-1], ys[1:]):
                self.pipe("thanh giằng dưới ngang", Vector(x, y0 + STOP, z), Vector(x, y1 - STOP, z))

    def hinge(self, code: str, post: Tuple[float, float], z: float, arm_deg: Tuple[float, ...], turn: float):
        """Hinge set (HJ-7 / HJ-12) on a post, turned `turn` deg about Z, arms at arm_deg (set XZ plane)."""
        key = (code, tuple(round(a, 6) for a in arm_deg))
        if key not in self._sets:
            self._sets[key] = (mj.build_set(code, arm_deg), [])
        pl = Placement(Vector(post[0], post[1], z), Rotation(Vector(0, 0, 1), turn))
        for c in self._sets[key][0]:
            grp = "joint" if c["group"] == "joint" else "fastener"
            self.add(c["label"].split(" ")[0].replace("-", "_"), c["label"], mj.tf(c["shape"], pl), c["color"], grp)
            if grp == "fastener":
                self.count(c["label"])
        self.count(code)

    def guides(self, level: str, name: str):
        """Side guide pipes parallel to the roller line on every lane side: HJ-7 on the end posts,
        HJ-12 on the inner posts, one pipe per span between the H-6 hinge arms."""
        s = self.s
        xs = s.xs
        zs, angs = s.guide_plan(level)
        p, st = HINGE_PIVOT, HINGE_STOP
        n = len(xs) - 1
        for y in s.ys:
            for k, x in enumerate(xs):
                if k == 0:
                    self.hinge("HJ-7", (x, y), zs[k], (math.degrees(angs[0]),), 0.0)
                elif k == n:
                    self.hinge("HJ-7", (x, y), zs[k], (-math.degrees(angs[-1]),), 180.0)
                else:
                    self.hinge("HJ-12", (x, y), zs[k],
                               (math.degrees(angs[k]), 180.0 + math.degrees(angs[k - 1])), 0.0)
            for k, a in enumerate(angs):
                d = Vector(math.cos(a), 0, math.sin(a))
                p0 = Vector(xs[k] + p, y, zs[k]) + d * st
                p1 = Vector(xs[k + 1] - p, y, zs[k + 1]) - d * st
                self.pipe(f"thanh dẫn hướng tầng {name}", p0, p1)

    def beam_y(self, tag, x, z):
        """Pipes along Y at post line x: HJ-1 at the side posts, HJ-4 at inner posts."""
        ys = self.s.ys
        for k, y in enumerate(ys):
            if k == 0:
                self.joint("HJ-1", (x, y), z, 90)
            elif k == len(ys) - 1:
                self.joint("HJ-1", (x, y), z, -90)
            else:
                self.joint("HJ-4", (x, y), z, 90)
        for y0, y1 in zip(ys[:-1], ys[1:]):
            self.pipe(tag, Vector(x, y0 + STOP, z), Vector(x, y1 - STOP, z))

    # ------------------------------------------------------------------ levels
    def mount(self, code: str, c: Vector, rot: Rotation):
        if code not in self._mounts:
            self._mounts[code] = make_mount(MOUNT_SPECS[code])
        self.add(code.replace("-", "_"), code, mj.tf(self._mounts[code], Placement(c, rot)), MOUNT_COLOR, "mount")
        self.count(code)
        for f_code, qty, use in mount_fasteners(MOUNT_SPECS[code]):
            self.count(f_code, qty)
            key = (code, f_code, use)
            self.pm_fasteners[key] = self.pm_fasteners.get(key, 0) + qty

    def track(self, p0: Vector, p1: Vector, ang: float, name: str):
        """Placon channel underside from p0 to p1 (0.1 mm clear of the mounts at both ends)."""
        spec_t = STEEL_SPECS[self.s.track]
        rot = rot_slope(ang)
        d = rot.multVec(Vector(1, 0, 0))
        length = round((p1 - p0).Length - 0.2, 1)
        p0 = p0 + d * 0.1
        for c in build_placon(spec_t, length):
            self.add(f"{self.s.track}_{c['name']}".replace("-", "_"),
                     c["label"].replace(spec_t.code, f"{spec_t.code} L={length:g}"),
                     mj.tf(c["shape"], Placement(p0, rot)), c["color"], "track")
        self.cut_list.append((f"Placon {self.s.track} {name}", length))
        self.count(self.s.track)

    def level(self, level: str):
        s = self.s
        a = s.a * s.sgn(level)
        rot = rot_slope(a)
        rot_rear = rot.multiply(RZ180)
        spec_t = STEEL_SPECS[s.track]
        feed = level == "feed"
        op = feed and s.op_len > 0
        f_code = s.hook_low if feed else s.hook_high
        r_code = (s.hook_low if op else s.hook_high) if feed else s.hook_low
        mf, mr, ms = MOUNT_SPECS[f_code], MOUNT_SPECS[r_code], MOUNT_SPECS[s.saddle]
        h_hook = cradle_floor_z(mf) + spec_t.top_h
        h_sad = cradle_floor_z(ms) + spec_t.top_h
        xs = s.xs
        x0, x1 = xs[0], xs[-1]
        name = "tiến" if feed else "hồi"
        zc = {x0: s.rt(level, x0) - h_hook / math.cos(a)}
        inner = xs[1:-1]
        flat_inner: List[float] = []
        if op:
            g = s.op_geometry()
            flat_inner = [x for x in inner if x > s.x_op]
            inner = [x for x in inner if x < s.x_op]
            zc[s.x_op] = g["zc"]
            zc[x1] = g["flat_rt"] - h_hook  # flat: rear hook level
            for x in flat_inner:
                zc[x] = g["flat_rt"] - h_sad
        else:
            zc[x1] = s.rt(level, x1) - h_hook / math.cos(a)
        for x in inner:
            zc[x] = s.rt(level, x) - h_sad / math.cos(a)
        for x in xs:
            pos = "trước" if x == x0 else ("sau" if x == x1 else ("nối OP" if op and x == s.x_op else "giữa"))
            self.beam_y(f"thanh đỡ Placon tầng {name} {pos}", x, zc[x])
        # stoppers above the guide hinge collars, sloped guides on every lane side
        if feed:
            self.beam_y("thanh chặn tầng tiến (vị trí bơm dầu)", x0, s.stop_z(level))
            if op:
                self.beam_y("thanh chặn sau vị trí OP", x1, s.op_stop_z)
        else:
            self.beam_y("thanh chặn tầng hồi", x1, s.stop_z(level))
        self.guides(level, name)
        # Placon tracks + mounts
        ox, oz = track_origin(mf)[0], cradle_floor_z(mf)
        for y in s.rails_y():
            cf = Vector(x0, y, zc[x0])
            self.mount(f_code, cf, rot)
            for x in inner:
                self.mount(s.saddle, Vector(x, y, zc[x]), rot)
            p0 = cf + rot.multVec(Vector(ox, 0, oz))
            if not op:
                cr = Vector(x1, y, zc[x1])
                self.mount(r_code, cr, rot_rear)
                p1 = cr + rot_rear.multVec(Vector(track_origin(mr)[0], 0, cradle_floor_z(mr)))
                self.track(p0, p1, a, f"tầng {name}")
                continue
            # sloped part: ends on the junction pipe with a hook facing the front
            g = s.op_geometry()
            mo = MOUNT_SPECS[s.op_hook]
            cb = Vector(s.x_op, y, g["zc"])
            self.mount(s.op_hook, cb, rot_rear)
            p1 = cb + rot_rear.multVec(Vector(track_origin(mo)[0], 0, cradle_floor_z(mo)))
            self.track(p0, p1, a, "tầng tiến (đoạn dốc)")
        if op:  # flat OP rails, from the junction pipe to the rear pipe
            g = s.op_geometry()
            mo = MOUNT_SPECS[s.op_hook]
            for y in s.op_rails_y():
                cb = Vector(s.x_op, y, g["zc"])
                self.mount(s.op_hook, cb, Rotation())
                for x in flat_inner:
                    self.mount(s.saddle, Vector(x, y, zc[x]), Rotation())
                f0 = cb + Vector(track_origin(mo)[0], 0, cradle_floor_z(mo))
                cr = Vector(x1, y, zc[x1])
                self.mount(r_code, cr, RZ180)
                f1 = cr + RZ180.multVec(Vector(track_origin(mr)[0], 0, cradle_floor_z(mr)))
                self.track(f0, f1, 0.0, "tầng tiến (đoạn phẳng OP)")
        return zc

    # ------------------------------------------------------------------ crates
    def op_crate(self):
        """One crate standing on the flat OP station, against the rear stopper."""
        s = self.s
        base = s.crate_obj.build()
        for k in range(s.lanes):
            yc = (s.ys[k] + s.ys[k + 1]) / 2.0
            sh = mj.tf(base, Placement(Vector(s.lp, yc, s.rt("feed", s.lp) + 0.3), Rotation()))
            sh.translate(Vector((s.lp - STOP_CLEAR) - sh.optimalBoundingBox().XMax, 0, 0))
            self.add(f"{s.crate}_op", f"{s.crate} (vị trí OP, đang bỏ hàng)", sh, s.crate_obj.color, "crate")

    def crates(self, level: str, n: int):
        s = self.s
        a = s.a * s.sgn(level)
        rot = rot_slope(a)
        base = s.crate_obj.build()
        low_front = level == "feed"
        gap = 2.0
        lift = 0.3  # keep the crate bottom off the roller tops (no coincident faces)
        for k in range(s.lanes):
            yc = (s.ys[k] + s.ys[k + 1]) / 2.0
            for i in range(n):
                # bottom centre along the roller-top line, then shift so the crate clears the stopper
                d = (i * (s.crate_obj.L + gap)) * (1 if low_front else -1)
                x_low = 0.0 if low_front else s.lp
                p = Vector(x_low, yc, s.rt(level, x_low))
                sh = mj.tf(base, Placement(p, rot))
                bb = sh.optimalBoundingBox()
                if low_front:
                    shift = STOP_CLEAR - bb.XMin
                else:
                    shift = (s.lp - STOP_CLEAR) - bb.XMax
                along = shift / math.cos(a) + d
                n_up = rot.multVec(Vector(0, 0, lift))
                sh.translate(rot.multVec(Vector(along, 0, 0)) + n_up)
                tag = "đầy" if level == "feed" else "rỗng"
                self.add(f"{s.crate}_{level}", f"{s.crate} ({tag}, {s.crate_kg:g} kg)" if level == "feed" else f"{s.crate} (rỗng)",
                         sh, s.crate_obj.color, "crate")

    # ------------------------------------------------------------------ frame
    def build(self) -> List[Dict]:
        s = self.s
        foot = acc_shape("AD-3012SS")
        capnut = acc_shape("CN-3010MS")
        topcap = mj.tf(pj_shape("PJ-110C"), Placement(Vector(), Rotation(Vector(1, 0, 0), 180)))
        for x in s.xs:
            for y in s.ys:
                self.pipe("cột", Vector(x, y, s.foot_z), Vector(x, y, s.post_top))
                self.add("AD_3012SS", "AD-3012SS", mj.tf(foot, Placement(Vector(x, y, 0), Rotation())), FOOT_COLOR, "foot")
                self.add("CN_3010MS", "CN-3010MS", mj.tf(capnut, Placement(Vector(x, y, s.foot_z - 2.0), Rotation())),
                         FOOT_COLOR, "foot")
                self.add("PJ_110C", "PJ-110C", mj.tf(topcap, Placement(Vector(x, y, s.post_top + 2.0), Rotation())),
                         CAP_COLOR, "cap")
                for c in ("AD-3012SS", "CN-3010MS", "PJ-110C"):
                    self.count(c)
        self.bottom_frame()
        self.zc = {"feed": self.level("feed"), "return": self.level("return")}
        if s.op_len > 0:
            self.crates("feed", s.crates_per_lane - 1)
            self.op_crate()
        else:
            self.crates("feed", s.crates_per_lane)
        self.crates("return", 1)
        self.drill_pipes()
        return self.comps


def _corner_set(need) -> Tuple[str, float]:
    """Set code and turn about Z (deg) whose horizontal arms point at the unit steps in `need`."""
    for code, arms in CORNER_SETS.items():
        if len(arms) != len(need):
            continue
        for deg in (0, 90, 180, 270):
            c, sn = round(math.cos(math.radians(deg))), round(math.sin(math.radians(deg)))
            if {(x * c - y * sn, x * sn + y * c) for x, y in arms} == need:
                return code, float(deg)
    raise ValueError(f"no corner set for arms {sorted(need)}")


def mount_fasteners(m) -> List[Tuple[str, int, str]]:
    """Fasteners for one Placon mount (BOM only: the PM hole layout is an assumption, see README).

    - clamp: M6 bolt + NU-0600 across the two clip legs (Ø6.5 holes), grip = gap + 2 t;
    - track: M6 bolt from below through the cradle floor / saddle top and the Placon floor rib
      (drilled Ø6.5), NU-0600 on the rib under the rollers; grip = t + PLACON_RIB_TOP.
    """
    if m.kind not in ("hook", "saddle"):
        return []
    clamp = mj.pad_bolt_code(m.gap + 2 * m.t)
    track = mj.pad_bolt_code(m.t + PLACON_RIB_TOP)
    return [(clamp, 1, "kẹp ống"), ("NU-0600", 1, "kẹp ống"),
            (track, 1, "bắt máng Placon"), ("NU-0600", 1, "bắt máng Placon")]


def _nut_m4() -> Part.Shape:
    """ISO 4032 M4 hex nut (AF 7, h 3.2), seating face at Z = 0, body along +Z."""
    r = 7.0 / math.sqrt(3.0)
    pts = [Vector(r * math.cos(math.radians(30 + 60 * k)), r * math.sin(math.radians(30 + 60 * k)), 0)
           for k in range(7)]
    hexa = Part.Face(Part.makePolygon(pts)).extrude(Vector(0, 0, 3.2))
    return hexa.cut(Part.makeCylinder(2.0, 5.0, Vector(0, 0, -1)))


def acc_shape(code: str) -> Part.Shape:
    a = next(x for x in acc.ACC if x.code == code)
    return a.build()


def pj_shape(code: str) -> Part.Shape:
    a = next(x for x in pj.PJ if x.code == code)
    return a.build()
