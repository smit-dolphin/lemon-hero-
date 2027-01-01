"""Renders a preview picture of the built models. Run after build_models.py."""
import math
import bpy
from mathutils import Vector

scene = bpy.data.scenes["LemonHero"]
bpy.context.window.scene = scene
for o in [o for o in scene.collection.objects if o.name.startswith("preview_")]:
    bpy.data.objects.remove(o)

def add(name, data):
    o = bpy.data.objects.new("preview_" + name, data)
    scene.collection.objects.link(o)
    return o

cam = add("cam", bpy.data.cameras.new("preview_cam"))
sun = add("sun", bpy.data.lights.new("preview_sun", "SUN"))
sun.data.energy = 2.5
sun.data.angle = math.radians(20)
sun.rotation_euler = (math.radians(48), 0, math.radians(28))
world = scene.world or bpy.data.worlds.new("preview_world")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.45, 0.6, 0.9, 1)
bg.inputs["Strength"].default_value = 0.7
scene.camera = cam
scene.render.resolution_x, scene.render.resolution_y = 1600, 700
scene.view_settings.view_transform = "Standard"

def shot(path, target, distance, height, lens):
    cam.location = Vector(target) + Vector((0, -distance, height))
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
