"""Super Lemon hero, modelled from `refrences /Generated image 7.png`.

Shapes are written in the reference image's pixel coordinates, so any part can be
checked against the picture directly.  Faces -Y, Z up, 200 px = 1 unit.

    blender -b --factory-startup --python build_super_lemon.py -- [preview.png]
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

HERE = os.path.dirname(os.path.abspath(__file__))
S = 200.0
random.seed(7)


def X(px):
    return (px - 628) / S


def Z(py):
    return (1130 - py) / S


def P(px, py, y=0.0):
    return Vector((X(px), y, Z(py)))


# ---------------------------------------------------------------- materials
def linear(c):
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
                 for v in (x / 255 for x in c)) + (1.0,)


def material(name, rgb, rough=0.4, metal=0.0, bump=0.0, bump_scale=30.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = linear(rgb)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    m.diffuse_color = linear(rgb)
    if bump:
        co = nt.nodes.new("ShaderNodeTexCoord")
        tex = nt.nodes.new("ShaderNodeTexVoronoi")
        tex.inputs["Scale"].default_value = bump_scale
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.03
        nt.links.new(co.outputs["Object"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Distance"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


# ---------------------------------------------------------------- geometry
def new_object(name, verts, faces, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    if smooth:
        me.shade_smooth()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    COLLECTION.objects.link(ob)
    return ob


def modifier(ob, kind, **kw):
    mod = ob.modifiers.new(kind.title(), kind)
    for k, v in kw.items():
        setattr(mod, k, v)
    return mod


def loft(name, rings, mat, seg=48, power=2.0, cap=True):
    """rings: (centre, half_x, half_y, axis).  Super-ellipse cross sections."""
    verts, faces = [], []
    for centre, a, b, axis in rings:
        axis = Vector(axis).normalized()
        side = Vector((0, 1, 0)).cross(axis)
        if side.length < 1e-4:
            side = Vector((1, 0, 0))
        side.normalize()
        other = axis.cross(side).normalized()
        for i in range(seg):
            t = 2 * math.pi * i / seg
            c, s = math.cos(t), math.sin(t)
            c = math.copysign(abs(c) ** (2 / power), c)
            s = math.copysign(abs(s) ** (2 / power), s)
            verts.append(Vector(centre) + side * (a * c) + other * (b * s))
    for r in range(len(rings) - 1):
        for i in range(seg):
            j = (i + 1) % seg
            faces.append((r * seg + i, r * seg + j, (r + 1) * seg + j, (r + 1) * seg + i))
    if cap:
        faces.append(tuple(reversed(range(seg))))
        faces.append(tuple(range((len(rings) - 1) * seg, len(rings) * seg)))
    return new_object(name, verts, faces, mat)


def limb(name, path, mat, seg=32):
    """path: (point, radius) along a limb."""
    rings = []
    for i, (p, r) in enumerate(path):
        a = path[max(i - 1, 0)][0]
        b = path[min(i + 1, len(path) - 1)][0]
        rings.append((p, r, r, b - a))
    return loft(name, rings, mat, seg=seg)


def ball(name, centre, size, mat, seg=32, rings=20, rot=(0, 0, 0)):
    verts, faces = [], []
    for r in range(rings + 1):
        v = math.pi * r / rings
        for i in range(seg):
            u = 2 * math.pi * i / seg
            verts.append((size[0] * math.sin(v) * math.cos(u),
                          size[1] * math.sin(v) * math.sin(u),
                          -size[2] * math.cos(v)))
    for r in range(rings):
        for i in range(seg):
            j = (i + 1) % seg
            faces.append((r * seg + i, r * seg + j, (r + 1) * seg + j, (r + 1) * seg + i))
    ob = new_object(name, verts, faces, mat)
    ob.location = centre
    ob.rotation_euler = rot
    return ob


def box(name, centre, size, mat, radius=0.04, rot=(0, 0, 0)):
    h = [s / 2 for s in size]
    verts = [(x * h[0], y * h[1], z * h[2]) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    ob = new_object(name, verts, faces, mat)
    ob.location = centre
    ob.rotation_euler = rot
    modifier(ob, 'BEVEL', width=radius, segments=4)
    modifier(ob, 'WEIGHTED_NORMAL')
    return ob


def spline(pts, closed=False, steps=8):
    pts = [Vector(p) for p in pts]
    n = len(pts)
    out = []
    for i in range(n if closed else n - 1):
        p0 = pts[(i - 1) % n] if closed or i > 0 else pts[i]
        p1, p2 = pts[i], pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if closed or i + 2 < n else p2
        for s in range(steps):
            t = s / steps
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    if not closed:
        out.append(pts[-1])
    return out


def tube(name, points, radius, mat, closed=False, taper=False):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = radius
    cu.bevel_resolution = 5
    cu.use_fill_caps = True
    sp = cu.splines.new('POLY')
    sp.points.add(len(points) - 1)
    for i, p in enumerate(points):
        sp.points[i].co = (*p, 1)
        if taper:
            sp.points[i].radius = 0.35 + 0.65 * math.sin(math.pi * i / (len(points) - 1))
    sp.use_cyclic_u = closed
    cu.materials.append(mat)
    ob = bpy.data.objects.new(name, cu)
    COLLECTION.objects.link(ob)
    return ob


def inside(p, poly):
    hit = False
    for i in range(len(poly)):
        a, b = poly[i], poly[i - 1]
        if (a.y > p.y) != (b.y > p.y) and p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x:
            hit = not hit
    return hit


def sheet(name, outline, depth, mat, holes=(), grid=9.0, thick=0.03, smooth_outline=True, bevel=0.0):
    """A thin part drawn as a pixel outline; depth(px, py) gives its front y."""
    def loop(pts):
        pts = [Vector((p[0], p[1])) for p in pts]
        return spline(pts, True, 6) if smooth_outline else pts

    loops = [loop(outline)] + [loop(h) for h in holes]
    verts, edges = [], []
    for lp in loops:
        start = len(verts)
        verts += lp
        edges += [(start + i, start + (i + 1) % len(lp)) for i in range(len(lp))]

    def keep(p):
        return inside(p, loops[0]) and not any(inside(p, h) for h in loops[1:])

    border = list(verts)
    xs, ys = [v.x for v in border], [v.y for v in border]
    y = min(ys) + grid / 2
    while y < max(ys):
        x = min(xs) + grid / 2
        while x < max(xs):
            p = Vector((x, y))
            if keep(p) and min((p - b).length_squared for b in border) > (grid * 0.4) ** 2:
                verts.append(p)
            x += grid
        y += grid
    out, _, tris, *_ = delaunay_2d_cdt(verts, edges, [], 0, 1e-5)
    faces = [t for t in tris if keep((out[t[0]] + out[t[1]] + out[t[2]]) / 3)]
    co = [P(v.x, v.y, depth(v.x, v.y)) for v in out]
    # face the camera (-Y): flip any triangle that winds the other way
    fixed = []
    for f in faces:
        a, b, c = (co[i] for i in f)
        fixed.append(tuple(f) if (b - a).cross(c - a).y < 0 else tuple(reversed(f)))
    ob = new_object(name, co, fixed, mat)
    modifier(ob, 'SOLIDIFY', thickness=thick, offset=-1.0, use_even_offset=False)
    if bevel:
        modifier(ob, 'BEVEL', width=bevel, segments=2, limit_method='ANGLE')
    return ob


def surface_of(*obs):
    """Front-surface depth of the given objects, by casting a ray along +Y."""
    trees = []
    for ob in obs:
        bpy.context.view_layer.update()
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ev.to_mesh()
        mw = ob.matrix_world
        trees.append(BVHTree.FromPolygons([mw @ v.co for v in me.vertices],
                                          [list(p.vertices) for p in me.polygons]))
        ev.to_mesh_clear()

    def depth(px, py, lift=0.0):
        best = None
        for reach in (0, 3, 6, 10, 16, 24, 36):  # step inwards when just off the edge
            cx = px + (628 - px) * reach / 200
            for t in trees:
                hit = t.ray_cast(Vector((X(cx), -20, Z(py))), Vector((0, 1, 0)))[0]
                if hit and (best is None or hit.y < best):
                    best = hit.y
            if best is not None:
                return best - lift
        return -lift

    return depth


def on(depth, lift):
    return lambda px, py: depth(px, py, lift)


def path_on(depth, pts, lift, closed=False):
    return [P(p.x, p.y, depth(p.x, p.y, lift))
            for p in spline([Vector(q) for q in pts], closed, 8)]


# ---------------------------------------------------------------- leaves
def leaf_image(name, veins, size=1024, base=(62, 140, 22), light=(128, 190, 40), vein=(170, 212, 72)):
    """veins: list of ((u0, v0), (u1, v1), width_px) in 0..1 texture space."""
    px = [0.0] * (size * size * 4)
    for j in range(size):
        for i in range(size):
            n = noise.noise(Vector((i / 90, j / 90, 0.3))) * 0.5 + noise.noise(Vector((i / 11, j / 11, 2))) * 0.22
            t = min(max(0.45 + n, 0), 1)
            k = (j * size + i) * 4
            for c in range(3):
                px[k + c] = (base[c] + (light[c] - base[c]) * t) / 255
            px[k + 3] = 1.0
    for (a, b, w) in veins:
        a, b = Vector(a) * size, Vector(b) * size
        d = b - a
        steps = int(d.length) + 1
        for s in range(steps):
            t = s / steps
            # gentle curve towards the tip
            p = a + d * t + Vector((-d.y, d.x)) * 0.05 * math.sin(math.pi * t)
            r = max(w * (1 - 0.75 * t), 1.0)
            for dy in range(-int(r) - 1, int(r) + 2):
                for dx in range(-int(r) - 1, int(r) + 2):
                    x, y = int(p.x) + dx, int(p.y) + dy
                    f = min(max(r - math.hypot(dx, dy) + 0.5, 0), 1) * 0.8
                    if f and 0 <= x < size and 0 <= y < size:
                        k = (y * size + x) * 4
                        for c in range(3):
                            px[k + c] = max(px[k + c], px[k + c] + (vein[c] / 255 - px[k + c]) * f)
    img = bpy.data.images.new(name, size, size, alpha=True)
    img.pixels.foreach_set(px)
    img.pack()
    return img


def leaf_material(name, img):
    m = material(name, (80, 160, 30), rough=0.48, bump=0.25, bump_scale=22)
    nt = m.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return m


def set_uv(ob, uv_of):
    uv = ob.data.uv_layers.new(name="UVMap")
    for loop in ob.data.loops:
        uv.data[loop.index].uv = uv_of(ob.data.vertices[loop.vertex_index].co)


def head_leaf(name, outline, base, tip, mat, y):
    b, t = Vector(base), Vector(tip)
    axis = (t - b) / (t - b).length_squared
    across = Vector((-(t - b).y, (t - b).x))
    across.normalize()
    half = max(abs((Vector(p) - b).dot(across)) for p in outline)

    def depth(px, py):
        v = Vector((px, py)) - b
        s, w = v.dot(axis), v.dot(across) / half
        return y - 0.14 * w * w + 0.12 * math.sin(s * math.pi)   # cupped along the midrib

    ob = sheet(name, outline, depth, mat, grid=7, thick=0.022)

    def uv_of(co):
        v = Vector((co.x * S + 628, 1130 - co.z * S)) - b
        return (v.dot(axis), 0.5 + 0.5 * v.dot(across) / half)

    set_uv(ob, uv_of)
    tube(name + "_midrib", [P(*(b + (t - b) * s), depth(*(b + (t - b) * s)) - 0.018)
                            for s in [i / 16 * 0.88 for i in range(17)]],
         0.016, M["vein"], taper=True)
    return ob


# ---------------------------------------------------------------- build
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "SuperLemon"


def collection(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


HERO = collection("SuperLemonHero")
STUDIO = collection("Studio")
COLLECTION = HERO

M = {
    "skin": material("LemonSkin", (255, 212, 0), 0.42, bump=0.55, bump_scale=17),
    "suit": material("SuitYellow", (252, 196, 5), 0.36, bump=0.08, bump_scale=45, coat=0.15),
    "suit2": material("SuitGold", (222, 158, 16), 0.42, bump=0.08, bump_scale=45),
    "boot": material("BootYellow", (255, 202, 5), 0.28, bump=0.06, bump_scale=35, coat=0.3),
    "grey": material("ArmorGrey", (112, 112, 108), 0.4, 0.75, bump=0.05),
    "silver": material("Silver", (190, 190, 184), 0.28, 0.9),
    "frame": material("GoggleFrame", (74, 74, 74), 0.33, 0.6),
    "belt": material("BeltDark", (62, 46, 32), 0.6, bump=0.15, bump_scale=40),
    "pouch": material("PouchTan", (202, 142, 30), 0.55, bump=0.15, bump_scale=40),
    "eye": material("EyeCream", (236, 196, 124), 0.35),
    "iris": material("Iris", (104, 58, 20), 0.4),
    "black": material("Black", (22, 14, 8), 0.3),
    "white": material("Glint", (255, 255, 255), 0.2),
    "emblem": material("EmblemGreen", (44, 104, 14), 0.18, coat=1.0),
    "lime": material("EmblemLeaf", (232, 222, 34), 0.25, coat=0.5),
    "vein": material("LeafVein", (150, 196, 62), 0.5),
    "collar": material("CollarGreen", (66, 132, 28), 0.5, bump=0.25, bump_scale=22),
    "stem": material("Stem", (196, 162, 20), 0.5, bump=0.3, bump_scale=30),
}

# ---- head
HC = P(620, 392, 0.0)
RX, RY, RZ = 239 / S, 1.08, 216 / S


def build_head():
    seg, rings = 288, 200
    verts, faces = [], []
    for r in range(rings + 1):
        v = math.pi * r / rings
        for i in range(seg):
            u = 2 * math.pi * i / seg
            d = Vector((math.sin(v) * math.cos(u), math.sin(v) * math.sin(u), -math.cos(v)))
            # broad at the cheeks, a little narrower towards the crown
            w = 1.0 - 0.055 * max(d.z, 0) ** 1.5 + 0.018 * max(-d.z, 0)
            p = Vector((d.x * RX * w, d.y * RY * w, d.z * RZ))
            nub = max(d.dot(Vector((0.46, 0.02, 0.89)).normalized()), 0) ** 60
            pore = noise.voronoi(p * 16.0)[0][0]
            p += d * (0.15 * nub + 0.014 * (min(pore, 0.6) - 0.3) + 0.006 * noise.noise(p * 5))
            verts.append(p + HC)
    for r in range(rings):
        for i in range(seg):
            j = (i + 1) % seg
            faces.append((r * seg + i, r * seg + j, (r + 1) * seg + j, (r + 1) * seg + i))
    return new_object("Head", verts, faces, M["skin"])


head = build_head()
hd = surface_of(head)

limb("Stem", [(P(716, 215, 0.02), 0.17), (P(737, 197, 0.0), 0.14), (P(743, 181, 0.0), 0.07),
              (P(745, 172, 0.0), 0.02)], M["stem"])

side_veins = []
for s in (0.14, 0.29, 0.44, 0.59, 0.73):
    for d in (-1, 1):
        side_veins.append(((s, 0.5), (s + 0.2, 0.5 + d * 0.42), 5))
leaf_tex = leaf_image("leaf_head", [((0, 0.5), (0.95, 0.5), 10)] + side_veins, size=768,
                      base=(44, 112, 16), light=(100, 166, 32), vein=(150, 198, 60))
leaf_mat = leaf_material("Leaf", leaf_tex)
head_leaf("LeafUp", [(737, 185), (688, 170), (648, 130), (628, 80), (621, 18), (668, 40),
                     (718, 70), (748, 110), (750, 150)], (741, 185), (621, 18), leaf_mat, -0.08)
head_leaf("LeafRight", [(752, 198), (772, 160), (808, 122), (860, 104), (915, 112), (980, 142),
                        (940, 178), (895, 214), (840, 226), (795, 216)], (752, 198), (980, 142),
          leaf_mat, -0.04)

# ---- goggles and face
goggle_out = [(429, 400), (442, 374), (474, 361), (522, 364), (566, 382), (598, 404), (622, 411),
              (650, 402), (688, 378), (732, 360), (776, 355), (803, 364), (809, 390), (802, 427),
              (782, 457), (748, 480), (706, 486), (672, 475), (650, 453), (634, 440), (615, 439),
              (600, 452), (576, 474), (541, 489), (499, 489), (464, 475), (440, 450), (430, 424)]
lens_l = [(470, 412), (482, 390), (510, 381), (545, 388), (576, 405), (590, 424), (580, 447),
          (556, 465), (522, 471), (493, 463), (475, 441)]
lens_r = [(652, 424), (668, 405), (698, 387), (733, 376), (758, 381), (768, 398), (766, 425),
          (750, 450), (724, 466), (692, 468), (666, 453)]

# eyes sit just above the skin, frame stands proud of them
for n, lens, ix in (("EyeL", lens_l, 553), ("EyeR", lens_r, 688)):
    grown = [((p[0] - ix) * 1.08 + ix, (p[1] - 424) * 1.08 + 424) for p in lens]
    sheet(n, grown, on(hd, 0.052), M["eye"], grid=5, thick=0.04)
    for suffix, rad, lift, key, dx, dy in (("Iris", 19, 0.068, "iris", 0, 0), ("Pupil", 10, 0.082, "black", 0, 0),
                                           ("Glint", 4.5, 0.095, "white", -5, -6)):
        circle = [(ix + dx + rad * math.cos(a), 422 + dy + rad * math.sin(a))
                  for a in [i / 12 * 2 * math.pi for i in range(12)]]
        sheet(n + suffix, circle, on(hd, lift), M[key], grid=3, thick=0.012)

sheet("GoggleFrame", goggle_out, on(hd, 0.13), M["frame"], holes=[lens_l, lens_r], grid=8, thick=0.1, bevel=0.018)
tube("GoggleRim", path_on(hd, goggle_out, 0.128, True), 0.022, M["silver"], closed=True)
tube("LensRimL", path_on(hd, lens_l, 0.128, True), 0.02, M["silver"], closed=True)
tube("LensRimR", path_on(hd, lens_r, 0.128, True), 0.02, M["silver"], closed=True)
for n, pts in (("StrapL", [(434, 410), (412, 405), (392, 396)]), ("StrapR", [(806, 385), (830, 378), (851, 370)])):
    tube(n, path_on(hd, pts, 0.03), 0.05, M["frame"])

for n, pts in (("BrowL", [(510, 364), (530, 358), (552, 368), (574, 382)]),
               ("BrowR", [(660, 384), (684, 366), (706, 355), (724, 357)])):
    tube(n, path_on(hd, pts, 0.05), 0.052, M["black"], taper=True)
tube("Smile", path_on(hd, [(564, 501), (590, 515), (626, 522), (662, 515), (691, 495)], 0.022),
     0.026, M["black"], taper=True)

# ---- torso
UP = (0, 0, 1)


def trunk(name, table, mat, power=2.5):
    return loft(name, [(P(628, py, y), w / S, d, UP) for py, w, d, y in table], mat, seg=64, power=power)


# (pixel height, half width px, half depth, depth centre)
torso = trunk("Torso", [(884, 92, 0.33, 0), (850, 112, 0.43, 0), (815, 110, 0.43, 0), (770, 112, 0.43, 0),
                        (725, 132, 0.48, 0), (675, 152, 0.52, 0), (630, 150, 0.50, 0), (600, 118, 0.42, 0),
                        (575, 70, 0.30, 0)], M["suit"])
td = surface_of(torso)


def mirror(pts):
    return [(1256 - x, y) for x, y in pts]


def panel(name, pts, mat, lift, thick=0.04, both=True):
    for suffix, q in (("L", pts), ("R", mirror(pts))) if both else (("", pts),):
        sheet(name + suffix, q, on(td, lift), mat, grid=8, thick=thick, smooth_outline=False, bevel=0.01)


panel("ChestPlate", [(497, 636), (548, 619), (596, 690), (628, 716), (628, 738), (590, 722), (548, 690)],
      M["suit2"], 0.02)
panel("SidePanel", [(486, 694), (516, 706), (534, 748), (572, 778), (566, 808), (530, 800), (520, 762),
                    (488, 726)], M["grey"], 0.035)
panel("SideInset", [(505, 722), (520, 732), (528, 766), (512, 754)], M["silver"], 0.055, 0.02)
panel("Harness", [(488, 622), (514, 612), (538, 650), (506, 702), (478, 690)], M["pouch"], 0.06)
panel("ShoulderClasp", [(470, 590), (494, 578), (538, 634), (520, 650)], M["silver"], 0.085, 0.05)
panel("HipPlate", [(506, 846), (548, 846), (556, 868), (522, 884), (500, 876)], M["grey"], 0.03)
for s, px in (("L", 570), ("R", 686)):
    tube("SeamBelly" + s, path_on(td, [(px, 742), (px + (628 - px) * 0.25, 800)], 0.002), 0.01, M["suit2"])
    tube("SeamWaist" + s, path_on(td, [(px, 845), (px + (628 - px) * 0.75, 884)], 0.002), 0.012, M["suit2"])
tube("Zip", path_on(td, [(635, 730), (635, 765), (635, 803)], 0.012), 0.03, M["grey"])
tube("ZipLine", path_on(td, [(635, 732), (635, 765), (635, 802)], 0.042), 0.009, M["silver"])

# chest emblem
ey = min(td(px, py) for px, py in ((635, 672), (600, 672), (670, 672), (635, 640), (635, 705)))


def disc(name, radius_px, y, depth, mat, bevel=0.015):
    ob = loft(name, [(P(635, 672, y + depth), radius_px / S, radius_px / S, (0, -1, 0)),
                     (P(635, 672, y), radius_px / S, radius_px / S, (0, -1, 0))], mat, seg=64)
    modifier(ob, 'BEVEL', width=bevel, segments=3, limit_method='ANGLE')
    return ob


disc("EmblemBase", 58, ey - 0.07, 0.16, M["silver"], 0.025)
disc("EmblemRing", 47, ey - 0.085, 0.05, M["frame"])
disc("EmblemCore", 38, ey - 0.105, 0.05, M["emblem"], 0.02)


def ring(name, radius_px, y, thick, mat):
    tube(name, [P(635 + radius_px * math.cos(a), 672 + radius_px * math.sin(a), y)
                for a in [i / 48 * 2 * math.pi for i in range(48)]], thick, mat, closed=True)


ring("EmblemLip", 52, ey - 0.075, 0.024, M["silver"])
ring("EmblemInner", 39, ey - 0.108, 0.012, M["silver"])
sheet("EmblemLeaf", [(610, 693), (609, 672), (622, 657), (643, 652), (662, 652), (657, 672),
                     (645, 688), (628, 694)], lambda px, py: ey - 0.125, M["lime"], grid=5, thick=0.025)
tube("EmblemVein", [P(px, py, ey - 0.13) for px, py in ((607, 696), (628, 678), (650, 662))], 0.006, M["suit2"])

# belt
loft("Belt", [(P(628, 842, 0), 116 / S, 0.465, UP), (P(628, 806, 0), 114 / S, 0.46, UP)], M["belt"], seg=64, power=2.5)
BF = -0.47
box("Buckle", P(636, 826, BF - 0.04), (84 / S, 0.1, 56 / S), M["boot"], 0.05)
box("BuckleInset", P(636, 826, BF - 0.095), (52 / S, 0.04, 28 / S), M["suit"], 0.03)
for s, px in (("L", 551), ("R", 721)):
    box("Clip" + s, P(px, 824, BF - 0.02), (28 / S, 0.08, 50 / S), M["silver"], 0.022)
for s, px, turn in (("L", 486, -0.38), ("R", 771, 0.38)):
    box("Pouch" + s, P(px, 820, -0.34), (58 / S, 0.26, 92 / S), M["pouch"], 0.07, (0, -turn * 0.25, turn))
    box("PouchFlap" + s, P(px, 794, -0.36), (64 / S, 0.29, 38 / S), M["pouch"], 0.05, (0, -turn * 0.25, turn))
    ball("PouchStud" + s, P(px - turn * 8, 806, -0.52), (0.04, 0.03, 0.04), M["silver"])

# neck collar
for n, z, w, d in (("Neck", 590, 96, 0.4),):
    loft(n, [(P(628, z + 24, 0), w / S, d, UP), (P(628, z - 16, 0), (w - 20) / S, d - 0.06, UP)], M["frame"])

# ---- arms


def mix_path(points, radii, steps=6):
    line = spline(points, False, steps)
    n = len(line) - 1
    out = []
    for i, p in enumerate(line):
        f = i / n * (len(radii) - 1)
        k = min(int(f), len(radii) - 2)
        out.append((p, radii[k] + (radii[k + 1] - radii[k]) * (f - k)))
    return out


def cuff(name, a, b, t, radius, mat, width, swell=0.015):
    axis = (b - a).normalized()
    c = a.lerp(b, t)
    ob = loft(name, [(c - axis * width / 2, radius + swell, radius + swell, axis),
                     (c + axis * width / 2, radius + swell, radius + swell, axis)], mat, seg=40)
    modifier(ob, 'BEVEL', width=0.02, segments=3, limit_method='ANGLE')
    return ob


def fist(name, centre, axis, curl, mat, size=1.0):
    """Closed hand: axis runs wrist -> knuckles, curl is where the fingers wrap to."""
    ax = axis.normalized()
    front = (curl - ax * curl.dot(ax)).normalized()
    side = ax.cross(front).normalized()

    def at(a, f, s):
        return centre + (ax * a + front * f + side * s) * size

    parts = [limb(name, [(at(-0.31, 0, 0), 0.17 * size), (at(-0.2, 0, 0), 0.25 * size),
                         (at(0.02, -0.02, 0), 0.31 * size), (at(0.18, -0.02, 0), 0.27 * size),
                         (at(0.25, -0.02, 0), 0.15 * size)], mat)]
    for i, s in enumerate((-0.21, -0.07, 0.07, 0.21)):
        pts = [at(0.17, 0.03, s), at(0.22, 0.2, s), at(0.08, 0.3, s), at(-0.09, 0.26, s)]
        parts.append(limb(f"{name}_finger{i}", mix_path(pts, [0.09 * size, 0.092 * size, 0.08 * size]), mat, seg=20))
        parts.append(ball(f"{name}_tip{i}", at(-0.09, 0.26, s), (0.079 * size,) * 3, mat, 20, 12))
    thumb = [at(-0.19, 0.08, -0.25), at(-0.13, 0.29, -0.2), at(-0.06, 0.37, -0.04)]
    parts.append(limb(name + "_thumb", mix_path(thumb, [0.13 * size, 0.105 * size, 0.09 * size]), mat, seg=20))
    parts.append(ball(name + "_thumbtip", thumb[-1], (0.089 * size,) * 3, mat, 20, 12))
    return parts


# viewer's left arm: elbow low and out, fist held forward
sl, el, wl = P(490, 644, 0.02), P(410, 728, -0.08), P(330, 700, -0.52)
limb("ArmUpperL", mix_path([sl, P(440, 682, 0.0), el], [0.235, 0.22, 0.21]), M["suit"])
limb("ArmLowerL", mix_path([el, P(376, 735, -0.22), wl], [0.21, 0.275, 0.245]), M["suit"])
ball("ElbowL", el, (0.215,) * 3, M["suit"])
cuff("ArmBandL", el, wl, 0.22, 0.262, M["frame"], 0.13, 0.022)
cuff("GauntletL", el, wl, 0.78, 0.262, M["suit"], 0.15, 0.025)
cuff("GauntletRimL", el, wl, 0.55, 0.275, M["suit2"], 0.05, 0.012)
fist("HandL", P(297, 680, -0.72), (P(297, 680, -0.72) - wl) + Vector((-0.1, 0, 0.16)),
     Vector((0.8, -0.65, -0.1)), M["suit"], 1.06)

# viewer's right arm: raised, fist beside the head
sr, er, wr = P(768, 640, 0.02), P(905, 647, -0.1), P(956, 532, -0.28)
limb("ArmUpperR", mix_path([sr, P(838, 670, -0.02), er], [0.235, 0.235, 0.24]), M["suit"])
limb("ArmLowerR", mix_path([er, P(942, 598, -0.18), wr], [0.24, 0.285, 0.235]), M["suit"])
ball("ElbowR", er, (0.245,) * 3, M["suit"])
cuff("ArmBandR", er, wr, 0.14, 0.27, M["frame"], 0.14, 0.022)
cuff("GauntletR", er, wr, 0.8, 0.255, M["suit"], 0.15, 0.028)
cuff("GauntletRimR", er, wr, 0.55, 0.278, M["suit2"], 0.05, 0.012)
fist("HandR", P(950, 476, -0.34), Vector((-0.08, -0.12, 1.0)), Vector((-0.75, -0.65, 0)), M["suit"], 1.08)
for s, c in (("L", sl), ("R", sr)):
    ball("ShoulderPad" + s, c + Vector((0, 0.02, 0.02)), (0.26, 0.27, 0.25), M["suit"])

# ---- legs and boots
for s, sign, hip, knee, ankle, toe in (
        ("L", -1, (573, 866), (512, 938), (481, 1005), (396, 1096)),
        ("R", 1, (683, 866), (744, 938), (775, 1005), (860, 1096))):
    h, k, a = P(*hip, 0.0), P(*knee, -0.08), P(*ankle, -0.02)
    leg_ob = limb("Leg" + s, mix_path([h, k, a], [0.27, 0.235, 0.2]), M["suit"])
    # angular knee armour and thigh stripe, wrapped on the leg
    ld = surface_of(leg_ob)
    flip = (lambda q: q) if sign < 0 else mirror
    for n, pts, key, lift in (
            ("KneePad", [(478, 916), (512, 908), (526, 934), (512, 966), (488, 976), (462, 962), (458, 940)], "grey", 0.05),
            ("KneeRidge", [(482, 926), (505, 920), (510, 938), (494, 962), (474, 954)], "silver", 0.08),
            ("ThighStripe", [(530, 862), (544, 866), (516, 902), (494, 922), (486, 912), (508, 890)], "grey", 0.03)):
        sheet(n + s, flip(pts), on(ld, lift), M[key], grid=7, thick=0.04, smooth_outline=False, bevel=0.012)
    # boot shaft
    bx = 476 if sign < 0 else 780
    loft("BootShaft" + s, [(P(bx - sign * -2, 1062, -0.04), 0.31, 0.32, UP), (P(bx, 1025, 0.0), 0.29, 0.30, UP),
                           (P(bx - sign * 10, 978, 0.0), 0.285, 0.29, UP)], M["boot"], seg=48, power=2.3)
    loft("BootCuff" + s, [(P(bx - sign * 10, 988, 0.0), 0.31, 0.315, UP), (P(bx - sign * 14, 966, 0.0), 0.315, 0.32, UP)],
         M["boot"], seg=48, power=2.3).modifiers.new("Bevel", 'BEVEL').width = 0.025
    # foot, turned outwards
    back = P(bx - sign * 22, 1090, 0.14)
    tip = P(toe[0], toe[1], -0.34)
    fwd = tip - back
    fwd.z = 0
    fwd.normalize()
    rings = []
    length = (Vector((tip.x, tip.y, 0)) - Vector((back.x, back.y, 0))).length + 0.1
    for t, w, hh in ((-0.2, 0.15, 0.13), (-0.08, 0.28, 0.21), (0.2, 0.33, 0.24), (0.45, 0.335, 0.225),
                     (0.68, 0.36, 0.22), (0.86, 0.35, 0.2), (0.98, 0.29, 0.16), (1.05, 0.18, 0.1), (1.08, 0.04, 0.03)):
        c = back + fwd * (length * t)
        c.z = hh + 0.075
        rings.append((c, w, hh, fwd))
    loft("Foot" + s, rings, M["boot"], seg=48, power=2.5)
    sole = [(Vector((c.x, c.y, 0.07)), w * 1.04, 0.065, fwd) for c, w, hh, _ in rings]
    loft("Sole" + s, sole, M["boot"], seg=40, power=3.5)

# ---- cape


def segment(a, b, w, uv):
    return (uv(a), uv(b), w)


CAPE_BOX = (130, 460, 1110, 990)


def cape_uv(p):
    x0, y0, x1, y1 = CAPE_BOX
    return ((p[0] - x0) / (x1 - x0), (y1 - p[1]) / (y1 - y0))


veins = []
for a, b, w in (((470, 590), (175, 490), 9), ((480, 640), (150, 610), 8), ((480, 680), (180, 760), 8),
                ((500, 720), (290, 890), 9), ((530, 760), (440, 880), 7), ((785, 590), (1082, 680), 9),
                ((785, 660), (1040, 780), 8), ((760, 710), (940, 965), 9), ((730, 760), (830, 900), 7),
                ((600, 700), (610, 880), 7), ((656, 700), (660, 880), 7),
                ((340, 560), (330, 490), 4), ((300, 610), (170, 570), 4), ((330, 680), (215, 700), 4),
                ((390, 800), (280, 780), 4), ((400, 805), (390, 885), 4), ((940, 640), (1010, 610), 4),
                ((900, 700), (1030, 720), 4), ((870, 820), (965, 850), 4), ((840, 850), (850, 920), 4)):
    veins.append((cape_uv(a), cape_uv(b), w))
cape_mat = leaf_material("CapeLeaf", leaf_image("leaf_cape", veins, base=(60, 140, 12), light=(138, 200, 30),
                                                 vein=(180, 222, 66)))


def cape_depth(px, py):
    side = min(abs(px - 628) / 460, 1.0)
    wave = 0.13 * math.sin(px * 0.022 + py * 0.009) * side + 0.05 * math.sin(py * 0.035 - px * 0.012)
    return 0.62 - 0.22 * side * side + wave


cape = sheet("Cape", [(455, 572), (395, 550), (330, 515), (250, 490), (150, 477), (182, 505), (168, 548),
                      (142, 572), (150, 610), (190, 665), (195, 700), (156, 718), (180, 750), (235, 778),
                      (262, 815), (268, 860), (300, 900), (335, 878), (385, 870), (430, 898), (470, 880),
                      (520, 905), (570, 870), (628, 895), (700, 880), (770, 870), (830, 905), (880, 935),
                      (926, 982), (950, 945), (965, 890), (1000, 850), (1012, 812), (995, 780),
                      (1030, 740), (1065, 705), (1094, 674), (1040, 682), (985, 668), (930, 625),
                      (890, 590), (830, 568), (760, 565), (628, 580)],
             cape_depth, cape_mat, grid=10, thick=0.035)
set_uv(cape, lambda co: cape_uv((co.x * S + 628, 1130 - co.z * S)))

# rolled leaf collar over each shoulder
for s, f in (("L", lambda p: p), ("R", mirror)):
    pts = f([(392, 634), (412, 596), (440, 568), (478, 562), (505, 580)])
    path = [P(px, py, y) for (px, py), y in zip(pts, (0.15, -0.14, -0.26, -0.22, -0.02))]
    limb("Collar" + s, mix_path(path, [0.02, 0.09, 0.115, 0.1, 0.06]), M["collar"])
    sheet("CollarFlap" + s, f([(390, 642), (405, 590), (438, 560), (490, 560), (478, 600), (440, 622)]),
          lambda px, py: 0.0, M["collar"], grid=8, thick=0.06)
    tube("CollarEdge" + s, [p + Vector((0, -0.12, -0.03)) for p in spline(path[1:], False, 8)], 0.014, M["vein"])

# ---------------------------------------------------------------- studio
COLLECTION = STUDIO
rock = material("Rock", (112, 92, 66), 0.92, bump=0.9, bump_scale=14)
loft("Ground", [(Vector((0, 0.1, -0.5)), 3.3, 2.1, UP), (Vector((0, 0.1, -0.09)), 3.2, 2.0, UP),
                (Vector((0, 0.1, 0.0)), 3.05, 1.88, UP)], rock, seg=96)
for px, y, r in ((165, -0.9, 0.09), (668, -1.1, 0.045), (1170, -0.6, 0.085), (1185, 0.4, 0.035)):
    ball("Pebble", Vector((X(px), y, r * 0.35)), (r * 1.25, r, r * 0.7), rock, 14, 8)

world = bpy.data.worlds.new("Sky")
scene.world = world
world.use_nodes = True
nt = world.node_tree
co = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(co.outputs["Window"], sep.inputs[0])
ramp = nt.nodes.new("ShaderNodeValToRGB")
nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
els = ramp.color_ramp.elements
els[0].position, els[0].color = 0.15, linear((18, 38, 34))
els[1].position, els[1].color = 1.0, linear((16, 66, 100))
for pos, col in ((0.38, (52, 96, 62)), (0.62, (112, 168, 170)), (0.8, (60, 134, 160))):
    e = ramp.color_ramp.elements.new(pos)
    e.color = linear(col)
bg = nt.nodes["Background"]
amb = nt.nodes.new("ShaderNodeBackground")
amb.inputs["Color"].default_value = linear((120, 138, 150))
amb.inputs["Strength"].default_value = 0.75
nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
lp = nt.nodes.new("ShaderNodeLightPath")
mx = nt.nodes.new("ShaderNodeMixShader")
nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs["Fac"])
nt.links.new(amb.outputs[0], mx.inputs[1])
nt.links.new(bg.outputs[0], mx.inputs[2])
nt.links.new(mx.outputs[0], nt.nodes["World Output"].inputs["Surface"])


def area(name, loc, energy, size, color):
    li = bpy.data.lights.new(name, 'AREA')
    li.energy, li.size, li.color = energy, size, color
    ob = bpy.data.objects.new(name, li)
    ob.location = loc
    ob.rotation_euler = (Vector((0, 0, 2.5)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    COLLECTION.objects.link(ob)


area("KeyLight", (-4.5, -6, 7), 520, 3.0, (1.0, 0.93, 0.82))
area("FillLight", (5.5, -6, 3), 260, 4.0, (0.85, 0.92, 1.0))
area("RimLight", (3.0, 4.0, 6.5), 600, 2.0, (1.0, 0.9, 0.55))
area("RimLightL", (-4.0, 3.5, 4.5), 300, 2.0, (0.8, 0.95, 1.0))

cam = bpy.data.cameras.new("StudioCam")
cam_ob = bpy.data.objects.new("StudioCam", cam)
COLLECTION.objects.link(cam_ob)
DIST, HIGH = 20.0, 4.3
tilt = math.atan((HIGH - Z(627)) / DIST)
cam_ob.location = (0, -DIST, HIGH)
cam_ob.rotation_euler = (math.pi / 2 - tilt, 0, 0)
cam.lens = 36 * math.hypot(DIST, HIGH - Z(627)) / (1254 / S)
scene.camera = cam_ob

scene.render.engine = 'CYCLES'
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.render.resolution_x = scene.render.resolution_y = 1254
scene.view_settings.view_transform = 'Standard'

# gather the finger parts so each hand is one object
for hand in ("HandL", "HandR"):
    bpy.ops.object.select_all(action='DESELECT')
    parts = [o for o in HERO.objects if o.name == hand or o.name.startswith(hand + "_")]
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = bpy.data.objects[hand]
    bpy.ops.object.join()
    ob = bpy.data.objects[hand]
    modifier(ob, 'REMESH', mode='VOXEL', voxel_size=0.018, use_smooth_shade=True)
    modifier(ob, 'SMOOTH', factor=0.5, iterations=3)

root = bpy.data.objects.new("SuperLemon", None)
HERO.objects.link(root)
for o in HERO.objects:
    if o is not root:
        o.parent = root

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "super_lemon.blend"))
if args:
    scene.render.filepath = os.path.abspath(args[0])
    if len(args) > 1:
        scene.render.resolution_percentage = int(args[1])
        scene.cycles.samples = 24
    bpy.ops.render.render(write_still=True)
