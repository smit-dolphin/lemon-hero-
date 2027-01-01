extends RefCounted
## Loads the Blender models and gives them a glossy miniature-plastic look.

const DIR := "res://assets/models/"
const GLOSS := 0.3  # roughness: lower is shinier

static var _done := {}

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

## A character model turned to face -Z, Godot's forward direction.
static func model(name: String) -> Node3D:
	var node: Node3D = load(DIR + name + ".glb").instantiate()
	node.rotation.y = PI
	for mesh_node: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		for i in mesh_node.mesh.get_surface_count():
			material(mesh_node.mesh.surface_get_material(i))
	return node

## The single mesh of a scenery model, for MultiMesh or plain instances.
static func mesh(name: String) -> Mesh:
	var node := model(name)
	var found: Mesh = node.find_children("*", "MeshInstance3D", true, false)[0].mesh
	node.free()
	return found
