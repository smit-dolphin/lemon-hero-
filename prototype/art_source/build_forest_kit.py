"""Builds the modular forest kit (trees, mossy cliffs, huts, fences, ruins...) in Blender.

    blender -b --factory-startup --python prototype/art_source/build_forest_kit.py

Exports prototype/assets/models/forest_kit.glb. Every kit asset is a separate
node with its origin on the ground (Blender Z=0). Front faces Blender -Y, which
becomes Godot +Z when the GLB is loaded.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector, noise

BASE = Path(__file__).resolve().parents[1]
TEX = BASE / "assets/textures/forest"
OUT = BASE / "assets/models/forest_kit.glb"

# ---------------------------------------------------------------- materials
def srgb_linear(rgb):
    out = []
    for v in rgb:
        v /= 255.0
        out.append(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def make_materials():
    mats = {}

    def tex(name, file, rough=0.9, double=False):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = 0.0
        img = nt.nodes.new("ShaderNodeTexImage")
        img.image = bpy.data.images.load(str(TEX / file), check_existing=True)
        img.image.pack()
        nt.links.new(img.outputs["Color"], bsdf.inputs["Base Color"])
        m.use_backface_culling = not double
        mats[name] = m
        return m

    def solid(name, rgb, rough=0.85, emission=0.0, double=False):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        lin = srgb_linear(rgb)
        bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = 0.0
        if emission > 0.0:
            bsdf.inputs["Emission Color"].default_value = (*lin, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission
        m.use_backface_culling = not double
        mats[name] = m
        return m

    tex("F_CliffRock", "cliff_rock.png", 0.94)
    tex("F_CliffMoss", "cliff_moss.png", 0.96)
    tex("F_PineBark", "pine_bark.png", 0.92)
    tex("F_PineNeedles", "pine_needles.png", 0.88)
    tex("F_WoodPlanks", "wood_planks.png", 0.8)
    tex("F_RoofShingle", "roof_shingle.png", 0.82)
    tex("F_RoofDark", "roof_dark.png", 0.88)

    solid("F_WoodTrim", (42, 30, 20), 0.85)
    solid("F_Rope", (120, 100, 72), 0.9)
    solid("F_WindowGlow", (255, 176, 74), 0.35, emission=4.0)
    solid("F_LanternGlow", (255, 198, 102), 0.3, emission=7.0)
    solid("F_FlowerPurple", (108, 78, 166), 0.85, double=True)
    solid("F_FlowerLilac", (164, 138, 206), 0.85, double=True)
    solid("F_FernGreen", (44, 82, 40), 0.9, double=True)
    solid("F_FernLight", (70, 108, 52), 0.9, double=True)
    solid("F_GrassGreen", (58, 86, 38), 0.9, double=True)
    solid("F_GrassDry", (112, 110, 62), 0.9, double=True)
    solid("F_Stem", (66, 82, 42), 0.9)
    solid("F_MushroomRed", (116, 44, 38), 0.75)
    solid("F_MushroomStem", (176, 158, 122), 0.85)
    solid("F_FlowerWhite", (214, 206, 180), 0.85, double=True)
    solid("F_FlowerGold", (206, 164, 62), 0.85, double=True)
    return mats


# ---------------------------------------------------------------- mesh helpers
def mat4(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    r = Euler([math.radians(a) for a in rot], "XYZ").to_matrix().to_4x4()
    return Matrix.Translation(Vector(loc)) @ r @ Matrix.Diagonal((*scale, 1.0))


class Part:
    def __init__(self, name):
        self.name = name
        self.verts, self.faces, self.mats, self.uvs, self.smooth = [], [], [], [], []

    def add_raw(self, verts, faces, mat, uvs=None, smooth=True):
        base = len(self.verts)
        self.verts += [Vector(v) for v in verts]
        for i, f in enumerate(faces):
            self.faces.append([base + j for j in f])
            self.mats.append(mat)
            self.uvs.append(uvs[i] if uvs else [(0.0, 0.0)] * len(f))
            self.smooth.append(smooth)

    def add_bm(self, bm, matrix, mat, smooth=True, uv_scale=(1, 1), uv_offset=(0, 0)):
        bm.verts.ensure_lookup_table()
        bm.verts.index_update()
        bm.faces.ensure_lookup_table()
        uv_layer = bm.loops.layers.uv.active
        base = len(self.verts)
        for v in bm.verts:
            self.verts.append(matrix @ v.co)
        for f in bm.faces:
            self.faces.append([base + v.index for v in f.verts])
            self.mats.append(mat)
            if uv_layer is not None:
                self.uvs.append([(l[uv_layer].uv.x * uv_scale[0] + uv_offset[0],
                                  l[uv_layer].uv.y * uv_scale[1] + uv_offset[1]) for l in f.loops])
            else:
                self.uvs.append([(0.0, 0.0)] * len(f.verts))
            self.smooth.append(smooth)
        bm.free()

    def cone(self, mat, loc=(0, 0, 0), r1=1.0, r2=0.0, depth=1.0, rot=(0, 0, 0),
             scale=(1, 1, 1), seg=10, uv_scale=(1, 1), smooth=True, cap=True):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=seg,
                              radius1=r1, radius2=r2, depth=depth, calc_uvs=True)
        self.add_bm(bm, mat4(loc, rot, scale), mat, smooth, uv_scale)

    def box(self, mat, loc=(0, 0, 0), size=(1, 1, 1), rot=(0, 0, 0), uv_scale=(1, 1), smooth=False):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, calc_uvs=True)
        self.add_bm(bm, mat4(loc, rot, size), mat, smooth, uv_scale)

    def ico(self, mat, loc=(0, 0, 0), radii=(1, 1, 1), rot=(0, 0, 0), subdiv=2,
            seed=0, wobble=0.0, freq=1.0, uv_scale=(1, 1), smooth=True):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0, calc_uvs=True)
        if wobble > 0.0:
            off = Vector((seed * 0.37, seed * 0.73, seed * 1.19))
            for v in bm.verts:
                p = v.co.copy()
                n = noise.noise(p * freq + off)
                v.co = p * (1.0 + wobble * n)
        self.add_bm(bm, mat4(loc, rot, radii), mat, smooth, uv_scale)

    def bone(self, mat, p0, p1, r0, r1, seg=8, uv_scale=(1, 1), smooth=True):
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        length = d.length
        mid = (p0 + p1) * 0.5
        q = d.normalized().to_track_quat("Z", "Y")
        m = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg,
                              radius1=r0, radius2=r1, depth=length, calc_uvs=True)
        self.add_bm(bm, m, mat, smooth, uv_scale)

    def build(self, collection):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata([tuple(v) for v in self.verts], [], self.faces)
        slots = []
        for m in self.mats:
            if m not in slots:
                slots.append(m)
                mesh.materials.append(m)
        uv_layer = mesh.uv_layers.new(name="UVMap")
        for poly, mat, uvs, smooth in zip(mesh.polygons, self.mats, self.uvs, self.smooth):
            poly.material_index = slots.index(mat)
            poly.use_smooth = smooth
            for li, uv in zip(poly.loop_indices, uvs):
                uv_layer.data[li].uv = uv
        mesh.validate()
        mesh.update()
        obj = bpy.data.objects.new(self.name, mesh)
        collection.objects.link(obj)
        return obj


# ---------------------------------------------------------------- kit assets
def build_pine(M, name, coll, height, spread, tiers, seed):
    rnd = random.Random(seed)
    p = Part(name)
    trunk_h = height * 0.72
    p.cone(M["F_PineBark"], loc=(0, 0, trunk_h * 0.5), r1=height * 0.040, r2=height * 0.014,
           depth=trunk_h, seg=8, uv_scale=(2, trunk_h * 0.6))
    for i in range(tiers):
        t = i / (tiers - 1)
        base_z = height * (0.15 + 0.77 * t)
        radius = height * 0.275 * spread * (1.0 - 0.88 * t) ** 0.92 + height * 0.028
        tier_h = height * 0.215 * (1.0 - 0.20 * t)
        cx = rnd.uniform(-0.08, 0.08) * height * (1 - t)
        cy = rnd.uniform(-0.08, 0.08) * height * (1 - t)
        p.cone(M["F_PineNeedles"], loc=(cx, cy, base_z + tier_h * 0.5),
               r1=radius, r2=height * 0.010, depth=tier_h, rot=(0, 0, rnd.uniform(0, 360)),
               seg=11, uv_scale=(3, 1.2))
    # low skirt cone hides the bare trunk and fills the silhouette
    p.cone(M["F_PineNeedles"], loc=(rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), height * 0.24),
           r1=height * 0.23 * spread, r2=0.05, depth=height * 0.20, seg=10, uv_scale=(3, 1.0))
    return p.build(coll)


def build_dead_tree(M, coll):
    p = Part("DeadTree")
    trunk = [(0.0, 0.0, 0.0), (0.25, 0.1, 1.6), (-0.15, -0.1, 3.2),
             (0.35, 0.2, 4.7), (0.15, 0.05, 6.2), (0.55, -0.15, 7.4)]
    radii = [0.55, 0.46, 0.38, 0.30, 0.22, 0.12]
    for i in range(len(trunk) - 1):
        p.bone(M["F_PineBark"], trunk[i], trunk[i + 1], radii[i], radii[i + 1], seg=8, uv_scale=(1.5, 2.0))
        p.ico(M["F_PineBark"], loc=trunk[i], radii=(radii[i], radii[i], radii[i]), subdiv=1,
              seed=i + 5, wobble=0.18, freq=2.0)
    branches = [
        ((0.05, 0.0, 3.8), (-1.9, 0.5, 5.0), 0.20, 0.06),
        ((0.15, 0.0, 4.4), (1.8, -0.4, 5.7), 0.18, 0.05),
        ((0.25, 0.1, 5.1), (-1.2, -0.7, 6.5), 0.14, 0.04),
        ((0.20, 0.05, 5.8), (1.2, 0.7, 7.0), 0.12, 0.03),
        ((-0.05, -0.05, 2.7), (-1.4, -0.6, 3.35), 0.16, 0.04),
        ((0.0, 0.0, 2.1), (1.4, 0.4, 2.8), 0.15, 0.04),
    ]
    for a, b, r0, r1 in branches:
        p.bone(M["F_PineBark"], a, b, r0, r1, seg=7, uv_scale=(1.2, 1.2))
        p.bone(M["F_PineBark"], b, (b[0] * 1.45, b[1] * 1.3, b[2] + 0.45), r1, 0.015, seg=5)
    # gnarled roots at the base
    for k in range(6):
        ang = k * math.tau / 6 + 0.3
        p.bone(M["F_PineBark"], (0.0, 0.0, 0.45),
               (math.cos(ang) * 1.5, math.sin(ang) * 1.3, 0.05), 0.24, 0.06, seg=6)
    return p.build(coll)


def build_bush(M, name, coll, seed, size=1.0):
    rnd = random.Random(seed)
    p = Part(name)
    blobs = 5
    for i in range(blobs):
        ang = i * math.tau / blobs + rnd.uniform(-0.3, 0.3)
        r = rnd.uniform(0.15, 0.55) * size
        p.ico(M["F_CliffMoss"], loc=(math.cos(ang) * r, math.sin(ang) * r, rnd.uniform(0.35, 0.62) * size),
              radii=(rnd.uniform(0.55, 0.8) * size, rnd.uniform(0.5, 0.75) * size, rnd.uniform(0.45, 0.65) * size),
              rot=(rnd.uniform(-15, 15), rnd.uniform(-15, 15), rnd.uniform(0, 360)),
              subdiv=2, seed=seed + i, wobble=0.28, freq=1.7, uv_scale=(1.2, 1.2))
    return p.build(coll)


def build_fern(M, name, coll, seed, size=1.0, light=False):
    rnd = random.Random(seed)
    p = Part(name)
    mat = M["F_FernLight" if light else "F_FernGreen"]
    fronds = 9
    for k in range(fronds):
        ang = k * math.tau / fronds + rnd.uniform(-0.15, 0.15)
        ca, sa = math.cos(ang), math.sin(ang)
        length = rnd.uniform(0.65, 1.0) * size
        segs = 4
        prev_l = prev_r = None
        for s in range(segs + 1):
            t = s / segs
            r = 0.04 + length * t
            z = 0.03 + length * (0.62 * t - 0.42 * t * t)
            w = (0.16 * (1.0 - t) ** 0.8 + 0.012) * size
            left = Vector(((ca * r - sa * w), (sa * r + ca * w), z))
            right = Vector(((ca * r + sa * w), (sa * r - ca * w), z))
            if prev_l is not None:
                p.add_raw([prev_l, prev_r, right, left], [[0, 1, 2, 3]], mat,
                          [[(0, 0), (0, 1), (1, 1), (1, 0)]], smooth=True)
            prev_l, prev_r = left, right
    return p.build(coll)


def build_grass(M, coll):
    p = Part("GrassTuft")
    rnd = random.Random(99)
    for k in range(9):
        ang = rnd.uniform(0, math.tau)
        r = rnd.uniform(0.02, 0.13)
        h = rnd.uniform(0.22, 0.46)
        w = rnd.uniform(0.018, 0.035)
        bx, by = math.cos(ang) * r, math.sin(ang) * r
        lean_x, lean_y = math.cos(ang) * rnd.uniform(0.06, 0.16), math.sin(ang) * rnd.uniform(0.06, 0.16)
        mat = M["F_GrassDry"] if k % 4 == 3 else M["F_GrassGreen"]
        verts = [Vector((bx - w, by, 0)), Vector((bx + w, by, 0)),
                 Vector((bx + w * 0.4 + lean_x, by + lean_y, h * 0.55)),
                 Vector((bx + lean_x * 1.8, by + lean_y * 1.8, h))]
        p.add_raw(verts, [[0, 1, 2, 3]] if k % 2 else [[0, 1, 2], [0, 2, 3]], mat, smooth=True)
    return p.build(coll)


def build_purple_flower(M, coll):
    p = Part("PurpleFlower")
    rnd = random.Random(123)
    for k in range(7):
        ang = rnd.uniform(0, math.tau)
        r = rnd.uniform(0.0, 0.28)
        bx, by = math.cos(ang) * r, math.sin(ang) * r
        h = rnd.uniform(0.55, 0.92)
        tilt_x = rnd.uniform(-10, 10)
        tilt_y = rnd.uniform(-10, 10)
        p.cone(M["F_Stem"], loc=(bx, by, h * 0.45), r1=0.016, r2=0.009, depth=h * 0.9,
               rot=(tilt_x, tilt_y, 0), seg=5, smooth=True)
        top = Vector((bx + math.sin(math.radians(tilt_y)) * h * 0.45,
                      by - math.sin(math.radians(tilt_x)) * h * 0.45, h * 0.88))
        spike_h = rnd.uniform(0.26, 0.42)
        p.ico(M["F_FlowerPurple"], loc=top + Vector((0, 0, spike_h * 0.18)),
              radii=(0.065, 0.065, spike_h * 0.42), subdiv=1, seed=k, wobble=0.22, freq=3.0)
        p.ico(M["F_FlowerLilac"], loc=top + Vector((rnd.uniform(-0.03, 0.03), rnd.uniform(-0.03, 0.03), spike_h * 0.55)),
              radii=(0.05, 0.05, spike_h * 0.33), subdiv=1, seed=k + 4, wobble=0.25, freq=3.0)
        p.ico(M["F_FlowerLilac"], loc=top + Vector((0, 0, spike_h * 0.95)),
              radii=(0.032, 0.032, spike_h * 0.25), subdiv=1, seed=k + 8, wobble=0.2, freq=3.0)
    return p.build(coll)


def build_small_flowers(M, coll):
    p = Part("WhiteFlowers")
    rnd = random.Random(177)
    for k in range(6):
        ang = k * math.tau / 6 + 0.4
        r = rnd.uniform(0.08, 0.3)
        bx, by = math.cos(ang) * r, math.sin(ang) * r
        h = rnd.uniform(0.14, 0.28)
        p.cone(M["F_Stem"], loc=(bx, by, h * 0.5), r1=0.012, r2=0.006, depth=h, seg=4)
        mat = M["F_FlowerWhite"] if k % 3 else M["F_FlowerGold"]
        p.ico(mat, loc=(bx, by, h), radii=(0.07, 0.07, 0.035), subdiv=1, seed=k, wobble=0.2, freq=3.0)
    return p.build(coll)


def build_mushroom_cluster(M, coll):
    p = Part("MushroomCluster")
    rnd = random.Random(21)
    for k, (x, y, s) in enumerate([(0.0, 0.0, 1.0), (0.32, 0.12, 0.68), (-0.26, 0.18, 0.55)]):
        h = 0.28 * s
        p.cone(M["F_MushroomStem"], loc=(x, y, h * 0.5), r1=0.07 * s, r2=0.055 * s, depth=h, seg=7)
        p.ico(M["F_MushroomRed"], loc=(x, y, h + 0.025 * s), radii=(0.21 * s, 0.21 * s, 0.12 * s),
              subdiv=2, seed=k + 3, wobble=0.12, freq=2.0)
        p.ico(M["F_MushroomStem"], loc=(x, y, h - 0.005 * s), radii=(0.17 * s, 0.17 * s, 0.035 * s), subdiv=1)
    return p.build(coll)


def build_reeds(M, coll):
    p = Part("RiverReeds")
    rnd = random.Random(55)
    for k in range(10):
        ang = rnd.uniform(0, math.tau)
        r = rnd.uniform(0.0, 0.32)
        bx, by = math.cos(ang) * r, math.sin(ang) * r
        h = rnd.uniform(0.75, 1.45)
        w = rnd.uniform(0.02, 0.035)
        mat = M["F_GrassDry"] if k > 6 else M["F_GrassGreen"]
        verts = [Vector((bx - w, by, 0)), Vector((bx + w, by, 0)),
                 Vector((bx + 0.1, by + 0.05, h * 0.55)), Vector((bx + 0.22, by + 0.1, h))]
        p.add_raw(verts, [[0, 1, 2], [0, 2, 3]], mat, smooth=True)
        if k < 3:
            p.cone(M["F_WoodTrim"], loc=(bx + 0.2, by + 0.09, h + 0.07), r1=0.035, r2=0.03,
                   depth=0.22, seg=6)
    return p.build(coll)


def build_rock(M, name, coll, seed, scale=1.0, moss=True):
    p = Part(name)
    p.ico(M["F_CliffRock"], loc=(0, 0, 0.55 * scale), radii=(1.15 * scale, 0.95 * scale, 0.78 * scale),
          subdiv=2, seed=seed, wobble=0.26, freq=1.6, uv_scale=(1.5, 1.5))
    if moss:
        p.ico(M["F_CliffMoss"], loc=(0.05 * scale, -0.02 * scale, 1.05 * scale),
              radii=(0.88 * scale, 0.74 * scale, 0.33 * scale), subdiv=2, seed=seed + 9,
              wobble=0.20, freq=1.8, uv_scale=(1.4, 1.4))
        p.ico(M["F_CliffRock"], loc=(0.72 * scale, 0.28 * scale, 0.35 * scale),
              radii=(0.55 * scale, 0.52 * scale, 0.44 * scale), subdiv=1, seed=seed + 4,
              wobble=0.22, freq=1.8)
    return p.build(coll)


def build_cliff(M, name, coll, seed, width, depth, height, mossy=True):
    p = Part(name)
    w, d, h = width * 0.5, depth * 0.5, height
    # main rock mass
    p.ico(M["F_CliffRock"], loc=(0, 0, h * 0.47),
          radii=(w * 0.94, d * 0.86, h * 0.58), subdiv=2, seed=seed,
          wobble=0.22, freq=1.35, uv_scale=(2.2, 2.2))
    # side buttresses
    p.ico(M["F_CliffRock"], loc=(-w * 0.56, 0.18, h * 0.29),
          radii=(w * 0.48, d * 0.66, h * 0.40), subdiv=1, seed=seed + 3,
          wobble=0.25, freq=1.6, uv_scale=(1.8, 1.8))
    p.ico(M["F_CliffRock"], loc=(w * 0.58, -0.12, h * 0.26),
          radii=(w * 0.45, d * 0.62, h * 0.36), subdiv=1, seed=seed + 7,
          wobble=0.25, freq=1.6, uv_scale=(1.8, 1.8))
    if mossy:
        # thick green moss cap spilling over the top
        p.ico(M["F_CliffMoss"], loc=(0, 0, h * 0.87),
              radii=(w * 0.90, d * 0.86, h * 0.25), subdiv=2, seed=seed + 13,
              wobble=0.22, freq=1.5, uv_scale=(2.0, 2.0))
        p.ico(M["F_CliffMoss"], loc=(-w * 0.44, 0.08, h * 0.68),
              radii=(w * 0.42, d * 0.72, h * 0.20), subdiv=1, seed=seed + 17,
              wobble=0.25, freq=1.7, uv_scale=(1.6, 1.6))
        p.ico(M["F_CliffMoss"], loc=(w * 0.36, 0.05, h * 0.64),
              radii=(w * 0.38, d * 0.68, h * 0.18), subdiv=1, seed=seed + 21,
              wobble=0.25, freq=1.7, uv_scale=(1.6, 1.6))
    return p.build(coll)


def build_cliff_pillar(M, coll):
    p = Part("CliffPillar")
    p.ico(M["F_CliffRock"], loc=(0, 0, 1.9), radii=(1.15, 1.0, 2.15), subdiv=2, seed=31,
          wobble=0.24, freq=1.4, uv_scale=(1.6, 2.0))
    p.ico(M["F_CliffRock"], loc=(0.45, -0.2, 0.7), radii=(0.9, 0.85, 0.8), subdiv=1, seed=35,
          wobble=0.24, freq=1.7, uv_scale=(1.4, 1.4))
    p.ico(M["F_CliffMoss"], loc=(0, 0, 3.65), radii=(1.1, 0.95, 0.7), subdiv=2, seed=39,
          wobble=0.22, freq=1.6, uv_scale=(1.6, 1.6))
    return p.build(coll)


def add_window(p, M, angle_deg, radius, z, size=(0.52, 0.42)):
    a = math.radians(angle_deg)
    # front is Blender -Y; angle 0 is straight ahead, positive swings to +X
    x = math.sin(a) * radius
    y = -math.cos(a) * radius
    rot = (0, 0, -angle_deg)
    # dark timber frame, then glowing pane just in front of it
    p.box(M["F_WoodTrim"], loc=(x, y, z), size=(size[0] + 0.2, 0.14, size[1] + 0.2), rot=rot)
    nx, ny = math.sin(a), -math.cos(a)
    p.box(M["F_WindowGlow"], loc=(x + nx * 0.05, y + ny * 0.05, z),
          size=(size[0], 0.08, size[1]), rot=rot)


def build_hut_mushroom(M, coll):
    p = Part("HutMushroom")
    # stone footing + round timber wall
    p.cone(M["F_CliffRock"], loc=(0, 0, 0.16), r1=1.78, r2=1.66, depth=0.32, seg=12,
           uv_scale=(3, 0.5))
    p.cone(M["F_WoodPlanks"], loc=(0, 0, 1.32), r1=1.56, r2=1.49, depth=2.05, seg=12,
           uv_scale=(4, 3.0), smooth=True)
    # timber belt bands
    for z in (0.42, 2.25):
        p.cone(M["F_WoodTrim"], loc=(0, 0, z), r1=1.62, r2=1.60, depth=0.13, seg=12)
    # door (front -Y)
    p.box(M["F_WoodTrim"], loc=(0, -1.57, 1.05), size=(1.02, 0.18, 1.72))
    p.box(M["F_WoodPlanks"], loc=(0, -1.64, 1.02), size=(0.78, 0.10, 1.50), uv_scale=(0.6, 1.2))
    p.ico(M["F_WindowGlow"], loc=(0.26, -1.69, 1.35), radii=(0.075, 0.045, 0.075), subdiv=1)
    # two warm side windows
    add_window(p, M, -42, 1.50, 1.56)
    add_window(p, M, 42, 1.50, 1.56)
    # giant layered mauve mushroom-cap roof
    tiers = [
        (2.18, 2.55, 3.22, 0.42),
        (2.62, 2.12, 2.86, 0.46),
        (3.08, 1.68, 2.42, 0.48),
        (3.54, 1.22, 1.92, 0.48),
        (3.96, 0.86, 1.40, 0.44),
        (4.32, 0.38, 0.62, 0.32),
    ]
    for i, (z, r1, r2, depth) in enumerate(tiers):
        p.cone(M["F_RoofShingle"], loc=(0, 0, z), r1=r1, r2=r2, depth=depth, seg=16,
               uv_scale=(4.0, 1.2), cap=True, smooth=True)
    p.ico(M["F_RoofShingle"], loc=(0, 0, 4.48), radii=(0.25, 0.25, 0.24), subdiv=2,
          seed=5, wobble=0.15, uv_scale=(1.2, 1.2))
    # little crooked chimney
    p.box(M["F_CliffRock"], loc=(-1.15, 0.45, 3.55), size=(0.42, 0.42, 1.35), rot=(0, -8, 12), uv_scale=(0.7, 0.9))
    p.box(M["F_CliffRock"], loc=(-1.15, 0.45, 4.27), size=(0.56, 0.56, 0.16), rot=(0, -8, 12))
    return p.build(coll)


def build_hut_cottage(M, coll):
    p = Part("HutCottage")
    # stone foundation + timber walls
    p.box(M["F_CliffRock"], loc=(0, 0, 0.22), size=(3.55, 2.75, 0.44), uv_scale=(2.2, 1.8))
    p.box(M["F_WoodPlanks"], loc=(0, 0, 1.42), size=(3.30, 2.50, 2.15), uv_scale=(2.2, 1.6))
    # corner posts + beams
    for sx in (-1.62, 1.62):
        for sy in (-1.22, 1.22):
            p.box(M["F_WoodTrim"], loc=(sx, sy, 1.45), size=(0.20, 0.20, 2.25))
    p.box(M["F_WoodTrim"], loc=(0, -1.27, 2.48), size=(3.5, 0.16, 0.18))
    # gabled dark roof: two slabs meeting at ridge along X
    slope = math.degrees(math.atan2(1.45, 1.55))
    p.box(M["F_RoofDark"], loc=(0, -0.80, 3.12), size=(3.95, 2.05, 0.16), rot=(slope, 0, 0), uv_scale=(2.4, 1.2))
    p.box(M["F_RoofDark"], loc=(0, 0.80, 3.12), size=(3.95, 2.05, 0.16), rot=(-slope, 0, 0), uv_scale=(2.4, 1.2))
    # ridge cap + gable triangles (simple rotated boxes)
    p.box(M["F_WoodTrim"], loc=(0, 0, 3.90), size=(4.05, 0.24, 0.16))
    for sx in (-1.62, 1.62):
        p.box(M["F_WoodPlanks"], loc=(sx, 0, 3.05), size=(0.10, 2.20, 1.15), uv_scale=(1.2, 0.8))
        p.box(M["F_WoodPlanks"], loc=(sx, 0, 3.48), size=(0.10, 1.10, 0.55), uv_scale=(0.7, 0.5))
    # door + porch step
    p.box(M["F_WoodTrim"], loc=(0, -1.30, 1.08), size=(1.02, 0.16, 1.8))
    p.box(M["F_WoodPlanks"], loc=(0, -1.37, 1.04), size=(0.78, 0.10, 1.56), uv_scale=(0.6, 1.2))
    p.box(M["F_CliffRock"], loc=(0, -1.72, 0.12), size=(1.25, 0.55, 0.24), uv_scale=(0.7, 0.4))
    # warm windows front + side
    add_window(p, M, -34, 1.30, 1.68, (0.5, 0.46))
    add_window(p, M, 34, 1.30, 1.68, (0.5, 0.46))
    p.box(M["F_WoodTrim"], loc=(1.68, -0.35, 1.65), size=(0.14, 0.85, 0.85))
    p.box(M["F_WindowGlow"], loc=(1.73, -0.35, 1.65), size=(0.08, 0.64, 0.64))
    # chimney
    p.box(M["F_CliffRock"], loc=(-1.05, 0.55, 3.85), size=(0.48, 0.48, 1.55), uv_scale=(0.7, 1.0))
    p.box(M["F_CliffRock"], loc=(-1.05, 0.55, 4.65), size=(0.62, 0.62, 0.16))
    return p.build(coll)


def build_fence(M, coll):
    p = Part("FenceSegment")
    for sx in (-1.25, 1.25):
        p.box(M["F_WoodTrim"], loc=(sx, 0, 0.62), size=(0.16, 0.16, 1.25), rot=(2 if sx < 0 else -2, 0, 3 if sx > 0 else -3))
        p.cone(M["F_WoodTrim"], loc=(sx, 0, 1.25), r1=0.11, r2=0.02, depth=0.14, seg=4)
    p.box(M["F_WoodPlanks"], loc=(0, 0, 0.52), size=(2.65, 0.09, 0.15), rot=(0, 0, 2), uv_scale=(2, 0.2))
    p.box(M["F_WoodPlanks"], loc=(0, 0, 0.95), size=(2.65, 0.09, 0.15), rot=(0, 0, -2), uv_scale=(2, 0.2))
    return p.build(coll)


def build_gate(M, coll):
    p = Part("WoodGate")
    for sx in (-2.1, 2.1):
        p.box(M["F_WoodTrim"], loc=(sx, 0, 1.55), size=(0.30, 0.30, 3.1), rot=(0, 0, 4 if sx > 0 else -4))
        p.box(M["F_CliffRock"], loc=(sx, 0, 0.22), size=(0.62, 0.62, 0.44), uv_scale=(0.5, 0.4))
        p.ico(M["F_CliffMoss"], loc=(sx, 0, 0.50), radii=(0.34, 0.32, 0.16), subdiv=1, wobble=0.2)
    p.box(M["F_WoodTrim"], loc=(0, 0, 3.05), size=(5.05, 0.28, 0.30), rot=(0, 0, 1.5))
    p.box(M["F_WoodPlanks"], loc=(0, 0, 3.38), size=(4.4, 0.34, 0.20), uv_scale=(3, 0.3))
    # hanging lantern in the middle
    p.box(M["F_WoodTrim"], loc=(0, -0.12, 2.78), size=(0.08, 0.08, 0.34))
    p.box(M["F_LanternGlow"], loc=(0, -0.12, 2.48), size=(0.28, 0.28, 0.36))
    p.box(M["F_WoodTrim"], loc=(0, -0.12, 2.68), size=(0.38, 0.38, 0.07))
    p.box(M["F_WoodTrim"], loc=(0, -0.12, 2.28), size=(0.36, 0.36, 0.07))
    return p.build(coll)


def build_bridge(M, coll):
    p = Part("WoodBridge")
    # length along Blender Y (becomes Godot Z), width along X
    n = 10
    for i in range(n):
        y = -2.16 + i * 0.48
        p.box(M["F_WoodPlanks"], loc=(0, y, 0.045), size=(2.35, 0.41, 0.07),
              rot=(0, 0, (i % 3 - 1) * 0.8), uv_scale=(1.6, 0.4))
    for sx in (-1.02, 1.02):
        p.box(M["F_WoodTrim"], loc=(sx, 0, -0.02), size=(0.18, 4.65, 0.16))
        for sy in (-1.85, 0.0, 1.85):
            p.box(M["F_WoodTrim"], loc=(sx, sy, 0.55), size=(0.15, 0.15, 1.12))
            p.ico(M["F_WoodTrim"], loc=(sx, sy, 1.13), radii=(0.11, 0.11, 0.09), subdiv=1)
        p.box(M["F_WoodPlanks"], loc=(sx, 0, 0.92), size=(0.10, 4.55, 0.11), uv_scale=(3, 0.15))
        p.box(M["F_WoodPlanks"], loc=(sx, 0, 0.48), size=(0.08, 4.55, 0.09), uv_scale=(3, 0.12))
        for sy in (-1.8, 1.8):
            p.bone(M["F_WoodTrim"], (sx, sy, 1.02), (sx, sy + (0.5 if sy < 0 else -0.5), 0.05), 0.07, 0.06, seg=6)
    return p.build(coll)


def build_lantern(M, coll):
    p = Part("LanternPost")
    p.box(M["F_WoodTrim"], loc=(0, 0, 1.05), size=(0.16, 0.16, 2.1), rot=(2, 0, 2))
    p.box(M["F_CliffRock"], loc=(0, 0, 0.12), size=(0.42, 0.42, 0.24), uv_scale=(0.4, 0.3))
    p.box(M["F_WoodTrim"], loc=(0.28, 0, 2.02), size=(0.7, 0.12, 0.12), rot=(0, 12, 0))
    p.box(M["F_WoodTrim"], loc=(0.56, 0, 1.88), size=(0.06, 0.06, 0.26))
    p.box(M["F_LanternGlow"], loc=(0.56, 0, 1.65), size=(0.26, 0.26, 0.34))
    p.box(M["F_WoodTrim"], loc=(0.56, 0, 1.84), size=(0.36, 0.36, 0.06))
    p.box(M["F_WoodTrim"], loc=(0.56, 0, 1.46), size=(0.34, 0.34, 0.06))
    p.cone(M["F_WoodTrim"], loc=(0.56, 0, 1.89), r1=0.26, r2=0.05, depth=0.14, seg=4)
    return p.build(coll)


def build_ruin_pillar(M, name, coll, seed, height=3.4, scale=1.0):
    p = Part(name)
    h = height * scale
    p.ico(M["F_CliffRock"], loc=(0, 0, h * 0.5), radii=(0.62 * scale, 0.56 * scale, h * 0.54),
          subdiv=2, seed=seed, wobble=0.16, freq=1.5, uv_scale=(1.4, 2.2))
    p.ico(M["F_CliffRock"], loc=(0.12, 0.05, 0.35 * scale), radii=(0.85 * scale, 0.78 * scale, 0.45 * scale),
          subdiv=1, seed=seed + 4, wobble=0.2, freq=1.8)
    p.ico(M["F_CliffMoss"], loc=(0, 0, h * 0.93), radii=(0.64 * scale, 0.58 * scale, 0.30 * scale),
          subdiv=2, seed=seed + 8, wobble=0.2, freq=1.8, uv_scale=(1.4, 1.4))
    # glowing carved rune band
    p.cone(M["F_LanternGlow"], loc=(0, 0, h * 0.56), r1=0.64 * scale, r2=0.63 * scale, depth=0.07,
           seg=4, uv_scale=(1, 1), smooth=False)
    return p.build(coll)


def build_ruin_arch(M, coll):
    p = Part("RuinArch")
    # two chunky stone piers + mossy lintel, opening about 3.6 m wide
    for sx in (-2.15, 2.15):
        p.ico(M["F_CliffRock"], loc=(sx, 0, 1.85), radii=(1.05, 1.0, 2.15), subdiv=2,
              seed=int(40 + sx * 3), wobble=0.18, freq=1.5, uv_scale=(1.8, 2.2))
        p.ico(M["F_CliffRock"], loc=(sx, 0, 0.4), radii=(1.35, 1.25, 0.65), subdiv=1,
              seed=int(50 + sx * 3), wobble=0.22, freq=1.7)
        p.ico(M["F_CliffMoss"], loc=(sx, 0, 3.45), radii=(1.05, 0.95, 0.52), subdiv=2,
              seed=int(60 + sx * 3), wobble=0.22, freq=1.7, uv_scale=(1.6, 1.6))
    p.ico(M["F_CliffRock"], loc=(0, 0, 4.35), radii=(3.45, 1.12, 0.82), subdiv=2, seed=77,
          wobble=0.20, freq=1.35, uv_scale=(3.2, 1.4))
    p.ico(M["F_CliffMoss"], loc=(-0.4, 0, 4.86), radii=(3.1, 0.98, 0.46), subdiv=2, seed=81,
          wobble=0.22, freq=1.5, uv_scale=(2.6, 1.4))
    p.ico(M["F_CliffMoss"], loc=(0.6, 0, 4.80), radii=(2.4, 0.88, 0.38), subdiv=1, seed=85,
          wobble=0.2, freq=1.6, uv_scale=(2.0, 1.2))
    return p.build(coll)


def build_log_and_stump(M, coll):
    p = Part("FallenLog")
    p.bone(M["F_PineBark"], (-2.0, 0, 0.42), (2.2, 0.35, 0.46), 0.44, 0.36, seg=9, uv_scale=(1.5, 2.5))
    p.ico(M["F_PineBark"], loc=(-2.0, 0, 0.42), radii=(0.44, 0.44, 0.44), subdiv=1)
    p.ico(M["F_PineBark"], loc=(2.2, 0.35, 0.46), radii=(0.36, 0.36, 0.36), subdiv=1)
    p.ico(M["F_CliffMoss"], loc=(-0.4, 0.0, 0.78), radii=(1.25, 0.38, 0.20), subdiv=2, seed=3,
          wobble=0.25, freq=1.8, uv_scale=(1.6, 1.0))
    p.bone(M["F_PineBark"], (1.1, 0.2, 0.55), (1.55, 0.5, 1.28), 0.16, 0.08, seg=6)
    st = Part("Stump")
    st.cone(M["F_PineBark"], loc=(0, 0, 0.45), r1=0.55, r2=0.46, depth=0.9, seg=9, uv_scale=(2, 1))
    st.ico(M["F_CliffMoss"], loc=(0, 0, 0.91), radii=(0.48, 0.48, 0.12), subdiv=2, seed=4,
           wobble=0.2, freq=2.0, uv_scale=(1.2, 1.2))
    for k in range(4):
        ang = k * math.tau / 4 + 0.4
        st.bone(M["F_PineBark"], (math.cos(ang) * 0.38, math.sin(ang) * 0.38, 0.25),
                (math.cos(ang) * 0.95, math.sin(ang) * 0.95, 0.04), 0.18, 0.06, seg=5)
    return p.build(coll), st.build(coll)


def build_root_arch(M, coll):
    # Twisted exposed roots for Elderroot Hollow
    p = Part("RootCluster")
    rnd = random.Random(73)
    for k in range(5):
        ang = k * math.tau / 5 + rnd.uniform(-0.2, 0.2)
        path = []
        for i in range(5):
            t = i / 4
            r = 0.25 + t * 2.0
            z = 0.18 + math.sin(t * math.pi) * rnd.uniform(0.5, 1.15) * (1 if k % 2 else 0.75)
            path.append(Vector((math.cos(ang + t * 0.6) * r, math.sin(ang + t * 0.6) * r, z)))
        for i in range(len(path) - 1):
            r0 = 0.26 * (1 - i / 5) + 0.04
            r1 = 0.26 * (1 - (i + 1) / 5) + 0.04
            p.bone(M["F_PineBark"], path[i], path[i + 1], r0, r1, seg=6, uv_scale=(1.2, 1.2))
    return p.build(coll)


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    col = bpy.data.collections.new("ForestKit")
    bpy.context.scene.collection.children.link(col)
    bpy.context.scene.name = "ForestKit"
    M = make_materials()

    build_pine(M, "PineA", col, 8.8, 0.95, 8, 11)
    build_pine(M, "PineB", col, 11.0, 0.82, 9, 23)
    build_pine(M, "PineC", col, 6.8, 1.06, 7, 37)
    build_bush(M, "BushA", col, 41, 1.0)
    build_bush(M, "BushB", col, 53, 0.72)
    build_fern(M, "FernA", col, 61, 1.0, light=False)
    build_fern(M, "FernB", col, 67, 0.8, light=True)
    build_grass(M, col)
    build_purple_flower(M, col)
    build_small_flowers(M, col)
    build_mushroom_cluster(M, col)
    build_reeds(M, col)
    build_rock(M, "RockA", col, 3, 1.0, True)
    build_rock(M, "RockB", col, 17, 0.72, True)
    build_rock(M, "RockC", col, 29, 1.5, False)
    build_cliff(M, "CliffWallA", col, 7, 7.8, 3.6, 4.5)
    build_cliff(M, "CliffWallB", col, 19, 5.8, 2.8, 3.4)
    build_cliff_pillar(M, col)
    build_hut_mushroom(M, col)
    build_hut_cottage(M, col)
    build_fence(M, col)
    build_gate(M, col)
    build_bridge(M, col)
    build_lantern(M, col)
    build_ruin_pillar(M, "RuinPillarA", col, 43, 3.4, 1.0)
    build_ruin_pillar(M, "RuinPillarB", col, 57, 4.2, 1.0)
    build_ruin_arch(M, col)
    build_dead_tree(M, col)
    build_log_and_stump(M, col)
    build_root_arch(M, col)

    bpy.ops.object.select_all(action="DESELECT")
    objs = [o for o in col.objects if o.type == "MESH"]
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(OUT), export_format="GLB", use_selection=True,
                              export_apply=True, export_animations=False, export_cameras=False,
                              export_lights=False)
    print("Wrote forest kit:", OUT, "objects:", len(objs))


if __name__ == "__main__":
    main()
