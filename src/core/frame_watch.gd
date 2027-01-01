class_name FrameWatch
extends Node
## A watch on one frame: how long it took from one picture to the next, how much of that the game was thinking
## (creature, things, sounds, and telling the graphics chip what to draw), and how long the graphics chip drew.
## Waiting for the chip or for the screen is in neither. It exists only while somebody wants to know.

signal frame(whole: float, thinking: float, picture: float)      ## in ms; a picture of 0: this phone does not say

const PACE := 1000.0 / 30.0      # ms for one picture, where nothing else is set

static var _watching := 0

var _began := 0         # when this frame's thinking began,
var _last := 0          # and the frame before it
var _thought := 0.0


func _init() -> void:
	name = "FrameWatch"
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_priority = -4000             # before anything else has had its turn
	process_physics_priority = -4000


func _enter_tree() -> void:
	_watching += 1
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	RenderingServer.frame_pre_draw.connect(_thinking_done)


func _exit_tree() -> void:
	_watching -= 1
	RenderingServer.frame_pre_draw.disconnect(_thinking_done)
	if _watching <= 0:
		RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), false)


func _physics_process(_delta: float) -> void:
	if _began == 0:
		_began = Time.get_ticks_usec()


func _process(_delta: float) -> void:
	# The clock, not delta: the engine smooths delta, and a hitch is what we are after.
	var now := Time.get_ticks_usec()
	if _last > 0:
		var view := get_viewport().get_viewport_rid()
		var whole := (now - _last) / 1000.0
		# What the server says is of a frame or two ago: near enough.
		var telling := RenderingServer.viewport_get_measured_render_time_cpu(view) + RenderingServer.get_frame_setup_time_cpu()
		frame.emit(whole, minf(_thought + telling, whole), RenderingServer.viewport_get_measured_render_time_gpu(view))
	_last = now
	if _began == 0:
		_began = now


func _thinking_done() -> void:
	if _began > 0:
		_thought = (Time.get_ticks_usec() - _began) / 1000.0
	_began = 0


## Milliseconds there are for one picture.
static func pace() -> float:
	return 1000.0 / Engine.max_fps if Engine.max_fps > 0 else PACE


## What holds the game back, in plain words, from the three averages.
static func verdict(whole: float, thinking: float, picture: float, there_are: float) -> String:
	var told := picture > 0.0
	var drawing := "the picture %.0f ms" % picture if told else "this phone does not say how long the picture takes"
	if whole <= there_are * 1.12:
		return "nothing holds it back: %s, thinking %.0f ms, and there are %.0f" % [drawing, thinking, there_are]
	if thinking >= (picture if told else whole * 0.7):
		return "THINKING holds it back (creature, things, sounds): %.0f ms; %s" % [thinking, drawing]
	if told and maxf(picture, thinking) < whole * 0.6:
		return "neither: %s, thinking %.0f ms, the rest is waiting" % [drawing, thinking]
	return "THE PICTURE holds it back: %s, thinking %.0f ms" % [("%.0f ms" % picture) if told else "about %.0f ms" % (whole - thinking), thinking]
