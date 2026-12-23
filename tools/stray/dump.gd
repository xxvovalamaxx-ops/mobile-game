extends SceneTree
## Step 1 of 2: writes every detail level of every heavy mesh to a file, for stray.py to measure.
##   godot --headless --path . --script res://tools/stray/dump.gd -- OUT.bin
##   blender -b --factory-startup -P tools/stray/stray.py -- OUT.bin assets/models/own/strays.json
## Run both again whenever a model or the light bake changes; a mesh the table does not know is
## judged by the importer's own figures, which only costs triangles.

const Strays := preload("res://src/world/strays.gd")
const LEAST := 900          # triangles; below that there is little to win

var _done := {}


func _init() -> void:
	var out := FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE)
	for path in _files("res://assets"):
		if path.ends_with(".res") and path.contains("/baked/hero/"):
			_dump(out, load(path) as Mesh, path)
		elif path.ends_with(".glb") or path.ends_with(".gltf"):
			var scene := load(path) as PackedScene
			if scene == null:
				continue
			var root := scene.instantiate()
			for n in root.find_children("*", "MeshInstance3D", true, false):
				_dump(out, (n as MeshInstance3D).mesh, path + ":" + String(n.name))
			root.free()
	out.close()
	print("%d surfaces" % _done.size())
	quit()


func _files(dir: String) -> PackedStringArray:
	var out := PackedStringArray()
	for f in DirAccess.get_files_at(dir):
		out.append(dir + "/" + f)
	for d in DirAccess.get_directories_at(dir):
		out.append_array(_files(dir + "/" + d))
	return out


func _dump(out: FileAccess, mesh: Mesh, called: String) -> void:
	if not mesh is ArrayMesh:
		return
	for s in mesh.get_surface_count():
		if (mesh as ArrayMesh).surface_get_array_index_len(s) < LEAST * 3:
			continue
		var key := Strays.key_of(mesh, s)
		var levels: Array = RenderingServer.mesh_get_surface(mesh.get_rid(), s).get("lods", [])
		if _done.has(key) or levels.is_empty():
			continue
		_done[key] = true
		var arrays := mesh.surface_get_arrays(s)
		var verts := (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).to_byte_array()
		var wide := 2 if (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size() <= 65536 else 4
		var parts: Array[PackedByteArray] = [verts, (arrays[Mesh.ARRAY_INDEX] as PackedInt32Array).to_byte_array()]
		# What the shaders read off the corners: paint and dirt sit in the colours, joints and dents in the normals.
		for kind: int in [Mesh.ARRAY_NORMAL, Mesh.ARRAY_COLOR, Mesh.ARRAY_TEX_UV]:
			parts.append(arrays[kind].to_byte_array() if arrays[kind] != null else PackedByteArray())
		var says := []
		for level: Dictionary in levels:
			parts.append(level.index_data)
			says.append(level.edge_length)
		out.store_line(JSON.stringify({"key": key, "called": called, "says": says, "wide": wide, "bytes": parts.map(func(p: PackedByteArray) -> int: return p.size())}))
		for p in parts:
			out.store_buffer(p)
