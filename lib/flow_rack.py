"""Two-level lean-pipe flow rack (FIFO): top level feeds full crates forward,
bottom level returns empty crates to the back.

Built only from parts already in this library: Ø28 lean pipe, HJ-1 / HJ-4 joints,
PL-401 Placon on PM-4010A / B (hooks) and PM-4010E (middle saddle), AD-3012SS
leveling feet with CN-3010MS cap nuts, PJ-110C top caps, H150 crates.

Frame (world):
  - X along the lanes, X = 0 is the front (picking side) post axis, X = LP the rear.
  - Y across the rack, centred; posts on a 3 x (lanes + 1) grid (X: 0, LP/2, LP; Y: one line per lane side).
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
ARMS = {"HJ-1": (0.0,), "HJ-4": (0.0, 180.0)}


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
    stop_above_rt: float = 60.0  # stopper pipe centre above the roller top at the low end
    bottom_beam_z: float = 150.0
    pipe_wall: float = 1.0  # LP-1100
    track: str = "PL-401F_WM"
    hook_low: str = "PM-4010B"
    hook_high: str = "PM-4010A"
    saddle: str = "PM-4010E"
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
    def xs(self) -> List[float]:
        return [0.0, self.lp / 2.0, self.lp]

    @property
    def a(self) -> float:
        return math.radians(self.slope_deg)

    def rt(self, level: str, x: float) -> float:
        """Roller top height at X (feed rises to the rear, return falls to the rear)."""
        if level == "feed":
            return self.feed_front_rt + x * math.tan(self.a)
        return self.return_front_rt - x * math.tan(self.a)

    def sgn(self, level: str) -> float:
        return 1.0 if level == "feed" else -1.0

    def guide_z(self, level: str) -> float:
        """Horizontal guide pipe height: inside the crate side band along the whole lane."""
        lo = max(self.rt(level, 0), self.rt(level, self.lp))
        hi = min(self.rt(level, 0), self.rt(level, self.lp)) + self.crate_obj.H
        return round((lo + hi) / 2.0)

    @property
    def post_top(self) -> float:
        return self.guide_z("feed") + mj.R_O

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

    # ------------------------------------------------------------------ helpers
    def add(self, name, label, shape, color, group):
        self.comps.append({"name": f"{name}_{len(self.comps) + 1:03d}", "label": label, "shape": shape,
                           "color": color, "group": group})

    def count(self, code, n=1):
        self.counts[code] = self.counts.get(code, 0) + n

    def _pins(self, code: str, flip: bool):
        """Arm hole cylinders and M4 through bolts of a joint set, in the set frame.
        Head on -Y (or +Y when flip), shank across the arm along Y."""
        r, ro, L = PIN_D / 2.0, mj.R_O, 4 * mj.R_O
        sg = -1.0 if not flip else 1.0
        rot = mj.ROT_Z_TO_Y if not flip else Rotation(Vector(1, 0, 0), 90)
        holes, bolts, nuts = [], [], []
        for a in ARMS[code]:
            c = Rotation(Vector(0, 1, 0), -a).multVec(Vector(PIN_ARM_X, 0, 0))
            holes.append(Part.makeCylinder(r, L, c + Vector(0, -L / 2, 0), Vector(0, 1, 0)))
            bolts.append(Placement(c + Vector(0, sg * ro, 0), rot))
            nuts.append(Placement(c + Vector(0, -sg * ro, 0), rot))
        return holes, bolts, nuts

    def joint(self, code: str, post: Tuple[float, float], z: float, arm_deg: float):
        """HJ set with its collar on a post (axis Z) and arm(s) pointing at arm_deg in XY,
        with an M4 through bolt in each arm hole."""
        rot = Rotation(Vector(0, 0, 1), arm_deg)
        # bolt head towards the inside of the rack (it is lower than nut + thread end)
        head = rot.multVec(Vector(0, -1, 0))
        inside = Vector(self.s.lp / 2.0 - post[0], -post[1], 0)
        flip = head.dot(inside) < 0
        key = (code, flip)
        if key not in self._sets:
            holes, bolts, nuts = self._pins(code, flip)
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

    def beam_x(self, tag, y, z):
        """Pipes along X on line y at height z: HJ-1 at the ends, HJ-4 at the middle post."""
        x0, xm, x1 = self.s.xs
        self.joint("HJ-1", (x0, y), z, 0)
        self.joint("HJ-4", (xm, y), z, 0)
        self.joint("HJ-1", (x1, y), z, 180)
        self.pipe(tag, Vector(x0 + STOP, y, z), Vector(xm - STOP, y, z))
        self.pipe(tag, Vector(xm + STOP, y, z), Vector(x1 - STOP, y, z))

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
    def level(self, level: str):
        s = self.s
        a = s.a * s.sgn(level)
        rot = rot_slope(a)
        spec_t = STEEL_SPECS[s.track]
        low_front = level == "feed"
        hooks = {"front": s.hook_low if low_front else s.hook_high,
                 "rear": s.hook_high if low_front else s.hook_low}
        h_hook = cradle_floor_z(MOUNT_SPECS[hooks["front"]]) + spec_t.top_h
        h_sad = cradle_floor_z(MOUNT_SPECS[s.saddle]) + spec_t.top_h
        x0, xm, x1 = s.xs
        zc = {"front": s.rt(level, x0) - h_hook / math.cos(a),
              "mid": s.rt(level, xm) - h_sad / math.cos(a),
              "rear": s.rt(level, x1) - h_hook / math.cos(a)}
        name = "tiến" if level == "feed" else "hồi"
        self.beam_y(f"thanh đỡ Placon tầng {name} trước", x0, zc["front"])
        self.beam_y(f"thanh đỡ Placon tầng {name} giữa", xm, zc["mid"])
        self.beam_y(f"thanh đỡ Placon tầng {name} sau", x1, zc["rear"])
        # stopper at the low end, horizontal guides on every post line
        low_x = x0 if low_front else x1
        self.beam_y(f"thanh chặn tầng {name}", low_x, s.rt(level, low_x) + s.stop_above_rt)
        gz = s.guide_z(level)
        for y in s.ys:
            self.beam_x(f"thanh dẫn hướng tầng {name}", y, gz)
        # Placon tracks + mounts
        mf, mr, ms = (MOUNT_SPECS[hooks["front"]], MOUNT_SPECS[hooks["rear"]], MOUNT_SPECS[s.saddle])
        shapes = {c: make_mount(MOUNT_SPECS[c]) for c in {mf.code, mr.code, ms.code}}
        rot_rear = rot.multiply(RZ180)
        for y in s.rails_y():
            cf = Vector(x0, y, zc["front"])
            cr = Vector(x1, y, zc["rear"])
            cm = Vector(xm, y, zc["mid"])
            for code, c, r in ((mf.code, cf, rot), (mr.code, cr, rot_rear), (ms.code, cm, rot)):
                self.add(code.replace("-", "_"), code, mj.tf(shapes[code], Placement(c, r)), MOUNT_COLOR, "mount")
                self.count(code)
            ox, oz = track_origin(mf)[0], cradle_floor_z(mf)
            p0 = cf + rot.multVec(Vector(ox, 0, oz))
            p1 = cr + rot_rear.multVec(Vector(track_origin(mr)[0], 0, cradle_floor_z(mr)))
            length = round((p1 - p0).Length - 0.2, 1)
            p0 = p0 + rot.multVec(Vector(0.1, 0, 0))
            for c in build_placon(spec_t, length):
                self.add(f"{s.track}_{c['name']}".replace("-", "_"), c["label"].replace(spec_t.code, f"{spec_t.code} L={length:g}"),
                         mj.tf(c["shape"], Placement(p0, rot)), c["color"], "track")
            self.cut_list.append((f"Placon {s.track} tầng {name}", length))
            self.count(s.track)
        return zc

    # ------------------------------------------------------------------ crates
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
                    shift = (R + gap) - bb.XMin
                else:
                    shift = (s.lp - R - gap) - bb.XMax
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
        for y in s.ys:
            self.beam_x("thanh giằng dưới", y, s.bottom_beam_z)
        self.zc = {"feed": self.level("feed"), "return": self.level("return")}
        self.crates("feed", s.crates_per_lane)
        self.crates("return", 1)
        self.drill_pipes()
        return self.comps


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
