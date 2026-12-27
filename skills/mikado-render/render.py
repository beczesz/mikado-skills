"""Photo-like still image of scene.glb + scene.json (made by ifc_to_scene.py), with Blender Cycles.

blender -b --factory-startup --disable-autoexec -P render.py -- scene.json --view garden [--width 1280] [--samples 32]
The first argument is the render settings file, see scene.example.json. One view in each run.
Geometry comes from the model. Finishes, plants and surroundings are assumptions.
"""
import argparse, json, math, os, random, re, sys, time

import bpy
import numpy as np
from mathutils import Vector, kdtree, noise

ap = argparse.ArgumentParser(prog="render.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("config")
ap.add_argument("--view", required=True, help="a name from 'views', or auto-sw, auto-se, auto-ne, auto-nw")
ap.add_argument("--width", type=int, default=1280)
ap.add_argument("--samples", type=int, default=32)
ap.add_argument("--assets", default=os.path.join(os.path.expanduser("~"), "mikado-render-assets"))
ap.add_argument("--out", help="PNG file; default: <view>.png beside the settings file")
ap.add_argument("--save", help="also save the scene as .blend, for work by hand")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

T0 = time.time()
random.seed(7)
CFG = json.load(open(args.config, encoding="utf-8"))
HERE = os.path.dirname(os.path.abspath(args.config))
GLB = os.path.join(HERE, CFG.get("scene", "scene.glb"))
INFO = json.load(open(os.path.splitext(GLB)[0] + ".json", encoding="utf-8"))
ELEMENTS, SURFACES = INFO["elements"], INFO["materials"]
HDRI = CFG.get("sky", "kloofendal_48d_partly_cloudy_puresky")
TERRAIN = ("IfcSite", "IfcGeographicElement")
FRAME_TYPES = ("IfcWindow", "IfcDoor")


def stop(text):
    print("STOP:", text)
    sys.stdout.flush()
    os._exit(2)


def asset(*parts):
    path = os.path.join(args.assets, *parts)
    if not os.path.exists(path):
        stop(f"missing asset {path}. Run get_assets.py first.")
    return path


def linear(c):
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


def color_of(rule):
    h = rule.get("color")
    return linear([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]) if h else None


# ---------------------------------------------------------------- materials
def new_material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]


def multiply(n, l, src, other=None, color=None):
    x = n.new("ShaderNodeMix")
    x.data_type, x.blend_type = "RGBA", "MULTIPLY"
    x.inputs[0].default_value = 1
    l.new(src, x.inputs[6])
    if color:
        x.inputs[7].default_value = (*color, 1)
    else:
        l.new(other, x.inputs[7])
    return x.outputs[2]


def map_range(n, l, src, lo, hi):
    r = n.new("ShaderNodeMapRange")
    r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = lo, hi
    l.new(src, r.inputs[0])
    return r.outputs[0]


def bevel(n, l, target, radius):
    v = n.new("ShaderNodeBevel")
    v.samples = 4
    v.inputs["Radius"].default_value = radius
    l.new(v.outputs[0], target)


def photo(name, tex, size, ramp=None, uv=None, bump=.01, edge=0, rough=(.6, 1), dirt=0, macro=0, tint=None):
    """Material from photographed maps; size is the width of one image in metres."""
    m, n, l, b = new_material(name)
    if uv:
        c = n.new("ShaderNodeUVMap")
        c.uv_map = uv
        src = c.outputs[0]
    else:
        src = n.new("ShaderNodeNewGeometry").outputs["Position"]
    mp = n.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / size,) * 3
    l.new(src, mp.inputs[0])

    def image(kind, data=True):
        t = n.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(asset(tex, kind + ".jpg"), check_existing=True)
        if data:
            t.image.colorspace_settings.name = "Non-Color"
        if not uv:
            t.projection, t.projection_blend = "BOX", .25
        l.new(mp.outputs[0], t.inputs[0])
        return t.outputs[0]

    out = image("Diffuse", False)
    if ramp:
        r = n.new("ShaderNodeValToRGB")
        for e, (pos, col) in zip(r.color_ramp.elements, ramp):
            e.position, e.color = pos, (*col, 1)
        l.new(out, r.inputs[0])
        out = r.outputs[0]
    if tint:
        out = multiply(n, l, out, color=tint)
    if macro:
        t = n.new("ShaderNodeTexNoise")
        t.inputs["Scale"].default_value, t.inputs["Detail"].default_value = .35, 8
        l.new(n.new("ShaderNodeNewGeometry").outputs["Position"], t.inputs["Vector"])
        out = multiply(n, l, out, map_range(n, l, t.outputs[0], 1 - macro, 1 + macro))
    if dirt:
        ao = n.new("ShaderNodeAmbientOcclusion")
        ao.samples = 4
        ao.inputs["Distance"].default_value = .45
        out = multiply(n, l, out, map_range(n, l, ao.outputs["AO"], 1 - dirt, 1))
    l.new(out, b.inputs["Base Color"])
    l.new(map_range(n, l, image("Rough"), *rough), b.inputs["Roughness"])
    bu = n.new("ShaderNodeBump")
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = 1, bump
    l.new(image("Displacement"), bu.inputs["Height"])
    if edge:
        bevel(n, l, bu.inputs["Normal"], edge)
    l.new(bu.outputs[0], b.inputs["Normal"])
    return m


def flat(name, color, rough, metal=0):
    m, n, l, b = new_material(name)
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    bevel(n, l, b.inputs["Normal"], .004)
    return m


def glass():
    m, n, l, _ = new_material("glass")
    n.clear()
    out, mix = n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeMixShader")
    tr, gl, fr = n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeBsdfGlossy"), n.new("ShaderNodeFresnel")
    tr.inputs[0].default_value = (.86, .9, .89, 1)
    gl.inputs["Roughness"].default_value, fr.inputs[0].default_value = .02, 1.65
    for a, b in ((fr.outputs[0], mix.inputs[0]), (tr.outputs[0], mix.inputs[1]), (gl.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs[0])):
        l.new(a, b)
    # Slightly uneven panes, so that reflections do not look computed
    t, bu = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeBump")
    t.inputs["Scale"].default_value = 1.6
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = .25, .012
    l.new(n.new("ShaderNodeNewGeometry").outputs["Position"], t.inputs["Vector"])
    l.new(t.outputs[0], bu.inputs["Height"])
    l.new(bu.outputs[0], gl.inputs["Normal"])
    return m


MADE = {}


def material(kind, color=None):
    key = (kind, tuple(round(c, 3) for c in color) if color else None)
    if key in MADE:
        return MADE[key]
    shade = lambda c, k: tuple(x * k for x in c)
    if kind == "plaster":
        c = tuple(min(x, .8) for x in color or (.8, .77, .7))
        m = photo("plaster", "painted_plaster_wall", 2, ((.25, shade(c, .74)), (.62, c)), bump=.004, edge=.015, rough=(.85, 1), dirt=.45, macro=.08)
    elif kind == "wood":
        c = color or (.38, .2, .1)
        m = photo("wood", "brown_planks_05", 1, ((.12, shade(c, .15)), (.68, c)), uv="grain", bump=.008, edge=.006, rough=(.45, .85), dirt=.4, macro=.15)
    elif kind == "tile":
        m = photo("tile", "clay_roof_tiles_03", 2.6, uv="slope", bump=.045, macro=.3, tint=color or (.92, .92, .9))
    elif kind == "concrete":
        m = photo("concrete", "concrete_floor_01", 2, bump=.004, edge=.01, dirt=.4, macro=.15, tint=color or (1.7, 1.7, 1.75))
    elif kind == "grass":
        m = photo("grass", "leafy_grass", 2, bump=.03, macro=.35, tint=color or (.40, .56, .25))
    elif kind == "frame":
        m = flat("frame", color or (.085, .032, .016), .38)
    elif kind == "metal":
        m = flat("metal", color or (.025, .025, .027), .42, .5)
    elif kind == "glass":
        m = glass()
    elif kind == "color":
        m = flat("color", color or (.5, .5, .5), .7)
    else:
        stop(f"unknown material '{kind}'. Use plaster, wood, tile, concrete, grass, frame, metal, glass or color.")
    MADE[key] = m
    return m


# The first match wins. English, Romanian and Hungarian surface names.
WORDS = [
    ("tile", r"roof ?tile|roofing|țigl|tigl|cserép|cserep"),
    ("wood", r"wood|timber|lumber|lemn|\bfa\b|deszka|fenyő|tölgy"),
    ("grass", r"grass|lawn|iarb|gazon|\bfű\b|gyep"),
    ("metal", r"metal|steel|iron|zinc|chrome|alumin|oțel|otel|acél|fém"),
    ("concrete", r"concrete|pavement|asphalt|gravel|stone|beton|piatr|\bkő\b|térkő"),
    ("plaster", r"stucco|plaster|paint|render|tencui|vakolat|festék"),
]


def choose(e, surface):
    """Return (kind, color, reason) for one surface of one element; kind None = invisible in the model."""
    s = surface or {"surface": "", "color": [.6, .6, .6], "transparency": 0}
    name = s["surface"] or ""
    for r in CFG.get("rules", []):
        if r.get("faces") or not all(re.search(r[k], v, re.I) for k, v in (("type", e["type"]), ("name", e["name"]), ("surface", name)) if k in r):
            continue
        return r["material"], color_of(r), "rule"
    if e["type"] in TERRAIN:
        return "grass", None, "terrain"
    if s["transparency"] >= .99:
        return None, None, "transparent in the model"
    if s["transparency"] > .1:
        return "glass", None, "transparent"
    model = linear(s["color"])
    for kind, words in WORDS:
        if re.search(words, name, re.I):
            if e["type"] in FRAME_TYPES and kind != "metal":
                break
            return kind, model if kind == "plaster" else None, "surface name"
    if e["type"] in FRAME_TYPES:
        return "frame", None, "window or door"
    return "color", model, "NO MATCH, plain model colour"


# ---------------------------------------------------------------- model
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB, loglevel=50)
SC = bpy.context.scene
COL = SC.collection
bpy.context.view_layer.update()


def element(ob):
    return ELEMENTS.get(ob.name) or ELEMENTS.get(ob.name.rsplit(".", 1)[0])


def left_out(e):
    cx, cy = ((e["min"][i] + e["max"][i]) / 2 for i in (0, 1))
    for r in CFG.get("exclude", []):
        b = r.get("box")
        if (not b or b[0] <= cx <= b[2] and b[1] <= cy <= b[3]) and all(re.search(r[k], e[k], re.I) for k in ("type", "name") if k in r):
            return True
    return False


terrain, house, table, dropped = [], [], {}, 0
for ob in [o for o in bpy.data.objects if o.type == "MESH"]:
    # Real world coordinates in the mesh, so that box projection sees the true wall directions
    mw = ob.matrix_world.copy()
    ob.data = ob.data.copy()
    ob.data.transform(mw)
    ob.parent = None
    ob.matrix_world.identity()
    e = element(ob)
    if not e:
        continue
    if e["type"] not in TERRAIN and left_out(e):
        dropped += 1
        bpy.data.objects.remove(ob)
        continue
    me, invisible = ob.data, set()
    if not me.materials:
        me.materials.append(None)
    for i, old in enumerate(me.materials):
        s = SURFACES.get(old.name) or SURFACES.get(old.name.rsplit(".", 1)[0]) if old else None
        kind, color, why = choose(e, s)
        key = (e["type"], (s or {}).get("surface") or "no surface", kind or "INVISIBLE", why)
        table[key] = table.get(key, 0) + 1
        if kind:
            me.materials[i] = material(kind, color)
        else:
            invisible.add(i)
    if len(invisible) == len(me.materials):
        bpy.data.objects.remove(ob)
        continue
    for r in CFG.get("rules", []):
        if r.get("faces") == "up" and all(re.search(r[k], e[k], re.I) for k in ("type", "name") if k in r):
            me.materials.append(material(r["material"], color_of(r)))
            for p in me.polygons:
                if p.normal.z > .3:
                    p.material_index = len(me.materials) - 1
    (terrain if e["type"] in TERRAIN else house).append(ob)

print("\nMATERIAL TABLE (element, surface in the model, material in the picture, reason, count)")
for k, c in sorted(table.items()):
    print("  ", " | ".join(k), "|", c)
print("Elements left out by 'exclude':", dropped)
if not house:
    stop("no building elements are left.")

# Texture directions: 'grain' runs along beams and up on boards, 'slope' follows the roof pitch
for ob in house:
    me = ob.data
    names = {m.name.split(".")[0] for m in me.materials if m}
    if not names & {"wood", "tile"}:
        continue
    P = np.array([v.co for v in me.vertices])
    beam = element(ob)["type"] in ("IfcBeam", "IfcColumn", "IfcMember")
    axis = Vector(np.linalg.svd(P - P.mean(0), full_matrices=False)[2][0]) if beam else Vector((0, 0, 1))
    grain, slope = me.uv_layers.new(name="grain"), me.uv_layers.new(name="slope")
    off, k = (random.random() * 5, .35) if beam else (0, 1)
    for p in me.polygons:
        N = p.normal
        U = axis - N * axis.dot(N)
        U = U.normalized() if U.length > .15 else N.orthogonal().normalized()
        V = N.cross(U)
        H = Vector((-N.y, N.x, 0))
        H = H.normalized() if H.length > 1e-4 else Vector((1, 0, 0))
        D = N.cross(H)
        sign = 1 if D.z > 0 else -1
        for li in p.loop_indices:
            q = me.vertices[me.loops[li].vertex_index].co
            grain.data[li].uv = (q.dot(U) + off, q.dot(V) * k + off)
            slope.data[li].uv = (sign * q.dot(H), sign * q.dot(D))

# Size of the building itself: roofs, windows and doors, so that fences do not count
core = [o for o in house if element(o)["type"] in ("IfcRoof",) + FRAME_TYPES] or house
lo = np.min([np.min([v.co for v in o.data.vertices], 0) for o in core], 0)
hi = np.max([np.max([v.co for v in o.data.vertices], 0) for o in core], 0)
CX, CY = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
SPAN = float(max(hi[0] - lo[0], hi[1] - lo[1]))


# ---------------------------------------------------------------- ground
def mesh_object(name, verts, faces, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    COL.objects.link(ob)
    return ob


def grid(nx, ny, point):
    v = [point(i, j) for j in range(ny + 1) for i in range(nx + 1)]
    f = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    return v, f


GRASS = material("grass")
if not terrain:
    z = CFG.get("ground_z", 0)
    print(f"No terrain in the model: flat ground at z = {z}")
    terrain.append(mesh_object("ground", *grid(30, 30, lambda i, j: (CX + (i - 15) * 4, CY + (j - 15) * 4, z)), GRASS))
names = {o.name for o in terrain}


def refresh():
    global DG
    bpy.context.view_layer.update()
    DG = bpy.context.evaluated_depsgraph_get()


def ground(x, y):
    """Point and normal of the ground, or None where something stands above it."""
    ok, loc, normal, _, ob, _ = SC.ray_cast(DG, (x, y, hi[2] + 200), (0, 0, -1))
    return (loc, normal) if ok and ob.name in names else None


refresh()
cells = {}
for o in terrain:
    for v in o.data.vertices:
        k = (round(v.co.x), round(v.co.y))
        cells[k] = max(cells.get(k, -1e9), v.co.z)
tx = [k[0] for k in cells]
ty = [k[1] for k in cells]
# Big terrain triangles have few corner points, so sample their surface too
pace = max(2, (max(tx) - min(tx)) / 80, (max(ty) - min(ty)) / 80)
for i in range(int((max(tx) - min(tx)) / pace) + 1):
    for j in range(int((max(ty) - min(ty)) / pace) + 1):
        x, y = min(tx) + i * pace, min(ty) + j * pace
        g = ground(x, y)
        if g:
            cells[(x, y)] = g[0].z
kd = kdtree.KDTree(len(cells))
for i, (x, y) in enumerate(cells):
    kd.insert((x, y, 0), i)
kd.balance()
ZS = list(cells.values())
BASE = float(np.median(ZS))


def far(i, j, step=6, half=60):
    """Ground that continues the terrain of the model to the horizon, hidden below the model itself."""
    x, y = CX + (i - half) * step, CY + (j - half) * step
    g = ground(x, y)
    if g:
        z = g[0].z - .7
    else:
        near = kd.find_n((x, y, 0), min(6, len(cells)))
        w = [1 / (q[2] + .1) ** 2 for q in near]
        z = sum(ZS[q[1]] * k for q, k in zip(near, w)) / sum(w)
        d = near[0][2]
        z = BASE + (z - BASE) * math.exp(-d / 90) - .1 + max(0, d - 60) * .12 * (.6 + noise.noise((x / 90, y / 90, 0)))
    if max(lo[0] - 6, min(tx) + 7) < x < min(hi[0] + 6, max(tx) - 7) and max(lo[1] - 6, min(ty) + 7) < y < min(hi[1] + 6, max(ty) - 7):
        z -= 6
    return x, y, z


names.add(mesh_object("surround", *grid(120, 120, far), GRASS).name)
refresh()

for n_, (x0, y0, x1, y1) in enumerate(CFG.get("patch_pits", [])):
    # Close a pit in the terrain, for example below a building that is left out
    M = 40
    ring = []
    for k in range(28):
        u = k / 27
        for x, y in ((x0 + u * (x1 - x0), y0), (x0 + u * (x1 - x0), y1), (x0, y0 + u * (y1 - y0)), (x1, y0 + u * (y1 - y0))):
            g = ground(x, y)
            if g:
                ring.append((x, y, g[0].z))
    if not ring:
        stop(f"patch_pits {n_ + 1}: no ground at its edge.")

    def cover(i, j):
        x, y = x0 + i / M * (x1 - x0), y0 + j / M * (y1 - y0)
        w = [(1 / (((x - a) ** 2 + (y - b) ** 2) ** 1.5 + 1e-4), z) for a, b, z in ring]
        z = sum(p * q for p, q in w) / sum(p for p, _ in w)
        g = ground(x, y)
        return x, y, max(z, g[0].z) if g else z

    v, f = grid(M, M, cover)
    Z = np.array([q[2] for q in v]).reshape(M + 1, M + 1)
    for _ in range(40):
        Z[1:-1, 1:-1] = (Z[1:-1, 1:-1] * 2 + Z[:-2, 1:-1] + Z[2:, 1:-1] + Z[1:-1, :-2] + Z[1:-1, 2:]) / 6
    v = [(x, y, float(Z[i // (M + 1), i % (M + 1)]) + .12 * min(1, min(i // (M + 1), M - i // (M + 1), i % (M + 1), M - i % (M + 1)) / 5) - .02) for i, (x, y, _) in enumerate(v)]
    names.add(mesh_object(f"patch{n_}", v, f, GRASS).name)
refresh()


# ---------------------------------------------------------------- camera
views = CFG.get("views", {})
if args.view in views:
    V = views[args.view]
elif args.view in ("auto-sw", "auto-se", "auto-ne", "auto-nw"):
    sx, sy = (1 if "e" in args.view[5:] else -1), (1 if "n" in args.view[5:] else -1)
    V = {"from": [CX + sx * ((hi[0] - lo[0]) / 2 + .45 * SPAN), CY + sy * ((hi[1] - lo[1]) / 2 + .7 * SPAN)], "to": [CX, CY, (max(lo[2], -1) + hi[2]) / 2], "lens": 28}
    print("Automatic view, put this in 'views' and adjust it:", json.dumps({args.view: {k: [round(float(q), 1) for q in v] if isinstance(v, list) else v for k, v in V.items()}}))
else:
    stop(f"no view '{args.view}'. In the settings: {', '.join(views) or 'none'}; automatic: auto-sw, auto-se, auto-ne, auto-nw.")
x, y = V["from"][:2]
g = ground(x, y)
if g is None and len(V["from"]) < 3:
    stop("the camera stands under or inside something. Move 'from', or give its height as a third number.")
eye = Vector((x, y, V["from"][2] if len(V["from"]) > 2 else g[0].z + V.get("eye", 1.65)))
lens = V.get("lens", 28)
cam = bpy.data.cameras.new(args.view)
co = bpy.data.objects.new(args.view, cam)
COL.objects.link(co)
SC.camera = co
to = Vector(V["to"]) - eye
level = Vector((to.x, to.y, 0))
co.location = eye
co.rotation_euler = level.to_track_quat("-Z", "Y").to_euler()  # level camera + vertical shift: walls stay vertical
cam.lens = lens
cam.shift_y = to.z / level.length * lens / 36
cam.clip_end = 2000
cam.dof.use_dof = True
cam.dof.focus_distance, cam.dof.aperture_fstop = level.length * .8, 5.6


# ---------------------------------------------------------------- plants
def load(name, want):
    with bpy.data.libraries.load(asset(name, name + ".blend"), link=False) as (src, dst):
        dst.objects = [q for q in src.objects if want(q)]
    if not dst.objects:
        stop(f"the plant file {name} has other object names now; check render.py.")
    for ob in dst.objects:
        for m in list(ob.modifiers):
            ob.modifiers.remove(m)
        ob.parent, ob.location = None, (0, 0, 0)
    return list(dst.objects)


def tree(src, x, y, size):
    g = ground(x, y)
    if g:
        ob = bpy.data.objects.new("tree", src.data)
        ob.location = g[0] - Vector((0, 0, .05))
        ob.scale = (size * random.uniform(.9, 1.1), size * random.uniform(.9, 1.1), size)
        ob.rotation_euler[2] = random.random() * 6.28
        COL.objects.link(ob)


if CFG.get("plants", True):
    # LOD1 trees: the most detailed ones need several GB more memory
    TREES = load("tree_small_02", lambda q: q == "tree_small_02_LOD1") + load("island_tree_02", lambda q: q == "island_tree_02_LOD1")
    for m in {m for o in TREES for m in o.data.materials if m}:
        for b in [q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED" and q.inputs["Base Color"].is_linked]:
            h = m.node_tree.nodes.new("ShaderNodeHueSaturation")
            h.inputs["Value"].default_value, h.inputs["Saturation"].default_value = 1.35, .95
            m.node_tree.links.new(b.inputs["Base Color"].links[0].from_socket, h.inputs["Color"])
            m.node_tree.links.new(h.outputs[0], b.inputs["Base Color"])
    for i, (x, y, size) in enumerate(CFG.get("trees", [])):
        tree(TREES[i % 2], x, y, size)
    near = SPAN / 2 + 40
    count = CFG.get("woods", 500)
    for i in range(count * 20):
        if count <= 0:
            break
        a, d = random.random() * math.tau, near + 280 * random.random() ** .7
        x, y = CX + d * math.cos(a), CY + d * math.sin(a)
        if noise.noise((x / 45, y / 45, 3)) > .02 and (Vector((x, y)) - eye.to_2d()).length > 35:
            tree(TREES[i % 2], x, y, random.uniform(1.6, 2.7))
            count -= 1
    GRASSES = load("grass_medium_01", lambda q: "LOD1" in q and "geonodes" in q and "nodes_LOD" not in q)
    FLOWERS = load("dandelion_01", lambda q: "LOD1" in q)
    for m in {m for o in GRASSES for m in o.data.materials if m}:
        for q in [q for q in m.node_tree.nodes if q.type == "GROUP"]:
            for k, v in (("Value", 2.8), ("Dead Amount", .12), ("Translucency", .55), ("Specular", .25), ("Saturation", .95)):
                if k in q.inputs:
                    q.inputs[k].default_value = v
    refresh()
    f = level.to_2d().normalized()
    half = math.atan(18 / lens) + .12
    lots = {}
    for _ in range(CFG.get("grass", 230000)):
        d = 1.2 + 36 * random.random() ** .85
        if random.random() > 1.25 * math.exp(-d / 22):
            continue
        a = random.uniform(-half, half)
        x, y = eye.x + d * (f.x * math.cos(a) - f.y * math.sin(a)), eye.y + d * (f.x * math.sin(a) + f.y * math.cos(a))
        g = ground(x, y)
        if not g or g[1].z < .5:
            continue
        cl = noise.noise((x / 3, y / 3, 1))
        src = random.choice(FLOWERS if random.random() < .004 + .012 * max(0, cl) else GRASSES)
        lots.setdefault(src.name, (src, []))[1].append((g[0], random.uniform(.55, .9) * (1 + .2 * cl) * (1 + d / 45)))
    for src, places in lots.values():
        # One small square for each plant; Blender repeats the plant on every square without copying it
        v, q = [], []
        for loc, size in places:
            a = random.random() * math.tau
            q.append(tuple(range(len(v), len(v) + 4)))
            v += [(loc.x + size / 2 ** .5 * math.cos(a + k * math.pi / 2), loc.y + size / 2 ** .5 * math.sin(a + k * math.pi / 2), loc.z) for k in range(4)]
        me = bpy.data.meshes.new("places")
        me.from_pydata(v, [], q)
        carrier = bpy.data.objects.new("places", me)
        plant = bpy.data.objects.new("plant", src.data)
        COL.objects.link(carrier)
        COL.objects.link(plant)
        plant.parent = carrier
        carrier.instance_type, carrier.use_instance_faces_scale, carrier.show_instancer_for_render = "FACES", True, False
    print("Grass and flowers:", sum(len(p) for _, p in lots.values()))

# ---------------------------------------------------------------- photographed sky, turned so that its sun is where we want it
world = bpy.data.worlds.new("sky")
SC.world = world
world.use_nodes = True
n, l = world.node_tree.nodes, world.node_tree.links
im = bpy.data.images.load(asset(HDRI, HDRI + ".exr"))
w, h = im.size
px = np.empty(w * h * 4, dtype=np.float32)
im.pixels.foreach_get(px)
j, i = np.unravel_index(px.reshape(h, w, 4)[:, :, :3].sum(2).argmax(), (h, w))
e, tc, mp = n.new("ShaderNodeTexEnvironment"), n.new("ShaderNodeTexCoord"), n.new("ShaderNodeMapping")
e.image = im
mp.inputs["Rotation"].default_value = (0, 0, -math.tau * ((i + .5) / w - .5) - math.radians(CFG.get("sun_from_deg", 225)))
l.new(tc.outputs["Generated"], mp.inputs[0])
l.new(mp.outputs[0], e.inputs[0])
l.new(e.outputs[0], n["Background"].inputs[0])
print("Sun height in this sky:", round(180 * ((j + .5) / h - .5)), "degrees")

# ---------------------------------------------------------------- render
SC.render.engine = "CYCLES"
pr = bpy.context.preferences.addons["cycles"].preferences
device = "CPU"
for kind in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
    try:
        pr.compute_device_type = kind
        pr.refresh_devices()
    except TypeError:
        continue
    if any(d.type == kind for d in pr.devices):
        for d in pr.devices:
            d.use = d.type == kind
        device = kind
        break
c = SC.cycles
c.device = "CPU" if device == "CPU" else "GPU"
c.samples, c.use_denoising, c.max_bounces, c.transparent_max_bounces, c.sample_clamp_indirect = args.samples, True, 8, 24, 8
world.cycles.sampling_method, world.cycles.sample_map_resolution = "MANUAL", 2048
SC.view_settings.view_transform, SC.view_settings.look = "AgX", "AgX - Medium High Contrast"
SC.view_settings.exposure = CFG.get("exposure", .55)
SC.render.resolution_x, SC.render.resolution_y = args.width, args.width * 9 // 16
out = os.path.abspath(args.out or os.path.join(HERE, args.view + ".png"))
SC.render.filepath = out
if args.save:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.save))
t = time.time()
bpy.ops.render.render(write_still=True)
print(f"DONE {out} on {device}, render {time.time() - t:.0f} s, total {time.time() - T0:.0f} s")
