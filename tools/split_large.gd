@tool
extends EditorScenePostImport
## A mesh as wide as the yard is always near you somewhere, so the engine always draws all of it at
## full detail. This cuts such meshes into squares of a few metres when they are imported, each with
## its own simpler versions; their shared edges are kept, so no crack opens between two of them.
## Set as the import script of assets/models/own/front/stone.glb.

const CELL := 3.0
const LARGE := 8000        # triangles


func _post_import(scene: Node) -> Object:
	for n in scene.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		var tris := 0
		for s in mi.mesh.get_surface_count():
			tris += (mi.mesh as ArrayMesh).surface_get_array_index_len(s) / 3
		var size := mi.mesh.get_aabb().size
		if tris < LARGE or maxf(size.x, size.z) < CELL * 2.0:
			continue
		var pieces := {}         # square -> ImporterMesh
		for s in mi.mesh.get_surface_count():
			_cut(mi.mesh, s, pieces)
		var count := 0
		for square: Vector2i in pieces:
			var made := pieces[square] as ImporterMesh
			made.generate_lods(25.0, 60.0, [])
			var piece := MeshInstance3D.new()
			piece.name = "%s_part%d" % [mi.name, count]
			piece.mesh = made.get_mesh()
			piece.transform = mi.transform
			mi.get_parent().add_child(piece)
			piece.owner = scene
			count += 1
		print("split_large: %s, %d triangles, into %d" % [mi.name, tris, count])
		mi.get_parent().remove_child(mi)
		mi.free()
	return scene


func _cut(mesh: ArrayMesh, surface: int, pieces: Dictionary) -> void:
	var arrays := mesh.surface_get_arrays(surface)
	var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var squares := {}
	for t in index.size() / 3:
		var mid := (verts[index[t * 3]] + verts[index[t * 3 + 1]] + verts[index[t * 3 + 2]]) / 3.0
		var square := Vector2i(floori(mid.x / CELL), floori(mid.z / CELL))
		if not squares.has(square):
			squares[square] = PackedInt32Array()
		squares[square].append_array(index.slice(t * 3, t * 3 + 3))
	for square: Vector2i in squares:
		var old: PackedInt32Array = squares[square]
		var place := {}
		var kept := PackedInt32Array()
		var fresh := PackedInt32Array()
		for v in old:
			if not place.has(v):
				place[v] = kept.size()
				kept.append(v)
			fresh.append(place[v])
		var out := []
		out.resize(Mesh.ARRAY_MAX)
		for kind in Mesh.ARRAY_MAX:
			var from: Variant = arrays[kind]
			if from == null or kind == Mesh.ARRAY_INDEX:
				continue
			var each: int = from.size() / verts.size()
			var to: Variant = from.duplicate()
			to.resize(kept.size() * each)
			for i in kept.size():
				for k in each:
					to[i * each + k] = from[kept[i] * each + k]
			out[kind] = to
		out[Mesh.ARRAY_INDEX] = fresh
		if not pieces.has(square):
			pieces[square] = ImporterMesh.new()
		(pieces[square] as ImporterMesh).add_surface(Mesh.PRIMITIVE_TRIANGLES, out, [], {}, mesh.surface_get_material(surface), mesh.surface_get_name(surface), Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
