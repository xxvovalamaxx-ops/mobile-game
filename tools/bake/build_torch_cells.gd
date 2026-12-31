extends SceneTree
## Packs what torch_cells.py worked out for the game.   godot --headless -s tools/bake/build_torch_cells.gd -- --in=SCENE_DIR


func _init() -> void:
	var dir := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--in="):
			dir = a.trim_prefix("--in=")
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir.path_join("scene.json")))
	var n: Array = info.grid.cells
	var out := TorchCells.new()
	out.layout = int(info.layout)
	out.cells = Vector3i(n[0], n[1], n[2])
	out.origin = Vector3(info.grid.origin[0], info.grid.origin[1], info.grid.origin[2])
	out.size = info.grid.cell
	out.air = FileAccess.get_file_as_bytes(dir.path_join("cells.rgba8"))
	out.tints = FileAccess.get_file_as_bytes(dir.path_join("tints.rgb8"))
	print("torch cells: ", error_string(ResourceSaver.save(out, TorchCells.PATH, ResourceSaver.FLAG_COMPRESS)), ", ", FileAccess.get_file_as_bytes(TorchCells.PATH).size() / 1024, " KB")
	quit()
