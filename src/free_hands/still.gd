class_name Still
extends StaticBody3D
## The small things nobody has touched for fifty years: cups, plates, jars, forks.
## A room can hold hundreds. Until something reaches one of them it is only a place
## in a MultiMesh and a shape on this one body, which nothing has to solve. The
## moment a hand or a flying bottle gets there it becomes a loose thing of its own,
## with the weight and the material it always had.

var _things: Dictionary = {}       # shape owner -> { mesh, mat, xf, matter, mass, label, round, many, i }
var _waiting: Array = []           # added, not built yet: [draw key, thing]
var touched: Dictionary = {}       # what has gone from its place: name -> the FreeLoose it became, for as long as that lasts


## `xf` is where the model's own origin goes. The draw zone is the one being built.
static func add(b: FreeBuilding, mesh: Mesh, mat: Material, xf: Transform3D, matter: StringName, mass: float, label: String, round: bool = false, shadow: bool = false) -> void:
	if mesh == null:
		return
	var s: Still = b.stills.get(b._zone)
	if s == null:
		s = Still.new()
		s.name = "Still_" + String(b._zone)
		s.collision_layer = FreeLoose.SMALL | Pickup.LAYER
		s.collision_mask = 0
		b.stills[b._zone] = s
		b._put(s)
	s._waiting.append([[mesh, mat, shadow, _air(xf.origin)], {"mesh": mesh, "mat": mat, "xf": xf, "matter": matter, "mass": mass, "label": label, "round": round}])


## Whose air it stands in. PortalCull draws a swarm with one room: the cups of the kitchen and those of
## the pantry behind its wall have to be two, or those on one side are gone when you look at them.
static func _air(at: Vector3) -> StringName:
	for room: StringName in PortalCull.CELLS:
		for air: AABB in PortalCull.CELLS[room]:
			if air.has_point(at):
				return room
	return &""


## Called once every room has been filled.
static func flush(b: FreeBuilding) -> void:
	for s: Still in b.stills.values():
		s._build()


func _build() -> void:
	var kinds := {}
	for w: Array in _waiting:
		if not kinds.has(w[0]):
			kinds[w[0]] = []
		(kinds[w[0]] as Array).append(w[1])
	_waiting.clear()
	for key: Array in kinds:
		var of: Array = kinds[key]
		var many := MultiMesh.new()
		many.transform_format = MultiMesh.TRANSFORM_3D
		many.mesh = key[0]
		many.instance_count = of.size()
		for i in of.size():
			var thing: Dictionary = of[i]
			many.set_instance_transform(i, thing.xf)
			thing.many = many
			thing.i = i
			var box := _box(thing)
			var shape := BoxShape3D.new()
			shape.size = box.size.max(Vector3.ONE * 0.012)
			var at := create_shape_owner(self)
			shape_owner_add_shape(at, shape)
			shape_owner_set_transform(at, (thing.xf as Transform3D).orthonormalized() * Transform3D(Basis.IDENTITY, box.get_center()))
			_things[at] = thing
		var mmi := MultiMeshInstance3D.new()
		mmi.multimesh = many
		mmi.material_override = key[1]
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if key[2] else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mmi)


static func _box(thing: Dictionary) -> AABB:
	var by := (thing.xf as Transform3D).basis.get_scale()
	var box := (thing.mesh as Mesh).get_aabb()
	return AABB(box.position * by, box.size * by)


func count() -> int:
	return _things.size()


## The thing a ray has hit, as a loose thing from now on. `shape` is the ray's.
func take(shape: int) -> FreeLoose:
	return _loosen(shape_find_owner(shape))


func label_at(shape: int) -> String:
	return (_things.get(shape_find_owner(shape), {}) as Dictionary).get("label", "")


## Something flew into it here: whatever stands within a hand's breadth goes too.
func knock(at: Vector3, velocity: Vector3, by_player: bool) -> void:
	for id: int in _things.keys():
		var thing: Dictionary = _things[id]
		var middle := (thing.xf as Transform3D).orthonormalized() * _box(thing).get_center()
		if middle.distance_to(at) > 0.10 + _box(thing).size.length() * 0.5:
			continue
		var l := _loosen(id)
		if by_player:
			l.blame_player(4.0)
		l.linear_velocity = velocity * minf(0.5, 0.3 / l.mass) + Vector3.UP * 0.6
		l.angular_velocity = Vector3(randf_range(-5, 5), randf_range(-5, 5), randf_range(-5, 5))


func _loosen(id: int) -> FreeLoose:
	var thing: Dictionary = _things.get(id, {})
	if thing.is_empty():
		return null
	_things.erase(id)
	remove_shape_owner(id)
	var xf: Transform3D = thing.xf
	(thing.many as MultiMesh).set_instance_transform(thing.i, Transform3D(Basis.from_scale(Vector3.ONE * 0.00001), xf.origin))
	var box := _box(thing)
	var vis := Node3D.new()
	vis.name = String(thing.label)
	var mi := MeshInstance3D.new()
	mi.mesh = thing.mesh
	mi.material_override = thing.mat
	mi.scale = xf.basis.get_scale()
	mi.position = -Vector3(box.get_center().x, box.position.y, box.get_center().z)
	mi.layers = Building.MOVING_LAYER
	vis.add_child(mi)
	var b := Game.building
	var l: FreeLoose = Loose.create(vis, box.size.max(Vector3.ONE * 0.012), thing.matter, thing.mass, true, thing.round)
	l.display_name = thing.label
	touched[_id(thing)] = l
	b.add_child(l)
	b.loose.append(l)
	l.hear()
	l.global_transform = xf.orthonormalized() * Transform3D(Basis.IDENTITY, box.get_center())
	for o in Matter._against(l, Vector3.UP * 0.03):      # what stood on it
		o.wake()
	return l


# ------------------------------------------------------------ for a saved run (save_game.gd)

## One of them by the name it is kept under. Null when it has gone already.
func take_id(id: String) -> FreeLoose:
	for at: int in _things:
		if _id(_things[at]) == id:
			return _loosen(at)
	return null


func has_id(id: String) -> bool:
	return _things.values().any(func(thing: Dictionary) -> bool: return _id(thing) == id)


## What it was and where it stood, to the centimetre.
static func _id(thing: Dictionary) -> String:
	var at := ((thing.xf as Transform3D).origin * 100.0).round()
	return "%s %d %d %d" % [thing.label, at.x, at.y, at.z]
