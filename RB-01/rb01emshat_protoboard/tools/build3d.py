"""Build the 3D model of the RB01HAT protoboard concept in Blender, from docs/generated/layout.json.

    blender -b -P tools/build3d.py -- [--render]

Writes model/rb01emshat_protoboard.glb and, with --render, renders/*.png.
Everything comes from layout.json (tools/layout.py gen). The Pi 5, the stack and the extension plate are
simplified context shapes with approximate dimensions; measure the real parts.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
VARIANT = ARGS[ARGS.index("--variant") + 1] if "--variant" in ARGS else "cuts"
SUFFIX = "" if VARIANT == "cuts" else f"_{VARIANT}"
L = json.loads((ROOT / "docs" / "generated" / ("" if VARIANT == "cuts" else VARIANT) / "layout.json").read_text())

T = 1.6            # HAT thickness; the HAT top is z = T, layout z values are added on top
STACK = 20.0       # S1: Pi PCB top to HAT bottom
PI_Z = -STACK      # Pi PCB top

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 0.001

COLLS = {}


def coll(name):
    if name not in COLLS:
        c = bpy.data.collections.new(name)
        scene.collection.children.link(c)
        COLLS[name] = c
    return COLLS[name]


MATS = {}


def mat(name, rgb, metal=0.0, rough=0.5, emit=None):
    key = name
    if key in MATS:
        return MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    if isinstance(rgb, str):
        rgb = tuple(int(rgb[i:i + 2], 16) / 255 for i in (1, 3, 5))
    b.inputs["Base Color"].default_value = (*[c ** 2.2 for c in rgb], 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    m.diffuse_color = (*[c ** 2.2 for c in rgb], 1)
    MATS[key] = m
    return m


M = dict(
    hat=mat("hat_red", "#c62828", rough=0.45), gold=mat("gold", "#d4a017", metal=1.0, rough=0.3),
    hole=mat("hole", "#1a1a1a"), black=mat("plastic_black", "#151515", rough=0.6),
    pi=mat("pi_green", "#1b5e20", rough=0.5), metal=mat("steel", "#b0b0b0", metal=1.0, rough=0.35),
    brass=mat("brass", "#c9a227", metal=1.0, rough=0.3), cooler=mat("cooler", "#8a8f94", metal=0.9, rough=0.4),
    imu=mat("pcb_imu", "#0d2a5c"), ads=mat("pcb_ads", "#1565c0"), card=mat("pcb_card", "#4a148c"),
    u14=mat("pcb_u14", "#b71c1c"), chip=mat("chip", "#222222", rough=0.4), term=mat("terminal", "#2e7d32"),
    res=mat("resistor", "#c8a165"), cap=mat("cap", "#e6a100"), plate=mat("petg", "#9e9e9e", rough=0.7),
    perf=mat("perfboard", "#a0742a"), cable=mat("cable", "#303030"), tube=mat("silicone", "#e0e0e0"),
    sensor=mat("pcb_sensor", "#6a1b9a"), white=mat("white", "#f0f0f0"), copper=mat("copper", "#b87333", metal=1.0, rough=0.35),
)


def link(obj, c):
    coll(c).objects.link(obj)
    return obj


def cube(name, b, m, c="hat", bevel=0.0):
    """Box from [x0, y0, z0, x1, y1, z1] in HAT coordinates (y down, z above the HAT top)."""
    x0, y0, z0, x1, y1, z1 = b
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = x0 + (v.co.x + 0.5) * (x1 - x0)
        v.co.y = -(y0 + (v.co.y + 0.5) * (y1 - y0))
        v.co.z = T + z0 + (v.co.z + 0.5) * (z1 - z0)
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    o.data.materials.append(m)
    return link(o, c)


def cyl(name, x, y, z0, z1, r, m, c="hat", verts=24):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r, depth=z1 - z0)
    for v in bm.verts:
        v.co.x += x
        v.co.y = -y + v.co.y
        v.co.z += T + (z0 + z1) / 2
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    o.data.materials.append(m)
    return link(o, c)


def curve(name, pts, r, m, c="wires"):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = 3
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, (x, y, z) in zip(sp.points, pts):
        p.co = (x, -y, T + z, 1)
    o = bpy.data.objects.new(name, cu)
    o.data.materials.append(m)
    return link(o, c)


def outline_mesh(name, poly, z0, z1, m, c, holes=()):
    """Extruded polygon (HAT coordinates)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = [bm.verts.new((x, -y, z0)) for x, y in poly]
    f = bm.faces.new(vs)
    bmesh.ops.triangulate(bm, faces=[f])
    r = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    for v in [g for g in r["geom"] if isinstance(g, bmesh.types.BMVert)]:
        v.co.z = z1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    o.data.materials.append(m)
    return link(o, c)


def rounded_rect(x0, y0, x1, y1, r, notch=None, seg=6):
    pts = []
    corners = [(x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)]
    for cx, cy, a0 in corners:
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
            if notch and a0 == 90 and i == seg:
                nx0, ny0, nx1, ny1 = notch
                pts += [(x0, ny1), (nx1, ny1), (nx1, ny0), (x0, ny0)]
    return pts


def disc_field(name, centers, r, z, m, c="hat", seg=10):
    """Many small discs in one mesh (hole openings)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    for x, y in centers:
        ring = [bm.verts.new((x + r * math.cos(2 * math.pi * k / seg), -y + r * math.sin(2 * math.pi * k / seg), z))
                for k in range(seg)]
        bm.faces.new(ring)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    o.data.materials.append(m)
    return link(o, c)


B = L["board"]
W, H = B["w"], B["h"]

# ---------------------------------------------------------------- HAT board, copper, holes, cuts
outline_mesh("HAT_Proto_board", rounded_rect(0, 0, W, H, 3.0, notch=B["notch"]), 0, T, M["hat"], "hat")
for i, s in enumerate(L["strips"]):
    cube(f"strip_{s['bank']}{s['col']}_{i}", [s["x"] - 1.0, s["y0"] - 1.0, 0, s["x"] + 1.0, s["y1"] + 1.0, 0.04],
         M["gold"], "hat_copper")
for i, r in enumerate(L["rails"]):
    cube(f"rail_{r['name']}_{i}", [r["x0"] - 1.0, r["y"] - 0.9, 0, r["x1"] + 1.0, r["y"] + 0.9, 0.04], M["gold"], "hat_copper")
hole_xy = [(v[0], v[1]) for v in L["holes"].values() if v[2] in ("strip", "rail", "breakout", "j1")]
pad_xy = [(v[0], v[1]) for v in L["holes"].values() if v[2] in ("breakout", "j1")]
disc_field("pads_round", pad_xy, 0.85, T + 0.045, M["gold"], "hat_copper")
disc_field("hole_openings", hole_xy, 0.45, T + 0.06, M["hole"], "hat_copper")
for cx in L["cuts"]:
    cube(f"CUT_{cx['bank']}{cx['col']}", [cx["x"] - 1.15, cx["y"] - 0.35, 0, cx["x"] + 1.15, cx["y"] + 0.35, 0.07],
         mat("cut_mark", "#00bcd4"), "hat_copper")
for k, (x, y, kind) in L["holes"].items():
    if kind == "eeprom":
        cube(f"pad_{k}", [x - 0.9, y - 0.35, 0, x + 0.9, y + 0.35, 0.05], M["gold"], "hat_copper")
for i, (mx, my) in enumerate(B["mount_holes"]):
    cyl(f"screw_head_{i}", mx, my, 0, 1.8, 2.2, M["metal"], "stack")
    cyl(f"standoff_{i}", mx, my, -STACK - T, -T, 2.5, M["brass"], "stack", verts=6)
    cyl(f"pi_screw_{i}", mx, my, -STACK - T - 1.6 - 1.8, -STACK - T - 1.6, 2.2, M["metal"], "stack")

# ---------------------------------------------------------------- J1 on the HAT underside + riser + Pi 5
jx0 = min(v[0] for k, v in L["holes"].items() if v[2] == "j1")
jx1 = max(v[0] for k, v in L["holes"].items() if v[2] == "j1")
cube("J1_female_2x20_underside", [jx0 - 1.27, 0.96, -T - 8.5, jx1 + 1.27, 6.04, -T], M["black"], "stack")
cube("S1_riser_2x20", [jx0 - 1.27, 0.96, -STACK - T + 2.5, jx1 + 1.27, 6.04, -T - 8.5], M["black"], "stack")
for k, (x, y, kind) in L["holes"].items():
    if kind == "j1":
        cube(f"J1_joint_{k}", [x - 0.32, y - 0.32, 0, x + 0.32, y + 0.32, 1.2], M["gold"], "stack")

pz = -STACK - T - 1.6     # Pi PCB bottom (relative to HAT top, since cube() adds T)
cube("Pi5_PCB", [0, 0, pz, 85, 56, pz + 1.6], M["pi"], "pi5", bevel=0.3)
cube("Pi5_GPIO_header", [jx0 - 1.27, 0.96, pz + 1.6, jx1 + 1.27, 6.04, pz + 1.6 + 2.5], M["black"], "pi5")
cube("Pi5_USB_stack_1", [69, 2.5, pz + 1.6, 87.5, 16.5, pz + 1.6 + 16.0], M["metal"], "pi5")
cube("Pi5_USB_stack_2", [69, 20.5, pz + 1.6, 87.5, 34.5, pz + 1.6 + 16.0], M["metal"], "pi5")
cube("Pi5_Ethernet", [66, 38.0, pz + 1.6, 87.5, 54.0, pz + 1.6 + 13.5], M["metal"], "pi5")
cube("Pi5_Active_Cooler", [20, 12, pz + 1.6, 52, 46, pz + 1.6 + 7.5], M["cooler"], "pi5", bevel=0.5)
cyl("Pi5_fan", 44, 29, pz + 1.6 + 7.5, pz + 1.6 + 8.2, 13, M["black"], "pi5", verts=40)
for i, x in enumerate((11.2, 25.8, 39.2)):
    cube(f"Pi5_bottom_port_{i}", [x - 4, 50, pz + 1.6, x + 4, 57.5, pz + 1.6 + 3.2], M["metal"], "pi5")

# ---------------------------------------------------------------- components
BODY_MAT = {"socket": M["black"], "socket_lv": M["black"], "socket_hv": M["black"], "plastic": M["black"],
            "plug": M["black"], "chip": M["chip"], "terminal": M["term"], "parts": M["chip"]}
PCB_MAT = {"U1": M["imu"], "U8": M["ads"], "U14": M["u14"]}
for ref, c in L["components"].items():
    kind = c["kind"]
    for name, b in c["bodies"].items():
        if name == "pcb":
            m = M["card"] if kind == "card" else PCB_MAT.get(ref, M["ads"])
        elif kind in ("resistor", "resistor_standing"):
            m = M["res"]
        elif kind == "capacitor":
            m = M["cap"]
        else:
            m = BODY_MAT.get(name, M["black"])
        bev = 0.3 if name in ("pcb", "terminal") else (0.9 if kind == "resistor" else 0.0)
        cube(f"{ref}_{name}", b, m, f"parts_{ref}", bevel=min(bev, (b[5] - b[2]) / 2.5))
    if kind == "module":
        # male header plastic between socket top and module PCB, and pins
        for name, b in c["bodies"].items():
            if name.startswith("socket"):
                cube(f"{ref}_{name}_male", [b[0] + 0.1, b[1] + 0.1, b[5], b[3] - 0.1, b[4] - 0.1, b[5] + 2.5],
                     M["black"], f"parts_{ref}")
    if kind == "card":
        pl = c["bodies"]["plastic"]
        s = -1 if c["face"] == "-y" else 1
        pcb = c["bodies"]["pcb"]
        near = pcb[1] if s > 0 else pcb[4]
        for p, (x, y) in c["pins"].items():
            cube(f"{ref}_pin_{p}_v", [x - 0.32, y - 0.32, -0.5, x + 0.32, y + 0.32, 1.27 + 0.32], M["gold"], f"parts_{ref}")
            ya, yb = sorted((y, near + s * 1.8))
            cube(f"{ref}_pin_{p}_h", [x - 0.32, ya, 1.27 - 0.32, x + 0.32, yb, 1.27 + 0.32], M["gold"], f"parts_{ref}")
        # thermocouple leads leaving the terminal upward
        tb = c["bodies"]["terminal"]
        tx = (tb[0] + tb[3]) / 2
        ty = (tb[1] + tb[4]) / 2
        curve(f"{ref}_TC_lead_plus", [(tx - 1.75, ty, tb[5] - 1), (tx - 1.75, ty, tb[5] + 8), (tx - 4, ty + s * 10, tb[5] + 22)],
              0.7, mat("tc_green", "#2e7d32"), f"parts_{ref}")
        curve(f"{ref}_TC_lead_minus", [(tx + 1.75, ty, tb[5] - 1), (tx + 1.75, ty, tb[5] + 8), (tx - 1, ty + s * 10, tb[5] + 22)],
              0.7, M["white"], f"parts_{ref}")
    if kind == "resistor":
        (x1, y1), (x2, y2) = c["pins"]["1"], c["pins"]["2"]
        curve(f"{ref}_leads", [(x1, y1, -0.3), (x1, y1, 1.15), (x2, y2, 1.15), (x2, y2, -0.3)], 0.3, M["metal"], f"parts_{ref}")
        b = c["bodies"]["body"]
        for k, f in enumerate((0.25, 0.4, 0.55)):
            yy = b[1] + f * (b[4] - b[1])
            cube(f"{ref}_band{k}", [b[0] - 0.05, yy, b[2] + 0.2, b[3] + 0.05, yy + 0.5, b[5] + 0.05],
                 mat(f"band{k}", ("#8d6e63", "#212121", "#ff6f00")[k]), f"parts_{ref}")
    if kind == "header":
        for p, (x, y) in c["pins"].items():
            cube(f"{ref}_pin_{p}", [x - 0.32, y - 0.32, 0, x + 0.32, y + 0.32, 8.5], M["gold"], f"parts_{ref}")

# ---------------------------------------------------------------- wires
NET_MAT = {}
for i, w in enumerate(L["wires"]):
    col = w["color"]
    m = NET_MAT.setdefault(col, mat(f"wire_{col}", col, rough=0.55))
    z = 0.75 + 0.22 * (i % 4)
    pts = [(w["path"][0][0], w["path"][0][1], -0.4)]
    pts += [(x, y, z) for x, y in w["path"]]
    pts += [(w["path"][-1][0], w["path"][-1][1], -0.4)]
    curve(f"W{w['id']:02d}_{w['net']}", pts, 0.38, m)

# ---------------------------------------------------------------- pigtails and remote sensors
for ref, pt in L["pigtails"].items():
    ex, ey = pt["exit"]
    for k, w in enumerate(pt["wires"]):
        m = NET_MAT.setdefault(w["color"], mat(f"wire_{w['color']}", w["color"]))
        z = 0.9 + 0.2 * k
        pts = [(w["x"], w["y"], -0.4)] + [(x, y, z) for x, y in w["path"]]
        pts += [(ex - 6, ey + (k - 1.5) * 0.9, z + 0.5)]
        curve(f"{ref}_lead_{w['pin']}", pts, 0.42, m, f"pigtail_{ref}")
    sx, sy = -45.0, ey + {"U2": -8, "U7": 14, "U14": 40, "U1": -34}.get(ref, 0)
    curve(f"{ref}_cable", [(ex - 6, ey, 1.4), (ex - 16, ey, 1.0), (sx + 14, sy, 2.0), (sx + 9, sy, 3.0)],
          1.6, M["cable"], f"pigtail_{ref}")
    if ref == "U14":
        cube("POD_perfboard", [sx - 16, sy - 14, 0, sx + 16, sy + 14, 1.6], M["perf"], f"pigtail_{ref}")
        cube("POD_U8_ADS1115", [sx - 14, sy - 12, 4, sx + 14, sy + 5.5, 5.6], M["ads"], f"pigtail_{ref}", bevel=0.3)
        cube("POD_U14_translator", [sx - 14, sy + 6.5, 4, sx + 2, sy + 13.5, 5.6], M["u14"], f"pigtail_{ref}", bevel=0.3)
        cube("POD_J2_terminal", [sx + 3, sy + 6, 1.6, sx + 15, sy + 13.5, 9.5], M["term"], f"pigtail_{ref}")
    elif ref == "U1":
        cube("U1_ICM20948_board", [sx - 12.85, sy - 8.85, 2.2, sx + 12.85, sy + 8.85, 3.8], M["imu"], f"pigtail_{ref}", bevel=0.3)
        cube("U1_ICM20948_chip", [sx - 1.5, sy - 1.5, 3.8, sx + 1.5, sy + 1.5, 4.7], M["chip"], f"pigtail_{ref}")
    elif ref == "U2":
        cube("U2_BME680_board", [sx - 9, sy - 9, 2.2, sx + 9, sy + 9, 3.8], M["sensor"], f"pigtail_{ref}", bevel=0.3)
        cube("U2_BME680_sensor", [sx - 5, sy - 1.5, 3.8, sx - 2, sy + 1.5, 4.8], M["metal"], f"pigtail_{ref}")
    else:
        if VARIANT == "nocut3":   # Pixhawk-style module: carrier PCB with 3.3 V regulator and translator
            cube("U7_module_pcb", [sx - 11, sy - 10, -1.6, sx + 11, sy + 10, 0], M["sensor"], f"pigtail_{ref}", bevel=0.3)
        cube("U7_MS4525DO_body", [sx - 8, sy - 7, 0, sx + 8, sy + 7, 8], M["black"], f"pigtail_{ref}", bevel=0.6)
        for j, dy in enumerate((-3.5, 3.5)):
            cyl(f"U7_port_{j}", sx - 8 - 3, sy + dy, 3, 5, 1.4, M["white"], f"pigtail_{ref}")
            curve(f"U7_tube_{j}", [(sx - 8, sy + dy, 4), (sx - 22, sy + dy, 4), (sx - 36, sy + dy * 3, 0)],
                  1.6, M["tube"], f"pigtail_{ref}")
        cube("C3_at_sensor", [sx + 8.5, sy - 1, 2, sx + 11, sy + 1, 5], M["cap"], f"pigtail_{ref}")

# ---------------------------------------------------------------- extension plate with the EGT bank
pl0 = 65.0
outline_mesh("EXT_plate_PETG", [(pl0 - 1, 0), (88, 0), (88, 56), (pl0 - 1, 56)], T + 1.2, T + 4.2, M["plate"], "extension")
for i, (yy) in enumerate((3.5, 52.5)):
    outline_mesh(f"EXT_ear_{i}", rounded_rect(57.5, yy - 3.5, pl0, yy + 3.5, 1.5), T + 1.8, T + 4.2, M["plate"], "extension")
cube("EXT_perfboard", [66.0, 2.0, 7.0, 87.0, 54.0, 8.6], M["perf"], "extension")
for i in range(4):
    cyl(f"EXT_standoff_{i}", 67.5 + (i % 2) * 18, 4 + (i // 2) * 48, 2.6, 7.0, 1.6, M["brass"], "extension", verts=6)
egt_y = [10.5, 22.0, 33.5, 45.0]
for i, yy in enumerate(egt_y):
    cube(f"EGT{i + 1}_U{9 + i}_plastic", [67.5, yy - 1.27, 8.6, 85.5, yy + 1.27, 11.1], M["black"], "extension")
    cube(f"EGT{i + 1}_U{9 + i}_pcb", [64.0, yy - 4.2, 10.1, 89.0, yy - 2.6, 32.1], M["card"], "extension", bevel=0.3)
    cube(f"EGT{i + 1}_U{9 + i}_chip", [71.5, yy - 6.0, 13, 81.5, yy - 4.2, 21], M["chip"], "extension")
    cube(f"EGT{i + 1}_U{9 + i}_terminal", [72.9, yy - 12.7, 24.6, 80.1, yy - 4.2, 32.1], M["term"], "extension")
J12_N = 10 if VARIANT == "nocut3" else 9    # nocut3 carries both ribbon grounds
cube(f"J12_1x{J12_N}_header", [66.5, 50.6, 8.6, 66.5 + J12_N * 2.54, 53.1, 11.1], M["black"], "extension")
cube("R5_R8_EGT_CS_pullups", [69, 47.5, 8.6, 82, 49.3, 10.6], M["res"], "extension")
# harness J11 (+ flying EGT chip selects) -> J12
rainbow = ["#6d4c41", "#d32f2f", "#ef6c00", "#fdd835", "#43a047", "#1e88e5", "#8e24aa", "#9e9e9e", "#fafafa",
           "#212121"]
starts = [(x, y, 16.5) for p, (x, y) in L["components"].get("J11", {}).get("pins", {}).items()]
starts += [(f["x"], f["y"], 1.0) for f in L.get("flying", []) if not f["pad"]]
for k, (x, y, z0) in enumerate(starts[:10]):
    tx = 66.5 + 1.27 + k * 2.54
    curve(f"harness_{k + 1}", [(x, y, z0), (x, y, 30 + k * 0.1), (x + 10, y - 6, 42), (tx - 8, 46, 40),
                               (tx, 51.85, 26), (tx, 51.85, 11.1)], 0.42,
          NET_MAT.setdefault(rainbow[k], mat(f"rib_{k}", rainbow[k])), "extension")
for f in L.get("flying", []):
    if not f["pad"]:
        continue
    px, py, pz = f["pad"]
    mid = ((f["x"] + px) / 2, (f["y"] + py) / 2)
    curve(f"FLY_{f['ref']}_CS", [(f["x"], f["y"], -0.4), (f["x"], f["y"], 2.5), (mid[0], mid[1], 6.0), (px, py, pz)],
          0.35, NET_MAT.setdefault("#bdbdbd", mat("fly_cs", "#bdbdbd")), "wires")

# ---------------------------------------------------------------- export
out = ROOT / "model" / f"rb01emshat_protoboard{SUFFIX}.glb"
out.parent.mkdir(exist_ok=True)
bpy.ops.object.select_all(action="SELECT")
# curves -> meshes so the GLB carries the wires
for o in list(scene.objects):
    if o.type == "CURVE":
        bpy.context.view_layer.objects.active = o
bpy.ops.object.convert(target="MESH")
bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", export_apply=True, export_yup=True,
                          export_materials="EXPORT")
print("wrote", out)

if "--render" in ARGS:
    rd = ROOT / "renders"
    rd.mkdir(exist_ok=True)
    world = bpy.data.worlds.new("w")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.92, 0.93, 0.95, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.9
    for name, rot, energy in (("key", (50, 10, 35), 3.5), ("fill", (60, -20, 210), 1.2), ("top", (0, 0, 0), 1.0)):
        ld = bpy.data.lights.new(name, "SUN")
        ld.energy = energy
        ld.angle = math.radians(8)
        lo = bpy.data.objects.new(name, ld)
        lo.rotation_euler = [math.radians(a) for a in rot]
        scene.collection.objects.link(lo)
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            scene.render.engine = eng
            break
        except TypeError:
            continue
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.film_transparent = False
    try:
        scene.view_settings.view_transform = "AgX"
    except TypeError:
        pass
    cam_d = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    target = Vector((30, -30, -2))

    def shoot(name, loc, ortho=None, lens=50, tgt=target):
        cam.location = Vector(loc)
        d = tgt - cam.location
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler() if not ortho else (0, 0, 0)
        if ortho:
            cam_d.type = "ORTHO"
            cam_d.ortho_scale = ortho
        else:
            cam_d.type = "PERSP"
            cam_d.lens = lens
        cam_d.clip_start, cam_d.clip_end = 1, 5000
        scene.render.filepath = str(rd / f"{name}{SUFFIX}.png")
        bpy.ops.render.render(write_still=True)
        print("rendered", name)

    shoot("hero", (-95, -230, 190), lens=50)
    shoot("right", (230, -190, 150), lens=50, tgt=Vector((44, -30, -2)))
    shoot("top", (40, -28, 300), ortho=112)
    shoot("front", (40, -330, 30), lens=60, tgt=Vector((40, -28, 0)))
