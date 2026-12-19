"""Build, validate and export the Ø28 aluminium pipe library (pipes + AJ joint sets).

Run with FreeCAD's Python, e.g.:
    freecadcmd scripts/build_al28.py
    # or, with a conda FreeCAD: FREECAD_LIB=/opt/fc/lib /opt/fc/bin/python scripts/build_al28.py
Optional: AL28_PIPE=ASP-1200 to use another pipe in the demo assemblies.
"""

import os
import sys

if sys.__stdout__ is not None:
    sys.stdout = sys.__stdout__
if os.environ.get("FREECAD_LIB"):
    sys.path.append(os.environ["FREECAD_LIB"])

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

import FreeCAD  # noqa: E402
import json  # noqa: E402  (after FreeCAD: its start-up scripts can drop earlier imports)
from FreeCAD import Vector  # noqa: E402
import numpy as np  # noqa: E402

from lib.al28.config import Al28Config, PIPE_SPECS  # noqa: E402
from lib.al28.fasteners import make_bolt_m6, make_socket_bolt  # noqa: E402
from lib.al28.joints import SET_DEFS, build_set  # noqa: E402
import lib.al28.joints_extra  # noqa: E402,F401  (registers the remaining sets)
from lib.al28.profiles import make_al_pipe, pipe_g_per_m, profile_face  # noqa: E402
from lib.export_utils import (  # noqa: E402
    _rasterize_panel,
    check_interference,
    export_assembly,
    export_single_part,
    validate_shape,
)

CATALOG_G = {  # g per piece, Leanway product photos
    "AJ-01": 26.8, "AJ-04": 61.3, "AJ-09": 47.0, "AJ-13": 47.5, "AJ-13B": 36.3,
    "AJ-45R": 23.4, "AJ-45L": 23.4, "AJ-08": 11.4, "AJ-08A": 11.4,
    "AJ-01B": 16.9, "AJ-03": 67.3, "AJ-05": 16.1, "AJ-05A": 13.4, "AJ-06": 30.9, "AJ-06A": 32.0,
    "AJ-07": 13.6, "AJ-08W": 28.9, "AJ-45W": 47.8, "ACS-70": 52.0,
}
DENSITY_OVERRIDE = {"VMC-EC-D28A": 0.95e-3, "VMC-EC-D28N": 0.95e-3}  # PE/PP plastic caps
PIPE_DEMO_LEN = 1000.0


def export_pipe(code: str, cfg: Al28Config, out_dir: str) -> dict:
    """Pipe FCStd with editable length (Part::Extrusion of the profile) + STEP of 1000 mm."""
    os.makedirs(out_dir, exist_ok=True)
    doc = FreeCAD.newDocument(code.replace("-", "_"))
    prof = doc.addObject("Part::Feature", "Profile")
    prof.Label = f"{code}_Profile"
    prof.Shape = profile_face(PIPE_SPECS[code], cfg)
    ext = doc.addObject("Part::Extrusion", "Pipe")
    ext.Label = code
    ext.Base = prof
    ext.DirMode = "Custom"
    ext.Dir = Vector(0, 0, 1)
    ext.LengthFwd = PIPE_DEMO_LEN
    ext.Solid = True
    doc.recompute()
    fc_path = os.path.join(out_dir, f"{code}.FCStd")
    doc.saveAs(fc_path)
    FreeCAD.closeDocument(doc.Name)
    step_path = os.path.join(out_dir, f"{code}_L{int(PIPE_DEMO_LEN)}.step")
    make_al_pipe(code, PIPE_DEMO_LEN, cfg).exportStep(step_path)
    return {"fcstd": fc_path, "step": step_path}


def _tess(comps, dev=0.12):
    out = []
    for c in comps:
        verts, tris = c["shape"].tessellate(dev)
        out.append((np.array([[v.x, v.y, v.z] for v in verts], dtype=np.float64),
                    np.array(tris, dtype=np.int32), c["color"], c["explode_vec"]))
    return out


def render_sets(set_meshes, out_path: str) -> None:
    from PIL import Image, ImageDraw, ImageFont

    pw, ph, cols = 520, 410, 5
    rows = (len(set_meshes) + cols - 1) // cols
    canvas = Image.new("RGB", (pw * cols, ph * rows + 40), (247, 249, 252))
    d = ImageDraw.Draw(canvas)
    fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
    fr = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    for i, (code, desc, meshes) in enumerate(set_meshes):
        panel = _rasterize_panel(meshes, pw, ph, (1.0, -1.25, 0.8), (0.0, 0.0, 1.0), pad_frac=0.10)
        x, y = (i % cols) * pw, (i // cols) * ph
        canvas.paste(Image.fromarray(panel), (x, y))
        d.rectangle([x, y, x + pw - 1, y + ph - 1], outline=(203, 213, 225), width=1)
        d.text((x + 14, y + 10), code, fill=(15, 23, 42), font=fb)
        d.text((x + 14, y + 34), desc, fill=(71, 85, 105), font=fr)
    d.text((14, ph * rows + 11),
           "Hệ ống nhôm định hình Ø28 – khớp đúc AJ (vỏ Ø33, ống lồng 23 mm), bulông M6 (ACS-70: M8). "
           "Gốc (0,0,0) = giao điểm tâm ống.", fill=(51, 65, 85), font=fr)
    canvas.save(out_path)


def render_profiles(cfg: Al28Config, out_path: str) -> None:
    from PIL import Image, ImageDraw, ImageFont

    codes = list(PIPE_SPECS)
    cw, ch, s = 300, 380, 8.5  # px per mm
    im = Image.new("RGB", (cw * len(codes), ch), (247, 249, 252))
    d = ImageDraw.Draw(im)
    fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
    fr = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    for i, code in enumerate(codes):
        spec = PIPE_SPECS[code]
        face = profile_face(spec, cfg)
        cx, cy = i * cw + cw / 2, 175
        outer = face.OuterWire
        for w in [outer] + [w for w in face.Wires if not w.isSame(outer)]:
            pts = [(cx + p.x * s, cy - p.y * s) for p in w.discretize(Deflection=0.01)]
            d.polygon(pts, fill=(150, 170, 192) if w.isSame(outer) else (247, 249, 252),
                      outline=(40, 52, 70))
        d.text((i * cw + 16, 12), code, fill=(15, 23, 42), font=fb)
        g = pipe_g_per_m(code, cfg)
        d.text((i * cw + 16, 312), f"t = {spec.wall} mm | A = {face.Area:.0f} mm²", fill=(51, 65, 85), font=fr)
        d.text((i * cw + 16, 332), f"Model {g:.0f} g/m | Catalogue {spec.catalog_g_per_m:.0f} g/m",
               fill=(51, 65, 85), font=fr)
        d.line([(i * cw, 0), (i * cw, ch)], fill=(203, 213, 225))
    im.save(out_path)


def main() -> None:
    cfg = Al28Config()
    pipe_code = os.environ.get("AL28_PIPE", "ASP-1120")
    out_root = os.path.join(REPO_ROOT, "models", "al28")
    img_dir = os.path.join(REPO_ROOT, "docs", "images")
    os.makedirs(img_dir, exist_ok=True)
    report = {"pipes": {}, "sets": {}}

    print("=== Pipes ===", flush=True)
    for code in PIPE_SPECS:
        g = pipe_g_per_m(code, cfg)
        paths = export_pipe(code, cfg, os.path.join(out_root, "pipes"))
        report["pipes"][code] = {"model_g_per_m": round(g, 1),
                                 "catalog_g_per_m": PIPE_SPECS[code].catalog_g_per_m}
        print(f"  {code}: {g:6.1f} g/m (catalogue {PIPE_SPECS[code].catalog_g_per_m:.0f}) -> "
              f"{os.path.relpath(paths['fcstd'], REPO_ROOT)}", flush=True)

    fast_dir = os.path.join(out_root, "fasteners")
    for length in (20, 25):
        export_single_part(f"WB-06{length}_M6x{length}", make_bolt_m6(float(length)), fast_dir,
                           export_fcstd=False, export_stl=False)
    export_single_part("BT-0835_M8x35", make_socket_bolt(8, 35.0), fast_dir, export_fcstd=False, export_stl=False)

    set_meshes = []
    for set_code, sd in SET_DEFS.items():
        print(f"\n=== {set_code}: {sd['desc']} ===", flush=True)
        comps = build_set(set_code, cfg, include_pipes=False, pipe_code=pipe_code)
        comps_p = build_set(set_code, cfg, include_pipes=True, pipe_code=pipe_code)
        out_dir = os.path.join(out_root, set_code)
        set_rep = {"parts": {}}
        for c in comps_p:
            base = c["label"].rsplit("_", 1)[0] if c["label"].endswith(("_1", "_2")) else c["label"]
            dens = cfg.density if c["group"] in ("joint", "pipe") else 7.85e-3
            dens = DENSITY_OVERRIDE.get(base, dens)
            info = validate_shape(c["name"], c["shape"], dens)
            if c["group"] == "joint":
                set_rep["parts"][c["label"]] = {"mass_g": info["mass_g"], "catalog_g": CATALOG_G.get(base),
                                                "bbox": info["bbox"]}
                print(f"  [OK] {c['label']:10s} mass {info['mass_g']:6.2f} g (catalogue {CATALOG_G.get(base)} g)",
                      flush=True)
        overlaps = check_interference(comps_p, tol_mm3=1e-2)
        set_rep["max_overlap_mm3"] = max((o[2] for o in overlaps), default=0.0)
        print(f"  Interference: {len(overlaps)} pairs checked, max {set_rep['max_overlap_mm3']} mm3", flush=True)

        exported = set()
        for c in (c for c in comps if c["group"] == "joint"):
            base = c["label"].rsplit("_", 1)[0] if c["label"].endswith(("_1", "_2")) else c["label"]
            if base not in exported:
                export_single_part(base, c["shape"], out_dir)
                exported.add(base)
        export_assembly(f"{set_code}_Assembly", comps, out_dir, export_stl=False)
        export_assembly(f"{set_code}_WithPipes_Demo", comps_p, out_dir, export_stl=False)
        report["sets"][set_code] = set_rep
        set_meshes.append((set_code, sd["desc"], _tess(comps_p)))

    with open(os.path.join(out_root, "al28_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)

    print("\n=== Rendering previews ===", flush=True)
    render_sets(set_meshes, os.path.join(img_dir, "al28_joints.png"))
    render_profiles(cfg, os.path.join(img_dir, "al28_pipes.png"))
    print("  docs/images/al28_joints.png, docs/images/al28_pipes.png", flush=True)


if __name__ in ("__main__", "build_al28"):
    main()
