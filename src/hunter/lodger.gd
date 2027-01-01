class_name Lodger
extends Hunter
## Somebody else who lives in this house (the extra `lodger`). Big, and busy with its own day, whether you come or not.
##
## It sleeps where it is left in peace, gets up when it has slept enough or is thirsty, drinks where the rain stands,
## wanders, feels over the floor for what might lie there, and lies down again, somewhere else if it was disturbed. Every
## game it is another one: how deep it sleeps, how long it is about, what it puts up with.
##
## It does not want you, and nothing here waits for you. It hardly hears and does not see you. What it cannot bear is
## light that burns for nothing, as far as light really gets to it. It can be heard to sleep worse for it, then it gets up
## and comes to where it burns. Put it out and there is nothing left to come to: it feels over the floor where the light
## was, an arm's length from you, and goes on with its day. Keep it burning and it stands before you, holds out its open
## hand, and waits. What you do not give it takes. It carries the torch to where it sleeps and lies down with it, still lit,
## between its hands. There you can go and get it: over its hands, or when it is out for water.
##
## Nothing about this is written anywhere in the game. Whatever else hunts here keeps out of its way.

enum { REST, DRINK, LOOK, LIGHT }        # what it is about just now

const ON_ITS_FACE := 9.0                 # so many times worse while the beam lies on it as it sleeps
const LIES_ON := Vector3(1.05, 0.72, 1.9)    # m of free floor it needs to lie down
const LONG_AGO := 360.0                  # s until half of a disturbance is forgotten
const ASKS_AT := 1.75                    # m from you
const TAKES_AT := 1.35
const LOSES_AT := 3.1
const DARK_ENOUGH := 0.8                 # s without light before it believes it
const FEELS_ROUND := 15.0                # s over the floor where the light was
const WALK := 0.95
const COME := 1.25
const RUN := 2.7
const BODY := 0.66                       # m: as near as it can be to you
const SHUNNED := 4.6                     # m: nothing else that hunts here stays this close to it
const OVER_IT := 3.4                     # m: how near you may light a lamp beside it asleep

# What it is like, this one.
var enough_at := 110.0                   # s of light close by before it gets up
var forgets := 0.45                      # s of light forgotten in each second of dark
var patience := 6.5                      # s it holds its hand open
var sleeps := 240.0                      # s from dead tired to wide awake
var strolls := 150.0                     # s on its feet until it is dead tired

# How it is, just now.
var tired := 1.0                         # 0..1
var dry := 0.0                           # 0..1: it drips all day, so it has to drink
var about := REST
var den := Vector3(8.75, 0.05, 0.75)     # where it sleeps these days
var den_yaw := PI
var carried := false                     # the torch is in its hand, and not where it sleeps

var waste := 0.0                         # s of light it still holds against you
var asked := 0.0                         # s it has held its hand out since it got up
var taken := 0                           # how often it had to take it
var has_it := false                      # it has your torch: in its hand, or lying where it sleeps
var burns := false
var light_at := Vector3.ZERO             # where light burnt last
var turning := 0.0                       # rad/s, for the body

var _places: Array[Dictionary] = []      # {at, yaw, room, walls}: every floor in the house one of its size could lie on
var _to_see: Array[StringName] = []      # rooms it has not looked at yet
var _unrest: Dictionary = {}             # room -> how badly it was disturbed there
var _knows_house := false
var _new_here := true
var _drinks := 0.0
var _dice := RandomNumberGenerator.new()
var _dark := 100.0
var _again := 0.0                        # s until it looks where to go next
var _chased := 0.0
var _yaw := 0.0
var _shy := 0.0
var _pressed := 0.0                      # s you have been in its way
var _stirred := 0                         # how often it has moved in its sleep since the light began to bother it
var _sniffs := 0.0                       # s its face is on you, though it does not know what you are
var _bumped := 0.0                       # s until it wonders again what it walked into
var _big: Node3D                         # lodger_body.gd
var _lamp: Node3D
var _lamp_light: SpotLight3D
var _lamp_back: OmniLight3D
var _lamp_lens: StandardMaterial3D
var _open_hand: Thing
var _lying: Thing


## What you can tap that is his: the open hand, and the torch where it lies.
class Thing extends Pickup:
	var says := ""
	var does := Callable()

	func _init() -> void:
		collision_layer = 0
		collision_mask = 0
		is_pack = true                       # nobody carries it, puts it in a pack or finds it somewhere else
		remove_from_group(SaveGame.GROUP)    # the lodger keeps it himself

	func label() -> String:
		return says

	func taken_by(_who: Node) -> void:
		does.call()

	func open(yes: bool) -> void:
		collision_layer = LAYER if yes else 0

	static func make(text: String, radius: float, what: Callable) -> Thing:
		var t := Thing.new()
		t.says = text
		t.does = what
		var ball := SphereShape3D.new()
		ball.radius = radius
		var shape := CollisionShape3D.new()
		shape.shape = ball
		t.add_child(shape)
		return t


func _init() -> void:
	genes = HunterGenes.keeper()


func _ready() -> void:
	super()
	_breath.stream = Sfx.stream(&"lodger_breath_loop")
	_breath.unit_size = 4.0
	_breath.play(randf() * 4.0)
	_open_hand = Thing.make("Give it the torch", 0.17, func() -> void: _have(true))
	_lying = Thing.make("Your torch", 0.16, _lose)
	for t: Thing in [_open_hand, _lying]:
		t.top_level = true
		add_child(t)
	_dice.randomize()
	enough_at = _dice.randf_range(75.0, 150.0)
	forgets = _dice.randf_range(0.3, 0.6)
	patience = _dice.randf_range(4.5, 9.0)
	sleeps = _dice.randf_range(150.0, 320.0)
	strolls = _dice.randf_range(90.0, 210.0)
	tired = _dice.randf()
	dry = _dice.randf_range(0.0, 0.8)


## Lying where it sleeps.
func at_home() -> void:
	global_position = den
	rotation.y = den_yaw
	_yaw = den_yaw
	velocity = Vector3.ZERO


## The torch, before its face.
func laid() -> Vector3:
	return den + Basis(Vector3.UP, den_yaw) * Vector3(0.02, -0.02, -1.15)


# ------------------------------------------------------------ where it lives

## It knows the house. One room a tick, so nobody feels it: every floor that is free, dry, off the ways through, and has a wall to it.
func _look_round() -> void:
	var graph := Game.graph
	if _places.is_empty() and _to_see.is_empty():
		for id: StringName in graph.rooms:
			if id != graph.outside_id and (graph.rooms[id] as RoomGraph.Room).wanderable:
				_to_see.append(id)
	if _to_see.is_empty():
		return
	var id: StringName = _to_see.pop_back()
	var room: RoomGraph.Room = graph.rooms[id]
	var floor_y := Building.UP if room.upper else 0.0
	var found: Array[Dictionary] = []
	for box in room.boxes:
		if not room.upper and box.position.y > 1.0:
			continue
		var x := box.position.x + 0.7
		while x < box.end.x - 0.6:
			var z := box.position.z + 0.7
			while z < box.end.z - 0.6:
				var one := _place_at(Vector3(x, floor_y + 0.05, z), id)
				if not one.is_empty():
					found.append(one)
				z += 0.7
			x += 0.7
	var ways := _ways_through(room, floor_y)
	found = found.filter(func(one: Dictionary) -> bool: return not _in_the_way(one, ways))
	found.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.walls > b.walls)
	_places.append_array(found.slice(0, 4))
	if _to_see.is_empty():
		_knows_house = true
		if _new_here:
			_move_in()


func _place_at(at: Vector3, id: StringName) -> Dictionary:
	if Game.graph.room_at(at + Vector3.UP * 0.4) != id:
		return {}
	var on := Game.building.snap_to_nav(at)
	if absf(on.y - at.y) > 0.4 or Vector2(on.x - at.x, on.z - at.z).length() > 0.3:
		return {}
	for portal: RoomGraph.Portal in Game.graph.portals.values():
		if portal.walkable and absf(portal.pos.y - at.y) < 1.8 and Vector2(portal.pos.x - at.x, portal.pos.z - at.z).length() < 1.4:
			return {}
	if Game.building.water != null and Game.building.water.depth_at(at) > 0.1:
		return {}
	var best := {}
	for quarter in 4:
		var yaw := quarter * PI * 0.5
		if not _free(at, yaw):
			continue
		var walls := 0
		for side: Vector3 in [Vector3.BACK, Vector3.LEFT, Vector3.RIGHT]:
			var ray := PhysicsRayQueryParameters3D.create(at + Vector3.UP * 0.7, at + Vector3.UP * 0.7 + Basis(Vector3.UP, yaw) * side * 1.15, 1)
			if not get_world_3d().direct_space_state.intersect_ray(ray).is_empty():
				walls += 1
		if walls > best.get("walls", 0):
			best = {"at": at, "yaw": yaw, "room": id, "walls": walls}
	return best


## From each of this room's doors to the others: there people and everybody else have to pass.
func _ways_through(room: RoomGraph.Room, floor_y: float) -> Array[PackedVector3Array]:
	var doors := PackedVector3Array()
	for portal: RoomGraph.Portal in Game.graph.portals.values():
		if portal.walkable and (portal.a == room.id or portal.b == room.id):
			doors.append(Vector3(portal.pos.x, floor_y if absf(portal.pos.y - floor_y) < 2.2 else portal.pos.y, portal.pos.z))
	var ways: Array[PackedVector3Array] = []
	for i in range(1, doors.size()):
		ways.append(Game.building.find_path(doors[0], doors[i]))
	return ways


func _in_the_way(one: Dictionary, ways: Array[PackedVector3Array]) -> bool:
	var along := Basis(Vector3.UP, one.yaw) * Vector3.BACK
	for way in ways:
		for i in range(1, way.size()):
			var near := Geometry3D.get_closest_points_between_segments(way[i - 1], way[i], one.at - along * 1.25, one.at + along * 0.55)
			if near[0].distance_to(near[1]) < 0.95:
				return true
	return false


## Room to lie there, and for what it lays before its face.
func _free(at: Vector3, yaw: float) -> bool:
	var body := BoxShape3D.new()
	body.size = LIES_ON
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = body
	q.collision_mask = MASK | Draggable.LAYER
	q.exclude = [get_rid()]
	var turned := Basis(Vector3.UP, yaw)
	q.transform = Transform3D(turned, at + Vector3.UP * (LIES_ON.y * 0.5 + 0.12) + turned * Vector3(0.0, 0.0, -0.35))
	return get_world_3d().direct_space_state.intersect_shape(q, 1).is_empty()


## Where it would like to lie now: walls round it, peace, and not too far. What it is used to counts as well.
func _choose_den() -> void:
	if has_it and not carried:          # its things are there
		return
	var best := -INF
	for one in _places:
		var s: float = 0.7 * one.walls - 1.6 * _unrest.get(one.room, 0.0) - 0.05 * minf(Game.graph.walk_distance(global_position, one.at), 40.0) + _dice.randf() * 1.1
		if (one.at as Vector3).distance_to(den) < 0.3:
			s += 0.9
		if s > best and _free(one.at, one.yaw):
			best = s
			den = one.at
			den_yaw = one.yaw


## The day begins somewhere in the middle, as days do.
func _move_in() -> void:
	_new_here = false
	_choose_den()
	at_home()
	if tired > 0.35:
		_set_state(State.DORMANT)
	else:
		_next()


func _disturbed(how_badly: float) -> void:
	var id := Game.graph.room_at(global_position + Vector3.UP * 0.4)
	_unrest[id] = minf(3.0, _unrest.get(id, 0.0) + how_badly)


## The nearest standing water, or INF.
func _water() -> Vector3:
	var best := Vector3.INF
	var near := INF
	if Game.building.water == null:
		return best
	var all: Dictionary = Game.building.water._puddles
	for id: StringName in all:
		var upper: bool = (Game.graph.rooms[id] as RoomGraph.Room).upper
		for p: Vector4 in all[id]:
			var at := Vector3(p.x, (Building.UP if upper else 0.0) + 0.05, p.y)
			var far := Game.graph.walk_distance(global_position, at)
			if far < near:
				near = far
				best = at
	return best


# ------------------------------------------------------------ what it knows

## Light, and nothing else. The sounds of the house are not its business.
func _on_noise(_ev: Dictionary) -> void:
	pass


func hear_tune(_pos: Vector3, _loudness: float) -> void:
	pass


func enough() -> float:
	return enough_at / (1.0 + 0.5 * taken)


func _weigh(delta: float) -> void:
	var p := Game.player
	var ray := p.torch_ray()
	burns = not ray.is_empty() and Game.graph.is_inside(p.global_position) and not has_it
	if burns:
		light_at = p.global_position
		_dark = 0.0
		var k := _reaches_it()
		if state == State.DORMANT:
			var to := global_position + Vector3.UP * 0.35 - global_basis.z * 0.55 - ray[0]
			if to.length() < 1.5 or (to.length() < OVER_IT and ray[1].dot(to.normalized()) > 0.88):
				k = ON_ITS_FACE
			_disturbed(0.5 * k * delta / enough())
		waste = minf(waste + delta * k, enough() * 1.4)
	else:
		_dark += delta
		waste = maxf(0.0, waste - delta * forgets)


## How much of the light gets to it. What keeps sound out keeps light out as well, more or less: walls, shut doors, the way.
func _reaches_it() -> float:
	var lost: float = Game.graph.sound_loss(light_at + Vector3.UP, global_position + Vector3.UP * 0.6).loss
	return 1.0 / (1.0 + pow(lost / 15.0, 2.0))


## Over the floor, and INF when it is on another one or behind a wall.
func _away() -> float:
	var to := light_at - global_position
	if absf(to.y) > 1.2:
		return INF
	var see := PhysicsRayQueryParameters3D.create(global_position + Vector3.UP * 1.2, light_at + Vector3.UP * 1.2, 1 | Draggable.LAYER)
	if not get_world_3d().direct_space_state.intersect_ray(see).is_empty():
		return INF
	return Vector2(to.x, to.z).length()


# ------------------------------------------------------------ what it does about it

func _physics_process(delta: float) -> void:
	state_time += delta
	_moving = false
	if Game.playing() and not Caught.held() and Game.player != null:
		if not _knows_house and Game.building.nav_ready():
			_look_round()
		_weigh(delta)
		_needs(delta)
		_live(delta)
		_bump(delta)
		_keep_away(delta)
	else:
		_stand(delta)
	turning = lerpf(turning, angle_difference(_yaw, rotation.y) / maxf(delta, 0.001), 1.0 - exp(-delta * 8.0))
	_yaw = rotation.y
	_update_audio(delta)
	_animate(delta)
	_update_tension(delta)


func _needs(delta: float) -> void:
	var asleep := state == State.DORMANT
	tired = clampf(tired + (-delta / sleeps if asleep else delta / strolls), 0.0, 1.0)
	dry = minf(1.0, dry + delta / 380.0)
	for id: StringName in _unrest:
		_unrest[id] *= pow(0.5, delta / LONG_AGO)


func _live(delta: float) -> void:
	match state:
		State.DORMANT:
			_stand(delta)
			_stir()
			if burns and not has_it and waste >= enough():
				_disturbed(1.0)
				about = LIGHT
				_set_state(State.LISTEN)
				_say(&"lodger_voice", -7.0)
			elif tired <= 0.0 or dry >= 1.0:
				about = LOOK
				_set_state(State.LISTEN)
				_say(&"lodger_voice", -19.0)
		State.LISTEN:      # it gets up
			_stand(delta)
			if state_time > 2.6:
				if about == LIGHT and _dark < 2.0:
					asked = 0.0
					_chased = 0.0
					_come()
				else:
					_next()
		State.INVESTIGATE, State.HUNT:
			_to_the_light(delta)
		State.CATCHING:
			_ask(delta)
		State.SEARCH:
			_feel_round(delta)
		State.WANDER:
			if burns and waste >= enough():
				asked = 0.0
				_chased = 0.0
				_come()
			elif _move(delta, WALK):
				_there(delta)
			elif _stuck_time > 2.3:      # no way through there. Then somewhere else.
				_stuck_time = 0.0
				_turn_back()
		_:
			_stand(delta)


## What now? Whatever it is most in need of. In between it just goes and looks.
func _next() -> void:
	var water := _water() if dry > 0.5 else Vector3.INF
	if carried or tired > 0.8:
		_home()
		return
	_set_state(State.WANDER)
	if water != Vector3.INF:
		about = DRINK
		_go(water)
		return
	about = LOOK
	var rooms: Array = Game.graph.rooms.values().filter(func(one: RoomGraph.Room) -> bool: return one.wanderable and one.id != Game.graph.outside_id and not one.wander_points.is_empty())
	var room: RoomGraph.Room = rooms[_dice.randi() % rooms.size()]
	_go(room.wander_points[_dice.randi() % room.wander_points.size()])


func _turn_back() -> void:
	if about == REST:
		_unrest[Game.graph.room_at(den + Vector3.UP * 0.4)] = 2.0
		_choose_den()
		_go(den)
	elif about == DRINK:
		dry = 0.45
		_next()
	else:
		_next()


## Where it was going.
func _there(delta: float) -> void:
	if about == REST:
		if global_position.distance_to(den) > 1.2:      # something stands in the way there now
			_disturbed(0.6)
			_choose_den()
			_go(den)
			return
		rotation.y = lerp_angle(rotation.y, den_yaw, minf(1.0, delta * 1.6))
		if absf(angle_difference(rotation.y, den_yaw)) < 0.12:
			_lie_down()
		return
	_search_from(global_position)
	_search_left = _dice.randf_range(6.0, 11.0) if about == DRINK else _dice.randf_range(4.0, 14.0)
	_drinks = 1.2


## Its face in the water.
func _drink(delta: float) -> void:
	_stand(delta)
	_drinks -= delta
	if _drinks > 0.0:
		return
	_drinks = _dice.randf_range(0.5, 1.3)
	dry = maxf(0.0, dry - 0.22)
	var mouth := global_position - global_basis.z * 0.9
	Game.building.water.disturb(mouth, 0.5)
	Sfx.play_at(&"step_water", mouth + Vector3.UP * 0.1, -15.0, Sfx.rpitch(0.72, 0.08), 4.0)


## Half asleep, a hand goes over the floor. The second time it says something.
func _stir() -> void:
	var k := waste / enough()
	if k < 0.3:
		_stirred = 0
	elif burns and k > (0.55 if _stirred == 0 else 0.82) and _stirred < 2:
		_stirred += 1
		_landed(2, to_global(Vector3(0.34, 0.0, -0.75)), 0.35 + 0.2 * _stirred)
		if _stirred == 2:
			_say(&"lodger_voice", -17.0)


func _come() -> void:
	about = LIGHT
	var angry := asked > patience * 0.55 or _chased > 22.0
	if angry and state != State.HUNT:
		_say(&"lodger_snarl", -3.0)
	_set_state(State.HUNT if angry else State.INVESTIGATE)
	_again = 0.0


func _to_the_light(delta: float) -> void:
	_chased += delta
	_again -= delta
	if burns and _again <= 0.0:
		_again = 0.45
		_go(light_at)
	if state == State.INVESTIGATE and _chased > 22.0 and burns:
		_come()
	var there := _move(delta, (RUN if state == State.HUNT else COME) * genes.speed)
	if burns:
		var away := _away()
		if state == State.HUNT:
			if away < TAKES_AT:
				_have(false)
		elif away < ASKS_AT or (there and away < LOSES_AT):
			_set_state(State.CATCHING)
			_say(&"lodger_voice", -12.0)
	elif there and _dark > DARK_ENOUGH:
		_search_from(light_at)


## The open hand.
func _ask(delta: float) -> void:
	_stand(delta)
	var to := light_at - global_position
	rotation.y = lerp_angle(rotation.y, atan2(-to.x, -to.z), 1.0 - exp(-delta * 2.2))
	if _dark > DARK_ENOUGH:
		_search_from(light_at)
		return
	asked += delta
	var away := _away()
	if away > LOSES_AT:
		_come()
	elif asked > patience:
		if away < TAKES_AT + 0.6:
			_have(false)
		else:
			_come()


func _search_from(at: Vector3) -> void:
	waste = minf(waste, enough() * 0.5)
	_set_state(State.SEARCH)
	_search_center = Game.building.snap_to_nav(at)
	_search_left = FEELS_ROUND
	_search_pause = 1.4
	_path = PackedVector3Array()
	_path_i = 0


## On three limbs over the floor, where the light was or for what may lie there. It does not know that anybody is standing there.
func _feel_round(delta: float) -> void:
	if burns and (about == LIGHT or waste >= enough() or _away() < 2.6):
		_come()
		return
	_search_left -= delta
	if _search_left <= 0.0:
		_next()
	elif about == DRINK:
		_drink(delta)
	elif _search_pause > 0.0:
		_search_pause -= delta
		_stand(delta)
	elif _path_i >= _path.size() or _move(delta, SPEED_SEARCH * 0.7):
		_search_pause = randf_range(0.7, 1.9)
		var off := Vector2.from_angle(randf() * TAU) * randf_range(0.5, 2.1)
		_go(_search_center + Vector3(off.x, 0.0, off.y))


## In the dark it walks into you. It is heavier than you, you give way, and it stops and smells what that was.
func _bump(delta: float) -> void:
	_bumped -= delta
	var p := Game.player
	var to := p.global_position - global_position
	if absf(to.y) > 1.2 or state == State.DORMANT:
		return
	to.y = 0.0
	var far := to.length()
	# Whoever stays in its way is leant on, and it squeezes by.
	var body := lerpf(BODY, 0.4, clampf(_pressed - 1.2, 0.0, 1.0))
	if far > body:
		_pressed = maxf(0.0, _pressed - delta * 0.3)
		return
	if state == State.SEARCH:      # it is going nowhere in particular: it turns to some other bit of floor
		_path_i = _path.size()
	else:
		_pressed += delta
	var way := to / far if far > 0.02 else -global_basis.z
	p.move_and_collide(way * minf(body - far, 1.1 * delta))
	var beside := way.slide(-global_basis.z)
	if _moving and beside.length() < 0.25:      # head on: it goes round you on the side where you are not
		beside = global_basis.x * (0.25 if beside.dot(global_basis.x) >= 0.0 else -0.25)
	move_and_collide(-(beside if _moving else way) * minf(body - far, 0.9 * delta))
	if _bumped <= 0.0 and state != State.HUNT:
		_bumped = 6.0
		_sniffs = 1.7
		if state == State.SEARCH:
			_search_pause = 1.9
		_say(&"lodger_voice", -13.0)
		p.shake(maxf(p._shake, 0.5))
		Game.vibrate(60, 0.6)


func _home() -> void:
	about = REST
	_choose_den()
	_set_state(State.WANDER)
	waste = minf(waste, enough() * 0.5)
	_go(den)


func _lie_down() -> void:
	_set_state(State.DORMANT)
	velocity = Vector3.ZERO
	asked = 0.0
	if carried:
		carried = false
		waste = 0.0
		Sfx.play_at(&"clunk", laid(), -14.0, Sfx.rpitch(1.2), 2.0)


## Now it has your torch. Given, it goes quietly. Otherwise it is torn out of your hand, and you with it.
func _have(given: bool) -> void:
	var p := Game.player
	if has_it or p == null:
		return
	has_it = true
	carried = true
	burns = false
	waste = 0.0
	p.lose_torch()
	Sfx.play_at(&"lodger_hand", p.global_position + Vector3.UP * 1.2, -9.0 if given else 0.0, Sfx.rpitch(), 5.0)
	if not given:
		taken += 1
		_say(&"lodger_snarl", 0.0)
		var push := p.global_position - global_position
		push.y = 0.0
		p.velocity += (push.normalized() if push.length() > 0.05 else -global_basis.z) * 5.2
		p.shake(1.15)
		Game.vibrate(260, 1.0)
	else:
		Game.vibrate(60, 0.5)
	_light_lamp(true)
	_home()


## You took it back.
func _lose() -> void:
	if not has_it:
		return
	has_it = false
	carried = false
	if state == State.DORMANT:
		waste = enough() * 0.35
		_disturbed(0.4)
	_light_lamp(false)
	Game.player.get_torch()


## The other one that hunts here gives it room: it drops what it was after and is off.
func _keep_away(delta: float) -> void:
	_shy -= delta
	var other := Game.hunter
	if _shy > 0.0 or state == State.DORMANT or other == null or other == self:
		return
	_shy = 0.4
	if other.state in [State.DORMANT, State.STUNNED, State.CATCHING] or other.global_position.distance_to(global_position) > SHUNNED:
		return
	if Game.director != null:
		Game.director.breather = maxf(Game.director.breather, 14.0)
		Game.director._retreat = true
	other.give_up()
	other._idle_time = 0.05
	_shy = 9.0


## It does not reach for you. What is in its way it walks aside.
func _check_touch() -> void:
	pass


# ------------------------------------------------------------ heard and felt

func _say(clip: StringName, db: float) -> void:
	Sfx.play_at(clip, global_position + Vector3.UP * 1.4 - global_basis.z * 0.5, db, Sfx.rpitch(1.0, 0.03), 6.0)


## Its own feet and hands say when they come down (_landed), not the metres it has gone.
func _footsteps(_step: float, _speed: float) -> void:
	pass


func _landed(limb: int, at: Vector3, force: float) -> void:
	var hand := limb >= 2
	Sfx.play_at(&"lodger_hand" if hand else &"lodger_step", at + Vector3.UP * 0.05, lerpf(-14.0, 0.0, clampf(force, 0.0, 1.0)) - (3.0 if hand else 0.0), Sfx.rpitch(1.0, 0.05), 5.0)
	NoiseBus.emit_noise(at, 13.0 * force, &"lodger_step", self)
	Game.building.ceiling_dust(at)
	var p := Game.player
	if p != null:
		var near := 1.0 - p.global_position.distance_to(at) / 6.0
		if near > 0.0:
			p.shake(maxf(p._shake, 0.34 * near * force))
			if near > 0.45:
				Game.vibrate(14, 0.35 * near)


func _dripped(at: Vector3) -> void:
	Sfx.play_at(&"drip", at, -24.0, Sfx.rpitch(0.95), 1.6)


func _update_audio(delta: float) -> void:
	super(delta)
	_hum.volume_db = -80.0
	_nails.volume_db = -80.0
	_breath.pitch_scale = 1.0
	var loud := -9.0
	match state:
		State.DORMANT:
			loud = lerpf(-15.0, -7.0, clampf(waste / enough(), 0.0, 1.0))
		State.CATCHING, State.LISTEN:
			loud = -5.0
		State.SEARCH, State.HUNT:
			loud = -3.0
	_own_breath = move_toward(_own_breath, loud, delta * 14.0)
	_breath.volume_db = _own_breath + _occl.db

var _own_breath := -30.0


## Added to whatever the other one does to you, never taken from it.
func _update_tension(delta: float) -> void:
	if Game.player == null or state == State.DORMANT:
		return
	var near := clampf(1.0 - global_position.distance_to(Game.player.global_position) / 13.0, 0.0, 1.0)
	var most := near * (1.0 if state in [State.HUNT, State.CATCHING, State.SEARCH] else 0.75)
	if most > Game.tension:
		Game.tension = lerpf(Game.tension, most, clampf(delta * 5.0, 0.0, 1.0))


# ------------------------------------------------------------ its body

func _build_body() -> void:
	const DIR := "res://assets/models/own/lodger/"
	_big = (load("res://src/hunter/lodger_body.gd") as GDScript).new()
	add_child(_big)
	var maps := {}
	for part: String in ["colour", "folds", "orm", "mask", "pores"]:
		maps[part] = load(DIR + "lodger_%s.png" % part)
	_big.call(&"build", (load(DIR + "lodger.glb") as PackedScene).instantiate(), maps)
	_big.connect(&"landed", _landed)
	_big.connect(&"dripped", _dripped)
	_build_lamp()


func _animate(delta: float) -> void:
	var p := Game.player
	_sniffs -= delta
	_big.gaze = p.head_position() if p != null and (burns or _sniffs > 0.0) and state != State.DORMANT else Vector3.INF
	_big.wants[0] = _hold_lamp() if carried else null
	_big.wants[1] = _door_post()
	if state == State.CATCHING and p != null:
		_big.ask_up = lerpf(_big.ask_up, clampf(to_local(p.head_position()).y - 0.28, 0.55, 1.40), 1.0 - exp(-delta * 3.0))
	_big.animate(self, delta)
	_open_hand.open(state == State.CATCHING and not has_it and state_time > 0.5)
	_lying.open(has_it and not carried)
	_lying.global_position = laid()
	if state == State.CATCHING:
		_open_hand.global_position = _palm()
	_carry_lamp(delta)


func _palm() -> Vector3:
	return to_global((_big.joint("hdL") as Vector3) * 0.4 + (_big.joint("fgL") as Vector3) * 0.6)


## Through a doorway it takes hold of the post on its right and pulls the rest of itself after.
func _door_post() -> Variant:
	if state in [State.HUNT, State.SEARCH, State.DORMANT, State.CATCHING] or not _moving:
		return null
	var way := -global_basis.z
	for portal: RoomGraph.Portal in Game.graph.portals.values():
		if not portal.walkable or portal.id == &"stairs_upper" or absf(portal.pos.y - global_position.y - 1.0) > 0.7:
			continue
		var across := Vector3.RIGHT if absf(way.z) > absf(way.x) else Vector3.BACK
		across *= signf(across.dot(global_basis.x))
		var post := Vector3(portal.pos.x, global_position.y + 1.32, portal.pos.z) + across * 0.47
		var off := to_local(post)
		if absf(off.x) > 0.95 or off.z < -1.05 or off.z > 0.12:
			continue
		return {"at": post - way * 0.07, "reach": (way * 0.8 + Vector3.UP * 0.55 - across * 0.1).normalized(), "palm": (across + way * 0.25).normalized(), "curl": 0.55}
	return null


func _hold_lamp() -> Dictionary:
	return {"at": to_global(Vector3(-0.27, 1.02, -0.46)), "reach": global_basis * Vector3(0.55, -0.15, -0.8), "palm": global_basis * Vector3(0.6, 0.7, 0.35), "curl": 1.05}


func _build_lamp() -> void:
	_lamp = Node3D.new()
	_lamp.top_level = true
	_lamp.visible = false
	add_child(_lamp)
	var held := HeldTorch.MODEL.instantiate() as Node3D
	for mi: MeshInstance3D in held.find_children("*", "MeshInstance3D", true, false):
		if not String(mi.name) in ["Torch", "Lens"]:
			mi.visible = false
			continue
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.layers = Building.MOVING_LAYER
		if String(mi.name) == "Lens":
			_lamp_lens = StandardMaterial3D.new()
			_lamp_lens.emission_enabled = true
			_lamp_lens.emission = HeldTorch.WARM
			_lamp_lens.emission_energy_multiplier = 6.0
			mi.material_override = _lamp_lens
	_lamp.add_child(held)
	_lamp_light = SpotLight3D.new()
	_lamp.add_child(_lamp_light)
	# What the wet hand and the wall beside it give back.
	_lamp_back = OmniLight3D.new()
	_lamp_back.position = Vector3(0.0, 0.05, -0.22)
	_lamp_back.light_color = Color(1.0, 0.93, 0.84)
	_lamp_back.omni_range = 2.6
	_lamp_back.omni_attenuation = 1.3
	_lamp.add_child(_lamp_back)


func _light_lamp(on: bool) -> void:
	_lamp.visible = on
	if not on:
		return
	var his := Game.player._light
	for key: StringName in [&"light_color", &"light_projector", &"light_specular", &"spot_range", &"spot_attenuation", &"spot_angle", &"spot_angle_attenuation",
			&"light_cull_mask", &"shadow_bias", &"shadow_normal_bias", &"light_size"]:
		_lamp_light.set(key, his.get(key))
	_lamp_light.shadow_enabled = his.shadow_enabled


## Carried, the beam goes where the hand goes. Lying there it shines on its face.
func _carry_lamp(delta: float) -> void:
	if not has_it:
		return
	var lies := not carried
	var put := laid()
	var face: Vector3 = to_global((_big.joint("head") as Vector3) + (_big.facing("head", Vector3(0.0, 0.0, -0.12)) as Vector3)) if state == State.DORMANT else den + Vector3.UP * 0.35
	var at := Transform3D(Basis.looking_at(face - put), put)
	if not lies:
		var way := (_big.facing("hdL", Vector3(-0.235, -0.29, -0.92)) as Vector3)
		at = Transform3D(Basis.looking_at(global_basis * way, Vector3.UP if absf(way.y) < 0.98 else Vector3.RIGHT), _palm())
	_lamp.global_transform = at if _lamp.global_position.distance_to(at.origin) > 3.0 else _lamp.global_transform.interpolate_with(at, 1.0 - exp(-delta * (3.0 if lies else 22.0)))
	var full: float = Game.player.torch * RealLight.lamp()
	_lamp_light.light_energy = full * (0.10 if lies else 0.8)
	_lamp_back.light_energy = Night.pick(0.35, 0.5) * RealLight.lamp()


# ------------------------------------------------------------ kept between sessions

func to_save() -> Dictionary:
	var d := super()
	d.merge({"waste": waste, "asked": asked, "taken": taken, "has_it": has_it, "light_at": light_at, "carried": carried, "tired": tired, "dry": dry, "about": about,
		"den": den, "den_yaw": den_yaw, "like": [enough_at, forgets, patience, sleeps, strolls], "unrest": _unrest})
	return d


func from_save(d: Dictionary) -> void:
	super(d)
	if d.is_empty():
		return
	_new_here = false
	waste = maxf(0.0, SaveFile.field(d, "waste", 0.0))
	asked = SaveFile.field(d, "asked", 0.0)
	taken = maxi(0, SaveFile.field(d, "taken", 0))
	light_at = SaveFile.field(d, "light_at", light_at)
	has_it = SaveFile.field(d, "has_it", false)
	carried = has_it and SaveFile.field(d, "carried", false)
	tired = clampf(SaveFile.field(d, "tired", tired), 0.0, 1.0)
	dry = clampf(SaveFile.field(d, "dry", dry), 0.0, 1.0)
	about = clampi(SaveFile.field(d, "about", REST), REST, LIGHT)
	den = SaveFile.field(d, "den", den)
	den_yaw = SaveFile.field(d, "den_yaw", den_yaw)
	_unrest = SaveFile.field(d, "unrest", {})
	var like: Array = SaveFile.field(d, "like", [])
	if like.size() == 5 and like.all(func(v: Variant) -> bool: return v is float and is_finite(v)):
		enough_at = like[0]
		forgets = like[1]
		patience = like[2]
		sleeps = like[3]
		strolls = like[4]
	_yaw = rotation.y
	if has_it:
		Game.player.lose_torch()
		_light_lamp(true)
	if state == State.WANDER:      # it was on its way, and goes on
		_go(_dest)
	elif carried and state != State.DORMANT:
		_next()
	elif state == State.CATCHING:
		_come()
