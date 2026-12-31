extends Node
## The first minutes as a film with the game's own sound, for ears that have no phone at hand. Nobody plays: this walks,
## looks, pushes the door and rushes a drawer. What comes after that is decided by the creature itself, as in the game.
## It is only put within earshot beforehand, so that nobody has to sit through half an hour of waiting for it.
##
##   godot --rendering-method mobile --resolution 1280x720 --fixed-fps 30 --write-movie C:/some/film.avi res://tests/film.tscn -- --skip-intro
##
## Prints when what happens, and every change of the creature's mind.

const STEP := 1.0 / 30.0

var main: Node
var p: Player
var h: Hunter
var _was := -1
var _clock := 0.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Game.touch_ui = true
	main = load("res://scenes/main.tscn").instantiate()
	add_child(main)
	p = Game.player
	h = Game.hunter
	AudioServer.set_bus_mute(0, true)
	for i in 100:                       # the frames that draw every room for the reflections
		await get_tree().process_frame
	main.hud.visible = false
	Game.rng.seed = 7
	p.place(Vector3(3.7, 0.05, 21.6), 0.12)
	p.input_locked = false
	AudioServer.set_bus_mute(0, false)
	NoiseBus.noise_emitted.connect(func(ev: Dictionary) -> void:
		if ev.by_player and ev.loudness > 14.0:
			print("%6.1f    %s %.0f: reaches it with %.0f, it needs %.0f" % [_clock, ev.kind, ev.loudness, NoiseBus.perceive(ev, h.ear_position()).level, h.threshold(ev.loudness)]))
	set_process(true)
	await _act()
	print("%6.1f  end" % _clock)
	get_tree().quit()


func _process(delta: float) -> void:
	_clock += delta
	if h != null and h.state != _was:
		_was = h.state
		print("%6.1f  creature: %s, %.1f m away" % [_clock, Hunter.State.keys()[h.state], h.global_position.distance_to(p.global_position)])


func _act() -> void:
	_say("street, rain")
	await gaze(Vector3(4.6, 4.2, 14.1), 4.0)
	await gaze(Vector3(4.5, 1.6, 14.1), 1.5)
	await go(Vector3(4.55, 0.0, 15.35), 0.62, Vector3(4.5, 1.3, 14.0))
	_say("the front door, not slowly")
	var door := Game.building.entry_door
	await gaze(door.handle_world(), 0.9)
	await pull(door, 1.25, 1.2)
	door.held = true                     # the other hand keeps it from falling shut
	await go(Vector3(4.55, 0.0, 12.4), 0.62)
	door.end_grab()
	_say("lobby, dark")
	await rest(5.0)
	if not p.flashlight_on:
		p.toggle_flashlight()
	await gaze(Vector3(1.0, 3.6, 8.2), 2.6)
	await gaze(Vector3(8.6, 1.4, 9.5), 3.2)
	h.wake(true)                         # it is heard overhead first, as when you stay a while
	await gaze(Vector3(4.4, 5.6, 6.5), 3.0)
	await rest(4.0)
	_say("into the corridor")
	await go(Vector3(4.3, 0.0, 6.6), 0.6)
	await gaze(Vector3(12.0, 1.5, 6.4), 1.8)
	await go(Vector3(8.4, 0.0, 6.5), 0.6)
	await rest(1.5)
	await go(Vector3(11.3, 0.0, 6.75), 0.6)
	# Downstairs with you now, further back in the corridor, humming.
	h.global_position = Vector3(6.2, 0.02, 5.9)
	h._path = PackedVector3Array()
	h.staged_until = 0.0
	h._idle_time = 18.0                  # it stands and hums a while

	var inner: Draggable = Game.building.doors[&"kitchen"]
	await gaze(inner.handle_world(), 0.8)
	await pull(inner, inner.min_value * 0.8, 3.4)       # slowly: this one is not to be heard
	inner.held = true
	await go(Vector3(11.7, 0.0, 8.9), 0.5)
	inner.held = false
	_say("kitchen: you hear it humming out there")
	await gaze(Vector3(15.5, 1.2, 11.0), 2.2)
	await gaze(Vector3(12.8, 0.7, 8.5), 1.6)
	await rest(3.0)
	_say("the drawer, rushed")
	var tray := _nearest(Vector3(12.79, 0.703, 8.43))
	await pull(tray, tray.max_value * 0.95, 0.22)
	await rest(1.6)
	_say("into the corner, down, still")
	await go(_corner(), 0.45)
	p.toggle_crouch()
	await gaze(Vector3(11.6, 1.3, 8.4), 1.2)
	for i in int(34.0 / STEP):
		if h.state == Hunter.State.CATCHING:
			_say("caught")
			await rest(3.5)
			return
		_turn_to(h.global_position + Vector3.UP * 1.4 if h.global_position.z > 7.6 else Vector3(11.6, 1.3, 8.4), 0.9)
		await get_tree().physics_frame
	_say("it is still out there")
	await rest(2.0)


func _say(what: String) -> void:
	print("%6.1f  %s" % [_clock, what])


## Somewhere in the kitchen to crouch, three or four metres off, from where both the drawer and the door can be seen.
func _corner() -> Vector3:
	var space := Game.building.get_world_3d().direct_space_state
	var best := Vector3(14.0, 0.0, 10.3)
	var least := 99.0
	for x in range(94, 156, 4):
		for z in range(86, 136, 4):
			var on := NavigationServer3D.map_get_closest_point(Game.building.nav_map, Vector3(x * 0.1, 0.0, z * 0.1))
			if Vector2(on.x - x * 0.1, on.z - z * 0.1).length() > 0.1 or Game.graph.room_at(on + Vector3.UP) != &"kitchen":
				continue
			var eye := on + Vector3(0.0, 0.95, 0.0)
			var clear := true
			for to: Vector3 in [Vector3(12.0, 1.3, 8.9), Vector3(11.7, 1.2, 9.6), Vector3(11.55, 1.2, 8.3)]:
				clear = clear and space.intersect_ray(PhysicsRayQueryParameters3D.create(eye, to, 1, [p.get_rid(), h.get_rid()])).is_empty()
			var miss := absf(eye.distance_to(Vector3(11.9, 1.2, 9.0)) - 3.4)
			if clear and miss < least:
				least = miss
				best = on
	print("%6.1f    hides at %s" % [_clock, best])
	return best


func _nearest(at: Vector3) -> Draggable:
	var best: Draggable = null
	for n in Game.building.find_children("*", "AnimatableBody3D", true, false):
		if n is Draggable and (best == null or n.global_position.distance_to(at) < best.global_position.distance_to(at)):
			best = n
	return best


## Turns the head as a neck does: it eases in, and never faster than `rate` radians a second.
var _swing := Vector2.ZERO
func _turn_to(at: Vector3, rate: float) -> float:
	var to := at - p.head_position()
	var yaw := wrapf(atan2(-to.x, -to.z) - p.rotation.y, -PI, PI)
	var pitch := atan2(to.y, Vector2(to.x, to.z).length()) - p._pitch
	var want := (Vector2(yaw, pitch) * 2.6).limit_length(rate)
	_swing = _swing.lerp(want, 0.10)
	p.rotation.y += _swing.x * get_physics_process_delta_time()
	p._pitch = clampf(p._pitch + _swing.y * get_physics_process_delta_time(), -1.4, 1.4)
	p._head.rotation.x = p._pitch
	return Vector2(yaw, pitch).length()


func gaze(at: Vector3, seconds: float) -> void:
	p.move_input = Vector2.ZERO
	var left := seconds
	while left > 0.0:
		_turn_to(at, 1.7)
		await get_tree().physics_frame
		left -= get_physics_process_delta_time()


func rest(seconds: float) -> void:
	p.move_input = Vector2.ZERO
	var left := seconds
	while left > 0.0:
		_swing = _swing.lerp(Vector2.ZERO, 0.1)
		await get_tree().physics_frame
		left -= get_physics_process_delta_time()


## Walks to a place on the floor the way the building allows, looking ahead (or at `eye`), as fast as a thumb at `mag` would.
func go(to: Vector3, mag: float, eye := Vector3.INF) -> void:
	var left := 24.0
	var way := NavigationServer3D.map_get_path(Game.building.nav_map, p.global_position, to, true)
	if way.is_empty() or p.global_position.z > 14.0:
		way = PackedVector3Array([to])
	var i := 0
	while i < way.size() and left > 0.0:
		var off := way[i] - p.global_position
		off.y = 0.0
		if off.length() < (0.25 if i == way.size() - 1 else 0.4):
			i += 1
			continue
		if h.state == Hunter.State.LISTEN:      # the hum has stopped: whoever has sense stands still
			p.move_input = Vector2.ZERO
			await get_tree().physics_frame
			continue
		_turn_to(eye if eye != Vector3.INF else p.head_position() + off.normalized() * 3.0 + Vector3(0.0, -0.45, 0.0), 1.5)
		var local := p.global_basis.inverse() * off.normalized()
		var rest_of_it := off.length() if i == way.size() - 1 else 1.0
		p.move_input = Vector2(local.x, -local.z) * mag * clampf(rest_of_it / 0.6, 0.4, 1.0)
		await get_tree().physics_frame
		left -= get_physics_process_delta_time()
	if left <= 0.0:
		print("%6.1f  STUCK on the way to %s at %s" % [_clock, to, p.global_position])
	p.move_input = Vector2.ZERO


## The hand on a door or a drawer: to `value` in that many seconds. How fast is how loud.
func pull(d: Draggable, value: float, seconds: float) -> void:
	if not d.begin_grab(d.handle_world(), false):
		print("%6.1f  LOCKED %s" % [_clock, d.display_name])
		return
	var per := (value - d.value) / seconds
	var left := seconds * 2.0
	while absf(value - d.value) > 0.03 and left > 0.0:
		d.request(per * get_physics_process_delta_time())
		await get_tree().physics_frame
		left -= get_physics_process_delta_time()
	d.end_grab()
