class_name Tracks
extends Node3D
## An extra (`tracks`, src/core/extras.gd): what the floors remember of feet. One small map for each floor: who stepped
## there, how well it took, when, and whether the sole was washed. You read it with your eyes and the one that lives here
## reads the same map with its nose (src/hunter/nose.gd), so it can never know more than there is to see: a print that
## has lost its edges has lost its smell, and where there is no print there is nothing to smell.
##
## Dust takes a print, plaster powder takes a better one and comes along on the sole. The dust does not lie evenly: where a
## draught has swept the floor nearly bare a print is half as good and the first to go, so an old line has holes in it.
## Leaves take none. Water washes the sole: the wet prints that lead out of a puddle (water.gd) are plain to see and smell
## of nothing, and so does whatever comes after them until the boots are dry. Its own feet are written down in the same way.
##
## And there is the air. When a gust comes in at a broken window it goes out by whichever doors stand open. Stand in its
## way, and it takes your smell into the next room before you.
##
## Costs one draw call and a step's worth of work for every step. Nothing here is loaded unless the switch is on.

const PRINT := preload("res://src/shaders/track_print.gdshader")
const YOU := Water.BOOT
const IT := Water.BARE
const KEEPS := [220, 140]          # prints of each: about 150 and 100 metres of walking; then the oldest are lost
const LASTS := 110.0               # seconds until a print has a third of its smell and of its edges left
const DRAGGED := 5.0               # the kind of mark that is (track_print.gdshader), and one more out of a puddle
const HEELS := 0.42                # metres of floor to one of those
const THIN := 0.5                  # what a print is worth where the dust is thinnest: good enough at first, and the first to go
const CELL := 0.3                  # the map: metres to a square, the newest print of each that smells in every one of them
const CORNER := Vector2(-0.3, -1.2)
const WIDE := 56
const LONG := 52
const TREADS := [4.5, 0.265625, 0.2]        # the stairs: where they begin (z), how deep a tread is, how high (tools/models/upper.py)

const REACH := 9.0                 # metres a gust carries from a window to a door and still lifts anything
const AIR_LASTS := 20.0            # seconds a smell hangs in the next room
## Where the outside air gets in: the kitchen's window the ivy came through, the living room's, and the fallen wing.
## A window that breaks later is told to `broken_window`.
const OPENINGS := [Vector3(11.35, 1.4, 13.85), Vector3(14.35, Building.UP + 1.45, 13.85), Vector3(15.85, 1.1, 6.3)]

var b: Building
var steps := 0                     # prints made so far (tests read this)
var air: Array[Dictionary] = []    # { at, from (the door it came through), up (against the wind), born, strong }

var _water: Water
var _pools: Node3D                 # the extra "water", if it is on as well
var _at := PackedVector3Array()
var _born := PackedFloat32Array()
var _took := PackedFloat32Array()      # how well the floor took it, 0: free
var _clean := PackedByteArray()        # 1: a washed sole
var _data := PackedColorArray()        # what the shader is told
var _toes := PackedVector3Array()      # which way they point (x, z), and how long it is (y)
var _map: Array[PackedInt32Array] = [] # [floor * 2 + who] -> square -> which print, -1 none
var _next := [0, 0]
var _wet := [0.0, 0.0]
var _wading := [false, false]
var _pale := [0.0, 0.0]                # plaster on the soles
var _marks: MultiMesh
var _mat: ShaderMaterial
var _openings: Array[Vector3] = []
var _clock := 0.0
var _blown := {}                       # door -> when a gust last took something through it
var _rng: RandomNumberGenerator
var _ground := FastNoiseLite.new()     # where the dust lies thick and where it does not


## The one place it is plugged in: Building.assemble(). Water.step tells it of every foot from then on.
static func build(building: Building) -> Tracks:
	var it := Tracks.new()
	it.name = "Tracks"
	it._lay_out(building)
	building.add_child(it)
	it._water.tracks = it
	return it


func _lay_out(building: Building) -> void:
	b = building
	_water = b._wet()
	_openings.assign(OPENINGS)
	_ground.seed = b.seeds.decoration      # it is the same floor whenever you come
	_ground.noise_type = FastNoiseLite.TYPE_SIMPLEX
	_ground.fractal_type = FastNoiseLite.FRACTAL_NONE
	_ground.frequency = 0.42
	var quad := QuadMesh.new()
	quad.orientation = PlaneMesh.FACE_Y
	quad.size = Vector2.ONE * 1.12
	_mat = Mats._shader_mat(PRINT, {"lasts": LASTS})
	_marks = MultiMesh.new()
	_marks.transform_format = MultiMesh.TRANSFORM_3D
	_marks.use_custom_data = true
	_marks.mesh = quad
	_marks.instance_count = KEEPS[YOU] + KEEPS[IT]
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = _marks
	mmi.material_override = _mat
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mmi.custom_aabb = AABB(Vector3(0, 0, -1), Vector3(16, 6.5, 15.2))
	add_child(mmi)
	clear()


func clear() -> void:
	var all: int = _marks.instance_count
	_at.resize(all)
	_born.resize(all)
	_took.resize(all)
	_clean.resize(all)
	_data.resize(all)
	_toes.resize(all)
	_took.fill(0.0)
	_map.clear()
	for i in 4:
		var squares := PackedInt32Array()
		squares.resize(WIDE * LONG)
		squares.fill(-1)
		_map.append(squares)
	for i in all:
		_marks.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * 0.001), Vector3(0, -1, 0)))
		_marks.set_instance_custom_data(i, Color(0.0, 0.0, 0.0, 1.0))
	_marks.visible_instance_count = 0
	air.clear()
	_blown.clear()


## Dice of its own, so the building's and the director's fall as they always did; thrown from this run's, so no two runs are alike.
func dice() -> RandomNumberGenerator:
	if _rng == null:
		_rng = RandomNumberGenerator.new()
		_rng.seed = hash([Game.rng.seed, 6])
	return _rng


# ---------------------------------------------------------------- feet

## A foot came down: Water.step passes on every one of yours and of its.
func step(pos: Vector3, forward: Vector3, who: int, speed: float) -> void:
	if _in_water(pos):
		_wet[who] = 1.0
		_pale[who] = 0.0
		_wading[who] = true
		return
	if _wading[who]:
		_wading[who] = false
		_water._wet_feet[who] = 1.0      # out of the deep puddles of the extra "water" they come as wet as out of the others
	var wet: float = _wet[who]
	_wet[who] = wet * float(Water.DRIES[who])
	var y := _floor_at(pos)
	var flat := Vector3(forward.x, 0.0, forward.z)
	if is_nan(y) or flat.length() < 0.01 or b.graph.room_at(pos + Vector3.UP * 0.3) == b.graph.outside_id:
		return
	var on := b.surface_at(pos)
	if on == &"leaves":
		return
	var r := dice()
	# Somebody who creeps puts the foot down flat and light.
	var took := r.randf_range(0.8, 1.0) * lerpf(0.72, 1.0, clampf(speed / 3.0, 0.0, 1.0)) * dust_at(pos)
	if on == &"plaster":
		_pale[who] = 1.0
		took = minf(took * 1.2, 1.0)
	elif on == &"glass":
		took *= 0.85
	var washed := wet >= Water.WASHED
	flat = flat.normalized()
	var side: float = _water._foot[who]
	var on_stairs := y > 0.02 and y < Building.UP - 0.02
	if on_stairs or _water._wet_feet[who] < Water.WASHED:
		_water._foot[who] = -side        # else Water turns it over itself, and its wet print and this one are the same foot
	var size: Vector2 = Water.PRINT_SIZE[who]
	if on_stairs:
		size.y = minf(size.y, 0.24)      # a tread is no deeper
	var toe_out := flat.rotated(Vector3.UP, -side * 0.12)
	_mark(who, Vector3(pos.x, y, pos.z) + flat.cross(Vector3.UP) * side * size.x * 0.8, toe_out, size.y, took, washed, side * (1.0 + who + (2.0 if washed else 0.0)))
	steps += 1


## Your heels go from here to there, and not because you wanted to: two lines in the dust, all the way to the door. They are
## yours and smell of you. Come in again, and they lead back to where it got you. Returns how far the lines go by now.
func drag(from: Vector3, to: Vector3) -> Vector3:
	var way := Vector3(to.x - from.x, 0.0, to.z - from.z)
	if way.length() < HEELS:
		return from
	var pos := (from + to) * 0.5
	if _in_water(pos):
		_wet[YOU] = 1.0
		_pale[YOU] = 0.0
		return to
	var y := _floor_at(pos)
	var on := b.surface_at(pos)
	if is_nan(y) or on == &"leaves" or b.graph.room_at(pos + Vector3.UP * 0.3) == b.graph.outside_id:
		return to
	if on == &"plaster":
		_pale[YOU] = 1.0
	var washed := float(_wet[YOU]) >= Water.WASHED
	_wet[YOU] = float(_wet[YOU]) * float(Water.DRIES[YOU])
	_mark(YOU, Vector3(pos.x, y, pos.z), way.normalized(), way.length() * 1.18, lerpf(0.6, 1.0, dust_at(pos)), washed, DRAGGED + (1.0 if washed else 0.0))
	return to


func _mark(who: int, at: Vector3, ahead: Vector3, long: float, took: float, washed: bool, kind: float) -> void:
	var i: int = _next[who] + (KEEPS[YOU] if who == IT else 0)
	_next[who] = (_next[who] + 1) % int(KEEPS[who])
	_rub_out(i, who)
	_at[i] = at
	_born[i] = Game.now()
	_took[i] = took
	_clean[i] = 1 if washed else 0
	_data[i] = Color(took, _born[i], dice().randf() * 0.99 + floorf(float(_pale[who]) * 7.0), kind)
	_pale[who] = float(_pale[who]) * 0.86
	_toes[i] = Vector3(ahead.x, long, ahead.z)
	_lay(i, who)


## How much dust there is to take a print: 1 a good layer, THIN next to none.
func dust_at(pos: Vector3) -> float:
	return lerpf(THIN, 1.0, smoothstep(-0.68, -0.14, _ground.get_noise_2d(pos.x, pos.z + pos.y * 7.0)))


func _lay(i: int, who: int) -> void:
	var ahead := Vector3(_toes[i].x, 0.0, _toes[i].z)
	var wide: float = 0.36 if _data[i].a >= DRAGGED else (Water.PRINT_SIZE[who] as Vector2).x
	_marks.set_instance_transform(i, Transform3D(Basis(ahead.cross(Vector3.UP) * wide, Vector3.UP, -ahead * _toes[i].y),
		_at[i] + Vector3.UP * (0.0025 + (i % 40) * 0.00004)))
	_marks.set_instance_custom_data(i, _data[i])
	_marks.visible_instance_count = _marks.instance_count
	var square := _square(_at[i])
	var map := _storey(_at[i].y) * 2 + who
	# A washed one is to be seen and not to be smelt: it does not hide what lies under it.
	if _clean[i] == 0 and square >= 0 and (_map[map][square] < 0 or _born[_map[map][square]] <= _born[i]):
		_map[map][square] = i


func _rub_out(i: int, who: int) -> void:
	if _took[i] <= 0.0:
		return
	var square := _square(_at[i])
	var map := _storey(_at[i].y) * 2 + who
	if square >= 0 and _map[map][square] == i:
		_map[map][square] = -1
	_took[i] = 0.0


func _in_water(pos: Vector3) -> bool:
	if _water.depth_at(pos) > Water.DEEP:
		return true
	if not is_instance_valid(_pools):
		if not Extras.on(&"water"):
			return false
		_pools = b.get_node_or_null(^"StandingWater")
	return _pools != null and float(_pools.call(&"depth_at", pos)) > StandingWater.SPLASH_FROM


## The height of whatever would take a print here, or NAN: in the air, on a heap, on a chair.
static func _floor_at(pos: Vector3) -> float:
	if absf(pos.y) <= 0.15:
		return 0.0
	if absf(pos.y - Building.UP) <= 0.15:
		return Building.UP
	var climbed: float = (TREADS[0] - pos.z) / TREADS[1]
	if pos.x > 6.05 and pos.x < 7.95 and climbed > 0.0 and climbed < 16.0 and absf(pos.y - climbed * float(TREADS[2])) < 0.4:
		return (floorf(climbed) + 1.0) * float(TREADS[2]) - 0.028
	return NAN


static func _storey(y: float) -> int:
	return 1 if y > Building.UP * 0.5 else 0


static func _square(at: Vector3) -> int:
	var x := int((at.x - CORNER.x) / CELL)
	var z := int((at.z - CORNER.y) / CELL)
	return x + z * WIDE if x >= 0 and x < WIDE and z >= 0 and z < LONG else -1


# ---------------------------------------------------------------- what the nose is told

## How strong a print still smells: 1 just made on good dust, 0 a washed sole. The shader fades it by the same rule.
func scent(i: int) -> float:
	return 0.0 if _clean[i] == 1 else _took[i] * exp(-(Game.now() - _born[i]) / LASTS)


func born(i: int) -> float:
	return _born[i]


func place(i: int) -> Vector3:
	return _at[i]


## Which way whoever made it was going.
func toes(i: int) -> Vector3:
	return Vector3(_toes[i].x, 0.0, _toes[i].z)


## The prints of one of us within `reach` metres on this floor that smell of at least `least`.
func near(at: Vector3, reach: float, who: int, least: float) -> PackedInt32Array:
	var out := PackedInt32Array()
	var x0 := clampi(int((at.x - reach - CORNER.x) / CELL), 0, WIDE - 1)
	var x1 := clampi(int((at.x + reach - CORNER.x) / CELL), 0, WIDE - 1)
	var z0 := clampi(int((at.z - reach - CORNER.y) / CELL), 0, LONG - 1)
	var z1 := clampi(int((at.z + reach - CORNER.y) / CELL), 0, LONG - 1)
	for storey in ([0, 1] if at.y > 0.6 and at.y < Building.UP - 0.05 else [_storey(at.y)]):
		var map := _map[storey * 2 + who]
		for z in range(z0, z1 + 1):
			for x in range(x0, x1 + 1):
				var i := map[x + z * WIDE]
				if i < 0 or absf(_at[i].y - at.y) > 1.0 or Vector2(_at[i].x - at.x, _at[i].z - at.z).length() > reach:
					continue
				if scent(i) >= least:
					out.append(i)
	return out


## Of those, the last one you made after `since` (or, going the wrong way, the first one before it) with no wall in between. -1: none.
func along(at: Vector3, reach: float, least: float, since: float, backwards := false) -> int:
	var found := near(at, reach, YOU, least)
	for attempt in 4:
		var best := -1
		for i in found:
			if (_born[i] < since - 0.05) if backwards else (_born[i] > since + 0.05):
				if best < 0 or (_born[i] < _born[best] if backwards else _born[i] > _born[best]):
					best = i
		if best < 0 or open_between(at, _at[best]):
			return best
		found.remove_at(found.find(best))
	return -1


## Doors do not count: there is a gap under every one of them, and it opens them.
func open_between(from: Vector3, to: Vector3) -> bool:
	var ask := PhysicsRayQueryParameters3D.create(from + Vector3.UP * 1.25, to + Vector3.UP * 1.25, 1)
	return b.get_world_3d().direct_space_state.intersect_ray(ask).is_empty()


## The smell that hangs in the air here, or {}.
func whiff(at: Vector3) -> Dictionary:
	for puff in air:
		var apart: Vector3 = puff.at - at
		if absf(apart.y) < 1.5 and Vector2(apart.x, apart.z).length() < 1.7 and float(puff.strong) * (1.0 - (Game.now() - float(puff.born)) / AIR_LASTS) > 0.2:
			return puff
	return {}


# ---------------------------------------------------------------- the air

## Something has broken a window at `at` (a point just inside of it).
func broken_window(at: Vector3) -> void:
	if not _openings.has(at):
		_openings.append(at)


func _physics_process(delta: float) -> void:
	_clock -= delta
	if _clock > 0.0:
		return
	_clock = 0.25
	if _marks.visible_instance_count != 0:
		_mat.set_shader_parameter(&"now", Game.now())
	while not air.is_empty() and Game.now() - float(air[0].born) > AIR_LASTS:
		air.pop_front()
	if b.gust > 0.25 and Game.playing() and is_instance_valid(Game.player):
		_carry(Game.player.global_position)


## While it blows: from every opening of the room you are in, straight to every door that stands open.
func _carry(you: Vector3) -> void:
	var here := b.graph.room_at(you + Vector3.UP * 0.5)
	if here == b.graph.outside_id:
		return
	for from in _openings:
		if b.graph.room_at(from) != here:
			continue
		for door: RoomGraph.Portal in (b.graph.rooms[here] as RoomGraph.Room).portals:
			if not door.walkable or door.open < 0.2 or door.pos.distance_to(from) > REACH or Game.now() - float(_blown.get(door.id, -100.0)) < 6.0:
				continue
			var a := Vector2(from.x, from.z)
			var z := Vector2(door.pos.x, door.pos.z)
			var p := Vector2(you.x, you.z)
			if Geometry2D.get_closest_point_to_segment(p, a, z).distance_to(p) > 1.2:
				continue
			_blown[door.id] = Game.now()
			_blow(you, from, door, door.other(here))


func _blow(you: Vector3, from: Vector3, door: RoomGraph.Portal, into: StringName) -> void:
	if into == b.graph.outside_id:
		return
	var way := Vector3(door.pos.x - from.x, 0.0, door.pos.z - from.z).normalized()
	var out := Vector3(door.pos.x, you.y, door.pos.z)
	for far: Array in [[0.7, 1.0], [2.0, 0.75], [3.2, 0.5]]:
		var at := out + way * float(far[0])
		if b.graph.room_at(at + Vector3.UP * 0.5) == into:
			air.append({"at": at, "from": out, "up": -way, "born": Game.now(), "strong": far[1]})
	# You can see where it goes: the dust you stirred up leaves without you, through the light of your torch.
	var dust := b.dust_emitter(18, Vector3(0.5, 0.55, 0.5), 2.4)
	dust.explosiveness = 0.35
	dust.direction = (out - you).slide(Vector3.UP).normalized() if out.distance_to(you) > 0.3 else way
	dust.spread = 9.0
	dust.initial_velocity_min = 0.9
	dust.initial_velocity_max = 2.1
	dust.gravity = Vector3(0.0, -0.04, 0.0)
	dust.position = you + dust.direction * 0.7 + Vector3.UP * 1.15
	add_child(dust)
	dust.emitting = true
	get_tree().create_timer(5.2, false).timeout.connect(dust.queue_free)


# ---------------------------------------------------------------- kept between sessions (src/core/save_game.gd)

## Plain lists: SaveFile takes numbers, words and places, nothing packed.
func to_save() -> Dictionary:
	var out := {"which": [], "at": [], "toes": [], "look": [], "kind": []}
	for i in _took.size():
		if _took[i] > 0.0:
			var d := _data[i]
			out.which.append(i)
			out.at.append(_at[i])
			out.toes.append(_toes[i])
			out.look.append(Vector3(d.r, d.g, d.b))
			out.kind.append(d.a)
	return out


func from_save(d: Dictionary) -> void:
	clear()
	var lists: Array[Array] = []
	for key: String in ["which", "at", "toes", "look", "kind"]:
		lists.append(SaveFile.field(d, key, []))
		if lists[-1].size() != lists[0].size():
			return
	for k in lists[0].size():
		if not (lists[0][k] is int and lists[1][k] is Vector3 and lists[2][k] is Vector3 and lists[3][k] is Vector3 and lists[4][k] is float):
			continue
		var i: int = lists[0][k]
		var look: Vector3 = lists[3][k]
		if i < 0 or i >= _took.size() or not (lists[1][k] as Vector3).is_finite() or not (lists[2][k] as Vector3).is_finite() or not look.is_finite():
			continue
		_at[i] = lists[1][k]
		_toes[i] = lists[2][k]
		_data[i] = Color(look.x, look.y, look.z, lists[4][k])
		_took[i] = clampf(look.x, 0.0, 1.0)
		_born[i] = look.y
		var kind := absf(_data[i].a)
		_clean[i] = 1 if kind > DRAGGED + 0.5 or (kind > 2.5 and kind < DRAGGED - 0.5) else 0
		_lay(i, IT if i >= int(KEEPS[YOU]) else YOU)
	# On with the oldest: that is where it would have gone on.
	for who in 2:
		var first: int = KEEPS[YOU] if who == IT else 0
		var newest := -1
		for i in range(first, first + int(KEEPS[who])):
			if _took[i] > 0.0 and (newest < 0 or _born[i] > _born[newest]):
				newest = i
		_next[who] = (newest - first + 1) % int(KEEPS[who]) if newest >= 0 else 0
