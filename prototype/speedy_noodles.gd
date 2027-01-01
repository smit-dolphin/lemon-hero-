extends "res://enemy.gd"
## Speedy Noodles, the wide spinning attacker: revs up with a ground ring, then
## whirls across the clearing with a 360 degree noodle spin. Jump or step out of
## the ring to avoid it. Movement and health come from enemy.gd. The model has no
## skeleton, so every limb and face part is animated here.

const WINDUP := 0.8
const SPIN_TIME := 1.05
const SPIN_RADIUS := 2.3
const SPIN_HEIGHT := 1.0
const SPIN_TURN := 17.0  # radians per second of mesh spin (~2.7 turns a second)

var stride := 0.0
var blink := 1.5
var hurt_face := 0.0
var charge := 0.0  # 0 to 1 while revving up a spin
var spinning := false
var spin_time := 0.0
var spin_hit := false
var spin_ghost := 0.0
var spin_dust := 0.0
var mesh_rest_y := PI
var parts := {}
var rest := {}
var rest_rot := {}

# Spin attack effects (built once, shown only during the attack).
var spin_fx := Node3D.new()
var spin_pivot := Node3D.new()
var spin_disc: MeshInstance3D
var spin_edge: MeshInstance3D
var spin_disc_mat: StandardMaterial3D
var spin_edge_mat: StandardMaterial3D
var spin_hoops: Array[MeshInstance3D] = []
var spin_hoop_mats: Array[StandardMaterial3D] = []
var spin_hoop_base: Array[float] = []
var spin_swirl: CPUParticles3D

func _ready() -> void:
	super()
	for part in ["EyeL", "EyeR", "HappyL", "HappyR", "HurtL", "HurtR", "Smile", "MouthOpen",
			"Brows", "FootL", "FootR", "HandL", "HandR"]:
		parts[part] = mesh.get_node(part)
		rest[part] = parts[part].position
		rest_rot[part] = parts[part].rotation
	mesh_rest_y = mesh.rotation.y
	_build_spin_fx()
	_face(false, false, false, 1.0)

func hit(damage: int, knock: Vector3) -> void:
	if not cured and not is_dizzy():
		hurt_face = 0.32
	super(damage, knock)
	if is_dizzy():
		_cancel_spin()

func cure() -> void:
	_cancel_spin()
	super()

## enemy.gd's simple limb swing is replaced by _animate().
func _animate_limbs() -> void:
	pass

func _physics_process(delta: float) -> void:
	var was_loading := windup > 0.0
	super(delta)
	if windup > 0.0 and not was_loading:
		windup = WINDUP  # longer, readable telegraph before the wide spin
	if not cured:
		model.scale.y = 1.0  # squash and stretch is done on mesh instead
	_animate(delta)
	_update_spin_fx(delta)

func _strike(_hero: Node3D, _dir: Vector3, _dist: float, _height: float) -> void:
	_start_spin()

## enemy.gd hands control to this while the spin is active.
func _override_ai(delta: float, _hero: Node3D, to: Vector3, dist: float, height: float) -> bool:
	if not spinning:
		return false
	spin_time += delta
	var progress := clampf(spin_time / SPIN_TIME, 0.0, 1.0)
	var horiz := Vector3(to.x, 0, to.z)
	# Drift toward the hero, slowing down as the spin winds out.
	var drift := lerpf(2.6, 0.9, progress)
	if horiz.length() > 1.1:
		velocity = horiz.normalized() * drift
	else:
		velocity = Vector3.ZERO
	mesh.rotation.y = mesh_rest_y + spin_time * SPIN_TURN
	mesh.position.y = sin(spin_time * 26.0) * 0.06
	if not spin_hit and spin_time > 0.05 and height < SPIN_HEIGHT and dist + radius <= SPIN_RADIUS:
		spin_hit = true
		_hero.hurt()
	spin_ghost -= delta
	if spin_ghost <= 0.0:
		spin_ghost = 0.14
		Fx.ghost(main, mesh, Fx.JUICE)
	spin_dust -= delta
	if spin_dust <= 0.0:
		spin_dust = 0.16
		var angle := randf() * TAU
		var off := Vector3(cos(angle), 0, sin(angle)) * SPIN_RADIUS * randf_range(0.55, 0.95)
		Fx.burst(main, position + off + Vector3(0, 0.14, 0), Fx.DUST, 8, 3.2, 0.34, "dot", false, 4.0, 0.42)
		Fx.burst(main, position + off + Vector3(0, 0.28, 0), Fx.JUICE, 4, 2.6, 0.2, "star", true, 3.0, 0.32)
	if spin_time >= SPIN_TIME:
		_end_spin()
	return true

func _start_spin() -> void:
	if spinning or cured or is_dizzy():
		return
	spinning = true
	spin_time = 0.0
	spin_hit = false
	spin_ghost = 0.0
	spin_dust = 0.0
	spin_fx.visible = true
	spin_pivot.rotation.y = 0.0
	spin_swirl.emitting = true
	spin_swirl.restart()
	Fx.ghost(main, mesh, Fx.JUICE)
	Fx.ring(main, position + Vector3(0, 0.12, 0), Fx.GOLD, 0.5, SPIN_RADIUS, 0.34)
	Fx.burst(main, position + Vector3(0, 0.16, 0), Fx.DUST, 22, 5.5, 0.36, "dot", false, 5.0, 0.46)
	Fx.burst(main, position + Vector3(0, 0.32, 0), Fx.JUICE, 14, 4.2, 0.24, "star", true, 4.0, 0.36)
	main.shake(0.12)

func _end_spin() -> void:
	if not spinning:
		return
	spinning = false
	spin_fx.visible = false
	spin_swirl.emitting = false
	flash_mat.albedo_color = Color(1, 1, 1, 0)
	mesh.rotation.y = mesh_rest_y
	mesh.position = Vector3.ZERO
	velocity = Vector3.ZERO
	retreat = 0.85
	cooldown = 1.5
	Fx.ring(main, position + Vector3(0, 0.12, 0), Fx.GOLD, SPIN_RADIUS, 0.6, 0.26)
	Fx.burst(main, position + Vector3(0, 0.24, 0), Fx.DUST, 20, 5.0, 0.34, "dot", false, 5.0, 0.46)
	Fx.burst(main, position + Vector3(0, 0.42, 0), Fx.JUICE, 16, 4.0, 0.26, "star", true, 4.0, 0.42)
	main.shake(0.07)

func _cancel_spin() -> void:
	if not spinning:
		return
	spinning = false
	spin_fx.visible = false
	spin_swirl.emitting = false
	flash_mat.albedo_color = Color(1, 1, 1, 0)
	mesh.rotation.y = mesh_rest_y
	mesh.position = Vector3.ZERO
	velocity = Vector3.ZERO
	cooldown = 1.5

# ---------------------------------------------------------------- spin effects
func _fx_mat(color: Color, additive: bool) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	if additive:
		m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.albedo_color = color
	return m

func _build_spin_fx() -> void:
	spin_fx.name = "SpinFX"
	spin_fx.visible = false
	add_child(spin_fx)

	# Ground danger disc + bright rim.
	var disc_mesh := CylinderMesh.new()
	disc_mesh.top_radius = 1.0
	disc_mesh.bottom_radius = 1.0
	disc_mesh.height = 0.02
	disc_mesh.radial_segments = 40
	spin_disc_mat = _fx_mat(Color(1.0, 0.36, 0.10, 0.18), false)
	spin_disc = MeshInstance3D.new()
	spin_disc.mesh = disc_mesh
	spin_disc.material_override = spin_disc_mat
	spin_disc.position.y = 0.04
	spin_disc.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	spin_fx.add_child(spin_disc)

	var edge_mesh := TorusMesh.new()
	edge_mesh.inner_radius = 0.93
	edge_mesh.outer_radius = 1.0
	edge_mesh.rings = 48
	edge_mesh.ring_segments = 8
	spin_edge_mat = _fx_mat(Color(1.0, 0.58, 0.16, 0.8), true)
	spin_edge = MeshInstance3D.new()
	spin_edge.mesh = edge_mesh
	spin_edge.material_override = spin_edge_mat
	spin_edge.position.y = 0.07
	spin_edge.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	spin_fx.add_child(spin_edge)

	# Three tilted vortex hoops that whirl around the noodles.
	spin_pivot.position.y = 0.5
	spin_fx.add_child(spin_pivot)
	var hoop_colors := [
		Color(1.0, 0.86, 0.40, 0.72),
		Color(1.0, 0.58, 0.16, 0.66),
		Color(1.0, 0.42, 0.12, 0.52),
	]
	var hoop_tilts := [
		Vector3(0.42, 0.0, 0.18),
		Vector3(-0.28, 0.5, 0.55),
		Vector3(0.95, 0.2, -0.35),
	]
	for i in 3:
		var hoop_mesh := TorusMesh.new()
		hoop_mesh.inner_radius = 0.88
		hoop_mesh.outer_radius = 1.0
		hoop_mesh.rings = 40
		hoop_mesh.ring_segments = 8
		var mat := _fx_mat(hoop_colors[i], true)
		var hoop := MeshInstance3D.new()
		hoop.mesh = hoop_mesh
		hoop.material_override = mat
		hoop.rotation = hoop_tilts[i]
		hoop.position.y = (i - 1) * 0.16
		hoop.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		spin_pivot.add_child(hoop)
		spin_hoops.append(hoop)
		spin_hoop_mats.append(mat)
		spin_hoop_base.append(SPIN_RADIUS * (0.80 - i * 0.06))

	# Orbiting golden sparkle swirl.
	spin_swirl = Fx._emitter("star", true, Fx.GOLD, 0.30)
	spin_swirl.position.y = 0.5
	spin_swirl.amount = 28
	spin_swirl.lifetime = 0.55
	spin_swirl.local_coords = true
	spin_swirl.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	spin_swirl.emission_sphere_radius = SPIN_RADIUS * 0.72
	spin_swirl.direction = Vector3(0, 0.3, 1)
	spin_swirl.spread = 180.0
	spin_swirl.initial_velocity_min = 0.6
	spin_swirl.initial_velocity_max = 1.6
	spin_swirl.tangential_accel_min = 16.0
	spin_swirl.tangential_accel_max = 22.0
	spin_swirl.radial_accel_min = 2.0
	spin_swirl.radial_accel_max = 5.0
	spin_swirl.gravity = Vector3(0, 0.9, 0)
	spin_swirl.emitting = false
	spin_fx.add_child(spin_swirl)

func _update_spin_fx(delta: float) -> void:
	if spinning:
		spin_fx.visible = true
		var pulse := 0.5 + 0.5 * sin(time * 30.0)
		var r := SPIN_RADIUS
		spin_disc.scale = Vector3(r, 1, r)
		spin_edge.scale = Vector3(r, 1, r)
		spin_disc_mat.albedo_color = Color(1.0, 0.34 + 0.12 * pulse, 0.10, 0.20 + 0.08 * pulse)
		spin_edge_mat.albedo_color = Color(1.0, 0.62, 0.18, 0.72 + 0.22 * pulse)
		spin_pivot.rotation.y += delta * 23.0
		spin_pivot.rotation.z = sin(spin_time * 9.0) * 0.08
		for i in spin_hoops.size():
			var s: float = spin_hoop_base[i] * (1.0 + 0.035 * sin(time * 24.0 + i * 1.7))
			spin_hoops[i].scale = Vector3(s, s, s)
			var c: Color = spin_hoop_mats[i].albedo_color
			c.a = 0.42 + 0.26 * (0.5 + 0.5 * sin(time * 26.0 + i * 2.1))
			spin_hoop_mats[i].albedo_color = c
		flash_mat.albedo_color = Color(1.0, 0.78, 0.30, 0.16 + 0.14 * pulse)
		return
	var loading := windup > 0.0 and not is_dizzy() and not being_scanned and not cured
	if loading:
		var c := clampf(1.0 - windup / WINDUP, 0.0, 1.0)
		# Ease out: the danger zone fills quickly so the player can react early.
		var ease_c := 1.0 - (1.0 - c) * (1.0 - c)
		var r := lerpf(0.55, SPIN_RADIUS, ease_c)
		var pulse := 0.5 + 0.5 * sin(time * (14.0 + 26.0 * c))
		spin_fx.visible = true
		spin_disc.scale = Vector3(r, 1, r)
		spin_edge.scale = Vector3(r, 1, r)
		spin_disc_mat.albedo_color = Color(1.0, 0.40, 0.12, 0.10 + 0.16 * ease_c + 0.05 * pulse)
		spin_edge_mat.albedo_color = Color(1.0, 0.62, 0.18, 0.45 + 0.40 * c + 0.15 * pulse)
		spin_pivot.rotation.y += delta * (4.0 + 16.0 * c)
		spin_pivot.rotation.z = 0.0
		spin_swirl.emitting = c > 0.45
		for i in spin_hoops.size():
			var s: float = spin_hoop_base[i] * (0.25 + 0.75 * ease_c)
			spin_hoops[i].scale = Vector3(s, s, s)
			var col: Color = spin_hoop_mats[i].albedo_color
			col.a = (0.12 + 0.5 * c) * (0.7 + 0.3 * pulse)
			spin_hoop_mats[i].albedo_color = col
		return
	if spin_fx.visible:
		spin_fx.visible = false
		spin_swirl.emitting = false

# ---------------------------------------------------------------- animation
func _animate(delta: float) -> void:
	stride += delta * 13.0
	blink -= delta
	if blink < -0.12:
		blink = randf_range(1.5, 3.8)
	hurt_face = maxf(hurt_face - delta, 0.0)

	var dizzy := is_dizzy() and not being_scanned
	var loading := windup > 0.0 and not dizzy and not being_scanned and not cured and not spinning
	var was_charging := charge > 0.0
	charge = 1.0 - windup / WINDUP if loading else 0.0
	var walking := 1.0 if not cured and Vector2(velocity.x, velocity.z).length() > 0.5 else 0.0
	var step := sin(stride) * walking
	var breathe := sin(time * 3.0) * (1.0 - walking)
	var whirl := clampf(spin_time / SPIN_TIME, 0.0, 1.0) if spinning else 0.0

	# Idle breathing, fast little waddle while chasing.
	var size := Vector3(1.0 - breathe * 0.012, 1.0 + breathe * 0.025 + absf(step) * 0.045, 1.0 - breathe * 0.012)
	var lean := Vector3(0.14 * walking, 0, step * 0.13)
	var arm_l := Vector3(step * 0.75, 0, 0.10 + breathe * 0.08)
	var arm_r := Vector3(-step * 0.75, 0, -0.10 - breathe * 0.08)
	var feet := [step * 0.95, -step * 0.95]
	var brow_lift := breathe * 0.004

	if loading:
		# Crouch, pull both arms back and tremble harder as the spin charges.
		size = Vector3(1.0 + charge * 0.10, 1.0 - charge * 0.16, 1.0 + charge * 0.06)
		lean = Vector3(-0.24 * charge, 0, sin(time * 42.0) * 0.035 * charge)
		arm_l = Vector3(1.15 * charge, 0, 0.55)
		arm_r = Vector3(1.15 * charge, 0, -0.55)
		feet = [-0.35 * charge, 0.35 * charge]
		brow_lift = -0.022 * charge
		flash_mat.albedo_color = Color(1.0, 0.86, 0.30, maxf(sin(charge * charge * 36.0), 0.0) * 0.62)
	elif was_charging and not spinning:
		flash_mat.albedo_color = Color(1, 1, 1, 0)
	if spinning:
		# Wide, flattened spin pose: arms flung out, feet tucked, body wobbling.
		var wobble := sin(spin_time * 30.0)
		size = Vector3(1.0 + 0.06 * absf(wobble), 1.0 - 0.07 + 0.02 * wobble, 1.0 + 0.06 * absf(wobble))
		lean = Vector3(0.10, 0, sin(spin_time * 17.0) * 0.12)
		arm_l = Vector3(0.0, 0, 1.50 + wobble * 0.10)
		arm_r = Vector3(0.0, 0, -1.50 - wobble * 0.10)
		feet = [-0.25, 0.25]
		brow_lift = -0.016
	if hurt_face > 0.0 and not cured and not spinning:
		var jolt := hurt_face / 0.32
		size = Vector3(1.0 + jolt * 0.05, 1.0 - jolt * 0.08, 1.0 + jolt * 0.08)
		lean = Vector3(-0.34 * jolt, 0, sin(time * 46.0) * 0.1 * jolt)
		arm_l = Vector3(-0.4, 0, 1.35)
		arm_r = Vector3(-0.4, 0, -1.35)
		brow_lift = 0.018 * jolt
	if dizzy:
		lean = Vector3(0.10, 0, sin(time * 8.0) * 0.10)
		arm_l = Vector3(sin(time * 7.0) * 0.3, 0, 1.0)
		arm_r = Vector3(-sin(time * 7.0) * 0.3, 0, -1.0)
		feet = [sin(time * 5.0) * 0.2, -sin(time * 5.0) * 0.2]
		brow_lift = 0.028 + sin(time * 6.0) * 0.008
	if cured:
		# Happy bounce and one-arm wave.
		var joy := sin(time * 6.0)
		size = Vector3(1.0 - joy * 0.02, 1.0 + joy * 0.04, 1.0 - joy * 0.02)
		lean = Vector3(0, 0, sin(time * 5.0) * 0.05)
		arm_l = Vector3(0, 0, 2.25 + sin(time * 9.0) * 0.35)
		arm_r = Vector3(0, 0, -0.5 - breathe * 0.15)
		feet = [0.0, 0.0]
		brow_lift = 0.006 * sin(time * 3.0)

	var blend := 1.0 - exp(-18.0 * delta)
	mesh.scale = mesh.scale.lerp(size, blend)
	mesh.rotation.x = lerpf(mesh.rotation.x, lean.x, blend)
	mesh.rotation.z = lerpf(mesh.rotation.z, lean.z, blend)
	parts.HandL.rotation = parts.HandL.rotation.lerp(arm_l, blend)
	parts.HandR.rotation = parts.HandR.rotation.lerp(arm_r, blend)
	for i in 2:
		var side: String = ["L", "R"][i]
		var foot: Node3D = parts["Foot" + side]
		foot.rotation.x = lerpf(foot.rotation.x, feet[i], blend)
		var up := maxf(cos(stride) * (1.0 if i == 0 else -1.0), 0.0) * 0.07 * walking
		foot.position.y = lerpf(foot.position.y, rest["Foot" + side].y + up, blend)

	var brow_target: Vector3 = rest.Brows + Vector3(0, brow_lift, 0.012 * charge)
	parts.Brows.position = parts.Brows.position.lerp(brow_target, blend)
	var brow_twist: Vector3 = rest_rot.Brows
	if dizzy:
		brow_twist = Vector3(rest_rot.Brows.x, rest_rot.Brows.y, rest_rot.Brows.z + sin(time * 6.0) * 0.16)
	elif hurt_face > 0.0 and not cured and not spinning:
		brow_twist = Vector3(rest_rot.Brows.x, rest_rot.Brows.y, rest_rot.Brows.z - 0.12)
	parts.Brows.rotation = parts.Brows.rotation.lerp(brow_twist, blend)

	var lids := 1.0 if blink > 0.0 else 0.12
	if loading or spinning:
		lids = 0.55
	_face(cured, dizzy or being_scanned or (hurt_face > 0.0 and not spinning), loading or spinning, lids)
	parts.MouthOpen.scale = Vector3.ONE * (1.0 + charge * 0.35 + (0.35 if spinning else 0.0) + 0.06 * sin(time * 34.0) * whirl)

## Swaps between the model's eye and mouth parts.
func _face(happy: bool, hurting: bool, shouting: bool, lids: float) -> void:
	for side in ["L", "R"]:
		parts["Eye" + side].visible = not happy and not hurting
		parts["Eye" + side].scale.y = lids
		parts["Happy" + side].visible = happy
		parts["Hurt" + side].visible = hurting and not happy
	var open := not happy and (hurting or shouting)
	parts.Smile.visible = not open
	parts.MouthOpen.visible = open
