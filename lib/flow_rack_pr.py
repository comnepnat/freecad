"""Flow rack FR-2200-1L rebuilt from the purchase request list only (PR 20260822 "Vật tư sản xuất").

Same process as lib/flow_rack.py (top level: flat OP station at the rear, sloped run to the oil
pump stop at the front; bottom level returns the empty crates to the rear), same heights, slope,
crate, stoppers and guide height. What changes, because only these items are available:

  - pipe: Vimetco VMC-SUS-D2808, stainless SUS201 Ø28 x 0.8 (instead of LP-1100);
  - T joints at the side posts: VMC-HJ-10W (collar on a PJ-140A bushing) instead of HJ-1;
  - no PM-4010E middle saddle: the 743.5 post line is dropped, the sloped feed rails span
    front post -> OP junction (1.49 m) on hooks only, and the return rails are split in two on the
    junction pipe with two single PM-4010A hooks (outer pair ±140 at the front, inner pair ±90 at
    the rear), like the OP junction of the feed level;
  - no HJ-12: every guide span has its own HJ-7 at both ends. Where two spans meet on one post
    the two HJ-7 collars are stacked: the span offsets alternate guide_above_rt ± guide_split / 2;
  - feet: VMC-LFM-60-12-100S on VMC-BS-2808S-M12 inserts; post tops: VMC-EC-D28 plugs.
"""

import math
from dataclasses import dataclass
from typing import Dict, List, Tuple

from FreeCAD import Placement, Rotation, Vector
import Part

from lib import flow_rack as fr
from lib import metal_joints as mj
from lib.accessories import ACC_BY_CODE, LFM60_PIPE_Z
from lib.placon import STEEL_SPECS
from lib.placon_mounts import MOUNT_SPECS, cradle_floor_z, track_origin

STAINLESS = (0.80, 0.81, 0.83)
FOOT_COLOR = (0.70, 0.71, 0.73)
PLUG_COLOR = (0.15, 0.15, 0.16)
PIPE_CODE = "VMC-SUS-D2808"
TEE = "HJ-10"  # VMC-HJ-10W
FOOT = "VMC-LFM-60-12-100S"
INSERT = "VMC-BS-2808S-M12"
PLUG = "VMC-EC-D28"
# HJ-10 = H-10 collar + 1 arm, same through-bolt hole as HJ-1 on its arm
fr.ARMS.setdefault(TEE, fr.ARMS["HJ-1"])
COLLAR_GAP = 36.0  # min. distance between two HJ-7 collars (H-5, 33 high) stacked on one post
GUIDE_SPLIT = 40.0  # span offsets 40 / 80 above the roller top: >= COLLAR_GAP where two spans meet


@dataclass
class FlowRackPRSpec(fr.FlowRackSpec):
    pipe_wall: float = 0.8
    max_span: float = 1500.0  # no middle saddle in the list: only the post lines the process needs
    saddle: str = ""
    foot_z: float = LFM60_PIPE_Z
    guide_split: float = GUIDE_SPLIT  # guide offsets alternate ± guide_split / 2 span by span

    @property
    def code(self) -> str:
        return f"FR-{self.length:g}-{self.lanes}L-PR"

    # ------------------------------------------------------------ spans / guides
    def spans(self, level: str) -> List[Tuple[float, float, float]]:
        xs = self.xs
        return [(x0, x1, self.span_angle(level, x0)) for x0, x1 in zip(xs[:-1], xs[1:])]

    def span_offset(self, k: int, n: int) -> float:
        if n == 1:
            return self.guide_above_rt
        return self.guide_above_rt + (self.guide_split / 2.0) * (-1 if k % 2 == 0 else 1)

    def guide_spans(self, level: str) -> List[Tuple[float, float, float, float, float]]:
        """(x0, x1, angle, pivot z at x0 + p, pivot z at x1 - p) of each guide span: one pipe
        between the H-6 arms of two HJ-7, parallel to the roller line, span_offset above it."""
        p = fr.HINGE_PIVOT
        sp = self.spans(level)
        out = []
        for k, (x0, x1, a) in enumerate(sp):
            off = self.span_offset(k, len(sp))
            out.append((x0, x1, a, self.rt(level, x0 + p) + off, self.rt(level, x1 - p) + off))
        return out

    def guide_offsets(self, level: str) -> Tuple[float, float]:
        offs = [self.span_offset(k, len(self.spans(level))) for k in range(len(self.spans(level)))]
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

    def stop_z(self, level: str) -> float:
        x = 0.0 if level == "feed" else self.lp
        return max(self.rt(level, x) + self.stop_above_rt, max(self.collars(level, x)) + 2 * mj.R_O + 3.0)

    @property
    def op_stop_z(self) -> float:
        return max(self.rt("feed", self.lp) + self.stop_above_rt, max(self.collars("feed", self.lp)) + 2 * mj.R_O + 3.0)

    @property
    def post_top(self) -> float:
        tops = [self.stop_z("feed")] + [z for x in self.xs for z in self.collars("feed", x)]
        if self.op_len > 0:
            tops.append(self.op_stop_z)
        return max(tops) + mj.R_O

    def check_collars(self):
        """Every pair of collars on one post at least COLLAR_GAP apart (support beams included)."""
        bad = []
        for x in self.xs:
            zs = sorted(self.collars("feed", x) + self.collars("return", x))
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
        """As RackBuilder.joint; the PJ-140A bushing of HJ-10 stays with the joint (no count)."""
        n0 = len(self.comps)
        super().joint(code, post, z, arm_deg)
        for c in self.comps[n0:]:
            if c["label"].startswith("PJ-140A"):
                c["group"] = "joint"
        for key in [k for k in self.counts if k.startswith("PJ-140A")]:
            del self.counts[key]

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
        code = s.hook_low
        m = MOUNT_SPECS[code]
        h = cradle_floor_z(m) + STEEL_SPECS[s.track].top_h
        ox, oz = track_origin(m)
        spans = s.spans(level)
        zc: Dict[float, float] = {}
        for x0, x1, a in spans:  # hook pipe below the roller line (both ends of every span)
            for x in (x0, x1):
                zc.setdefault(x, s.rt(level, x) - h / math.cos(a))
        xs = s.xs
        for x in xs:
            pos = "trước" if x == xs[0] else ("sau" if x == xs[-1] else ("nối OP" if feed and s.op_len > 0 else "nối 2 đoạn ray"))
            self.beam_y(f"thanh đỡ Placon tầng {name} {pos}", x, zc[x])
        if feed:
            self.beam_y("thanh chặn tầng tiến (vị trí bơm dầu)", xs[0], s.stop_z(level))
            if s.op_len > 0:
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
            for y in self._rails(off):
                c0, c1 = Vector(x0, y, zc[x0]), Vector(x1, y, zc[x1])
                self.mount(code, c0, rot)
                self.mount(code, c1, rot_rear)
                p0 = c0 + rot.multVec(Vector(ox, 0, oz))
                p1 = c1 + rot_rear.multVec(Vector(ox, 0, oz))
                self.track(p0, p1, a, tag)
        return zc

    def build(self) -> List[Dict]:
        s = self.s
        foot = ACC_BY_CODE[FOOT].build()
        insert = ACC_BY_CODE[INSERT].build()
        plug = mj.tf(ACC_BY_CODE[PLUG].build(), Placement(Vector(), Rotation(Vector(1, 0, 0), 180)))
        for x in s.xs:
            for y in s.ys:
                self.pipe("cột", Vector(x, y, s.foot_z), Vector(x, y, s.post_top))
                self.add("LFM60", FOOT, mj.tf(foot, Placement(Vector(x, y, 0), Rotation())), FOOT_COLOR, "foot")
                self.add("BS2808S", INSERT, mj.tf(insert, Placement(Vector(x, y, s.foot_z - 1.5), Rotation())),
                         FOOT_COLOR, "foot")
                self.add("EC_D28", PLUG, mj.tf(plug, Placement(Vector(x, y, s.post_top + 3.0), Rotation())),
                         PLUG_COLOR, "cap")
                for c in (FOOT, INSERT, PLUG):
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
