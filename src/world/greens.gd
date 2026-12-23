class_name Greens
extends RefCounted
## What grows indoors, low down: cushions of moss, ferns, ivy seedlings, grass,
## mushrooms, lichen. Modelled in tools/models/greens.py, all cut from one sheet
## and drawn with one material (src/shaders/greens.gdshader).
##
## Each plant comes near, middle and far. A room is cut into plots of a few
## metres. Close to you a plot is drawn kind by kind, every shoot of it; farther
## off the whole plot is one mesh, one draw.
##
## To lay something on a wall, a ledge or a floor:
##     Greens.moss(b, Vector3(3.2, 1.1, 4.72), Vector3.BACK)
##     Greens.on(b, "lichen_a", at, normal)
##     Greens.ledge(b, Vector3(3.2, 2.8, 15.5), Vector3.BACK)

const DIR := "res://assets/models/own/greens/"
const CELL := 3.6                         # metres a plot covers
const EDGE := Vector3(0.0, 0.0, 1.0)      # laid so that the corridor is one plot wide
const CLOSE := 4.6                        # from the middle of a plot: nearer than this it is drawn in full
## Error in metres that the middle and the far version stand for: with the
## project's three pixels they take over at about 1.8 and 4.5 m.
const STEPS := [0.0085, 0.021]
const SPARSE := 0.15                      # the same for a whole plot with half its moss left out: some five metres off
## These throw no shadow worth drawing.
const LOW := ["moss_b", "moss_e", "ivy_c", "lichen_a", "lichen_b", "lichen_c"]

## What the scans used to stand for, so that old calls still work: kinds, and
## what the old model's scale has to be divided by.
const INSTEAD := {
	"fern_02": [["fern_a", "fern_b", "fern_c", "fern_a"], 0.95],
	"weed_plant_02": [["grass_a", "ivy_b", "grass_b", "ivy_a", "moss_a", "fern_b", "grass_a"], 1.3],
	"shrub_sorrel_01": [["ivy_a", "ivy_c", "moss_e", "ivy_c", "grass_a"], 2.0],
	"nettle_plant": [["grass_c", "fern_a", "grass_c", "fern_c", "grass_b"], 2.8],
	"shrub_03": [["grass_c", "fern_c", "ivy_b"], 1.2],
}

static var _meshes: Dictionary = {}       # kind -> ArrayMesh with its simpler versions inside
static var _parts: Dictionary = {}        # "fern_a_1" -> the mesh as modelled
static var _material: ShaderMaterial


static func material() -> ShaderMaterial:
	if _material == null:
		_material = ShaderMaterial.new()
		_material.shader = preload("res://src/shaders/greens.gdshader")
		_material.set_shader_parameter(&"sheet", load(DIR + "greens_a.png"))
		_material.set_shader_parameter(&"maps", load(DIR + "greens_m.png"))
		Mats.sways(_material, 0.012)
	return _material


## One plant, its middle and far versions stored as levels of detail.
static func mesh(kind: String) -> ArrayMesh:
	if _meshes.is_empty():
		_load()
	return _meshes.get(kind)


static func _load() -> void:
	var scene := load(DIR + "greens.glb") as PackedScene
	if scene == null:
		push_warning("Missing plants: greens.glb")
		return
	var root := scene.instantiate()
	var found := _parts
	for n in root.find_children("*", "MeshInstance3D", true, false):
		found[String(n.name)] = (n as MeshInstance3D).mesh
	root.free()
	for key: String in found:
		if not key.ends_with("_0"):
			continue
		var kind := key.trim_suffix("_0")
		# All three one after another in one list of corners; each level is its own list of triangles.
		var st := SurfaceTool.new()
		var ends := PackedInt32Array()
		for level in 3:
			var part: Mesh = found.get("%s_%d" % [kind, level])
			if part != null:
				st.append_from(part, 0, Transform3D.IDENTITY)
				ends.append((ends[-1] if not ends.is_empty() else 0) + part.surface_get_array_index_len(0))
		var arrays := st.commit_to_arrays()
		var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		arrays[Mesh.ARRAY_INDEX] = index.slice(0, ends[0])
		var lower := {}
		for level in range(1, ends.size()):
			var fewer := index.slice(ends[level - 1], ends[level])
			if fewer.size() < ends[0] and (lower.is_empty() or fewer.size() < (lower.values()[-1] as PackedInt32Array).size()):
				lower[STEPS[level - 1]] = fewer
		var out := ArrayMesh.new()
		out.resource_name = kind
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], lower)
		_meshes[kind] = out


## Note a plant at `xform` in the building's current zone; drawn from flush() on.
static func put(b: Building, kind: String, xform: Transform3D) -> void:
	if not b._plants.has(b._zone):
		b._plants[b._zone] = {}
	var plots: Dictionary = b._plants[b._zone]
	var cell := Vector3i(((xform.origin - EDGE) / CELL).floor())
	if not plots.has(cell):
		plots[cell] = {}
	var plot: Dictionary = plots[cell]
	if not plot.has(kind):
		plot[kind] = []
	(plot[kind] as Array).append(xform)


## A plant asked for by the name of the scan it replaces.
static func stand(b: Building, model: String, pos: Vector3, scale: float, yaw: float) -> void:
	var swap: Array = INSTEAD.get(model, INSTEAD["weed_plant_02"])
	var kinds: Array = swap[0]
	var kind: String = kinds[_pick(pos, kinds.size())]
	var size := scale / float(swap[1])
	put(b, kind, Transform3D(Basis(Vector3.UP, yaw).scaled(Vector3.ONE * size), pos))
	# Something always grows at the foot of something else.
	if _pick(pos * 2.3, 10) < 4 and not kind.begins_with("moss"):
		var side := Vector3(cos(yaw), 0.0, sin(yaw)) * (0.05 + 0.05 * size)
		moss(b, pos + side, Vector3.UP, "e" if size < 0.8 else "a", yaw, 0.7)


## Seeds and spores come to rest where water leaves them: along the walls, in the
## corners, seldom out on the open floor where feet and draughts go.
static func settle(b: Building, pos: Vector3) -> Vector3:
	if _pick(pos * 0.7, 10) < 2:
		return pos
	for id: StringName in b.graph.rooms:
		for box: AABB in (b.graph.rooms[id] as RoomGraph.Room).boxes:
			if not box.has_point(pos + Vector3.UP * 0.2) or id == &"outside":
				continue
			var gaps := [pos.x - box.position.x, box.end.x - pos.x, pos.z - box.position.z, box.end.z - pos.z]
			var least: float = gaps.min()
			var out: Vector3 = [Vector3.LEFT, Vector3.RIGHT, Vector3.FORWARD, Vector3.BACK][gaps.find(least)]
			var moved := pos + out * maxf(least - 0.17 - least * least * 0.12, 0.0)
			return pos if _by_a_door(b, moved) else moved
	return pos


## Lay a plant on any surface. `turn` spins it about the normal; for a wall 0 keeps its top up.
static func on(b: Building, kind: String, pos: Vector3, normal: Vector3, turn: float = 0.0, scale: float = 1.0) -> void:
	var up := normal.normalized()
	var top := Vector3.UP - up * up.y
	if top.length() < 0.1:
		top = Vector3.FORWARD - up * up.dot(Vector3.FORWARD)
	top = top.normalized()
	put(b, kind, Transform3D((Basis(up, turn) * Basis(top.cross(up), up, -top)).scaled(Vector3.ONE * scale), pos))


## Moss: `kind` a cushion, b a long seam, c a torn sheet, d over the lip of a ledge
## (see ledge()), e crumbs just starting. Left out, the place decides.
static func moss(b: Building, pos: Vector3, normal: Vector3 = Vector3.UP, kind: String = "", turn: float = -1.0, scale: float = 1.0) -> void:
	var k: String = kind if kind != "" else ["a", "c", "e", "a"][_pick(pos, 4)]
	var wall := absf(normal.y) < 0.6
	var spin := turn if turn >= 0.0 else float(_pick(pos * 1.7, 628)) * 0.01 * (0.08 if wall else 1.0)
	on(b, "moss_" + k, pos, normal, spin, scale)


## Over the lip of a ledge, a sill or a canopy: `pos` is on the edge itself, `out`
## points away from the wall. Moss hangs 10 cm down the face; "fern_d" leans out.
static func ledge(b: Building, pos: Vector3, out: Vector3, kind: String = "moss_d", scale: float = 1.0) -> void:
	var turn := atan2(-out.z, out.x) if kind.begins_with("fern") else atan2(out.x, out.z)
	on(b, kind, pos, Vector3.UP, turn, scale)


## The same place always gives the same plant, whatever was built before it.
static func _pick(pos: Vector3, count: int) -> int:
	return absi(hash(Vector3i((pos * 1000.0).round()))) % count


## Turn everything noted into plots.
static func flush(b: Building) -> void:
	for zone: StringName in b._plants:
		b._zone = zone
		for cell: Vector3i in b._plants[zone]:
			_plot(b, b._plants[zone][cell], zone == &"outside")
	b._plants.clear()


static func _plot(b: Building, plot: Dictionary, outside: bool) -> void:
	var far := MeshInstance3D.new()
	far.mesh = _together(plot)
	if far.mesh == null:
		return
	far.material_override = material()
	far.layers = Building.SUN_LAYERS if outside else Building.PLANT_LAYER
	far.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	far.visibility_range_begin = CLOSE
	far.visibility_range_begin_margin = 0.3
	far.lod_bias = 0.4 if outside else 1.0      # nobody kneels to the undergrowth in the yard
	b._put(far)
	if not outside and Edition.light():
		var tall := {}
		for kind: String in plot:
			if not LOW.has(kind):
				tall[kind] = plot[kind]
		var shade := MeshInstance3D.new()
		shade.name = "greens_shade"
		shade.mesh = _together(tall, true)       # one shadow for the whole plot, of the plainest plants
		shade.material_override = material()
		shade.layers = far.layers
		shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		if shade.mesh != null:
			b._put(shade)
		else:
			shade.free()
	for kind: String in plot:
		var spots: Array = plot[kind]
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = mesh(kind)
		mm.instance_count = spots.size()
		for i in spots.size():
			var at: Transform3D = spots[i]
			var a := float(_pick(at.origin, 1000)) * 0.001
			var c := float(_pick(at.origin * 3.1, 1000)) * 0.001
			mm.set_instance_transform(i, at)
			mm.set_instance_custom_data(i, Color(0.80 + 0.28 * a, 0.16 * c * c, a * TAU, c))
		var bed := MultiMeshInstance3D.new()
		bed.name = "%s_x%d" % [kind, spots.size()]
		bed.multimesh = mm
		bed.material_override = material()
		bed.layers = far.layers
		bed.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if outside or LOW.has(kind) or Edition.light() else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		b._put(bed)
		# Shown exactly while the plot's one mesh is not.
		bed.visibility_parent = bed.get_path_to(far)


## A whole plot as one mesh: middle versions, and far ones for a greater distance.
static func _together(plot: Dictionary, plainest := false) -> ArrayMesh:
	var st := SurfaceTool.new()
	var ends := PackedInt32Array([0, 0, 0])
	for step in (3 if Edition.light() else 2):
		for kind: String in plot:
			if mesh(kind) == null:
				continue
			var level := 2 if step >= 1 or plainest or kind.begins_with("moss") or kind.begins_with("mush") else 1
			var part: Mesh = _parts["%s_%d" % [kind, level]]
			var spots: Array = plot[kind]
			for i in spots.size():
				# From across a room: no lichen, and every other cushion.
				if step == 2 and (LOW.has(kind) or (kind.begins_with("moss") and i % 2 == 1)):
					continue
				var at: Transform3D = spots[i]
				st.append_from(part, 0, at)
				ends[step] += part.surface_get_array_index_len(0)
	if ends[0] == 0:
		return null
	var arrays := st.commit_to_arrays()
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	arrays[Mesh.ARRAY_INDEX] = index.slice(0, ends[0])
	var lower := {}
	if ends[1] < ends[0]:
		lower[STEPS[1]] = index.slice(ends[0], ends[0] + ends[1])
	if Edition.light() and ends[2] < ends[1] * 0.8 and ends[2] > 0:
		lower[SPARSE] = index.slice(ends[0] + ends[1])
	var out := ArrayMesh.new()
	out.resource_name = "plot"
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], lower)
	return out


# ---------------------------------------------------------------- where it settles by itself

## The feet of the walls: [zone, from, to (x, z), into the room, floor, how damp].
## Doorways are left clear. Mains-dry rooms and the apartment get none.
const FEET := [
	[&"corridor", Vector2(0.1, 4.7), Vector2(15.9, 4.7), Vector3.BACK, 0.0, 0.62], [&"corridor", Vector2(0.1, 7.9), Vector2(15.9, 7.9), Vector3.FORWARD, 0.0, 0.62],
	[&"exam", Vector2(0.1, -0.8), Vector2(5.9, -0.8), Vector3.BACK, 0.0, 0.5], [&"exam", Vector2(0.1, -0.8), Vector2(0.1, 4.5), Vector3.RIGHT, 0.0, 0.5], [&"exam", Vector2(5.9, 1.0), Vector2(5.9, 4.5), Vector3.LEFT, 0.0, 0.35],
	[&"lobby", Vector2(0.1, 8.1), Vector2(0.1, 13.9), Vector3.RIGHT, 0.0, 0.6], [&"lobby", Vector2(0.1, 13.9), Vector2(8.9, 13.9), Vector3.FORWARD, 0.0, 0.6], [&"lobby", Vector2(8.9, 9.6), Vector2(8.9, 13.9), Vector3.LEFT, 0.0, 0.5],
	[&"stairs", Vector2(9.9, -0.8), Vector2(9.9, 4.5), Vector3.LEFT, 0.0, 0.35],
	[&"kitchen", Vector2(9.1, 10.0), Vector2(9.1, 13.9), Vector3.RIGHT, 0.0, 0.3], [&"kitchen", Vector2(9.1, 13.9), Vector2(15.9, 13.9), Vector3.FORWARD, 0.0, 0.3],
	[&"store", Vector2(10.1, 4.5), Vector2(15.9, 4.5), Vector3.FORWARD, 0.0, 0.2],
	[&"ward", Vector2(0.1, -0.8), Vector2(5.9, -0.8), Vector3.BACK, 3.2, 0.4], [&"ward", Vector2(0.1, 0.9), Vector2(0.1, 4.5), Vector3.RIGHT, 3.2, 0.4],
	[&"upper", Vector2(0.1, 4.7), Vector2(10.1, 4.7), Vector3.BACK, 3.2, 0.5], [&"upper", Vector2(8.1, 0.3), Vector2(8.1, 4.5), Vector3.RIGHT, 3.2, 0.35],
]


## Moss along the damp foot of the walls, thickest in the corners, a few
## mushrooms where wood is rotting under it. Owns its dice: nothing else moves.
static func dress(b: Building) -> void:
	var dice := RandomNumberGenerator.new()
	dice.seed = 1986
	for foot: Array in FEET:
		b._zone = foot[0]
		var from: Vector2 = foot[1]
		var to: Vector2 = foot[2]
		var into: Vector3 = foot[3]
		var y: float = foot[4]
		var length := from.distance_to(to)
		# A seam's long side (its x) runs along the wall.
		var along := atan2(-(to.y - from.y), to.x - from.x)
		var gone := 0.12
		while gone < length - 0.1:
			var flat := from.lerp(to, gone / length)
			var corner := 1.0 - clampf(minf(gone, length - gone) / 1.2, 0.0, 1.0)
			var at := Vector3(flat.x, y, flat.y)
			gone += dice.randf_range(0.28, 0.95)
			var chance: float = foot[5] + 0.3 * corner
			var roll := dice.randf()
			var size := dice.randf_range(0.75, 1.25)
			var off := dice.randf()
			var spin := dice.randf_range(-0.12, 0.12)
			var which := dice.randf()
			if roll > chance or _by_a_door(b, at):
				continue
			if which < 0.62:
				moss(b, at + into * (0.014 + 0.016 * off), Vector3.UP, "b", along + spin + (PI if off > 0.5 else 0.0) + TAU, size)
				if which < 0.25:
					moss(b, at + into * (0.05 + 0.06 * off), Vector3.UP, "c", along + (PI if off > 0.5 else 0.0) + TAU, size * 0.8)
			elif which < 0.80:
				moss(b, at + into * (0.075 + 0.05 * off), Vector3.UP, "a", off * TAU, size * 0.9)
			elif which < 0.94:
				moss(b, at + into * (0.10 + 0.14 * off), Vector3.UP, "e", off * TAU, size)
			else:
				put(b, "mushroom_a" if off < 0.6 else "mushroom_b", Transform3D(Basis(Vector3.UP, off * TAU).scaled(Vector3.ONE * size), at + into * (0.055 + 0.03 * off)))

	# Lichen wants stone, rain and daylight: under the skylight, nowhere else indoors.
	b._zone = &"lobby"
	for i in 9:
		var at := Vector3(dice.randf_range(2.9, 6.6), 0.002, dice.randf_range(9.6, 13.2))
		on(b, "lichen_" + ["a", "b", "a", "c"][i % 4], at, Vector3.UP, dice.randf() * TAU, dice.randf_range(0.7, 1.2))


static func _by_a_door(b: Building, at: Vector3) -> bool:
	for id: StringName in b.graph.portals:
		var p: Vector3 = b.graph.portals[id].pos
		if absf(p.y - 1.0 - at.y) < 1.0 and Vector2(p.x - at.x, p.z - at.z).length() < 0.85:
			return true
	return false
