class_name CameraMotion
extends RefCounted
## What carrying a head about on a body does to the view: the weight of each
## step, the lean into a turn, the settle when you stop, and breathing.
##
## Everything here is small on purpose. People play this on a phone at arm's
## length: past about three centimetres or one degree it stops being a body
## and starts being a boat. LIMIT_* hold whatever the parts add up to.

const AMOUNT := 1.0                     # one dial for all of it
const LIMIT_MOVE := 0.034               # metres
const LIMIT_TILT := 0.017               # radians, about one degree

## Speed, then for that gait: how far the head rises and falls, how far it
## shifts over the standing foot, how much it rolls with it, and how hard a
## foot lands. Creeping sways, running pounds.
const GAITS := [
	[0.0, 0.0, 0.0, 0.0, 0.0],
	[0.7, 0.0045, 0.0065, 0.0022, 0.012],     # creep
	[1.35, 0.0075, 0.0075, 0.0026, 0.03],
	[2.5, 0.0125, 0.0070, 0.0030, 0.07],      # walk
	[3.9, 0.0195, 0.0095, 0.0044, 0.15],      # run
]
const CROUCH := [1.0, 1.7, 1.8, 0.6]          # low down it is all hips: more sway, softer feet

var move := Vector3.ZERO      # camera offset, metres
var tilt := Vector3.ZERO      # pitch, yaw, roll, radians
var breath_rate := 0.0        # breaths a second right now (tests read this)
var winded := 0.0             # 0 rested .. 1 out of breath

var _gait := PackedFloat32Array([0.0, 0.0, 0.0, 0.0])
var _side := 1.0              # which foot is down
var _dip := 0.0               # the knees: a spring the steps and landings push on
var _dip_speed := 0.0
var _nod := 0.0               # and the neck, which starting and stopping push on
var _nod_speed := 0.0
var _roll := 0.0
var _breath := 0.0


## A foot came down.
func step() -> void:
	_side = -_side
	_dip_speed -= _gait[3]


## Dropped off something and landed at `speed` m/s.
func land(speed: float) -> void:
	_dip_speed -= clampf(speed * 0.09, 0.0, 0.55)
	_nod_speed -= clampf(speed * 0.02, 0.0, 0.1)


## `phase` is how far into the current stride (0..1), `push` the forward
## acceleration, `strafe` the sideways speed, `fear` how close it is (0..1).
func update(delta: float, phase: float, speed: float, crouched: float, turn: float, push: float, strafe: float, fear: float) -> void:
	delta = minf(delta, 0.05)
	var ease_in := 1.0 - exp(-delta * 7.0)
	for i in 4:
		_gait[i] = lerpf(_gait[i], _gait_at(speed, i + 1) * lerpf(1.0, CROUCH[i], crouched), ease_in)

	# Lowest just after a foot lands, highest as the body passes over it, and
	# always leaning over the foot that carries it.
	var swing := sin(PI * phase) * _side
	var rise := -cos(TAU * (phase - 0.1)) * _gait[0]

	for i in 2:      # half steps: a phone at 30 fps must not make the springs ring
		var h := delta * 0.5
		_dip_speed -= (_dip * 330.0 + _dip_speed * 21.0) * h
		_dip += _dip_speed * h
		# Weight thrown forward by stopping, back by setting off.
		_nod_speed -= (_nod * 150.0 + _nod_speed * 13.5 + clampf(push, -16.0, 16.0) * -0.055) * h
		_nod += _nod_speed * h

	var going := clampf(speed / 2.5, 0.0, 1.0)
	var lean := clampf(-turn * 0.0045, -0.009, 0.009) * lerpf(0.45, 1.0, going) - strafe * 0.0016
	_roll = lerpf(_roll, lean, 1.0 - exp(-delta * 6.0))

	var depth := lerpf(1.0, 0.25, going) * (1.0 + winded * 0.9 + fear * 0.25)
	var air := sin(TAU * _breath) + 0.22 * sin(TAU * 2.0 * _breath + 0.6)

	move = Vector3(swing * _gait[1], rise + _dip + air * 0.0026 * depth, 0.0) * AMOUNT
	move = move.limit_length(LIMIT_MOVE)
	tilt = Vector3(_nod + _dip * 0.16 + air * 0.0011 * depth, sin(TAU * _breath * 1.0 + 1.9) * 0.0006 * depth, _roll - swing * _gait[2]) * AMOUNT
	tilt = tilt.limit_length(LIMIT_TILT)


## Breath: slow at rest, quicker after a run, quick and shallow in fear. It goes
## on whether or not the view shows it. True at the moment a breath is let out.
func breathe(delta: float, speed: float, fear: float) -> bool:
	delta = minf(delta, 0.05)
	winded = move_toward(winded, 1.0 if speed > 3.0 else 0.0, delta * (0.2 if speed > 3.0 else 0.11))
	breath_rate = lerpf(0.2, 0.44, maxf(winded, fear)) + 0.1 * fear * winded
	var before := _breath
	_breath = fmod(_breath + delta * breath_rate, 1.0)
	return before < 0.5 and _breath >= 0.5


func still() -> void:
	move = Vector3.ZERO
	tilt = Vector3.ZERO


static func _gait_at(speed: float, what: int) -> float:
	for i in range(1, GAITS.size()):
		if speed <= float(GAITS[i][0]):
			return lerpf(GAITS[i - 1][what], GAITS[i][what], inverse_lerp(GAITS[i - 1][0], GAITS[i][0], speed))
	return GAITS[GAITS.size() - 1][what]
