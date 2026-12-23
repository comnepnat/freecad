"""Build, check and export the solid-wall plastic crates (lamsachmoitruong.net).

Usage:
  freecadcmd scripts/build_crates.py
  CRATE_CODES=H150,H80 freecadcmd scripts/build_crates.py   (subset, no gallery)
"""

import json
import os
import sys

if sys.__stdout__ is not None:
    sys.stdout = sys.__stdout__
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in (REPO_ROOT, os.path.join(REPO_ROOT, "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np

from lib.crates import CRATES, HDPE
from lib.export_utils import _rasterize_panel, _write_png_rgb, export_single_part

WHEEL_COLOR = (0.15, 0.15, 0.16)


def _tess(shape, color, tol=1.0):
    out = []
    for k, sol in enumerate(shape.Solids):
        verts, tris = sol.tessellate(tol)
        c = color if k == 0 else WHEEL_COLOR
        out.append((np.array([[v.x, v.y, v.z] for v in verts], dtype=np.float64),
                    np.array(tris, dtype=np.int32), c, (0.0, 0.0, 0.0)))
    return out


def _gallery(items, path, cols=5, pw=360, ph=300):
    from build_placon import _label_gallery

    n_rows = (len(items) + cols - 1) // cols
    canvas = np.full((n_rows * ph, cols * pw, 3), 247, dtype=np.uint8)
    labels = []
    for k, (t1, t2, shape, color) in enumerate(items):
        panel = _rasterize_panel(_tess(shape, color), pw, ph, (-0.9, -1.25, 0.8), (0.0, 0.0, 1.0), pad_frac=0.12)
        x, y = (k % cols) * pw, (k // cols) * ph
        canvas[y : y + ph, x : x + pw] = panel
        labels.append([x, y, t1, t2])
    _write_png_rgb(path, canvas)
    _label_gallery(path, {"path": path, "labels": labels, "w": pw, "h": ph})
    print(f"  Gallery: {os.path.relpath(path, REPO_ROOT)}", flush=True)


def main() -> None:
    sys._placon_build_done = True  # importing build_placon must not rebuild the tracks
    wanted = [c for c in os.environ.get("CRATE_CODES", "").split(",") if c]
    items = [c for c in CRATES if not wanted or c.code in wanted]
    out_dir = os.path.join(REPO_ROOT, "models", "crates")
    failed, rows, gal = [], [], []
    print(f"=== Building {len(items)} crates ===", flush=True)
    for c in items:
        shape = c.build()
        body = shape.Solids[0] if c.wheels else shape
        n = len(shape.Solids)
        bb = shape.optimalBoundingBox()  # BoundBox of lofted faces is loose
        size_ok = abs(bb.XLength - c.L) < 0.5 and abs(bb.YLength - c.W) < 0.5 and abs(bb.ZLength - c.H) < 0.5
        ok = shape.isValid() and (n == 1 + 2 * c.wheels) and size_ok
        if not ok:
            failed.append(c.code)
        mass = body.Volume * HDPE
        print(f"  [{'OK' if ok else 'CHECK'}] {c.code:5s} {c.style:6s} {c.L:g}x{c.W:g}x{c.H:g} "
              f"bbox={bb.XLength:.1f}x{bb.YLength:.1f}x{bb.ZLength:.1f} solids={n} body={mass / 1000:.2f} kg", flush=True)
        export_single_part(c.code, shape, out_dir, export_stl=False)
        rows.append({"code": c.code, "name": c.name, "size_mm": [c.L, c.W, c.H], "style": c.style,
                     "wall_mm": c.t, "body_mass_kg_hdpe": round(mass / 1000, 2), "wheels": c.wheels,
                     "aliases": list(c.aliases), "source": c.source, "note": c.note})
        alias = f" (= {', '.join(c.aliases)})" if c.aliases else ""
        gal.append((c.code + alias, f"{c.L:g} x {c.W:g} x {c.H:g}", shape, c.color))
    if not wanted:
        with open(os.path.join(out_dir, "specs.json"), "w", encoding="utf-8") as f:
            json.dump({"source": "lamsachmoitruong.net/thung-nhua-dac-h150/ (bảng Thùng nhựa đặc cùng loại); A2-A8 xem từng mã",
                       "crates": rows}, f, ensure_ascii=False, indent=1)
        print("=== Rendering gallery ===", flush=True)
        _gallery(gal, os.path.join(REPO_ROOT, "docs", "images", "crates.png"))
    if failed:
        raise RuntimeError(f"Checks failed for: {', '.join(failed)}")


# freecadcmd both imports this file and runs it as __main__: build only once.
if __name__ in ("__main__", "build_crates") and not getattr(sys, "_crates_build_done", False):
    sys._crates_build_done = True
    try:
        main()
    except Exception:
        import traceback

        traceback.print_exc()
        sys.exit(1)
