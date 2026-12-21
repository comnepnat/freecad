"""Door closer FIFO rack on 2 sloped stainless sheet lanes (push-through), opposite directions.

User's sheet: one stainless tray 840 x 610 (= 2 H150 crates side by side), rim 15 mm folded up,
cut lengthwise into 2 strips ~303.5 x 840. Each strip is one lane; the 2 lanes slope opposite
ways (X in side view), so the bodies are pushed downhill: each new body pushed in at the entry
pushes the column, the first one sits on the stop at the exit.

  - every strip lies on 2 Ø28 support pipes along the lane, on VMC-HJ-10W T joints turned to the
    slope on the cross beams (P low, G high: G = P + lp * tan(slope));
  - the strip keeps its rim on 3 sides (both ends + the outer long side); the raw cut edge faces
    the middle of the rack and gets a Ø28 guide pipe just outside it, on its own cross beams
    P' / G' 40 mm above P / G (same slope as the supports);
  - exit stop: a Ø28 pipe across the lane at about half body height, on an HJ-10 T on the guide
    pipe (the 15 mm rim alone would let the first body tip over under the column push);
  - 4 posts, HJ-2 corners at the bottom frame and at P (closed side frames), HJ-10 on the posts
    at P', G, G'; post ends plugged.

Assumed (not measured): sheet 1.0 mm, rim 15 mm outer height, body 240 x 50 x 70, 2 kg, lying
across the lane (240 across, 50 along the lane, 70 high).

Frame: X along the rack (End 1 at X = 0, End 2 at X = lp), Y across, Z up.
Lane A runs End 1 -> End 2 (high at End 1), lane B End 2 -> End 1.
"""

import math
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from FreeCAD import Placement, Rotation, Vector
import Part

from lib import flow_rack as fr
from lib import metal_joints as mj
from lib.accessories import ACC_BY_CODE, LFM60_PIPE_Z
from lib.dc_rack import BODY_COLOR, DoorCloserRackBuilder
from lib.flow_rack_pr import FOOT, FOOT_COLOR, INSERT, PLUG, PLUG_COLOR, TEE, rot_cols

SHEET_COLOR = (0.86, 0.87, 0.89)
ARM = 65.0  # HJ-10 arm length from the collar axis
COLLAR_HALF = 18.5  # HJ-10 collar (with PJ-140A band) half length / radius
TEE_CLEAR = 86.0  # first T on a cross beam, from the post axis


@dataclass
class SheetRackSpec:
    # sheet strip (one half of the 840 x 610 tray)
    sheet_l: float = 840.0
    tray_w: float = 610.0
    kerf: float = 3.0
    sheet_t: float = 1.0  # assumed
    rim_h: float = 15.0  # outer height from the sheet underside
    # bodies
    body_l: float = 240.0  # across the lane
    body_w: float = 50.0  # along the lane
    body_h: float = 70.0
    body_kg: float = 2.0
    body_gap: float = 1.0
    fill: Tuple[int, int] = (15, 12)  # bodies drawn in lane A, B
    # layout
    slope_deg: float = 5.0
    sheet_end_clear: float = 72.0  # sheet end from the beam axis, along the slope (> HJ-10 arm 65)
    rim_y: float = 20.0  # outer rim face from the post axis
    sup_from_rim: float = 70.0  # support pipe axis from the rim edge
    sup_from_raw: float = 40.0  # support pipe axis from the cut edge
    guide_out: float = 15.0  # guide pipe axis outside the cut edge (pipe clears the edge by 1)
    guide_gap: float = 34.0  # A guide <-> B guide axis distance (they cross mid-rack)
    guide_dz: float = 40.0  # guide beams P' / G' above P / G
    stop_back: float = 2.0  # stop T collar clear of the exit rim
    exit_top: float = 860.0  # sheet top at the first body (exit), mm from the floor
    bottom_beam_z: float = 150.0
    pipe_wall: float = 0.8
    foot_z: float = LFM60_PIPE_Z
    post_over: float = 22.0  # post end above the G' collar centre

    # ---------------------------------------------------------------- derived
    @property
    def a(self) -> float:
        return math.radians(self.slope_deg)

    @property
    def strip_w(self) -> float:
        return (self.tray_w - self.kerf) / 2.0

    @property
    def L(self) -> float:
        """Support pipe axis length between the two beam axes (along the slope)."""
        return self.sheet_l + 2 * self.sheet_end_clear

    @property
    def lp(self) -> float:
        return self.L * math.cos(self.a)

    @property
    def length(self) -> float:
        return self.lp + 2 * mj.R_O

    @property
    def code(self) -> str:
        return f"DC-{round(self.length, -1):g}-2S-PR"

    # Y layout (A: rim at small Y, cut edge inside; B mirrored)
    @property
    def raw_a(self) -> float:
        return self.rim_y + self.strip_w

    @property
    def guide_a(self) -> float:
        return self.raw_a + self.guide_out

    @property
    def guide_b(self) -> float:
        return self.guide_a + self.guide_gap

    @property
    def raw_b(self) -> float:
        return self.guide_b + self.guide_out

    @property
    def width(self) -> float:
        return self.raw_b + self.strip_w + self.rim_y

    @property
    def ys(self) -> List[float]:
        return [0.0, self.width]

    def strip_y(self, lane: str) -> Tuple[float, float]:
        """(rim face y, cut edge y) of a strip."""
        return (self.rim_y, self.raw_a) if lane == "A" else (self.width - self.rim_y, self.raw_b)

    def supports_y(self, lane: str) -> List[float]:
        rim, raw = self.strip_y(lane)
        sg = 1.0 if lane == "A" else -1.0
        return [rim + sg * self.sup_from_rim, raw - sg * self.sup_from_raw]

    def guide_y(self, lane: str) -> float:
        return self.guide_a if lane == "A" else self.guide_b

    def lane_center(self, lane: str) -> float:
        rim, raw = self.strip_y(lane)
        sg = 1.0 if lane == "A" else -1.0
        return (rim + sg * self.sheet_t + raw) / 2.0

    @property
    def lane_clear(self) -> float:
        """Rim inner face to the guide pipe."""
        return self.strip_w - self.sheet_t + (self.guide_out - fr.R)

    # heights
    @property
    def min_slope_deg(self) -> float:
        """Lowest slope with the P' and G collars still apart on the posts."""
        return math.degrees(math.atan((self.guide_dz + 2 * COLLAR_HALF) / self.lp))

    @property
    def rise(self) -> float:
        return self.lp * math.tan(self.a)

    @property
    def s_stop(self) -> float:
        """Stop T on the guide pipe, along the slope from the entry beam (local x)."""
        s_rim = self.sheet_end_clear + self.sheet_l - self.sheet_t  # exit rim inner face
        return s_rim - COLLAR_HALF - self.stop_back  # T collar is lower than the rim top

    @property
    def s_front(self) -> float:
        """Front face of the first body (local x, from the entry beam)."""
        return self.s_stop - mj.R_O - 0.5  # T arm (Ø33) is the first contact near the guide

    @property
    def top_off(self) -> float:
        """Sheet top above the support axis, normal to the slope."""
        return fr.R + self.sheet_t

    @property
    def z_p(self) -> float:
        # sheet top (vertical) at the first body front = exit_top
        x = self.lp - self.s_front * math.cos(self.a)  # horizontal distance from the exit beam
        return self.exit_top - x * math.tan(self.a) - self.top_off / math.cos(self.a)

    @property
    def z_g(self) -> float:
        return self.z_p + self.rise

    @property
    def z_p2(self) -> float:
        return self.z_p + self.guide_dz

    @property
    def z_g2(self) -> float:
        return self.z_g + self.guide_dz

    @property
    def post_end(self) -> float:
        return self.z_g2 + self.post_over

    @property
    def post_top(self) -> float:
        return self.post_end + 3.0 + 6.0  # plug cap (approx.)

    def sheet_top(self, lane: str, x: float) -> float:
        """Vertical height of the sheet top at X."""
        t = math.tan(self.a)
        base = self.z_p + ((self.lp - x) if lane == "A" else x) * t
        return base + self.top_off / math.cos(self.a)

    @property
    def usable(self) -> float:
        return self.s_front - (self.sheet_end_clear + self.sheet_t)

    @property
    def per_lane(self) -> int:
        return int((self.usable + self.body_gap) // (self.body_w + self.body_gap))

    @property
    def guide_above_sheet(self) -> Tuple[float, float]:
        """Guide / stop pipe bottom and top above the sheet top (normal)."""
        c = self.guide_dz * math.cos(self.a)
        return c - fr.R - self.top_off, c + fr.R - self.top_off

    def check(self) -> List[str]:
        out = []
        if self.guide_dz < 2 * COLLAR_HALF:
            out.append("P' / G' quá sát P / G trên cột")
        if self.rise - self.guide_dz < 2 * COLLAR_HALF:
            out.append(f"G - P' = {self.rise - self.guide_dz:.1f} < {2 * COLLAR_HALF}: tăng độ dốc")
        if self.sheet_end_clear < ARM + 3:
            out.append("tấm chạm tay khớp HJ-10")
        if min(self.supports_y("A")[0], self.width - self.supports_y("B")[0]) < TEE_CLEAR:
            out.append("khớp T ống đỡ quá sát cột")
        lo, hi = self.guide_above_sheet
        if lo < 3.0 or lo > self.body_h / 2:
            out.append(f"ống dẫn hướng cách mặt tấm {lo:.1f} mm")
        if self.s_stop + COLLAR_HALF > self.L - ARM - 1:
            out.append("khớp chặn chạm tay khớp dẫn hướng")
        if self.guide_gap < 2 * fr.R + 4:
            out.append("2 ống dẫn hướng quá sát")
        return out


def make_strip(s: SheetRackSpec, lane: str) -> Part.Shape:
    """Strip in lane-local coordinates: X along the support axis from the entry beam (0..L),
    Y global, Z normal (support axis at Z = 0). Rim on both ends and on the outer long side."""
    rim, raw = s.strip_y(lane)
    y0, y1 = min(rim, raw), max(rim, raw)
    x0, x1 = s.sheet_end_clear, s.sheet_end_clear + s.sheet_l
    z0, t, h = fr.R, s.sheet_t, s.rim_h
    W = y1 - y0
    parts = [Part.makeBox(s.sheet_l, W, t, Vector(x0, y0, z0)),
             Part.makeBox(t, W, h, Vector(x0, y0, z0)),
             Part.makeBox(t, W, h, Vector(x1 - t, y0, z0))]
    ry = y0 if lane == "A" else y1 - t
    parts.append(Part.makeBox(s.sheet_l, t, h, Vector(x0, ry, z0)))
    return parts[0].fuse(parts[1:]).removeSplitter()


def make_body(s: SheetRackSpec) -> Part.Shape:
    """Body across the lane: X 0..body_w (along the lane), Y centred, Z 0..body_h."""
    b = Part.makeBox(s.body_w, s.body_l, s.body_h, Vector(0, -s.body_l / 2.0, 0))
    try:
        b = b.makeFillet(4.0, [e for e in b.Edges if abs(e.Length - s.body_l) < 1e-6])
    except Exception:
        pass
    return b


class SheetRackBuilder(DoorCloserRackBuilder):
    """Reuses the PR helpers (pipes, HJ joints with M4 through bolts, beam T joints)."""

    def lane_frame(self, lane: str, dz: float = 0.0) -> Placement:
        """Lane-local frame: origin on the support axis (dz = 0) or guide axis (dz = guide_dz) at the
        entry beam, X downhill along the slope, Z normal."""
        s = self.s
        if lane == "A":  # entry End 1 (G), downhill +X
            return Placement(Vector(0, 0, s.z_g + dz), fr.rot_slope(-s.a))
        # B: entry End 2 (G), downhill -X: local X -> (-cos, 0, -sin), Z normal, Y -> -Y
        return Placement(Vector(s.lp, 0, s.z_g + dz), rot_cols(Vector(-math.cos(s.a), 0, -math.sin(s.a)),
                                                               Vector(-math.sin(s.a), 0, math.cos(s.a))))

    def to_global(self, lane: str, x: float, y: float, z: float, dz: float = 0.0) -> Vector:
        pl = self.lane_frame(lane, dz)
        yy = y if lane == "A" else -y
        return pl.multVec(Vector(x, yy, z))

    def plug(self, end: Vector, d: Vector):
        d = Vector(d)
        d.normalize()
        cap = mj.tf(ACC_BY_CODE[PLUG].build(), Placement(Vector(), Rotation(Vector(1, 0, 0), 180)))
        self.add("EC_D28", PLUG, mj.tf(cap, Placement(end + d * 3.0, Rotation(Vector(0, 0, 1), d))), PLUG_COLOR, "cap")
        self.count(PLUG)

    # ------------------------------------------------------------ frame
    def frame(self):
        s = self.s
        lp = s.lp
        foot = ACC_BY_CODE[FOOT].build()
        insert = ACC_BY_CODE[INSERT].build()
        for x in (0.0, lp):
            for y in s.ys:
                self.pipe("cột", Vector(x, y, s.foot_z), Vector(x, y, s.post_end))
                self.add("LFM60", FOOT, mj.tf(foot, Placement(Vector(x, y, 0), Rotation())), FOOT_COLOR, "foot")
                self.add("BS2808S", INSERT, mj.tf(insert, Placement(Vector(x, y, s.foot_z - 1.5), Rotation())),
                         FOOT_COLOR, "foot")
                for c in (FOOT, INSERT):
                    self.count(c)
                self.plug(Vector(x, y, s.post_end), Vector(0, 0, 1))
        for z, tag in ((s.bottom_beam_z, "giằng đáy"), (s.z_p, "khung trên P")):
            for x in (0.0, lp):
                end = "đầu 1" if x == 0 else "đầu 2"
                self.cross_beam(f"thanh ngang {tag} {end}", x, z, corner=True)
            for y in s.ys:
                self.pipe(f"thanh dọc {tag}", Vector(fr.STOP, y, z), Vector(lp - fr.STOP, y, z))
        for z, tag in ((s.z_p2, "P' (dẫn hướng đầu thấp)"), (s.z_g, "G (đỡ tấm đầu cao)"),
                       (s.z_g2, "G' (dẫn hướng đầu cao)")):
            for x in (0.0, lp):
                end = "đầu 1" if x == 0 else "đầu 2"
                self.cross_beam(f"thanh ngang {tag} {end}", x, z, corner=False)

    def lane_pipes(self, lane: str):
        s = self.s
        c, sn = math.cos(s.a), math.sin(s.a)
        hi_x, lo_x = (0.0, s.lp) if lane == "A" else (s.lp, 0.0)
        down = Vector(c if lane == "A" else -c, 0, -sn)
        up = Vector(-down.x, 0, sn)
        for y in s.supports_y(lane):
            p0 = self.beam_tee(hi_x, y, s.z_g, down)
            p1 = self.beam_tee(lo_x, y, s.z_p, up)
            self.pipe(f"ống đỡ tấm làn {lane}", p0, p1)
        y = s.guide_y(lane)
        p0 = self.beam_tee(hi_x, y, s.z_g2, down)
        p1 = self.beam_tee(lo_x, y, s.z_p2, up)
        self.pipe(f"ống dẫn hướng mép cắt làn {lane}", p0, p1)
        # exit stop: HJ-10 on the guide pipe, arm across the lane towards the rim
        cpt = self.to_global(lane, s.s_stop + s.guide_dz * math.sin(s.a), s.guide_y(lane), 0.0, s.guide_dz)
        rim, _ = s.strip_y(lane)
        arm = Vector(0, -1 if lane == "A" else 1, 0)
        self.joint_at(TEE, Placement(cpt, rot_cols(arm, down)), Vector(0, 0, -1))
        p0 = cpt + arm * fr.STOP
        y_end = rim + (1 if lane == "A" else -1) * (s.sheet_t + 12.0)
        p1 = Vector(cpt.x, y_end, cpt.z)
        self.pipe(f"ống chặn đầu ra làn {lane}", p0, p1)
        self.plug(p1, arm)

    def sheets(self):
        s = self.s
        for lane in ("A", "B"):
            strip = make_strip(s, lane)
            if lane == "B":  # built with global Y; the B frame maps local Y -> -Y
                strip = strip.mirror(Vector(0, 0, 0), Vector(0, 1, 0))
            self.add(f"Sheet_{lane}", f"Tấm inox làn {lane} ({s.sheet_l:g} x {s.strip_w:.1f}, viền {s.rim_h:g})",
                     mj.tf(strip, self.lane_frame(lane)), SHEET_COLOR, "sheet")
            self.count("Tấm inox (1/2 khay 840x610)")

    def bodies(self):
        s = self.s
        base = make_body(s)
        for lane, n in zip(("A", "B"), s.fill):
            yc = s.lane_center(lane)
            for i in range(n):
                xf = s.s_front - i * (s.body_w + s.body_gap)
                local = Placement(Vector(xf - s.body_w, yc if lane == "A" else -yc, s.top_off + 0.3), Rotation())
                sh = mj.tf(mj.tf(base, local), self.lane_frame(lane))
                self.add(f"Body_{lane}", f"Thân door closer {lane} #{i + 1}", sh, BODY_COLOR, "crate")

    def build(self) -> List[Dict]:
        self.frame()
        for lane in ("A", "B"):
            self.lane_pipes(lane)
        self.sheets()
        self.bodies()
        self.drill_pipes()
        return self.comps
