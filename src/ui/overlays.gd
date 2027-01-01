class_name Overlays
extends Control
## Everything that sits over the game: the fade, the headphone prompt, notes,
## the pause menu and the end-of-run summary.

signal intro_finished
signal restart_requested
signal continue_requested
signal resume_requested      ## take up the run that was saved

const INK := Color(0.92, 0.95, 0.9)

var hud: Hud

var _fade: ColorRect
var _intro: Control
var _note: Control
var _note_title: Label
var _note_body: Label
var _pause: Control
var _extras: Control
var _summary: Control
var _summary_body: Label
var _continue: Button
var _intro_time := 0.0
var _intro_running := false
var _note_opened_at := 0.0


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	process_mode = Node.PROCESS_MODE_ALWAYS
	theme = _make_theme()

	_fade = ColorRect.new()
	_fade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_fade.color = Color(0, 0, 0, 1)
	_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_fade)

	_build_intro()
	_build_note()
	_build_pause()
	_build_extras()
	_build_summary()
	Game.note_opened.connect(_open_note)


func _make_theme() -> Theme:
	var t := Theme.new()
	t.default_font_size = 22
	var normal := StyleBoxFlat.new()
	normal.bg_color = Color(0.1, 0.12, 0.11, 0.92)
	normal.border_color = Color(INK, 0.35)
	normal.set_border_width_all(1)
	normal.set_corner_radius_all(6)
	normal.set_content_margin_all(14)
	var hover := normal.duplicate() as StyleBoxFlat
	hover.bg_color = Color(0.16, 0.19, 0.17, 0.95)
	var pressed := normal.duplicate() as StyleBoxFlat
	pressed.bg_color = Color(0.24, 0.28, 0.25, 0.95)
	t.set_stylebox(&"normal", &"Button", normal)
	t.set_stylebox(&"hover", &"Button", hover)
	t.set_stylebox(&"pressed", &"Button", pressed)
	t.set_stylebox(&"focus", &"Button", StyleBoxEmpty.new())
	t.set_color(&"font_color", &"Button", INK)
	t.set_color(&"font_color", &"Label", INK)
	return t


func _panel(color: Color) -> Control:
	var root := Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.visible = false
	var bg := ColorRect.new()
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	bg.color = color
	root.add_child(bg)
	add_child(root)
	return root


func _column(parent: Control, width: float) -> VBoxContainer:
	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	parent.add_child(center)
	var box := VBoxContainer.new()
	box.custom_minimum_size.x = width
	box.add_theme_constant_override(&"separation", 14)
	center.add_child(box)
	return box


func _label(parent: Control, text: String, font_size: int, alpha: float = 1.0) -> Label:
	var l := Label.new()
	l.text = text
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.add_theme_font_size_override(&"font_size", font_size)
	l.modulate.a = alpha
	parent.add_child(l)
	return l


func _button(parent: Control, text: String, action: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size.y = 62
	b.pressed.connect(action)
	parent.add_child(b)
	return b


# ------------------------------------------------------------ fade

func fade_to(alpha: float, seconds: float, color: Color = Color.BLACK) -> void:
	var from := _fade.color
	var to := Color(color.r, color.g, color.b, alpha)
	if alpha > from.a:
		from = Color(color.r, color.g, color.b, from.a)
	var tween := create_tween()
	tween.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tween.tween_method(func(c: Color) -> void: _fade.color = c, from, to, seconds)


# ------------------------------------------------------------ intro

func _build_intro() -> void:
	_intro = _panel(Color(0, 0, 0, 1))
	_intro.mouse_filter = Control.MOUSE_FILTER_STOP
	var box := _column(_intro, 520)
	var glyph := HeadphoneGlyph.new()
	glyph.custom_minimum_size = Vector2(520, 110)
	box.add_child(glyph)
	_label(box, "Headphones recommended", 24, 0.85)
	_label(box, "Sound is half of this. If you play muted, your phone will still let you feel it.", 17, 0.5)
	# Only there when there is a run to go back to. "Start over" is in the pause
	# screen, which is where this leads.
	_continue = _button(box, "Continue", func() -> void:
		_continue.disabled = true
		resume_requested.emit()
		_leave_intro())
	_continue.flat = true
	_continue.modulate.a = 0.85
	_continue.visible = false
	_intro.gui_input.connect(func(e: InputEvent) -> void:
		if (e is InputEventMouseButton and e.pressed) or (e is InputEventScreenTouch and e.pressed):
			_intro_time = minf(_intro_time, 0.05))


## With a run to go back to, it waits for you.
func play_intro(waiting: bool = false) -> void:
	_set_modal(true)
	_intro.visible = true
	_intro.modulate.a = 1.0
	_fade.color = Color(0, 0, 0, 1)
	_intro_time = 2.8
	_intro_running = not waiting
	_continue.visible = waiting


func _leave_intro() -> void:
	var tween := create_tween()
	tween.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tween.tween_property(_intro, "modulate:a", 0.0, 0.5)
	tween.tween_callback(func() -> void:
		_intro.visible = false
		_set_modal(false))


func _process(delta: float) -> void:
	if _intro_running:
		_intro_time -= delta
		if _intro_time <= 0.0:
			_intro_running = false
			var tween := create_tween()
			tween.tween_property(_intro, "modulate:a", 0.0, 0.5)
			tween.tween_callback(func() -> void:
				_intro.visible = false
				_set_modal(false)
				intro_finished.emit()
				fade_to(0.0, 2.2))


# ------------------------------------------------------------ notes

func _build_note() -> void:
	_note = _panel(Color(0, 0, 0, 0.72))
	_note.mouse_filter = Control.MOUSE_FILTER_STOP
	var box := _column(_note, 560)
	var paper := PanelContainer.new()
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.74, 0.7, 0.58)
	style.set_corner_radius_all(3)
	style.set_content_margin_all(30)
	paper.add_theme_stylebox_override(&"panel", style)
	box.add_child(paper)
	var inner := VBoxContainer.new()
	inner.add_theme_constant_override(&"separation", 18)
	paper.add_child(inner)
	_note_title = _label(inner, "", 16)
	_note_title.add_theme_color_override(&"font_color", Color(0.25, 0.22, 0.16, 0.8))
	_note_body = _label(inner, "", 23)
	_note_body.add_theme_color_override(&"font_color", Color(0.12, 0.1, 0.07))
	_label(box, "Tap to put it down", 16, 0.5)
	_note.gui_input.connect(func(e: InputEvent) -> void:
		if (e is InputEventMouseButton and e.pressed) or (e is InputEventScreenTouch and e.pressed):
			_close_note())


## Reading does not stop the world: the building carries on around you.
func _open_note(title: String, body: String) -> void:
	_note_title.text = title.to_upper()
	_note_body.text = body
	_note.visible = true
	_note_opened_at = Game.ui_now()
	_set_modal(true)


func _close_note() -> void:
	if Game.ui_now() - _note_opened_at < 0.3:
		return
	_note.visible = false
	_set_modal(false)


# ------------------------------------------------------------ pause

func _build_pause() -> void:
	_pause = _panel(Color(0, 0, 0, 0.78))
	_pause.mouse_filter = Control.MOUSE_FILTER_STOP
	var box := _column(_pause, 460)
	_label(box, "PAUSED", 30)
	_button(box, "Resume", close_pause)
	var still := CheckButton.new()
	still.text = "Hold-still sensing (phone motion)"
	still.button_pressed = Game.hold_still_enabled
	still.custom_minimum_size.y = 52
	still.toggled.connect(func(on: bool) -> void:
		Game.hold_still_enabled = on
		Game.save_settings())
	box.add_child(still)
	var haptics := CheckButton.new()
	haptics.text = "Haptics (heartbeat you can feel)"
	haptics.button_pressed = Game.haptics_enabled
	haptics.custom_minimum_size.y = 52
	haptics.toggled.connect(func(on: bool) -> void:
		Game.haptics_enabled = on
		Game.save_settings())
	box.add_child(haptics)
	var sway := CheckButton.new()
	sway.text = "Camera motion (steps and breath)"
	sway.button_pressed = Game.camera_motion
	sway.custom_minimum_size.y = 52
	sway.toggled.connect(func(on: bool) -> void:
		Game.camera_motion = on
		Game.save_settings())
	box.add_child(sway)
	_button(box, "Extras", func() -> void:
		_pause.visible = false
		_extras.visible = true)
	_slider(box, "Look sensitivity", 0.4, 2.4, Game.look_sensitivity, func(v: float) -> void:
		Game.look_sensitivity = v
		Game.save_settings())
	_slider(box, "Brightness (for a bright room or a dim screen)", 0.7, 1.8, Game.brightness, func(v: float) -> void:
		Game.brightness = v
		Game.save_settings())
	_slider(box, "Picture sharpness (lower runs faster)", 0.5, 1.0, Game.render_scale, func(v: float) -> void:
		Game.render_scale = v
		Game.save_settings())
	_button(box, "Start over", func() -> void: restart_requested.emit())
	# In the corner, because the column is full, and it is for whoever tests the phone.
	var numbers := CheckButton.new()
	numbers.text = "Numbers"
	numbers.button_pressed = Game.show_numbers
	numbers.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT, Control.PRESET_MODE_MINSIZE, 28)
	numbers.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	numbers.grow_vertical = Control.GROW_DIRECTION_BEGIN
	numbers.modulate.a = 0.6
	numbers.toggled.connect(func(on: bool) -> void:
		Game.show_numbers = on
		Game.save_settings())
	_pause.add_child(numbers)
	if Extras.on(&"caught"):      # for whoever gets ill from being moved: what happens stays the same, only the way there is cut
		var dragged := CheckButton.new()
		dragged.text = "See yourself dragged out"
		dragged.button_pressed = Game.drag_shown
		dragged.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT, Control.PRESET_MODE_MINSIZE, 28)
		dragged.offset_bottom -= 58.0
		dragged.offset_top -= 58.0
		dragged.grow_horizontal = Control.GROW_DIRECTION_BEGIN
		dragged.grow_vertical = Control.GROW_DIRECTION_BEGIN
		dragged.toggled.connect(func(on: bool) -> void:
			Game.drag_shown = on
			Game.save_settings())
		_pause.add_child(dragged)
	# The licence of these recordings asks for it (assets/CREDITS.md has every source).
	var thanks := _label(_pause, "Sounds: \"Scratching metal door\", \"Drag chair\", \"Drag chair 5\", \"Drag chair 6\", \"Can hits 2\" and \"Can hits 3\" by Gravity Sound, CC BY 4.0 (creativecommons.org/licenses/by/4.0), cut. Models and materials: Poly Haven, CC0.", 12, 0.45)
	thanks.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	thanks.custom_minimum_size.x = 300
	thanks.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT, Control.PRESET_MODE_MINSIZE, 28)
	thanks.grow_vertical = Control.GROW_DIRECTION_BEGIN
	if not Game.is_mobile():
		box.add_theme_constant_override(&"separation", 5)     # one more line to fit
		_label(box, "WASD move · mouse look · hold left button and drag to move a door · F light · C crouch · G throw", 15, 0.5)


## What has been added to the game, each with a switch (src/core/extras.gd).
func _build_extras() -> void:
	_extras = _panel(Color(0, 0, 0, 0.86))
	_extras.mouse_filter = Control.MOUSE_FILTER_STOP
	# There are more of them than fit on a phone: the list moves under the finger, its title and the way back stay.
	var page := VBoxContainer.new()
	page.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 18)
	page.anchor_left = 0.5
	page.anchor_right = 0.5
	page.offset_left = -290.0
	page.offset_right = 290.0
	page.add_theme_constant_override(&"separation", 8)
	_extras.add_child(page)
	_label(page, "EXTRAS", 30)
	_label(page, "They begin with your next start. All off is the plain game.", 16, 0.6)
	var list := ScrollContainer.new()
	list.name = "List"
	list.size_flags_vertical = Control.SIZE_EXPAND_FILL
	list.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	list.scroll_deadzone = 14
	page.add_child(list)
	var box := VBoxContainer.new()
	box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	box.add_theme_constant_override(&"separation", 6)
	list.add_child(box)
	for extra: Dictionary in Extras.LIST:
		var id: StringName = extra.id
		var pick := CheckButton.new()
		pick.text = extra.name
		pick.button_pressed = Extras.wanted(id)
		pick.custom_minimum_size.y = 48
		pick.mouse_filter = Control.MOUSE_FILTER_PASS      # a finger that moves on it moves the list
		pick.toggled.connect(func(yes: bool) -> void: Extras.want(id, yes))
		box.add_child(pick)
		_label(box, extra.tells, 14, 0.55)
	_button(page, "Back", _close_extras)


func _close_extras() -> void:
	_extras.visible = false
	_pause.visible = true


func _slider(parent: Control, text: String, lo: float, hi: float, value: float, changed: Callable) -> void:
	_label(parent, text, 17, 0.7)
	var s := HSlider.new()
	s.min_value = lo
	s.max_value = hi
	s.step = 0.05
	s.value = value
	s.custom_minimum_size.y = 40
	s.value_changed.connect(changed)
	parent.add_child(s)


func open_pause() -> void:
	if _extras.visible:
		_close_extras()
	if not (Game.playing() or Caught.held()) or _pause.visible:
		return
	_pause.visible = true
	_set_modal(true)
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func close_pause() -> void:
	_extras.visible = false
	_pause.visible = false
	get_tree().paused = false
	_set_modal(false)
	if not Game.touch_ui:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		var key := (event as InputEventKey).physical_keycode
		if key == KEY_ESCAPE:
			if _note.visible:
				_close_note()
			elif _pause.visible:
				close_pause()
			else:
				open_pause()
		elif key == KEY_F3:
			Game.show_debug = not Game.show_debug


func _notification(what: int) -> void:
	# Android back button and losing focus both pause.
	if what == NOTIFICATION_WM_GO_BACK_REQUEST or what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		if is_inside_tree() and Game.is_mobile() and (Game.playing() or Caught.held()) and not _pause.visible:
			open_pause()


# ------------------------------------------------------------ summary

func _build_summary() -> void:
	_summary = _panel(Color(0, 0, 0, 0.86))
	_summary.mouse_filter = Control.MOUSE_FILTER_STOP
	var box := _column(_summary, 520)
	_label(box, "OUT ALIVE", 34)
	_summary_body = _label(box, "", 20, 0.85)
	_button(box, "Go back in", func() -> void:
		_summary.visible = false
		get_tree().paused = false
		_set_modal(false)
		continue_requested.emit())
	_button(box, "Start over", func() -> void: restart_requested.emit())


func show_summary(summary: Dictionary) -> void:
	var lines: Array[String] = []
	lines.append("Time inside: %d:%02d" % [int(summary.time) / 60, int(summary.time) % 60])
	lines.append("Loudest moment: %s" % summary.loudest_label)
	if summary.catches > 0:
		lines.append("Thrown out: %d time%s" % [summary.catches, "" if summary.catches == 1 else "s"])
	lines.append("")
	lines.append("You carried out:")
	var counts := {}
	for id: StringName in summary.items:
		counts[id] = counts.get(id, 0) + 1
	for id: StringName in counts:
		var n: int = counts[id]
		lines.append(("%d x %s" % [n, Items.display_name(id)]) if n > 1 else Items.display_name(id))
	if summary.notes > 0:
		lines.append("")
		lines.append("Things read: %d of 3" % summary.notes)
	_summary_body.text = "\n".join(lines)
	_summary.visible = true
	_set_modal(true)
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _set_modal(on: bool) -> void:
	if hud != null:
		hud.modal = on or _note.visible or _pause.visible or _summary.visible or _intro.visible


## A tiny pair of headphones, drawn rather than shipped as an image.
class HeadphoneGlyph extends Control:
	func _draw() -> void:
		var c := Vector2(size.x * 0.5, size.y * 0.62)
		var ink := Color(0.92, 0.95, 0.9, 0.85)
		draw_arc(c, 34.0, PI, TAU, 32, ink, 4.0, true)
		draw_rect(Rect2(c + Vector2(-42, -4), Vector2(14, 30)), ink)
		draw_rect(Rect2(c + Vector2(28, -4), Vector2(14, 30)), ink)
