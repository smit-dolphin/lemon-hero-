extends RefCounted
## Loads the Blender models and gives them a glossy miniature-plastic look.

const DIR := "res://assets/models/"
const GLOSS := 0.3  # roughness: lower is shinier
## The forest washes colours out, so monsters get richer colours and a little of their own light.
const ENEMY_SATURATION := 1.5
const ENEMY_GLOW := 0.3

static var _done := {}
static var _vivid := {}
static var _rich := {}

static func material(mat: StandardMaterial3D) -> StandardMaterial3D:
	if not _done.has(mat):
		_done[mat] = true
		mat.roughness = GLOSS
		mat.metallic_specular = 0.6
	return mat

static func colour(c: Color) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = c
	return material(mat)

## Boosts one monster material. The model files themselves are not changed.
static func vivid(mat: StandardMaterial3D) -> void:
	if _vivid.has(mat):
		return
	_vivid[mat] = true
	var tex := mat.albedo_texture
	if tex:
		mat.albedo_texture = _saturated(tex)
		mat.emission_texture = mat.albedo_texture
		mat.emission = Color.BLACK  # the texture is added to this
	else:
		var c := mat.albedo_color
		c.s = minf(c.s * ENEMY_SATURATION, 1.0)
		mat.albedo_color = c
		mat.emission = c
	mat.emission_enabled = true
	mat.emission_energy_multiplier = ENEMY_GLOW

static func _saturated(tex: Texture2D) -> Texture2D:
	if not _rich.has(tex):
		var image := tex.get_image()
		if image.is_compressed():
			image.decompress()
		image.convert(Image.FORMAT_RGBA8)
		image.adjust_bcs(1.0, 1.05, ENEMY_SATURATION)
		image.generate_mipmaps()
		_rich[tex] = ImageTexture.create_from_image(image)
	return _rich[tex]

## A character model turned to face -Z, Godot's forward direction.
static func model(name: String) -> Node3D:
	var node: Node3D = load(DIR + name + ".glb").instantiate()
	node.rotation.y = PI
	for mesh_node: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		for i in mesh_node.mesh.get_surface_count():
			var mat := material(mesh_node.mesh.surface_get_material(i))
			if name.begins_with("enemy_") or name.begins_with("boss_"):
				vivid(mat)
	return node

## The single mesh of a scenery model, for MultiMesh or plain instances.
static func mesh(name: String) -> Mesh:
	var node := model(name)
	var found: Mesh = node.find_children("*", "MeshInstance3D", true, false)[0].mesh
	node.free()
	return found
