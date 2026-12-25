extends RefCounted
## Pictures of the extra "Free hands": what is held, a stack, a door held shut. Called by shots.gd while its
## switch is on: bash $Q/shots.sh OUT.jpg x_hands_ 2 "--extras=hands" (or "--extras=hands,night").

const KITCHEN := Vector3(11.55, 0.05, 9.6)

var s: Node
var b: FreeBuilding
var p: FreePlayer


func run(shots: Node) -> void:
	s = shots
	b = Game.building
	p = Game.player
	await _held("x_hands_bottle", &"bottle", Vector3(0.7, 0.05, 6.3), -PI * 0.5, -0.12)
	await _held("x_hands_chair", null, Vector3(12.0, 0.05, 11.9), PI * 0.5, -0.2)
	await _stack()
	await _door()


func _stand(pos: Vector3, yaw: float, pitch: float) -> void:
	p.place(pos, yaw)
	p._pitch = pitch
	p._head.rotation.x = pitch
	p._set_flashlight(true, true)
	s.main._inside_mix = 1.0
	await s.wait(3)


func _seconds(of: float) -> void:
	for i in int(of * Engine.physics_ticks_per_second):
		await s.get_tree().physics_frame


func _snap(shot: String) -> void:
	for i in 40:
		p._update_bounce(1.0 / 30.0)
	await s.snap(shot)


func _chair(at: Vector3) -> FreeLoose:
	var best: FreeLoose = null
	for l: FreeLoose in b.loose:
		if not l.small and l.size.y > 0.7 and l.size.y < 1.2 and l.mass < 6.0 \
				and (best == null or l.global_position.distance_to(at) < best.global_position.distance_to(at)):
			best = l
	return best


## `what` is an item, or null for the nearest chair.
func _held(shot: String, what: Variant, pos: Vector3, yaw: float, pitch: float) -> void:
	if not s.wants(shot):
		return
	await _stand(pos, yaw, pitch)
	var l: FreeLoose
	if what is StringName:
		l = Loose.from_item(what)
		b.add_child(l)
		b.loose.append(l)
		l.global_position = p.global_position - p.global_basis.z * 1.3 + Vector3.UP * 0.3
	else:
		l = _chair(pos)
	p.hands.take(l)
	await _seconds(1.4)
	await _snap(shot)
	p.hands.drop()
	await _seconds(1.0)


## The two crates of the corridor and two of the kitchen's own things, one on the other, by hand.
func _stack() -> void:
	if not s.wants("x_hands_stack"):
		return
	var crates: Array[FreeLoose] = []
	for l: FreeLoose in b.loose:
		if l.display_name == "Crate":
			crates.append(l)
	crates.sort_custom(func(x: FreeLoose, y: FreeLoose) -> bool: return x.global_position.y > y.global_position.y)
	var tin := Loose.from_item(&"can_beans") as FreeLoose
	b.add_child(tin)
	b.loose.append(tin)
	tin.global_position = Vector3(2.4, 0.1, 7.2)
	var foot := Vector3(3.0, 0.0, 6.3)
	var top := 0.0
	for l: FreeLoose in [crates[0], crates[1], _chair(Vector3(0.5, 0.5, 9.5)), tin]:
		await _stand(foot + Vector3(-1.25, 0.05, 0.0), -PI * 0.5, 0.0)
		p.hands.take(l)
		await _seconds(1.2)
		var at := foot + Vector3.UP * top
		var to := at - p.head_position()
		p._pitch = atan2(to.y, Vector2(to.x, to.z).length())
		p._head.rotation.x = p._pitch
		await s.wait(3)
		print("  stacked ", l.label(), ": ", p.hands.put_down(p.cam.unproject_position(at)))
		await _seconds(2.6)
		top = l.global_position.y + (l.size.y * 0.5 if l.label() != "Chair" else 0.02)
	await _stand(foot + Vector3(-1.7, 0.05, 0.35), -PI * 0.5 - 0.1, -0.35)
	await _snap("x_hands_stack")


## A chair set under the kitchen door's handle; `x_hands_heaved` with something on the other side.
func _door() -> void:
	if not (s.wants("x_hands_door") or s.wants("x_hands_heaved")):
		return
	var chair := _chair(Vector3(11.0, 0.4, 10.5))
	await _stand(KITCHEN, 0.0, -0.25)
	p.hands.take(chair)
	await _seconds(1.4)
	p.hands.put_down(p.cam.unproject_position(KITCHEN + Vector3(0.0, 0.95, -1.45)))
	await _seconds(2.6)
	print("  under the handle: ", chair.jam_door, " holds ", chair.jam_hold)
	await _stand(KITCHEN + Vector3(0.55, 0.0, 0.75), 0.32, -0.3)
	if s.wants("x_hands_door"):
		await _snap("x_hands_door")
	if s.wants("x_hands_heaved"):
		var h: Hunter = s.hunter
		h.global_position = Vector3(11.4, 0.05, 7.4)
		h._set_state(Hunter.State.HUNT)
		h._go(Vector3(11.5, 0.0, 11.3))
		h.set_physics_process(true)
		await _seconds(4.0)
		h.set_physics_process(false)
		await _snap("x_hands_heaved")
