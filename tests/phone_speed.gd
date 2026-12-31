extends Node
## How fast the full game draws on a phone-sized graphics chip: this PC has one beside its big card. Same picture as a phone would get: the phone's own
## number of dots, nothing left out. Milliseconds are those the graphics chip itself reports, so the rest of the PC does not count.
##
##   godot --gpu-index 1 --rendering-method mobile --audio-driver Dummy res://tests/phone_speed.tscn -- --skip-intro [--extras=heavens --hour=10] [--phone=s21]
##
## The chip (2 RDNA2 units, about 0.56 teraflops) is weaker than an iPhone 12's: a floor, not a forecast. It has no tiles, so what a phone saves or
## loses by drawing in tiles does not show here. It says nothing about heat.

const PHONES := {"iphone12": Vector2i(2532, 1170), "s21": Vector2i(2400, 1080)}
const PLACES := [
	["street", Vector3(4.5, 0.05, 19.6), 0.0, 0.02],
	["lobby", Vector3(4.5, 0.05, 13.2), 0.0, 0.0],
	["corridor", Vector3(1.2, 0.05, 6.4), -PI * 0.5, -0.05],
	["kitchen", Vector3(10.0, 0.05, 9.4), PI * 1.25, -0.05],
	["exam", Vector3(4.2, 0.05, 3.6), 0.6, -0.05],
	["upper hall", Vector3(1.0, 3.25, 6.3), -PI * 0.5, -0.02],
	["ward", Vector3(4.6, 3.25, 3.4), 0.9, -0.1],
	["living room", Vector3(14.6, 3.25, 9.0), 2.4, -0.05],
]
const SETTLE := 45
const SAMPLE := 40

var main: Node


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var phone := "iphone12"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--phone="):
			phone = a.get_slice("=", 1)
	var size: Vector2i = PHONES[phone]
	main = load("res://scenes/main.tscn").instantiate()
	# Into a picture of exactly the phone's size, whatever the PC's screen is.
	var box := SubViewport.new()
	box.size = size
	box.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	box.msaa_3d = get_viewport().msaa_3d
	box.anisotropic_filtering_level = get_viewport().anisotropic_filtering_level
	box.positional_shadow_atlas_size = get_viewport().positional_shadow_atlas_size
	box.mesh_lod_threshold = get_viewport().mesh_lod_threshold
	box.audio_listener_enable_3d = true
	for q in 4:
		box.set_positional_shadow_atlas_quadrant_subdiv(q, get_viewport().get_positional_shadow_atlas_quadrant_subdiv(q))
	add_child(box)
	box.add_child(main)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	await _draw(100)
	Game.hunter.set_physics_process(false)
	Game.director.set_physics_process(false)
	var rid := box.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(rid, true)
	print("%s, %s: %d x %d, MSAA %d" % [RenderingServer.get_video_adapter_name(), phone, size.x, size.y, [1, 2, 4, 8][box.msaa_3d]])
	var worst := 0.0
	var sum := 0.0
	for place: Array in PLACES:
		Game.player.place(place[1], place[2])
		Game.player._pitch = place[3]
		Game.player._head.rotation.x = place[3]
		Game.player._set_flashlight(true, true)
		await _draw(SETTLE)
		var ms: Array[float] = []
		for i in SAMPLE:
			await RenderingServer.frame_post_draw
			ms.append(RenderingServer.viewport_get_measured_render_time_gpu(rid))
		ms.sort()
		var mid := ms[SAMPLE / 2]
		worst = maxf(worst, mid)
		sum += mid
		print("  %-12s %6.1f ms  %5.1f a second   %7d triangles %4d draws" % [place[0], mid, 1000.0 / maxf(mid, 0.01),
			RenderingServer.viewport_get_render_info(rid, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME)
			+ RenderingServer.viewport_get_render_info(rid, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW, RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME),
			RenderingServer.viewport_get_render_info(rid, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)
			+ RenderingServer.viewport_get_render_info(rid, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)])
	print("  mean %.1f ms, worst %.1f ms" % [sum / PLACES.size(), worst])
	box.get_texture().get_image().save_jpg("user://phone_speed.jpg", 0.9)
	get_tree().quit()


func _draw(frames: int) -> void:
	for i in frames:
		await RenderingServer.frame_post_draw
