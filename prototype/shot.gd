extends Node3D
## A projectile thrown by a ranged packet.

var velocity := Vector3.ZERO
var hero: Node3D
var life := 1.6
var reach := 0.8  # how close counts as a hit

func _process(delta: float) -> void:
	position += velocity * delta
	life -= delta
	if position.distance_to(hero.position + Vector3(0, 0.7, 0)) < reach:
		hero.hurt()
		queue_free()
	elif life <= 0:
		queue_free()
