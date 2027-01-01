extends Node
## Does it stutter when he comes to your light? The whole game at a phone's number of dots on the small graphics chip, and every single
## picture is timed while it happens: he sleeps, he comes, he stands with you, he takes the torch home. Twice over, because what is drawn
## for the first time has to be made ready first, and that is where a jerk hides. A mean says nothing about that, the longest pictures do.
##
##   godot --gpu-index 1 --rendering-method mobile --audio-driver Dummy res://tests/phone_close.tscn -- --skip-intro --extras=night,lodger [--phone=s21]
##   the same with --extras=night: the same minute in the same place without him, to set beside it
##
## The chip is weaker than a phone's, the processor beside it is far stronger: jerks the processor makes look smaller here than they will be.

const PHONES := {"iphone12": Vector2i(2532, 1170), "s21": Vector2i(2400, 1080)}
const HALL := Vector3(3.6, 0.05, 6.3)
const LONG := 50.0       # ms: one picture that takes this long is seen as a jerk

var main: Node
var b: Lodger
var p: Player
var _rid: RID
var _now := ""
var _last := 0
var _seen: Array[Dictionary] = []


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var phone := "s21"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--phone="):
			phone = a.get_slice("=", 1)
	seed(3)
	main = load("res://scenes/main.tscn").instantiate()
	var box := SubViewport.new()
	box.size = PHONES[phone]
	box.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	box.msaa_3d = get_viewport().msaa_3d
	box.anisotropic_filtering_level = get_viewport().anisotropic_filtering_level
	box.positional_shadow_atlas_size = get_viewport().positional_shadow_atlas_size
	box.mesh_lod_threshold = get_viewport().mesh_lod_threshold
	box.audio_listener_enable_3d = true
	for q in 4:
		box.set_positional_shadow_atlas_quadrant_subdiv(q, get_viewport().get_positional_shadow_atlas_quadrant_subdiv(q))
	add_child(box)
	box.add_child(main)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	b = main.lodger
	p = Game.player
	for i in 100:
		await get_tree().process_frame
	Game.state = Game.State.PLAYING
	p.input_locked = false
	main._inside_mix = 1.0
	Game.director.set_physics_process(false)
	Game.hunter.set_physics_process(false)
	_rid = box.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(_rid, true)
	print("%s, %s: %d x %d, %s" % [RenderingServer.get_video_adapter_name(), phone, box.size.x, box.size.y, "with him" if b else "without him"])
	p.place(HALL, 0.0)
	p._set_flashlight(true, true)
	_look_at(Vector3(9.0, 1.3, 6.0))
	await _pass(2.0)
	get_tree().process_frame.connect(_time)
	for again in 2:
		if b:
			await _he_comes("1st" if again == 0 else "2nd")
		else:
			_now = "nobody, " + ("1st" if again == 0 else "2nd")
			await _pass(30.0)
	get_tree().process_frame.disconnect(_time)
	_tell()
	if DisplayServer.get_name() != "headless":
		box.get_texture().get_image().save_jpg("user://phone_close.jpg", 0.9)
	get_tree().quit()


func _he_comes(turn: String) -> void:
	_now = "asleep, " + turn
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
	p.place(HALL, 0.0)
	p._set_flashlight(true, true)
	_look_at(Vector3(9.0, 1.3, 6.0))
	await _pass(5.0)
	_now = "comes, " + turn
	b.waste = b.enough()
	var left := 40.0
	while left > 0.0 and b.state != Hunter.State.CATCHING:
		left -= get_process_delta_time()
		if b.global_position.distance_to(p.global_position) < 4.5:
			_look_at(b.global_position + Vector3.UP * 1.3)
		await get_tree().process_frame
	if left <= 0.0:
		print("  he did not come")
	_now = "stands with you, " + turn
	left = 14.0
	while left > 0.0 and not p.torch_gone:
		left -= get_process_delta_time()
		_look_at(b.global_position + Vector3.UP * 1.25)
		await get_tree().process_frame
	_now = "goes home, " + turn
	await _pass(6.0)
	b._set_state(Hunter.State.INVESTIGATE)
	b._lose()


func _time() -> void:
	var t := Time.get_ticks_usec()
	if _last > 0 and _now != "":
		_seen.append({"what": _now, "ms": (t - _last) / 1000.0, "gpu": RenderingServer.viewport_get_measured_render_time_gpu(_rid),
			"cpu": RenderingServer.viewport_get_measured_render_time_cpu(_rid) + RenderingServer.get_frame_setup_time_cpu(),
			"off": b.global_position.distance_to(p.global_position) if b else -1.0, "at": t / 1e6})
	_last = t


func _tell() -> void:
	var kinds: Array[String] = []
	for s in _seen:
		if not kinds.has(s.what):
			kinds.append(s.what)
	print("  %-22s %8s %8s %8s %8s %8s %8s" % ["", "pictures", "middle", "95 of 100", "longest", "chip", "over %d" % int(LONG)])
	for k in kinds:
		var ms: Array[float] = []
		var gpu: Array[float] = []
		for s in _seen:
			if s.what == k:
				ms.append(s.ms)
				gpu.append(s.gpu)
		ms.sort()
		gpu.sort()
		print("  %-22s %8d %8.1f %8.1f %8.1f %8.1f %8d" % [k, ms.size(), ms[ms.size() / 2], ms[int(ms.size() * 0.95)], ms[-1], gpu[gpu.size() / 2],
			ms.filter(func(x: float) -> bool: return x > LONG).size()])
	_seen.sort_custom(func(x: Dictionary, y: Dictionary) -> bool: return x.ms > y.ms)
	print("  the longest ones:")
	for s in _seen.slice(0, 12):
		print("    %6.1f ms (chip %.1f, sending %.1f), %s, %.1f m off, second %.2f" % [s.ms, s.gpu, s.cpu, s.what, s.off, s.at])


func _pass(seconds: float) -> void:
	var left := seconds
	while left > 0.0:
		await get_tree().process_frame
		left -= get_process_delta_time()


func _look_at(at: Vector3) -> void:
	var to := at - p.head_position()
	p.rotation.y = atan2(-to.x, -to.z)
	p._pitch = atan2(to.y, Vector2(to.x, to.z).length())
	p._head.rotation.x = p._pitch
