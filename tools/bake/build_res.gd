extends SceneTree
## Step 5 of the light bake: wrap what pack.py and age.py wrote into the resource the game loads.
##
##   godot --headless --script res://tools/bake/build_res.gd -- --in=DIR


func _init() -> void:
	var dir := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--in="):
			dir = a.trim_prefix("--in=")
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir.path_join("pack.json")))
	var size := int(info.atlas)
	var b: Resource = load("res://src/world/baked_light.gd").new()
	b.layout = int(info.layout)
	b.atlas = ImageTexture.create_from_image(Image.create_from_data(size, size, false, Image.FORMAT_RGBAH, _raw(dir, "atlas.rgbah")))
	b.lean = ImageTexture.create_from_image(Image.create_from_data(size, size, false, Image.FORMAT_RGB8, _raw(dir, "lean.rgb8")))
	b.age = ImageTexture.create_from_image(Image.create_from_data(size, size, false, Image.FORMAT_RGBA8, _raw(dir, "age.rgba8")))
	var charts := PackedVector4Array()
	for c: Array in info.charts:
		charts.append(Vector4(c[0], c[1], c[2], c[3]))
	b.charts = charts
	b.zones = PackedStringArray(info.zones)
	var grid: Dictionary = info.grid
	b.air_cells = Vector3i(int(grid.cells[0]), int(grid.cells[1]), int(grid.cells[2]))
	b.air_origin = Vector3(grid.origin[0], grid.origin[1], grid.origin[2])
	b.air_size = Vector3(b.air_cells) * float(grid.cell)
	b.air_data = _raw(dir, "air.rgbah")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://assets/baked"))
	var err := ResourceSaver.save(b, "res://assets/baked/clinic_light.res", ResourceSaver.FLAG_COMPRESS)
	print("clinic_light.res: ", error_string(err), ", ", FileAccess.get_file_as_bytes("res://assets/baked/clinic_light.res").size() / 1024, " KB")
	quit(err)


func _raw(dir: String, file: String) -> PackedByteArray:
	return FileAccess.get_file_as_bytes(dir.path_join(file))
