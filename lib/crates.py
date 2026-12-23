"""Solid-wall plastic crates ("thùng nhựa đặc / sóng nhựa bít") from lamsachmoitruong.net.

Only the outer size L x W x H is published, so each crate is a parametric, simplified
model in one of three styles seen in the product photos:

- "ribbed": industrial stacking crate, slight draft, top rim, vertical ribs and
  horizontal bands outside, hand holes on the short ends.
- "tub":    nestable tub, strong draft, flared rim with grip tabs on the short ends.
- "tray":   low tray, like "tub" without grips.
- "bin":    stackable parts bin ("khay linh kiện"): open top, front wall cut down to
            ~40 % of the height with a sloped side edge, label lip on the front.
            For bins L is the depth (front to back, along X), W the front width.

Origin: centre of the bottom, X along the length L, Y along the width W, Z up.
"""

from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple

from FreeCAD import Vector
import Part

HDPE = 0.95e-3  # g/mm3


def rrect(l, w, r, z):
    """Closed wire: rectangle l x w centred on the Z axis at height z, corner radius r."""
    r = max(0.5, min(r, l / 2 - 0.5, w / 2 - 0.5))
    x, y = l / 2 - r, w / 2 - r
    p = Part.makePolygon([Vector(-x, -y, z), Vector(x, -y, z), Vector(x, y, z), Vector(-x, y, z), Vector(-x, -y, z)])
    return p.makeOffset2D(r, 0, False, False, False)


def frustum(l0, w0, z0, l1, w1, z1, r):
    return Part.makeLoft([rrect(l0, w0, r, z0), rrect(l1, w1, r, z1)], True)


def slab(l, w, r, z0, z1):
    return Part.Face(rrect(l, w, r, z0)).extrude(Vector(0, 0, z1 - z0))


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, Vector(x0, y0, z0))


@dataclass
class Crate:
    code: str
    name: str
    L: float
    W: float
    H: float
    style: str  # ribbed | tub | tray | bin
    note: str = ""
    wheels: int = 0  # number of casters under the crate (H counts them)
    color: Tuple[float, float, float] = (0.13, 0.33, 0.80)
    aliases: Tuple[str, ...] = ()  # same outer size sold under other codes (maker in note)
    source: str = "lamsachmoitruong.net"

    # ---- derived geometry -------------------------------------------------
    @property
    def t(self):  # wall thickness
        return 2.5 if max(self.L, self.W) < 400 else 3.0

    def body_height(self):
        return self.H - (self.caster_h if self.wheels else 0.0)

    caster_h = 100.0

    def params(self):
        """(rim width, rim height, grip length, draft per side)."""
        h = self.body_height()
        if self.style == "ribbed":
            return 6.0, 10.0, 0.0, max(3.0, 0.03 * h)
        if self.style == "tub":
            return 6.0, 4.0, 14.0 if self.L >= 200 else 10.0, max(8.0, 0.12 * h)
        return 5.0, 3.0, 0.0, max(3.0, 0.08 * h)  # tray

    def build(self) -> Part.Shape:
        if self.style == "bin":
            return self._bin()
        rw, rh, grip, d = self.params()
        h, t = self.body_height(), self.t
        z0 = self.caster_h if self.wheels else 0.0
        lt, wt = self.L - 2 * (rw + grip), self.W - 2 * rw  # body outside at the top
        lb, wb = lt - 2 * d, wt - 2 * d  # body outside at the bottom
        r = min(30.0, 0.08 * min(lt, wt))
        outer = frustum(lb, wb, z0, lt, wt, z0 + h - rh, r)
        rim = slab(self.L, self.W, r + rw, z0 + h - rh, z0 + h)
        if grip:  # flared grip tabs on the short ends, slightly thicker
            rim = rim.fuse([box(-self.L / 2, -lt / 2 + 1, -wt * 0.3, wt * 0.3, z0 + h - rh - 3, z0 + h),
                            box(lt / 2 - 1, self.L / 2, -wt * 0.3, wt * 0.3, z0 + h - rh - 3, z0 + h)])
        s = outer.fuse(rim)
        if self.style == "ribbed":
            s = s.fuse(self._ribs(lb, wb, lt, wt, z0, h - rh))
        cavity = frustum(lb - 2 * t, wb - 2 * t, z0 + t, self.L - 2 * (rw + grip) - 2 * t + 0.0, wt - 2 * t,
                         z0 + h + 1.0, max(2.0, r - t))
        s = s.cut(cavity)
        if self.style == "ribbed" and h >= 90:
            s = s.cut(self._hand_holes(lt, wt, z0 + h - rh))
        try:
            s = s.removeSplitter()
        except Exception:
            pass
        if self.wheels:
            return Part.makeCompound([s] + self._casters(lb, wb))
        return s

    def _bin(self) -> Part.Shape:
        L, W, H, t = self.L, self.W, self.H, self.t
        hf, xs = 0.42 * H, 0.38 * L  # front wall height, where the sloped edge meets the top
        x0 = 5.0  # label lip sits in front of the wall, inside the overall depth
        side = [(x0, 0), (L, 0), (L, H), (xs, H), (x0, hf)]
        wire = Part.makePolygon([Vector(x, -W / 2, z) for x, z in side] + [Vector(x0, -W / 2, 0)])
        s = Part.Face(wire).extrude(Vector(0, W, 0))
        cav = box(x0 + t, L - t, -W / 2 + t, W / 2 - t, t, H + 10)
        s = s.cut(cav)
        # label lip on the front wall and a rim along the sloped side edges
        lip = box(0.0, x0, -W / 2 + 12, W / 2 - 12, hf - 18, hf)
        lip = lip.cut(box(1.5, x0 - 1.0, -W / 2 + 14, W / 2 - 14, hf - 16, hf + 1))
        s = s.fuse(lip)
        # stacking ribs on the side walls
        for x in (0.55 * L, 0.8 * L):
            for sg in (1, -1):
                y0, y1 = sorted((sg * W / 2, sg * (W / 2 - 3.0)))
                s = s.fuse(box(x - 1.5, x + 1.5, y0 * 1.0 if sg < 0 else y0, y1, t, H - 2))
        # move origin to the centre of the bottom, like the other crates
        s.translate(Vector(-L / 2, 0, 0))
        try:
            s = s.removeSplitter()
        except Exception:
            pass
        return s

    def _ribs(self, lb, wb, lt, wt, z0, hb) -> List[Part.Shape]:
        """Vertical ribs (outer face plumb with the body top) and horizontal bands."""
        out = []
        dep = 4.0
        for side, half_other, n_len in (("x", wt / 2, lt), ("y", lt / 2, wt)):
            n = max(2, int(n_len // 70))
            for k in range(1, n):
                c = -n_len / 2 + n_len * k / n
                inner = (half_other - (lt - lb) / 2) - 1.0  # reaches into the wall at the bottom
                for sg in (1, -1):
                    if side == "x":
                        y0, y1 = sorted((sg * inner, sg * (half_other + dep)))
                        out.append(box(c - 1.5, c + 1.5, y0, y1, z0, z0 + hb))
                    else:
                        x0, x1 = sorted((sg * inner, sg * (half_other + dep)))
                        out.append(box(x0, x1, c - 1.5, c + 1.5, z0, z0 + hb))
        bands = [0.5] if hb < 280 else [0.35, 0.68]
        if hb < 90:
            bands = []
        for f in bands:
            zb = z0 + hb * f
            k = f  # body outside at that height, by linear draft
            lz, wz = lb + (lt - lb) * k, wb + (wt - wb) * k
            ring = slab(lt + 2 * dep, wt + 2 * dep, 10.0, zb, zb + 6.0).cut(slab(lz - 2.0, wz - 2.0, 8.0, zb - 1, zb + 7))
            out.append(ring)
        # bottom skirt
        out.append(slab(lb + 2.0, wb + 2.0, 8.0, z0, z0 + 6.0).cut(slab(lb - 2 * self.t - 20, wb - 2 * self.t - 20, 6.0, z0 - 1, z0 + 0.5)))
        return out

    def _hand_holes(self, lt, wt, z_rim):
        w = min(110.0, 0.4 * wt)
        hh = 28.0 if self.body_height() >= 140 else 20.0
        zc = z_rim - 12.0 - hh / 2
        cuts = []
        for sg in (1, -1):
            x0, x1 = sorted((sg * (lt / 2 - 40.0), sg * (lt / 2 + 20.0)))
            slot = box(x0, x1, -w / 2 + hh / 2, w / 2 - hh / 2, zc - hh / 2, zc + hh / 2)
            for y in (-w / 2 + hh / 2, w / 2 - hh / 2):
                slot = slot.fuse(Part.makeCylinder(hh / 2, x1 - x0, Vector(x0, y, zc), Vector(1, 0, 0)))
            cuts.append(slot)
        return cuts

    def _casters(self, lb, wb) -> List[Part.Shape]:
        """Simplified swivel casters (top plate, fork, Ø75 wheel) under the bottom."""
        out = []
        ch, rwh = self.caster_h, 37.5
        pts = [(sx * (lb / 2 - 55), sy * (wb / 2 - 55)) for sx in (1, -1) for sy in (1, -1)] + [(0.0, 0.0)]
        for x, y in pts[: self.wheels]:
            plate = box(x - 40, x + 40, y - 30, y + 30, ch - 4, ch)
            fork = box(x - 20, x + 20, y - 18, y - 15, rwh, ch - 4).fuse(box(x - 20, x + 20, y + 15, y + 18, rwh, ch - 4))
            wheel = Part.makeCylinder(rwh, 25, Vector(x, y - 12.5, rwh), Vector(0, 1, 0))
            axle = Part.makeCylinder(4, 36, Vector(x, y - 18, rwh), Vector(0, 1, 0))
            out.append(plate.fuse([fork, axle]).removeSplitter())
            out.append(wheel)
        return out


# Codes, names and outer sizes from the "Thùng nhựa đặc cùng loại" table (12/2026).
CRATES: List[Crate] = [
    Crate("D330", "Thùng nhựa đặc D330", 330, 330, 100, "ribbed"),
    Crate("H190", "Thùng nhựa đặc H190", 610, 420, 190, "ribbed"),
    Crate("H110", "Thùng nhựa đặc H110", 530, 430, 110, "ribbed"),
    Crate("H150", "Thùng nhựa đặc H150", 610, 420, 150, "ribbed"),
    Crate("H250", "Thùng nhựa đặc H250", 610, 420, 250, "ribbed"),
    Crate("H310", "Thùng nhựa đặc H310", 610, 420, 310, "ribbed"),
    Crate("H100", "Thùng nhựa đặc H100", 610, 420, 100, "ribbed", "trang chi tiết ghi nhầm cao 190; lấy 100 theo bảng"),
    Crate("H390", "Thùng nhựa đặc H390", 610, 420, 390, "ribbed"),
    Crate("H202", "Thùng nhựa đặc H202", 600, 385, 202, "tub", "hàng thật có quai sắt; model không có quai"),
    Crate("H160", "Thùng nhựa đặc H160", 370, 305, 160, "tub"),
    Crate("H80", "Thùng nhựa đặc H80", 235, 155, 80, "tub", aliases=("A4",)),
    Crate("H136", "Thùng nhựa đặc H136", 360, 280, 136, "tub", aliases=("A7",)),
    Crate("H200", "Thùng nhựa đặc H200", 630, 420, 200, "ribbed"),
    Crate("H120", "Thùng nhựa đặc H120", 455, 270, 120, "ribbed", aliases=("B2",)),
    Crate("H182", "Thùng nhựa đặc H182", 460, 330, 182, "ribbed", aliases=("B3",)),
    Crate("H170", "Thùng nhựa đặc H170", 510, 340, 170, "ribbed", aliases=("B4",)),
    Crate("H252", "Thùng nhựa đặc H252", 438, 293, 252, "ribbed", aliases=("B6",)),
    Crate("H125", "Thùng nhựa đặc H125", 370, 280, 125, "tub", aliases=("B7",)),
    Crate("H220", "Thùng nhựa đặc H220", 520, 424, 220, "ribbed", "ảnh ghi 515 x 430 x 225; lấy theo bảng", aliases=("B8",)),
    Crate("H115", "Thùng nhựa đặc H115", 495, 395, 115, "ribbed", aliases=("B9",)),
    Crate("H235", "Thùng nhựa đặc H235", 495, 395, 235, "tub", aliases=("B10",)),
    Crate("D350", "Thùng nhựa đặc D350", 350, 250, 100, "ribbed"),
    Crate("D480", "Thùng nhựa đặc D480", 480, 380, 200, "ribbed"),
    Crate("H42", "Thùng nhựa đặc H42", 300, 208, 42, "tray"),
    Crate("H430", "Thùng nhựa đặc 5 bánh xe H430", 780, 530, 430, "ribbed",
          "cao 430 tính cả bánh xe (giả định bánh Ø75, cao 100); ảnh có nắp, model không có nắp", wheels=5),
    # A-series asked by name (12/2026)
    Crate("A2", "Thùng nhựa A2 (Nhựa Bình Thuận)", 600, 385, 220, "tub",
          "hàng thật có quai sắt; model không có quai. Bình Thuận Plastics bán A2 cỡ 610 x 380 x 206",
          source="nhuabinhthuan.com.vn"),
    Crate("A3", "Thùng nhựa đặc A3 (Nhựa Phú An)", 370, 305, 150, "tub",
          "trong 325 x 270 x 140, 830 g (PP). Nhựa Bình Thuận bán A3 cỡ 378 x 305 x 153",
          source="phuanplastic.com.vn"),
    Crate("A6", "Thùng nhựa A6 / khay linh kiện A6 (Nhựa Bình Thuận)", 240, 155, 125, "bin",
          "cùng cỡ với Khay đựng ốc vít H125 của lamsachmoitruong.net", source="nhuabinhthuan.com.vn"),
    Crate("A8", "Thùng nhựa A8 / khay linh kiện A8 (Nhựa Bình Thuận)", 354, 210, 143, "bin",
          "cùng cỡ với Khay đựng ốc vít H143 của lamsachmoitruong.net", source="nhuabinhthuan.com.vn"),
]
