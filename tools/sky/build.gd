extends SceneTree
## Packs what tools/sky/*.py worked out into the one file the game loads.
##   godot --headless --path . -s res://tools/sky/build.gd -- DIR      (DIR holds air.bin, stars.bin, milky.bin, moon.bin, clouds.bin)


func _init() -> void:
	var dir := OS.get_cmdline_user_args()[0]
	var out := Resource.new()
	var f := FileAccess.open(dir + "/air.bin", FileAccess.READ)
	var suns := f.get_32()
	var round := f.get_32()
	var high := f.get_32()
	var beams := f.get_32()
	out.set_meta(&"suns", f.get_buffer(suns * 4).to_float32_array())
	out.set_meta(&"power", f.get_buffer(suns * 4).to_float32_array())
	out.set_meta(&"sides", f.get_buffer(suns * 168).to_float32_array())
	out.set_meta(&"beam", f.get_buffer(beams * 36).to_float32_array())
	out.set_meta(&"space", f.get_buffer(12).to_float32_array())
	out.set_meta(&"ring", f.get_buffer(suns * 12).to_float32_array())
	out.set_meta(&"round", round)
	out.set_meta(&"high", high)
	out.set_meta(&"sky", f.get_buffer(suns * 2 * round * high * 4))
	for name: String in ["stars", "milky", "moon", "clouds"]:
		if FileAccess.file_exists(dir + "/" + name + ".bin"):
			var g := FileAccess.open(dir + "/" + name + ".bin", FileAccess.READ)
			out.set_meta(StringName(name + "_size"), Vector2i(g.get_32(), g.get_32()))
			out.set_meta(StringName(name), g.get_buffer(g.get_length() - 8))
	DirAccess.make_dir_recursive_absolute("res://assets/baked/sky")
	var err := ResourceSaver.save(out, "res://assets/baked/sky/air.res", ResourceSaver.FLAG_COMPRESS)
	print("air.res ", error_string(err), " ", FileAccess.get_file_as_bytes("res://assets/baked/sky/air.res").size(), " bytes")
	quit()
