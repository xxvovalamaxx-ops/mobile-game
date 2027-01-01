class_name DoorStrain
extends FreeDoor
## The extra "Doors that give": how long a blocked door will hold is heard, not shown.
##
## Every blow on the leaf goes through whatever stands behind it into the floor, and through the hinges into
## the frame. Each part takes its share, and each is heard where it is, as far as it really gives: the leaf
## knocks, the feet scrape as far as they slid, the frame creaks when it is bent, a screw it has let go of
## drops. Nothing here is a timer. A chair on tiles walks out from under the handle, on boards its feet
## bite and the frame has to pay; a pile slides by its weight; what cannot slide at all tears the hinges.
## So any block buys time and none is for ever.
##
## At rest it costs a door one question a step (`_live`). Loose things, weights and holds are matter.gd's.

const LEAF_KG := 18.0         # what a blow has to set going before anything behind the leaf
const BODY_KG := 70.0
const BLOW := 0.04            # s that a shoulder stays in it: newtons times this is what it hands on
const SKID := 0.06            # m that feet on bare tiles go for a blow that is all they can bear
const FOLLOWS := 0.45         # of what a leaning thing's foot slides, the leaf comes after by this much; the rest is lean
const AJAR := 0.12            # rad: up to here a door that was forced a little stays caught on what holds it
const TOUGH := 1050.0         # newtons a sound frame and its screws bear; one that has dropped on its hinges less
const EASY := 0.25            # of that: this much bends it and leaves no mark
const TEAR := 0.26            # so much of what is over that is gone of it for good
const WORKS_LOOSE := 0.03     # of what a wedge holds, gone with a blow it can hardly bear
const WORN_OUT := 0.35        # what a block is worth in a frame that has gone
const NO_FRAME := 500.0       # and the most it can be: less than one heave of it
const SCREWS := [0.66, 0.4, 0.2, 0.08]      # so much of the frame is left when one drops
const PUSH_BACK := 0.6        # rad/s at the very most, against nobody
const KEEP := 1.0             # s after a blow that it still leans on a leaf which has just come free of its load

## How well a foot bites, and how far it slides, by what it stands on.
const BITE := {&"tile": 0.9, &"boards": 1.0, &"water": 0.8}
const SLICK := {&"tile": 1.0, &"boards": 0.17, &"leaves": 1.5, &"water": 1.4, &"glass": 1.2, &"plaster": 1.2}

const CREAK := &"frame_creak"      # the same recordings as `settle`, which the building goes quiet with; a frame does not

var frame := 1.0              # what is left of its hinges' hold on the wall, 1 .. 0
var felt := 0.0               # how hard the last blow came through to you, 0 .. 1 (tests read this)
var skidded := 0.0            # metres the feet went at the last blow (tests read this)

var _live := false            # something is still pushing, sliding, falling or sounding
var _age := 100.0             # s since the last blow
var _brace := 0.0             # the thumb shoving back, 0 .. 1
var _skid := 0.0              # metres the feet of what is wedged have still to go
var _skid_v := 0.0
var _pull := 0.0              # newtons the last blow put on the hinges
var _due := -1.0              # s until the frame answers it
var _high := 0.6              # how much of that the top hinge gets
var _bent := Vector2.ZERO     # what each hinge has taken since it lost a screw: bottom, top
var _groan := 1.0
var _near := 0.0              # 0 .. 1: how close the foot of what leans is to going
var _rub: FreeLoose           # whose feet are heard
var _rub_from := Vector3.ZERO
var _rub_voice: AudioStreamPlayer3D
var _rub_at: Node3D
var _screws: Array = []       # [node, velocity] of those still in the air
var _sag0 := 0.0
var _seen := Vector2.INF
var _tip := 0.0


static func plug_in() -> void:
	Extras.stand_in(Draggable, DoorStrain)
	Sfx._takes[CREAK] = Sfx._takes.get(&"settle", [])


func _ready() -> void:
	super()
	_sag0 = sag


# ------------------------------------------------------------ where things are

## The way it opens: +1 or -1 of `value`.
func _way() -> float:
	return 1.0 if absf(max_value) >= absf(min_value) else -1.0


## The same as a direction: into the room it opens to, away from who pushes.
func _inward() -> Vector3:
	return -global_basis.z.normalized() * _way()


func hinge_world(top: bool) -> Vector3:
	return to_global(pivot + Vector3.UP * Iron.HINGES_AT[1 if top else 0])


## A leaf is heard on both its sides. It stands exactly between two rooms: a finger's breadth to your side of
## it, or the wall you are not behind would muffle it.
func _aloud(at: Vector3) -> Vector3:
	var ear := Game.player.head_position() if is_instance_valid(Game.player) else at
	var out := (get_parent() as Node3D).global_basis * (Basis(Vector3.UP, base_yaw) * Vector3.BACK)
	return at + out * signf(out.dot(ear - global_position)) * 0.09


## Where the shoulder meets the leaf, seen from the leaf: as high as it is, and wherever it stands.
func _struck() -> Vector3:
	var at := Vector3(leaf_size.x * 0.55, 1.25, 0.0)
	if is_instance_valid(Game.hunter):
		at = to_local(Game.hunter.ear_position()) + Vector3.DOWN * 0.25
	at += Vector3(Sfx.rng.randf_range(-0.07, 0.07), Sfx.rng.randf_range(-0.09, 0.09), 0.0)
	return Vector3(clampf(at.x, leaf_size.x * 0.3, leaf_size.x * 0.85), clampf(at.y, 0.5, leaf_size.y - 0.3), 0.0)


## What is underfoot there. Upstairs it is boards, but for the landing.
static func ground(at: Vector3) -> StringName:
	var b := Game.building
	if b == null:
		return &"tile"
	if b.water != null and b.water.depth_at(at) > 0.3:
		return &"water"
	var on := b.surface_at(at)
	if on == &"tile" and at.y > Building.UP - 0.6 and b.graph.room_at(at + Vector3.UP * 0.3) != &"stairs":
		return &"boards"
	return on


## How a thing under the handle would stand at this lean, and `near`: 1 is where its foot goes from under it.
func _stance(l: FreeLoose, lean: float) -> Dictionary:
	var s := Matter.set_against(l, self, l.global_position, 0.0, lean)
	var bite := Matter.footing(s.foot) * float(BITE.get(ground(s.foot), 1.0))
	s.hold = Matter.strut(l, s.up, s.run, bite)
	s.near = clampf(float(s.run) / maxf(float(Matter.of(l.material).friction) * bite * float(s.up), 0.01), 0.0, 2.0)
	return s


static func _lean_of(l: FreeLoose) -> float:
	return acos(clampf(l.global_basis.y.y, -1.0, 1.0))


# ------------------------------------------------------------ you, on the other side

func _you_lean() -> bool:
	return is_instance_valid(Game.player) and _stands_in_way(Game.player, value + _way() * 0.03)


## Newtons you put against it: the hand, and more when the thumb shoves; your weight, more when you walk into
## it, less the nearer to the hinge you stand.
func _yours(leans: bool = _you_lean()) -> float:
	var hand := Matter.HAND * (1.0 + 0.5 * _brace) if held else 0.0
	if not leans:
		return hand
	var legs := clampf(-Game.player._want_velocity.dot(_inward()) / 0.2, 0.0, 1.0)
	return hand + Matter.BODY * (1.0 + 0.35 * legs) * Matter._lever(self, to_local(Game.player.global_position))


## While it pushes, the thumb does not move the door but shoves against it.
func request(delta_value: float) -> void:
	if not ai_busy:
		super(delta_value)
	elif delta_value * _way() < 0.0:
		_brace = minf(1.0, _brace + absf(delta_value) * 5.0)


## Stronger than it for a moment, between two blows: the gap closes again.
func _push_back(delta: float) -> void:
	if value == 0.0 or not wedges.is_empty():
		return
	var you := _yours()
	if you <= ai_push:
		return
	var v := (1.0 - ai_push / you) * PUSH_BACK
	var to := move_toward(value, 0.0, v * delta)
	if _stands_in_way(Game.hunter, to):
		return
	value = to
	_apply()
	if value == 0.0:
		_on_shut(v, true)


## What comes through the leaf into the hand that holds it, or the back against it.
func _feel(push: float, share: float, speed: float) -> void:
	felt = 0.0
	var p := Game.player
	if p == null or not is_instance_valid(p):
		return
	var k := push / (Matter.HUNT * Matter.RAGE * Matter.HEAVE)
	var leans := _you_lean()
	if held or leans:
		felt = clampf(k * (1.0 if held else 0.75) * lerpf(0.65, 1.0, clampf(share, 0.0, 1.0)), 0.12, 1.0)
		Game.vibrate(int(lerpf(20.0, 95.0, felt)), felt)
		p._sway.land(felt * 4.5)
		if leans:
			p.velocity += _inward() * speed
	else:
		# Through the floor, for as far as a floor carries it.
		felt = k * 0.35 * clampf(1.0 - p.global_position.distance_to(global_position) / 3.2, 0.0, 1.0)
		if felt > 0.03:
			Game.vibrate(16, felt)


# ------------------------------------------------------------ a blow

func ai_open(seconds: float = 1.6) -> void:
	super(seconds)
	_live = _live or ai_busy


## One blow, and where it goes. In place of FreeDoor's, which only thumps.
func shoulder(push: float) -> void:
	_live = true
	_age = 0.0
	var at := _struck()
	var parts: Array = []
	var holds := _worth(Matter.load_on(self, value + _way() * 0.02, push, parts)) + _yours()
	var share := push / maxf(holds, 1.0)          # over 1 it goes, and free_door.gd moves it
	var mass := LEAF_KG + (BODY_KG if _you_lean() else 0.0)
	# How far from the hinge it is held, on the whole. You are at the handle.
	var most := _yours()
	var middle := most * leaf_size.x * 0.85
	for part: Array in parts:
		mass += Matter.burden(part[0]) * clampf(float(part[2]) / leaf_size.x, 0.1, 1.0)
		middle += float(part[1]) * float(part[2])
		most += float(part[1])
	middle = clampf(middle / most, 0.12, leaf_size.x) if most > 0.0 else leaf_size.x * 0.85
	var speed := push * BLOW / mass
	_knock(at, push, share, mass)
	_answer(parts, push / maxf(holds, push))
	_give(parts, share, speed)
	# Struck where it is held, the hinges have the least to do; held near the hinge, they are prised off.
	_pull = push * minf(0.85 + absf(1.0 - at.x / middle) * 0.15, 1.3)
	_high = clampf(inverse_lerp(Iron.HINGES_AT[0], Iron.HINGES_AT[1], at.y), 0.1, 0.95)
	_due = Sfx.rng.randf_range(0.2, 0.3)
	_feel(push, share, speed)
	for l in wedges:
		if is_instance_valid(l):
			l.jam_hold *= 1.0 - WORKS_LOOSE * minf(1.0, pow(push / maxf(l.jam_hold, 1.0), 3.0))


## The leaf itself, where it was hit. With weight behind it, it is dull and short of ring; with little, the
## whole of it jumps in its frame, and rattles once that frame is loose.
func _knock(at: Vector3, push: float, share: float, mass: float) -> void:
	var k := clampf(push / (Matter.HUNT * Matter.HEAVE), 0.2, 1.3)
	var dead := clampf((mass - LEAF_KG) / 90.0, 0.0, 1.0)
	Sfx.play_at(&"thud", _aloud(to_global(at)), lerpf(-10.0, 3.0, minf(k, 1.0)) - dead * 2.0, Sfx.rpitch(lerpf(1.06, 0.74, dead) * lerpf(1.05, 0.93, k), 0.05), 5.0)
	var loose := clampf(share, 0.0, 1.0) * (1.0 - dead * 0.6)
	if loose > 0.35:
		Sfx.play_at(&"knock", _aloud(handle_world()), lerpf(-20.0, -7.0, loose * minf(k, 1.0)), Sfx.rpitch(lerpf(0.72, 0.95, loose)), 4.0)
	if frame < 0.6 or absf(value) > 0.02:
		Sfx.play_at(&"rattle", _aloud(handle_world()), lerpf(-22.0, -9.0, k * (1.0 - frame * 0.6)), Sfx.rpitch(1.1, 0.12), 3.0)
	_shiver_speed += lerpf(0.3, 0.95, minf(k, 1.0)) * (1.0 - dead * 0.5)
	if sheds_dust:
		_shed_dust(minf(k, 1.0))


## What stands against it takes the blow, in its own voice and in its own place. Two of them, the most loaded.
func _answer(parts: Array, k: float) -> void:
	var by := {}
	for part: Array in parts:
		by[part[0]] = float(by.get(part[0], 0.0)) + float(part[1])
	var who: Array = by.keys()
	who.sort_custom(func(x: FreeLoose, y: FreeLoose) -> bool: return by[x] > by[y])
	for i in mini(2, who.size()):
		var l: FreeLoose = who[i]
		var clip: StringName = FreeLoose.HIT_CLIP.get(l.material, FreeLoose.CLIP.get(l.material, &"clunk"))
		Sfx.play_at(clip, l.global_position, lerpf(-26.0, -8.0, k) - i * 4.0, Sfx.rpitch(_deep(l.mass), 0.08), 3.0)


## What can slide does. What is wedged goes by its foot; what only stands there is given the blow and left to
## the engine: it slides, tips or sheds what lies on it, and the leaf comes after it by itself.
func _give(parts: Array, share: float, speed: float) -> void:
	_rub = null
	_near = 0.0
	skidded = 0.0
	if share < 1.0:
		var held_by := parts.map(func(part: Array) -> FreeLoose: return part[0])
		for l in wedges:
			if not held_by.has(l):
				continue            # it was set on the other side: this blow goes away from it
			var goes := share * share * SKID
			if l._leans:
				var s := _stance(l, _lean_of(l))
				_near = s.near
				goes *= float(SLICK.get(ground(s.foot), 1.0)) * (0.6 + 0.8 * pow(minf(_near, 1.0), 3.0))
				_foot_at(s.foot)
			else:
				goes *= float(SLICK.get(ground(l.global_position), 1.0)) * 0.6
				_foot_at(l.global_position + Vector3.DOWN * l.size.y * 0.5)
			if l.test_move(l.global_transform.translated(Vector3.UP * 0.012), _inward() * (goes + 0.01)):
				goes = 0.0          # its foot stands against something: then it is the frame's turn
			if goes > skidded or _rub == null:
				skidded = maxf(skidded, goes)
				_rub = l
		_skid = maxf(_skid, skidded)
	if skidded > 0.0015:
		_scrape_of(_rub, skidded)
	var loose := parts.filter(func(part: Array) -> bool: return part[0].jam_door != self and not part[0].freeze)
	if _rub == null:
		var most := 0.0
		for part: Array in loose:
			if float(part[1]) > most:
				most = part[1]
				_rub = part[0]
		if _rub != null:
			_rub_from = _rub.global_position
			_foot_at(_base_of(_rub))
	var done := {}
	for part: Array in loose:
		for o in Matter.pile(part[0]):
			if done.has(o) or o.freeze:
				continue
			done[o] = true
			o.wake()
			# What only rests on it is not hit, it is left behind; and what is small jumps.
			var v := speed * clampf(float(part[2]) / leaf_size.x, 0.2, 1.0) * (1.0 if o == part[0] else 0.5)
			o.apply_central_impulse((_inward() + Vector3.UP * (0.8 if o.small else 0.0)) * v * o.mass)


## The voice of so many kilograms, against that of a chair.
static func _deep(kg: float) -> float:
	return clampf(pow(maxf(kg, 0.5) / 4.0, -0.12), 0.6, 1.2)


## Where a thing that stands there drags: its far lower edge.
func _base_of(l: FreeLoose) -> Vector3:
	return l.global_position + Vector3.DOWN * l.size.y * 0.5 + _inward() * minf(l.size.x, l.size.z) * 0.4


## Feet on a hard floor cry out as they go, the longer the less is left of their hold; on boards they bite, and
## it is the thing itself that groans.
func _scrape_of(l: FreeLoose, far: float) -> void:
	var boards := ground(_rub_at.global_position) == &"boards"
	var k := clampf(far / (0.012 if boards else 0.05), 0.0, 1.0)
	if boards:
		Sfx.play_at(CREAK, l.global_position, lerpf(-22.0, -12.0, k), Sfx.rpitch(1.45, 0.12), 3.0)
	else:
		Sfx.play_at(&"scrape", _rub_at.global_position, lerpf(-19.0, -1.0, sqrt(k)), Sfx.rpitch(lerpf(1.1, 0.84, k) * _deep(l.mass), 0.08), 4.0)


func _foot_at(at: Vector3) -> void:
	if _rub_at == null:
		_rub_at = Node3D.new()
		_rub_at.top_level = true
		add_child(_rub_at)
	_rub_at.global_position = at


# ------------------------------------------------------------ between the blows

func _physics_process(delta: float) -> void:
	super(delta)
	if _live:
		_strain(delta)


func _strain(delta: float) -> void:
	_age += delta
	_brace = move_toward(_brace, 0.0, delta * 1.5)
	if ai_busy:
		_push_back(delta)
		_lean_on_it(delta)
	_slide(delta)
	_sound_feet(delta)
	if _due >= 0.0:
		_due -= delta
		if _due < 0.0:
			_rack()
	if not _screws.is_empty():
		_drop(delta)
	if not ai_busy and _age > 3.0 and _skid <= 0.0 and _screws.is_empty() and (_rub_voice == null or not _rub_voice.playing):
		_live = false


## It never quite stops pushing. A foot that has little left goes on creeping under that, and a frame that is
## loaded groans, the oftener the less there is of it.
func _lean_on_it(delta: float) -> void:
	if _share > 0.0 or load < Brawn.HELD or _age > 2.0:
		return
	var share := clampf(ai_push / maxf(load, 1.0), 0.0, 1.0)
	if _near > 0.8 and is_instance_valid(_rub) and _rub.jam_door == self:
		_skid += 0.05 * (_near - 0.8) * share * float(SLICK.get(ground(_rub_at.global_position), 1.0)) * delta
	var bends := ai_push / _tough()
	_groan -= delta * (bends + (1.0 - frame) * 1.2)
	if _groan <= 0.0:
		_groan = Sfx.rng.randf_range(0.7, 1.5)
		_creak(bends * 0.8, Sfx.rng.randf() < _high)


## The feet go as far as the blow sent them: quick at first, then they catch. The leaf comes after, and that is the gap.
func _slide(delta: float) -> void:
	if _skid <= 0.0:
		_skid_v = 0.0
		return
	_skid_v = clampf(_skid * 11.0, 0.03, 0.6)
	var step := minf(_skid, _skid_v * delta)
	_skid -= step
	var leaning := false
	for l in wedges:
		leaning = leaning or (is_instance_valid(l) and l._leans)
	if wedges.is_empty():
		_skid = 0.0
		return
	var was := value
	value = clampf(value + _way() * step * (FOLLOWS if leaning else 1.0) / (leaf_size.x * 0.85), min_value, max_value)
	_apply()
	for l: FreeLoose in wedges.duplicate():
		if not is_instance_valid(l) or l.carried:
			continue
		if not l._leans:
			var hinge := Transform3D(Basis.IDENTITY, to_global(pivot))
			l.global_transform = hinge * Transform3D(Basis(Vector3.UP, value - was), Vector3.ZERO) * hinge.affine_inverse() * l.global_transform
			_foot_at(l.global_position + Vector3.DOWN * l.size.y * 0.5)
			continue
		var lean := _lean_of(l)
		var s := _stance(l, lean + step * (1.0 - FOLLOWS) / (l.size.y * cos(lean)))
		l.global_transform = s.xf
		l.jam_hold = minf(l.jam_hold, s.hold)
		_near = s.near
		_foot_at(s.foot)
		if _near >= 1.0:
			_skid = 0.0
			l._slip(_inward())


## The scrape follows what the feet really do: how fast they go, and how much stands on them.
func _sound_feet(_delta: float) -> void:
	var v := 0.0
	if is_instance_valid(_rub) and _rub.is_inside_tree():
		if _rub.jam_door == self:
			v = _skid_v
		elif not _rub.freeze:
			v = Vector2(_rub.linear_velocity.x, _rub.linear_velocity.z).length()
			if v > 0.012:
				_foot_at(_base_of(_rub))
	if v > 0.012:
		var clip: StringName = &"screech_loop" if _rub.material == &"metal" and ground(_rub_at.global_position) != &"boards" else &"slide_loop"
		if _rub_voice == null or _rub_voice.get_meta(&"clip") != clip:
			if _rub_voice != null:
				_rub_voice.queue_free()
			_rub_voice = Sfx.make_loop(_rub_at, clip, 3.0)
			_rub_voice.set_meta(&"clip", clip)
		if not _rub_voice.playing:
			_rub_voice.play(Sfx.rng.randf() * 3.0)
			_rub_voice.volume_db = -40.0
		var t := clampf(v / 0.45, 0.0, 1.0)
		var deep := _deep(Matter.burden(_rub)) if _rub.jam_door != self else 1.0
		var level := lerpf(-27.0, -4.0, sqrt(t)) + (1.0 - deep) * 16.0 - (6.0 if clip == &"screech_loop" else 0.0)
		_rub_voice.volume_db = lerpf(_rub_voice.volume_db, level, 0.5)
		_rub_voice.pitch_scale = lerpf(0.75, 1.2, t) * deep
	elif _rub_voice != null and _rub_voice.playing:
		_rub_voice.volume_db -= 4.0
		if _rub_voice.volume_db < -60.0:
			_rub_voice.stop()


# ------------------------------------------------------------ the frame

func _tough() -> float:
	return TOUGH * lerpf(1.0, 0.85, clampf(inverse_lerp(0.0025, 0.0062, _sag0), 0.0, 1.0))


## Found like that: somebody has been at it before you came, and this is what they left of the frame.
func wear(left: float) -> void:
	frame = clampf(left, 0.0, 1.0)
	sag = lerpf(_sag0, maxf(_sag0, 0.0072), 1.0 - frame)


## Newtons that a block of `holds` is still worth in what is left of the frame. Once that has gone, not even what
## is caught between the leaf and a wall keeps it: the leaf goes round it.
func _worth(holds: float) -> float:
	return lerpf(minf(holds * WORN_OUT, NO_FRAME), holds, clampf(frame / 0.1, 0.0, 1.0))


## The last blow has gone through what stands there: what did not slide has been torn at.
func _rack() -> void:
	var went := skidded
	if is_instance_valid(_rub) and _rub.jam_door != self:
		went = _rub.global_position.distance_to(_rub_from)
	var pull := _pull * (1.0 - clampf(went / 0.03, 0.0, 0.8))
	var bends := pull / _tough()
	if bends < 0.2 or _share > 0.0:
		return              # it swung: nothing was held
	var top := Sfx.rng.randf() < _high
	_creak(bends, top)
	var was := frame
	frame = maxf(0.0, frame - TEAR * maxf(0.0, bends - EASY))
	_bent += Vector2(1.0 - _high, _high) * (was - frame)
	sag = lerpf(_sag0, maxf(_sag0, 0.0072), 1.0 - frame)
	for left: float in SCREWS:
		if was > left and frame <= left:
			_unscrew()
	if was > 0.0 and frame <= 0.0:
		_tears_out()


## Wood round old screws, at the hinge that has it. Fresh, it only ticks and complains; far gone, it is deep and long.
func _creak(bends: float, top: bool) -> void:
	var worn := 1.0 - frame
	Sfx.play_at(CREAK, _aloud(hinge_world(top)), lerpf(-24.0, -3.0, clampf(bends * 0.75 + worn * 0.5, 0.0, 1.0)), Sfx.rpitch(lerpf(1.3, 0.74, worn), 0.1), 4.0)


## One falls out of the hinge that has borne the most.
func _unscrew() -> void:
	var top := _bent.y >= _bent.x
	_bent = _bent * (Vector2(1.0, 0.3) if top else Vector2(0.3, 1.0))
	var heap := Iron.Heap.new()
	heap.put("screw_%d" % Sfx.rng.randi_range(0, 2), Transform3D.IDENTITY, Color(0.2, 0.5, 0.0, 0.5), "screw_0_far")
	var node := Iron._lone("Screw", heap)
	for mi: MeshInstance3D in node.get_children():
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.visibility_range_end = 5.0
		mi.layers = Building.MOVING_LAYER
	get_parent().add_child(node)
	node.global_position = hinge_world(top) + _inward() * 0.03
	var out := _inward() * Sfx.rng.randf_range(0.25, 0.7) + global_basis.x.normalized() * Sfx.rng.randf_range(-0.1, 0.4)
	_screws.append([node, out])
	Sfx.play_at(&"flashlight_click", node.global_position, -13.0, Sfx.rpitch(0.8), 2.0)
	if held:
		Game.vibrate(9, 0.25)


## Down, and up again a little, and again: it ticks as often and as hard as it lands.
func _drop(delta: float) -> void:
	for i in range(_screws.size() - 1, -1, -1):
		var node: Node3D = _screws[i][0]
		var v: Vector3 = _screws[i][1]
		if not is_instance_valid(node):
			_screws.remove_at(i)
			continue
		v.y -= Matter.G * delta
		node.global_position += v * delta
		node.rotate_object_local(Vector3(0.6, 0.8, 0.0), v.length() * delta * 30.0)
		var floor_y := global_position.y + 0.004
		if node.global_position.y <= floor_y and v.y < 0.0:
			node.global_position.y = floor_y
			var hit := -v.y
			var wood := ground(node.global_position) == &"boards"
			var k := clampf(hit / 5.5, 0.0, 1.0)
			Sfx.play_at(&"flashlight_click", node.global_position, lerpf(-25.0, -5.0, sqrt(k)), Sfx.rpitch(1.35 if wood else 1.8, 0.12), 3.0)
			if hit > 2.0:
				Sfx.play_at(&"tin", node.global_position, -15.0 - (5.0 if wood else 0.0), Sfx.rpitch(1.9 if wood else 2.4, 0.1), 2.0)
			v = Vector3(v.x * 0.6, hit * (0.24 if wood else 0.38), v.z * 0.6)
			if hit < 0.4:
				node.rotation = Vector3(0.1, node.rotation.y, 0.0)
				_screws.remove_at(i)
				continue
		_screws[i][1] = v


## The hinges have let go of the wall. It still hangs there; it holds nothing any more.
func _tears_out() -> void:
	var at := _aloud(hinge_world(_high > 0.5))
	Sfx.play_at(CREAK, at, 1.0, Sfx.rpitch(0.62), 5.0)
	Sfx.play_at(&"knock", at, 0.0, Sfx.rpitch(0.6), 5.0)
	Sfx.play_at(&"pop", at, -4.0, Sfx.rpitch(0.7), 5.0)
	_shiver_speed += 0.9
	if sheds_dust:
		_shed_dust(1.0)


# ------------------------------------------------------------ how it moves

func _share_to(target: float) -> float:
	if Vector2(target, Engine.get_physics_frames()) == _shared:
		return _share
	super(target)
	if not ai_busy:
		return _share
	var leans := _stands_in_way(Game.player, target)
	var counted := (Matter.HAND if held else 0.0) + (Matter.BODY if leans else 0.0)      # by free_door.gd
	var holds := _worth(load - counted) + _yours(leans)
	if not is_equal_approx(holds, load):
		load = holds
		_share = 1.0 if load <= 0.0 else Matter.give(load, ai_push)
		if _share > 0.0:
			_share = maxf(_share, LEAST)
	if _age < KEEP:
		load = maxf(load, Brawn.HELD)
	return _share


## Forced a finger's breadth and left: it stays caught there, on what still leans against it.
func _caught() -> bool:
	return not ai_busy and not held and not wedges.is_empty() and absf(value) < AJAR


func _blocked(candidate: float) -> bool:
	if _caught() and absf(candidate) < absf(value):
		return true
	return super(candidate)


func _on_shut(speed: float, by_player: bool = held) -> void:
	if absf(value) > HAIR and _caught():
		return
	super(speed, by_player)


## A frame that has given lets the top of the leaf into the room.
func _settle_parts(delta: float) -> void:
	super(delta)
	if frame >= 1.0:
		return
	var tip := (1.0 - frame) * (0.011 if frame > 0.0 else 0.019)
	if _posed == _seen and tip == _tip:
		return
	_seen = _posed
	_tip = tip
	var lean := Transform3D(Basis(Vector3.RIGHT, -_way() * tip) * Basis(Vector3.UP, _posed.x) * Basis(Vector3.BACK, _posed.y), Vector3.ZERO)
	for part: Array in _parts:
		if is_instance_valid(part[0]):
			(part[0] as Node3D).transform = lean * (part[1] as Transform3D)


# ------------------------------------------------------------ kept between sessions

func to_save() -> Dictionary:
	var d := super()
	d["frame"] = frame
	return d


func from_save(d: Dictionary) -> void:
	frame = clampf(SaveFile.field(d, "frame", 1.0), 0.0, 1.0)
	sag = lerpf(_sag0, maxf(_sag0, 0.0072), 1.0 - frame)
	super(d)
