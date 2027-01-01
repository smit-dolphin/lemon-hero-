"""Exports vanela_gathiya.blend with every face part, including the hidden ones.

    blender -b vanela_gathiya.blend --python export_gathiya.py

The .blend is not saved.
"""
from pathlib import Path

import bpy

OUT = Path(__file__).resolve().parents[1] / "assets/models/enemy_vanela_gathiya_game.glb"

for obj in bpy.context.scene.objects:
    keep = obj.type in {"MESH", "EMPTY"} and obj.name != "StudioFloor"
    if keep:
        obj.hide_set(False)
        obj.hide_viewport = obj.hide_render = False
    obj.select_set(keep)
bpy.ops.export_scene.gltf(filepath=str(OUT), export_format="GLB", use_selection=True, export_apply=True)
