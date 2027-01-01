extends Node3D
## Builds the forest valley, spawns everything and runs the camera and rules.

const Fx := preload("res://effects.gd")
const Hero := preload("res://hero.gd")
const Enemy := preload("res://enemy.gd")
const Gathiya := preload("res://gathiya.gd")
const Speedy := preload("res://speedy_noodles.gd")
const Hud := preload("res://hud.gd")
const Forest := preload("res://forest_level.gd")
const Menu := preload("res://menu.gd")
const GameSettings := preload("res://game_settings.gd")

const CAMERA_OFFSET := Vector3(0, 5.0, 7.2)
const LOOK_HEIGHT := 0.8

# Monster types.
const CHIPS := {"name": "Sunny Chips", "healed": "Roasted Makhana", "score": 28, "grade": "D", "bad": "Too much salt",
	"model": "enemy_chips", "kind": "melee", "hp": 30, "radius": 0.45, "tall": 1.25}
const NOODLES := {"name": "Speedy Noodles", "healed": "Veggie Poha", "score": 24, "grade": "D", "bad": "Salt and refined flour",
	"model": "enemy_speedy_noodles_game", "kind": "speedster", "hp": 30, "radius": 0.45, "tall": 0.62, "script": Speedy}
const BHAKHARVADI := {"name": "Bhakharvadi", "healed": "Steamed Dhokla", "score": 24, "grade": "D", "bad": "Oil and salt",
	"model": "enemy_bhakharvadi_game", "kind": "ranged", "hp": 30, "radius": 0.45, "tall": 1.3, "script": Gathiya}
const MASALA_CUP := {"name": "Masala Cup", "healed": "Roasted Peanuts", "score": 25, "grade": "D", "bad": "Salt and additives",
	"model": "enemy_masala_cup_game", "kind": "ranged", "boomerang": true, "hp": 30, "radius": 0.45, "tall": 1.3, "script": Gathiya}
const TWISTY := {"name": "Twisty Crunch", "healed": "Carrot Sticks", "score": 22, "grade": "E", "bad": "Spice and additives",
	"model": "enemy_twisty", "kind": "charger", "hp": 40, "radius": 0.45, "tall": 1.25}
const FAMILY := {"name": "Noodle Family Pack", "healed": "Veggie Upma", "score": 20, "grade": "E", "bad": "Salt and refined flour",
	"model": "enemy_noodle_family", "kind": "splitter", "hp": 60, "radius": 0.75, "tall": 1.2}
const GATHIYA := {"name": "Vanela Gathiya", "healed": "Sprout Salad", "score": 26, "grade": "D", "bad": "Fried in oil, salt",
	"model": "enemy_vanela_gathiya_game", "kind": "ranged", "heavy": true, "hp": 40, "radius": 0.45, "tall": 1.3, "script": Gathiya}
const MADFIZZY := {"name": "Mad Fizzy", "healed": "Coconut Water", "score": 15, "grade": "E", "bad": "Sugar and caffeine",
	"model": "enemy_madfizzy", "kind": "brute", "hp": 100, "radius": 0.65, "tall": 1.9}
const BISCUIT := {"name": "Devil Biscuit", "healed": "Fruit and Nuts", "score": 12, "grade": "E", "bad": "Extreme sugar",
	"model": "boss_biscuit", "kind": "boss", "hp": 200, "radius": 1.8, "tall": 3.8}

# Three hand-placed clearings plus the boss arena. "spots" are offsets from the clearing center.
const ZONES := [
	{"name": "Mushroom Grove", "pos": Vector3(-15, 0, 12),
		"monsters": [CHIPS, NOODLES, GATHIYA, CHIPS, NOODLES, GATHIYA],
		"spots": [Vector3(-3.2, 0, 0.4), Vector3(3.0, 0, -0.5), Vector3(0.2, 0, -3.5),
			Vector3(-2.4, 0, -2.4), Vector3(2.4, 0, -2.8), Vector3(0.0, 0, 2.6)]},
	{"name": "Misty Falls", "pos": Vector3(11.5, 0, -15.5),
		"monsters": [BHAKHARVADI, TWISTY, MASALA_CUP, TWISTY],
		"spots": [Vector3(-3.2, 0, 0.3), Vector3(3.0, 0, 0.9),
			Vector3(-1.4, 0, -2.6), Vector3(1.6, 0, -2.4)]},
	{"name": "Mossy Hollow", "pos": Vector3(-15, 0, -14.5),
		"monsters": [FAMILY, MADFIZZY, FAMILY, MADFIZZY],
		"spots": [Vector3(-3.1, 0, 0.5), Vector3(3.0, 0, 0.0),
			Vector3(-1.4, 0, -2.8), Vector3(1.6, 0, -2.8)]},
]
const ARENA_CENTER := Vector3(0, 0, -31.5)

var hero: CharacterBody3D
var hud: CanvasLayer
var menu
var camera: Camera3D
var level: Node3D
var _started := false
var zone_left := [0, 0, 0]
var trees: Array[Node3D] = []
var boss_spawned := false
var trauma := 0.0
var camera_distance := 8.75
var camera_offset := CAMERA_OFFSET
var start_pos := Vector3(0, 0, 26.5)
var boss_pos := Vector3(0, 0, -33.5)

func _ready() -> void:
	level = Forest.new()
	level.name = "ForestLevel"
	add_child(level)
	trees = level.trees
	start_pos = level.start_pos
	boss_pos = level.boss_pos
	hud = Hud.new()
	add_child(hud)
	hero = Hero.new()
	hero.main = self
	hero.position = start_pos
	add_child(hero)
	camera = Camera3D.new()
	camera.fov = 48
	camera.far = 150.0
	add_child(camera)
	camera.position = start_pos + camera_offset
	camera.look_at(start_pos + Vector3(0, LOOK_HEIGHT, 0))
	for z in ZONES.size():
		var monsters: Array = ZONES[z].monsters
		var spots: Array = ZONES[z].spots
		zone_left[z] = monsters.size()
		for i in monsters.size():
			spawn(monsters[i], ZONES[z].pos + spots[i], z)
	GameSettings.ensure_loaded()
	menu = Menu.new()
	menu.name = "Menu"
	menu.main = self
	add_child(menu)
	hud.connect("menu_pressed", menu.open_settings_from_game)
	apply_settings()
	hud.visible = false
	menu.show_home()

## Called once when the player presses Play on the home screen.
func begin_play() -> void:
	hud.visible = true
	if _started:
		return
	_started = true
	hud.message("Cure the infected packets in the three clearings!")
	hero.safe_time = 1.0

## Applies the saved optimization settings to the viewport and forest level.
func apply_settings() -> void:
	GameSettings.ensure_loaded()
	var d: Dictionary = GameSettings.data
	var vp := get_viewport()
	vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	vp.scaling_3d_scale = float(d.get("render_scale", 1.0))
	# The project uses the GL Compatibility renderer, where MSAA works but screen-space FXAA does not.
	vp.msaa_3d = Viewport.MSAA_DISABLED
	match str(d.get("aa", "off")):
		"msaa2":
			vp.msaa_3d = Viewport.MSAA_2X
		"msaa4":
			vp.msaa_3d = Viewport.MSAA_4X
	level.apply_quality(bool(d.get("shadows", true)), bool(d.get("fx", true)))
	# Camera distance scales the follow offset so the view stays framed on the hero.
	camera_distance = clampf(float(d.get("camera_distance", GameSettings.CAMERA_DEFAULT)),
		GameSettings.CAMERA_MIN, GameSettings.CAMERA_MAX)
	camera_offset = CAMERA_OFFSET * (camera_distance / CAMERA_OFFSET.length())
	if camera and hero:
		camera.position = hero.position + camera_offset
		camera.look_at(hero.position + Vector3(0, LOOK_HEIGHT, 0))

func spawn(data: Dictionary, pos: Vector3, zone: int) -> void:
	var enemy: CharacterBody3D = data.get("script", Enemy).new()
	enemy.main = self
	enemy.data = data
	enemy.zone = zone
	enemy.position = pos
	add_child(enemy)

## A Family Pack left dizzy breaks into two small noodle packs.
func split(pack: Node3D) -> void:
	for side in [-1.2, 1.2]:
		spawn(NOODLES, pack.position + Vector3(side, 0, 0), pack.zone)
	zone_left[pack.zone] += 1
	pack.remove_from_group("infected")
	pack.queue_free()
	message("It split! Scan it next time.")

## A short camera jolt for hits and slams.
func shake(amount: float) -> void:
	trauma = maxf(trauma, amount)

func message(text: String) -> void:
	hud.message(text)

func _process(delta: float) -> void:
	# Fixed forest camera angle, soft follow, looks a little ahead.
	var lead := Vector3(hero.velocity.x, 0, hero.velocity.z) * 0.2
	var target := hero.position + camera_offset + lead
	target.y = camera_offset.y + hero.position.y * 0.25
	camera.position = camera.position.lerp(target, 1.0 - exp(-4.5 * delta))
	hud.set_status(hero.hearts, zone_left)
	trauma = move_toward(trauma, 0.0, delta * 1.2)
	camera.h_offset = randf_range(-trauma, trauma)
	camera.v_offset = randf_range(-trauma, trauma)
	# Ruin arches are hidden whenever the camera is close enough to clip or be blocked by them.
	for arch in level.arches:
		var near_cam := absf(camera.position.x - arch.position.x) < 7.0 and absf(camera.position.z - arch.position.z) < 6.0
		arch.visible = not near_cam
	# Pines between the camera and the hero shrink out of the way.
	for tree in trees:
		var to := tree.position - hero.position
		var full: float = tree.get_meta("size")
		var blocking := to.z > 0.5 and to.z < camera_offset.z + 1.2 and absf(to.x) < 2.2 + 1.8 * full
		tree.scale = tree.scale.lerp(Vector3.ONE * (full * 0.12 if blocking else full), 1.0 - exp(-9.0 * delta))

func on_cured(enemy: Node3D) -> void:
	hud.show_card(enemy.data)
	hero.hearts = mini(hero.hearts + 1, 5)
	if enemy.data.kind == "boss":
		level.heal_all()
		hud.message("You healed the forest! Now check your own food.", 60.0)
		return
	var z: int = enemy.zone
	zone_left[z] -= 1
	if zone_left[z] == 0:
		level.heal_zone(z)
		hud.message("%s is healed!" % ZONES[z].name)
		Fx.ring(self, ZONES[z].pos + Vector3(0, 0.2, 0), Fx.LEAF, 1.0, 9.0, 1.6)
		Fx.burst(self, ZONES[z].pos + Vector3(0, 0.5, 0), Fx.LEAF, 60, 11.0, 0.45, "star", false, 6.0, 1.4)
	if zone_left.max() == 0 and not boss_spawned:
		boss_spawned = true
		level.open_arena()
		spawn(BISCUIT, boss_pos, -1)
		hud.message("Devil Biscuit appeared in the northern ruins!", 5.0)
