extends "res://enemy.gd"
## Animation for the Vanela Gathiya model, also used by its reskins (Bhakharvadi, Masala Cup).
## Only monsters marked "heavy" flash and fire one big gathiya.
## Movement and health come from enemy.gd. The animation is here; the model has no skeleton.

const Shot := preload("res://shot.gd")
const Boomerang := preload("res://boomerang.gd")

const WINDUP := 1.2
const RELOAD := 3.2
const RECOIL := 0.35

var stride := 0.0
var blink := 1.5
var recoil := 0.0
var hurt_face := 0.0
var charge := 0.0  # 0 to 1 while the shot is loading
var parts := {}
var rest := {}

func _ready() -> void:
	super()
	for part in ["EyeL", "EyeR", "HappyL", "HappyR", "HurtL", "HurtR", "Smile", "MouthOpen",
			"Brows", "Tail", "FootL", "FootR", "HandL", "HandR"]:
		parts[part] = mesh.get_node(part)
		rest[part] = parts[part].position
	_face(false, false, false, 1.0)

func hit(damage: int, knock: Vector3) -> void:
	if not cured and not is_dizzy():
		hurt_face = 0.35
	super(damage, knock)

## enemy.gd's simple limb swing is replaced by _animate().
func _animate_limbs() -> void:
	pass

func _physics_process(delta: float) -> void:
	var was_loading := windup > 0.0
	super(delta)
	if data.get("heavy", false) and windup > 0.0 and not was_loading:
		windup = WINDUP  # a slow, readable warning before the big shot
		cooldown = RELOAD
	if not cured:
		model.scale.y = 1.0  # the inflate below replaces enemy.gd's stretch
	_animate(delta)

func _strike(hero: Node3D, dir: Vector3, dist: float, height: float) -> void:
	recoil = RECOIL
	if data.get("boomerang", false):
		_throw_cup(hero, dir, dist)
		return
	if not data.get("heavy", false):
		super(hero, dir, dist, height)
		return
	var shot := Shot.new()
	shot.position = position + Vector3(0, 0.75, 0) + dir * 0.7
	shot.velocity = dir * 7.5
	shot.life = 2.2
	shot.reach = 1.1
	shot.hero = hero
	main.add_child(shot)
	# One fat, twisted gathiya made of overlapping rolls, tumbling as it flies.
	var stick := Node3D.new()
	shot.add_child(stick)
	var roll := CapsuleMesh.new()
	roll.radius = 0.17
	roll.height = 0.5
	for i in 5:
		var piece := S.add(stick, roll, Color(0.96, 0.70, 0.18),
			Vector3((i - 2) * 0.19, sin(i * 2.1) * 0.07, cos(i * 2.1) * 0.07))
		piece.rotation = Vector3(i * 0.7, 0, PI / 2 + (0.35 if i % 2 else -0.35))
	stick.create_tween().set_loops().tween_property(stick, "rotation", Vector3(TAU, TAU, 0), 0.6).from(Vector3.ZERO)
	Fx.twinkle(shot, Vector3.ZERO, Vector3(0.3, 0.2, 0.2), Fx.GOLD, 10, 0.25)
	Fx.burst(main, shot.position, Fx.GOLD, 14, 4.0, 0.3, "star", true, 4.0, 0.35)
	main.shake(0.08)

func _throw_cup(hero: Node3D, dir: Vector3, dist: float) -> void:
	var cup := Boomerang.new()
	cup.position = position + Vector3(0, 0.75, 0)
	cup.direction = dir
	cup.distance = dist + radius  # the far end of the throw is where the hero stands
	cup.hero = hero
	cup.thrower = self
	main.add_child(cup)

func _animate(delta: float) -> void:
	stride += delta * 10.0
	blink -= delta
	if blink < -0.12:
		blink = randf_range(1.6, 4.0)
	recoil = maxf(recoil - delta, 0.0)
	hurt_face = maxf(hurt_face - delta, 0.0)

	var dizzy := is_dizzy() and not being_scanned
	var loading := windup > 0.0 and not dizzy and not being_scanned and not cured
	var was_charging := charge > 0.0
	charge = 1.0 - windup / WINDUP if loading else 0.0
	var walking := 1.0 if not cured and Vector2(velocity.x, velocity.z).length() > 0.5 else 0.0
	var step := sin(stride) * walking
	var breathe := sin(time * 3.0) * (1.0 - walking)

	# Idle breathing, walking waddle.
	var size := Vector3(1.0 - breathe * 0.012, 1.0 + breathe * 0.025 + absf(step) * 0.04, 1.0 - breathe * 0.012)
	var lean := Vector3(0.1 * walking, 0, step * 0.11)
	var arm_l := Vector3(step * 0.6, 0, 0.08 + breathe * 0.08)
	var arm_r := Vector3(-step * 0.6, 0, -0.08 - breathe * 0.08)
	var feet := [step * 0.8, -step * 0.8]
	var wag := sin(time * 4.0) * 0.3

	if loading:
		# Puffs up, leans back, pulls both fists up and trembles harder and harder.
		size = Vector3(1.0 + charge * 0.18, 1.0 + charge * 0.08, 1.0 + charge * 0.18)
		lean = Vector3(-0.28 * charge, 0, sin(time * 38.0) * 0.05 * charge)
		arm_l = Vector3(-1.5 * charge, 0, 0.5)
		arm_r = Vector3(-1.5 * charge, 0, -0.5)
		feet = [-0.25, 0.25]
		wag = sin(time * 22.0) * 0.45
		flash_mat.albedo_color = Color(1.0, 0.85, 0.3, maxf(sin(charge * charge * 40.0), 0.0) * 0.65)
	elif was_charging:
		flash_mat.albedo_color = Color(1, 1, 1, 0)
	if recoil > 0.0:
		var kick := sin(PI * recoil / RECOIL)
		size = Vector3(1.0 - kick * 0.08, 1.0 - kick * 0.12, 1.0 + kick * 0.15)
		lean = Vector3(0.4 * kick, 0, 0)
		arm_l = Vector3(-1.3, 0, 0.9)
		arm_r = Vector3(-1.3, 0, -0.9)
	if dizzy:
		arm_l = Vector3(sin(time * 7.0) * 0.3, 0, 0.9)
		arm_r = Vector3(-sin(time * 7.0) * 0.3, 0, -0.9)
		wag = sin(time * 2.0) * 0.15
	if hurt_face > 0.0 and not cured:
		lean.x = -0.3
		arm_l = Vector3(-0.6, 0, 1.2)
		arm_r = Vector3(-0.6, 0, -1.2)
	if cured:
		# Happy wave.
		arm_l = Vector3(0, 0, 2.3 + sin(time * 9.0) * 0.3)
		arm_r = Vector3(0, 0, -0.5 - breathe * 0.15)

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
	parts.Tail.rotation.y = wag
	parts.Brows.position = rest.Brows + Vector3(0, -0.03 * charge, 0.012 * charge)

	var lids := 1.0 if blink > 0.0 else 0.12
	_face(cured, dizzy or being_scanned or hurt_face > 0.0, loading or recoil > 0.0, lids)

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
	parts.MouthOpen.scale = Vector3.ONE * (1.0 + charge * 0.5)
