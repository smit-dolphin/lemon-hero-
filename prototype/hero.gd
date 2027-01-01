extends CharacterBody3D
## Lemon Hero: move, jump, dodge, 3-hit combo with the Citrus Blade, and scan.

const S := preload("res://shapes.gd")
const Clay := preload("res://clay.gd")
const Fx := preload("res://effects.gd")
const Anim := preload("res://hero_anim.gd")
const Scanner := preload("res://scanner.gd")
const MODEL := preload("res://assets/models/lemon_hero_toy.glb")
const BLADE := preload("res://assets/models/blade.glb")
## The palm and the scanner, measured from each arm's shoulder.
const GRIP := Vector3(-0.145, -0.175, 0.07)
const GRIP_TILT := Vector3(0.3, 0, 0.3)
const WRIST := Vector3(0.215, -0.06, 0.12)
const SPEED := 7.0
const JUMP := 9.0
const GRAVITY := 24.0
const SCAN_RANGE := 6.0

var main: Node3D
var hearts := 5
var model := Node3D.new()
var arm: Node3D
var free_arm: Node3D
var feet: Array[Node3D] = []
var facing := Vector3.BACK
var combo := 0
var combo_time := 0.0
var cooldown := 0.0
var dodge_time := 0.0
var safe_time := 0.0
var anim: Anim
var scanner: Scanner
var mesh: Node3D
var blade: Node3D
var trail: Fx.Trail
var swing: Tween
var swing_time := 0.0
var arm_rest := Vector3.ZERO
var ghost_time := 0.0
var step_time := 0.0
var was_on_floor := true

func _ready() -> void:
	collision_layer = 2
	collision_mask = 1
	var shape := CapsuleShape3D.new()
	shape.radius = 0.45
	shape.height = 1.2
	S.collider(self, shape, Vector3(0, 0.6, 0))
	add_child(model)
	mesh = MODEL.instantiate()
	mesh.rotation.y = PI  # face -Z, Godot's forward direction
	model.add_child(mesh)
	arm = mesh.get_node("HandR")
	free_arm = mesh.get_node("HandL")
	arm_rest = arm.position
	# The blade is a child of the right hand, so swinging the arm swings the sword.
	blade = BLADE.instantiate()
	blade.position = GRIP
	blade.rotation = GRIP_TILT
	arm.add_child(blade)
	Fx.twinkle(blade, Vector3(0, 0.55, 0), Vector3(0.1, 0.3, 0.05), Fx.GOLD, 9, 0.11)
	trail = Fx.Trail.new()
	add_child(trail)
	feet = [mesh.get_node("FootR"), mesh.get_node("FootL")]
	anim = Anim.new(self)

func _physics_process(delta: float) -> void:
	cooldown -= delta
	combo_time -= delta
	dodge_time -= delta
	safe_time -= delta
	var hud = main.hud
	if scanner:
		_hold_scan(delta)
		return
	var input: Vector2 = hud.move_vector()
	var move := Vector3(input.x, 0, input.y)
	if move.length() > 0.1:
		facing = move.normalized()
	if hud.pressed("dodge") and dodge_time < -0.4:
		dodge_time = 0.22
		safe_time = maxf(safe_time, 0.4)
		Fx.burst(main, position + Vector3(0, 0.15, 0), Fx.DUST, 12, 2.5, 0.35, "dot", false, 1.0, 0.4)
	var speed := SPEED
	if dodge_time > 0:
		move = facing
		speed = SPEED * 2.6
	velocity.x = move.x * speed
	velocity.z = move.z * speed
	velocity.y -= GRAVITY * delta
	if hud.pressed("jump") and is_on_floor():
		velocity.y = JUMP
		Fx.ring(main, position + Vector3(0, 0.15, 0), Color(1, 1, 0.85, 0.8), 0.3, 1.1)
	if hud.pressed("attack") and cooldown <= 0:
		_attack()
	var dizzy: Node3D = _nearest(SCAN_RANGE, true)
	hud.scan_ready = dizzy != null
	if hud.pressed("scan") and dizzy:
		Fx.ghost(main, model, Fx.CYAN)
		_start_scan(dizzy)
	move_and_slide()
	_animate(delta, move.length())
	_movement_effects(delta, move.length())

## The sword trail follows the blade every drawn frame while it swings.
func _process(delta: float) -> void:
	swing_time -= delta
	if swing_time > 0:
		var at := blade.global_transform
		trail.add(at * Vector3(0, 0.3, 0), at * Vector3(0, 0.84, 0))

func _movement_effects(delta: float, moving: float) -> void:
	var grounded := is_on_floor()
	if grounded and not was_on_floor:
		anim.land = 0.22
		Fx.burst(main, position + Vector3(0, 0.15, 0), Fx.DUST, 14, 2.5, 0.35, "dot", false, 2.0, 0.4)
	was_on_floor = grounded
	ghost_time -= delta
	if dodge_time > 0 and ghost_time <= 0:
		ghost_time = 0.06
		Fx.ghost(main, model, Fx.GOLD)
	step_time -= delta
	if grounded and moving > 0.1 and step_time <= 0:
		step_time = 0.24
		Fx.burst(main, position + Vector3(0, 0.12, 0), Fx.DUST, 4, 1.0, 0.22, "dot", false, 0.5, 0.4)

func _start_scan(target: Node3D) -> void:
	position = target.position + (position - target.position).normalized() * (target.radius + 1.5)
	position.y = maxf(position.y, 0.0)
	_face(target.position)
	velocity = Vector3.ZERO
	main.hud.scan_ready = false
	scanner = Scanner.new()
	scanner.hero = self
	scanner.target = target
	main.add_child(scanner)
	scanner.finished.connect(_end_scan)

## Stands still and holds the scanner on the monster until the scan completes.
func _hold_scan(delta: float) -> void:
	for action in ["attack", "jump", "dodge", "scan"]:
		main.hud.pressed(action)  # ignore taps while scanning
	velocity.x = 0.0
	velocity.z = 0.0
	velocity.y -= GRAVITY * delta
	move_and_slide()
	anim.scan = 0.2
	_animate(delta, 0.0)

func _end_scan() -> void:
	scanner = null
	safe_time = 0.4
	anim.cheer = 0.9

func _face(point: Vector3) -> void:
	var to := point - position
	facing = Vector3(to.x, 0, to.z).normalized()

func _nearest(reach: float, only_dizzy := false) -> Node3D:
	var best: Node3D = null
	for enemy in get_tree().get_nodes_in_group("infected"):
		if only_dizzy and not enemy.is_dizzy():
			continue
		var d: float = position.distance_to(enemy.position) - enemy.radius
		if d < reach:
			reach = d
			best = enemy
	return best

func _attack() -> void:
	combo = combo % 3 + 1 if combo_time > 0 else 1
	combo_time = 0.7
	cooldown = 0.45 if combo == 3 else 0.25
	var target := _nearest(3.5)
	if target:
		_face(target.position)
	for enemy in get_tree().get_nodes_in_group("infected"):
		var to: Vector3 = enemy.position - position
		to.y = 0
		if to.length() - enemy.radius < 1.9 and facing.dot(to.normalized()) > 0.3:
			if not enemy.is_dizzy():
				_hit_effect(enemy, combo == 3)
			enemy.hit(20 if combo == 3 else 10, facing * (9.0 if combo == 3 else 3.0))
	_swing()

## Hits 1 and 2 slash left and right; hit 3 is a full spin.
func _swing() -> void:
	var side := -1.0 if combo == 2 else 1.0
	var spin := combo == 3
	var time := 0.22 if spin else 0.14
	if swing:
		swing.kill()
	model.rotation.y = atan2(-facing.x, -facing.z)
	mesh.rotation.y = PI
	arm.position = arm_rest + Vector3(0, 0.02, 0.2)
	arm.rotation = Vector3(-1.1, -1.4 if spin else -1.4 * side, 0)
	blade.rotation = Vector3(2.65, 0, 0)  # blade points forward
	trail.points.clear()
	swing_time = time + 0.02
	swing = create_tween()
	if spin:
		swing.tween_property(mesh, "rotation:y", PI + TAU, time)
		Fx.ring(main, position + Vector3(0, 0.6, 0), Color(Fx.GOLD, 0.8), 0.6, 2.0, 0.3)
	else:
		swing.tween_property(arm, "rotation", Vector3(-1.1, 1.4 * side, 0), time)
	swing.tween_callback(func(): mesh.rotation.y = PI)
	swing.tween_property(arm, "rotation", Vector3.ZERO, 0.1)
	swing.parallel().tween_property(arm, "position", arm_rest, 0.1)
	swing.parallel().tween_property(blade, "rotation", GRIP_TILT, 0.1)

func _hit_effect(enemy: Node3D, heavy: bool) -> void:
	var at: Vector3 = enemy.position + Vector3(0, minf(enemy.data.tall * 0.55, 1.1), 0) - facing * enemy.radius
	Fx.burst(main, at, Fx.JUICE, 22 if heavy else 11, 6.5 if heavy else 4.5, 0.24, "dot", false, 12.0)
	Fx.burst(main, at, Color(1.0, 0.95, 0.6), 10 if heavy else 5, 4.0, 0.55 if heavy else 0.38, "star", true, 0.0, 0.25)
	main.shake(0.16 if heavy else 0.06)

func hurt() -> void:
	if safe_time > 0 or scanner:
		return
	hearts -= 1
	safe_time = 1.0
	anim.hurt = 0.35
	Fx.burst(main, position + Vector3(0, 0.8, 0), Color(1.0, 0.25, 0.2), 16, 4.0, 0.3)
	main.shake(0.25)
	if hearts <= 0:
		hearts = 5
		position = main.start_pos
		main.hud.message("Try again!")

func _animate(delta: float, moving: float) -> void:
	model.rotation.y = lerp_angle(model.rotation.y, atan2(-facing.x, -facing.z), 15.0 * delta)
	anim.update(delta, moving)
	model.visible = safe_time <= 0.4 or int(safe_time * 12) % 2 == 0
