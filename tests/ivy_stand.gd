extends Node3D
## The stand: every piece of the ivy alone, as near as a player can put his face
## to it, in the game's own light. docs/swarm/OBJECTS.md says what for.
##
##   godot --rendering-method mobile res://tests/ivy_stand.tscn -- [--only=leaf,strand]
##
## Writes tests/shots/stand_<object>_<torch|day>.png.

var only := PackedStringArray()
var cam: Camera3D
var torch: SpotLight3D
var spill: SpotLight3D
var env: Environment
var ivy: Building
var walls: Node3D


func _ready() -> void:
	get_tree().create_timer(75.0).timeout.connect(get_tree().quit)     # never hang the queue
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			only = a.trim_prefix("--only=").split(",")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://tests/shots"))
	_room()
	_air()
	var plant := load(HeroIvy.DATA) as HeroIvy
	var table := plant.table()
	var blade := HeroIvy._blade(table)
	blade.set_shader_parameter(&"sway", 0.0)
	var near := HeroIvy._close_mesh(table)

	# Single leaves, 8 cm, tip down as they hang, upper face and underside.
	var names := ["old", "three", "broad", "young", "eaten", "scorched", "dead", "yellow"]
	for kind in 8:
		for back in 2:
			var floats := PackedFloat32Array()
			var size := 0.055 if kind == 3 else 0.08
			var turn := Basis(Vector3.UP, PI * back + 0.35) * Basis(Vector3.RIGHT, -0.5) * Basis(Vector3.BACK, PI + 0.25)
			var b := turn.scaled_local(Vector3.ONE * size)
			var o := Vector3(0, 0.03, 0)
			floats.append_array([b.x.x, b.y.x, b.z.x, o.x, b.x.y, b.y.y, b.z.y, o.y, b.x.z, b.y.z, b.z.z, o.z])
			floats.append_array([0.12, -0.8, -0.5, 1.0, kind + (0.75 if kind == 3 else 0.05), 0.0, 1.0, 1.0])
			var mmi := MultiMeshInstance3D.new()
			mmi.multimesh = HeroIvy._swarm(near, floats, 1)
			mmi.material_override = blade
			mmi.position = Vector3(-40.0 + kind, 1.5, back * 2.0)
			mmi.custom_aabb = AABB(Vector3.ONE * -0.2, Vector3.ONE * 0.4)
			add_child(mmi)
			await shot("leaf_%s_%s" % [names[kind], "back" if back else "front"], mmi.position + Vector3(0, 0, 0.25), Vector3.ZERO)

	# The plant itself, on bare walls.
	ivy = Building.new()
	ivy.process_mode = Node.PROCESS_MODE_DISABLED
	add_child(ivy)
	ivy._zone = &"corridor"
	HeroIvy.build(ivy)
	walls.visible = true
	if OS.get_cmdline_user_args().has("--cost"):
		await _cost()
		get_tree().quit()
		return
	# Under the open sky, as the hole shows them.
	env.background_color = Color(0.62, 0.68, 0.70)
	await look("strand", Vector3(8.24, 1.72, 7.34), Vector3(8.20, 2.58, 6.79))
	await look("strand_near", Vector3(8.22, 2.05, 7.08), Vector3(8.20, 2.40, 6.79))
	await look("cluster", Vector3(7.75, 2.05, 6.15), Vector3(8.20, 2.65, 6.79))
	env.background_color = Color(0.03, 0.03, 0.03)
	await look("mat", Vector3(5.25, 2.10, 5.45), Vector3(5.40, 2.35, 4.75))
	await look("mat_near", Vector3(5.30, 2.30, 5.15), Vector3(5.38, 2.40, 4.75))
	await look("climb", Vector3(6.30, 0.95, 5.45), Vector3(6.28, 0.80, 4.75))
	await look("stem", Vector3(5.62, 1.42, 5.04), Vector3(5.74, 1.38, 4.74))
	await look("twig", Vector3(5.52, 2.42, 5.86), Vector3(5.80, 2.50, 5.64))
	get_tree().quit()


## What each kind of piece costs from where the game looks: triangles, shadows included.
func _cost() -> void:
	torch.position = Vector3(0.166, -0.166, -0.38)
	torch.rotation = Vector3.ZERO
	for eye: Array in [["07", Vector3(0.7, 1.7, 6.3)], ["08", Vector3(4.0, 1.7, 6.3)], ["24", Vector3(4.9, 1.7, 6.3)]]:
		cam.position = eye[1]
		cam.rotation = Vector3(0, -PI * 0.5, 0)
		var kinds := {}
		for n in get_tree().get_nodes_in_group(HeroIvy.GROUP):
			var g := n as GeometryInstance3D
			var label := "stems " if n is MeshInstance3D else "leaves %d tris " % ((n as MultiMeshInstance3D).multimesh.mesh.surface_get_array_index_len(0) / 3 if n is MultiMeshInstance3D else 0)
			label += "shadow" if g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY else ("%.1f to %.1f m" % [g.visibility_range_begin, g.visibility_range_end])
			if not kinds.has(label):
				kinds[label] = []
			(kinds[label] as Array).append(g)
			g.visible = false
		var bare := await _count()
		var line := "%s:" % eye[0]
		for label: String in kinds:
			for g: GeometryInstance3D in kinds[label]:
				g.visible = true
			var got := await _count()
			line += "\n    %s: %d tris, %d draws" % [label, got.x - bare.x, got.y - bare.y]
			for g: GeometryInstance3D in kinds[label]:
				g.visible = false
		print("saved ", line)
		for label: String in kinds:
			for g: GeometryInstance3D in kinds[label]:
				g.visible = true
		var all := await _count()
		print("saved all: %d tris, %d draws" % [all.x - bare.x, all.y - bare.y])


func _count() -> Vector2i:
	for i in 5:
		await get_tree().process_frame
	return Vector2i(int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)), int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)))


func look(name_: String, from: Vector3, to: Vector3) -> void:
	await shot(name_, from, Transform3D().looking_at(to - from).basis.get_euler())


func shot(name_: String, from: Vector3, turn: Vector3) -> void:
	if not only.is_empty() and not Array(only).any(func(o: String) -> bool: return name_.contains(o)):
		return
	cam.position = from
	cam.rotation = turn
	for lamp: String in ["torch", "day"]:
		var by_torch := lamp == "torch"
		torch.visible = by_torch
		spill.visible = by_torch
		# Raking: the torch is held out to the left and above.
		torch.position = Vector3(-0.42, 0.24, 0.10)
		torch.look_at(cam.to_global(Vector3(0, 0, -0.3)))
		spill.transform = torch.transform
		RenderingServer.global_shader_parameter_set(&"light_levels", Vector4(0.06 if by_torch else 1.0, 0.0, 0.02, 1.0))
		for i in 6:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("res://tests/shots/stand_%s_%s.png" % [name_, lamp])
	print("saved ", name_, "  tris ", int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)))


## The game's lens and tones, the player's torch, plain plaster behind.
func _room() -> void:
	env = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.10, 0.11, 0.095)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.72, 0.68)
	env.ambient_light_energy = 0.02
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_white = 8.0
	env.tonemap_exposure = 1.35
	env.glow_enabled = true
	env.glow_intensity = 0.55
	env.glow_strength = 0.95
	env.glow_bloom = 0.02
	env.glow_hdr_threshold = 1.1
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.12
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	cam = Camera3D.new()
	cam.fov = 62.0
	cam.near = 0.02
	add_child(cam)
	torch = SpotLight3D.new()
	torch.spot_range = 19.0
	torch.spot_angle = 40.0
	torch.spot_angle_attenuation = 0.9
	torch.spot_attenuation = 0.85
	torch.light_energy = 2.6
	torch.light_color = Color(1.0, 0.94, 0.82)
	torch.shadow_enabled = true
	torch.shadow_bias = 0.03
	cam.add_child(torch)
	spill = SpotLight3D.new()
	spill.spot_range = 9.0
	spill.spot_angle = 78.0
	spill.light_energy = 0.4
	spill.light_color = Color(1.0, 0.94, 0.82)
	cam.add_child(spill)
	walls = Node3D.new()
	walls.visible = false
	add_child(walls)
	var plaster := Mats.get_mat(&"concrete")
	for box: Array in [[Vector3(0, 0, 4.5), Vector3(16, 3, 4.7)], [Vector3(0, 0, 7.9), Vector3(16, 3, 8.1)], [Vector3(0, -0.2, 4.5), Vector3(16, 0, 8.1)],
			[Vector3(0, 3, 4.5), Vector3(7.2, 3.2, 8.1)], [Vector3(8.5, 3, 4.5), Vector3(16, 3.2, 8.1)], [Vector3(7.2, 3, 4.5), Vector3(8.5, 3.2, 5.8)], [Vector3(7.2, 3, 6.8), Vector3(8.5, 3.2, 8.1)],
			[Vector3(5.84, 0, 4.7), Vector3(6.16, 3, 4.86)], [Vector3(5.84, 0, 7.74), Vector3(6.16, 3, 7.9)], [Vector3(5.84, 2.7, 4.7), Vector3(6.16, 3, 7.9)]]:
		var mi := MeshInstance3D.new()
		var mesh := BoxMesh.new()
		mesh.size = box[1] - box[0]
		mi.mesh = mesh
		mi.position = (box[0] + box[1]) * 0.5
		mi.material_override = plaster
		walls.add_child(mi)


## Daylight as the bake would hand it over: from above, cool, a little from the sides.
func _air() -> void:
	var slices: Array[Image] = []
	for side in 6:
		var level: float = [0.30, 0.22, 1.30, 0.10, 0.34, 0.30][side]
		for k in 2:
			var img := Image.create(2, 2, false, Image.FORMAT_RGBAH)
			img.fill(Color(level * 0.90, level, level * 1.04, 0.0))
			slices.append(img)
	var air := ImageTexture3D.new()
	air.create(Image.FORMAT_RGBAH, 2, 2, 12, false, slices)
	RenderingServer.global_shader_parameter_set(&"air_light", air)
	RenderingServer.global_shader_parameter_set(&"air_origin", Vector3(-60, -5, -20))
	RenderingServer.global_shader_parameter_set(&"air_size", Vector3(120, 20, 60))
	RenderingServer.global_shader_parameter_set(&"air_cells", Vector3(2, 2, 2))
