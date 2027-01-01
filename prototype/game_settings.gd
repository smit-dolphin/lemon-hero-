extends RefCounted
## Persistent graphics and performance settings.
## Values live in user://settings.cfg and are applied by main.gd.

const PATH := "user://settings.cfg"
const PRESET_ORDER := ["performance", "balanced", "quality"]
const AA_ORDER := ["off", "msaa2", "msaa4"]
const CAMERA_MIN := 6.0
const CAMERA_MAX := 12.0
const CAMERA_STEP := 0.25
const CAMERA_DEFAULT := 8.75
const PRESETS := {
	"performance": {"render_scale": 0.60, "aa": "off", "shadows": false, "fx": false},
	"balanced": {"render_scale": 0.80, "aa": "msaa2", "shadows": true, "fx": true},
	"quality": {"render_scale": 1.00, "aa": "msaa2", "shadows": true, "fx": true},
}

static var data: Dictionary = {}
static var loaded := false

static func ensure_loaded() -> void:
	if loaded:
		return
	loaded = true
	var start_preset := "balanced" if OS.has_feature("mobile") else "quality"
	data = {"quality": start_preset, "show_fps": false, "camera_distance": CAMERA_DEFAULT,
		"render_scale": 1.0, "aa": "msaa2", "shadows": true, "fx": true}
	for key in PRESETS[start_preset]:
		data[key] = PRESETS[start_preset][key]
	var cf := ConfigFile.new()
	if cf.load(PATH) == OK:
		if cf.has_section_key("settings", "render_scale"):
			data["render_scale"] = clampf(float(cf.get_value("settings", "render_scale")), 0.5, 1.0)
		if cf.has_section_key("settings", "aa"):
			var aa := str(cf.get_value("settings", "aa"))
			if AA_ORDER.has(aa):
				data["aa"] = aa
		if cf.has_section_key("settings", "camera_distance"):
			data["camera_distance"] = clampf(float(cf.get_value("settings", "camera_distance")),
				CAMERA_MIN, CAMERA_MAX)
		for key in ["shadows", "fx", "show_fps"]:
			if cf.has_section_key("settings", key):
				data[key] = bool(cf.get_value("settings", key))
	data["render_scale"] = snappedf(data["render_scale"], 0.05)
	data["camera_distance"] = snappedf(data["camera_distance"], CAMERA_STEP)
	data["quality"] = detect_preset()

static func detect_preset() -> String:
	for preset in PRESET_ORDER:
		var p: Dictionary = PRESETS[preset]
		if (is_equal_approx(float(data["render_scale"]), float(p["render_scale"]))
				and str(data["aa"]) == str(p["aa"])
				and bool(data["shadows"]) == bool(p["shadows"])
				and bool(data["fx"]) == bool(p["fx"])):
			return preset
	return "custom"

static func apply_preset(preset: String) -> void:
	ensure_loaded()
	if not PRESETS.has(preset):
		return
	for key in PRESETS[preset]:
		data[key] = PRESETS[preset][key]
	data["quality"] = preset
	save()

static func set_value(key: String, value: Variant) -> void:
	ensure_loaded()
	match key:
		"render_scale":
			data[key] = snappedf(clampf(float(value), 0.5, 1.0), 0.05)
		"camera_distance":
			data[key] = snappedf(clampf(float(value), CAMERA_MIN, CAMERA_MAX), CAMERA_STEP)
		"shadows", "fx", "show_fps":
			data[key] = bool(value)
		"aa":
			if AA_ORDER.has(str(value)):
				data[key] = str(value)
		_:
			data[key] = value
	data["quality"] = detect_preset()
	save()

static func reset_defaults() -> void:
	if FileAccess.file_exists(PATH):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(PATH))
	loaded = false
	ensure_loaded()
	save()

static func save() -> void:
	var cf := ConfigFile.new()
	for key in data:
		cf.set_value("settings", key, data[key])
	cf.save(PATH)
