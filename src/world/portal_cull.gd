class_name PortalCull
extends Node
## The engine draws everything that lies in the camera's view, walls or no walls. This walks from the
## eye through the openings of the building (doorways, the balcony, the stairwell, the hole in the
## floor), room by room, and hides whatever no straight line from the eye can reach.
##
## Every opening seen through another narrows the view: what is left is a sheaf of planes through the
## eye, and a room is drawn only where its things touch one of the sheaves that reach it. The torch is
## held an arm from the eye and needs the same openings for its shadows, so they are taken a little wide.
##
## Nodes keep their own `visible`: the renderer is told directly, so zones and distances work as before.
##
## When everything has to be looked at again (a door leaves its frame, a room is shown, something new appears, you walk
## through a doorway), a thing is passed over only if the answer cannot have changed since it was last asked: its rooms
## are still out of sight, or you still stand in them, or neither it nor the eye has moved. tests/test_cull.gd holds
## what comes out against the plain way, thing by thing and frame by frame.

const Strays := preload("res://src/world/strays.gd")
const LEEWAY := 0.20            # metres added round every opening: a torch held off to the side, a leaf that sways, an eye on the move
const THRESHOLD := 0.45         # this near to an opening the eye is in both rooms
const STEEP := 0.45             # this near to the wall of an opening, all that shows through it is looked at on every step
const STILL := 0.012            # the eye has not moved
const JUMP := 0.30              # further than this in one frame: look at everything at once
const DEEPEST := 5              # openings one behind the other
## What decides how a thing is drawn: that it is in sight and nothing else; from the lobby also how; how, and from where;
## something that has to be worked out each time.
enum {SIGHT, LOBBY, WAY, ALWAYS}

## How coarse a thing may be. The importer writes down how far each simpler version of a mesh strays
## and is wrong by anything from five to a thousand times, so the engine keeps full detail far too long.
## strays.gd knows what tools/stray measured: how far the surface moves, how far its normals turn (tile
## joints, dents) and how far the paint in its corners is off (dirt, bare brick, water).
## From here on, metres: [mm it may stray per metre from the eye (1.25 is a pixel of a picture 1600 wide), degrees, paint].
const LEAVE := [[0.4, 4.6, 3.6, 0.075], [1.3, 3.8, 4.2, 0.078], [4.0, 5.0, 5.5, 0.095], [6.5, 6.0, 9.0, 0.14], [10.0, 6.0, 18.0, 0.26]]
const RIM := 12.0               # mm per metre an open edge may draw back, at its worst place: next to another piece that is a gap
const HOLES := 45.0             # mm: whole pieces are missing from a version that strays further, however far off it is
## The plain versions made by tools/stray/plain.py, each checked against what may be seen from: metres.
const PLAIN_A := 3.4
const PLAIN_B := 6.4
const FLOORS := 1.5             # and so many times that for a floor: its water lies by the millimetre
const FURNITURE := 4.0
const WORTH := 300              # triangles: for less than this the far version is not worth its looks
const HALFWAY := 0.6            # and for the near copy of a pair, which a much cruder one takes over from soon after
const CHIPS := 7.0              # metres: past this chips and crumbs are a pixel or two
## The same for other things by the start of their name: hinges and levers, the lips of soil along the walls, thin stems.
const UPTO := {"Iron": 5.0, "Lever": 5.0, "soil": 6.5, "Drift_": 4.0, "phone": 7.0, "stems_far": 9.0}
const CRUMBS := ["twigs", "small", "grit", "stones", "flakes", "chips"]      # what such a mesh loses is a chip here and there
## A few pixels thick from two steps off: which way the side of a stem faces no longer shows.
const THREADS := ["stem", "twig", "root", "s1_", "s2_", "s6_", "n6_", "n10_", "bars", "Ivy_"]
const BEYOND := 1.6             # and so many times that for what only shows through an opening
## For swarms of small plants: [metres from the eye, share of the engine's own caution].
const CURVE := [[1.0, 1.0], [2.0, 0.5], [3.0, 0.25], [5.0, 0.12]]
const FEWER := 0.38              # of a swarm of leaves that only shows through an opening, so many are enough
const TINY := 0.0065            # its size over its distance: less is under five pixels, and is not drawn
const SHADOW_REACH := 6.5      # metres: further off the torch is too faint for a shadow to show
const LOOSE_REACH := 4.0        # and for the small shadows: loose things, pickups, litter, leaves
const SHADOW_SIZE := 0.12       # size over distance: what moves and looks smaller than this throws none

## The air of every room, inside its walls. A few rooms are cut in two where a wall runs through them.
const CELLS := {
	&"lobby": [AABB(Vector3(0.1, -0.5, 8.1), Vector3(8.8, 6.8, 5.8))],
	&"corridor": [AABB(Vector3(0.1, -0.5, 4.7), Vector3(15.8, 3.52, 3.2))],
	&"exam": [AABB(Vector3(0.1, -0.5, -0.8), Vector3(5.8, 3.52, 5.3))],
	&"stairs": [AABB(Vector3(6.1, -0.5, -0.8), Vector3(1.8, 3.52, 5.3)), AABB(Vector3(6.1, 3.14, 0.25), Vector3(1.9, 3.2, 4.25))],
	&"nook": [AABB(Vector3(8.1, -0.5, -0.8), Vector3(1.8, 3.52, 5.3))],
	&"store": [AABB(Vector3(10.1, -0.5, -0.8), Vector3(5.8, 3.52, 5.3))],
	&"kitchen": [AABB(Vector3(9.1, -0.5, 8.1), Vector3(4.25, 3.52, 5.8))],
	&"pantry": [AABB(Vector3(13.45, -0.5, 8.1), Vector3(2.45, 3.52, 5.8))],
	&"upper_hall": [AABB(Vector3(0.1, 3.14, 4.7), Vector3(10.0, 3.2, 3.2))],
	&"walkway": [AABB(Vector3(8.0, 3.14, 0.25), Vector3(1.9, 3.2, 4.35)), AABB(Vector3(6.1, 3.14, -0.8), Vector3(3.8, 3.2, 1.05))],
	&"ward": [AABB(Vector3(0.1, 3.14, -0.8), Vector3(5.8, 3.2, 5.3))],
	&"flat_hall": [AABB(Vector3(10.3, 3.14, 4.7), Vector3(5.6, 3.2, 3.2))],
	&"flat_living": [AABB(Vector3(9.1, 3.14, 8.1), Vector3(6.8, 3.2, 5.8))],
	&"flat_bed": [AABB(Vector3(10.1, 3.14, -0.8), Vector3(5.8, 3.2, 5.3))],
	&"wing": [AABB(Vector3(15.95, -0.5, 4.5), Vector3(3.3, 3.9, 3.6))],      # what has fallen in beyond the corridor's far doorway
	&"outside": [AABB(Vector3(-60.0, -3.0, 14.1), Vector3(140.0, 40.0, 90.0))],
}
## What lies in no room's air (inside a wall, on the roof) goes with its zone's.
const ZONE_CELLS := {&"stairs": [&"stairs", &"nook"], &"kitchen": [&"kitchen", &"pantry"], &"upper": [&"upper_hall", &"walkway"], &"entry": [&"lobby", &"outside"], &"far_window": [&"corridor"]}
## [room on the lower side, room on the higher side, one corner, the other corner, door that can shut it].
## The corners differ along two axes; the third is the wall's.
const GAPS := [
	[&"lobby", &"outside", Vector3(3.95, 0.0, 14.0), Vector3(5.05, 2.1, 14.0), &"entry"],
	[&"corridor", &"lobby", Vector3(3.5, 0.0, 8.0), Vector3(4.6, 2.1, 8.0), &""],
	[&"exam", &"corridor", Vector3(3.5, 0.0, 4.6), Vector3(4.6, 2.1, 4.6), &""],
	[&"stairs", &"corridor", Vector3(6.6, 0.0, 4.6), Vector3(7.7, 2.1, 4.6), &""],
	[&"nook", &"corridor", Vector3(8.5, 0.0, 4.6), Vector3(9.6, 2.1, 4.6), &""],
	[&"store", &"corridor", Vector3(12.5, 0.0, 4.6), Vector3(13.6, 2.1, 4.6), &"store"],
	[&"corridor", &"kitchen", Vector3(11.0, 0.0, 8.0), Vector3(12.1, 2.1, 8.0), &"kitchen"],
	[&"kitchen", &"pantry", Vector3(13.4, 0.0, 12.3), Vector3(13.4, 2.1, 13.4), &""],
	[&"corridor", &"wing", Vector3(15.70, 0.0, 5.45), Vector3(15.70, 2.50, 7.3), &""],
	[&"stairs", &"nook", Vector3(8.0, 0.0, -0.8), Vector3(8.0, 3.1, 0.25), &""],
	[&"stairs", &"walkway", Vector3(8.0, 4.2, 0.25), Vector3(8.0, 6.2, 4.5), &""],
	[&"walkway", &"stairs", Vector3(6.1, 3.2, 0.25), Vector3(8.0, 6.2, 0.25), &""],
	[&"stairs", &"upper_hall", Vector3(6.0, 3.2, 4.6), Vector3(8.0, 6.2, 4.6), &""],
	[&"walkway", &"upper_hall", Vector3(8.0, 3.2, 4.6), Vector3(10.0, 6.2, 4.6), &""],
	[&"corridor", &"upper_hall", Vector3(7.2, 3.1, 5.8), Vector3(8.5, 3.1, 6.8), &""],
	[&"ward", &"upper_hall", Vector3(2.4, 3.2, 4.6), Vector3(3.6, 5.3, 4.6), &""],
	[&"upper_hall", &"lobby", Vector3(0.1, 3.2, 8.0), Vector3(8.9, 6.2, 8.0), &""],
	[&"upper_hall", &"flat_hall", Vector3(10.2, 3.2, 6.2), Vector3(10.2, 5.3, 7.3), &"flat_front"],
	[&"flat_hall", &"flat_living", Vector3(11.0, 3.2, 8.0), Vector3(12.1, 5.5, 8.0), &"flat_living"],
	[&"flat_bed", &"flat_hall", Vector3(11.5, 3.2, 4.6), Vector3(12.6, 5.3, 4.6), &"flat_bed"],
]


## One opening, ready for use.
class Gap extends RefCounted:
	var to: int                 # the cell it leads to
	var axis: int               # the wall's own axis,
	var at: float               # where it stands on it,
	var ahead: float            # and which way along it the opening is gone through
	var corners: PackedVector3Array
	var box: AABB
	var door: StringName


## One thing that can be drawn.
class Thing extends RefCounted:
	var g: GeometryInstance3D
	var box: AABB
	var cells: PackedInt32Array
	var home: PackedInt32Array      # its zone's cells, for when it lies in no room's air
	var moves := false
	var off := false                # held back right now
	var chosen := false             # held back though it is in sight: too small, too far, or lying flat above you
	var unseen := false             # held back, or its twin stands in for it
	var tris := 0                   # triangles of the level it is drawn at
	var levels: Array = []          # of its heaviest surface: [what the importer says it strays in m, what it does in mm]
	var full := 0                   # its triangles, all of them
	var parts: Array[AABB] = []     # where the bits of it are, if it is the trim of a whole room in one mesh
	var whole: ArrayMesh            # the twin's mesh with all its surfaces
	var far: ArrayMesh              # B of a door without its hinges: one draw instead of two
	var slack := 1.0                # and how much more its shape may: the ragged rim of the hole
	var ease := 1.0                 # how much more its paint and dents may be off: pipes under a dark ceiling
	var rest := 0                   # triangles of its other surfaces, which seldom get lighter with it
	var patience := 1.0             # how much sooner or later than others it may be plain
	var cut := 0.0                  # its own levels are for further off than this: it was made by hand for a distance already
	var crumbs := false             # a scatter of chips
	var thread := false             # nothing but stems, twigs or roots
	var twin: MeshInstance3D        # its plain version (tools/stray/plain.py), shown instead of it from further off
	var rows: Array = []            # what A and B, the two in there, cost in looks: [mm, degrees, paint, triangles]
	var plain := 0                  # 0 itself, 1 A, 2 B
	var girth := 1.0                # how many times its size it is drawn
	var bias := 1.0                 # its own say in how coarse it may be,
	var now := 1.0                  # and what the renderer was last told
	var size := 0.0                 # its longest side; 0 for a swarm, whose parts are smaller than its box
	var dark := false               # only a shadow
	var upto := 0.0                 # not drawn from further than this
	var litter := false             # chips and moss on that floor
	var board := false              # the floor upstairs itself
	var lies := false               # boards, moss, crumbs: flat on the upper floor
	var swarm := RID()              # its multimesh, if it is many small things,
	var many := 0                   # how many,
	var thin := false               # and are some of them left out now?
	var drawer: Draggable           # what it lies in: nothing to see while that is shut
	var foot := false               # the skirting upstairs: from below it is behind the edge of the floor
	var sheets := false             # plaster hanging in sheets
	var spared := false             # a small thing in a small room: as it always was while you are in there
	var lintel := false             # a ceiling that is only ever seen under the head of its doorway
	var needless := false
	var shell := false              # a piece of a wall or a ceiling
	var throws := false             # it moves, and throws a shadow of its own
	var thrown := true              # does it now
	# What is known since it was last judged. -1: nothing, ask again.
	var told := -1                  # what sees() said: 0 out of sight, 1 through an opening, 2 you are in its room
	var stamp := -1                 # after which look round that was
	var shows := -1                 # the same, once its own zone and its parts have had their say
	var mood := -1                  # where the eye was in general (`_mood`)
	var steady := false             # from everywhere in its room it is seen the same way
	var care := ALWAYS              # what else has a say in whether and how it is drawn (_care_of)
	var stood := Transform3D()      # where it was then, if it moves
	var id := 0
	var place := 0                  # its turn among all things
	var key: PackedInt32Array       # the group it is in. One that moves may have left those rooms since


## Things that stand in the same rooms. A room out of sight costs nothing, one you are in only needs a
## look now and then, for its distances; only what shows through an opening has to be followed closely.
class Group extends RefCounted:
	var cells: PackedInt32Array
	var things: Array[Thing] = []
	var state := -1
	var index := 0
	var due := 0.0                  # how many are waiting for a look
	var owed := 0                   # and how many still have to be looked at from where you stopped
	var movers: Array[Thing] = []   # those of them that can move,
	var fickle: Array[Thing] = []   # those that stay put but take more than being in sight,
	var fixed := 0                  # how many stay put in all,
	var box: AABB                   # and the room these take up together
	var told := -1                  # 0: every one of them is known to be out of sight, 2: in sight, -1: they differ
	var stamp := -1                 # after which look round they were all judged

	func add(t: Thing) -> void:
		var at := things.size()
		while at > 0 and things[at - 1].place > t.place:
			at -= 1
		things.insert(at, t)
		t.key = cells
		told = -1
		stamp = -1
		if t.moves:
			movers.append(t)
			return
		box = box.merge(t.box) if fixed > 0 else t.box
		fixed += 1
		if t.care != SIGHT or not t.parts.is_empty():
			fickle.append(t)

	func drop(t: Thing) -> void:
		things.erase(t)
		movers.erase(t)
		fickle.erase(t)
		if not t.moves:
			fixed -= 1              # `box` stays as wide as it was: that only costs a few questions


var b: Building
var hidden := 0                 # how many it is holding back (the tests read this)
var enabled := true

var _names: Array = CELLS.keys()
var _gaps: Array = []           # cell -> Array[Gap]
var _state := PackedByteArray() # cell -> 0 out of sight, 1 seen through `_sheaves`, 2 all of it
var _sheaves: Array = []        # cell -> Array of sheaves, each an Array[Plane] whose far sides are out of sight
var _beyond: Array = []         # cell -> how far off the opening of each of those sheaves is, metres
var _trails: Array = []         # cell -> which rooms each of those looks goes through, as bits,
var _fresh := PackedByteArray() # cell -> 1 if one of them is new since the last look
var _through := 0.0             # and of the nearest one that showed what sees() was last asked about
var _things: Array[Thing] = []
var _movers: Array[Thing] = []
var _known := {}                # instance id -> its Thing, or null for what is left alone
var _new: Array[GeometryInstance3D] = []
var _gone := {}                 # has left the tree: for good, or to come back under another parent
var _strayed := {}              # what has moved out of the rooms of its group
var _placed := 0
var _looks := 0                 # how often we have looked round
var _owing := false             # does any group still have to be looked at from where you stopped?
var _shown := {}                # zone -> was its holder visible
var _from := Vector3.INF
var _doors := 0
var _groups := {}               # cells -> Group
var _near := THRESHOLD
var _beat := 0
var _strays := {}
var light := Edition.light()    # the phone's edition: only then is anything left out or made plainer
var _in_lobby := false
var _below := false             # the eye is in the lobby or the yard, under the balcony's edge
var _mood := 0                  # both, and whether it is upstairs, as one number
var _finest := 0.004            # metres of the importer's own figure the engine lets pass, per metre


## `leeway`: the tests ask what can be seen to the centimetre.
func _init(building: Building, leeway := LEEWAY) -> void:
	name = "PortalCull"
	b = building
	process_priority = 100      # after everything that moves the eye
	_near = THRESHOLD if leeway > 0.0 else 0.0
	enabled = not OS.get_cmdline_user_args().has("--no-cull")
	for i in _names.size():
		_gaps.append([])
		_sheaves.append([])
		_beyond.append([])
	_state.resize(_names.size())
	_fresh.resize(_names.size())
	for row: Array in GAPS:
		for way in 2:
			var gap := Gap.new()
			var lo: Vector3 = row[2]
			var hi: Vector3 = row[3]
			gap.axis = (hi - lo).min_axis_index()
			gap.at = lo[gap.axis]
			gap.ahead = 1.0 if way == 0 else -1.0
			gap.to = _names.find(row[1 - way])
			gap.door = row[4]
			var wide := Vector3.ONE * leeway
			wide[gap.axis] = 0.0
			lo -= wide
			hi += wide
			gap.box = AABB(lo, hi - lo)
			var u := (gap.axis + 1) % 3
			var v := (gap.axis + 2) % 3
			for c: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]:
				var p := lo
				p[u] = lerpf(lo[u], hi[u], c.x)
				p[v] = lerpf(lo[v], hi[v], c.y)
				gap.corners.append(p)
			(_gaps[_names.find(row[way])] as Array).append(gap)


func _ready() -> void:
	_strays = Strays.table() if light else {}
	for n in b.find_children("*", "GeometryInstance3D", true, false):
		_new.append(n as GeometryInstance3D)
	get_tree().node_added.connect(func(n: Node) -> void:
		if n is GeometryInstance3D and b.is_ancestor_of(n):
			_new.append(n as GeometryInstance3D))
	get_tree().node_removed.connect(_left)


func _exit_tree() -> void:
	get_tree().node_removed.disconnect(_left)
	_show_all()


func _process(_delta: float) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	# While the reflections are being taken every room has to be there.
	if not enabled or b._open_frames > 0:
		if hidden > 0:
			_show_all()
		return
	var wide := Vector2(get_viewport().get_texture().get_size())
	if wide.x > 0.0 and wide.y > 0.0:
		_finest = get_viewport().mesh_lod_threshold / wide.x * 2.0 * tan(deg_to_rad(cam.fov) * 0.5) * wide.x / wide.y
	step(cam.global_position)


## One look round from here.
func step(eye: Vector3) -> void:
	var anew := _take_in()
	var doors := 0
	for i in GAPS.size():
		if GAPS[i][4] != &"" and _is_open(GAPS[i][4]):
			doors |= 1 << i
	var all := doors != _doors or eye.distance_to(_from) > JUMP
	for zone: StringName in b._zones:
		# Showing a zone again resets what the renderer knew of its things.
		var on := (b._zones[zone] as Node3D).visible
		if on != _shown.get(zone, not on):
			_shown[zone] = on
			all = all or on
	var moved := eye.distance_to(_from)
	if not all and moved <= STILL:
		moved = 0.0
	_fresh.fill(0)
	if all or moved > 0.0:
		_from = eye
		_doors = doors
		look(eye)
	# With the eye at rest and nothing owed there is nothing in here to do.
	if all or anew or moved > 0.0 or _owing:
		_owing = false
		for group: Group in _groups.values():
			if anew:
				group.index = 0
				group.due = 0.0
				group.owed = 0
			var state := 0
			var fresh := false
			for c in group.cells:
				state = maxi(state, _state[c])
				fresh = fresh or _fresh[c] == 1
			# A new way of seeing in, such as up the stairwell once you stand under it, shows things all at once.
			var whole := all or anew or fresh or state != group.state
			if whole:
				group.due = 0.0
			elif moved > 0.0 and state > 0:
				# Nothing that shows through an opening may be older than the leeway.
				group.due = minf(group.due + group.things.size() * moved / (LEEWAY * 0.9 if state == 1 else 0.45), group.things.size())
			elif moved == 0.0 and state > 0 and group.owed > 0:
				group.due = mini(group.owed, ceili(group.things.size() * 0.15))
				group.owed -= int(group.due)
			if moved > 0.0:
				group.owed = group.things.size()
			_owing = _owing or (state > 0 and group.owed > 0)
			group.state = state
			if whole:
				_judge_all(group, state)
			elif group.due >= 1.0:
				if state != group.told:
					group.told = -1
				elif group.movers.is_empty() and group.fickle.is_empty():
					group.index = (group.index + floori(group.due)) % group.things.size()      # all known
					group.due -= floorf(group.due)
					continue
				for i in floori(group.due):
					group.index = (group.index + 1) % group.things.size()
					var t := group.things[group.index]
					if t.moves:
						_judge_mover(t)
					else:
						_ask(t, state)
				group.due -= floorf(group.due)
	# What can move is looked at even when you stand still. (With `all` every group has just seen to its own.)
	if not all:
		for i in range(_beat, _movers.size(), 4):
			_judge_mover(_movers[i])
	_beat = (_beat + 1) % 4
	_follow_hunter()


## Everything in a group, less what cannot have changed.
func _judge_all(group: Group, state: int) -> void:
	for t in group.movers:
		_judge_mover(t)
	if group.stamp == _looks:
		return
	if state == 1 and _clear(group):
		state = 0
	if state == 1:
		for t in group.things:
			if t.stamp != _looks and not t.moves:
				_judge(t)
	elif state != group.told:
		for t in group.things:
			if not t.moves:
				_ask(t, state)
	elif state == 2:
		for t in group.fickle:
			_ask(t, 2)
	group.told = state if state != 1 else -1
	group.stamp = -1 if light else _looks


## Does all of a group that stays put lie outside of every sheaf that reaches its rooms? You are in none of them.
func _clear(group: Group) -> bool:
	for c in group.cells:
		if _state[c] != 1:
			continue
		for sheaf: Array in _sheaves[c]:
			var out := false
			for p: Plane in sheaf:
				if p.distance_to(group.box.get_support(-p.normal)) > 0.001:      # clear of any rounding
					out = true
					break
			if not out:
				return false
	return true


## Judge one that stays put, unless the answer is known. `state` is that of its group.
func _ask(t: Thing, state: int) -> void:
	if t.stamp == _looks:
		return
	if state == 0:
		if t.told == 0:
			return
	elif state == 2 and t.told > 0:
		if (t.told == 2 and t.steady) or (t.parts.is_empty() and (t.care == SIGHT or (t.care == LOBBY and not _in_lobby and t.mood & 1 == 0))):
			return
	_judge(t)


## The same for one that can move, by itself and by the rooms it is in now.
func _judge_mover(t: Thing) -> void:
	if not is_instance_valid(t.g) or not t.g.is_inside_tree():
		return
	var stands := t.g.global_transform
	if stands != t.stood:
		t.stood = stands
		var now := _box(t.g)
		if now != t.box:
			t.box = now
			t.cells = _cells_of(now, t.home)
			t.steady = _is_steady(t)
			t.stamp = -1
			if t.cells != t.key:
				_strayed[t] = true
	elif t.drawer == null:
		if t.stamp == _looks:
			return
		if t.told == 0:
			var near := 0
			for c in t.cells:
				near |= _state[c]
			if near == 0:
				return
	_judge(t)


## The engine shows it by itself, whatever it was told, when its room is shown and when it comes back into the tree.
func _forget(t: Thing) -> void:
	t.told = -1
	t.stamp = -1
	var group: Group = _groups.get(t.key)
	if group != null:
		group.told = -1
		group.stamp = -1


func _shown_again(t: Thing) -> void:
	if t.unseen and t.g.is_visible_in_tree():
		_forget(t)


func _left(n: Node) -> void:
	if n is GeometryInstance3D:
		var t: Thing = _known.get(n.get_instance_id())
		if t != null:
			_forget(t)
			_gone[t] = true      # the engine says so twice of what goes with its parent


## Which rooms can be seen from here, and through which sheaves of sight.
func look(eye: Vector3) -> void:
	_looks += 1
	var before := _trails
	_trails = []
	for i in _state.size():
		_state[i] = 0
		_sheaves[i] = []
		_beyond[i] = []
		_trails.append([])
	var here := cell_at(eye)
	_in_lobby = _names[here] == &"lobby"
	_below = eye.y < Building.UP - 0.2 and (_names[here] == &"lobby" or _names[here] == &"outside")
	_mood = int(_in_lobby) + 2 * int(_below) + 4 * int(eye.y > Building.UP - 0.2)
	_walk(here, eye, [], 1, 0.0)
	for i in _trails.size():
		for trail: int in _trails[i]:
			if i >= before.size() or not (before[i] as Array).has(trail):
				_fresh[i] = 1


func _walk(cell: int, eye: Vector3, sheaf: Array, trail: int, off: float, steep := false) -> void:
	if sheaf.is_empty():
		_state[cell] = 2
	else:
		_state[cell] = maxi(_state[cell], 1)
		(_sheaves[cell] as Array).append(sheaf)
		(_beyond[cell] as Array).append(off)
	trail |= 1 << (cell + 8)
	(_trails[cell] as Array).append(trail)
	if steep:
		_fresh[cell] = 1
	if (trail & 255) > DEEPEST:
		return
	for gap: Gap in _gaps[cell]:
		if trail & (1 << (gap.to + 8)) != 0 or (gap.door != &"" and not _is_open(gap.door)):
			continue
		var far := eye.distance_to(eye.clamp(gap.box.position, gap.box.end))
		if sheaf.is_empty() and far < _near:
			_walk(gap.to, eye, [], trail + 1, 0.0)
			continue
		if (gap.at - eye[gap.axis]) * gap.ahead <= 0.0:
			continue
		var rim := gap.corners
		for p: Plane in sheaf:
			rim = Geometry3D.clip_polygon(rim, p)
			if rim.is_empty():
				break
		if rim.size() < 3:
			continue
		var middle := Vector3.ZERO
		for p in rim:
			middle += p / rim.size()
		var next: Array = []
		for i in rim.size():
			var one := rim[i]
			var two := rim[(i + 1) % rim.size()]
			var n := (one - eye).cross(two - eye)
			if n.length_squared() < 1e-9:
				continue
			var side := Plane(n.normalized(), eye)
			next.append(-side if side.distance_to(middle) > 0.0 else side)
		if next.size() >= 3:
			# Close beside the wall it is in, one step opens an opening up far wider than the leeway allows for.
			_walk(gap.to, eye, next, trail + 1, maxf(off, far), steep or absf(gap.at - eye[gap.axis]) < STEEP)


static func caution(gap: float) -> float:
	var last: Array = CURVE[0]
	for step: Array in CURVE:
		if gap < step[0]:
			return remap(gap, last[0], step[0], last[1], step[1]) if gap > last[0] else float(last[1])
		last = step
	return last[1]


## Could any part of `box`, standing in one of these cells, be in sight? 0 no, 1 through an opening, 2 it is in here.
func sees(box: AABB, cells: PackedInt32Array) -> int:
	var found := 0
	var nearest := INF
	for c in cells:
		var state := _state[c]
		if state == 2:
			_through = nearest
			return 2
		if state == 1:
			var i := 0
			for sheaf: Array in _sheaves[c]:
				var off: float = _beyond[c][i]
				i += 1
				if off >= nearest:
					continue
				var out := false
				for p: Plane in sheaf:
					if p.distance_to(box.get_support(-p.normal)) > 0.0:
						out = true
						break
				if not out:
					found = 1
					nearest = off
	_through = nearest
	return found


func gap_to(box: AABB) -> float:
	return (box.position - _from).max(_from - box.end).max(Vector3.ZERO).length()


func _judge(t: Thing) -> void:
	var seen := sees(t.box, t.cells)
	var shows := seen
	if seen > 0 and (t.care != SIGHT or not t.parts.is_empty()):
		# A board of the floor upstairs that hangs into the corridor is still upstairs: seen through the hole.
		if seen == 2 and not t.steady and not t.home.is_empty() and sees(t.box, t.home) == 1:
			shows = 1
		if shows == 1 and not t.parts.is_empty():
			shows = 0
			for part in t.parts:
				if sees(part, t.cells) > 0:
					shows = 1
					break
	# Where nothing has changed that could decide it, it is as it was.
	var same := false
	if seen == 0:
		same = t.told == 0
	elif t.care == SIGHT or (t.care == LOBBY and not _in_lobby and t.mood & 1 == 0):
		same = t.told > 0 and (t.shows > 0) == (shows > 0)
	else:
		same = t.care == WAY and not _in_lobby and seen == t.told and shows == t.shows and t.mood == _mood
	if not same and (not is_instance_valid(t.g) or not t.g.is_inside_tree()):
		return
	t.told = seen
	t.shows = shows
	t.mood = _mood
	t.stamp = -1 if light else _looks
	if not same:
		_settle(t, seen, shows)


## Hold it back or show it. `raw` is what sees() said, `seen` the same once its own zone and its parts have had their say.
func _settle(t: Thing, raw: int, seen: int) -> void:
	t.chosen = raw != 0           # what is held back from here on is in sight, and left out all the same
	if t.drawer != null and t.drawer.open_fraction() < 0.004:
		seen = 0
	# What stands inside the flat, seen from downstairs through the hole and past its door, is a few dark pixels.
	if light and _from.y < Building.UP - 0.2 and t.box.position.x > 10.6 and t.box.position.y > Building.UP - 0.1:
		seen = 0
	if light and t.upto > 0.0 and seen > 0 and (maxf(gap_to(t.box), _through) if seen == 1 else gap_to(t.box)) > t.upto:
		seen = 0
	# Flat on the floor upstairs: from the lobby the edge of the slab is in the way, and from the corridor
	# the boards are. The boards themselves stay: they close the cracks in the ceiling.
	if (t.lies and _below and (light or t.board)) or (light and (t.litter or t.foot) and _from.y < Building.UP - 0.2):
		seen = 0
	if seen == 0:
		_hold(t, true)
		return
	if not light:
		_as_before(t, seen)
		# As it always was: from well inside the lobby, and from the floor above, nobody can tell a shadow in the
		# corridor from the dark.
		_hold(t, t.dark and seen == 1 and ((_in_lobby and _through > 2.2) or (_from.y > Building.UP - 0.2 and t.box.end.y < Building.UP + 0.3)))
		return
	var gap := (t.box.position - _from).max(_from - t.box.end).max(Vector3.ZERO).length()
	if t.dark:
		_hold(t, t.needless or gap > (LOOSE_REACH if t.swarm.is_valid() else SHADOW_REACH) or (seen == 1 and gap > (2.5 if t.swarm.is_valid() else 1.2)))
		return
	if t.size > 0.0 and t.size < gap * TINY * (3.0 if seen == 1 else 1.0):
		_hold(t, true)
		return
	var bias := t.bias * (0.6 if t.moves and gap > 4.5 else 1.0)
	if (t.levels.is_empty() and t.size > 0.0) or (seen == 2 and t.spared):
		pass         # too light to be worth measuring: a filler, a few bricks. The importer's own caution is right for those
	elif t.levels.is_empty():
		bias *= caution(maxf(gap, _through) if seen == 1 else gap) / (BEYOND if seen == 1 else 1.0)
	else:
		# The engine picks by the importer's figure: make that come out at the level we want.
		bias = minf(bias, _bias_for(t, gap, maxf(gap, _through) if seen == 1 else gap, BEYOND if seen == 1 else 1.0))
	if absf(bias - t.now) > t.now * 0.08:
		t.now = bias
		RenderingServer.instance_geometry_set_lod_bias(t.g.get_instance(), bias)
	if t.many > 0:
		# The leaves in the corridor lie right behind the lobby's door: only from well back do fewer do.
		var thin := seen == 1 and gap > 1.0 and (_through > 3.4 or t.box.position.y > 0.5 or not t.home.has(_names.find(&"corridor")))
		if thin != t.thin:
			t.thin = thin
			RenderingServer.multimesh_set_visible_instances(t.swarm, roundi(t.many * FEWER) if thin else -1)
	if t.throws:
		var throws := t.size > gap * SHADOW_SIZE and gap < LOOSE_REACH and t.box.size.y > 0.09      # a book lies on its own shadow
		if throws != t.thrown:
			t.thrown = throws
			RenderingServer.instance_geometry_set_cast_shadows_setting(t.g.get_instance(), (int(t.g.cast_shadow) if throws else 0) as RenderingServer.ShadowCastingSetting)
	if t.twin != null:
		var off := maxf(gap, _through) if seen == 1 else gap
		_swap(t, _plain_for(t, off, BEYOND if seen == 1 else 1.0))
	_hold(t, false)


## Once you are in one of its rooms, is it seen the same way from every spot in there? Not if it belongs to other rooms as
## well: then its own zone may still be seen through an opening.
func _is_steady(t: Thing) -> bool:
	if light or t.drawer != null:
		return false
	if not t.home.is_empty():
		for c in t.cells:
			if not t.home.has(c):
				return false
	return true


## A shadow and the boards upstairs depend on which way they are seen and from which floor. What is heavy, and swarms, are
## drawn coarser from the lobby (_as_before). What lies in a drawer asks the drawer, and in the phone's edition everything
## depends on how far off it is.
func _care_of(t: Thing) -> int:
	if light or t.drawer != null:
		return ALWAYS
	if t.dark or t.board:
		return WAY
	return LOBBY if t.many > 0 or t.full > 800 else SIGHT


## At full quality nothing is simplified, but for the one thing the game always did: from well inside the
## lobby, what stands beyond its door or up behind the balcony is drawn coarser, and of the leaves on the floor
## down there two in five are enough.
func _as_before(t: Thing, seen: int) -> void:
	var bias := t.bias
	if seen == 1 and _in_lobby and t.full > 800 and _through > 2.2:
		bias *= 0.2 if t.home.has(_names.find(&"corridor")) or t.home.has(_names.find(&"lobby")) else 0.07
	if t.many > 0:
		var thin := seen == 1 and _in_lobby and _through > 4.2 and t.box.position.y < Building.UP - 0.5
		if thin != t.thin:
			t.thin = thin
			RenderingServer.multimesh_set_visible_instances(t.swarm, roundi(t.many * 0.4) if thin else -1)
	if not is_equal_approx(bias, t.now):
		t.now = bias
		RenderingServer.instance_geometry_set_lod_bias(t.g.get_instance(), bias)


## Is one of its plain versions as good from here, and lighter than the level it would be drawn at?
func _plain_for(t: Thing, off: float, more: float) -> int:
	if t.plain > 0:
		off *= 1.08           # it does not go back and forth on one spot
	if t.lintel and more > 1.0 and off > 2.0:
		return 2             # under the head of its door only a strip of it shows
	# The plaster of the lobby and the ward hangs in sheets: from inside the room its plain versions tear.
	if t.sheets:
		if more <= 1.0:
			return 0
		off *= 1.25
	for i: int in [1, 0]:
		if i == 1 and int(t.rows[0][3]) - int(t.rows[1][3]) < WORTH:
			continue
		if off * (minf(more, 1.1) if i == 1 else more) > (PLAIN_B if i == 1 else PLAIN_A) * t.patience and int(t.rows[i][3]) < t.tris * 0.8 \
				and ((t.rows[i] as Array).size() < 5 or _closed(t, t.rows[i][4], off, more)):
			return i + 1
	return 0


func _swap(t: Thing, plain: int) -> void:
	if plain == t.plain:
		return
	t.plain = plain
	# B is the simpler level of the same mesh; this settles which one the engine takes.
	t.twin.lod_bias = float(t.twin.get_meta(&"far_bias")) if plain == 2 else 8.0
	if t.far != null:
		var paint := t.twin.get_meta(&"paint") as Array
		t.twin.mesh = t.far if plain == 2 else t.whole
		for s in t.twin.mesh.get_surface_count():
			t.twin.set_surface_override_material(s, paint[int(t.twin.get_meta(&"main"))] if plain == 2 else paint[s])


func _hold(t: Thing, off: bool) -> void:
	if t.twin != null:
		if not is_instance_valid(t.twin):
			t.twin = null
			t.plain = 0
		else:
			var stand := t.plain > 0 and not off and t.g.visible
			if t.twin.visible != stand:
				t.twin.visible = stand
	if off or t.plain > 0:
		_tell(t.g, false)
		t.unseen = true
	elif t.unseen:
		t.unseen = false
		_tell(t.g, t.g.is_visible_in_tree())
	if off != t.off:
		t.off = off
		hidden += 1 if off else -1


## The tests listen in here.
func _tell(g: GeometryInstance3D, on: bool) -> void:
	RenderingServer.instance_set_visible(g.get_instance(), on)


## Could anybody tell, from `off` metres, a version that strays this much?
func _passes(t: Thing, mm: float, degrees: float, paint: float, off: float, more: float) -> bool:
	var low: Array = LEAVE[0]
	var high: Array = LEAVE[0]
	for step: Array in LEAVE:
		low = high
		high = step
		if off < step[0]:
			break
	var k := clampf((off - float(low[0])) / maxf(float(high[0]) - float(low[0]), 0.001), 0.0, 1.0)
	if off < t.cut:
		return false
	if t.crumbs and off * more > 2.5:
		return mm < (60.0 if off * more < 5.0 else 400.0)
	return mm * t.girth <= minf(lerpf(low[1], high[1], k) * off * more / t.ease * t.slack, HOLES) and paint <= lerpf(low[3], high[3], k) * more * (2.0 if t.thread else 1.0) \
			and (degrees <= lerpf(low[2], high[2], k) * more or (t.thread and off > 1.2))


## Does it still close up with its neighbours? Only walls and ceilings have any; a floor has another floor under it.
## Through a doorway the lintel hides most of a ceiling, and the far wall's seams are a pixel or two.
func _closed(t: Thing, rim: float, off: float, more: float) -> bool:
	if not t.shell or (more > 1.0 and t.lintel and off > 2.4):
		return true
	return rim * t.girth <= (minf(RIM * off, HOLES) if more <= 1.0 else minf(RIM * off * 1.5, HOLES * 1.5))


## The share of the engine's caution at which it picks the plainest version nobody could tell from here.
## `gap` is to its box, as the engine counts; `off` to what can be seen of it.
func _bias_for(t: Thing, gap: float, off: float, more: float) -> float:
	var says := 0.0
	t.tris = t.full
	more *= t.ease
	for level: Array in t.levels:
		if not _passes(t, level[1], level[2], level[3], off, more):
			break
		# Where nearly all of it lies within three millimetres the worst place is the edge of some chip.
		if level.size() > 5 and not (level[1] < 3.0 and level[5] < 30.0) and not _closed(t, level[5], off, more):
			break
		says = level[0]
		if level.size() > 4:
			t.tris = int(level[4]) + t.rest
	return minf(1.0, _finest * gap / (says * 1.1 * t.girth)) if says > 0.0 else 1.0


## It walks about on its own, unseen, and is as heavy as a room: one box for the whole of it.
var _body: Array[Thing] = []

func _follow_hunter() -> void:
	if Game.hunter == null or not is_instance_valid(Game.hunter):
		return
	if _body.is_empty():
		for n in Game.hunter.find_children("*", "GeometryInstance3D", true, false):
			var t := Thing.new()
			t.g = n
			_measure(t)
			_body.append(t)
	var at := Game.hunter.global_position
	var box := AABB(at - Vector3(1.1, 0.2, 1.1), Vector3(2.2, 2.6, 2.2))
	var off := sees(box, _cells_of(box, PackedInt32Array())) == 0
	for t in _body:
		if is_instance_valid(t.g):
			_hold(t, off)
			if light and not off and not t.levels.is_empty():
				# It is what you stare at: less leave than the walls get.
				var gap := maxf((_from - at - Vector3.UP * clampf(_from.y - at.y, 0.0, 1.6)).length() - 0.45, 0.05)
				t.now = _bias_for(t, gap, gap, 0.8)
				if t.g.visibility_range_begin > gap:
					t.now *= 0.12         # not drawn from here, it only throws the shadow
				RenderingServer.instance_geometry_set_lod_bias(t.g.get_instance(), t.now)


func _show_all() -> void:
	for t: Thing in _things + _movers + _body:
		if is_instance_valid(t.g):
			t.plain = 0
			_hold(t, false)
		t.told = -1
		t.stamp = -1
	for group: Group in _groups.values():
		group.told = -1
		group.stamp = -1
	hidden = 0
	_from = Vector3.INF


## Things built since the last frame, each into the group it belongs to. True if anything has come into the tree.
func _take_in() -> bool:
	if _new.is_empty():
		return false
	for g in _new:
		if not is_instance_valid(g) or not g.is_inside_tree() or _known.has(g.get_instance_id()) or g.has_meta(&"plain_of"):
			continue
		_known[g.get_instance_id()] = null
		# The cards that stand for the dark behind an opening: nothing may show if they are missing.
		var card := g.material_override as StandardMaterial3D
		if card != null and card.shading_mode == BaseMaterial3D.SHADING_MODE_UNSHADED and g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:
			continue
		var t := Thing.new()
		t.g = g
		var up: Node = g
		var item := false
		while up != b and up != null:
			t.moves = t.moves or up is RigidBody3D or up is Draggable or up is AnimatableBody3D
			item = item or up is Pickup
			if item and up is Draggable and (up as Draggable).mode == Draggable.Mode.SLIDE:
				t.drawer = up
			var called := String(up.name)
			if called.begins_with("Zone_"):
				var zone := StringName(called.trim_prefix("Zone_"))
				for cell: StringName in ZONE_CELLS.get(zone, [zone]):
					if _names.has(cell):
						t.home.append(_names.find(cell))
			up = up.get_parent()
		# Two that take turns by distance have to come and go together.
		var other := g.get_node_or_null(g.visibility_parent) as GeometryInstance3D if not g.visibility_parent.is_empty() else null
		t.box = _box(other if other != null else g)
		t.cells = _cells_of(t.box, t.home, g is MultiMeshInstance3D)
		t.bias = g.lod_bias
		t.now = g.lod_bias
		t.size = t.box.get_longest_axis_size() if g is MeshInstance3D and g.material_override != Greens.material() else 0.0
		t.dark = g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		if g is MultiMeshInstance3D and t.dark:
			t.swarm = (g as MultiMeshInstance3D).multimesh.get_rid()
		elif g is MultiMeshInstance3D and (g as MultiMeshInstance3D).multimesh != null and (g as MultiMeshInstance3D).multimesh.visible_instance_count < 0 and (g as MultiMeshInstance3D).multimesh.instance_count > 150:
			t.swarm = (g as MultiMeshInstance3D).multimesh.get_rid()
			t.many = (g as MultiMeshInstance3D).multimesh.instance_count
		_measure(t)
		t.lies = t.box.position.y > Building.UP - 0.25 and t.box.end.y < Building.UP + 0.3 and t.box.size.y < 0.4 and t.box.get_longest_axis_size() > 0.8
		if t.crumbs:
			t.upto = CHIPS
		for word: String in UPTO:
			if String(g.name).begins_with(word):
				t.upto = UPTO[word]
		# A handful of small plants of one kind is a draw of its own: near you only.
		if g is MultiMeshInstance3D and not t.dark and g.material_override == Greens.material() and (g as MultiMeshInstance3D).multimesh.instance_count < 12 and t.home.has(_names.find(&"lobby")):
			t.upto = 5.0
		t.board = String(g.get_parent().name) == "upper_floor"
		t.litter = t.box.position.y > Building.UP - 0.25 and t.box.end.y < Building.UP + 0.3 and (t.crumbs or g.material_override == Greens.material())
		# The stems' shadows lie inside those of their leaves.
		if t.dark and String(g.name).begins_with("stems_shade"):
			t.needless = true
		t.foot = (String(g.name) == "skirting" or String(g.name).begins_with("Drift_")) and t.box.position.y > Building.UP - 0.1
		t.throws = g is MeshInstance3D and g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		if t.moves:
			_movers.append(t)
		elif (t.full > 3000 or (g is MeshInstance3D and _is_door(g))) and not t.dark and light:
			_pair(t)
		if not t.moves and g is MeshInstance3D and t.size > 3.0 and (t.full if t.full > 0 else 1) < 2500 and t.levels.is_empty():
			_split(t)
		t.id = g.get_instance_id()
		t.steady = _is_steady(t)
		t.care = _care_of(t)
		_placed += 1
		t.place = _placed
		_known[t.id] = t
		_things.append(t)
		_group_with(t.cells).add(t)
		g.visibility_changed.connect(_shown_again.bind(t))
	_new.clear()
	var away := {}
	for t: Thing in _gone:
		if not is_instance_valid(t.g):
			_known.erase(t.id)
			_things.erase(t)
			_movers.erase(t)
			_strayed.erase(t)
			_ungroup(t)
		elif not t.g.is_inside_tree():
			away[t] = true
	_gone = away
	for t: Thing in _strayed:
		if t.cells != t.key:
			_ungroup(t)
			_group_with(t.cells).add(t)
	_strayed.clear()
	return true


func _group_with(cells: PackedInt32Array) -> Group:
	if not _groups.has(cells):
		var group := Group.new()
		group.cells = cells
		_groups[cells] = group
	return _groups[cells]


func _ungroup(t: Thing) -> void:
	var group: Group = _groups.get(t.key)
	if group == null:
		return
	group.drop(t)
	if group.things.is_empty():
		_groups.erase(t.key)


## Stand its plain version beside it, if there is one.
func _pair(t: Thing) -> void:
	var from := t.g as MeshInstance3D
	var path := Strays.PLAIN % Strays.mesh_key(from.mesh as ArrayMesh)
	var mesh: ArrayMesh = null
	if ResourceLoader.exists(path):
		mesh = load(path) as ArrayMesh
		if mesh == null or mesh.get_surface_count() != from.mesh.get_surface_count():
			return
		t.rows = mesh.get_meta(&"rows", [])
	elif from.mesh.get_surface_count() == 2 and _is_door(from):
		# Too light for a plain version, but from across the corridor its hinges are not worth a draw.
		mesh = _wood_only(from.mesh as ArrayMesh)
		t.rows = [[0.0, 0.0, 0.0, 1 << 30], [0.0, 0.0, 0.0, 0]]
	if t.rows.size() < 2:
		return
	var twin := MeshInstance3D.new()
	twin.name = String(from.name) + "_plain"
	twin.set_meta(&"plain_of", from.name)
	twin.mesh = mesh
	twin.transform = from.transform
	twin.set_meta(&"far_bias", 0.15 if t.rows.size() == 2 and int(t.rows[1][3]) == 0 else 0.001)
	twin.material_override = from.material_override
	for s in mesh.get_surface_count():
		twin.set_surface_override_material(s, from.get_active_material(int(mesh.get_meta(&"main", s))))
	twin.layers = from.layers
	twin.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	twin.visibility_range_begin = from.visibility_range_begin
	twin.visibility_range_begin_margin = from.visibility_range_begin_margin
	twin.visibility_range_end = from.visibility_range_end
	twin.visibility_range_end_margin = from.visibility_range_end_margin
	twin.custom_aabb = from.custom_aabb if from.custom_aabb.has_volume() else from.get_aabb()
	for p: Dictionary in RenderingServer.instance_geometry_get_shader_parameter_list(from.get_instance()):
		var value: Variant = from.get_instance_shader_parameter(p.name)
		if value != null:
			twin.set_instance_shader_parameter(p.name, value)
	twin.visible = false
	from.add_sibling(twin)
	t.twin = twin
	t.whole = mesh
	# On a door the small surface is its hinges. In a ceiling it is the boards that close the cracks.
	if mesh.get_surface_count() < 2 or not _is_door(from):
		return
	var main := _broadest(mesh)
	var paint := []
	for s in mesh.get_surface_count():
		paint.append(from.get_active_material(s))
	var levels: Array = RenderingServer.mesh_get_surface(mesh.get_rid(), main).get("lods", [])
	if levels.is_empty():
		return
	var arrays := mesh.surface_get_arrays(main)
	arrays[Mesh.ARRAY_INDEX] = ShadeBody.unpack(levels[0].index_data, (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size())
	t.far = ArrayMesh.new()
	t.far.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	twin.set_meta(&"paint", paint)
	twin.set_meta(&"main", main)


static func _is_door(g: Node) -> bool:
	return String(g.get_parent().name).contains("doors") or String(g.name).begins_with("casing")


## Its wood and not its hinges, which may well have more triangles: the surface that covers most.
static func _broadest(mesh: ArrayMesh) -> int:
	var best := 0
	var most := -1.0
	for s in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(s)
		var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		var area := 0.0
		for i in range(0, index.size() - 2, 3):
			area += (at[index[i + 1]] - at[index[i]]).cross(at[index[i + 2]] - at[index[i]]).length()
		if area > most:
			most = area
			best = s
	return best


## The bigger of its two surfaces, with all its levels.
static func _wood_only(from: ArrayMesh) -> ArrayMesh:
	var main := _broadest(from)
	var arrays := from.surface_get_arrays(main)
	var lower := {}
	for level: Dictionary in RenderingServer.mesh_get_surface(from.get_rid(), main).get("lods", []):
		lower[level.edge_length] = ShadeBody.unpack(level.index_data, (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size())
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], lower)
	out.set_meta(&"main", main)
	return out


## Where the bits of a room's trim are, in blocks of two metres.
func _split(t: Thing) -> void:
	var mesh := (t.g as MeshInstance3D).mesh
	var blocks := {}
	for s in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(s)
		var verts: PackedVector3Array = t.g.global_transform * (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array)
		var index := PackedInt32Array()
		if arrays[Mesh.ARRAY_INDEX] != null:
			index = arrays[Mesh.ARRAY_INDEX]
		var many := index.size() if not index.is_empty() else verts.size()
		for i in range(0, many - 2, 3):
			var a := verts[index[i] if not index.is_empty() else i]
			var box := AABB(a, Vector3.ZERO).expand(verts[index[i + 1] if not index.is_empty() else i + 1]).expand(verts[index[i + 2] if not index.is_empty() else i + 2])
			var block := Vector3i((box.get_center() / 2.0).floor())
			blocks[block] = (blocks[block] as AABB).merge(box) if blocks.has(block) else box
	if blocks.size() <= 48:
		t.parts.assign(blocks.values())


## What is known of its heaviest surface.
func _measure(t: Thing) -> void:
	var girth := t.g.global_basis.get_scale().abs()
	t.girth = maxf(maxf(girth.x, maxf(girth.y, girth.z)), 0.001)
	var mesh := (t.g as MeshInstance3D).mesh as ArrayMesh if t.g is MeshInstance3D else null
	if mesh == null:
		return
	if String(t.g.name).ends_with("_far"):
		t.cut = 8.0
	for word: String in CRUMBS:
		t.crumbs = t.crumbs or String(t.g.name).begins_with(word)
	# Cupboards, desks and machines are what you look at in these rooms, and there is room for them.
	var room := String(t.g.get_parent().name)
	if String(t.g.name).begins_with("floor"):
		t.patience = FLOORS
	elif room == "Zone_exam" or room == "Zone_kitchen" or room == "Zone_store":
		t.patience = FURNITURE
	elif (t.g.visibility_range_end > 0.0 and t.g.visibility_range_end < 4.5) or String(t.g.name).begins_with("lid") or String(t.g.name).begins_with("slab"):
		t.patience = HALFWAY
	if String(t.g.name).begins_with("slab_near") or String(t.g.name).begins_with("services"):
		t.ease = 2.6
	if String(t.g.name) == "stems":
		t.bias *= 0.55        # bare stalks in the dark upstairs
	if String(t.g.name).begins_with("slab_far"):
		t.ease = 2.0
		t.cut = 5.5
	elif t.cut > 0.0 and (String(t.g.get_parent().name) == "exam_shell" or String(t.g.get_parent().name) == "upper_walls_up"):
		t.cut = 5.2          # met from another room, or from below
	if _is_door(t.g) and not String(t.g.name).contains("leaf"):
		t.ease = 1.35
	if String(t.g.name).begins_with("slab_edge"):
		t.ease = 2.4
		t.slack = 1.35
	for word: String in THREADS:
		t.thread = t.thread or String(t.g.name).contains(word)
	for word: String in ["walls", "shell", "ceiling", "lid"]:
		t.shell = t.shell or room.contains(word)
	t.lintel = (room == "exam_shell" or room == "exam_lid" or room == "ward_ceiling") and String(t.g.name).begins_with("lid")
	for word: String in ["Lobby_n_", "Lobby_e_", "Lobby_s_", "Lobby_w_", "Ward_ward_", "Lobby_ceiling"]:
		t.shell = t.shell or String(t.g.name).begins_with(word)
		t.sheets = t.sheets or (word != "Lobby_ceiling" and String(t.g.name).begins_with(word))
	if String(t.g.name).begins_with("slab_edge"):
		t.shell = false       # the broken rim of the hole meets nothing
	var most := 0
	for s in mesh.get_surface_count():
		t.full += mesh.surface_get_array_index_len(s) / 3
		if mesh.surface_get_array_index_len(s) > most:
			most = mesh.surface_get_array_index_len(s)
			t.levels = _strays.get(Strays.key_of(mesh, s), [])
	t.rest = t.full - most / 3
	# A cupboard's veneer is a millimetre thick, and no figure here notices when it goes.
	for cell in t.home:
		t.spared = t.spared or (t.full < 4000 and (_names[cell] == &"exam" or _names[cell] == &"kitchen" or _names[cell] == &"store"))


## The rooms a thing reaches into. A skin on a wall pokes a hand's breadth into the next room's
## numbers without being there, so it has to reach further, or lie in it whole.
func _cells_of(box: AABB, home: PackedInt32Array, swarm := false) -> PackedInt32Array:
	var out := PackedInt32Array()
	for i in _names.size():
		for air: AABB in CELLS[_names[i]]:
			var most := box.position.max(air.position)
			var span := box.end.min(air.end) - most
			var need := (box.size * 0.9).min(Vector3.ONE * (0.4 if swarm else 0.15))      # leaves have room to swing in their box
			if span.x >= need.x and span.y >= need.y and span.z >= need.z:
				out.append(i)
				break
	# What stands in an opening, a door above all, is looked at from both sides.
	for row: Array in GAPS:
		var way := AABB(row[2], (row[3] as Vector3) - (row[2] as Vector3)).grow(0.12)
		if not swarm and box.intersects(way) and box.size[box.get_longest_axis_index()] < 4.0:
			for side in 2:
				var room := _names.find(row[side])
				if not out.has(room):
					out.append(room)
	if out.is_empty():
		out = home.duplicate()
		# A stretch of wall between two rooms goes with one zone and is looked at from the other room as well.
		if not swarm:
			var near := box.grow(0.12)
			for i in _names.size():
				for air: AABB in CELLS[_names[i]]:
					if not out.has(i) and near.intersects(air):
						out.append(i)
	if out.is_empty():
		out.append(cell_at(box.get_center()))
	return out


## The room this point is in, or the nearest.
func cell_at(p: Vector3) -> int:
	var best := INF
	var pick := 0
	for i in _names.size():
		for air: AABB in CELLS[_names[i]]:
			var gap := p.distance_squared_to(p.clamp(air.position, air.end))
			if gap < best:
				best = gap
				pick = i
	return pick


func _is_open(id: StringName) -> bool:
	if id == &"entry":
		return b.entry_door != null and b.entry_door.open_fraction() > 0.004
	return b._door_open(id)


static func _box(g: GeometryInstance3D) -> AABB:
	if g is CPUParticles3D:
		return AABB(g.global_position - Vector3.ONE * 2.5, Vector3.ONE * 5.0)
	return g.global_transform * (g.custom_aabb if g.custom_aabb.has_volume() else g.get_aabb())
