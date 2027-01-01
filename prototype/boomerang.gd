extends Node3D
## Masala Cup's thrown cup: curves out to where the hero stood, then comes back to the
## thrower. Move aside to dodge it, and watch your back on the return.

const S := preload("res://shapes.gd")
const Fx := preload("res://effects.gd")

const FLIGHT := 1.7  # seconds, out and back
const CURVE := 1.3  # metres the path bows sideways
const REACH := 0.8

var hero: Node3D
var thrower: Node3D
var direction := Vector3.FORWARD
var distance := 8.0
var time := 0.0
var home := Vector3.ZERO
var cup := Node3D.new()

func _ready() -> void:
	home = position
	add_child(cup)
	S.add(cup, S.cylinder(0.14, 0.34, 0.26), Color(0.93, 0.52, 0.12))
	S.add(cup, S.cylinder(0.27, 0.27, 0.04), Color(0.62, 0.24, 0.06), Vector3(0, 0.14, 0))
	cup.rotation.z = 0.35
	Fx.twinkle(self, Vector3.ZERO, Vector3(0.25, 0.15, 0.25), Fx.GOLD, 10, 0.22)

func _process(delta: float) -> void:
	# A cured monster stops attacking, so its cup disappears with it.
	if not is_instance_valid(thrower) or thrower.cured:
		queue_free()
		return
	time += delta
	var t := time / FLIGHT
	if t >= 1.0:
		queue_free()
		return
	# The way back ends wherever the thrower is now.
	var start := home
	if t > 0.5:
		start = home.lerp(thrower.position + Vector3(0, home.y - thrower.position.y, 0), (t - 0.5) * 2.0)
	var side := direction.cross(Vector3.UP)
	position = start + direction * sin(PI * t) * distance + side * sin(TAU * t) * CURVE
	cup.rotate_y(delta * 18.0)
	# The hero's short safety time stops one pass from hitting twice.
	if position.distance_to(hero.position + Vector3(0, 0.7, 0)) < REACH:
		hero.hurt()
