extends SceneTree
## The error of every picture in every format a graphics chip can read, against the file the artist saved: squeezed, unpacked
## again and compared dot by dot, by the engine's own encoders. Writes errors_N.json; tools/memory/errors.py makes the table.
##
##   godot --headless --script res://tools/memory/errors.gd -- --in=DIR --part=0 --of=4
## DIR has census.json. Normal maps are compared by their first two channels, as the shaders read them.

const TRIALS := [
	["BC1/3/5", Image.COMPRESS_S3TC, 0], ["BC7", Image.COMPRESS_BPTC, 0], ["ETC2", Image.COMPRESS_ETC2, 0],
	["ASTC 4x4", Image.COMPRESS_ASTC, Image.ASTC_FORMAT_4x4], ["ASTC 8x8", Image.COMPRESS_ASTC, Image.ASTC_FORMAT_8x8]]


func _init() -> void:
	var dir := ""
	var part := 0
	var of := 1
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--in="):
			dir = a.trim_prefix("--in=")
		elif a.begins_with("--part="):
			part = int(a.trim_prefix("--part="))
		elif a.begins_with("--of="):
			of = int(a.trim_prefix("--of="))
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir.path_join("census.json")))
	var paths: Array[String] = []
	for t: Dictionary in data.textures:
		if FileAccess.file_exists(t.path) and not paths.has(t.path):
			paths.append(t.path)
	paths.sort()
	var jobs: Array[String] = []
	for i in paths.size():
		if i % of == part:
			jobs.append(paths[i])
	var rows := []
	rows.resize(jobs.size())
	var group := WorkerThreadPool.add_group_task(func(i: int) -> void: rows[i] = _one(jobs[i]), jobs.size(), 6)
	WorkerThreadPool.wait_for_group_task_completion(group)
	var f := FileAccess.open(dir.path_join("errors_%d.json" % part), FileAccess.WRITE)
	f.store_string(JSON.stringify(rows))
	f.close()
	print("ERRORS %d pictures" % rows.size())
	quit()


func _one(path: String) -> Dictionary:
	var real := Image.load_from_file(ProjectSettings.globalize_path(path))
	if real == null:
		return {"path": path}
	var alpha := real.detect_alpha() != Image.ALPHA_NONE
	real.convert(Image.FORMAT_RGBA8 if alpha else Image.FORMAT_RGB8)
	var config := ConfigFile.new()
	config.load(path + ".import")
	var normal := int(config.get_value("params", "compress/normal_map", 0)) == 1
	# The importer brings the sides to a multiple of four.
	real = real.get_region(Rect2i(0, 0, real.get_width() / 8 * 8, real.get_height() / 8 * 8))
	var row := {"path": path, "width": real.get_width(), "height": real.get_height(), "alpha": alpha, "normal": normal, "trials": {}}
	var want := real.duplicate() as Image
	if normal:
		want.convert(Image.FORMAT_RG8)
		want.convert(Image.FORMAT_RGB8)
	for t: Array in TRIALS:
		var tried := real.duplicate() as Image
		if tried.compress(t[1], Image.COMPRESS_SOURCE_NORMAL if normal else Image.COMPRESS_SOURCE_GENERIC, t[2]) != OK:
			continue
		var kind := tried.get_format()
		var bytes := tried.get_data_size()
		if tried.decompress() != OK:
			continue
		if normal:
			if kind == Image.FORMAT_ETC2_RA_AS_RG or kind == Image.FORMAT_DXT5_RA_AS_RG:
				tried.convert_ra_rgba8_to_rg()
			tried.convert(Image.FORMAT_RG8)
		tried.convert(want.get_format())
		var m := want.compute_image_metrics(tried, false)
		row.trials[t[0]] = {"format": kind, "bytes": bytes, "rms": m.root_mean_squared, "psnr": m.peak_snr, "max": m.max, "mean": m.mean}
	return row
