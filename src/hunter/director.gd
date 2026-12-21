class_name Director
extends Node
## A light hand on the pacing. It never tells the hunter where the player is.
## All it does is choose which ROOM the hunter drifts to next when it has nothing
## to chase, wake it for the opening, and hold it back for a while after a scare
## so tension comes in waves instead of a flat line.

const WAKE_AFTER := 26.0        # seconds inside before it stirs, if nothing woke it sooner
const BREATHER := 24.0          # seconds it is steered away after losing you
const PRESSURE_AFTER := 38.0    # seconds of calm before it drifts toward your side of the building

var breather := 0.0
var calm := 0.0
var menace := 0.0               # 0..1 how hard the last half minute has been
var woke_staged := false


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
	menace = clampf(menace + (delta / 12.0 if hot else -delta / 30.0), 0.0, 1.0)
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


func _point_in(room_id: StringName, hunter: Hunter) -> Vector3:
	var room: RoomGraph.Room = Game.graph.rooms[room_id]
	var pts := room.wander_points
	var best := pts[Game.rng.randi() % pts.size()]
	# Avoid picking the point it is already standing on.
	if best.distance_to(hunter.global_position) < 1.0 and pts.size() > 1:
		best = pts[(pts.find(best) + 1) % pts.size()]
	return best
