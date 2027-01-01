class_name Readout
extends Label
## Numbers over the picture, for the first runs on a real phone: how long a frame takes, what is
## drawn, and how much memory is in use. Off unless switched on in the pause menu ("Numbers"),
## or with `-- --numbers`. While it is off it does nothing at all, and nothing is measured for it.

const EVERY := 0.5          # seconds between two readings
const WINDOW := 2.0         # the worst frame is looked for this far back

var hud: Hud

var _frames: Array[Vector2] = []    # when a frame ended, in seconds, and how long it took, in ms
var _last := 0
var _wait := 0.0
var _watch: FrameWatch
var _whole := 0.0                   # picture to picture, thinking, and the graphics chip: ms, averaged over about a second
var _thinking := 0.0
var _picture := 0.0


func _init(with: Hud = null) -> void:
	hud = with
	name = "Readout"


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_font_size_override(&"font_size", 16)
	add_theme_color_override(&"font_color", Color(1.0, 1.0, 0.72))
	add_theme_color_override(&"font_outline_color", Color.BLACK)
	add_theme_constant_override(&"outline_size", 5)
	Game.settings_changed.connect(_switch)
	_switch()


func _switch() -> void:
	visible = Game.show_numbers
	set_process(visible)
	if visible and _watch == null:
		_watch = FrameWatch.new()
		add_child(_watch)
		_watch.frame.connect(_on_frame)
	elif not visible and _watch != null:
		_watch.free()
		_watch = null
	_whole = 0.0
	_frames.clear()
	_last = 0
	_wait = 0.0
	text = ""


func _process(_delta: float) -> void:
	# The clock, not delta: the engine smooths delta, and a hitch is what we are after.
	var now := Time.get_ticks_usec()
	if _last > 0:
		_frames.append(Vector2(now / 1e6, (now - _last) / 1000.0))
		_wait -= (now - _last) / 1e6
	_last = now
	while not _frames.is_empty() and _frames[0].x < now / 1e6 - WINDOW:
		_frames.pop_front()
	if _wait > 0.0 or _frames.is_empty():
		return
	_wait = EVERY
	text = "\n".join(lines())
	if hud != null:
		position = hud._margin + Vector2(0.0, 60.0)     # under the heartbeat and the noise bar


func _on_frame(whole: float, thinking: float, picture: float) -> void:
	var k := 1.0 if _whole <= 0.0 else 1.0 / 30.0
	_whole = lerpf(_whole, whole, k)
	_thinking = lerpf(_thinking, thinking, k)
	_picture = lerpf(_picture, picture, k)


## [average ms, worst ms] over the last two seconds.
static func frame_times(frames: Array[Vector2]) -> Vector2:
	var total := 0.0
	var worst := 0.0
	for f in frames:
		total += f.y
		worst = maxf(worst, f.y)
	return Vector2(total / maxf(frames.size(), 1.0), worst)


func lines() -> Array[String]:
	var vp := get_viewport()
	var rid := vp.get_viewport_rid()
	var ms := frame_times(_frames)
	var screen := get_window().size
	var itself := "" if Smooth.now == null else "; by itself: " + Smooth.now.tells()
	return [
		FrameWatch.verdict(_whole, _thinking, _picture, FrameWatch.pace()),
		"frame %.1f ms (%.0f fps), worst %.1f ms" % [ms.x, 1000.0 / maxf(ms.x, 0.001), ms.y],
		"drawing: processor %.1f ms, graphics chip %.1f ms" % [
			RenderingServer.viewport_get_measured_render_time_cpu(rid) + RenderingServer.get_frame_setup_time_cpu(),
			RenderingServer.viewport_get_measured_render_time_gpu(rid)],
		"draws %d, triangles %s" % [Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
			String.num_uint64(int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)))],
		"memory: game %.0f MB, graphics %.0f MB" % [Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0,
			Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0],
		"%dx%d at %.2f, MSAA %dx, anisotropy %dx, cap %d%s" % [screen.x, screen.y, vp.scaling_3d_scale,
			[1, 2, 4, 8][vp.msaa_3d], 1 << vp.anisotropic_filtering_level, Engine.max_fps, itself],
	]
