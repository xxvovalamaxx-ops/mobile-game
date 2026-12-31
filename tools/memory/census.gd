extends Node
## Weighs the running game: every texture and every mesh that lies on the graphics card, who uses it, and how dense it is
## on the thing that wears it. tools/memory/census.py reads what this writes and makes the tables of docs/OPTIMIZE_MEMORY.md.
##
##   godot --rendering-method mobile --audio-driver Dummy res://tools/memory/census.tscn -- --skip-intro --out=DIR [--arrays]
##
## `--arrays` also writes corners, normals, UVs and indices of every mesh, for the texel density and for packing trials.
## rooms.json says for every half metre a player can stand on which rooms can be seen from there, every door open and every
## door shut (rooms.py). It needs the graphics card too: without one a swarm of leaves has no size.

var _textures := {}         # RID id -> row
var _materials := {}        # instance id -> row
var _meshes := {}           # instance id -> row
var _draws: Array[Dictionary] = []
var _out := ""
var _arrays := false
var _bin: FileAccess
var _rd: RenderingDevice
var _things := {}           # what can be drawn -> what the room culling knows of it


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			_out = a.trim_prefix("--out=")
	_arrays = OS.get_cmdline_user_args().has("--arrays")
	DirAccess.make_dir_recursive_absolute(_out)
	var began := Time.get_ticks_msec()
	var main: Node = load("res://scenes/main.tscn").instantiate()
	add_child(main)
	var built := Time.get_ticks_msec() - began
	for i in 100:
		await get_tree().process_frame
	_rd = RenderingServer.get_rendering_device()
	if _arrays:
		_bin = FileAccess.open(_out.path_join("arrays.bin"), FileAccess.WRITE)
	var level := {
		"textures": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED),
		"buffers": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED),
		"video": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED),
		"static": Performance.get_monitor(Performance.MEMORY_STATIC), "built_ms": built,
	}
	var cull := Game.building.get_node("PortalCull") as PortalCull
	cull._take_in()
	for t: PortalCull.Thing in cull._things + cull._movers:
		if is_instance_valid(t.g):
			_things[t.g] = t
	for n in get_tree().root.find_children("*", "", true, false):
		_node(n)
	if Game.building.baked != null:
		for p in Game.building.baked.get_property_list():
			var v: Variant = Game.building.baked.get(p.name)
			if v is Texture:
				_texture(v, "baked", p.name)
	_rooms(cull)
	var f := FileAccess.open(_out.path_join("census.json"), FileAccess.WRITE)
	f.store_string(JSON.stringify({"level": level, "textures": _textures.values(), "materials": _materials.values(), "meshes": _meshes.values(), "draws": _draws}))
	f.close()
	print("CENSUS %s: %d textures, %d materials, %d meshes, %d draws" % [level, _textures.size(), _materials.size(), _meshes.size(), _draws.size()])
	get_tree().quit()
	OS.kill(OS.get_process_id())


func _node(n: Node) -> void:
	if n is GeometryInstance3D:
		_geometry(n)
	for p in n.get_property_list():
		if p.type != TYPE_OBJECT or p.usage & PROPERTY_USAGE_STORAGE == 0 and p.name != "material_override":
			continue
		var v: Variant = n.get(p.name)
		if v is Texture:
			_texture(v, "node", n.get_class() + "." + p.name)
		elif v is Material and not n is GeometryInstance3D:
			_material(v)
		elif v is Environment and v.sky != null and v.sky.sky_material != null:
			_material(v.sky.sky_material)


func _geometry(g: GeometryInstance3D) -> void:
	var mesh: Mesh = null
	var spread := g.global_basis.get_scale().abs()
	var many := 1
	if g is MeshInstance3D:
		mesh = g.mesh
	elif g is MultiMeshInstance3D and g.multimesh != null:
		mesh = g.multimesh.mesh
		many = g.multimesh.instance_count
		if many > 0:
			var most := 0.0
			for i in range(0, many, maxi(many / 200, 1)):
				var s: Vector3 = (g.multimesh.get_instance_transform(i) if g.multimesh.transform_format == MultiMesh.TRANSFORM_3D else Transform3D()).basis.get_scale().abs()
				most = maxf(most, maxf(s.x, maxf(s.y, s.z)))
			spread *= most
	elif g is GPUParticles3D or g is CPUParticles3D:
		mesh = g.mesh if g is CPUParticles3D else g.draw_pass_1
		if g is GPUParticles3D and g.process_material != null:
			_material(g.process_material)
	if mesh == null:
		return
	_mesh(mesh)
	var box := g.global_transform * g.get_aabb()
	for s in mesh.get_surface_count():
		var m: Material = g.material_override
		if m == null and g is MeshInstance3D:
			m = g.get_active_material(s)
		if m == null:
			m = mesh.surface_get_material(s)
		var id := _material(m) if m != null else 0
		_draws.append({"path": str(g.get_path()), "mesh": mesh.get_instance_id(), "surface": s, "material": id, "many": many,
			"min": [box.position.x, box.position.y, box.position.z], "max": [box.end.x, box.end.y, box.end.z],
			"scale": maxf(spread.x, maxf(spread.y, spread.z)), "least": minf(spread.x, minf(spread.y, spread.z)), "visible": g.is_visible_in_tree(), "cells": Array((_things[g] as PortalCull.Thing).cells) if _things.has(g) else null, "moves": not _things.has(g) or (_things[g] as PortalCull.Thing).moves,
			"layers": g.layers, "shadow": g.cast_shadow,
			"begin": g.visibility_range_begin, "end": g.visibility_range_end})
		if g.material_overlay != null:
			_material(g.material_overlay)


func _material(m: Material) -> int:
	var id := m.get_instance_id()
	if _materials.has(id):
		return id
	var row := {"id": id, "kind": m.get_class(), "path": m.resource_path, "name": m.resource_name, "shader": "", "textures": {}, "values": {}}
	_materials[id] = row
	if m is ShaderMaterial and m.shader != null:
		row.shader = m.shader.resource_path
		for u: Dictionary in m.shader.get_shader_uniform_list():
			var v: Variant = m.get_shader_parameter(u.name)
			if v is Texture:
				row.textures[u.name] = _texture(v, str(row.shader).get_file(), u.name)
			elif v is Array:
				for t: Variant in v:
					if t is Texture:
						_texture(t, str(row.shader).get_file(), u.name)
			elif v is float or v is int:
				row.values[u.name] = v
	else:
		for p in m.get_property_list():
			if p.type == TYPE_OBJECT:
				var v: Variant = m.get(p.name)
				if v is Texture:
					row.textures[p.name] = _texture(v, m.get_class(), p.name)
	if m.next_pass != null:
		_material(m.next_pass)
	return id


func _texture(t: Texture, by: String, as_what: String) -> int:
	var rid := t.get_rid()
	var id := rid.get_id()
	if not _textures.has(id):
		var row := {"id": id, "path": t.resource_path, "class": t.get_class(), "width": 0, "height": 0, "depth": 1, "layers": 1, "mips": 1, "format": -1, "by": {}, "object": t.get_instance_id()}
		var real := RenderingServer.texture_get_rd_texture(rid)
		if real.is_valid():
			var f := _rd.texture_get_format(real)
			row.merge({"width": f.width, "height": f.height, "depth": f.depth, "layers": f.array_layers, "mips": f.mipmaps, "format": f.format}, true)
		_textures[id] = row
	var key := by + ":" + as_what
	_textures[id].by[key] = int(_textures[id].by.get(key, 0)) + 1
	return id


func _mesh(mesh: Mesh) -> void:
	var id := mesh.get_instance_id()
	if _meshes.has(id):
		return
	var row := {"id": id, "path": mesh.resource_path, "name": mesh.resource_name, "kind": mesh.get_class(), "surfaces": []}
	_meshes[id] = row
	for s in mesh.get_surface_count():
		var raw := RenderingServer.mesh_get_surface(mesh.get_rid(), s)
		var lods := 0
		for lod: Dictionary in raw.get("lods", []):
			lods += (lod.index_data as PackedByteArray).size()
		var one := {"format": raw.format, "corners": raw.vertex_count, "indices": raw.get("index_count", 0),
			"vertex": (raw.vertex_data as PackedByteArray).size(), "attribute": (raw.get("attribute_data", PackedByteArray()) as PackedByteArray).size(),
			"skin": (raw.get("skin_data", PackedByteArray()) as PackedByteArray).size(), "index": (raw.get("index_data", PackedByteArray()) as PackedByteArray).size(), "lods": lods,
			"hash": hash([raw.vertex_data, raw.get("attribute_data", PackedByteArray()), raw.get("index_data", PackedByteArray())]), "shadow": 0}
		if mesh is ArrayMesh and mesh.shadow_mesh != null and s < mesh.shadow_mesh.get_surface_count():
			var dark := RenderingServer.mesh_get_surface(mesh.shadow_mesh.get_rid(), s)
			one.shadow = (dark.vertex_data as PackedByteArray).size() + (dark.get("index_data", PackedByteArray()) as PackedByteArray).size()
			for lod: Dictionary in dark.get("lods", []):
				one.shadow += (lod.index_data as PackedByteArray).size()
		if _arrays and mesh is ArrayMesh:
			var a: Array = mesh.surface_get_arrays(s)
			one.at = _bin.get_position()
			one.parts = []
			for i in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TANGENT, Mesh.ARRAY_COLOR, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_TEX_UV2, Mesh.ARRAY_INDEX]:
				var bytes := PackedByteArray()
				if a[i] != null:
					bytes = a[i].to_byte_array()
				one.parts.append(bytes.size())
				_bin.store_buffer(bytes)
		row.surfaces.append(one)


func _rooms(cull: PortalCull) -> void:
	var names: Array = PortalCull.CELLS.keys()
	var data := {"cells": names, "eyes": []}
	var doors := Game.building.doors
	for c in names.size():
		for box: AABB in PortalCull.CELLS[names[c]]:
			var b := box
			if names[c] == &"outside":
				b = AABB(Vector3(-2.0, -0.5, 14.1), Vector3(14.0, 6.0, 8.0))
			var floor_y := 0.0 if b.position.y < 1.0 else Building.UP
			var x := b.position.x + 0.2
			while x < b.end.x:
				var z := b.position.z + 0.2
				while z < b.end.z:
					var row := {"at": [x, floor_y, z], "cell": c}
					for open in 2:
						for id: StringName in doors:
							doors[id].value = 1.5 if open == 1 else 0.0
						var bits := 0
						for high: float in [0.9, 1.65]:
							cull.look(Vector3(x, floor_y + high, z))
							for i in names.size():
								if cull._state[i] > 0:
									bits |= 1 << i
						row["open" if open == 1 else "shut"] = bits
					data.eyes.append(row)
					z += 0.5
				x += 0.5
	var f := FileAccess.open(_out.path_join("rooms.json"), FileAccess.WRITE)
	f.store_string(JSON.stringify(data))
	f.close()
