extends Node3D
## The outdoors under the real sky (extra "heavens", docs/swarm/HEAVENS.md): what of the yard throws a shadow, how
## thick the mist lies at this hour, and the beams of sun and moon that stand in the rooms.
## DressStreet loads this when the extra is on; while it is off nothing of it exists.

const FRONT := "res://assets/models/own/front/"
const GAPS := "res://assets/textures/street/gaps.png"      ## The boards of every opening, seen square on (tools/yard/gaps.gd).
const GAP_CELLS := Vector2i(8, 3)

## Hour, how thick the mist is, how high it lies. It forms on the ground in the small hours, is worst about sunrise,
## and the sun has eaten most of it by noon. The end of the world stays hidden all day.
const MIST := [[0.0, 0.95, 7.0], [3.0, 1.15, 6.0], [5.5, 1.45, 5.0], [7.0, 1.55, 6.0], [8.5, 1.25, 9.0], [10.0, 0.85, 12.0], [12.0, 0.62, 14.0],
	[15.5, 0.52, 14.0], [17.0, 0.58, 11.0], [18.0, 0.68, 8.0], [21.0, 0.82, 7.0], [24.0, 0.95, 7.0]]

## The street ran off to the west, and nothing tall has come up on it: down there the sun sets. Degrees from +Z towards -X.
const GAP_FROM := 62.0
const GAP_TO := 103.0
const MIDDLE := Vector2(5.0, 19.0)      ## of the yard, as in street_light.gdshaderinc

const LUMP := 6.0              ## Metres of yard to one shadow.
const LEAST := 0.12            ## What is smaller throws nothing you would miss.
const DIMMEST := 0.004         ## A beam weaker than this on a white card is not drawn.

var b: Building
var beams: Array[MeshInstance3D] = []
var _openings: Array[Dictionary] = []
var _shades: Array[GeometryInstance3D] = []        # everything here that throws a shadow,
var _boxes: Array[AABB] = []                       # and the room it takes
var _since := 0.0
var _hour := -1.0


func _ready() -> void:
	name = "YardSky"
	b = get_parent()
	process_priority = 50          # after the clock
	begin.call_deferred()


func begin() -> void:
	_put_out()
	_forest()
	_haze()
	_leaves()
	_shadows()
	_beams()
	for n in get_children():
		var g := n as GeometryInstance3D
		if g != null and g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
			_shades.append(g)
			_boxes.append(g.global_transform * (g.custom_aabb if g.custom_aabb.has_volume() else g.get_aabb()))
	_tell()


func _process(delta: float) -> void:
	_since += delta
	if _since > 0.25 or absf(Heavens.hour - _hour) > 0.02:
		_since = 0.0
		_tell()


func _tell() -> void:
	_hour = Heavens.hour
	var air := mist(Heavens.hour)
	RenderingServer.global_shader_parameter_set(&"yard_air", Vector4(air.x, air.y, 0.0, 0.0))
	var by_sun := Heavens.sun_beam.length() * 0.2 > Heavens.moon_beam.length()      # as RealLight chooses
	var way := Heavens.sun_dir if by_sun else Heavens.moon_dir
	var power := (Heavens.sun_beam if by_sun else Heavens.moon_beam).length() * Eye.open
	# With the yard out of sight behind a shut door only that counts whose shadow falls into a window or a hole of a room
	# that is drawn just now.
	var seen := (b._zones[&"outside"] as Node3D).visible
	var lit: Array[Dictionary] = []
	for o in _openings:
		var holder: Node3D = o.get("holder")
		if holder == null or holder.visible:
			lit.append(o)
	for i in _shades.size():
		_shades[i].visible = seen or falls_in(_boxes[i], way, lit)
	for i in beams.size():
		var o := _openings[i]
		var ajar := b.entry_door.open_fraction() if o.get("door", false) else 1.0
		beams[i].visible = power * ajar > DIMMEST and gets_in(o, way) > 0.02
		if beams[i].visible and o.get("door", false):
			(beams[i].material_override as ShaderMaterial).set_shader_parameter(&"open", ajar)


## The painted shafts of light in rooms and yard: their shaders show nothing under the real sky, and need not be drawn.
func _put_out() -> void:
	for n in b.find_children("*", "MeshInstance3D", true, false):
		var m := (n as MeshInstance3D).material_override as ShaderMaterial
		if m == null or m.shader == null:
			continue
		match m.shader.resource_path.get_file():
			"shaft.gdshader", "skyshaft.gdshader":
				(n as MeshInstance3D).visible = false
			"daylight.gdshader", "skyhole.gdshader":
				m.set_shader_parameter(&"trees", load(FRONT + "forest.png"))      # what stands before the windows


static func mist(hour: float) -> Vector2:
	for i in MIST.size() - 1:
		var to: Array = MIST[i + 1]
		if hour <= to[0]:
			var from: Array = MIST[i]
			var t := smoothstep(0.0, 1.0, (hour - from[0]) / (to[0] - from[0]))
			return Vector2(lerpf(from[1], to[1], t), lerpf(from[2], to[2], t))
	return Vector2(MIST[0][1], MIST[0][2])


# ---------------------------------------------------------------- the wood

## The same pictures of trees, without those that would stand in the evening sun's way, and one more time as shadows.
func _forest() -> void:
	var zone: Node3D = b._zones[&"outside"]
	var old := zone.get_node_or_null(^"Forest") as MultiMeshInstance3D
	if old == null:
		return
	var keep: Array[int] = []
	var from := old.multimesh
	for i in from.instance_count:
		var at := from.get_instance_transform(i)
		var away := Vector2(at.origin.x, at.origin.z) - MIDDLE
		var turn := rad_to_deg(atan2(-away.x, away.y))
		var tall := at.basis.y.length() > 6.0
		if tall and turn > GAP_FROM and turn < GAP_TO and away.length() < 60.0:
			continue
		keep.append(i)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = from.mesh
	mm.instance_count = keep.size()
	for k in keep.size():
		mm.set_instance_transform(k, from.get_instance_transform(keep[k]))
		mm.set_instance_custom_data(k, from.get_instance_custom_data(keep[k]))
	var wood := MultiMeshInstance3D.new()
	wood.name = "ForestUnderTheSky"
	wood.multimesh = mm
	wood.material_override = old.material_override
	wood.layers = old.layers
	wood.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	wood.custom_aabb = old.custom_aabb
	zone.add_child(wood)
	old.visible = false
	var shade := MultiMeshInstance3D.new()
	shade.name = "ForestShade"
	shade.multimesh = mm
	shade.material_override = Mats._shader_mat(load("res://src/shaders/yard_forest_shade.gdshader"), {"trees": load(FRONT + "forest.png")})
	shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	shade.custom_aabb = old.custom_aabb
	shade.layers = RealLight.CASTS
	add_child(shade)


func _haze() -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	const SIDES := 28
	for i in SIDES:
		var a := TAU * i / SIDES
		var c := TAU * (i + 1) / SIDES
		var p := Vector3(cos(a) * 47.0, -3.0, sin(a) * 47.0)
		var q := Vector3(cos(c) * 47.0, -3.0, sin(c) * 47.0)
		var up := Vector3.UP * 27.0
		for v: Vector3 in [p, q, q + up, p, q + up, p + up]:
			st.add_vertex(v)
	var mi := MeshInstance3D.new()
	mi.name = "Haze"
	mi.add_to_group(&"yard_haze")
	mi.mesh = st.commit()
	mi.position = Vector3(MIDDLE.x, 0.0, MIDDLE.y)
	mi.material_override = Mats._shader_mat(load("res://src/shaders/yard_haze.gdshader"), {})
	(mi.material_override as ShaderMaterial).render_priority = -20      # behind the sheets of mist
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	(b._zones[&"outside"] as Node3D).add_child(mi)


## Leaves with light through them, and their shadows.
func _leaves() -> void:
	var zone: Node3D = b._zones[&"outside"]
	var mat := Mats._shader_mat(load("res://src/shaders/yard_leaf.gdshader"), {"leaf_tex": load(HeroFloor.TEX % "leaves_diff")})
	Mats._plants.append([mat, 0.03])
	for n in zone.find_children("Tree_leaves*", "MeshInstance3D", true, false):
		(n as MeshInstance3D).material_override = mat
		_double(n as MeshInstance3D, mat)
	for n in zone.find_children("*", "MeshInstance3D", true, false):      # Godot renames twins: @MeshInstance3D@12
		var mi := n as MeshInstance3D
		if mi.material_override == HeroFront._mats.get("tree_leaf"):
			mi.material_override = mat
			_double(mi, mat)
	var plant := load(FRONT + "ivy.tres") as HeroIvy
	if plant == null:
		return
	# Two leaves in five are enough for what the ivy throws on the wall.
	var table := plant.table()
	var blade := HeroIvy._blade(table)
	blade.set_shader_parameter(&"sway", HeroIvy.SWAY)
	blade.set_shader_parameter(&"street", 1.0)
	Mats._plants.append([blade, HeroIvy.SWAY])
	var flat := HeroIvy._far_mesh(table)
	for c in plant.chunks.size() / 4:
		var count := plant.chunks[c * 4 + 1]
		if count == 0:
			continue
		var floats := HeroIvy._part(plant.unpack(plant.chunks[c * 4], count), 0.0, 0.4)
		if floats.is_empty():
			continue
		var mmi := MultiMeshInstance3D.new()
		mmi.name = "IvyShade"
		mmi.multimesh = HeroIvy._swarm(flat, floats, floats.size() / HeroIvy.FLOATS)
		mmi.material_override = blade
		mmi.position = Vector3(plant.middles[c * 3], plant.middles[c * 3 + 1], plant.middles[c * 3 + 2])
		mmi.custom_aabb = AABB(Vector3(-1.3, -1.9, -0.6), Vector3(2.6, 3.8, 1.6))
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		mmi.layers = RealLight.CASTS
		add_child(mmi)


## The yard goes out of sight behind a shut door, its shadows must not: they fall through the windows.
func _double(of: MeshInstance3D, mat: Material) -> void:
	var mi := MeshInstance3D.new()
	mi.name = "LeafShade"
	mi.mesh = of.mesh
	mi.material_override = mat
	mi.transform = of.global_transform
	mi.lod_bias = 0.5
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	mi.layers = RealLight.CASTS
	add_child(mi)


# ---------------------------------------------------------------- what throws a shadow

## Everything solid that stands or hangs outside, as a few plain lumps (ShadeBody), at the detail a shadow needs.
func _shadows() -> void:
	var lumps := {}
	var zone: Node3D = b._zones[&"outside"]
	var things := zone.find_children("*", "MeshInstance3D", true, false)
	for n in (b._zones[&"entry"] as Node3D).find_children("*", "MeshInstance3D", true, false):
		if n.name == &"porch":
			things.append(n)
	for n in things:
		var g := n as MeshInstance3D
		if not throws(g):
			continue
		var box := g.global_transform * g.mesh.get_aabb()
		var mid := box.get_center()
		var key := Vector2i(floori(mid.x / LUMP), floori(mid.z / LUMP))
		if not lumps.has(key):
			lumps[key] = ShadeBody.Lump.new()
		for s in g.mesh.get_surface_count():
			if ShadeBody._is_solid(g.get_active_material(s)) or String(g.name).begins_with("Tree"):
				var had: int = lumps[key].index.size()
				ShadeBody._add(lumps[key], g.mesh, s, g.global_transform, 1 if String(g.name).begins_with("Tree") else 0)
				lumps[key].of[String(g.name)] = int(lumps[key].of.get(String(g.name), 0)) + (lumps[key].index.size() - had) / 3
		g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ShadeBody._coarse.clear()
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.cull_mode = BaseMaterial3D.CULL_DISABLED
	for key: Vector2i in lumps:
		var lump: ShadeBody.Lump = lumps[key]
		if lump.index.is_empty():
			continue
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = lump.at
		arrays[Mesh.ARRAY_INDEX] = lump.index
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var mi := MeshInstance3D.new()
		mi.name = "YardShade_%d_%d" % [key.x, key.y]
		mi.set_meta(&"of", lump.of)
		mi.mesh = mesh
		mi.material_override = paint
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		mi.layers = RealLight.CASTS
		add_child(mi)
	# The leaf of the front door swings, so it keeps its own.
	var leaf := b.entry_door.get_node_or_null(^"FrontLeaf") as MeshInstance3D
	if leaf != null:
		leaf.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		leaf.layers |= RealLight.CASTS


## The ground, the wall's own face, water, mist and glass throw nothing; of two copies the plain one does.
static func throws(g: MeshInstance3D) -> bool:
	if g.mesh == null or not g.visible or g.is_queued_for_deletion() or g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
		return false
	var called := String(g.name).to_lower()
	for word: String in ["near", "leaves", "ground", "forest", "haze", "glass", "void", "moss", "street_mist", "street_shaft", "street_rain"]:
		if called.contains(word):
			return false
	if called.begins_with("far_"):          # the wall and the ground again
		return false
	return (g.global_transform * g.mesh.get_aabb()).get_longest_axis_size() >= LEAST


# ---------------------------------------------------------------- beams in the rooms

## Every hole the sky looks in at, from inside: where, which way is out, how wide; how far on the light must pass a
## second edge, and how wide and how far aside that one is.
static func openings(house: Building) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for w: Dictionary in house.sky_holes():
		var outward: Vector3 = -(w.normal as Vector3)
		out.append({"middle": w.center + w.normal * 0.03, "outward": outward, "across": Vector3.UP.cross(outward), "upward": Vector3.UP, "size": w.size, "deep": 0.24, "outer": w.size})
	var hole := DressLobby.HOLE
	out.append({"middle": Vector3(hole.get_center().x, Building.TOP, hole.get_center().y), "outward": Vector3.UP, "across": Vector3.RIGHT, "upward": Vector3.FORWARD, "size": hole.size, "deep": 0.3, "outer": hole.size})
	var roof := Building.COLLAPSE_ROOF
	var floor_hole := Building.COLLAPSE
	out.append({"middle": Vector3(roof.get_center().x, Building.TOP, roof.get_center().y), "outward": Vector3.UP, "across": Vector3.RIGHT, "upward": Vector3.FORWARD, "size": roof.size, "deep": 0.3, "outer": roof.size})
	# Down in the corridor only what has come through the roof and through the floor under it.
	var aside := roof.get_center() - floor_hole.get_center()
	out.append({"middle": Vector3(floor_hole.get_center().x, Building.H, floor_hole.get_center().y), "outward": Vector3.UP, "across": Vector3.RIGHT, "upward": Vector3.FORWARD, "size": floor_hole.size, "deep": Building.TOP - Building.H, "outer": roof.size, "shift": Vector2(aside.x, -aside.y)})
	out.append({"middle": Vector3(4.5, 1.05, 13.95), "outward": Vector3.BACK, "across": Vector3.RIGHT, "upward": Vector3.UP, "size": Vector2(0.95, 2.05), "deep": 0.25, "outer": Vector2(0.95, 2.05), "door": true})
	return out


## The share of an opening that light from `way` gets through: 0 from behind, less the more aslant.
static func gets_in(o: Dictionary, way: Vector3) -> float:
	var side := way.dot(o.outward)
	if side <= 0.01:
		return 0.0
	var share := 1.0
	var axes: Array[Vector3] = [o.across, o.upward]
	for k in 2:
		var slide: float = way.dot(axes[k]) * float(o.deep) / side - (o.get("shift", Vector2.ZERO) as Vector2)[k]
		var wide: float = (o.size as Vector2)[k]
		var beyond: float = (o.outer as Vector2)[k]
		var lit := minf(wide * 0.5, beyond * 0.5 - slide) - maxf(-wide * 0.5, -beyond * 0.5 - slide)
		share *= clampf(lit / wide, 0.0, 1.0)
	return share * minf(side * 4.0, 1.0)


## Does the shadow of something in this box touch any of the openings, with the light from `way`?
static func falls_in(box: AABB, way: Vector3, holes: Array[Dictionary]) -> bool:
	for o in holes:
		if way.dot(o.outward) <= 0.0 or o.get("door", false):
			continue
		var wide: Vector2 = (o.size as Vector2).max(o.outer)
		var half: Vector3 = (o.across as Vector3).abs() * wide.x * 0.5 + (o.upward as Vector3).abs() * wide.y * 0.5 + Vector3.ONE * (0.15 + float(o.deep))
		var wider := AABB(box.position - half, box.size + half * 2.0)
		if wider.has_point(o.middle) or wider.intersects_ray(o.middle, way) != null:
			return true
	return false


func _beams() -> void:
	var box := BoxMesh.new()
	box.size = Vector3.ONE
	var arrays := box.get_mesh_arrays()
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	for i in at.size():
		at[i].z += 0.5                # 0 at the hole, 1 where the beam lands
	arrays[Mesh.ARRAY_VERTEX] = at
	var unit := ArrayMesh.new()
	unit.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var gaps: Texture2D = load(GAPS) if ResourceLoader.exists(GAPS) else null
	_openings = openings(b)
	for i in _openings.size():
		var o := _openings[i]
		var inside: Vector3 = o.middle - o.outward * 0.3
		var room: RoomGraph.Room = b.graph.rooms.get(b.graph.room_at(inside))
		var space := AABB(inside - Vector3.ONE * 3.0, Vector3.ONE * 6.0)
		var called := b.graph.room_at(inside)
		o["holder"] = b._zones.get(&"upper" if called == &"upper_hall" else called)
		if room != null:
			for part: AABB in room.boxes:
				if part.has_point(inside):
					space = part
		var lo := space.position
		var hi := space.end
		lo.y = maxf(lo.y, Building.UP if lo.y > 2.0 else 0.0) + 0.01
		var m := ShaderMaterial.new()
		m.shader = load("res://src/shaders/yard_beam.gdshader")
		m.set_shader_parameter(&"noise_tex", Mats.noise())
		for key: String in ["middle", "across", "upward", "outward", "size", "deep", "outer"]:
			m.set_shader_parameter(key, o[key])
		m.set_shader_parameter(&"shift", o.get("shift", Vector2.ZERO))
		m.set_shader_parameter(&"room_lo", lo)
		m.set_shader_parameter(&"room_hi", hi)
		if gaps != null and i < GAP_CELLS.x * GAP_CELLS.y:
			m.set_shader_parameter(&"gaps", gaps)
			m.set_shader_parameter(&"cell", Vector4(float(i % GAP_CELLS.x) / GAP_CELLS.x, float(i / GAP_CELLS.x) / GAP_CELLS.y, 1.0 / GAP_CELLS.x, 1.0 / GAP_CELLS.y))
		var mi := MeshInstance3D.new()
		mi.name = "Beam_%d" % i
		mi.mesh = unit
		mi.material_override = m
		mi.custom_aabb = AABB(lo, hi - lo)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.visible = false
		mi.add_to_group(&"yard_beams")
		add_child(mi)
		beams.append(mi)
