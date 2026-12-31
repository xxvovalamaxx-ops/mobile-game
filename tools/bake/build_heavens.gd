extends SceneTree
## Wraps what heavens_pack.py wrote into the resource the game loads (src/world/heavens_light.gd).
##
##   godot --headless --script res://tools/bake/build_heavens.gd -- --in=DIR


func _init() -> void:
	var dir := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--in="):
			dir = a.trim_prefix("--in=").path_join("heavens")
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir.path_join("heavens.json")))
	var b: Resource = load("res://src/world/heavens_light.gd").new()
	b.layout = int(info.layout)
	b.size = int(info.size)
	b.cells = Vector3i(int(info.cells[0]), int(info.cells[1]), int(info.cells[2]))
	b.origin = Vector4(info.origin[0], info.origin[1], info.origin[2], info.cell)
	var ways := PackedVector3Array()
	for d: Array in info.directions:
		ways.append(Vector3(d[0], d[1], d[2]))
	b.ways = ways
	b.walls = FileAccess.get_file_as_bytes(dir.path_join("walls.bin"))
	b.spots = FileAccess.get_file_as_bytes(dir.path_join("spots.bin"))
	b.air = FileAccess.get_file_as_bytes(dir.path_join("air.bin"))
	b.seen = FileAccess.get_file_as_bytes(dir.path_join("seen.bin")).to_float32_array()
	var to := "res://assets/baked/heavens_light.res"
	var err := ResourceSaver.save(b, to, ResourceSaver.FLAG_COMPRESS)
	print("heavens_light.res: ", error_string(err), ", ", FileAccess.get_file_as_bytes(to).size() / 1024, " KB")
	quit(err)
