"""Builds the Speedy Noodles packet mascot from the new character sheet.

    blender -b --factory-startup -P art_source/build_speedy_noodles.py

Writes art_source/speedy_noodles.blend, a preview render and game-ready GLBs.
The packet is about 0.92 m wide (1.0 m with the crimped fins), faces -Y, stands
on Z=0. The face parts are separate, named objects so they can be animated:
EyeL/EyeR, Brows (parent empty) -> BrowL/BrowR, Smile, plus the hidden
HappyL/HappyR, HurtL/HurtR and MouthOpen alternates.
"""
from __future__ import annotations

import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

BASE = Path(__file__).resolve().parents[1]          # prototype/
ROOT = BASE.parent
TEX_DIR = BASE / "assets/textures"
MODEL_DIR = BASE / "assets/models"
ART_DIR = BASE / "art_source"
TEX_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- dimensions
W = 0.92                 # printed packet face width (x)
H = 0.46                 # printed packet face height (z)
Z0 = 0.09                # body bottom height
Z1 = Z0 + H              # body top height
T = 0.135                # centre half-thickness of the puffed packet
RIM = 0.032              # width of the zig-zag crimp fins
FACE_Y_OFFSET = -0.003   # face parts sit just proud of the front film

# face landmarks (world coordinates; +X is the character's left)
EYE_X = 0.090
EYE_Z = 0.362
EYE_RX, EYE_RY, EYE_RZ = 0.0375, 0.0235, 0.0365
BROW_X = 0.080
BROW_Z = 0.417
BROW_ANGLE = 0.338       # rad
BROW_SIZE = (0.043, 0.019, 0.0125)
MOUTH_Z = 0.288

# ---------------------------------------------------------------- colours
def srgb_linear(rgb):
    out = []
    for v in rgb:
        v /= 255.0
        out.append(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def solid_mat(name, rgb, rough=0.35, coat=0.3, coat_rough=0.1):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*srgb_linear(rgb), 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["IOR"].default_value = 1.5
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = coat_rough
    if hasattr(m, "use_backface_culling"):
        m.use_backface_culling = False
    return m


def tex_mat(name, colour_file, rough_file, bump_file, coat=0.35, coat_rough=0.12):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.5
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["IOR"].default_value = 1.5
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = coat_rough

    col = nt.nodes.new("ShaderNodeTexImage")
    col.name = "Base Colour"
    col.image = bpy.data.images.load(str(TEX_DIR / colour_file), check_existing=True)
    col.image.pack()
    nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])

    rough = nt.nodes.new("ShaderNodeTexImage")
    rough.name = "Roughness"
    rough.image = bpy.data.images.load(str(TEX_DIR / rough_file), check_existing=True)
    rough.image.colorspace_settings.name = "Non-Color"
    rough.image.pack()
    nt.links.new(rough.outputs["Color"], bsdf.inputs["Roughness"])

    bump_img = nt.nodes.new("ShaderNodeTexImage")
    bump_img.name = "Bump"
    bump_img.image = bpy.data.images.load(str(TEX_DIR / bump_file), check_existing=True)
    bump_img.image.colorspace_settings.name = "Non-Color"
    bump_img.image.pack()
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.012
    nt.links.new(bump_img.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    if hasattr(m, "use_backface_culling"):
        m.use_backface_culling = False
    return m


# ---------------------------------------------------------------- mesh builder
def _matrix(pos, rot, size):
    r = Matrix.Rotation
    return (Matrix.Translation(pos)
            @ r(math.radians(rot[2]), 4, "Z") @ r(math.radians(rot[1]), 4, "Y")
            @ r(math.radians(rot[0]), 4, "X") @ Matrix.Diagonal((*size, 1)))


class Part:
    """Collects shapes into one named mesh object with its origin at `pivot`."""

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
        self.add([matrix @ v.co for v in bm.verts],
                 [[v.index for v in f.verts] for f in bm.faces], material)
        bm.free()

    def ball(self, material, pos, size, rot=(0, 0, 0), sub=3):
        if isinstance(size, (int, float)):
            size = (size, size, size)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
        self._bm(bm, _matrix(pos, rot, size), material)

    def cone(self, material, pos, r1, r2, depth, rot=(0, 0, 0), seg=16):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=depth)
        self._bm(bm, _matrix(pos, rot, (1, 1, 1)), material)

    def tube(self, material, points, radius, seg=8, caps=True):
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
        if caps:
            self.ball(material, pts[0], r0, sub=2)
            self.ball(material, pts[-1], r1, sub=2)

    def slab(self, material, outline, thickness, pos=(0, 0, 0), rot=(0, 0, 0)):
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
                t = [(i / nu, j / nv), ((i + 1) / nu, j / nv),
                     ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv)]
                if flip:
                    f, t = f[::-1], t[::-1]
                faces.append(f)
                uvs.append(t)
        self.add(verts, faces, material, uvs if uv else None)

    def build(self, collection, sharp_angle=48.0):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata([v - self.pivot for v in self.verts], [], self.faces)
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
        mesh.set_sharp_from_angle(angle=math.radians(sharp_angle))
        mesh.validate()
        mesh.update()
        obj = bpy.data.objects.new(self.name, mesh)
        obj.location = self.pivot
        collection.objects.link(obj)
        return obj


# ---------------------------------------------------------------- body surface
def body_half(x, z):
    un = min(1.0, abs(x) / (W / 2))
    vn = min(1.0, abs((z - (Z0 + Z1) / 2) / (H / 2)))
    puff = max(0.0, 1.0 - un ** 4) ** 0.35 * (1.0 - 0.30 * vn ** 4)
    return 0.015 + T * puff


def point(u, v, sign, extra=0.0):
    x = (u - 0.5) * W
    z = Z0 + v * H
    return Vector((x, sign * (body_half(x, z) + extra), z))


def point_back(u, v, extra=0.0):
    # u = 0 is the viewer's left when looking at the back (+X).
    x = (0.5 - u) * W
    z = Z0 + v * H
    return Vector((x, body_half(x, z) + extra, z))


def front_y(x, z, extra=FACE_Y_OFFSET):
    return -(body_half(x, z) + extra)


# ---------------------------------------------------------------- model
def build_model(scene, collection, alt_collection):
    yellow = solid_mat("SN_Crimp_Yellow", (235, 181, 52), rough=0.28, coat=0.30)
    orange = solid_mat("SN_Limb_Orange", (226, 158, 55), rough=0.24, coat=0.42)
    eye_black = solid_mat("SN_Eye_Black", (7, 7, 8), rough=0.05, coat=0.55, coat_rough=0.03)
    glint_white = solid_mat("SN_Glint_White", (255, 255, 255), rough=0.08, coat=0.2)
    brow_brown = solid_mat("SN_Brow_Brown", (55, 28, 13), rough=0.22, coat=0.25)
    mouth_dark = solid_mat("SN_Mouth_Dark", (52, 25, 14), rough=0.35, coat=0.1)
    tongue_pink = solid_mat("SN_Tongue_Pink", (226, 74, 84), rough=0.30, coat=0.2)
    tooth_white = solid_mat("SN_Tooth_White", (250, 246, 235), rough=0.14, coat=0.3)

    front_mat = tex_mat("SN_Packet_Front", "speedy_noodles_front.png",
                        "speedy_noodles_roughness.png", "speedy_noodles_bump.png")
    back_mat = tex_mat("SN_Packet_Back", "speedy_noodles_back.png",
                       "speedy_noodles_roughness.png", "speedy_noodles_bump.png")
    cured_mat = tex_mat("SN_Packet_Cured", "speedy_noodles_cured.png",
                        "speedy_noodles_roughness.png", "speedy_noodles_bump.png")

    model = []
    primary = []
    alts = []

    # ---------------- packet body
    body = Part("Body", (0, 0, Z0))
    nu, nv = 30, 16
    body.surface(front_mat, lambda u, v: point(u, v, -1), nu, nv, uv=True)
    body.surface(back_mat, lambda u, v: point_back(u, v), nu, nv, uv=True)
    # thin side seals
    body.surface(yellow, lambda u, s: point(u, 1, -1).lerp(point(u, 1, 1), s), nu, 2)
    body.surface(yellow, lambda u, s: point(u, 0, 1).lerp(point(u, 0, -1), s), nu, 2)
    body.surface(yellow, lambda v, s: point(0, v, -1).lerp(point(0, v, 1), s), nv, 2)
    body.surface(yellow, lambda v, s: point(1, v, 1).lerp(point(1, v, -1), s), nv, 2)
    # zig-zag crimp fins on both ends
    teeth = 18
    for side in (-1, 1):
        inner = side * (W / 2 - 0.008)
        outline = [(inner, Z0)]
        for i in range(teeth * 2 + 1):
            z = Z0 + H * i / (teeth * 2)
            off = RIM + (0.010 if i % 2 else 0.0)
            outline.append((side * (W / 2 + off), z))
        outline.append((inner, Z1))
        body.slab(yellow, outline, 0.024)
    body_obj = body.build(collection, sharp_angle=55.0)
    # soften the front/side fold a little
    bev = body_obj.modifiers.new("EdgeBevel", 'BEVEL')
    bev.width = 0.006
    bev.segments = 2
    bev.limit_method = 'ANGLE'
    bev.angle_limit = math.radians(55)
    bpy.context.view_layer.objects.active = body_obj
    body_obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier=bev.name)
    body_obj.select_set(False)
    model.append(body_obj); primary.append(body_obj)

    # optional green cured front (hidden by the game's enemy.gd until cured)
    cured = Part("Cured", (0, 0, Z0))
    cured.surface(cured_mat, lambda u, v: point(u, v, -1, extra=0.004), nu, nv, uv=True)
    cured_obj = cured.build(collection, sharp_angle=55.0)
    cured_obj.hide_set(True); cured_obj.hide_viewport = True; cured_obj.hide_render = True
    model.append(cured_obj); primary.append(cured_obj)

    # ---------------- arms
    for side, label in ((1, "L"), (-1, "R")):
        shoulder = Vector((side * 0.452, -0.004, 0.305))
        hand_c = Vector((side * 0.530, -0.040, 0.205))
        arm = Part(f"Hand{label}", shoulder)
        path = [shoulder,
                Vector((side * 0.492, -0.014, 0.292)),
                Vector((side * 0.526, -0.028, 0.257)),
                Vector((side * 0.538, -0.038, 0.228)),
                hand_c]
        arm.tube(orange, path, (0.041, 0.049), seg=10)
        arm.ball(orange, hand_c, (0.054, 0.051, 0.068), rot=(0, side * -10, 0), sub=3)
        # thumb lobe on the front/inside edge
        arm.ball(orange, (side * 0.505, -0.073, 0.228), (0.025, 0.028, 0.034),
                 rot=(0, side * -20, 0), sub=2)
        obj = arm.build(collection)
        model.append(obj); primary.append(obj)

    # ---------------- feet
    for side, label in ((1, "L"), (-1, "R")):
        x = side * 0.132
        pivot = Vector((x, 0.0, 0.105))
        foot = Part(f"Foot{label}", pivot)
        foot.tube(orange, [Vector((x, 0.0, 0.112)), Vector((x, -0.004, 0.068))],
                  (0.037, 0.040), seg=10)
        foot.ball(orange, (x, -0.030, 0.039), (0.060, 0.086, 0.039), sub=3)
        foot.ball(orange, (x, -0.078, 0.032), (0.041, 0.041, 0.032), sub=2)
        obj = foot.build(collection)
        model.append(obj); primary.append(obj)

    # ---------------- eyes
    for side, label in ((1, "L"), (-1, "R")):
        pos = Vector((side * EYE_X, front_y(side * EYE_X, EYE_Z) + 0.004, EYE_Z))
        eye = Part(f"Eye{label}", pos)
        eye.ball(eye_black, pos, (EYE_RX, EYE_RY, EYE_RZ), sub=3)
        glint = pos + Vector((0.0145, -EYE_RY * 0.83, 0.0155))
        eye.ball(glint_white, glint, (0.0074, 0.0040, 0.0066), sub=2)
        obj = eye.build(collection, sharp_angle=70.0)
        model.append(obj); primary.append(obj)

    # ---------------- brows (parent empty + two independent brows)
    brows_empty = bpy.data.objects.new("Brows", None)
    brows_empty.empty_display_type = 'PLAIN_AXES'
    brows_empty.empty_display_size = 0.12
    brows_empty.location = (0.0, -0.146, BROW_Z)
    collection.objects.link(brows_empty)
    model.append(brows_empty); primary.append(brows_empty)
    for side, label in ((1, "L"), (-1, "R")):
        center = Vector((side * BROW_X, -0.146, BROW_Z))
        brow = Part(f"Brow{label}", (0, 0, 0))
        brow.ball(brow_brown, (0, 0, 0), BROW_SIZE, sub=3)
        obj = brow.build(collection, sharp_angle=70.0)
        obj.parent = brows_empty
        obj.matrix_parent_inverse = Matrix.Identity(4)
        obj.location = center - brows_empty.location
        obj.rotation_euler = (0.0, -side * BROW_ANGLE, 0.0)
        model.append(obj); primary.append(obj)

    # ---------------- smile + fang
    mouth_center = Vector((0.0, front_y(0.0, MOUTH_Z) - 0.001, MOUTH_Z))
    smile = Part("Smile", mouth_center)
    pts = []
    for i in range(13):
        x = -0.046 + 0.096 * i / 12
        n = (x + 0.001) / 0.050
        z = 0.299 - 0.022 * max(0.0, 1.0 - n * n)
        pts.append(Vector((x, front_y(x, z) - 0.0015, z)))
    smile.tube(mouth_dark, pts, 0.0078, seg=10)
    # one little fang hanging from the smile (character's left side / +X)
    fx, fz_top, fz_bot = 0.036, 0.291, 0.268
    fy = front_y(fx, fz_top) - 0.004
    smile.cone(tooth_white, (fx, fy, (fz_top + fz_bot) / 2), 0.0018, 0.0105, fz_top - fz_bot, seg=12)
    smile.ball(tooth_white, (fx, fy, fz_top), (0.0115, 0.0075, 0.0050), sub=2)
    smile_obj = smile.build(collection, sharp_angle=65.0)
    model.append(smile_obj); primary.append(smile_obj)

    # ---------------- hidden alternate expressions
    # happy closed eyes: ∩ arcs
    for side, label in ((1, "L"), (-1, "R")):
        cx = side * EYE_X
        cy = front_y(cx, EYE_Z) - 0.002
        happy = Part(f"Happy{label}", (cx, cy, EYE_Z))
        pts = []
        for i in range(9):
            t = -1 + 2 * i / 8
            x = cx + t * 0.033
            z = EYE_Z - 0.014 + 0.024 * (1 - t * t)
            pts.append(Vector((x, front_y(x, z) - 0.003, z)))
        happy.tube(eye_black, pts, 0.0075, seg=8)
        obj = happy.build(alt_collection)
        obj.hide_set(True); obj.hide_viewport = True; obj.hide_render = True
        model.append(obj); alts.append(obj)

    # hurt squeezed eyes: > <
    for side, label in ((1, "L"), (-1, "R")):
        cx = side * EYE_X
        cy = front_y(cx, EYE_Z) - 0.002
        hurt = Part(f"Hurt{label}", (cx, cy, EYE_Z))
        inner = -side * 0.024   # points toward the nose
        for zs in (-1, 1):
            pts = []
            for i in range(5):
                t = i / 4
                x = cx + (inner - inner) * 0 + (inner * (2 * t - 1)) * (1 if zs else 1)
                # draw two lines from the outer corners to the inner centre
                ox = -inner  # outer corner offset
                x = cx + (inner + (ox - inner) * t) * 1.0
                z = EYE_Z + zs * 0.022 * (1 - t)
                # keep the two strokes symmetric: outer at t=0, inner tip at t=1
                pts.append(Vector((cx + (-inner) * (1 - t) + inner * t,
                                   front_y(x, z) - 0.003, z)))
            hurt.tube(eye_black, pts, 0.0072, seg=8)
        obj = hurt.build(alt_collection)
        obj.hide_set(True); obj.hide_viewport = True; obj.hide_render = True
        model.append(obj); alts.append(obj)

    # open mouth (shouting / hurt)
    open_center = Vector((0.0, front_y(0.0, MOUTH_Z) - 0.004, MOUTH_Z))
    mouth_open = Part("MouthOpen", open_center)
    mouth_open.ball(mouth_dark, open_center, (0.056, 0.018, 0.033), sub=3)
    mouth_open.ball(tongue_pink, open_center + Vector((0.0, -0.011, -0.014)),
                    (0.033, 0.010, 0.016), sub=2)
    mouth_open.ball(tooth_white, open_center + Vector((0.022, -0.014, 0.020)),
                    (0.011, 0.007, 0.012), sub=2)
    mouth_open_obj = mouth_open.build(alt_collection, sharp_angle=65.0)
    mouth_open_obj.hide_set(True); mouth_open_obj.hide_viewport = True; mouth_open_obj.hide_render = True
    model.append(mouth_open_obj); alts.append(mouth_open_obj)

    return {"model": model, "primary": primary, "alts": alts,
            "cured": cured_obj, "brows": brows_empty}


# ---------------------------------------------------------------- studio
def make_studio(scene):
    studio = bpy.data.collections.new("Studio")
    scene.collection.children.link(studio)
    floor_mat = solid_mat("StudioFloorMat", (226, 228, 233), rough=0.88, coat=0.0)
    mesh = bpy.data.meshes.new("StudioFloor")
    s = 7.0
    mesh.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [[0, 1, 2, 3]])
    mesh.materials.append(floor_mat)
    floor = bpy.data.objects.new("StudioFloor", mesh)
    studio.objects.link(floor)

    def area(name, loc, rot, energy, size, color):
        data = bpy.data.lights.new(name, type='AREA')
        data.energy, data.size, data.color = energy, size, color
        data.shape = 'SQUARE'
        obj = bpy.data.objects.new(name, data)
        obj.location, obj.rotation_euler = loc, rot
        studio.objects.link(obj)
        return obj

    area("KeyLight", (-1.8, -2.4, 2.5), (0.87, 0.0, -0.63), 145.0, 2.0, (1.0, 0.99, 0.95))
    area("FillLight", (2.2, -1.8, 1.5), (1.13, 0.0, 0.84), 40.0, 2.8, (0.92, 0.97, 1.0))
    area("RimLight", (0.3, 2.4, 2.2), (2.18, 0.0, 3.0), 95.0, 1.8, (1.0, 0.98, 0.93))

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.lens = 62
    cam = bpy.data.objects.new("StudioCam", cam_data)
    cam.location = (-1.18, -2.45, 0.80)
    target = Vector((0.0, 0.0, 0.28))
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    studio.objects.link(cam)
    scene.camera = cam

    world = bpy.data.worlds.new("StudioWorld")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.78, 0.80, 0.82, 1.0)
    bg.inputs["Strength"].default_value = 0.65
    scene.world = world

    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 1024
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Punchy'
    return studio, cam


# ---------------------------------------------------------------- export
def export_glb(path, objects):
    bpy.ops.object.select_all(action='DESELECT')
    hidden_state = []
    for obj in objects:
        hidden_state.append((obj, obj.hide_get(), obj.hide_viewport, obj.hide_render))
        obj.hide_set(False)
        obj.hide_viewport = False
        obj.hide_render = False
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True,
                              export_apply=True, export_animations=False)
    for obj, h1, h2, h3 in hidden_state:
        obj.hide_set(h1); obj.hide_viewport = h2; obj.hide_render = h3
    bpy.ops.object.select_all(action='DESELECT')


# ---------------------------------------------------------------- main
def main():
    # fresh scene
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    scene = bpy.context.scene
    scene.name = "SpeedyNoodles"

    main_col = bpy.data.collections.new("SpeedyNoodles")
    alt_col = bpy.data.collections.new("Expressions_Alt")
    scene.collection.children.link(main_col)
    scene.collection.children.link(alt_col)

    data = build_model(scene, main_col, alt_col)
    # keep the hidden alternates in the second collection
    for obj in data["alts"]:
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        alt_col.objects.link(obj)

    studio, cam = make_studio(scene)

    # save master .blend (with studio)
    blend_path = ART_DIR / "speedy_noodles.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    # export models
    # 1. detailed full model (all expressions, like enemy_vanela_gathiya.glb)
    export_glb(MODEL_DIR / "enemy_speedy_noodles.glb", data["model"])
    # 2. game model with all expressions (ready for a gathiya-style face script)
    export_glb(MODEL_DIR / "enemy_speedy_noodles_game.glb", data["model"])
    # 3. primary-only model replacing the old enemy_noodles.glb (works with enemy.gd)
    #    Cured is included so the game's cure swap still works; enemy.gd hides it
    #    in _ready() and shows it once the enemy is cured.
    export_glb(MODEL_DIR / "enemy_noodles.glb", data["primary"])

    # preview render
    scene.render.filepath = str(ART_DIR / "speedy_noodles_preview.png")
    try:
        bpy.ops.render.render(write_still=True)
    except Exception as ex:  # noqa: BLE001
        print("Preview render failed:", ex)

    print("Speedy Noodles built:", blend_path)
    print("objects:", [o.name for o in data["model"]])


if __name__ == "__main__":
    main()
