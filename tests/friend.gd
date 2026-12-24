extends Node
## Pictures for the friend test (docs/PIPELINE.md): the spots, directions and hours are drawn by lot and written down before anybody looks, and none is
## left out afterwards because it looks bad. As a player would see it, without the interface.
##
##   godot --rendering-method mobile --resolution 1600x900 res://tests/friend.tscn -- --skip-intro --extras=heavens,fallen --spots=FILE.json --out=DIR
##
## FILE: [[room, x, y, z, yaw, pitch, hour, torch by day], ...]

var main: Node


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var file := ""
	var out := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--spots="):
			file = a.trim_prefix("--spots=")
		elif a.begins_with("--out="):
			out = a.trim_prefix("--out=")
	main = load("res://scenes/main.tscn").instantiate()
	add_child(main)
	await _draw(110)
	Game.hunter.set_physics_process(false)
	Game.director.set_physics_process(false)
	(main.get_node("UI") as CanvasLayer).visible = false
	var spots: Array = JSON.parse_string(FileAccess.get_file_as_string(file))
	var map := Game.player.get_world_3d().navigation_map
	var said := []
	for i in spots.size():
		var s: Array = spots[i]
		# Only where a person can stand: the nearest free floor.
		var at := NavigationServer3D.map_get_closest_point(map, Vector3(s[1], s[2], s[3]))
		if at.distance_to(Vector3(s[1], s[2], s[3])) > 2.0:
			at = Vector3(s[1], s[2], s[3])
		Game.player.place(at + Vector3.UP * 0.03, s[4])
		Game.player._pitch = s[5]
		Game.player._head.rotation.x = s[5]
		var hour: float = s[6]
		var dark := hour < 6.6 or hour > 17.6
		Game.player._set_flashlight(dark or s[7], true)
		if main.real_light != null:
			main.real_light.set_hour(hour)
		for k in 10:
			await get_tree().physics_frame
		await _draw(30)
		if main.real_light != null:
			main.real_light.settle()
		await _draw(30)
		var img := get_viewport().get_texture().get_image()
		img.save_jpg(out.path_join("game_%02d.jpg" % (i + 1)), 0.9)
		said.append("%02d %s %.2f h torch %s at (%.1f %.1f %.1f) yaw %.2f" % [i + 1, s[0], hour, dark or s[7], at.x, at.y, at.z, s[4]])
	var f := FileAccess.open(out.path_join("spots.txt"), FileAccess.WRITE)
	f.store_string("\n".join(said))
	f.close()
	print("friend test: ", spots.size(), " pictures")
	get_tree().quit()


func _draw(frames: int) -> void:
	for i in frames:
		await RenderingServer.frame_post_draw
