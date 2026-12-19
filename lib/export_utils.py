"""Validation, CAD export (FCStd/STEP/STL), mesh serialization, and 4-view PNG rendering."""

import base64
import json
import math
import os
import struct
import subprocess
import tempfile
import zlib
from typing import Dict, List, Optional, Tuple

import FreeCAD
import Import
import Mesh
import MeshPart
import numpy as np
import Part

from lib.config import LeanPipeConfig


def validate_shape(
    name: str, shape: Part.Shape, density_g_per_mm3: float = 7.85e-3
) -> Dict:
    """Validate B-Rep topology and return dimensional/mass metrics."""
    valid = bool(shape.isValid())
    solids = shape.Solids
    n_solids = len(solids)
    closed = bool(n_solids == 1 and solids[0].isClosed())
    bb = shape.BoundBox
    vol = float(shape.Volume)
    mass_g = vol * density_g_per_mm3

    info = {
        "name": name,
        "valid": valid,
        "solids": n_solids,
        "closed": closed,
        "volume_mm3": round(vol, 2),
        "mass_g": round(mass_g, 2),
        "bbox": {
            "xmin": round(bb.XMin, 3),
            "xmax": round(bb.XMax, 3),
            "ymin": round(bb.YMin, 3),
            "ymax": round(bb.YMax, 3),
            "zmin": round(bb.ZMin, 3),
            "zmax": round(bb.ZMax, 3),
            "dx": round(bb.XLength, 3),
            "dy": round(bb.YLength, 3),
            "dz": round(bb.ZLength, 3),
        },
    }
    if not valid or not closed:
        raise RuntimeError(
            f"Invalid B-Rep for {name}: valid={valid}, solids={n_solids}, closed={closed}"
        )
    return info


def check_interference(
    components: List[Dict], tol_mm3: float = 1e-2
) -> List[Tuple[str, str, float]]:
    """Verify zero pairwise solid interference across components."""
    overlaps: List[Tuple[str, str, float]] = []
    n = len(components)
    for i in range(n):
        for j in range(i + 1, n):
            a = components[i]
            b = components[j]
            bb_a = a["shape"].BoundBox
            bb_b = b["shape"].BoundBox
            if (
                bb_a.XMax < bb_b.XMin
                or bb_b.XMax < bb_a.XMin
                or bb_a.YMax < bb_b.YMin
                or bb_b.YMax < bb_a.YMin
                or bb_a.ZMax < bb_b.ZMin
                or bb_b.ZMax < bb_a.ZMin
            ):
                continue
            inter = a["shape"].common(b["shape"])
            vol = float(inter.Volume) if inter.Solids else 0.0
            overlaps.append((a["name"], b["name"], round(vol, 4)))
            if vol > tol_mm3:
                raise RuntimeError(
                    f"Interference detected between {a['name']} and {b['name']}: {vol:.4f} mm^3"
                )
    return overlaps


def export_single_part(
    name: str,
    shape: Part.Shape,
    out_dir: str,
    export_fcstd: bool = True,
    export_step: bool = True,
    export_stl: bool = True,
    stl_deflection: float = 0.05,
) -> Dict[str, str]:
    """Export an individual FreeCAD shape to FCStd, STEP, and STL."""
    os.makedirs(out_dir, exist_ok=True)
    paths: Dict[str, str] = {}

    if export_fcstd:
        fc_path = os.path.join(out_dir, f"{name}.FCStd")
        doc = FreeCAD.newDocument(name)
        feat = doc.addObject("Part::Feature", name.replace("-", "_"))
        feat.Label = name
        feat.Shape = shape
        doc.recompute()
        doc.saveAs(fc_path)
        FreeCAD.closeDocument(doc.Name)
        paths["fcstd"] = fc_path

    if export_step:
        step_path = os.path.join(out_dir, f"{name}.step")
        shape.exportStep(step_path)
        paths["step"] = step_path

    if export_stl:
        stl_path = os.path.join(out_dir, f"{name}.stl")
        mesh = MeshPart.meshFromShape(
            Shape=shape, LinearDeflection=stl_deflection, AngularDeflection=0.35
        )
        mesh.write(stl_path)
        paths["stl"] = stl_path

    return paths


def export_assembly(
    asm_name: str,
    components: List[Dict],
    out_dir: str,
    export_stl: bool = True,
    stl_deflection: float = 0.06,
) -> Dict[str, str]:
    """Export an App::Part hierarchical assembly to FCStd, STEP, and optional STL."""
    os.makedirs(out_dir, exist_ok=True)
    doc = FreeCAD.newDocument(asm_name)
    part_obj = doc.addObject("App::Part", asm_name.replace("-", "_"))
    part_obj.Label = asm_name

    for comp in components:
        feat = doc.addObject("Part::Feature", comp["name"])
        feat.Label = comp["label"]
        feat.Shape = comp["shape"]
        part_obj.addObject(feat)

    doc.recompute()

    fc_path = os.path.join(out_dir, f"{asm_name}.FCStd")
    doc.saveAs(fc_path)

    step_path = os.path.join(out_dir, f"{asm_name}.step")
    Import.export([part_obj], step_path)

    paths: Dict[str, str] = {"fcstd": fc_path, "step": step_path}

    if export_stl:
        stl_path = os.path.join(out_dir, f"{asm_name}.stl")
        combined = Mesh.Mesh()
        for comp in components:
            m = MeshPart.meshFromShape(
                Shape=comp["shape"],
                LinearDeflection=stl_deflection,
                AngularDeflection=0.4,
            )
            combined.addMesh(m)
        combined.write(stl_path)
        paths["stl"] = stl_path

    FreeCAD.closeDocument(doc.Name)
    return paths


def export_compact_webgl_mesh(
    components: List[Dict], out_json_path: str, deflection: float = 0.25
) -> Dict:
    """Serialize tessellated components with base64 Int16 vertices and Uint16 indices."""
    os.makedirs(os.path.dirname(out_json_path), exist_ok=True)
    parts_payload = []
    total_tris = 0

    for comp in components:
        mesh_obj = MeshPart.meshFromShape(
            Shape=comp["shape"],
            LinearDeflection=deflection,
            AngularDeflection=0.75,
        )
        verts, tris = mesh_obj.Topology
        v_arr = np.array([[v.x, v.y, v.z] for v in verts], dtype=np.float32)
        f_arr = np.array(tris, dtype=np.int32)
        # Quantize vertices to 0.01 mm integers (range ±327.67 mm)
        v_i16 = np.clip(np.round(v_arr * 100.0), -32767, 32767).astype("<i2")
        f_u16 = f_arr.astype("<u2")
        total_tris += int(len(f_arr))

        parts_payload.append(
            {
                "name": comp["name"],
                "label": comp["label"],
                "group": comp["group"],
                "color": [round(float(c), 3) for c in comp["color"]],
                "explode": [round(float(e), 2) for e in comp["explode_vec"]],
                "n_verts": int(len(v_arr)),
                "n_tris": int(len(f_arr)),
                "v_b64": base64.b64encode(v_i16.tobytes()).decode("ascii"),
                "i_b64": base64.b64encode(f_u16.tobytes()).decode("ascii"),
            }
        )

    payload = {"scale": 0.01, "total_tris": total_tris, "parts": parts_payload}
    with open(out_json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, separators=(",", ":"))
    return payload


def _write_png_rgb(path: str, rgb: np.ndarray) -> None:
    """Write an (H, W, 3) uint8 RGB image to PNG using pure-Python zlib."""
    h, w, _ = rgb.shape
    raw_rows = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    idat = zlib.compress(raw_rows, level=6)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def _camera_basis(eye_dir: Tuple[float, float, float], up_hint: Tuple[float, float, float]):
    """Compute orthonormal (right, up, forward_to_eye) basis vectors."""
    f = np.array(eye_dir, dtype=np.float64)
    f /= np.linalg.norm(f)
    u0 = np.array(up_hint, dtype=np.float64)
    r = np.cross(u0, f)
    if np.linalg.norm(r) < 1e-6:
        r = np.cross(np.array([1.0, 0.0, 0.0]), f)
    r /= np.linalg.norm(r)
    u = np.cross(f, r)
    u /= np.linalg.norm(u)
    return r, u, f


def _rasterize_panel(
    meshes: List[Tuple[np.ndarray, np.ndarray, Tuple[float, float, float], Tuple[float, float, float]]],
    width: int,
    height: int,
    eye_dir: Tuple[float, float, float],
    up_hint: Tuple[float, float, float],
    explode_factor: float = 0.0,
    bg_rgb: Tuple[int, int, int] = (247, 249, 252),
    pad_frac: float = 0.14,
) -> np.ndarray:
    """Fast vectorized orthographic z-buffer renderer with Blinn-Phong + edge contrast."""
    r_vec, u_vec, f_vec = _camera_basis(eye_dir, up_hint)

    # Project all vertices to determine tight bounding box
    all_proj = []
    transformed_parts = []
    for verts, tris, color, exp_vec in meshes:
        v = verts + np.array(exp_vec, dtype=np.float64) * explode_factor
        px = v @ r_vec
        py = v @ u_vec
        pz = v @ f_vec
        all_proj.append(np.column_stack((px, py)))
        transformed_parts.append((v, px, py, pz, tris, np.array(color, dtype=np.float64)))

    pts2d = np.vstack(all_proj)
    xmin, ymin = pts2d.min(axis=0)
    xmax, ymax = pts2d.max(axis=0)
    cx = 0.5 * (xmin + xmax)
    cy = 0.5 * (ymin + ymax)
    span_x = max(1e-3, xmax - xmin)
    span_y = max(1e-3, ymax - ymin)

    avail_w = width * (1.0 - 2.0 * pad_frac)
    avail_h = height * (1.0 - 2.0 * pad_frac)
    scale = min(avail_w / span_x, avail_h / span_y)

    # Leave slightly more top padding for panel title badge
    img = np.full((height, width, 3), bg_rgb, dtype=np.float64)
    zbuf = np.full((height, width), -1e18, dtype=np.float64)
    nbuf = np.zeros((height, width, 3), dtype=np.float64)
    mask_buf = np.zeros((height, width), dtype=bool)

    light1 = np.array([0.45, 0.72, 0.53])
    light1 /= np.linalg.norm(light1)
    light2 = np.array([-0.65, -0.35, 0.67])
    light2 /= np.linalg.norm(light2)
    half_vec = light1 + np.array([0.0, 0.0, 1.0])
    half_vec /= np.linalg.norm(half_vec)

    cy_pix = height * 0.54
    cx_pix = width * 0.50

    for v, px, py, pz, tris, base_col in transformed_parts:
        sx = cx_pix + (px - cx) * scale
        sy = cy_pix - (py - cy) * scale

        # Compute face normals in view space (nx = right, ny = up, nz = toward eye)
        v0 = v[tris[:, 0]]
        v1 = v[tris[:, 1]]
        v2 = v[tris[:, 2]]
        fn_world = np.cross(v1 - v0, v2 - v0)
        fn_len = np.linalg.norm(fn_world, axis=1, keepdims=True)
        valid_tri = fn_len[:, 0] > 1e-9
        fn_world = fn_world[valid_tri] / fn_len[valid_tri]
        tris_v = tris[valid_tri]

        nx = fn_world @ r_vec
        ny = fn_world @ u_vec
        nz = fn_world @ f_vec

        # Backface cull (keep triangles facing camera, nz > -0.05 for silhouette robustness)
        front = nz > -0.02
        tris_v = tris_v[front]
        fn_view = np.column_stack((nx[front], ny[front], np.abs(nz[front])))
        fn_view /= np.maximum(1e-8, np.linalg.norm(fn_view, axis=1, keepdims=True))

        # Two-sided shading so slight boundary winding never turns black
        ndotl1 = np.maximum(0.0, fn_view @ light1)
        ndotl2 = np.maximum(0.0, fn_view @ light2)
        spec = np.power(np.maximum(0.0, fn_view @ half_vec), 32.0) * 0.28

        lit = 0.34 + 0.56 * ndotl1 + 0.25 * ndotl2
        tri_cols = np.clip(base_col[None, :] * lit[:, None] + spec[:, None], 0.0, 1.0) * 255.0

        x0 = sx[tris_v[:, 0]]
        y0 = sy[tris_v[:, 0]]
        x1 = sx[tris_v[:, 1]]
        y1 = sy[tris_v[:, 1]]
        x2 = sx[tris_v[:, 2]]
        y2 = sy[tris_v[:, 2]]

        z0 = pz[tris_v[:, 0]]
        z1 = pz[tris_v[:, 1]]
        z2 = pz[tris_v[:, 2]]

        area = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)
        keep = np.abs(area) > 1e-3

        for idx in np.where(keep)[0]:
            ax, ay = x0[idx], y0[idx]
            bx, by = x1[idx], y1[idx]
            cx_t, cy_t = x2[idx], y2[idx]
            ar = area[idx]

            minx = max(0, int(math.floor(min(ax, bx, cx_t))))
            maxx = min(width - 1, int(math.ceil(max(ax, bx, cx_t))))
            miny = max(0, int(math.floor(min(ay, by, cy_t))))
            maxy = min(height - 1, int(math.ceil(max(ay, by, cy_t))))
            if minx > maxx or miny > maxy:
                continue

            xs = np.arange(minx, maxx + 1, dtype=np.float64)[None, :] + 0.5
            ys = np.arange(miny, maxy + 1, dtype=np.float64)[:, None] + 0.5

            w0 = ((bx - xs) * (cy_t - ys) - (by - ys) * (cx_t - xs)) / ar
            w1 = ((cx_t - xs) * (ay - ys) - (cy_t - ys) * (ax - xs)) / ar
            w2 = 1.0 - w0 - w1

            inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            if not np.any(inside):
                continue

            pz_patch = w0 * z0[idx] + w1 * z1[idx] + w2 * z2[idx]
            sub_z = zbuf[miny : maxy + 1, minx : maxx + 1]
            closer = inside & (pz_patch > sub_z)
            if not np.any(closer):
                continue

            sub_z[closer] = pz_patch[closer]
            img[miny : maxy + 1, minx : maxx + 1][closer] = tri_cols[idx]
            nbuf[miny : maxy + 1, minx : maxx + 1][closer] = fn_view[idx]
            mask_buf[miny : maxy + 1, minx : maxx + 1][closer] = True

    # Subtle crease & silhouette edge enhancement using screen-space normal/depth discontinuity
    if np.any(mask_buf):
        dn_x = np.zeros((height, width), dtype=np.float64)
        dn_y = np.zeros((height, width), dtype=np.float64)
        dn_x[:, 1:] = np.linalg.norm(nbuf[:, 1:] - nbuf[:, :-1], axis=2)
        dn_y[1:, :] = np.linalg.norm(nbuf[1:, :] - nbuf[:-1, :], axis=2)

        dz_x = np.zeros((height, width), dtype=np.float64)
        dz_y = np.zeros((height, width), dtype=np.float64)
        dz_x[:, 1:] = np.abs(zbuf[:, 1:] - zbuf[:, :-1])
        dz_y[1:, :] = np.abs(zbuf[1:, :] - zbuf[:-1, :])

        # Outline at silhouette or sharp crease (> ~28 deg) or depth step (> 2.5 mm)
        edge = mask_buf & ((dn_x > 0.55) | (dn_y > 0.55) | (dz_x > 2.5) | (dz_y > 2.5))
        img[edge] *= 0.58

    return np.clip(img, 0, 255).astype(np.uint8)


def render_multiview_png(
    components_no_pipes: List[Dict],
    components_with_pipes: List[Dict],
    cfg: LeanPipeConfig,
    out_path: str,
) -> None:
    """Render a 1600x1000 4-panel technical preview PNG with PIL text annotations."""
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    def _tess_list(comps):
        out = []
        for c in comps:
            verts, tris = c["shape"].tessellate(0.08)
            v_arr = np.array([[v.x, v.y, v.z] for v in verts], dtype=np.float64)
            f_arr = np.array(tris, dtype=np.int32)
            out.append((v_arr, f_arr, c["color"], c["explode_vec"]))
        return out

    m_joint = _tess_list(components_no_pipes)
    m_pipes = _tess_list(components_with_pipes)

    pw, ph = 800, 500
    p1 = _rasterize_panel(m_joint, pw, ph, (1.05, 0.92, 0.78), (0.0, 0.0, 1.0), explode_factor=0.0)
    p2 = _rasterize_panel(m_pipes, pw, ph, (1.15, -0.82, 0.72), (0.0, 0.0, 1.0), explode_factor=0.0)
    p3 = _rasterize_panel(m_joint, pw, ph, (1.00, 0.95, 0.76), (0.0, 0.0, 1.0), explode_factor=1.0)

    # Panel 4 split into Top (+Z) on left 400x500 and Side (-Y) on right 400x500
    p4_top = _rasterize_panel(m_joint, 400, 500, (0.0, 0.0, 1.0), (0.0, 1.0, 0.0), explode_factor=0.0, pad_frac=0.16)
    p4_side = _rasterize_panel(m_joint, 400, 500, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0), explode_factor=0.0, pad_frac=0.18)
    p4 = np.hstack((p4_top, p4_side))

    canvas = np.zeros((1000, 1600, 3), dtype=np.uint8)
    canvas[0:500, 0:800] = p1
    canvas[0:500, 800:1600] = p2
    canvas[500:1000, 0:800] = p3
    canvas[500:1000, 800:1600] = p4

    _write_png_rgb(out_path, canvas)

    # Overlay crisp panel borders & Vietnamese/English labels using system python3 + PIL
    meta = {
        "path": out_path,
        "od": cfg.pipe_od,
        "wall": cfg.wall_thickness,
        "arm": cfg.arm_length,
        "stop": cfg.pipe_stop_x,
        "gap": cfg.split_gap,
        "bolt_x": cfg.bolt_x,
    }
    overlay_code = r'''
import json, sys
from PIL import Image, ImageDraw, ImageFont

m = json.loads(sys.argv[1])
im = Image.open(m["path"]).convert("RGB")
draw = ImageDraw.Draw(im)

font_bold = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
font_reg = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)

# Grid dividers
border = (203, 213, 225)
draw.line([(800, 0), (800, 1000)], fill=border, width=2)
draw.line([(0, 500), (1600, 500)], fill=border, width=2)
draw.line([(1200, 500), (1200, 1000)], fill=(226, 232, 240), width=1)
draw.rectangle([(0, 0), (1599, 999)], outline=border, width=2)

titles = [
    (20, 16, "1. HJ-2 Isometric (H-2 + H-3 + 2x M6x25)", "Khớp góc 3 chiều 90° | Khe siết 2.4 mm"),
    (820, 16, "2. Assembly Demo + 3x Pipe Ø28 mm", "Lắp ngập ống 30 mm (điểm chặn 35 mm từ tâm)"),
    (20, 516, "3. Exploded View (Tách lớp chi tiết)", "H-2 (trong) + H-3 (ngoài) + 2x WB-0625 + 2x Nu-0600"),
    (820, 516, "4a. Top View (+Z)", f"65x65 mm | Lỗ bulông X/Y = {m['bolt_x']} mm"),
    (1220, 516, "4b. Front/Side View (-Y)", f"Cao cổ {m['od'] + 2*m['wall']:.1f} mm | Dày {m['wall']:.1f} mm"),
]

for x, y, t1, t2 in titles:
    draw.text((x, y), t1, fill=(15, 23, 42), font=font_bold)
    draw.text((x, y + 23), t2, fill=(71, 85, 105), font=font_reg)

# Footer spec bar
draw.rectangle([(0, 964), (1599, 999)], fill=(241, 245, 249))
draw.line([(0, 964), (1600, 964)], fill=border, width=1)
footer = (
    f"LOGIFORM / CREFORM Ø{m['od']:.0f} mm Standard  |  "
    f"Thép tấm dập dày t = {m['wall']:.1f} mm  |  "
    f"Chiều dài nhánh = {m['arm']:.0f} mm  |  "
    f"Độ sâu ngậm ống = {m['arm'] - m['stop']:.0f} mm  |  "
    f"Datum (0,0,0) = Giao điểm 3 trục ống"
)
draw.text((20, 974), footer, fill=(51, 65, 85), font=font_small)
im.save(m["path"])
'''
    clean_env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("PYTHONHOME", "PYTHONPATH", "LD_LIBRARY_PATH", "PATH_TO_FREECAD_LIBDIR")
    }
    py_exe = "/opt/pyenv/shims/python3" if os.path.exists("/opt/pyenv/shims/python3") else "python3"
    # Pass the overlay script through a UTF-8 file: its Vietnamese labels cannot go
    # through argv when the process locale is ASCII-only (UnicodeEncodeError).
    with tempfile.NamedTemporaryFile(
        "w", suffix=".py", encoding="utf-8", delete=False
    ) as tmp:
        tmp.write(overlay_code)
        overlay_path = tmp.name
    try:
        subprocess.run(
            [py_exe, overlay_path, json.dumps(meta)],
            env=clean_env,
            check=True,
        )
    finally:
        os.remove(overlay_path)
