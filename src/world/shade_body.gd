class_name ShadeBody
extends RefCounted
## What throws shadows in a room, as a few plain lumps nobody ever sees. The torch's shadow map holds
## no detail finer than a centimetre or two, yet it drew every door, stone and chair again, at full
## detail and one by one. This joins the coarse versions of all that stands still, room by room and a
## few metres at a time, and takes the shadow away from the things themselves.
##
## What moves (doors, loose things, the creature) and what has holes or sways (leaves, ferns) keeps its own.

const CELL := 4.0             # metres of room to one lump
const FINE := 0.022           # how far the coarse version may stray, in metres,
const ROUGH := 0.13           # and how far if it is still this heavy:
const HEAVY := 1600           # triangles
const LEAST := 0.10           # smaller than this it throws nothing you would miss

static var _coarse := {}      # [mesh, surface] -> [corners, triangles]
static var _solid := {}       # material -> does it hide all that is behind it, and stand still?


static func gather(b: Building) -> void:
	_coarse.clear()
	var lumps := {}
	for zone: StringName in b._zones:
		if zone == &"outside" or zone == &"far_window":      # the yard has no shadows but the torch's own few
			continue
		for n in (b._zones[zone] as Node3D).find_children("*", "MeshInstance3D", true, false):
			var g := n as MeshInstance3D
			if g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF or g.mesh == null or not g.visible or g.skin != null or _moves(g, b._zones[zone]):
				continue
			var plain := true
			for s in g.mesh.get_surface_count():
				plain = plain and _is_solid(g.get_active_material(s))
			if not plain:
				continue
			var box := g.global_transform * g.mesh.get_aabb()
			if box.get_longest_axis_size() >= LEAST:
				var mid := box.get_center()
				var key := [zone, floori(mid.x / CELL), floori(mid.y / Building.UP), floori(mid.z / CELL)]
				if not lumps.has(key):
					lumps[key] = [PackedVector3Array(), PackedInt32Array()]
				for s in g.mesh.get_surface_count():
					_add(lumps[key], g.mesh, s, g.global_transform)
			if g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
				g.visible = false
			g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.cull_mode = BaseMaterial3D.CULL_DISABLED
	for key: Array in lumps:
		if (lumps[key][1] as PackedInt32Array).is_empty():
			continue
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = lumps[key][0]
		arrays[Mesh.ARRAY_INDEX] = lumps[key][1]
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var mi := MeshInstance3D.new()
		mi.name = "shade_body"
		mi.mesh = mesh
		mi.material_override = paint
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		b._zone = key[0]
		b._put(mi)
	_coarse.clear()


static func _moves(g: Node, holder: Node) -> bool:
	var up := g.get_parent()
	while up != holder and up != null:
		if up is RigidBody3D or up is AnimatableBody3D:
			return true
		up = up.get_parent()
	return false


static func _is_solid(m: Material) -> bool:
	if not _solid.has(m):
		var ok := true
		if m is BaseMaterial3D:
			ok = (m as BaseMaterial3D).transparency == BaseMaterial3D.TRANSPARENCY_DISABLED
		elif m is ShaderMaterial and (m as ShaderMaterial).shader != null:
			var code := (m as ShaderMaterial).shader.code
			ok = not code.contains("ALPHA") and not code.contains("discard") and not code.contains("VERTEX +=") and not code.contains("VERTEX =")
		_solid[m] = ok
	return _solid[m]


static func _add(lump: Array, mesh: Mesh, surface: int, xf: Transform3D) -> void:
	var key := [mesh, surface]
	if not _coarse.has(key):
		_coarse[key] = coarse(mesh, surface)
	var part: Array = _coarse[key]
	var from := (lump[0] as PackedVector3Array).size()
	(lump[0] as PackedVector3Array).append_array(xf * (part[0] as PackedVector3Array))
	var index := (part[1] as PackedInt32Array).duplicate()
	for i in index.size():
		index[i] += from
	(lump[1] as PackedInt32Array).append_array(index)


## One surface at the detail level that is good enough for a shadow: [its corners, its triangles].
static func coarse(mesh: Mesh, surface: int) -> Array:
	var arrays := mesh.surface_get_arrays(surface)
	var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var index := PackedInt32Array()
	if arrays[Mesh.ARRAY_INDEX] != null:
		index = arrays[Mesh.ARRAY_INDEX]
	if index.is_empty():
		index = PackedInt32Array(range(verts.size()))
	if index.size() > 300:
		var pick := PackedByteArray()
		var count := index.size()
		var wide := 2 if verts.size() <= 65536 else 4
		for level: Dictionary in RenderingServer.mesh_get_surface(mesh.get_rid(), surface).get("lods", []):
			if float(level.edge_length) > (ROUGH if count > HEAVY * 3 else FINE):
				break
			pick = level.index_data
			count = pick.size() / wide
		if not pick.is_empty():
			index.resize(count)
			for i in count:
				index[i] = pick.decode_u16(i * 2) if wide == 2 else pick.decode_u32(i * 4)
	# Only the corners that are left.
	var place := PackedInt32Array()
	place.resize(verts.size())
	place.fill(-1)
	var kept := PackedVector3Array()
	for i in index.size():
		var v := index[i]
		if place[v] < 0:
			place[v] = kept.size()
			kept.append(verts[v])
		index[i] = place[v]
	return [kept, index]
