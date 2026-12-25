class_name Director
extends Node
## A light hand on the pacing. It never tells the hunter where the player is.
## All it does is choose which ROOM the hunter drifts to next when it has nothing
## to chase, wake it for the opening, and hold it back for a while after a scare
## so tension comes in waves instead of a flat line.

const WAKE_AFTER := 26.0        # seconds inside before it stirs, if nothing woke it sooner
const BREATHER := 24.0          # seconds it is steered away after losing you
const PRESSURE_AFTER := 38.0    # seconds of calm before it drifts toward your side of the building
const QUIET := 4.0              # seconds without a real sound from you before it may lose the thread
const LONGEST := 75.0           # seconds of being hunted in one go, at the very most
const REST := 35.0              # and how long it then stays away

var breather := 0.0
var calm := 0.0
var menace := 0.0               # 0..1 how hard the last half minute has been
var woke_staged := false
var pressed := 0.0              # seconds this hunt has lasted
var _retreat := false           # its next walk is to the far end of the building
var _heard_you := -100.0        # when you last made a sound worth hearing


func _ready() -> void:
	NoiseBus.noise_emitted.connect(func(ev: Dictionary) -> void:
		if ev.by_player and ev.loudness > 15.0:
			_heard_you = Game.now())


func _physics_process(delta: float) -> void:
	if not Game.playing() or Game.player == null or Game.hunter == null:
		return
	var h := Game.hunter
	var inside := Game.graph.is_inside(Game.player.global_position)
	if inside:
		Game.time_inside += delta
	if h.state == Hunter.State.DORMANT:
		if inside and Game.time_inside >= WAKE_AFTER:
			woke_staged = true
			h.wake(true)
		return
	var hot := h.state == Hunter.State.HUNT or h.state == Hunter.State.SEARCH or h.state == Hunter.State.INVESTIGATE
	# Knowing it is in the next room wears on you too, even when it is not after you.
	var apart := h.global_position - Game.player.global_position
	var close := inside and absf(apart.y) < 1.5 and Vector2(apart.x, apart.z).length() < 6.0
	menace = clampf(menace + (delta / 12.0 if hot else (delta / 25.0 if close else -delta / 30.0)), 0.0, 1.0)
	pressed = pressed + delta if hot else 0.0
	if hot and apart.length() > 3.0 and Game.now() - _heard_you > QUIET:
		# Fear that never lets up turns into routine: at its height, it lets go.
		if (h.state == Hunter.State.SEARCH and h.state_time > 6.0 and menace >= 1.0) or pressed > LONGEST:
			h.give_up()
			breather = REST
			calm = 0.0
			_retreat = true
			return
	breather = maxf(0.0, breather - delta)
	if hot or not inside:
		calm = 0.0
	else:
		calm += delta


func on_search_ended() -> void:
	breather = BREATHER * (0.6 + menace)
	calm = 0.0


func on_caught() -> void:
	breather = BREATHER * 1.5
	calm = 0.0
	menace = 0.0


## Where the hunter should wander next. Region only: a point in a room, never
## the player's own room and never their position.
func pick_wander_point(hunter: Hunter) -> Vector3:
	var g := Game.graph
	var here := g.room_at(hunter.global_position)
	var player_room: StringName = g.room_at(Game.player.global_position) if Game.player != null else g.outside_id
	# Opening beat: it is heard pacing overhead before it ever comes down.
	if Game.now() < hunter.staged_until:
		return _point_in(&"upper_hall" if here == &"ward" else &"ward", hunter)
	var candidates: Array[StringName] = []
	for id: StringName in g.rooms:
		var room: RoomGraph.Room = g.rooms[id]
		if id == g.outside_id or not room.wanderable or room.wander_points.is_empty():
			continue
		if id == player_room:
			continue
		candidates.append(id)
	if candidates.is_empty():
		return hunter.global_position
	if _retreat:
		_retreat = false
		var from := Game.player.global_position
		candidates.sort_custom(func(x: StringName, y: StringName) -> bool: return _far(x, from) > _far(y, from))
		return _point_in(candidates[0], hunter)
	var near := g.neighbors(player_room, false)
	var weights: Array[float] = []
	var total := 0.0
	for id in candidates:
		var w := 1.0 + float(hunter.suspicion.get(id, 0.0)) * 0.6
		if id == &"ward":
			w += 0.8 * hunter.genes.territorial
		if id == here:
			w *= 0.25
		if breather > 0.0:
			# Give them room to breathe: keep to the far side of the building.
			if near.has(id):
				w *= 0.08
		elif calm > PRESSURE_AFTER and near.has(id):
			w *= 6.0
		weights.append(w)
		total += w
	var roll := Game.rng.randf() * total
	var choice := candidates[candidates.size() - 1]
	for i in candidates.size():
		roll -= weights[i]
		if roll <= 0.0:
			choice = candidates[i]
			break
	if calm > PRESSURE_AFTER and near.has(choice):
		calm = PRESSURE_AFTER * 0.4
	return _point_in(choice, hunter)


func _far(room_id: StringName, from: Vector3) -> float:
	var p: Vector3 = (Game.graph.rooms[room_id] as RoomGraph.Room).wander_points[0]
	return Vector3(p.x - from.x, (p.y - from.y) * 3.0, p.z - from.z).length()


func _point_in(room_id: StringName, hunter: Hunter) -> Vector3:
	var room: RoomGraph.Room = Game.graph.rooms[room_id]
	var pts := room.wander_points
	var best := pts[Game.rng.randi() % pts.size()]
	# Avoid picking the point it is already standing on.
	if best.distance_to(hunter.global_position) < 1.0 and pts.size() > 1:
		best = pts[(pts.find(best) + 1) % pts.size()]
	return best


# ------------------------------------------------------------ kept between sessions (src/core/save_game.gd)

func to_save() -> Dictionary:
	return {
		"breather": breather, "calm": calm, "menace": menace, "woke_staged": woke_staged, "pressed": pressed,
		"retreat": _retreat, "heard_you": _heard_you,
	}


func from_save(d: Dictionary) -> void:
	breather = SaveFile.field(d, "breather", 0.0)
	calm = SaveFile.field(d, "calm", 0.0)
	menace = SaveFile.field(d, "menace", 0.0)
	woke_staged = SaveFile.field(d, "woke_staged", false)
	pressed = SaveFile.field(d, "pressed", 0.0)
	_retreat = SaveFile.field(d, "retreat", false)
	_heard_you = SaveFile.field(d, "heard_you", -100.0)
