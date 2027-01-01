extends CanvasLayer
## Touch joystick, buttons, hearts and the scan card. Keyboard works too.

const KEYS := {"attack": KEY_J, "jump": KEY_SPACE, "dodge": KEY_K, "scan": KEY_L}
const STICK_RADIUS := 100.0
const CREAM := Color(0.94, 0.92, 0.80)
const OUTLINE := Color(0.035, 0.055, 0.04, 0.94)
const CYAN := Color(0.42, 0.95, 0.92)

signal menu_pressed

var scan_ready := false
var pad := Control.new()
var status := Label.new()
var banner := Label.new()
var card := Label.new()
var panel_style := StyleBoxFlat.new()
var stick_finger := -1
var stick_origin := Vector2.ZERO
var stick := Vector2.ZERO
var held := {}
var queued := {}
var banner_time := 0.0
var card_time := 0.0
var scan_progress := -1.0  # below zero: not scanning
var scan_name := ""
var scan_rect := Rect2()

func _ready() -> void:
	pad.set_anchors_preset(Control.PRESET_FULL_RECT)
	pad.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pad.draw.connect(_draw_pad)
	add_child(pad)
	panel_style.bg_color = Color(0.025, 0.055, 0.045, 0.62)
	panel_style.border_color = Color(0.60, 0.70, 0.50, 0.32)
	panel_style.set_border_width_all(1)
	panel_style.set_corner_radius_all(14)
	panel_style.shadow_color = Color(0, 0, 0, 0.25)
	panel_style.shadow_size = 6
	for label in [status, banner, card]:
		label.add_theme_font_size_override("font_size", 26)
		label.add_theme_color_override("font_color", CREAM)
		label.add_theme_color_override("font_outline_color", OUTLINE)
		label.add_theme_constant_override("outline_size", 8)
		add_child(label)
	status.position = Vector2(30, 20)
	card.position = Vector2(30, 200)
	banner.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	banner.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	banner.offset_top = 130
	banner.add_theme_font_size_override("font_size", 30)
	banner.add_theme_constant_override("outline_size", 10)

func _buttons() -> Dictionary:
	var size := pad.size
	return {
		"attack": [size + Vector2(-150, -150), 90.0],
		"jump": [size + Vector2(-340, -100), 65.0],
		"dodge": [size + Vector2(-330, -260), 65.0],
		"scan": [size + Vector2(-140, -350), 65.0],
		"menu": [Vector2(size.x - 56, 52), 35.0],
	}

func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		if event.pressed:
			for action in _buttons():
				var b: Array = _buttons()[action]
				if event.position.distance_to(b[0]) <= b[1]:
					if action == "menu":
						menu_pressed.emit()
					else:
						held[event.index] = action
						queued[action] = true
					return
			if event.position.x < pad.size.x * 0.5:
				stick_finger = event.index
				stick_origin = event.position
				stick = Vector2.ZERO
		else:
			held.erase(event.index)
			if event.index == stick_finger:
				stick_finger = -1
				stick = Vector2.ZERO
	elif event is InputEventScreenDrag and event.index == stick_finger:
		stick = ((event.position - stick_origin) / STICK_RADIUS).limit_length(1.0)
	elif event is InputEventKey and event.pressed and not event.echo:
		for action in KEYS:
			if event.physical_keycode == KEYS[action]:
				queued[action] = true

## True once per press.
func pressed(action: String) -> bool:
	return queued.erase(action)

func move_vector() -> Vector2:
	var keys := Vector2.ZERO
	keys.x = _axis(KEY_D, KEY_RIGHT) - _axis(KEY_A, KEY_LEFT)
	keys.y = _axis(KEY_S, KEY_DOWN) - _axis(KEY_W, KEY_UP)
	return keys.normalized() if keys != Vector2.ZERO else stick

func _axis(a: Key, b: Key) -> float:
	return 1.0 if Input.is_physical_key_pressed(a) or Input.is_physical_key_pressed(b) else 0.0

func set_status(hearts: int, zone_left: Array) -> void:
	status.text = "HEARTS  %d / 5\nInfected   Grove %d  |  Falls %d  |  Hollow %d" % ([hearts] + zone_left)

func message(text: String, seconds := 3.0) -> void:
	banner.text = text
	banner_time = seconds

func show_card(data: Dictionary) -> void:
	card.text = "SCANNED: %s\nHealth score %d/100   Grade %s\n%s\nHealthier: %s" % [
		data.name, data.score, data.grade, data.bad, data.healed]
	card_time = 4.0

func _process(delta: float) -> void:
	banner_time -= delta
	card_time -= delta
	banner.visible = banner_time > 0
	card.visible = card_time > 0
	pad.queue_redraw()

## Corner brackets round the monster, and a progress bar at the bottom, clear of the buttons.
func _draw_scan(font: Font) -> void:
	var r := scan_rect
	var arm := minf(r.size.x, r.size.y) * 0.22
	for corner in [[r.position, Vector2(1, 1)], [Vector2(r.end.x, r.position.y), Vector2(-1, 1)],
			[r.end, Vector2(-1, -1)], [Vector2(r.position.x, r.end.y), Vector2(1, -1)]]:
		var at: Vector2 = corner[0]
		pad.draw_line(at, at + Vector2(corner[1].x * arm, 0), CYAN, 5.0)
		pad.draw_line(at, at + Vector2(0, corner[1].y * arm), CYAN, 5.0)
	var bar := Rect2(Vector2(pad.size.x / 2 - 170, pad.size.y - 90), Vector2(340, 18))
	pad.draw_rect(bar.grow(5), Color(0.0, 0.06, 0.07, 0.78))
	pad.draw_rect(Rect2(bar.position, Vector2(bar.size.x * scan_progress, bar.size.y)), CYAN)
	var text := "SCANNING %s  %d%%" % [scan_name.to_upper(), int(scan_progress * 100)]
	var width := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 26).x
	var at := Vector2(pad.size.x / 2 - width / 2, bar.end.y + 34)
	pad.draw_string_outline(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, 26, 8, OUTLINE)
	pad.draw_string(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, 26, CYAN)

func _draw_pad() -> void:
	var font := ThemeDB.fallback_font
	# Soft dark panels behind the text so it stays readable over the dark forest.
	if status.text != "":
		var ss := font.get_multiline_string_size(status.text, HORIZONTAL_ALIGNMENT_LEFT, -1, 26)
		pad.draw_style_box(panel_style, Rect2(16, 12, ss.x + 36, ss.y + 20))
	if card.visible and card.text != "":
		var cs := font.get_multiline_string_size(card.text, HORIZONTAL_ALIGNMENT_LEFT, -1, 26)
		pad.draw_style_box(panel_style, Rect2(16, 194, cs.x + 36, cs.y + 20))
	if banner.visible and banner.text != "":
		var bs := font.get_string_size(banner.text, HORIZONTAL_ALIGNMENT_LEFT, -1, 30)
		var bw := bs.x + 48.0
		pad.draw_style_box(panel_style, Rect2((pad.size.x - bw) * 0.5, 121, bw, bs.y + 24))
	if scan_progress >= 0.0:
		_draw_scan(font)
	var buttons := _buttons()
	for action in buttons:
		var b: Array = buttons[action]
		var color := Color(0.03, 0.07, 0.055, 0.48)
		if action == "scan" and scan_ready:
			color = Color(0.24, 0.76, 0.68, 0.88)
		pad.draw_circle(b[0], b[1], color)
		pad.draw_arc(b[0], b[1], 0.0, TAU, 48, Color(0.72, 0.82, 0.64, 0.35), 2.5)
		var text: String = action.to_upper()
		var fs := 16 if action == "menu" else 26
		var width := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		pad.draw_string(font, b[0] + Vector2(-width / 2, 5 if action == "menu" else 9),
			text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, CREAM)
	if stick_finger >= 0:
		pad.draw_circle(stick_origin, STICK_RADIUS, Color(0.03, 0.07, 0.055, 0.28))
		pad.draw_arc(stick_origin, STICK_RADIUS, 0.0, TAU, 48, Color(0.72, 0.82, 0.64, 0.35), 2.5)
		pad.draw_circle(stick_origin + stick * STICK_RADIUS, 40, Color(0.86, 0.94, 0.78, 0.62))
