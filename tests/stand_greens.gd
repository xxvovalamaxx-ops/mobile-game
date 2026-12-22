extends Node3D
## The stand: every plant of src/world/greens.gd alone, as near as a player can
## put his face to it, in the game's own light (docs/swarm/OBJECTS.md).
##
##   godot --rendering-method mobile res://tests/stand_greens.tscn -- [--only=fern_a,moss_a] [--lods]
##
## Writes tests/shots/green_<plant>_<near|close>_<torch|day>.png.

const KINDS := ["fern_a", "fern_b", "fern_c", "fern_d", "moss_a", "moss_b", "moss_c", "moss_d", "moss_e", "ivy_a", "ivy_b", "ivy_c",
	"grass_a", "grass_b", "grass_c", "mushroom_a", "mushroom_b", "lichen_a", "lichen_b", "lichen_c", "old_fern", "old_weed"]

var only := PackedStringArray()
var cam: Camera3D
var torch: SpotLight3D
var spill: SpotLight3D


func _ready() -> void:
	get_tree().create_timer(80.0).timeout.connect(get_tree().quit)     # never hang the queue
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			only = a.trim_prefix("--only=").split(",")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://tests/shots"))
	_room()
	_air()
	var b := Building.new()
	b.process_mode = Node.PROCESS_MODE_DISABLED
	add_child(b)
	b._zone = &"exam"
	var i := 0
	for kind: String in KINDS:
		i += 1
		if not only.is_empty() and not Array(only).any(func(o: String) -> bool: return kind.begins_with(o)):
			continue
		var at := Vector3(i * 6.0, 0.0, 0.0)
		var ledge := kind == "fern_d" or kind == "moss_d"
		var wall := kind == "moss_c" or kind.begins_with("lichen")
		var aim := at
		var box := BoxMesh.new()
		box.size = Vector3(2.4, 0.4, 2.4)
		var slab := MeshInstance3D.new()
		slab.mesh = box
		slab.material_override = Mats.get_mat(&"concrete")
		slab.position = at - Vector3(0, 0.2, 0)
		if ledge:
			slab.position.z -= 1.2
			aim += Vector3(0, 0.05 if kind == "fern_d" else -0.02, 0.12 if kind == "fern_d" else 0.0)
		elif wall:
			slab.rotation.x = PI * 0.5
			slab.position = at - Vector3(0, 0, 0.2)
		else:
			aim += Vector3(0, Greens.mesh(kind).get_aabb().size.y * 0.42 if Greens.mesh(kind) != null else 0.12, 0)
		add_child(slab)
		if kind.begins_with("old"):
			var old := Props.build("fern_02", "fern_02_a", 0.0, true, 1) if kind == "old_fern" else Props.build("weed_plant_02", "_a_", 0.0, true, 1)
			old.position = at
			add_child(old)
		elif wall:
			Greens.on(b, kind, at, Vector3.BACK)
		elif ledge:
			Greens.ledge(b, at, Vector3.BACK, kind)
		else:
			Greens.put(b, kind, Transform3D(Basis.IDENTITY, at))
		Greens.flush(b)
		var look := Vector3(0.12, 0.5, 0.85) if not wall else Vector3(0.25, 0.15, 0.95)
		if ledge:
			look = Vector3(0.2, 0.32, 0.92)
		if OS.get_cmdline_user_args().has("--lods"):
			# The middle and the far version from as near, to see that they match.
			for step: Array in [["_l0", 1.0], ["_l1", 0.2], ["_l2", 0.02]]:
				for bed in b.find_children("*", "MultiMeshInstance3D", true, false):
					(bed as GeometryInstance3D).lod_bias = step[1]
				await shot(kind + step[0], aim, look, 0.5)
			continue
		await shot(kind + "_near", aim, look, 0.5)
		await shot(kind + "_close", aim, look if not kind.begins_with("moss") else look * Vector3(1, 0.7, 1), 0.27)
	get_tree().quit()


func shot(name_: String, aim: Vector3, from: Vector3, away: float) -> void:
	cam.position = aim + from.normalized() * away
	cam.look_at(aim)
	for lamp: String in ["torch", "day"]:
		var by_torch := lamp == "torch"
		torch.visible = by_torch
		spill.visible = by_torch
		# Raking: the torch is held out to the left and above.
		torch.position = Vector3(-0.42, 0.22, 0.05) * clampf(away / 0.4, 0.75, 1.3)
		torch.look_at(aim)
		spill.transform = torch.transform
		RenderingServer.global_shader_parameter_set(&"light_levels", Vector4(0.06 if by_torch else 1.0, 0.0, 0.02, 1.0))
		for i in 6:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("res://tests/shots/green_%s_%s.png" % [name_, lamp])
	print("saved ", name_, "  tris ", int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)))


## The game's lens and tones and the player's torch.
func _room() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.03, 0.03, 0.03)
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
	torch.light_color = Color(1.0, 0.97, 0.9)
	torch.shadow_enabled = true
	torch.shadow_bias = 0.03
	cam.add_child(torch)
	spill = SpotLight3D.new()
	spill.spot_range = 9.0
	spill.spot_angle = 78.0
	spill.light_energy = 0.4
	spill.light_color = torch.light_color
	cam.add_child(spill)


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
	RenderingServer.global_shader_parameter_set(&"air_origin", Vector3(-10, -5, -20))
	RenderingServer.global_shader_parameter_set(&"air_size", Vector3(200, 20, 33))
	RenderingServer.global_shader_parameter_set(&"air_cells", Vector3(2, 2, 2))
