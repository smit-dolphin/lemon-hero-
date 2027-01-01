extends RefCounted
## Code-driven animation for Lemon Hero and the Citrus Blade: idle, run, jump,
## land, dodge, attack, scan, hurt and cheer. The model has no skeleton.

const SHARPNESS := 18.0

var hero  # the hero.gd node
var time := 0.0
var stride := 0.0
var land := 0.0
var scan := 0.0
var hurt := 0.0
var cheer := 0.0
var glows: Array[StandardMaterial3D] = []
var foot_rest: Array[Vector3] = []
var face := {}
var face_rest := {}
var blink := 2.0
var glance := 0.0
var look := Vector2.ZERO

func _init(owner) -> void:
	hero = owner
	for foot: Node3D in hero.feet:
		foot_rest.append(foot.position)
	for part in ["EyeL", "EyeR", "HappyL", "HappyR", "HurtL", "HurtR", "Smile", "MouthOpen"]:
		face[part] = hero.mesh.get_node(part)
		face_rest[part] = face[part].position
	# Runtime copies of the blade materials, so the glow can pulse.
	for part: MeshInstance3D in hero.blade.find_children("*", "MeshInstance3D", true, false):
		for i in part.mesh.get_surface_count():
			var mat: StandardMaterial3D = part.mesh.surface_get_material(i)
			if mat.emission_enabled:
				var copy: StandardMaterial3D = mat.duplicate()
				part.set_surface_override_material(i, copy)
				glows.append(copy)

func update(delta: float, moving: float) -> void:
	time += delta
	land -= delta
	scan -= delta
	hurt -= delta
	cheer -= delta
	var run := clampf(moving, 0.0, 1.0)
	var grounded: bool = hero.is_on_floor()
	var swinging: bool = hero.swing != null and hero.swing.is_running()
	stride += delta * 12.0 * run
	var step := sin(stride) * run
	var breathe := sin(time * 2.6) * (1.0 - run)

	# Whole body: position, squash and stretch, lean.
	var lift := absf(step) * 0.09 + breathe * 0.006
	var size := Vector3(1.0 - breathe * 0.015, 1.0 + breathe * 0.025 + (absf(step) - 0.5 * run) * 0.07, 1.0 - breathe * 0.015)
	var lean := Vector3(-0.17 * run, 0.0, sin(stride) * 0.08 * run)
	var arm_r := Vector3(-step * 0.45, 0.0, -0.05 - breathe * 0.06)
	var arm_l := Vector3(step * 0.9, 0.0, 0.05 + breathe * 0.09)
	var feet := [Vector3(step * 0.9, 0, 0), Vector3(-step * 0.9, 0, 0)]
	var foot_lift := [maxf(cos(stride), 0.0) * 0.09 * run, maxf(-cos(stride), 0.0) * 0.09 * run]
	var blade_pose: Vector3 = hero.GRIP_TILT + Vector3(-step * 0.25 + breathe * 0.05, 0, sin(time * 1.7) * 0.04)
	var sway := sin(time * 0.8) * 0.12 * (1.0 - run)

	if not grounded:
		var rising: bool = hero.velocity.y > 0
		size = Vector3(0.9, 1.15, 0.9) if rising else Vector3(0.96, 1.07, 0.96)
		lean = Vector3(-0.1 if rising else 0.08, 0, 0)
		arm_r = Vector3(-0.3, 0, -0.9 if rising else -1.5)
		arm_l = Vector3(-0.3, 0, 0.9 if rising else 1.5)
		feet = [Vector3(0.7 if rising else -0.35, 0, 0), Vector3(0.35 if rising else -0.6, 0, 0)]
		foot_lift = [0.05, 0.05]
	elif land > 0:
		var squash := sin(PI * land / 0.22) * 0.25
		size = Vector3(1.0 + squash, 1.0 - squash, 1.0 + squash)
		arm_r.z -= squash * 2.0
		arm_l.z += squash * 2.0
	if hero.dodge_time > 0:
		size = Vector3(1.08, 0.84, 1.18)
		lean = Vector3(-0.55, 0, 0)
		arm_r = Vector3(1.1, 0, -0.4)
		arm_l = Vector3(1.1, 0, 0.4)
	if swinging:
		lean = Vector3(-0.2, 0, -0.16 if hero.combo == 2 else 0.16)
		arm_l = Vector3(0.6, 0, 0.9)
		feet = [Vector3(-0.5, 0, 0), Vector3(0.5, 0, 0)]
		if hero.combo == 3:
			lift += 0.25
	if scan > 0:
		lean = Vector3(-0.12, 0, 0)
		arm_l = Vector3(-1.35, -0.35, 0.1)
		feet = [Vector3(-0.3, 0, 0), Vector3(0.3, 0, 0)]
	elif cheer > 0 and grounded and run < 0.5:
		var hop := absf(sin(cheer * PI / 0.45))
		lift = hop * 0.35
		size = Vector3(1.05 - hop * 0.12, 0.93 + hop * 0.18, 1.05 - hop * 0.12)
		arm_r = Vector3(-0.4, 0, -2.0)
		arm_l = Vector3(-0.4, 0, 2.0)
		blade_pose = Vector3(0.5, 0, 2.0)  # stays upright while the arm is raised
		sway = 0.0
	if hurt > 0:
		lean = Vector3(0.45, 0, sin(time * 40.0) * 0.15)
		arm_r = Vector3(-0.8, 0, -1.4)
		arm_l = Vector3(-0.8, 0, 1.4)

	var blend := 1.0 - exp(-SHARPNESS * delta)
	var model: Node3D = hero.model
	model.position.y = lerpf(model.position.y, lift, blend)
	model.scale = model.scale.lerp(size, blend)
	model.rotation.x = lerpf(model.rotation.x, lean.x, blend)
	model.rotation.z = lerpf(model.rotation.z, lean.z, blend)
	for i in 2:
		var foot: Node3D = hero.feet[i]
		foot.rotation = foot.rotation.lerp(feet[i], blend)
		foot.position = foot.position.lerp(foot_rest[i] + Vector3(0, foot_lift[i], 0), blend)
	hero.free_arm.rotation = hero.free_arm.rotation.lerp(arm_l, blend)
	# The attack tween owns the sword arm while it is swinging.
	if not swinging:
		hero.mesh.rotation.y = lerp_angle(hero.mesh.rotation.y, PI + sway, blend)
		hero.arm.position = hero.arm.position.lerp(hero.arm_rest, blend)
		hero.arm.rotation = hero.arm.rotation.lerp(arm_r, blend)
		hero.blade.rotation = hero.blade.rotation.lerp(blade_pose, blend)
	_face(delta, run, swinging, grounded)
	for mat in glows:
		mat.emission_energy_multiplier = 1.8 if swinging else 0.9 + 0.35 * sin(time * 3.0)

## Blinks, glances at monsters, and changes expression with what the hero does.
func _face(delta: float, run: float, swinging: bool, grounded: bool) -> void:
	blink -= delta
	if blink < -0.14:
		# Now and then a quick double blink.
		blink = 0.12 if randf() < 0.2 else randf_range(1.8, 4.5)
	var lids := 1.0
	if blink < 0.0:
		lids = maxf(absf(blink + 0.07) / 0.07, 0.08)

	var happy := cheer > 0.0 and scan <= 0.0
	var hurting := hurt > 0.0
	var wide := 1.0
	var open := 0.0  # 0 is the closed smile, otherwise the size of the open mouth
	if swinging:
		lids = minf(lids, 0.72)  # determined
		open = 1.25 if hero.combo == 3 else 0.85
	elif not grounded:
		wide = 1.18
		open = 1.0
	elif hero.dodge_time > 0:
		lids = 0.35
	if scan > 0.0:
		wide = 1.15
		open = 0.45 + 0.08 * sin(time * 9.0)  # a curious "ooh"
	if hurting:
		open = 1.1
	elif happy:
		open = 1.15 + 0.15 * sin(time * 14.0)

	# Eyes: toward the nearest monster, otherwise an occasional look around.
	glance -= delta
	var foe: Node3D = hero._nearest(8.0)
	if foe:
		var to: Vector3 = hero.mesh.global_transform.basis.inverse() * (foe.global_position - hero.global_position)
		look = Vector2(clampf(to.normalized().x, -1.0, 1.0), 0.0)
		glance = 0.0
	elif run > 0.1:
		look = Vector2.ZERO
	elif glance <= 0.0:
		glance = randf_range(0.8, 2.2)
		look = Vector2.ZERO if randf() < 0.5 else Vector2(randf_range(-1.0, 1.0), randf_range(-0.6, 0.8))

	var blend := 1.0 - exp(-20.0 * delta)
	for side in ["L", "R"]:
		var eye: Node3D = face["Eye" + side]
		eye.visible = not happy and not hurting
		eye.position = eye.position.lerp(face_rest["Eye" + side] + Vector3(look.x * 0.014, look.y * 0.012, 0), blend)
		eye.scale = Vector3(wide, wide * lids, 1.0)
		face["Happy" + side].visible = happy and not hurting
		face["Hurt" + side].visible = hurting
	face.Smile.visible = open <= 0.0
	face.Smile.scale = Vector3.ONE * (1.0 + 0.04 * sin(time * 2.6))
	face.MouthOpen.visible = open > 0.0
	if open > 0.0:
		face.MouthOpen.scale = face.MouthOpen.scale.lerp(Vector3(open, open, 1.0), blend)
