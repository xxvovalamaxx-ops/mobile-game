class_name Building
extends Node3D
## Building #1: an overgrown district clinic, assembled from boxes at load.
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
## Greybox geometry and procedural materials; rooms, portals, surface zones and
## props are all declared in this file so the layout changes in one place.

const T := 0.2      # wall thickness
const H := 3.0      # ground-floor ceiling
const UP := 3.2     # upper floor level
const TOP := 6.2    # upper ceiling
const SUN_LAYERS := 3   # render layers 1+2: lit by the sun as well

var graph := RoomGraph.new()
var doors: Dictionary = {}            # id -> Draggable (hinged doors on portals)
var draggables: Array[Draggable] = []
var entry_door: Draggable
var surfaces: Array[Dictionary] = []  # { rect: Rect2 (x, z), type }
var spawn_pos := Vector3(4.5, 0.05, 19.6)
var spawn_yaw := 0.0
var nest_pos := Vector3(1.5, UP + 0.05, 1.6)
var exit_line_z := 17.4
var nav_map: RID

var _nav_region: NavigationRegion3D
var _leaves_in: Array = []    # [Transform3D, Color]
var _leaves_out: Array = []
var _door_light: SpotLight3D
var _dust_cooldown := 0.0
var _rng := RandomNumberGenerator.new()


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
	_build_outside()
	_build_lights()
	_flush_leaves()
	_bake_nav()


func _physics_process(delta: float) -> void:
	_dust_cooldown -= delta
	if _door_light != null and entry_door != null:
		_door_light.light_energy = 2.6 * entry_door.open_fraction()
		_door_light.visible = _door_light.light_energy > 0.02


# ---------------------------------------------------------------- graph

func _build_graph() -> void:
	var g := graph
	g.add_room(&"outside", [AABB(Vector3(-40, -2, 14.1), Vector3(100, 30, 60))])
	_room(&"lobby", [_aabb(0, -0.5, 8, 9, TOP, 14)], [Vector3(4.5, 0, 12.3), Vector3(2.2, 0, 9.4), Vector3(7.4, 0, 11.9), Vector3(4.6, 0, 8.9)])
	_room(&"corridor", [_aabb(0, -0.5, 5.5, 16, 3.1, 8)], [Vector3(3, 0, 6.8), Vector3(8, 0, 6.9), Vector3(12.6, 0, 6.2), Vector3(14.6, 0, 7.2)])
	_room(&"exam", [_aabb(0, -0.5, 0, 6, 3.1, 5.5)], [Vector3(3.1, 0, 3.6), Vector3(4.9, 0, 2.2), Vector3(1.4, 0, 4.4)])
	_room(&"kitchen", [_aabb(9, -0.5, 8, 16, 3.1, 14)], [Vector3(11.5, 0, 9.2), Vector3(14.0, 0, 11.9), Vector3(10.4, 0, 12.4)])
	_room(&"store", [_aabb(10, -0.5, 0, 16, 3.1, 5.5)], [Vector3(13.0, 0, 3.4), Vector3(11.6, 0, 1.8)])
	_room(&"stairs", [_aabb(6, -0.5, 0, 10, 3.1, 5.5), _aabb(6, 3.1, 1.15, 8, TOP, 5.5)], [Vector3(9.0, 0, 3.2), Vector3(9.0, 0, 1.4)])
	_room(&"upper_hall", [_aabb(0, 3.1, 5.5, 16, TOP, 8), _aabb(6, 3.1, 0, 10, TOP, 1.15), _aabb(8, 3.1, 1.15, 10, TOP, 5.5)],
		[Vector3(3.0, UP, 6.8), Vector3(7.0, UP, 6.9), Vector3(12.0, UP, 6.8), Vector3(9.0, UP, 3.2), Vector3(8.6, UP, 0.6)], true)
	_room(&"ward", [_aabb(0, 3.1, 0, 6, TOP, 5.5)], [Vector3(1.8, UP, 1.9), Vector3(4.2, UP, 3.0), Vector3(3.0, UP, 4.5)], true)
	(g.rooms[&"store"] as RoomGraph.Room).wanderable = false

	g.add_portal(&"entry", &"outside", &"lobby", Vector3(4.5, 1.0, 14.0), 22.0)
	g.add_portal(&"lobby_corridor", &"lobby", &"corridor", Vector3(3.5, 1.0, 8.0))
	g.add_portal(&"corridor_exam", &"corridor", &"exam", Vector3(3.0, 1.0, 5.5))
	g.add_portal(&"corridor_kitchen", &"corridor", &"kitchen", Vector3(11.55, 1.0, 8.0), 24.0)
	g.add_portal(&"corridor_store", &"corridor", &"store", Vector3(13.05, 1.0, 5.5), 24.0)
	g.add_portal(&"corridor_stairs", &"corridor", &"stairs", Vector3(8.0, 1.0, 5.5))
	g.add_portal(&"stairs_upper", &"stairs", &"upper_hall", Vector3(7.0, UP + 1.0, 0.9), 0.0, true, 2.0)
	g.add_portal(&"upper_ward", &"upper_hall", &"ward", Vector3(3.0, UP + 1.0, 5.5))
	# The balcony: sound passes freely between the upper hall and the lobby.
	g.add_portal(&"atrium", &"upper_hall", &"lobby", Vector3(4.5, UP + 1.0, 8.0), 0.0, false)


func _room(id: StringName, boxes: Array, wander: Array, upper: bool = false) -> void:
	var room := graph.add_room(id, boxes, upper)
	for p: Vector3 in wander:
		room.wander_points.append(p)


func _aabb(x0: float, y0: float, z0: float, x1: float, y1: float, z1: float) -> AABB:
	return AABB(Vector3(x0, y0, z0), Vector3(x1 - x0, y1 - y0, z1 - z0))


# ---------------------------------------------------------------- helpers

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
func _wall_x(z: float, x0: float, x1: float, y0: float, y1: float, mat: StringName, openings: Array = [], layers: int = 1) -> void:
	var cursor := x0
	for o: Vector3 in openings:
		if o.x > cursor:
			_box(Vector3(cursor, y0, z - T * 0.5), Vector3(o.x, y1, z + T * 0.5), mat, true, layers)
		if y0 + o.z < y1:
			_box(Vector3(o.x, y0 + o.z, z - T * 0.5), Vector3(o.y, y1, z + T * 0.5), mat, true, layers)
		cursor = o.y
	if cursor < x1:
		_box(Vector3(cursor, y0, z - T * 0.5), Vector3(x1, y1, z + T * 0.5), mat, true, layers)


## Wall running along Z at position x. Openings are Vector3(start_z, end_z, height).
func _wall_z(x: float, z0: float, z1: float, y0: float, y1: float, mat: StringName, openings: Array = [], layers: int = 1) -> void:
	var cursor := z0
	for o: Vector3 in openings:
		if o.x > cursor:
			_box(Vector3(x - T * 0.5, y0, cursor), Vector3(x + T * 0.5, y1, o.x), mat, true, layers)
		if y0 + o.z < y1:
			_box(Vector3(x - T * 0.5, y0 + o.z, o.x), Vector3(x + T * 0.5, y1, o.y), mat, true, layers)
		cursor = o.y
	if cursor < z1:
		_box(Vector3(x - T * 0.5, y0, cursor), Vector3(x + T * 0.5, y1, z1), mat, true, layers)


## Floor slab between storeys: ceiling face below, floor face above.
func _slab(x0: float, z0: float, x1: float, z1: float) -> void:
	_box(Vector3(x0, H, z0), Vector3(x1, H + 0.08, z1), &"ceiling")
	_box(Vector3(x0, H + 0.08, z0), Vector3(x1, UP, z1), &"floor_upper")


func _surface(x0: float, z0: float, x1: float, z1: float, type: StringName) -> void:
	surfaces.append({"rect": Rect2(x0, z0, x1 - x0, z1 - z0), "type": type})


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


func _door(id: StringName, hinge: Vector3, base_yaw: float, width: float, portal_id: StringName, mat: StringName = &"wood") -> Draggable:
	var d := Draggable.new()
	d.name = "Door_" + String(id)
	d.mode = Draggable.Mode.HINGE
	d.display_name = "Door"
	d.position = hinge
	d.base_yaw = base_yaw
	d.leaf_size = Vector3(width, 2.08, 0.06)
	d.max_value = 1.75
	_prop(d, &"wood", [&"heavy"], &"intact")
	_leaf_mesh(d, d.leaf_size, mat)
	# Handle.
	var handle := MeshInstance3D.new()
	var hm := BoxMesh.new()
	hm.size = Vector3(0.12, 0.03, 0.14)
	handle.mesh = hm
	handle.material_override = Mats.get_mat(&"metal")
	handle.position = Vector3(width * 0.88, 1.0, 0.0)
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


# ---------------------------------------------------------------- shell

func _build_shell() -> void:
	# Ground floor and outer walls.
	_box(Vector3(-0.1, -0.25, -0.1), Vector3(16.1, 0.0, 14.1), &"floor")
	_wall_x(14.0, -0.1, 16.1, 0.0, 6.4, &"facade", [Vector3(3.95, 5.05, 2.1)], SUN_LAYERS)
	_wall_x(0.0, -0.1, 16.1, 0.0, 6.4, &"wall")
	_wall_z(0.0, 0.0, 14.0, 0.0, 6.4, &"facade", [], SUN_LAYERS)
	_wall_z(16.0, 0.0, 14.0, 0.0, 6.4, &"wall")

	# Corridor walls (ground).
	_wall_x(8.0, 0.1, 15.9, 0.0, H, &"wall", [Vector3(2.5, 4.5, 2.4), Vector3(11.0, 12.1, 2.1)])
	_wall_x(5.5, 0.1, 15.9, 0.0, H, &"wall", [Vector3(2.4, 3.6, 2.1), Vector3(6.2, 9.8, 2.6), Vector3(12.5, 13.6, 2.1)])
	# Room dividers.
	_wall_z(9.0, 8.1, 13.9, 0.0, 6.4, &"wall_kitchen")
	_wall_z(6.0, 0.1, 5.4, 0.0, TOP, &"wall")
	_wall_z(10.0, 0.1, 5.4, 0.0, TOP, &"wall")
	_wall_z(8.0, 1.15, 5.4, 0.0, UP + 1.0, &"wall")

	# Upper storey walls.
	_wall_x(5.5, 0.1, 6.0, UP, TOP, &"wall_ward", [Vector3(2.4, 3.6, 2.1)])
	_box(Vector3(6.0, UP, 5.45), Vector3(8.0, UP + 1.0, 5.55), &"wood")              # guard over the stair hole
	_wall_x(5.5, 10.0, 15.9, UP, TOP, &"wall")
	_wall_x(8.0, 9.0, 15.9, H, 6.4, &"wall")
	# Balcony rail over the lobby: see-through, so whatever walks up there shows.
	_blocker(Vector3(0.1, UP, 7.95), Vector3(9.0, UP + 1.05, 8.05))
	_box(Vector3(0.1, UP + 0.98, 7.96), Vector3(9.0, UP + 1.05, 8.04), &"wood", false)
	_box(Vector3(0.1, UP, 7.96), Vector3(9.0, UP + 0.06, 8.04), &"wood", false)
	for i in 20:
		_box(Vector3(0.3 + i * 0.45, UP, 7.98), Vector3(0.34 + i * 0.45, UP + 1.0, 8.02), &"metal", false)

	# Floor slabs between storeys.
	_slab(0.0, 5.4, 16.0, 8.1)     # corridor ceiling / upper hall floor
	_slab(0.0, 0.0, 6.0, 5.5)      # exam ceiling / ward floor
	_slab(10.0, 0.0, 16.0, 5.5)    # store ceiling
	_slab(9.0, 8.0, 16.0, 14.0)    # kitchen ceiling
	_slab(6.0, 0.0, 10.0, 1.15)    # stair landing
	_slab(8.0, 1.15, 10.0, 5.5)    # walkway beside the stair hole

	# Roof with the shattered skylight over the lobby.
	_box(Vector3(-0.1, TOP, -0.1), Vector3(16.1, TOP + 0.2, 10.0), &"ceiling")
	_box(Vector3(-0.1, TOP, 12.5), Vector3(16.1, TOP + 0.2, 14.1), &"ceiling")
	_box(Vector3(-0.1, TOP, 10.0), Vector3(3.0, TOP + 0.2, 12.5), &"ceiling")
	_box(Vector3(6.0, TOP, 10.0), Vector3(16.1, TOP + 0.2, 12.5), &"ceiling")
	for i in 3:
		_box(Vector3(3.0 + (i + 1) * 0.75, TOP + 0.05, 10.0), Vector3(3.06 + (i + 1) * 0.75, TOP + 0.12, 12.5), &"metal", false)
	_box(Vector3(3.0, TOP + 0.05, 11.2), Vector3(6.0, TOP + 0.12, 11.26), &"metal", false)


func _build_stairs() -> void:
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
		_box(Vector3(6.1, 0.0, z1), Vector3(7.9, rise * float(i + 1) / steps - 0.03, z0), &"concrete", false)


func _build_doors() -> void:
	entry_door = _door(&"entry", Vector3(3.95, 0.0, 14.0), 0.0, 1.1, &"entry")
	entry_door.auto_close = 1.15
	entry_door.resistance = 1.25
	entry_door.display_name = "Front door"
	entry_door.pitch = 0.85
	var kitchen := _door(&"kitchen", Vector3(12.1, 0.0, 8.0), PI, 1.1, &"corridor_kitchen", &"wood_pale")
	kitchen.display_name = "Kitchen door"
	var store := _door(&"store", Vector3(12.5, 0.0, 5.5), 0.0, 1.1, &"corridor_store")
	store.display_name = "Storeroom door"
	store.locked = true
	store.key_item = &"keys"
	store.unlocked.connect(func() -> void: (graph.rooms[&"store"] as RoomGraph.Room).wanderable = true)


# ---------------------------------------------------------------- rooms

func _build_lobby() -> void:
	# Reception desk: public side faces the entrance, staff side faces north.
	_box(Vector3(5.8, 0.98, 9.4), Vector3(8.2, 1.04, 10.1), &"wood")          # top
	_box(Vector3(5.8, 0.0, 10.04), Vector3(8.2, 0.98, 10.1), &"wood")         # public panel
	_box(Vector3(5.8, 0.0, 9.4), Vector3(5.86, 0.98, 10.04), &"wood")
	_box(Vector3(8.14, 0.0, 9.4), Vector3(8.2, 0.98, 10.04), &"wood")
	_box(Vector3(6.1, 0.0, 9.42), Vector3(7.0, 0.6, 10.0), &"wood_pale")      # pedestal under the drawer
	_drawer(Vector3(6.55, 0.63, 9.42), PI, 0.8, 0.55, 0.3, [&"battery", &"bandage"])
	_item(&"keys", Vector3(6.35, 1.045, 9.78), 0.6)
	_item(&"note_reception", Vector3(7.55, 1.045, 9.8), 0.2)

	_box(Vector3(0.15, 0.0, 9.2), Vector3(0.75, 0.45, 11.6), &"wood_pale")    # bench
	_box(Vector3(0.15, 0.45, 9.2), Vector3(0.27, 0.95, 11.6), &"wood_pale")
	# Rubble from the skylight and a sapling growing towards it.
	_box(Vector3(6.2, 0.0, 12.2), Vector3(7.3, 0.35, 13.2), &"concrete")
	_box(Vector3(6.6, 0.3, 12.5), Vector3(7.5, 0.6, 13.3), &"concrete")
	_box(Vector3(2.0, 0.0, 12.9), Vector3(2.9, 0.25, 13.6), &"concrete")
	_tree(Vector3(3.3, 0.0, 10.55), 4.4, 0.05, false)

	_surface(2.6, 11.9, 6.4, 13.9, &"leaves")
	_surface(3.6, 10.1, 5.5, 11.7, &"glass")
	_litter(Rect2(1.5, 10.5, 6.0, 3.4), 520, false)
	_litter(Rect2(0.2, 8.2, 8.6, 5.7), 260, false)
	_shards(Rect2(3.6, 10.1, 1.9, 1.6), 260)
	# Growth spilling over the balcony, around the door and down the walls.
	for i in 9:
		_strand(Vector3(0.6 + i * 0.95 + _rng.randf() * 0.3, UP + 0.1, 8.12), _rng.randf_range(0.8, 2.3), false)
	for i in 4:
		_strand(Vector3(3.3 + i * 0.75, TOP, 10.1 + _rng.randf() * 2.3), _rng.randf_range(1.0, 2.6), false)
	_ivy(Vector3(0.11, 0.3, 9.0), Vector3(0, 0, 4.5), Vector3(0, 4.5, 0), Vector3.RIGHT, 170, false)
	_ivy(Vector3(1.0, 2.2, 13.89), Vector3(5.5, 0, 0), Vector3(0, 3.2, 0), Vector3.FORWARD, 150, false)
	_ivy(Vector3(8.89, 0.2, 10.6), Vector3(0, 0, 3.0), Vector3(0, 3.6, 0), Vector3.LEFT, 110, false)

	# Light shaft under the skylight.
	for yaw in [0.0, PI * 0.5]:
		var shaft := MeshInstance3D.new()
		var quad := QuadMesh.new()
		quad.size = Vector2(2.6, TOP)
		shaft.mesh = quad
		shaft.material_override = Mats.get_mat(&"shaft")
		shaft.position = Vector3(4.5, TOP * 0.5, 11.25)
		shaft.rotation.y = yaw
		shaft.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(shaft)
	var motes := dust_emitter(40, Vector3(1.1, 2.6, 1.0), 9.0)
	motes.position = Vector3(4.5, 3.0, 11.25)
	motes.one_shot = false
	motes.gravity = Vector3(0, -0.02, 0)
	motes.preprocess = 6.0
	add_child(motes)
	motes.emitting = true


func _build_corridor() -> void:
	# A gurney left at the dead end, and a toppled cabinet.
	_box(Vector3(14.0, 0.55, 5.7), Vector3(15.8, 0.63, 6.3), &"cloth")
	for p in [Vector3(14.1, 0, 5.75), Vector3(15.7, 0, 5.75), Vector3(14.1, 0, 6.25), Vector3(15.7, 0, 6.25)]:
		_box(p - Vector3(0.02, 0, 0.02), p + Vector3(0.02, 0.55, 0.02), &"metal", false)
	_blocker(Vector3(14.0, 0.0, 5.7), Vector3(15.8, 0.5, 6.3))
	_box(Vector3(0.2, 0.0, 6.9), Vector3(1.6, 0.5, 7.7), &"metal")
	_item(&"bottle", Vector3(1.0, 0.5, 7.3), 0.4)
	# Broken glass in front of the kitchen door; a quiet lane runs along the far wall.
	_surface(10.2, 6.45, 12.9, 7.9, &"glass")
	_shards(Rect2(10.2, 6.45, 2.7, 1.45), 170)
	_surface(6.6, 6.0, 8.6, 7.6, &"water")
	_surface(0.2, 5.7, 2.4, 6.85, &"leaves")
	_litter(Rect2(0.2, 5.7, 2.4, 1.2), 150, false)
	_litter(Rect2(0.2, 5.6, 15.6, 2.3), 170, false)
	for x in [1.2, 5.0, 9.4, 13.3, 15.2]:
		_strand(Vector3(x, H, 5.9 + _rng.randf() * 1.8), _rng.randf_range(0.5, 1.4), false)
	_ivy(Vector3(4.6, 0.1, 7.89), Vector3(5.5, 0, 0), Vector3(0, 2.6, 0), Vector3.FORWARD, 120, false)
	_drip(Vector3(7.6, H - 0.05, 6.8))
	_item(&"note_kitchen", Vector3(10.75, 1.45, 7.885), 0.0).rotation = Vector3(-PI * 0.5, 0, 0)


func _build_exam() -> void:
	_box(Vector3(1.0, 0.68, 1.5), Vector3(2.9, 0.76, 2.25), &"cloth")                 # exam table
	_box(Vector3(1.1, 0.0, 1.6), Vector3(2.8, 0.68, 2.15), &"metal")
	_box(Vector3(3.4, 0.0, 0.1), Vector3(4.6, 0.58, 0.7), &"wood_pale")               # cabinet
	_box(Vector3(3.4, 0.92, 0.1), Vector3(4.6, 0.97, 0.7), &"wood_pale")
	_box(Vector3(3.4, 0.58, 0.1), Vector3(3.45, 0.92, 0.7), &"wood_pale")
	_box(Vector3(4.55, 0.58, 0.1), Vector3(4.6, 0.92, 0.7), &"wood_pale")
	_drawer(Vector3(4.0, 0.6, 0.7), 0.0, 1.0, 0.5, 0.3, [&"bandage", &"antiseptic"])
	_box(Vector3(0.1, 0.0, 3.3), Vector3(0.7, 0.85, 4.9), &"enamel")                  # sink counter
	_item(&"bottle", Vector3(0.4, 0.85, 3.7), 1.0)
	_item(&"bottle", Vector3(4.2, 0.97, 0.4), 2.0)
	# The door rotted off its hinges long ago.
	var fallen := _box(Vector3(2.2, 0.0, 4.0), Vector3(3.3, 0.06, 5.3), &"wood", false)
	fallen.rotation.y = 0.35
	_surface(0.3, 0.3, 2.2, 1.3, &"leaves")
	_litter(Rect2(0.2, 0.2, 5.6, 5.2), 180, false)
	_ivy(Vector3(0.11, 0.2, 0.3), Vector3(0, 0, 2.6), Vector3(0, 2.6, 0), Vector3.RIGHT, 90, false)
	_strand(Vector3(5.2, H, 4.6), 1.1, false)
	_drip(Vector3(4.9, H - 0.05, 3.9))


func _build_kitchen() -> void:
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
	_box(Vector3(fx0 + 0.05, 0.9, fz0 + 0.04), Vector3(fx1 - 0.04, 0.92, fz1 - 0.04), &"metal", false)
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
	_prop(fridge, &"metal", [&"container", &"sealed", &"heavy", &"loud"], &"rusted")
	_leaf_mesh(fridge, fridge.leaf_size, &"enamel")
	var handle := MeshInstance3D.new()
	var hm := BoxMesh.new()
	hm.size = Vector3(0.04, 0.5, 0.06)
	handle.mesh = hm
	handle.material_override = Mats.get_mat(&"metal")
	handle.position = Vector3(fridge.leaf_size.x * 0.9, 1.1, -0.05)
	fridge.add_child(handle)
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
	_drawer(Vector3(11.4, 0.52, 13.3), PI, 0.82, 0.5, 0.3, [&"can_beans"])
	_item(&"bottle", Vector3(10.1, 0.92, 13.6), 0.0)
	_item(&"bottle", Vector3(12.6, 0.92, 13.55), 0.8)
	_item(&"can_beans", Vector3(13.4, 0.92, 13.6), 0.0)
	_box(Vector3(11.5, 0.7, 10.7), Vector3(13.0, 0.76, 11.6), &"wood")
	for p in [Vector3(11.6, 0, 10.8), Vector3(12.9, 0, 10.8), Vector3(11.6, 0, 11.5), Vector3(12.9, 0, 11.5)]:
		_box(p - Vector3(0.04, 0, 0.04), p + Vector3(0.04, 0.7, 0.04), &"wood", false)
	_blocker(Vector3(11.5, 0.0, 10.7), Vector3(13.0, 0.7, 11.6))
	_box(Vector3(11.9, 0.0, 12.0), Vector3(12.35, 0.45, 12.45), &"wood")
	_box(Vector3(13.3, 0.0, 10.2), Vector3(13.75, 0.45, 10.65), &"wood").rotation.y = 0.5
	_item(&"can_beans", Vector3(12.2, 0.76, 11.1), 0.0)
	_litter(Rect2(9.2, 8.2, 6.6, 5.6), 160, false)
	_ivy(Vector3(9.4, 0.4, 13.89), Vector3(6.0, 0, 0), Vector3(0, 2.4, 0), Vector3.FORWARD, 80, false)
	_strand(Vector3(14.6, H, 12.6), 1.3, false)
	_strand(Vector3(10.2, H, 9.0), 0.9, false)


func _build_store() -> void:
	# Shelving on three walls. Locked: the keys are on the reception desk.
	for y in [0.45, 1.0, 1.55]:
		_box(Vector3(10.15, y, 0.15), Vector3(15.85, y + 0.04, 0.6), &"wood_pale", false)
		_box(Vector3(15.4, y, 0.6), Vector3(15.85, y + 0.04, 5.2), &"wood_pale", false)
	_blocker(Vector3(10.15, 0.0, 0.15), Vector3(15.85, 1.9, 0.6))
	_blocker(Vector3(15.4, 0.0, 0.6), Vector3(15.85, 1.9, 5.2))
	for x in [10.15, 12.0, 13.9, 15.8]:
		_box(Vector3(x, 0.0, 0.15), Vector3(x + 0.05, 1.9, 0.6), &"wood_pale", false)
	_item(&"lamp_oil", Vector3(11.0, 1.04, 0.38), 0.2)
	_item(&"first_aid", Vector3(12.9, 1.04, 0.38), -0.3)
	_item(&"can_beans", Vector3(13.6, 0.49, 0.4), 0.0)
	_item(&"can_beans", Vector3(13.85, 0.49, 0.36), 0.0)
	_item(&"battery", Vector3(14.6, 1.04, 0.4), 0.9)
	_item(&"battery", Vector3(15.6, 1.04, 2.2), 0.4)
	_item(&"rope", Vector3(15.6, 0.49, 3.6), 0.0)
	_item(&"water_bottle", Vector3(15.62, 1.04, 4.4), 0.0)
	_item(&"bottle", Vector3(11.8, 0.49, 0.4), 0.0)
	_box(Vector3(10.3, 0.0, 3.9), Vector3(11.2, 0.6, 5.0), &"wood")           # crates
	_box(Vector3(10.4, 0.6, 4.1), Vector3(11.0, 1.05, 4.8), &"wood")
	_litter(Rect2(10.2, 0.2, 5.6, 5.1), 60, false)


func _build_upstairs() -> void:
	# The nook under the walkway.
	_box(Vector3(9.5, 0.0, 0.2), Vector3(9.9, 1.4, 1.6), &"wood_pale")
	_item(&"bottle", Vector3(9.7, 1.4, 0.7), 0.0)
	_litter(Rect2(8.2, 0.2, 1.7, 5.2), 70, false)

	# Upper hall: rubble where the roof gave in at the east end.
	_box(Vector3(13.6, UP, 5.7), Vector3(15.8, UP + 0.9, 7.8), &"concrete")
	_box(Vector3(12.8, UP, 6.6), Vector3(13.7, UP + 0.4, 7.7), &"concrete")
	for x in [1.5, 4.4, 7.2, 10.6]:
		_strand(Vector3(x, TOP, 5.8 + _rng.randf() * 1.9), _rng.randf_range(0.8, 2.0), false)

	# The ward: bed frames, and the nest in the far corner.
	for i in 3:
		var z := 0.5 + i * 1.6
		_box(Vector3(3.9, UP + 0.35, z), Vector3(5.8, UP + 0.45, z + 0.85), &"cloth")
		_box(Vector3(3.9, UP, z), Vector3(5.8, UP + 0.35, z + 0.85), &"metal")
	var nest := MeshInstance3D.new()
	var sphere := SphereMesh.new()
	sphere.radius = 1.0
	sphere.height = 0.7
	sphere.radial_segments = 16
	sphere.rings = 8
	nest.mesh = sphere
	nest.material_override = Mats.get_mat(&"cloth")
	nest.position = Vector3(1.1, UP + 0.12, 1.1)
	add_child(nest)
	_box(Vector3(0.15, UP, 3.2), Vector3(0.7, UP + 0.7, 4.4), &"wood")               # the hoard table
	_item(&"polaroid", Vector3(0.42, UP + 0.705, 3.5), 0.4)
	_item(&"bottle", Vector3(0.4, UP + 0.7, 4.1), 0.0)
	_item(&"jar_peaches", Vector3(0.45, UP + 0.7, 3.85), 0.0)
	_litter_at_height(Rect2(0.2, 0.2, 5.6, 5.2), UP, 160)
	_litter_at_height(Rect2(0.2, 5.6, 13.0, 2.3), UP, 120)
	_ivy(Vector3(0.11, UP + 0.1, 0.4), Vector3(0, 0, 4.8), Vector3(0, 2.8, 0), Vector3.RIGHT, 140, false)
	_ivy(Vector3(0.4, UP + 0.1, 0.11), Vector3(5.0, 0, 0), Vector3(0, 2.8, 0), Vector3.BACK, 110, false)


func _build_outside() -> void:
	_box(Vector3(-30, -0.3, 13.9), Vector3(46, -0.02, 46), &"ground", true, SUN_LAYERS, false)
	# The yard is fenced in by undergrowth; invisible walls keep the player near.
	for wall in [[Vector3(-6.5, 0, 14), Vector3(-6, 4, 27)], [Vector3(22, 0, 14), Vector3(22.5, 4, 27)], [Vector3(-6.5, 0, 26.5), Vector3(22.5, 4, 27)],
			[Vector3(-6.5, 0, 14.0), Vector3(-0.1, 4, 14.1)], [Vector3(16.1, 0, 14.0), Vector3(22.5, 4, 14.1)]]:
		_blocker(wall[0], wall[1], false)
	# Steps and a cracked path up to the door.
	_box(Vector3(3.6, -0.02, 14.1), Vector3(5.4, 0.0, 14.9), &"concrete", true, SUN_LAYERS, false)
	# Boarded windows on the facade.
	for wx in [1.2, 7.0, 10.6, 13.6]:
		_box(Vector3(wx, 1.0, 14.1), Vector3(wx + 1.5, 2.3, 14.16), &"black", false, SUN_LAYERS)
		for k in 3:
			var board := _box(Vector3(wx - 0.1, 1.15 + k * 0.42, 14.16), Vector3(wx + 1.6, 1.33 + k * 0.42, 14.2), &"wood", false, SUN_LAYERS)
			board.rotation.z = _rng.randf_range(-0.05, 0.05)
	for wx in [1.2, 4.0, 7.0, 10.6, 13.6]:
		_box(Vector3(wx, 4.0, 14.1), Vector3(wx + 1.5, 5.3, 14.16), &"black", false, SUN_LAYERS)
	var sign_label := Label3D.new()
	sign_label.text = "DIS RICT  CLIN C  4"
	sign_label.font_size = 96
	sign_label.pixel_size = 0.004
	sign_label.modulate = Color(0.13, 0.15, 0.12)
	sign_label.outline_size = 0
	sign_label.shaded = true
	sign_label.layers = SUN_LAYERS
	sign_label.position = Vector3(4.5, 2.75, 14.12)
	add_child(sign_label)

	for t in [[Vector3(-2.2, 0, 17.6), 7.5], [Vector3(10.2, 0, 21.4), 8.5], [Vector3(14.6, 0, 16.8), 6.5], [Vector3(0.4, 0, 24.2), 9.0], [Vector3(18.6, 0, 22.0), 8.0], [Vector3(-4.6, 0, 22.0), 8.0],
			[Vector3(-1.7, 0, 14.9), 9.5], [Vector3(17.6, 0, 15.2), 9.0], [Vector3(-5.2, 0, 16.2), 10.0], [Vector3(20.6, 0, 17.6), 10.0]]:
		_tree(t[0], t[1], 0.22 if float(t[1]) < 9.0 else 0.34, true)
	# Undergrowth crowding the corners of the building and the edges of the yard.
	for bush in [[Vector3(-1.2, 0, 15.6), 1.5], [Vector3(-3.6, 0, 15.4), 2.1], [Vector3(-5.4, 0, 18.6), 2.4], [Vector3(-5.6, 0, 23.0), 2.6],
			[Vector3(17.2, 0, 16.4), 1.7], [Vector3(19.8, 0, 15.2), 2.2], [Vector3(21.2, 0, 19.6), 2.5], [Vector3(21.0, 0, 24.0), 2.6],
			[Vector3(3.0, 0, 26.2), 2.4], [Vector3(9.0, 0, 26.4), 2.6], [Vector3(15.0, 0, 26.2), 2.4], [Vector3(0.7, 0, 14.6), 0.7], [Vector3(15.3, 0, 14.6), 0.8]]:
		_bush(bush[0], bush[1])
	# The forest beyond: dark shapes that close off the horizon.
	for i in 34:
		var ang := float(i) / 34.0 * TAU
		var far := Vector3(8.0 + cos(ang) * 30.0, 0.0, 14.0 + sin(ang) * 30.0)
		if far.x > -5.0 and far.x < 21.0 and far.z < 14.0:
			continue
		_far_tree(far, _rng.randf_range(11.0, 17.0))
	_litter(Rect2(-5.5, 14.2, 27.0, 12.0), 900, true)
	_surface(-6.0, 14.1, 22.0, 27.0, &"leaves")
	_ivy(Vector3(-0.1, 0.1, 14.21), Vector3(16.2, 0, 0), Vector3(0, 6.0, 0), Vector3.BACK, 1100, true)
	for i in 14:
		_strand(Vector3(0.3 + i * 1.15 + _rng.randf() * 0.4, 6.4, 14.22), _rng.randf_range(1.0, 3.4), true)
	for i in 4:
		_strand(Vector3(3.95 + i * 0.36, 2.1, 14.16), _rng.randf_range(0.2, 0.6), true)


func _build_lights() -> void:
	# Daylight falling through the skylight.
	var sky := SpotLight3D.new()
	sky.position = Vector3(4.5, TOP + 0.6, 11.25)
	sky.rotation.x = -PI * 0.5
	sky.spot_range = 9.5
	sky.spot_angle = 24.0
	sky.spot_angle_attenuation = 0.6
	sky.spot_attenuation = 0.7
	sky.light_energy = 5.0
	sky.light_color = Color(0.72, 0.86, 0.88)
	sky.shadow_enabled = false
	add_child(sky)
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
	# A crack in the ward roof.
	var crack := OmniLight3D.new()
	crack.position = Vector3(3.2, TOP - 0.3, 2.6)
	crack.omni_range = 5.0
	crack.light_energy = 0.5
	crack.light_color = Color(0.6, 0.72, 0.75)
	crack.shadow_enabled = false
	add_child(crack)


# ---------------------------------------------------------------- overgrowth

func _leaf_color(dead: bool) -> Color:
	if dead:
		return Color(_rng.randf_range(0.2, 0.36), _rng.randf_range(0.11, 0.2), _rng.randf_range(0.03, 0.07))
	return Color(_rng.randf_range(0.06, 0.14), _rng.randf_range(0.17, 0.32), _rng.randf_range(0.04, 0.09))


func _push_leaf(basis: Basis, origin: Vector3, color: Color, outside: bool) -> void:
	(_leaves_out if outside else _leaves_in).append([Transform3D(basis, origin), color])


func _litter(rect: Rect2, count: int, outside: bool) -> void:
	for i in count:
		var p := Vector3(rect.position.x + _rng.randf() * rect.size.x, _rng.randf_range(0.006, 0.02), rect.position.y + _rng.randf() * rect.size.y)
		_push_flat_leaf(p, outside)


func _litter_at_height(rect: Rect2, y: float, count: int) -> void:
	for i in count:
		var p := Vector3(rect.position.x + _rng.randf() * rect.size.x, y + _rng.randf_range(0.006, 0.02), rect.position.y + _rng.randf() * rect.size.y)
		_push_flat_leaf(p, false)


func _push_flat_leaf(p: Vector3, outside: bool) -> void:
	var s := _rng.randf_range(0.06, 0.13)
	var b := Basis(Vector3.UP, _rng.randf() * TAU) * Basis(Vector3.RIGHT, -PI * 0.5 + _rng.randf_range(-0.25, 0.25))
	b = b.scaled_local(Vector3(s * 0.6, s, 1.0))
	_push_leaf(b, p, _leaf_color(_rng.randf() < 0.8), outside)


func _strand(top: Vector3, length: float, outside: bool) -> void:
	var yaw := _rng.randf() * TAU
	var stem := (Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, PI)).scaled_local(Vector3(0.035, length, 1.0))
	_push_leaf(stem, top, Color(0.05, 0.09, 0.04), outside)
	var n := int(length / 0.07)
	for i in n:
		var p := top + Vector3(_rng.randf_range(-0.04, 0.04), -length * float(i + 1) / float(n + 1), _rng.randf_range(-0.04, 0.04))
		var s := _rng.randf_range(0.055, 0.1)
		var b := Basis(Vector3.UP, _rng.randf() * TAU) * Basis(Vector3.RIGHT, deg_to_rad(_rng.randf_range(110.0, 160.0)))
		_push_leaf(b.scaled_local(Vector3(s * 0.7, s, 1.0)), p, _leaf_color(false), outside)


## Ivy across a wall rectangle: origin + u/v edge vectors, `normal` faces the room.
## It grows in patches fed by stems that climb from the bottom edge.
func _ivy(origin: Vector3, u: Vector3, v: Vector3, normal: Vector3, count: int, outside: bool) -> void:
	var base := Basis.looking_at(-normal, Vector3.UP)
	var ul := u.length()
	var vl := v.length()
	var total := int(count * 2.2)
	var patches: Array = []     # [u 0..1, v 0..1, radius in metres]
	for i in maxi(3, total / 60):
		var pv := pow(_rng.randf(), 1.5) * 0.92
		var patch := [_rng.randf(), pv, _rng.randf_range(0.35, 1.0)]
		patches.append(patch)
		# The stem that feeds this patch.
		var foot := origin + u * (float(patch[0]) + _rng.randf_range(-0.03, 0.03)) + normal * 0.012
		var stem := (base * Basis(Vector3.BACK, _rng.randf_range(-0.12, 0.12))).scaled_local(Vector3(0.03, maxf(0.2, pv * vl + 0.2), 1.0))
		_push_leaf(stem, foot, Color(0.05, 0.08, 0.04), outside)
	for i in total:
		var patch: Array = patches[_rng.randi() % patches.size()]
		var r: float = patch[2]
		var fu := clampf(float(patch[0]) + _rng.randfn(0.0, r * 0.5) / ul, 0.0, 1.0)
		var fv := clampf(float(patch[1]) + _rng.randfn(0.0, r * 0.5) / vl, 0.0, 1.0)
		var p := origin + u * fu + v * fv + normal * _rng.randf_range(0.008, 0.03)
		var s := _rng.randf_range(0.06, 0.115)
		var b := base * Basis(Vector3.BACK, _rng.randf() * TAU) * Basis(Vector3.RIGHT, _rng.randf_range(-0.3, 0.12))
		_push_leaf(b.scaled_local(Vector3(s * 0.8, s, 1.0)), p, _leaf_color(_rng.randf() < 0.1), outside)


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


func _tree(base: Vector3, height: float, radius: float, outside: bool) -> void:
	var layers := SUN_LAYERS if outside else 1
	var trunk := MeshInstance3D.new()
	var cyl := CylinderMesh.new()
	cyl.top_radius = radius * 0.6
	cyl.bottom_radius = radius
	cyl.height = height
	cyl.radial_segments = 8
	cyl.rings = 1
	trunk.mesh = cyl
	trunk.material_override = Mats.get_mat(&"bark")
	trunk.layers = layers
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
	body.add_child(trunk)
	if not outside:
		body.add_to_group(&"nav")
	add_child(body)
	if outside:
		for i in 4:
			var blob := MeshInstance3D.new()
			var sm := SphereMesh.new()
			sm.radius = _rng.randf_range(1.4, 2.4)
			sm.height = sm.radius * 1.5
			sm.radial_segments = 10
			sm.rings = 5
			blob.mesh = sm
			blob.material_override = Mats.get_mat(&"canopy")
			blob.layers = layers
			blob.position = base + Vector3(_rng.randf_range(-1.4, 1.4), height + _rng.randf_range(-1.0, 0.8), _rng.randf_range(-1.4, 1.4))
			add_child(blob)
	else:
		# The indoor sapling reaches for the skylight: leaves near the top.
		for i in 170:
			var p := base + Vector3(_rng.randfn(0.0, 0.42), height + _rng.randf_range(-1.7, 0.35), _rng.randfn(0.0, 0.42))
			var s := _rng.randf_range(0.07, 0.13)
			var b := Basis(Vector3.UP, _rng.randf() * TAU) * Basis(Vector3.RIGHT, _rng.randf_range(0.6, 2.2))
			_push_leaf(b.scaled_local(Vector3(s * 0.7, s, 1.0)), p, _leaf_color(false), false)


## A mound of undergrowth: dark masses with loose leaves over them.
func _bush(center: Vector3, size: float) -> void:
	for i in 4:
		var blob := MeshInstance3D.new()
		var sm := SphereMesh.new()
		sm.radius = size * _rng.randf_range(0.45, 0.7)
		sm.height = sm.radius * _rng.randf_range(1.1, 1.5)
		sm.radial_segments = 10
		sm.rings = 5
		blob.mesh = sm
		blob.material_override = Mats.get_mat(&"canopy")
		blob.layers = SUN_LAYERS
		blob.position = center + Vector3(_rng.randf_range(-0.5, 0.5) * size, sm.height * 0.3, _rng.randf_range(-0.5, 0.5) * size)
		add_child(blob)
	for i in int(70 * size):
		var dir := Vector3(_rng.randfn(0.0, 1.0), absf(_rng.randfn(0.0, 0.8)), _rng.randfn(0.0, 1.0)).normalized()
		var p := center + dir * size * _rng.randf_range(0.55, 0.85)
		p.y = maxf(p.y, 0.03)
		var s := _rng.randf_range(0.08, 0.16)
		var b := Basis(Vector3.UP, _rng.randf() * TAU) * Basis(Vector3.RIGHT, _rng.randf_range(0.4, 2.4))
		_push_leaf(b.scaled_local(Vector3(s * 0.75, s, 1.0)), p, _leaf_color(_rng.randf() < 0.08), true)


## Distant trees: no collision, no detail, just the wall of the forest.
func _far_tree(base: Vector3, height: float) -> void:
	var trunk := MeshInstance3D.new()
	var cyl := CylinderMesh.new()
	cyl.top_radius = 0.25
	cyl.bottom_radius = 0.5
	cyl.height = height
	cyl.radial_segments = 6
	cyl.rings = 1
	trunk.mesh = cyl
	trunk.material_override = Mats.get_mat(&"bark")
	trunk.layers = SUN_LAYERS
	trunk.position = base + Vector3(0, height * 0.5, 0)
	add_child(trunk)
	for i in 3:
		var blob := MeshInstance3D.new()
		var sm := SphereMesh.new()
		sm.radius = _rng.randf_range(3.5, 5.5)
		sm.height = sm.radius * 1.6
		sm.radial_segments = 8
		sm.rings = 4
		blob.mesh = sm
		blob.material_override = Mats.get_mat(&"canopy")
		blob.layers = SUN_LAYERS
		blob.position = base + Vector3(_rng.randf_range(-3.0, 3.0), height * _rng.randf_range(0.55, 1.0), _rng.randf_range(-3.0, 3.0))
		add_child(blob)


func _flush_leaves() -> void:
	_make_leaf_mesh(_leaves_in, 1)
	_make_leaf_mesh(_leaves_out, SUN_LAYERS)
	_leaves_in.clear()
	_leaves_out.clear()


func _make_leaf_mesh(leaves: Array, layers: int) -> void:
	if leaves.is_empty():
		return
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	var quad := QuadMesh.new()
	quad.size = Vector2(1, 1)
	quad.center_offset = Vector3(0, 0.5, 0)
	mm.mesh = quad
	mm.instance_count = leaves.size()
	for i in leaves.size():
		mm.set_instance_transform(i, leaves[i][0])
		mm.set_instance_color(i, leaves[i][1])
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	mmi.material_override = Mats.get_mat(&"leaf")
	mmi.layers = layers
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mmi)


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


func _drip(pos: Vector3) -> void:
	var t := Timer.new()
	t.wait_time = _rng.randf_range(1.6, 3.4)
	t.autostart = true
	add_child(t)
	t.timeout.connect(func() -> void:
		Sfx.play_at(&"drip", Vector3(pos.x, 0.05, pos.z), -9.0, Sfx.rpitch(1.0, 0.25), 2.0)
		t.wait_time = _rng.randf_range(1.3, 4.2))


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
		return Vector3(9.0, 0.02, 2.4)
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
