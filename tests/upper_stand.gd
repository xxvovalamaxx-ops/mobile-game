extends Node3D
## The things of the upper hall and the stairs one at a time, close up, in the game's own
## renderer and materials: once with a torch raking across, once in dim daylight from above.
##
##   godot --rendering-method mobile --resolution 1120x760 res://tests/upper_stand.tscn -- --to=DIR [--only=boards,handrail]

const FOLDER := "res://assets/models/own/upper/%s.glb"

## name: [files, nodes to show (all if empty), eye, looking at, field of view, where the torch stands]
const VIEWS := {
	"floor_edge": [["floor"], [], Vector3(6.75, 3.75, 6.95), Vector3(7.25, 3.17, 6.45), 62.0, Vector3(6.4, 3.65, 5.9)],
	"joist": [["floor"], [], Vector3(8.42, 3.34, 6.22), Vector3(8.12, 3.10, 6.52), 55.0, Vector3(8.7, 3.4, 6.0)],
	"boards": [["floor"], [], Vector3(4.6, 3.75, 6.6), Vector3(5.2, 3.2, 6.2), 62.0, Vector3(4.2, 3.55, 5.4)],
	"roof_rim": [["lid", "sky"], [], Vector3(7.7, 4.9, 6.9), Vector3(9.0, 6.30, 5.3), 62.0, Vector3(7.4, 5.3, 5.6)],
	"roof_rim_near": [["lid", "sky"], [], Vector3(8.7, 5.75, 6.2), Vector3(9.55, 6.30, 5.6), 60.0, Vector3(8.3, 5.7, 5.3)],
	"skyline": [["lid", "sky"], [], Vector3(6.9, 4.85, 6.2), Vector3(8.4, 6.45, 6.2), 62.0, Vector3(7.4, 5.3, 5.6)],
	"ceiling": [["lid"], [], Vector3(4.2, 5.2, 6.6), Vector3(5.3, 6.2, 5.6), 62.0, Vector3(4.0, 5.95, 5.4)],
	"stair_flight": [["stairs"], ["flight", "grit", "nosings"], Vector3(7.35, 1.55, 3.95), Vector3(6.85, 0.85, 2.95), 62.0, Vector3(6.4, 1.75, 3.6)],
	"stair_step": [["stairs"], ["flight", "grit", "nosings"], Vector3(7.42, 1.12, 3.95), Vector3(7.72, 0.72, 3.50), 55.0, Vector3(6.9, 1.15, 3.8)],
	"handrail": [["stairs", "walls_low"], ["flight", "grit", "nosings", "la0", "la1", "fillers"], Vector3(6.62, 2.95, 2.55), Vector3(6.17, 2.55, 2.08), 55.0, Vector3(6.9, 3.1, 1.7)],
	"well_wall": [["stairs", "walls_low"], ["flight", "grit", "nosings", "lb0", "lb1", "fillers"], Vector3(7.25, 1.75, 4.0), Vector3(7.9, 1.55, 3.7), 60.0, Vector3(7.5, 1.9, 2.9)],
	"guard": [["stairs"], ["guard"], Vector3(7.35, 4.35, 5.5), Vector3(7.2, 3.75, 4.6), 60.0, Vector3(6.3, 4.4, 5.4)],
	"rubble": [["rubble", "floor"], [], Vector3(6.15, 4.35, 6.05), Vector3(5.45, 3.4, 7.2), 62.0, Vector3(5.0, 4.4, 6.0)],
	"rubble_near": [["rubble", "floor"], [], Vector3(6.15, 3.72, 6.55), Vector3(5.72, 3.4, 7.0), 60.0, Vector3(5.5, 3.95, 6.3)],
	"balcony": [["balcony", "floor"], [], Vector3(4.6, 4.25, 7.0), Vector3(5.25, 3.8, 8.0), 60.0, Vector3(4.0, 4.4, 7.2)],
	"radiator": [["radiator", "floor", "walls_up"], ["hf0", "fillers", "skirting", "radiator", "boards_0", "bed"], Vector3(1.1, 4.0, 6.25), Vector3(0.2, 3.6, 5.75), 60.0, Vector3(1.0, 4.1, 5.1)],
	"nook": [["nook", "tiles", "walls_low"], ["nook", "tiles", "ld0", "ld1", "le1", "lf0", "fillers", "skirting"], Vector3(8.9, 1.5, 3.4), Vector3(8.9, 1.0, 0.4), 62.0, Vector3(9.4, 1.7, 2.6)],
}

var _loaded: Dictionary = {}
var _only: PackedStringArray = []
var _to := ""


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--to="):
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
	env.tonemap_exposure = 1.2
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
	DirAccess.make_dir_recursive_absolute(_to)
	for shot: String in VIEWS:
		if not _only.is_empty() and not _only.has(shot):
			continue
		var v: Array = VIEWS[shot]
		_show(v[0], v[1])
		cam.position = v[2]
		cam.fov = v[4]
		cam.look_at(v[3])
		torch.position = v[5]
		torch.look_at(v[3])
		torch.light_energy = 5.0 * maxf(0.4, (v[5] as Vector3).distance_to(v[3]))
		# The lid only ever gets its daylight from below and through the hole.
		day.look_at_from_position(Vector3.ZERO, Vector3(0.25, 1.0, 0.35) if (v[0] as Array).has("lid") else Vector3(0.25, -1.0, 0.35))
		for lit in ["torch", "day"]:
			torch.visible = lit == "torch"
			day.visible = lit == "day"
			day.light_energy = 0.4 if (v[0] as Array).has("lid") else 1.4
			env.ambient_light_energy = 0.25 if lit == "torch" else 1.1
			for i in 6:
				await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png(_to.path_join("%s_%s.png" % [shot, lit]))
		print("saved ", shot)
	get_tree().quit()


func _show(files: Array, nodes: Array) -> void:
	for key: String in _loaded:
		(_loaded[key] as Node3D).visible = files.has(key)
	for file: String in files:
		if file == "sky":
			if not _loaded.has(file):
				var card := MeshInstance3D.new()
				var quad := QuadMesh.new()
				quad.size = Vector2(4.4, 3.7)
				card.mesh = quad
				card.material_override = Mats._shader_mat(DressUpper.TOWERS, {"towers": load(DressUpper.OWN % "towers.png")})
				card.transform = Transform3D(Basis(Vector3.RIGHT, Vector3.BACK, Vector3.DOWN), Vector3(DressUpper.OPENING.x, Building.TOP + 0.3, DressUpper.OPENING.y))
				add_child(card)
				_loaded[file] = card
			continue
		if not _loaded.has(file):
			# Straight from the file, so a new model needs no import first.
			var doc := GLTFDocument.new()
			var state := GLTFState.new()
			if doc.append_from_file(ProjectSettings.globalize_path(FOLDER % file), state) != OK:
				print("cannot read ", file)
				continue
			var root := doc.generate_scene(state) as Node3D
			add_child(root)
			_loaded[file] = root
			var mats := DressUpper.materials(file == "stairs")
			if file == "rubble":
				mats["stone"] = mats["rubble"]
			elif file == "tiles":
				mats["stone"] = DressUpper.tile_material()
			elif file.begins_with("walls"):
				mats["walls"] = DressUpper.wall_material("low", 0.0, DressUpper.CLIMB) if file == "walls_low" else DressUpper.wall_material("up", Building.UP)
			for n in root.find_children("*", "MeshInstance3D", true, false):
				var mi := n as MeshInstance3D
				for s in mi.mesh.get_surface_count():
					mi.set_surface_override_material(s, mats[mi.mesh.surface_get_material(s).resource_name])
		for n in (_loaded[file] as Node3D).find_children("*", "MeshInstance3D", true, false):
			(n as MeshInstance3D).visible = nodes.has(String(n.name)) or (nodes.is_empty() and not String(n.name).ends_with("shade"))
