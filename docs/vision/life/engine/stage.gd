extends Node
## The game kept open as a film set: reads what to shoot from a folder, one small script after the other, and saves the frames.
const KIN := "/tmp/claude-0/s/480884139152/scratchpad/flesh/kin/"
const OUT := "/tmp/claude-0/s/480884139152/scratchpad/film/"
const FPS := 24.0
var main: Node
var p: Player
var cam: Camera3D
var lamp: SpotLight3D                 # the film's own torch, held beside the camera
var up := 3.2
var own := true                       # the film's camera, or the player's eyes
var kins := {}
var _busy := false
var _pos := Vector3.ZERO
var _look := Vector3.ZERO
var sway := 1.0
var clock := 0.0
var _n := FastNoiseLite.new()
var black: ColorRect


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var t0 := Time.get_ticks_msec()
	main = load("res://scenes/main.tscn").instantiate()
	add_child(main)
	up = Building.UP
	main.building._open_frames = 0
	p = Game.player
	_n.frequency = 0.35
	Game.hunter.set_physics_process(false); Game.hunter.visible = false; Game.hunter.global_position = Vector3(4, up + 0.02, 1.5)
	Game.director.set_physics_process(false)
	main.hud.visible = false
	cam = Camera3D.new(); add_child(cam); cam.fov = 50.0; cam.near = 0.04; cam.far = p.cam.far; cam.environment = p.cam.environment; cam.attributes = p.cam.attributes; cam.cull_mask = p.cam.cull_mask
	lamp = p._light.duplicate(); cam.add_child(lamp); lamp.position = Vector3(0.24, -0.20, 0.05); lamp.rotation = Vector3(0.02, 0.05, 0.0)
	for n in main.find_children("*", "ReflectionProbe", true, false):
		n.set_meta("at", n.global_position)
	AudioServer.set_bus_mute(0, true)
	print("open ", (Time.get_ticks_msec() - t0) / 1000.0)
	_rest(true)
	_watch()


func _rest(on: bool) -> void:
	get_viewport().disable_3d = on


func _watch() -> void:
	while true:
		var q := Array(DirAccess.get_files_at(OUT + "q")).filter(func(f: String) -> bool: return f.ends_with(".gd"))
		if q.is_empty():
			OS.delay_msec(250)
			await get_tree().process_frame
			continue
		q.sort()
		var f: String = OUT + "q/" + q[0]
		var g := GDScript.new()
		g.source_code = FileAccess.get_file_as_string(f)
		DirAccess.rename_absolute(f, f + ".now")
		var t0 := Time.get_ticks_msec()
		print(">> ", q[0])
		if g.reload() == OK:
			_rest(false)
			await g.new().run(self)
			_rest(true)
		print("<< ", q[0], " ", (Time.get_ticks_msec() - t0) / 1000.0, " s")
		DirAccess.rename_absolute(f + ".now", f + ".done")


func tick(n := 1) -> void:
	for i in n:
		await RenderingServer.frame_post_draw


func hour(h: float) -> void:
	if main.real_light != null:
		main.real_light.set_hour(h)
		await get_tree().physics_frame
		main.real_light.settle()


## Through whose eyes.
func eyes(film: bool, torch := true, hud := false) -> void:
	own = film
	cam.current = film
	p.cam.current = not film
	p.set_process(not film); p.set_physics_process(not film)
	p._held.visible = not film; p._rig.visible = not film
	p._set_flashlight(torch and not film, true)
	lamp.visible = torch and film
	main.hud.visible = hud


func at(pos: Vector3, look: Vector3, fov := -1.0, roll := 0.0) -> void:
	_pos = pos; _look = look
	if fov > 0.0: cam.fov = fov
	var w := Vector3(_n.get_noise_2d(clock, 0), _n.get_noise_2d(clock, 50), _n.get_noise_2d(clock, 90)) * sway
	cam.global_position = pos + w * 0.022
	cam.look_at(look + Vector3(w.y, w.z, w.x) * 0.05, Vector3.UP)
	cam.rotate_object_local(Vector3.FORWARD, roll + w.x * 0.012)
	if own: p.global_position = Vector3(pos.x, (up if pos.y > up - 0.3 else 0.0) + 0.05, pos.z)


func kin(who: String, pos := Vector3.INF, yaw := 0.0) -> Kin:
	var k: Kin = kins.get(who)
	if k == null:
		k = Kin.load_kin(KIN, who)
		main.add_child(k)
		kins[who] = k
	k.visible = true
	if pos.is_finite():
		k.global_position = pos; k.rotation.y = yaw
	return k


func clear() -> void:
	for k in kins: kins[k].visible = false; kins[k].global_position = Vector3(0, -30, 0); kins[k].speed = 0.0; kins[k].reach = 0.0; kins[k].look_at_point = Vector3.INF; kins[k].reach_for = Vector3.INF


func door(id: StringName, v: float) -> Draggable:
	var d: Draggable = Game.building.doors[id]
	d.value = v; d.held = true; d._apply()
	return d


func save(path: String) -> void:
	get_viewport().get_texture().get_image().save_jpg(path, 0.95)


func still(who: String, settle := 3) -> void:
	await tick(settle)
	save(OUT + "still/" + who + ".jpg")
	print("   still ", who)


## A clip: `play` sets the world for each moment, then it is drawn and kept.
func clip(who: String, seconds: float, play: Callable, fps := FPS, from := 0.0) -> void:
	var dir := OUT + "frames/" + who + "/"
	DirAccess.make_dir_recursive_absolute(dir)
	var n := int(seconds * fps)
	var dt := 1.0 / fps
	var t0 := Time.get_ticks_msec()
	for i in n:
		clock += dt
		play.call(from + i * dt, dt, float(i) / maxf(1.0, n - 1.0))
		await RenderingServer.frame_post_draw
		if i == 0: await RenderingServer.frame_post_draw
		save(dir + "%04d.jpg" % i)
	print("   clip ", who, " ", n, " frames, ", (Time.get_ticks_msec() - t0) / 1000.0 / n, " s each")


static func ease(u: float) -> float:
	return u * u * (3.0 - 2.0 * u)
