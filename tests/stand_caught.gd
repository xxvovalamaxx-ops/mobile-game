extends Node
## Pictures of the extra "In its hand" (src/hunter/caught.gd), taken while it really happens: every step is played, only
## the ones worth looking at are drawn.
##
##   godot --rendering-method mobile --fixed-fps 60 --resolution 640x360 res://tests/stand_caught.tscn -- --skip-intro --extras=night,caught --out=DIR [--only=name,name]

const HALL := Vector3(3.0, 0.05, 6.3)

var main: Node
var c: Caught
var p: Player
var h: Hunter
var _out := "res://tests/shots/"
var _only: PackedStringArray = []


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			_out = a.trim_prefix("--out=").path_join("")
		elif a.begins_with("--only="):
			_only = a.trim_prefix("--only=").split(",")
	DirAccess.make_dir_recursive_absolute(_out)
	seed(3)
	main = load("res://scenes/main.tscn").instantiate()
	add_child(main)
	for i in 60:
		await get_tree().process_frame
	c = Caught.now
	c._dice.seed = 3
	p = Game.player
	h = Game.hunter
	Game.director.set_physics_process(false)
	await _corridor()
	await _floor()
	get_tree().quit()


func _wants(shot: String) -> bool:
	return _only.is_empty() or _only.has(shot)


## `seconds` of the game, not drawn.
func _pass(seconds: float) -> void:
	RenderingServer.render_loop_enabled = false
	for i in int(seconds * 60.0):
		await get_tree().physics_frame
	RenderingServer.render_loop_enabled = true


func _until(ready: Callable, most: float) -> void:
	RenderingServer.render_loop_enabled = false
	var left := int(most * 60.0)
	while left > 0 and not ready.call():
		left -= 1
		await get_tree().physics_frame
	RenderingServer.render_loop_enabled = true


func _snap(shot: String) -> void:
	if not _wants(shot):
		return
	for i in 5:
		await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(_out + shot + ".png")
	print("%s: step %d, busy with %s, view %.2f up, %.2f m high" % [shot, c.step, c._gaze, p._pitch, p._eye])


func _grab(at: Vector3, things: Array[StringName]) -> void:
	h.set_physics_process(false)
	p.has_pack = true
	p.inventory.assign(things)
	p.place(at, -PI * 0.5)
	p._set_flashlight(true, true)
	main._inside_mix = 1.0
	c._mercy = 0.0
	h.global_position = at + Vector3(0.6, 0.0, 0.0)
	h._set_state(Hunter.State.SEARCH)
	h._search_left = 9.0
	h._search_pause = 9.0
	h.set_physics_process(true)
	await _until(func() -> bool: return Caught.held(), 1.0)


func _busy_with(what: StringName) -> void:
	c._gaze = what
	c._gaze_left = 3.0
	c.left = 9.0


func _corridor() -> void:
	c.wants.hunger = 0.0
	c.wants.bored = 0.0
	await _grab(HALL, [&"can_beans", &"rope", &"keys"])
	await _pass(0.7)
	await _snap("1_closes")
	await _until(func() -> bool: return c.step == Caught.Step.HOLD, 3.0)
	_busy_with(&"face")
	await _pass(1.4)
	await _snap("2_face")
	_busy_with(&"pack")
	await _pass(1.2)
	await _snap("3_pack")
	c.hold_out()
	c._smell = 5.0
	c.left = 9.0
	await _pass(1.1)
	await _snap("4_held_out")
	if _wants("5_beside"):
		# The same moment from beside them.
		var side := Camera3D.new()
		side.fov = 55.0
		add_child(side)
		var mid := (p.global_position + h.global_position) * 0.5 + Vector3.UP * 1.25
		side.global_position = mid + c._face.cross(Vector3.UP) * 1.5 + Vector3.UP * 0.15
		side.look_at(mid)
		var lamp := OmniLight3D.new()
		lamp.light_energy = 1.2
		lamp.omni_range = 4.0
		side.add_child(lamp)
		side.make_current()
		await _snap("5_beside")
		p.cam.make_current()
		side.queue_free()
	c.wants.took = {&"rope": 9, &"can_beans": 9}
	c._put_away()
	c.left = 0.01
	await _until(func() -> bool: return c.step == Caught.Step.DRAG and c.time > 1.6, 6.0)
	await _snap("6_dragged")
	await _until(func() -> bool: return p.global_position.z > 10.6, 20.0)
	await _snap("7_lobby")
	await _until(func() -> bool: return c.step == Caught.Step.THROW and c.time > 0.4, 20.0)
	await _snap("8_its_hand_on_the_door")
	await _until(func() -> bool: return c.step == Caught.Step.THROW and c.time > 0.5 and c._from != Vector3.INF, 20.0)
	await _snap("9_over_the_sill")
	await _until(func() -> bool: return c.step == Caught.Step.DOOR and c.time > 1.2, 6.0)
	await _snap("9_the_door_shuts")
	await _until(func() -> bool: return not Caught.held(), 9.0)


func _floor() -> void:
	if not _wants("a_floor"):
		return
	await _grab(Vector3(4.5, 0.05, 10.9), [&"can_beans"])
	c.low = true
	c._spot = p.global_position
	c._face = Vector3.BACK
	c._stand = c._spot + c._face * Caught.APART
	await _until(func() -> bool: return c.step == Caught.Step.HOLD, 3.0)
	_busy_with(&"face")
	await _pass(1.6)
	await _snap("a_floor")
