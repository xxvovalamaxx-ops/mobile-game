extends Node3D
## The hand and the torch on the stand: each alone, then together, as near as the
## player's own eye, in the game's renderer and materials. docs/swarm/OBJECTS.md says what for.
##
##   godot --rendering-method mobile --resolution 1200x900 res://tests/stand_hand.tscn -- [--only=thumb,shelf]
##
## Writes tests/shots/stand_hand_<view>_<torch|day>.png.

## name: [what to show, eye, looking at, field of view, where the raking lamp stands, torch lit]. Metres, from the lens.
const VIEWS := {
	"target": ["both", Vector3(-0.16, 0.20, 0.33), Vector3(0.045, -0.035, 0.115), 34.0, Vector3(-0.5, 0.45, -0.05), true],
	"hand": ["Hand", Vector3(-0.16, 0.20, 0.33), Vector3(0.045, -0.035, 0.115), 34.0, Vector3(-0.5, 0.45, -0.05), false],
	"thumb": ["both", Vector3(-0.02, 0.22, 0.16), Vector3(0.018, 0.02, 0.078), 26.0, Vector3(-0.4, 0.25, -0.1), false],
	"tips": ["both", Vector3(-0.24, 0.10, 0.14), Vector3(-0.012, -0.012, 0.11), 28.0, Vector3(-0.35, 0.45, -0.05), false],
	"wrist": ["both", Vector3(-0.02, 0.24, 0.36), Vector3(0.09, 0.0, 0.19), 32.0, Vector3(-0.4, 0.35, 0.0), false],
	"knuckles": ["both", Vector3(0.32, 0.16, 0.0), Vector3(0.05, -0.01, 0.12), 34.0, Vector3(0.1, 0.5, -0.3), false],
	"torch": ["Torch", Vector3(-0.17, 0.17, 0.32), Vector3(0.0, 0.0, 0.085), 27.0, Vector3(-0.5, 0.45, -0.05), false],
	"shelf": ["Torch", Vector3(-0.30, 0.13, -0.16), Vector3(0.0, 0.0, 0.085), 27.0, Vector3(-0.5, 0.45, -0.15), false],
	"lens": ["Torch", Vector3(-0.09, 0.05, -0.15), Vector3(0.0, 0.0, 0.01), 34.0, Vector3(-0.35, 0.4, -0.2), false],
	"left": ["Left", Vector3(-0.05, 0.38, 0.12), Vector3(0.0, 0.0, -0.06), 40.0, Vector3(-0.4, 0.5, -0.2), false],
}

var _only := PackedStringArray()


func _ready() -> void:
	get_tree().create_timer(80.0).timeout.connect(get_tree().quit)      # never hang the queue
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			_only = a.trim_prefix("--only=").split(",")
	Game.set_process(false)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://tests/shots"))
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.045, 0.048, 0.044)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.72, 0.78, 0.74)
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_white = 8.0
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.12
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var cam := Camera3D.new()
	cam.near = 0.02
	add_child(cam)
	cam.make_current()
	var lamp := SpotLight3D.new()
	lamp.spot_range = 4.0
	lamp.spot_angle = 40.0
	lamp.light_color = Color(1.0, 0.975, 0.94)
	add_child(lamp)
	var day := DirectionalLight3D.new()
	day.light_color = Color(0.84, 0.93, 1.0)
	add_child(day)
	var held := HeldTorch.new()
	held.build(BoxMesh.new())
	add_child(held)
	add_child(held.left)
	held._fill.light_energy = 0.0
	await get_tree().create_timer(0.3).timeout
	for key: String in VIEWS:
		if not _only.is_empty() and not _only.has(key):
			continue
		var v: Array = VIEWS[key]
		held.left.visible = v[0] == "Left"
		for part: MeshInstance3D in held.find_children("*", "MeshInstance3D", true, false):
			var on := false
			match v[0]:
				"both":
					on = String(part.name) != "Left"
				"Torch":
					on = String(part.name) in ["Torch", "Lens", "Glass"]
				_:
					on = String(part.name) == v[0]
			part.visible = on
			if part.material_override is ShaderMaterial and String(part.name) in ["Torch", "Hand"]:
				(part.material_override as ShaderMaterial).set_shader_parameter(&"shade_amount", 1.0 if v[0] == "both" else 0.25)
		held.lens.emission_energy_multiplier = 6.0 if v[5] else 0.0
		held.glare.visible = false
		cam.fov = v[3]
		cam.look_at_from_position(v[1], v[2])
		for light: String in ["torch", "day"]:
			var rake := light == "torch"
			lamp.visible = rake
			day.visible = not rake
			lamp.look_at_from_position(v[4], v[2])
			lamp.light_energy = 1.5
			day.light_energy = 0.55
			day.look_at_from_position(Vector3(0.25, 1.0, 0.15), Vector3.ZERO)
			env.ambient_light_energy = 0.10 if rake else 0.30
			for i in 4:
				await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("res://tests/shots/stand_hand_%s_%s.png" % [key, light])
			print("saved ", key, " ", light)
	get_tree().quit()
