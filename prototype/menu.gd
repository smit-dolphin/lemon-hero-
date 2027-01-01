extends CanvasLayer
## Home screen and settings overlay. The tree is paused while the home or
## settings screen is open, except this layer which always processes input.

const GameSettings := preload("res://game_settings.gd")

const CREAM := Color(0.95, 0.92, 0.80)
const MUTED := Color(0.74, 0.82, 0.73)
const GOLD := Color(0.98, 0.80, 0.40)
const LINE := Color(0.72, 0.82, 0.66, 0.28)

var main: Node3D
var root := Control.new()
var home := Control.new()
var settings := Control.new()
var dim := ColorRect.new()
var fps_label := Label.new()
var in_game := false
var _opened_from_game := false
var _refreshing := false
var _fps_timer := 0.0
var _fps_frames := 0
var _preset_buttons := {}
var _aa_buttons := {}
var _toggle_buttons := {}
var _scale_slider: HSlider
var _scale_value: Label
var _camera_slider: HSlider
var _camera_value: Label
var _preset_info: Label

func _ready() -> void:
	layer = 20
	process_mode = Node.PROCESS_MODE_ALWAYS
	GameSettings.ensure_loaded()
	_build_ui()
	_refresh()

# ---------------------------------------------------------------- public API
func show_home() -> void:
	in_game = false
	_opened_from_game = false
	home.visible = true
	settings.visible = false
	dim.visible = true
	get_tree().paused = true
	if main:
		main.hud.visible = false
	_refresh()

func start_game() -> void:
	home.visible = false
	settings.visible = false
	dim.visible = false
	in_game = true
	_opened_from_game = false
	get_tree().paused = false
	if main:
		main.hud.visible = true
		main.begin_play()
	_refresh()

func open_settings_from_home() -> void:
	if in_game:
		return
	_opened_from_game = false
	home.visible = false
	settings.visible = true
	dim.visible = true
	get_tree().paused = true
	if main:
		main.hud.visible = false
	_refresh()

func open_settings_from_game() -> void:
	if not in_game or settings.visible:
		return
	_opened_from_game = true
	home.visible = false
	settings.visible = true
	dim.visible = true
	get_tree().paused = true
	if main:
		main.hud.visible = false
	_refresh()

# ---------------------------------------------------------------- input
func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_ESCAPE:
		if settings.visible:
			_on_back()
			get_viewport().set_input_as_handled()
		elif in_game and not home.visible:
			open_settings_from_game()
			get_viewport().set_input_as_handled()

func _process(delta: float) -> void:
	var show := bool(GameSettings.data.get("show_fps", false))
	if not show:
		if fps_label.visible:
			fps_label.visible = false
		_fps_timer = 0.0
		_fps_frames = 0
		return
	fps_label.visible = true
	_fps_timer += delta
	_fps_frames += 1
	if _fps_timer >= 0.25:
		fps_label.text = "FPS  %d" % roundi(float(_fps_frames) / _fps_timer)
		_fps_timer = 0.0
		_fps_frames = 0

# ---------------------------------------------------------------- handlers
func _on_preset_pressed(preset: String) -> void:
	GameSettings.apply_preset(preset)
	_after_change()

func _on_aa_pressed(aa: String) -> void:
	GameSettings.set_value("aa", aa)
	_after_change()

func _on_scale_changed(value: float) -> void:
	if _refreshing:
		return
	GameSettings.set_value("render_scale", value)
	_after_change()

func _on_camera_changed(value: float) -> void:
	if _refreshing:
		return
	GameSettings.set_value("camera_distance", value)
	_after_change()

func _on_toggle_pressed(key: String) -> void:
	GameSettings.set_value(key, not bool(GameSettings.data[key]))
	_after_change()

func _on_reset_pressed() -> void:
	GameSettings.reset_defaults()
	_after_change()

func _on_back() -> void:
	if _opened_from_game:
		_opened_from_game = false
		settings.visible = false
		dim.visible = false
		get_tree().paused = false
		if main:
			main.hud.visible = true
	else:
		settings.visible = false
		home.visible = true
		dim.visible = true
		get_tree().paused = true
		if main:
			main.hud.visible = false
	_refresh()

func _after_change() -> void:
	if main:
		main.apply_settings()
	_refresh()

func _refresh() -> void:
	if _refreshing:
		return
	_refreshing = true
	GameSettings.ensure_loaded()
	var d: Dictionary = GameSettings.data
	var quality := str(d["quality"])
	for key in _preset_buttons:
		(_preset_buttons[key] as Button).set_pressed_no_signal(key == quality)
	_preset_info.text = {
		"performance": "Performance: 60% render scale, no anti-aliasing, shadows off, atmosphere effects off.",
		"balanced": "Balanced: 80% render scale, MSAA 2x, shadows on, mist and fireflies on.",
		"quality": "Quality: 100% render scale, MSAA 2x, shadows on, mist and fireflies on.",
		"custom": "Custom: your own mix of settings.",
	}.get(quality, "Custom: your own mix of settings.")
	if _scale_slider:
		_scale_slider.set_value_no_signal(float(d["render_scale"]))
		_scale_value.text = "%d%%" % roundi(float(d["render_scale"]) * 100.0)
	if _camera_slider:
		var cam := float(d["camera_distance"])
		_camera_slider.set_value_no_signal(cam)
		_camera_value.text = _fmt_distance(cam)
	for key in _aa_buttons:
		(_aa_buttons[key] as Button).set_pressed_no_signal(str(d["aa"]) == key)
	for key in _toggle_buttons:
		var b: Button = _toggle_buttons[key]
		var on := bool(d[key])
		b.set_pressed_no_signal(on)
		b.text = "ON" if on else "OFF"
	fps_label.visible = bool(d["show_fps"])
	_refreshing = false

# ---------------------------------------------------------------- UI building
func _build_ui() -> void:
	add_child(root)
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE

	dim.color = Color(0.012, 0.030, 0.024, 0.62)
	dim.mouse_filter = Control.MOUSE_FILTER_STOP
	root.add_child(dim)
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	for screen in [home, settings]:
		root.add_child(screen)
		screen.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	_build_home()
	_build_settings()

	fps_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	fps_label.add_theme_font_size_override("font_size", 20)
	fps_label.add_theme_color_override("font_color", Color(0.86, 1.0, 0.78))
	fps_label.add_theme_color_override("font_outline_color", Color(0.02, 0.04, 0.03, 0.92))
	fps_label.add_theme_constant_override("outline_size", 7)
	fps_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(fps_label)
	fps_label.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	# Keep the FPS counter clear of the in-game MENU button in the top-right corner.
	fps_label.offset_left = -300
	fps_label.offset_right = -104
	fps_label.offset_top = 36
	fps_label.offset_bottom = 70

func _build_home() -> void:
	var center := CenterContainer.new()
	home.add_child(center)
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var panel := PanelContainer.new()
	panel.custom_minimum_size = Vector2(520, 0)
	panel.add_theme_stylebox_override("panel", _panel_style())
	center.add_child(panel)
	var margin := MarginContainer.new()
	_set_margins(margin, 44, 30)
	panel.add_child(margin)
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 11)
	margin.add_child(col)

	col.add_child(Emblem.new())
	col.add_child(_make_label("LEMON HERO", 56, Color(0.98, 0.90, 0.64), HORIZONTAL_ALIGNMENT_CENTER, true))
	col.add_child(_make_label("TALES OF THE MOSSY FOREST", 17, GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	var tag := _make_label("Scan the infected snacks, heal the valley, and find your way home.", 17, MUTED,
		HORIZONTAL_ALIGNMENT_CENTER)
	tag.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	col.add_child(tag)
	var spacer := Control.new()
	spacer.custom_minimum_size = Vector2(0, 5)
	col.add_child(spacer)

	var play := _make_button("PLAY", true, Vector2(0, 60), 28)
	play.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	play.pressed.connect(start_game)
	col.add_child(play)

	var options := _make_button("SETTINGS", false, Vector2(0, 52), 23)
	options.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	options.pressed.connect(open_settings_from_home)
	col.add_child(options)

	var quit := _make_button("QUIT", false, Vector2(0, 38), 17, true)
	quit.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	quit.pressed.connect(func(): get_tree().quit())
	col.add_child(quit)

	col.add_child(_make_label("WASD / joystick  |  J attack  |  K dodge  |  L scan", 14, MUTED,
		HORIZONTAL_ALIGNMENT_CENTER))

func _build_settings() -> void:
	var center := CenterContainer.new()
	settings.add_child(center)
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var panel := PanelContainer.new()
	panel.custom_minimum_size = Vector2(720, 0)
	panel.add_theme_stylebox_override("panel", _panel_style())
	center.add_child(panel)
	var margin := MarginContainer.new()
	_set_margins(margin, 36, 24)
	panel.add_child(margin)
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 9)
	margin.add_child(col)

	var head := HBoxContainer.new()
	col.add_child(head)
	var title := _make_label("SETTINGS", 40, Color(0.98, 0.90, 0.64), HORIZONTAL_ALIGNMENT_LEFT, true)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(title)
	var saved := _make_label("Saved automatically", 14, MUTED, HORIZONTAL_ALIGNMENT_RIGHT)
	saved.size_flags_vertical = Control.SIZE_SHRINK_END
	head.add_child(saved)

	# ---- Quality presets
	col.add_child(_make_label("QUALITY PRESET", 14, GOLD, HORIZONTAL_ALIGNMENT_LEFT))
	var presets := HBoxContainer.new()
	presets.add_theme_constant_override("separation", 10)
	col.add_child(presets)
	for option in [["performance", "Performance"], ["balanced", "Balanced"], ["quality", "Quality"]]:
		var key: String = option[0]
		var b := _make_toggle_button(option[1], Vector2(0, 44), 20)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.pressed.connect(_on_preset_pressed.bind(key))
		_preset_buttons[key] = b
		presets.add_child(b)
	_preset_info = _make_label("", 14, MUTED, HORIZONTAL_ALIGNMENT_LEFT)
	_preset_info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	col.add_child(_preset_info)

	col.add_child(_divider())

	# ---- Render scale + camera distance (side by side to keep the panel short)
	var sliders := HBoxContainer.new()
	sliders.add_theme_constant_override("separation", 18)
	col.add_child(sliders)

	var scale_col := VBoxContainer.new()
	scale_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scale_col.add_theme_constant_override("separation", 2)
	sliders.add_child(scale_col)
	var scale_head := HBoxContainer.new()
	scale_col.add_child(scale_head)
	var scale_lbl := _make_label("RENDER SCALE", 14, GOLD, HORIZONTAL_ALIGNMENT_LEFT)
	scale_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scale_head.add_child(scale_lbl)
	_scale_value = _make_label("100%", 18, CREAM, HORIZONTAL_ALIGNMENT_RIGHT)
	scale_head.add_child(_scale_value)
	_scale_slider = _make_slider(0.5, 1.0, 0.05)
	_scale_slider.value_changed.connect(_on_scale_changed)
	scale_col.add_child(_scale_slider)

	var cam_col := VBoxContainer.new()
	cam_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	cam_col.add_theme_constant_override("separation", 2)
	sliders.add_child(cam_col)
	var cam_head := HBoxContainer.new()
	cam_col.add_child(cam_head)
	var cam_lbl := _make_label("CAMERA DISTANCE", 14, GOLD, HORIZONTAL_ALIGNMENT_LEFT)
	cam_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	cam_head.add_child(cam_lbl)
	_camera_value = _make_label("8.75 m", 18, CREAM, HORIZONTAL_ALIGNMENT_RIGHT)
	cam_head.add_child(_camera_value)
	_camera_slider = _make_slider(GameSettings.CAMERA_MIN, GameSettings.CAMERA_MAX, GameSettings.CAMERA_STEP)
	_camera_slider.value_changed.connect(_on_camera_changed)
	cam_col.add_child(_camera_slider)

	# ---- Anti-aliasing
	col.add_child(_make_label("ANTI-ALIASING", 14, GOLD, HORIZONTAL_ALIGNMENT_LEFT))
	var aa_row := HBoxContainer.new()
	aa_row.add_theme_constant_override("separation", 8)
	col.add_child(aa_row)
	for option in [["off", "Off"], ["msaa2", "MSAA 2x"], ["msaa4", "MSAA 4x"]]:
		var key: String = option[0]
		var b := _make_toggle_button(option[1], Vector2(0, 42), 18)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.pressed.connect(_on_aa_pressed.bind(key))
		_aa_buttons[key] = b
		aa_row.add_child(b)

	col.add_child(_divider())

	# ---- Toggles
	col.add_child(_toggle_row("Shadows", "Sun shadows on trees, ruins and props", "shadows"))
	col.add_child(_toggle_row("Mist & fireflies", "Drifting mist billboards and firefly particles", "fx"))
	col.add_child(_toggle_row("Show FPS", "Frame rate counter in the top-right corner", "show_fps"))

	# ---- Footer
	var footer := HBoxContainer.new()
	footer.add_theme_constant_override("separation", 12)
	col.add_child(footer)
	var reset := _make_button("RESET DEFAULTS", false, Vector2(0, 50), 19)
	reset.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	reset.pressed.connect(_on_reset_pressed)
	footer.add_child(reset)
	var back := _make_button("BACK", true, Vector2(0, 50), 22)
	back.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	back.pressed.connect(_on_back)
	footer.add_child(back)

func _make_slider(min_value: float, max_value: float, step: float) -> HSlider:
	var s := HSlider.new()
	s.min_value = min_value
	s.max_value = max_value
	s.step = step
	s.custom_minimum_size = Vector2(0, 32)
	s.focus_mode = Control.FOCUS_NONE
	s.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	s.add_theme_stylebox_override("slider",
		_make_style(Color(0.02, 0.045, 0.035, 0.9), Color(0.60, 0.72, 0.58, 0.35), 1, 6, 0, 4))
	s.add_theme_stylebox_override("grabber_area",
		_make_style(Color(0.30, 0.56, 0.34, 0.95), Color(0.70, 0.86, 0.56, 0.5), 0, 6, 0, 4))
	s.add_theme_stylebox_override("grabber_area_highlight",
		_make_style(Color(0.36, 0.64, 0.40, 0.98), Color(0.98, 0.82, 0.44, 0.75), 0, 6, 0, 4))
	return s

func _fmt_distance(value: float) -> String:
	if absf(value - roundf(value)) < 0.01:
		return "%d m" % roundi(value)
	if absf(value * 2.0 - roundf(value * 2.0)) < 0.01:
		return "%.1f m" % value
	return "%.2f m" % value

func _toggle_row(title_text: String, sub_text: String, key: String) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	var texts := VBoxContainer.new()
	texts.add_theme_constant_override("separation", 0)
	texts.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(texts)
	texts.add_child(_make_label(title_text, 20, CREAM, HORIZONTAL_ALIGNMENT_LEFT))
	texts.add_child(_make_label(sub_text, 13, MUTED, HORIZONTAL_ALIGNMENT_LEFT))
	var btn := _make_toggle_button("OFF", Vector2(98, 40), 18)
	btn.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	btn.pressed.connect(_on_toggle_pressed.bind(key))
	_toggle_buttons[key] = btn
	row.add_child(btn)
	return row

func _set_margins(node: MarginContainer, h: int, v: int) -> void:
	node.add_theme_constant_override("margin_left", h)
	node.add_theme_constant_override("margin_right", h)
	node.add_theme_constant_override("margin_top", v)
	node.add_theme_constant_override("margin_bottom", v)

func _make_label(text: String, size: int, color: Color, align: int, outline := false) -> Label:
	var l := Label.new()
	l.text = text
	l.horizontal_alignment = align
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	if outline:
		l.add_theme_color_override("font_outline_color", Color(0.06, 0.055, 0.02, 0.92))
		l.add_theme_constant_override("outline_size", 9)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l

func _divider() -> ColorRect:
	var line := ColorRect.new()
	line.color = Color(0.72, 0.82, 0.66, 0.16)
	line.custom_minimum_size = Vector2(0, 1)
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return line

func _panel_style() -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.032, 0.068, 0.050, 0.94)
	sb.border_color = Color(0.82, 0.78, 0.52, 0.36)
	sb.set_border_width_all(1)
	sb.set_corner_radius_all(24)
	sb.shadow_color = Color(0, 0, 0, 0.45)
	sb.shadow_size = 18
	sb.shadow_offset = Vector2(0, 6)
	return sb

func _make_style(bg: Color, border: Color, width: int, radius: int, pad_h: int, pad_v: int) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(width)
	sb.set_corner_radius_all(radius)
	sb.content_margin_left = pad_h
	sb.content_margin_right = pad_h
	sb.content_margin_top = pad_v
	sb.content_margin_bottom = pad_v
	return sb

func _make_button(text: String, primary: bool, min_size: Vector2, font_size: int, ghost := false) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = min_size
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.add_theme_font_size_override("font_size", font_size)
	b.add_theme_color_override("font_color", MUTED if ghost else CREAM)
	b.add_theme_color_override("font_hover_color", Color.WHITE)
	b.add_theme_color_override("font_pressed_color", Color(0.95, 0.93, 0.78))
	var bg := Color(0.26, 0.48, 0.30, 0.96) if primary else Color(0.055, 0.10, 0.08, 0.9)
	var border := Color(0.78, 0.90, 0.62, 0.55) if primary else LINE
	if ghost:
		bg = Color(0.04, 0.075, 0.06, 0.35)
		border = Color(0.72, 0.82, 0.66, 0.12)
	b.add_theme_stylebox_override("normal", _make_style(bg, border, 1, 14, 20, 8))
	b.add_theme_stylebox_override("hover", _make_style(bg.lightened(0.10), border.lightened(0.18), 1, 14, 20, 8))
	b.add_theme_stylebox_override("pressed", _make_style(bg.darkened(0.14), GOLD, 2, 14, 20, 8))
	b.add_theme_stylebox_override("disabled", _make_style(Color(0.10, 0.14, 0.12, 0.7), LINE, 1, 14, 20, 8))
	b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	return b

func _make_toggle_button(text: String, min_size: Vector2, font_size: int) -> Button:
	var b := _make_button(text, false, min_size, font_size)
	b.toggle_mode = true
	b.add_theme_stylebox_override("pressed",
		_make_style(Color(0.28, 0.50, 0.32, 0.96), Color(0.94, 0.80, 0.42, 0.82), 2, 12, 12, 6))
	b.add_theme_stylebox_override("hover_pressed",
		_make_style(Color(0.32, 0.56, 0.36, 0.98), Color(0.98, 0.84, 0.46, 0.95), 2, 12, 12, 6))
	b.add_theme_color_override("font_pressed_color", Color(1.0, 0.99, 0.90))
	b.add_theme_color_override("font_hover_pressed_color", Color.WHITE)
	return b

# ---------------------------------------------------------------- emblem artwork
class Emblem extends Control:
	func _init() -> void:
		custom_minimum_size = Vector2(92, 92)
		size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _ellipse(center: Vector2, rx: float, ry: float, rot: float, n := 44) -> PackedVector2Array:
		var pts := PackedVector2Array()
		for i in n:
			var a := TAU * float(i) / float(n)
			var x := cos(a) * rx
			var y := sin(a) * ry * (1.0 + 0.09 * cos(a * 2.0))
			pts.append(center + Vector2(x * cos(rot) - y * sin(rot), x * sin(rot) + y * cos(rot)))
		return pts

	func _draw() -> void:
		var c := size * 0.5
		draw_circle(c, 43.0, Color(0.98, 0.80, 0.38, 0.07))
		draw_arc(c, 42.0, 0.0, TAU, 56, Color(0.98, 0.80, 0.38, 0.22), 2.0, true)
		var rot := -0.22
		draw_colored_polygon(_ellipse(c, 35.0, 25.0, rot), Color(0.58, 0.43, 0.11))
		draw_colored_polygon(_ellipse(c + Vector2(-1, -1), 32.0, 22.5, rot), Color(0.97, 0.82, 0.26))
		draw_colored_polygon(_ellipse(c + Vector2(-7, -7), 18.0, 8.0, rot), Color(1.0, 0.94, 0.55, 0.72))
		var leaf_c := c + Vector2(15, -27)
		draw_colored_polygon(_ellipse(leaf_c, 14.0, 6.5, -0.55, 28), Color(0.36, 0.63, 0.33))
		draw_line(leaf_c + Vector2(-9, 4), leaf_c + Vector2(10, -5), Color(0.16, 0.34, 0.18), 2.0, true)
		draw_line(c + Vector2(9, -22), c + Vector2(17, -31), Color(0.34, 0.25, 0.12), 4.0, true)
		for sp in [[Vector2(c.x + 34, c.y - 18), 4.0], [Vector2(c.x - 38, c.y + 10), 3.0],
				[Vector2(c.x + 24, c.y + 28), 2.5]]:
			draw_circle(sp[0], sp[1], Color(1.0, 0.92, 0.62, 0.85))
