"""Build, check and export Logiform metal joints: H-xx parts and HJ-xx sets.

Usage:
  freecadcmd scripts/build_metal_joints.py
  JOINT_CODES=H-1,HJ-1 freecadcmd scripts/build_metal_joints.py   (subset, no gallery)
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

from lib.export_utils import _rasterize_panel, _write_png_rgb, export_assembly, export_single_part
from lib.metal_joints import (
    PARTS,
    PLASTIC_DENSITY,
    SET_ONLY_PARTS,
    SETS,
    STEEL_DENSITY,
    build_set,
    part_info,
    part_shape,
)

PART_COLOR = (0.30, 0.33, 0.39)


def _interference(comps):
    worst, pair = 0.0, ""
    for i in range(len(comps)):
        for j in range(i + 1, len(comps)):
            a, b = comps[i]["shape"], comps[j]["shape"]
            if not a.BoundBox.intersect(b.BoundBox):
                continue
            v = a.common(b).Volume
            if v > worst:
                worst, pair = v, f"{comps[i]['label']} / {comps[j]['label']}"
    return worst, pair


def _tess(comps, tol=0.2):
    out = []
    for c in comps:
        verts, tris = c["shape"].tessellate(tol)
        out.append((np.array([[v.x, v.y, v.z] for v in verts], dtype=np.float64),
                    np.array(tris, dtype=np.int32), c["color"], (0.0, 0.0, 0.0)))
    return out


def _gallery(items, path, cols=6, pw=320, ph=280):
    from build_placon import _label_gallery

    n_rows = (len(items) + cols - 1) // cols
    canvas = np.full((n_rows * ph, cols * pw, 3), 247, dtype=np.uint8)
    labels = []
    for k, (t1, t2, comps) in enumerate(items):
        panel = _rasterize_panel(_tess(comps), pw, ph, (-0.9, -1.25, 0.8), (0.0, 0.0, 1.0), pad_frac=0.16)
        x, y = (k % cols) * pw, (k // cols) * ph
        canvas[y : y + ph, x : x + pw] = panel
        labels.append([x, y, t1, t2])
    _write_png_rgb(path, canvas)
    _label_gallery(path, {"path": path, "labels": labels, "w": pw, "h": ph})
    print(f"  Gallery: {os.path.relpath(path, REPO_ROOT)}", flush=True)


def main() -> None:
    sys._placon_build_done = True  # importing build_placon must not rebuild the tracks
    wanted = [c for c in os.environ.get("JOINT_CODES", "").split(",") if c]
    parts = [c for c in PARTS if not wanted or c in wanted]
    sets = [c for c in SETS if not wanted or c in wanted]
    part_dir = os.path.join(REPO_ROOT, "models", "joints", "parts")
    set_dir = os.path.join(REPO_ROOT, "models", "joints", "sets")
    failed, rows, part_items, set_items = [], [], [], []

    print(f"=== Building {len(parts)} metal joint parts ===", flush=True)
    for code in sorted(parts, key=lambda c: (int("".join(ch for ch in c[2:] if ch.isdigit()) or 0), c)):
        shape = part_shape(code)
        info = part_info(code)
        mass = shape.Volume * STEEL_DENSITY
        bb = shape.BoundBox
        ok = shape.isValid() and len(shape.Solids) == 1
        if not ok:
            failed.append(code)
        w = info["weight_g"]
        cmp = f"catalogue {w:g} g, {100 * mass / w:5.1f}%" if w else "set-only part, no catalogue weight"
        print(f"  [{'OK' if ok else 'CHECK'}] {code:7s} mass={mass:6.1f} g ({cmp}) "
              f"bbox={bb.XLength:.1f}x{bb.YLength:.1f}x{bb.ZLength:.1f}", flush=True)
        export_single_part(code, shape, part_dir, export_stl=False)
        rows.append({"code": code, "mass_g": round(mass, 1), "catalogue_g": w or None,
                     "bbox": [round(bb.XLength, 1), round(bb.YLength, 1), round(bb.ZLength, 1)],
                     "set_only": code in SET_ONLY_PARTS, "note": info["note"], "assumed": info["assumed"]})
        part_items.append((code, f"{mass:.0f} g" + (f" (cat. {w:g} g)" if w else " (chỉ có trong bộ)"),
                           [{"shape": shape, "color": PART_COLOR}]))

    print(f"=== Building {len(sets)} metal joint sets ===", flush=True)
    set_rows = []
    for code in sets:
        comps = build_set(code)
        bad = [c["label"] for c in comps if not (c["shape"].isValid() and c["shape"].Solids)]
        ov, pair = _interference(comps)
        steel = sum(c["shape"].Volume for c in comps if c["group"] in ("joint", "fastener")) * STEEL_DENSITY
        ok = not bad and ov < 1e-3
        if not ok:
            failed.append(code)
        counts = {}
        for c in comps:
            counts[c["label"]] = counts.get(c["label"], 0) + 1
        bom = ", ".join(f"{n}× {k}" for k, n in counts.items())
        print(f"  [{'OK' if ok else 'CHECK'}] {code:7s} {bom}; steel={steel:6.1f} g; "
              f"max overlap={ov:.4f} mm3 {pair if ov >= 1e-3 else ''} {'invalid: ' + ', '.join(bad) if bad else ''}",
              flush=True)
        export_assembly(code, comps, set_dir, export_stl=False)
        set_rows.append({"code": code, "bom": counts, "steel_mass_g": round(steel, 1),
                         "note": SETS[code]["note"]})
        set_items.append((code, SETS[code]["note"], comps))

    if not wanted:
        os.makedirs(part_dir, exist_ok=True)
        with open(os.path.join(REPO_ROOT, "models", "joints", "specs.json"), "w", encoding="utf-8") as f:
            json.dump({"parts": rows, "sets": set_rows}, f, ensure_ascii=False, indent=1)
        print("=== Rendering galleries ===", flush=True)
        _gallery(part_items, os.path.join(REPO_ROOT, "docs", "images", "metal_joint_parts.png"))
        _gallery(set_items, os.path.join(REPO_ROOT, "docs", "images", "metal_joint_sets.png"))

    if failed:
        raise RuntimeError(f"Checks failed for: {', '.join(failed)}")


# freecadcmd both imports this file and runs it as __main__: build only once.
if __name__ in ("__main__", "build_metal_joints") and not getattr(sys, "_joints_build_done", False):
    sys._joints_build_done = True
    try:
        main()
    except Exception:
        import traceback

        traceback.print_exc()
        sys.exit(1)
