extends CharacterBody3D
## An infected food packet. Weaken it until dizzy, then scan to cure it.

const S := preload("res://shapes.gd")
const Clay := preload("res://clay.gd")
const Fx := preload("res://effects.gd")

var main: Node3D
var data: Dictionary
var zone := 0
var hp := 0
var radius := 0.5
var cured := false
var dizzy_time := 0.0
var cooldown := 1.5
var windup := 0.0
var push := Vector3.ZERO
var time := 0.0
var model := Node3D.new()
var label: Label3D
var mesh: Node3D
var flash_mat := StandardMaterial3D.new()
var rush := Vector3.ZERO
var rush_time := 0.0
var retreat := 0.0
var stars: CPUParticles3D
var being_scanned := false

func _ready() -> void:
	add_to_group("infected")
	collision_layer = 4
	collision_mask = 1
	hp = data.hp
	radius = data.radius
	var shape := CylinderShape3D.new()
	shape.radius = radius
	shape.height = data.tall
	S.collider(self, shape, Vector3(0, data.tall * 0.5, 0))
	add_child(model)
	model.rotation.y = PI
	mesh = Clay.model(data.model)
	model.add_child(mesh)
	if mesh.has_node("Cured"):
		mesh.get_node("Cured").visible = false
	flash_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	flash_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	flash_mat.albedo_color = Color(1, 1, 1, 0)
	for part: MeshInstance3D in mesh.find_children("*", "MeshInstance3D", true, false):
		part.material_overlay = flash_mat
	label = Label3D.new()
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.font_size = 56
	label.pixel_size = 0.006
	label.outline_size = 16
	label.position.y = data.tall + 0.35
	add_child(label)
	_update_label()

func is_dizzy() -> bool:
	return dizzy_time > 0 and not cured

func _update_label() -> void:
	label.text = data.name
	label.modulate = Color.WHITE

func hit(damage: int, knock: Vector3) -> void:
	if cured or is_dizzy():
		return
	hp -= damage
	if data.kind not in ["boss", "brute"]:
		push = knock
		windup = 0.0
		rush_time = 0.0
	flash_mat.albedo_color.a = 0.8
	create_tween().tween_property(flash_mat, "albedo_color:a", 0.0, 0.2)
	if hp <= data.hp / 4:
		dizzy_time = 6.0
		label.text = "SCAN ME!"
		label.modulate = Color(0.3, 1.0, 1.0)
		stars = Fx.twinkle(self, Vector3(0, data.tall + 0.05, 0), Vector3(radius, 0.15, radius), Fx.CYAN, 10, 0.28)

## The scanner paints its hologram over the monster while it reads it.
func start_scan(overlay: Material) -> void:
	being_scanned = true
	_stop_stars()
	label.text = data.name
	label.modulate = Color(0.3, 1.0, 1.0)
	_set_overlay(overlay)

func _set_overlay(overlay: Material) -> void:
	for part: MeshInstance3D in mesh.find_children("*", "MeshInstance3D", true, false):
		part.material_overlay = overlay

func cure() -> void:
	being_scanned = false
	_set_overlay(flash_mat)
	cured = true
	remove_from_group("infected")
	_stop_stars()
	var middle := position + Vector3(0, data.tall * 0.6, 0)
	Fx.burst(main, middle, Fx.LEAF, 30, 5.0, 0.35, "star", false, 5.0, 0.9)
	Fx.burst(main, middle, Fx.GOLD, 30, 7.0, 0.3, "star", true, 6.0, 0.9)
	Fx.ring(main, position + Vector3(0, 0.15, 0), Fx.LEAF, radius, radius + 2.5, 0.6)
	for part in ["Horns", "Tail", "Brows"]:
		if mesh.has_node(part):
			mesh.get_node(part).visible = false
	if mesh.has_node("Cured"):
		mesh.get_node("Cured").visible = true
	flash_mat.albedo_color.a = 0.0
	label.text = data.healed
	label.modulate = Color(0.7, 1.0, 0.6)
	model.rotation = Vector3.ZERO
	model.rotation.y = PI
	var hop := create_tween().set_loops(3)
	hop.tween_property(model, "position:y", 1.2, 0.25)
	hop.tween_property(model, "position:y", 0.0, 0.25)
	create_tween().tween_property(model, "scale", Vector3.ONE * 0.85, 0.5)
	main.on_cured(self)

func _physics_process(delta: float) -> void:
	time += delta
	if cured:
		return
	velocity = push
	push = push.move_toward(Vector3.ZERO, 30.0 * delta)
	var hero: Node3D = main.hero
	var to := hero.position - position
	var height := to.y
	to.y = 0
	var dist := to.length() - radius
	_animate_limbs()
	if being_scanned:
		model.rotation.z = sin(time * 22.0) * 0.04  # held still, shivering
		return
	if dizzy_time > 0:
		dizzy_time -= delta
		model.rotation.z = sin(time * 10.0) * 0.25
		if dizzy_time <= 0:
			model.rotation.z = 0
			if data.kind == "splitter":
				main.split(self)
				return
			hp = data.hp / 2
			_stop_stars()
			_update_label()
	elif _override_ai(delta, hero, to, dist, height):
		pass
	elif rush_time > 0:
		rush_time -= delta
		velocity = rush * 13.0
		if dist < 0.7 and height < 1.0:
			hero.hurt()
	elif retreat > 0:
		retreat -= delta
		velocity -= to.normalized() * 6.0
	elif dist < 14.0:
		cooldown -= delta
		var dir := to.normalized()
		model.rotation.y = atan2(-dir.x, -dir.z)
		var reach: float = {"ranged": 9.0, "boss": 2.5, "brute": 1.8, "charger": 7.0, "splitter": 1.5}.get(data.kind, 1.0)
		if windup > 0:
			windup -= delta
			model.scale.y = 1.25
			if data.kind == "splitter":
				model.rotation.y += windup * 14.0
			if windup <= 0:
				model.scale.y = 1.0
				_strike(hero, dir, dist, height)
		elif dist > reach:
			var speed: float = {"boss": 2.0, "brute": 2.2, "splitter": 2.0, "speedster": 5.5}.get(data.kind, 3.0)
			velocity += dir * speed
			model.position.y = absf(sin(time * 8.0)) * 0.12
		elif cooldown <= 0:
			windup = 0.6
			cooldown = 2.2
	move_and_slide()
	position.y = 0

func _stop_stars() -> void:
	if stars:
		stars.queue_free()
		stars = null

func _animate_limbs() -> void:
	var moving := 1.0 if Vector2(velocity.x, velocity.z).length() > 0.5 else 0.0
	var swing := sin(time * 10.0) * 0.7 * moving
	mesh.get_node("FootL").rotation.x = swing
	mesh.get_node("FootR").rotation.x = -swing
	var raise := 1.6 if windup > 0 else 0.0
	mesh.get_node("HandL").rotation.x = -swing * 0.6 - raise
	mesh.get_node("HandR").rotation.x = swing * 0.6 - raise

## Lets a specialised enemy take over its movement and attack while active.
func _override_ai(_delta: float, _hero: Node3D, _to: Vector3, _dist: float, _height: float) -> bool:
	return false

func _strike(hero: Node3D, dir: Vector3, dist: float, height: float) -> void:
	if data.kind == "charger":
		rush = dir
		rush_time = 0.55
		return
	if data.kind == "ranged":
		var shot := preload("res://shot.gd").new()
		shot.position = position + Vector3(0, 0.8, 0) + dir * 0.8
		main.add_child(shot)
		var ring := TorusMesh.new()
		ring.inner_radius = 0.07
		ring.outer_radius = 0.24
		S.add(shot, ring, Color(0.86, 0.58, 0.22))
		shot.rotation.x = PI / 2
		shot.velocity = dir * 8.0
		shot.hero = hero
	elif data.kind in ["boss", "brute", "splitter"]:
		# Ground slam: jump over it.
		var ring := S.add(main, S.cylinder(1, 1, 0.15), Color(1.0, 0.4, 0.2), position + Vector3(0, 0.1, 0))
		var grow := ring.create_tween()
		var size := radius + 1.8
		grow.tween_property(ring, "scale", Vector3(size, 1, size), 0.25)
		grow.tween_callback(ring.queue_free)
		Fx.burst(main, position + Vector3(0, 0.3, 0), Fx.DUST, 26, size * 2.5, 0.5, "dot", false, 6.0, 0.5)
		main.shake(0.2)
		if dist < 2.0 and height < 0.8:
			hero.hurt()
	else:
		if dist < 1.5 and height < 1.0:
			hero.hurt()
		if data.kind == "speedster":
			retreat = 0.8
