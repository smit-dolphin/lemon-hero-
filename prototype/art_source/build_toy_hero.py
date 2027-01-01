"""Game copy of Lemon Hero: same character, glossier skin and larger pores so the
texture still reads from the game camera. The original files are not touched.

    blender -b --factory-startup -P build_toy_hero.py
"""
import math
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import build_lemon_character as kit

original_skin = kit.skin


def skin_height(p):
    big = np.exp(-(kit.dots(p, 0.044, 1) / 0.27) ** 2)
    small = np.exp(-(kit.dots(p, 0.019, 5) / 0.3) ** 2)
    return -0.0048 * big - 0.0016 * small + 0.0025 * kit.noise(p, 0.07, 9), big, small


def skin(p, uv):
    colour, height, _ = original_skin(p, uv)  # picks up the larger pores above
    _, big, _ = skin_height(p)
    return colour, height, 0.27 + 0.2 * big  # smooth moulded plastic, duller in the pits


kit.skin_height = skin_height
kit.skin = skin
kit.LOD, kit.TEXSCALE = 0.34, 1.0
kit.face = lambda: []  # built below as separate parts instead of being fused to the body


def part(name, pieces, origin):
    obj = kit.join(pieces, name)
    kit.set_origin(obj, origin)
    return obj


def face_parts():
    """Open eyes, happy eyes, hurt eyes, smile and open mouth, each its own object."""
    parts = []
    for side, label in ((-1, "R"), (1, "L")):
        x = side * 0.128
        p, normal = kit.surface(0.635, math.asin(x / 0.30))
        q = normal.to_track_quat("-Y", "Z").to_matrix()
        eye = [kit.plain(kit.ellipsoid("e", p + normal * 0.002, (0.034, 0.018, 0.043), q), "120804", 0.14)]
        for dx, dz, r in ((-0.011, 0.016, 0.011), (0.011, -0.015, 0.005)):
            glint = kit.ellipsoid("g", p + normal * 0.019 + Vector((dx, 0, dz)), (r, r * 0.5, r), q, 10, 8)
            eye.append(kit.plain(glint, "ffffff", 0.2, glow=0.6))
        parts.append(part("Eye" + label, eye, p))
        arc = [kit.front(x + dx, 0.635 + dz, 0.012) for dx, dz in ((-0.04, -0.014), (0, 0.022), (0.04, -0.014))]
        parts.append(part("Happy" + label, [kit.plain(kit.tube("h", arc, 0.011, seg=8, steps=8), "120804", 0.3)], p))
        chevron = [kit.front(x + side * dx, 0.635 + dz, 0.012) for dx, dz in ((0.032, 0.03), (-0.028, 0), (0.032, -0.03))]
        pieces = [kit.tube("c", chevron[i:i + 2], 0.01, seg=8, steps=6) for i in (0, 1)]
        parts.append(part("Hurt" + label, [kit.plain(o, "120804", 0.3) for o in pieces], p))
    line = [kit.front(x, z, 0.003) for x, z in ((-0.058, 0.53), (-0.03, 0.507), (0, 0.499), (0.03, 0.507), (0.058, 0.53))]
    smile = kit.plain(kit.tube("s", line, 0.0085, seg=8, steps=6), "4a1c0a", 0.45)
    parts.append(part("Smile", [smile], kit.front(0, 0.51)))
    p, normal = kit.surface(0.502, 0.0)
    q = normal.to_track_quat("-Y", "Z").to_matrix()
    mouth = kit.plain(kit.ellipsoid("m", p + normal * 0.002, (0.042, 0.012, 0.032), q, 20, 14), "3a0a06", 0.35)
    tongue = kit.plain(kit.ellipsoid("t", p + normal * 0.011 + Vector((0, 0, -0.014)), (0.025, 0.006, 0.013), q, 14, 10),
                       "ee6a72", 0.3)
    parts.append(part("MouthOpen", [mouth, tongue], p))
    return parts


body_parts = kit.build()
face = face_parts()
used = 0
for obj in face:
    obj.data.calc_loop_triangles()
    used += len(obj.data.loop_triangles)
kit.reduce(body_parts, 4950 - used)
kit.export("lemon_hero_toy")
