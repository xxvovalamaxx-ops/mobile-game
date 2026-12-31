extends Node3D
## The stand: every piece of door iron alone on painted wood, as near as a
## player can put his face to it, in the game's own light (docs/swarm/OBJECTS.md).
##
##   godot --rendering-method mobile res://tests/iron_stand.tscn -- [--only=hinge,knob]
##
## Writes tests/shots/iron_<object>_<torch|day>_<50|25>.png.

const GAP := 0.0155       # between door and frame, where a hinge's barrel sits

var only := PackedStringArray()
var cam: Camera3D
var torch: SpotLight3D
var spill: SpotLight3D
var count := 0


func _ready() -> void:
	get_tree().create_timer(80.0).timeout.connect(get_tree().quit)     # never hang the queue
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			only = a.trim_prefix("--only=").split(",")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://tests/shots"))
	FileAccess.open("res://tests/shots/.gdignore", FileAccess.WRITE)      # or the editor imports the pictures
	_room()
	_air()
	for state in 3:
		var label: String = ["sound", "rusted", "failing"][state]
		await _show("hinge_" + label, func(at: Node3D) -> void: _hinge(at, state, [4, 1, 2][state]))
	await _show("hinge_lone", func(at: Node3D) -> void: _lone_hinge(at))
	await _show("hinge_fold", func(at: Node3D) -> void: _hinge(at, Iron.RUSTED, 5, PI * 0.5), Vector3(0.09, 0.05, 0.0))
	for state in 3:
		var label: String = ["sound", "rusted", "failing"][state]
		await _show("knob_" + label, func(at: Node3D) -> void: _lone(at, Iron.knob(state, 3 + state), Vector2(0, -28), Vector2(21, 93), state), Vector3(0.12, 0.05, 0.0))
		await _show("lock_" + label, func(at: Node3D) -> void: _lone(at, Iron.rim_lock(state, 5 + state), Vector2(-24, -20), Vector2(70, 48), state), Vector3(-0.09, 0.06, 0.0))
		await _show("strike_" + label, func(at: Node3D) -> void: _lone(at, Iron.strike(state, state), Vector2.ZERO, Vector2(15, 67), state))
		await _show("bolt_" + label, func(at: Node3D) -> void: _lone(at, Iron.bolt(state, state), Vector2.ZERO, Vector2(18, 60), state), Vector3(0.07, 0.03, 0.0))
		await _show("hook_" + label, func(at: Node3D) -> void: _lone(at, Iron.hook(state, state), Vector2.ZERO, Vector2(9, 34), state), Vector3(0.13, 0.05, 0.0))
	get_tree().quit()


## The half that stayed on the frame after the door was carried off.
func _lone_hinge(at: Node3D) -> void:
	_wood(at, -0.17, 0.0, 0.3, 21.0)
	var h := Iron.half_hinge(Iron.RUSTED, 9, -1.0)
	h.position = Vector3(0.004, 0, Iron.THICK * Iron.MM)
	at.add_child(h)
	var marks := Iron.stains([[Vector2(-22, 0), Vector2(18, 55), 0.85, 1.0, 0.8]], 3)
	marks.position.z = Iron.STAIN_LIFT
	at.add_child(marks)


## Anything that is not a hinge: on one painted board.
func _lone(at: Node3D, piece: Node3D, mid: Vector2, half: Vector2, state: int) -> void:
	_wood(at, -0.2, 0.2, 0.4 + state * 0.2, 5.0 + state * 9.0)
	at.add_child(piece)
	var marks := Iron.stains(Iron.plate_marks(state, Transform3D.IDENTITY) if half.y == 93.0 else [Iron._mark(mid, half, state, 0.7, Transform3D.IDENTITY)], state)
	at.add_child(marks)


func _hinge(at: Node3D, state: int, seed: int, fold: float = PI) -> void:
	_wood(at, -0.17, -GAP * 0.5, 0.3, 11.0 + seed)
	if fold > 3.0:
		_wood(at, GAP * 0.5, 0.17, 0.7, 31.0 + seed)
	else:
		var jamb := Node3D.new()
		jamb.rotation.y = -PI * 0.5
		jamb.position = Vector3(GAP * 0.5, 0, 0)
		at.add_child(jamb)
		_wood(jamb, -0.02, 0.17, 0.7, 31.0 + seed)
	var h := Iron.hinge(state, seed, fold, -1.0)
	h.position.z = Iron.THICK * Iron.MM
	at.add_child(h)
	var half := Vector2((Iron.OUTER - 5.0) * 0.5, Iron.TALL * 0.5)
	var strength: float = [0.35, 0.85, 1.0][state]
	var list := [[Vector2(-22.5, 0), half, strength, 1.0, 0.35 + 0.3 * strength]]
	if fold > 3.0:
		list.append([Vector2(22.5, 0), half, strength, 1.0, 0.3 + 0.4 * strength])
	var marks := Iron.stains(list, seed)
	marks.position.z = 0.0008
	at.add_child(marks)


## A painted upright from x0 to x1, its face in the plane z = 0.
func _wood(at: Node3D, x0: float, x1: float, tone: float, seed: float) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	DoorLeaf.board(st, Vector3(x0, -0.4, -0.05), Vector3(x1, 0.4, 0.0), false, tone)
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = HeroDoors.paint(true)
	mi.set_instance_shader_parameter(&"seed", seed)
	at.add_child(mi)


func _show(label: String, make: Callable, side: Vector3 = Vector3(0.03, 0.02, 0.0)) -> void:
	if not only.is_empty() and not Array(only).any(func(o: String) -> bool: return label.contains(o)):
		return
	var at := Node3D.new()
	at.position = Vector3(count * 3.0 - 30.0, 1.4, 0.0)
	count += 1
	add_child(at)
	make.call(at)
	var tris := 0
	for n in at.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		if mi.material_override == Iron.material():
			tris += mi.mesh.surface_get_array_index_len(0) / 3
	for far: float in [0.5, 0.25]:
		cam.position = at.position + side.normalized() * side.length() * (far / 0.25) + Vector3(0, 0, far)
		cam.look_at(at.position)
		for lamp: String in ["torch", "day"]:
			var by_torch := lamp == "torch"
			torch.visible = by_torch
			spill.visible = by_torch
			torch.position = Vector3(-0.36, 0.26, 0.05)      # raking: held out to the left and above
			torch.look_at(at.position)
			spill.transform = torch.transform
			RenderingServer.global_shader_parameter_set(&"light_levels", Vector4(0.06 if by_torch else 1.0, 0.0, 0.02, 1.0))
			for i in 6:
				await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("res://tests/shots/iron_%s_%s_%d.png" % [label, lamp, roundi(far * 100)])
	print("saved ", label, "  iron tris ", tris)


## The game's lens and tones, and the player's torch.
func _room() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.02, 0.022, 0.02)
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
	torch.light_energy = 1.15
	torch.light_color = Color(1.0, 0.94, 0.82)
	torch.shadow_enabled = true
	torch.shadow_bias = 0.01
	torch.shadow_normal_bias = 0.3
	cam.add_child(torch)
	spill = SpotLight3D.new()
	spill.spot_range = 9.0
	spill.spot_angle = 78.0
	spill.light_energy = 0.2
	spill.light_color = Color(1.0, 0.94, 0.82)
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
	RenderingServer.global_shader_parameter_set(&"air_origin", Vector3(-60, -5, -20))
	RenderingServer.global_shader_parameter_set(&"air_size", Vector3(120, 20, 60))
	RenderingServer.global_shader_parameter_set(&"air_cells", Vector3(2, 2, 2))
