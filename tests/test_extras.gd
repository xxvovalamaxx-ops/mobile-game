extends RefCounted
## Checks for src/core/extras.gd. Called by run_tests.gd (`t`).


func run(t: Node) -> void:
	print("\n== extras: added, never instead")
	var kept := Game.extras.duplicate()
	var seen := {}
	var plain := true
	for extra: Dictionary in Extras.LIST:
		seen[extra.id] = true
		plain = plain and String(extra.name) != "" and String(extra.tells) != ""
	t.check(seen.size() == Extras.LIST.size() and plain, "every extra has its own id, a name and a line that says what it is", str(seen.keys()))
	t.check((Extras.on(&"night") or Extras.on(&"heavens")) != Night.is_day(), "the night is one of them")
	t.check(not Extras.on(&"no_such_thing") and not Extras.wanted(&"no_such_thing"), "what is not on the list is off")
	var stray: Array[String] = []
	for extra: Dictionary in Extras.LIST:
		if extra.has("brings") and ResourceLoader.has_cached(extra.brings) != Extras.on(extra.id):
			stray.append(String(extra.id))
	t.check(stray.is_empty(), "what an extra brings is loaded with its switch on, and not even looked at with it off", str(stray))
	var was := Extras.on(&"night")
	Game.extras["night"] = not was
	t.check(Extras.wanted(&"night") != was and Extras.on(&"night") == was, "a switch waits for the next start and changes nothing under your hands")
	Game.extras = kept
	var over: Overlays = t.main.overlays
	over._extras.visible = true
	over.open_pause()
	t.check(over._pause.visible and not over._extras.visible, "Escape or the phone's back button leads from the extras to the pause screen")
	over.close_pause()
	await _on_a_phone(t, over)


## The list is longer than a phone is high: it moves under the finger, and a finger that moves it switches nothing.
func _on_a_phone(t: Node, over: Overlays) -> void:
	var list: ScrollContainer = over._extras.find_child("List", true, false)
	var last: bool = over._summary.visible      # of a run that got out before this: it would lie over everything
	over._summary.visible = false
	over.open_pause()
	var box: VBoxContainer = over._pause.find_children("*", "VBoxContainer", true, false)[0]
	await t.get_tree().process_frame
	t.check(box.get_global_rect().position.y >= 0.0 and box.get_global_rect().end.y <= 720.0, "the pause screen fits on a phone", str(box.get_global_rect()))
	over._pause.visible = false
	over._extras.visible = true
	await t.get_tree().process_frame
	await t.get_tree().process_frame
	var back: Button
	for b: Button in over._extras.find_children("*", "Button", true, false):
		if b.text == "Back":
			back = b
	var inner: Control = list.get_child(0)
	t.check(back.get_global_rect().end.y <= 720.0 and list.get_global_rect().position.y > 0.0 and list.get_global_rect().size.y > 300.0, "the title and the way back are always there", "%s, %s" % [list.get_global_rect(), back.get_global_rect()])
	var touch := Input.emulate_touch_from_mouse
	Input.emulate_touch_from_mouse = true      # what a phone tells the list: there are fingers
	var kept := Game.extras.duplicate()
	var at := list.get_global_rect().get_center()
	for button: CheckButton in inner.find_children("*", "CheckButton", true, false):
		if button.get_global_rect().has_point(Vector2(at.x, button.get_global_rect().get_center().y)) and absf(button.get_global_rect().get_center().y - at.y) < 90.0:
			at.y = button.get_global_rect().get_center().y
	_press(t, at, true)
	for i in 30:
		at.y -= 8.0
		var move := InputEventMouseMotion.new()
		move.position = at
		move.global_position = at
		move.relative = Vector2(0.0, -8.0)
		move.button_mask = MOUSE_BUTTON_MASK_LEFT
		t.get_tree().root.push_input(move)
		await t.get_tree().process_frame
	_press(t, at, false)
	await t.get_tree().process_frame
	t.check(list.scroll_vertical > 100 and Game.extras == kept, "the list goes with the finger, and nothing is switched by that", "%d px" % list.scroll_vertical)
	list.scroll_vertical = 99999
	await t.get_tree().process_frame
	await t.get_tree().process_frame
	t.check(inner.get_global_rect().end.y <= list.get_global_rect().end.y + 1.0, "down to the last of them", "%.0f, the list ends at %.0f" % [inner.get_global_rect().end.y, list.get_global_rect().end.y])
	Input.emulate_touch_from_mouse = touch
	over.close_pause()
	over._summary.visible = last


func _press(t: Node, at: Vector2, down: bool) -> void:
	var e := InputEventMouseButton.new()
	e.button_index = MOUSE_BUTTON_LEFT
	e.pressed = down
	e.position = at
	e.global_position = at
	t.get_tree().root.push_input(e)
