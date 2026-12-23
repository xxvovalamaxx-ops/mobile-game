class_name Shatter
extends Node3D
## Glass that has stopped being a thing and become shards.
##
## Every glass shape is cut into pieces once and kept: a slice of its wall is a
## curved, thick splinter, the base and the neck stay whole the way they do.
## Breaking one throws those pieces as small bodies, each pushed by its share of
## the impact. As soon as they lie still they stop being bodies at all: the
## whole pile becomes one still mesh.

const LONGEST := 4.0          # s: whatever still moves by then is stopped where it is
const STILL_SPEED := 0.07     # m/s and
const STILL_SPIN := 1.0       # rad/s: slower than this for STILL_TIME is lying still
const STILL_TIME := 0.18
const WALL := 0.0028          # how thick the glass is
const MASK := 1               # shards land on the building, not on each other

## What each item shape is turned from: [height, radius] from the base up, how
## tall the unbroken base is, where the unbroken neck starts (0: no neck), and
## the rows its wall is cut into.
const CUTS := {
	&"bottle": {"profile": [[0.0, 0.0352], [0.17, 0.0358], [0.186, 0.0325], [0.205, 0.0238], [0.222, 0.0168], [0.243, 0.0142], [0.264, 0.0136], [0.266, 0.0159], [0.29, 0.0150]],
		"base": 0.026, "neck": 0.222, "rows": [0.09, 0.158], "around": 5},
	&"jar": {"profile": [[0.0, 0.0480], [0.012, 0.05], [0.0985, 0.0496], [0.1105, 0.0460], [0.1165, 0.0430], [0.13, 0.0425]], "base": 0.02, "neck": 0.0, "rows": [0.072], "around": 6},
	&"vial": {"profile": [[0.0, 0.0212], [0.006, 0.0220], [0.061, 0.0219], [0.0715, 0.0165], [0.0765, 0.0113], [0.088, 0.0108]], "base": 0.014, "neck": 0.0, "rows": [0.044], "around": 4},
}
## What the glass was holding together: the item's own lid, label and fruit.
const KEEPS := {
	&"bottle": {"item": &"bottle", "pieces": [[&"label", 0.004]]},
	&"jar": {"item": &"jar_peaches", "pieces": [[&"lid", 0.03], [&"label", 0.003]], "peaches": 5},
	&"vial": {"item": &"antiseptic", "pieces": [[&"lid", 0.012], [&"label", 0.003]]},
}

static var _cut: Dictionary = {}        # item shape -> Array of { mesh, size, at, mass, kind }; the kinds are glass, lid, label, peach
static var _mats: Dictionary = {}

var item_id: StringName
var settled := false                    # every piece lies still and the bodies are gone
var bodies: Array[RigidBody3D] = []

var _plain := false
var _china := false
var _from := Transform3D.IDENTITY
var _velocity := Vector3.ZERO
var _change := Vector3.ZERO
var _still: PackedFloat32Array = []
var _last: PackedVector3Array = []
var _pieces: Array = []
var _crumbs: MeshInstance3D
var _age := 0.0
var _tinkle_after := 0.0
var _tinkles := 7
var _lie: Array = []                    # where the pieces came to rest: [which one, Transform3D]
var _spot := Vector3.INF                # the floor under it
var _crumb_seed := randi()


## Break `id` where it is. `from` is the item's own space (origin at the middle
## of its base), `velocity` how it was moving when it hit, and `change` what the
## hit did to that velocity: it points away from whatever was struck.
## `plain` leaves out what the item's own glass held: lid, label, fruit.
static func burst(id: StringName, from: Transform3D, velocity: Vector3, change: Vector3, plain: bool = false, china: bool = false) -> Shatter:
	if Game.building == null:
		return null
	var s := Shatter.new()
	s.name = "Shatter"
	s.item_id = id
	s._plain = plain
	s._china = china
	s._from = from
	s._velocity = velocity
	s._change = change
	s.position = from.origin
	# Called from collision callbacks: the new bodies join after the step.
	Game.building.add_child.call_deferred(s, true)
	return s


func _ready() -> void:
	var def := _was()
	_pieces = cut(def.get("shape", &"bottle"))
	if _plain:      # the glass comes first in the list, so the numbers stay what they were
		_pieces = _pieces.filter(func(p: Dictionary) -> bool: return p.kind == &"glass")
	if settled:      # broken in an earlier session
		set_physics_process(false)
		if _spot.is_finite():
			_crumble(_spot, def)
		_lay()
		return
	var away := _change.normalized() if _change.length() > 0.2 else Vector3.UP
	var into := maxf(-_velocity.dot(away), 0.0)
	var along := _velocity + away * into
	var hardness := clampf(_velocity.length(), 2.0, 11.0)
	var middle := _from * Vector3(0.0, 0.1, 0.0)
	for p: Dictionary in _pieces:
		var body := RigidBody3D.new()
		body.collision_layer = 0
		body.collision_mask = MASK
		body.mass = p.mass
		body.continuous_cd = true
		body.angular_damp = 1.4
		body.linear_damp = 0.05
		var pm := PhysicsMaterial.new()
		pm.friction = 0.5
		pm.bounce = 0.0 if p.kind == &"peach" or p.kind == &"label" else 0.22
		body.physics_material_override = pm
		var cs := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = (p.size as Vector3).max(Vector3.ONE * 0.007)
		cs.shape = box
		body.add_child(cs)
		var mi := MeshInstance3D.new()
		mi.mesh = p.mesh
		mi.material_override = _mat(p.kind, def)
		mi.layers = Building.MOVING_LAYER
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		body.add_child(mi)
		add_child(body)
		var at: Transform3D = _from * (p.at as Transform3D)
		# Start clear of the surface it broke against.
		at.origin += away * 0.012
		body.global_transform = at
		# What is left of the throw carries on along the surface, some of it
		# bounces back, and the rest bursts outward from the middle.
		var out := (at.origin - middle).normalized() + _jitter(0.55)
		out -= away * minf(out.dot(away), 0.0)
		var v := along * randf_range(0.2, 0.62) + away * into * randf_range(0.06, 0.32) + out * hardness * randf_range(0.08, 0.3)
		if p.kind == &"peach" or p.kind == &"label":
			v *= 0.45
		# Pushed off centre, so each one leaves turning.
		body.apply_impulse(v * body.mass, at.basis * ((p.size as Vector3) * _jitter(0.2)))
		body.angular_velocity = body.angular_velocity.limit_length(26.0)
		bodies.append(body)
	_still.resize(bodies.size())
	_last.resize(bodies.size())
	# The floor underneath crunches from now on.
	var ray := PhysicsRayQueryParameters3D.create(middle + away * 0.05, middle + away * 0.05 + Vector3.DOWN * 4.5, MASK)
	var floor_hit := get_world_3d().direct_space_state.intersect_ray(ray)
	if not floor_hit.is_empty():
		_spot = floor_hit.position
		_crumble(_spot, def)


## What is too small to be a piece: crumbs and dust of glass, thickest where it
## broke. They are down before you could see them fall.
func _crumble(spot: Vector3, def: Dictionary) -> void:
	# On a floor, not on a table: only what lies on a floor is trodden on.
	if absf(spot.y - roundf(spot.y / Building.UP) * Building.UP) < 0.4:
		Game.building.surfaces.push_front({"rect": Rect2(spot.x - 0.75, spot.z - 0.75, 1.5, 1.5), "type": &"glass", "up": spot.y > 1.5})
	var dice := RandomNumberGenerator.new()
	dice.seed = _crumb_seed
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var here := Transform3D(Basis.IDENTITY, -(spot - global_position))
	for i in 90:
		var turn := dice.randf() * TAU
		var from := Vector3(cos(turn), 0.0, sin(turn)) * absf(dice.randfn(0.0, 0.3))
		var wide := lerpf(0.0018, 0.0085, pow(dice.randf(), 2.2))
		var lean := Vector3(dice.randf_range(-0.45, 0.45), dice.randf_range(0.55, 1.45), dice.randf_range(-0.45, 0.45)).normalized()
		var corners: Array = []
		for k in 3:
			var a := turn + TAU * (k + dice.randf_range(-0.3, 0.3)) / 3.0
			corners.append(from + Vector3(cos(a) * wide, 0.003 + dice.randf() * wide * 0.5, sin(a) * wide))
		_tri(st, here, corners, lean, dice.randf_range(0.3, 1.0))
	_crumbs = MeshInstance3D.new()
	_crumbs.mesh = st.commit()
	_crumbs.material_override = _mat(&"glass", def)
	_crumbs.layers = Building.MOVING_LAYER
	_crumbs.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_crumbs)


func _physics_process(delta: float) -> void:
	_age += delta
	var moving := 0
	for i in bodies.size():
		var b := bodies[i]
		if b.freeze:
			continue
		var v := b.linear_velocity
		if _age > 0.06 and (v - _last[i]).length() > 0.9:
			_tinkle(b.global_position, (v - _last[i]).length())
		_last[i] = v
		var quiet := b.sleeping or (v.length_squared() < STILL_SPEED * STILL_SPEED and b.angular_velocity.length_squared() < STILL_SPIN * STILL_SPIN)
		_still[i] = _still[i] + delta if quiet else 0.0
		if _still[i] >= STILL_TIME or b.sleeping:
			b.freeze = true
		else:
			moving += 1
	if moving == 0 or _age > LONGEST:
		_fuse()


## Glass landing on tile, piece by piece.
func _tinkle(at: Vector3, hit: float) -> void:
	if _tinkles <= 0 or _age < _tinkle_after:
		return
	_tinkles -= 1
	_tinkle_after = _age + randf_range(0.04, 0.11)
	Sfx.play_at(&"clink", at, lerpf(-26.0, -11.0, clampf(hit / 6.0, 0.0, 1.0)), Sfx.rpitch(1.9, 0.22), 2.5)


## Nothing moves any more: one mesh per material, no bodies.
func _fuse() -> void:
	settled = true
	set_physics_process(false)
	for i in bodies.size():
		var b := bodies[i]
		# Still in the air or gone through a gap: better lost than hanging there.
		if (not b.freeze and absf(b.linear_velocity.y) > 0.6) or b.global_position.y < global_position.y - 6.0:
			b.queue_free()
			continue
		_lie.append([i, b.transform])
		b.queue_free()
	bodies.clear()
	_lay()


func _lay() -> void:
	var tools: Dictionary = {}
	for rest: Array in _lie:
		var kind: StringName = _pieces[rest[0]].kind
		if not tools.has(kind):
			var fresh := SurfaceTool.new()
			fresh.begin(Mesh.PRIMITIVE_TRIANGLES)
			tools[kind] = fresh
		(tools[kind] as SurfaceTool).append_from(_pieces[rest[0]].mesh, 0, rest[1])
	if _crumbs != null and tools.has(&"glass"):
		(tools[&"glass"] as SurfaceTool).append_from(_crumbs.mesh, 0, _crumbs.transform)
		_crumbs.queue_free()
	for kind: StringName in tools:
		var mi := MeshInstance3D.new()
		mi.mesh = (tools[kind] as SurfaceTool).commit()
		mi.material_override = _mat(kind, _was())
		mi.layers = Building.MOVING_LAYER
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
	# From here on it is part of the room it lies in, and only drawn with it.
	var b := Game.building
	var holder: Node3D = b._zones.get(b.zone_of(b.graph.room_at(global_position + Vector3.UP * 0.2)))
	if holder != null:
		reparent.call_deferred(holder)


static func _jitter(amount: float) -> Vector3:
	return Vector3(randf_range(-amount, amount), randf_range(-amount, amount), randf_range(-amount, amount))


## What it was: an item, or a cup.
func _was() -> Dictionary:
	return {"china": true, "shape": &"jar"} if _china else Items.def(item_id)


static func _mat(kind: StringName, def: Dictionary) -> Material:
	if def.has("china"):
		return Mats.flat(Color(0.42, 0.40, 0.34), 0.35)
	var color: Color = def.get("color", Color(0.3, 0.36, 0.32))
	if kind != &"glass":
		return Items.material_of("wares")
	var key := color.to_html()
	if not _mats.has(key):
		_mats[key] = Mats._shader_mat(preload("res://src/shaders/shard.gdshader"), {"color": color})
	return _mats[key]


# ---------------------------------------------------------------- cutting

## The pieces of one glass shape. Always cut the same way: nobody compares two
## broken bottles, and it costs nothing after the first.
static func cut(shape: StringName) -> Array:
	if _cut.has(shape):
		return _cut[shape]
	var spec: Dictionary = CUTS.get(shape, CUTS[&"bottle"])
	var profile: Array = spec.profile
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(shape)
	var out: Array = []
	var top := float(profile[profile.size() - 1][0])
	var around: int = spec.around
	# Jagged seams between the rows, shared by the pieces on either side.
	var heights: Array = [float(spec.base)]
	heights.append_array(spec.rows)
	heights.append(float(spec.neck) if spec.neck > 0.0 else top)
	var seams: Array = []
	for r in heights.size():
		var seam: Array = []
		var slack := 0.35 * (float(heights[mini(r + 1, heights.size() - 1)]) - float(heights[maxi(r - 1, 0)])) * 0.5
		if spec.neck == 0.0 and r == heights.size() - 1:
			slack = 0.0
		for k in around:
			var a := TAU * (float(k) + 0.5 * float(r % 2) + rng.randf_range(-0.28, 0.28)) / around
			seam.append(Vector2(a, float(heights[r]) + rng.randf_range(-slack, slack)))
		seams.append(seam)
	for r in seams.size() - 1:
		for k in around:
			var low_a: Vector2 = seams[r][k]
			var low_b := _next(seams[r], k)
			var high_a: Vector2 = seams[r + 1][k]
			var high_b := _next(seams[r + 1], k)
			if rng.randf() < 0.3:
				_add_splinter(out, profile, [low_a, low_b, high_b, high_a])
			elif rng.randf() < 0.5:
				_add_splinter(out, profile, [low_a, low_b, high_b])
				_add_splinter(out, profile, [low_a, high_b, high_a])
			else:
				_add_splinter(out, profile, [low_a, low_b, high_a])
				_add_splinter(out, profile, [low_b, high_b, high_a])
	_add_ring(out, profile, seams[0], true)
	if spec.neck > 0.0:
		_add_ring(out, profile, seams[seams.size() - 1], false)
	var keeps: Dictionary = KEEPS.get(shape, {})
	for k: Array in keeps.get("pieces", []):
		_add_whole(out, keeps.item, k[0], Transform3D.IDENTITY, k[1])
	for k in int(keeps.get("peaches", 0)):
		var a := TAU * k / 5.0
		_add_whole(out, keeps.item, &"peach", Transform3D(Basis(Vector3.UP, a), Vector3(cos(a) * 0.02, 0.032 + 0.016 * k, sin(a) * 0.02)), 0.05)
	_cut[shape] = out
	return out


## The seam's next point round, unwrapped so angles always increase.
static func _next(seam: Array, k: int) -> Vector2:
	if k + 1 < seam.size():
		return seam[k + 1]
	return (seam[0] as Vector2) + Vector2(TAU, 0.0)


static func _radius(profile: Array, y: float) -> float:
	for i in range(1, profile.size()):
		if y <= float(profile[i][0]):
			var t := inverse_lerp(float(profile[i - 1][0]), float(profile[i][0]), y)
			return lerpf(float(profile[i - 1][1]), float(profile[i][1]), clampf(t, 0.0, 1.0))
	return float(profile[profile.size() - 1][1])


static func _on_wall(profile: Array, p: Vector2, inset: float) -> Vector3:
	var r := maxf(_radius(profile, p.y) - inset, 0.002)
	return Vector3(cos(p.x) * r, p.y, sin(p.x) * r)


## One curved splinter of the wall. `corners` are (angle, height).
static func _add_splinter(out: Array, profile: Array, corners: Array) -> void:
	var middle := Vector2.ZERO
	for c: Vector2 in corners:
		middle += c / corners.size()
	var rim: Array[Vector2] = []
	for i in corners.size():
		var a: Vector2 = corners[i]
		var b: Vector2 = corners[(i + 1) % corners.size()]
		for s in 3:
			rim.append(a.lerp(b, s / 3.0))
	var facing := Vector3(cos(middle.x), 0.0, sin(middle.x))
	var frame := Transform3D(Basis(Vector3.UP.cross(facing), Vector3.UP, facing), _on_wall(profile, middle, WALL * 0.5))
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in rim.size():
		var a := rim[i]
		var b := rim[(i + 1) % rim.size()]
		for inset: float in [0.0, WALL]:
			var n := facing if inset == 0.0 else -facing
			_tri(st, frame, [_on_wall(profile, middle, inset), _on_wall(profile, a, inset), _on_wall(profile, b, inset)], n, 0.0, true)
		_edge(st, frame, profile, a, b, _on_wall(profile, middle, 0.0))
	_finish(out, st, frame, 2600.0)


## The base (with its floor) or the neck, broken off along a jagged seam.
static func _add_ring(out: Array, profile: Array, seam: Array, is_base: bool) -> void:
	var top := float(profile[profile.size() - 1][0])
	var frame := Transform3D(Basis.IDENTITY, Vector3(0.0, 0.01 if is_base else top - 0.03, 0.0))
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rim: Array[Vector2] = []
	for k in seam.size():
		for s in 3:
			rim.append((seam[k] as Vector2).lerp(_next(seam, k), s / 3.0))
	for i in rim.size():
		var a := rim[i]
		var b := rim[(i + 1) % rim.size()]
		if b.x < a.x:
			b.x += TAU
		var flat_a := Vector2(a.x, 0.0 if is_base else top)
		var flat_b := Vector2(b.x, 0.0 if is_base else top)
		var facing := Vector3(cos((a.x + b.x) * 0.5), 0.0, sin((a.x + b.x) * 0.5))
		for inset: float in [0.0, WALL]:
			var n := facing if inset == 0.0 else -facing
			var quad := [_on_wall(profile, flat_a, inset), _on_wall(profile, flat_b, inset), _on_wall(profile, b, inset), _on_wall(profile, a, inset)]
			_tri(st, frame, [quad[0], quad[1], quad[2]], n, 0.0, true)
			_tri(st, frame, [quad[0], quad[2], quad[3]], n, 0.0, true)
		_edge(st, frame, profile, a, b, frame.origin)
		if is_base:
			# Thick at the bottom, as bottles are.
			_tri(st, frame, [Vector3.ZERO, _on_wall(profile, flat_a, 0.0), _on_wall(profile, flat_b, 0.0)], Vector3.DOWN, 0.0)
			_tri(st, frame, [Vector3(0, 0.006, 0), _on_wall(profile, flat_a, WALL) + Vector3(0, 0.006, 0), _on_wall(profile, flat_b, WALL) + Vector3(0, 0.006, 0)], Vector3.UP, 0.35)
		else:
			_edge(st, frame, profile, flat_a, flat_b, frame.origin)
	_finish(out, st, frame, 2600.0)


## The broken edge itself: where the light gets in, so it is marked to shine.
static func _edge(st: SurfaceTool, frame: Transform3D, profile: Array, a: Vector2, b: Vector2, from: Vector3) -> void:
	var quad := [_on_wall(profile, a, 0.0), _on_wall(profile, b, 0.0), _on_wall(profile, b, WALL), _on_wall(profile, a, WALL)]
	var n := ((quad[1] - quad[0]) as Vector3).cross(quad[3] - quad[0]).normalized()
	if n.dot((quad[0] as Vector3) - from) < 0.0:
		n = -n
	_tri(st, frame, [quad[0], quad[1], quad[2]], n, 1.0)
	_tri(st, frame, [quad[0], quad[2], quad[3]], n, 1.0)


## `n` is the side it is seen from; the winding follows from that. `curved`
## bends the light round the bottle it came from: that is what makes it glint.
static func _tri(st: SurfaceTool, frame: Transform3D, corners: Array, n: Vector3, shine: float, curved: bool = false) -> void:
	var a: Vector3 = corners[0]
	var b: Vector3 = corners[1]
	var c: Vector3 = corners[2]
	if (b - a).cross(c - a).dot(n) > 0.0:
		var swap := b
		b = c
		c = swap
	var inv := frame.affine_inverse()
	for p: Vector3 in [a, b, c]:
		st.set_color(Color(shine, 0.0, 0.0))
		var facing := n
		if curved:
			facing = Vector3(p.x, 0.0, p.z).normalized()
			facing *= 1.0 if facing.dot(n) >= 0.0 else -1.0
		st.set_normal(inv.basis * facing)
		st.add_vertex(inv * p)


## Centre the piece on its own box, so the body spins about its middle.
static func _finish(out: Array, st: SurfaceTool, frame: Transform3D, density: float) -> void:
	var raw := st.commit()
	var box := raw.get_aabb()
	var moved := SurfaceTool.new()
	moved.begin(Mesh.PRIMITIVE_TRIANGLES)
	moved.append_from(raw, 0, Transform3D(Basis.IDENTITY, -box.get_center()))
	moved.index()
	var mass := clampf(box.size.x * box.size.y * WALL * density, 0.004, 0.12)
	out.append({"mesh": moved.commit(), "size": box.size, "at": frame * Transform3D(Basis.IDENTITY, box.get_center()), "mass": mass, "kind": &"glass"})


## A piece of the item itself that the breaking leaves whole.
static func _add_whole(out: Array, id: StringName, kind: StringName, where: Transform3D, mass: float) -> void:
	var from := Items.piece_mesh(id, kind)
	if from == null:
		return
	var box := from.get_aabb()
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.append_from(from, 0, Transform3D(Basis.IDENTITY, -box.get_center()))
	out.append({"mesh": st.commit(), "size": box.size, "at": where * Transform3D(Basis.IDENTITY, box.get_center()), "mass": mass, "kind": kind})


# ------------------------------------------------------------ kept between sessions (src/core/save_game.gd)

func _init() -> void:
	add_to_group(SaveGame.GROUP)


## A pile is kept piece by piece. What is still flying breaks once more.
func to_save() -> Dictionary:
	if settled:
		var d := {"item": item_id, "at": global_position, "lie": _lie.duplicate(true), "crumbs": _crumb_seed, "plain": _plain, "china": _china}
		if _spot.is_finite():
			d["floor"] = _spot
		return d
	return {"item": item_id, "from": _from, "move": _velocity, "change": _change, "plain": _plain, "china": _china}


## Before it joins the building.
func from_save(d: Dictionary) -> void:
	name = "Shatter"
	item_id = SaveFile.field(d, "item", &"bottle")
	_from = SaveFile.field(d, "from", Transform3D.IDENTITY)
	_velocity = SaveFile.field(d, "move", Vector3.ZERO)
	_change = SaveFile.field(d, "change", Vector3.ZERO)
	position = SaveFile.field(d, "at", _from.origin)
	settled = d.has("lie")
	_spot = SaveFile.field(d, "floor", Vector3.INF)
	_crumb_seed = SaveFile.field(d, "crumbs", 0)
	_plain = SaveFile.field(d, "plain", false)
	_china = SaveFile.field(d, "china", false)
	var count := cut(_was().get("shape", &"bottle")).size()
	for rest: Variant in SaveFile.field(d, "lie", []):
		if rest is Array and rest.size() == 2 and rest[0] is int and rest[0] >= 0 and rest[0] < count and rest[1] is Transform3D:
			_lie.append(rest)
