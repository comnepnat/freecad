"""Door closer FIFO rack: A3 bins pushed along 2 sloped stainless sheet lanes, opposite directions.

User's sheet: one stainless tray 840 x 610 (= 2 H150 crates side by side), rim 15 mm folded up,
cut lengthwise into 2 strips ~303.5 x 840. Each strip is one lane; the 2 lanes slope opposite
ways (X in side view). The door closer bodies lie in A3 bins (370 along the lane): a new bin
pushed in at the entry pushes the one ahead, the first bin sits against the exit rim.

Frame: 6 posts, 3 at each end (outer, middle, outer). Every lane end has ONE short cross beam of
half the rack width, from an outer post to the middle post: G (high, entry) or P (low, exit).
Nothing stands above the sheet in front of a lane, so bodies go in and out freely.

  - G: VMC-HJ-90W elbows on the tops of its 2 posts;
  - P: HJ-2 on the outer post (with the side rail), HJ-1 on the middle post below the elbow;
  - side rails along the rack at P height (HJ-1 on the high outer post) and at the bottom;
  - bottom frame: HJ-2 corners, HJ-4 on the middle posts;
  - every strip lies on 2 Ø28 support pipes along the lane, HJ-1 T joints turned to the slope;
  - the strip keeps its rim on 3 sides; the cut edge gets a riveted V20 angle (lane wall + cover);
  - exit stop: the 15 mm end rim itself (it holds the bin base); no lining, the bins slide on the
    bare sheet (a UHMW-PE lining can be laid in later, see liner_size).

The bin walls are tapered: the base (~257 wide in the model) runs between the lane walls, the top
lip (305) passes above them. half_w leaves room between the lips of the two lanes when the bins
shift or turn sideways inside their lanes (lip_reach).

Assumed (not measured): sheet 1.0 mm, bin base size (taper of the A3 model in lib/crates.py),
body 240 x 50 x 70, 2 kg, lying across the bin in one layer.

Axes: X along the rack (End 1 at X = 0, End 2 at X = lp), Y across, Z up.
Lane A (Y = half_w .. width) runs End 1 -> End 2 (high at End 1), lane B (Y = 0 .. half_w) End 2 -> End 1.
"""

import math
from dataclasses import dataclass
from typing import Dict, List, Tuple

from FreeCAD import Placement, Rotation, Vector
import Part

from lib import flow_rack as fr
from lib import metal_joints as mj
from lib.accessories import ACC_BY_CODE, LFM60_PIPE_Z
from lib.crates import CRATES
from lib.dc_rack import BODY_COLOR, DoorCloserRackBuilder
from lib.flow_rack_pr import ELBOW, ELBOW_ARM, FOOT, FOOT_COLOR, INSERT, PLUG, PLUG_COLOR, TEE, rot_cols

SHEET_COLOR = (0.86, 0.87, 0.89)
TRIM_COLOR = (0.62, 0.64, 0.68)
BIN = next(c for c in CRATES if c.code == "A3")
ARM = 65.0  # HJ-1 arm length from the collar axis
COLLAR_HALF = 18.5  # room for half a T collar (HJ-1: 16.5, HJ-10 with its bushing: 18.5)
TEE_CLEAR = 86.0  # first T on a cross beam, from the post axis


@dataclass
class SheetRackSpec:
    # sheet strip (one half of the 840 x 610 tray)
    sheet_l: float = 840.0
    tray_w: float = 610.0
    kerf: float = 3.0
    sheet_t: float = 1.0  # assumed
    rim_h: float = 15.0  # outer height from the sheet underside
    edge_v: Tuple[float, float] = (20.0, 1.5)  # angle on the cut edge (leg, thickness)
    # bins and bodies
    bin_kg: float = 0.83  # empty A3 (maker's data)
    per_bin: int = 5  # bodies in one layer on the bin base
    body_l: float = 240.0  # across the lane
    body_w: float = 50.0  # along the lane
    body_h: float = 70.0
    body_kg: float = 2.0
    gap: float = 1.0
    fill: Tuple[int, int] = (2, 1)  # bins drawn in lane A, B
    # layout
    slope_deg: float = 5.0
    sheet_end_clear: float = 72.0  # sheet end from the beam axis, along the slope (> HJ-1 arm 65)
    half_w: float = 360.0  # outer post axis to middle post axis
    rim_y: float = 28.0  # outer rim face from the outer post axis
    sup_y: float = 88.0  # support pipe axis from the post axes (both sides)
    exit_top: float = 860.0  # sliding surface at the exit rim, mm from the floor
    bottom_beam_z: float = 150.0
    pipe_wall: float = 0.8
    foot_z: float = LFM60_PIPE_Z
    post_over: float = 22.0  # low outer post end above the P collar centre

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

    # Y layout (lane B between the posts y = 0 and half_w, lane A mirrored)
    @property
    def width(self) -> float:
        return 2 * self.half_w

    @property
    def ys(self) -> List[float]:
        return [0.0, self.half_w, self.width]

    def _y(self, lane: str, y: float) -> float:
        return y if lane == "B" else self.width - y

    def strip_y(self, lane: str) -> Tuple[float, float]:
        """(outer rim face y, cut edge y) of a strip."""
        return self._y(lane, self.rim_y), self._y(lane, self.rim_y + self.strip_w)

    def supports_y(self, lane: str) -> List[float]:
        return [self._y(lane, self.sup_y), self._y(lane, self.half_w - self.sup_y)]

    def lane_center(self, lane: str) -> float:
        return self._y(lane, self.rim_y + (self.sheet_t + self.strip_w) / 2.0)

    @property
    def lane_clear(self) -> float:
        """Rim inner face to the angle on the cut edge."""
        return self.strip_w - self.sheet_t

    @property
    def lane_gap(self) -> float:
        """Free gap between the two lanes (angle to angle)."""
        return self.width - 2 * (self.rim_y + self.strip_w + self.edge_v[1])

    # bins (outer walls straight from the base to the lip)
    def _bin_wall(self, z: float) -> Tuple[float, float]:
        """Outer (length, width) of the bin wall at height z above its base."""
        rw, rh, grip, d = BIN.params()
        k = 1.0 - z / (BIN.body_height() - rh)
        return BIN.L - 2 * (rw + grip) - 2 * d * k, BIN.W - 2 * rw - 2 * d * k

    @property
    def bin_base(self) -> Tuple[float, float]:
        return self._bin_wall(0.0)

    @property
    def bin_gross_kg(self) -> float:
        return self.bin_kg + self.per_bin * self.body_kg

    @property
    def bin_top(self) -> float:
        return BIN.body_height()

    @property
    def bin_cog(self) -> float:
        """Height of the centre of mass of a full bin above its base."""
        return (self.per_bin * self.body_kg * (BIN.t + self.body_h / 2.0) + self.bin_kg * BIN.H * 0.4) / self.bin_gross_kg

    @property
    def side_play(self) -> float:
        """Free width between the bin walls and the lane walls, at the rim top."""
        return self.lane_clear - self._bin_wall(self.rim_h - self.sheet_t)[1]

    @property
    def lip_reach(self) -> float:
        """Largest sideways reach of the bin lip from the lane centre (bin shifted or turned)."""
        lb, wb = self._bin_wall(self.rim_h - self.sheet_t)
        out = 0.0
        for i in range(0, 201):
            th = math.radians(0.1 * i)
            free = self.lane_clear - (wb * math.cos(th) + lb * math.sin(th))
            if free >= 0:
                out = max(out, free / 2.0 + (BIN.W * math.cos(th) + BIN.L * math.sin(th)) / 2.0)
        return out

    @property
    def lip_gap(self) -> float:
        """Gap left between the bins of the two lanes in the worst position."""
        return abs(self.lane_center("A") - self.lane_center("B")) - 2 * self.lip_reach

    @property
    def bin_pitch(self) -> float:
        return BIN.L + self.gap

    @property
    def s_bin(self) -> float:
        """Centre of the first bin along the slope from the entry beam."""
        return self.s_front - self._bin_wall(self.rim_h - self.sheet_t)[0] / 2.0 - 0.5

    # heights
    @property
    def rise(self) -> float:
        return self.lp * math.tan(self.a)

    @property
    def s_front(self) -> float:
        """Inside of the exit rim along the slope from the entry beam."""
        return self.sheet_end_clear + self.sheet_l - self.sheet_t

    @property
    def top_off(self) -> float:
        """Sliding surface (sheet top) above the support axis, normal to the slope."""
        return fr.R + self.sheet_t

    @property
    def z_p(self) -> float:
        x = self.lp - self.s_front * math.cos(self.a)  # horizontal distance from the exit beam
        return self.exit_top - x * math.tan(self.a) - self.top_off / math.cos(self.a)

    @property
    def z_g(self) -> float:
        return self.z_p + self.rise

    @property
    def post_top(self) -> float:
        """Top of the elbows (highest frame point)."""
        return self.z_g + mj.R_O

    def surface(self, lane: str, x: float) -> float:
        """Height of the sliding surface at X."""
        base = self.z_p + ((self.lp - x) if lane == "A" else x) * math.tan(self.a)
        return base + self.top_off / math.cos(self.a)

    @property
    def usable(self) -> float:
        return self.s_front - (self.sheet_end_clear + self.sheet_t)

    @property
    def per_lane(self) -> int:
        """Bins per lane: the lips touch, the base of the last one stays inside the entry rim."""
        return 1 + int((self.usable - self._bin_wall(self.rim_h - self.sheet_t)[0] - 1.0) // self.bin_pitch)

    def check(self) -> List[str]:
        out = []
        if self.rise < ELBOW_ARM + COLLAR_HALF:
            out.append(f"G - P = {self.rise:.1f} < {ELBOW_ARM + COLLAR_HALF}: tăng độ dốc")
        if self.sheet_end_clear < ARM + 3:
            out.append("tấm chạm tay khớp HJ-1")
        if self.sup_y < TEE_CLEAR:
            out.append("khớp T ống đỡ quá sát cột")
        if self.rim_y < fr.R + 5:
            out.append("viền tấm quá sát thanh dọc")
        if self.lane_gap < 5:
            out.append("2 làn quá sát nhau")
        if max(self.fill) > self.per_lane:
            out.append(f"chỉ đủ chỗ {self.per_lane} thùng / làn")
        if self.side_play < 5:
            out.append("đáy thùng không lọt lòng làn")
        if self.lip_gap < 0:
            out.append(f"miệng thùng 2 làn va nhau {-self.lip_gap:.1f}")
        if self.per_bin * (self.body_w + self.gap) > self.bin_base[0] - 2 * BIN.t:
            out.append("số thân / thùng quá nhiều")
        return out


# ----------------------------------------------------------------------------- lane parts
# Lane-local coordinates: X downhill along the support axis from the entry beam, Y = distance from
# the outer post axis (0 .. half_w), Z normal to the slope (support axis at Z = 0). Placed with
# SheetRackBuilder.place, which flips Y (the outer side of a lane is on its left going downhill).
def make_strip(s: SheetRackSpec) -> Part.Shape:
    x0, y0, z0, t, h, W, L = s.sheet_end_clear, s.rim_y, fr.R, s.sheet_t, s.rim_h, s.strip_w, s.sheet_l
    parts = [Part.makeBox(L, W, t, Vector(x0, y0, z0)),
             Part.makeBox(t, W, h, Vector(x0, y0, z0)),
             Part.makeBox(t, W, h, Vector(x0 + L - t, y0, z0)),
             Part.makeBox(L, t, h, Vector(x0, y0, z0))]
    return parts[0].fuse(parts[1:]).removeSplitter()


def make_edge_v(s: SheetRackSpec) -> Part.Shape:
    """Angle on the cut edge: one leg under the sheet, the other up outside the edge."""
    leg, t = s.edge_v
    x0, y1, z0 = s.sheet_end_clear, s.rim_y + s.strip_w, fr.R
    a = Part.makeBox(s.sheet_l, leg, t, Vector(x0, y1 + t - leg, z0 - t))
    b = Part.makeBox(s.sheet_l, t, leg, Vector(x0, y1, z0 - t))
    return a.fuse(b).removeSplitter()


def liner_size(s: SheetRackSpec) -> Tuple[float, float]:
    """UHMW-PE lining to add if the bins are heavy to push (length, width), 1 mm play all round."""
    return s.sheet_l - 2 * s.sheet_t - 2.0, math.floor(s.lane_clear - 2.0)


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

    beam_tee_code = TEE  # HJ-1: carries the sheet, must not turn or slide on the beam

    def lane_frame(self, lane: str) -> Placement:
        """Lane-local -> global. Lane B is lane A turned 180 deg about the rack centre."""
        s = self.s
        c, sn = math.cos(s.a), math.sin(s.a)
        if lane == "A":
            return Placement(Vector(0, s.half_w, s.z_g), rot_cols(Vector(c, 0, -sn), Vector(sn, 0, c)))
        return Placement(Vector(s.lp, s.half_w, s.z_g), rot_cols(Vector(-c, 0, -sn), Vector(-sn, 0, c)))

    def place(self, shape: Part.Shape, lane: str) -> Part.Shape:
        """Lane-local part (Y from the outer post) to its place in the rack."""
        flipped = shape.mirror(Vector(0, self.s.half_w / 2.0, 0), Vector(0, 1, 0))
        return mj.tf(flipped, self.lane_frame(lane))

    # ------------------------------------------------------------ frame
    def post(self, x: float, y: float, top: float, tag: str, plug: bool):
        s = self.s
        self.pipe(tag, Vector(x, y, s.foot_z), Vector(x, y, top))
        self.add("LFM60", FOOT, mj.tf(ACC_BY_CODE[FOOT].build(), Placement(Vector(x, y, 0), Rotation())),
                 FOOT_COLOR, "foot")
        self.add("BS2808S", INSERT, mj.tf(ACC_BY_CODE[INSERT].build(),
                                          Placement(Vector(x, y, s.foot_z - 1.5), Rotation())), FOOT_COLOR, "foot")
        self.count(FOOT)
        self.count(INSERT)
        if plug:
            cap = mj.tf(ACC_BY_CODE[PLUG].build(), Placement(Vector(), Rotation(Vector(1, 0, 0), 180)))
            self.add("EC_D28", PLUG, mj.tf(cap, Placement(Vector(x, y, top + 3.0), Rotation())), PLUG_COLOR, "cap")
            self.count(PLUG)

    def elbow(self, x: float, y: float, sy: float):
        """VMC-HJ-90W on a post top, arm along sy * Y."""
        pl = Placement(Vector(x, y, self.s.z_g), rot_cols(Vector(0, sy, 0), Vector(0, 0, -1)))
        self.joint_at(ELBOW, pl, Vector(self.s.lp / 2.0 - x, 0, 0))

    def frame(self):
        s = self.s
        lp, ym, W = s.lp, s.half_w, s.width
        g_end = s.z_g - fr.STOP
        # (end x, step into the rack, outer post on the high side, outer post on the low side)
        for x, sx, y_hi, y_lo, end in ((0.0, 1, W, 0.0, "đầu 1"), (lp, -1, 0.0, W, "đầu 2")):
            s_hi = 1.0 if y_hi < ym else -1.0  # from the high outer post towards the middle
            self.post(x, y_hi, g_end, "cột ngoài phía cao", False)
            self.post(x, ym, g_end, "cột giữa", False)
            self.post(x, y_lo, s.z_p + s.post_over, "cột ngoài phía thấp", True)
            # G half beam (entry, high)
            self.elbow(x, y_hi, s_hi)
            self.elbow(x, ym, -s_hi)
            self.pipe(f"thanh ngang G {end} (đầu vào, cao)", Vector(x, y_hi + s_hi * fr.STOP, s.z_g),
                      Vector(x, ym - s_hi * fr.STOP, s.z_g))
            # P half beam (exit, low)
            code, deg = fr._corner_set({(sx, 0), (0, -1 if y_lo > ym else 1)})
            self.joint(code, (x, y_lo), s.z_p, deg)
            self.joint(TEE, (x, ym), s.z_p, 90.0 if y_lo > ym else -90.0)
            s_lo = 1.0 if y_lo < ym else -1.0
            self.pipe(f"thanh ngang P {end} (đầu ra, thấp)", Vector(x, y_lo + s_lo * fr.STOP, s.z_p),
                      Vector(x, ym - s_lo * fr.STOP, s.z_p))
            # side rail on the high outer post
            self.joint(TEE, (x, y_hi), s.z_p, 0.0 if sx > 0 else 180.0)
            # bottom frame
            z = s.bottom_beam_z
            for y in (0.0, W):
                code, deg = fr._corner_set({(sx, 0), (0, 1 if y == 0 else -1)})
                self.joint(code, (x, y), z, deg)
            self.joint("HJ-4", (x, ym), z, 90.0)
            for y0, y1 in ((0.0, ym), (ym, W)):
                self.pipe(f"thanh ngang giằng đáy {end}", Vector(x, y0 + fr.STOP, z), Vector(x, y1 - fr.STOP, z))
        for z, tag in ((s.bottom_beam_z, "giằng đáy"), (s.z_p, "khung trên")):
            for y in (0.0, W):
                self.pipe(f"thanh dọc {tag}", Vector(fr.STOP, y, z), Vector(lp - fr.STOP, y, z))

    def lane(self, lane: str):
        s = self.s
        c, sn = math.cos(s.a), math.sin(s.a)
        hi_x, lo_x = (0.0, s.lp) if lane == "A" else (s.lp, 0.0)
        down = Vector(c if lane == "A" else -c, 0, -sn)
        for y in s.supports_y(lane):
            p0 = self.beam_tee(hi_x, y, s.z_g, down)
            p1 = self.beam_tee(lo_x, y, s.z_p, down * -1.0)
            self.pipe(f"ống đỡ tấm làn {lane}", p0, p1)
        for name, label, shape, color, group in (
                ("Sheet", f"Tấm inox làn {lane} ({s.sheet_l:g} x {s.strip_w:.1f}, viền {s.rim_h:g})", make_strip(s),
                 SHEET_COLOR, "sheet"),
                ("EdgeV", f"Nẹp V{s.edge_v[0]:g}x{s.edge_v[1]:g} mép cắt L={s.sheet_l:g}", make_edge_v(s), TRIM_COLOR, "trim")):
            self.add(f"{name}_{lane}", label, self.place(shape, lane), color, group)

    def bins(self):
        s = self.s
        yc = s.rim_y + (s.sheet_t + s.strip_w) / 2.0
        tub, body = BIN.build(), make_body(s)
        pitch = s.body_w + s.gap
        for lane, n in zip(("A", "B"), s.fill):
            for i in range(n):
                at = Placement(Vector(s.s_bin - i * s.bin_pitch, yc, s.top_off + 0.3), Rotation())
                self.add(f"Bin_{lane}", f"Thùng A3 làn {lane} #{i + 1}", self.place(mj.tf(tub, at), lane), BIN.color, "crate")
                for k in range(s.per_bin):
                    x = (k - s.per_bin / 2.0) * pitch + s.gap / 2.0
                    inner = Placement(Vector(x, 0, BIN.t + 0.3), Rotation())
                    self.add(f"Body_{lane}", f"Thân door closer {lane} thùng {i + 1} #{k + 1}",
                             self.place(mj.tf(mj.tf(body, inner), at), lane), BODY_COLOR, "crate")

    def build(self) -> List[Dict]:
        self.frame()
        for lane in ("A", "B"):
            self.lane(lane)
        self.bins()
        self.drill_pipes()
        return self.comps
