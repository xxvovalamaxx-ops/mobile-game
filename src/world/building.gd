class_name Building
extends Node3D
## Building #1: an overgrown district clinic, assembled from parts at load.
##
## Plan (north is -Z, the entrance faces south):
##
##        +---------+----------+----------+   z = 0
##        |  EXAM   |  STAIRS  |  STORE   |
##        +--  -----+--      --+---D------+   z = 5.5
##        |            CORRIDOR           |
##        +---   -----------+----D--------+   z = 8
##        |  LOBBY (atrium) |   KITCHEN   |
##        +------D----------+-------------+   z = 14
##               entrance
##
## Upstairs: a hall over the corridor (open to the lobby as a balcony) and the
## WARD over the exam room, where the hunter nests.
## The shell is boxes with scanned materials; furniture and plants are real
## models (assets/CREDITS.md). Rooms, portals, surface zones and props are all
## declared in this file so the layout changes in one place.

const T := 0.2      # wall thickness
const H := 3.0      # ground-floor ceiling
const UP := 3.2     # upper floor level
const TOP := 6.2    # upper ceiling
const SUN_LAYERS := 3   # render layers 1+2: lit by the sun as well
const SKY_ENERGY := 5.5
const MOVING_LAYER := 4 # render layer for whatever can be pushed around
const PLANT_LAYER := 8  # indoor plants: they sway, so only the torch may shadow them
const LEAST_LIGHT := 0.045  # what the eye still makes out where no daylight reaches
const DAY_GAIN := 6.0       # how bright the baked daylight is shown
const DOOR_GAIN := 3.5      # and what comes in through the front door

## Which rooms each zone's contents can be seen from. Anything else is not
## drawn: there is no occlusion culling on a phone, and a mesh only takes
## eight spotlights, so the building is drawn (and lit) a room at a time.
const SEEN_FROM := {
	&"lobby": [&"lobby", &"corridor", &"exam", &"stairs", &"upper_hall", &"ward"],
	&"corridor": [&"corridor", &"lobby", &"exam", &"stairs", &"kitchen", &"store", &"upper_hall"],
	&"exam": [&"exam", &"corridor", &"lobby", &"stairs"],
	&"stairs": [&"stairs", &"corridor", &"lobby", &"exam", &"upper_hall", &"kitchen", &"store"],
	&"upper": [&"upper_hall", &"ward", &"lobby", &"stairs", &"flat_hall"],
	&"ward": [&"ward", &"upper_hall", &"lobby"],
}
## What shows through the front door from the yard.
const SEEN_FROM_YARD: Array[StringName] = [&"lobby", &"corridor"]

const LIVE_CELLS := [0, 1, 2, 3, 6, 7]
const IVY_CELLS := [2, 3, 6, 2, 3, 6, 2, 5]
const DEAD_CELLS := [4, 5, 4, 0, 2, 7]
const FERNS := ["fern_02_a", "fern_02_b", "fern_02_c", "fern_02_d"]
const WEEDS := ["weed_plant_02_a", "weed_plant_02_b", "weed_plant_02_c", "weed_plant_02_d", "weed_plant_02_e"]
const SHRUBS := ["shrub_03_a", "shrub_03_b", "shrub_03_c", "shrub_03_d"]
const NETTLES := ["nettle_plant_tall_a", "nettle_plant_tall_b", "nettle_plant_medium_a", "nettle_plant_medium_b", "nettle_plant_small_a"]
const SORRELS := ["shrub_sorrel_01_b", "shrub_sorrel_01_d", "shrub_sorrel_01_e", "shrub_sorrel_01_a"]

var graph := RoomGraph.new()
var doors: Dictionary = {}            # id -> Draggable (hinged doors on portals)
var draggables: Array[Draggable] = []
var entry_door: Draggable
var surfaces: Array[Dictionary] = []  # { rect: Rect2 (x, z), type }
var floors: Dictionary = {}           # room id -> ShaderMaterial of that room's floor
var loose: Array[Loose] = []          # everything that can be knocked about
var spawn_pos := Vector3(4.5, 0.05, 19.6)
var spawn_yaw := 0.0
var nest_pos := Vector3(1.5, UP + 0.05, 1.6)
var exit_line_z := 17.4
var nav_map: RID
var gust := 0.0                       # 0..1, a draught moving through right now

var _nav_region: NavigationRegion3D
var _zone: StringName = &"lobby"      # which draw zone the builders are filling
var _zones: Dictionary = {}           # zone -> Node3D holding what is only drawn when it can be seen
var _leaves: Dictionary = {}          # zone -> Array of [Transform3D, Color tint, Color custom]
var _plants: Dictionary = {}          # zone -> { "model|variant" -> Array of Transform3D }
var _trims: Dictionary = {}           # [zone, material, layers] -> Array of [Transform3D, size]
var _batches: Dictionary = {}         # [zone, material, layers] -> SurfaceTool
var _lumps: Array[ArrayMesh] = []
var _door_light: SpotLight3D
var _day_lights: Array = []           # [Light3D, base energy]
var _drips: Array[Dictionary] = []
var _ripples: Dictionary = {}         # floor material -> PackedVector4Array
var _puddles: Dictionary = {}         # floor material -> PackedVector4Array
var _leaf_fall: CPUParticles3D
var _dust_cooldown := 0.0
var _ambient_cd := 14.0
var _clock := 0.0
var _rng := RandomNumberGenerator.new()

# Baked daylight (src/world/baked_light.gd). Every box of the shell is noted as
# it is built, so its faces can be matched to their patch of the lightmap.
var for_baking := false               # the exporter wants the bare building, no light at all
var baked: BakedLight                 # null: no bake for this layout, live lamps instead
var shell: Array[Dictionary] = []     # { mesh: MeshInstance3D, a: Vector3, b: Vector3, room_mat: bool }
var window_spots: Array[Dictionary] = []   # what the path tracer needs to know about each window
var _open_frames := 90                # draw every room at first, while the reflection captures are taken


func assemble() -> void:
	_rng.seed = 20261221
	_build_graph()
	_build_shell()
	_build_stairs()
	_build_doors()
	_build_lobby()
	_build_corridor()
	_build_exam()
	_build_kitchen()
	_build_store()
	_build_upstairs()
	_build_flat()
	_build_outside()
	if not for_baking:
		baked = BakedLight.load_for(shell_layout())
	if baked != null:
		baked.publish()
		_dress_shell()
	BakedLight.set_levels(1.0, 0.0, LEAST_LIGHT, baked != null)
	_build_lights()
	_flush_trims()
	_flush_plants()
	_flush_leaves()
	_bake_nav()


func _physics_process(delta: float) -> void:
	_dust_cooldown -= delta
	_clock += delta
	var ajar := entry_door.open_fraction() if entry_door != null else 0.0
	if _door_light != null:
		_door_light.light_energy = 2.6 * ajar
		_door_light.visible = _door_light.light_energy > 0.02
	# Clouds crossing the sun: every patch of daylight breathes together.
	var cloud := 0.8 + 0.2 * sin(_clock * 0.13) * sin(_clock * 0.041 + 1.3) + 0.03 * sin(_clock * 0.9)
	if baked != null:
		BakedLight.set_levels(DAY_GAIN * cloud, DOOR_GAIN * ajar, LEAST_LIGHT, true)
	for entry: Array in _day_lights:
		(entry[0] as Light3D).light_energy = float(entry[1]) * cloud
	_update_drips(delta)
	_update_ambience(delta)
	_update_zones()


# ---------------------------------------------------------------- graph

func _build_graph() -> void:
	var g := graph
	g.add_room(&"outside", [AABB(Vector3(-40, -2, 14.1), Vector3(100, 30, 60))])
	_room(&"lobby", [_aabb(0, -0.5, 8, 9, TOP, 14)], [Vector3(4.5, 0, 12.3), Vector3(2.2, 0, 9.4), Vector3(7.4, 0, 11.9), Vector3(4.6, 0, 8.9)])
	_room(&"corridor", [_aabb(0, -0.5, 5.5, 16, 3.1, 8)], [Vector3(3, 0, 6.8), Vector3(8, 0, 6.9), Vector3(12.6, 0, 6.2), Vector3(14.6, 0, 7.2)])
	_room(&"exam", [_aabb(0, -0.5, 0, 6, 3.1, 5.5)], [Vector3(3.1, 0, 3.6), Vector3(4.6, 0, 2.0), Vector3(2.0, 0, 4.7)])
	_room(&"kitchen", [_aabb(9, -0.5, 8, 16, 3.1, 14)], [Vector3(11.5, 0, 9.2), Vector3(14.0, 0, 11.9), Vector3(10.4, 0, 12.4)])
	_room(&"store", [_aabb(10, -0.5, 0, 16, 3.1, 5.5)], [Vector3(13.0, 0, 3.4), Vector3(11.6, 0, 1.8)])
	_room(&"stairs", [_aabb(6, -0.5, 0, 10, 3.1, 5.5), _aabb(6, 3.1, 1.15, 8, TOP, 5.5)], [Vector3(9.0, 0, 3.2), Vector3(8.8, 0, 1.7)])
	_room(&"upper_hall", [_aabb(0, 3.1, 5.5, 10.2, TOP, 8), _aabb(6, 3.1, 0, 10, TOP, 1.15), _aabb(8, 3.1, 1.15, 10, TOP, 5.5)],
		[Vector3(3.0, UP, 6.8), Vector3(7.0, UP, 6.9), Vector3(9.4, UP, 6.8), Vector3(9.0, UP, 3.2), Vector3(8.6, UP, 0.6)], true)
	_room(&"ward", [_aabb(0, 3.1, 0, 6, TOP, 5.5)], [Vector3(1.8, UP, 1.9), Vector3(3.2, UP, 3.0), Vector3(3.0, UP, 4.5)], true)
	# The apartment at the end of the upper hall: a family's home, left in an hour.
	_room(&"flat_hall", [_aabb(10.2, 3.1, 5.5, 16, TOP, 8)], [Vector3(11.4, UP, 6.6), Vector3(12.8, UP, 6.8)], true)
	_room(&"flat_living", [_aabb(9, 3.1, 8, 16, TOP, 14)], [Vector3(11.5, UP, 9.6), Vector3(13.4, UP, 11.0)], true)
	_room(&"flat_bed", [_aabb(10, 3.1, 0, 16, TOP, 5.5)], [Vector3(12.1, UP, 4.4), Vector3(13.0, UP, 3.0)], true)
	(g.rooms[&"store"] as RoomGraph.Room).wanderable = false

	g.add_portal(&"entry", &"outside", &"lobby", Vector3(4.5, 1.0, 14.0), 22.0)
	g.add_portal(&"lobby_corridor", &"lobby", &"corridor", Vector3(3.5, 1.0, 8.0))
	g.add_portal(&"corridor_exam", &"corridor", &"exam", Vector3(3.0, 1.0, 5.5))
	g.add_portal(&"corridor_kitchen", &"corridor", &"kitchen", Vector3(11.55, 1.0, 8.0), 24.0)
	g.add_portal(&"corridor_store", &"corridor", &"store", Vector3(13.05, 1.0, 5.5), 24.0)
	g.add_portal(&"corridor_stairs", &"corridor", &"stairs", Vector3(8.0, 1.0, 5.5))
	g.add_portal(&"stairs_upper", &"stairs", &"upper_hall", Vector3(7.0, UP + 1.0, 0.9), 0.0, true, 2.0)
	g.add_portal(&"upper_ward", &"upper_hall", &"ward", Vector3(3.0, UP + 1.0, 5.5))
	g.add_portal(&"flat_front", &"upper_hall", &"flat_hall", Vector3(10.2, UP + 1.0, 6.75), 22.0)
	g.add_portal(&"flat_living", &"flat_hall", &"flat_living", Vector3(11.55, UP + 1.0, 8.0), 20.0)
	g.add_portal(&"flat_bed", &"flat_hall", &"flat_bed", Vector3(12.05, UP + 1.0, 5.5), 20.0)
	# The balcony: sound passes freely between the upper hall and the lobby.
	g.add_portal(&"atrium", &"upper_hall", &"lobby", Vector3(4.5, UP + 1.0, 8.0), 0.0, false)


func _room(id: StringName, boxes: Array, wander: Array, upper: bool = false) -> void:
	var room := graph.add_room(id, boxes, upper)
	for p: Vector3 in wander:
		room.wander_points.append(p)


func _aabb(x0: float, y0: float, z0: float, x1: float, y1: float, z1: float) -> AABB:
	return AABB(Vector3(x0, y0, z0), Vector3(x1 - x0, y1 - y0, z1 - z0))


# ---------------------------------------------------------------- helpers

## A wall or roof box, cut where rooms meet. Each piece belongs to one room, so
## it is drawn whenever that room is, and never hides with the room next door.
func _shell_box(a: Vector3, b: Vector3, mat: StringName, solid: bool = true, layers: int = 1) -> void:
	var mid := (a + b) * 0.5
	for cut: Vector2 in [Vector2(2, 5.5), Vector2(2, 8.0), Vector2(1, 3.1), Vector2(0, 6.0 if mid.z < 5.6 else 9.0), Vector2(0, 10.0 if mid.z < 5.6 else 9.0)]:
		var axis := int(cut.x)
		if cut.y > a[axis] + 0.15 and cut.y < b[axis] - 0.15:
			var near := b
			var far := a
			near[axis] = cut.y
			far[axis] = cut.y
			_shell_box(a, near, mat, solid, layers)
			_shell_box(far, b, mat, solid, layers)
			return
	_box(a, b, mat, solid, layers)


## A box between two corners. Solid boxes get a collider and carve the navmesh.
func _box(a: Vector3, b: Vector3, mat: StringName, solid: bool = true, layers: int = 1, nav: bool = true) -> Node3D:
	var size := (b - a).abs()
	var center := (a + b) * 0.5
	var mi := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	mi.mesh = mesh
	mi.material_override = Mats.get_mat(mat)
	mi.layers = layers
	_seed(mi)
	var sm := mi.material_override as ShaderMaterial
	if solid and (sm.shader == Mats.WALL or sm.shader == Mats.FLOOR) and mat != &"ground":
		shell.append({"mesh": mi, "a": a.min(b), "b": a.max(b), "facade": layers != 1})
	if not solid:
		mi.position = center
		add_child(mi)
		return mi
	var body := StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	body.position = center
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	cs.shape = shape
	body.add_child(cs)
	body.add_child(mi)
	if nav:
		body.add_to_group(&"nav")
	add_child(body)
	return body


# ---------------------------------------------------------------- baked light

const SIDES := [[Vector3.RIGHT, Vector3.BACK, Vector3.UP], [Vector3.LEFT, Vector3.BACK, Vector3.UP], [Vector3.UP, Vector3.RIGHT, Vector3.BACK],
	[Vector3.DOWN, Vector3.RIGHT, Vector3.BACK], [Vector3.BACK, Vector3.RIGHT, Vector3.UP], [Vector3.FORWARD, Vector3.RIGHT, Vector3.UP]]


## A number that changes whenever a wall, floor or window moves.
func shell_layout() -> int:
	var h := 17
	for s: Dictionary in shell:
		h = hash([h, ((s.a as Vector3) * 1000.0).round(), ((s.b as Vector3) * 1000.0).round(), s.facade])
	for w: Dictionary in window_spots:
		h = hash([h, ((w.center as Vector3) * 1000.0).round(), ((w.size as Vector2) * 1000.0).round(), w.power])
	return h


## The six faces of every shell box, always in the same order.
func shell_faces() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for s: Dictionary in shell:
		var lo: Vector3 = s.a
		var size: Vector3 = s.b - s.a
		for side: Array in SIDES:
			var n: Vector3 = side[0]
			var corner := lo + size * n.max(Vector3.ZERO)
			out.append({"corner": corner, "u": size * (side[1] as Vector3), "v": size * (side[2] as Vector3), "normal": n,
				"material": (s.mesh as MeshInstance3D).material_override, "facade": s.facade})
	return out


## The draw zone that owns what can be seen of a room.
func zone_of(room: StringName) -> StringName:
	return &"upper" if room == &"upper_hall" else room


## Swap the shell's boxes for only the faces somebody can see, joined per room
## and material, each knowing its patch of the lightmap.
func _dress_shell() -> void:
	var tools: Dictionary = {}
	var faces := shell_faces()
	var texel := 1.0 / float(baked.atlas.get_width())
	for i in faces.size():
		var f: Dictionary = faces[i]
		var chart := baked.charts[i]
		if f.facade or chart.z <= 0.0:
			continue
		var key := [StringName(baked.zones[i]), f.material]
		if not tools.has(key):
			var fresh := SurfaceTool.new()
			fresh.begin(Mesh.PRIMITIVE_TRIANGLES)
			tools[key] = fresh
		var st: SurfaceTool = tools[key]
		var n: Vector3 = f.normal
		# Corners sit on texel centres, so neighbouring faces agree at the seam.
		var from := (Vector2(chart.x, chart.y) + Vector2(0.5, 0.5)) * texel
		var span := Vector2(chart.z - 1.0, chart.w - 1.0) * texel
		var flip := (f.u as Vector3).cross(f.v).dot(n) > 0.0
		for c: Vector2 in ([Vector2(0, 0), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0), Vector2(0, 1), Vector2(1, 1)] if flip
				else [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]):
			st.set_normal(n)
			st.set_uv2(from + span * c)
			st.add_vertex(f.corner + f.u * c.x + f.v * c.y)
	for key: Array in tools:
		var mi := MeshInstance3D.new()
		mi.mesh = (tools[key] as SurfaceTool).commit()
		mi.material_override = key[1]
		_zone = key[0]
		_put(mi)
	for s: Dictionary in shell:
		if not s.facade:
			(s.mesh as MeshInstance3D).queue_free()
	# The building's bulk, for the shadow it throws on the yard.
	var bulk := MeshInstance3D.new()
	var block := BoxMesh.new()
	block.size = Vector3(16.0, 6.4, 13.9)
	bulk.mesh = block
	bulk.position = Vector3(8.0, 3.2, 7.0)
	bulk.layers = 2
	bulk.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	_zone = &"outside"
	_put(bulk)


## A box that is only ever looked at: a board, a bar, a batten. All the trim
## of one material in one room is drawn as a single mesh.
func _trim(a: Vector3, b: Vector3, mat: StringName, layers: int = 1) -> void:
	_trim_at(Transform3D(Basis.IDENTITY, (a + b) * 0.5), (b - a).abs(), mat, layers)


func _trim_at(xf: Transform3D, size: Vector3, mat: StringName, layers: int = 1) -> void:
	var key := [_zone, mat, layers]
	if not _trims.has(key):
		_trims[key] = []
	(_trims[key] as Array).append([xf, size])


## Any other mesh that never moves: joined to everything else of its material
## in the same room.
func _batch(mesh: Mesh, xf: Transform3D, mat: StringName, layers: int = 1) -> void:
	var key := [_zone, mat, layers]
	if not _batches.has(key):
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		_batches[key] = st
	(_batches[key] as SurfaceTool).append_from(mesh, 0, xf)


## A mass of leaves seen from far enough off that it is one shape: a ball
## pushed and pulled until it has no outline you could draw with a compass.
func _lump() -> ArrayMesh:
	if _lumps.is_empty():
		var fnl := FastNoiseLite.new()
		fnl.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
		fnl.frequency = 1.3
		fnl.fractal_octaves = 3
		for k in 4:
			fnl.seed = 31 + k
			var sm := SphereMesh.new()
			sm.radius = 1.0
			sm.height = 2.0
			sm.radial_segments = 10
			sm.rings = 6
			var arrays := sm.get_mesh_arrays()
			var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			var st := SurfaceTool.new()
			st.begin(Mesh.PRIMITIVE_TRIANGLES)
			for i in index:
				var n := verts[i].normalized()
				st.add_vertex(n * (1.0 + fnl.get_noise_3dv(n) * 0.6))
			st.generate_normals()
			_lumps.append(st.commit())
	return _lumps[_rng.randi() % _lumps.size()]


func _flush_trims() -> void:
	for key: Array in _batches:
		_zone = key[0]
		var merged := MeshInstance3D.new()
		merged.mesh = (_batches[key] as SurfaceTool).commit()
		merged.material_override = Mats.get_mat(key[1])
		merged.layers = key[2]
		_put(merged)
	_batches.clear()
	const FACES := [[Vector3.RIGHT, Vector3.UP, Vector3.BACK], [Vector3.LEFT, Vector3.UP, Vector3.FORWARD], [Vector3.UP, Vector3.BACK, Vector3.RIGHT],
		[Vector3.DOWN, Vector3.FORWARD, Vector3.RIGHT], [Vector3.BACK, Vector3.UP, Vector3.LEFT], [Vector3.FORWARD, Vector3.UP, Vector3.RIGHT]]
	for key: Array in _trims:
		_zone = key[0]
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for entry: Array in _trims[key]:
			var xf: Transform3D = entry[0]
			var half: Vector3 = (entry[1] as Vector3) * 0.5
			for face: Array in FACES:
				var n: Vector3 = face[0]
				var u: Vector3 = face[1]
				var v: Vector3 = face[2]
				var c := n * half.abs().dot(n.abs())
				var du := u * half.abs().dot(u.abs())
				var dv := v * half.abs().dot(v.abs())
				var quad := [c - du - dv, c + du - dv, c + du + dv, c - du + dv]
				var wn := (xf.basis * n).normalized()
				for i in [0, 2, 1, 0, 3, 2]:     # clockwise from outside: the side that is drawn
					st.set_normal(wn)
					st.add_vertex(xf * (quad[i] as Vector3))
		var mi := MeshInstance3D.new()
		mi.mesh = st.commit()
		mi.material_override = Mats.get_mat(key[1])
		mi.layers = key[2]
		_put(mi)
	_trims.clear()


## Scanned prop surfaces are offset per object so two boxes never match.
func _seed(mi: GeometryInstance3D) -> void:
	var m := mi.material_override as ShaderMaterial
	if m != null and (m.shader == Mats.PROP or m.shader == Mats.ORGANIC):
		mi.set_instance_shader_parameter(&"seed", _rng.randf() * 50.0)


func _mesh_of(node: Node) -> MeshInstance3D:
	if node is MeshInstance3D:
		return node
	for c in node.get_children():
		if c is MeshInstance3D:
			return c
	return null


## Invisible obstacle for bodies only: it stops the player and the hunter and
## carves the navmesh, but interaction rays pass through it (shelves, tables).
func _blocker(a: Vector3, b: Vector3, nav: bool = true) -> void:
	var body := StaticBody3D.new()
	body.collision_layer = 1 << 6
	body.collision_mask = 0
	body.position = (a + b) * 0.5
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = (b - a).abs()
	cs.shape = shape
	body.add_child(cs)
	if nav:
		body.add_to_group(&"nav")
	add_child(body)


## Wall running along X at depth z. Openings are Vector3(start_x, end_x, height).
## `thick` and `shift` let an outer wall be two skins: facade outside, plaster in.
func _wall_x(z: float, x0: float, x1: float, y0: float, y1: float, mat: StringName, openings: Array = [], layers: int = 1, thick: float = T, shift: float = 0.0) -> void:
	var za := z + shift - thick * 0.5
	var zb := z + shift + thick * 0.5
	var cursor := x0
	for o: Vector3 in openings:
		if o.x > cursor:
			_shell_box(Vector3(cursor, y0, za), Vector3(o.x, y1, zb), mat, true, layers)
		if y0 + o.z < y1:
			_shell_box(Vector3(o.x, y0 + o.z, za), Vector3(o.y, y1, zb), mat, true, layers)
		cursor = o.y
	if cursor < x1:
		_shell_box(Vector3(cursor, y0, za), Vector3(x1, y1, zb), mat, true, layers)


## Wall running along Z at position x. Openings are Vector3(start_z, end_z, height).
func _wall_z(x: float, z0: float, z1: float, y0: float, y1: float, mat: StringName, openings: Array = [], layers: int = 1, thick: float = T, shift: float = 0.0) -> void:
	var xa := x + shift - thick * 0.5
	var xb := x + shift + thick * 0.5
	var cursor := z0
	for o: Vector3 in openings:
		if o.x > cursor:
			_shell_box(Vector3(xa, y0, cursor), Vector3(xb, y1, o.x), mat, true, layers)
		if y0 + o.z < y1:
			_shell_box(Vector3(xa, y0 + o.z, o.x), Vector3(xb, y1, o.y), mat, true, layers)
		cursor = o.y
	if cursor < z1:
		_shell_box(Vector3(xa, y0, cursor), Vector3(xb, y1, z1), mat, true, layers)


## One room's floor, with its own material so it can hold its own puddles,
## drips and drifts of leaves.
func _floor_piece(room: StringName, x0: float, z0: float, x1: float, z1: float, kind: StringName, top: float = 0.0, thick: float = 0.25) -> ShaderMaterial:
	var body := _box(Vector3(x0, top - thick, z0), Vector3(x1, top, z1), kind)
	var inset := Rect2(x0, z0, x1 - x0, z1 - z0).grow(-0.1)
	var mat := Mats.room_floor(kind, inset)
	_mesh_of(body).material_override = mat
	if not floors.has(room):
		floors[room] = mat
	return mat


## Floor slab between storeys: ceiling face below, floor face above.
func _slab(room: StringName, x0: float, z0: float, x1: float, z1: float) -> void:
	_box(Vector3(x0, H, z0), Vector3(x1, H + 0.08, z1), &"ceiling")
	_floor_piece(room, x0, z0, x1, z1, &"floor_upper", UP, UP - H - 0.08)


## Moulded casing around a doorway in a wall that runs along X: flat boards with
## a bead inside and out, a capped head, and blocks for the trolleys to hit.
func _frame_x(z: float, x0: float, x1: float, height: float, y0: float = 0.0, mat: StringName = &"casing", layers: int = 1, turned: bool = false) -> void:
	var half := T * 0.5
	var top := y0 + height
	# The lining of the opening itself.
	_casing_bit(turned, Vector3(x0 - 0.01, y0, z - half - 0.004), Vector3(x0 + 0.014, top, z + half + 0.004), mat, layers)
	_casing_bit(turned, Vector3(x1 - 0.014, y0, z - half - 0.004), Vector3(x1 + 0.01, top, z + half + 0.004), mat, layers)
	_casing_bit(turned, Vector3(x0, top - 0.014, z - half - 0.004), Vector3(x1, top + 0.01, z + half + 0.004), mat, layers)
	for s: float in [-1.0, 1.0]:
		var face := z + s * half
		# [inner edge, outer edge, how far it stands proud], measured from the opening.
		for part: Array in [[-0.008, 0.125, 0.026], [-0.012, 0.02, 0.038], [0.1, 0.132, 0.044]]:
			var out := face + s * float(part[2])
			_casing_bit(turned, Vector3(x0 - part[1], y0, face), Vector3(x0 - part[0], top + part[1], out), mat, layers)
			_casing_bit(turned, Vector3(x1 + part[0], y0, face), Vector3(x1 + part[1], top + part[1], out), mat, layers)
			_casing_bit(turned, Vector3(x0 - part[0], top + part[0], face), Vector3(x1 + part[0], top + part[1], out), mat, layers)
		_casing_bit(turned, Vector3(x0 - 0.17, top + 0.132, face), Vector3(x1 + 0.17, top + 0.158, face + s * 0.062), mat, layers)
		_casing_bit(turned, Vector3(x0 - 0.14, y0, face), Vector3(x0 + 0.004, y0 + 0.17, face + s * 0.05), mat, layers)
		_casing_bit(turned, Vector3(x1 - 0.004, y0, face), Vector3(x1 + 0.14, y0 + 0.17, face + s * 0.05), mat, layers)
	_casing_bit(turned, Vector3(x0, y0 - 0.01, z - half - 0.01), Vector3(x1, y0 + 0.012, z + half + 0.01), &"metal", layers)


## `turned` swaps x and z, so one set of casings serves walls that run either way.
func _casing_bit(turned: bool, a: Vector3, b: Vector3, mat: StringName, layers: int) -> void:
	if turned:
		a = Vector3(a.z, a.y, a.x)
		b = Vector3(b.z, b.y, b.x)
	_trim(a.min(b), a.max(b), mat, layers)


## Skirting board along a wall, from `a` to `b` at floor level; `out` faces the room.
func _skirting(a: Vector3, b: Vector3, out: Vector3) -> void:
	_trim(a, b + out * 0.022 + Vector3.UP * 0.13, &"casing")
	_trim(a + Vector3.UP * 0.13, b + out * 0.014 + Vector3.UP * 0.155, &"casing")


func _surface(x0: float, z0: float, x1: float, z1: float, type: StringName) -> void:
	surfaces.append({"rect": Rect2(x0, z0, x1 - x0, z1 - z0), "type": type})


## Standing water on a room's floor (up to four per room).
func _puddle(room: StringName, center: Vector2, radius: Vector2) -> void:
	var mat: ShaderMaterial = floors.get(room)
	if mat == null:
		return
	var list: PackedVector4Array = _puddles.get(mat, PackedVector4Array())
	if list.size() >= 4:
		return
	list.append(Vector4(center.x, center.y, radius.x, radius.y))
	_puddles[mat] = list
	var padded := list.duplicate()
	while padded.size() < 4:
		padded.append(Vector4.ZERO)
	mat.set_shader_parameter("puddles", padded)


func _item(id: StringName, pos: Vector3, yaw: float = 0.0, parent: Node3D = null) -> Pickup:
	var p := Pickup.create(id)
	p.position = pos
	p.rotation.y = yaw
	(parent if parent != null else self).add_child(p)
	return p


func _prop(d: Draggable, material: StringName, tags: Array[StringName], state: StringName) -> void:
	d.material = material
	d.tags = tags
	d.state = state


## A real model standing in the world. `solid` gives it a box to walk into.
func _model(model: String, pos: Vector3, yaw: float = 0.0, solid: bool = true, only: String = "", height: float = 0.0, nav: bool = true, layers: int = 1) -> Node3D:
	var vis := Props.build(model, only, height, true, layers)
	var size := Props.size_of(vis)
	if not solid:
		vis.position = pos
		vis.rotation.y = yaw
		_put(vis)
		return vis
	var body := StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	body.position = pos
	body.rotation.y = yaw
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	cs.shape = shape
	cs.position.y = size.y * 0.5
	body.add_child(cs)
	body.add_child(vis)
	if nav:
		body.add_to_group(&"nav")
	_put(body)
	return body


## Something that is not fixed down. `lying` tips it on its side.
func _loose(model: String, pos: Vector3, yaw: float, mat: StringName, mass: float, small: bool, round: bool = false, only: String = "", height: float = 0.0, lying: bool = false) -> Loose:
	var vis := Props.build(model, only, height)
	return _add_loose(vis, Props.size_of(vis), pos, yaw, mat, mass, small, round, lying)


func _add_loose(vis: Node3D, size: Vector3, pos: Vector3, yaw: float, mat: StringName, mass: float, small: bool, round: bool, lying: bool = false) -> Loose:
	var l := Loose.create(vis, size, mat, mass, small, round)
	if lying:
		l.rotation = Vector3(0.0, yaw, PI * 0.5)
		l.position = pos + Vector3(0, size.x * 0.5 + 0.004, 0)
	else:
		l.rotation.y = yaw
		l.position = pos + Vector3(0, size.y * 0.5 + 0.004, 0)
	l.sleeping = true
	# Things that move are kept out of the rooms' reflection captures and out
	# of the still shadows of the window light.
	for g in l.find_children("*", "GeometryInstance3D", true, false):
		(g as GeometryInstance3D).layers = MOVING_LAYER
	_put(l)
	loose.append(l)
	return l


## A glass bottle stood where someone has to step: the cheapest alarm there is.
func _alarm_bottle(pos: Vector3) -> Loose:
	var l := _add_loose(Items.build_visual(&"bottle"), Vector3(0.072, 0.29, 0.072), pos, _rng.randf() * TAU, &"glass", 0.45, true, true)
	l.display_name = "Bottle"
	l.loud_scale = 1.15
	return l.as_item(&"bottle")


## One plant. They are drawn in beds (one draw call per variant per room), so
## this only notes where it stands.
func _plant(model: String, only: String, pos: Vector3, scale: float, _outside: bool = false, yaw: float = -1.0) -> void:
	if not _plants.has(_zone):
		_plants[_zone] = {}
	var beds: Dictionary = _plants[_zone]
	var key := model + "|" + only
	if not beds.has(key):
		beds[key] = []
	var turn := yaw if yaw >= 0.0 else _rng.randf() * TAU
	(beds[key] as Array).append(Transform3D(Basis(Vector3.UP, turn).scaled(Vector3.ONE * scale), pos))


func _flush_plants() -> void:
	for zone: StringName in _plants:
		_zone = zone
		var beds: Dictionary = _plants[zone]
		for key: String in beds:
			var bits := key.split("|")
			var piece := Props.plant_piece(bits[0], bits[1], 0.35 if zone == &"outside" else 0.45)
			if piece.is_empty():
				continue
			var spots: Array = beds[key]
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.mesh = piece.mesh
			mm.instance_count = spots.size()
			for i in spots.size():
				mm.set_instance_transform(i, (spots[i] as Transform3D) * (piece.xform as Transform3D))
			var mmi := MultiMeshInstance3D.new()
			mmi.multimesh = mm
			mmi.material_override = Mats.plant(bits[0])
			mmi.layers = SUN_LAYERS if zone == &"outside" else PLANT_LAYER
			mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if zone == &"outside" else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			_put(mmi)
	_plants.clear()


## Scatter plants of one species over a rectangle of floor.
func _scatter(model: String, variants: Array, rect: Rect2, y: float, count: int, scale_min: float, scale_max: float, outside: bool = false) -> void:
	for i in count:
		var p := Vector3(rect.position.x + _rng.randf() * rect.size.x, y, rect.position.y + _rng.randf() * rect.size.y)
		_plant(model, variants[_rng.randi() % variants.size()], p, _rng.randf_range(scale_min, scale_max), outside)


func _door(id: StringName, hinge: Vector3, base_yaw: float, width: float, portal_id: StringName, mat: StringName = &"door") -> Draggable:
	var d := Draggable.new()
	d.name = "Door_" + String(id)
	d.mode = Draggable.Mode.HINGE
	d.display_name = "Door"
	d.position = hinge
	d.base_yaw = base_yaw
	d.leaf_size = Vector3(width, 2.08, 0.05)
	d.max_value = 1.75
	_prop(d, &"wood", [&"heavy"], &"intact")
	_leaf_mesh(d, d.leaf_size, mat)
	# Raised panels, a kick plate and a handle on each face.
	for side in [-1.0, 1.0]:
		for panel in [[0.5, 0.62], [1.25, 0.55]]:
			var pm := MeshInstance3D.new()
			var pmesh := BoxMesh.new()
			pmesh.size = Vector3(width - 0.26, panel[1], 0.012)
			pm.mesh = pmesh
			pm.material_override = Mats.get_mat(mat)
			pm.set_instance_shader_parameter(&"seed", _rng.randf() * 50.0)
			pm.position = Vector3(width * 0.5, panel[0] + panel[1] * 0.5 - 0.1, side * 0.03)
			d.add_child(pm)
		var plate := MeshInstance3D.new()
		var plate_mesh := BoxMesh.new()
		plate_mesh.size = Vector3(width - 0.06, 0.2, 0.008)
		plate.mesh = plate_mesh
		plate.material_override = Mats.get_mat(&"metal")
		plate.position = Vector3(width * 0.5, 0.13, side * 0.028)
		d.add_child(plate)
		var handle := MeshInstance3D.new()
		var hm := BoxMesh.new()
		hm.size = Vector3(0.13, 0.025, 0.05)
		handle.mesh = hm
		handle.material_override = Mats.get_mat(&"metal")
		handle.position = Vector3(width * 0.88, 1.0, side * 0.05)
		d.add_child(handle)
	if graph.portals.has(portal_id):
		d.portal = graph.portals[portal_id]
	add_child(d)
	doors[id] = d
	draggables.append(d)
	return d


func _leaf_mesh(d: Draggable, size: Vector3, mat: StringName) -> void:
	var mi := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	mi.mesh = mesh
	mi.material_override = Mats.get_mat(mat)
	mi.set_instance_shader_parameter(&"seed", _rng.randf() * 50.0)
	mi.position = Vector3(size.x * 0.5, size.y * 0.5, 0.0)
	d.add_child(mi)
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	cs.shape = shape
	cs.position = mi.position
	d.add_child(cs)


## A drawer tray that pulls out along `base_yaw` (0 = towards +Z).
func _drawer(front_center: Vector3, base_yaw: float, width: float, depth: float, height: float, items: Array) -> Draggable:
	var d := Draggable.new()
	d.name = "Drawer"
	d.mode = Draggable.Mode.SLIDE
	d.display_name = "Drawer"
	d.position = front_center
	d.base_yaw = base_yaw
	d.slide_axis = Basis(Vector3.UP, base_yaw) * Vector3.BACK
	d.leaf_size = Vector3(width, height, 0.03)
	d.min_value = 0.0
	d.max_value = depth * 0.82
	d.quiet_speed = 0.32
	d.loud_speed = 1.6
	d.min_loudness = 6.0
	d.max_loudness = 40.0
	d.friction = 7.0
	d.loop_clip = &"slide_loop"
	_prop(d, &"wood", [&"container"], &"intact")
	var parts := [
		[Vector3(width + 0.03, height, 0.03), Vector3(0, height * 0.5, 0.0), true],            # front
		[Vector3(width, 0.02, depth), Vector3(0, 0.01, -depth * 0.5), true],                   # bottom
		[Vector3(0.02, height * 0.75, depth), Vector3(-width * 0.5, height * 0.375, -depth * 0.5), false],
		[Vector3(0.02, height * 0.75, depth), Vector3(width * 0.5, height * 0.375, -depth * 0.5), false],
		[Vector3(width, height * 0.75, 0.02), Vector3(0, height * 0.375, -depth), false],
	]
	for part: Array in parts:
		var mi := MeshInstance3D.new()
		var mesh := BoxMesh.new()
		mesh.size = part[0]
		mi.mesh = mesh
		mi.material_override = Mats.get_mat(&"wood_pale")
		mi.position = part[1]
		d.add_child(mi)
		if part[2]:
			var cs := CollisionShape3D.new()
			var shape := BoxShape3D.new()
			shape.size = part[0]
			cs.shape = shape
			cs.position = part[1]
			d.add_child(cs)
	var knob := MeshInstance3D.new()
	var km := BoxMesh.new()
	km.size = Vector3(0.14, 0.03, 0.04)
	knob.mesh = km
	knob.material_override = Mats.get_mat(&"metal")
	knob.position = Vector3(0, height * 0.55, 0.03)
	d.add_child(knob)
	var n := items.size()
	for i in n:
		var x := (float(i) - float(n - 1) * 0.5) * (width / float(maxi(n, 1))) * 0.8
		_item(items[i], Vector3(x, 0.025, -depth * 0.45), _rng.randf() * TAU, d)
	d.solid = false   # drawers never block movement
	add_child(d)
	draggables.append(d)
	return d


## A window boarded up from the inside: daylight in the gaps, blades of it
## hanging in the dust. `normal` points into the room.
func _window(center: Vector3, normal: Vector3, width: float, height: float, light_energy: float = 0.0, beams: bool = true, boards: bool = true) -> void:
	var frame := Basis.looking_at(-normal, Vector3.UP)     # local +Z = into the room
	var right := frame.x
	var root := Node3D.new()
	root.transform = Transform3D(frame, center)
	_put(root)
	var glow := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2(width, height)
	glow.mesh = quad
	glow.material_override = Mats.get_mat(&"daylight")
	glow.set_instance_shader_parameter(&"seed", _rng.randf() * 20.0)
	glow.position.z = 0.004
	glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(glow)
	# Boards: uneven, never quite level, with gaps between them.
	var place := Transform3D(frame, center)
	var y := -height * 0.5
	while boards and y < height * 0.5 - 0.05:
		var bh := _rng.randf_range(0.17, 0.26)
		var local := Transform3D(Basis(Vector3.BACK, _rng.randf_range(-0.035, 0.035)), Vector3(_rng.randf_range(-0.05, 0.05), y + bh * 0.5, 0.03))
		_trim_at(place * local, Vector3(width + _rng.randf_range(0.1, 0.3), bh, 0.024), &"wood")
		y += bh + _rng.randf_range(0.035, 0.08)
	for edge in [[Vector3(0, height * 0.5 + 0.04, 0.02), Vector3(width + 0.16, 0.08, 0.04)], [Vector3(0, -height * 0.5 - 0.04, 0.03), Vector3(width + 0.22, 0.08, 0.07)],
			[Vector3(-width * 0.5 - 0.04, 0, 0.02), Vector3(0.08, height, 0.04)], [Vector3(width * 0.5 + 0.04, 0, 0.02), Vector3(0.08, height, 0.04)]]:
		_trim_at(place * Transform3D(Basis.IDENTITY, edge[0]), edge[1], &"door")
	if not boards:
		# A plain casement: two leaves of three panes each.
		for x: float in [-width * 0.25, 0.0, width * 0.25]:
			_trim_at(place * Transform3D(Basis.IDENTITY, Vector3(x, 0, 0.022)), Vector3(0.07 if x == 0.0 else 0.028, height, 0.036), &"casing")
		for k in 3:
			_trim_at(place * Transform3D(Basis.IDENTITY, Vector3(0, -height * 0.5 + height * (k + 0.6) / 3.2, 0.022)), Vector3(width, 0.028, 0.03), &"casing")
	# The beam: where it lands, and the dust it lights on the way.
	var dir := (normal + Vector3.DOWN * 0.62 + right * _rng.randf_range(-0.12, 0.12)).normalized()
	var length := clampf(fposmod(center.y, UP) / maxf(-dir.y, 0.1), 1.5, 4.0)
	for roll in ([0.0, 0.9] if beams else []):
		var shaft := MeshInstance3D.new()
		var sq := QuadMesh.new()
		sq.size = Vector2(height * 0.8, length)
		shaft.mesh = sq
		shaft.material_override = Mats.get_mat(&"blades")
		shaft.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		# Quad +Y runs back up the beam; its width is the window's height.
		var up := -dir
		var side := right.cross(up).normalized().rotated(up, roll)
		var face := side.cross(up).normalized()
		shaft.transform = Transform3D(Basis(side, up, face), center + normal * 0.06 + dir * length * 0.5)
		_put(shaft)
	window_spots.append({"center": center, "normal": normal, "size": Vector2(width, height), "dir": dir, "power": light_energy, "color": Color(0.86, 0.94, 0.86), "boards": boards})
	if light_energy > 0.0 and baked == null and not for_baking:
		var lamp := SpotLight3D.new()
		lamp.position = center + normal * 0.1
		lamp.basis = Basis.looking_at(dir, Vector3.UP)
		lamp.spot_range = 5.0
		lamp.spot_angle = 30.0
		lamp.spot_angle_attenuation = 0.7
		lamp.spot_attenuation = 0.8
		lamp.light_color = Color(0.86, 0.94, 0.86)
		lamp.light_energy = light_energy
		lamp.light_specular = 0.6
		# A projector only works on a light that casts shadows; these are still,
		# so their shadow maps are only redrawn when something moves through.
		lamp.shadow_enabled = true
		lamp.shadow_bias = 0.08
		lamp.shadow_blur = 1.5
		lamp.light_projector = load("res://assets/textures/cookie/slats.png")
		_put(lamp)
		_day_lights.append([lamp, light_energy])


# ---------------------------------------------------------------- shell

func _build_shell() -> void:
	# Ground floor, one piece per room.
	_floor_piece(&"lobby", -0.1, 8.0, 9.0, 14.1, &"floor")
	_floor_piece(&"corridor", -0.1, 5.5, 16.1, 8.0, &"floor")
	_floor_piece(&"exam", -0.1, -0.1, 6.0, 5.5, &"floor")
	_floor_piece(&"stairs", 6.0, -0.1, 10.0, 5.5, &"floor")
	_floor_piece(&"store", 10.0, -0.1, 16.1, 5.5, &"floor")
	_floor_piece(&"kitchen", 9.0, 8.0, 16.1, 14.1, &"floor_kitchen")

	# Outer walls: facade outside, plaster inside.
	var entry := [Vector3(3.95, 5.05, 2.1)]
	_wall_x(14.0, -0.1, 16.1, 0.0, 6.4, &"facade", entry, SUN_LAYERS, 0.1, 0.05)
	_wall_x(14.0, 0.0, 9.0, 0.0, 6.4, &"wall", entry, 1, 0.1, -0.05)
	_wall_x(14.0, 9.0, 16.0, 0.0, 3.1, &"wall_kitchen", [], 1, 0.1, -0.05)
	_wall_x(14.0, 9.0, 16.0, 3.1, 6.4, &"wall_living", [], 1, 0.1, -0.05)
	_wall_x(0.0, -0.1, 10.0, 0.0, 6.4, &"wall")
	_wall_x(0.0, 10.0, 16.1, 0.0, 3.1, &"wall")
	_wall_x(0.0, 10.0, 16.1, 3.1, 6.4, &"wall_bedroom")
	_wall_z(0.0, 0.0, 14.0, 0.0, 6.4, &"facade", [], SUN_LAYERS, 0.1, -0.05)
	_wall_z(0.0, 0.0, 5.5, 0.0, UP, &"wall", [], 1, 0.1, 0.05)
	_wall_z(0.0, 0.0, 5.5, UP, 6.4, &"wall_ward", [], 1, 0.1, 0.05)
	_wall_z(0.0, 5.5, 14.0, 0.0, 6.4, &"wall", [], 1, 0.1, 0.05)
	_wall_z(16.0, 0.0, 14.0, 0.0, 6.4, &"facade", [], SUN_LAYERS, 0.1, 0.05)
	_wall_z(16.0, 0.0, 8.0, 0.0, 3.1, &"wall", [], 1, 0.1, -0.05)
	_wall_z(16.0, 0.0, 5.5, 3.1, 6.4, &"wall_bedroom", [], 1, 0.1, -0.05)
	_wall_z(16.0, 5.5, 8.0, 3.1, 6.4, &"wall_flat", [], 1, 0.1, -0.05)
	_wall_z(16.0, 8.0, 14.0, 0.0, 3.1, &"wall_kitchen", [], 1, 0.1, -0.05)
	_wall_z(16.0, 8.0, 14.0, 3.1, 6.4, &"wall_living", [], 1, 0.1, -0.05)

	# Corridor walls (ground).
	_wall_x(8.0, 0.1, 9.0, 0.0, H, &"wall", [Vector3(2.5, 4.5, 2.4)])
	_wall_x(8.0, 9.0, 15.9, 0.0, H, &"wall", [Vector3(11.0, 12.1, 2.1)], 1, 0.1, -0.05)
	_wall_x(8.0, 9.0, 15.9, 0.0, H, &"wall_kitchen", [Vector3(11.0, 12.1, 2.1)], 1, 0.1, 0.05)
	_wall_x(5.5, 0.1, 15.9, 0.0, H, &"wall", [Vector3(2.4, 3.6, 2.1), Vector3(6.2, 9.8, 2.6), Vector3(12.5, 13.6, 2.1)])
	_zone = &"corridor"
	_frame_x(8.0, 2.5, 4.5, 2.4)
	_frame_x(8.0, 11.0, 12.1, 2.1)
	_frame_x(5.5, 2.4, 3.6, 2.1)
	_frame_x(5.5, 6.2, 9.8, 2.6)
	_frame_x(5.5, 12.5, 13.6, 2.1)
	_zone = &"lobby"
	_frame_x(14.0, 3.95, 5.05, 2.1, 0.0, &"casing", SUN_LAYERS)
	# Room dividers.
	_wall_z(9.0, 8.1, 13.9, 0.0, 6.4, &"wall", [], 1, 0.1, -0.05)
	_wall_z(9.0, 8.1, 13.9, 0.0, 3.1, &"wall_kitchen", [], 1, 0.1, 0.05)
	_wall_z(9.0, 8.1, 13.9, 3.1, 6.4, &"wall_living", [], 1, 0.1, 0.05)
	_wall_z(6.0, 0.1, 5.4, 0.0, UP, &"wall")
	_wall_z(6.0, 0.1, 5.4, UP, TOP, &"wall_ward", [], 1, 0.1, -0.05)
	_wall_z(6.0, 0.1, 5.4, UP, TOP, &"wall", [], 1, 0.1, 0.05)
	_wall_z(10.0, 0.1, 5.4, 0.0, 3.1, &"wall")
	_wall_z(10.0, 0.1, 5.4, 3.1, TOP, &"wall", [], 1, 0.1, -0.05)
	_wall_z(10.0, 0.1, 5.4, 3.1, TOP, &"wall_bedroom", [], 1, 0.1, 0.05)
	_wall_z(8.0, 1.15, 5.4, 0.0, UP + 1.0, &"wall")

	# Upper storey walls.
	_wall_x(5.5, 0.1, 6.0, UP, TOP, &"wall_ward", [Vector3(2.4, 3.6, 2.1)])
	_zone = &"upper"
	_frame_x(5.5, 2.4, 3.6, 2.1, UP)
	_box(Vector3(6.0, UP, 5.45), Vector3(8.0, UP + 1.0, 5.55), &"wood")              # guard over the stair hole
	# The apartment: papered walls inside, clinic plaster on the hall side.
	_wall_x(5.5, 10.0, 15.9, UP, TOP, &"wall_flat", [Vector3(11.5, 12.6, 2.1)], 1, 0.1, 0.05)
	_wall_x(5.5, 10.0, 15.9, UP, TOP, &"wall_bedroom", [Vector3(11.5, 12.6, 2.1)], 1, 0.1, -0.05)
	_wall_x(8.0, 9.0, 10.2, H, 6.4, &"wall", [], 1, 0.1, -0.05)
	_wall_x(8.0, 10.2, 15.9, H, 6.4, &"wall_flat", [Vector3(11.0, 12.1, 2.3)], 1, 0.1, -0.05)
	_wall_x(8.0, 9.0, 15.9, H, 6.4, &"wall_living", [Vector3(11.0, 12.1, 2.3)], 1, 0.1, 0.05)
	_wall_z(10.2, 5.6, 7.9, UP, TOP, &"wall", [Vector3(6.2, 7.3, 2.1)], 1, 0.1, -0.05)
	_wall_z(10.2, 5.6, 7.9, UP, TOP, &"wall_flat", [Vector3(6.2, 7.3, 2.1)], 1, 0.1, 0.05)
	_frame_x(10.2, 6.2, 7.3, 2.1, UP, &"casing", 1, true)
	_frame_x(8.0, 11.0, 12.1, 2.1, UP)
	_frame_x(5.5, 11.5, 12.6, 2.1, UP)
	# Balcony rail over the lobby: see-through, so whatever walks up there shows.
	_blocker(Vector3(0.1, UP, 7.95), Vector3(9.0, UP + 1.05, 8.05))
	_zone = &"lobby"
	_trim(Vector3(0.1, UP + 0.98, 7.96), Vector3(9.0, UP + 1.05, 8.04), &"wood")
	_trim(Vector3(0.1, UP, 7.96), Vector3(9.0, UP + 0.06, 8.04), &"wood")
	for i in 20:
		_trim(Vector3(0.3 + i * 0.45, UP, 7.98), Vector3(0.34 + i * 0.45, UP + 1.0, 8.02), &"metal")

	# Floor slabs between storeys.
	_slab(&"upper_hall", 0.0, 5.4, 16.0, 8.1)     # corridor ceiling / upper hall floor
	_slab(&"ward", 0.0, 0.0, 6.0, 5.4)            # exam ceiling / ward floor
	_slab(&"store_roof", 10.0, 0.0, 16.0, 5.4)    # store ceiling
	_slab(&"kitchen_roof", 9.0, 8.1, 16.0, 14.0)  # kitchen ceiling
	_slab(&"landing", 6.0, 0.0, 10.0, 1.15)       # stair landing
	_slab(&"walkway", 8.0, 1.15, 10.0, 5.4)       # walkway beside the stair hole

	# Roof with the shattered skylight over the lobby.
	_shell_box(Vector3(-0.1, TOP, -0.1), Vector3(16.1, TOP + 0.2, 10.0), &"ceiling", true, 1)
	_shell_box(Vector3(-0.1, TOP, 12.5), Vector3(16.1, TOP + 0.2, 14.1), &"ceiling", true, 1)
	_shell_box(Vector3(-0.1, TOP, 10.0), Vector3(3.0, TOP + 0.2, 12.5), &"ceiling", true, 1)
	_shell_box(Vector3(6.0, TOP, 10.0), Vector3(16.1, TOP + 0.2, 12.5), &"ceiling", true, 1)
	for i in 3:
		_trim(Vector3(3.0 + (i + 1) * 0.75, TOP + 0.05, 10.0), Vector3(3.06 + (i + 1) * 0.75, TOP + 0.12, 12.5), &"metal")
	_trim(Vector3(3.0, TOP + 0.05, 11.2), Vector3(6.0, TOP + 0.12, 11.26), &"metal")


func _build_stairs() -> void:
	_zone = &"stairs"
	# One smooth ramp to walk on, visual steps on top.
	var rise := UP
	var z_bottom := 5.4
	var z_top := 1.15
	var run := z_bottom - z_top
	var length := sqrt(run * run + rise * rise)
	var angle := atan2(rise, run)
	var body := StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(1.8, 0.2, length)
	cs.shape = shape
	body.add_child(cs)
	body.rotation.x = angle
	var normal := Vector3(0, cos(angle), sin(angle))
	body.position = Vector3(7.0, rise * 0.5, (z_bottom + z_top) * 0.5) - normal * 0.1
	body.add_to_group(&"nav")
	add_child(body)
	var steps := 16
	for i in steps:
		var z0 := z_bottom - run * float(i) / steps
		var z1 := z_bottom - run * float(i + 1) / steps
		_trim(Vector3(6.1, 0.0, z1), Vector3(7.9, rise * float(i + 1) / steps - 0.03, z0), &"concrete")
	# A handrail on the open side.
	_trim_at(Transform3D(Basis(Vector3.RIGHT, angle), Vector3(6.17, rise * 0.5 + 0.95, (z_bottom + z_top) * 0.5)), Vector3(0.05, 0.05, length), &"metal")
	for i in 5:
		var f := (float(i) + 0.5) / 5.0
		_trim(Vector3(6.155, rise * f, z_bottom - run * f - 0.015), Vector3(6.185, rise * f + 0.95, z_bottom - run * f + 0.015), &"metal")
	_scatter("weed_plant_02", WEEDS, Rect2(8.2, 1.8, 1.6, 3.4), 0.0, 5, 0.9, 1.5)
	_scatter("shrub_sorrel_01", SORRELS, Rect2(8.2, 0.3, 1.6, 5.0), 0.0, 6, 1.5, 2.4)


func _build_doors() -> void:
	entry_door = _door(&"entry", Vector3(3.95, 0.0, 14.0), 0.0, 1.1, &"entry")
	entry_door.auto_close = 1.15
	entry_door.resistance = 1.25
	entry_door.display_name = "Front door"
	entry_door.pitch = 0.85
	# Nobody stopped to shut the apartment's front door.
	var flat := _door(&"flat_front", Vector3(10.2, UP, 7.3), PI * 0.5, 1.1, &"flat_front", &"door_pale")
	flat.display_name = "Apartment door"
	flat.value = 0.3
	flat._apply()
	_door(&"flat_living", Vector3(12.1, UP, 8.0), PI, 1.1, &"flat_living", &"door_pale").display_name = "Living room door"
	_door(&"flat_bed", Vector3(11.5, UP, 5.5), 0.0, 1.1, &"flat_bed", &"door_pale").display_name = "Bedroom door"
	var kitchen := _door(&"kitchen", Vector3(12.1, 0.0, 8.0), PI, 1.1, &"corridor_kitchen", &"door_pale")
	kitchen.display_name = "Kitchen door"
	var store := _door(&"store", Vector3(12.5, 0.0, 5.5), 0.0, 1.1, &"corridor_store")
	store.display_name = "Storeroom door"
	store.locked = true
	store.key_item = &"keys"
	store.unlocked.connect(func() -> void: (graph.rooms[&"store"] as RoomGraph.Room).wanderable = true)


# ---------------------------------------------------------------- rooms

func _build_lobby() -> void:
	_zone = &"lobby"
	# Reception desk: public side faces the entrance, staff side faces north.
	_box(Vector3(5.74, 0.98, 9.36), Vector3(8.26, 1.035, 10.16), &"wood_pale")  # top
	_box(Vector3(5.8, 0.0, 10.04), Vector3(8.2, 0.98, 10.1), &"wood")           # public panel
	_box(Vector3(5.8, 0.0, 9.4), Vector3(5.86, 0.98, 10.04), &"wood")
	_box(Vector3(8.14, 0.0, 9.4), Vector3(8.2, 0.98, 10.04), &"wood")
	for i in 6:
		_trim(Vector3(5.84 + i * 0.46, 0.06, 10.1), Vector3(5.9 + i * 0.46, 0.94, 10.114), &"door")
	_trim(Vector3(5.78, 0.0, 10.1), Vector3(8.22, 0.07, 10.125), &"metal")
	_box(Vector3(6.1, 0.0, 9.42), Vector3(7.0, 0.6, 10.0), &"wood_pale")        # pedestal under the drawer
	_drawer(Vector3(6.55, 0.63, 9.42), PI, 0.8, 0.55, 0.3, [&"battery", &"bandage"])
	_item(&"keys", Vector3(6.35, 1.04, 9.78), 0.6)
	_item(&"note_reception", Vector3(7.55, 1.04, 9.8), 0.2)
	_deco(Props.build("clipboard"), Transform3D(Basis(Vector3.UP, 0.4), Vector3(7.05, 1.036, 9.7)))
	_loose("SchoolChair_01", Vector3(7.45, 0, 8.85), 0.3, &"plastic", 4.0, false)

	# Waiting chairs where the bench used to be, a dead set in the corner.
	_loose("SchoolChair_01", Vector3(0.5, 0, 9.5), PI * 0.5, &"plastic", 4.0, false)
	_loose("SchoolChair_01", Vector3(0.52, 0, 10.2), PI * 0.5 + 0.1, &"plastic", 4.0, false)
	_loose("SchoolChair_01", Vector3(1.5, 0, 11.3), 2.2, &"plastic", 4.0, false, false, "", 0.0, true)
	_model("wooden_crate_01", Vector3(8.35, 0, 8.6), 0.15)
	_deco(Props.build("Television_01"), Transform3D(Basis(Vector3.UP, -0.35), Vector3(8.35, 0.35, 8.6)))
	_deco(Props.build("wall_clock"), Transform3D(Basis.IDENTITY, Vector3(7.0, 2.25, 8.105)))
	_model("trashbag", Vector3(8.45, 0, 13.4), 0.7)

	# Rubble from the skylight and a sapling growing towards it.
	_rubble(Vector3(6.75, 0, 12.7), Vector3(1.1, 0.35, 1.0), 0.3)
	_rubble(Vector3(7.05, 0.3, 12.9), Vector3(0.8, 0.3, 0.7), -0.5)
	_rubble(Vector3(2.45, 0, 13.25), Vector3(0.9, 0.25, 0.7), 0.2)
	_tree(Vector3(3.3, 0.0, 10.55), 4.4, 0.05, false)

	_surface(2.6, 11.9, 6.4, 13.9, &"leaves")
	_surface(3.6, 10.1, 5.5, 11.7, &"glass")
	_puddle(&"lobby", Vector2(4.6, 11.0), Vector2(1.25, 0.85))
	_litter(Rect2(1.5, 10.5, 6.0, 3.4), 420, false)
	_litter(Rect2(0.2, 8.2, 8.6, 5.7), 240, false)
	_shards(Rect2(3.6, 10.1, 1.9, 1.6), 260)
	# What grows where the light falls.
	_scatter("fern_02", FERNS, Rect2(2.4, 9.7, 3.0, 2.6), 0.0, 5, 0.55, 0.95)
	_scatter("fern_02", FERNS, Rect2(0.3, 12.2, 3.2, 1.5), 0.0, 3, 0.7, 1.1)
	_scatter("nettle_plant", NETTLES, Rect2(0.3, 12.7, 3.3, 1.1), 0.0, 7, 2.4, 3.6)
	_scatter("nettle_plant", NETTLES, Rect2(5.4, 12.9, 3.3, 0.9), 0.0, 6, 2.2, 3.4)
	_scatter("weed_plant_02", WEEDS, Rect2(0.3, 8.3, 8.4, 5.5), 0.0, 14, 0.9, 1.7)
	_scatter("shrub_03", SHRUBS, Rect2(1.6, 11.6, 5.6, 2.2), 0.0, 5, 0.9, 1.6)
	_scatter("shrub_sorrel_01", SORRELS, Rect2(2.2, 9.4, 4.8, 4.2), 0.0, 14, 1.6, 2.6)
	# Growth spilling over the balcony, around the door and down the walls.
	for i in 9:
		_strand(Vector3(0.6 + i * 0.95 + _rng.randf() * 0.3, UP + 0.1, 8.12), _rng.randf_range(0.8, 2.3), false)
	for i in 5:
		_strand(Vector3(3.2 + i * 0.6, TOP, 10.1 + _rng.randf() * 2.3), _rng.randf_range(1.0, 2.8), false)
	_ivy(Vector3(0.11, 0.3, 9.0), Vector3(0, 0, 4.5), Vector3(0, 4.5, 0), Vector3.RIGHT, 170, false)
	_ivy(Vector3(1.0, 2.5, 13.89), Vector3(6.5, 0, 0), Vector3(0, 3.2, 0), Vector3.FORWARD, 150, false)
	_ivy(Vector3(8.89, 0.2, 10.6), Vector3(0, 0, 3.0), Vector3(0, 3.6, 0), Vector3.LEFT, 110, false)

	# The lobby's own windows.
	_window(Vector3(1.95, 1.65, 13.895), Vector3.FORWARD, 1.5, 1.3, 2.2)
	_window(Vector3(7.75, 1.65, 13.895), Vector3.FORWARD, 1.5, 1.3)
	for wx in [1.95, 4.75, 7.75]:
		_window(Vector3(wx, UP + 1.45, 13.895), Vector3.FORWARD, 1.5, 1.3, 0.0, false)

	# Light shaft under the skylight, the dust in it, and what drifts down.
	for yaw in [0.0, PI * 0.5]:
		var shaft := MeshInstance3D.new()
		var quad := QuadMesh.new()
		quad.size = Vector2(2.6, TOP)
		shaft.mesh = quad
		shaft.material_override = Mats.get_mat(&"shaft")
		shaft.position = Vector3(4.5, TOP * 0.5, 11.25)
		shaft.rotation.y = yaw
		shaft.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_put(shaft)
	var motes := dust_emitter(40, Vector3(1.1, 2.6, 1.0), 9.0)
	motes.position = Vector3(4.5, 3.0, 11.25)
	motes.one_shot = false
	motes.gravity = Vector3(0, -0.02, 0)
	motes.preprocess = 6.0
	_put(motes)
	motes.emitting = true
	_leaf_fall = CPUParticles3D.new()
	_leaf_fall.amount = 5
	_leaf_fall.lifetime = 7.6
	_leaf_fall.preprocess = 5.0
	_leaf_fall.randomness = 1.0
	_leaf_fall.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	_leaf_fall.emission_box_extents = Vector3(1.2, 0.05, 1.0)
	_leaf_fall.direction = Vector3.DOWN
	_leaf_fall.spread = 14.0
	_leaf_fall.initial_velocity_min = 0.5
	_leaf_fall.initial_velocity_max = 0.8
	_leaf_fall.gravity = Vector3(0.05, -0.06, 0.02)
	_leaf_fall.angle_min = 0.0
	_leaf_fall.angle_max = 360.0
	_leaf_fall.angular_velocity_min = -90.0
	_leaf_fall.angular_velocity_max = 90.0
	_leaf_fall.anim_offset_min = 0.0
	_leaf_fall.anim_offset_max = 1.0
	var leaf_quad := QuadMesh.new()
	leaf_quad.size = Vector2(0.085, 0.085)
	leaf_quad.material = Mats.get_mat(&"falling_leaf")
	_leaf_fall.mesh = leaf_quad
	_leaf_fall.position = Vector3(4.5, TOP + 0.1, 11.25)
	_leaf_fall.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_put(_leaf_fall)


## The apartment upstairs. Its walls are in _build_shell; the life in it, and
## the hour it was left in, belong to dress_flat.gd.
func _build_flat() -> void:
	_zone = &"flat_living"
	_window(Vector3(11.35, UP + 1.45, 13.895), Vector3.FORWARD, 1.5, 1.7, 3.0, true, false)
	_window(Vector3(14.35, UP + 1.45, 13.895), Vector3.FORWARD, 1.5, 1.7, 3.0, true, false)
	_window(Vector3(15.895, UP + 1.45, 10.9), Vector3.LEFT, 1.5, 1.7, 2.4, true, false)
	_zone = &"flat_bed"
	_window(Vector3(13.0, UP + 1.45, 0.105), Vector3.BACK, 1.4, 1.7, 2.6, true, false)


func _build_corridor() -> void:
	_zone = &"corridor"
	# A wheelchair left at the dead end, against the light.
	var chair := _loose("wheelchair_01", Vector3(14.5, 0, 6.6), -PI * 0.5 + 0.35, &"metal", 14.0, false)
	chair.display_name = "Wheelchair"
	_model("wooden_crate_01", Vector3(0.72, 0, 7.5), 0.1)
	_model("wooden_crate_01", Vector3(0.6, 0.35, 7.52), -0.25, true, "", 0.0, false)
	_item(&"bottle", Vector3(0.7, 0.7, 7.5), 0.4)
	_model("utility_box_01", Vector3(14.75, 0.85, 5.815), 0.0)
	_deco(Props.build("fire_alarm"), Transform3D(Basis.IDENTITY, Vector3(5.2, 1.45, 5.606)))
	var ext := _loose("korean_fire_extinguisher_01", Vector3(5.2, 0, 5.84), 0.2, &"metal", 5.0, true)
	ext.display_name = "Extinguisher"
	ext.loud_scale = 1.3
	_deco(Props.build("vintage_crutches_01"), Transform3D(Basis(Vector3.UP, 0.1) * Basis(Vector3.RIGHT, -0.12), Vector3(4.15, 0, 5.78)))
	_model("trashbag", Vector3(9.35, 0, 7.6), 2.0)
	_loose("can_rusted", Vector3(6.1, 0, 7.5), 0.0, &"metal", 0.15, true, true)
	_loose("can_rusted", Vector3(12.9, 0, 5.9), 0.0, &"metal", 0.15, true, true, "", 0.0, true)
	# The bones of the building: pillars against the walls carrying beams.
	for x: float in [1.6, 5.6, 10.4, 14.15]:
		_box(Vector3(x - 0.14, 0.0, 5.6), Vector3(x + 0.14, H, 5.7), &"wall")
		_box(Vector3(x - 0.14, 0.0, 7.8), Vector3(x + 0.14, H, 7.9), &"wall")
		_box(Vector3(x - 0.14, 2.7, 5.7), Vector3(x + 0.14, H, 7.8), &"ceiling", true, 1, false)
		_drape(Vector3(x - 0.15, 2.72, 5.7), Vector3(x - 0.15, 2.72, 6.5), 9, 1.1)
		_drape(Vector3(x - 0.15, 2.72, 7.1), Vector3(x - 0.15, 2.72, 7.8), 9, 1.3)
		_ivy(Vector3(x - 0.14, 0.05, 5.71), Vector3(0.28, 0, 0), Vector3(0, 2.9, 0), Vector3.BACK, 26, false)
		_ivy(Vector3(x - 0.14, 0.05, 7.79), Vector3(0.28, 0, 0), Vector3(0, 2.9, 0), Vector3.FORWARD, 30, false)
	for run: Array in [[0.1, 1.46, 5.6], [1.74, 2.27, 5.6], [3.73, 5.46, 5.6], [10.0, 10.26, 5.6], [10.54, 12.36, 5.6], [14.29, 15.9, 5.6]]:
		_skirting(Vector3(run[0], 0, run[2]), Vector3(run[1], 0, run[2]), Vector3.BACK)
	for run: Array in [[0.1, 1.46, 7.9], [1.74, 2.36, 7.9], [4.64, 5.46, 7.9], [5.74, 10.26, 7.9], [12.24, 14.01, 7.9], [14.29, 15.9, 7.9]]:
		_skirting(Vector3(run[0], 0, run[2]), Vector3(run[1], 0, run[2]), Vector3.FORWARD)
	# Over the doorways the ivy has come through from the lobby.
	_drape(Vector3(2.4, 2.56, 7.86), Vector3(4.6, 2.56, 7.86), 34, 1.0)
	_drape(Vector3(6.2, 2.74, 5.66), Vector3(9.8, 2.74, 5.66), 26, 0.9)
	_drape(Vector3(2.3, 2.24, 5.66), Vector3(3.7, 2.24, 5.66), 14, 0.7)
	_drift(Rect2(0.15, 7.2, 2.2, 0.68), 240, 0.1, Vector3.BACK)
	_drift(Rect2(4.6, 7.15, 5.6, 0.73), 420, 0.12, Vector3.BACK)
	_drift(Rect2(3.7, 5.62, 2.5, 0.6), 240, 0.1, Vector3.FORWARD)
	_drift(Rect2(9.8, 5.62, 2.6, 0.6), 230, 0.1, Vector3.FORWARD)
	for d: Array in [[Vector3(5.15, 0.02, 7.45), 0.3], [Vector3(6.9, 0.03, 7.6), 2.0], [Vector3(10.1, 0.02, 5.95), 1.1], [Vector3(1.9, 0.02, 7.5), 2.7]]:
		_deco(Props.build("dry_branches_medium_01", ["_01_a", "_01_b", "_01_c"][_rng.randi() % 3]), Transform3D(Basis(Vector3.UP, d[1]), d[0]))
	# What is left of the lighting, and the pipes that fed the radiators.
	var fittings := ["lights_a", "lights_c", "lights_e", "lights_f"]
	for i in 4:
		var fx: float = [3.5, 7.6, 11.6, 15.0][i]
		var vis := Props.build("mounted_fluorescent_lights", fittings[i])
		if i == 2:
			# One end has let go of the ceiling.
			_deco(vis, Transform3D(Basis(Vector3.UP, 0.15) * Basis(Vector3.BACK, -0.5), Vector3(fx, H - 0.28, 6.75)))
		else:
			_deco(vis, Transform3D(Basis(Vector3.UP, _rng.randf_range(-0.04, 0.04)), Vector3(fx, H - 0.045, 6.75)))
	for i in 5:
		var pipe := Props.build("modular_industrial_pipes_01", "pipe02")
		_deco(pipe, Transform3D(Basis(Vector3.BACK, -PI * 0.5), Vector3(4.7 + i * 1.95, 2.72, 7.77)))

	# Broken glass in front of the kitchen door; a quiet lane runs along the far wall.
	_surface(10.2, 6.45, 12.9, 7.9, &"glass")
	_shards(Rect2(10.2, 6.45, 2.7, 1.45), 170)
	_surface(6.6, 6.0, 8.6, 7.6, &"water")
	_puddle(&"corridor", Vector2(7.6, 6.8), Vector2(1.05, 0.8))
	_surface(13.0, 6.5, 14.5, 7.4, &"water")
	_puddle(&"corridor", Vector2(13.75, 6.95), Vector2(0.8, 0.5))
	_surface(0.2, 5.7, 2.4, 6.85, &"leaves")
	_litter(Rect2(0.2, 5.7, 2.4, 1.2), 150, false)
	_litter(Rect2(0.2, 5.6, 15.6, 2.3), 170, false)
	for x in [1.2, 5.0, 9.4, 13.3, 15.2]:
		_strand(Vector3(x, H, 5.9 + _rng.randf() * 1.8), _rng.randf_range(0.5, 1.5), false)
	_ivy(Vector3(5.8, 0.1, 7.89), Vector3(4.4, 0, 0), Vector3(0, 2.8, 0), Vector3.FORWARD, 300, false)
	_ivy(Vector3(3.8, 0.1, 5.61), Vector3(1.6, 0, 0), Vector3(0, 2.8, 0), Vector3.BACK, 110, false)
	_ivy(Vector3(14.0, 0.1, 5.61), Vector3(1.8, 0, 0), Vector3(0, 2.7, 0), Vector3.BACK, 60, false)
	_scatter("weed_plant_02", WEEDS, Rect2(0.2, 5.65, 15.6, 0.45), 0.0, 9, 0.9, 1.5)
	_scatter("weed_plant_02", WEEDS, Rect2(0.2, 7.45, 15.6, 0.4), 0.0, 9, 0.9, 1.5)
	_scatter("fern_02", FERNS, Rect2(0.3, 5.8, 1.6, 0.9), 0.0, 2, 0.6, 0.9)
	_scatter("fern_02", FERNS, Rect2(15.0, 7.2, 0.7, 0.6), 0.0, 1, 0.7, 0.9)
	_scatter("shrub_sorrel_01", SORRELS, Rect2(0.3, 5.7, 15.4, 2.1), 0.0, 16, 1.5, 2.4)
	_drip(Vector3(7.6, H - 0.05, 6.8), &"corridor")
	_item(&"note_kitchen", Vector3(10.75, 1.45, 7.885), 0.0).rotation = Vector3(-PI * 0.5, 0, 0)
	_window(Vector3(15.895, 1.7, 6.75), Vector3.LEFT, 1.2, 1.3, 2.6)     # the far end
	_window(Vector3(0.105, 1.7, 6.75), Vector3.RIGHT, 1.2, 1.3, 1.5)


func _build_exam() -> void:
	_zone = &"exam"
	_model("old_bed_frame", Vector3(1.95, 0, 1.87), PI * 0.5, false)                  # the couch
	_blocker(Vector3(0.95, 0.0, 1.42), Vector3(2.95, 0.55, 2.32))
	_box(Vector3(3.4, 0.0, 0.1), Vector3(4.6, 0.58, 0.7), &"wood_pale")               # cabinet
	_box(Vector3(3.4, 0.92, 0.1), Vector3(4.6, 0.97, 0.7), &"wood_pale")
	_box(Vector3(3.4, 0.58, 0.1), Vector3(3.45, 0.92, 0.7), &"wood_pale")
	_box(Vector3(4.55, 0.58, 0.1), Vector3(4.6, 0.92, 0.7), &"wood_pale")
	_drawer(Vector3(4.0, 0.6, 0.7), 0.0, 1.0, 0.5, 0.3, [&"bandage", &"antiseptic"])
	_item(&"bottle", Vector3(4.2, 0.97, 0.4), 2.0)
	_deco(Props.build("medical_tape"), Transform3D(Basis.IDENTITY, Vector3(3.7, 0.97, 0.45)))
	# The doctor's desk under where the window was.
	_model("metal_office_desk", Vector3(0.6, 0, 4.1), PI * 0.5)
	_item(&"bottle", Vector3(0.45, 0.79, 3.5), 1.0)
	_deco(Props.build("clipboard"), Transform3D(Basis(Vector3.UP, 1.2), Vector3(0.6, 0.785, 4.4)))
	_loose("SchoolChair_01", Vector3(1.5, 0, 3.75), -PI * 0.5 + 0.5, &"plastic", 4.0, false)
	_loose("metal_stool_02", Vector3(3.3, 0, 2.7), 0.4, &"metal", 3.0, false, true)
	# The door rotted off its hinges long ago.
	var fallen := _box(Vector3(-0.55, 0.0, -0.65), Vector3(0.55, 0.05, 0.65), &"door", false)
	fallen.position = Vector3(2.75, 0.03, 4.65)
	fallen.rotation.y = 0.35
	# A bucket somebody put under the drip. It filled a long time ago.
	var bucket := _loose("wooden_bucket_01", Vector3(4.9, 0, 3.9), 0.6, &"wood", 2.5, false, true)
	bucket.display_name = "Bucket"
	_drip(Vector3(4.9, H - 0.05, 3.9), &"exam", 0.5)
	_puddle(&"exam", Vector2(4.85, 3.95), Vector2(0.75, 0.6))
	_model("trashbag", Vector3(5.45, 0, 5.0), 0.3)
	_loose("cleaner_tin_01", Vector3(2.6, 0, 3.2), 0.0, &"metal", 0.12, true, true)
	_surface(0.3, 0.3, 2.2, 1.3, &"leaves")
	_litter(Rect2(0.2, 0.2, 5.6, 5.2), 180, false)
	_ivy(Vector3(0.11, 0.2, 0.3), Vector3(0, 0, 2.6), Vector3(0, 2.6, 0), Vector3.RIGHT, 90, false)
	_ivy(Vector3(0.4, 0.2, 0.11), Vector3(2.6, 0, 0), Vector3(0, 2.4, 0), Vector3.BACK, 70, false)
	_strand(Vector3(5.2, H, 4.6), 1.1, false)
	_strand(Vector3(1.1, H, 0.6), 1.5, false)
	_scatter("fern_02", FERNS, Rect2(0.3, 0.3, 1.9, 1.0), 0.0, 3, 0.6, 1.0)
	_scatter("weed_plant_02", WEEDS, Rect2(0.3, 0.3, 5.4, 5.0), 0.0, 9, 0.9, 1.6)
	_scatter("nettle_plant", NETTLES, Rect2(0.3, 0.3, 1.6, 1.0), 0.0, 4, 2.2, 3.2)
	_scatter("shrub_sorrel_01", SORRELS, Rect2(0.3, 0.3, 5.4, 5.0), 0.0, 10, 1.5, 2.4)


func _build_kitchen() -> void:
	_zone = &"kitchen"
	# The fridge: rusted shut, best loot in the building.
	var fx0 := 15.1
	var fx1 := 15.85
	var fz0 := 9.2
	var fz1 := 10.0
	_box(Vector3(fx1 - 0.04, 0.0, fz0), Vector3(fx1, 1.8, fz1), &"enamel")
	_box(Vector3(fx0, 0.0, fz0), Vector3(fx1, 0.05, fz1), &"enamel")
	_box(Vector3(fx0, 1.75, fz0), Vector3(fx1, 1.8, fz1), &"enamel")
	_box(Vector3(fx0, 0.0, fz0), Vector3(fx1, 1.8, fz0 + 0.04), &"enamel")
	_box(Vector3(fx0, 0.0, fz1 - 0.04), Vector3(fx1, 1.8, fz1), &"enamel")
	_trim(Vector3(fx0 + 0.05, 0.9, fz0 + 0.04), Vector3(fx1 - 0.04, 0.92, fz1 - 0.04), &"metal")
	_trim(Vector3(fx0 + 0.02, 1.8, fz0 + 0.06), Vector3(fx1 - 0.02, 1.86, fz1 - 0.06), &"metal")   # compressor housing
	var fridge := Draggable.new()
	fridge.name = "FridgeDoor"
	fridge.mode = Draggable.Mode.HINGE
	fridge.display_name = "Fridge"
	fridge.position = Vector3(fx0 - 0.03, 0.03, fz0)
	fridge.base_yaw = -PI * 0.5
	fridge.leaf_size = Vector3(fz1 - fz0, 1.74, 0.06)
	fridge.min_value = -1.9
	fridge.max_value = 0.0
	fridge.resistance = 1.5
	fridge.stiction = 0.3
	fridge.pop_loudness = 72.0
	fridge.quiet_speed = 0.4
	fridge.loud_speed = 2.2
	fridge.min_loudness = 14.0
	fridge.max_loudness = 70.0
	fridge.loop_clip = &"screech_loop"
	fridge.coast = 0.0          # rust holds it wherever it is left
	_prop(fridge, &"metal", [&"container", &"sealed", &"heavy", &"loud"], &"rusted")
	_leaf_mesh(fridge, fridge.leaf_size, &"enamel")
	# Outside of the door (local +Z): the split between freezer and fridge,
	# two handles, the maker's badge, and something a child drew.
	var fw := fridge.leaf_size.x
	for part in [[Vector3(fw + 0.004, 0.014, 0.064), Vector3(fw * 0.5, 1.27, 0.0), &"black", 0.0],
			[Vector3(0.028, 0.44, 0.028), Vector3(fw * 0.9, 0.98, 0.078), &"metal", 0.0],
			[Vector3(0.028, 0.028, 0.05), Vector3(fw * 0.9, 0.79, 0.052), &"metal", 0.0],
			[Vector3(0.028, 0.028, 0.05), Vector3(fw * 0.9, 1.17, 0.052), &"metal", 0.0],
			[Vector3(0.028, 0.2, 0.028), Vector3(fw * 0.9, 1.5, 0.078), &"metal", 0.0],
			[Vector3(0.028, 0.028, 0.05), Vector3(fw * 0.9, 1.42, 0.052), &"metal", 0.0],
			[Vector3(0.028, 0.028, 0.05), Vector3(fw * 0.9, 1.58, 0.052), &"metal", 0.0],
			[Vector3(0.17, 0.036, 0.006), Vector3(fw * 0.26, 1.63, 0.032), &"metal", 0.0],
			[Vector3(fw - 0.02, 1.72, 0.014), Vector3(fw * 0.5, 0.87, -0.036), &"black", 0.0],
			[Vector3(0.13, 0.17, 0.002), Vector3(fw * 0.4, 1.0, 0.0315), &"paper", 0.09],
			[Vector3(0.026, 0.026, 0.008), Vector3(fw * 0.41, 1.07, 0.035), &"black", 0.0]]:
		var pm := MeshInstance3D.new()
		var pmesh := BoxMesh.new()
		pmesh.size = part[0]
		pm.mesh = pmesh
		pm.material_override = Mats.get_mat(part[2])
		pm.position = part[1]
		pm.rotation.z = part[3]
		fridge.add_child(pm)
	add_child(fridge)
	draggables.append(fridge)
	_item(&"tin_antibiotics", Vector3(15.45, 0.92, 9.6), 0.3)
	_item(&"water_bottle", Vector3(15.5, 0.92, 9.85), 0.0)
	_item(&"jar_peaches", Vector3(15.4, 0.05, 9.45), 0.0)
	_item(&"jar_peaches", Vector3(15.55, 0.05, 9.75), 1.0)

	# Counter along the south wall with one drawer, a table and two chairs.
	_box(Vector3(9.6, 0.0, 13.3), Vector3(10.95, 0.86, 13.9), &"wood_pale")
	_box(Vector3(11.85, 0.0, 13.3), Vector3(14.0, 0.86, 13.9), &"wood_pale")
	_box(Vector3(10.95, 0.0, 13.3), Vector3(11.85, 0.5, 13.9), &"wood_pale")
	_box(Vector3(9.6, 0.86, 13.25), Vector3(14.0, 0.92, 13.9), &"enamel")
	for cx in [9.66, 10.3, 11.9, 12.6, 13.3]:
		_trim(Vector3(cx, 0.1, 13.288), Vector3(cx + 0.58, 0.8, 13.3), &"door_pale")
	_drawer(Vector3(11.4, 0.52, 13.3), PI, 0.82, 0.5, 0.3, [&"can_beans"])
	_item(&"bottle", Vector3(10.1, 0.92, 13.6), 0.0)
	_item(&"bottle", Vector3(12.6, 0.92, 13.55), 0.8)
	_item(&"can_beans", Vector3(13.4, 0.92, 13.6), 0.0)
	_deco(Props.build("russian_food_cans_01"), Transform3D(Basis(Vector3.UP, 0.3), Vector3(10.6, 0.92, 13.62)))
	_deco(Props.build("pot_enamel_01"), Transform3D(Basis(Vector3.UP, 0.8), Vector3(9.45, 0.86, 9.32)))
	_model("electric_stove", Vector3(9.43, 0, 9.4), PI * 0.5)
	_box(Vector3(11.5, 0.7, 10.7), Vector3(13.0, 0.76, 11.6), &"wood")
	for p in [Vector3(11.6, 0, 10.8), Vector3(12.9, 0, 10.8), Vector3(11.6, 0, 11.5), Vector3(12.9, 0, 11.5)]:
		_trim(p - Vector3(0.04, 0, 0.04), p + Vector3(0.04, 0.7, 0.04), &"wood")
	_blocker(Vector3(11.5, 0.0, 10.7), Vector3(13.0, 0.7, 11.6))
	_item(&"can_beans", Vector3(12.2, 0.76, 11.1), 0.0)
	_loose("plastic_monobloc_chair_01", Vector3(12.15, 0, 12.15), PI + 0.2, &"plastic", 2.5, false)
	_loose("plastic_monobloc_chair_01", Vector3(13.7, 0, 10.5), 0.9, &"plastic", 2.5, false, false, "", 0.0, true)
	# What nobody carried away.
	_loose("can_rusted", Vector3(10.2, 0, 10.6), 0.0, &"metal", 0.15, true, true)
	_loose("can_rusted", Vector3(14.3, 0, 12.4), 0.0, &"metal", 0.15, true, true, "", 0.0, true)
	_loose("can_rusted", Vector3(10.9, 0, 12.7), 0.0, &"metal", 0.15, true, true)
	_loose("bleach_bottle", Vector3(9.5, 0, 12.6), 0.5, &"plastic", 0.2, true)
	_loose("multi_cleaner_bottle", Vector3(9.75, 0, 12.25), 1.5, &"plastic", 0.2, true, true)
	_loose("plastic_bottle_gallon", Vector3(15.5, 0, 11.4), 0.2, &"plastic", 0.35, true)
	_model("trashbag", Vector3(15.4, 0, 13.35), 0.0)
	_model("trashbag", Vector3(14.75, 0, 13.5), 1.9)
	# Two bottles stood behind the door: open it wide and they go over.
	_alarm_bottle(Vector3(11.9, 0, 8.56))
	_alarm_bottle(Vector3(11.78, 0, 8.9))
	_litter(Rect2(9.2, 8.2, 6.6, 5.6), 160, false)
	_ivy(Vector3(9.4, 1.0, 13.89), Vector3(6.2, 0, 0), Vector3(0, 1.9, 0), Vector3.FORWARD, 80, false)
	_strand(Vector3(14.6, H, 12.6), 1.3, false)
	_strand(Vector3(10.2, H, 9.0), 0.9, false)
	_scatter("weed_plant_02", WEEDS, Rect2(9.2, 8.2, 6.6, 5.0), 0.0, 9, 0.9, 1.5)
	_scatter("shrub_sorrel_01", SORRELS, Rect2(9.2, 8.2, 6.6, 5.0), 0.0, 9, 1.5, 2.4)
	_scatter("fern_02", FERNS, Rect2(14.3, 11.8, 1.4, 1.2), 0.0, 2, 0.6, 0.9)
	_window(Vector3(14.35, 1.8, 13.895), Vector3.FORWARD, 1.5, 1.1, 2.0)
	_window(Vector3(11.35, 1.8, 13.895), Vector3.FORWARD, 1.5, 1.1)


func _build_store() -> void:
	_zone = &"store"
	# Shelving on two walls. Locked: the keys are on the reception desk.
	for i in 5:
		_model("steel_frame_shelves_01", Vector3(10.75 + i * 1.1, 0, 0.38), 0.0, false, "", 2.141)
	for i in 4:
		_model("steel_frame_shelves_01", Vector3(15.62, 0, 1.3 + i * 1.1), -PI * 0.5, false, "", 2.141)
	_blocker(Vector3(10.15, 0.0, 0.1), Vector3(15.85, 1.9, 0.66))
	_blocker(Vector3(15.35, 0.0, 0.6), Vector3(15.85, 1.9, 5.2))
	_item(&"lamp_oil", Vector3(11.0, 1.15, 0.38), 0.2)
	_item(&"first_aid", Vector3(12.9, 1.15, 0.38), -0.3)
	_item(&"can_beans", Vector3(13.6, 0.65, 0.4), 0.0)
	_item(&"can_beans", Vector3(13.85, 0.65, 0.36), 0.0)
	_item(&"battery", Vector3(14.6, 1.15, 0.4), 0.9)
	_item(&"battery", Vector3(15.6, 1.15, 2.2), 0.4)
	_item(&"rope", Vector3(15.6, 0.65, 3.6), 0.0)
	_item(&"water_bottle", Vector3(15.62, 1.15, 4.4), 0.0)
	_item(&"bottle", Vector3(11.8, 0.65, 0.4), 0.0)
	# Stock that was worth nothing to anybody.
	for d in [["cleaner_tin_01", Vector3(10.5, 0.645, 0.4)], ["cleaner_tin_01", Vector3(10.65, 0.645, 0.33)], ["oil_tin", Vector3(12.2, 0.645, 0.38)],
			["bleach_bottle", Vector3(14.1, 1.145, 0.36)], ["multi_cleaner_bottle", Vector3(15.6, 1.145, 1.3)], ["plastic_bottle_gallon", Vector3(15.62, 0.645, 2.6)],
			["can_rusted", Vector3(15.6, 0.645, 4.7)], ["medical_tape", Vector3(12.5, 1.145, 0.4)], ["plastic_bottle_gallon", Vector3(11.4, 0.135, 0.38)],
			["oil_tin", Vector3(15.6, 0.135, 3.1)], ["cleaner_tin_01", Vector3(13.2, 1.655, 0.4)], ["can_rusted", Vector3(14.9, 0.645, 0.42)]]:
		_deco(Props.build(d[0]), Transform3D(Basis(Vector3.UP, _rng.randf() * TAU), d[1]))
	_model("wooden_crate_01", Vector3(10.6, 0, 4.75), 0.05)
	_model("wooden_crate_01", Vector3(10.65, 0.35, 4.7), -0.2, true, "", 0.0, false)
	_model("wooden_crate_01", Vector3(10.62, 0, 3.9), 1.45)
	_loose("oil_tin", Vector3(11.7, 0, 2.9), 0.7, &"metal", 0.4, true)
	_loose("can_rusted", Vector3(14.6, 0, 1.4), 0.0, &"metal", 0.15, true, true, "", 0.0, true)
	# Whoever locked this room wanted to hear anyone who came in after.
	_alarm_bottle(Vector3(12.55, 0, 4.2))
	_alarm_bottle(Vector3(13.1, 0, 4.26))
	_alarm_bottle(Vector3(13.66, 0, 4.3))
	_litter(Rect2(10.2, 0.2, 5.6, 5.1), 40, false)


func _build_upstairs() -> void:
	_zone = &"stairs"
	# The nook under the walkway.
	_model("worn_metal_rack", Vector3(9.58, 0, 0.95), -PI * 0.5, false)
	_blocker(Vector3(9.28, 0.0, 0.49), Vector3(9.88, 1.9, 1.41))
	_item(&"bottle", Vector3(9.6, 0.925, 0.8), 0.0)
	_deco(Props.build("oil_tin"), Transform3D(Basis(Vector3.UP, 0.4), Vector3(9.6, 0.445, 1.15)))
	_model("trashbag", Vector3(9.5, 0, 2.2), 1.0)
	_litter(Rect2(8.2, 0.2, 1.7, 5.2), 70, false)

	# Upper hall: rubble where the roof gave in at the east end.
	_zone = &"upper"
	_rubble(Vector3(14.7, UP, 6.75), Vector3(2.2, 0.9, 2.1), 0.12)
	_rubble(Vector3(13.25, UP, 7.15), Vector3(0.9, 0.4, 1.1), -0.3)
	_rubble(Vector3(13.4, UP, 6.0), Vector3(0.7, 0.3, 0.6), 0.6)
	for i in 3:
		var branch := Props.build("dry_branches_medium_01", ["_01_a", "_01_b", "_01_c"][i])
		_deco(branch, Transform3D(Basis(Vector3.UP, _rng.randf() * TAU) * Basis(Vector3.RIGHT, 0.5), Vector3(13.4 + i * 0.5, UP + 0.4 + i * 0.2, 6.4 + i * 0.4)))
	_scatter("fern_02", FERNS, Rect2(12.6, 5.8, 1.6, 2.0), UP, 3, 0.6, 1.0)
	_scatter("fern_02", FERNS, Rect2(13.8, 5.9, 1.8, 1.7), UP + 0.9, 3, 0.6, 0.9)
	_scatter("weed_plant_02", WEEDS, Rect2(0.3, 5.7, 12.0, 2.1), UP, 12, 0.9, 1.5)
	_scatter("shrub_sorrel_01", SORRELS, Rect2(0.3, 5.7, 12.0, 2.1), UP, 10, 1.5, 2.4)
	for x in [1.5, 4.4, 7.2, 10.6, 13.9]:
		_strand(Vector3(x, TOP, 5.8 + _rng.randf() * 1.9), _rng.randf_range(0.8, 2.0), false)
	_loose("metal_stool_02", Vector3(10.9, UP, 7.4), 1.0, &"metal", 3.0, false, true, "", 0.0, true)
	_loose("can_rusted", Vector3(6.2, UP, 6.2), 0.0, &"metal", 0.15, true, true)

	# The ward: bed frames, and the nest in the far corner.
	_zone = &"ward"
	for i in 3:
		var z := 0.95 + i * 1.6
		_model("old_bed_frame", Vector3(4.85, UP, z), -PI * 0.5 + _rng.randf_range(-0.04, 0.04), false)
		_blocker(Vector3(3.85, UP, z - 0.45), Vector3(5.85, UP + 0.5, z + 0.45))
	var nest := MeshInstance3D.new()
	var sphere := SphereMesh.new()
	sphere.radius = 1.05
	sphere.height = 0.7
	sphere.radial_segments = 20
	sphere.rings = 10
	nest.mesh = sphere
	nest.material_override = Mats.get_mat(&"mound")
	nest.position = Vector3(1.1, UP + 0.1, 1.1)
	_put(nest)
	for i in 7:
		var twig := Props.build("dry_branches_medium_01", ["_01_a", "_01_b", "_01_c"][i % 3])
		var ang := float(i) / 7.0 * TAU
		_deco(twig, Transform3D(Basis(Vector3.UP, ang + 1.0) * Basis(Vector3.RIGHT, _rng.randf_range(-0.2, 0.2)),
			Vector3(1.1 + cos(ang) * 0.95, UP + 0.12 + _rng.randf() * 0.2, 1.1 + sin(ang) * 0.95)))
	# The hoard: things it carried up here and never touched again.
	_model("wooden_crate_01", Vector3(0.46, UP, 3.42), PI * 0.5 + 0.04)
	_model("wooden_crate_01", Vector3(0.45, UP + 0.35, 3.42), PI * 0.5 - 0.05, true, "", 0.0, false)
	_model("wooden_crate_01", Vector3(0.46, UP, 4.28), PI * 0.5)
	_model("wooden_crate_01", Vector3(0.47, UP + 0.35, 4.27), PI * 0.5 + 0.08, true, "", 0.0, false)
	_item(&"polaroid", Vector3(0.45, UP + 0.705, 3.3), 0.4)
	_item(&"jar_peaches", Vector3(0.45, UP + 0.7, 3.62), 0.0)
	_item(&"bottle", Vector3(0.42, UP + 0.7, 4.2), 0.0)
	_loose("SchoolChair_01", Vector3(2.3, UP, 4.6), 2.6, &"plastic", 4.0, false, false, "", 0.0, true)
	_litter(Rect2(0.2, 0.2, 5.6, 5.2), 220, false, UP)
	_zone = &"upper"
	_litter(Rect2(0.2, 5.6, 13.0, 2.3), 120, false, UP)
	_zone = &"ward"
	_ivy(Vector3(0.11, UP + 0.1, 0.4), Vector3(0, 0, 1.7), Vector3(0, 2.8, 0), Vector3.RIGHT, 70, false)
	_ivy(Vector3(0.4, UP + 0.1, 0.11), Vector3(5.0, 0, 0), Vector3(0, 2.8, 0), Vector3.BACK, 120, false)
	_scatter("fern_02", FERNS, Rect2(0.3, 0.3, 2.2, 0.5), UP, 2, 0.7, 1.0)
	_scatter("fern_02", FERNS, Rect2(2.2, 0.3, 1.2, 1.0), UP, 2, 0.6, 0.9)
	_scatter("weed_plant_02", WEEDS, Rect2(0.3, 0.3, 3.4, 5.0), UP, 9, 0.9, 1.6)
	_scatter("shrub_03", SHRUBS, Rect2(0.3, 2.2, 1.6, 0.8), UP, 2, 0.9, 1.4)
	_window(Vector3(0.105, UP + 1.5, 2.2), Vector3.RIGHT, 1.3, 1.2, 1.4)


func _build_outside() -> void:
	_zone = &"outside"
	var ground := _box(Vector3(-30, -0.3, 14.1), Vector3(46, -0.02, 46), &"ground", true, SUN_LAYERS, false)
	floors[&"outside"] = _mesh_of(ground).material_override
	# The yard is fenced in by undergrowth; invisible walls keep the player near.
	for wall in [[Vector3(-6.5, 0, 14), Vector3(-6, 4, 27)], [Vector3(22, 0, 14), Vector3(22.5, 4, 27)], [Vector3(-6.5, 0, 26.5), Vector3(22.5, 4, 27)],
			[Vector3(-6.5, 0, 14.0), Vector3(-0.1, 4, 14.1)], [Vector3(16.1, 0, 14.0), Vector3(22.5, 4, 14.1)]]:
		_blocker(wall[0], wall[1], false)
	# Steps and a cracked path up to the door.
	_box(Vector3(3.5, -0.02, 14.1), Vector3(5.5, 0.0, 15.0), &"concrete", true, SUN_LAYERS, false)
	for i in 5:
		_trim_at(Transform3D(Basis(Vector3.UP, _rng.randf_range(-0.12, 0.12)), Vector3(4.5 + _rng.randf_range(-0.15, 0.15), -0.014, 15.6 + i * 0.95)),
			Vector3(1.1, 0.05, 0.8), &"concrete", SUN_LAYERS)
	# Boarded windows on the facade.
	for w in [[1.95, 1.65, 1.3], [7.75, 1.65, 1.3], [11.35, 1.8, 1.1], [14.35, 1.8, 1.1],
			[1.95, 4.65, 1.3], [4.75, 4.65, 1.3], [7.75, 4.65, 1.3], [11.35, 4.65, 1.3], [14.35, 4.65, 1.3]]:
		var wx: float = w[0]
		var wy: float = w[1]
		var wh: float = w[2]
		_trim(Vector3(wx - 0.75, wy - wh * 0.5, 14.1), Vector3(wx + 0.75, wy + wh * 0.5, 14.13), &"black", SUN_LAYERS)
		_trim(Vector3(wx - 0.85, wy - wh * 0.5 - 0.1, 14.1), Vector3(wx + 0.85, wy - wh * 0.5, 14.2), &"concrete", SUN_LAYERS)
		if wy < 3.0:
			for k in 4:
				_trim_at(Transform3D(Basis(Vector3.BACK, _rng.randf_range(-0.06, 0.06)), Vector3(wx + _rng.randf_range(-0.05, 0.05), wy - wh * 0.5 + 0.16 + k * (wh - 0.3) / 3.0, 14.15)),
					Vector3(1.72, 0.2, 0.03), &"wood", SUN_LAYERS)
	var sign_label := Label3D.new()
	sign_label.text = "DIS RICT  CLIN C  4"
	sign_label.font_size = 96
	sign_label.pixel_size = 0.004
	sign_label.modulate = Color(0.13, 0.15, 0.12)
	sign_label.outline_size = 0
	sign_label.shaded = true
	sign_label.layers = SUN_LAYERS
	sign_label.position = Vector3(4.5, 2.78, 14.12)
	add_child(sign_label)
	_trim(Vector3(3.3, 2.5, 14.1), Vector3(5.7, 2.56, 14.5), &"concrete", SUN_LAYERS)   # what is left of the porch

	for t in [[Vector3(-2.2, 0, 17.6), 7.5], [Vector3(10.2, 0, 21.9), 8.5], [Vector3(14.9, 0, 16.4), 6.5], [Vector3(0.4, 0, 24.2), 9.0], [Vector3(18.6, 0, 22.0), 8.0], [Vector3(-4.6, 0, 22.0), 8.0],
			[Vector3(-1.7, 0, 14.9), 9.5], [Vector3(17.6, 0, 15.2), 9.0], [Vector3(-5.2, 0, 16.2), 10.0], [Vector3(20.6, 0, 17.6), 10.0]]:
		_tree(t[0], t[1], 0.22 if float(t[1]) < 9.0 else 0.34, true)
	# Undergrowth crowding the corners of the building and the edges of the yard.
	for bush in [[Vector3(-1.2, 0, 15.6), 1.5], [Vector3(-3.6, 0, 15.4), 2.1], [Vector3(-5.4, 0, 18.6), 2.4], [Vector3(-5.6, 0, 23.0), 2.6],
			[Vector3(17.2, 0, 16.4), 1.7], [Vector3(19.8, 0, 15.2), 2.2], [Vector3(21.2, 0, 19.6), 2.5], [Vector3(21.0, 0, 24.0), 2.6],
			[Vector3(3.0, 0, 26.2), 2.4], [Vector3(9.0, 0, 26.4), 2.6], [Vector3(15.0, 0, 26.2), 2.4], [Vector3(0.7, 0, 14.6), 0.7], [Vector3(15.3, 0, 14.6), 0.8]]:
		_bush(bush[0], bush[1])
	# A car that never left, under what is left of its cover.
	_model("covered_car", Vector3(12.7, 0, 18.7), 0.35, true, "", 0.0, false, SUN_LAYERS)
	_deco(Props.build("old_tyre", "", 0.0, true, SUN_LAYERS), Transform3D(Basis(Vector3.RIGHT, PI * 0.5), Vector3(10.9, 0.0, 17.3)))
	_deco(Props.build("old_tyre", "", 0.0, true, SUN_LAYERS), Transform3D(Basis(Vector3.UP, 0.6) * Basis(Vector3.RIGHT, PI * 0.5 - 0.15), Vector3(10.95, 0.16, 17.36)))
	_scatter("fern_02", FERNS, Rect2(10.6, 16.6, 4.0, 4.4), 0.0, 6, 0.9, 1.5, true)
	_scatter("nettle_plant", NETTLES, Rect2(11.0, 16.8, 3.4, 4.0), 0.0, 5, 3.0, 4.5, true)
	# The yard itself: knee-high everywhere but the path.
	for i in 46:
		var p := Vector3(_rng.randf_range(-5.5, 21.5), 0.0, _rng.randf_range(14.5, 26.0))
		if absf(p.x - 4.5) < 1.1 and p.z < 21.0:
			continue
		var kind := _rng.randi() % 4
		if kind == 0:
			_plant("fern_02", FERNS[_rng.randi() % FERNS.size()], p, _rng.randf_range(0.8, 1.5), true)
		elif kind == 1:
			_plant("nettle_plant", NETTLES[_rng.randi() % NETTLES.size()], p, _rng.randf_range(2.8, 4.4), true)
		elif kind == 2:
			_plant("shrub_03", SHRUBS[_rng.randi() % SHRUBS.size()], p, _rng.randf_range(1.4, 2.6), true)
		else:
			_plant("weed_plant_02", WEEDS[_rng.randi() % WEEDS.size()], p, _rng.randf_range(1.4, 2.4), true)
	_scatter("weed_plant_02", WEEDS, Rect2(3.3, 15.0, 2.4, 6.0), 0.0, 8, 0.8, 1.3, true)
	_scatter("shrub_sorrel_01", SORRELS, Rect2(2.6, 14.4, 3.8, 7.0), 0.0, 16, 1.6, 2.6, true)
	_scatter("nettle_plant", NETTLES, Rect2(0.1, 14.2, 3.3, 0.7), 0.0, 5, 3.0, 4.4, true)
	_scatter("nettle_plant", NETTLES, Rect2(5.7, 14.2, 10.2, 0.7), 0.0, 9, 3.0, 4.4, true)
	# The forest beyond: dark shapes that close off the horizon.
	for i in 34:
		var ang := float(i) / 34.0 * TAU
		var far := Vector3(8.0 + cos(ang) * 30.0, 0.0, 14.0 + sin(ang) * 30.0)
		if far.x > -5.0 and far.x < 21.0 and far.z < 14.0:
			continue
		_far_tree(far, _rng.randf_range(11.0, 17.0))
	_litter(Rect2(-5.5, 14.2, 27.0, 12.0), 700, true)
	_surface(-6.0, 14.1, 22.0, 27.0, &"leaves")
	_ivy(Vector3(-0.1, 0.1, 14.21), Vector3(16.2, 0, 0), Vector3(0, 6.0, 0), Vector3.BACK, 1000, true)
	for i in 14:
		_strand(Vector3(0.3 + i * 1.15 + _rng.randf() * 0.4, 6.4, 14.22), _rng.randf_range(1.0, 3.4), true)
	for i in 4:
		_strand(Vector3(3.95 + i * 0.36, 2.1, 14.16), _rng.randf_range(0.2, 0.6), true)


func _build_lights() -> void:
	if for_baking:
		return
	if baked == null:
		_build_lamps()
	# One reflection capture per room, so wet floors mirror their own windows.
	_probe(Vector3(4.5, 3.1, 11.0), Vector3(9.0, 6.4, 6.0))       # lobby
	_probe(Vector3(8.0, 1.5, 6.75), Vector3(16.0, 3.1, 2.6))      # corridor
	_probe(Vector3(3.0, 1.5, 2.75), Vector3(6.0, 3.1, 5.5))       # exam
	_probe(Vector3(12.5, 1.5, 11.0), Vector3(7.0, 3.1, 6.0))      # kitchen
	_probe(Vector3(13.0, 1.5, 2.75), Vector3(6.0, 3.1, 5.5))      # store
	_probe(Vector3(8.0, 3.1, 2.75), Vector3(4.0, 6.3, 5.5))       # stairs
	_probe(Vector3(5.1, 4.7, 6.75), Vector3(10.2, 3.0, 2.6))      # upper hall
	_probe(Vector3(13.1, 4.7, 6.75), Vector3(5.8, 3.0, 2.6))      # apartment: hall
	_probe(Vector3(12.5, 4.7, 11.0), Vector3(7.0, 3.0, 6.0))      # living room
	_probe(Vector3(13.0, 4.7, 2.75), Vector3(6.0, 3.0, 5.5))      # bedroom
	_probe(Vector3(3.0, 4.7, 2.75), Vector3(6.0, 3.0, 5.5))       # ward


## Live stand-ins for daylight, for a layout that has not been baked yet.
func _build_lamps() -> void:
	# Daylight falling through the skylight.
	var sky := SpotLight3D.new()
	sky.position = Vector3(4.5, TOP + 0.6, 11.25)
	sky.rotation.x = -PI * 0.5
	sky.spot_range = 9.5
	sky.spot_angle = 24.0
	sky.spot_angle_attenuation = 0.6
	sky.spot_attenuation = 0.7
	sky.light_energy = SKY_ENERGY
	sky.light_color = Color(0.72, 0.86, 0.88)
	sky.shadow_enabled = false
	add_child(sky)
	_day_lights.append([sky, SKY_ENERGY])
	# Daylight spilling in through the front door, scaled by how far it is open.
	_door_light = SpotLight3D.new()
	_door_light.position = Vector3(4.5, 2.2, 14.6)
	_door_light.rotation = Vector3(-0.5, 0.0, 0.0)
	_door_light.spot_range = 8.0
	_door_light.spot_angle = 34.0
	_door_light.spot_attenuation = 1.2
	_door_light.light_color = Color(0.85, 0.9, 0.85)
	_door_light.light_energy = 0.0
	_door_light.shadow_enabled = false
	add_child(_door_light)
	# A crack in the ward roof, and the hole at the end of the upper hall.
	for hole in [[Vector3(3.4, TOP - 0.3, 3.4), 4.5, 0.4], [Vector3(14.4, TOP - 0.3, 6.8), 4.5, 0.7]]:
		var crack := OmniLight3D.new()
		crack.position = hole[0]
		crack.omni_range = hole[1]
		crack.light_energy = hole[2]
		crack.light_color = Color(0.6, 0.72, 0.75)
		crack.shadow_enabled = false
		add_child(crack)
		_day_lights.append([crack, crack.light_energy])


func _probe(center: Vector3, size: Vector3) -> void:
	var p := ReflectionProbe.new()
	p.position = center
	p.size = size
	p.box_projection = true
	p.interior = true
	p.update_mode = ReflectionProbe.UPDATE_ONCE
	p.ambient_mode = ReflectionProbe.AMBIENT_DISABLED
	p.max_distance = 18.0
	p.cull_mask = 1               # the building itself, not the things that move in it
	p.enable_shadows = false
	p.intensity = 1.0
	add_child(p)


# ---------------------------------------------------------------- placing things

func _put(node: Node) -> void:
	if not _zones.has(_zone):
		var holder := Node3D.new()
		holder.name = "Zone_" + String(_zone)
		add_child(holder)
		_zones[_zone] = holder
	(_zones[_zone] as Node3D).add_child(node)


## Draw only what could be seen: the yard is hidden behind a shut front door,
## and the rooms behind shut doors are hidden from the corridor.
func _update_zones() -> void:
	if Game.player == null or not is_instance_valid(Game.player):
		return
	if _open_frames > 0:
		_open_frames -= 1
		return
	var room := graph.room_at(Game.player.global_position)
	var inside := room != &"outside"
	var front_open := entry_door != null and entry_door.open_fraction() > 0.004
	for zone: StringName in _zones:
		var on := true
		if zone == &"outside":
			on = not inside or front_open
		elif FLAT.has(zone):
			on = _flat_seen(zone, room)
		elif zone == &"kitchen" or zone == &"store":
			on = room == zone or (inside and _door_open(zone))
		elif not inside:
			on = front_open and SEEN_FROM_YARD.has(zone)
		elif SEEN_FROM.has(zone) and graph.rooms.has(room):
			on = (SEEN_FROM[zone] as Array).has(room)
		_show(zone, on)


const FLAT: Array[StringName] = [&"flat_hall", &"flat_living", &"flat_bed"]


## The apartment is only drawn through its open doors, one behind the other.
func _flat_seen(zone: StringName, room: StringName) -> bool:
	if zone == room:
		return true
	if zone == &"flat_hall":
		return (room == &"upper_hall" and _door_open(&"flat_front")) or (FLAT.has(room) and _door_open(room))
	return _door_open(zone) and (room == &"flat_hall" or _flat_seen(&"flat_hall", room))


func _show(zone: StringName, on: bool) -> void:
	var holder: Node3D = _zones.get(zone)
	if holder != null and holder.visible != on:
		holder.visible = on


func _door_open(id: StringName) -> bool:
	var d: Draggable = doors.get(id)
	return d != null and d.open_fraction() > 0.004


## A visual with no body, placed by a full transform.
func _deco(vis: Node3D, xf: Transform3D) -> Node3D:
	vis.transform = xf
	_put(vis)
	return vis


## A chunk of fallen concrete, never quite square to anything.
func _rubble(center: Vector3, size: Vector3, yaw: float) -> void:
	var body := _box(-size * 0.5, size * 0.5, &"concrete")
	body.position = center + Vector3(0, size.y * 0.5, 0)
	body.rotation = Vector3(_rng.randf_range(-0.06, 0.06), yaw, _rng.randf_range(-0.06, 0.06))


# ---------------------------------------------------------------- overgrowth

func _leaf_color(dead: bool) -> Color:
	if dead:
		var d := _rng.randf_range(0.07, 0.17)
		return Color(d * _rng.randf_range(1.2, 1.65), d, d * _rng.randf_range(0.35, 0.55))
	var g := _rng.randf_range(0.075, 0.17)
	return Color(g * _rng.randf_range(0.5, 0.78), g, g * _rng.randf_range(0.26, 0.46))


func _cell(cells: Array) -> float:
	return float(cells[_rng.randi() % cells.size()])


## One leaf card. `cell` picks the leaf from the atlas (negative: a bare stem),
## `sway` is how far it swings in a draught and `phase` ties a creeper together.
func _push_leaf(frame: Basis, origin: Vector3, color: Color, cell: float, sway: float = 0.0, phase: float = 0.0, sway_from: float = 0.0) -> void:
	if not _leaves.has(_zone):
		_leaves[_zone] = []
	(_leaves[_zone] as Array).append([Transform3D(frame, origin), color, Color(cell, sway, phase, sway_from)])


func _litter(rect: Rect2, count: int, _outside: bool, y: float = 0.0) -> void:
	for i in count:
		var p := Vector3(rect.position.x + _rng.randf() * rect.size.x, y + _rng.randf_range(0.006, 0.02), rect.position.y + _rng.randf() * rect.size.y)
		var s := _rng.randf_range(0.07, 0.15)
		var b := Basis(Vector3.UP, _rng.randf() * TAU) * Basis(Vector3.RIGHT, -PI * 0.5 + _rng.randf_range(-0.25, 0.25))
		var dead := _rng.randf() < 0.82
		_push_leaf(b.scaled_local(Vector3(s, s, 1.0)), p, _leaf_color(dead), _cell(DEAD_CELLS if dead else LIVE_CELLS))


## A creeper hanging from `top`. It wanders on the way down, carries its
## leaves in pairs, and swings as one thing, most at the tip.
func _strand(top: Vector3, length: float, _outside: bool) -> void:
	var phase := _rng.randf() * TAU
	var drift := Vector3(_rng.randf_range(-0.12, 0.12), 0.0, _rng.randf_range(-0.12, 0.12))
	var p := top
	var depth := 0.0
	var stem_color := Color(0.07, 0.075, 0.04)
	while depth < length:
		var seg := minf(_rng.randf_range(0.06, 0.11), length - depth + 0.02)
		drift = (drift + Vector3(_rng.randf_range(-0.09, 0.09), 0.0, _rng.randf_range(-0.09, 0.09))) * 0.8
		var next := p + (Vector3.DOWN + drift).normalized() * seg
		var along := (next - p).normalized()
		var side := along.cross(Vector3(cos(phase), 0.0, sin(phase))).normalized()
		var stem := Basis(side * 0.006, along * seg, side.cross(along))
		_push_leaf(stem, p, stem_color, -1.0, depth + seg, phase, depth)
		# A pair of leaves at the joint, smaller towards the tip.
		var taper := 1.0 - 0.45 * depth / length
		for k in 3:
			if _rng.randf() < 0.15:
				continue
			var s := _rng.randf_range(0.036, 0.068) * taper
			var b := Basis(Vector3.UP, phase + k * TAU / 3.0 + _rng.randf_range(-0.7, 0.7)) * Basis(Vector3.RIGHT, deg_to_rad(_rng.randf_range(128.0, 172.0)))
			_push_leaf(b.scaled_local(Vector3(s, s, 1.0)), p.lerp(next, _rng.randf()), _leaf_color(_rng.randf() < 0.07), _cell(IVY_CELLS), depth + seg, phase)
		p = next
		depth += seg


## Ivy across a wall rectangle: origin + u/v edge vectors, `normal` faces the room.
## It grows in patches fed by stems that climb from the bottom edge.
func _ivy(origin: Vector3, u: Vector3, v: Vector3, normal: Vector3, count: int, _outside: bool) -> void:
	var base := Basis.looking_at(-normal, Vector3.UP)
	var un := u.normalized()
	var vn := v.normalized()
	var ul := u.length()
	var vl := v.length()
	var left := count * 8
	while left > 0:
		# One runner: it climbs, wanders, and is thickest half way up.
		var at := Vector2(_rng.randf() * ul, 0.0)
		var heading := _rng.randf_range(-0.6, 0.6)
		var reach := vl * lerpf(0.3, 1.15, _rng.randf())
		var bush := _rng.randf_range(0.05, 0.13)
		var phase := _rng.randf() * TAU
		var gone := 0.0
		while gone < reach and left > 0:
			heading = clampf(heading * 0.92 + _rng.randf_range(-0.5, 0.5), -1.25, 1.25)
			var to := at + Vector2(sin(heading), cos(heading)) * 0.15
			to = to.clamp(Vector2.ZERO, Vector2(ul, vl))
			var along := un * (to.x - at.x) + vn * (to.y - at.y)
			if along.length() < 0.02:
				break
			var p := origin + un * at.x + vn * at.y + normal * 0.01
			_push_leaf(Basis(along.cross(normal).normalized() * 0.011, along, normal), p, Color(0.05, 0.045, 0.03), -1.0)
			var full := 0.55 + 0.75 * sin(clampf(gone / reach, 0.0, 1.0) * PI)
			for k in int(_rng.randf_range(6.0, 17.0) * full):
				var fu := clampf(lerpf(at.x, to.x, _rng.randf()) + _rng.randfn(0.0, bush), 0.0, ul)
				var fv := clampf(lerpf(at.y, to.y, _rng.randf()) + _rng.randfn(0.0, bush), 0.0, vl)
				var s := _rng.randf_range(0.032, 0.068)
				# Leaves lie like shingles: tip down, lifted off the wall.
				var b := base * Basis(Vector3.BACK, PI + _rng.randf_range(-0.8, 0.8)) * Basis(Vector3.RIGHT, _rng.randf_range(-0.9, -0.1)) * Basis(Vector3.UP, _rng.randf_range(-0.5, 0.5))
				_push_leaf(b.scaled_local(Vector3(s, s, 1.0)), origin + un * fu + vn * fv + normal * _rng.randf_range(0.012, 0.06),
					_leaf_color(_rng.randf() < 0.07), _cell(IVY_CELLS), 0.12, phase + _rng.randf())
				left -= 1
			at = to
			gone += 0.15


## A curtain of creepers over an edge from `a` to `b`: most short, a few long.
func _drape(a: Vector3, b: Vector3, count: int, longest: float) -> void:
	for i in count:
		var p := a.lerp(b, _rng.randf()) + Vector3(_rng.randf_range(-0.03, 0.03), _rng.randf_range(-0.01, 0.02), _rng.randf_range(-0.03, 0.03))
		_strand(p, 0.12 + longest * pow(_rng.randf(), 1.9), false)


## Leaves blown into a bank against a wall. `wall` points from the bank to the wall.
func _drift(rect: Rect2, count: int, height: float, wall: Vector3, y: float = 0.0) -> void:
	for i in count:
		var fx := _rng.randf()
		var fz := _rng.randf()
		var near := (fx if wall.x > 0.0 else 1.0 - fx) if absf(wall.x) > 0.5 else (fz if wall.z > 0.0 else 1.0 - fz)
		near = pow(near, 0.6)      # crowd towards the wall
		if absf(wall.x) > 0.5:
			fx = near if wall.x > 0.0 else 1.0 - near
		else:
			fz = near if wall.z > 0.0 else 1.0 - near
		var p := Vector3(rect.position.x + fx * rect.size.x, y + 0.008 + _rng.randf() * height * near * near, rect.position.y + fz * rect.size.y)
		var s := _rng.randf_range(0.06, 0.13)
		var b := Basis(Vector3.UP, _rng.randf() * TAU) * Basis(Vector3.RIGHT, -PI * 0.5 + _rng.randf_range(-0.7, 0.7))
		var dead := _rng.randf() < 0.9
		_push_leaf(b.scaled_local(Vector3(s, s, 1.0)), p, _leaf_color(dead), _cell(DEAD_CELLS if dead else LIVE_CELLS))


func _shards(rect: Rect2, count: int) -> void:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	var quad := QuadMesh.new()
	quad.size = Vector2(1, 1)
	mm.mesh = quad
	mm.instance_count = count
	for i in count:
		var s := _rng.randf_range(0.012, 0.04)
		var b := Basis(Vector3.UP, _rng.randf() * TAU) * Basis(Vector3.RIGHT, -PI * 0.5 + _rng.randf_range(-0.2, 0.2))
		b = b.scaled_local(Vector3(s, s * _rng.randf_range(0.4, 1.0), 1.0))
		var p := Vector3(rect.position.x + _rng.randf() * rect.size.x, 0.008, rect.position.y + _rng.randf() * rect.size.y)
		mm.set_instance_transform(i, Transform3D(b, p))
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	mmi.material_override = Mats.get_mat(&"glass")
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mmi)


func _limb(from: Vector3, to: Vector3, r0: float, r1: float, layers: int) -> void:
	var cyl := CylinderMesh.new()
	cyl.top_radius = r1
	cyl.bottom_radius = r0
	cyl.height = from.distance_to(to)
	cyl.radial_segments = 7
	cyl.rings = 1
	var up := (to - from).normalized()
	var side := up.cross(Vector3.RIGHT if absf(up.x) < 0.9 else Vector3.BACK).normalized()
	_batch(cyl, Transform3D(Basis(side, up, side.cross(up)), (from + to) * 0.5), &"bark", layers)


func _tree(base: Vector3, height: float, radius: float, outside: bool) -> void:
	var layers := SUN_LAYERS if outside else 1
	var body := StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	body.position = base + Vector3(0, height * 0.5, 0)
	var cs := CollisionShape3D.new()
	var shape := CylinderShape3D.new()
	shape.radius = radius + 0.05
	shape.height = height
	cs.shape = shape
	body.add_child(cs)
	if not outside:
		body.add_to_group(&"nav")
	add_child(body)
	var lean := Vector3(_rng.randf_range(-0.3, 0.3), 0, _rng.randf_range(-0.3, 0.3)) * (1.0 if outside else 0.4)
	var top := base + Vector3(0, height, 0) + lean
	_limb(base, top, radius, radius * 0.45, layers)
	if outside:
		# Root flare, boughs, and foliage hung on them.
		_limb(base - Vector3(0, 0.1, 0), base + Vector3(0, 0.7, 0), radius * 1.7, radius * 0.95, layers)
		for i in 5:
			var ang := float(i) / 5.0 * TAU + _rng.randf() * 0.8
			var start := base.lerp(top, _rng.randf_range(0.5, 0.92))
			var reach := _rng.randf_range(1.6, 3.0)
			var tip := start + Vector3(cos(ang) * reach, _rng.randf_range(0.5, 1.6), sin(ang) * reach)
			_limb(start, tip, radius * 0.4, radius * 0.12, layers)
			_foliage(tip, _rng.randf_range(1.5, 2.3))
		_foliage(top + Vector3(0, 0.4, 0), 2.4)
	else:
		# The indoor sapling reaches for the skylight: thin boughs, leaves near the top.
		for i in 6:
			var ang := float(i) / 6.0 * TAU + _rng.randf()
			var start := base.lerp(top, _rng.randf_range(0.55, 0.95))
			var reach := _rng.randf_range(0.35, 0.8)
			var tip := start + Vector3(cos(ang) * reach, _rng.randf_range(0.2, 0.6), sin(ang) * reach)
			_limb(start, tip, radius * 0.3, 0.006, layers)
			var phase := _rng.randf() * TAU
			for k in 26:
				var p := start.lerp(tip, _rng.randf_range(0.3, 1.1)) + Vector3(_rng.randfn(0.0, 0.1), _rng.randfn(0.0, 0.1), _rng.randfn(0.0, 0.1))
				var s := _rng.randf_range(0.09, 0.15)
				var b := Basis(Vector3.UP, _rng.randf() * TAU) * Basis(Vector3.RIGHT, _rng.randf_range(0.6, 2.2))
				_push_leaf(b.scaled_local(Vector3(s, s, 1.0)), p, _leaf_color(false), _cell(LIVE_CELLS), 0.5, phase)


## A mass of leaves for a tree crown: a dark core so the sky does not show
## through, and a ragged shell of leaf cards that moves in the wind.
func _foliage(center: Vector3, size: float) -> void:
	_batch(_lump(), Transform3D(Basis(Vector3.UP, _rng.randf() * TAU).scaled(Vector3(size * 0.5, size * 0.4, size * 0.5)), center), &"canopy", SUN_LAYERS)
	var phase := _rng.randf() * TAU
	for i in int(105 * size):
		var dir := Vector3(_rng.randfn(0.0, 1.0), _rng.randfn(0.0, 0.7), _rng.randfn(0.0, 1.0)).normalized()
		var p := center + dir * size * _rng.randf_range(0.45, 0.92) * Vector3(1.0, 0.75, 1.0)
		var s := _rng.randf_range(0.27, 0.5)
		var b := Basis(Vector3.UP, _rng.randf() * TAU) * Basis(Vector3.RIGHT, _rng.randf_range(0.9, 2.5))
		_push_leaf(b.scaled_local(Vector3(s, s, 1.0)), p, _leaf_color(_rng.randf() < 0.04) * 0.8, _cell(LIVE_CELLS), 1.2, phase + _rng.randf())


## Undergrowth: big ferns, nettles gone to head height, something dark behind.
func _bush(center: Vector3, size: float) -> void:
	_batch(_lump(), Transform3D(Basis(Vector3.UP, _rng.randf() * TAU).scaled(Vector3(size * 0.6, size * 0.4, size * 0.6)), center + Vector3(0, size * 0.2, 0)), &"canopy", SUN_LAYERS)
	for i in 5:
		var p := center + Vector3(_rng.randf_range(-0.6, 0.6) * size, 0.0, _rng.randf_range(-0.6, 0.6) * size)
		var kind := i % 3
		if kind == 0:
			_plant("fern_02", FERNS[_rng.randi() % FERNS.size()], p, size * _rng.randf_range(0.7, 1.0), true)
		elif kind == 1:
			_plant("shrub_03", SHRUBS[_rng.randi() % SHRUBS.size()], p, size * _rng.randf_range(2.2, 3.2), true)
		else:
			_plant("nettle_plant", NETTLES[_rng.randi() % 2], p, size * _rng.randf_range(2.4, 3.4), true)


## Distant trees: no collision, no detail, just the wall of the forest.
func _far_tree(base: Vector3, height: float) -> void:
	var cyl := CylinderMesh.new()
	cyl.top_radius = 0.22
	cyl.bottom_radius = 0.5
	cyl.height = height
	cyl.radial_segments = 6
	cyl.rings = 1
	var lean := Basis(Vector3.RIGHT, _rng.randf_range(-0.07, 0.07)) * Basis(Vector3.BACK, _rng.randf_range(-0.07, 0.07))
	_batch(cyl, Transform3D(lean, base + Vector3(0, height * 0.5, 0)), &"bark", SUN_LAYERS)
	for i in 5:
		var r := _rng.randf_range(2.4, 4.6)
		var at := base + Vector3(_rng.randf_range(-3.2, 3.2), height * _rng.randf_range(0.5, 1.05), _rng.randf_range(-3.2, 3.2))
		var turn := Basis(Vector3.UP, _rng.randf() * TAU) * Basis(Vector3.RIGHT, _rng.randf_range(-0.4, 0.4))
		_batch(_lump(), Transform3D(turn.scaled(Vector3(r, r * _rng.randf_range(0.6, 0.85), r)), at), &"canopy", SUN_LAYERS)
		# Sprays of leaf at the edge, so the outline is not a drawn one.
		for k in 9:
			var dir := Vector3(_rng.randfn(0.0, 1.0), _rng.randfn(0.0, 0.6), _rng.randfn(0.0, 1.0)).normalized()
			var s := _rng.randf_range(0.9, 1.7)
			var b := Basis(Vector3.UP, _rng.randf() * TAU) * Basis(Vector3.RIGHT, _rng.randf_range(0.9, 2.4))
			_push_leaf(b.scaled_local(Vector3(s, s, 1.0)), at + dir * r * Vector3(0.95, 0.7, 0.95), _leaf_color(false) * 0.55, _cell(LIVE_CELLS), 1.6, _rng.randf() * TAU)


func _flush_leaves() -> void:
	for zone: StringName in _leaves:
		_zone = zone
		var leaves: Array = _leaves[zone]
		if leaves.is_empty():
			continue
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.use_custom_data = true
		var quad := QuadMesh.new()
		quad.size = Vector2(1, 1)
		quad.center_offset = Vector3(0, 0.5, 0)
		mm.mesh = quad
		mm.instance_count = leaves.size()
		for i in leaves.size():
			mm.set_instance_transform(i, leaves[i][0])
			mm.set_instance_color(i, leaves[i][1])
			mm.set_instance_custom_data(i, leaves[i][2])
		var mmi := MultiMeshInstance3D.new()
		mmi.multimesh = mm
		mmi.material_override = Mats.get_mat(&"leaf")
		mmi.layers = SUN_LAYERS if zone == &"outside" else 1
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_put(mmi)
	_leaves.clear()


# ---------------------------------------------------------------- effects

func dust_emitter(amount: int, extents: Vector3, lifetime: float) -> CPUParticles3D:
	var p := CPUParticles3D.new()
	p.amount = amount
	p.lifetime = lifetime
	p.one_shot = true
	p.explosiveness = 0.0
	p.emitting = false
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	p.emission_box_extents = extents
	p.direction = Vector3.DOWN
	p.spread = 40.0
	p.initial_velocity_min = 0.0
	p.initial_velocity_max = 0.06
	p.gravity = Vector3(0, -0.25, 0)
	p.scale_amount_min = 0.5
	p.scale_amount_max = 1.4
	var quad := QuadMesh.new()
	quad.size = Vector2(0.009, 0.009)
	var mat := StandardMaterial3D.new()
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	mat.albedo_color = Color(0.85, 0.82, 0.74, 0.42)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.roughness = 1.0
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	quad.material = mat
	p.mesh = quad
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return p


## The silent twin of footsteps overhead: dust shaken loose from the ceiling.
func ceiling_dust(upper_pos: Vector3) -> void:
	if _dust_cooldown > 0.0 or upper_pos.y < UP - 0.5:
		return
	var below := Vector3(upper_pos.x, 1.0, upper_pos.z)
	var room := graph.room_at(below)
	if room == &"lobby" or room == &"outside" or room == &"stairs":
		return
	_dust_cooldown = 0.3
	var p := dust_emitter(16, Vector3(0.25, 0.01, 0.25), 2.6)
	p.explosiveness = 0.85
	p.position = Vector3(upper_pos.x, H - 0.04, upper_pos.z)
	add_child(p)
	p.emitting = true
	get_tree().create_timer(3.4).timeout.connect(p.queue_free)


## Water coming through the ceiling: a drop you can watch fall, the sound when
## it lands, and a ring on the puddle. `catch_height` > 0 means it lands in
## something before it reaches the floor.
func _drip(pos: Vector3, room: StringName, catch_height: float = 0.0) -> void:
	var drop := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 0.008
	sm.height = 0.034
	sm.radial_segments = 6
	sm.rings = 3
	drop.mesh = sm
	drop.material_override = Mats.get_mat(&"water_drop")
	drop.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	drop.visible = false
	drop.position = pos
	add_child(drop)
	_drips.append({"pos": pos, "room": room, "catch": catch_height, "drop": drop, "wait": _rng.randf_range(0.5, 3.0), "speed": -1.0})


func _update_drips(delta: float) -> void:
	for d: Dictionary in _drips:
		var drop: MeshInstance3D = d.drop
		if float(d.speed) < 0.0:
			d.wait = float(d.wait) - delta
			if float(d.wait) <= 0.0:
				d.speed = 0.0
				drop.position = d.pos
				drop.visible = true
			continue
		d.speed = float(d.speed) + 9.8 * delta
		drop.position.y -= float(d.speed) * delta
		var land: float = maxf(float(d.catch), 0.012)
		if drop.position.y <= land:
			drop.visible = false
			d.speed = -1.0
			d.wait = _rng.randf_range(1.3, 4.2)
			var at := Vector3(drop.position.x, land, drop.position.z)
			Sfx.play_at(&"drip", at, -9.0, Sfx.rpitch(1.0 if float(d.catch) <= 0.0 else 0.8, 0.25), 2.0)
			if float(d.catch) <= 0.0:
				ripple_at(at, 1.0, d.room)
	# Age the rings that are spreading.
	for mat: ShaderMaterial in _ripples:
		var rings: PackedVector4Array = _ripples[mat]
		var live := false
		for i in rings.size():
			if rings[i].z >= 0.0:
				rings[i].z += delta
				if rings[i].z > 3.2:
					rings[i].z = -1.0
				live = true
		if live:
			mat.set_shader_parameter("ripples", rings)


## A ring spreading on standing water (a drip landing, a foot going in).
func ripple_at(pos: Vector3, strength: float, room: StringName = &"") -> void:
	if room == &"":
		room = graph.room_at(pos)
	var mat: ShaderMaterial = floors.get(room)
	if mat == null:
		return
	if not _ripples.has(mat):
		_ripples[mat] = PackedVector4Array([Vector4(0, 0, -1, 0), Vector4(0, 0, -1, 0), Vector4(0, 0, -1, 0), Vector4(0, 0, -1, 0)])
	var rings: PackedVector4Array = _ripples[mat]
	var slot := 0
	for i in rings.size():
		if rings[i].z < 0.0:
			slot = i
			break
		if rings[i].z > rings[slot].z:
			slot = i
	rings[slot] = Vector4(pos.x, pos.z, 0.0, strength)
	_ripples[mat] = rings
	mat.set_shader_parameter("ripples", rings)


## The building is never silent and never still: it settles, the wind finds a
## way in and moves everything that hangs, something dry shifts in a corner.
func _update_ambience(delta: float) -> void:
	if gust > 0.0:
		gust = maxf(0.0, gust - delta * 0.22)
		Mats.set_wind(gust)
	_ambient_cd -= delta
	if _ambient_cd > 0.0 or Game.player == null or not is_instance_valid(Game.player):
		return
	_ambient_cd = _rng.randf_range(9.0, 21.0)
	var here := Game.player.global_position
	var roll := _rng.randf()
	if roll < 0.42:
		# A beam taking up the strain somewhere the player is not.
		var spots := [Vector3(13.5, 2.8, 2.5), Vector3(2.0, UP + 2.6, 6.8), Vector3(12.0, 2.8, 11.0), Vector3(8.0, 5.8, 3.0), Vector3(3.0, 2.8, 2.0), Vector3(14.0, UP + 2.6, 6.8)]
		var spot: Vector3 = spots[_rng.randi() % spots.size()]
		if spot.distance_to(here) > 5.0:
			Sfx.play_at(&"settle", spot, _rng.randf_range(-13.0, -6.0), Sfx.rpitch(0.9, 0.25), 7.0)
	elif roll < 0.78:
		gust = 1.0
		Sfx.play_at(&"gust", Vector3(4.5, TOP, 11.25), -9.0 if graph.is_inside(here) else -4.0, Sfx.rpitch(1.0, 0.15), 14.0)
		if _leaf_fall != null:
			_leaf_fall.amount = 9
			get_tree().create_timer(6.0).timeout.connect(func() -> void: _leaf_fall.amount = 5)
	else:
		var heaps := [Vector3(1.2, 0.05, 6.3), Vector3(4.5, 0.05, 12.9), Vector3(1.2, 0.05, 0.8), Vector3(2.0, UP + 0.05, 2.0)]
		var heap: Vector3 = heaps[_rng.randi() % heaps.size()]
		if heap.distance_to(here) > 3.5:
			Sfx.play_at(&"rustle", heap, _rng.randf_range(-16.0, -10.0), Sfx.rpitch(1.0, 0.2), 4.0)


## Shattered glass on the floor becomes a loud surface to walk on.
func add_glass_patch(pos: Vector3, radius: float) -> void:
	if pos.y > 1.5:
		return
	var rect := Rect2(pos.x - radius, pos.z - radius, radius * 2.0, radius * 2.0)
	surfaces.push_front({"rect": rect, "type": &"glass"})
	_shards(rect, 40)


func surface_at(pos: Vector3) -> StringName:
	if pos.y > UP - 0.6:
		return &"tile"
	var p := Vector2(pos.x, pos.z)
	var found: StringName = &""
	for s: Dictionary in surfaces:
		if (s.rect as Rect2).has_point(p):
			var type: StringName = s.type
			if type == &"glass":
				return type
			if found == &"" or type == &"water":
				found = type
	if found != &"":
		return found
	return &"tile"


## Where the hunter leaves the pack after a catch: deeper every time.
func pack_spot(catch_count: int, caught_at: Vector3) -> Vector3:
	if catch_count <= 1:
		return caught_at
	if catch_count == 2:
		return Vector3(9.0, 0.02, 2.6)
	return Vector3(2.4, UP + 0.02, 1.3)


# ---------------------------------------------------------------- navigation

func _bake_nav() -> void:
	var nm := NavigationMesh.new()
	nm.cell_size = 0.1
	nm.cell_height = 0.1
	nm.agent_radius = 0.3
	nm.agent_height = 1.8
	nm.agent_max_climb = 0.3
	nm.agent_max_slope = 50.0
	nm.geometry_parsed_geometry_type = NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS
	nm.geometry_source_geometry_mode = NavigationMesh.SOURCE_GEOMETRY_GROUPS_WITH_CHILDREN
	nm.geometry_source_group_name = &"nav"
	var source := NavigationMeshSourceGeometryData3D.new()
	NavigationServer3D.parse_source_geometry_data(nm, source, self)
	NavigationServer3D.bake_from_source_geometry_data(nm, source)
	_nav_region = NavigationRegion3D.new()
	_nav_region.navigation_mesh = nm
	add_child(_nav_region)
	nav_map = get_world_3d().navigation_map


## True once the navigation server has synced the baked mesh.
func nav_ready() -> bool:
	if not nav_map.is_valid():
		return false
	var path := NavigationServer3D.map_get_path(nav_map, nest_pos, Vector3(4.5, 0.0, 12.0), true)
	return path.size() >= 2 and path[path.size() - 1].distance_to(Vector3(4.5, 0.0, 12.0)) < 1.0


func find_path(from: Vector3, to: Vector3) -> PackedVector3Array:
	if not nav_map.is_valid():
		return PackedVector3Array([from, to])
	var path := NavigationServer3D.map_get_path(nav_map, from, to, true)
	if path.size() < 2:
		return PackedVector3Array([from, to])
	return path


func snap_to_nav(p: Vector3) -> Vector3:
	if not nav_map.is_valid():
		return p
	return NavigationServer3D.map_get_closest_point(nav_map, p)
