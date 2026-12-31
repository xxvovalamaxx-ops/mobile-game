extends Node3D
## The exam room's furniture alone on a stand, one object at a time, close enough to put your
## face to it: once with a torch raking across, once in dim daylight from above.
##
##   godot --rendering-method mobile res://tests/stand_exam.tscn -- [--only=name,name] [--day]
##
## Saves tests/shots/obj_<name>_torch.png (and _day.png with --day).

const OUT := "res://tests/shots/"
## name: [model file, object in it ("" = the first), point looked at in the model's own space, metres away,
## camera round it (radians, 0 = from its front), up, where the torch stands (radians round, up)]
const VIEWS := {
	"couch": ["couch", "", Vector3(0.05, 0.42, 0.0), 1.9, 0.5, 0.35, -0.6, 0.5],
	"couch_rip": ["couch", "", Vector3(0.30, 0.63, 0.0), 0.5, 0.15, 0.6, 1.3, 0.4],
	"couch_near": ["couch", "", Vector3(0.40, 0.63, -0.02), 0.27, -0.1, 0.75, 1.3, 0.35],
	"couch_leg": ["couch", "", Vector3(0.86, 0.22, 0.25), 0.5, 0.35, 0.25, -0.9, 0.5],
	"cabinet": ["cabinet", "cabinet", Vector3(0.0, 1.0, 0.3), 2.0, 0.3, 0.12, -0.7, 0.35],
	"cabinet_glass": ["cabinet", "cabinet", Vector3(-0.28, 1.42, 0.34), 0.55, -0.3, 0.1, 0.7, 0.35],
	"cabinet_near": ["cabinet", "cabinet", Vector3(0.02, 1.02, 0.40), 0.3, 0.3, 0.35, -0.9, 0.4],
	"desk": ["desk", "", Vector3(0.0, 0.5, 0.35), 1.6, 0.45, 0.45, -0.7, 0.5],
	"desk_near": ["desk", "", Vector3(0.45, 0.76, 0.58), 0.4, 0.2, 0.6, -1.1, 0.4],
	"ledger": ["desk_things", "", Vector3(0.0, 0.0, 0.34), 0.5, 0.1, 1.0, -1.2, 0.4],
	"lamp": ["lamp", "", Vector3(0.40, 1.70, 0.0), 0.55, 0.3, -0.1, -0.9, 0.3],
	"scale": ["scale", "", Vector3(0.0, 1.3, 0.06), 0.6, 0.35, 0.2, -0.9, 0.35],
	"scale_foot": ["scale", "", Vector3(0.05, 0.07, 0.25), 0.55, 0.4, 0.8, -1.1, 0.4],
	"sink": ["sink", "", Vector3(0.0, 0.88, 0.2), 0.75, 0.35, 0.5, -0.8, 0.4],
	"sink_near": ["sink", "", Vector3(0.08, 0.86, 0.1), 0.33, 0.3, 0.5, -0.9, 0.4],
	"mirror": ["sink", "", Vector3(0.05, 1.4, 0.02), 0.7, 0.35, 0.05, -0.8, 0.3],
	"charts": ["charts", "", Vector3(0.0, 1.35, 0.0), 0.8, 0.3, 0.0, -0.9, 0.2],
	"eyes": ["charts", "", Vector3(-2.02, 1.42, 0.0), 0.6, 0.3, 0.0, -0.9, 0.2],
	"radiator": ["radiator", "", Vector3(0.1, 0.4, 0.1), 1.0, 0.45, 0.3, -0.9, 0.4],
	"radiator_near": ["radiator", "", Vector3(0.13, 0.36, 0.17), 0.33, 0.3, 0.25, -0.9, 0.4],
	"coat": ["coat", "", Vector3(0.06, 1.25, 0.1), 1.3, 0.35, 0.1, -0.9, 0.3],
	"pendant": ["pendant", "", Vector3(0.03, -0.5, 0.0), 0.75, 0.4, -0.35, -0.9, -0.2],
	"switch": ["switch", "", Vector3(0.0, 0.05, 0.02), 0.4, 0.5, 0.15, -0.9, 0.3],
	"bin": ["bin", "", Vector3(0.0, 0.22, 0.0), 0.8, 0.5, 0.65, -0.9, 0.5],
	"bricks": ["fallen", "", Vector3(0.5, 0.08, -0.4), 0.7, 0.5, 0.7, -0.9, 0.4],
	"slab": ["fallen", "", Vector3(1.0, 0.03, 0.15), 0.6, 0.5, 0.7, 1.4, 0.4],
}

var _cam := Camera3D.new()
var _torch := SpotLight3D.new()
var _day := DirectionalLight3D.new()
var _env := Environment.new()


func _ready() -> void:
	var only: PackedStringArray = []
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			only = a.trim_prefix("--only=").split(",")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	BakedLight.set_levels(1.0, 0.0, 0.0, false)
	var ground := MeshInstance3D.new()
	var slab := BoxMesh.new()
	slab.size = Vector3(14, 0.1, 14)
	ground.mesh = slab
	ground.position = Vector3(0, -0.05, 0)
	ground.material_override = Mats.get_mat(&"concrete")
	add_child(ground)
	var back := MeshInstance3D.new()
	var wall := BoxMesh.new()
	wall.size = Vector3(14, 4, 0.1)
	back.mesh = wall
	back.material_override = Mats.get_mat(&"concrete")
	add_child(back)
	_cam.fov = 48.0
	_cam.near = 0.03
	add_child(_cam)
	_torch.spot_range = 6.0
	_torch.spot_angle = 48.0
	_torch.spot_angle_attenuation = 1.2
	_torch.light_color = Color(1.0, 0.97, 0.9)
	_torch.shadow_enabled = true
	_torch.shadow_bias = 0.02
	_torch.shadow_normal_bias = 0.4
	add_child(_torch)
	_day.rotation = Vector3(-1.15, 0.5, 0.0)
	_day.light_color = Color(0.85, 0.95, 1.0)
	_day.light_energy = 0.55
	_day.shadow_enabled = true
	_day.directional_shadow_max_distance = 6.0
	add_child(_day)
	_env.background_mode = Environment.BG_COLOR
	_env.background_color = Color.BLACK
	_env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	_env.ambient_light_color = Color(0.7, 0.8, 0.8)
	_env.tonemap_mode = Environment.TONE_MAPPER_AGX
	_env.tonemap_white = 8.0
	_env.tonemap_exposure = 1.35
	var we := WorldEnvironment.new()
	we.environment = _env
	add_child(we)
	var probe := ReflectionProbe.new()
	probe.size = Vector3(8, 4, 8)
	probe.position = Vector3(0, 1.5, 1.0)
	probe.update_mode = ReflectionProbe.UPDATE_ONCE
	add_child(probe)
	var days := [true, false] if OS.get_cmdline_user_args().has("--day") else [true]
	for key: String in VIEWS:
		if not only.is_empty() and not only.has(key):
			continue
		var v: Array = VIEWS[key]
		var mi := DressExam.piece(v[0], v[1])
		add_child(mi)
		var target: Vector3 = v[2]
		# What hangs on a wall gets one; what stands in the room has it further off.
		back.position = Vector3(0, 2, -0.052 if v[0] in ["sink", "charts", "scale", "cabinet", "radiator", "coat", "switch"] else -1.6)
		var round_ := func(turn: float, up: float) -> Vector3:
			return Vector3(sin(turn) * cos(up), sin(up), cos(turn) * cos(up))
		_cam.position = target + (round_.call(v[4], v[5]) as Vector3) * float(v[3])
		_cam.look_at(target)
		var off := maxf(float(v[3]) * 1.1, 0.7)
		_torch.position = target + (round_.call(v[6], v[7]) as Vector3) * off
		_torch.look_at(target)
		for torch: bool in days:
			_torch.visible = torch
			_torch.light_energy = 1.1 * off
			_day.visible = not torch
			_env.ambient_light_energy = 0.07 if torch else 0.22
			for i in 10:
				await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png(OUT + "obj_%s_%s.png" % [key, "torch" if torch else "day"])
		print("saved obj_", key)
		mi.queue_free()
	get_tree().quit()
