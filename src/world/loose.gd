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

const BIG := 1 << 7       # physics layer 8
const SMALL := 1 << 8     # physics layer 9
const HIT_CLIP := {&"metal": &"tin", &"glass": &"clink", &"wood": &"knock", &"plastic": &"knock", &"cloth": &"rustle"}

## What it is made of decides how it slides, how it bounces, and how low its
## weight sits (a share of its height below the middle).
const MATTER := {
	&"metal": {"friction": 0.42, "bounce": 0.24, "low": 0.04},
	&"glass": {"friction": 0.36, "bounce": 0.14, "low": 0.12},     # the base is the heavy end
	&"wood": {"friction": 0.6, "bounce": 0.1, "low": 0.06},
	&"plastic": {"friction": 0.48, "bounce": 0.2, "low": 0.08},
	&"cloth": {"friction": 0.9, "bounce": 0.0, "low": 0.0},
}
const ITEM_MASS := {&"bottle": 0.45, &"jar": 0.8, &"can": 0.42, &"vial": 0.12, &"tin": 0.35, &"canister": 1.6, &"battery": 0.14,
	&"roll": 0.08, &"coil": 0.7, &"keys": 0.1, &"paper": 0.02}
const ROUND: Array[StringName] = [&"bottle", &"jar", &"can", &"vial", &"battery", &"roll", &"cup", &"tumbler", &"plate"]
const SMASH_JOLT := 3.8       # m/s knocked out of glass at once: about a drop from a counter
const ROLL_FROM := 0.14       # m/s at the rim: slower than this a tin makes no sound
const ROLL_DAMP := 0.55       # what slows a rolling thing while it still has way on
const LEGS_DAMP := 7.0        # a stool or a bucket on its side: a drum to the engine, but it has legs or a handle and turns over them once at most
const CRAWL_DAMP := 5.0       # and what ends it: without this a tin creeps for ten seconds

static var _hulls: Dictionary = {}    # model and size -> ConvexPolygonShape3D

var material: StringName = &"wood"
var display_name := ""
var item_id: StringName = &""     # set: tapping it picks it up as that item
var small := false
var rolls := false                # round, so it can roll about its own up axis
var drum := false                 # big and round: a cylinder to the engine, and no wheel
var size := Vector3.ONE
var loud_scale := 1.0
var hits := 0                     # impacts heard so far (tests read this)
var rolled := 0.0                 # metres rolled so far (tests read this)

var _prev_velocity := Vector3.ZERO
var _prev_spin := Vector3.ZERO
var _player_until := -1.0    # the player set it moving: what it hits counts as their noise
var _quiet_until := 0.0
var _next_hit := 0.0
var _next_scrape := 0.0
var _next_roll := 0.0
var _roll: AudioStreamPlayer3D
var _smashed := false


## `visual` has its origin at the middle of its base; `round` gives it a
## cylinder to roll on instead of a box.
static func create(visual: Node3D, body_size: Vector3, mat: StringName, body_mass: float, is_small: bool, round: bool = false) -> Loose:
	var l: Loose = Extras.kind(Loose).new()
	l.material = mat
	l.small = is_small
	l.rolls = round and is_small
	l.drum = round and not is_small
	l.size = body_size
	l.mass = body_mass
	l.collision_layer = SMALL if is_small else BIG
	l.collision_mask = 1 | (1 << 6) | BIG | SMALL | Thrown.LAYER
	l.contact_monitor = true
	l.max_contacts_reported = 4
	l.continuous_cd = is_small
	l.can_sleep = true
	var matter: Dictionary = MATTER.get(mat, MATTER[&"wood"])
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
	if id == &"music_box":
		MusicBox.fit(l)
	return l.as_item(id)


static func item_mass(id: StringName) -> float:
	var def := Items.def(id)
	return def.get("mass", def.get("weight", ITEM_MASS.get(def.get("shape", &""), 0.3)))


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


func _ready() -> void:
	body_entered.connect(_on_hit)
	sleeping_state_changed.connect(_on_sleep_changed)
	set_physics_process(not sleeping)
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
	sleeping = false
	set_physics_process(true)


## The engine put it to sleep, or something woke it.
func _on_sleep_changed() -> void:
	set_physics_process(not sleeping)
	if sleeping:
		_prev_velocity = Vector3.ZERO
		_prev_spin = Vector3.ZERO
		if _roll != null:
			_roll.stop()


func _physics_process(delta: float) -> void:
	var flat := Vector3(linear_velocity.x, 0.0, linear_velocity.z).length()
	var touching := get_contact_count() > 0
	if rolls:
		_update_roll(delta, touching)
	elif drum and not freeze:
		_on_its_legs(delta, touching)
	if not small and flat > 0.3 and absf(linear_velocity.y) < 0.4 and touching and Game.now() >= maxf(_next_scrape, _quiet_until):
		# Legs dragging across the floor.
		_next_scrape = Game.now() + 0.3
		var k := clampf(flat / 2.5, 0.15, 1.0)
		Sfx.play_at(&"scrape", global_position, lerpf(-20.0, -3.0, k), Sfx.rpitch(0.95, 0.15), 3.0)
		_emit(lerpf(8.0, 34.0, k) * loud_scale, &"scrape")
	_prev_velocity = linear_velocity
	_prev_spin = angular_velocity
	if global_position.y < -5.0:
		queue_free()


## Big and round, lying on its side. Only the turning about its own axis is stopped: falling over it is as
## quick and as loud as ever. Hardly turning any more it is left to the engine, or it would never go to sleep.
func _on_its_legs(delta: float, touching: bool) -> void:
	var axis := global_basis.y
	var lies := touching and absf(axis.y) < 0.6
	var spin := angular_velocity.dot(axis)
	if lies and absf(spin) > 0.3:
		angular_velocity -= axis * spin * (1.0 - exp(-LEGS_DAMP * delta))
	var damp := LEGS_DAMP if lies and angular_velocity.length() < 0.5 else 0.9
	if angular_damp != damp:
		angular_damp = damp


## A tin on its side: the sound turns as fast as it does.
func _update_roll(delta: float, touching: bool) -> void:
	var axis := global_basis.y
	var rim := absf(angular_velocity.dot(axis)) * maxf(size.x, size.z) * 0.5
	var rolling := touching and absf(axis.y) < 0.5 and rim > ROLL_FROM
	var damp := ROLL_DAMP if rim > 0.35 or not touching else CRAWL_DAMP
	if angular_damp != damp:
		angular_damp = damp
	if rolling:
		rolled += rim * delta
		var k := clampf(rim / 2.2, 0.0, 1.0)
		if _roll == null:
			_roll = Sfx.make_loop(self, &"roll_loop", 2.6)
		if _roll.stream != null and Game.now() >= _quiet_until:
			if not _roll.playing:
				_roll.play(Sfx.rng.randf() * 1.5)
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
	var jolt := (linear_velocity - _prev_velocity).length()
	if Items.has_tag(item_id, &"fragile") and jolt > SMASH_JOLT:
		_smash()
		return
	var speed := jolt + (angular_velocity - _prev_spin).length() * maxf(size.y, 0.1) * 0.35
	if speed < 0.55 or Game.now() < maxf(_next_hit, _quiet_until):
		return
	_sound(clampf(speed / 4.5, 0.1, 1.0))


func _smash() -> void:
	if _smashed:
		return
	_smashed = true
	hits += 1
	Sfx.play_at(&"glass_smash", global_position, 1.0, Sfx.rpitch(), 5.0)
	_emit(85.0, &"smash")
	Shatter.burst(item_id, global_transform * Transform3D(Basis.IDENTITY, Vector3(0, -size.y * 0.5, 0)), _prev_velocity, linear_velocity - _prev_velocity)
	if Game.building != null:
		Game.building.loose.erase(self)
	queue_free()


func _sound(k: float) -> void:
	_next_hit = Game.now() + 0.09
	hits += 1
	var clip: StringName = HIT_CLIP.get(material, &"clunk")
	var pitch := 1.0 if not small else 1.15
	Sfx.play_at(clip, global_position, lerpf(-18.0, 1.0, k), Sfx.rpitch(pitch, 0.18), 4.0)
	var loud: float = Items.IMPACT_LOUDNESS.get(material, 30.0) * k * loud_scale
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
