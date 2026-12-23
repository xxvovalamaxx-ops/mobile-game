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

const Strays := preload("res://src/world/strays.gd")
const SLICES := 3               # a walk round all things takes this many frames; standing still it costs nothing
const LEEWAY := 0.20            # metres added round every opening: a torch held off to the side, a leaf that sways, an eye on the move
const THRESHOLD := 0.45         # this near to an opening the eye is in both rooms
const STILL := 0.012            # the eye has not moved
const JUMP := 0.30              # further than this in one frame: look at everything at once
const DEEPEST := 5              # openings one behind the other

## How coarse a thing may be. The importer writes down how far each simpler version of a mesh strays
## and is wrong by anything from five to a thousand times, so the engine keeps full detail far too long.
## strays.gd knows what tools/stray measured. Millimetres it may stray per metre from the eye: 1.25 is
## one pixel of a picture 1600 wide.
const FINE := 3.4               # up to 2 m,
const LOOSE := 8.0              # from 5 m on,
const BEYOND := 1.5             # and so many times that for what only shows through an opening
## For a mesh nobody measured: [metres from the eye, share of the engine's own caution].
const CURVE := [[1.0, 1.0], [2.0, 0.5], [3.0, 0.25], [5.0, 0.12]]
const FEWER := 0.45              # of a swarm of leaves that only shows through an opening, so many are enough
const TINY := 0.0065            # its size over its distance: less is under five pixels, and is not drawn
const SHADOW_REACH := 11.0      # metres: further off the torch is too faint for a shadow to show
const SHADOW_SIZE := 0.05       # size over distance: what moves and looks smaller than this throws none

## The air of every room, inside its walls. A few rooms are cut in two where a wall runs through them.
const CELLS := {
	&"lobby": [AABB(Vector3(0.1, -0.5, 8.1), Vector3(8.8, 6.8, 5.8))],
	&"corridor": [AABB(Vector3(0.1, -0.5, 4.7), Vector3(15.8, 3.6, 3.2))],
	&"exam": [AABB(Vector3(0.1, -0.5, -0.8), Vector3(5.8, 3.6, 5.3))],
	&"stairs": [AABB(Vector3(6.1, -0.5, -0.8), Vector3(1.8, 3.6, 5.3)), AABB(Vector3(6.1, 3.1, 0.25), Vector3(1.9, 3.2, 4.25))],
	&"nook": [AABB(Vector3(8.1, -0.5, -0.8), Vector3(1.8, 3.6, 5.3))],
	&"store": [AABB(Vector3(10.1, -0.5, -0.8), Vector3(5.8, 3.6, 5.3))],
	&"kitchen": [AABB(Vector3(9.1, -0.5, 8.1), Vector3(4.25, 3.6, 5.8))],
	&"pantry": [AABB(Vector3(13.45, -0.5, 8.1), Vector3(2.45, 3.6, 5.8))],
	&"upper_hall": [AABB(Vector3(0.1, 3.1, 4.7), Vector3(10.0, 3.2, 3.2))],
	&"walkway": [AABB(Vector3(8.0, 3.1, 0.25), Vector3(1.9, 3.2, 4.35)), AABB(Vector3(6.1, 3.1, -0.8), Vector3(3.8, 3.2, 1.05))],
	&"ward": [AABB(Vector3(0.1, 3.1, -0.8), Vector3(5.8, 3.2, 5.3))],
	&"flat_hall": [AABB(Vector3(10.3, 3.1, 4.7), Vector3(5.6, 3.2, 3.2))],
	&"flat_living": [AABB(Vector3(9.1, 3.1, 8.1), Vector3(6.8, 3.2, 5.8))],
	&"flat_bed": [AABB(Vector3(10.1, 3.1, -0.8), Vector3(5.8, 3.2, 5.3))],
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
	var levels: Array = []          # of its heaviest surface: [what the importer says it strays in m, what it does in mm]
	var girth := 1.0                # how many times its size it is drawn
	var bias := 1.0                 # its own say in how coarse it may be,
	var now := 1.0                  # and what the renderer was last told
	var size := 0.0                 # its longest side; 0 for a swarm, whose parts are smaller than its box
	var dark := false               # only a shadow
	var swarm := RID()              # its multimesh, if it is many small things,
	var many := 0                   # how many,
	var thin := false               # and are some of them left out now?
	var throws := false             # it moves, and throws a shadow of its own
	var thrown := true              # does it now


var b: Building
var hidden := 0                 # how many it is holding back (the tests read this)
var enabled := true

var _names: Array = CELLS.keys()
var _gaps: Array = []           # cell -> Array[Gap]
var _state := PackedByteArray() # cell -> 0 out of sight, 1 seen through `_sheaves`, 2 all of it
var _sheaves: Array = []        # cell -> Array of sheaves, each an Array[Plane] whose far sides are out of sight
var _things: Array[Thing] = []
var _movers: Array[Thing] = []
var _known := {}                # instance id -> true
var _new: Array[GeometryInstance3D] = []
var _shown := {}                # zone -> was its holder visible
var _from := Vector3.INF
var _doors := 0
var _index := 0
var _left := 0
var _strays := {}
var _finest := 0.004            # metres of the importer's own figure the engine lets pass, per metre


## `leeway`: the tests ask what can be seen to the centimetre.
func _init(building: Building, leeway := LEEWAY) -> void:
	name = "PortalCull"
	b = building
	process_priority = 100      # after everything that moves the eye
	enabled = not OS.get_cmdline_user_args().has("--no-cull")
	for i in _names.size():
		_gaps.append([])
		_sheaves.append([])
	_state.resize(_names.size())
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
	_strays = Strays.table()
	for n in b.find_children("*", "GeometryInstance3D", true, false):
		_new.append(n as GeometryInstance3D)
	get_tree().node_added.connect(func(n: Node) -> void:
		if n is GeometryInstance3D and b.is_ancestor_of(n):
			_new.append(n as GeometryInstance3D))


func _exit_tree() -> void:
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
	_take_in()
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
	if all or eye.distance_to(_from) > STILL:
		_from = eye
		_doors = doors
		look(eye)
		_left = _things.size()
	var many := _left if all else mini(_left, ceili(_things.size() / float(SLICES)))
	_left -= many
	for i in many:
		_index = (_index + 1) % _things.size()
		_judge(_things[_index])
	# What can move is looked at even when you stand still.
	for i in _movers.size():
		if (i + Engine.get_process_frames()) % 4 == 0:
			_judge(_movers[i])
	_follow_hunter()


## Which rooms can be seen from here, and through which sheaves of sight.
func look(eye: Vector3) -> void:
	for i in _state.size():
		_state[i] = 0
		_sheaves[i] = []
	_walk(cell_at(eye), eye, [], 1)


func _walk(cell: int, eye: Vector3, sheaf: Array, trail: int) -> void:
	if sheaf.is_empty():
		_state[cell] = 2
	else:
		_state[cell] = maxi(_state[cell], 1)
		(_sheaves[cell] as Array).append(sheaf)
	trail |= 1 << (cell + 8)
	if (trail & 255) > DEEPEST:
		return
	for gap: Gap in _gaps[cell]:
		if trail & (1 << (gap.to + 8)) != 0 or (gap.door != &"" and not _is_open(gap.door)):
			continue
		if sheaf.is_empty() and eye.distance_to(eye.clamp(gap.box.position, gap.box.end)) < THRESHOLD:
			_walk(gap.to, eye, [], trail + 1)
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
			_walk(gap.to, eye, next, trail + 1)


static func caution(gap: float) -> float:
	var last: Array = CURVE[0]
	for step: Array in CURVE:
		if gap < step[0]:
			return remap(gap, last[0], step[0], last[1], step[1]) if gap > last[0] else float(last[1])
		last = step
	return last[1]


## Could any part of `box`, standing in one of these cells, be in sight? 0 no, 1 through an opening, 2 it is in here.
func sees(box: AABB, cells: PackedInt32Array) -> int:
	for c in cells:
		if _state[c] == 2:
			return 2
		if _state[c] == 1:
			for sheaf: Array in _sheaves[c]:
				var out := false
				for p: Plane in sheaf:
					if p.distance_to(box.get_support(-p.normal)) > 0.0:
						out = true
						break
				if not out:
					return 1
	return 0


func _judge(t: Thing) -> void:
	if not is_instance_valid(t.g) or not t.g.is_inside_tree():
		return
	if t.moves:
		var now := _box(t.g)
		if now != t.box:
			t.box = now
			t.cells = _cells_of(now, t.home)
	var seen := sees(t.box, t.cells)
	if seen == 0:
		_hold(t, true)
		return
	var gap := (t.box.position - _from).max(_from - t.box.end).max(Vector3.ZERO).length()
	if t.dark:
		_hold(t, gap > SHADOW_REACH)
		return
	if t.size > 0.0 and t.size < gap * TINY:
		_hold(t, true)
		return
	var bias := t.bias
	if t.levels.is_empty():
		bias *= caution(gap) / (BEYOND if seen == 1 else 1.0)
	else:
		# The engine picks by the importer's figure: make that come out at the level we want.
		bias = minf(bias, _bias_for(t, gap, gap * clampf(remap(gap, 2.0, 5.0, FINE, LOOSE), FINE, LOOSE) * (BEYOND if seen == 1 else 1.0)))
	if absf(bias - t.now) > t.now * 0.08:
		t.now = bias
		RenderingServer.instance_geometry_set_lod_bias(t.g.get_instance(), bias)
	if t.many > 0:
		var thin := seen == 1 and gap > 1.0
		if thin != t.thin:
			t.thin = thin
			RenderingServer.multimesh_set_visible_instances(t.swarm, roundi(t.many * FEWER) if thin else -1)
	if t.throws:
		var throws := t.size > gap * SHADOW_SIZE
		if throws != t.thrown:
			t.thrown = throws
			RenderingServer.instance_geometry_set_cast_shadows_setting(t.g.get_instance(), (int(t.g.cast_shadow) if throws else 0) as RenderingServer.ShadowCastingSetting)
	_hold(t, false)


func _hold(t: Thing, off: bool) -> void:
	if off:
		RenderingServer.instance_set_visible(t.g.get_instance(), false)
	elif t.off:
		RenderingServer.instance_set_visible(t.g.get_instance(), t.g.is_visible_in_tree())
	if off != t.off:
		t.off = off
		hidden += 1 if off else -1


## The share of the engine's caution at which it picks the version that strays no more than `may` millimetres.
func _bias_for(t: Thing, gap: float, may: float) -> float:
	var says := 0.0
	for level: Array in t.levels:
		if float(level[1]) * t.girth > may:
			break
		says = level[0]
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
	var box := AABB(at - Vector3(1.3, 0.3, 1.3), Vector3(2.6, 2.9, 2.6))
	var off := sees(box, _cells_of(box, PackedInt32Array())) == 0
	for t in _body:
		if is_instance_valid(t.g):
			_hold(t, off)
			if not off and not t.levels.is_empty():
				# It is what you stare at: half the leave the walls get.
				var gap := maxf((_from - at).length() - 0.75, 0.05)
				t.now = _bias_for(t, gap, gap * FINE * 0.5)
				RenderingServer.instance_geometry_set_lod_bias(t.g.get_instance(), t.now)


func _show_all() -> void:
	for t: Thing in _things + _movers + _body:
		if t.off and is_instance_valid(t.g):
			_hold(t, false)
	hidden = 0
	_from = Vector3.INF


## Things built since the last frame.
func _take_in() -> void:
	if _new.is_empty():
		return
	for g in _new:
		if not is_instance_valid(g) or not g.is_inside_tree() or _known.has(g.get_instance_id()):
			continue
		_known[g.get_instance_id()] = true
		var t := Thing.new()
		t.g = g
		var up: Node = g
		while up != b and up != null:
			t.moves = t.moves or up is RigidBody3D or up is Draggable or up is AnimatableBody3D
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
		t.cells = _cells_of(t.box, t.home)
		t.bias = g.lod_bias
		t.now = g.lod_bias
		t.size = t.box.get_longest_axis_size() if g is MeshInstance3D else 0.0
		t.dark = g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		if g is MultiMeshInstance3D and not t.dark and (g as MultiMeshInstance3D).multimesh != null and (g as MultiMeshInstance3D).multimesh.visible_instance_count < 0 and (g as MultiMeshInstance3D).multimesh.instance_count > 150:
			t.swarm = (g as MultiMeshInstance3D).multimesh.get_rid()
			t.many = (g as MultiMeshInstance3D).multimesh.instance_count
		_measure(t)
		t.throws = t.moves and g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		if t.moves:
			_movers.append(t)
		_things.append(t)
	_new.clear()
	_things = _things.filter(func(t: Thing) -> bool: return is_instance_valid(t.g))
	_movers = _movers.filter(func(t: Thing) -> bool: return is_instance_valid(t.g))
	_index = 0
	_left = _things.size()


## What is known of its heaviest surface.
func _measure(t: Thing) -> void:
	var girth := t.g.global_basis.get_scale().abs()
	t.girth = maxf(maxf(girth.x, maxf(girth.y, girth.z)), 0.001)
	var mesh := (t.g as MeshInstance3D).mesh as ArrayMesh if t.g is MeshInstance3D else null
	if mesh == null:
		return
	var most := 0
	for s in mesh.get_surface_count():
		if mesh.surface_get_array_index_len(s) > most:
			most = mesh.surface_get_array_index_len(s)
			t.levels = _strays.get(Strays.key_of(mesh, s), [])


## The rooms a thing reaches into. A skin on a wall pokes a hand's breadth into the next room's
## numbers without being there, so it has to reach further, or lie in it whole.
func _cells_of(box: AABB, home: PackedInt32Array) -> PackedInt32Array:
	var out := PackedInt32Array()
	for i in _names.size():
		for air: AABB in CELLS[_names[i]]:
			var most := box.position.max(air.position)
			var span := box.end.min(air.end) - most
			var need := (box.size * 0.9).min(Vector3.ONE * 0.15)
			if span.x >= need.x and span.y >= need.y and span.z >= need.z:
				out.append(i)
				break
	if out.is_empty():
		out = home.duplicate()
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
