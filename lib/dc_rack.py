"""FIFO rack for door closer bodies, built from the purchase request list only (PR 20260822).

Replaces the flat stainless-sheet push lanes of handoff/fifo-door-closer (no sheet, no lane walls in
the list) with gravity roller lanes, keeping the layout decided there: 2 groups of lanes running in
opposite directions behind 2 stations, bodies lying lengthwise (240 x 50 x 70, ~2 kg, assumed),
6 bodies per lane, 2 lanes per direction = 12 bodies per direction.

  - one PL-401F_WM track per lane; entry (high) end on a PM-4010A hook, exit (low) end hanging
    in a PM-4010BR: the Ø28 pipe it hangs from sticks out above the rollers and stops the bodies;
  - Ø28 guide pipes on both sides of every lane, parallel to the rollers, on VMC-HJ-10W T joints
    turned to the slope on cross beams (the HJ-10 collar turns on its PJ-140A bushing);
  - 4 posts only. At each end 3 cross beams between the posts: P (exit: BR + guides of the lanes
    leaving there), Q (entry hooks of the lanes coming in), G (entry guides). P is the top of a
    closed side frame (HJ-2 at the corners, side rails along the rack); bottom frame at z = 150.

Frame: X along the rack (End 1 at X = 0, End 2 at X = lp), Y across, Z up.
Group A lanes run End 1 -> End 2, group B lanes End 2 -> End 1.
"""

import math
from dataclasses import dataclass
from typing import Dict, List, Tuple

import FreeCAD
from FreeCAD import Placement, Rotation, Vector
import Part

from lib import flow_rack as fr
from lib import metal_joints as mj
from lib.accessories import ACC_BY_CODE, LFM60_PIPE_Z
from lib.flow_rack_pr import (FOOT, FOOT_COLOR, INSERT, PIPE_CODE, PLUG, PLUG_COLOR, STAINLESS, TEE,
                              RackBuilderPR)
from lib.placon import STEEL_SPECS
from lib.placon_mounts import MOUNT_SPECS, cradle_floor_z, track_origin

BODY_COLOR = (0.47, 0.55, 0.68)
COLLAR_MIN = 40.0  # min. distance between two HJ-10 collars on one post (bushing 37 long)
TEE_CLEAR = 86.0  # first guide T on a beam, from the post axis (post T arm 65 + T bushing 18.5 + 2.5)


@dataclass
class DoorCloserRackSpec:
    body_l: float = 240.0
    body_w: float = 50.0
    body_h: float = 70.0
    body_kg: float = 2.0
    per_lane: int = 6
    body_gap: float = 2.0
    lanes_a: int = 2
    lanes_b: int = 2
    fill: Tuple[int, ...] = (6, 3, 5, 6)  # bodies drawn per lane (A1, A2, B1, B2)
    lane_clear: float = 6.0  # body <-> guide pipe, each side
    group_gap: float = 34.0  # last A guide <-> first B guide (they cross in side view)
    slope_deg: float = 3.3
    exit_rt: float = 860.0  # roller top at the exit (low) ends (lane middle ~900 like the sheet design)
    track: str = "PL-401F_WM"
    hook: str = "PM-4010A"
    stop_mount: str = "PM-4010BR"
    bottom_beam_z: float = 150.0
    pipe_wall: float = 0.8
    foot_z: float = LFM60_PIPE_Z
    length: float = 0.0  # 0 = shortest length (step 10 mm) that holds per_lane bodies

    def __post_init__(self):
        if self.length <= 0:
            need = self.per_lane * self.body_l + (self.per_lane - 1) * self.body_gap + self.entry_x + self.exit_clear
            self.length = math.ceil((need + 2 * mj.R_O) / 10.0) * 10.0

    # ---------------------------------------------------------------- derived
    @property
    def code(self) -> str:
        return f"DC-{self.length:g}-{self.lanes_a + self.lanes_b}L-PR"

    @property
    def lp(self) -> float:
        return self.length - 2 * mj.R_O

    @property
    def a(self) -> float:
        return math.radians(self.slope_deg)

    @property
    def entry_x(self) -> float:
        """Body back face from the entry post line (behind the G beam, Ø28)."""
        return fr.R + 1.0

    @property
    def exit_clear(self) -> float:
        """Body front face (bottom edge) from the exit post line: in front of the PM-4010BR plate around
        the pipe, plus the lean of the top edge towards the Q beam on the slope."""
        m = MOUNT_SPECS[self.stop_mount]
        return m.gap / 2.0 + m.t + 1.0 + self.body_h * math.sin(self.a)

    @property
    def guide_pitch(self) -> float:
        return self.body_w + 2 * self.lane_clear + 2 * fr.R

    def guides_y(self) -> Tuple[List[float], List[float]]:
        a = [TEE_CLEAR + k * self.guide_pitch for k in range(self.lanes_a + 1)]
        b0 = a[-1] + self.group_gap
        b = [b0 + k * self.guide_pitch for k in range(self.lanes_b + 1)]
        return a, b

    @property
    def width(self) -> float:  # post axis to post axis across
        return self.guides_y()[1][-1] + TEE_CLEAR

    @property
    def ys(self) -> List[float]:
        return [0.0, self.width]

    def lanes(self) -> List[Tuple[str, float]]:
        ga, gb = self.guides_y()
        out = [(f"A{k + 1}", (ga[k] + ga[k + 1]) / 2.0) for k in range(self.lanes_a)]
        out += [(f"B{k + 1}", (gb[k] + gb[k + 1]) / 2.0) for k in range(self.lanes_b)]
        return out

    # heights of the three cross beams (same at both ends, roles swap)
    @property
    def e(self) -> float:
        """BR pipe axis above the roller-top plane (normal distance)."""
        m = MOUNT_SPECS[self.stop_mount]
        return -(cradle_floor_z(m) + STEEL_SPECS[self.track].top_h)

    @property
    def z_p(self) -> float:
        return self.exit_rt + self.e / math.cos(self.a)

    @property
    def z_q(self) -> float:
        oz_f = cradle_floor_z(MOUNT_SPECS[self.hook])
        oz_r = cradle_floor_z(MOUNT_SPECS[self.stop_mount])
        return self.z_p + self.lp * math.tan(self.a) + (oz_r - oz_f) / math.cos(self.a)

    @property
    def z_g(self) -> float:
        return self.z_p + self.lp * math.tan(self.a)

    @property
    def post_top(self) -> float:
        return self.z_g + mj.R_BUSH + mj.T + 6.0

    def rt(self, group: str, x: float) -> float:
        """Roller top (vertical) at X for group A (falls to End 2) or B (falls to End 1)."""
        t = math.tan(self.a)
        return self.exit_rt + ((self.lp - x) if group == "A" else x) * t

    def check(self) -> List[str]:
        out = []
        if self.z_q - self.z_p < COLLAR_MIN:
            out.append(f"Q - P = {self.z_q - self.z_p:.1f} < {COLLAR_MIN}: tăng độ dốc")
        if self.z_g - self.z_q < COLLAR_MIN:
            out.append(f"G - Q = {self.z_g - self.z_q:.1f} < {COLLAR_MIN}")
        usable = self.lp - self.entry_x - self.exit_clear
        need = self.per_lane * self.body_l + (self.per_lane - 1) * self.body_gap
        if usable < need:
            out.append(f"làn {usable:.0f} < {need:.0f} mm cho {self.per_lane} thân")
        return out


def _rot_cols(x: Vector, z: Vector) -> Rotation:
    """Rotation mapping local X -> x and local Z -> z (orthonormal)."""
    y = z.cross(x)
    m = FreeCAD.Matrix(x.x, y.x, z.x, 0, x.y, y.y, z.y, 0, x.z, y.z, z.z, 0, 0, 0, 0, 1)
    return Rotation(m)


def make_body(s: DoorCloserRackSpec) -> Part.Shape:
    """Door closer body stand-in: box L x W x H along +X from x = 0, bottom at z = 0, edges rounded."""
    b = Part.makeBox(s.body_l, s.body_w, s.body_h, Vector(0, -s.body_w / 2.0, 0))
    try:
        b = b.makeFillet(4.0, [e for e in b.Edges if abs(e.Length - s.body_l) < 1e-6])
    except Exception:
        pass
    return b


class DoorCloserRackBuilder(RackBuilderPR):
    """Reuses the PR flow rack helpers (stainless pipe, HJ-10 joints with through bolts, Placon
    mounts and tracks, drilling)."""

    def __init__(self, spec: DoorCloserRackSpec):
        super().__init__(spec)

    # ------------------------------------------------------------ joints on beams
    def joint_at(self, code: str, pl: Placement, inside: Vector):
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

    def beam_tee(self, x: float, y: float, z: float, d: Vector) -> Vector:
        """HJ-10 with its collar on a cross beam (axis Y) at (x, y, z), arm along d (XZ plane).
        Returns the pipe end point (35 mm along the arm)."""
        d = Vector(d)
        d.normalize()
        pl = Placement(Vector(x, y, z), _rot_cols(d, Vector(0, 1, 0)))
        self.joint_at(TEE, pl, Vector(0, 0, -1))  # M4 heads under the guide arms
        return Vector(x, y, z) + d * fr.STOP

    # ------------------------------------------------------------ frame
    def cross_beam(self, tag: str, x: float, z: float, corner: bool):
        s = self.s
        if corner:  # HJ-2 at the corners (side rail along X at the same height)
            for y in s.ys:
                need = {(1 if x == 0 else -1, 0), (0, 1 if y == 0 else -1)}
                code, deg = fr._corner_set(need)
                self.joint(code, (x, y), z, deg)
        else:
            self.joint(TEE, (x, s.ys[0]), z, 90)
            self.joint(TEE, (x, s.ys[1]), z, -90)
        self.pipe(tag, Vector(x, s.ys[0] + fr.STOP, z), Vector(x, s.ys[1] - fr.STOP, z))

    def frame(self):
        s = self.s
        lp = s.lp
        foot = ACC_BY_CODE[FOOT].build()
        insert = ACC_BY_CODE[INSERT].build()
        plug = mj.tf(ACC_BY_CODE[PLUG].build(), Placement(Vector(), Rotation(Vector(1, 0, 0), 180)))
        for x in (0.0, lp):
            for y in s.ys:
                self.pipe("cột", Vector(x, y, s.foot_z), Vector(x, y, s.post_top))
                self.add("LFM60", FOOT, mj.tf(foot, Placement(Vector(x, y, 0), Rotation())), FOOT_COLOR, "foot")
                self.add("BS2808S", INSERT, mj.tf(insert, Placement(Vector(x, y, s.foot_z - 1.5), Rotation())),
                         FOOT_COLOR, "foot")
                self.add("EC_D28", PLUG, mj.tf(plug, Placement(Vector(x, y, s.post_top + 3.0), Rotation())),
                         PLUG_COLOR, "cap")
                for c in (FOOT, INSERT, PLUG):
                    self.count(c)
        for z, tag in ((s.bottom_beam_z, "giằng đáy"), (s.z_p, "khung trên")):
            for x in (0.0, lp):
                end = "đầu 1" if x == 0 else "đầu 2"
                self.cross_beam(f"thanh ngang {tag} {end}" if z == s.bottom_beam_z else
                                f"thanh ngang P {end} (đầu ra + chặn + dẫn hướng làn ra)", x, z, corner=True)
            for y in s.ys:
                self.pipe(f"thanh dọc {tag}", Vector(fr.STOP, y, z), Vector(lp - fr.STOP, y, z))
        for x in (0.0, lp):
            end = "đầu 1" if x == 0 else "đầu 2"
            self.cross_beam(f"thanh ngang Q {end} (móc đầu vào)", x, s.z_q, corner=False)
            self.cross_beam(f"thanh ngang G {end} (dẫn hướng làn vào)", x, s.z_g, corner=False)

    def guides(self):
        s = self.s
        ga, gb = s.guides_y()
        c, sn = math.cos(s.a), math.sin(s.a)
        # A: high at End 1 (beam G), low at End 2 (beam P); B: low at End 1 (P), high at End 2 (G)
        for group, ys in (("A", ga), ("B", gb)):
            for y in ys:
                if group == "A":
                    p0 = self.beam_tee(0.0, y, s.z_g, Vector(c, 0, -sn))
                    p1 = self.beam_tee(s.lp, y, s.z_p, Vector(-c, 0, sn))
                else:
                    p0 = self.beam_tee(0.0, y, s.z_p, Vector(c, 0, sn))
                    p1 = self.beam_tee(s.lp, y, s.z_g, Vector(-c, 0, -sn))
                self.pipe(f"ống dẫn hướng làn {group}", p0, p1)

    def lanes(self):
        s = self.s
        hook, stop = MOUNT_SPECS[s.hook], MOUNT_SPECS[s.stop_mount]
        for name, yc in s.lanes():
            if name.startswith("A"):  # End 1 hook (high) -> End 2 BR (low)
                ang = -s.a
                f_code, fz, r_code, rz = s.hook, s.z_q, s.stop_mount, s.z_p
            else:  # End 1 BR (low) -> End 2 hook (high)
                ang = s.a
                f_code, fz, r_code, rz = s.stop_mount, s.z_p, s.hook, s.z_q
            rot = fr.rot_slope(ang)
            rot_rear = rot.multiply(fr.RZ180)
            mf, mr = MOUNT_SPECS[f_code], MOUNT_SPECS[r_code]
            c0, c1 = Vector(0.0, yc, fz), Vector(s.lp, yc, rz)
            self.mount(f_code, c0, rot)
            self.mount(r_code, c1, rot_rear)
            p0 = c0 + rot.multVec(Vector(track_origin(mf)[0], 0, cradle_floor_z(mf)))
            p1 = c1 + rot_rear.multVec(Vector(track_origin(mr)[0], 0, cradle_floor_z(mr)))
            self.track(p0, p1, ang, f"làn {name}")

    def bodies(self):
        s = self.s
        base = make_body(s)
        lift = 0.3
        for (name, yc), n in zip(s.lanes(), s.fill):
            for i in range(n):
                if name.startswith("A"):  # exit at End 2, body runs back towards End 1 (local -X)
                    xf = s.lp - s.exit_clear - i * (s.body_l + s.body_gap)
                    sh = mj.tf(base, Placement(Vector(-s.body_l, 0, lift), Rotation()))
                    sh = mj.tf(sh, Placement(Vector(xf, yc, s.rt("A", xf)), fr.rot_slope(-s.a)))
                else:  # exit at End 1, body runs towards End 2 (local +X)
                    xf = s.exit_clear + i * (s.body_l + s.body_gap)
                    sh = mj.tf(base, Placement(Vector(0, 0, lift), Rotation()))
                    sh = mj.tf(sh, Placement(Vector(xf, yc, s.rt("B", xf)), fr.rot_slope(s.a)))
                self.add(f"Body_{name}", f"Thân door closer {name} #{i + 1}", sh, BODY_COLOR, "crate")

    def build(self) -> List[Dict]:
        self.frame()
        self.guides()
        self.lanes()
        self.bodies()
        self.drill_pipes()
        return self.comps
