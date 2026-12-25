class_name Hero
extends RefCounted
## Rooms built as real geometry (Blender, tools/models/) instead of flat boxes:
## plaster with thickness, tiles that sit crooked, edges that catch the torch.
##
## The boxes stay underneath for collisions, sound and navigation. A hero mesh
## that stands in for a flat face borrows that face's patch of the lightmap: its
## second UV is its own position pressed flat onto the face. That is worked out
## once, by the light bake, and kept in assets/baked/hero/.

const DIR := "res://assets/models/own/%s/%s.glb"
const LIT := "res://assets/baked/hero/%s.res"


## Put a model into the building. `mats` maps the material names used in Blender
## to materials. `replaces` lists what flat faces of `room` it stands in for:
## &"wall", &"floor", &"ceiling". Leave it empty for things that merely stand there.
static func place(b: Building, set_name: String, file: String, mats: Dictionary, room: StringName = &"corridor", replaces: Array[StringName] = []) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	var scene := load(DIR % [set_name, file]) as PackedScene
	if scene == null:
		push_warning("Missing hero model: %s/%s" % [set_name, file])
		return out
	var root := scene.instantiate() as Node3D
	# One holder per model: two makers may both call a piece "n6_far", and a clash renames it.
	var holder := Node3D.new()
	holder.name = "%s_%s" % [set_name, file]
	b._zone = room
	b._put(holder)
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var from := n as MeshInstance3D
		var xf := from.transform
		var up := from.get_parent()
		while up != null and up != root:
			xf = (up as Node3D).transform * xf
			up = up.get_parent()
		var mi := MeshInstance3D.new()
		mi.name = String(from.name)
		mi.mesh = from.mesh
		mi.transform = xf
		for s in mi.mesh.get_surface_count():
			var own := mi.mesh.surface_get_material(s)
			var key := own.resource_name if own != null else ""
			if mats.has(key):
				mi.set_surface_override_material(s, mats[key])
			elif mats.has(""):
				mi.set_surface_override_material(s, mats[""])
		if not replaces.is_empty():
			mi.set_meta(&"hero", "%s_%s_%s" % [set_name, file, mi.name])
			mi.set_meta(&"hero_room", room)
			b.hero_meshes.append(mi)
		holder.add_child(mi)
		out.append(mi)
	root.free()
	for kind in replaces:
		b.hero_kinds.append([room, kind])
	return out


static func kind_of(normal: Vector3) -> StringName:
	return &"floor" if normal.y > 0.5 else (&"ceiling" if normal.y < -0.5 else &"wall")


## Swap in the copies that know their place in the lightmap.
static func light(b: Building) -> void:
	for mi in b.hero_meshes:
		var path := LIT % mi.get_meta(&"hero")
		var lit := ResourceLoader.exists(path)
		if lit:
			mi.mesh = load(path)
		mi.set_instance_shader_parameter(&"lightmapped", 1.0 if lit else 0.0)


## A copy of a hero mesh with its second UV filled in from the flat faces it covers.
## Append copies of these corners to every list a mesh keeps per corner.
static func _with_copies(arrays: Array, of: PackedInt32Array) -> void:
	var before: int = (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	for kind in Mesh.ARRAY_MAX:
		if kind == Mesh.ARRAY_INDEX or kind == Mesh.ARRAY_TEX_UV2 or arrays[kind] == null:
			continue
		var list: Variant = arrays[kind]
		var each: int = list.size() / before
		for v in of:
			for i in each:
				list.append(list[v * each + i])
		arrays[kind] = list


static func with_light_uv(b: Building, mi: MeshInstance3D, faces: Array[Dictionary], charts: Array, zones: PackedStringArray, atlas: float) -> ArrayMesh:
	var zone := String(b.zone_of(mi.get_meta(&"hero_room")))
	var near: Array = []
	for i in faces.size():
		if zones[i] == zone and int(charts[i][1]) > 0:
			near.append([faces[i], charts[i]])
	var out := ImporterMesh.new()      # it can work out simpler versions for a distance; ArrayMesh drops them
	var xf := mi.global_transform
	for s in mi.mesh.get_surface_count():
		var arrays := mi.mesh.surface_get_arrays(s)
		var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		var uv2 := PackedVector2Array()
		uv2.resize(verts.size())
		var owner := PackedInt32Array()      # the face a corner was given to, or -1
		owner.resize(verts.size())
		owner.fill(-1)
		var twins := {}                      # [corner, face] -> its copy: a corner two walls share needs a place in each one's patch
		var more := PackedInt32Array()       # what each added corner is a copy of
		# Whole triangles choose one face, so none is stretched between two patches.
		var order := range(index.size() / 3)
		for t: int in order:
			var ids := [index[t * 3], index[t * 3 + 1], index[t * 3 + 2]]
			var p := [xf * verts[ids[0]], xf * verts[ids[1]], xf * verts[ids[2]]]
			var mid: Vector3 = (p[0] + p[1] + p[2]) / 3.0
			var n := -((p[1] - p[0]) as Vector3).cross(p[2] - p[0]).normalized()
			var best := INF
			var pick: Array = near[0]
			for entry: Array in near:
				var f: Dictionary = entry[0]
				var a := clampf((mid - f.corner).dot(f.u) / (f.u as Vector3).length_squared(), 0.0, 1.0)
				var c := clampf((mid - f.corner).dot(f.v) / (f.v as Vector3).length_squared(), 0.0, 1.0)
				var gap := mid.distance_to(f.corner + f.u * a + f.v * c) + (1.0 - n.dot(f.normal)) * 0.03
				if gap < best:
					best = gap
					pick = entry
			var mine: int = near.find(pick)
			for k in 3:
				if owner[ids[k]] != -1 and owner[ids[k]] != mine:
					var twin := [ids[k], mine]
					if not twins.has(twin):
						twins[twin] = verts.size() + more.size()
						more.append(ids[k])
						owner.append(-1)
						uv2.append(Vector2.ZERO)
					ids[k] = twins[twin]
					index[t * 3 + k] = ids[k]
				if owner[ids[k]] == -1:
					owner[ids[k]] = mine
					var f: Dictionary = pick[0]
					var ch: Array = pick[1]
					var a := clampf(((p[k] as Vector3) - f.corner).dot(f.u) / (f.u as Vector3).length_squared(), 0.0, 1.0)
					var c := clampf(((p[k] as Vector3) - f.corner).dot(f.v) / (f.v as Vector3).length_squared(), 0.0, 1.0)
					uv2[ids[k]] = (Vector2(float(ch[3]) + 0.5 + a * (float(ch[1]) - 1.0), float(ch[4]) + 0.5 + c * (float(ch[2]) - 1.0))) / atlas
		_with_copies(arrays, more)
		arrays[Mesh.ARRAY_INDEX] = index
		arrays[Mesh.ARRAY_TEX_UV2] = uv2
		out.add_surface(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, null, mi.mesh.surface_get_name(s) if mi.mesh is ArrayMesh else "")
	out.generate_lods(25.0, 60.0, [])
	return out.get_mesh()
