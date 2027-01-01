"""Builds the Citrus Blade weapon.

    blender -b --factory-startup -P build_citrus_blade.py

Writes assets/models/blade.glb (game) and blade_detailed.glb, plus
art_source/citrus_blade.blend. Origin at the middle of the grip, blade up +Z.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import build_lemon_character as kit

GOLD, DARK_GOLD = "e0a526", "9a6414"
DISC_Z, DISC_R, DISC_T = 0.168, 0.092, 0.024


def gold(obj, colour=GOLD):
    return kit.plain(obj, colour, 0.3, 0.85)


# ------------------------------------------------------------------ textures
def amber(p, uv):
    """Honey crystal: streaks running up the blade, bright along the ridge."""
    x, z = p[:, 0], p[:, 2]
    stretched = p * np.array([1.0, 1.0, 0.14])
    c = kit.flat(len(p), (205, 135, 12))
    c = kit.mix(c, (248, 190, 40), (kit.noise(stretched, 0.018, 51) - 0.35) * 2.2)
    c = kit.mix(c, (150, 88, 6), (kit.noise(stretched, 0.011, 52) - 0.55) * 2.5)
    c = kit.mix(c, (255, 224, 110), np.exp(-(x / 0.008) ** 2) * 0.75)
    c = kit.mix(c, (255, 214, 80), np.clip((z - 0.55) / 0.27, 0, 1) * 0.5)
    c = kit.mix(c, (255, 240, 170), np.clip((kit.noise(p, 0.006, 53) - 0.82) * 6, 0, 1))
    return c, 0.0012 * kit.noise(stretched, 0.012, 54), 0.16 + 0.16 * kit.noise(p, 0.04, 55)


def citrus(p, uv):
    """A cut citrus slice: rind, pith, ten juicy segments."""
    x, y = uv[:, 0] * 2 - 1, uv[:, 1] * 2 - 1
    r = np.sqrt(x * x + y * y)
    angle = (np.arctan2(y, x) / math.tau * 10 + 0.25) % 1.0
    wall = np.minimum(angle, 1 - angle) * math.tau / 10 * np.maximum(r, 0.05)
    juice = kit.dots(np.stack([x * 1.0, np.arctan2(y, x) * 0.35, np.zeros_like(x)], 1), 0.075, 61)
    c = kit.flat(len(p), (247, 158, 10))
    c = kit.mix(c, (255, 200, 45), 1 - juice * 1.5)
    c = kit.mix(c, (214, 112, 4), (juice - 0.55) * 2)
    pith = np.clip((0.036 - wall) / 0.012, 0, 1)
    pith = np.maximum(pith, np.clip((r - 0.76) / 0.03, 0, 1))
    pith = np.maximum(pith, np.clip((0.13 - r) / 0.03, 0, 1))
    c = kit.mix(c, (255, 226, 150), pith)
    rind = np.clip((r - 0.86) / 0.02, 0, 1)
    c = kit.mix(c, (236, 140, 6), rind)
    height = 0.0016 * np.clip(1 - juice, 0, 1) * (1 - pith) - 0.001 * pith * (1 - rind)
    return c, height, 0.22 + 0.25 * pith


def peel(p, uv):
    pores = np.exp(-(kit.dots(p, 0.009, 63) / 0.3) ** 2)
    c = kit.mix(kit.flat(len(p), (232, 136, 8)), (255, 172, 24), (kit.noise(p, 0.03, 64) - 0.3) * 2)
    c = kit.mix(c, (184, 96, 4), pores * 0.6)
    return c, -0.0009 * pores, 0.38 + 0.2 * pores


def olive(p, uv):
    c, height, rough = kit.leaf_skin(p * 2.0, uv)
    return c * np.array([1.06, 0.88, 0.75]), height, rough


# ------------------------------------------------------------------ parts
def blade():
    # (height, half width, half thickness)
    keys = [(0.255, 0.036, 0.019), (0.29, 0.056, 0.019), (0.325, 0.043, 0.018), (0.40, 0.044, 0.017),
            (0.55, 0.049, 0.016), (0.70, 0.050, 0.014), (0.735, 0.046, 0.013), (0.825, 0.001, 0.002)]
    section = ((-1, 0), (-0.55, -0.62), (0, -1), (0.55, -0.62), (1, 0), (0.55, 0.62), (0, 1), (-0.55, 0.62))
    verts = [Vector((sx * w, sy * t, z)) for z, w, t in keys for sx, sy in section]
    faces, uvs = [], []
    for j in range(len(keys) - 1):
        for k in range(8):
            a, b = j * 8 + k, j * 8 + (k + 1) % 8
            faces.append([a, b, b + 8, a + 8])
            v0, v1 = (keys[j][0] - 0.255) / 0.57, (keys[j + 1][0] - 0.255) / 0.57
            uvs.append([(k / 8, v0), ((k + 1) / 8, v0), ((k + 1) / 8, v1), (k / 8, v1)])
    faces.append(list(range(7, -1, -1)))
    uvs.append([(0, 0)] * 8)
    obj = kit.new_object("blade", verts, faces, uvs)
    obj.data.set_sharp_from_angle(angle=math.radians(18))  # crisp crystal facets
    return kit.textured(obj, "amber_blade", amber, 1024, glow=0.22, coat=0.4)


def disc():
    count = kit.n(56, 20)
    ring = [(math.cos(math.tau * i / count), math.sin(math.tau * i / count)) for i in range(count)]
    parts = []
    faces_made, verts, uvs = [], [], []
    for side in (-1, 1):  # two cut faces, each seen the right way round
        start = len(verts)
        verts.append(Vector((0, side * (DISC_T + 0.002), DISC_Z)))
        verts += [Vector((c * DISC_R, side * DISC_T, DISC_Z + s * DISC_R)) for c, s in ring]
        for i in range(count):
            a, b = 1 + i, 1 + (i + 1) % count
            f, corners = [0, a, b], [None, ring[i], ring[(i + 1) % count]]
            if side > 0:
                f, corners = [0, b, a], [None, corners[2], corners[1]]
            faces_made.append([start + v for v in f])
            uvs.append([(0.5, 0.5) if c is None else (0.5 - side * c[0] / 2, 0.5 + c[1] / 2) for c in corners])
    face = kit.new_object("slice", verts, faces_made, uvs)
    parts.append(kit.textured(face, "citrus_slice", citrus, 1024, glow=0.12, coat=0.3))
    verts = [Vector((c * DISC_R, y, DISC_Z + s * DISC_R)) for y in (-DISC_T, DISC_T) for c, s in ring]
    sides = [[i, i + count, (i + 1) % count + count, (i + 1) % count] for i in range(count)]
    band = kit.new_object("peel", verts, sides)
    kit.unwrap(band)
    parts.append(kit.textured(band, "citrus_peel", peel, 512))
    for y in (-DISC_T, DISC_T):
        rim = [(c * DISC_R, y, DISC_Z + s * DISC_R) for c, s in ring]
        parts.append(gold(kit.tube("rim", rim, 0.0062, seg=8, closed=True)))
    return parts


def plate(name, outline, half, colour):
    """A bevelled gold plate from an (x, z) outline, thickest in the middle."""
    count = len(outline)
    centre = sum((Vector((x, 0, z)) for x, z in outline), Vector()) / count
    verts = [Vector((x, -half * 0.55, z)) for x, z in outline] + [Vector((x, half * 0.55, z)) for x, z in outline]
    verts += [centre + Vector((0, -half, 0)), centre + Vector((0, half, 0))]
    faces = []
    for i in range(count):
        j = (i + 1) % count
        faces += [[i, i + count, j + count, j], [2 * count, i, j], [2 * count + 1, j + count, i + count]]
    obj = kit.new_object(name, verts, faces)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.set_sharp_from_angle(angle=math.radians(25))
    return gold(obj, colour)


def collar():
    parts = [plate("yoke", [(-0.032, 0.245), (-0.062, 0.268), (-0.048, 0.292), (-0.026, 0.283), (0, 0.375),
                            (0.026, 0.283), (0.048, 0.292), (0.062, 0.268), (0.032, 0.245), (0, 0.232)],
                   0.029, GOLD),
             plate("crest", [(0, 0.262), (-0.024, 0.305), (0, 0.366), (0.024, 0.305)], 0.036, DARK_GOLD)]
    for side in (-1, 1):  # gem leaf in the crest, and a notch low on each blade edge
        gem = kit.ellipsoid("gem", (0, side * 0.034, 0.309), (0.011, 0.007, 0.028), seg=12, rings=8)
        parts.append(kit.plain(gem, "5f8c1e", 0.12, 0.3))
        parts.append(plate("notch", [(side * 0.036, 0.292), (side * 0.07, 0.34), (side * 0.043, 0.33),
                                     (side * 0.038, 0.352)], 0.014, DARK_GOLD))
    neck = kit.ellipsoid("neck", (0, 0, 0.254), (0.04, 0.032, 0.022), seg=16, rings=10)
    parts.append(gold(neck, DARK_GOLD))
    return parts


def leaves():
    parts = []
    for front in (-1, 1):
        facing = (0, front, 0.15)
        for side in (-1, 1):
            for base, tip, width in (((0.018, 0.255), (0.14, 0.312), 0.032),
                                     ((0.05, 0.236), (0.132, 0.222), 0.022)):
                obj = kit.leaf((side * base[0], front * 0.031, base[1]), (side * tip[0], front * 0.031, tip[1]),
                               width, facing)
                obj.data.transform(kit.Matrix.Translation((0, front * 0.004, 0)))
                parts.append(obj)
    leaf_group = kit.join(parts, "leaves")
    return [kit.textured(leaf_group, "blade_leaf", olive_overlapped, 512)]


def olive_overlapped(p, uv):
    # All leaves share one layout, so paint from the leaf's own coordinates only.
    flat_p = np.stack([uv[:, 0] * 0.07, np.zeros(len(uv)), uv[:, 1] * 0.13], 1)
    return olive(flat_p, uv)


def grip():
    parts = []
    core = kit.tube("core", [(0, 0, -0.092), (0, 0, 0), (0, 0, 0.076)], 0.026, seg=20, steps=4)
    kit.unwrap(core)
    parts.append(kit.textured(core, "grip_leather", kit.leather((96, 50, 22), (52, 26, 10)), 512))
    for turn in (1, -1):  # crossed cord wrap
        steps = kit.n(90, 30)
        path = [(0.0275 * math.cos(turn * a), 0.0275 * math.sin(turn * a), -0.08 + 0.145 * i / steps)
                for i, a in ((i, i / steps * math.tau * 3.5) for i in range(steps + 1))]
        cord = kit.tube("cord", path, 0.0045, seg=6, steps=2)
        parts.append(kit.plain(cord, "5a2c10", 0.55))
    for z, r in ((-0.092, 0.029), (0.074, 0.03), (0.09, 0.034)):
        circle = [(r * math.cos(a), r * math.sin(a), z)
                  for a in (math.tau * k / kit.n(32, 12) for k in range(kit.n(32, 12)))]
        parts.append(gold(kit.tube("band", circle, 0.0078, seg=8, closed=True)))
    parts.append(gold(kit.tube("stem", [(0, 0, 0.085), (0, 0, 0.1)], 0.022, seg=14, steps=2), DARK_GOLD))
    return parts


def pommel():
    # A faceted citrus bud hanging point down, held by four small gold sepals.
    bud = kit.tube("bud", [(0, 0, -0.1), (0, 0, -0.105)], 0.018, seg=12, steps=2)
    parts = [gold(bud, DARK_GOLD)]
    bm = bmesh.new()
    rows = ((-0.10, 0.021), (-0.122, 0.039), (-0.143, 0.03), (-0.178, 0.001))
    verts = [[bm.verts.new((r * math.cos(math.tau * k / 8), r * math.sin(math.tau * k / 8), z)) for k in range(8)]
             for z, r in rows]
    for j in range(len(rows) - 1):
        for k in range(8):
            bm.faces.new((verts[j][k], verts[j][(k + 1) % 8], verts[j + 1][(k + 1) % 8], verts[j + 1][k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("drop")
    bm.to_mesh(mesh)
    bm.free()
    drop = bpy.data.objects.new("drop", mesh)
    bpy.context.scene.collection.objects.link(drop)
    parts.append(kit.plain(drop, "f0a416", 0.18, 0.5, glow=0.12))
    for k in range(4):
        a = math.tau * k / 4 + math.pi / 4
        out = Vector((math.cos(a), math.sin(a), 0))
        sepal = kit.tube("sepal", [out * 0.022 + Vector((0, 0, -0.097)), out * 0.043 + Vector((0, 0, -0.118)),
                                   out * 0.037 + Vector((0, 0, -0.15))], (0.01, 0.0015), seg=8, steps=4)
        parts.append(gold(sepal))
    return parts


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    weapon = kit.join([blade()] + disc() + collar() + leaves() + grip() + pommel(), "Weapon")
    return weapon


def export(name):
    bpy.ops.export_scene.gltf(filepath=str(kit.OUT / f"{name}.glb"), export_format="GLB", export_yup=True,
                              export_tangents=True)
    mesh = bpy.data.objects["Weapon"].data
    mesh.calc_loop_triangles()
    print(f"RESULT {name}: {len(mesh.loop_triangles)} triangles")


def main():
    kit.LOD, kit.TEXSCALE = 0.34, 0.5
    kit.reduce([build()], 1500)
    export("blade")
    kit.LOD, kit.TEXSCALE = 1.0, 1.0
    build()
    export("blade_detailed")
    bpy.ops.wm.save_as_mainfile(filepath=str(kit.BASE / "art_source/citrus_blade.blend"), compress=True)


main()
