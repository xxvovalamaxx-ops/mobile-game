class_name Dread
extends Node
## The sound nobody should notice until it is gone. Two layers under everything:
## one follows Game.tension, one follows how near the hunter is. When its hum
## stops within earshot, all of it (and the air of the building) falls away, and
## what is left is you. Sfx reads `hush` and turns the ambience down with it.

const HUM_ON := -45.0        ## dB: the hunter's hum counts as going...
const HUM_OFF := -62.0       ## ...and as stopped. Far apart, so walls never fake it.
const EARSHOT := 46.0        ## loss at which a hum can no longer be heard
const BED_DB := -13.0
const CLOSE_DB := -15.0

var hush := 0.0              ## 0 = the building breathes, 1 = it is holding its breath
var near := 0.0              ## 0 far .. 1 beside you, through whatever is between

var _hum: AudioStreamPlayer3D
var _hum_hear: Dictionary = {}
var _humming := false
var _depth := 0.0
var _hold := 0.0
var _outcry := 0.0
var _bed: AudioStreamPlayer
var _close: AudioStreamPlayer
var _bed_level := 0.0
var _close_level := 0.0
var _t := 0.0


func _init() -> void:
	name = "Dread"
	# The menu is not haunted: this stops with the game.
	process_mode = Node.PROCESS_MODE_PAUSABLE


func _ready() -> void:
	_bed = _layer(&"dread_loop")
	_close = _layer(&"dread_near_loop")


func _layer(clip: StringName) -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	p.stream = Sfx.stream(clip)
	p.bus = &"Dread"
	p.volume_db = -80.0
	add_child(p)
	return p


## Sfx hands over the hunter's hum and the live reading of how it reaches you.
func follow(hum: AudioStreamPlayer3D, hear: Dictionary) -> void:
	_hum = hum
	_hum_hear = hear
	_humming = false
	hush = 0.0
	_hold = 0.0


## It has cried out: the silence breaks at once, and the hum that ends with the
## cry is not a hum falling quiet.
func outcry() -> void:
	_hold = 0.0
	_outcry = 2.0
	hush = minf(hush, 0.25)


func _process(delta: float) -> void:
	_t += delta
	var loss: float = _hum_hear.get("loss", 200.0) if is_instance_valid(_hum) else 200.0
	near = lerpf(near, clampf(1.0 - loss / 50.0, 0.0, 1.0), 1.0 - exp(-delta / 0.9))
	_listen_for_hum(loss)

	_hold = maxf(0.0, _hold - delta)
	_outcry = maxf(0.0, _outcry - delta)
	var going := _hold > 0.0 and Game.playing()
	# Gone in a fifth of a second, back over several.
	hush = move_toward(hush, _depth if going else 0.0, delta * (5.0 if going else 0.2))

	var live := Sfx.inside * (1.0 - hush) if Game.playing() else 0.0
	# Two slow waves that never line up, so an empty room still shifts its weight.
	var drift := 0.5 + 0.25 * sin(_t * 0.23) + 0.25 * sin(_t * 0.087 + 1.3)
	var bed := maxf(0.05 + 0.09 * drift, pow(clampf(Game.tension, 0.0, 1.0), 0.8) * lerpf(0.8, 1.0, drift)) * live
	var close := near * near * (0.35 + 0.65 * Game.tension) * live
	var quick := 1.0 - exp(-delta / (0.08 if hush > 0.05 and going else 0.7))
	_bed_level = lerpf(_bed_level, bed, quick)
	_close_level = lerpf(_close_level, close, quick)
	_drive(_bed, _bed_level, BED_DB)
	_drive(_close, _close_level, CLOSE_DB)
	_close.pitch_scale = lerpf(0.97, 1.09, Game.tension)


func _listen_for_hum(loss: float) -> void:
	if not is_instance_valid(_hum):
		_humming = false
		return
	if _hum.volume_db > HUM_ON:
		_humming = true
		_hold = 0.0
	elif _humming and _hum.volume_db < HUM_OFF:
		_humming = false
		# A hum you could not hear cannot stop.
		_depth = clampf((EARSHOT - loss) / 18.0, 0.0, 1.0)
		if _depth > 0.15 and _outcry <= 0.0:
			_hold = Sfx.rng.randf_range(7.0, 13.0)


## A layer that cannot be heard is not mixed at all.
func _drive(p: AudioStreamPlayer, level: float, trim_db: float) -> void:
	if p.stream == null:
		return
	if level < 0.002:
		if p.playing:
			p.stop()
		return
	p.volume_db = linear_to_db(level) + trim_db
	if not p.playing:
		p.play(Sfx.rng.randf() * p.stream.get_length())
