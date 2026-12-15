"""Build, validate, export, and render the complete HJ-2 28 mm joint library."""

import os
import sys

if sys.__stdout__ is not None:
    sys.stdout = sys.__stdout__

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from lib.config import LeanPipeConfig
from lib.export_utils import (
    check_interference,
    export_assembly,
    export_compact_webgl_mesh,
    export_single_part,
    render_multiview_png,
    validate_shape,
)
from lib.fasteners import make_bolt_wb0625, make_nut_nu0600
from lib.joints.hj2 import build_hj2_assembly_components


# WebGL preview mesh goes to a git-ignored folder; override with HJ2_PREVIEW_DIR.
PREVIEW_DIR = os.environ.get("HJ2_PREVIEW_DIR", os.path.join(REPO_ROOT, "scratch"))


def main() -> None:
    cfg = LeanPipeConfig.from_env()
    out_models = os.path.join(REPO_ROOT, "models", "hj2")
    out_img = os.path.join(REPO_ROOT, "docs", "images", "hj2_views.png")
    out_webgl_json = os.path.join(PREVIEW_DIR, "hj2_preview_mesh.json")

    print("=== Building HJ-2 Assembly Components ===", flush=True)
    print(
        f"Config: pipe_od={cfg.pipe_od} mm, wall_thickness={cfg.wall_thickness} mm, "
        f"r_out={cfg.r_out} mm, arm_length={cfg.arm_length} mm, "
        f"pipe_stop={cfg.pipe_stop_x} mm, bolt_x={cfg.bolt_x} mm",
        flush=True,
    )

    comps_joint = build_hj2_assembly_components(cfg, include_pipes=False)
    comps_with_pipes = build_hj2_assembly_components(cfg, include_pipes=True)

    print("\n=== B-Rep Validation & Mass ===", flush=True)
    total_joint_mass = 0.0
    for comp in comps_with_pipes:
        info = validate_shape(comp["name"], comp["shape"], cfg.steel_density_g_per_mm3)
        bb = info["bbox"]
        print(
            f"  [OK] {comp['name']:12s}: solids={info['solids']}, closed={info['closed']}, "
            f"vol={info['volume_mm3']:8.2f} mm3, mass={info['mass_g']:6.2f} g, "
            f"bbox=({bb['xmin']}..{bb['xmax']}, {bb['ymin']}..{bb['ymax']}, {bb['zmin']}..{bb['zmax']})",
            flush=True,
        )
        if comp["group"] in ("joint", "fastener"):
            total_joint_mass += info["mass_g"]

    print(f"  Total HJ-2 Set Steel Mass: {total_joint_mass:.2f} g", flush=True)

    print("\n=== Pairwise Interference Check ===", flush=True)
    overlaps = check_interference(comps_with_pipes, tol_mm3=1e-2)
    max_ov = max((ov[2] for ov in overlaps), default=0.0)
    print(
        f"  Checked {len(overlaps)} close bounding-box pairs; max overlap = {max_ov:.4f} mm3",
        flush=True,
    )

    print("\n=== Exporting Individual Parts ===", flush=True)
    comp_map = {c["name"]: c["shape"] for c in comps_joint}
    export_single_part("H-2", comp_map["H_2"], out_models)
    export_single_part("H-3", comp_map["H_3"], out_models)
    export_single_part(
        "WB-0625_M6x25",
        make_bolt_wb0625(),
        out_models,
        export_fcstd=False,
        export_step=True,
        export_stl=False,
    )
    export_single_part(
        "Nu-0600_M6",
        make_nut_nu0600(),
        out_models,
        export_fcstd=False,
        export_step=True,
        export_stl=False,
    )

    print("\n=== Exporting Assemblies ===", flush=True)
    asm_paths = export_assembly("HJ-2_Assembly", comps_joint, out_models, export_stl=True)
    demo_paths = export_assembly(
        "HJ-2_WithPipes_Demo", comps_with_pipes, out_models, export_stl=False
    )
    for k, v in {**asm_paths, **demo_paths}.items():
        print(f"  {k}: {os.path.relpath(v, REPO_ROOT)} ({os.path.getsize(v)} bytes)", flush=True)

    with open(asm_paths["step"], "r", encoding="utf-8", errors="ignore") as f:
        step_txt = f.read()
    for comp in comps_joint:
        assert comp["label"] in step_txt, f"Missing {comp['label']} in STEP assembly!"
    print("  [OK] STEP assembly hierarchy verified (all part labels present).", flush=True)

    print("\n=== Exporting Compact WebGL Mesh JSON ===", flush=True)
    mesh_payload = export_compact_webgl_mesh(comps_with_pipes, out_webgl_json, deflection=0.45)
    print(
        f"  WebGL mesh saved: {out_webgl_json} "
        f"({os.path.getsize(out_webgl_json)} bytes, {mesh_payload['total_tris']} tris)",
        flush=True,
    )

    print("\n=== Rendering 4-View Technical PNG ===", flush=True)
    render_multiview_png(comps_joint, comps_with_pipes, cfg, out_img)
    print(
        f"  Rendered PNG: {os.path.relpath(out_img, REPO_ROOT)} ({os.path.getsize(out_img)} bytes)",
        flush=True,
    )


# freecadcmd both imports this file (as "build_hj2") and runs it as __main__,
# so guard against building everything twice.
if __name__ in ("__main__", "build_hj2") and not getattr(sys, "_hj2_build_done", False):
    sys._hj2_build_done = True
    try:
        main()
    except Exception:
        # freecadcmd silently swallows errors raised while importing the script.
        import traceback

        traceback.print_exc()
        sys.exit(1)
