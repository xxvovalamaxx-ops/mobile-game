class_name Loose
extends RigidBody3D
## A thing nobody bolted down: a chair, an empty tin, a bottle stood in a
## doorway. Bump it and it moves, and how hard it lands decides how loud it is.
##
## Big things block the way and get shoved along (legs scraping). Small things
## are kicked by feet and never block; round ones roll, and you hear them do it.
## Glass that lands hard enough is glass no more. Noise counts against the
## player only while the player was the last to touch it.
##
## A thing at rest is asleep: no body to solve and no script running.
##
## What it can be made to do beyond that (carried, stacked, set against a door)
## follows from the rules in matter.gd.

const BIG := 1 << 7       # physics layer 8
const SMALL := 1 << 8     # physics layer 9
const HIT_CLIP := {&"metal": &"tin", &"glass": &"clink", &"wood": &"knock", &"plastic": &"knock", &"cloth": &"rustle", &"paper": &"rustle", &"card": &"rustle", &"stone": &"knock", &"china": &"clink"}
const ITEM_MASS := {&"bottle": 0.45, &"jar": 0.8, &"can": 0.42, &"vial": 0.12, &"tin": 0.35, &"canister": 1.6, &"battery": 0.14,
	&"roll": 0.08, &"coil": 0.7, &"keys": 0.1, &"paper": 0.02}
const ROUND: Array[StringName] = [&"bottle", &"jar", &"can", &"vial", &"battery", &"roll"]
const SMASH_JOLT := 3.8       # m/s knocked out of glass at once: about a drop from a counter
const ROLL_FROM := 0.14       # m/s at the rim: slower than this a tin makes no sound
const ROLL_DAMP := 0.55       # what slows a rolling thing while it still has way on
const CRAWL_DAMP := 5.0       # and what ends it: without this a tin creeps for ten seconds
const LOOK_AROUND := 0.4      # s between looks at which room it is in and who could see it
const OUT_OF_SIGHT := 14.0    # m from the player: nothing further off is worth simulating for long
const RESTLESS := 12.0        # s awake, and hardly moving: enough
const HUNTER := 1 << 2
const TILT := 0.02            # m: moved this far, what only lay on it as loot falls off
const JAM_SLIP := 0.36        # m: dragged this far, it no longer holds the door it was set against

static var _hulls: Dictionary = {}    # model and size -> ConvexPolygonShape3D

var material: StringName = &"wood"
var display_name := ""
var item_id: StringName = &""     # set: tapping it picks it up as that item
var small := false
var rolls := false                # round, so it can roll about its own up axis
var size := Vector3.ONE
var loud_scale := 1.0
var hits := 0                     # impacts heard so far (tests read this)
var rolled := 0.0                 # metres rolled so far (tests read this)
var shape_node: CollisionShape3D
var carried := false              # in somebody's hands: it weighs on nothing
var jam_door: Draggable           # the door it was set against on purpose
var jam_hold := 0.0               # and the newtons that adds

var _prev_velocity := Vector3.ZERO
var _prev_spin := Vector3.ZERO
var _player_until := -1.0    # the player set it moving: what it hits counts as their noise
var _quiet_until := 0.0
var _next_hit := 0.0
var _next_scrape := 0.0
var _next_roll := 0.0
var _roll: AudioStreamPlayer3D
var _smashed := false
var _jam_at := Vector3.ZERO
var _awake := 0.0
var _look := 0.0
var _far := false
var _strike_until := -1.0
var _stirred_on := -1
var _rest_at := Vector3.INF        # where it last lay still; INF once it has shed what lay on it


## `visual` has its origin at the middle of its base; `round` gives it a
## cylinder to roll on instead of a box.
static func create(visual: Node3D, body_size: Vector3, mat: StringName, body_mass: float, is_small: bool, round: bool = false) -> Loose:
	var l := Loose.new()
	l.material = mat
	l.small = is_small
	l.rolls = round and is_small
	l.size = body_size
	l.mass = body_mass
	l.collision_layer = SMALL if is_small else BIG
	l.collision_mask = 1 | (1 << 6) | BIG | SMALL | Thrown.LAYER
	l.contact_monitor = true
	l.max_contacts_reported = 4
	l.continuous_cd = is_small
	l.can_sleep = true
	var matter := Matter.of(mat)
	var pm := PhysicsMaterial.new()
	pm.friction = matter.friction
	pm.bounce = matter.bounce
	l.physics_material_override = pm
	l.angular_damp = ROLL_DAMP if l.rolls else 0.9
	l.linear_damp = 0.05
	l.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	# Old tins are dented: a little heavier on one side, so they rock to a stop.
	var dent := body_size.x * 0.05 if l.rolls and mat == &"metal" else 0.0
	l.center_of_mass = Vector3(dent, -body_size.y * float(matter.low), 0.0)
	var cs := CollisionShape3D.new()
	cs.shape = shape_for(body_size, round) if is_small or round else _hull_of(visual, body_size)
	# The body's origin is its centre so it tumbles properly.
	visual.position.y -= body_size.y * 0.5
	l.shape_node = cs
	l.add_child(visual)
	l.add_child(cs)
	return l


## An item as a loose thing: what a thrown tin turns into where it lands.
static func from_item(id: StringName) -> Loose:
	var visual := Items.build_visual(id)
	for g in visual.find_children("*", "GeometryInstance3D", true, false):
		(g as GeometryInstance3D).layers = Building.MOVING_LAYER
	var l := create(visual, bounds(visual), Items.def(id).get("material", &"wood"), item_mass(id), true, is_round(id))
	l.display_name = Items.display_name(id)
	return l.as_item(id)


static func item_mass(id: StringName) -> float:
	return ITEM_MASS.get(Items.def(id).get("shape", &""), 0.3)


static func is_round(id: StringName) -> bool:
	return ROUND.has(Items.def(id).get("shape", &""))


## How big a visual built around its own base is.
static func bounds(visual: Node3D) -> Vector3:
	var box := AABB()
	var first := true
	for n in visual.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		var xf := mi.transform
		var up := mi.get_parent()
		while up != visual and up is Node3D:
			xf = (up as Node3D).transform * xf
			up = up.get_parent()
		var part := xf * mi.get_aabb()
		box = part if first else box.merge(part)
		first = false
	return box.size.max(Vector3.ONE * 0.012)


static func shape_for(body_size: Vector3, round: bool) -> Shape3D:
	if round:
		var cyl := CylinderShape3D.new()
		cyl.radius = maxf(body_size.x, body_size.z) * 0.5
		cyl.height = body_size.y
		return cyl
	var box := BoxShape3D.new()
	box.size = body_size
	return box


## The outline of a chair rather than the crate it came in: the outermost
## points of the model in 26 directions. It tips and lies the way it looks.
static func _hull_of(visual: Node3D, body_size: Vector3) -> Shape3D:
	var key := "%s %.3v" % [visual.name, body_size]
	if _hulls.has(key):
		return _hulls[key]
	var dirs: Array[Vector3] = []
	for x in [-1, 0, 1]:
		for y in [-1, 0, 1]:
			for z in [-1, 0, 1]:
				if x != 0 or y != 0 or z != 0:
					dirs.append(Vector3(x, y, z).normalized())
	var best: PackedVector3Array = []
	best.resize(dirs.size())
	var reach: PackedFloat32Array = []
	reach.resize(dirs.size())
	reach.fill(-INF)
	for child in visual.get_children():
		var mi := child as MeshInstance3D
		if mi == null or mi.mesh == null:
			continue
		for s in mi.mesh.get_surface_count():
			var verts: PackedVector3Array = mi.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]
			for i in range(0, verts.size(), maxi(1, verts.size() / 1500)):
				var p := mi.transform * verts[i]
				for d in dirs.size():
					var along := p.dot(dirs[d])
					if along > reach[d]:
						reach[d] = along
						best[d] = p
	if reach[0] == -INF:
		return shape_for(body_size, false)
	var points: PackedVector3Array = []
	for p in best:
		# Feet that nearly reach the floor do reach it, or it would rock for ever.
		if p.y < body_size.y * 0.04:
			p.y = 0.0
		p.y -= body_size.y * 0.5
		if not points.has(p):
			points.append(p)
	var hull := ConvexPolygonShape3D.new()
	hull.points = points
	_hulls[key] = hull
	return hull


## The points of its outline, seen from its middle.
func outline() -> PackedVector3Array:
	var hull := shape_node.shape as ConvexPolygonShape3D
	if hull != null:
		return hull.points
	var out: PackedVector3Array = []
	for x: float in [-0.5, 0.5]:
		for y: float in [-0.5, 0.5]:
			for z: float in [-0.5, 0.5]:
				out.append(size * Vector3(x, y, z))
	return out


## The turn about its own up axis that puts its high side, the back of a chair,
## at +Z. Nothing to turn when it is the same height all round.
func back_turn() -> float:
	var high := Vector3.ZERO
	var n := 0
	for p in outline():
		if p.y > size.y * 0.3:
			high += p
			n += 1
	high.y = 0.0
	if n == 0 or high.length() / n < maxf(size.x, size.z) * 0.12:
		return 0.0
	return -atan2(high.x, high.z)


func _ready() -> void:
	body_entered.connect(_on_hit)
	sleeping_state_changed.connect(_on_sleep_changed)
	set_physics_process(not sleeping)
	_rest_at = global_position
	if not blamed():
		_quiet_until = Game.now() + 1.5


## Make it something the player can also pick up by tapping.
func as_item(id: StringName) -> Loose:
	item_id = id
	collision_layer |= 1 << 4
	return self


func label() -> String:
	if item_id != &"":
		return Items.display_name(item_id)
	return display_name


## For this long, whatever it does is the player's doing.
func blame_player(seconds: float) -> void:
	_player_until = maxf(_player_until, Game.now() + seconds)


func blamed() -> bool:
	return Game.now() < _player_until


## Things settling into place as the building is put up are nobody's noise. This
## one was put here later: it is heard from the start.
func hear() -> void:
	_quiet_until = 0.0


## Something walked into it. `velocity` is how fast that something was moving.
func shove(velocity: Vector3, by_player: bool, strength: float = 1.0) -> void:
	var flat := Vector3(velocity.x, 0.0, velocity.z)
	var speed := flat.length()
	if speed < 0.05:
		return
	var dir := flat / speed
	var rel := speed - linear_velocity.dot(dir)
	if rel <= 0.05:
		return
	if by_player:
		blame_player(4.0)
	wake()
	var lift := 0.25 if small else 0.0
	apply_central_impulse((dir + Vector3.UP * lift) * rel * mass * strength)
	if small:
		apply_torque_impulse(Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * rel * mass * 0.01)
	if rel > 0.7 and Game.now() >= _next_hit:
		_sound(clampf(rel / 3.6, 0.1, 1.0))


## Waking it by hand: the engine only signals what it changed itself.
func wake() -> void:
	var slept := sleeping
	if slept:
		_rest_at = global_position
	sleeping = false
	set_physics_process(true)
	if slept and not small:
		_stirred.call_deferred()


## The engine put it to sleep, or something woke it.
func _on_sleep_changed() -> void:
	set_physics_process(not sleeping)
	_awake = 0.0
	_rest_at = global_position
	if sleeping:
		_prev_velocity = Vector3.ZERO
		_prev_spin = Vector3.ZERO
		if _roll != null:
			_roll.stop()
		_settle.call_deferred()
	elif not small:
		_stirred.call_deferred()


## It has begun to move: what stood on it feels that.
func _stirred() -> void:
	# Once a step is enough: two things that touch would wake each other for ever.
	if not is_inside_tree() or _smashed or freeze or _stirred_on == Engine.get_physics_frames():
		return
	_stirred_on = Engine.get_physics_frames()
	# Whoever moved what it stood on has moved this too.
	if not blamed():
		for o in Matter._against(self, Vector3.DOWN * 0.04):
			if o.blamed():
				blame_player(4.0)
	Matter.unsettle(self, false)


## Thrown: until it has hit something, it can hit the hunter as well.
func strike() -> void:
	collision_mask |= HUNTER
	continuous_cd = true
	_strike_until = Game.now() + 2.0


## Set against a door on purpose: from now on it holds more than it weighs.
func jam(door: Draggable, newtons: float) -> void:
	free_jam()
	if newtons <= 0.0:
		return
	jam_door = door
	jam_hold = newtons
	_jam_at = global_position
	door.wedges.append(self)


## Pushed along by the door it is wedged against, still wedged.
func dragged(by: Vector3) -> void:
	global_position += by
	linear_velocity = Vector3.ZERO
	angular_velocity = Vector3.ZERO
	wake()
	if Game.now() >= _next_scrape:
		_next_scrape = Game.now() + 0.3
		Sfx.play_at(&"scrape", global_position, -5.0, Sfx.rpitch(0.85, 0.12), 4.0)
		_emit(24.0 * loud_scale, &"scrape")
	if global_position.distance_to(_jam_at) > JAM_SLIP:
		free_jam.call_deferred()


## What it holds shut, for whoever keeps the run: the door by its name.
func jam_state() -> Dictionary:
	if jam_door == null or not is_instance_valid(jam_door):
		return {}
	return {"door": String(Game.building.doors.find_key(jam_door)), "hold": jam_hold}


func restore_jam(d: Dictionary) -> void:
	free_jam()
	var door: Draggable = Game.building.doors.get(StringName(SaveFile.field(d, "door", "")))
	if door != null:
		jam(door, SaveFile.field(d, "hold", 0.0))


func free_jam() -> void:
	if jam_door != null and is_instance_valid(jam_door):
		jam_door.wedges.erase(self)
	jam_door = null
	jam_hold = 0.0


func _spent() -> void:
	_strike_until = -1.0
	collision_mask &= ~HUNTER
	continuous_cd = small


## At rest it belongs to the room it lies in, and is only drawn with that room.
func _settle() -> void:
	var b := Game.building
	if b == null or not is_inside_tree() or not sleeping or carried or _smashed:
		return
	var home: Node3D = b._zones.get(b.zone_of(b.graph.room_at(global_position)))
	if home != null and home != get_parent():
		_move_to(home)
		sleeping = true
		set_physics_process(false)


## Between rooms it is nobody's, and always drawn.
func leave_room() -> void:
	if Game.building != null and get_parent() != Game.building and is_inside_tree():
		_move_to(Game.building)


func _move_to(parent: Node) -> void:
	var v := linear_velocity
	var w := angular_velocity
	reparent(parent)
	linear_velocity = v
	angular_velocity = w


## Now and then while it moves: is it still in the room that draws it, and is
## anybody near enough to see or hear it?
func _look_about() -> void:
	if _strike_until > 0.0 and Game.now() > _strike_until:
		_spent()
	var b := Game.building
	if b != null and get_parent() != b and get_parent() != b._zones.get(b.zone_of(b.graph.room_at(global_position))):
		leave_room.call_deferred()
	if jam_door != null and (not is_instance_valid(jam_door) or global_position.distance_to(_jam_at) > JAM_SLIP):
		free_jam()
	var p := Game.player
	var far := p != null and is_instance_valid(p) and global_position.distance_squared_to(p.global_position) > OUT_OF_SIGHT * OUT_OF_SIGHT
	if far != _far:
		_far = far
		linear_damp = 1.6 if far else 0.05
	if _awake > RESTLESS and get_contact_count() > 0 and linear_velocity.length() < 0.12:
		linear_velocity = Vector3.ZERO
		angular_velocity = Vector3.ZERO
		sleeping = true


func _physics_process(delta: float) -> void:
	_awake += delta
	if not small and _rest_at.is_finite() and global_position.distance_squared_to(_rest_at) > TILT * TILT:
		_rest_at = Vector3.INF
		Matter.shed.call_deferred(self, blamed())
	_look -= delta
	if _look <= 0.0 and not carried:
		_look = LOOK_AROUND
		_look_about()
	var flat := Vector3(linear_velocity.x, 0.0, linear_velocity.z).length()
	var touching := get_contact_count() > 0
	if rolls:
		_update_roll(delta, touching)
	elif not small and flat > 0.3 and absf(linear_velocity.y) < 0.4 and touching and Game.now() >= maxf(_next_scrape, _quiet_until):
		# Legs dragging across the floor.
		_next_scrape = Game.now() + 0.3
		var k := clampf(flat / 2.5, 0.15, 1.0)
		Sfx.play_at(&"scrape", global_position, lerpf(-20.0, -3.0, k), Sfx.rpitch(0.95, 0.15), 3.0)
		_emit(lerpf(8.0, 34.0, k) * loud_scale, &"scrape")
	_prev_velocity = linear_velocity
	_prev_spin = angular_velocity
	if global_position.y < -5.0:
		queue_free()


## A tin on its side: the sound turns as fast as it does.
func _update_roll(delta: float, touching: bool) -> void:
	var axis := global_basis.y
	var rim := absf(angular_velocity.dot(axis)) * maxf(size.x, size.z) * 0.5
	var rolling := touching and absf(axis.y) < 0.5 and rim > ROLL_FROM
	var damp := ROLL_DAMP if (rim > 0.35 and not _far) or not touching else CRAWL_DAMP
	if angular_damp != damp:
		angular_damp = damp
	if rolling:
		rolled += rim * delta
		var k := clampf(rim / 2.2, 0.0, 1.0)
		if _roll == null:
			_roll = Sfx.make_loop(self, &"roll_loop", 2.6)
		if _roll.stream != null and Game.now() >= _quiet_until:
			if not _roll.playing:
				_roll.play(randf() * 1.5)
			var level := lerpf(-24.0, -4.0, sqrt(k)) - (0.0 if material == &"metal" else 7.0)
			_roll.volume_db = lerpf(maxf(_roll.volume_db, -40.0), level, 0.3)
			_roll.pitch_scale = lerpf(0.55, 1.5, k) * (1.0 if material == &"metal" else 1.35)
		if Game.now() >= _next_roll:
			_next_roll = Game.now() + 0.3
			_emit(lerpf(4.0, 22.0, k) * loud_scale, &"roll")
	elif _roll != null and _roll.playing:
		_roll.volume_db -= delta * 160.0
		if _roll.volume_db < -60.0:
			_roll.stop()


func _on_hit(body: Node) -> void:
	set_physics_process(true)
	# Blame travels: a door the player swung, a bottle they threw, a tin they
	# kicked into this one.
	if body is Draggable and (body as Draggable).player_driven():
		blame_player(4.0)
	elif body is Thrown:
		blame_player(4.0)
	elif body is Loose and (body as Loose).blamed():
		_player_until = maxf(_player_until, (body as Loose)._player_until)
	# What counts is how much the hit changed, not how fast it was going: a tin
	# rolling on to the next slab has not hit anything.
	if body is Hunter and _strike_until > 0.0:
		(body as Hunter).struck(_prev_velocity, mass)
	if _strike_until > 0.0:
		_spent.call_deferred()
	if body is Still and _prev_velocity.length() > 1.0:
		(body as Still).knock.call_deferred(global_position, _prev_velocity, blamed())
	var soft := Matter.softness(body, global_position)
	var jolt := (linear_velocity - _prev_velocity).length() * (1.0 - soft * 0.75)
	if brittle() and jolt > SMASH_JOLT:
		_smash()
		return
	var speed := jolt + (angular_velocity - _prev_spin).length() * maxf(size.y, 0.1) * 0.35
	if speed < 0.55 or Game.now() < maxf(_next_hit, _quiet_until):
		return
	_sound(clampf(speed / 4.5, 0.1, 1.0), soft)


## Glass and china break, whatever they were made into.
func brittle() -> bool:
	return Matter.of(material).get("brittle", false)


## Caught between two things that are both stronger than glass.
func crush() -> void:
	_smash.call_deferred()


func _smash() -> void:
	if _smashed or not is_inside_tree():
		return
	_smashed = true
	free_jam()
	hits += 1
	Sfx.play_at(&"glass_smash", global_position, 1.0, Sfx.rpitch(), 5.0)
	_emit(lerpf(58.0, 85.0, clampf(mass / 0.45, 0.0, 1.0)), &"smash")
	# A jar nobody can put in a pack breaks like one that can, without the fruit.
	var plain := item_id == &""
	Shatter.burst((&"bottle" if size.y > 0.2 else &"jar_peaches") if plain else item_id, global_transform * Transform3D(Basis.IDENTITY, Vector3(0, -size.y * 0.5, 0)), _prev_velocity, linear_velocity - _prev_velocity, plain, material == &"china")
	if Game.building != null:
		Game.building.loose.erase(self)
	queue_free()


## `soft` is how much of it whatever it hit has swallowed.
func _sound(k: float, soft: float = 0.0) -> void:
	_next_hit = Game.now() + 0.09
	hits += 1
	var clip: StringName = HIT_CLIP.get(material, &"clunk") if soft < 0.6 else &"rustle"
	var pitch := (1.0 if not small else 1.15) / lerpf(1.0, Matter.heft(mass), 0.4)
	Sfx.play_at(clip, global_position, lerpf(-18.0, 1.0, k) - soft * 14.0, Sfx.rpitch(pitch, 0.18), 4.0)
	var loud: float = Items.IMPACT_LOUDNESS.get(material, 30.0) * k * loud_scale * Matter.heft(mass) * (1.0 - soft * 0.9)
	_emit(loud, &"impact")


## Everything it does is heard. It only counts as a noise in the world (one the
## hunter turns towards) when the player set it off: the hunter knows the
## sounds it makes itself.
func _emit(loud: float, kind: StringName) -> void:
	if blamed():
		NoiseBus.emit_noise(global_position, loud, kind, self, true)


# Kept between sessions: src/core/save_game.gd knows how.
func _init() -> void: add_to_group(SaveGame.GROUP)
func to_save() -> Dictionary: return SaveGame.read_loose(self)
func from_save(d: Dictionary) -> void: SaveGame.put_loose(self, d)
