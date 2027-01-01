extends Node
## Pictures of the other one who lives here (src/hunter/lodger.gd), taken while it really happens: all of it is played, only the
## moments worth looking at are drawn.
##
##   godot --rendering-method mobile --fixed-fps 60 --resolution 640x360 res://tests/stand_lodger.tscn -- --skip-intro --extras=night,lodger --out=DIR [--only=name,name]

const SEEN := Rect2(2.6, 0.0, 8.6, 8.1)      # the floor these pictures show: half the corridor and the way under the stairs
const HALL := Vector3(3.6, 0.05, 6.3)

var main: Node
var b: Lodger
var p: Player
var _out := "res://tests/shots/"
var _only: PackedStringArray = []
var _nothing := ArrayMesh.new()      # empty, not missing: others still count what is there
var _none := MultiMesh.new()


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			_out = a.trim_prefix("--out=").path_join("")
		elif a.begins_with("--only="):
			_only = a.trim_prefix("--only=").split(",")
	DirAccess.make_dir_recursive_absolute(_out)
	seed(3)
	_blind(true)
	main = load("res://scenes/main.tscn").instantiate()
	add_child(main)
	b = main.lodger
	p = Game.player
	_lean(main)          # before the first frame: what was never shown is never made ready for drawing either
	for i in 60:
		await get_tree().process_frame
	print("sixty frames, %d s" % (Time.get_ticks_msec() / 1000))
	Game.state = Game.State.PLAYING
	p.input_locked = false
	main._inside_mix = 1.0
	_lean(main)
	Game.director.set_physics_process(false)
	Game.hunter.set_physics_process(false)
	_settle()
	print("ready, %d s" % (Time.get_ticks_msec() / 1000))
	await _drinks()
	await _asleep()
	await _comes()
	await _back()
	get_tree().quit()


## Drawn without a graphics card every surface costs memory before it is ever seen. So what no picture here can show (the
## floors above, the street) is taken away before the first one is drawn. Walls one can bump into stay.
func _lean(from: Node) -> void:
	var off := 0
	var kept := 0
	for node in from.find_children("*", "GeometryInstance3D", true, false):
		var it := node as GeometryInstance3D
		if b.is_ancestor_of(it) or p.is_ancestor_of(it):
			continue
		var box := it.global_transform * it.get_aabb()
		if box.position.y > 3.3 or box.end.y < -0.3 or not SEEN.intersects(Rect2(box.position.x, box.position.z, box.size.x, box.size.z)):
			off += 1
			if it is MeshInstance3D:
				(it as MeshInstance3D).mesh = _nothing
			elif it is MultiMeshInstance3D:
				(it as MultiMeshInstance3D).multimesh = _none
			elif it is GPUParticles3D:
				(it as GPUParticles3D).emitting = false
				it.visible = false
			else:
				it.visible = false
		else:
			kept += 1
	print("drawn: %d things, left out: %d, %d s" % [kept, off, Time.get_ticks_msec() / 1000])


## Nothing is drawn, but what is sent to the drawing side is still taken in and let go again. With the whole drawing switched
## off it piles up there, and every step then waits for it.
func _blind(yes: bool) -> void:
	get_viewport().disable_3d = yes
	for v: SubViewport in find_children("*", "SubViewport", true, false):
		v.disable_3d = yes


func _wants(shot: String) -> bool:
	return _only.is_empty() or _only.has(shot)


func _pass(seconds: float) -> void:
	for i in int(seconds * 60.0):
		await get_tree().physics_frame


func _until(ready: Callable, most: float) -> void:
	var left := int(most * 60.0)
	while left > 0 and not ready.call():
		left -= 1
		if left % 120 == 0:
			print("    still waiting, %d s" % (Time.get_ticks_msec() / 1000))
		await get_tree().physics_frame


func _look_at(at: Vector3) -> void:
	var to := at - p.head_position()
	p.rotation.y = atan2(-to.x, -to.z)
	p._pitch = atan2(to.y, Vector2(to.x, to.z).length())
	p._head.rotation.x = p._pitch


func _snap(shot: String) -> void:
	if not _wants(shot):
		return
	print("now: %s, %d s" % [shot, Time.get_ticks_msec() / 1000])
	_blind(false)
	for i in 5:
		await RenderingServer.frame_post_draw
		print("  drawn once, %d s" % (Time.get_ticks_msec() / 1000))
	get_viewport().get_texture().get_image().save_png(_out + shot + ".png")
	_blind(true)
	print("%s: state %d, %.2f m off, waste %.1f" % [shot, b.state, b.global_position.distance_to(p.global_position), b.waste])


## Always the same one, so that two days' pictures can be laid side by side.
func _settle() -> void:
	b._knows_house = true
	b._new_here = false
	b.enough_at = 110.0
	b.patience = 6.5
	b.sleeps = 1e9
	b.strolls = 1e9
	b.tired = 1.0
	b.den = Vector3(8.75, 0.05, 0.75)
	b.den_yaw = PI
	b._places = [{"at": b.den, "yaw": PI, "room": &"stairs", "walls": 3}]
	b.at_home()
	b._set_state(Hunter.State.DORMANT)


## Out for water. It does not care that somebody is standing there.
func _drinks() -> void:
	p.place(HALL, 0.0)
	p._set_flashlight(false, true)
	b.tired = 0.1
	b.dry = 1.0
	await _until(func() -> bool: return b.state == Hunter.State.SEARCH and b.about == Lodger.DRINK and b.state_time > 1.2, 40.0)
	p._set_flashlight(true, true)
	_look_at(b.global_position + Vector3.UP * 0.6)
	await _pass(0.5)
	await _snap("0_drinks")
	b.tired = 1.0
	b.dry = -1e6
	b.at_home()
	b._set_state(Hunter.State.DORMANT)
	await _pass(1.0)


func _asleep() -> void:
	p.place(Vector3(8.9, 0.05, 4.9), 0.0)
	p._set_flashlight(true, true)
	b.waste = 0.0
	_look_at(b.global_position + Vector3(0.0, 0.5, 0.4))
	await _pass(0.6)
	await _snap("1_asleep")


func _comes() -> void:
	p.place(HALL, 0.0)
	b.waste = b.enough()
	_look_at(Vector3(9.0, 1.3, 6.0))
	await _until(func() -> bool: return b.state == Hunter.State.INVESTIGATE and b.global_position.z > 4.4, 14.0)
	await _snap("2_out_of_the_dark")
	await _until(func() -> bool: return b.global_position.distance_to(p.global_position) < 3.2, 14.0)
	_look_at(b.global_position + Vector3.UP * 1.35)
	await _pass(0.15)
	await _snap("3_comes")
	await _until(func() -> bool: return b.state == Hunter.State.CATCHING and b.state_time > 1.6, 20.0)
	_look_at(b.global_position + Vector3.UP * 1.25)
	await _pass(0.2)
	await _snap("4_open_hand")
	await _until(func() -> bool: return p.torch_gone, 12.0)
	await _pass(0.9)
	_look_at(b.global_position + Vector3.UP * 1.2)
	await _pass(0.15)
	await _snap("5_has_it")
	await _pass(1.7)
	_look_at(b.global_position + Vector3.UP * 1.1)
	await _pass(0.15)
	await _snap("6_goes_home")


func _back() -> void:
	await _until(func() -> bool: return b.state == Hunter.State.DORMANT, 40.0)
	p.place(Vector3(8.9, 0.05, 4.7), 0.0)
	await _pass(2.0)
	_look_at(b.laid() + Vector3.UP * 0.4)
	await _pass(0.3)
	await _snap("7_with_your_torch")
	p.place(Vector3(8.75, 0.05, 3.3), 0.0)
	_look_at(b.laid())
	await _pass(0.5)
	await _snap("8_reach_for_it")
