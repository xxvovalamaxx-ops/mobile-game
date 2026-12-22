class_name MusicBox
extends Node3D
## The works of the music box on the dressing table. Hangs on a Loose, so the box
## itself is matter like anything else: it can be lifted, dropped, put in the pack,
## thrown, and set down in another room.
##
## Turn the key (tap it, or twist it with the thumb) up to three notches. Let go and
## it plays until the spring has run down. Shut in a pack the spring keeps what it
## has, and goes on when the box is set down again.
##
## The hunter comes to this sound without hunting. Nothing here or there says why.

const NOTCHES := 3
const NOTCH := PI * 0.5             ## how far the key turns for one
const BARS_A_NOTCH := 2             ## the loop has 12 bars; the run-down begins with the ninth
const LOOP_BARS := 12
const RUNDOWN_FROM := 8
const LOUDNESS := 46.0              ## thin, but nothing else in the building sounds like it
const WIND_LOUDNESS := 9.0
const CALL_EVERY := 0.4             ## seconds between two times it asks who is listening
const SETTLE := 0.45                ## and from letting go of the key to the first note
const VOLUME := -3.0

## The one spring there is: what is left in it while the box is in somebody's pack.
static var kept := 0

var notches := 0                    ## wound and not yet played
var playing := false
var body: Loose

var _key: Winder
var _turned: Node3D                 ## what the works turn: the drum, and the figure on the lid
var _tune: AudioStreamPlayer3D
var _wind: AudioStreamPlayer3D
var _wind_left := 0.0
var _left := 0.0                    ## seconds of tune before the run-down
var _ending := 0.0                  ## seconds of run-down left
var _wait := 0.0
var _call := 0.0


## Put the works into a box that is lying about.
static func fit(l: Loose) -> MusicBox:
	var m := MusicBox.new()
	m.name = "MusicBox"
	m.body = l
	m.notches = kept
	kept = 0
	l.add_child(m)
	return m


func _ready() -> void:
	_key = Winder.new()
	_key.box = self
	# The key is in the front, so what it turns about points out at you.
	var stem := Node3D.new()
	stem.name = "Stem"
	stem.position = Vector3(0.0, -body.size.y * 0.5 + 0.030, body.size.z * 0.5)
	stem.rotation.x = PI * 0.5
	add_child(stem)
	stem.add_child(_key)
	_turned = body.find_child("turns", true, false) as Node3D
	_tune = Sfx.make_loop(self, &"music_box_loop", 2.5)
	_wind = Sfx.make_loop(self, &"music_box_wind", 1.6)
	_wait = 1.0
	_key.show_turned(notches)


## It went into a pack, or the run is over. The lid is shut on whatever is left.
func _exit_tree() -> void:
	kept = notches


## The key is being held: nothing inside can move.
func hold() -> void:
	if playing or _ending > 0.0:
		notches = clampi(ceili(_left / _notch_seconds()), 0, NOTCHES)
		_silence()


## One click of the ratchet. False when the spring will take no more.
func wind() -> bool:
	if notches >= NOTCHES:
		return false
	_wind_left = 1.0
	if _wind.stream != null:
		_wind.volume_db = -8.0
		_wind.play(fmod(notches * 1.03, maxf(_wind.stream.get_length() - 1.0, 0.01)))
	notches += 1
	NoiseBus.emit_noise(global_position, WIND_LOUDNESS, &"wind", body, true)
	Game.vibrate(14, 0.35)
	return true


func let_go() -> void:
	_wait = SETTLE


## True from the first note until the last has rung out.
func sounding() -> bool:
	return playing or _ending > 0.0


func _notch_seconds() -> float:
	var whole := _tune.stream.get_length() if _tune != null and _tune.stream != null else 22.0
	return whole / LOOP_BARS * BARS_A_NOTCH


func _start() -> void:
	playing = true
	_left = _notch_seconds() * notches
	_call = 0.0
	if _tune.stream != null:
		# Come in so many bars before the ninth that the run-down follows in time.
		_tune.volume_db = VOLUME
		_tune.play(_tune.stream.get_length() * float(RUNDOWN_FROM - notches * BARS_A_NOTCH) / LOOP_BARS)


func _run_down() -> void:
	playing = false
	notches = 0
	_tune.stop()
	Sfx.play_at(&"music_box_stop", global_position, VOLUME, 1.0, 2.5)
	var last := Sfx.stream(&"music_box_stop")
	_ending = maxf(last.get_length() - 1.5, 0.1) if last != null else 3.0


func _silence() -> void:
	playing = false
	_ending = 0.0
	_left = 0.0
	_tune.stop()


func _physics_process(delta: float) -> void:
	if _wind_left > 0.0:
		_wind_left -= delta
		if _wind_left <= 0.0:
			_wind.stop()
	if _key.held:
		return
	if playing:
		_left -= delta
		notches = clampi(ceili(_left / _notch_seconds()), 0, NOTCHES)
		_key.show_turned(_left / _notch_seconds())
		if _left <= 0.0:
			_run_down()
	elif _ending > 0.0:
		_ending -= delta
	elif notches > 0:
		# Set down and lying still, it takes up where it left off.
		_wait -= delta
		if _wait <= 0.0 and body.linear_velocity.length() < 0.3:
			_start()
	if not sounding():
		return
	if _turned != null:
		var pace := 1.0 if playing else clampf(_ending / 9.0, 0.0, 1.0)
		_turned.rotate_object_local(Vector3.UP, delta * 1.1 * pace)
	_call -= delta
	if _call <= 0.0:
		_call = CALL_EVERY
		if Game.hunter != null and is_instance_valid(Game.hunter):
			Game.hunter.hear_tune(global_position, LOUDNESS)


## The winding key. A Draggable, so a thumb can twist it like any other thing that
## turns; a short tap is one notch.
class Winder extends Draggable:
	var box: MusicBox
	var _since := 0.0
	var _done := 0              ## notches given since it was taken hold of
	var _from := 0.0

	func _init() -> void:
		mode = Mode.HINGE
		display_name = "Winding key"
		material = &"metal"
		solid = false
		leaf_size = Vector3(0.032, 0.02, 0.012)
		max_value = NOTCH * NOTCHES
		quiet_speed = 99.0      # its only sound is the ratchet
		coast = 0.0
		loop_clip = &"music_box_wind"
		var shape := SphereShape3D.new()      # a thumb is bigger than a key
		shape.radius = 0.034
		var cs := CollisionShape3D.new()
		cs.shape = shape
		cs.position.y = 0.016
		add_child(cs)
		var look := BedKit.piece("music_box_key")
		if look != null:
			add_child(look)

	func begin_grab(world_point: Vector3, has_key: bool) -> bool:
		if not super(world_point, has_key):
			return false
		box.hold()
		value = box.notches * NOTCH
		_from = value
		_since = 0.0
		_done = 0
		return true

	func end_grab() -> void:
		if _since < 0.35 and _done == 0 and absf(value - _from) < NOTCH * 0.5:
			box.wind()
		super()
		show_turned(box.notches)
		box.let_go()

	func _physics_process(delta: float) -> void:
		# The ratchet only lets it go one way.
		min_value = value
		super(delta)
		if held:
			_since += delta
			while value >= (box.notches + 1) * NOTCH - 0.02 and box.wind():
				_done += 1

	func show_turned(turns: float) -> void:
		min_value = 0.0
		value = clampf(turns * NOTCH, 0.0, max_value)
		_apply()
