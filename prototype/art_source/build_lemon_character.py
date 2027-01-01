"""Builds the textured Lemon Hero: lemon skin, glasses, backpack, wrist scanner.

    blender -b --factory-startup -P build_lemon_character.py

Writes assets/models/lemon_hero_character.glb (detailed),
lemon_hero_character_game.glb (under 5,000 triangles) and
art_source/lemon_character.blend. Faces -Y, feet on Z=0, 1.2 m tall.
"""
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "assets/models"

LOD = 1.0        # mesh resolution
TEXSCALE = 1.0   # texture resolution


def n(count, least=4):
    return max(least, round(count * LOD))


# ------------------------------------------------------------------ noise
def _hash(ix, iy, iz, seed):
    h = (ix * 374761393 + iy * 668265263 + iz * 1442695041 + seed * 69069) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF).astype(np.float32) / 65535.0


def noise(p, cell, seed=0):
    """Smooth 3D value noise, 0..1. Sampled in space, so there are no seams."""
    q = p / cell
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = ((f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1])
                     * (f[:, 2] if dz else 1 - f[:, 2]))
                out = out + w * _hash(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed)
    return out


def dots(p, cell, seed=0):
    """Distance (in cells) to the nearest scattered point: used for skin pores."""
    q = p / cell
    i = np.floor(q).astype(np.int64)
    best = np.full(len(p), 9.0, np.float32)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = i + (dx, dy, dz)
                d = 0
                for axis in range(3):
                    at = c[:, axis] + 0.15 + 0.7 * _hash(c[:, 0], c[:, 1], c[:, 2], seed + axis)
                    d = d + (q[:, axis] - at) ** 2
                best = np.minimum(best, d)
    return np.sqrt(best)


def mix(a, b, t):
    return a + (np.asarray(b, np.float32) - a) * np.clip(t, 0, 1)[:, None]


def flat(count, rgb):
    return np.tile(np.asarray(rgb, np.float32), (count, 1))


# ------------------------------------------------------------------ surfaces
# Each returns (sRGB colour, height in metres, roughness) for points in space.
CHEEKS = []


def skin_height(p):
    big = np.exp(-(dots(p, 0.021, 1) / 0.27) ** 2)
    small = np.exp(-(dots(p, 0.009, 5) / 0.3) ** 2)
    return -0.0015 * big - 0.00055 * small + 0.0022 * noise(p, 0.055, 9), big, small


def skin(p, uv):
    height, big, small = skin_height(p)
    c = flat(len(p), (250, 198, 14))
    c = mix(c, (255, 216, 38), (noise(p, 0.16, 2) - 0.35) * 2)
    c = mix(c, (242, 178, 6), (noise(p, 0.09, 3) - 0.55) * 2)
    c = mix(c, (222, 160, 4), big * 0.55 + small * 0.25)
    c = mix(c, (255, 226, 70), (noise(p, 0.012, 4) - 0.7) * 1.6)
    # A faint green blush at the two ends, as on a real lemon.
    c = mix(c, (205, 196, 30), np.clip((p[:, 2] - 0.9) / 0.09, 0, 1) * 0.6)
    for cheek in CHEEKS:
        d = ((p[:, 0] - cheek[0]) / 0.06) ** 2 + ((p[:, 2] - cheek[2]) / 0.04) ** 2
        d += ((p[:, 1] - cheek[1]) / 0.08) ** 2
        c = mix(c, (246, 112, 52), np.exp(-d ** 1.3) * 0.8)
    return c, height, 0.40 + 0.18 * big + 0.08 * noise(p, 0.03, 7)


def canvas(colour, dark):
    def shade(p, uv):
        weave = (np.sin(p[:, 0] * 900) * np.sin(p[:, 2] * 900)
                 + np.sin(p[:, 1] * 900) * np.sin(p[:, 2] * 900))
        wear = noise(p, 0.07, 11)
        c = mix(flat(len(p), colour), dark, (wear - 0.4) * 1.8)
        c = c * (0.93 + 0.14 * noise(p, 0.006, 12))[:, None]
        return c, 0.00045 * weave + 0.004 * noise(p, 0.06, 13), np.full(len(p), 0.85)
    return shade


def leather(colour, dark):
    def shade(p, uv):
        grain = dots(p, 0.012, 21)
        c = mix(flat(len(p), colour), dark, (noise(p, 0.05, 22) - 0.4) * 2.2)
        c = mix(c, dark, np.exp(-(grain / 0.25) ** 2) * 0.35)
        return c, 0.0011 * np.minimum(grain, 0.8), 0.52 + 0.2 * noise(p, 0.04, 23)
    return shade


def leaf_skin(p, uv):
    s, t = uv[:, 0] * 2 - 1, uv[:, 1]
    mid = np.exp(-(s / 0.035) ** 2)
    wave = (t * 7.0 - np.abs(s) * 2.6) % 1.0
    side = np.exp(-((wave - 0.5) / 0.055) ** 2) * (1 - np.abs(s)) * (t < 0.93)
    veins = np.clip(mid + side * 0.8, 0, 1)
    c = mix(flat(len(p), (62, 128, 28)), (96, 160, 36), (noise(p, 0.06, 31) - 0.3) * 1.6)
    c = mix(c, (158, 192, 70), veins)
    height = 0.0016 * veins + 0.0007 * noise(p, 0.009, 32)
    return c, height, np.full(len(p), 0.45)


def screen(p, uv):
    x, y = uv[:, 0] * 2 - 1, uv[:, 1] * 2 - 1
    r = np.sqrt(x * x + y * y)
    c = flat(len(p), (8, 40, 30))
    rings = np.exp(-((r - 0.38) / 0.045) ** 2) + np.exp(-((r - 0.78) / 0.045) ** 2)
    cross = np.exp(-(x / 0.035) ** 2) + np.exp(-(y / 0.035) ** 2)
    c = mix(c, (50, 190, 100), rings + cross * (r < 0.85))
    sweep = (np.arctan2(y, x) % math.tau) / math.tau
    c = mix(c, (110, 255, 150), np.clip((sweep - 0.75) * 3, 0, 1) * (r < 0.78) * 0.8)
    for bx, by in ((0.35, 0.42), (-0.45, -0.2)):
        c = mix(c, (235, 255, 210), np.exp(-(((x - bx) ** 2 + (y - by) ** 2) / 0.012)))
    return c, np.zeros(len(p)), np.full(len(p), 0.15)


# ------------------------------------------------------------------ meshes
def new_object(name, verts, faces, uvs=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    if uvs:
        layer = mesh.uv_layers.new(name="UVMap")
        for poly, face_uv in zip(mesh.polygons, uvs):
            for loop, uv in zip(poly.loop_indices, face_uv):
                layer.data[loop].uv = uv
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def select(objects, active=None):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active or objects[0]


def join(objects, name):
    select(objects)
    if len(objects) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = obj.data.name = name
    return obj


def apply(obj, kind, **settings):
    mod = obj.modifiers.new(kind, kind)
    for key, value in settings.items():
        setattr(mod, key, value)
    select([obj])
    bpy.ops.object.modifier_apply(modifier=mod.name)


def unwrap(obj):
    select([obj])
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.008)
    bpy.ops.object.mode_set(mode="OBJECT")


def frame(direction):
    d = Vector(direction).normalized()
    side = d.orthogonal().normalized()
    return d, side, d.cross(side)


def ellipsoid(name, centre, size, rot=None, seg=24, rings=16):
    seg, rings = n(seg, 6), n(rings, 4)
    rot = rot or Matrix.Identity(3)
    centre = Vector(centre)
    verts = [centre + rot @ Vector((0, 0, size[2]))]
    for j in range(1, rings):
        t = math.pi * j / rings
        for i in range(seg):
            a = math.tau * i / seg
            verts.append(centre + rot @ Vector((size[0] * math.sin(t) * math.cos(a),
                                                size[1] * math.sin(t) * math.sin(a), size[2] * math.cos(t))))
    verts.append(centre - rot @ Vector((0, 0, size[2])))
    faces = [[0, 1 + i, 1 + (i + 1) % seg] for i in range(seg)]
    for j in range(rings - 2):
        for i in range(seg):
            a, b = 1 + j * seg + i, 1 + j * seg + (i + 1) % seg
            faces.append([a, a + seg, b + seg, b])
    last, base = len(verts) - 1, 1 + (rings - 2) * seg
    faces += [[base + i, last, base + (i + 1) % seg] for i in range(seg)]
    return new_object(name, verts, faces)


def spline(points, steps):
    """Catmull-Rom through the control points."""
    p = [Vector(v) for v in points]
    p = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]
    out = []
    for i in range(1, len(p) - 2):
        for k in range(steps):
            t = k / steps
            a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                              + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(p[-2])
    return out


def tube(name, points, radius, seg=12, steps=8, closed=False):
    seg = n(seg, 4)
    if closed:
        pts = [Vector(v) for v in points]
    else:
        pts = spline(points, n(steps, 2))
    r0, r1 = (radius, radius) if isinstance(radius, (int, float)) else radius
    count, verts, faces, side = len(pts), [], [], None
    for i, p in enumerate(pts):
        before = pts[(i - 1) % count if closed else max(i - 1, 0)]
        after = pts[(i + 1) % count if closed else min(i + 1, count - 1)]
        d = (after - before).normalized()
        if side is None:
            side = d.orthogonal().normalized()
        side = (side - d * side.dot(d)).normalized()
        up = d.cross(side)
        r = r0 + (r1 - r0) * i / max(count - 1, 1)
        verts += [p + (side * math.cos(a) + up * math.sin(a)) * r for a in (math.tau * k / seg for k in range(seg))]
    for i in range(count if closed else count - 1):
        j = (i + 1) % count
        for k in range(seg):
            a, b, c, d = i * seg + k, i * seg + (k + 1) % seg, j * seg + (k + 1) % seg, j * seg + k
            faces.append([a, b, c, d])
    if not closed:
        faces += [list(range(seg - 1, -1, -1)), list(range((count - 1) * seg, count * seg))]
    return new_object(name, verts, faces)


def rounded_box(name, centre, size, radius, rot=None, cuts=3):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2)
    rot = rot or Matrix.Identity(3)
    half = Vector(size)
    bmesh.ops.scale(bm, vec=half, verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.verts) + list(bm.edges), offset=radius, segments=n(cuts + 1, 2),
                    affect="EDGES", profile=0.5, clamp_overlap=True)
    bm.verts.index_update()
    verts = [Vector(centre) + rot @ v.co for v in bm.verts]
    faces = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    obj = new_object(name, verts, faces)
    obj.data.set_sharp_from_angle(angle=math.radians(50))
    return obj


# ------------------------------------------------------------------ the lemon
MID, HALF, WIDE, DEEP = 0.585, 0.40, 0.325, 0.30


def profile(t):
    """Height and half-width at angle t (0 = top, pi = bottom)."""
    c, s = math.cos(t), math.sin(t)
    z = MID + HALF * c + 0.035 * math.exp(-(t / 0.2) ** 2) - 0.022 * math.exp(-((math.pi - t) / 0.22) ** 2)
    return z, WIDE * max(s, 0) ** 0.9 * (1 - 0.07 * c)


def surface(z, phi):
    """Point and normal on the skin; phi 0 is the front, +pi/2 is +X."""
    low, high = 0.0, math.pi
    for _ in range(40):
        t = (low + high) / 2
        low, high = (t, high) if profile(t)[0] > z else (low, t)

    def at(t, a):
        h, r = profile(t)
        return Vector((r * math.sin(a), -r * math.cos(a) * DEEP / WIDE, h))

    e = 1e-4
    normal = (at(t, phi + e) - at(t, phi - e)).cross(at(t - e, phi) - at(t + e, phi)).normalized()
    p = at(t, phi)
    if normal.dot(p - Vector((0, 0, MID))) < 0:
        normal.negate()
    return p, normal


def front(x, z, lift=0.0):
    _, r = profile(math.acos(max(-1, min(1, (z - MID) / HALF))))
    p, normal = surface(z, math.asin(max(-1, min(1, x / r))))
    return p + normal * lift


def lemon():
    seg, rings = n(96, 28), n(64, 20)
    verts = [Vector((0, 0, profile(0)[0]))]
    for j in range(1, rings):
        z, r = profile(math.pi * j / rings)
        for i in range(seg):
            phi = -math.pi + math.tau * i / seg
            verts.append(Vector((r * math.sin(phi), -r * math.cos(phi) * DEEP / WIDE, z)))
    verts.append(Vector((0, 0, profile(math.pi)[0])))
    faces, uvs = [], []
    v = lambda j: 1 - j / rings
    for i in range(seg):
        a, b = 1 + i, 1 + (i + 1) % seg
        faces.append([0, a, b])
        uvs.append([((i + 0.5) / seg, 1), (i / seg, v(1)), ((i + 1) / seg, v(1))])
        for j in range(1, rings - 1):
            a, b = 1 + (j - 1) * seg + i, 1 + (j - 1) * seg + (i + 1) % seg
            faces.append([a, a + seg, b + seg, b])
            uvs.append([(i / seg, v(j)), (i / seg, v(j + 1)), ((i + 1) / seg, v(j + 1)), ((i + 1) / seg, v(j))])
        base, last = 1 + (rings - 2) * seg, len(verts) - 1
        faces.append([base + i, last, base + (i + 1) % seg])
        uvs.append([(i / seg, v(rings - 1)), ((i + 0.5) / seg, 0), ((i + 1) / seg, v(rings - 1))])
    return new_object("lemon", verts, faces, uvs)


def fused(name, pieces, triangles):
    """Melts overlapping shapes into one smooth, rounded limb."""
    obj = join(pieces, name)
    apply(obj, "REMESH", mode="VOXEL", voxel_size=0.007, use_smooth_shade=True)
    apply(obj, "SMOOTH", factor=0.6, iterations=8)
    obj.data.calc_loop_triangles()
    have = len(obj.data.loop_triangles)
    apply(obj, "DECIMATE", ratio=min(1.0, triangles / have))
    for poly in obj.data.polygons:
        poly.use_smooth = True
    unwrap(obj)
    return obj


def arm(name, path, thumb_side):
    end, before = Vector(path[-1]), Vector(path[-2])
    d, _, _ = frame(end - before)
    rot = d.to_track_quat("-Z", "Y").to_matrix()
    palm = end + d * 0.04
    pieces = [tube(name + "a", path, (0.046, 0.036), seg=16),
              ellipsoid(name + "p", palm, (0.05, 0.043, 0.064), rot),
              tube(name + "t", [palm - d * 0.02, palm + Vector((thumb_side * 0.045, -0.035, 0)),
                                palm + Vector((thumb_side * 0.055, -0.05, -0.035))], (0.027, 0.021)),
              ellipsoid(name + "tip", palm + Vector((thumb_side * 0.055, -0.05, -0.035)), (0.021,) * 3)]
    return fused(name, pieces, 2600 if LOD == 1 else 190)


def leg(name, side):
    x = side * 0.115
    pieces = [tube(name + "l", [(x, 0, 0.27), (x + side * 0.012, -0.005, 0.15), (x + side * 0.018, -0.008, 0.05)],
                   (0.05, 0.041), seg=16),
              ellipsoid(name + "f", (x + side * 0.03, -0.04, 0.043), (0.065, 0.098, 0.043),
                        Matrix.Rotation(side * 0.25, 3, "Z"))]
    obj = fused(name, pieces, 2200 if LOD == 1 else 150)
    for vertex in obj.data.vertices:  # flat sole on the ground
        vertex.co.z = max(vertex.co.z, 0.0)
    return obj


def leaf(base, tip, width, facing):
    base, tip = Vector(base), Vector(tip)
    along = (tip - base).normalized()
    side = along.cross(Vector(facing)).normalized()
    normal = side.cross(along).normalized()
    if normal.dot(Vector(facing)) < 0:
        normal, side = -normal, -side
    nu, nv = n(16, 6), n(28, 8)
    length = (tip - base).length
    verts, faces, uvs = [], [], []
    for layer in (1, -1):
        start = len(verts)
        for j in range(nv + 1):
            t = j / nv
            w = width * max(math.sin(math.pi * t ** 0.85), 0) ** 0.8 * (1 - 0.25 * t) + 0.004
            for i in range(nu + 1):
                s = i / nu * 2 - 1
                bend = 0.22 * width * s * s - 0.10 * length * math.sin(math.pi * t)
                p = base + along * (t * length) + side * (s * w) + normal * (bend + layer * 0.004 * (1 - s * s))
                verts.append(p)
        for j in range(nv):
            for i in range(nu):
                a = start + j * (nu + 1) + i
                f = [a, a + 1, a + nu + 2, a + nu + 1]
                uv = [(i / nu, j / nv), ((i + 1) / nu, j / nv), ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv)]
                if layer < 0:
                    f, uv = f[::-1], uv[::-1]
                faces.append(f)
                uvs.append(uv)
    obj = new_object("leaf", verts, faces, uvs)
    # Make sure the first layer's faces point outwards.
    if obj.data.polygons[(nv // 2) * nu + nu // 2].normal.dot(normal) < 0:
        obj.data.flip_normals()
    return obj


# ------------------------------------------------------------------ texturing
def to_srgb_image(name, rgb, size, colour=True):
    img = bpy.data.images.new(name, size, size, alpha=True)
    img.colorspace_settings.name = "sRGB" if colour else "Non-Color"
    rgba = np.ones((size, size, 4), np.float32)
    rgba[..., :3] = rgb
    img.pixels.foreach_set(rgba.ravel())
    img.file_format = "PNG"
    img.pack()
    return img


def textured(obj, name, shader, size, bump=1.0, glow=0.0, coat=0.0):
    """Paints colour, normal and roughness maps for obj by sampling shader in 3D."""
    size = max(64, int(size * TEXSCALE))
    mesh = obj.data
    mesh.calc_loop_triangles()
    co = np.array([v.co for v in mesh.vertices], np.float64)
    loop_uv = np.array([d.uv for d in mesh.uv_layers.active.data], np.float64)
    pos = np.zeros((size, size, 3))
    uvs = np.zeros((size, size, 2))
    tan = np.zeros((size, size, 3))
    bit = np.zeros((size, size, 3))
    done = np.zeros((size, size), bool)
    for tri in mesh.loop_triangles:
        p = co[list(tri.vertices)]
        uv = loop_uv[list(tri.loops)]
        q = uv * size - 0.5
        e1, e2 = q[1] - q[0], q[2] - q[0]
        det = e1[0] * e2[1] - e1[1] * e2[0]
        if abs(det) < 1e-9:
            continue
        lo = np.clip(np.floor(q.min(0)).astype(int), 0, size - 1)
        hi = np.clip(np.ceil(q.max(0)).astype(int) + 1, 0, size)
        xs, ys = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1]))
        dx, dy = xs - q[0, 0], ys - q[0, 1]
        b = (dx * e2[1] - dy * e2[0]) / det
        c = (dy * e1[0] - dx * e1[1]) / det
        inside = (b >= -0.02) & (c >= -0.02) & (b + c <= 1.02)
        if not inside.any():
            continue
        xs, ys, b, c = xs[inside], ys[inside], b[inside], c[inside]
        d1, d2 = p[1] - p[0], p[2] - p[0]
        f1, f2 = uv[1] - uv[0], uv[2] - uv[0]
        r = 1.0 / (f1[0] * f2[1] - f1[1] * f2[0])
        t = (d1 * f2[1] - d2 * f1[1]) * r
        s = (d2 * f1[0] - d1 * f2[0]) * r
        pos[ys, xs] = p[0] + np.outer(b, d1) + np.outer(c, d2)
        uvs[ys, xs] = uv[0] + np.outer(b, f1) + np.outer(c, f2)
        tan[ys, xs] = t / (np.linalg.norm(t) + 1e-12)
        bit[ys, xs] = s / (np.linalg.norm(s) + 1e-12)
        done[ys, xs] = True

    p, uv, t, s = pos[done], uvs[done], tan[done], bit[done]
    albedo, nrm, rough = np.zeros((len(p), 3)), np.zeros((len(p), 3)), np.zeros(len(p))
    eps = 0.0012
    for i in range(0, len(p), 300_000):
        cut = slice(i, i + 300_000)
        c, h, r = shader(p[cut], uv[cut])
        hu = shader(p[cut] + t[cut] * eps, uv[cut] + (eps, 0))[1]
        hv = shader(p[cut] + s[cut] * eps, uv[cut] + (0, eps))[1]
        v = np.stack([-(hu - h) / eps * bump, -(hv - h) / eps * bump, np.ones(len(h))], 1)
        v /= np.linalg.norm(v, axis=1)[:, None]
        albedo[cut], nrm[cut], rough[cut] = c / 255, v * 0.5 + 0.5, r

    layers = []
    for values in (albedo, nrm, np.stack([np.ones_like(rough), rough, np.zeros_like(rough)], 1)):
        img = np.zeros((size, size, 3), np.float32)
        img[done] = values
        layers.append(img)
    filled = done.copy()
    for _ in range(8):  # bleed past the UV edges so no seams show
        for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
            take = ~filled & np.roll(filled, step, axis)
            for img in layers:
                img[take] = np.roll(img, step, axis)[take]
            filled |= take

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    bsdf = nodes["Principled BSDF"]
    images = []
    for suffix, data, colour in zip(("colour", "normal", "rough"), layers, (True, False, False)):
        node = nodes.new("ShaderNodeTexImage")
        node.image = to_srgb_image(f"{name}_{suffix}", data, size, colour)
        images.append(node)
    link(images[0].outputs["Color"], bsdf.inputs["Base Color"])
    normal_map = nodes.new("ShaderNodeNormalMap")
    link(images[1].outputs["Color"], normal_map.inputs["Color"])
    link(normal_map.outputs["Normal"], bsdf.inputs["Normal"])
    split = nodes.new("ShaderNodeSeparateColor")
    link(images[2].outputs["Color"], split.inputs["Color"])
    link(split.outputs["Green"], bsdf.inputs["Roughness"])
    if glow:
        link(images[0].outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = glow
    bsdf.inputs["Coat Weight"].default_value = coat
    mesh.materials.clear()
    mesh.materials.append(mat)
    return obj


def plain(obj, hex_colour, rough=0.4, metal=0.0, alpha=1.0, glow=0.0):
    name = f"{hex_colour}_{int(rough * 100)}_{int(metal * 100)}_{int(alpha * 100)}"
    mat = bpy.data.materials.get(name)
    if not mat:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        rgb = [int(hex_colour[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        rgb = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb]
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*rgb, 1)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        if glow:
            bsdf.inputs["Emission Color"].default_value = (*rgb, 1)
            bsdf.inputs["Emission Strength"].default_value = glow
        if alpha < 1:
            bsdf.inputs["Alpha"].default_value = alpha
            mat.surface_render_method = "BLENDED"
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj


# ------------------------------------------------------------------ details
def face():
    parts = []
    for side in (-1, 1):
        x = side * 0.128
        p, normal = surface(0.635, math.asin(x / 0.30))
        q = normal.to_track_quat("-Y", "Z").to_matrix()
        parts.append(plain(ellipsoid("eye", p + normal * 0.002, (0.034, 0.018, 0.043), q), "120804", 0.14))
        parts.append(plain(ellipsoid("glint", p + normal * 0.019 + Vector((-0.011, 0, 0.016)),
                                     (0.0105, 0.005, 0.0115), q, 10, 8), "ffffff", 0.2, glow=0.6))
        parts.append(plain(ellipsoid("glint2", p + normal * 0.019 + Vector((0.011, 0, -0.015)),
                                     (0.005, 0.003, 0.005), q, 8, 6), "ffffff", 0.2, glow=0.6))
    smile = [front(x, z, 0.003) for x, z in ((-0.058, 0.53), (-0.03, 0.507), (0, 0.499), (0.03, 0.507),
                                             (0.058, 0.53))]
    parts.append(plain(tube("smile", smile, 0.0085, seg=8, steps=6), "4a1c0a", 0.45))
    return parts


def glasses():
    parts, radius, depth = [], 0.108, {}
    for side in (-1, 1):
        x, z = side * 0.132, 0.635
        yaw = Matrix.Rotation(side * 0.22, 3, "Z")
        centre = Vector((x, 0, z))
        ring = [Vector((math.cos(a) * radius, 0, math.sin(a) * radius))
                for a in (math.tau * k / n(48, 20) for k in range(n(48, 20)))]
        # Push the frame forward until the whole rim clears the skin.
        y = min(front(max(-0.29, min(0.29, x + (yaw @ v).x)), z + v.z).y - (yaw @ v).y for v in ring) - 0.012
        centre.y = depth[side] = y
        parts.append(plain(tube("rim", [centre + yaw @ v for v in ring], 0.0115, seg=10, closed=True),
                           "2e170c", 0.22, 0.35))
        outer = centre + yaw @ Vector((side * radius, 0, 0.015))
        temple = [outer] + [surface(zz, side * math.radians(a))[0] + surface(zz, side * math.radians(a))[1] * 0.012
                            for a, zz in ((68, 0.655), (86, 0.66), (100, 0.645))]
        parts.append(plain(tube("temple", temple, 0.0085, seg=8), "2e170c", 0.22, 0.35))
    y = (depth[-1] + depth[1]) / 2 - 0.018
    inner = 0.132 - radius * math.cos(0.22)
    bridge = [(-inner, y + 0.012, 0.65), (0, y - 0.006, 0.668), (inner, y + 0.012, 0.65)]
    parts.append(plain(tube("bridge", bridge, 0.009, seg=8), "2e170c", 0.22, 0.35))
    return parts


def stem_and_leaves():
    stem = tube("stem", [(0, 0, 1.0), (0.004, 0, 1.06), (0.022, 0, 1.105), (0.052, 0, 1.13)], (0.030, 0.021), seg=14)
    unwrap(stem)
    textured(stem, "stem", lambda p, uv: (
        mix(flat(len(p), (92, 116, 34)), (130, 100, 40), (noise(p, 0.02, 41) - 0.4) * 2),
        0.002 * noise(p, 0.009, 42), np.full(len(p), 0.65)), 256)
    nub = plain(ellipsoid("nub", (0, 0, 1.017), (0.036, 0.034, 0.014)), "6f8a22", 0.6)
    big = leaf((0.004, 0, 1.075), (-0.255, -0.05, 1.19), 0.085, (0.05, -1, 0.75))
    textured(big, "leaf", leaf_skin, 1024)
    mid = tube("petiole", [(0.006, 0, 1.068), (-0.03, -0.008, 1.09)], 0.008, seg=6)
    plain(mid, "86a832", 0.5)
    return [stem, nub, big, mid]


def strap_path(side):
    return [(side * math.radians(a), z) for a, z in
            ((158, 0.74), (122, 0.765), (86, 0.735), (64, 0.63), (60, 0.50), (70, 0.39), (98, 0.335),
             (128, 0.345), (156, 0.38))]


def ribbon(name, side, half):
    """A flat strap hugging the skin along (angle, height) points."""
    keys = spline([(a, z, 0) for a, z in strap_path(side)], n(10, 2))
    mids = [surface(k.y, k.x) for k in keys]
    verts, faces = [], []
    for i, (p, normal) in enumerate(mids):
        along = (mids[min(i + 1, len(mids) - 1)][0] - mids[max(i - 1, 0)][0]).normalized()
        across = normal.cross(along).normalized()
        for s, lift in ((-1, 0.005), (1, 0.005), (1, 0.022), (-1, 0.022)):
            verts.append(p + across * (s * half) + normal * lift)
    for i in range(len(mids) - 1):
        for k in range(4):
            a, b = i * 4 + k, i * 4 + (k + 1) % 4
            faces.append([a, b, b + 4, a + 4])
    faces += [[3, 2, 1, 0], [len(verts) - 4 + k for k in range(4)]]
    obj = new_object(name, verts, faces)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.set_sharp_from_angle(angle=math.radians(45))
    return obj


def buckle(centre, normal, w, h):
    q = Vector(normal).to_track_quat("-Y", "Z").to_matrix()
    c = Vector(centre)
    corners = [c + q @ Vector((x * w, 0, z * h)) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    pts = []
    for i in range(4):
        pts += [corners[i].lerp(corners[(i + 1) % 4], t) for t in (0.08, 0.5, 0.92)]
    frame_obj = plain(tube("buckle", pts, 0.007, seg=8, closed=True), "c79a4a", 0.32, 0.85)
    pin = plain(tube("pin", [c + q @ Vector((0, -0.006, -h)), c + q @ Vector((0, -0.006, h * 0.8))], 0.005, seg=6,
                     steps=2), "c79a4a", 0.32, 0.85)
    return [frame_obj, pin]


def backpack():
    cloth, flap_cloth, roll_cloth, hide, metal = [], [], [], [], []
    cx, y = -0.045, 0.385
    cloth.append(rounded_box("bag", (cx, y, 0.50), (0.27, 0.125, 0.205), 0.085))
    for side in (-1, 1):
        x = cx + side * 0.335
        cloth.append(rounded_box("pocket", (x, y - 0.01, 0.43), (0.075, 0.095, 0.125), 0.048))
        flap_cloth.append(rounded_box("pflap", (x + side * 0.006, y - 0.01, 0.55), (0.082, 0.102, 0.034), 0.028))
        hide.append(rounded_box("ptab", (x + side * 0.086, y - 0.01, 0.52), (0.009, 0.022, 0.045), 0.007))
        metal += buckle((x + side * 0.1, y - 0.01, 0.505), (side, 0, 0), 0.022, 0.018)
    cloth.append(rounded_box("front", (cx, y + 0.135, 0.44), (0.18, 0.045, 0.11), 0.04))
    flap_cloth.append(rounded_box("flap", (cx, y + 0.035, 0.655), (0.285, 0.13, 0.06), 0.052))
    flap_cloth.append(rounded_box("fflap", (cx, y + 0.17, 0.535), (0.19, 0.022, 0.035), 0.018))
    for side in (-1, 1):
        x = cx + side * 0.14
        hide.append(tube("pack_strap", [(x, y - 0.06, 0.72), (x, y + 0.08, 0.725), (x, y + 0.17, 0.665),
                                        (x, y + 0.185, 0.56), (x, y + 0.19, 0.46)], 0.018, seg=8))
        metal += buckle((x, y + 0.215, 0.53), (0, 1, 0), 0.028, 0.026)
    # Rolled sleeping mat on top, with a spiral at each end.
    rz, ry, long = 0.785, y - 0.005, 0.39
    roll_cloth.append(tube("roll", [(cx - long, ry, rz), (cx, ry, rz), (cx + long, ry, rz)], 0.092, seg=28, steps=3))
    for side in (-1, 1):
        x = cx + side * (long + 0.004)
        spiral = [(x, ry + math.cos(a * math.tau) * (0.012 + a * 0.031), rz + math.sin(a * math.tau) * (0.012 + a * 0.031))
                  for a in (k / 10 for k in range(23))]
        roll_cloth.append(tube("spiral", spiral, 0.0085, seg=8, steps=3))
        bx = cx + side * 0.215
        loop = [(bx, ry + math.cos(a) * 0.097, rz + math.sin(a) * 0.097)
                for a in (math.tau * k / n(32, 12) for k in range(n(32, 12)))]
        hide.append(tube("roll_strap", loop, 0.017, seg=8, closed=True))
        metal += buckle((bx, ry - 0.005, rz + 0.115), (0, 0, 1), 0.027, 0.022)
    for side in (-1, 1):
        hide.append(ribbon("shoulder", side, 0.027))
        p, normal = surface(0.545, side * math.radians(59.5))
        metal += buckle(p + normal * 0.030, normal, 0.034, 0.028)
        top = surface(0.74, side * math.radians(158))
        hide.append(tube("lug", [top[0] + top[1] * 0.012, (side * 0.10, 0.31, 0.72), (side * 0.12 + cx, 0.36, 0.70)],
                         0.018, seg=8))

    groups = []
    for name, objs, shader, size in (("canvas", cloth, canvas((150, 103, 55), (112, 74, 38)), 1024),
                                     ("canvas_flap", flap_cloth, canvas((132, 88, 46), (98, 63, 32)), 512),
                                     ("mat_roll", roll_cloth, canvas((170, 128, 74), (128, 92, 52)), 512),
                                     ("leather", hide, leather((104, 61, 30), (62, 34, 16)), 1024)):
        obj = join(objs, name)
        unwrap(obj)
        textured(obj, name, shader, size)
        groups.append(obj)
    return groups + metal


def scanner(path):
    """Wrist band with a small radar screen, on the raised hand."""
    wrist, before = Vector(path[-1]), Vector(path[-2])
    d = (wrist - before).normalized()
    c = wrist - d * 0.035
    _, a, b = frame(d)
    ring = lambda at, r: [at + (a * math.cos(t) + b * math.sin(t)) * r
                          for t in (math.tau * k / n(28, 12) for k in range(n(28, 12)))]
    parts = []
    for shift, r, thick, colour in ((-0.012, 0.043, 0.014, "26303d"), (0.012, 0.042, 0.014, "26303d"),
                                    (-0.028, 0.044, 0.006, "3fd6c0"), (0.028, 0.041, 0.006, "3fd6c0")):
        parts.append(plain(tube("band", ring(c + d * shift, r), thick, seg=10, closed=True), colour, 0.35, 0.2))
    out = Vector((-0.15, -1, 0.5))
    out = (out - d * out.dot(d)).normalized()
    up = out.cross(d).normalized()
    if up.z < 0:
        up = -up
    right = up.cross(out).normalized()
    q = Matrix((right, -out, up)).transposed()
    case = c + out * 0.056
    parts.append(plain(rounded_box("case", case, (0.047, 0.014, 0.043), 0.012, q), "8d8a78", 0.35, 0.55))
    face_at = case + out * 0.0155
    corners = [face_at + q @ Vector((x * 0.036, 0, z * 0.032)) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    glass = new_object("screen", corners, [[0, 1, 2, 3]], [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    parts.append(textured(glass, "screen", screen, 256, glow=1.3))
    for i, colour in enumerate(("e8483a", "f2b21c", "45c65a")):
        parts.append(plain(ellipsoid("button", case + q @ Vector(((i - 1) * 0.022, -0.002, 0.045)),
                                     (0.007, 0.007, 0.005), q, 10, 6), colour, 0.3))
    return parts


# ------------------------------------------------------------------ assembly
def set_origin(obj, at):
    obj.data.transform(Matrix.Translation(-Vector(at)))
    obj.location = at


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    CHEEKS[:] = [front(side * 0.215, 0.535) for side in (-1, 1)]

    body = textured(lemon(), "lemon_skin", skin, 2048)
    details = face() + glasses() + stem_and_leaves() + backpack()

    limbs = {}
    right_path = [(-0.285, 0, 0.52), (-0.365, -0.015, 0.47), (-0.40, -0.035, 0.375)]
    left_path = [(0.285, 0, 0.51), (0.40, -0.035, 0.42), (0.50, -0.12, 0.45)]
    for name, obj, pivot in (("HandR", arm("HandR", right_path, 1), right_path[0]),
                             ("HandL", arm("HandL", left_path, -1), left_path[0]),
                             ("FootR", leg("FootR", -1), (-0.115, 0, 0.22)),
                             ("FootL", leg("FootL", 1), (0.115, 0, 0.22))):
        textured(obj, f"skin_{name}", skin, 512)
        limbs[name] = (obj, pivot)
    wrist = scanner(left_path)
    hand = join([limbs["HandL"][0]] + wrist, "HandL")

    body = join([body] + details, "Body")
    set_origin(body, (0, 0, 0.3))
    parts = [body]
    for name, (obj, pivot) in limbs.items():
        obj = hand if name == "HandL" else obj
        set_origin(obj, pivot)
        obj.name = obj.data.name = name
        parts.append(obj)
    return parts


def reduce(parts, budget):
    for obj in parts:
        obj.data.calc_loop_triangles()
    total = sum(len(o.data.loop_triangles) for o in parts)
    for obj in parts:
        apply(obj, "DECIMATE", ratio=min(1.0, budget / total))


def export(name):
    bpy.ops.export_scene.gltf(filepath=str(OUT / f"{name}.glb"), export_format="GLB", export_yup=True,
                              export_image_format="AUTO", export_tangents=True)
    total = 0
    for obj in bpy.context.scene.objects:
        obj.data.calc_loop_triangles()
        total += len(obj.data.loop_triangles)
    print(f"RESULT {name}: {total} triangles")


def main():
    global LOD, TEXSCALE
    OUT.mkdir(parents=True, exist_ok=True)
    LOD, TEXSCALE = 0.34, 0.5
    reduce(build(), 4950)
    export("lemon_hero_character_game")
    LOD, TEXSCALE = 1.0, 1.0
    build()
    export("lemon_hero_character")
    bpy.ops.wm.save_as_mainfile(filepath=str(BASE / "art_source/lemon_character.blend"), compress=True)


if __name__ == "__main__":
    main()
