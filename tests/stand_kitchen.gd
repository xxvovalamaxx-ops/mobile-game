extends Node3D
## The kitchen's objects one at a time, close enough to put your face to them, in the
## game's own renderer and materials: a torch raking across, then dim daylight from above.
##
##   godot --rendering-method mobile --resolution 1344x756 res://tests/stand_kitchen.tscn -- [--only=tap,sink]
##
## Saves tests/shots/obj_<name>_torch.png and _day.png. Coordinates are the units' own
## frame: x along the wall, y up, z out from it (KitchenSet, tools/models/kitchen_*.py).

const OUT := "res://tests/shots/"
## name: [what stands there ("set" or "set/node"), eye, looking at, field of view, where the torch is]
const VIEWS := {
	"tap": [["sink", "worktop", "tiles/wall", "tiles/bed"], Vector3(1.27, 1.115, 0.56), Vector3(1.50, 1.005, 0.15), 50.0, Vector3(0.72, 1.55, 0.62)],
	"tap_near": [["sink", "worktop", "tiles/wall", "tiles/bed"], Vector3(1.33, 1.06, 0.36), Vector3(1.455, 0.985, 0.14), 46.0, Vector3(0.9, 1.4, 0.55)],
	"sink": [["sink", "worktop", "tiles/wall", "tiles/bed"], Vector3(1.05, 1.33, 0.78), Vector3(1.52, 0.87, 0.32), 52.0, Vector3(0.75, 1.45, 0.55)],
	"worktop": [["sink", "worktop", "tiles/wall", "tiles/bed"], Vector3(2.62, 1.16, 0.98), Vector3(2.38, 0.92, 0.45), 50.0, Vector3(1.75, 1.2, 0.95)],
	"worktop_near": [["sink", "worktop", "tiles/wall", "tiles/bed"], Vector3(2.12, 1.02, 0.80), Vector3(2.1, 0.905, 0.585), 46.0, Vector3(1.7, 1.12, 0.85)],
	"tiles": [["sink", "worktop", "tiles/wall", "tiles/bed"], Vector3(2.22, 1.36, 0.52), Vector3(2.0, 1.27, 0.0), 52.0, Vector3(1.45, 1.4, 0.30)],
	"tiles_near": [["sink", "worktop", "tiles/wall", "tiles/bed"], Vector3(1.86, 1.27, 0.27), Vector3(1.8, 1.24, 0.0), 48.0, Vector3(1.45, 1.35, 0.2)],
	"unit": [["base", "worktop", "sink"], Vector3(0.35, 1.02, 1.75), Vector3(1.15, 0.52, 0.4), 50.0, Vector3(-0.25, 1.15, 1.35)],
	"unit_near": [["base", "worktop", "sink"], Vector3(0.62, 0.50, 1.06), Vector3(0.74, 0.32, 0.62), 50.0, Vector3(0.1, 0.7, 0.95)],
	"cupboard": [["uppers", "tiles/wall", "tiles/bed"], Vector3(1.05, 1.72, 1.45), Vector3(1.38, 1.80, 0.2), 52.0, Vector3(1.75, 2.0, 1.35)],
	"cupboard_near": [["uppers", "tiles/wall", "tiles/bed"], Vector3(1.72, 1.66, 0.78), Vector3(1.55, 1.68, 0.3), 48.0, Vector3(1.15, 1.75, 0.62)],
	"cooker": [["cooker", "tiles/wall", "tiles/bed"], Vector3(2.45, 1.32, 1.6), Vector3(3.35, 0.58, 0.45), 48.0, Vector3(2.0, 1.4, 1.2)],
	"cooker_near": [["cooker", "tiles/wall", "tiles/bed"], Vector3(3.12, 1.16, 0.98), Vector3(3.36, 0.88, 0.42), 48.0, Vector3(2.7, 1.25, 0.8)],
	"chips": [["chips"], Vector3(2.2, 0.38, 1.72), Vector3(2.2, 0.0, 1.42), 50.0, Vector3(1.6, 0.35, 1.6)],
	"floor": [["floor"], Vector3(11.6, 0.62, 10.9), Vector3(11.95, 0.0, 10.45), 52.0, Vector3(11.0, 0.5, 10.9)],
	"flakes": [["ceiling/flakes"], Vector3(11.5, 2.25, 11.2), Vector3(11.95, 2.98, 10.5), 60.0, Vector3(10.9, 2.55, 11.0)],
	"plaster": [["walls"], Vector3(12.25, 1.75, 13.0), Vector3(12.5, 1.85, 13.9), 58.0, Vector3(11.6, 1.95, 13.45)],
}

var _cam := Camera3D.new()
var _torch := SpotLight3D.new()
var _day := DirectionalLight3D.new()
var _env := Environment.new()


func _slab(size: Vector3, at: Vector3) -> void:
	var mi := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	mi.mesh = mesh
	mi.position = at
	mi.material_override = Mats.get_mat(&"ceiling")
	add_child(mi)


func _ready() -> void:
	var only: PackedStringArray = []
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			only = a.trim_prefix("--only=").split(",")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	Game.set_process(false)
	BakedLight.set_levels(1.0, 0.0, 0.0, false)
	for box: Array in [[Vector3(6, 3, 0.1), Vector3(1.5, 1.5, -0.06)], [Vector3(6, 0.1, 3), Vector3(1.5, -0.05, 1.5)]]:
		var mi := MeshInstance3D.new()
		var mesh := BoxMesh.new()
		mesh.size = box[0]
		mi.mesh = mesh
		mi.position = box[1]
		mi.material_override = Mats.get_mat(&"concrete")
		add_child(mi)
	_cam.near = 0.02
	add_child(_cam)
	_torch.spot_range = 6.0
	_torch.spot_angle = 40.0
	_torch.light_color = Color(1.0, 0.965, 0.9)
	_torch.shadow_enabled = true
	_torch.shadow_bias = 0.015
	_torch.shadow_normal_bias = 0.5
	add_child(_torch)
	_day.look_at_from_position(Vector3.ZERO, Vector3(-0.35, -1.0, -0.55))
	_day.light_color = Color(0.85, 0.94, 1.0)
	_day.light_energy = 1.25
	_day.shadow_enabled = true
	_day.directional_shadow_max_distance = 6.0
	add_child(_day)
	_env.background_mode = Environment.BG_COLOR
	_env.background_color = Color(0.02, 0.022, 0.022)
	_env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	_env.ambient_light_color = Color(0.72, 0.8, 0.8)
	_env.tonemap_mode = Environment.TONE_MAPPER_AGX
	_env.tonemap_white = 8.0
	_env.tonemap_exposure = 1.25
	var we := WorldEnvironment.new()
	we.environment = _env
	add_child(we)
	var shown: Dictionary = {}
	for key: String in VIEWS:
		if not only.is_empty() and not only.has(key):
			continue
		var v: Array = VIEWS[key]
		for id: String in shown:
			(shown[id] as Node3D).visible = false
		for id: String in v[0]:
			if not shown.has(id):
				var holder := Node3D.new()
				add_child(holder)
				shown[id] = holder
				var bits := id.split("/")
				if bits[0] == "ceiling":
					_slab(Vector3(4.4, 0.08, 6), Vector3(11.2, 3.04, 11))
				if id == "walls":
					_slab(Vector3(5, 3, 0.1), Vector3(11.4, 1.5, 13.96))
				if id == "chips":
					for k in 12:
						var c := KitchenSet.piece("tiles", "piece_%d" % k)
						c.transform = Transform3D(Basis(Vector3.UP, k * 1.7) * Basis(Vector3.RIGHT, PI if k % 4 == 3 else 0.06 * sin(k * 2.0)), Vector3(1.98 + (k % 4) * 0.145, 0.006, 1.3 + (k / 4) * 0.12))
						holder.add_child(c)
				elif bits[0] == "base" or bits[0] == "uppers":
					holder.add_child(KitchenSet.piece(bits[0], "carcass"))
					for door: String in DressKitchen.DOORS:
						var o: Array = DressKitchen.DOORS[door]
						if o[0] == bits[0]:
							var leaf := KitchenSet.piece(o[0], door)
							leaf.transform = Transform3D(Basis(Vector3.UP, -float(o[6]) * int(o[5])), Vector3(o[1], o[2], 0.56 if o[0] == "base" else 0.30))
							holder.add_child(leaf)
					if bits[0] == "base":
						for dr: Array in [["drawer_1", 0.012], ["drawer_2", 0.474], ["drawer_4", 1.992], ["drawer_5", 2.472]]:
							var front := KitchenSet.piece("base", dr[0])
							front.position = Vector3(dr[1], 0.703, 0.56)
							holder.add_child(front)
				elif id != "chips" and ResourceLoader.exists(KitchenSet.DIR + bits[0] + ".glb"):
					for part: String in ([bits[1]] if bits.size() > 1 else KitchenSet.parts(bits[0]).keys()):
						holder.add_child(KitchenSet.piece(bits[0], part))
			(shown[id] as Node3D).visible = true
		_cam.fov = v[3]
		_cam.position = v[1]
		_cam.look_at(v[2])
		_torch.position = v[4]
		_torch.look_at(v[2])
		for lit: String in ["torch", "day"]:
			_torch.visible = lit == "torch"
			_torch.light_energy = 5.6 * maxf(0.35, (v[4] as Vector3).distance_to(v[2]))
			_day.visible = lit == "day"
			_env.ambient_light_energy = 0.11 if lit == "torch" else 0.6
			for i in 8:
				await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png(OUT + "obj_%s_%s.png" % [key, lit])
		print("saved obj_", key)
	get_tree().quit()
