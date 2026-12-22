extends Node3D
## Looks at the things on the corridor's ceiling one at a time, close up, in the
## game's own renderer and materials: once with a torch raking across, once in
## dim daylight from above.
##
##   blender -b --factory-startup -P tools/models/corridor_ceiling.py -- --stand DIR
##   godot --rendering-method mobile --resolution 1344x756 res://tests/ceiling_stand.tscn -- --from=DIR --to=DIR [--only=bar,lamp]

## name: [file ("" = DIR/name.glb), nodes to show, eye, looking at, field of view, where the torch stands]
const VIEWS := {
	"bar": ["", [], Vector3(0.16, 0.10, 0.22), Vector3(0.02, 0.0, 0.0), 50.0, Vector3(-0.5, 0.35, 0.35)],
	"bar_close": ["bar", [], Vector3(0.12, 0.09, 0.17), Vector3(0.10, 0.0, 0.0), 40.0, Vector3(-0.4, 0.3, 0.3)],
	"roots": ["", [], Vector3(0.10, -0.28, 0.62), Vector3(0.0, -0.26, 0.0), 50.0, Vector3(-0.7, 0.1, 0.5)],
	"lamp": ["", [], Vector3(-0.92, -0.72, 0.30), Vector3(-0.16, 0.06, -0.02), 56.0, Vector3(-1.5, -0.7, 1.1)],
	"lamp_end": ["lamp", [], Vector3(-0.98, -0.46, 0.10), Vector3(-0.46, -0.13, -0.12), 46.0, Vector3(-1.4, -0.4, 0.7)],
	"straight_lamp": ["", [], Vector3(0.95, -0.45, 0.35), Vector3(0.35, -0.05, 0.0), 55.0, Vector3(1.2, -0.3, 0.8)],
	"pipe": ["", [], Vector3(-0.15, -0.22, -0.58), Vector3(0.22, 0.02, 0.0), 55.0, Vector3(-0.7, 0.1, -0.5)],
	"cable": ["", [], Vector3(-0.30, -0.08, 0.42), Vector3(-0.33, -0.12, 0.0), 50.0, Vector3(-0.5, 0.2, 0.4)],
	"slab": ["*", ["lid_2", "slab_edge", "slab_near", "roof_near"], Vector3(7.0, 2.35, 6.9), Vector3(8.05, 3.12, 6.1), 72.0, Vector3(7.5, 2.4, 7.3)],
	"slab_edge": ["*", ["lid_2", "slab_edge", "slab_near", "roof_near"], Vector3(7.72, 2.70, 6.42), Vector3(7.42, 3.09, 6.78), 62.0, Vector3(8.15, 2.75, 6.75)],
	"plates": ["*", ["lid_1", "services_1_near", "torn_near"], Vector3(3.6, 2.35, 6.5), Vector3(4.6, 3.0, 5.9), 72.0, Vector3(3.2, 2.75, 7.2)],
	"plate_close": ["*", ["lid_1", "torn_near"], Vector3(4.05, 2.62, 6.75), Vector3(4.35, 3.0, 6.55), 60.0, Vector3(3.6, 2.85, 6.6)],
	"doorway": ["*", ["way_out_near"], Vector3(13.6, 1.45, 6.3), Vector3(15.9, 1.15, 6.3), 62.0, Vector3(14.2, 1.7, 5.2)],
	"doorway_side": ["*", ["way_out_near"], Vector3(15.1, 1.35, 6.6), Vector3(15.85, 1.35, 7.1), 60.0, Vector3(15.3, 1.5, 6.0)],
}

var _loaded: Dictionary = {}
var _only: PackedStringArray = []
var _from := ""
var _to := ""


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--from="):
			_from = a.trim_prefix("--from=")
		elif a.begins_with("--to="):
			_to = a.trim_prefix("--to=")
		elif a.begins_with("--only="):
			_only = a.trim_prefix("--only=").split(",")
	Game.set_process(false)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.20, 0.215, 0.205)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.70, 0.70)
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
	var torch := SpotLight3D.new()
	torch.spot_range = 6.0
	torch.spot_angle = 42.0
	torch.light_color = Color(1.0, 0.94, 0.82)
	torch.shadow_enabled = true
	torch.shadow_bias = 0.01
	add_child(torch)
	var day := DirectionalLight3D.new()
	day.light_color = Color(0.82, 0.92, 1.0)
	day.shadow_enabled = true
	add_child(day)
	var mats := HeroCeiling.materials()
	DirAccess.make_dir_recursive_absolute(_to)
	for name_: String in VIEWS:
		if not _only.is_empty() and not _only.has(name_):
			continue
		var v: Array = VIEWS[name_]
		var here := _show(v[0] if v[0] != "" else name_, v[1], mats)
		if not here:
			print("nothing to show for ", name_)
			continue
		cam.position = v[2]
		cam.fov = v[4]
		cam.look_at(v[3])
		torch.position = v[5]
		torch.look_at(v[3])
		torch.light_energy = 5.5 * maxf(0.4, (v[5] as Vector3).distance_to(v[3]))
		day.look_at_from_position(Vector3.ZERO, Vector3(0.25, -1.0, 0.35))
		for lit in ["torch", "day"]:
			torch.visible = lit == "torch"
			day.visible = lit == "day"
			day.light_energy = 1.6
			env.ambient_light_energy = 0.30 if lit == "torch" else 1.5
			for i in 6:
				await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png(_to.path_join("%s_%s.png" % [name_, lit]))
		print("saved ", name_)
	get_tree().quit()


func _show(file: String, nodes: Array, mats: Dictionary) -> bool:
	for key: String in _loaded:
		(_loaded[key] as Node3D).visible = false
	if not _loaded.has(file):
		var root := Node3D.new()
		add_child(root)
		_loaded[file] = root
		var paths := [_from.path_join(file + ".glb")]
		if file == "*":
			paths = []
			for part in ["ceiling", "services", "roof"]:
				paths.append(ProjectSettings.globalize_path("res://assets/models/own/corridor/%s.glb" % part))
			var over := MeshInstance3D.new()
			over.mesh = QuadMesh.new()
			(over.mesh as QuadMesh).size = Vector2(2.5, 2.5)
			over.material_override = Mats._shader_mat(HeroCeiling.SKYLINE, {})
			over.transform = Transform3D(Basis(Vector3.RIGHT, Vector3.BACK, Vector3.DOWN), Vector3(7.9, 6.44, 6.3))
			root.add_child(over)
			var beyond := MeshInstance3D.new()
			beyond.mesh = QuadMesh.new()
			(beyond.mesh as QuadMesh).size = HeroCeiling.DOOR_SIZE
			beyond.material_override = Mats._shader_mat(HeroCeiling.HAZE, {})
			beyond.transform = Transform3D(Basis(Vector3.BACK, Vector3.UP, Vector3.LEFT), HeroCeiling.DOOR_AT)
			root.add_child(beyond)
		for path: String in paths:
			var doc := GLTFDocument.new()
			var state := GLTFState.new()
			if doc.append_from_file(path, state) != OK:
				return false
			root.add_child(doc.generate_scene(state))
	var top: Node3D = _loaded[file]
	top.visible = true
	for n in top.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		if mi.material_override != null:
			continue
		mi.visible = nodes.is_empty() or nodes.has(String(mi.name))
		for s in mi.mesh.get_surface_count():
			var own := mi.mesh.surface_get_material(s)
			if own != null and mats.has(own.resource_name):
				mi.set_surface_override_material(s, mats[own.resource_name])
	return true
