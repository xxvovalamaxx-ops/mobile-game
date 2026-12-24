extends SceneTree
## Writes formats.json: the engine's own numbers for picture formats on the graphics card, with their bits per texel.
## Run once per engine version:  godot --headless --script res://tools/memory/formats.gd


func _init() -> void:
	var out := {}
	for n in ClassDB.class_get_enum_constants("RenderingDevice", "DataFormat", true):
		var bits := 0
		var name := String(n).trim_prefix("DATA_FORMAT_")
		if name.begins_with("BC1_") or name.begins_with("BC4") or name.begins_with("ETC2_R8G8B8_") or name.begins_with("ETC2_R8G8B8A1") or name.begins_with("EAC_R11_"):
			bits = 4
		elif name.begins_with("BC") or name.begins_with("ETC2") or name.begins_with("EAC"):
			bits = 8
		elif name.begins_with("ASTC"):
			var block := name.get_slice("_", 1).split("x")
			bits = roundi(128.0 / (int(block[0]) * int(block[1])))
		else:
			var r := RegEx.create_from_string("[RGBADSX](\\d+)")
			for m in r.search_all(name.get_slice("_", 0)):
				bits += int(m.get_string(1))
			for m in RegEx.create_from_string("^D\\d+_[A-Z]+_S(\\d+)").search_all(name):
				bits += int(m.get_string(1))
			if name.begins_with("E5"):
				bits = 32
		out[ClassDB.class_get_integer_constant("RenderingDevice", n)] = [name, bits]
	var f := FileAccess.open("res://tools/memory/formats.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(out))
	f.close()
	quit()
