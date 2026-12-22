extends Node3D
## Dev tool: one storeroom object at a time, close to, in the game's own light and
## materials: once with the torch raking across it, once in dim daylight from above.
##
##   godot --rendering-method mobile res://tests/stand.tscn -- --only=tin_text,box_shut

const OUT := "res://tests/shots/"
var torch: SpotLight3D
var day: SpotLight3D
var fill: OmniLight3D
var cam: Camera3D
var env: Environment
var only: PackedStringArray = []


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			only = a.trim_prefix("--only=").split(",")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	env = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.012, 0.013, 0.012)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.72, 0.68)
	env.ambient_light_energy = 0.1
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_white = 8.0
	env.tonemap_exposure = 1.35
	env.glow_enabled = true
	env.glow_intensity = 0.55
	env.glow_hdr_threshold = 1.1
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.12
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	cam = Camera3D.new()
	cam.near = 0.02
	add_child(cam)
	cam.current = true
	torch = SpotLight3D.new()
	torch.spot_range = 8.0
	torch.spot_angle = 34.0
	torch.spot_attenuation = 0.9
	torch.light_color = Color(1.0, 0.97, 0.9)
	torch.shadow_enabled = true
	torch.shadow_bias = 0.02
	torch.shadow_blur = 1.6
	add_child(torch)
	day = SpotLight3D.new()
	day.spot_range = 8.0
	day.spot_angle = 40.0
	day.light_color = Color(0.8, 0.9, 0.95)
	day.shadow_enabled = true
	day.shadow_bias = 0.02
	day.shadow_blur = 3.0
	add_child(day)
	fill = OmniLight3D.new()
	fill.omni_range = 6.0
	fill.light_specular = 0.1
	add_child(fill)
	for v: Array in views():
		if only.is_empty() or Array(only).any(func(o: String) -> bool: return (v[0] as String).contains(o)):
			await _show(v)
	get_tree().quit()


## [name, builder, eye, look at, fov, torch from, torch energy]
func views() -> Array:
	return [
		["shelf_wide", _loaded.bind("shelf_c"), Vector3(-0.55, 1.35, 1.75), Vector3(0.02, 1.0, 0.0), 55.0, Vector3(-1.1, 1.75, 1.3), 5.0],
		["shelf_loaded", _loaded.bind("shelf_c"), Vector3(-0.27, 1.32, 0.66), Vector3(-0.01, 1.09, 0.02), 47.0, Vector3(-0.75, 1.62, 0.95), 2.4],
		["upright", _loaded.bind("shelf_c"), Vector3(-0.62, 1.12, 0.5), Vector3(-0.42, 1.08, 0.2), 45.0, Vector3(-1.1, 1.5, 0.6), 1.6],
		["glass", _loaded.bind("shelf_c"), Vector3(-0.2, 1.24, 0.5), Vector3(-0.22, 1.02, 0.13), 40.0, Vector3(-0.5, 1.5, 0.75), 1.6],
		["plate", _loaded.bind("shelf_c"), Vector3(0.36, 1.28, 0.56), Vector3(0.28, 1.0, 0.14), 45.0, Vector3(-0.4, 1.35, 0.7), 2.0],
		["tins", _row, Vector3(0.0, 0.2, 0.5), Vector3(0.0, 0.05, 0.0), 50.0, Vector3(-0.55, 0.42, 0.35), 1.2],
		["tin_near", _row, Vector3(-0.1, 0.13, 0.26), Vector3(-0.1, 0.055, 0.0), 50.0, Vector3(-0.5, 0.36, 0.3), 1.0],
		["tin_right", _row, Vector3(0.18, 0.14, 0.27), Vector3(0.17, 0.05, 0.0), 50.0, Vector3(-0.3, 0.36, 0.35), 1.0],
		["box_shut", _one.bind("boxes", "box_shut", -0.6), Vector3(0.0, 0.36, 0.52), Vector3(0.0, 0.1, 0.0), 50.0, Vector3(-0.6, 0.55, 0.5), 1.8],
		["box_open", _one.bind("boxes", "box_open", 0.5), Vector3(0.0, 0.4, 0.58), Vector3(0.0, 0.1, 0.0), 50.0, Vector3(-0.6, 0.6, 0.5), 1.8],
		["box_low", _one.bind("boxes", "box_low", -0.5), Vector3(0.0, 0.33, 0.52), Vector3(0.0, 0.06, 0.0), 50.0, Vector3(-0.6, 0.5, 0.5), 1.8],
		["desk", _one.bind("desk", "", 0.0), Vector3(-0.75, 1.35, 1.15), Vector3(0.0, 0.5, 0.0), 55.0, Vector3(-1.3, 1.6, 1.0), 4.0],
		["cabinet", _cabinet, Vector3(-0.1, 1.1, 1.75), Vector3(0.25, 0.55, 0.0), 50.0, Vector3(-1.2, 1.5, 1.2), 4.0],
		["pier", _place.bind("walls", "pier"), Vector3(12.95, 1.5, 3.75), Vector3(12.25, 1.3, 4.25), 50.0, Vector3(13.1, 1.9, 3.2), 2.2],
		["wallpaper", _place.bind("paper", ""), Vector3(13.6, 1.55, 0.35), Vector3(13.5, 1.4, -0.8), 55.0, Vector3(11.9, 1.9, 0.0), 2.6],
		["ceiling_near", _place.bind("ceiling", ""), Vector3(13.4, 1.75, 2.6), Vector3(13.7, 2.65, 1.5), 55.0, Vector3(12.6, 1.7, 2.6), 3.4],
		["tee", _place.bind("ceiling", ""), Vector3(13.1, 2.25, 2.0), Vector3(13.45, 2.6, 1.45), 50.0, Vector3(12.6, 2.0, 2.0), 1.8],
		["fallen", _place.bind("debris", ""), Vector3(14.0, 0.75, 2.1), Vector3(14.75, 0.0, 1.45), 50.0, Vector3(13.6, 0.6, 2.4), 1.8],
		["torch_dead", _dead, Vector3(-0.04, 0.17, 0.27), Vector3(0.0, 0.02, 0.0), 45.0, Vector3(-0.3, 0.4, 0.35), 1.2],
	]


func _show(v: Array) -> void:
	var thing := (v[1] as Callable).call() as Node3D
	add_child(thing)
	cam.fov = v[4]
	cam.look_at_from_position(v[2], v[3])
	var mid: Vector3 = v[3]
	torch.look_at_from_position(v[5], mid)
	day.look_at_from_position(mid + Vector3(-0.5, 1.5, 0.9), mid)
	fill.position = mid + Vector3(0.8, 0.7, 1.2)
	for light: String in ["torch", "day"]:
		torch.light_energy = v[6] if light == "torch" else 0.0
		day.light_energy = 0.0 if light == "torch" else 1.1
		fill.light_energy = 0.035 if light == "torch" else 0.1
		for i in 9:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(OUT + "%s_%s.png" % [v[0], light])
		print("saved ", v[0], "_", light, "  tris ", int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)), "  draws ", int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)))
	thing.queue_free()
	await get_tree().process_frame


func _floor(root: Node3D) -> void:
	var mi := MeshInstance3D.new()
	var p := PlaneMesh.new()
	p.size = Vector2(6, 6)
	mi.mesh = p
	mi.material_override = Mats.flat(Color(0.2, 0.19, 0.175), 0.9)
	root.add_child(mi)


func _one(file: String, only_mesh: String, yaw: float) -> Node3D:
	var root := Node3D.new()
	_floor(root)
	var n := DressStore.piece(file, only_mesh if file != "desk" else "desk")
	if file == "desk":
		for d: Array in [[2, -1.0, 0.496, 0.34], [1, -1.0, 0.279, 0.2], [0, -1.0, 0.072, 0.03], [2, 1.0, 0.496, 0.1], [1, 1.0, 0.279, 0.0], [0, 1.0, 0.072, 0.29]]:
			var tray := DressStore.piece("desk", "drawer_%d" % d[0])
			tray.position = Vector3(d[1] * 0.44, d[2], 0.329 + d[3])
			n.add_child(tray)
	n.rotation.y = yaw
	root.add_child(n)
	return root


func _row() -> Node3D:
	var root := Node3D.new()
	_floor(root)
	var x := -0.24
	for id: String in ["tin_text", "tin_band", "tin_oval", "tin_round", "tin_open"]:
		var n := DressStore.piece("tins", id)
		n.position.x = x
		n.rotation.y = x * 7.0
		root.add_child(n)
		x += 0.12
	return root


func _dead() -> Node3D:
	var root := Node3D.new()
	_floor(root)
	var n := DressStore.dead_torch()
	n.rotation.y = -2.5
	root.add_child(n)
	return root


func _loaded(file: String) -> Node3D:
	var root := Node3D.new()
	_floor(root)
	root.add_child(DressStore.piece(file))
	if file == "shelf_c":           # and the wall it stands against
		var wall := DressStore.piece("walls", "wall_east")
		wall.transform = Transform3D(Basis(Vector3.UP, -PI * 0.5 + 0.1), Vector3(15.42, 0, 1.8)).affine_inverse()
		root.add_child(wall)
	var at := DressStore.spots(file)
	for key: String in at:
		var kind := key.trim_prefix("spot_").rsplit("_", true, 1)[0]
		var n: Node3D = null
		if kind.begins_with("tin_"):
			n = DressStore.piece("tins", kind)
		elif kind.begins_with("box_"):
			n = DressStore.piece("boxes", kind)
		elif kind == "torch":
			n = DressStore.dead_torch()
		elif kind.begins_with("item_"):
			n = Items.build_visual(StringName(kind.trim_prefix("item_")))
		if n != null:
			n.transform = at[key]
			root.add_child(n)
	return root


## Something modelled where it stands in the building.
func _place(file: String, only_mesh: String) -> Node3D:
	var root := Node3D.new()
	_floor(root)
	root.get_child(0).position = Vector3(13, 0, 2)
	(root.get_child(0) as MeshInstance3D).scale = Vector3.ONE * 2.0
	root.add_child(DressStore.piece(file, only_mesh))
	if file == "paper":
		root.add_child(DressStore.piece("walls", "wall_north"))
	return root


func _cabinet() -> Node3D:
	var root := Node3D.new()
	_floor(root)
	root.add_child(DressStore.fallen_cabinet(Vector3.ZERO))
	return root
