class_name Hud
extends Control
## The in-game HUD and the touch controls. Everything is drawn with vectors
## (HudInk), so there are no image assets and it stays crisp on any screen.
##
## Left side: floating thumbstick. Right side: drag to look, tap to take, or
## touch-and-drag a door, drawer or fridge to move it by hand. A finger resting on
## a loose thing takes it in the hands; a tap then puts it down where you point.
##
## It keeps out of the picture: a few seconds after the last touch the controls
## sink to a trace of themselves, and the heartbeat and noise lines are only there
## while they have something to say. Sizes are in units of 1/720 screen height
## (about 11 to a millimetre on a phone).

const STICK_ZONE := 0.42      # fraction of the screen width that is the stick side
const STICK_REACH := 72.0     # thumb travel for a full walk: the edge of the ring
const RUN_FROM := 1.35        # past the ring by this much (in reaches), and held there, is a run
const RUN_UNTIL := 1.15       # eased back to here it is a walk again
const RUN_HOLD := 0.12        # seconds: a slip of the thumb is not a decision
const WALK_TOP := 0.919       # what player.speed_for() takes for its fastest walk
const TAP_TIME := 0.35
const INK := Color(0.91, 0.92, 0.87)
const HIT := 54.0             # how far from a button's middle a thumb still finds it
const HIT_MM := 4.6           # and never less than this on a small phone
const AWAKE := 4.0            # seconds the controls stay lit after a touch
const GHOST := 0.2            # what is left of them after that

# The heartbeat trace: seconds from the beat, height.
const WAVE: Array[Vector2] = [
	Vector2(-0.215, 0.0), Vector2(-0.18, 0.09), Vector2(-0.155, 0.13), Vector2(-0.13, 0.09), Vector2(-0.095, 0.0),
	Vector2(-0.062, 0.0), Vector2(-0.036, -0.24), Vector2(0.0, 1.0), Vector2(0.044, -0.78), Vector2(0.082, 0.06), Vector2(0.1, 0.0),
	Vector2(0.16, 0.04), Vector2(0.205, 0.17), Vector2(0.24, 0.21), Vector2(0.275, 0.14), Vector2(0.33, 0.0),
]
const PAPER := 74.0           # how fast it travels, units per second
const TRACE := 192.0          # and how far
const BAR_FULL := 90.0        # loudness at the end of the noise bar

var player: Player
## Set by Overlays while a menu or note is up. Fingers on the glass are let go.
var modal := false:
	set(on):
		if on != modal:
			modal = on
			if on:
				_release_all()
			wake()
## Swaps the thumbs: buttons left, stick right.
var mirrored := false:
	set(on):
		mirrored = on
		_release_all()
		_layout()

var _s := 1.0                 # UI scale (1 at 720p height)
var _px := 1.0                # one physical pixel in canvas units
var _margin := Vector2.ZERO
var _safe := Rect2i()
var _safe_check := 1.0
var _art: Dictionary = {}     # name -> ArrayMesh, from HudInk
var _art_px := 0.0
var _fingers: Dictionary = {} # index -> { role, start, time, travel }
var _stick_id := -1
var _stick_origin := Vector2.ZERO
var _stick_vec := Vector2.ZERO    # in reaches: 1 is the ring, up to 1.5 beyond it
var _running := false
var _run_wait := 0.0
var _stick_home := Vector2.ZERO
var _stick_seen := Vector2.ZERO   # where the ring is drawn: it glides home
var _knob_seen := Vector2.ZERO
var _buttons: Dictionary = {} # id -> { center, radius, hit }
var _glow: Dictionary = {}    # id -> Vector3(on, pressed, visible), each eased 0..1
var _pressed_button: StringName = &""
var _pressed_flash := 0.0
var _awake_left := 8.0        # longer the first time, so they are found
var _presence := 0.0
var _toast := ""
var _toast_time := 0.0
var _vitals_alpha := 0.0
var _noise_due := 0.0         # the loudest sound the bar has not caught up with yet
var _noise_shown := 0.0
var _noise_peak := 0.0
var _noise_hold := 0.0
var _door_carry := 0.0
var _clock := 0.0
var _beat_timer := 0.0
var _beats: Array[Vector4] = []   # time, strength, roughness, squeeze; the last one is yet to come
var _dub_pending := -1.0
var _cue: StringName = &""
var _cue_on: Node3D
var _cue_world := Vector3.ZERO
var _cue_alpha := 0.0
var _cue_time := 0.0
var _rng := RandomNumberGenerator.new()   # its own, so drawing never changes the run
var _font: FontVariation


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_font = FontVariation.new()
	_font.base_font = ThemeDB.fallback_font
	_font.spacing_glyph = 1
	Game.toast.connect(_on_toast)
	NoiseBus.noise_emitted.connect(_on_noise)
	resized.connect(_layout)
	_layout()


func _on_toast(text: String) -> void:
	_toast = text
	_toast_time = 2.6


## The bar climbs to what was really emitted, before it starts to fall.
func _on_noise(event: Dictionary) -> void:
	if event.by_player:
		_noise_due = maxf(_noise_due, event.loudness)


## Brings the controls back to full strength.
func wake() -> void:
	_awake_left = maxf(_awake_left, AWAKE)


## How far to keep from the screen edges, in pixels, given the part of the screen
## that no notch or rounded corner cuts into. The same on both sides, so turning
## the phone round does not move anything under your thumbs.
static func insets(win: Vector2, safe: Rect2) -> Vector2:
	if win.x <= 0.0 or win.y <= 0.0 or safe.size.x <= 0.0 or safe.size.y <= 0.0:
		return Vector2.ZERO
	return Vector2(
		maxf(0.0, maxf(safe.position.x, win.x - safe.end.x)),
		maxf(0.0, maxf(safe.position.y, win.y - safe.end.y)))


func _layout() -> void:
	var win := Vector2(DisplayServer.window_get_size())
	_px = clampf(size.y / win.y, 0.2, 2.0) if win.y > 0.0 and size.y > 0.0 else 1.0
	_s = maxf(size.y, 1.0) / 720.0
	_margin = Vector2(24, 22)
	var hit := HIT
	if Game.is_mobile() and win.y > 0.0:
		var mm := win.y / maxf(DisplayServer.screen_get_dpi(), 72.0) * 25.4
		# A thumb is the same size on a tablet: stop growing with the glass.
		if mm > 85.0:
			_s *= 85.0 / mm
		hit = maxf(hit, HIT_MM * size.y / mm / _s)
		_safe = DisplayServer.get_display_safe_area()
		_margin = _margin.max(insets(win, Rect2(_safe)) * _px / _s + Vector2(8, 8))
	_margin *= _s
	if _art.is_empty() or not is_equal_approx(_art_px, _px / _s):
		_art_px = _px / _s
		_art = HudInk.build_set(_art_px)
	var w := size.x
	var h := size.y
	_buttons = {
		&"light": {"center": Vector2(w - _margin.x - 50 * _s, h - _margin.y - 152 * _s), "radius": 35.0 * _s, "hit": hit * _s},
		&"crouch": {"center": Vector2(w - _margin.x - 126 * _s, h - _margin.y - 64 * _s), "radius": 35.0 * _s, "hit": hit * _s},
		&"throw": {"center": Vector2(w - _margin.x - 42 * _s, h - _margin.y - 270 * _s), "radius": 35.0 * _s, "hit": hit * _s},
		&"pause": {"center": Vector2(w - _margin.x - 17 * _s, _margin.y + 17 * _s), "radius": 18.0 * _s, "hit": hit * _s},
	}
	_stick_home = Vector2(_margin.x + 102 * _s, h - _margin.y - 115 * _s)
	if mirrored:
		_stick_home.x = w - _stick_home.x
		for id: StringName in [&"light", &"crouch", &"throw"]:
			_buttons[id].center.x = w - _buttons[id].center.x
	if _stick_id == -1:
		_stick_seen = _stick_home


func _button_visible(id: StringName) -> bool:
	if id == &"throw":
		return player != null and player.can_throw()
	return true


## The button a thumb at `pos` means: the nearest one within reach.
func button_at(pos: Vector2) -> StringName:
	var best: StringName = &""
	var best_d := INF
	for id: StringName in _buttons:
		if not _button_visible(id):
			continue
		var d := pos.distance_to(_buttons[id].center)
		if d <= _buttons[id].hit and d < best_d:
			best = id
			best_d = d
	return best


func _on_stick_side(pos: Vector2) -> bool:
	return (size.x - pos.x if mirrored else pos.x) < size.x * STICK_ZONE


# ------------------------------------------------------------ touch routing

func _input(event: InputEvent) -> void:
	if not Game.touch_ui:
		return
	if modal or not Game.playing() or player == null:
		_release_all()
		return
	if event is InputEventScreenTouch:
		var t := event as InputEventScreenTouch
		if t.pressed:
			_press(t.index, t.position)
		else:
			_release(t.index, t.position)
	elif event is InputEventScreenDrag:
		var d := event as InputEventScreenDrag
		_drag(d.index, d.position, d.relative)


func _press(index: int, pos: Vector2) -> void:
	wake()
	var id := button_at(pos)
	if id != &"":
		_fingers[index] = {"role": &"button", "id": id, "time": Game.ui_now()}
		_pressed_button = id
		_pressed_flash = 0.14
		# A throw leaves with the thumb: resting it there takes the thing in hand instead.
		if id != &"throw":
			_trigger(id)
		return
	if _on_stick_side(pos) and _stick_id == -1:
		_stick_id = index
		_stick_origin = pos
		_stick_vec = Vector2.ZERO
		_fingers[index] = {"role": &"stick"}
		return
	var role: StringName = &"look"
	if player.touch_begin(pos):
		role = &"grab"
	_fingers[index] = {"role": role, "start": pos, "time": Game.ui_now(), "travel": 0.0}


func _drag(index: int, pos: Vector2, rel: Vector2) -> void:
	if not _fingers.has(index):
		return
	var f: Dictionary = _fingers[index]
	match f.role:
		&"stick":
			var radius := STICK_REACH * _s
			var v := pos - _stick_origin
			# A thumb that wanders drags the stick along with it.
			if v.length() > radius * 1.5:
				_stick_origin = pos - v.normalized() * radius * 1.5
				v = pos - _stick_origin
			_stick_vec = v / radius
		&"look", &"haul":
			f.travel += rel.length()
			player.look(rel * 720.0 / maxf(size.y, 1.0))
		&"grab":
			f.travel += rel.length()
			player.grab_drag(rel)


func _release(index: int, pos: Vector2) -> void:
	if not _fingers.has(index):
		return
	var f: Dictionary = _fingers[index]
	_fingers.erase(index)
	match f.role:
		&"stick":
			_stick_id = -1
			_stick_vec = Vector2.ZERO
		&"look":
			if not f.has("done") and _is_tap(f):
				player.tap(pos)
		&"grab":
			player.touch_end()
			if player.hands.held != null and _is_tap(f):
				player.tap(pos)      # set against that door
		&"haul":
			player.hands.drop()
		&"button":
			if f.id == &"throw" and not f.has("done"):
				_trigger(&"throw")


func _is_tap(f: Dictionary) -> bool:
	return f.travel < 14.0 * _s and Game.ui_now() - f.time < TAP_TIME


## Fingers that have stayed where they came down.
func _rest_fingers() -> void:
	for index: int in _fingers:
		var f: Dictionary = _fingers[index]
		if f.has("done") or Game.ui_now() - float(f.get("time", INF)) < Player.HOLD_TIME:
			continue
		if f.role == &"look" and f.travel < 14.0 * _s:
			f.done = true
			if player.hold(f.start) == &"haul":
				f.role = &"haul"
		elif f.role == &"button" and f.id == &"throw":
			f.done = true
			player.draw_item()


func _release_all() -> void:
	if _fingers.is_empty():
		return
	for index: int in _fingers.keys():
		if _fingers[index].role == &"grab" and player != null:
			player.touch_end()
		elif _fingers[index].role == &"haul" and player != null:
			player.hands.drop()
	_fingers.clear()
	_stick_id = -1
	_stick_vec = Vector2.ZERO


func _trigger(id: StringName) -> void:
	match id:
		&"light":
			player.toggle_flashlight()
		&"crouch":
			player.toggle_crouch()
		&"throw":
			player.throw_item()
		&"pause":
			var overlays := get_parent().get_node_or_null("Overlays")
			if overlays != null:
				overlays.open_pause()
	Game.vibrate(8, 0.2)


# ------------------------------------------------------------ per-frame

func _process(delta: float) -> void:
	if player != null and Game.touch_ui:
		_rest_fingers()
		var push := _stick_vec.length()
		_run_wait = _run_wait + delta if push > RUN_FROM else 0.0
		if not _running and _run_wait >= RUN_HOLD and not player.crouching:
			_running = true
			Game.vibrate(12, 0.35)
		elif _running and (push < RUN_UNTIL or player.crouching):
			_running = false
		var v := Vector2.ZERO
		if push >= 0.12:
			v = _stick_vec / push * (1.0 if _running else minf(push, 1.0) * WALK_TOP)
		player.move_input = Vector2(v.x, -v.y)
	_clock += delta
	_toast_time = maxf(0.0, _toast_time - delta)
	_pressed_flash = maxf(0.0, _pressed_flash - delta)
	_heartbeat(delta)
	_ease_controls(delta)
	_ease_vitals(delta)
	_ease_cue(delta)
	queue_redraw()


func _ease_controls(delta: float) -> void:
	_awake_left = maxf(0.0, _awake_left - delta)
	_presence = move_toward(_presence, 1.0 if _awake_left > 0.0 else 0.0, delta * (8.0 if _awake_left > 0.0 else 0.7))
	var k := 1.0 - exp(-delta * 14.0)
	if _stick_id != -1:
		_stick_seen = _stick_origin
	else:
		_stick_seen = _stick_seen.lerp(_stick_home, k)
	# The knob stops at the ring, and only steps over it for a run.
	_knob_seen = _knob_seen.lerp(_stick_vec.limit_length(1.4 if _running else 1.0), 1.0 - exp(-delta * 30.0))
	if player == null:
		return
	var down: Array[StringName] = []
	for f: Dictionary in _fingers.values():
		if f.role == &"button":
			down.append(f.id)
	if _pressed_flash > 0.0:
		down.append(_pressed_button)
	for id: StringName in _buttons:
		var g: Vector3 = _glow.get(id, Vector3.ZERO)
		var on := (id == &"light" and player.flashlight_on) or (id == &"crouch" and player.crouching)
		var there := _button_visible(id)
		if id == &"throw" and there and g.z == 0.0:
			wake()
		g.x = move_toward(g.x, 1.0 if on else 0.0, delta * 7.0)
		g.y = move_toward(g.y, 1.0 if down.has(id) else 0.0, delta * (18.0 if down.has(id) else 6.0))
		g.z = move_toward(g.z, 1.0 if there else 0.0, delta * 4.0)
		_glow[id] = g
	# A notch can be reported late, and can change when the phone is turned round.
	_safe_check -= delta
	if _safe_check <= 0.0 and Game.is_mobile():
		_safe_check = 1.0
		if DisplayServer.get_display_safe_area() != _safe:
			_layout()


func _ease_vitals(delta: float) -> void:
	var level := NoiseBus.player_level
	if _noise_due > _noise_shown:
		_noise_shown = minf(_noise_due, _noise_shown + delta * 420.0)
	else:
		_noise_due = 0.0
		_noise_shown = maxf(level, _noise_shown - delta * 60.0)
	_noise_hold -= delta
	if _noise_shown >= _noise_peak:
		_noise_peak = _noise_shown
		_noise_hold = 0.7
	elif _noise_hold <= 0.0:
		_noise_peak = maxf(_noise_shown, _noise_peak - delta * 26.0)
	var busy := level > 3.0 or Game.tension > 0.12 or Game.now() - NoiseBus.last_player_noise_time < 2.5
	_vitals_alpha = move_toward(_vitals_alpha, 1.0 if busy and Game.playing() else 0.0, delta * (4.0 if busy else 0.8))


## Loudness that is still heard on the far side of a shut door.
func door_carry() -> float:
	if _door_carry <= 0.0 and Game.graph != null:
		var muffle := 0.0
		for p: RoomGraph.Portal in Game.graph.portals.values():
			muffle = maxf(muffle, p.door_muffle)
		_door_carry = muffle + Hunter.BASE_THRESHOLD + RoomGraph.distance_loss(2.0)
	return _door_carry


## Heart rate follows tension. Sound and haptics are twins: muted players feel it.
func _heartbeat(delta: float) -> void:
	if _dub_pending >= 0.0:
		_dub_pending -= delta
		if _dub_pending < 0.0 and Game.tension > 0.3:
			Game.vibrate(28, clampf(0.25 + Game.tension * 0.5, 0.0, 1.0))
	if not Game.playing():
		return
	var gap := 60.0 / lerpf(54.0, 138.0, Game.tension)
	_beat_timer -= delta
	# A fright does not wait for the slow beat it interrupts.
	if _beat_timer > gap * 1.2:
		_beat_timer = gap
		if not _beats.is_empty():
			_beats[-1].x = _clock + gap
	if _beat_timer > 0.0:
		return
	if Game.tension > 0.1:
		Sfx.play(&"heartbeat", lerpf(-30.0, -5.0, Game.tension), lerpf(0.9, 1.15, Game.tension))
	if Game.tension > 0.3:
		Game.vibrate(40, clampf(0.3 + Game.tension * 0.7, 0.0, 1.0))
		_dub_pending = 0.17
	# The next one is known now, so the trace can lead into it.
	var rough := smoothstep(0.25, 1.0, Game.tension)
	gap *= 1.0 + _rng.randf_range(-0.13, 0.13) * rough
	_beat_timer = gap
	var strength := lerpf(0.6, 1.0, Game.tension) * _rng.randf_range(1.0 - 0.06 - rough * 0.2, 1.05)
	_beats.append(Vector4(_clock + gap, strength, rough, clampf(gap / 0.78, 0.55, 1.0)))
	while _beats[0].x < _clock - TRACE / PAPER - 1.0:
		_beats.pop_front()


## The heartbeat line, newest first: x runs from 0 (now) to TRACE, y is 1 at the
## top of a full beat. Each beat is born at the left and travels right.
func trace_points() -> PackedVector2Array:
	var out := PackedVector2Array()
	var span := TRACE / PAPER
	var later := _clock + 0.05
	var raw := PackedVector2Array([Vector2(-0.05, 0.0)])   # age in seconds, height
	for i in range(_beats.size() - 1, -1, -1):
		var b := _beats[i]
		var tail := b.x + WAVE[-1].x * b.w
		_tremble(raw, later, tail, b.z)
		for j in range(WAVE.size() - 1, -1, -1):
			# The small waves close up on a fast heart; the spike keeps its width.
			var t := b.x + WAVE[j].x * (b.w if absf(WAVE[j].x) > 0.1 else 1.0)
			if t < later - 0.004:
				raw.append(Vector2(_clock - t, WAVE[j].y * b.y + _shiver(b.x * 7.0 + j) * b.z * 0.09))
				later = t
	_tremble(raw, later, _clock - span - 0.05, _beats[0].z if not _beats.is_empty() else 0.0)
	raw.append(Vector2(span + 0.05, 0.0))
	for i in raw.size() - 1:
		var a := raw[i]
		var c := raw[i + 1]
		if c.x <= 0.0 or a.x >= span or c.x <= a.x:
			continue
		if out.is_empty():
			out.append(Vector2(0.0, lerpf(a.y, c.y, inverse_lerp(a.x, c.x, 0.0))) if a.x < 0.0 else Vector2(a.x * PAPER, a.y))
		out.append(Vector2(TRACE, lerpf(a.y, c.y, inverse_lerp(a.x, c.x, span))) if c.x > span else Vector2(c.x * PAPER, c.y))
	return out


## Between beats a calm line is flat; a frightened one shakes.
func _tremble(raw: PackedVector2Array, from: float, to: float, rough: float) -> void:
	const STEP := 0.032
	if rough < 0.02:
		return
	var tick := floori(from / STEP - 0.3)
	while tick * STEP > to + STEP * 0.3:
		raw.append(Vector2(_clock - tick * STEP, _shiver(tick) * rough * 0.16))
		tick -= 1


## A fixed random height, -1..1, for a given number.
static func _shiver(n: float) -> float:
	return fposmod(sin(n * 12.9898) * 43758.5453, 1.0) * 2.0 - 1.0


func _ease_cue(delta: float) -> void:
	var on: Node3D = null
	if player != null and Game.playing():
		if player.grabbed != null and is_instance_valid(player.grabbed):
			on = player.grabbed
		elif player.focus != null and is_instance_valid(player.focus) and (player.hands.held == null or player.focus is Draggable):
			on = player.focus
	if on == null:
		_cue_alpha = move_toward(_cue_alpha, 0.0, delta * 4.0)
		_cue_on = null
		return
	var target := player.focus_point
	var d := on as Draggable
	if d == null:
		# A fingertip on what goes in the pack, an open hand on what can be moved.
		var plain := on is Still or (on is Loose and (on as Loose).item_id == &"")
		_cue = &"open" if plain else &"point"
		if not on is Still:
			target = on.global_position + Vector3.UP * (0.0 if plain else 0.07)
	elif d == player.grabbed:
		_cue = &"fist"
		target = d.grab_point_world()
	else:
		_cue = &"lock" if d.locked and not player.has_item(d.key_item) else &"open"
		var handle := d.handle_world()
		if not player.cam.is_position_behind(handle) and player.cam.unproject_position(handle).distance_to(size * 0.5) < size.y * 0.42:
			target = handle
	if on != _cue_on:
		_cue_on = on
		_cue_time = 0.0
		_cue_world = target
	_cue_time += delta
	_cue_world = _cue_world.lerp(target, 1.0 - exp(-delta * 18.0))
	# Said once, then it steps back.
	var loud := 0.66 if _cue_time < 1.6 or _cue == &"fist" else 0.36
	_cue_alpha = move_toward(_cue_alpha, loud, delta * (4.0 if _cue_alpha < loud else 0.8))


# ------------------------------------------------------------ drawing

func _draw() -> void:
	if player == null or not Game.playing() or modal:
		return
	_draw_cue()
	if Game.touch_ui:
		_draw_stick()
		_draw_buttons()
	_draw_vitals()
	_draw_toast()
	if Game.show_debug:
		_draw_debug()


func _stamp(id: StringName, at: Vector2, alpha: float, zoom: float = 1.0, angle: float = 0.0, ink: Color = INK) -> void:
	if alpha > 0.004:
		draw_mesh(_art[id], null, Transform2D(angle, Vector2.ONE * _s * zoom, 0.0, at), Color(ink, alpha))


func _draw_stick() -> void:
	var held := _stick_id != -1
	var seen := lerpf(GHOST, 1.0, _presence)
	if held:
		seen = maxf(seen, 0.62)
	_stamp(&"stick", _stick_seen, seen * 0.46)
	for i in 4:
		var side := Vector2.from_angle(i * PI * 0.5)
		_stamp(&"arrow", _stick_seen, seen * (0.42 + 0.5 * maxf(0.0, side.dot(_knob_seen))), 1.0, i * PI * 0.5)
	_stamp(&"knob", _stick_seen + _knob_seen * 56.0 * _s, seen * (0.72 if held else 0.55))


func _draw_buttons() -> void:
	for id: StringName in _buttons:
		var g: Vector3 = _glow.get(id, Vector3.ZERO)
		var c: Vector2 = _buttons[id].center
		var seen := lerpf(GHOST + 0.14 * g.x, 1.0, _presence) * g.z
		var zoom := 1.0 - 0.07 * g.y
		if id == &"pause":
			_stamp(&"pause", c, seen * lerpf(0.46, 1.0, g.y), zoom)
			continue
		_stamp(&"disc", c, seen * maxf(0.09 * g.x, 0.28 * g.y), zoom)
		_stamp(&"ring", c, seen * lerpf(0.44, 0.85, maxf(g.x * 0.5, g.y)), zoom)
		_stamp(id, c, seen * lerpf(0.5, 0.95, maxf(g.x * 0.5, g.y)), zoom)
		if id == &"light":
			_stamp(&"rays", c, seen * lerpf(0.72, 0.95, g.y) * g.x, zoom)


## The contextual hand: open on what can be moved, a fingertip on what can be
## taken or read, closed while holding, a padlock when it will not give.
func _draw_cue() -> void:
	if _cue_alpha <= 0.0 or player.cam.is_position_behind(_cue_world):
		if not Game.touch_ui:
			draw_circle(size * 0.5, 1.6 * _s, Color(INK, 0.25), true, -1.0, true)
		return
	var p := player.cam.unproject_position(_cue_world)
	if _cue == &"point":
		p.y -= 24.0 * _s     # above the thing, not over it
	_stamp(_cue, p, _cue_alpha, 0.88)
	var d := _cue_on as Draggable
	if d == null or _cue == &"lock":
		return
	# The way the finger has to go.
	var way := d.screen_tangent(player.cam)
	if way.length() <= size.y * 0.06:
		way = Vector2.UP * d.away_sign(player.cam)
	if d.max_value < -d.min_value:
		way = -way
	var angle := way.angle()
	_stamp(&"chevron", p + Vector2.from_angle(angle) * 19.0 * _s, _cue_alpha * 0.8, 0.88, angle)
	if d.open_fraction() > 0.04:
		_stamp(&"chevron", p - Vector2.from_angle(angle) * 19.0 * _s, _cue_alpha * 0.8, 0.88, angle + PI)


func _draw_vitals() -> void:
	var a := _vitals_alpha
	if a <= 0.01:
		return
	_stamp(&"vitals", _margin, 0.36 * a)
	# Drawn in physical pixels, so the soft edge of the line is one pixel too.
	var pts := trace_points()
	var tint := PackedColorArray()
	var k := _s / _px
	for i in pts.size():
		var x := pts[i].x
		tint.append(Color(INK, a * lerpf(0.95, 0.55, minf(x / 70.0, 1.0)) * (1.0 - smoothstep(TRACE * 0.45, TRACE, x))))
		pts[i] = Vector2(x, -pts[i].y * 13.5) * k
	draw_set_transform(_margin + Vector2(4.0, 17.5) * _s, 0.0, Vector2.ONE * _px)
	if pts.size() > 1:
		draw_polyline_colors(pts, tint, maxf(1.0, 1.05 * k), true)
		draw_circle(pts[0], 1.5 * k, Color(INK, a), true, -1.0, true)
	draw_set_transform(Vector2.ZERO)
	# How loud you have just been, with the last peak fading behind it.
	var from := _margin + Vector2(2.0, 38.0) * _s
	var full := Vector2(196.0, 6.0) * _s
	draw_rect(Rect2(from, full), Color(INK, 0.06 * a))
	var peak := clampf(_noise_peak / BAR_FULL, 0.0, 1.0)
	var level := clampf(_noise_shown / BAR_FULL, 0.0, 1.0)
	draw_rect(Rect2(from + Vector2(full.x * level, 0.0), Vector2(full.x * (peak - level), full.y)), Color(INK, 0.24 * a))
	draw_rect(Rect2(from, Vector2(full.x * level, full.y)), Color(INK, 0.66 * a))
	# Past this mark a shut door no longer keeps it in.
	var carry := door_carry()
	if carry > 0.0:
		var x := from.x + full.x * carry / BAR_FULL
		var over := _noise_peak >= carry
		draw_rect(Rect2(x, from.y - 4.5 * _s, maxf(_px, 1.0 * _s), full.y + 9.0 * _s), Color(INK, (0.95 if over else 0.4) * a))


## A word or two at the top of the picture, clear of the floor and the torch.
func _draw_toast() -> void:
	if _toast_time <= 0.0 or _toast == "":
		return
	var a := clampf(_toast_time / 0.6, 0.0, 1.0) * clampf((2.6 - _toast_time) / 0.2, 0.0, 1.0)
	var fs := int(19 * _s)
	var tw := _font.get_string_size(_toast, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var pos := Vector2((size.x - tw) * 0.5, _margin.y + 26 * _s)
	draw_string_outline(_font, pos, _toast, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, int(5 * _s), Color(0, 0, 0, 0.35 * a))
	draw_string(_font, pos, _toast, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(INK, 0.8 * a))


func _draw_debug() -> void:
	var h := Game.hunter
	if h == null:
		return
	var lines := [
		"hunter: %s  t=%.1f" % [Hunter.State.keys()[h.state], h.state_time],
		"tension %.2f  noise %.0f  inside %.0fs" % [Game.tension, NoiseBus.player_level, Game.time_inside],
		"room %s  hunter room %s" % [Game.graph.room_at(player.global_position), Game.graph.room_at(h.global_position)],
		"fps %d" % Engine.get_frames_per_second(),
	]
	for i in lines.size():
		draw_string(_font, Vector2(_margin.x + 6 * _s, size.y * 0.3 + i * 20 * _s), lines[i], HORIZONTAL_ALIGNMENT_LEFT, -1, int(15 * _s), Color(1, 1, 0.6, 0.9))
