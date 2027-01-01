extends Node3D
## Hand-built storybook forest valley: terrain with a sunken stream and pond,
## winding dirt paths, two wooden bridges, clearings, cliffs, huts, props,
## pines, undergrowth, mist, fireflies and the moody overcast lighting.

const Fx := preload("res://effects.gd")
const KIT_PATH := "res://assets/models/forest_kit.glb"
const WATER_SHADER := preload("res://forest_water.gdshader")
const FALL_SHADER := preload("res://forest_waterfall.gdshader")
const VIGNETTE_SHADER := preload("res://forest_vignette.gdshader")
const MIST_TEX := preload("res://assets/textures/forest/mist_puff.png")
const MARKER_TEX := preload("res://assets/textures/forest/zone_marker.png")
const GROUND_TEX := preload("res://assets/textures/forest/ground_moss.png")
const PATH_TEX := preload("res://assets/textures/forest/dirt_path.png")

const WARM := Color(1.0, 0.66, 0.34)
const TEAL := Color(0.42, 0.86, 0.86)
const SICK_RING := Color(0.50, 0.26, 0.88, 0.52)
const BOSS_RING := Color(0.46, 0.32, 0.66, 0.36)
const HEALED_RING := Color(0.52, 1.0, 0.42, 0.74)
const ANGER_RING := Color(1.0, 0.36, 0.20, 0.72)

const START_POS := Vector3(0.0, 0.0, 26.5)
const BOSS_POS := Vector3(0.0, 0.0, -33.5)
const BOSS_CENTER := Vector2(0.0, -31.5)
const POND_CENTER := Vector2(17.0, -7.5)
const POND_RADIUS := 3.4
const STREAM_INNER := 1.25
const STREAM_BANK := 0.95
const STREAM_DEPTH := 0.62
const WATER_Y := -0.20

## Stream winding from the west valley wall to the waterfall pool in the east.
const STREAM := [
	Vector2(-46.0, 2.3), Vector2(-32.0, 2.9), Vector2(-22.0, 2.2), Vector2(-15.0, 2.45),
	Vector2(-10.0, 2.45), Vector2(-4.5, 1.3), Vector2(2.0, 0.2), Vector2(5.0, 0.62),
	Vector2(8.0, 1.0), Vector2(12.0, -1.5), Vector2(15.0, -5.0), Vector2(17.0, -7.5),
	Vector2(19.6, -10.1), Vector2(22.0, -12.6),
]

## Dirt path ribbons. The gaps at the bridges are intentional.
const PATHS := [
	# gate -> start -> fork
	[Vector2(0.0, 37.0), Vector2(0.0, 33.5), Vector2(0.0, 29.6), Vector2(0.0, 26.5), Vector2(0.0, 24.4), Vector2(0.15, 22.0), Vector2(-0.3, 19.5), Vector2(0.0, 18.0)],
	# fork -> Mushroom Grove -> west bridge (south end)
	[Vector2(0.0, 18.0), Vector2(-3.6, 16.8), Vector2(-7.5, 15.2), Vector2(-11.5, 13.3), Vector2(-15.0, 12.0),
		Vector2(-15.4, 9.4), Vector2(-14.2, 6.8), Vector2(-12.0, 5.3), Vector2(-9.73, 4.82)],
	# west bridge (north end) -> Mossy Hollow -> arena junction
	[Vector2(-10.27, 0.08), Vector2(-11.2, -3.2), Vector2(-13.6, -6.4), Vector2(-15.8, -10.0), Vector2(-15.0, -14.5),
		Vector2(-12.6, -17.8), Vector2(-8.4, -18.6), Vector2(-4.0, -20.0), Vector2(-1.4, -21.0), Vector2(0.0, -21.2)],
	# fork -> east bridge (south end)
	[Vector2(0.0, 18.0), Vector2(1.8, 15.2), Vector2(3.8, 11.4), Vector2(5.0, 7.6), Vector2(4.69, 2.95)],
	# east bridge (north end) -> falls arch -> Misty Falls -> arena junction
	[Vector2(5.31, -1.70), Vector2(6.2, -4.6), Vector2(6.95, -8.8), Vector2(7.4, -11.6), Vector2(9.2, -13.8),
		Vector2(11.5, -15.5), Vector2(11.2, -18.6), Vector2(8.8, -20.0), Vector2(5.0, -20.8), Vector2(1.6, -21.0), Vector2(0.0, -21.2)],
	# junction -> ruin arch -> boss clearing
	[Vector2(0.0, -21.2), Vector2(0.0, -23.5), Vector2(0.0, -27.0), Vector2(0.0, -31.5), Vector2(0.0, -35.2), Vector2(0.4, -39.0)],
	# little branches to the hut door and the cottage door
	[Vector2(-15.0, 12.0), Vector2(-16.6, 10.9), Vector2(-17.8, 10.0)],
	[Vector2(11.5, -15.5), Vector2(13.2, -16.6), Vector2(14.5, -17.8)],
]

const BRIDGES := [
	{"pos": Vector2(-10.0, 2.45), "rot": 0.117},
	{"pos": Vector2(5.0, 0.62), "rot": -0.132},
]

## Areas kept free of big trees: [center, radius].
const CLEARINGS := [
	[Vector2(-15.0, 12.0), 9.4],
	[Vector2(11.5, -15.5), 9.4],
	[Vector2(-15.0, -14.5), 9.4],
	[Vector2(0.0, -31.5), 10.7],
	[Vector2(0.0, 26.5), 6.9],
	[Vector2(6.95, -8.8), 4.3],
	[Vector2(-10.0, 2.45), 4.3],
	[Vector2(5.0, 0.62), 4.3],
]

## Built props / cliffs that scatter must stay clear of: [center, radius].
const FOOTPRINTS := [
	[Vector2(-18.8, 8.9), 3.2],    # mushroom hut
	[Vector2(15.8, -19.8), 2.8],   # cottage
	[Vector2(0.0, 24.4), 3.0],     # gate
	[Vector2(23.8, -14.6), 4.4],   # waterfall cliff
	[Vector2(17.2, -24.8), 3.0],   # cliff behind cottage
	[Vector2(-24.2, 6.5), 3.3],    # cliff behind mushroom hut
	[Vector2(-24.2, -20.4), 3.3],  # cliff behind hollow
	[Vector2(10.8, -35.6), 2.0],   # arena flank pillar
	[Vector2(-10.6, -34.6), 2.0],  # arena flank pillar
	[Vector2(0.0, -37.8), 1.9],    # dead tree behind arena
	[Vector2(-19.5, -18.5), 1.9],  # hollow dead tree
]

var rng := RandomNumberGenerator.new()
var trees: Array[Node3D] = []
var arches: Array[Node3D] = []
var start_pos := START_POS
var boss_pos := BOSS_POS

var _kit := {}
var _body: StaticBody3D
var _noise := FastNoiseLite.new()
var _zone_mats: Array[StandardMaterial3D] = []
var _mist: Array[MeshInstance3D] = []
var _mist_base: Array[Vector3] = []
var _lanterns: Array[OmniLight3D] = []
var _lantern_energy: Array[float] = []
var _mist_quad: QuadMesh
var _mist_mat: StandardMaterial3D
var _fireflies: Array[CPUParticles3D] = []
var _fx_enabled := true
var sun: DirectionalLight3D
var _time := 0.0

func _ready() -> void:
	rng.seed = 20270101
	_noise.seed = 421
	_noise.frequency = 0.075
	_noise.fractal_octaves = 3
	_body = StaticBody3D.new()
	_body.name = "ForestColliders"
	add_child(_body)
	_load_kit()
	_build_environment()
	_build_ground()
	_build_water()
	_build_waterfall()
	_build_paths()
	_build_props()
	_build_rings()
	_scatter_pines()
	_scatter_bushes()
	_scatter_undergrowth()
	_build_mist()
	_build_fireflies()
	_build_vignette()

# ---------------------------------------------------------------- kit + terrain math
func _load_kit() -> void:
	var scene: Node = load(KIT_PATH).instantiate()
	for node in scene.find_children("*", "MeshInstance3D", true, false):
		_kit[node.name] = node.mesh
	scene.free()
	_tune_kit_materials()

## Darkens and cools the kit palette, and softens the warm window/lantern glow.
func _tint_material(std: StandardMaterial3D, factor: Color) -> void:
	var c := std.albedo_color
	std.albedo_color = Color(c.r * factor.r, c.g * factor.g, c.b * factor.b, c.a)

func _tune_kit_materials() -> void:
	for key in _kit:
		var mesh: Mesh = _kit[key]
		for s in mesh.get_surface_count():
			var mat: Material = mesh.surface_get_material(s)
			if not (mat is StandardMaterial3D):
				continue
			var std := mat as StandardMaterial3D
			match std.resource_name:
				"F_LanternGlow":
					std.albedo_color = Color(0.92, 0.62, 0.30, 1.0)
					std.emission_enabled = true
					std.emission = Color(1.0, 0.56, 0.22)
					std.emission_energy_multiplier = 1.35
				"F_WindowGlow":
					std.albedo_color = Color(0.86, 0.56, 0.28, 1.0)
					std.emission_enabled = true
					std.emission = Color(1.0, 0.52, 0.20)
					std.emission_energy_multiplier = 1.1
				"F_PineNeedles":
					_tint_material(std, Color(0.58, 0.69, 0.68))
				"F_PineBark":
					_tint_material(std, Color(0.74, 0.76, 0.76))
				"F_CliffMoss":
					_tint_material(std, Color(0.86, 0.94, 0.88))
				"F_CliffRock":
					_tint_material(std, Color(0.92, 0.96, 0.96))
				"F_GrassGreen", "F_GrassDry", "F_FernGreen", "F_FernLight", "F_Stem":
					_tint_material(std, Color(0.80, 0.88, 0.84))
				"F_FlowerPurple":
					_tint_material(std, Color(0.92, 0.84, 1.04))
				"F_FlowerLilac":
					_tint_material(std, Color(0.90, 0.86, 1.04))
				"F_FlowerWhite":
					_tint_material(std, Color(0.74, 0.77, 0.74))
				"F_FlowerGold":
					_tint_material(std, Color(0.82, 0.76, 0.64))
				"F_MushroomRed":
					_tint_material(std, Color(0.84, 0.70, 0.68))
				"F_MushroomStem":
					_tint_material(std, Color(0.76, 0.78, 0.74))

func _dist_stream(x: float, z: float) -> float:
	var p := Vector2(x, z)
	var best := 1e9
	for i in STREAM.size() - 1:
		var a: Vector2 = STREAM[i]
		var b: Vector2 = STREAM[i + 1]
		var ab := b - a
		var t := clampf((p - a).dot(ab) / ab.length_squared(), 0.0, 1.0)
		best = minf(best, p.distance_to(a + ab * t))
	var pd := maxf(0.0, p.distance_to(POND_CENTER) - POND_RADIUS)
	return minf(best, pd)

func _height(x: float, z: float) -> float:
	var d := _dist_stream(x, z)
	var total := STREAM_INNER + STREAM_BANK
	if d >= total:
		return 0.0
	var t := clampf((total - d) / STREAM_BANK, 0.0, 1.0)
	return -STREAM_DEPTH * t * t * (3.0 - 2.0 * t)

func _dist_path(x: float, z: float) -> float:
	var p := Vector2(x, z)
	var best := 1e9
	for group in PATHS:
		var pts: Array = group
		for i in pts.size() - 1:
			var a: Vector2 = pts[i]
			var b: Vector2 = pts[i + 1]
			var ab := b - a
			var t := clampf((p - a).dot(ab) / ab.length_squared(), 0.0, 1.0)
			best = minf(best, p.distance_to(a + ab * t))
	return best

func _in_footprint(x: float, z: float, margin := 0.0) -> bool:
	var p := Vector2(x, z)
	for fp in FOOTPRINTS:
		var c: Vector2 = fp[0]
		var r: float = fp[1] + margin
		if p.distance_squared_to(c) < r * r:
			return true
	return false

func _tree_spot_ok(x: float, z: float, path_dist: float) -> bool:
	if _dist_path(x, z) < path_dist:
		return false
	if _dist_stream(x, z) < STREAM_INNER + STREAM_BANK + 1.15:
		return false
	if _in_footprint(x, z, 0.9):
		return false
	var p := Vector2(x, z)
	for c in CLEARINGS:
		var center: Vector2 = c[0]
		var radius: float = c[1]
		if p.distance_to(center) < radius:
			return false
	return true

# ---------------------------------------------------------------- environment + look
func _build_environment() -> void:
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color(0.21, 0.30, 0.34)
	sky_mat.sky_horizon_color = Color(0.54, 0.62, 0.60)
	sky_mat.sky_curve = 0.24
	sky_mat.ground_bottom_color = Color(0.10, 0.14, 0.13)
	sky_mat.ground_horizon_color = Color(0.40, 0.49, 0.46)
	sky_mat.ground_curve = 0.12
	sky_mat.sun_angle_max = 2.0

	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	env.sky.sky_material = sky_mat
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.42, 0.55, 0.58)
	env.ambient_light_energy = 0.36
	env.ambient_light_sky_contribution = 0.0
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 0.96
	env.fog_enabled = true
	env.fog_light_color = Color(0.31, 0.43, 0.45)
	env.fog_light_energy = 0.82
	env.fog_sun_scatter = 0.1
	env.fog_density = 0.023
	env.fog_sky_affect = 0.68
	env.fog_height = 1.0
	env.fog_height_density = 0.06
	env.adjustment_enabled = true
	env.adjustment_brightness = 0.98
	env.adjustment_contrast = 1.09
	env.adjustment_saturation = 0.68

	var world := WorldEnvironment.new()
	world.name = "ForestEnvironment"
	world.environment = env
	add_child(world)

	# Soft overcast key light from the north-west; shadows stay gentle.
	sun = DirectionalLight3D.new()
	sun.name = "OvercastKey"
	sun.rotation_degrees = Vector3(-52, -36, 0)
	sun.light_color = Color(0.80, 0.88, 0.88)
	sun.light_energy = 0.72
	sun.light_specular = 0.35
	sun.shadow_enabled = true
	sun.shadow_blur = 2.8
	sun.shadow_opacity = 0.72
	sun.shadow_bias = 0.06
	sun.shadow_normal_bias = 1.4
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 58.0
	sun.directional_shadow_fade_start = 0.85
	add_child(sun)

	# Cool fill so shaded sides keep their shape and colour.
	var fill := DirectionalLight3D.new()
	fill.name = "SkyFill"
	fill.rotation_degrees = Vector3(-26, 142, 0)
	fill.light_color = Color(0.48, 0.66, 0.82)
	fill.light_energy = 0.26
	fill.shadow_enabled = false
	add_child(fill)

func _build_vignette() -> void:
	var layer := CanvasLayer.new()
	layer.name = "Vignette"
	layer.layer = 0
	add_child(layer)
	var rect := ColorRect.new()
	rect.name = "VignetteRect"
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var mat := ShaderMaterial.new()
	mat.shader = VIGNETTE_SHADER
	rect.material = mat
	layer.add_child(rect)
	rect.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

# ---------------------------------------------------------------- ground, collision, water
func _grid_color(x: float, z: float, h: float) -> Color:
	var v := _noise.get_noise_2d(x, z)
	var v2 := _noise.get_noise_2d(x + 431.0, z - 277.0)
	var c := Color(
		clampf(0.90 + v * 0.14 + v2 * 0.05, 0.62, 1.0),
		clampf(0.98 + v * 0.10 + v2 * 0.05, 0.68, 1.0),
		clampf(0.84 + v * 0.10, 0.58, 1.0))
	var df := clampf(-h / STREAM_DEPTH, 0.0, 1.0)
	if df > 0.0:
		c = c.lerp(Color(0.40, 0.34, 0.25), smoothstep(0.0, 0.4, df) * 0.82)
		c = c.lerp(Color(0.24, 0.26, 0.21), smoothstep(0.55, 1.0, df) * 0.7)
	return c

func _build_ground() -> void:
	var x0 := -46.0
	var x1 := 46.0
	var z0 := -54.0
	var z1 := 46.0
	var nx := 132
	var nz := 144
	var dx := (x1 - x0) / nx
	var dz := (z1 - z0) / nz
	var cols := nx + 1
	var rows := nz + 1
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var colors := PackedColorArray()
	verts.resize(cols * rows)
	normals.resize(cols * rows)
	uvs.resize(cols * rows)
	colors.resize(cols * rows)
	var eps := 0.35
	for j in rows:
		var z := z0 + j * dz
		for i in cols:
			var x := x0 + i * dx
			var h := _height(x, z)
			var idx := j * cols + i
			verts[idx] = Vector3(x, h, z)
			var hx := (_height(x - eps, z) - _height(x + eps, z)) / (2.0 * eps)
			var hz := (_height(x, z - eps) - _height(x, z + eps)) / (2.0 * eps)
			normals[idx] = Vector3(hx, 1.0, hz).normalized()
			uvs[idx] = Vector2(x / 4.6, z / 4.6)
			colors[idx] = _grid_color(x, z, h)
	var indices := PackedInt32Array()
	indices.resize(nx * nz * 6)
	var k := 0
	for j in nz:
		for i in nx:
			var a := j * cols + i
			var b := (j + 1) * cols + i
			var c := (j + 1) * cols + i + 1
			var d := j * cols + i + 1
			indices[k] = a
			indices[k + 1] = c
			indices[k + 2] = b
			indices[k + 3] = a
			indices[k + 4] = d
			indices[k + 5] = c
			k += 6
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = GROUND_TEX
	mat.albedo_color = Color(0.56, 0.67, 0.65, 1.0)
	mat.vertex_color_use_as_albedo = true
	mat.roughness = 0.96
	mat.metallic_specular = 0.2
	mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	mesh.surface_set_material(0, mat)
	var node := MeshInstance3D.new()
	node.name = "ForestFloor"
	node.mesh = mesh
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)

	# Heightfield collision over the playable area.
	var cx0 := -29.0
	var cx1 := 29.0
	var cz0 := -41.0
	var cz1 := 35.0
	var cnx := 82
	var cnz := 108
	var cdx := (cx1 - cx0) / cnx
	var cdz := (cz1 - cz0) / cnz
	var faces := PackedVector3Array()
	faces.resize(cnx * cnz * 6)
	var f := 0
	for j in cnz:
		var za := cz0 + j * cdz
		var zb := za + cdz
		for i in cnx:
			var xa := cx0 + i * cdx
			var xb := xa + cdx
			var a := Vector3(xa, _height(xa, za), za)
			var b := Vector3(xa, _height(xa, zb), zb)
			var c := Vector3(xb, _height(xb, zb), zb)
			var d := Vector3(xb, _height(xb, za), za)
			faces[f] = a
			faces[f + 1] = c
			faces[f + 2] = b
			faces[f + 3] = a
			faces[f + 4] = d
			faces[f + 5] = c
			f += 6
	var shape := ConcavePolygonShape3D.new()
	shape.set_faces(faces)
	shape.backface_collision = true
	var cs := CollisionShape3D.new()
	cs.name = "ForestFloorShape"
	cs.shape = shape
	_body.add_child(cs)

	# Invisible bounds around the playable valley.
	_add_box(Vector3(-28.6, 3.0, -3.0), Vector3(1.0, 8.0, 86.0))
	_add_box(Vector3(28.6, 3.0, -3.0), Vector3(1.0, 8.0, 86.0))
	_add_box(Vector3(0.0, 3.0, 33.2), Vector3(58.0, 8.0, 1.0))
	_add_box(Vector3(0.0, 3.0, -40.8), Vector3(58.0, 8.0, 1.0))

func _build_water() -> void:
	var plane := PlaneMesh.new()
	plane.size = Vector2(104.0, 112.0)
	var mat := ShaderMaterial.new()
	mat.shader = WATER_SHADER
	var node := MeshInstance3D.new()
	node.name = "ForestWater"
	node.mesh = plane
	node.material_override = mat
	node.position = Vector3(-2.0, WATER_Y, -5.0)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)

func _build_waterfall() -> void:
	var quad := QuadMesh.new()
	quad.size = Vector2(2.6, 4.7)
	var mat := ShaderMaterial.new()
	mat.shader = FALL_SHADER
	var node := MeshInstance3D.new()
	node.name = "Waterfall"
	node.mesh = quad
	node.material_override = mat
	node.position = Vector3(22.2, 1.95, -12.9)
	node.rotation.y = deg_to_rad(-47.0)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)

# ---------------------------------------------------------------- paths
func _catmull(p0: Vector2, p1: Vector2, p2: Vector2, p3: Vector2, t: float) -> Vector2:
	var t2 := t * t
	var t3 := t2 * t
	return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
		+ (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)

func _sample_path(pts: Array, step: float) -> PackedVector2Array:
	var out := PackedVector2Array()
	for i in pts.size() - 1:
		var p0: Vector2 = pts[maxi(i - 1, 0)]
		var p1: Vector2 = pts[i]
		var p2: Vector2 = pts[i + 1]
		var p3: Vector2 = pts[mini(i + 2, pts.size() - 1)]
		var n := maxi(1, int(ceil(p1.distance_to(p2) / step)))
		for s in n:
			out.append(_catmull(p0, p1, p2, p3, float(s) / n))
	out.append(pts[pts.size() - 1])
	return out

func _build_paths() -> void:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var indices := PackedInt32Array()
	var half := 1.48
	for group in PATHS:
		var pts := _sample_path(group, 0.55)
		if pts.size() < 2:
			continue
		var base := verts.size()
		var v := 0.0
		for i in pts.size():
			var p: Vector2 = pts[i]
			if i > 0:
				v += p.distance_to(pts[i - 1])
			var a: Vector2 = pts[maxi(i - 1, 0)]
			var b: Vector2 = pts[mini(i + 1, pts.size() - 1)]
			var tan := (b - a)
			if tan.length() < 0.0001:
				tan = Vector2(0, 1)
			tan = tan.normalized()
			var nrm := Vector2(-tan.y, tan.x)
			var l := p + nrm * half
			var r := p - nrm * half
			verts.append(Vector3(l.x, _height(l.x, l.y) + 0.05, l.y))
			verts.append(Vector3(r.x, _height(r.x, r.y) + 0.05, r.y))
			normals.append(Vector3.UP)
			normals.append(Vector3.UP)
			uvs.append(Vector2(0.0, v / 2.4))
			uvs.append(Vector2(1.0, v / 2.4))
		for i in pts.size() - 1:
			var l0 := base + i * 2
			var r0 := l0 + 1
			var l1 := l0 + 2
			var r1 := l0 + 3
			indices.append_array([l0, r1, l1, l0, r0, r1])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = PATH_TEX
	mat.albedo_color = Color(0.84, 0.78, 0.68, 1.0)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.roughness = 0.97
	mat.metallic_specular = 0.12
	mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	mesh.surface_set_material(0, mat)
	var node := MeshInstance3D.new()
	node.name = "DirtPaths"
	node.mesh = mesh
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)

# ---------------------------------------------------------------- building blocks
func _place(name: String, x: float, z: float, rot := 0.0, scale := 1.0, register_tree := false,
		y_override: Variant = null) -> MeshInstance3D:
	var y := _height(x, z) if y_override == null else float(y_override)
	var node := MeshInstance3D.new()
	node.mesh = _kit[name]
	node.position = Vector3(x, y, z)
	node.rotation.y = rot
	node.scale = Vector3.ONE * scale
	add_child(node)
	if register_tree:
		trees.append(node)
		node.set_meta("size", scale)
	return node

func _add_box(pos: Vector3, size: Vector3, rot := 0.0) -> void:
	var shape := BoxShape3D.new()
	shape.size = size
	var cs := CollisionShape3D.new()
	cs.shape = shape
	cs.position = pos
	cs.rotation.y = rot
	_body.add_child(cs)

func _add_cyl(pos: Vector3, radius: float, height: float) -> void:
	var shape := CylinderShape3D.new()
	shape.radius = radius
	shape.height = height
	var cs := CollisionShape3D.new()
	cs.shape = shape
	cs.position = pos + Vector3(0.0, height * 0.5 - 0.15, 0.0)
	_body.add_child(cs)

func _add_light(pos: Vector3, color: Color, energy: float, reach: float, flicker := true) -> OmniLight3D:
	var light := OmniLight3D.new()
	light.position = pos
	light.light_color = color
	light.light_energy = energy
	light.omni_range = reach
	light.omni_attenuation = 1.25
	light.light_specular = 0.45
	light.shadow_enabled = false
	add_child(light)
	if flicker:
		_lanterns.append(light)
		_lantern_energy.append(energy)
	return light

func _add_lantern(x: float, z: float, rot: float) -> void:
	_place("LanternPost", x, z, rot)
	_add_cyl(Vector3(x, 0.0, z), 0.24, 2.2)
	var ax := 0.56 * cos(rot)
	var az := -0.56 * sin(rot)
	_add_light(Vector3(x + ax, 1.72, z + az), WARM, 1.45, 6.6)

func _add_bridge(center: Vector2, rot: float) -> void:
	_place("WoodBridge", center.x, center.y, rot, 1.0, false, -0.03)
	_add_box(Vector3(center.x, -0.09, center.y), Vector3(2.36, 0.24, 4.64), rot)
	for side in [-1.04, 1.04]:
		var sd: float = side
		var ox := sd * cos(rot)
		var oz := -sd * sin(rot)
		_add_box(Vector3(center.x + ox, 0.55, center.y + oz), Vector3(0.16, 0.96, 4.56), rot)

func _fence(x: float, z: float, rot: float, rot_collider := true) -> void:
	_place("FenceSegment", x, z, rot)
	if rot_collider:
		_add_box(Vector3(x, 0.58, z), Vector3(2.62, 1.05, 0.3), rot)

# ---------------------------------------------------------------- hand-placed props
func _build_props() -> void:
	# --- entrance gate and start path ---
	_place("WoodGate", 0.0, 24.4, 0.0)
	_add_cyl(Vector3(-2.1, 0.0, 24.4), 0.34, 3.1)
	_add_cyl(Vector3(2.1, 0.0, 24.4), 0.34, 3.1)
	_add_light(Vector3(0.0, 2.5, 24.6), WARM, 1.7, 7.5)
	_add_lantern(-3.2, 25.2, 0.0)
	_add_lantern(3.2, 25.2, PI)
	for side in [-2.95, 2.95]:
		_fence(side, 20.8, PI / 2.0)
	_place("Stump", -4.7, 23.6, 0.5)
	_add_cyl(Vector3(-4.7, 0.0, 23.6), 0.5, 0.9)
	_place("FallenLog", 5.7, 20.2, 1.28, 0.95)
	_place("RockA", -4.9, 26.9, 0.7, 0.82)
	_add_cyl(Vector3(-4.9, 0.0, 26.9), 0.72, 1.1)
	_place("RockB", 5.3, 28.8, 1.3, 0.95)
	_place("RockC", 6.6, 21.2, 2.1, 0.8)
	_add_cyl(Vector3(6.6, 0.0, 21.2), 0.95, 1.5)
	_place("MushroomCluster", 4.4, 26.2, 0.6, 1.25)
	_place("MushroomCluster", -5.8, 28.9, 2.0, 1.0)

	# --- west bridge ---
	_add_bridge(BRIDGES[0].pos, BRIDGES[0].rot)
	_add_lantern(-11.75, 5.4, 0.0)
	_place("RockB", -11.6, 0.0, 0.3, 0.8, false, -0.35)

	# --- Mushroom Grove (zone 0) ---
	_place("HutMushroom", -18.8, 8.9, deg_to_rad(50.0), 0.96)
	_add_cyl(Vector3(-18.8, 0.0, 8.9), 1.95, 3.2)
	_add_light(Vector3(-17.2, 1.6, 10.2), WARM, 2.1, 8.5)
	_fence(-21.9, 8.7, deg_to_rad(112.0))
	_fence(-21.1, 6.1, deg_to_rad(58.0))
	_fence(-16.4, 5.7, deg_to_rad(8.0))
	_add_lantern(-10.7, 14.5, PI)
	_place("Stump", -10.6, 15.8, 1.9, 0.9)
	_place("MushroomCluster", -16.4, 7.9, 0.4, 1.4)
	_place("MushroomCluster", -21.2, 10.3, 2.2, 1.15)
	_place("MushroomCluster", -19.9, 6.5, 1.1, 1.25)
	_place("MushroomCluster", -11.9, 10.3, 0.9, 1.2)
	_place("RockA", -22.0, 11.6, 0.5, 0.8)
	_add_cyl(Vector3(-22.0, 0.0, 11.6), 0.72, 1.1)
	_place("RockB", -8.9, 12.2, 2.4, 0.85)
	_place("FallenLog", -10.0, 16.9, 0.35, 0.85)

	# --- east bridge + falls arch ---
	_add_bridge(BRIDGES[1].pos, BRIDGES[1].rot)
	_add_lantern(3.65, 3.35, 0.0)
	arches.append(_place("RuinArch", 6.95, -8.8, 0.0))
	_add_cyl(Vector3(6.95 - 2.15, 0.0, -8.8), 0.95, 4.5)
	_add_cyl(Vector3(6.95 + 2.15, 0.0, -8.8), 0.95, 4.5)
	_add_light(Vector3(6.95, 2.65, -8.8), TEAL, 1.35, 6.5, false)
	_place("MushroomCluster", 4.6, -8.3, 0.3, 1.25)
	_place("RockB", 9.4, -8.1, 1.7, 0.8)

	# --- Misty Falls (zone 1) ---
	_place("HutCottage", 15.8, -19.8, deg_to_rad(-45.0), 1.0)
	_add_box(Vector3(15.8, 1.55, -19.8), Vector3(3.75, 3.1, 2.9), deg_to_rad(-45.0))
	_add_light(Vector3(14.45, 1.65, -18.45), WARM, 2.25, 8.8)
	_add_lantern(9.1, -11.9, PI)
	_place("CliffWallA", 24.0, -14.6, deg_to_rad(-47.0), 1.12)
	_add_cyl(Vector3(23.9, 0.0, -14.4), 3.05, 5.2)
	_place("CliffWallB", 17.2, -24.9, deg_to_rad(15.0), 0.96)
	_add_cyl(Vector3(17.0, 0.0, -24.5), 2.4, 4.0)
	_place("RockC", 21.3, -11.7, 0.6, 1.05)
	_add_cyl(Vector3(21.3, 0.0, -11.7), 1.15, 1.8)
	_place("RockA", 22.7, -10.1, 2.2, 1.0)
	_place("RockB", 20.5, -13.6, 1.1, 1.1)
	_place("RockA", 13.1, -5.5, 0.8, 0.85)
	_place("RockB", 20.9, -7.0, 1.9, 0.9)
	_place("MushroomCluster", 13.8, -21.4, 0.7, 1.35)
	_place("MushroomCluster", 10.0, -25.0, 2.6, 1.1)
	_fence(18.6, -21.8, deg_to_rad(45.0))
	_fence(16.2, -22.4, deg_to_rad(45.0))
	_place("Stump", 10.2, -18.4, 0.7, 0.9)

	# --- Mossy Hollow (zone 2) ---
	_place("DeadTree", -19.5, -18.5, 0.6, 1.05, true)
	_add_cyl(Vector3(-19.5, 0.0, -18.5), 0.68, 3.4)
	_place("FallenLog", -10.6, -11.8, 0.45, 0.95)
	_add_box(Vector3(-10.6, 0.42, -11.8), Vector3(4.2, 0.85, 1.0), 0.45)
	_place("RootCluster", -17.4, -21.2, 0.4, 1.15)
	_place("RootCluster", -9.7, -18.4, 2.6, 0.9)
	_place("RuinPillarB", -21.0, -16.2, 0.4, 0.95)
	_add_cyl(Vector3(-21.0, 0.0, -16.2), 0.72, 3.4)
	_place("RuinPillarA", -20.8, -13.4, 0.1, 1.0)
	_add_cyl(Vector3(-20.8, 0.0, -13.4), 0.72, 3.0)
	_add_light(Vector3(-20.4, 1.9, -16.2), TEAL, 1.35, 5.6, false)
	_add_lantern(-15.8, -11.2, 0.0)
	_place("CliffWallB", -24.8, -20.4, deg_to_rad(82.0), 1.02)
	_add_cyl(Vector3(-24.5, 0.0, -20.2), 2.5, 4.0)
	_place("Stump", -20.2, -10.9, 0.8, 1.0)
	_add_cyl(Vector3(-20.2, 0.0, -10.9), 0.55, 0.9)
	_place("RockA", -18.4, -12.4, 1.4, 0.8)
	_place("RockC", -8.3, -15.5, 2.7, 0.85)
	_place("MushroomCluster", -19.4, -15.9, 0.3, 1.45)
	_place("MushroomCluster", -17.9, -16.4, 1.8, 1.1)
	_place("MushroomCluster", -11.5, -19.5, 2.2, 1.25)
	_place("RockB", -14.0, -21.2, 0.9, 0.9)

	# --- boss clearing (north) ---
	arches.append(_place("RuinArch", 0.0, -23.5, 0.0))
	_add_cyl(Vector3(-2.15, 0.0, -23.5), 0.95, 4.6)
	_add_cyl(Vector3(2.15, 0.0, -23.5), 0.95, 4.6)
	_add_light(Vector3(0.0, 2.7, -23.5), WARM, 1.65, 7.2)
	_place("RuinPillarB", -6.4, -28.0, 0.3, 1.05)
	_add_cyl(Vector3(-6.4, 0.0, -28.0), 0.76, 3.4)
	_place("RuinPillarA", 6.4, -28.0, -0.2, 1.05)
	_add_cyl(Vector3(6.4, 0.0, -28.0), 0.76, 3.0)
	_place("RuinPillarA", -6.4, -34.8, 0.8, 1.08)
	_add_cyl(Vector3(-6.4, 0.0, -34.8), 0.76, 3.0)
	_place("RuinPillarB", 6.4, -34.8, -0.7, 1.05)
	_add_cyl(Vector3(6.4, 0.0, -34.8), 0.76, 3.4)
	_add_light(Vector3(-5.9, 1.9, -28.0), TEAL, 1.2, 6.4, false)
	_add_light(Vector3(5.9, 1.9, -28.0), TEAL, 1.2, 6.4, false)
	_add_light(Vector3(-5.9, 1.9, -34.8), WARM, 1.15, 6.4)
	_add_light(Vector3(5.9, 1.9, -34.8), WARM, 1.15, 6.4)
	_place("DeadTree", 0.6, -37.8, 0.2, 1.15, true)
	_add_cyl(Vector3(0.6, 0.0, -37.8), 0.75, 3.6)
	_place("CliffPillar", 10.8, -35.6, 0.5, 1.28)
	_add_cyl(Vector3(10.8, 0.0, -35.6), 1.3, 4.2)
	_place("CliffPillar", -10.6, -34.6, 2.4, 1.12)
	_add_cyl(Vector3(-10.6, 0.0, -34.6), 1.2, 3.8)
	_place("FallenLog", -8.4, -25.6, 0.5, 0.9)
	_place("RootCluster", 8.8, -26.6, 1.5, 0.95)
	_place("RockA", -9.0, -31.6, 2.0, 0.85)
	_place("RockB", 9.4, -31.0, 0.8, 0.95)
	_place("MushroomCluster", -4.3, -25.5, 0.5, 1.2)
	_place("MushroomCluster", 3.4, -26.6, 1.4, 1.0)
	_place("Stump", -9.6, -29.2, 1.0, 0.95)

	# --- landmark cliffs in the valley ---
	_place("CliffWallB", -24.2, 6.5, deg_to_rad(64.0), 1.05)
	_add_cyl(Vector3(-24.0, 0.0, 6.4), 2.5, 4.0)
	_place("RockC", -22.0, 4.6, 0.3, 1.0)

	# --- stream rocks (no collision, wading is allowed) ---
	_place("RockB", -6.2, 1.6, 0.6, 0.85)
	_place("RockA", 10.8, -0.2, 1.8, 0.8)
	_place("RockB", 19.6, -5.6, 0.2, 0.9)

	# --- outer valley cliff ring ---
	var cliff_z := [-36.0, -27.0, -18.0, -9.0, 0.0, 9.0, 18.0, 27.0]
	for i in cliff_z.size():
		var z: float = cliff_z[i]
		var name := "CliffWallA" if i % 2 == 0 else "CliffWallB"
		var sc := 1.08 if i % 3 == 0 else 0.96
		_place(name, -30.9, z + 0.8, deg_to_rad(90.0), sc)
		_place("CliffWallB" if i % 2 == 0 else "CliffWallA", 30.9, z - 1.2, deg_to_rad(-90.0), sc)
	for x in [-24.0, -15.5, -7.0, 7.0, 15.5, 24.0]:
		_place("CliffWallA" if int(x) % 2 == 0 else "CliffWallB", x, -42.8, 0.0, 1.05)
	for x in [-25.0, -17.5, 17.5, 25.0]:
		_place("CliffWallB" if int(x) % 2 != 0 else "CliffWallA", x, 39.0, PI, 1.0)
	_place("CliffWallA", -36.0, 36.0, deg_to_rad(135.0), 1.05)
	_place("CliffWallA", 36.0, 36.0, deg_to_rad(-135.0), 1.05)
	for spot in [[-31.2, -39.5, 0.4], [31.2, -39.5, 2.2], [-31.4, 31.6, 1.2], [31.4, 31.6, 3.0]]:
		_place("CliffPillar", spot[0], spot[1], spot[2], 1.15)

func _build_rings() -> void:
	_make_ring(Vector3(-15.0, 0.0, 12.0), 15.5, SICK_RING)
	_make_ring(Vector3(11.5, 0.0, -15.5), 15.5, SICK_RING)
	_make_ring(Vector3(-15.0, 0.0, -14.5), 15.5, SICK_RING)
	_make_ring(Vector3(0.0, 0.0, -31.5), 21.0, BOSS_RING)

func _make_ring(pos: Vector3, plane_size: float, color: Color) -> void:
	var plane := PlaneMesh.new()
	plane.size = Vector2(plane_size, plane_size)
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = MARKER_TEX
	mat.albedo_color = color
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	mat.disable_receive_shadows = true
	mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var node := MeshInstance3D.new()
	node.mesh = plane
	node.material_override = mat
	node.position = pos + Vector3(0.0, 0.075, 0.0)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)
	_zone_mats.append(mat)

func heal_zone(z: int) -> void:
	if z < 0 or z >= 3:
		return
	var mat: StandardMaterial3D = _zone_mats[z]
	var tw := create_tween()
	tw.tween_property(mat, "albedo_color", HEALED_RING, 0.45)
	tw.tween_interval(1.1)
	tw.tween_property(mat, "albedo_color:a", 0.0, 1.6)

func heal_all() -> void:
	for mat in _zone_mats:
		var tw := create_tween()
		tw.tween_property(mat, "albedo_color", HEALED_RING, 0.5)
		tw.tween_interval(0.7)
		tw.tween_property(mat, "albedo_color:a", 0.0, 1.9)

func open_arena() -> void:
	if _zone_mats.size() > 3:
		var mat: StandardMaterial3D = _zone_mats[3]
		var tw := create_tween()
		tw.tween_property(mat, "albedo_color", ANGER_RING, 0.8)

# ---------------------------------------------------------------- forest scatter
func _scatter_pines() -> void:
	var variants := ["PineA", "PineB", "PineC"]
	var placed: Array[Vector2] = []
	var inner := 0
	var tries := 0
	while inner < 46 and tries < 9000:
		tries += 1
		var x := rng.randf_range(-26.2, 26.2)
		var z := rng.randf_range(-38.0, 31.0)
		if not _tree_spot_ok(x, z, 2.5):
			continue
		var p := Vector2(x, z)
		var ok := true
		for q in placed:
			if p.distance_to(q) < 3.2:
				ok = false
				break
		if not ok:
			continue
		placed.append(p)
		inner += 1
		var kind: String = variants[rng.randi() % variants.size()]
		var s := rng.randf_range(0.78, 1.16)
		_place(kind, x, z, rng.randf() * TAU, s, true)
		_add_cyl(Vector3(x, 0.0, z), 0.4 * s, 3.2 * s)

	var outer_xf := {"PineA": [], "PineB": [], "PineC": []}
	var outer_placed: Array[Vector2] = []
	var outer := 0
	tries = 0
	while outer < 150 and tries < 16000:
		tries += 1
		var x := rng.randf_range(-45.0, 45.0)
		var z := rng.randf_range(-54.0, 45.0)
		if x > -28.8 and x < 28.8 and z > -41.0 and z < 34.6:
			continue  # that is the inner valley, handled above
		if x > -11.5 and x < 11.5 and z > 33.5:
			continue  # keep the camera corridor behind the gate clear
		if _dist_path(x, z) < 1.8:
			continue
		if _dist_stream(x, z) < STREAM_INNER + STREAM_BANK + 0.9:
			continue
		if _in_footprint(x, z, 0.8):
			continue
		var p := Vector2(x, z)
		var ok := true
		for q in placed:
			if p.distance_to(q) < 2.5:
				ok = false
				break
		if ok:
			for q in outer_placed:
				if p.distance_to(q) < 2.6:
					ok = false
					break
		if not ok:
			continue
		outer_placed.append(p)
		outer += 1
		var kind: String = variants[rng.randi() % variants.size()]
		var s := rng.randf_range(0.92, 1.42)
		var basis := Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * s)
		outer_xf[kind].append(Transform3D(basis, Vector3(x, 0.0, z)))
	for kind in variants:
		_make_multimesh(kind, outer_xf[kind], false)

func _scatter_bushes() -> void:
	var placed: Array[Vector2] = []
	var tries := 0
	while placed.size() < 38 and tries < 6000:
		tries += 1
		var x := rng.randf_range(-27.0, 27.0)
		var z := rng.randf_range(-39.0, 32.5)
		if _height(x, z) < -0.04:
			continue
		if _dist_path(x, z) < 1.95:
			continue
		if _in_footprint(x, z, 0.7):
			continue
		var p := Vector2(x, z)
		var ok := true
		for c in CLEARINGS:
			var center: Vector2 = c[0]
			var radius: float = c[1]
			if p.distance_to(center) < radius - 0.6:
				ok = false
				break
		if ok:
			for q in placed:
				if p.distance_to(q) < 2.1:
					ok = false
					break
		if not ok:
			continue
		placed.append(p)
		var kind := "BushA" if rng.randf() < 0.65 else "BushB"
		_place(kind, x, z, rng.randf() * TAU, rng.randf_range(0.9, 1.55))

func _make_multimesh(mesh_name: String, xforms: Array, shadows: bool) -> void:
	if xforms.is_empty():
		return
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.mesh = _kit[mesh_name]
	multi.instance_count = xforms.size()
	for i in xforms.size():
		multi.set_instance_transform(i, xforms[i])
	var node := MultiMeshInstance3D.new()
	node.multimesh = multi
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)

func _under_spot_ok(kind: String, x: float, z: float) -> bool:
	var h := _height(x, z)
	if kind == "reed":
		if h > 0.02 or h < -0.5:
			return false
		for b in BRIDGES:
			var bp: Vector2 = b.pos
			if Vector2(x, z).distance_to(bp) < 3.0:
				return false
		return true
	if _in_footprint(x, z, 0.35):
		return false
	match kind:
		"grass":
			return h > -0.03 and _dist_path(x, z) > 1.15
		"fern":
			return h > -0.04 and _dist_path(x, z) > 1.5
		"flower":
			return h > -0.015 and _dist_path(x, z) > 1.45
		"mushroom":
			return h > -0.02 and _dist_path(x, z) > 1.6
	return false

func _scatter_multi(mesh_name: String, count: int, kind: String, sc_min := 0.8, sc_max := 1.3,
		shadows := false, center := Vector2.INF, rmin := 0.0, rmax := 0.0) -> void:
	var xforms: Array[Transform3D] = []
	var tries := 0
	var max_tries := count * 130 + 500
	while xforms.size() < count and tries < max_tries:
		tries += 1
		var x: float
		var z: float
		var y: float
		var s: float
		if kind == "reed":
			if rng.randf() < 0.36:
				var ang := rng.randf() * TAU
				var rr := POND_RADIUS + rng.randf_range(1.3, 2.05)
				x = POND_CENTER.x + cos(ang) * rr
				z = POND_CENTER.y + sin(ang) * rr
			else:
				var idx := rng.randi_range(0, STREAM.size() - 2)
				var a: Vector2 = STREAM[idx]
				var b: Vector2 = STREAM[idx + 1]
				var along := a.lerp(b, rng.randf())
				var dir := (b - a).normalized()
				var side := rng.randf_range(1.3, 1.95) * (1.0 if rng.randf() < 0.5 else -1.0)
				x = along.x - dir.y * side
				z = along.y + dir.x * side
			if x < -30.0 or x > 29.0 or z < -41.0 or z > 35.0:
				continue
			if not _under_spot_ok("reed", x, z):
				continue
			y = _height(x, z) - 0.04
			s = rng.randf_range(sc_min, sc_max)
		else:
			if center != Vector2.INF:
				var ang2 := rng.randf() * TAU
				var rr2 := sqrt(rng.randf()) * rmax
				if rr2 < rmin:
					rr2 = rng.randf_range(rmin, rmax)
				x = center.x + cos(ang2) * rr2
				z = center.y + sin(ang2) * rr2
			else:
				x = rng.randf_range(-29.0, 29.0)
				z = rng.randf_range(-40.0, 33.5)
			if not _under_spot_ok(kind, x, z):
				continue
			y = _height(x, z)
			s = rng.randf_range(sc_min, sc_max)
		var basis := Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * s)
		xforms.append(Transform3D(basis, Vector3(x, y, z)))
	_make_multimesh(mesh_name, xforms, shadows)

func _scatter_undergrowth() -> void:
	var grove := Vector2(-15.0, 12.0)
	var falls := Vector2(11.5, -15.5)
	var hollow := Vector2(-15.0, -14.5)
	var arena := Vector2(0.0, -31.5)
	var start := Vector2(0.0, 26.5)

	# grass tufts
	_scatter_multi("GrassTuft", 620, "grass", 0.8, 1.55, false)
	_scatter_multi("GrassTuft", 170, "grass", 0.75, 1.35, false, grove, 3.6, 9.6)
	_scatter_multi("GrassTuft", 150, "grass", 0.75, 1.35, false, hollow, 3.6, 9.2)
	_scatter_multi("GrassTuft", 130, "grass", 0.75, 1.35, false, falls, 3.6, 9.2)
	_scatter_multi("GrassTuft", 90, "grass", 0.75, 1.3, false, start, 2.2, 6.6)

	# ferns
	_scatter_multi("FernA", 92, "fern", 0.85, 1.45, false)
	_scatter_multi("FernB", 84, "fern", 0.8, 1.35, false)
	_scatter_multi("FernA", 34, "fern", 0.8, 1.3, false, hollow, 3.0, 8.6)
	_scatter_multi("FernB", 30, "fern", 0.8, 1.3, false, falls, 3.0, 8.6)

	# purple flowers (the signature flower of the valley)
	_scatter_multi("PurpleFlower", 38, "flower", 0.78, 1.18, false)
	_scatter_multi("PurpleFlower", 46, "flower", 0.78, 1.2, false, grove, 2.4, 9.0)
	_scatter_multi("PurpleFlower", 20, "flower", 0.74, 1.12, false, hollow, 2.6, 8.2)
	_scatter_multi("PurpleFlower", 20, "flower", 0.74, 1.12, false, falls, 2.6, 8.4)

	# small pale flowers
	_scatter_multi("WhiteFlowers", 46, "flower", 0.78, 1.2, false)
	_scatter_multi("WhiteFlowers", 24, "flower", 0.78, 1.18, false, start, 2.2, 6.6)
	_scatter_multi("WhiteFlowers", 22, "flower", 0.78, 1.18, false, arena, 2.8, 9.0)

	# mushrooms
	_scatter_multi("MushroomCluster", 26, "mushroom", 0.72, 1.2, false)
	_scatter_multi("MushroomCluster", 18, "mushroom", 0.75, 1.25, false, grove, 2.2, 8.8)
	_scatter_multi("MushroomCluster", 18, "mushroom", 0.72, 1.2, false, hollow, 2.2, 8.8)
	_scatter_multi("MushroomCluster", 16, "mushroom", 0.72, 1.2, false, falls, 2.2, 8.2)

	# reeds along the stream and around the pond
	_scatter_multi("RiverReeds", 125, "reed", 0.85, 1.38, false)

# ---------------------------------------------------------------- atmosphere
func _build_mist() -> void:
	_mist_quad = QuadMesh.new()
	_mist_quad.size = Vector2(6.4, 2.5)
	_mist_mat = StandardMaterial3D.new()
	_mist_mat.albedo_texture = MIST_TEX
	_mist_mat.albedo_color = Color(0.68, 0.79, 0.77, 0.19)
	_mist_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_mist_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_mist_mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	_mist_mat.billboard_keep_scale = true
	_mist_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_mist_mat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	_mist_mat.disable_receive_shadows = true
	_mist_mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var patches := [
		# waterfall pool
		[13.2, 0.75, -7.0, 1.35], [18.6, 0.95, -10.4, 1.25], [17.0, 0.65, -5.2, 1.0],
		[21.6, 1.25, -12.0, 1.35], [20.0, 0.9, -14.8, 1.1],
		# stream
		[-20.0, 0.55, 2.5, 0.95], [-8.2, 0.6, 2.5, 1.0], [-2.4, 0.55, 0.9, 0.9],
		[4.9, 0.6, 0.7, 1.0], [11.0, 0.7, -1.4, 1.0],
		# clearings
		[-15.0, 0.8, 12.0, 1.45], [-19.8, 0.6, 10.6, 1.05],
		[-15.0, 0.85, -14.5, 1.55], [-10.8, 0.7, -18.2, 1.15], [-19.0, 0.75, -11.6, 1.15],
		[11.5, 0.8, -15.5, 1.4], [8.0, 0.65, -20.4, 1.1],
		# boss clearing and start
		[0.0, 1.05, -31.5, 1.7], [-5.2, 0.8, -27.6, 1.15], [5.2, 0.85, -35.0, 1.2],
		[0.0, 0.55, 22.8, 1.05],
	]
	for i in patches.size():
		var p: Array = patches[i]
		var node := MeshInstance3D.new()
		node.mesh = _mist_quad
		node.material_override = _mist_mat
		node.position = Vector3(p[0], p[1], p[2])
		node.scale = Vector3.ONE * float(p[3])
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(node)
		_mist.append(node)
		_mist_base.append(node.position)

func _build_fireflies() -> void:
	_fireflies.append(Fx.twinkle(self, Vector3(-15.0, 0.95, 12.0), Vector3(5.6, 0.5, 4.6), Color(1.0, 0.86, 0.45), 14, 0.16))
	_fireflies.append(Fx.twinkle(self, Vector3(-15.0, 0.95, -14.5), Vector3(5.2, 0.5, 4.6), Color(0.55, 1.0, 0.86), 12, 0.15))
	_fireflies.append(Fx.twinkle(self, Vector3(17.0, 1.05, -7.5), Vector3(4.2, 0.5, 3.6), Color(0.78, 1.0, 0.72), 11, 0.14))
	_fireflies.append(Fx.twinkle(self, Vector3(0.0, 1.05, -31.5), Vector3(6.2, 0.6, 5.0), Color(1.0, 0.8, 0.45), 14, 0.16))
	_fireflies.append(Fx.twinkle(self, Vector3(0.0, 0.95, 24.0), Vector3(4.2, 0.5, 5.6), Color(1.0, 0.9, 0.5), 10, 0.13))

## Toggles expensive lighting/atmosphere from the settings screen.
func apply_quality(shadows: bool, fx: bool) -> void:
	if sun:
		sun.shadow_enabled = shadows
	_fx_enabled = fx
	for node in _mist:
		node.visible = fx
	for node in _fireflies:
		node.visible = fx
		node.emitting = fx

func _process(delta: float) -> void:
	_time += delta
	if _fx_enabled:
		for i in _mist.size():
			var base := _mist_base[i]
			var ph := i * 1.37
			_mist[i].position = base + Vector3(sin(_time * 0.06 + ph) * 1.15, sin(_time * 0.13 + ph * 2.0) * 0.12,
				cos(_time * 0.05 + ph) * 0.7)
	for i in _lanterns.size():
		var light := _lanterns[i]
		light.light_energy = _lantern_energy[i] * (0.93 + 0.07 * sin(_time * 3.3 + i * 1.9))
