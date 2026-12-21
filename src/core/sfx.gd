extends Node
## Sound playback and bus setup (autoload "Sfx").
## Every clip in assets/audio is a synthesized placeholder made by
## tools/gen_audio.py. Replace a file with a real recording of the same name
## and the game picks it up.

const AUDIO_DIR := "res://assets/audio/"
const CLIPS: Array[StringName] = [
	&"step_tile", &"step_leaves", &"step_glass", &"step_water", &"hunter_step",
	&"creak_loop", &"thud", &"latch", &"rattle", &"unlock",
	&"screech_loop", &"pop", &"slide_loop",
	&"hum_loop", &"nails_loop", &"breath_loop", &"shriek", &"stun",
	&"heartbeat", &"flashlight_click", &"pickup", &"whoosh", &"caught",
	&"drip", &"room_tone_loop", &"outside_loop", &"glass_smash", &"clunk", &"paper",
	&"tin", &"clink", &"knock", &"scrape", &"settle", &"gust", &"rustle",
]

var _streams: Dictionary = {}
var _pool: Array[AudioStreamPlayer] = []
var _pool_next := 0
var _outside_filter: AudioEffectLowPassFilter
var _outside_bus := -1


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_setup_buses()
	for clip in CLIPS:
		_load_clip(clip)
	for i in 8:
		var p := AudioStreamPlayer.new()
		p.bus = &"Body"
		add_child(p)
		_pool.append(p)


func _setup_buses() -> void:
	if AudioServer.get_bus_index(&"World") != -1:
		return
	var world := _add_bus(&"World")
	var reverb := AudioEffectReverb.new()
	reverb.room_size = 0.62
	reverb.damping = 0.45
	reverb.wet = 0.2
	reverb.dry = 1.0
	reverb.hipass = 0.15
	AudioServer.add_bus_effect(world, reverb)
	_outside_bus = _add_bus(&"Outside")
	_outside_filter = AudioEffectLowPassFilter.new()
	_outside_filter.cutoff_hz = 20000.0
	AudioServer.add_bus_effect(_outside_bus, _outside_filter)
	_add_bus(&"Body")


func _add_bus(bus_name: StringName) -> int:
	var idx := AudioServer.bus_count
	AudioServer.add_bus(idx)
	AudioServer.set_bus_name(idx, bus_name)
	AudioServer.set_bus_send(idx, &"Master")
	return idx


func _load_clip(clip: StringName) -> void:
	var path := AUDIO_DIR + String(clip) + ".wav"
	if not ResourceLoader.exists(path):
		push_warning("Sfx: missing clip %s" % path)
		return
	var s := load(path) as AudioStream
	if s is AudioStreamWAV and String(clip).ends_with("_loop"):
		var wav := s as AudioStreamWAV
		wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
		wav.loop_begin = 0
		wav.loop_end = int(wav.get_length() * wav.mix_rate)
	_streams[clip] = s


func stream(clip: StringName) -> AudioStream:
	return _streams.get(clip)


func rpitch(base: float = 1.0, spread: float = 0.08) -> float:
	return base * randf_range(1.0 - spread, 1.0 + spread)


## Non-positional sound (the player's own body, UI).
func play(clip: StringName, volume_db: float = 0.0, pitch: float = 1.0) -> void:
	var s := stream(clip)
	if s == null:
		return
	var p := _pool[_pool_next]
	_pool_next = (_pool_next + 1) % _pool.size()
	p.stream = s
	p.volume_db = volume_db
	p.pitch_scale = pitch
	p.play()


## One-shot positional sound, muffled by doors, walls and floors in the way.
func play_at(clip: StringName, pos: Vector3, volume_db: float = 0.0, pitch: float = 1.0, unit_size: float = 3.0, bus: StringName = &"World") -> void:
	var s := stream(clip)
	var scene := get_tree().current_scene
	if s == null or scene == null:
		return
	var p := AudioStreamPlayer3D.new()
	p.stream = s
	p.bus = bus
	p.unit_size = unit_size
	p.max_distance = 45.0
	p.pitch_scale = pitch
	var occ := occlusion(pos)
	p.volume_db = volume_db + occ.db
	p.attenuation_filter_cutoff_hz = occ.cutoff
	scene.add_child(p)
	p.global_position = pos
	p.finished.connect(p.queue_free)
	p.play()


## A looping emitter attached to `parent`. Starts silent; the owner drives volume.
func make_loop(parent: Node3D, clip: StringName, unit_size: float = 3.0, bus: StringName = &"World") -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	p.stream = stream(clip)
	p.bus = bus
	p.unit_size = unit_size
	p.max_distance = 45.0
	p.volume_db = -80.0
	parent.add_child(p)
	return p


## How much the structure between `pos` and the listener muffles a sound.
func occlusion(pos: Vector3) -> Dictionary:
	if Game.graph == null or Game.player == null:
		return {"db": 0.0, "cutoff": 20500.0}
	var s := Game.graph.sound_loss(pos, Game.player.head_position())
	var structural: float = s.structural
	return {
		"db": -structural * 0.5,
		"cutoff": lerpf(20500.0, 700.0, clampf(structural / 32.0, 0.0, 1.0)),
	}


## 0 = standing outside, 1 = deep inside. Drives the "cut off" beat at the door.
func set_outside_mix(inside: float, door_open: float) -> void:
	if _outside_filter == null:
		return
	var cutoff_inside := lerpf(550.0, 3200.0, door_open)
	_outside_filter.cutoff_hz = lerpf(20000.0, cutoff_inside, inside)
	var vol_inside := lerpf(-22.0, -9.0, door_open)
	AudioServer.set_bus_volume_db(_outside_bus, lerpf(0.0, vol_inside, inside))
