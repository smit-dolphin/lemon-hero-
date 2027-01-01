extends Node3D
## The Scan Finisher: a laser fan from the wrist sweeps the monster, a hologram
## builds up over it and data streams back, then the monster is cured.

signal finished

const Fx := preload("res://effects.gd")
const HOLOGRAM := preload("res://scan_hologram.gdshader")
const DURATION := 1.8
const CYAN := Color(0.25, 0.95, 1.0)

var hero  # the hero.gd node
var target: Node3D
var time := 0.0
var overlay := ShaderMaterial.new()
var beams := MeshInstance3D.new()
var lamp: CPUParticles3D
var bits: Array = []  # data motes flying home: [node, start, age]
var bit_wait := 0.0
var mote := QuadMesh.new()

func _ready() -> void:
	overlay.shader = HOLOGRAM
	target.start_scan(overlay)
	beams.mesh = ImmediateMesh.new()
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.vertex_color_use_as_albedo = true
	beams.material_override = mat
	add_child(beams)
	var glow := StandardMaterial3D.new()
	glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	glow.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	glow.billboard_keep_scale = true
	glow.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	glow.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glow.albedo_color = CYAN
	mote.size = Vector2.ONE
	mote.material = glow
	lamp = Fx.twinkle(self, _emitter(), Vector3(0.02, 0.02, 0.02), CYAN, 8, 0.2)

## Where the light leaves the wrist scanner, in the world.
func _emitter() -> Vector3:
	return hero.free_arm.global_transform * hero.WRIST

func _process(delta: float) -> void:
	time += delta
	var progress := clampf(time / DURATION, 0.0, 1.0)
	var tall: float = target.data.tall
	var base := target.global_position.y
	# The laser runs up and down twice while the "read" level climbs to the top.
	var line := base + tall * (0.5 - 0.5 * cos(progress * TAU * 2.0))
	overlay.set_shader_parameter("line_y", line)
	overlay.set_shader_parameter("done_y", base + tall * 1.15 * progress)

	var from := _emitter()
	lamp.position = from
	var centre := Vector3(target.global_position.x, line, target.global_position.z)
	var toward := (centre - from).normalized()
	var across := toward.cross(Vector3.UP).normalized()
	centre -= Vector3(toward.x, 0, toward.z).normalized() * target.radius * 0.6
	var half: float = target.radius * 1.15
	var left := centre - across * half
	var right := centre + across * half
	_draw_beams(from, left, right, 0.85 + 0.15 * sin(time * 45.0))
	_stream(delta, from, base, tall)
	_report(progress, base, tall)
	if progress >= 1.0:
		_complete(base, tall)

func _draw_beams(from: Vector3, left: Vector3, right: Vector3, flicker: float) -> void:
	var im := beams.mesh as ImmediateMesh
	im.clear_surfaces()
	im.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	# The see-through fan.
	for point in [[from, 0.55], [left, 0.14], [right, 0.14]]:
		im.surface_set_color(Color(CYAN, point[1] * flicker))
		im.surface_add_vertex(point[0])
	# Bright rays along its edges and a line where it meets the monster.
	_ray(im, from, left, 0.012, 0.9 * flicker)
	_ray(im, from, right, 0.012, 0.9 * flicker)
	_ray(im, left, right, 0.028, flicker)
	im.surface_end()

## A thin ribbon turned toward the camera.
func _ray(im: ImmediateMesh, a: Vector3, b: Vector3, width: float, alpha: float) -> void:
	var camera := get_viewport().get_camera_3d()
	var side := (b - a).cross(camera.global_position - a).normalized() * width
	for v in [a - side, a + side, b + side, a - side, b + side, b - side]:
		im.surface_set_color(Color(0.7, 1.0, 1.0, alpha))
		im.surface_add_vertex(v)

func _stream(delta: float, home: Vector3, base: float, tall: float) -> void:
	bit_wait -= delta
	if bit_wait <= 0.0:
		bit_wait = 0.045
		var node := MeshInstance3D.new()
		node.mesh = mote
		node.scale = Vector3.ONE * randf_range(0.04, 0.09)
		var start := target.global_position + Vector3(randf_range(-1, 1) * target.radius,
			randf_range(0.1, 1.0) * tall, randf_range(-1, 1) * target.radius)
		node.position = start
		add_child(node)
		bits.append([node, start, 0.0])
	for bit in bits.duplicate():
		bit[2] += delta / 0.45
		if bit[2] >= 1.0:
			bit[0].queue_free()
			bits.erase(bit)
		else:
			bit[0].position = bit[1].lerp(home, bit[2] * bit[2])

func _report(progress: float, base: float, tall: float) -> void:
	var camera := get_viewport().get_camera_3d()
	var across: Vector3 = camera.global_basis.x * target.radius * 1.4
	var at := target.global_position
	var bottom := camera.unproject_position(Vector3(at.x, base, at.z) - across)
	var top := camera.unproject_position(Vector3(at.x, base + tall * 1.1, at.z) + across)
	var hud = hero.main.hud
	hud.scan_rect = Rect2(top, Vector2.ZERO).expand(bottom)
	hud.scan_name = target.data.name
	hud.scan_progress = progress

func _complete(base: float, tall: float) -> void:
	set_process(false)
	hero.main.hud.scan_progress = -1.0
	var at := target.position
	for i in 3:
		Fx.ring(hero.main, at + Vector3(0, 0.2 + i * tall * 0.4, 0), CYAN, target.radius * 0.8, target.radius * 2.6, 0.35 + i * 0.1)
	Fx.burst(hero.main, Vector3(at.x, base + tall * 0.5, at.z), CYAN, 30, 6.0, 0.35, "star", true, 0.0, 0.6)
	hero.main.shake(0.12)
	target.cure()
	finished.emit()
	queue_free()
