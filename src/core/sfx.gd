extends Node
## Sound playback and bus setup (autoload "Sfx").
##
## Drop recordings into assets/audio and they are used: `thud.wav` is the first
## take of "thud", `thud_2.wav`, `thud_3.ogg`... are more takes of it. Callers
## only ever name the clip. docs/SOUND.md lists what to record.
##
## Buses:  World (rings like the room you are in) <- Elsewhere (sounds from other
## rooms, already echoing), Foley (your own hands and feet).  Dry: Head, Dread,
## Outside, and Body, which carries only the room tone.

const AUDIO_DIR := "res://assets/audio/"
const CLIPS: Array[StringName] = [
	&"roll_loop",
	&"step_tile", &"step_leaves", &"step_glass", &"step_water", &"hunter_step",
	&"creak_loop", &"thud", &"latch", &"rattle", &"unlock",
	&"screech_loop", &"pop", &"slide_loop",
	&"hum_loop", &"nails_loop", &"breath_loop", &"shriek", &"stun",
	&"heartbeat", &"flashlight_click", &"pickup", &"whoosh", &"caught",
	&"drip", &"room_tone_loop", &"outside_loop", &"glass_smash", &"clunk", &"paper",
	&"tin", &"clink", &"knock", &"scrape", &"settle", &"gust", &"rustle",
	&"dread_loop", &"dread_near_loop",
	&"lodger_step", &"lodger_hand", &"lodger_breath_loop", &"lodger_voice", &"lodger_snarl",
	&"music_box_loop", &"music_box_wind", &"music_box_stop",
]

## Scatter added to every play on top of what the caller asks: pitch (+-), level (+- dB).
const SPREAD := {
	&"step_tile": Vector2(0.05, 1.6), &"step_leaves": Vector2(0.07, 2.0), &"step_glass": Vector2(0.06, 1.8),
	&"step_water": Vector2(0.07, 1.8), &"hunter_step": Vector2(0.04, 1.8),
	&"thud": Vector2(0.04, 1.2), &"knock": Vector2(0.05, 1.5), &"clunk": Vector2(0.05, 1.5),
	&"tin": Vector2(0.05, 1.5), &"clink": Vector2(0.05, 1.5), &"scrape": Vector2(0.05, 1.5),
	&"drip": Vector2(0.06, 3.0), &"settle": Vector2(0.08, 2.0), &"rustle": Vector2(0.06, 2.0),
	&"heartbeat": Vector2(0.0, 0.5), &"flashlight_click": Vector2(0.01, 0.5),
	&"caught": Vector2.ZERO, &"shriek": Vector2(0.02, 0.0), &"stun": Vector2(0.02, 0.0),
	&"music_box_stop": Vector2.ZERO,   # in tune with the loop it cuts into
}
const SPREAD_DEFAULT := Vector2(0.02, 0.8)

const IN_THE_HEAD: Array[StringName] = [&"heartbeat", &"caught"]         ## never rings in a room
const AIR: Array[StringName] = [&"drip", &"settle", &"gust", &"rustle"]  ## the building itself: stops when it holds its breath
const OWNER_MUFFLED: Array[StringName] = [&"hum_loop", &"nails_loop", &"breath_loop"]  ## hunter.gd adds occlusion() itself

const MAX_DISTANCE := 45.0
const FAINT_DB := -58.0      ## below this at your ear a sound gets no voice
const POLL := 0.15           ## seconds between two questions to the room graph about one place
const HUSH_DB := -38.0       ## what is left of the building's air when its hum stops

## Everything random here has its own dice, so sound never changes how a run plays out.
var rng := RandomNumberGenerator.new()
var inside := 0.0            ## 0 on the street .. 1 in the building
var dread: Dread


## A voice in the world. `hear` is a live reading: see occlusion().
class Emitter extends RefCounted:
	var player: AudioStreamPlayer3D
	var hear: Dictionary
	var unit := 3.0
	var base_db := 0.0
	var air := false
	var loop := false
	var owner_muffles := false


var _takes: Dictionary = {}       # StringName -> Array[AudioStream]
var _last_take: Dictionary = {}   # StringName -> int
var _pool: Array[AudioStreamPlayer] = []
var _pool_next := 0
var _emitters: Array[Emitter] = []
var _later: Array[Dictionary] = []
var _clock := 0.0

var _room: StringName = &"outside"
var _room_check := 0.0
var _space: Dictionary = Acoustics.SPACES[&"outside"].duplicate()
var _reverb: AudioEffectReverb
var _outside_filter: AudioEffectLowPassFilter
var _outside_bus := -1
var _air_gains: Array[AudioEffectAmplify] = []
var _foley_gain: AudioEffectAmplify


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	rng.randomize()
	_setup_buses()
	_load_takes()
	for i in 10:
		var p := AudioStreamPlayer.new()
		p.bus = &"Foley"
		add_child(p)
		_pool.append(p)
	dread = Dread.new()
	add_child(dread)


func _process(delta: float) -> void:
	if get_tree().paused:
		return
	_clock += delta
	_follow_room(delta)
	_update_emitters(delta)
	_play_later()
	var hush := db_to_linear(HUSH_DB)
	for gain in _air_gains:
		gain.volume_db = linear_to_db(lerpf(1.0, hush, dread.hush))
	# With the air gone your own feet are suddenly all there is.
	_foley_gain.volume_db = 2.5 * dread.hush


# ------------------------------------------------------------ buses

## A bus can only send to one made before it.
func _setup_buses() -> void:
	# A shriek at arm's length over everything else must not crackle.
	var limiter := AudioEffectHardLimiter.new()
	limiter.ceiling_db = -0.5
	AudioServer.add_bus_effect(0, limiter)

	var world := _add_bus(&"World")
	_reverb = AudioEffectReverb.new()
	_reverb.dry = 1.0
	_reverb.hipass = 0.12
	_reverb.spread = 1.0
	# Never changed while playing: moving the delay line clicks.
	_reverb.predelay_msec = 14.0
	AudioServer.add_bus_effect(world, _reverb)
	_apply_space()

	var elsewhere := _add_bus(&"Elsewhere", &"World")
	var far := AudioEffectReverb.new()
	far.dry = 0.9
	far.wet = 0.45
	far.room_size = 0.8
	far.damping = 0.55
	far.hipass = 0.05
	far.predelay_msec = 32.0
	far.predelay_feedback = 0.0
	AudioServer.add_bus_effect(elsewhere, far)

	_foley_gain = _add_gain(_add_bus(&"Foley", &"World"))
	_add_bus(&"Head")
	_air_gains = [_add_gain(_add_bus(&"Body"))]
	_outside_bus = _add_bus(&"Outside")
	_outside_filter = AudioEffectLowPassFilter.new()
	_outside_filter.cutoff_hz = 20000.0
	AudioServer.add_bus_effect(_outside_bus, _outside_filter)
	_air_gains.append(_add_gain(_outside_bus))
	_add_bus(&"Dread")


func _add_bus(bus_name: StringName, send: StringName = &"Master") -> int:
	var idx := AudioServer.bus_count
	AudioServer.add_bus(idx)
	AudioServer.set_bus_name(idx, bus_name)
	AudioServer.set_bus_send(idx, send)
	return idx


## A bus's own volume jumps from block to block; an Amplify effect ramps.
func _add_gain(bus: int) -> AudioEffectAmplify:
	var gain := AudioEffectAmplify.new()
	AudioServer.add_bus_effect(bus, gain)
	return gain


# ------------------------------------------------------------ takes

## ResourceLoader, not DirAccess: an exported build no longer holds the .wav
## files, only what they were imported to, and only the loader knows the names.
func _load_takes() -> void:
	var found := {}   # StringName -> { take number -> path }
	for file in ResourceLoader.list_directory(AUDIO_DIR):
		if not file.get_extension().to_lower() in ["wav", "ogg", "mp3"]:
			continue
		var base := file.get_basename()
		var take := 1
		var cut := base.rfind("_")
		if not CLIPS.has(StringName(base)) and cut > 0 and base.substr(cut + 1).is_valid_int():
			take = base.substr(cut + 1).to_int()
			base = base.left(cut)
		var clip := StringName(base)
		if not CLIPS.has(clip):
			push_warning("Sfx: %s belongs to no clip" % file)
			continue
		if not found.has(clip):
			found[clip] = {}
		found[clip][take] = AUDIO_DIR + file
	for clip in CLIPS:
		if not found.has(clip):
			push_warning("Sfx: missing clip %s%s.wav" % [AUDIO_DIR, clip])
			continue
		var numbers: Array = found[clip].keys()
		numbers.sort()
		var takes: Array[AudioStream] = []
		for n: int in numbers:
			var s := load(found[clip][n]) as AudioStream
			if s == null:
				continue
			if String(clip).ends_with("_loop"):
				_make_seamless(s)
			takes.append(s)
		_takes[clip] = takes


func _make_seamless(s: AudioStream) -> void:
	if s is AudioStreamWAV:
		var wav := s as AudioStreamWAV
		wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
		wav.loop_begin = 0
		wav.loop_end = int(wav.get_length() * wav.mix_rate)
	elif s is AudioStreamOggVorbis or s is AudioStreamMP3:
		s.set("loop", true)


## The first take. For players that hold on to one stream (ambience, loops).
func stream(clip: StringName) -> AudioStream:
	var takes: Array = _takes.get(clip, [])
	return takes[0] if not takes.is_empty() else null


func take_count(clip: StringName) -> int:
	return (_takes.get(clip, []) as Array).size()


## A take at random, never the one that played last.
func next_take(clip: StringName) -> AudioStream:
	var takes: Array = _takes.get(clip, [])
	if takes.is_empty():
		return null
	var i := 0
	if takes.size() > 1:
		if _last_take.has(clip):
			i = (int(_last_take[clip]) + rng.randi_range(1, takes.size() - 1)) % takes.size()
		else:
			i = rng.randi_range(0, takes.size() - 1)
	_last_take[clip] = i
	return takes[i]


## From the sounds' own dice, like every other draw made for a sound: a loop starts again when the audio
## thread says so, in real time, and the hunter's next step must not depend on that.
func rpitch(base: float = 1.0, spread: float = 0.08) -> float:
	return base * rng.randf_range(1.0 - spread, 1.0 + spread)


## x = pitch factor, y = level in dB.
func _scatter(clip: StringName) -> Vector2:
	var s: Vector2 = SPREAD.get(clip, SPREAD_DEFAULT)
	return Vector2(1.0 + rng.randf_range(-s.x, s.x), rng.randf_range(-s.y, s.y))


# ------------------------------------------------------------ playing

## Non-positional sound (the player's own body, UI).
func play(clip: StringName, volume_db: float = 0.0, pitch: float = 1.0) -> void:
	var s := next_take(clip)
	if s == null:
		return
	var p := _free_voice()
	var scatter := _scatter(clip)
	p.stream = s
	p.bus = &"Head" if IN_THE_HEAD.has(clip) else &"Foley"
	p.volume_db = volume_db + scatter.y
	p.pitch_scale = pitch * scatter.x
	p.play()


## A voice that is not in use, or else the one that started longest ago.
func _free_voice() -> AudioStreamPlayer:
	for p in _pool:
		if not p.playing:
			return p
	_pool_next = (_pool_next + 1) % _pool.size()
	return _pool[_pool_next]


## One-shot positional sound, muffled by doors, walls and floors in the way.
func play_at(clip: StringName, pos: Vector3, volume_db: float = 0.0, pitch: float = 1.0, unit_size: float = 3.0, bus: StringName = &"World") -> void:
	var scene := get_tree().current_scene
	if scene == null or take_count(clip) == 0:
		return
	if clip == &"shriek" or clip == &"stun":
		dread.outcry()
	elif clip == &"settle":
		_settle_on(pos, volume_db, unit_size)
	_voice(scene, clip, pos, volume_db, pitch, unit_size, bus)


func _voice(scene: Node, clip: StringName, pos: Vector3, volume_db: float, pitch: float, unit_size: float, bus: StringName) -> void:
	var air := AIR.has(clip)
	var scatter := _scatter(clip)
	var level := volume_db + scatter.y
	var hear := _new_reading(pos)
	var at_ear := level + float(hear.db) + (HUSH_DB * dread.hush if air else 0.0)
	if linear_to_db(maxf(Acoustics.voice_gain(at_ear, pos.distance_to(_ear(pos)), unit_size, 3.0, MAX_DISTANCE), 1e-6)) < FAINT_DB:
		return
	var p := AudioStreamPlayer3D.new()
	p.stream = next_take(clip)
	# From another room you hear that room too. (Picked once: moving a voice
	# that is already sounding to another bus pops.)
	p.bus = &"Elsewhere" if bus == &"World" and hear.k > 0.3 else bus
	p.max_distance = MAX_DISTANCE
	p.pitch_scale = pitch * scatter.x
	var e := _add_emitter(p, hear, unit_size)
	e.base_db = level
	e.air = air
	scene.add_child(p)
	p.global_position = pos
	_apply(e)
	p.finished.connect(p.queue_free)
	p.play()


## A looping emitter attached to `parent`. Starts silent; the owner drives volume.
func make_loop(parent: Node3D, clip: StringName, unit_size: float = 3.0, bus: StringName = &"World") -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	p.stream = next_take(clip)
	p.bus = bus
	p.unit_size = unit_size
	p.max_distance = MAX_DISTANCE
	p.volume_db = -80.0
	parent.add_child(p)
	# Several loops in one mouth are one place.
	var hear: Dictionary = {}
	for e in _emitters:
		if e.loop and is_instance_valid(e.player) and e.player.get_parent() == parent:
			hear = e.hear
	if hear.is_empty():
		hear = _new_reading(p.global_position if p.is_inside_tree() else Vector3.ZERO)
	var e := _add_emitter(p, hear, unit_size)
	e.loop = true
	e.owner_muffles = OWNER_MUFFLED.has(clip)
	if clip == &"hum_loop":
		dread.follow(p, hear)
	return p


func _add_emitter(p: AudioStreamPlayer3D, hear: Dictionary, unit_size: float) -> Emitter:
	var e := Emitter.new()
	e.player = p
	e.hear = hear
	e.unit = unit_size
	_emitters.append(e)
	return e


# ------------------------------------------------------------ the building in the way

func _ear(fallback: Vector3) -> Vector3:
	if is_instance_valid(Game.player) and Game.player.is_inside_tree():
		return Game.player.head_position()
	return fallback


## How much the structure between `pos` and the listener muffles a sound:
## { db, cutoff }. At the hunter's mouth you get the live reading of its voice:
## hold on to it and it glides as doors open and walls come between.
func occlusion(pos: Vector3) -> Dictionary:
	for e in _emitters:
		if e.owner_muffles and is_instance_valid(e.player) and (e.hear.pos as Vector3).distance_squared_to(pos) < 0.36:
			return e.hear
	return _new_reading(pos)


func _new_reading(pos: Vector3) -> Dictionary:
	var hear := {"pos": pos, "db": 0.0, "cutoff": Acoustics.CLEAR_HZ, "k": 0.0, "loss": 0.0, "to_db": 0.0, "to_k": 0.0, "checked": -1.0}
	_measure(hear)
	hear.db = hear.to_db
	hear.k = hear.to_k
	hear.cutoff = Acoustics.cutoff_hz(hear.k)
	return hear


func _measure(hear: Dictionary) -> void:
	if Game.graph == null or not is_instance_valid(Game.player):
		return
	var way := Acoustics.path(Game.graph, hear.pos, _ear(hear.pos))
	hear.to_db = way.db
	hear.to_k = way.k
	hear.loss = way.loss
	hear.checked = _clock


func _update_emitters(delta: float) -> void:
	var glide := 1.0 - exp(-delta / 0.12)
	var oldest: Dictionary = {}
	for i in range(_emitters.size() - 1, -1, -1):
		var e := _emitters[i]
		if not is_instance_valid(e.player) or e.player.is_queued_for_deletion():
			_emitters.remove_at(i)
			continue
		if not e.player.is_inside_tree() or not e.player.playing:
			continue
		if e.loop:
			e.hear.pos = e.player.global_position
		if e.hear.get("glided", -1.0) != _clock:
			e.hear.glided = _clock
			e.hear.db = lerpf(e.hear.db, e.hear.to_db, glide)
			e.hear.k = lerpf(e.hear.k, e.hear.to_k, glide)
			e.hear.cutoff = Acoustics.cutoff_hz(e.hear.k)
		if _clock - float(e.hear.checked) >= POLL and (oldest.is_empty() or e.hear.checked < oldest.checked):
			oldest = e.hear
		_apply(e)
	# One question to the room graph per frame is plenty.
	if not oldest.is_empty():
		_measure(oldest)


## Walls are laid on through unit_size (a flat gain), so volume_db stays the owner's.
func _apply(e: Emitter) -> void:
	var p := e.player
	if not e.loop:
		p.volume_db = e.base_db + (linear_to_db(lerpf(1.0, db_to_linear(HUSH_DB), dread.hush)) if e.air else 0.0)
	if not e.owner_muffles:
		p.unit_size = e.unit * db_to_linear(e.hear.db)
		p.attenuation_filter_cutoff_hz = e.hear.cutoff
	var here := p.global_position
	var gain := Acoustics.voice_gain(p.volume_db, here.distance_to(_ear(here)), p.unit_size, p.max_db, p.max_distance)
	p.attenuation_filter_db = Acoustics.shelf_db(e.hear.k, gain)


# ------------------------------------------------------------ the room you are in

func _follow_room(delta: float) -> void:
	_room_check -= delta
	if _room_check <= 0.0:
		_room_check = 0.12
		if Game.graph != null and is_instance_valid(Game.player):
			_room = Game.graph.room_at(_ear(Vector3.ZERO))
		else:
			_room = &"outside"
	var want := Acoustics.space(Game.graph, _room)
	var step := 1.0 - exp(-delta / 0.35)
	for key: String in _space:
		_space[key] = lerpf(_space[key], want[key], step)
	_apply_space()


func _apply_space() -> void:
	_reverb.room_size = _space.size
	_reverb.damping = _space.damp
	_reverb.wet = _space.wet
	_reverb.predelay_feedback = _space.flutter


## 0 = standing outside, 1 = deep inside. Drives the "cut off" beat at the door.
func set_outside_mix(inside_mix: float, door_open: float) -> void:
	inside = inside_mix
	if _outside_filter == null:
		return
	var cutoff_inside := lerpf(550.0, 3200.0, door_open)
	_outside_filter.cutoff_hz = lerpf(20000.0, cutoff_inside, inside)
	var vol_inside := lerpf(-22.0, -9.0, door_open)
	AudioServer.set_bus_volume_db(_outside_bus, lerpf(0.0, vol_inside, inside))


# ------------------------------------------------------------ settling

## The building never settles the same way twice: after the groan, however many
## cracks and ticks it feels like, from roughly the same beam.
func _settle_on(pos: Vector3, volume_db: float, unit_size: float) -> void:
	var at := _clock + rng.randf_range(0.4, 2.2)
	for i in rng.randi_range(0, 4):
		var clip: StringName = [&"knock", &"knock", &"thud", &"settle"][rng.randi_range(0, 3)]
		_later.append({
			"at": at, "clip": clip, "unit": unit_size,
			"pos": pos + Vector3(rng.randf_range(-1.5, 1.5), rng.randf_range(-0.3, 0.1), rng.randf_range(-1.5, 1.5)),
			"db": volume_db - rng.randf_range(4.0, 13.0),
			"pitch": rng.randf_range(0.42, 0.8),
		})
		at += rng.randf_range(0.12, 1.6)


func _play_later() -> void:
	for i in range(_later.size() - 1, -1, -1):
		var d := _later[i]
		if _clock < d.at:
			continue
		_later.remove_at(i)
		var scene := get_tree().current_scene
		# Not while it is listening. The building waits with you.
		if scene != null and is_instance_valid(Game.player) and dread.hush < 0.3:
			_voice(scene, d.clip, d.pos, d.db, d.pitch, d.unit, &"World")
