class_name Hud
extends Control
## The in-game HUD and the touch controls. Everything is drawn with vectors, so
## there are no image assets and it stays crisp on any screen.
##
## Left side: floating thumbstick. Right side: drag to look, tap to take, or
## touch-and-drag a door, drawer or fridge to move it by hand.

const STICK_ZONE := 0.42      # fraction of the screen width that is the stick side
const TAP_TIME := 0.35
const INK := Color(0.92, 0.95, 0.9)

var player: Player
var modal := false            # set by Overlays while a menu or note is up

var _s := 1.0                 # UI scale (1 at 720p height)
var _margin := Vector2.ZERO
var _fingers: Dictionary = {} # index -> { role, start, time, travel }
var _stick_id := -1
var _stick_origin := Vector2.ZERO
var _stick_vec := Vector2.ZERO
var _buttons: Dictionary = {} # id -> { center, radius }
var _pressed_button: StringName = &""
var _pressed_flash := 0.0
var _toast := ""
var _toast_time := 0.0
var _vitals_alpha := 0.0
var _beat_timer := 0.0
var _beat_phase := 1.0        # 0 at the beat, grows after
var _dub_pending := -1.0
var _font: Font


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_font = ThemeDB.fallback_font
	Game.toast.connect(_on_toast)
	resized.connect(_layout)
	_layout()


func _on_toast(text: String) -> void:
	_toast = text
	_toast_time = 2.6


func _layout() -> void:
	_s = maxf(size.y, 1.0) / 720.0
	# Keep clear of notches and rounded corners.
	var win := Vector2(DisplayServer.window_get_size())
	var safe := DisplayServer.get_display_safe_area()
	_margin = Vector2(20, 16) * _s
	if win.x > 0 and safe.size.x > 0 and Game.is_mobile():
		var k := size.x / win.x
		_margin.x = maxf(_margin.x, maxf(safe.position.x, win.x - safe.end.x) * k + 10.0 * _s)
		_margin.y = maxf(_margin.y, maxf(safe.position.y, win.y - safe.end.y) * k + 8.0 * _s)
	var w := size.x
	var h := size.y
	_buttons = {
		&"light": {"center": Vector2(w - _margin.x - 78 * _s, h - _margin.y - 232 * _s), "radius": 44.0 * _s},
		&"crouch": {"center": Vector2(w - _margin.x - 150 * _s, h - _margin.y - 104 * _s), "radius": 44.0 * _s},
		&"throw": {"center": Vector2(w - _margin.x - 196 * _s, h - _margin.y - 262 * _s), "radius": 38.0 * _s},
		&"pause": {"center": Vector2(w - _margin.x - 30 * _s, _margin.y + 30 * _s), "radius": 24.0 * _s},
	}


func _button_visible(id: StringName) -> bool:
	if id == &"throw":
		return player != null and player.can_throw()
	return true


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
	for id: StringName in _buttons:
		if not _button_visible(id):
			continue
		var b: Dictionary = _buttons[id]
		if pos.distance_to(b.center) <= b.radius * 1.3:
			_fingers[index] = {"role": &"button"}
			_pressed_button = id
			_pressed_flash = 0.18
			_trigger(id)
			return
	if pos.x < size.x * STICK_ZONE and _stick_id == -1:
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
			var radius := 72.0 * _s
			var v := pos - _stick_origin
			# A thumb that wanders drags the stick along with it.
			if v.length() > radius * 1.5:
				_stick_origin = pos - v.normalized() * radius * 1.5
				v = pos - _stick_origin
			_stick_vec = (v / radius).limit_length(1.0)
		&"look":
			f.travel += rel.length()
			player.look(rel / _s)
		&"grab":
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
			if f.travel < 14.0 * _s and Game.ui_now() - f.time < TAP_TIME:
				player.tap(pos)
		&"grab":
			player.touch_end()


func _release_all() -> void:
	if _fingers.is_empty():
		return
	for index: int in _fingers.keys():
		if _fingers[index].role == &"grab" and player != null:
			player.touch_end()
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
		var v := _stick_vec
		if v.length() < 0.12:
			v = Vector2.ZERO
		player.move_input = Vector2(v.x, -v.y)
	_toast_time = maxf(0.0, _toast_time - delta)
	_pressed_flash = maxf(0.0, _pressed_flash - delta)
	_heartbeat(delta)
	var show_vitals := NoiseBus.player_level > 3.0 or Game.tension > 0.12 or Game.now() - NoiseBus.last_player_noise_time < 2.5
	_vitals_alpha = move_toward(_vitals_alpha, 1.0 if show_vitals and Game.playing() else 0.0, delta * (4.0 if show_vitals else 0.8))
	queue_redraw()


## Heart rate follows tension. Sound and haptics are twins: muted players feel it.
func _heartbeat(delta: float) -> void:
	_beat_phase += delta
	if _dub_pending >= 0.0:
		_dub_pending -= delta
		if _dub_pending < 0.0 and Game.tension > 0.3:
			Game.vibrate(28, clampf(0.25 + Game.tension * 0.5, 0.0, 1.0))
	if not Game.playing():
		return
	var bpm := lerpf(54.0, 138.0, Game.tension)
	_beat_timer -= delta
	if _beat_timer <= 0.0:
		_beat_timer = 60.0 / bpm
		_beat_phase = 0.0
		if Game.tension > 0.1:
			Sfx.play(&"heartbeat", lerpf(-30.0, -5.0, Game.tension), lerpf(0.9, 1.15, Game.tension))
		if Game.tension > 0.3:
			Game.vibrate(40, clampf(0.3 + Game.tension * 0.7, 0.0, 1.0))
			_dub_pending = 0.17


# ------------------------------------------------------------ drawing

func _draw() -> void:
	if player == null or not Game.playing() or modal:
		return
	if Game.touch_ui:
		_draw_stick()
		_draw_buttons()
	_draw_reticle()
	_draw_vitals()
	_draw_toast()
	if Game.show_debug:
		_draw_debug()


func _draw_stick() -> void:
	var radius := 72.0 * _s
	var origin := _stick_origin
	var active := _stick_id != -1
	if not active:
		origin = Vector2(_margin.x + 118 * _s, size.y - _margin.y - 128 * _s)
	var a := 0.34 if active else 0.14
	draw_arc(origin, radius, 0.0, TAU, 48, Color(INK, a), 2.0 * _s, true)
	draw_circle(origin, radius, Color(INK, a * 0.12))
	draw_circle(origin + _stick_vec * radius, 30.0 * _s, Color(INK, 0.4 if active else 0.16))


func _draw_buttons() -> void:
	for id: StringName in _buttons:
		if not _button_visible(id):
			continue
		var b: Dictionary = _buttons[id]
		var c: Vector2 = b.center
		var r: float = b.radius
		var on := (id == &"light" and player.flashlight_on) or (id == &"crouch" and player.crouching)
		var flash := 0.25 if (_pressed_button == id and _pressed_flash > 0.0) else 0.0
		draw_circle(c, r, Color(INK, (0.2 if on else 0.06) + flash))
		draw_arc(c, r, 0.0, TAU, 40, Color(INK, 0.5 if on else 0.3), 2.0 * _s, true)
		var ink := Color(INK, 0.9 if on else 0.65)
		match id:
			&"light":
				_icon_flashlight(c, ink)
			&"crouch":
				_icon_crouch(c, ink)
			&"throw":
				_icon_throw(c, ink)
			&"pause":
				draw_rect(Rect2(c + Vector2(-8, -9) * _s, Vector2(5, 18) * _s), ink)
				draw_rect(Rect2(c + Vector2(3, -9) * _s, Vector2(5, 18) * _s), ink)


func _icon_flashlight(c: Vector2, ink: Color) -> void:
	draw_set_transform(c, -PI * 0.25, Vector2(_s, _s))
	draw_rect(Rect2(-17, -5, 20, 10), ink)
	draw_colored_polygon(PackedVector2Array([Vector2(3, -5), Vector2(12, -10), Vector2(12, 10), Vector2(3, 5)]), ink)
	for a in [-0.5, 0.0, 0.5]:
		var dir := Vector2.from_angle(a)
		draw_line(Vector2(15, 0) + dir * 2.0, Vector2(15, 0) + dir * 9.0, ink, 2.0)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _icon_crouch(c: Vector2, ink: Color) -> void:
	draw_set_transform(c, 0.0, Vector2(_s, _s))
	draw_circle(Vector2(-2, -13), 5.0, ink)
	draw_polyline(PackedVector2Array([Vector2(-3, -7), Vector2(-7, 3), Vector2(5, 4), Vector2(1, 15), Vector2(9, 15)]), ink, 3.0, true)
	draw_polyline(PackedVector2Array([Vector2(-5, -3), Vector2(5, -4), Vector2(9, 2)]), ink, 3.0, true)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _icon_throw(c: Vector2, ink: Color) -> void:
	draw_set_transform(c, 0.0, Vector2(_s, _s))
	draw_arc(Vector2(0, 6), 14.0, PI * 1.1, PI * 1.9, 16, ink, 2.5, true)
	draw_colored_polygon(PackedVector2Array([Vector2(15, -1), Vector2(8, -6), Vector2(8, 4)]), ink)
	draw_circle(Vector2(-13, 3), 4.0, ink)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## The contextual hand: a ring where something can be touched, filled while held.
func _draw_reticle() -> void:
	var center := size * 0.5
	if player.grabbed != null:
		var p := player.cam.unproject_position(player.grabbed.grab_point_world())
		draw_circle(p, 9.0 * _s, Color(INK, 0.75))
		draw_arc(p, 20.0 * _s, 0.0, TAU, 32, Color(INK, 0.5), 2.0 * _s, true)
		return
	if player.focus != null and is_instance_valid(player.focus) and not player.cam.is_position_behind(player.focus_point):
		var p := player.cam.unproject_position(player.focus_point)
		draw_arc(p, 17.0 * _s, 0.0, TAU, 32, Color(INK, 0.8), 2.5 * _s, true)
		draw_circle(p, 3.5 * _s, Color(INK, 0.85))
		var d := player.focus as Draggable
		if d != null and d.locked:
			draw_rect(Rect2(p + Vector2(-6, 24) * _s, Vector2(12, 9) * _s), Color(INK, 0.8))
			draw_arc(p + Vector2(0, 24) * _s, 4.5 * _s, PI, TAU, 12, Color(INK, 0.8), 2.0 * _s, true)
		return
	draw_circle(center, 2.0 * _s, Color(INK, 0.28))


func _draw_vitals() -> void:
	if _vitals_alpha <= 0.01:
		return
	var a := _vitals_alpha
	var origin := Vector2(_margin.x + 6 * _s, _margin.y + 14 * _s)
	var w := 178.0 * _s
	# Heartbeat trace: a flat line with one spike that travels after each beat.
	var pts := PackedVector2Array()
	var spike_x := clampf(_beat_phase * 1.6, 0.0, 1.0)
	var amp := lerpf(5.0, 15.0, Game.tension) * _s
	var n := 44
	for i in n + 1:
		var u := float(i) / n
		var d := (u - spike_x) * 16.0
		var y := 0.0
		if absf(d) < 1.0:
			y = -sin(d * PI) * amp * (1.0 - absf(d) * 0.3)
		pts.append(origin + Vector2(u * w, y))
	draw_polyline(pts, Color(INK, 0.75 * a), 1.6 * _s, true)
	# Noise bar: how loud you have just been.
	var bar := Rect2(origin + Vector2(0, 18 * _s), Vector2(w, 5 * _s))
	draw_rect(bar, Color(INK, 0.14 * a))
	var level := clampf(NoiseBus.player_level / 85.0, 0.0, 1.0)
	var tint := INK.lerp(Color(0.95, 0.4, 0.3), smoothstep(0.25, 0.7, level))
	draw_rect(Rect2(bar.position, Vector2(w * level, bar.size.y)), Color(tint, 0.85 * a))


func _draw_toast() -> void:
	if _toast_time <= 0.0 or _toast == "":
		return
	var a := clampf(_toast_time / 0.5, 0.0, 1.0)
	var fs := int(22 * _s)
	var tw := _font.get_string_size(_toast, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var pos := Vector2((size.x - tw) * 0.5, size.y - _margin.y - 60 * _s)
	draw_string(_font, pos + Vector2(1, 1) * _s, _toast, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(0, 0, 0, 0.7 * a))
	draw_string(_font, pos, _toast, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(INK, 0.9 * a))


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
