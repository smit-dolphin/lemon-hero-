extends RefCounted
## Sparks, rings, sword trail and afterimages. CPU particles, so they run on old phones.

const GOLD := Color(1.0, 0.82, 0.25)
const JUICE := Color(1.0, 0.62, 0.08)
const CYAN := Color(0.25, 0.95, 1.0)
const LEAF := Color(0.55, 1.0, 0.35)
const DUST := Color(0.92, 0.86, 0.68, 0.7)

static var _textures := {}
static var _materials := {}

## "dot" is a soft round puff, "star" a four-point sparkle.
static func texture(shape: String) -> Texture2D:
	if _textures.has(shape):
		return _textures[shape]
	var image := Image.create(64, 64, false, Image.FORMAT_RGBA8)
	for y in 64:
		for x in 64:
			var p := Vector2(x - 31.5, y - 31.5) / 31.5
			var alpha := clampf((1.0 - p.length()) * 2.0, 0.0, 1.0)
			if shape == "star":
				var arms := pow(absf(p.x), 0.5) + pow(absf(p.y), 0.5)
				alpha = clampf((1.0 - arms) * 2.5, 0.0, 1.0) + clampf(0.25 - p.length(), 0.0, 1.0) * 3.0
			image.set_pixel(x, y, Color(1, 1, 1, minf(alpha, 1.0)))
	_textures[shape] = ImageTexture.create_from_image(image)
	return _textures[shape]

static func material(shape: String, glowing: bool) -> StandardMaterial3D:
	var key := shape + str(glowing)
	if not _materials.has(key):
		var mat := StandardMaterial3D.new()
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD if glowing else BaseMaterial3D.BLEND_MODE_MIX
		mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
		mat.billboard_keep_scale = true
		mat.vertex_color_use_as_albedo = true
		mat.albedo_texture = texture(shape)
		_materials[key] = mat
	return _materials[key]

static func _emitter(shape: String, glowing: bool, color: Color, size: float) -> CPUParticles3D:
	var node := CPUParticles3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2(size, size)
	quad.material = material(shape, glowing)
	node.mesh = quad
	node.color = color
	var fade := Gradient.new()
	fade.offsets = PackedFloat32Array([0.0, 0.6, 1.0])
	fade.colors = PackedColorArray([Color.WHITE, Color.WHITE, Color(1, 1, 1, 0)])
	node.color_ramp = fade
	node.scale_amount_min = 0.5
	node.scale_amount_max = 1.2
	return node

## A one-off spray of particles that removes itself.
static func burst(parent: Node, pos: Vector3, color: Color, amount: int, speed: float, size: float,
		shape := "star", glowing := false, fall := 7.0, life := 0.55) -> void:
	var node := _emitter(shape, glowing, color, size)
	node.position = pos
	node.one_shot = true
	node.explosiveness = 0.95
	node.amount = amount
	node.lifetime = life
	node.direction = Vector3.UP
	node.spread = 180.0
	node.initial_velocity_min = speed * 0.4
	node.initial_velocity_max = speed
	node.gravity = Vector3(0, -fall, 0)
	node.damping_min = 1.0
	node.damping_max = 3.0
	parent.add_child(node)
	node.emitting = true
	node.finished.connect(node.queue_free)

## A steady twinkle inside a box, for the blade and for dizzy monsters.
static func twinkle(parent: Node3D, pos: Vector3, box: Vector3, color: Color, amount: int, size: float) -> CPUParticles3D:
	var node := _emitter("star", true, color, size)
	node.position = pos
	node.amount = amount
	node.lifetime = 0.7
	node.local_coords = false
	node.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	node.emission_box_extents = box
	node.gravity = Vector3(0, 0.5, 0)
	parent.add_child(node)
	return node

static func _fading(color: Color) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = color
	return mat

## A flat ring that grows outwards and fades.
static func ring(parent: Node, pos: Vector3, color: Color, from: float, to: float, time := 0.35) -> void:
	var torus := TorusMesh.new()
	torus.inner_radius = 0.86
	torus.outer_radius = 1.0
	torus.rings = 40
	torus.ring_segments = 6
	var node := MeshInstance3D.new()
	node.mesh = torus
	node.material_override = _fading(color)
	node.position = pos
	node.scale = Vector3(from, from * 0.4, from)
	parent.add_child(node)
	var tween := node.create_tween().set_parallel()
	tween.tween_property(node, "scale", Vector3(to, to * 0.15, to), time).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
	tween.tween_property(node.material_override, "albedo_color:a", 0.0, time)
	tween.chain().tween_callback(node.queue_free)

## The scanner's light beam.
static func beam(parent: Node, from: Vector3, to: Vector3, color: Color) -> void:
	var tube := CylinderMesh.new()
	tube.top_radius = 0.3
	tube.bottom_radius = 0.04
	tube.height = from.distance_to(to)
	tube.cap_top = false
	tube.cap_bottom = false
	var node := MeshInstance3D.new()
	node.mesh = tube
	node.material_override = _fading(Color(color, 0.55))
	node.material_override.cull_mode = BaseMaterial3D.CULL_DISABLED
	node.position = (from + to) * 0.5
	node.quaternion = Quaternion(Vector3.UP, (to - from).normalized())
	parent.add_child(node)
	var tween := node.create_tween()
	tween.tween_property(node.material_override, "albedo_color:a", 0.0, 0.45).set_ease(Tween.EASE_IN)
	tween.tween_callback(node.queue_free)

## A see-through copy of a model left behind by a dodge.
static func ghost(parent: Node, model: Node3D, color: Color) -> void:
	var copy: Node3D = model.duplicate()
	var mat := _fading(Color(color, 0.4))
	parent.add_child(copy)
	copy.global_transform = model.global_transform
	for part: MeshInstance3D in copy.find_children("*", "MeshInstance3D", true, false):
		part.material_override = mat
	for particles in copy.find_children("*", "CPUParticles3D", true, false):
		particles.queue_free()
	var tween := copy.create_tween()
	tween.tween_property(mat, "albedo_color:a", 0.0, 0.25)
	tween.tween_callback(copy.queue_free)

## The glowing arc behind the sword.
class Trail extends MeshInstance3D:
	const LIFE := 0.16
	var points: Array = []

	func _init() -> void:
		mesh = ImmediateMesh.new()
		var mat := StandardMaterial3D.new()
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		mat.cull_mode = BaseMaterial3D.CULL_DISABLED
		mat.vertex_color_use_as_albedo = true
		material_override = mat
		top_level = true

	func add(base: Vector3, tip: Vector3) -> void:
		points.append([base, tip, 0.0])

	func _process(delta: float) -> void:
		for point in points:
			point[2] += delta
		while not points.is_empty() and points[0][2] > LIFE:
			points.pop_front()
		var im := mesh as ImmediateMesh
		im.clear_surfaces()
		if points.size() < 2:
			return
		im.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
		for point in points:
			var fresh: float = 1.0 - point[2] / LIFE
			im.surface_set_color(Color(1.0, 0.7, 0.1, 0.25 * fresh))
			im.surface_add_vertex(point[0])
			im.surface_set_color(Color(1.0, 0.95, 0.55, 0.85 * fresh))
			im.surface_add_vertex(point[1])
		im.surface_end()
