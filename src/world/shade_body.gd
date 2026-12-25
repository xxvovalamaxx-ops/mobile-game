class_name ShadeBody
extends RefCounted
## What throws shadows in a room, as a few plain lumps nobody ever sees. The torch's shadow map holds
## no detail finer than a centimetre or two, yet it drew every door, stone and chair again, at full
## detail and one by one. This joins the coarse versions of all that stands still, room by room and a
## few metres at a time, and takes the shadow away from the things themselves.
##
## What moves (doors, loose things, the creature) and what has holes or sways (leaves, ferns) keeps its own.

const Strays := preload("res://src/world/strays.gd")
const CELL := 4.0             # metres of room to one lump
const FINE := [0.010, 0.018]  # how far the coarse version may stray, in metres, at full quality and in the light edition,
const ROUGH := [0.020, 0.045] # and how far if it is still this heavy:
## The zones that are too heavy for full care in the light edition. Elsewhere a coarse shape would lie before
## the panels of a cupboard and darken them.
const CROWDED: Array[StringName] = [&"corridor", &"lobby", &"upper", &"stairs"]
## In the crowded zones, for frames that stand a finger proud of their wall, and for walls, which only have to
## keep the light out of the next room.
const BLIND := [0.08, 0.13]
## What lies flat on a floor or a wall throws a shadow no wider than itself, and so do the hairs of a root.
## Left out in the light edition only.
const FLAT := ["skirting", "stones", "grit", "twigs", "bundle", "soil", "small", "flakes", "fillers", "cloth", "lobby_wax", "lobby_rust", "lobby_paper", "lobby_plaster"]
const HEAVY := 1600           # triangles
const LEAST := [0.0, 0.10]    # smaller than this it throws nothing you would miss

static var _coarse := {}      # [mesh, surface] -> [corners, triangles]
static var _strays := {}
static var took := 0          # milliseconds the last one took
static var _solid := {}       # material -> does it hide all that is behind it, and stand still?


## One lump in the making. A class of its own: packed arrays inside an Array are handed out as copies, and what
## is appended to those is lost.
class Lump extends RefCounted:
	var at := PackedVector3Array()
	var index := PackedInt32Array()
	var of := {}                # what is in it -> its triangles: for tests/shots.gd --who


static func gather(b: Building) -> void:
	var began := Time.get_ticks_msec()
	var light := 1 if Edition.light() else 0
	_strays = Strays.table()
	_coarse.clear()
	var lumps := {}
	for zone: StringName in b._zones:
		if zone == &"outside" or zone == &"far_window":      # the yard has no shadows but the torch's own few
			continue
		for n in (b._zones[zone] as Node3D).find_children("*", "MeshInstance3D", true, false):
			var g := n as MeshInstance3D
			if g.is_queued_for_deletion() or g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF or g.mesh == null or not g.visible or g.skin != null or _moves(g, b._zones[zone]):
				continue
			var plain := true
			for s in g.mesh.get_surface_count():
				plain = plain and _is_solid(g.get_active_material(s))
			if not plain:
				continue
			var box := g.global_transform * g.mesh.get_aabb()
			if box.get_longest_axis_size() >= LEAST[light] and not _doubled(g) and (light == 0 or _counts(g)):
				var mid := box.get_center()
				var key := [zone, floori(mid.x / CELL), floori(mid.y / Building.UP), floori(mid.z / CELL)]
				# The walls are for the torch only: the sun has walls of its own, with holes where the windows are (real_light.gd).
				if Heavens.on and (g.has_meta(&"shell") or g.has_meta(&"hero")):
					key.append("walls")
				if not lumps.has(key):
					lumps[key] = Lump.new()
				var had: int = lumps[key].index.size()
				var mesh := g.mesh
				var door := light == 1 and PortalCull._is_door(g) and mesh is ArrayMesh
				for s in mesh.get_surface_count():
					if door and s != PortalCull._broadest(mesh):
						continue         # its hinges
					_add(lumps[key], mesh, s, g.global_transform, _care(g, zone) if light == 1 else 0)
				lumps[key].of[String(g.name)] = int(lumps[key].of.get(String(g.name), 0)) + (lumps[key].index.size() - had) / 3
			if g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
				g.visible = false
			g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if light == 1:
		_wall_off(lumps)
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.cull_mode = BaseMaterial3D.CULL_DISABLED
	for key: Array in lumps:
		var lump: Lump = lumps[key]
		if lump.index.is_empty():
			continue
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = lump.at
		arrays[Mesh.ARRAY_INDEX] = lump.index
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var mi := MeshInstance3D.new()
		mi.name = "shade_body"
		mi.set_meta(&"lump", lump.of)
		if key.has("walls"):
			mi.set_meta(&"shell", true)
		mi.mesh = mesh
		mi.material_override = paint
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		b._zone = key[0]
		b._put(mi)
	_coarse.clear()
	took = Time.get_ticks_msec() - began


## Of two copies that take turns by distance, the far one throws the shadow: a shadow pays no heed to distances,
## and both used to be drawn, one inside the other.
static func _doubled(g: Node) -> bool:
	var called := String(g.name)
	return called.ends_with("_near") and g.get_parent().has_node(called.trim_suffix("_near") + "_far")


## Is its shadow worth having in the light edition?
static func _counts(g: Node) -> bool:
	var called := String(g.name)
	# The corridor's walls are done by _wall_off(), and a door frame stands a finger proud of its own.
	if called.ends_with("_far_shade") or (PortalCull._is_door(g) and not called.contains("leaf")):
		return false
	for word: String in FLAT:
		if called.begins_with(word):
			return false
	return not called.ends_with("_hair") and not called.ends_with("_stones")


## The corridor's two long walls only have to keep the torch out of the rooms behind them: a flat sheet inside
## each, with the doorways left open, instead of fourteen thousand triangles of plaster.
static func _wall_off(lumps: Dictionary) -> void:
	var lump := Lump.new()
	for z: float in [4.6, 8.0]:
		var ways: Array = PortalCull.GAPS.filter(func(row: Array) -> bool: return is_equal_approx(row[2].z, z) and is_equal_approx(row[3].z, z) and row[2].y < 1.0)
		ways.sort_custom(func(one: Array, two: Array) -> bool: return one[2].x < two[2].x)
		var x := 0.0
		for way: Array in ways:
			_sheet(lump, Vector3(x, -0.1, z), Vector3(way[2].x, 3.1, z))
			_sheet(lump, Vector3(way[2].x, way[3].y, z), Vector3(way[3].x, 3.1, z))
			x = way[3].x
		_sheet(lump, Vector3(x, -0.1, z), Vector3(16.0, 3.1, z))
	lump.of["walls"] = lump.index.size() / 3
	lumps[[&"corridor", "walls"]] = lump


static func _sheet(lump: Lump, lo: Vector3, hi: Vector3) -> void:
	var at := lump.at.size()
	lump.at.append_array([lo, Vector3(hi.x, lo.y, lo.z), hi, Vector3(lo.x, hi.y, lo.z)])
	for i: int in [0, 1, 2, 0, 2, 3]:
		lump.index.append(at + i)


## How little it has to look like itself: 0 as at full quality, 1 rough, 2 a door leaf, 3 a wall.
static func _care(g: Node, zone: StringName) -> int:
	if not CROWDED.has(zone):
		return 0
	if PortalCull._is_door(g):
		return 2
	var called := String(g.name) + String(g.get_parent().name)
	return 3 if called.contains("_shade") or called.contains("walls") else 1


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


static func _add(lump: Lump, mesh: Mesh, surface: int, xf: Transform3D, rough: int) -> void:
	var key := [mesh, surface, rough]
	if not _coarse.has(key):
		_coarse[key] = coarse(mesh, surface, rough)
	var part: Array = _coarse[key]
	var from := lump.at.size()
	lump.at.append_array(xf * (part[0] as PackedVector3Array))
	var index := (part[1] as PackedInt32Array).duplicate()
	for i in index.size():
		index[i] += from
	lump.index.append_array(index)


## The triangles of a detail level, as the renderer keeps them.
static func unpack(bytes: PackedByteArray, corners: int) -> PackedInt32Array:
	if corners > 65536:
		return bytes.to_int32_array()
	var out := PackedInt32Array()
	out.resize(bytes.size() / 2)
	for i in out.size():
		out[i] = bytes.decode_u16(i * 2)
	return out


## The same surface of its plain version (tools/stray): the far one if `rough`, or else the near one.
static func _plain(mesh: ArrayMesh, surface: int, rough: bool) -> Array:
	var path := Strays.PLAIN % Strays.mesh_key(mesh)
	var twin := load(path) as ArrayMesh if ResourceLoader.exists(path) else null
	if twin == null or twin.get_surface_count() != mesh.get_surface_count():
		return []
	var arrays := twin.surface_get_arrays(surface)
	var levels: Array = RenderingServer.mesh_get_surface(twin.get_rid(), surface).get("lods", [])
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	if rough and not levels.is_empty():
		index = unpack(levels[0].index_data, (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size())
	return [arrays[Mesh.ARRAY_VERTEX], index]


## One surface at the detail level that is good enough for a shadow: [its corners, its triangles].
static func coarse(mesh: Mesh, surface: int, rough := 0) -> Array:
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
		var known: Array = _strays.get(Strays.key_of(mesh, surface), []) if mesh is ArrayMesh else []
		var at := 0
		for level: Dictionary in RenderingServer.mesh_get_surface(mesh.get_rid(), surface).get("lods", []):
			# At full quality nothing may go missing either: the bars of a railing are all edge.
			var stray := INF
			if at < known.size():
				stray = maxf(known[at][1], 0.0 if Edition.light() else float(known[at][5]) * 0.35) * 0.001
			elif known.is_empty() and Edition.light():
				stray = level.edge_length
			if stray > (float((ROUGH if count > HEAVY * 3 else FINE)[rough]) if rough < 2 else BLIND[rough - 2]):
				break
			pick = level.index_data
			count = pick.size() / (2 if verts.size() <= 65536 else 4)
			at += 1
		if not pick.is_empty():
			index = unpack(pick, verts.size())
		# The light edition has plain versions of the heavy ones lying about already.
		if Edition.light() and mesh is ArrayMesh:
			var plain := _plain(mesh, surface, rough > 0)
			if not plain.is_empty() and (plain[1] as PackedInt32Array).size() < index.size():
				verts = plain[0]
				index = plain[1]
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
