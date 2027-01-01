extends Node
## A look at what src/world/tracks.gd leaves on the floors, and at the creature with its nose down (src/hunter/nose.gd):
## two bare floors, a torch and nothing else, so that it can also be drawn without a graphics card.
##
##   godot --rendering-method mobile --resolution 640x360 res://tests/stand_tracks.tscn -- --extras=tracks --out=DIR [--only=wet,nose_up]

var b: Building
var h: Hunter
var w: Water
var tr: Tracks
var cam := Camera3D.new()
var torch := SpotLight3D.new()
var out := "user://"
var only: PackedStringArray = []


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.trim_prefix("--out=")
		elif a.begins_with("--only="):
			only = a.trim_prefix("--only=").split(",")
	Extras.forced = "tracks"
	Extras.choose()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color.BLACK
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.72, 0.68)
	env.ambient_light_energy = 0.045
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.35
	var air := WorldEnvironment.new()
	air.environment = env
	add_child(air)
	b = Building.new()
	b.set_physics_process(false)
	add_child(b)
	b._build_graph()
	for room: Array in [[&"corridor", -0.1, 4.6, 16.1, 8.0], [&"lobby", -0.1, 8.0, 9.0, 14.1]]:
		b._zone = room[0]
		b._floor_piece(room[0], room[1], room[2], room[3], room[4], &"floor")
	Game.building = b
	Game.graph = b.graph
	w = b._wet()
	Hero.place(b, "corridor", "floor", {"": HeroFloor._floor_material(b)}, &"corridor", [&"floor"])
	tr = Tracks.build(b)
	Night.set_sky()
	BakedLight.set_levels(1.0, 0.0, Building.LEAST_LIGHT, false)
	h = Hunter.new()
	add_child(h)
	h.set_physics_process(false)
	h.global_position = Vector3(1.0, -20.0, 6.0)
	add_child(cam)
	cam.fov = 62.0
	cam.make_current()
	cam.add_child(torch)
	torch.position = Vector3(0.22, -0.25, -0.1)
	torch.spot_range = 19.0
	torch.spot_angle = 36.0
	torch.spot_angle_attenuation = 0.9
	torch.spot_attenuation = 0.85
	torch.light_energy = 2.4
	torch.light_color = Color(1.0, 0.97, 0.9)
	torch.shadow_enabled = true
	torch.shadow_bias = 0.06
	Game._clock = 500.0

	line(Vector3(9.4, 0, 5.35), Vector3(14.4, 0, 5.45), Water.BOOT, 2.0)
	await look("fresh", Vector3(8.9, 1.62, 5.4), Vector3(11.0, 0, 5.4))
	Game._clock += 100.0
	await look("old", Vector3(8.9, 1.62, 5.4), Vector3(11.0, 0, 5.4))
	tr.clear()
	line(Vector3(7.4, 0, 6.3), Vector3(13.0, 0, 5.7), Water.BOOT, 2.0)
	await look("wet", Vector3(13.2, 1.62, 5.7), Vector3(10.6, 0, 5.9))
	# It comes along your line, over its own feet.
	tr.clear()
	line(Vector3(9.4, 0, 5.5), Vector3(14.4, 0, 5.5), Water.BOOT, 2.0)
	line(Vector3(9.2, 0, 5.9), Vector3(11.4, 0, 5.6), Water.BARE, 1.2)
	posed(Vector3(11.6, 0.0, 5.6), -PI * 0.5, 2, 0.0)
	await look("nose_down", Vector3(12.9, 1.62, 7.6), Vector3(11.7, 0.6, 5.6))
	posed(Vector3(11.6, 0.0, 5.6), -PI * 0.5, 3, 1.0)
	await look("nose_up", Vector3(12.9, 1.62, 7.6), Vector3(11.7, 0.9, 5.6))
	h.global_position.y = -20.0
	line(Vector3(5.6, 0, 9.0), Vector3(7.3, 0, 11.4), Water.BOOT, 2.0)
	await look("lobby", Vector3(5.4, 1.62, 8.6), Vector3(6.5, 0, 10.3))
	get_tree().quit()


func wait(n: int) -> void:
	for i in n:
		await get_tree().process_frame


func line(from: Vector3, to: Vector3, who: int, speed: float) -> void:
	var stride: float = 0.75
	var n := int(from.distance_to(to) / stride)
	for i in n + 1:
		w.step(from.lerp(to, float(i) / n), (to - from).normalized() * speed, who, speed)


func posed(at: Vector3, yaw: float, mode: int, waits: float) -> void:
	h.global_position = at
	h.rotation.y = yaw
	h.state = Hunter.State.SEARCH
	h.velocity = Vector3.ZERO if waits > 0.0 else -h.global_basis.z * 1.2
	h.nose.mode = mode
	h.nose._wait = waits
	h.nose._strong = 0.7
	h.nose._swing = 0.5
	for i in 40:
		h._animate(0.05)


func look(shot: String, from: Vector3, at: Vector3) -> void:
	if not only.is_empty() and not only.has(shot):
		return
	cam.look_at_from_position(from, at)
	tr._mat.set_shader_parameter(&"now", Game.now())
	var dir := -torch.global_basis.z
	for mat: ShaderMaterial in b.floors.values():
		mat.set_shader_parameter("torch_at", Vector4(torch.global_position.x, torch.global_position.y, torch.global_position.z, torch.light_energy))
		mat.set_shader_parameter("torch_to", Vector4(dir.x, dir.y, dir.z, cos(deg_to_rad(torch.spot_angle))))
	await wait(6)
	if DisplayServer.get_name() != "headless":      # there nothing is ever drawn, and waiting for it would be for good
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(out.path_join("tracks_%s.png" % shot))
	print("saved ", shot, "  draws ", int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)))
