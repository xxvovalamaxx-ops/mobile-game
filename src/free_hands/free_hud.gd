class_name FreeHud
extends Hud
## The same screen with the same four buttons. A finger resting on a loose thing takes it in the hands, a
## tap then puts it down where you point; the throw button throws when the thumb lifts, and resting it
## there takes the thing out of the pack instead.


func _hands() -> FreePlayer:
	return player as FreePlayer


func _press(index: int, pos: Vector2) -> void:
	if button_at(pos) != &"throw":
		super(index, pos)
		return
	wake()
	_fingers[index] = {"role": &"button", "id": &"throw", "time": Game.ui_now()}
	_pressed_button = &"throw"
	_pressed_flash = 0.14


func _drag(index: int, pos: Vector2, rel: Vector2) -> void:
	super(index, pos, rel)
	var f: Dictionary = _fingers.get(index, {})
	if f.get("role") == &"grab":
		f.travel += rel.length()
	elif f.get("role") == &"haul":
		player.look(rel * 720.0 / maxf(size.y, 1.0))


func _release(index: int, pos: Vector2) -> void:
	var f: Dictionary = _fingers.get(index, {})
	if f.get("role") == &"haul":
		_fingers.erase(index)
		_hands().hands.drop()
	elif f.get("role") == &"button" and f.id == &"throw":
		_fingers.erase(index)
		if not f.has("done"):
			_trigger(&"throw")
	elif f.get("role") == &"look" and f.has("done"):
		_fingers.erase(index)
	else:
		super(index, pos)
		if f.get("role") == &"grab" and _hands().hands.held != null and _is_tap(f):
			player.tap(pos)      # set against that door


func _is_tap(f: Dictionary) -> bool:
	return f.travel < 14.0 * _s and Game.ui_now() - f.time < TAP_TIME


## Fingers that have stayed where they came down.
func _rest_fingers() -> void:
	for index: int in _fingers:
		var f: Dictionary = _fingers[index]
		if f.has("done") or Game.ui_now() - float(f.get("time", INF)) < FreePlayer.HOLD_TIME:
			continue
		if f.role == &"look" and f.travel < 14.0 * _s:
			f.done = true
			if _hands().hold(f.start) == &"haul":
				f.role = &"haul"
		elif f.role == &"button" and f.id == &"throw":
			f.done = true
			_hands().draw_item()


func _release_all() -> void:
	if player != null and _fingers.values().any(func(f: Dictionary) -> bool: return f.role == &"haul"):
		_hands().hands.drop()
	super()


func _process(delta: float) -> void:
	if player != null and Game.touch_ui:
		_rest_fingers()
	super(delta)


## A fingertip on what goes in the pack, an open hand on what can be moved.
func _ease_cue(delta: float) -> void:
	super(delta)
	if _cue == &"point" and player != null and _hands().focus_is_plain():
		_cue = &"open"
