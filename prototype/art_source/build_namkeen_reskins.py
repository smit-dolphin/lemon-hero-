"""Reskins the Vanela Gathiya game model into Bhakharvadi and Masala Cup.

    blender -b --factory-startup --python art_source/build_namkeen_reskins.py
"""
from pathlib import Path

import bpy

BASE = Path(__file__).resolve().parents[1]
MODELS = BASE / "assets/models"
ART = BASE / "art_source/namkeen"

# sRGB colours: hands and feet, horns, tail, top edge, bottom edge.
SKINS = {
    "bhakharvadi": {"limb": (214, 70, 92), "horn": (150, 28, 58), "tail": (150, 28, 58),
                    "top": (246, 196, 32), "bottom": (212, 58, 100)},
    "masala_cup": {"limb": (214, 52, 50), "horn": (248, 196, 24), "tail": (160, 30, 30),
                   "top": (208, 34, 38), "bottom": (244, 198, 18)},
}


def linear(rgb):
    return [(c / 255 / 12.92 if c <= 10 else ((c / 255 + 0.055) / 1.055) ** 2.4) for c in rgb] + [1.0]


def paint(mat, rgb):
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = linear(rgb)


for name, skin in SKINS.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(MODELS / "enemy_vanela_gathiya_game.glb"))
    mats = {m.name: m for m in bpy.data.materials}
    for side in ("Front", "Back"):
        image = bpy.data.images.load(str(ART / f"{name}_{side.lower()}.png"))
        image.name = f"{name}_{side.lower()}"
        image.pack()
        tree = mats[f"VG_Packet_{side}"].node_tree
        base = tree.nodes["Principled BSDF"].inputs["Base Color"]
        node = base.links[0].from_node
        while node.type != "TEX_IMAGE":  # skip a multiply node if the importer added one
            node = next(i.links[0].from_node for i in node.inputs if i.is_linked)
        node.image = image

    tail = mats["VG_Limb_Teal"].copy()
    tail.name = "Tail"
    bpy.data.objects["Tail"].data.materials[0] = tail
    paint(tail, skin["tail"])
    paint(mats["VG_Limb_Teal"], skin["limb"])
    paint(mats["VG_Horn_Yellow"], skin["horn"])

    # The top and bottom edges have different colours on these two packets.
    body = bpy.data.objects["Body"]
    crimp = mats["VG_Crimp_Yellow"]
    paint(crimp, skin["top"])
    low = crimp.copy()
    low.name = "CrimpBottom"
    paint(low, skin["bottom"])
    body.data.materials.append(low)
    index = list(body.data.materials).index(crimp)
    zs = [v.co.z for v in body.data.vertices]
    middle = (min(zs) + max(zs)) / 2
    for face in body.data.polygons:
        if face.material_index == index and face.center.z < middle:
            face.material_index = len(body.data.materials) - 1

    bpy.ops.export_scene.gltf(filepath=str(MODELS / f"enemy_{name}_game.glb"), export_format="GLB")
    print("BUILT", name)
