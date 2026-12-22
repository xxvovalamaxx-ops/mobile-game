extends Node3D
## The corridor's walls alone on a stand, close enough to put your face to them:
## once with a torch raking across, once in dim daylight from above.
##
##   godot --rendering-method mobile res://tests/stand_walls.tscn -- [--only=name,name] [--far]
##
## Saves tests/shots/obj_<name>_torch.png and _day.png.

const OUT := "res://tests/shots/"
## name: [point on the wall, metres away, camera left or right of square-on (radians), up or down, torch from (-1 west, 1 east)]
const VIEWS := {
	"paint": [Vector3(2.62, 2.0, 4.7), 0.5, -0.35, 0.05, 1.0],
	"paint_near": [Vector3(2.6, 1.7, 4.7), 0.27, -0.3, 0.05, 1.0],
	"gouge": [Vector3(3.17, 1.5, 4.7), 0.75, -0.3, 0.05, -1.0],
	"gouge_near": [Vector3(3.17, 1.32, 4.69), 0.4, -0.3, 0.15, -1.0],
	"pillar": [Vector3(5.93, 1.18, 4.85), 0.62, -0.62, 0.12, -1.0],
	"pillar_near": [Vector3(5.9, 1.14, 4.84), 0.36, -0.7, 0.2, -1.0],
	"plaster": [Vector3(2.32, 1.2, 4.7), 0.5, 0.35, 0.05, -1.0],
	"brick": [Vector3(8.8, 1.5, 7.9), 0.6, 0.3, 0.05, 1.0],
	"moss": [Vector3(5.6, 0.32, 4.7), 0.5, -0.3, 0.3, 1.0],
	"skirting": [Vector3(5.45, 0.12, 4.72), 0.55, -0.6, 0.45, -1.0],
	"wall": [Vector3(2.6, 1.4, 4.7), 1.6, -0.35, 0.0, 1.0],
	"end": [Vector3(15.9, 1.4, 5.3), 0.9, 0.3, 0.0, 1.0],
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
	var mats := {"walls": HeroWalls.material(), "skirting": HeroWalls.board()}
	var root := (load(HeroWalls.DIR + "walls.glb") as PackedScene).instantiate() as Node3D
	add_child(root)
	var far := OS.get_cmdline_user_args().has("--far")
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		mi.set_surface_override_material(0, mats[mi.mesh.surface_get_material(0).resource_name])
		if not (String(mi.name) in ["skirting", "fillers"]):
			mi.visible = String(mi.name).ends_with("_far") == far
	var floor_box := MeshInstance3D.new()
	var slab := BoxMesh.new()
	slab.size = Vector3(16, 0.1, 3.4)
	floor_box.mesh = slab
	floor_box.position = Vector3(8, -0.05, 6.3)
	floor_box.material_override = Mats.get_mat(&"concrete")
	add_child(floor_box)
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
	for key: String in VIEWS:
		if not only.is_empty() and not only.has(key):
			continue
		var v: Array = VIEWS[key]
		var at: Vector3 = v[0]
		var n := Vector3.LEFT if at.x > 15.5 else (Vector3.BACK if at.z < 6.0 else Vector3.FORWARD)
		var along := Vector3.BACK if at.x > 15.5 else Vector3.RIGHT
		_cam.position = at + (n * cos(v[2]) + along * sin(v[2])).normalized() * float(v[1]) + Vector3.UP * float(v[3]) * float(v[1])
		_cam.look_at(at)
		_torch.position = at + along * float(v[4]) * 0.75 + n * 0.3 + Vector3.UP * 0.22
		_torch.look_at(at - along * float(v[4]) * 0.05)
		for torch: bool in [true, false]:
			_torch.visible = torch
			_torch.light_energy = 1.7
			_day.visible = not torch
			_env.ambient_light_energy = 0.05 if torch else 0.22
			for i in 8:
				await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png(OUT + "obj_%s_%s.png" % [key, "torch" if torch else "day"])
		print("saved obj_", key)
	get_tree().quit()
