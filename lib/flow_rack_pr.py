"""Flow rack FR-2200-1L rebuilt from the purchase request list only (PR 20260822 "Vật tư sản xuất").

Same process as lib/flow_rack.py (top level: flat OP station at the rear, sloped run to the oil
pump stop at the front; bottom level returns the empty crates to the rear), same heights, slope,
crate, stoppers and guide height. What changes, because only these items are available:

  - pipe: Vimetco VMC-SUS-D2808, stainless SUS201 Ø28 x 0.8 (instead of LP-1100);
  - T joints at the side posts: VMC-HJ-1W, bought outside the list. The HJ-10W of the list is a
    swivel / sliding joint (collar on a PJ-140A bushing): it slips down a post even when tightened;
  - no PM-4010E middle saddle: the rails span front post -> junction (1.49 m) in one piece,
    hooked at both ends; the return rails are split in two on the junction pipe with two single
    PM-4010A hooks (outer pair ±140 at the front, inner pair ±90 at the rear), like the OP
    junction of the feed level. Mid-span support (mid_support): a post line in the middle of every
    span longer than mid_support_over, with a cross pipe right under the Placon underside of each
    level (the rail rests on it). Those posts end in VMC-HJ-90W elbows carrying the feed support
    pipe, so the feed guides run over them in one piece; the return guides are split on them;
  - no HJ-12: every guide span has its own HJ-7 at both ends. Where two spans meet on one post
    the two HJ-7 collars are stacked: the span offsets alternate guide_above_rt ± guide_split / 2;
  - stops: the low ends (oil pump end of the feed level, rear of the OP station, rear of the
    return level) hang in PM-4010BR: the Ø28 pipe they hang from stands 25 mm above the rollers and
    is the stopper, so no separate stopper beams. Guide offsets 87 / 48 (>= 36 above that pipe);
  - feet: VMC-LFM-60-12-100S on VMC-BS-2808S-M12 inserts; post tops: VMC-EC-D28 plugs.
"""

import math
from dataclasses import dataclass
from typing import Dict, List, Tuple

from FreeCAD import Placement, Rotation, Vector
import Part

import FreeCAD

from lib import flow_rack as fr
from lib import metal_joints as mj
from lib.accessories import ACC_BY_CODE, LFM60_PIPE_Z
from lib.placon import STEEL_SPECS
from lib.placon_mounts import MOUNT_SPECS, cradle_floor_z, track_origin

STAINLESS = (0.80, 0.81, 0.83)
FOOT_COLOR = (0.70, 0.71, 0.73)
PLUG_COLOR = (0.15, 0.15, 0.16)
PIPE_CODE = "VMC-SUS-D2808"
TEE = "HJ-1"  # VMC-HJ-1W: clamps the pipe itself. Not HJ-10: its collar turns and slides on a bushing
FOOT = "VMC-LFM-60-12-100S"
INSERT = "VMC-BS-2808S-M12"
PLUG = "VMC-EC-D28"
ELBOW = "VMC-HJ-90W"  # 90° elbow: post top + beam end
ELBOW_ARM = 65.0  # arm end from the elbow corner (W81.5 = 65 + R_O)
fr.ARMS.setdefault(ELBOW, (((1.0, 0.0, 0.0), (0.0, 1.0, 0.0)), ((0.0, 0.0, 1.0), (0.0, 1.0, 0.0))))
COLLAR_GAP = 36.0  # min. distance between two HJ-7 collars (H-5, 33 high) stacked on one post
GUIDE_SPLIT = 39.0  # span offsets 48 / 87 above the roller top: >= COLLAR_GAP + slope over 70 mm where two spans meet


@dataclass
class FlowRackPRSpec(fr.FlowRackSpec):
    pipe_wall: float = 0.8
    max_span: float = 1500.0  # no middle saddle in the list: only the post lines the process needs
    saddle: str = ""
    foot_z: float = LFM60_PIPE_Z
    guide_split: float = GUIDE_SPLIT  # guide offsets alternate ± guide_split / 2 span by span
    guide_above_rt: float = 67.5
    rear_elbow: bool = False  # rear posts end in VMC-HJ-90W elbows carrying a separate OP stopper
    stop_mount: str = "PM-4010BR"  # low rail ends: the pipe above the rollers is the stopper ("" = hooks + stopper beams)
    mid_support: bool = True  # post line + pipe under the rails in the middle of long spans
    side_tie: bool = True  # long spans without mid posts: a pipe along X on each side between the two levels
    mid_support_over: float = 1000.0
    mid_gap: float = 0.2  # rail underside above the support pipe

    @property
    def code(self) -> str:
        return f"FR-{self.length:g}-{self.lanes}L-PR"

    # ------------------------------------------------------------ post lines
    @property
    def rail_lines(self) -> List[float]:
        """Post lines carrying the hook pipes (rail ends)."""
        return fr.FlowRackSpec.xs.fget(self)

    @property
    def mid_lines(self) -> List[float]:
        if not self.mid_support:
            return []
        xl = self.rail_lines
        return [(x0 + x1) / 2.0 for x0, x1 in zip(xl[:-1], xl[1:]) if x1 - x0 > self.mid_support_over]

    @property
    def xs(self) -> List[float]:  # every post line (bottom frame, posts, feet)
        return sorted(self.rail_lines + self.mid_lines)

    def is_mid(self, x: float) -> bool:
        return any(abs(x - m) < 1e-6 for m in self.mid_lines)

    def mid_z(self, level: str, x: float) -> float:
        """Axis of the support pipe under the Placon underside at x."""
        a = self.span_angle(level, x)
        return self.rt(level, x) - (STEEL_SPECS[self.track].top_h + self.mid_gap + mj.R_O) / math.cos(a)

    def tie_spans(self) -> List[Tuple[float, float]]:
        if not self.side_tie or self.mid_support:
            return []
        xl = self.rail_lines
        return [(x0, x1) for x0, x1 in zip(xl[:-1], xl[1:]) if x1 - x0 > self.mid_support_over]

    def occupied(self, x: float) -> List[Tuple[float, float]]:
        """Collar bands on post line x: HJ-7 guide collars (±16.5), rail pipe collars (±18.5, room for HJ-10 too)."""
        out = [(z - mj.R_O, z + mj.R_O) for lv in ("feed", "return") for z in self.collars(lv, x)]
        half = mj.R_BUSH + mj.T
        if not self.is_mid(x):
            out += [(z - half, z + half) for z in (self.hook_z("feed", x), self.hook_z("return", x))]
        return sorted(out)

    def tie_z(self, x0: float, x1: float) -> float:
        """Side tie height: middle of the widest free band on both posts between the two levels."""
        half = mj.R_BUSH + mj.T
        bands = self.occupied(x0) + self.occupied(x1)
        lo = max(b for a, b in bands if b < self.rt("feed", x0) - 60.0)  # top of the return level items
        hi = min(a for a, b in bands if a > lo)
        if hi - lo < 2 * half + 4.0:
            raise ValueError(f"no room for a side tie between {lo:.0f} and {hi:.0f}")
        return (lo + hi) / 2.0

    def elbow_top(self, x: float) -> bool:
        """Posts of line x end in a VMC-HJ-90W elbow (no plug)."""
        return self.is_mid(x) or (self.elbow_rear and abs(x - self.lp) < 1e-6)

    # ------------------------------------------------------------ spans / guides
    def spans(self, level: str) -> List[Tuple[float, float, float]]:
        """Rail spans (hook to hook)."""
        xs = self.rail_lines
        return [(x0, x1, self.span_angle(level, x0)) for x0, x1 in zip(xs[:-1], xs[1:])]

    def guide_lines(self, level: str) -> List[float]:
        """Feed guides pass over the mid posts (elbow below them), return guides are split there."""
        return self.rail_lines if level == "feed" else self.xs

    def guide_span_list(self, level: str) -> List[Tuple[float, float, float]]:
        xs = self.guide_lines(level)
        return [(x0, x1, self.span_angle(level, x0)) for x0, x1 in zip(xs[:-1], xs[1:])]

    def span_offset(self, k: int, n: int) -> float:
        """Offsets alternate ± guide_split / 2, the last span (rear) on the low side."""
        if n == 1:
            return self.guide_above_rt
        return self.guide_above_rt + (self.guide_split / 2.0) * (1 if (n - 1 - k) % 2 == 1 else -1)

    def guide_spans(self, level: str) -> List[Tuple[float, float, float, float, float]]:
        """(x0, x1, angle, pivot z at x0 + p, pivot z at x1 - p) of each guide span: one pipe
        between the H-6 arms of two HJ-7, parallel to the roller line, span_offset above it."""
        p = fr.HINGE_PIVOT
        sp = self.guide_span_list(level)
        out = []
        for k, (x0, x1, a) in enumerate(sp):
            off = self.span_offset(k, len(sp))
            out.append((x0, x1, a, self.rt(level, x0 + p) + off, self.rt(level, x1 - p) + off))
        return out

    def guide_offsets(self, level: str) -> Tuple[float, float]:
        n = len(self.guide_span_list(level))
        offs = [self.span_offset(k, n) for k in range(n)]
        return min(offs), max(offs)

    def collars(self, level: str, x: float) -> List[float]:
        """HJ-7 collar heights on post line x."""
        out = []
        for x0, x1, a, z0, z1 in self.guide_spans(level):
            if abs(x0 - x) < 1e-6:
                out.append(z0)
            if abs(x1 - x) < 1e-6:
                out.append(z1)
        return out

    # ------------------------------------------------------------ rail ends / stops
    def end_mount(self, level: str, x: float) -> str:
        """Mount at rail line x of a level: PM-4010BR at the low ends (stops), hooks elsewhere."""
        if self.stop_mount:
            if level == "feed" and (abs(x) < 1e-6 or (self.op_len > 0 and abs(x - self.lp) < 1e-6)):
                return self.stop_mount
            if level == "return" and abs(x - self.lp) < 1e-6:
                return self.stop_mount
        return self.hook_low

    def hook_z(self, level: str, x: float) -> float:
        """Axis of the pipe carrying the rail ends at rail line x."""
        a = self.span_angle(level, x - 1.0 if x > 1e-6 else 0.0)  # span ending at x
        m = MOUNT_SPECS[self.end_mount(level, x)]
        return self.rt(level, x) - (cradle_floor_z(m) + STEEL_SPECS[self.track].top_h) / math.cos(a)

    def stop_top_above(self, level: str, x: float) -> float:
        return self.hook_z(level, x) + fr.R - self.rt(level, x)

    def stop_z(self, level: str) -> float:
        x = 0.0 if level == "feed" else self.lp
        if self.stop_mount:
            return self.hook_z(level, x)
        return max(self.rt(level, x) + self.stop_above_rt, max(self.collars(level, x)) + 2 * mj.R_O + 3.0)

    @property
    def elbow_rear(self) -> bool:
        return self.rear_elbow and self.op_len > 0

    @property
    def op_stop_z(self) -> float:
        """Rear (OP) stopper: above the top guide collar; with the elbow, the elbow's down arm
        (65 mm) must clear that collar too."""
        if self.stop_mount:
            return self.hook_z("feed", self.lp)
        top = max(self.collars("feed", self.lp)) + mj.R_O
        need = top + (ELBOW_ARM if self.elbow_rear else mj.R_O) + 3.0
        return max(self.rt("feed", self.lp) + self.stop_above_rt, need)

    def post_top_at(self, x: float) -> float:
        """Pipe end of the posts on line x (inside the elbow arm on the rear line)."""
        if self.elbow_rear and abs(x - self.lp) < 1e-6:
            return self.op_stop_z - fr.STOP
        if self.is_mid(x):
            return self.mid_z("feed", x) - fr.STOP
        tops = [z + mj.R_O for z in self.collars("feed", x)]
        if self.stop_mount:
            return max(tops) + 3.0
        if abs(x) < 1e-6:
            tops.append(self.stop_z("feed") + mj.R_BUSH + mj.T)
        if abs(x - self.lp) < 1e-6 and self.op_len > 0:
            tops.append(self.op_stop_z + mj.R_BUSH + mj.T)
        return max(tops) + 3.0

    @property
    def post_top(self) -> float:
        """Overall height (elbow corner top on the rear line)."""
        tops = [self.post_top_at(x) for x in self.xs]
        tops += [self.mid_z("feed", x) + mj.R_O for x in self.mid_lines]
        if self.elbow_rear:
            tops.append(self.op_stop_z + mj.R_O)
        return max(tops)

    def check_collars(self):
        """Every pair of collars on one post at least COLLAR_GAP apart (mid support collars included)."""
        bad = []
        for x in self.xs:
            zs = self.collars("feed", x) + self.collars("return", x)
            if not self.is_mid(x):
                zs += [self.hook_z("feed", x), self.hook_z("return", x)]
            if self.is_mid(x):
                zs.append(self.mid_z("return", x))
                if max(zs) + mj.R_O + 3.0 > self.mid_z("feed", x) - ELBOW_ARM:
                    bad.append((x, max(zs), self.mid_z("feed", x)))
                guide = min(z0 for x0, x1, a, z0, z1 in self.guide_spans("feed") if x0 < x < x1)
                if self.mid_z("feed", x) + mj.R_O + 3.0 > guide - fr.R:
                    bad.append((x, self.mid_z("feed", x), guide))
            zs = sorted(zs)
            for a, b in zip(zs[:-1], zs[1:]):
                if b - a < COLLAR_GAP - 1e-6:
                    bad.append((x, a, b))
        return bad


class RackBuilderPR(fr.RackBuilder):
    def pipe(self, tag, p0: Vector, p1: Vector):
        sh = fr._pipe(p0, p1, self.s.pipe_wall)
        L = (p1 - p0).Length
        self.cut_list.append((tag, round(L, 1)))
        self.add("Pipe", f"{PIPE_CODE} Ø28x0.8 L={L:.0f} ({tag})", sh, STAINLESS, "pipe")

    def joint(self, code: str, post, z: float, arm_deg: float):
        """As RackBuilder.joint; a PJ-140A bushing (HJ-10) stays with its joint (no count)."""
        n0 = len(self.comps)
        super().joint(code, post, z, arm_deg)
        for c in self.comps[n0:]:
            if c["label"].startswith("PJ-140A"):
                c["group"] = "joint"
        for key in [k for k in self.counts if k.startswith("PJ-140A")]:
            del self.counts[key]

    def joint_at(self, code: str, pl: Placement, inside: Vector):
        """Joint set at any placement, M4 through bolts in its arm holes (heads towards `inside`)."""
        rot = pl.Rotation
        flips = tuple(rot.multVec(Vector(*u) * -1.0).dot(inside) < 0 for _, u in fr.ARMS[code])
        key = (code, flips)
        if key not in self._sets:
            holes, bolts, nuts = self._pins(code, flips)
            comps = []
            for c in mj.build_set(code):
                c = dict(c)
                if c["group"] == "joint":
                    c["shape"] = c["shape"].cut(holes)
                comps.append(c)
            bolt, nut = fr.make_socket_screw(4.0, fr.PIN_LEN), fr._nut_m4()
            comps += [{"label": fr.PIN_CODE, "group": "fastener", "color": mj.BOLT_COLOR, "shape": mj.tf(bolt, b)}
                      for b in bolts]
            comps += [{"label": fr.NUT_CODE, "group": "fastener", "color": mj.NUT_COLOR, "shape": mj.tf(nut, n)}
                      for n in nuts]
            self._sets[key] = (comps, holes)
        comps, holes = self._sets[key]
        for c in comps:
            grp = "fastener" if c["group"] == "fastener" else "joint"
            self.add(c["label"].split(" ")[0].replace("-", "_"), c["label"], mj.tf(c["shape"], pl), c["color"], grp)
            if grp == "fastener":
                self.count(c["label"])
        self.drills += [mj.tf(h, pl) for h in holes]
        self.count(code)

    def elbow_beam(self, tag, x, z):
        """Beam along Y between two post tops, VMC-HJ-90W elbows (down arm on the post)."""
        ys = self.s.ys
        if len(ys) != 2:
            raise ValueError("elbow top beam needs exactly 2 posts across")
        for y, sy in ((ys[0], 1.0), (ys[1], -1.0)):
            pl = Placement(Vector(x, y, z), rot_cols(Vector(0, sy, 0), Vector(0, 0, -1)))
            self.joint_at(ELBOW, pl, Vector(self.s.lp / 2.0 - x, 0, 0))
        self.pipe(tag, Vector(x, ys[0] + fr.STOP, z), Vector(x, ys[1] - fr.STOP, z))

    def beam_y(self, tag, x, z):
        ys = self.s.ys
        for k, y in enumerate(ys):
            if k == 0:
                self.joint(TEE, (x, y), z, 90)
            elif k == len(ys) - 1:
                self.joint(TEE, (x, y), z, -90)
            else:
                self.joint("HJ-4", (x, y), z, 90)
        for y0, y1 in zip(ys[:-1], ys[1:]):
            self.pipe(tag, Vector(x, y0 + fr.STOP, z), Vector(x, y1 - fr.STOP, z))

    def guides(self, level: str, name: str):
        p, st = fr.HINGE_PIVOT, fr.HINGE_STOP
        for y in self.s.ys:
            for x0, x1, a, z0, z1 in self.s.guide_spans(level):
                ad = math.degrees(a)
                self.hinge("HJ-7", (x0, y), z0, (ad,), 0.0)
                self.hinge("HJ-7", (x1, y), z1, (-ad,), 180.0)
                d = Vector(math.cos(a), 0, math.sin(a))
                q0 = Vector(x0 + p, y, z0) + d * st
                q1 = Vector(x1 - p, y, z1) - d * st
                self.pipe(f"thanh dẫn hướng tầng {name}", q0, q1)

    def _rails(self, offset: float) -> List[float]:
        out = []
        for k in range(self.s.lanes):
            yc = (self.s.ys[k] + self.s.ys[k + 1]) / 2.0
            out += [yc - offset, yc + offset]
        return out

    def level(self, level: str):
        """Placon on single PM-4010A hooks only: one rail pair per span, hooks at both ends.
        Consecutive spans alternate the outer (rail_offset) and inner (op_rail_offset) pair so
        two hooks share one junction pipe."""
        s = self.s
        feed = level == "feed"
        name = "tiến" if feed else "hồi"
        spans = s.spans(level)
        xs = s.rail_lines
        zc: Dict[float, float] = {x: s.hook_z(level, x) for x in xs}
        for x in xs:
            pos = "trước" if x == xs[0] else ("sau" if x == xs[-1] else ("nối OP" if feed and s.op_len > 0 else "nối 2 đoạn ray"))
            stop = " + chặn (PM-4010BR)" if s.end_mount(level, x) == s.stop_mount else ""
            self.beam_y(f"thanh đỡ Placon tầng {name} {pos}{stop}", x, zc[x])
        for x in s.mid_lines:  # rail rests on a pipe in the middle of the span
            tag = f"thanh đỡ giữa nhịp tầng {name}"
            if feed:
                self.elbow_beam(tag + " (đỉnh cột, HJ-90)", x, s.mid_z(level, x))
            else:
                self.beam_y(tag, x, s.mid_z(level, x))
        if s.stop_mount:
            pass  # the PM-4010BR pipes are the stops
        elif feed:
            self.beam_y("thanh chặn tầng tiến (vị trí bơm dầu)", xs[0], s.stop_z(level))
            if s.elbow_rear:
                self.elbow_beam("thanh chặn sau vị trí OP (đỉnh cột, HJ-90)", xs[-1], s.op_stop_z)
            elif s.op_len > 0:
                self.beam_y("thanh chặn sau vị trí OP", xs[-1], s.op_stop_z)
        else:
            self.beam_y("thanh chặn tầng hồi", xs[-1], s.stop_z(level))
        self.guides(level, name)
        for k, (x0, x1, a) in enumerate(spans):
            rot = fr.rot_slope(a)
            rot_rear = rot.multiply(fr.RZ180)
            off = s.rail_offset if k % 2 == 0 else s.op_rail_offset
            if feed and s.op_len > 0 and abs(a) < 1e-9:
                tag = "tầng tiến (đoạn phẳng OP)"
            elif feed:
                tag = "tầng tiến (đoạn dốc)"
            else:
                tag = f"tầng hồi (đoạn {k + 1})"
            m0, m1 = s.end_mount(level, x0), s.end_mount(level, x1)
            o0 = Vector(track_origin(MOUNT_SPECS[m0])[0], 0, cradle_floor_z(MOUNT_SPECS[m0]))
            o1 = Vector(track_origin(MOUNT_SPECS[m1])[0], 0, cradle_floor_z(MOUNT_SPECS[m1]))
            for y in self._rails(off):
                c0, c1 = Vector(x0, y, zc[x0]), Vector(x1, y, zc[x1])
                self.mount(m0, c0, rot)
                self.mount(m1, c1, rot_rear)
                p0 = c0 + rot.multVec(o0)
                p1 = c1 + rot_rear.multVec(o1)
                self.track(p0, p1, a, tag)
        return zc

    def build(self) -> List[Dict]:
        s = self.s
        foot = ACC_BY_CODE[FOOT].build()
        insert = ACC_BY_CODE[INSERT].build()
        plug = mj.tf(ACC_BY_CODE[PLUG].build(), Placement(Vector(), Rotation(Vector(1, 0, 0), 180)))
        for x in s.xs:
            for y in s.ys:
                top = s.post_top_at(x)
                self.pipe("cột", Vector(x, y, s.foot_z), Vector(x, y, top))
                self.add("LFM60", FOOT, mj.tf(foot, Placement(Vector(x, y, 0), Rotation())), FOOT_COLOR, "foot")
                self.add("BS2808S", INSERT, mj.tf(insert, Placement(Vector(x, y, s.foot_z - 1.5), Rotation())),
                         FOOT_COLOR, "foot")
                for c in (FOOT, INSERT):
                    self.count(c)
                if s.elbow_top(x):
                    continue  # post end inside the elbow
                self.add("EC_D28", PLUG, mj.tf(plug, Placement(Vector(x, y, top + 3.0), Rotation())),
                         PLUG_COLOR, "cap")
                self.count(PLUG)
        self.bottom_frame()
        for x0, x1 in s.tie_spans():  # side ties along X between the two levels
            z = s.tie_z(x0, x1)
            for y in s.ys:
                self.joint(TEE, (x0, y), z, 0.0)
                self.joint(TEE, (x1, y), z, 180.0)
                self.pipe("thanh giằng dọc giữa 2 tầng", Vector(x0 + fr.STOP, y, z), Vector(x1 - fr.STOP, y, z))
        self.zc = {"feed": self.level("feed"), "return": self.level("return")}
        if s.op_len > 0:
            self.crates("feed", s.crates_per_lane - 1)
            self.op_crate()
        else:
            self.crates("feed", s.crates_per_lane)
        self.crates("return", 1)
        self.drill_pipes()
        return self.comps


def rot_cols(x: Vector, z: Vector) -> Rotation:
    """Rotation mapping local X -> x and local Z -> z (orthonormal)."""
    y = z.cross(x)
    m = FreeCAD.Matrix(x.x, y.x, z.x, 0, x.y, y.y, z.y, 0, x.z, y.z, z.z, 0, 0, 0, 0, 1)
    return Rotation(m)
