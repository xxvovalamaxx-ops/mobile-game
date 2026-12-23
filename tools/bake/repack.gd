extends SceneTree
## Last step of the light bake: the same light and the same baked meshes, in the formats a phone's graphics chip reads
## directly. Run it after every bake (run.py --step finish does); what is packed already is left alone.
##
##   godot --headless --script res://tools/bake/repack.gd
##
## Daylight goes from half floats to RGB9E5 (half the size), the lean and the years to ASTC 4x4 (a quarter). Light through
## the front door moves from the daylight's fourth channel to the lean's, as a square root, for fine steps in the dark.
## The empty foot of the maps is cut off; shell_uv() in shell_light.gdshaderinc makes up for that. A PC has no ASTC
## and unpacks those two when it loads them, so it shows the same picture but saves less memory.

const LIGHT := "res://assets/baked/clinic_light.res"
const HERO := "res://assets/baked/hero/"
const DOOR_PEAK := 1.25        # shell_light.gdshaderinc has it too
const PackMeshes := preload("res://tools/pack_meshes.gd")


func _init() -> void:
	var fault := _light()
	var before := 0
	var after := 0
	var count := 0
	for file in DirAccess.get_files_at(HERO):
		var mesh := load(HERO + file) as ArrayMesh
		if mesh == null:
			continue
		var small := PackMeshes.packed(mesh)
		if small == mesh:
			continue
		before += FileAccess.get_file_as_bytes(HERO + file).size()
		fault = maxi(fault, ResourceSaver.save(small, HERO + file, ResourceSaver.FLAG_COMPRESS))
		after += FileAccess.get_file_as_bytes(HERO + file).size()
		count += 1
	print("repack: %d baked meshes, %.1f to %.1f MB" % [count, before / 1e6, after / 1e6])
	quit(fault)


func _light() -> int:
	var b := load(LIGHT) as BakedLight
	var day := b.atlas.get_image()
	if day.get_format() != Image.FORMAT_RGBAH:
		print("repack: the light is packed already")
		return OK
	var before := FileAccess.get_file_as_bytes(LIGHT).size()
	# Faces are laid out from the top down: below the last one there is nothing.
	var foot := 0
	for c in b.charts:
		if c.z > 0.0:
			foot = maxi(foot, int(c.y + c.w) + 2)
	var part := Rect2i(0, 0, day.get_width(), mini(ceili(foot / 4.0) * 4, day.get_height()))
	day = day.get_region(part)
	var lean := b.lean.get_image().get_region(part)
	lean.convert(Image.FORMAT_RGBA8)
	var floats := day.duplicate() as Image
	floats.convert(Image.FORMAT_RGBAF)
	var light := floats.get_data().to_float32_array()
	var side := lean.get_data()
	var top := 0.0
	for i in range(3, light.size(), 4):
		top = maxf(top, light[i])
		side[i] = roundi(sqrt(clampf(light[i] / DOOR_PEAK, 0.0, 1.0)) * 255.0)
	if top > DOOR_PEAK:
		push_error("repack: light through the front door reaches %.2f; raise DOOR_PEAK here and in shell_light.gdshaderinc" % top)
		return FAILED
	lean = Image.create_from_data(part.size.x, part.size.y, false, Image.FORMAT_RGBA8, side)
	var age := b.age.get_image().get_region(part)
	day.convert(Image.FORMAT_RGBE9995)
	for img: Image in [lean, age]:
		if img.compress(Image.COMPRESS_ASTC, Image.COMPRESS_SOURCE_GENERIC, Image.ASTC_FORMAT_4x4) != OK:
			return FAILED
	b.atlas = ImageTexture.create_from_image(day)
	b.lean = ImageTexture.create_from_image(lean)
	b.age = ImageTexture.create_from_image(age)
	var err := ResourceSaver.save(b, LIGHT, ResourceSaver.FLAG_COMPRESS)
	print("repack: light %s, %.1f to %.1f MB; on the graphics chip %.1f MB" % [part.size, before / 1e6,
		FileAccess.get_file_as_bytes(LIGHT).size() / 1e6, (day.get_data_size() + lean.get_data_size() + age.get_data_size()) / 1048576.0])
	return err
