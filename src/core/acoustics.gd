class_name Acoustics
extends RefCounted
## What a building does to sound, as numbers: how each room rings, and how much
## of a sound survives the walls between it and the listener. Sfx applies them.

# ------------------------------------------------------------ walls

const CLEAR_HZ := 20500.0
const WALLED_HZ := 420.0     ## all that is left of a sound with a wall in the way
const WALL_CUT_DB := -20.0   ## cut above the corner, fully walled off (Godot's shelf doubles it: -40 heard)
const FULL_LOSS := 30.0      ## the graph's loss that counts as a whole wall (RoomGraph.WALL_LOSS)
const THROUGH := 0.85        ## least muffling of anything that came through brick or slab
const LEVEL_PER_LOSS := 0.5  ## dB per point of loss; the shelf takes the rest


## How a sound at `from` reaches an ear at `to`:
##   k     0 = same room or open air between, 1 = walled off
##   db    level drop caused by the structure (distance is the player's job)
##   loss  everything lost on the way, distance included
static func path(graph: RoomGraph, from: Vector3, to: Vector3) -> Dictionary:
	var s := graph.sound_loss(from, to)
	var structural: float = s.structural
	var k := clampf(structural / FULL_LOSS, 0.0, 1.0)
	# Round an open door a sound keeps its edge. Through a slab only its weight arrives.
	if structural > 0.0 and (s.via as Vector3).is_equal_approx(from):
		k = maxf(k, THROUGH)
	return {"k": k, "db": -structural * LEVEL_PER_LOSS, "loss": float(s.loss)}


## Corner frequency for a muffling of `k`, evenly spaced to the ear.
static func cutoff_hz(k: float) -> float:
	return CLEAR_HZ * pow(WALLED_HZ / CLEAR_HZ, clampf(k, 0.0, 1.0))


## Every 3D voice already runs a high shelf, so walls cost a phone nothing extra.
## But the engine scales that shelf by how much distance has turned the sound
## down (not at all at arm's length); this undoes it, so a wall is a wall.
## `gain` is the voice's linear gain before panning (see voice_gain).
static func shelf_db(k: float, gain: float) -> float:
	return WALL_CUT_DB * clampf(k, 0.0, 1.0) / maxf(1.0 - minf(gain, 1.0), 0.1)


## The gain AudioStreamPlayer3D works out for itself (inverse distance).
static func voice_gain(volume_db: float, dist: float, unit_size: float, max_db: float, max_distance: float) -> float:
	var db := minf(linear_to_db(unit_size / maxf(dist, 0.001)) + volume_db, max_db)
	return db_to_linear(db) * maxf(0.0, 1.0 - dist / max_distance)


# ------------------------------------------------------------ rooms

## How each room answers: size and damping of the tail, send level (wet), and
## flutter, the slap between two close hard walls.
const SPACES := {
	&"outside": {"size": 0.3, "damp": 0.9, "wet": 0.015, "flutter": 0.0},
	&"lobby": {"size": 0.86, "damp": 0.3, "wet": 0.34, "flutter": 0.0},
	&"corridor": {"size": 0.52, "damp": 0.35, "wet": 0.22, "flutter": 0.42},
	&"exam": {"size": 0.4, "damp": 0.5, "wet": 0.13, "flutter": 0.1},
	&"kitchen": {"size": 0.5, "damp": 0.25, "wet": 0.19, "flutter": 0.18},
	&"store": {"size": 0.12, "damp": 0.95, "wet": 0.03, "flutter": 0.0},
	&"stairs": {"size": 0.76, "damp": 0.22, "wet": 0.31, "flutter": 0.25},
	&"upper_hall": {"size": 0.68, "damp": 0.4, "wet": 0.23, "flutter": 0.15},
	&"ward": {"size": 0.46, "damp": 0.65, "wet": 0.12, "flutter": 0.0},
}


## A room nobody has tuned yet still gets a tail that fits its volume.
static func space(graph: RoomGraph, room: StringName) -> Dictionary:
	if SPACES.has(room):
		return SPACES[room]
	var volume := 0.0
	if graph != null and graph.rooms.has(room):
		for box: AABB in (graph.rooms[room] as RoomGraph.Room).boxes:
			volume += box.get_volume()
	# 15 cubic metres is a cupboard, 500 a hall.
	var t := clampf(log(maxf(volume, 1.0) / 15.0) / log(500.0 / 15.0), 0.0, 1.0)
	return {"size": lerpf(0.2, 0.86, t), "damp": lerpf(0.7, 0.35, t), "wet": lerpf(0.06, 0.32, t), "flutter": 0.1}
