"""Build, check and export the steel Placon roller track series.

Usage:
  freecadcmd scripts/build_placon.py
  PLACON_LENGTH=500 PLACON_CODES=PL-401F_WM,PL-731F_WL freecadcmd scripts/build_placon.py
"""

import json
import os
import subprocess
import sys
import tempfile

if sys.__stdout__ is not None:
    sys.stdout = sys.__stdout__
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

import numpy as np

from lib.export_utils import _rasterize_panel, _write_png_rgb, export_assembly
from lib.placon import STEEL_SPECS, build_placon, check_against_catalogue

DEFAULT_LENGTH = 1000.0
PREVIEW_LENGTH = 180.0


def _interference(comps):
    worst = 0.0
    for i in range(len(comps)):
        for j in range(i + 1, len(comps)):
            a, b = comps[i]["shape"], comps[j]["shape"]
            for sa in a.Solids:
                for sb in b.Solids:
                    if sa.BoundBox.intersect(sb.BoundBox):
                        worst = max(worst, sa.common(sb).Volume)
    return worst


def _tess(comps):
    out = []
    for c in comps:
        verts, tris = c["shape"].tessellate(0.15)
        out.append(
            (
                np.array([[v.x, v.y, v.z] for v in verts], dtype=np.float64),
                np.array(tris, dtype=np.int32),
                c["color"],
                c["explode_vec"],
            )
        )
    return out


def _label_gallery(path, labels):
    code = r'''
import json, sys
from PIL import Image, ImageDraw, ImageFont
m = json.loads(sys.argv[1])
im = Image.open(m["path"]).convert("RGB")
d = ImageDraw.Draw(im)
fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 17)
fr = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
for x, y, t1, t2 in m["labels"]:
    d.text((x + 12, y + 10), t1, fill=(15, 23, 42), font=fb)
    d.text((x + 12, y + 32), t2, fill=(71, 85, 105), font=fr)
    d.rectangle([(x, y), (x + m["w"] - 1, y + m["h"] - 1)], outline=(203, 213, 225), width=1)
im.save(m["path"])
'''
    with tempfile.NamedTemporaryFile("w", suffix=".py", encoding="utf-8", delete=False) as tmp:
        tmp.write(code)
        script = tmp.name
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("PYTHONHOME", "PYTHONPATH", "LD_LIBRARY_PATH", "PATH_TO_FREECAD_LIBDIR")
    }
    try:
        subprocess.run(["python3", script, json.dumps(labels)], env=env, check=True)
    finally:
        os.remove(script)


def main() -> None:
    length = float(os.environ.get("PLACON_LENGTH", DEFAULT_LENGTH))
    codes = [c for c in os.environ.get("PLACON_CODES", "").split(",") if c] or list(STEEL_SPECS)
    out_dir = os.path.join(REPO_ROOT, "models", "placon", "steel")
    os.makedirs(out_dir, exist_ok=True)

    rows = []
    failed = []
    print(f"=== Building {len(codes)} steel Placon tracks, length {length:.0f} mm ===", flush=True)
    for code in codes:
        spec = STEEL_SPECS[code]
        comps = build_placon(spec, length)
        valid = all(c["shape"].isValid() for c in comps)
        overlap = _interference(comps)
        problems = check_against_catalogue(spec, comps)
        n_axles = len(comps[2]["shape"].Solids)
        status = "OK" if valid and overlap < 1e-3 and not problems else "CHECK"
        if status != "OK":
            failed.append(code)
        print(
            f"  [{status}] {code:11s} W={spec.width:5.1f} H={spec.side_h:4.1f} "
            f"Ø{spec.roller_d:4.1f}x{spec.roller_len:4.1f} P={spec.pitch:5.1f} "
            f"axle Ø{spec.axle_d} rollers={len(comps[1]['shape'].Solids):3d} "
            f"valid={valid} overlap={overlap:.4f} {'; '.join(problems)}",
            flush=True,
        )
        export_assembly(code, comps, out_dir, export_stl=False)
        rows.append(
            {
                "code": code,
                "old_code": spec.old_code,
                "width": spec.width,
                "side_h": spec.side_h,
                "axle_z": spec.axle_z,
                "top_h": spec.top_h,
                "roller_d": spec.roller_d,
                "roller_len": spec.roller_len,
                "pitch": spec.pitch,
                "kind": spec.kind,
                "axle_d": spec.axle_d,
                "axles": n_axles,
                "assumed": spec.assumed,
                "note": spec.note,
            }
        )

    with open(os.path.join(out_dir, "specs.json"), "w", encoding="utf-8") as f:
        json.dump({"length_mm": length, "parts": rows}, f, ensure_ascii=False, indent=1)

    if set(codes) == set(STEEL_SPECS):
        print("=== Rendering gallery ===", flush=True)
        cols, pw, ph = 4, 400, 300
        n_rows = (len(codes) + cols - 1) // cols
        canvas = np.full((n_rows * ph, cols * pw, 3), 247, dtype=np.uint8)
        labels = []
        for k, code in enumerate(codes):
            spec = STEEL_SPECS[code]
            comps = build_placon(spec, PREVIEW_LENGTH)
            panel = _rasterize_panel(
                _tess(comps), pw, ph, (1.0, -1.15, 0.8), (0.0, 0.0, 1.0), pad_frac=0.17
            )
            x, y = (k % cols) * pw, (k // cols) * ph
            canvas[y : y + ph, x : x + pw] = panel
            labels.append(
                [x, y, code, f"W{spec.width:g} · Ø{spec.roller_d:g}×{spec.roller_len:g} · P{spec.pitch:g}"]
            )
        img = os.path.join(REPO_ROOT, "docs", "images", "placon_steel.png")
        _write_png_rgb(img, canvas)
        _label_gallery(img, {"path": img, "labels": labels, "w": pw, "h": ph})
        print(f"  Gallery: {os.path.relpath(img, REPO_ROOT)}", flush=True)

    if failed:
        raise RuntimeError(f"Checks failed for: {', '.join(failed)}")


# freecadcmd both imports this file and runs it as __main__: build only once.
if __name__ in ("__main__", "build_placon") and not getattr(sys, "_placon_build_done", False):
    sys._placon_build_done = True
    try:
        main()
    except Exception:
        import traceback

        traceback.print_exc()
        sys.exit(1)
