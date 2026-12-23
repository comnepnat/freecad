"""Build, check and export Logiform accessories, adjusters, plastic joints and the vimetco Ø28 extras.

Usage:
  freecadcmd scripts/build_accessories.py
  ACC_CODES=MT-5109,M10 freecadcmd scripts/build_accessories.py   (subset, no gallery)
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

from lib.accessories import ACC, DENSITY, SKIPPED, _clean
from lib.plastic_joints import PJ, PJ_SKIPPED
from lib.export_utils import _rasterize_panel, _write_png_rgb, export_single_part

COLORS = {"steel": (0.30, 0.33, 0.39), "plastic": (0.12, 0.12, 0.13), "rubber": (0.10, 0.10, 0.10),
          "steel+plastic": (0.55, 0.57, 0.60), "abs": (0.80, 0.74, 0.60), "elastomer": (0.90, 0.75, 0.10),
          "urethane": (0.90, 0.75, 0.10)}
GALLERY = {"accessories": "accessories.png", "adjusters": "adjusters.png", "vimetco": "vimetco_extras.png",
           "plastic": "plastic_joints.png"}
OUT = {"accessories": ("models", "accessories", "accessories"), "adjusters": ("models", "accessories", "adjusters"),
       "vimetco": ("models", "accessories", "vimetco"), "plastic": ("models", "joints", "plastic")}


def _tess(shape, color, tol=0.2):
    verts, tris = shape.tessellate(tol)
    return [(np.array([[v.x, v.y, v.z] for v in verts], dtype=np.float64),
             np.array(tris, dtype=np.int32), color, (0.0, 0.0, 0.0))]


def _gallery(items, path, cols=6, pw=320, ph=280):
    from build_placon import _label_gallery

    n_rows = (len(items) + cols - 1) // cols
    canvas = np.full((n_rows * ph, cols * pw, 3), 247, dtype=np.uint8)
    labels = []
    for k, (t1, t2, shape, color) in enumerate(items):
        panel = _rasterize_panel(_tess(shape, color), pw, ph, (-0.9, -1.25, 0.8), (0.0, 0.0, 1.0), pad_frac=0.16)
        x, y = (k % cols) * pw, (k // cols) * ph
        canvas[y : y + ph, x : x + pw] = panel
        labels.append([x, y, t1, t2])
    _write_png_rgb(path, canvas)
    _label_gallery(path, {"path": path, "labels": labels, "w": pw, "h": ph})
    print(f"  Gallery: {os.path.relpath(path, REPO_ROOT)}", flush=True)


def main() -> None:
    sys._placon_build_done = True  # importing build_placon must not rebuild the tracks
    wanted = [c for c in os.environ.get("ACC_CODES", "").split(",") if c]
    items = [a for a in ACC + PJ if not wanted or a.code in wanted]
    failed, rows, gal = [], {g: [] for g in GALLERY}, {g: [] for g in GALLERY}

    print(f"=== Building {len(items)} accessories ===", flush=True)
    for a in items:
        try:
            shape = _clean(a.build())
        except Exception as e:  # keep going, report at the end
            print(f"  [FAIL] {a.code}: {e}", flush=True)
            failed.append(a.code)
            continue
        n = len(shape.Solids)
        ok = shape.isValid() and (n >= 1 if a.multi else n == 1) and shape.Volume > 0
        if not ok:
            failed.append(a.code)
        if a.steel_vol:
            mass = a.steel_vol * DENSITY["steel"] + (shape.Volume - a.steel_vol) * DENSITY["plastic"]
        else:
            mass = shape.Volume * DENSITY[a.material]
        bb = shape.BoundBox
        cmp = f"catalogue {a.weight_g:g} g, {100 * mass / a.weight_g:5.1f}%" if a.weight_g else "no catalogue weight"
        print(f"  [{'OK' if ok else 'CHECK'}] {a.code:16s} {a.material:7s} mass={mass:7.1f} g ({cmp}) "
              f"solids={n} bbox={bb.XLength:.1f}x{bb.YLength:.1f}x{bb.ZLength:.1f}", flush=True)
        export_single_part(a.code, shape, os.path.join(REPO_ROOT, *OUT[a.group]), export_stl=False)
        rows[a.group].append({"code": a.code, "group": a.group, "material": a.material, "mass_g": round(mass, 1),
                     "catalogue_g": a.weight_g, "bbox": [round(bb.XLength, 1), round(bb.YLength, 1), round(bb.ZLength, 1)],
                     "note": a.note, "assumed": a.assumed, "site_codes": list(a.site_codes)})
        gal[a.group].append((a.code, f"{mass:.0f} g" + (f" (cat. {a.weight_g:g} g)" if a.weight_g else ""),
                             shape, COLORS[a.material]))

    if not wanted:
        acc_rows = rows["accessories"] + rows["adjusters"] + rows["vimetco"]
        with open(os.path.join(REPO_ROOT, "models", "accessories", "specs.json"), "w", encoding="utf-8") as f:
            json.dump({"parts": acc_rows, "skipped": SKIPPED}, f, ensure_ascii=False, indent=1)
        with open(os.path.join(REPO_ROOT, *OUT["plastic"], "specs.json"), "w", encoding="utf-8") as f:
            json.dump({"parts": rows["plastic"], "skipped": PJ_SKIPPED}, f, ensure_ascii=False, indent=1)
        print("=== Rendering galleries ===", flush=True)
        for g, fn in GALLERY.items():
            if gal[g]:
                _gallery(gal[g], os.path.join(REPO_ROOT, "docs", "images", fn))

    if failed:
        raise RuntimeError(f"Checks failed for: {', '.join(failed)}")


# freecadcmd both imports this file and runs it as __main__: build only once.
if __name__ in ("__main__", "build_accessories") and not getattr(sys, "_acc_build_done", False):
    sys._acc_build_done = True
    try:
        main()
    except Exception:
        import traceback

        traceback.print_exc()
        sys.exit(1)
