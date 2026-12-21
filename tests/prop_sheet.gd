extends Node3D
## Dev tool: renders every model on a grid, seen from its +Z side, so facings
## and sizes can be read off before placing them.
##
##   godot --rendering-method mobile res://tests/prop_sheet.tscn -- [--models=a,b] [--out=name]

const COLS := 6
const CELL := 2.6


func _ready() -> void:
	var names: Array = []
	var out := "sheet"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--models="):
			names = Array(a.trim_prefix("--models=").split(","))
		if a.begins_with("--out="):
			out = a.trim_prefix("--out=")
	if names.is_empty():
		var dir := DirAccess.open("res://assets/models")
		for d in dir.get_directories():
			names.append(d)
		names.sort()
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.32, 0.34, 0.36)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.8, 0.8, 0.8)
	e.ambient_light_energy = 0.9
	env.environment = e
	add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.9, 0.5, 0)
	sun.light_energy = 1.4
	add_child(sun)
	var rows := int(ceil(float(names.size()) / COLS))
	for i in names.size():
		var col := i % COLS
		var row := i / COLS
		var origin := Vector3(col * CELL, 0, row * CELL * 1.25)
		var vis := Props.build(names[i])
		var size := Props.size_of(vis)
		var fit := 1.0
		if maxf(size.x, maxf(size.y, size.z)) > 2.0:
			fit = 2.0 / maxf(size.x, maxf(size.y, size.z))
		if maxf(size.x, maxf(size.y, size.z)) < 0.5:
			fit = 0.9 / maxf(size.x, maxf(size.y, size.z))
		vis.scale = Vector3.ONE * fit
		vis.position = origin
		add_child(vis)
		_marker(origin + Vector3(0, 0.02, size.z * fit * 0.5 + 0.18), Color(1, 0.1, 0.1))    # +Z
		_marker(origin + Vector3(size.x * fit * 0.5 + 0.18, 0.02, 0), Color(0.1, 0.3, 1))     # +X
		var label := Label3D.new()
		label.text = "%s\n%.2f x %.2f x %.2f  (x%.2f)" % [names[i], size.x, size.y, size.z, fit]
		label.font_size = 40
		label.pixel_size = 0.004
		label.position = origin + Vector3(0, -0.02, 0.75 + size.z * fit * 0.5)
		label.rotation.x = -0.9
		label.modulate = Color(1, 1, 0.7)
		add_child(label)
	var cam := Camera3D.new()
	var width := COLS * CELL
	var depth := rows * CELL * 1.25
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = maxf(depth * 0.95, width * 0.6)
	cam.position = Vector3(width * 0.5 - CELL * 0.5, 10.0, depth * 0.5 + 9.0)
	cam.rotation.x = -0.82
	add_child(cam)
	cam.current = true
	for i in 12:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://tests/shots"))
	get_viewport().get_texture().get_image().save_png("res://tests/shots/%s.png" % out)
	print("saved ", out)
	get_tree().quit()


func _marker(pos: Vector3, color: Color) -> void:
	var mi := MeshInstance3D.new()
	var m := BoxMesh.new()
	m.size = Vector3(0.12, 0.04, 0.12)
	mi.mesh = m
	mi.material_override = Mats.flat(color)
	mi.position = pos
	add_child(mi)
