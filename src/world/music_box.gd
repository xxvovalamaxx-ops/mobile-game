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
## It is old. Towards the end the tune drags, a pin catches and the drum stands, or the
## same note comes three times; then it gives out, sometimes in the middle of a phrase.
## And sometimes, when you have begun to listen to the silence, there is one more note.
## All of it is thrown anew each time, so nobody can count on when it is over.
##
## The hunter comes to this sound without hunting. Nothing here or there says why.

const NOTCHES := 3
const NOTCH := PI * 0.5             ## how far the key turns for one
const BARS_A_NOTCH := 2             ## the loop has 8 bars of 6/8; three notches are the six before the run-down
const LOOP_BARS := 8
const RUNDOWN_AT := 15.27           ## seconds into the loop: from here music_box_stop goes on, at the same pitch and level
const LOOP_SECONDS := 20.26
## Where notes begin in the loop, for a pin to catch on. The low F at 5.49 is the worn tooth.
const NOTES: Array[float] = [0.34, 0.86, 1.30, 1.74, 2.17, 2.60, 3.03, 3.47, 3.90, 4.49, 5.09, 5.49, 5.90, 6.31, 6.72, 7.18, 7.56, 8.01, 8.46, 8.90,
	10.17, 10.69, 11.11, 11.53, 11.92, 12.35, 12.70, 13.17, 13.54, 13.97, 14.40]
## The one that may come after a silence is one of these. None of them is an F: the tune ends one note short,
## and nobody ever plays that note, not the box and not the one who hums.
const AFTER: Array[float] = [0.86, 1.30, 2.17, 2.60, 3.47, 5.90, 8.01, 8.90, 10.17, 11.53, 13.54, 14.40]
const LOUDNESS := 46.0              ## thin, but nothing else in the building sounds like it
const WIND_LOUDNESS := 9.0
const CALL_EVERY := 0.4             ## seconds between two times it asks who is listening
const SETTLE := 0.45                ## and from letting go of the key to the first note
const VOLUME := -3.0
const TIRED_DB := 2.0               ## and so much softer when the spring is all but down
const TIRED_BARS := 2.6             ## how much of the tune, before it runs down, the spring is already weak
const BEATS := 6                    ## to a bar
const HUSH := Vector2(1.1, 2.7)     ## seconds before the note that nobody expected: shorter than Hunter.TUNE_SILENCE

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
var _hush := 0.0                    ## and of silence, before
var _ring := 0.0                    ## the last note
var dice := RandomNumberGenerator.new()
var _slow := 0.0                    ## how much slower it goes at the very end
var _catches: Array[float] = []     ## where a pin will catch: seconds of tune still to go
var _stuck := 0.0                   ## seconds until it comes free
var _again := 0                     ## times the same note is still to come
var _note := 0.0                    ## where in the clip that note begins,
var _beat_left := 0.0               ## and how long until it comes again
var _end: AudioStreamPlayer3D       ## the run-down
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
	_end = Sfx.make_loop(self, &"music_box_stop", 2.5)
	_wind = Sfx.make_loop(self, &"music_box_wind", 1.6)
	_wait = 1.0
	_key.show_turned(notches)


## It went into a pack, or the run is over. The lid is shut on whatever is left.
func _exit_tree() -> void:
	if notches > 0:      # (an empty one, cleared away while a saved run is put back, has nothing to say)
		kept = notches


## The key is being held: nothing inside can move.
func hold() -> void:
	if not over():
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


## There is something to hear.
func sounding() -> bool:
	return playing or _ending > 0.0 or _ring > 0.0


## Nothing more will come of it, not even one note.
func over() -> bool:
	return not sounding() and _hush <= 0.0


## Seconds a bar takes when the spring is fresh.
func _bar() -> float:
	return _notch_seconds() / BARS_A_NOTCH


func _notch_seconds() -> float:
	var whole := _tune.stream.get_length() if _tune != null and _tune.stream != null else LOOP_SECONDS
	return whole / LOOP_BARS * BARS_A_NOTCH


func _start() -> void:
	playing = true
	_left = _notch_seconds() * notches
	_call = 0.0
	_slow = dice.randf_range(0.12, 0.30)
	_catches.clear()
	for i in dice.randi_range(1, 3):
		_catches.append(dice.randf_range(0.15, minf(_left * 0.7, _bar() * TIRED_BARS)))
	_catches.sort()
	if _tune.stream != null:
		# Come in so far before the run-down that it follows in time.
		_tune.volume_db = VOLUME
		_tune.pitch_scale = 1.0
		_tune.play(maxf(RUNDOWN_AT - _left, 0.0))


func _run_down() -> void:
	playing = false
	notches = 0
	_tune.stop()
	_ending = 3.0
	if _end.stream != null:
		_end.volume_db = VOLUME - TIRED_DB
		_end.pitch_scale = 1.0 - _slow
		_end.play()
		_ending = maxf(_end.stream.get_length() - 1.5, 0.1)
	if dice.randf() < 0.5:      # it does not get to the end of the phrase
		_ending *= dice.randf_range(0.30, 0.75)


## A pin has caught on a tooth of the comb.
func _catch() -> void:
	if dice.randf() < 0.45 or _tune.stream == null:
		_stuck = dice.randf_range(0.28, 1.0)      # and the drum stands
		_tune.stream_paused = true
	else:
		_again = dice.randi_range(2, 4)            # and slips, and catches again
		var at := _tune.get_playback_position()
		_note = NOTES[0]
		for t in NOTES:
			if t <= at + 0.05:
				_note = t
		_beat_left = 0.0


func _unstick() -> void:
	_stuck = 0.0
	_again = 0
	_tune.stream_paused = false


func _silence() -> void:
	playing = false
	_unstick()
	_ending = 0.0
	_hush = 0.0
	_ring = 0.0
	_left = 0.0
	_tune.stop()
	_end.stop()


## The spring, a tooth at a time. Gives how fast the drum is turning.
func _play_on(delta: float) -> float:
	if _stuck > 0.0:
		_stuck -= delta
		if _stuck <= 0.0:
			_unstick()
		return 0.0
	var weak := 1.0 - clampf(_left / (_bar() * TIRED_BARS), 0.0, 1.0)
	var pace := 1.0 - _slow * weak * weak
	if _again > 0:
		_beat_left -= delta
		if _beat_left <= 0.0:
			_again -= 1
			if _again > 0:
				_tune.play(_note)
				_tune.pitch_scale = pace * dice.randf_range(0.97, 1.0)
				_tune.volume_db = VOLUME - 4.0 * dice.randf()
				_beat_left = _bar() / BEATS * dice.randf_range(1.0, 2.4)
			else:
				_tune.volume_db = VOLUME
		return 0.15
	_left -= delta * pace
	_tune.pitch_scale = pace
	_tune.volume_db = VOLUME - TIRED_DB * weak
	if not _catches.is_empty() and _left <= _catches[-1]:
		_catches.pop_back()
		_catch()
	return pace


## After the spring: the last bars, and what may come when they are gone.
func _ring_out(delta: float) -> float:
	if _ending > 0.0:
		_ending -= delta * _end.pitch_scale
		_end.pitch_scale = maxf(_end.pitch_scale - delta * 0.012, 0.5)
		if _ending <= 0.0 and dice.randf() < 0.6:
			_hush = dice.randf_range(HUSH.x, HUSH.y)
		return 0.5 * _end.pitch_scale
	if _end.playing and _end.volume_db > -60.0:      # the comb goes on ringing for a moment
		_end.volume_db -= delta * 60.0
		if _end.volume_db <= -60.0:
			_end.stop()
	if _hush > 0.0:
		_hush -= delta
		if _hush <= 0.0:
			_ring = 1.6
			if _tune.stream != null:
				_tune.pitch_scale = (1.0 - _slow) * 0.92
				_tune.volume_db = VOLUME - 4.0
				_tune.play(AFTER[dice.randi() % AFTER.size()])
			return 1.0
	elif _ring > 0.0:
		_ring -= delta
		if _ring < 1.6 - _bar() / BEATS * 0.8:      # one note, not the next
			_tune.volume_db -= delta * 70.0
		if _ring <= 0.0:
			_tune.stop()
	return 0.0


func _physics_process(delta: float) -> void:
	if _wind_left > 0.0:
		_wind_left -= delta
		if _wind_left <= 0.0:
			_wind.stop()
	if _key.held:
		return
	var pace := 0.0
	if playing:
		pace = _play_on(delta)
		notches = clampi(ceili(_left / _notch_seconds()), 0, NOTCHES)
		_key.show_turned(_left / _notch_seconds())
		if _left <= 0.0:
			_run_down()
	elif notches == 0:
		pace = _ring_out(delta)
	else:
		# Set down and lying still, it takes up where it left off.
		_wait -= delta
		if _wait <= 0.0 and body.linear_velocity.length() < 0.3:
			_start()
	if not sounding():
		return
	if _turned != null:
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
