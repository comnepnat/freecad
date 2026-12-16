"""Build, check and export Placon mounts (PM-40xx / PM-80xx) and 40 mm end caps.

Usage:
  freecadcmd scripts/build_placon_mounts.py
  MOUNT_CODES=PM-4010A,PM-8010A freecadcmd scripts/build_placon_mounts.py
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
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)
SCRIPTS = os.path.join(REPO_ROOT, "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import numpy as np
from FreeCAD import Vector
import Part

from lib.export_utils import _rasterize_panel, _write_png_rgb, export_single_part
from lib.placon import STEEL_SPECS, build_placon, make_channel
from lib.placon_mounts import (
    CAP_SPECS,
    MOUNT_SPECS,
    PLASTIC_DENSITY,
    STEEL_DENSITY,
    make_cap,
    make_mount,
    pipe_for,
    track_origin,
)

TRACK_FOR = {40: "PL-401F_WM", 80: "PL-801F_WL"}
MOUNT_COLOR = (0.70, 0.74, 0.80)
PIPE_COLOR = (0.88, 0.86, 0.78)
CAP_COLOR = (0.15, 0.15, 0.16)


def _placed(shape, dx=0.0, dz=0.0):
    s = shape.copy()
    s.translate(Vector(dx, 0, dz))
    return s


def fit_track(spec):
    """Matching Placon channel placed where the mount carries it."""
    track = STEEL_SPECS[TRACK_FOR[spec.track_w]]
    x0, zf = track_origin(spec)
    if spec.kind in ("splice", "splice_tab"):
        length = spec.length + 40.0
    elif spec.kind == "saddle":
        length = 120.0
    else:
        length = spec.cradle_len + 40.0
    return track, length, x0, zf


def check_mount(spec, shape):
    problems = []
    if not shape.isValid() or len(shape.Solids) != 1:
        problems.append(f"invalid ({len(shape.Solids)} solids)")
    track, length, x0, zf = fit_track(spec)
    channel = _placed(make_channel(track, length), x0, zf)
    ov = shape.common(channel).Volume
    if ov > 1e-3:
        problems.append(f"track overlap {ov:.3f} mm3")
    if spec.kind == "double":
        ch2 = _placed(make_channel(track, length), -x0 - length, zf)
        ov2 = shape.common(ch2).Volume
        if ov2 > 1e-3:
            problems.append(f"2nd track overlap {ov2:.3f} mm3")
    pipe = pipe_for(spec)
    pipe_note = ""
    if pipe is not None:
        c, r = pipe
        cyl = Part.makeCylinder(r, 300.0, c + Vector(0, -150.0, 0), Vector(0, 1, 0))
        pov = shape.common(cyl).Volume
        if spec.gap < spec.pipe_d:
            pipe_note = f"clip {spec.gap} on Ø{spec.pipe_d:g} (press fit)"
        elif pov > 1e-3:
            problems.append(f"pipe overlap {pov:.3f} mm3")
        if spec.kind != "splice":
            cov = channel.common(cyl).Volume
            if cov > 1e-3:
                problems.append(f"track hits pipe {cov:.2f} mm3")
    return problems, pipe_note


def preview_components(spec, shape):
    comps = [{"shape": shape, "color": MOUNT_COLOR}]
    track, length, x0, zf = fit_track(spec)
    for c in build_placon(track, min(length, 150.0))[:2]:
        comps.append({"shape": _placed(c["shape"], x0, zf), "color": c["color"]})
    if spec.kind == "double":
        for c in build_placon(track, min(length, 150.0))[:2]:
            comps.append({"shape": _placed(c["shape"], -x0 - min(length, 150.0), zf), "color": c["color"]})
    pipe = pipe_for(spec)
    if pipe is not None:
        c, r = pipe
        comps.append(
            {"shape": Part.makeCylinder(r, 110.0, c + Vector(0, -55.0, 0), Vector(0, 1, 0)),
             "color": PIPE_COLOR}
        )
    return comps


def _tess(comps, tol=0.25):
    out = []
    for c in comps:
        verts, tris = c["shape"].tessellate(tol)
        out.append(
            (
                np.array([[v.x, v.y, v.z] for v in verts], dtype=np.float64),
                np.array(tris, dtype=np.int32),
                c["color"],
                (0.0, 0.0, 0.0),
            )
        )
    return out


def main() -> None:
    sys._placon_build_done = True  # importing build_placon must not rebuild the tracks
    from build_placon import _label_gallery

    wanted = [c for c in os.environ.get("MOUNT_CODES", "").split(",") if c]
    codes = wanted or list(MOUNT_SPECS)
    out_dir = os.path.join(REPO_ROOT, "models", "placon", "mounts")
    cap_dir = os.path.join(REPO_ROOT, "models", "placon", "caps")
    rows, failed, previews = [], [], []

    print(f"=== Building {len(codes)} Placon mounts ===", flush=True)
    for code in codes:
        spec = MOUNT_SPECS[code]
        shape = make_mount(spec)
        problems, pipe_note = check_mount(spec, shape)
        mass = shape.Volume * STEEL_DENSITY
        bb = shape.BoundBox
        status = "OK" if not problems else "CHECK"
        if problems:
            failed.append(code)
        print(
            f"  [{status}] {code:10s} {spec.kind:10s} t={spec.t} mass={mass:6.1f} g "
            f"(catalogue {spec.weight_g:g} g, {100 * mass / spec.weight_g:5.1f}%) "
            f"bbox={bb.XLength:.1f}x{bb.YLength:.1f}x{bb.ZLength:.1f} {pipe_note} {'; '.join(problems)}",
            flush=True,
        )
        export_single_part(code, shape, out_dir, export_stl=False)
        rows.append({
            "code": code, "kind": spec.kind, "track_w": spec.track_w, "pipe_d": spec.pipe_d,
            "sheet_t": spec.t, "mass_g": round(mass, 1), "catalogue_g": spec.weight_g,
            "bbox": [round(bb.XLength, 1), round(bb.YLength, 1), round(bb.ZLength, 1)],
            "note": spec.note, "assumed": spec.assumed,
        })
        previews.append((code, spec, shape))

    print("=== Building end caps ===", flush=True)
    for code, cap in CAP_SPECS.items():
        if wanted and code not in wanted:
            continue
        shape = make_cap(cap)
        mass = shape.Volume * PLASTIC_DENSITY
        ok = shape.isValid() and len(shape.Solids) == 1
        if not ok:
            failed.append(code)
        print(f"  [{'OK' if ok else 'CHECK'}] {code:10s} mass={mass:5.2f} g (catalogue {cap.weight_g} g)", flush=True)
        export_single_part(code, shape, cap_dir, export_stl=False)
        rows.append({"code": code, "kind": "cap", "track_w": 40, "mass_g": round(mass, 2),
                     "catalogue_g": cap.weight_g, "note": cap.note})

    if not wanted:
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "specs.json"), "w", encoding="utf-8") as f:
            json.dump({"parts": rows}, f, ensure_ascii=False, indent=1)

        print("=== Rendering gallery ===", flush=True)
        cols, pw, ph = 5, 360, 300
        n_rows = (len(previews) + cols - 1) // cols
        canvas = np.full((n_rows * ph, cols * pw, 3), 247, dtype=np.uint8)
        labels = []
        for k, (code, spec, shape) in enumerate(previews):
            panel = _rasterize_panel(
                _tess(preview_components(spec, shape)), pw, ph,
                (-0.9, -1.2, 0.85), (0.0, 0.0, 1.0), pad_frac=0.15,
            )
            x, y = (k % cols) * pw, (k // cols) * ph
            canvas[y : y + ph, x : x + pw] = panel
            labels.append([x, y, code, f"{spec.kind} · Placon {spec.track_w} · {spec.weight_g:g} g"])
        img = os.path.join(REPO_ROOT, "docs", "images", "placon_mounts.png")
        _write_png_rgb(img, canvas)
        _label_gallery(img, {"path": img, "labels": labels, "w": pw, "h": ph})
        print(f"  Gallery: {os.path.relpath(img, REPO_ROOT)}", flush=True)

    if failed:
        raise RuntimeError(f"Checks failed for: {', '.join(failed)}")


# freecadcmd both imports this file and runs it as __main__: build only once.
if __name__ in ("__main__", "build_placon_mounts") and not getattr(sys, "_mounts_build_done", False):
    sys._mounts_build_done = True
    try:
        main()
    except Exception:
        import traceback

        traceback.print_exc()
        sys.exit(1)
