# -*- coding: utf-8 -*-
"""
Parametric FreeCAD PartDesign model for PBLSN4 (HJ-2 Cross Pipe Joint, Ø28 lean pipe)
Tubular stamped sheet-metal cross joint (OD=Ø33 mm, ID=Ø27.5 mm, wall=2.75 mm)
Full feature history: Spreadsheet + Body + Sketches + Pads + Pockets + Mirrors + Fillets
Note: App (FreeCAD) and Gui (FreeCADGui) are pre-bound by FreeCAD MCP Bridge.
"""
import math
import Part
import Sketcher

DOC_NAME = "PBLSN4"

if DOC_NAME in App.listDocuments():
    App.closeDocument(DOC_NAME)

doc = App.newDocument(DOC_NAME)

# ==============================================================================
# 1. PARAMETRIC SPREADSHEET
# ==============================================================================
sheet = doc.addObject("Spreadsheet::Sheet", "Params")
sheet.set("A1", "Parameter")
sheet.set("B1", "Value")
sheet.set("C1", "Description")
param_rows = [
    ("Length",           130.0,        "Overall horizontal pipe length along X (mm)"),
    ("PipeOuterR",       16.5,         "Outer radius of horizontal & vertical pipes (OD=33 mm)"),
    ("PipeInnerR",       13.75,        "Inner bore radius of pipes (ID=27.5 mm)"),
    ("WallThickness",    2.75,         "Sheet-metal wall thickness (mm)"),
    ("Height",           33.0,         "Vertical pipe height along Z (mm)"),
    ("WaistHalfW",       13.75,        "Half-width of flattened clamping waist along Y (mm)"),
    ("PocketFloorY",     10.5,         "Y coordinate of bolt seating pocket floor (mm)"),
    ("ClampX",           25.25,        "M6 clamping bolt center X offset (mm)"),
    ("ClampBoltR",       3.25,         "M6 clamping bolt clearance hole radius (Ø6.5 mm)"),
    ("PinHoleX",         49.0,         "End pin hole center X offset (mm)"),
    ("PinHoleR",         3.0,          "End pin hole radius (Ø6.0 mm)"),
    ("SlitHalfW",        1.0861853292, "Half-width of center clamping gap (mm)"),
]
for idx, (pname, pval, pdesc) in enumerate(param_rows, start=2):
    sheet.set(f"A{idx}", pname)
    sheet.set(f"B{idx}", str(pval))
    sheet.set(f"C{idx}", pdesc)
    sheet.setAlias(f"B{idx}", pname)

doc.recompute()

# ==============================================================================
# 2. PARTDESIGN BODY
# ==============================================================================
body = doc.addObject("PartDesign::Body", "PBLSN4_Body")
xy_plane = body.Origin.OriginFeatures[3]  # XY_Plane
xz_plane = body.Origin.OriginFeatures[4]  # XZ_Plane
yz_plane = body.Origin.OriginFeatures[5]  # YZ_Plane

def make_sketch(name, support_obj, offset=None):
    sk = body.newObject("Sketcher::SketchObject", name)
    sk.AttachmentSupport = [(support_obj, "")]
    sk.MapMode = "FlatFace"
    if offset is not None:
        sk.AttachmentOffset = offset
    if hasattr(sk, "ViewObject") and sk.ViewObject:
        sk.ViewObject.Visibility = False
    return sk

def add_arc_pts(sk, cx, cy, r, p1, p2):
    a1 = math.atan2(p1[1] - cy, p1[0] - cx)
    a2 = math.atan2(p2[1] - cy, p2[0] - cx)
    da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
    if da >= 0:
        return sk.addGeometry(Part.ArcOfCircle(Part.Circle(App.Vector(cx, cy, 0), App.Vector(0, 0, 1), r), a1, a1 + da), False), True
    else:
        return sk.addGeometry(Part.ArcOfCircle(Part.Circle(App.Vector(cx, cy, 0), App.Vector(0, 0, 1), r), a1 + da, a1), False), False

def add_line(sk, p1, p2):
    return sk.addGeometry(Part.LineSegment(App.Vector(p1[0], p1[1], 0), App.Vector(p2[0], p2[1], 0)), False)

def add_rounded_rect(sk, x_min, x_max, z_half, r_c):
    xl = x_min + r_c
    xr = x_max - r_c
    zt = z_half - r_c
    zb = -zt
    segs = []
    segs.append((add_line(sk, (xl, z_half), (xr, z_half)), True, "H"))
    g, fwd = add_arc_pts(sk, xr, zt, r_c, (xr, z_half), (x_max, zt))
    segs.append((g, fwd, "A"))
    segs.append((add_line(sk, (x_max, zt), (x_max, zb)), True, "V"))
    g, fwd = add_arc_pts(sk, xr, zb, r_c, (x_max, zb), (xr, -z_half))
    segs.append((g, fwd, "A"))
    segs.append((add_line(sk, (xr, -z_half), (xl, -z_half)), True, "H"))
    g, fwd = add_arc_pts(sk, xl, zb, r_c, (xl, -z_half), (x_min, zb))
    segs.append((g, fwd, "A"))
    segs.append((add_line(sk, (x_min, zb), (x_min, zt)), True, "V"))
    g, fwd = add_arc_pts(sk, xl, zt, r_c, (x_min, zt), (xl, z_half))
    segs.append((g, fwd, "A"))
    for i in range(len(segs)):
        g1, f1, _ = segs[i]
        g2, f2, _ = segs[(i + 1) % len(segs)]
        sk.addConstraint(Sketcher.Constraint("Coincident", g1, 2 if f1 else 1, g2, 1 if f2 else 2))
    for g, _, k in segs:
        if k == "H":
            sk.addConstraint(Sketcher.Constraint("Horizontal", g))
        elif k == "V":
            sk.addConstraint(Sketcher.Constraint("Vertical", g))
        elif k == "A":
            sk.addConstraint(Sketcher.Constraint("Radius", g, r_c))

# ==============================================================================
# STEP 1: Horizontal Outer Pipe Cylinder (OD = Ø33 mm, Length = 130 mm along X)
# ==============================================================================
sk1 = make_sketch("01_Sketch_HorizPipeOuter", yz_plane)
c1 = sk1.addGeometry(Part.Circle(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 16.5), False)
sk1.addConstraint(Sketcher.Constraint("Coincident", c1, 3, -1, 1))
con_r1 = sk1.addConstraint(Sketcher.Constraint("Radius", c1, 16.5))
sk1.setExpression(f"Constraints[{con_r1}]", "Params.PipeOuterR")

pad1 = body.newObject("PartDesign::Pad", "01_Pad_HorizPipeOuter")
pad1.Profile = sk1
pad1.Type = "Length"
pad1.Midplane = True
pad1.setExpression("Length", "Params.Length")
doc.recompute()

# ==============================================================================
# STEP 2: Vertical Outer Pipe Cylinder (OD = Ø33 mm, Height = 33 mm along Z)
# Naturally forms the exact 45° Steinmetz intersection saddle with Step 1!
# ==============================================================================
sk2 = make_sketch("02_Sketch_VertPipeOuter", xy_plane)
c2 = sk2.addGeometry(Part.Circle(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 16.5), False)
sk2.addConstraint(Sketcher.Constraint("Coincident", c2, 3, -1, 1))
con_r2 = sk2.addConstraint(Sketcher.Constraint("Radius", c2, 16.5))
sk2.setExpression(f"Constraints[{con_r2}]", "Params.PipeOuterR")

pad2 = body.newObject("PartDesign::Pad", "02_Pad_VertPipeOuter")
pad2.Profile = sk2
pad2.Type = "Length"
pad2.Midplane = True
pad2.setExpression("Length", "Params.Height")
doc.recompute()

# ==============================================================================
# STEP 3: Horizontal Pipe Inner Bore (ID = Ø27.5 mm, ThroughAll along X)
# ==============================================================================
sk3 = make_sketch("03_Sketch_HorizPipeBore", yz_plane)
c3 = sk3.addGeometry(Part.Circle(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 13.75), False)
sk3.addConstraint(Sketcher.Constraint("Coincident", c3, 3, -1, 1))
con_r3 = sk3.addConstraint(Sketcher.Constraint("Radius", c3, 13.75))
sk3.setExpression(f"Constraints[{con_r3}]", "Params.PipeInnerR")

pkt3 = body.newObject("PartDesign::Pocket", "03_Pocket_HorizPipeBore")
pkt3.Profile = sk3
pkt3.Type = "ThroughAll"
pkt3.Midplane = True
doc.recompute()

# ==============================================================================
# STEP 4: Stamped Inward-Embossed Clamping Bosses (True 2.75 mm sheet-metal offset)
# Outer pocket is X=[12.09..30.25], Z=[-5..5], R2, floor Y=±10.5.
# Inner embossed wall sits at Y=±7.75 (10.5 - 2.75), offset +2.75 mm in X/Z/R!
# ==============================================================================
sk4 = make_sketch("04_Sketch_ClampBoss_F", xz_plane)
sk4.setExpression("AttachmentOffset.Base.z", "-(Params.PocketFloorY - Params.WallThickness)")
add_rounded_rect(sk4, -33.0, -10.5, 7.75, 4.75)
add_rounded_rect(sk4, 10.5, 33.0, 7.75, 4.75)

pad4 = body.newObject("PartDesign::Pad", "04_Pad_ClampBoss_F")
pad4.Profile = sk4
pad4.Type = "Length"
pad4.setExpression("Length", "14.2 - (Params.PocketFloorY - Params.WallThickness)")
pad4.Reversed = True  # Extrude along +Y into front pipe wall (safely inside Ø33 pipe Y=14.57 at Z=7.75)
doc.recompute()

mir5 = body.newObject("PartDesign::Mirrored", "05_Mirrored_ClampBoss_B")
mir5.Originals = [pad4]
mir5.MirrorPlane = (xz_plane, [""])
body.Tip = mir5
doc.recompute()

# ==============================================================================
# STEP 5: Vertical Pipe Inner Bore (ID = Ø27.5 mm, ThroughAll along Z)
# Cut AFTER ClampBoss so vertical bore is 100% clean & unobstructed!
# ==============================================================================
sk6 = make_sketch("06_Sketch_VertPipeBore", xy_plane)
c6 = sk6.addGeometry(Part.Circle(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 13.75), False)
sk6.addConstraint(Sketcher.Constraint("Coincident", c6, 3, -1, 1))
con_r6 = sk6.addConstraint(Sketcher.Constraint("Radius", c6, 13.75))
sk6.setExpression(f"Constraints[{con_r6}]", "Params.PipeInnerR")

pkt6 = body.newObject("PartDesign::Pocket", "06_Pocket_VertPipeBore")
pkt6.Profile = sk6
pkt6.Type = "ThroughAll"
pkt6.Midplane = True
doc.recompute()

# ==============================================================================
# STEP 6: Outer Waist Side Trim (Matches V1_TOP profile: Y=±13.75 waist, R30.27 & R2.68)
# Trims the sides of the Ø33 horizontal pipe in the clamping zone while keeping
# the top/bottom arches round and the 30 mm end sleeves full Ø33!
# ==============================================================================
sk7 = make_sketch("07_Sketch_WaistTrim", xy_plane)

def add_waist_cutout(sk, sign_x, sign_y):
    # Closed cutout outside the V1_TOP profile between x_tan and x_step, up to Y = sign_y * 18.0
    x_tan = sign_x * 5.57435863433274
    y_tan = sign_y * 15.5298591692211
    x_arm_in = sign_x * 15.8012999330278
    x_arm_out = sign_x * 32.5
    y_arm = sign_y * 13.75
    x_step = sign_x * 35.0
    y_step = sign_y * 16.45
    y_out = sign_y * 18.0

    c_flare_x = sign_x * 15.8012999330278
    c_flare_y = sign_y * 44.02155992245605
    r_flare = 30.27155992245603

    c_step_x = sign_x * 32.3226129912801
    c_step_y = sign_y * 16.4216546377036
    r_step = 2.677537049981855

    e = []
    g, fwd = add_arc_pts(sk, c_flare_x, c_flare_y, r_flare, (x_tan, y_tan), (x_arm_in, y_arm))
    e.append((g, fwd))
    e.append((add_line(sk, (x_arm_in, y_arm), (x_arm_out, y_arm)), True))
    g, fwd = add_arc_pts(sk, c_step_x, c_step_y, r_step, (x_arm_out, y_arm), (x_step, y_step))
    e.append((g, fwd))
    e.append((add_line(sk, (x_step, y_step), (x_step, y_out)), True))
    e.append((add_line(sk, (x_step, y_out), (x_tan, y_out)), True))
    e.append((add_line(sk, (x_tan, y_out), (x_tan, y_tan)), True))
    for i in range(len(e)):
        g1, f1 = e[i]
        g2, f2 = e[(i + 1) % len(e)]
        sk.addConstraint(Sketcher.Constraint("Coincident", g1, 2 if f1 else 1, g2, 1 if f2 else 2))

for sx in (-1.0, 1.0):
    for sy in (-1.0, 1.0):
        add_waist_cutout(sk7, sx, sy)

pkt7 = body.newObject("PartDesign::Pocket", "07_Pocket_WaistTrim")
pkt7.Profile = sk7
pkt7.Type = "ThroughAll"
pkt7.Midplane = True
doc.recompute()

# ==============================================================================
# STEP 7: Recessed Oblong Bolt Seating Pockets (X=±30.25..±12.09, Z=±5, R2)
# Cuts from outer Y=±16.5 inward to PocketFloorY (Y=±8.0), leaving 2.75 mm wall!
# ==============================================================================
sk8 = make_sketch("08_Sketch_BoltPockets_F", xz_plane, App.Placement(App.Vector(0, 0, -16.5), App.Rotation()))
add_rounded_rect(sk8, -30.25, -12.0935971849213, 5.0, 2.0)
add_rounded_rect(sk8, 12.0935971849213, 30.25, 5.0, 2.0)

pkt8 = body.newObject("PartDesign::Pocket", "08_Pocket_BoltPockets_F")
pkt8.Profile = sk8
pkt8.Type = "Length"
pkt8.setExpression("Length", "Params.PipeOuterR - Params.PocketFloorY")
pkt8.Reversed = True  # Cut along -Y into front (+Y) half
doc.recompute()

mir9 = body.newObject("PartDesign::Mirrored", "09_Mirrored_BoltPockets_B")
mir9.Originals = [pkt8]
mir9.MirrorPlane = (xz_plane, [""])
mir9.Refine = True
body.Tip = mir9
doc.recompute()

# ==============================================================================
# STEP 8: Stamped Sheet-Metal Fillets (Inner Bosses R2.5 + Pocket Rims R1.5 + Floor R0.6)
# ==============================================================================
inner_boss_y = float(sheet.get("PocketFloorY")) - float(sheet.get("WallThickness"))
pocket_floor_y = float(sheet.get("PocketFloorY"))

boss_edges = []
for i, e in enumerate(mir9.Shape.Edges, start=1):
    bb = e.BoundBox
    if (abs(abs(bb.YMin) - inner_boss_y) < 0.05 and abs(abs(bb.YMax) - inner_boss_y) < 0.05):
        boss_edges.append(f"Edge{i}")

if boss_edges:
    fil10 = body.newObject("PartDesign::Fillet", "10_Fillet_InnerBosses")
    fil10.Base = (mir9, boss_edges)
    ok = False
    for r_try in (1.5, 1.2, 1.0, 0.8):
        fil10.Radius = r_try
        body.Tip = fil10
        doc.recompute()
        if fil10.State == ["Up-to-date"] and fil10.Shape.isValid():
            print(f"Inner boss fillet succeeded with R={r_try}")
            ok = True
            break
    if not ok:
        print("Warning: inner boss fillet skipped, removing.")
        doc.removeObject(fil10.Name)
        body.Tip = mir9
        doc.recompute()

cur_tip = body.Tip
rim_edges = []
for i, e in enumerate(cur_tip.Shape.Edges, start=1):
    bb = e.BoundBox
    if (bb.ZMin >= -5.05 and bb.ZMax <= 5.05 and
        min(abs(bb.XMin), abs(bb.XMax)) >= 12.0 and max(abs(bb.XMin), abs(bb.XMax)) <= 30.35 and
        min(abs(bb.YMin), abs(bb.YMax)) >= 13.70 and max(abs(bb.YMin), abs(bb.YMax)) <= 14.60):
        if e.Length > 0.2:
            rim_edges.append(f"Edge{i}")

if rim_edges:
    fil11 = body.newObject("PartDesign::Fillet", "11_Fillet_PocketRims")
    fil11.Base = (cur_tip, rim_edges)
    fil11.Radius = 1.5
    body.Tip = fil11
    doc.recompute()
    if fil11.State != ["Up-to-date"] or not fil11.Shape.isValid():
        fil11.Radius = 1.0
        doc.recompute()
        if fil11.State != ["Up-to-date"] or not fil11.Shape.isValid():
            doc.removeObject(fil11.Name)
            body.Tip = cur_tip
            doc.recompute()

cur_tip = body.Tip
floor_edges = []
for i, e in enumerate(cur_tip.Shape.Edges, start=1):
    bb = e.BoundBox
    if (abs(abs(bb.YMin) - pocket_floor_y) < 0.05 and abs(abs(bb.YMax) - pocket_floor_y) < 0.05 and
        min(abs(bb.XMin), abs(bb.XMax)) >= 11.5):
        floor_edges.append(f"Edge{i}")

if floor_edges:
    fil11b = body.newObject("PartDesign::Fillet", "11b_Fillet_PocketFloor")
    fil11b.Base = (cur_tip, floor_edges)
    fil11b.Radius = 0.6
    body.Tip = fil11b
    doc.recompute()
    if fil11b.State != ["Up-to-date"] or not fil11b.Shape.isValid():
        doc.removeObject(fil11b.Name)
        body.Tip = cur_tip
        doc.recompute()

# ==============================================================================
# STEP 9: M6 Clamping Bolt Through-Holes (2x Ø6.5 mm at X = ±25.25)
# ==============================================================================
sk12 = make_sketch("12_Sketch_ClampBoltHoles", xz_plane)
cb_l = sk12.addGeometry(Part.Circle(App.Vector(-25.25, 0, 0), App.Vector(0, 0, 1), 3.25), False)
cb_r = sk12.addGeometry(Part.Circle(App.Vector(25.25, 0, 0), App.Vector(0, 0, 1), 3.25), False)
sk12.addConstraint(Sketcher.Constraint("PointOnObject", cb_l, 3, -1))
sk12.addConstraint(Sketcher.Constraint("PointOnObject", cb_r, 3, -1))
c_bx1 = sk12.addConstraint(Sketcher.Constraint("DistanceX", cb_l, 3, -1, 1, 25.25))
c_bx2 = sk12.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, cb_r, 3, 25.25))
c_br1 = sk12.addConstraint(Sketcher.Constraint("Radius", cb_l, 3.25))
c_br2 = sk12.addConstraint(Sketcher.Constraint("Radius", cb_r, 3.25))
sk12.setExpression(f"Constraints[{c_bx1}]", "Params.ClampX")
sk12.setExpression(f"Constraints[{c_bx2}]", "Params.ClampX")
sk12.setExpression(f"Constraints[{c_br1}]", "Params.ClampBoltR")
sk12.setExpression(f"Constraints[{c_br2}]", "Params.ClampBoltR")

pkt12 = body.newObject("PartDesign::Pocket", "12_Pocket_ClampBoltHoles")
pkt12.Profile = sk12
pkt12.Type = "ThroughAll"
pkt12.Midplane = True
doc.recompute()

# ==============================================================================
# STEP 10: End Sleeve Cross Pin Holes (2x Ø6.0 mm at X = ±49.0, from DXF)
# ==============================================================================
sk13 = make_sketch("13_Sketch_PinHoles", xz_plane)
cp_l = sk13.addGeometry(Part.Circle(App.Vector(-49.0, 0, 0), App.Vector(0, 0, 1), 3.0), False)
cp_r = sk13.addGeometry(Part.Circle(App.Vector(49.0, 0, 0), App.Vector(0, 0, 1), 3.0), False)
sk13.addConstraint(Sketcher.Constraint("PointOnObject", cp_l, 3, -1))
sk13.addConstraint(Sketcher.Constraint("PointOnObject", cp_r, 3, -1))
c_px1 = sk13.addConstraint(Sketcher.Constraint("DistanceX", cp_l, 3, -1, 1, 49.0))
c_px2 = sk13.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, cp_r, 3, 49.0))
c_pr1 = sk13.addConstraint(Sketcher.Constraint("Radius", cp_l, 3.0))
c_pr2 = sk13.addConstraint(Sketcher.Constraint("Radius", cp_r, 3.0))
sk13.setExpression(f"Constraints[{c_px1}]", "Params.PinHoleX")
sk13.setExpression(f"Constraints[{c_px2}]", "Params.PinHoleX")
sk13.setExpression(f"Constraints[{c_pr1}]", "Params.PinHoleR")
sk13.setExpression(f"Constraints[{c_pr2}]", "Params.PinHoleR")

pkt13 = body.newObject("PartDesign::Pocket", "13_Pocket_PinHoles")
pkt13.Profile = sk13
pkt13.Type = "ThroughAll"
pkt13.Midplane = True
doc.recompute()

# ==============================================================================
# STEP 11: Center Clamping Split Gap (2.1724 mm along X, splits into 2 half-shells)
# ==============================================================================
sk14 = make_sketch("14_Sketch_CenterSlit", xy_plane)
slit_hw = 1.08618532920984
slit_x = 66.0
g_s = [
    add_line(sk14, (-slit_x, -slit_hw), (slit_x, -slit_hw)),
    add_line(sk14, (slit_x, -slit_hw), (slit_x, slit_hw)),
    add_line(sk14, (slit_x, slit_hw), (-slit_x, slit_hw)),
    add_line(sk14, (-slit_x, slit_hw), (-slit_x, -slit_hw)),
]
for i in range(4):
    sk14.addConstraint(Sketcher.Constraint("Coincident", g_s[i], 2, g_s[(i + 1) % 4], 1))
sk14.addConstraint(Sketcher.Constraint("Horizontal", g_s[0]))
sk14.addConstraint(Sketcher.Constraint("Vertical", g_s[1]))
sk14.addConstraint(Sketcher.Constraint("Horizontal", g_s[2]))
sk14.addConstraint(Sketcher.Constraint("Vertical", g_s[3]))
sk14.addConstraint(Sketcher.Constraint("Symmetric", g_s[0], 1, g_s[2], 1, -1, 1))
c_sx = sk14.addConstraint(Sketcher.Constraint("DistanceX", g_s[0], 1, g_s[0], 2, 132.0))
c_sy = sk14.addConstraint(Sketcher.Constraint("DistanceY", g_s[1], 1, g_s[1], 2, 2.0 * slit_hw))
sk14.setExpression(f"Constraints[{c_sx}]", "Params.Length + 2")
sk14.setExpression(f"Constraints[{c_sy}]", "Params.SlitHalfW * 2")

pkt14 = body.newObject("PartDesign::Pocket", "14_Pocket_CenterSlit")
pkt14.Profile = sk14
pkt14.Type = "ThroughAll"
pkt14.Midplane = True
pkt14.Refine = True
body.Tip = pkt14
doc.recompute()

# ==============================================================================
# CLEAN VISIBILITY & VERIFY
# ==============================================================================
if hasattr(body.Origin, "ViewObject") and body.Origin.ViewObject:
    body.Origin.ViewObject.Visibility = False

print("Tip:", body.Tip.Name if body.Tip else None)
print("Body valid:", body.Shape.isValid(), "Solids:", len(body.Shape.Solids), "Vol:", round(body.Shape.Volume, 3))
bb = body.Shape.BoundBox
print(f"BoundBox: X=[{bb.XMin:.2f}, {bb.XMax:.2f}], Y=[{bb.YMin:.2f}, {bb.YMax:.2f}], Z=[{bb.ZMin:.2f}, {bb.ZMax:.2f}]")

for feat in body.Group:
    if feat.isDerivedFrom("Sketcher::SketchObject") and hasattr(feat, "ViewObject") and feat.ViewObject:
        feat.ViewObject.Visibility = False
    if hasattr(feat, "Shape") and not feat.Shape.isNull():
        print(f"  {feat.Name}: state={feat.State}, solids={len(feat.Shape.Solids)}, vol={round(feat.Shape.Volume, 2)}")

if Gui.ActiveDocument:
    Gui.Selection.clearSelection()
    v = Gui.ActiveDocument.ActiveView
    v.viewIsometric()
    v.fitAll()
