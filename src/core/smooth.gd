class_name Smooth
extends Node
## The game looks after its own speed. No two phones are alike, and nobody should have to find the right switch: it times
## the graphics chip while you play, and gives you as fine a picture as this phone can keep up.
##
## `Mind` decides: it knows only times, never the game, so the tests can play whole phones to it. This node times the frames,
## and lets a change through only where nobody can see it happen (`cover`): behind a black screen, in the dark without the
## torch, with a door or a wall before your nose while you move, or while you swing round. Lamps are no switch at all, they
## fade. Going down waits for such a moment too: whoever stands still and looks does not miss the frames.
##
## What it turns: the lines of the 3D picture; the size of the shadow map; the lamps that hardly count. Edge smoothing (MSAA)
## is another matter: every material would have to be built anew, with a jolt each. So it is chosen now, for the next start
## (`START`, which the engine reads before it draws anything).
##
## What the player set by hand ("Picture sharpness") is theirs from then on; the rest goes on. Switching the extra off and
## on again gives it back. Only on a phone; a computer needs `-- --smooth`.

## Lines of 3D picture, one step after another. Each is about a fifth more dots than the one before: small enough to hide.
const LINES: Array[int] = [340, 385, 432, 480, 540, 600, 660, 720, 790, 870, 960, 1080]
const FIRST := 4                 # an unknown phone begins here: careful, then up
const PLAIN := 7                 # what every phone got before (docs/PHONE.md). Finer than that only with a lot of room: it is paid for in heat
const LAST_LEGS := 3             # a phone at home here gets no edge smoothing at its next start,
const RESTED := 6                # and has it back from here on
const SMALL_SHADOW := 3          # up to this step the shadow map is half as wide
const FEW_LAMPS := 5             # up to this one the lamp for eyes used to the dark goes out while the torch burns,
const REACH: Array[float] = [7.0, 7.0, 7.0, 7.0, 10.0, 10.0, 14.0]      # and lamps are drawn no further off than this (metres). Beyond:
const AS_BUILT := 1000.0
const SIGHT := 30.0              # metres: no lamp is in sight further off than this
const KEPT := "user://smooth.cfg"             # what suits this phone
const START := "user://smooth_start.cfg"      # settings for the next start; project.godot names it (project_settings_override)
const EDITION := 1               # raise it when the game got much lighter or heavier: every phone then finds out anew

const TURNING := 1.5             # radians a second: everything on the screen is a smear,
const JUMP := 0.05               # or radians from one picture to the next, which is the same at 30 a second and less of a turn at 15
const NOSE := 0.9                # metres to a door or a wall that fills the view

enum Cover {NONE, TURN, NEAR, DARK, BLACK}

static var now: Smooth           # the one at work, if there is one
static var steers := false       # the sharpness is ours just now (main.gd leaves it alone then)
static var _known: Mind          # goes on through "Start over": the phone is still as warm as it was,
static var _known_hand := false        # and what was set by hand is still set by hand

var mind: Mind
var by_hand := false             # the player has moved the sharpness
var main: Node
var path := ""                   # where it is kept; empty in tests

var _own: float                  # the player's sharpness when we came
var _shadow_full := 2048
var _yaw := 0.0
var _swing := 0.0                # how far round in one frame, against what hides a change: the least of the last three
var _swings := Vector3.ZERO
var _near := false
var _look := 0.0                 # until the next look at what is before the nose
var _rested := 10.0              # since the last change
var _glow: OmniLight3D           # the lamp for eyes used to the dark,
var _glow_full := 0.0            # how bright it was made,
var _glow_told := -1.0           # and what we last made of it
var _far: Array[Light3D] = []    # lamps nobody else fades
var _reach := AS_BUILT
var _lamps_due := 0.0
var _save_due := 60.0
var _second := Second.new()


## Called once per start by main.gd, whether the extra is on or not.
static func begin(with: Node) -> void:
	var game := with.get_tree().current_scene == with
	if not Extras.on(&"smooth"):
		if game:
			_forget()
		return
	if Game.is_mobile() or OS.get_cmdline_user_args().has("--smooth"):
		with.add_child(Smooth.new(with, KEPT if game else ""))


## With the extra off nothing of it stays: the next start is the plain one, and what was set by hand is nobody's.
static func _forget() -> void:
	_known = null
	_known_hand = false
	if FileAccess.file_exists(START):
		DirAccess.remove_absolute(START)
	var kept := ConfigFile.new()
	if kept.load(KEPT) == OK and kept.get_value("player", "by_hand", false):
		kept.set_value("player", "by_hand", false)
		kept.save(KEPT)


func _init(with: Node, keep := "", thinks: Mind = null) -> void:
	name = "Smooth"
	main = with
	path = keep
	mind = thinks


func _ready() -> void:
	process_priority = 1000          # after the head has turned
	var view := get_viewport()
	_shadow_full = view.positional_shadow_atlas_size
	_own = Game.render_scale
	if mind == null:
		mind = _known if _known != null and path != "" else Mind.new()
		if mind != _known:
			_recall()
		else:
			by_hand = _known_hand
		if path != "":
			_known = mind
			_known_hand = by_hand
	mind.top = _top()
	mind.want = mini(mind.want, mind.top)
	mind.pace = FrameWatch.pace()
	now = self
	steers = not by_hand
	mind.arrive(mind.want)
	_draw_at(mind.rung)
	_shadows()
	var watch := FrameWatch.new()
	add_child(watch)
	watch.frame.connect(_on_frame)
	Game.settings_changed.connect(_on_settings)
	get_window().size_changed.connect(_on_size)
	_find_lamps()


func _exit_tree() -> void:
	_save()
	if now == self:
		now = null
		steers = false
	var view := get_viewport()
	view.scaling_3d_scale = clampf(Game.render_scale, 0.5, 1.0)
	view.positional_shadow_atlas_size = _shadow_full
	_reach = AS_BUILT
	for lamp in _far:
		if is_instance_valid(lamp):
			_draw_in(lamp)
	if _glow != null and is_instance_valid(_glow):
		_glow.light_energy = _glow_full
		_glow.visible = true


func _notification(what: int) -> void:
	# The phone may take the game away at any time after this, without another word.
	if what == NOTIFICATION_APPLICATION_PAUSED or what == NOTIFICATION_WM_CLOSE_REQUEST:
		_save()


# ------------------------------------------------------------ timing

func _on_frame(whole: float, thinking: float, picture: float) -> void:
	if get_tree().paused or not Game.playing():
		_second.clear()
		return
	_second.add(whole, thinking, picture)
	if _second.time >= 1.0:
		var player := Game.player
		var room: StringName = Game.graph.room_at(player.head_position()) if player != null and Game.graph != null else &""
		mind.beat(_second.sum_up(), room)
		_second.clear()


func _process(delta: float) -> void:
	var player := Game.player
	if player == null or player.cam == null:
		return
	_rested += delta
	_feel_swing(player, delta)
	_lamps(player, delta)
	if mind.want != mind.rung and _rested > 1.0:
		_look -= delta
		var hidden := cover()
		if hidden != Cover.NONE:
			_rested = 0.0
			# Behind black it may go all the way; otherwise one step, and then the next.
			mind.arrive(mind.want if hidden == Cover.BLACK else mind.rung + signi(mind.want - mind.rung))
			_draw_at(mind.rung)
	elif mind.want == mind.rung:
		_near = false
	_shadows()
	_save_due -= delta
	if _save_due <= 0.0:
		_save_due = 60.0
		_save()


# ------------------------------------------------------------ where nobody sees it

## What hides a change right now.
func cover() -> Cover:
	if _is_black():
		return Cover.BLACK
	var player := Game.player
	if player == null:
		return Cover.NONE
	if not player.flashlight_on and not Night.is_day() and not Heavens.on and Game.graph.is_inside(player.global_position):
		return Cover.DARK
	if _swing > 1.0:
		return Cover.TURN
	if _look <= 0.0:
		_look = 0.12
		_near = _nose_to_it(player)
	if _near and (player.grabbed != null or Vector2(player.velocity.x, player.velocity.z).length() > 0.5):
		return Cover.NEAR
	return Cover.NONE


func _is_black() -> bool:
	var over: Overlays = main.get(&"overlays") if main != null else null
	return over != null and (over._fade.color.a > 0.99 or (over._intro.visible and over._intro.modulate.a > 0.99))


func _feel_swing(player: Player, delta: float) -> void:
	var ahead := -player.cam.global_basis.z
	var yaw := atan2(ahead.x, ahead.z)
	var turned := absf(angle_difference(_yaw, yaw)) * Vector2(ahead.x, ahead.z).length()
	_yaw = yaw
	# Put somewhere else is not turned round: that is one frame, and it takes three.
	_swings = Vector3(_swings.y, _swings.z, turned / minf(TURNING * maxf(delta, 0.001), JUMP))
	_swing = minf(_swings.x, minf(_swings.y, _swings.z))


## A door or a wall before the eyes, over the middle half of the view.
func _nose_to_it(player: Player) -> bool:
	var space := player.get_world_3d().direct_space_state
	var eye := player.head_position()
	for side: float in [0.0, -0.32, 0.32]:
		var way := -player.cam.global_basis.z.rotated(Vector3.UP, side)
		if space.intersect_ray(PhysicsRayQueryParameters3D.create(eye, eye + way * NOSE, Player.INTERACT_MASK, [player.get_rid()])).is_empty():
			return false
	return true


# ------------------------------------------------------------ what it turns

func _short_side() -> float:
	var screen := get_window().size
	return maxf(mini(screen.x, screen.y), 1.0)


## The finest step that makes sense on this screen.
func _top() -> int:
	var best := 0
	for i in LINES.size():
		if LINES[i] <= _short_side() + 1.0:
			best = i
	return best


## Folded open, or put beside another app.
func _on_size() -> void:
	mind.top = _top()
	mind.want = mini(mind.want, mind.top)
	if mind.rung > mind.top:
		mind.arrive(mind.top)
	_draw_at(mind.rung)


func _draw_at(rung: int) -> void:
	if by_hand:
		return
	var share := LINES[rung] / _short_side()
	if share > 0.97:
		share = 1.0
	get_viewport().scaling_3d_scale = share


## Only while no shadow of the torch is there to be seen changing.
func _shadows() -> void:
	var want := _shadow_full / 2 if mind.rung <= SMALL_SHADOW else _shadow_full
	var view := get_viewport()
	if view.positional_shadow_atlas_size == want:
		return
	if _is_black() or (Game.player != null and not Game.player.flashlight_on):
		view.positional_shadow_atlas_size = want


func _find_lamps() -> void:
	var player := Game.player
	if player != null and player.cam != null:
		for n in player.cam.get_children():
			if n is OmniLight3D:
				_glow = n
				_glow_full = _glow.light_energy
				_glow_told = _glow_full
	for n: Light3D in main.find_children("*", "Light3D", true, false):
		_take_lamp(n)
	get_tree().node_added.connect(_on_node)


func _on_node(n: Node) -> void:
	if n is OmniLight3D or n is SpotLight3D:
		_take_lamp.call_deferred(n)      # whoever makes it sets it up first


## Lamps in the building. Not the player's own, and not one that somebody else already lets fade.
func _take_lamp(n: Variant) -> void:
	if not is_instance_valid(n) or n is DirectionalLight3D:
		return
	var lamp := n as Light3D
	if lamp == null or lamp.distance_fade_enabled or _far.has(lamp) or (Game.player != null and Game.player.is_ancestor_of(lamp)):
		return
	_far.append(lamp)
	if _reach < AS_BUILT:
		_draw_in(lamp)


## Lamps go slowly, so there is nothing to see switching.
func _lamps(player: Player, delta: float) -> void:
	if _glow != null and is_instance_valid(_glow):
		if not is_equal_approx(_glow.light_energy, _glow_told):
			_glow_full = _glow.light_energy       # somebody else set it: that is what it is now
		var spare := player.flashlight_on and mind.rung <= FEW_LAMPS
		_glow_told = move_toward(_glow.light_energy, 0.0 if spare else _glow_full, delta * _glow_full * 0.4)
		_glow.light_energy = _glow_told
		_glow_told = _glow.light_energy
		_glow.visible = _glow_told > 0.0 or _glow_full <= 0.0
	_lamps_due -= delta
	if _lamps_due > 0.0:
		return
	_lamps_due = 0.25
	var want := REACH[mind.rung] if mind.rung < REACH.size() else AS_BUILT
	if is_equal_approx(want, _reach):
		return
	if _is_black():
		_reach = want
	elif want < _reach:
		_reach = maxf(minf(_reach, SIGHT) - 0.35, want)
	else:
		_reach = _reach + 0.35 if _reach < SIGHT else AS_BUILT
		_reach = minf(_reach, want)
	for i in range(_far.size() - 1, -1, -1):
		if is_instance_valid(_far[i]):
			_draw_in(_far[i])
		else:
			_far.remove_at(i)


func _draw_in(lamp: Light3D) -> void:
	lamp.distance_fade_enabled = _reach < AS_BUILT
	lamp.distance_fade_begin = _reach
	lamp.distance_fade_shadow = _reach
	lamp.distance_fade_length = 4.0


# ------------------------------------------------------------ the player's own hand, and what is kept

func _on_settings() -> void:
	if not is_equal_approx(Game.render_scale, _own):
		_own = Game.render_scale
		by_hand = true
		_known_hand = _known_hand or path != ""
		steers = false
		get_viewport().scaling_3d_scale = clampf(Game.render_scale, 0.5, 1.0)
		_save()


func _phone() -> String:
	return "%s, %d lines, edition %d" % [RenderingServer.get_video_adapter_name(), roundi(_short_side()), EDITION]


func _recall() -> void:
	# A sharpness that is not this phone's own was set by hand before there was anybody here to remember it.
	by_hand = path != "" and not is_equal_approx(Game.render_scale, Game.phone_scale(DisplayServer.screen_get_size()) if Game.is_mobile() else 1.0)
	var kept := ConfigFile.new()
	if path == "" or kept.load(path) != OK:
		return
	by_hand = kept.get_value("player", "by_hand", by_hand)
	if kept.get_value("phone", "is", "") == _phone():
		mind.recall(kept.get_value("phone", "stayed", []), kept.get_value("phone", "smooth_edges", true))


func _save() -> void:
	if path == "" or mind == null:
		return
	var kept := ConfigFile.new()
	kept.set_value("phone", "is", _phone())
	kept.set_value("phone", "stayed", Array(mind.stayed))
	kept.set_value("phone", "smooth_edges", mind.edges)
	kept.set_value("player", "by_hand", by_hand)
	kept.save(path)
	if Game.is_mobile() or path != KEPT:      # a computer would not read it
		write_start(mind.edges, path.get_basename() + "_start.cfg")


## The one line the engine reads before it starts to draw. With smooth edges there is nothing to say: project.godot says it.
static func write_start(edges: bool, to: String) -> void:
	if edges:
		if FileAccess.file_exists(to):
			DirAccess.remove_absolute(to)
	elif not FileAccess.file_exists(to):
		var start := ConfigFile.new()
		start.set_value("rendering", "anti_aliasing/quality/msaa_3d.mobile", Viewport.MSAA_DISABLED)
		start.save(to)


## For the readout.
func tells() -> String:
	var words := "sharpness by hand" if by_hand else "%d lines" % LINES[mind.rung]
	if mind.want != mind.rung:
		words += ", waits for a hidden moment to go to %d" % LINES[mind.want]
	if mind.warm:
		words += ", the phone is warm"
	return words


## One second of frames.
class Second extends RefCounted:
	var time := 0.0
	var _whole := PackedFloat32Array()
	var _think := PackedFloat32Array()
	var _draw := PackedFloat32Array()

	func clear() -> void:
		time = 0.0
		_whole.clear()
		_think.clear()
		_draw.clear()

	func add(whole: float, thinking: float, picture: float) -> void:
		if whole > 1000.0:
			return      # the phone was somewhere else
		time += whole / 1000.0
		_whole.append(whole)
		_think.append(thinking)
		_draw.append(picture)

	func sum_up() -> Beat:
		var b := Beat.new()
		b.whole = _most(_whole)
		b.thinking = _most(_think)
		b.picture = _most(_draw)
		# One frame a little late and the next a little early is only the screen's own beat, and one hitch is no slow second.
		var sorted := _whole.duplicate()
		sorted.sort()
		sorted.resize(ceili(sorted.size() * 0.9))
		for ms in sorted:
			b.mean += ms / sorted.size()
		return b

	## What four frames out of five stay under: one hitch does not count, a slow second does.
	func _most(of: PackedFloat32Array) -> float:
		if of.is_empty():
			return 0.0
		var sorted := of.duplicate()
		sorted.sort()
		return sorted[mini(int(sorted.size() * 0.8), sorted.size() - 1)]


class Beat extends RefCounted:
	var whole := 0.0        # ms from picture to picture
	var thinking := 0.0
	var picture := 0.0      # 0: this phone does not say
	var mean := 0.0         # the first one again, but the average, without the slowest tenth


## Decides how fine the picture may be. Hears once a second how the last one went; says only what it wants.
class Mind extends RefCounted:
	const SETTLE := 2            # seconds after a change that say nothing yet
	const ROOM := 0.35           # share of a picture's time that has nothing to do with its lines, when going down,
	const TRIAL := 90            # seconds a finer step has to hold: people walk from cheap rooms into dear ones
	const COLD := 20             # seconds in a room until it is known what it costs
	const WARM := 1.25           # so much dearer than it was: the phone is hot and has slowed itself down

	var rung := FIRST            # where the picture is,
	var want := FIRST            # where it should be,
	var top := LINES.size() - 1  # and the finest there is on this screen
	var home := FIRST            # where this phone has been at ease the longest
	var pace := FrameWatch.PACE
	var edges := true            # smooth edges, for the next start
	var warm := false
	var heat := 1.0              # how much dearer the same rooms have become
	var stayed := PackedFloat32Array()      # seconds at ease on every step
	var played := 0.0

	var _since := 0              # seconds since the last change
	var _tired := 0              # seconds in trouble
	var _calm := 0               # and without
	var _peak := 0.0             # the dearest picture of those
	var _from := -1              # the step it came up from, while the new one is on trial
	var _failed: Dictionary[int, int] = {}      # step -> how often it was tried in vain,
	var _shut: Dictionary[int, float] = {}      # and until when it is not tried again
	var _rooms: Dictionary[StringName, Vector2] = {}      # room -> [what it cost at first, over how many seconds]
	var _slow_heat := 0          # seconds it has been dearer
	var _rest := 0.0             # hot: until then no climbing
	var _usual := 0.0            # what a picture has taken of late,
	var _before := 0.0           # and before a step down for the heat;
	var _checks := 0             # seconds until it is seen whether that helped,
	var _idles := false          # and it did not: this chip only dozes when it has little to do
	var _lately := 0.0           # ms from picture to picture since the last change
	var _guess := 0.0            # the same, when it began to go down although the chip did not say it was the picture,
	var _guess_at := 0           # from this step;
	var _blind := 0.0            # it was not: until then no such guess again

	func _init() -> void:
		stayed.resize(LINES.size())

	## The step is taken. Whoever draws says when.
	func arrive(at: int) -> void:
		_from = rung if at > rung else -1
		rung = clampi(at, 0, top)
		_since = 0
		_tired = 0
		_calm = 0
		_peak = 0.0

	func recall(before: Array, smooth_edges: bool) -> void:
		edges = smooth_edges
		for i in mini(before.size(), stayed.size()):
			stayed[i] = float(before[i]) * 0.5      # an old day counts for half
		_find_home()
		rung = home
		want = home

	## Dots against 720 lines, with what does not depend on them: what one step costs beside another.
	static func share(at: int, fixed := 0.2) -> float:
		var wide := float(LINES[at]) / LINES[PLAIN]
		return fixed + (1.0 - fixed) * wide * wide

	func beat(b: Beat, room: StringName) -> void:
		played += 1.0
		_since += 1
		if _since <= SETTLE:
			return
		_feel_heat(b, room)
		_lately = b.mean if _since == SETTLE + 1 else lerpf(_lately, b.mean, 0.25)
		if _guess > 0.0 and want == rung and _since > SETTLE + 6 and (rung == 0 or _guess_at - rung >= 3):
			if _lately > maxf(_guess * (1.0 + share(rung, ROOM) / share(_guess_at, ROOM)) * 0.5, pace * 1.12):
				# Not half as much quicker as so many fewer dots should make it: something else is slow, and it may as well look good.
				_blind = played + 300.0
				want = _guess_at
			_guess = 0.0
		if want != rung:
			# It waits for its moment. If the trouble has gone meanwhile, it need not go down at all.
			if want < rung and not _strained(b) and not warm:
				_calm += 1
				if _calm > 10:
					want = rung
			elif want > rung and _strained(b):
				want = rung
			else:
				_calm = 0
			return
		if _strained(b):
			_calm = 0
			_peak = 0.0
			_tired += 2 if maxf(b.mean, b.picture) > pace * 1.5 else 1
			if rung == 0 and _guess <= 0.0:
				_feel_at_home()      # not at ease, but there is nowhere further to go
			elif rung > 0 and _tired >= 4:
				_go_down(b)
			return
		_tired = maxi(_tired - 1, 0)
		_feel_at_home()
		if b.picture <= 0.0 and _slow(b):
			return               # slow, and nobody knows what more lines would do to it
		_calm += 1
		_peak = maxf(_peak, b.picture)
		if _from >= 0 and _since > TRIAL:
			_failed.erase(rung)      # it holds
			_from = -1
		if _calm > 20:
			_guess = 0.0
		if rung < top and _may_climb():
			want = rung + 1
			_calm = 0

	## Too slow, and it is the picture's doing. If it is the thinking, a coarser picture would only be a coarser picture.
	func _strained(b: Beat) -> bool:
		if _says(b):
			return (_slow(b) or b.picture > pace * 1.05) and b.picture > b.thinking
		# This chip does not say, or it says too little: what is not thinking is most likely the picture.
		return _slow(b) and b.thinking < b.whole * 0.6 and played >= _blind

	func _slow(b: Beat) -> bool:
		return b.mean > pace * 1.12

	func _says(b: Beat) -> bool:
		return b.picture > pace * 0.9

	func _go_down(b: Beat) -> void:
		var costs := b.picture if b.picture > 0.0 else b.whole
		var to := rung - 1
		# Two steps at once if one is clearly not enough.
		if to > 0 and costs * share(to, ROOM) / share(rung, ROOM) > pace:
			to -= 1
		# A step that was no good right after it was taken is left alone for longer every time.
		var times: int = _failed.get(rung, 0) + (1 if _from >= 0 else 0)
		_failed[rung] = times
		_shut[rung] = played + 60.0 * minf(pow(2.0, times), 16.0)
		want = to
		_tired = 0
		if _says(b):
			_guess = 0.0
		elif _guess <= 0.0:
			_guess = _lately
			_guess_at = rung

	func _may_climb() -> bool:
		var next := rung + 1
		if played < _rest or played < _blind or warm or played < float(_shut.get(next, 0.0)):
			return false
		if _peak <= 0.0:
			return _calm >= 25                       # it can only try
		var will := _peak * share(next, 0.0) / share(rung, 0.0) / pace      # as if every bit of it were dots
		if next <= home and will < 0.95:
			return _calm >= 6                        # it has been there before
		if next > PLAIN:
			return _calm >= (30 if will < 0.6 else 60) and will < 0.8
		if will < 0.7:
			return _calm >= 8
		if will < 0.85:
			return _calm >= 20
		# A chip with little to do slows down and looks busy. The only way to know is to ask more of it.
		return _calm >= 45 and will < 1.25

	func _feel_at_home() -> void:
		stayed[rung] += 1.0
		_find_home()
		_choose_edges()

	func _find_home() -> void:
		var all := 0.0
		for s in stayed:
			all += s
		if all <= 0.0:
			return
		var so_far := 0.0
		for i in stayed.size():
			so_far += stayed[i]
			if so_far >= all * 0.5:
				home = mini(i, top)
				return

	## The same rooms cost more than they did, minute by minute. Only that tells: a dear room is not a hot phone.
	func _feel_heat(b: Beat, room: StringName) -> void:
		if b.picture <= 0.0 or room == &"":
			return
		var cost := b.picture / share(rung)
		var first: Vector2 = _rooms.get(room, Vector2.ZERO)
		if first.y < COLD:
			_rooms[room] = Vector2((first.x * first.y + cost / heat) / (first.y + 1.0), first.y + 1.0)
		else:
			heat = lerpf(heat, cost / maxf(first.x, 0.001), 1.0 / 40.0)
		_slow_heat = _slow_heat + 1 if heat > WARM else 0
		_usual = b.picture if _usual <= 0.0 else lerpf(_usual, b.picture, 0.1)
		if _checks > 0 and want == rung:
			_checks -= 1
			if _checks == 0 and _usual > _before * 0.95:
				_idles = true            # fewer dots, the same time: it had only gone slower because it could
				_rest = 0.0
				warm = false
		if warm and heat < 1.1 and played > _rest - 180.0:
			warm = false
			_rest = 0.0
		elif warm and played > _rest:
			warm = false                 # look again: it may have cooled in a pocket
			_slow_heat = 0
		if not _idles and not warm and played > 180.0 and _slow_heat > 30 and b.picture > pace * 0.78:
			# Before it stutters.
			warm = true
			_rest = played + 240.0
			_before = _usual
			_checks = 25
			if rung > 0 and want >= rung:
				want = rung - 1

	## Softer edges cost a phone little. They go only if it is on its last legs, and come back well above.
	func _choose_edges() -> void:
		if played < 120.0:
			return
		if home <= LAST_LEGS:
			edges = false
		elif home >= RESTED:
			edges = true
