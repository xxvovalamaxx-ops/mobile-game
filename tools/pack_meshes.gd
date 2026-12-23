@tool
extends EditorScenePostImport
## Godot leaves some imported surfaces at full precision (32 bits a coordinate). This stores them the way it stores
## the rest: positions in 16 bits across the mesh's own box (a quarter of a millimetre on a mesh 16 m long), half the
## memory. Nothing else changes: same vertices, same order, same simpler versions for a distance.
## Set as the import script of the models that need it; tools/bake/repack.gd does the same to the baked copies.


func _post_import(scene: Node) -> Object:
	var done := {}
	for n in scene.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		var mesh := mi.mesh as ArrayMesh
		if mesh == null:
			continue
		if not done.has(mesh):
			done[mesh] = packed(mesh)
		mi.mesh = done[mesh]
	return scene


## The same mesh with every surface compressed, or the mesh itself if there is nothing to gain.
static func packed(mesh: ArrayMesh) -> ArrayMesh:
	if mesh.get_blend_shape_count() > 0:
		return mesh
	var plain := false
	for s in mesh.get_surface_count():
		plain = plain or _can(mesh, s)
	if not plain:
		return mesh
	var out := ArrayMesh.new()
	out.resource_name = mesh.resource_name
	out.lightmap_size_hint = mesh.lightmap_size_hint
	for s in mesh.get_surface_count():
		var format := mesh.surface_get_format(s) | (Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES if _can(mesh, s) else 0)
		# Only the flags: which arrays there are is read from the arrays themselves.
		var flags := format & ~((1 << Mesh.ARRAY_COMPRESS_FLAGS_BASE) - 1)
		var raw := RenderingServer.mesh_get_surface(mesh.get_rid(), s)
		var wide: bool = int(raw.vertex_count) > 65535
		var lods := {}
		for lod: Dictionary in raw.get("lods", []):
			lods[float(lod.edge_length)] = _index(lod.index_data, wide)
		out.add_surface_from_arrays(mesh.surface_get_primitive_type(s), mesh.surface_get_arrays(s), [], lods, flags)
		out.surface_set_name(s, mesh.surface_get_name(s))
		out.surface_set_material(s, mesh.surface_get_material(s))
	out.shadow_mesh = mesh.shadow_mesh
	out.custom_aabb = mesh.custom_aabb
	return out


## Compression needs normals and tangents, and is left alone for anything with bones.
static func _can(mesh: ArrayMesh, s: int) -> bool:
	var format := mesh.surface_get_format(s)
	var needs := Mesh.ARRAY_FORMAT_VERTEX | Mesh.ARRAY_FORMAT_NORMAL | Mesh.ARRAY_FORMAT_TANGENT
	return format & Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES == 0 and format & needs == needs and format & Mesh.ARRAY_FORMAT_BONES == 0


static func _index(bytes: PackedByteArray, wide: bool) -> PackedInt32Array:
	if wide:
		return bytes.to_int32_array()
	var out := PackedInt32Array()
	out.resize(bytes.size() / 2)
	for i in out.size():
		out[i] = bytes.decode_u16(i * 2)
	return out
