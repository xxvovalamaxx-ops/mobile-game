extends Node
## Global run state, settings and cross-system signals (autoload "Game").

signal toast(text: String)
signal note_opened(title: String, body: String)
signal caught(count: int)
signal escaped(summary: Dictionary)
signal settings_changed

enum State { INTRO, PLAYING, CAUGHT, ESCAPED }

const SETTINGS_PATH := "user://settings.cfg"

var state: int = State.INTRO
var player: Player
var hunter: Hunter
var building: Building
var graph: RoomGraph
var director: Director

var rng := RandomNumberGenerator.new()

# Settings (saved to user://settings.cfg).
var look_sensitivity := 1.0
var hold_still_enabled := true
var haptics_enabled := true
var camera_motion := true
var render_scale := 1.0
var brightness := 1.0
var show_numbers := false        # the readout for the first runs on a real phone (src/ui/readout.gd)

## True when the touch HUD drives the game (phones, or desktop with `-- --touch`).
var touch_ui := false
var show_debug := false

# Run state.
var tension := 0.0          # 0..1, written by the hunter, read by heartbeat and HUD
var catches := 0
var time_inside := 0.0
var loudest := 0.0
var notes_read: Array[String] = []
var runs := 0               # visits already behind this player; kept with the settings
var run_seed := 0           # 0: the first visit, always the same (see changes.gd)
var forced_seed := -1       # tests, and `-- --run-seed=N`

var _clock := 0.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	rng.randomize()
	render_scale = phone_scale(DisplayServer.screen_get_size()) if is_mobile() else 1.0
	var args := OS.get_cmdline_user_args()
	touch_ui = is_mobile() or args.has("--touch")
	show_debug = args.has("--debug-hud")
	if touch_ui and not is_mobile():
		Input.emulate_touch_from_mouse = true
	load_settings()
	if args.has("--numbers"):
		show_numbers = true


## A phone's screen has far more pixels than its chip can light: the 3D picture has
## the same number of lines whatever the screen, and the interface over it stays sharp.
## The number, like every other picture setting for phones, is in project.godot (docs/PHONE.md).
static func phone_scale(screen: Vector2i) -> float:
	var lines := float(ProjectSettings.get_setting_with_override("afterward/phone/render_lines"))
	return clampf(lines / maxf(mini(screen.x, screen.y), 1.0), 0.5, 1.0)


func is_mobile() -> bool:
	return OS.has_feature("mobile")


## Game time in seconds. Stops while paused, so nothing in the world ages
## while a menu is open.
func now() -> float:
	return _clock


## Wall-clock time for UI gestures, which must keep working while paused.
func ui_now() -> float:
	return Time.get_ticks_msec() / 1000.0


func _physics_process(delta: float) -> void:
	if not get_tree().paused:
		_clock += delta


func reset_run() -> void:
	state = State.INTRO
	tension = 0.0
	catches = 0
	time_inside = 0.0
	loudest = 0.0
	notes_read.clear()
	NoiseBus.player_level = 0.0
	NoiseBus.last_player_noise_time = -100.0
	player = null
	hunter = null
	building = null
	graph = null
	director = null


## Which building this visit gets. Test and picture runs always get the first.
func begin_run() -> void:
	var args := OS.get_cmdline_user_args()
	for a in args:
		if a.begins_with("--run-seed="):
			forced_seed = int(a.get_slice("=", 1))
	if forced_seed >= 0:
		run_seed = forced_seed
	else:
		run_seed = 0 if runs == 0 or args.has("--skip-intro") else randi_range(1, 0x7fffffff)


## That visit is over: the next one finds things changed.
func end_run() -> void:
	runs += 1
	if not OS.get_cmdline_user_args().has("--skip-intro"):
		save_settings()


func playing() -> bool:
	return state == State.PLAYING


func say(text: String) -> void:
	toast.emit(text)


func vibrate(ms: int, amplitude: float = -1.0) -> void:
	if haptics_enabled and is_mobile():
		Input.vibrate_handheld(ms, amplitude)


func load_settings() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(SETTINGS_PATH) != OK:
		return
	look_sensitivity = cfg.get_value("controls", "look_sensitivity", look_sensitivity)
	hold_still_enabled = cfg.get_value("controls", "hold_still", hold_still_enabled)
	haptics_enabled = cfg.get_value("controls", "haptics", haptics_enabled)
	camera_motion = cfg.get_value("controls", "camera_motion", camera_motion)
	render_scale = cfg.get_value("video", "render_scale", render_scale)
	brightness = cfg.get_value("video", "brightness", brightness)
	runs = cfg.get_value("run", "count", runs)
	show_numbers = cfg.get_value("video", "show_numbers", show_numbers)


func save_settings() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("controls", "look_sensitivity", look_sensitivity)
	cfg.set_value("controls", "hold_still", hold_still_enabled)
	cfg.set_value("controls", "haptics", haptics_enabled)
	cfg.set_value("controls", "camera_motion", camera_motion)
	cfg.set_value("video", "render_scale", render_scale)
	cfg.set_value("video", "brightness", brightness)
	cfg.set_value("run", "count", runs)
	cfg.set_value("video", "show_numbers", show_numbers)
	cfg.save(SETTINGS_PATH)
	settings_changed.emit()


# ------------------------------------------------------------ kept between sessions (src/core/save_game.gd)

func to_save() -> Dictionary:
	return {
		"state": state, "clock": _clock, "catches": catches, "time_inside": time_inside, "loudest": loudest,
		"tension": tension, "notes": notes_read.duplicate(), "dice": rng.state,
	}


## `state` is main.gd's to act on.
func from_save(d: Dictionary) -> void:
	_clock = SaveFile.field(d, "clock", _clock)
	catches = SaveFile.field(d, "catches", 0)
	time_inside = SaveFile.field(d, "time_inside", 0.0)
	loudest = SaveFile.field(d, "loudest", 0.0)
	tension = SaveFile.field(d, "tension", 0.0)
	notes_read.clear()
	for title: Variant in SaveFile.field(d, "notes", []):
		if title is String:
			notes_read.append(title)
	rng.state = SaveFile.field(d, "dice", rng.state)
