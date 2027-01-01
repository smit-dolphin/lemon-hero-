"""Builds every prototype model in a soft clay style and exports .glb files.

Run inside Blender (Scripting tab) or through Blender MCP.
Models face -Y, stand on Z=0, 1 unit = 1 metre.
"""
import math
import os
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

BASE = Path(globals().get("PROTOTYPE_DIR") or Path(__file__).resolve().parents[1])
TEX = BASE / "assets/textures"
OUT = BASE / "assets/models"
OUT.mkdir(parents=True, exist_ok=True)

SCENE_NAME = "LemonHero"


# ---------------------------------------------------------------- materials
def _linear(c):
    return tuple((v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c)


def mat(hex_colour, rough=0.65):
    name = f"clay_{hex_colour}_{int(rough * 100)}"
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    rgb = tuple(int(hex_colour[i:i + 2], 16) / 255 for i in (0, 2, 4))
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*_linear(rgb), 1)
    bsdf.inputs["Roughness"].default_value = rough
    return m


def tex_mat(name, file):
    m = bpy.data.materials.get(name)
    if m:
        bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.55
    img = nodes.new("ShaderNodeTexImage")
    img.image = bpy.data.images.load(str(TEX / file), check_existing=True)
    img.image.reload()
    img.extension = "EXTEND"
    m.node_tree.links.new(img.outputs["Color"], bsdf.inputs["Base Color"])
    return m


# ---------------------------------------------------------------- mesh builder
class Part:
    """Collects shapes that end up as one named object with its origin at `pivot`."""

    def __init__(self, name, pivot=(0, 0, 0)):
        self.name, self.pivot = name, Vector(pivot)
        self.verts, self.faces, self.mats, self.uvs = [], [], [], []

    def add(self, verts, faces, material, uvs=None):
        base = len(self.verts)
        self.verts += [Vector(v) for v in verts]
        for i, f in enumerate(faces):
            self.faces.append([base + j for j in f])
            self.mats.append(material)
            self.uvs.append(uvs[i] if uvs else None)

    def _bm(self, bm, matrix, material):
        bm.verts.ensure_lookup_table()
        bm.verts.index_update()
        self.add([matrix @ v.co for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], material)
        bm.free()

    def ball(self, material, pos, size, rot=(0, 0, 0), sub=None):
        if sub is None:
            sub = 3 if (size if isinstance(size, (int, float)) else max(size)) >= 0.25 else 2
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
        size = (size,) * 3 if isinstance(size, (int, float)) else size
        self._bm(bm, _matrix(pos, rot, size), material)

    def cone(self, material, pos, r1, r2, depth, rot=(0, 0, 0), seg=16):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=depth)
        self._bm(bm, _matrix(pos, rot, (1, 1, 1)), material)

    def tube(self, material, points, radius, seg=6):
        """A rounded noodle through `points`; radius is a number or (start, end)."""
        pts = [Vector(p) for p in points]
        r0, r1 = (radius, radius) if isinstance(radius, (int, float)) else radius
        verts, faces, side = [], [], None
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            if side is None:
                side = d.orthogonal().normalized()
            side = (side - d * side.dot(d)).normalized()
            up = d.cross(side)
            r = r0 + (r1 - r0) * i / (len(pts) - 1)
            verts += [p + (side * math.cos(a) + up * math.sin(a)) * r
                      for a in (math.tau * k / seg for k in range(seg))]
        for i in range(len(pts) - 1):
            for k in range(seg):
                a, b = i * seg + k, i * seg + (k + 1) % seg
                faces.append([a, b, b + seg, a + seg])
        self.add(verts, faces, material)
        self.ball(material, pts[0], r0, sub=2)
        self.ball(material, pts[-1], r1, sub=2)

    def torus(self, material, pos, major, minor, rot=(0, 0, 0), seg=20, ring=6):
        m = _matrix(pos, rot, (1, 1, 1))
        verts, faces = [], []
        for i in range(seg):
            a = math.tau * i / seg
            for j in range(ring):
                b = math.tau * j / ring
                r = major + minor * math.cos(b)
                verts.append(m @ Vector((r * math.cos(a), minor * math.sin(b), r * math.sin(a))))
        for i in range(seg):
            for j in range(ring):
                a, b = i * ring + j, i * ring + (j + 1) % ring
                c, d = (a + ring) % (seg * ring), (b + ring) % (seg * ring)
                faces.append([a, c, d, b])
        self.add(verts, faces, material)

    def slab(self, material, outline, thickness, pos=(0, 0, 0), rot=(0, 0, 0)):
        """Extrudes a 2D (x, z) outline along Y."""
        m = _matrix(pos, rot, (1, 1, 1))
        n = len(outline)
        verts = [m @ Vector((x, -thickness / 2, z)) for x, z in outline]
        verts += [m @ Vector((x, thickness / 2, z)) for x, z in outline]
        faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
        faces += [[i, i + n, (i + 1) % n + n, (i + 1) % n] for i in range(n)]
        self.add(verts, faces, material)

    def surface(self, material, fn, nu, nv, uv=False, flip=False):
        verts = [fn(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
        faces, uvs = [], []
        for j in range(nv):
            for i in range(nu):
                a = j * (nu + 1) + i
                f = [a, a + 1, a + nu + 2, a + nu + 1]
                t = [(i / nu, j / nv), ((i + 1) / nu, j / nv), ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv)]
                if flip:
                    f, t = f[::-1], t[::-1]
                faces.append(f)
                uvs.append(t)
        self.add(verts, faces, material, uvs if uv else None)

    def text(self, material, body, pos, size, thickness=0.01):
        curve = bpy.data.curves.new("t", "FONT")
        curve.body, curve.size, curve.extrude = body, size, thickness
        curve.align_x, curve.align_y = "CENTER", "CENTER"
        curve.offset = size * 0.03
        obj = bpy.data.objects.new("t", curve)
        bpy.context.scene.collection.objects.link(obj)
        mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        m = _matrix(pos, (90, 0, 0), (1, 1, 1))
        self.add([m @ v.co for v in mesh.vertices], [list(p.vertices) for p in mesh.polygons], material)
        bpy.data.objects.remove(obj)
        bpy.data.curves.remove(curve)

    def build(self, collection, scale):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata([(v - self.pivot) * scale for v in self.verts], [], self.faces)
        slots = []
        for material in self.mats:
            if material not in slots:
                slots.append(material)
                mesh.materials.append(material)
        layer = mesh.uv_layers.new(name="UVMap") if any(self.uvs) else None
        for poly, material, uvs in zip(mesh.polygons, self.mats, self.uvs):
            poly.material_index = slots.index(material)
            poly.use_smooth = True
            if layer and uvs:
                for loop, uv in zip(poly.loop_indices, uvs):
                    layer.data[loop].uv = uv
        mesh.set_sharp_from_angle(angle=math.radians(50))
        mesh.update()
        obj = bpy.data.objects.new(self.name, mesh)
        obj.location = self.pivot * scale
        collection.objects.link(obj)
        return obj


def _matrix(pos, rot, size):
    r = Matrix.Rotation
    return (Matrix.Translation(pos) @ r(math.radians(rot[2]), 4, "Z") @ r(math.radians(rot[1]), 4, "Y")
            @ r(math.radians(rot[0]), 4, "X") @ Matrix.Diagonal((*size, 1)))


# ---------------------------------------------------------------- shared pieces
def limbs(parts, colour, half_width, shoulder_z, hip_z, hand=0.11, reach=0.2):
    m = mat(colour)
    for side, label in ((-1, "R"), (1, "L")):
        shoulder = (side * half_width, 0, shoulder_z)
        arm = Part(f"Hand{label}", shoulder)
        end = Vector((side * (half_width + reach), -0.04, shoulder_z - 0.2))
        arm.tube(m, [shoulder, (side * (half_width + reach * 0.75), -0.01, shoulder_z - 0.03), end], (0.055, 0.065))
        arm.ball(m, end + Vector((0, 0, -0.04)), (hand, hand * 0.9, hand))
        arm.ball(m, end + Vector((-side * 0.06, -0.08, -0.03)), hand * 0.45, sub=2)
        hip = (side * half_width * 0.45, 0, hip_z)
        foot = Part(f"Foot{label}", hip)
        foot.cone(m, (hip[0], 0, hip_z * 0.6), 0.075, 0.065, hip_z)
        foot.ball(m, (hip[0], -0.05, 0.07), (0.12, 0.17, 0.08))
        parts += [arm, foot]


def horns_tail(parts, colour, width, top, tail_z, size=1.0):
    m = mat(colour, 0.5)
    horns = Part("Horns", (0, 0, top))
    for side in (-1, 1):
        x = side * width * 0.3
        horns.tube(m, [(x, 0, top - 0.04), (x + side * 0.03 * size, 0, top + 0.09 * size),
                       (x + side * 0.02 * size, 0, top + 0.19 * size)], (0.065 * size, 0.008))
    tail = Part("Tail", (width * 0.35, 0.1, tail_z))
    path = [(width * 0.35, 0.1, tail_z), (width * 0.55, 0.22, tail_z - 0.08), (width * 0.75, 0.2, tail_z),
            (width * 0.72, 0.18, tail_z + 0.17)]
    tail.tube(m, path, 0.025)
    tail.cone(m, (width * 0.72, 0.18, tail_z + 0.23), 0.085, 0.0, 0.14, seg=4)
    parts += [horns, tail]


def packet(name, key, colour, width, height, bottom, depth, crimp="ends"):
    """A puffy snack bag. Front shows the real label cut from the character sheet."""
    body = Part("Body", (0, 0, bottom))
    cured = Part("Cured", (0, 0, bottom))

    def point(u, v, sign, extra=0.0):
        puff = depth * (math.sin(math.pi * min(max(u, 0.02), 0.98)) ** 0.45
                        * math.sin(math.pi * min(max(v, 0.02), 0.98)) ** 0.35)
        pinch = 1 - 0.05 * math.sin(math.pi * v)
        return Vector(((u - 0.5) * width * pinch, sign * (puff + extra), bottom + v * height))

    front = tex_mat(f"front_{name}", f"{key}.jpg")
    body.surface(front, lambda u, v: point(u, v, -1), 14, 16, uv=True)
    body.surface(mat(colour, 0.5), lambda u, v: point(u, v, 1), 10, 12, flip=True)
    cured.surface(tex_mat(f"cured_{name}", f"{key}_cured.jpg"), lambda u, v: point(u, v, -1, 0.008), 14, 16, uv=True)
    # Seam strips close the thin edges, then zigzag crimps.
    seal = mat(colour, 0.45)
    for v_edge in (0.0, 1.0):
        body.surface(seal, lambda u, s, v=v_edge: point(u, v, -1).lerp(point(u, v, 1), s), 14, 1, flip=v_edge > 0)
    for u_edge in (0.0, 1.0):
        body.surface(seal, lambda v, s, u=u_edge: point(u, v, -1).lerp(point(u, v, 1), s), 16, 1, flip=u_edge == 0)
    teeth = 12
    if crimp == "ends":
        for z, d in ((bottom, -1), (bottom + height, 1)):
            outline = [(-width / 2, z - d * 0.02)]
            for i in range(teeth):
                x = -width / 2 + i * width / teeth
                outline += [(x, z + d * 0.045), (x + width / teeth / 2, z + d * 0.07)]
            outline += [(width / 2, z + d * 0.045), (width / 2, z - d * 0.02)]
            body.slab(seal, outline, 0.05)
    else:
        for side in (-1, 1):
            x = side * width / 2
            outline = [(x - side * 0.02, bottom)]
            for i in range(teeth):
                z = bottom + i * height / teeth
                outline += [(x + side * 0.05, z), (x + side * 0.08, z + height / teeth / 2)]
            outline += [(x + side * 0.05, bottom + height), (x - side * 0.02, bottom + height)]
            body.slab(seal, outline, 0.05)
    return body, cured


# ---------------------------------------------------------------- characters
def hero():
    yellow, skin, red = mat("ffd21f", 0.5), mat("f7b51a", 0.55), mat("c8202c", 0.6)
    black, white, brown = mat("1b1210", 0.2), mat("ffffff", 0.3), mat("5a3418", 0.45)
    green, dark_green, boot = mat("6cbf2f"), mat("3f8f22"), mat("ee8a12")
    body = Part("Body", (0, 0, 0.3))
    body.ball(yellow, (0, 0, 0.66), (0.44, 0.40, 0.41), sub=4)
    body.ball(yellow, (0, 0, 1.05), (0.09, 0.09, 0.07))
    for side in (-1, 1):
        x = side * 0.155
        body.ball(black, (x, -0.375, 0.74), (0.072, 0.045, 0.092))
        body.ball(white, (x - 0.022, -0.418, 0.775), 0.025, sub=2)
        body.ball(white, (x + 0.022, -0.416, 0.712), 0.012, sub=2)
        body.torus(brown, (x, -0.43, 0.745), 0.145, 0.019)
        body.tube(brown, [(side * 0.295, -0.43, 0.76), (side * 0.40, -0.22, 0.77)], 0.015)
        body.ball(mat("ff8a70"), (side * 0.29, -0.318, 0.60), (0.07, 0.03, 0.045), rot=(0, 0, side * 38))
        body.tube(brown, [(x - 0.06, -0.345, 0.915), (x, -0.355, 0.945), (x + 0.06, -0.345, 0.915)], 0.012)
    body.tube(brown, [(-0.03, -0.445, 0.76), (0, -0.455, 0.775), (0.03, -0.445, 0.76)], 0.013)
    body.tube(mat("7a2413"), [(-0.09, -0.397, 0.60), (-0.045, -0.41, 0.565), (0, -0.414, 0.555),
                              (0.045, -0.41, 0.565), (0.09, -0.397, 0.60)], 0.017)
    # Lemon-slice badge.
    body.ball(red, (0, -0.345, 0.385), (0.08, 0.03, 0.08))
    body.ball(mat("ffe04a"), (0, -0.372, 0.385), (0.048, 0.012, 0.048))
    # Stem and two leaves.
    body.tube(mat("7a5a23"), [(0, 0, 1.08), (0.015, 0, 1.16), (0.05, 0, 1.2)], 0.028)
    for tilt, x, z, length in ((-28, 0.18, 1.21, 0.18), (22, -0.07, 1.18, 0.11)):
        body.ball(green, (x, 0, z), (length, 0.05, length * 0.45), rot=(0, tilt, 0))
        a = math.radians(-tilt)
        d = Vector((math.cos(a), 0, math.sin(a))) * length * 0.8
        body.tube(dark_green, [Vector((x, -0.048, z)) - d, Vector((x, -0.048, z)) + d], 0.008)
    # Cape.
    def cape(u, v, push=0.0):
        a = (u - 0.5) * math.radians(150 + 30 * (1 - v))
        r = 0.45 + 0.28 * (1 - v) ** 1.4 + 0.025 * math.sin(u * math.pi * 5) * (1 - v) + push
        return Vector((math.sin(a) * r, math.cos(a) * r * 0.92, 0.14 + v * 0.62))
    body.surface(red, cape, 20, 8, flip=True)
    body.surface(mat("a3141f"), lambda u, v: cape(u, v, -0.015), 20, 8)
    for side in (-1, 1):
        body.tube(red, [cape(0.5 + side * 0.5, 1.0), (side * 0.43, -0.10, 0.60), (side * 0.25, -0.30, 0.43),
                        (0, -0.35, 0.40)], 0.022)

    parts = [body]
    for side, label in ((-1, "R"), (1, "L")):
        shoulder = (side * 0.41, -0.02, 0.6)
        arm = Part(f"Hand{label}", shoulder)
        end = Vector((side * 0.62, -0.14, 0.53))
        arm.tube(yellow, [shoulder, (side * 0.53, -0.07, 0.54), end], (0.055, 0.06))
        arm.ball(skin, end + Vector((side * 0.03, -0.02, 0)), (0.11, 0.1, 0.1))
        if side == 1:  # scanner band
            arm.torus(mat("2b3340", 0.3), (side * 0.56, -0.095, 0.535), 0.068, 0.028, rot=(0, 0, 65))
            arm.ball(mat("35e0ff", 0.2), (side * 0.56, -0.165, 0.56), 0.034, sub=2)
        foot = Part(f"Foot{label}", (side * 0.18, 0, 0.3))
        foot.cone(yellow, (side * 0.18, 0, 0.2), 0.07, 0.08, 0.2)
        foot.ball(boot, (side * 0.2, -0.07, 0.1), (0.14, 0.2, 0.1))
        foot.torus(mat("c96a0a"), (side * 0.185, -0.02, 0.19), 0.085, 0.025, rot=(90, 0, 0))
        parts += [arm, foot]

    grip = Vector((-0.67, -0.17, 0.53))
    sword = Part("Weapon", grip)
    gold, blade = mat("e2930f", 0.3), mat("ffd766", 0.25)
    sword.tube(brown, [grip + Vector((0, 0, -0.12)), grip + Vector((0, 0, 0.1))], 0.033)
    sword.ball(gold, grip + Vector((0, 0, -0.15)), 0.05, sub=2)
    sword.tube(gold, [grip + Vector((-0.14, 0, 0.14)), grip + Vector((0, 0, 0.11)), grip + Vector((0.14, 0, 0.14))], 0.035)
    sword.ball(mat("ff9d1c"), grip + Vector((0, 0, 0.13)), (0.07, 0.055, 0.07))
    sword.slab(blade, [(-0.065, 0.15), (-0.075, 0.68), (0, 0.84), (0.075, 0.68), (0.065, 0.15)], 0.045, grip)
    sword.tube(mat("fff2b8", 0.2), [grip + Vector((0, -0.028, 0.2)), grip + Vector((0, -0.028, 0.7))], (0.016, 0.006))
    parts.append(sword)
    return parts


def upright_packet(key, colour, horn_colour, limb_colour):
    body, cured = packet(key, key, colour, 0.66, 0.74, 0.22, 0.16)
    parts = [body, cured]
    limbs(parts, limb_colour, 0.31, 0.6, 0.24)
    horns_tail(parts, horn_colour, 0.66, 1.02, 0.42)
    return parts


def noodles(key, width, height):
    body, cured = packet(key, key, "f8c51c", width, height, 0.22, 0.15, crimp="sides")
    parts = [body, cured]
    limbs(parts, "f09a1a", width / 2 + 0.04, 0.22 + height * 0.55, 0.24)
    horns_tail(parts, "d9541e", width, 0.2 + height, 0.4)
    return parts


def biscuit():
    body, cured = packet("biscuit", "biscuit", "8a1631", 1.3, 0.92, 0.22, 0.2, crimp="sides")
    parts = [body, cured]
    limbs(parts, "e2643a", 0.69, 0.66, 0.24, hand=0.14, reach=0.22)
    horns_tail(parts, "c4202c", 1.3, 1.13, 0.4, size=1.3)
    return parts


def mad_fizzy():
    can, silver, red = mat("a5101c", 0.3), mat("cfd3da", 0.25), mat("d5222c", 0.4)
    black, white = mat("1a0508", 0.3), mat("fffdf4", 0.3)
    body = Part("Body", (0, 0, 0.3))
    body.cone(can, (0, 0, 0.82), 0.43, 0.43, 0.96, seg=32)
    for z in (0.34, 1.30):
        body.torus(silver, (0, 0, z), 0.415, 0.04, rot=(90, 0, 0), seg=32)
    body.ball(mat("5a2a14", 0.2), (0, 0, 1.30), (0.38, 0.38, 0.08))
    for side in (-1, 1):
        body.ball(white, (side * 0.17, -0.40, 1.03), (0.15, 0.09, 0.17))
        body.ball(black, (side * 0.15, -0.485, 1.02), (0.055, 0.025, 0.065))
        body.ball(white, (side * 0.13, -0.508, 1.045), 0.016, sub=2)
    body.ball(red, (0, -0.37, 0.62), (0.34, 0.11, 0.25))
    body.ball(black, (0, -0.42, 0.62), (0.29, 0.08, 0.20))
    body.ball(mat("e0414f"), (0, -0.47, 0.52), (0.17, 0.05, 0.08))
    for i, x in enumerate((-0.19, -0.065, 0.065, 0.19)):
        top = 0.77 - abs(x) * 0.3
        body.cone(white, (x, -0.495, top), 0.0, 0.055, 0.12, seg=8)
        body.cone(white, (x, -0.495, 1.24 - top), 0.05, 0.0, 0.1, seg=8)
    body.text(mat("ffd23a"), "MAD FIZZY", (0, -0.475, 0.43), 0.09)
    brows = Part("Brows", (0, -0.45, 1.2))
    for side in (-1, 1):
        brows.tube(red, [(side * 0.31, -0.37, 1.27), (side * 0.19, -0.46, 1.24), (side * 0.05, -0.47, 1.15)], 0.036)
    cured = Part("Cured", (0, 0, 0.3))

    def wrap(u, v):
        a = math.radians(-90 + (u - 0.5) * 130)
        return Vector((math.cos(a) * 0.53, math.sin(a) * 0.53, 0.38 + v * 0.86))

    cured.surface(tex_mat("cured_madfizzy", "madfizzy_cured.jpg"), wrap, 20, 8, uv=True)
    parts = [body, brows, cured]
    for side, label in ((-1, "R"), (1, "L")):
        shoulder = (side * 0.42, 0, 0.8)
        arm = Part(f"Hand{label}", shoulder)
        end = Vector((side * 0.8, -0.08, 0.45))
        arm.tube(red, [shoulder, (side * 0.66, 0, 0.82), (side * 0.78, -0.03, 0.66), end], (0.06, 0.07))
        arm.ball(red, end, (0.13, 0.12, 0.13))
        for k in (-1, 0, 1):
            tip = end + Vector((side * 0.05 + k * 0.08, -0.07, -0.16))
            arm.tube(red, [end, tip], 0.033)
            arm.ball(red, tip, 0.045, sub=2)
        foot = Part(f"Foot{label}", (side * 0.19, 0, 0.34))
        foot.cone(red, (side * 0.19, 0, 0.21), 0.08, 0.08, 0.24)
        foot.ball(mat("5c0d18"), (side * 0.21, -0.07, 0.09), (0.15, 0.22, 0.09))
        parts += [arm, foot]
    horns_tail(parts, "d5222c", 0.95, 1.33, 0.55)
    return parts


# ---------------------------------------------------------------- scenery
def cluster_tree(main, dot):
    random.seed(main)
    tree = Part("Tree")
    wood = mat("9a5a2c")
    tree.tube(wood, [(0, 0, 0), (0.04, 0, 0.6), (0, 0, 1.3)], (0.24, 0.15))
    for side in (-1, 1):
        tree.tube(wood, [(0.02, 0, 0.8), (side * 0.45, 0, 1.45)], (0.11, 0.07))
    centres = [(0, 0, 2.45), (-0.68, -0.05, 1.95), (0.68, 0.05, 1.95), (0, -0.62, 1.95), (0, 0.6, 1.95),
               (-0.45, -0.3, 2.5), (0.48, 0.25, 2.45), (0, -0.1, 1.7), (0.05, 0, 2.95)]
    for c in centres:
        r = random.uniform(0.46, 0.6)
        tree.ball(mat(main), c, r, sub=2)
        for _ in range(2):
            d = Vector((random.uniform(-1, 1), random.uniform(-1, -0.2), random.uniform(-0.3, 1))).normalized()
            tree.ball(mat(dot), Vector(c) + d * r, 0.085, sub=1)
    return [tree]


def flower(petal):
    part = Part("Flower")
    for i in range(6):
        a = math.tau * i / 6
        part.ball(mat(petal), (math.cos(a) * 0.17, math.sin(a) * 0.17, 0.07), (0.14, 0.11, 0.06),
                  rot=(0, 0, math.degrees(a)), sub=2)
    part.ball(mat("ffd93b"), (0, 0, 0.11), (0.1, 0.1, 0.075), sub=2)
    return [part]


def star(colour):
    part = Part("Star")
    outline = [((0.3 if i % 2 == 0 else 0.15) * math.sin(i * math.pi / 5),
                (0.3 if i % 2 == 0 else 0.15) * math.cos(i * math.pi / 5)) for i in range(10)]
    part.slab(mat(colour), outline, 0.07, pos=(0, 0, 0.035), rot=(90, 0, 0))
    part.ball(mat(colour), (0, 0, 0.05), (0.13, 0.13, 0.055), sub=2)
    return [part]


def cloud():
    part = Part("Cloud")
    for x, z, r in ((-1.5, 0, 0.7), (-0.6, 0.45, 1.05), (0.55, 0.55, 1.2), (1.6, 0.05, 0.8), (0.1, -0.1, 1.0)):
        part.ball(mat("f4f6ff", 0.9), (x, 0, z), (r, r * 0.75, r * 0.8), sub=3)
    return [part]


def bush(colour):
    random.seed(colour)
    part = Part("Bush")
    for x, y, r in ((0, 0, 0.45), (-0.42, 0.05, 0.3), (0.42, -0.05, 0.32), (0.1, -0.35, 0.26)):
        part.ball(mat(colour), (x, y, r * 0.75), r, sub=2)
        part.ball(mat("ffe25a"), (x, y - r * 0.65, r * 1.45), 0.06, sub=1)
    return [part]


def mushroom():
    part = Part("Mushroom")
    part.tube(mat("fdeccb"), [(0, 0, 0.05), (0, 0, 0.8)], (0.3, 0.22))
    part.ball(mat("ef3f52"), (0, 0, 1.05), (0.85, 0.85, 0.5))
    for x, y, z in ((0, -0.45, 1.46), (-0.5, -0.1, 1.42), (0.45, 0.2, 1.43), (0.1, 0.35, 1.5), (0.55, -0.4, 1.3)):
        part.ball(mat("fff5e6"), (x, y, z), (0.14, 0.14, 0.06), sub=2)
    return [part]


def rock():
    part = Part("Rock")
    part.ball(mat("a9a6bd", 0.85), (0, 0, 0.32), (0.75, 0.65, 0.48), rot=(0, 8, 20), sub=2)
    part.ball(mat("bcb9d0", 0.85), (0.5, -0.25, 0.18), (0.35, 0.3, 0.26), sub=2)
    return [part]


# name: (builder, scale)
MODELS = {
    "hero": (hero, 1.0),
    "enemy_chips": (lambda: upright_packet("chips", "f5b716", "d9791a", "f2a414"), 1.0),
    "enemy_bhakharvadi": (lambda: upright_packet("bhakharvadi", "e8477a", "9c1638", "ea5a7c"), 1.0),
    "enemy_twisty": (lambda: upright_packet("twisty", "ee7420", "a8340f", "ea6a22"), 1.0),
    "enemy_noodles": (lambda: noodles("noodles", 0.76, 0.66), 1.0),
    "enemy_noodle_family": (lambda: noodles("noodle_family", 1.34, 0.7), 1.0),
    "enemy_madfizzy": (mad_fizzy, 1.05),
    "boss_biscuit": (biscuit, 2.7),
    "tree_red": (lambda: cluster_tree("e9556a", "c93fa0"), 1.0),
    "tree_pink": (lambda: cluster_tree("f08a9a", "d6357a"), 1.0),
    "tree_yellow": (lambda: cluster_tree("f7b21c", "ffe259"), 1.0),
    "tree_green": (lambda: cluster_tree("3fae2c", "a6e03a"), 1.0),
    "flower_purple": (lambda: flower("8a3fd1"), 1.0),
    "flower_orange": (lambda: flower("f4641f"), 1.0),
    "flower_pink": (lambda: flower("ef4f9b"), 1.0),
    "star_blue": (lambda: star("4aa8ff"), 1.0),
    "star_red": (lambda: star("ef4456"), 1.0),
    "star_yellow": (lambda: star("ffc61a"), 1.0),
    "cloud": (cloud, 1.0),
    "bush_purple": (lambda: bush("b253c9"), 1.0),
    "mushroom": (mushroom, 1.0),
    "rock": (rock, 1.0),
}


def main():
    # A fresh scene of our own; other scenes in the file are left alone.
    old = bpy.data.scenes.get(SCENE_NAME)
    scene = bpy.data.scenes.new(SCENE_NAME + "_new")
    bpy.context.window.scene = scene
    if old:
        for obj in list(old.collection.all_objects):
            bpy.data.objects.remove(obj)
        for col in list(old.collection.children):
            bpy.data.collections.remove(col)
        bpy.data.scenes.remove(old)
    scene.name = SCENE_NAME
    for block in list(bpy.data.meshes):
        if not block.users:
            bpy.data.meshes.remove(block)

    stats, built = {}, {}
    for name, (builder, scale) in MODELS.items():
        col = bpy.data.collections.new(name)
        scene.collection.children.link(col)
        bpy.context.view_layer.update()
        objects = [p.build(col, scale) for p in builder()]
        # Godot finds parts by exact name, so free the names used by earlier models.
        for obj in objects:
            obj.name = obj["part"] = obj.name.split(".")[0]
        bpy.context.view_layer.update()
        bpy.ops.object.select_all(action="DESELECT")
        for obj in objects:
            obj.select_set(True)
        bpy.ops.export_scene.gltf(filepath=str(OUT / f"{name}.glb"), export_format="GLB",
                                  use_selection=True, use_active_scene=True, export_yup=True)
        for obj in objects:
            obj.data.calc_loop_triangles()
        stats[name] = sum(len(o.data.loop_triangles) for o in objects)
        for obj in objects:
            obj.name = f"{name}.{obj['part']}"
        built[name] = objects

    # Line everything up so it is easy to look at.
    rows = [["enemy_chips", "enemy_bhakharvadi", "enemy_twisty", "hero", "enemy_noodles", "enemy_noodle_family",
             "enemy_madfizzy"], ["boss_biscuit"]]
    scenery = [n for n in MODELS if n not in rows[0] + rows[1]]
    spots = {n: ((i - 3) * 1.8, 0, 0) for i, n in enumerate(rows[0])}
    spots["boss_biscuit"] = (0, 5, 0)
    spots.update({n: ((i % 7 - 3) * 3.0, 11 + 4 * (i // 7), 0) for i, n in enumerate(scenery)})
    for name, objects in built.items():
        for obj in objects:
            obj.location += Vector(spots[name])
            if obj["part"] == "Cured":
                obj.hide_set(True)
                obj.hide_render = True
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.wm.save_as_mainfile(filepath=str(BASE / "art_source/lemon_hero.blend"), copy=True)
    return stats


result = {"triangles": main(), "out": str(OUT)}
