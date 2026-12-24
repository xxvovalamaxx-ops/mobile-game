extends Node
## Finds cracks you can see through: everything outside the building turns pink, a camera turns in every room, and a pink
## dot where the wall is solid to the touch is a hole. Windows and open doors do not count.
##
##   godot --rendering-method mobile --resolution 960x960 res://tests/holes.tscn -- --skip-intro

const EYE := 1.6
const SPOTS := {
	"lobby": [Vector3(2.0, 0, 10.5), Vector3(6.8, 0, 10.5), Vector3(4.5, 0, 13.0)],
	"corridor": [Vector3(1.4, 0, 6.3), Vector3(5.5, 0, 6.4), Vector3(9.4, 0, 6.0), Vector3(13.5, 0, 6.3)],
	"exam": [Vector3(0.9, 0, 3.8), Vector3(3.6, 0, 3.9), Vector3(2.4, 0, 1.8)],
	"kitchen": [Vector3(10.6, 0, 9.4), Vector3(14.2, 0, 10.2), Vector3(12.6, 0, 12.4)],
	"store": [Vector3(11.8, 0, 2.9)],
	"upper": [Vector3(3.0, 3.2, 6.4), Vector3(8.5, 3.2, 6.4)],
	"ward": [Vector3(3.0, 3.2, 3.0), Vector3(6.5, 3.2, 3.0)],
	"flat": [Vector3(14.2, 3.2, 6.9), Vector3(13.0, 3.2, 10.0), Vector3(12.5, 3.2, 3.0)],
}

var main: Node


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	main = load("res://scenes/main.tscn").instantiate()
	add_child(main)
	await _draw(110)
	Game.hunter.set_physics_process(false)
	Game.director.set_physics_process(false)
	(main.get_node("UI") as CanvasLayer).visible = false
	(main.get_node("Lens") as CanvasLayer).visible = false
	main._env.background_mode = Environment.BG_COLOR
	main._env.background_color = Color(1.0, 0.0, 1.0)
	main._env.background_energy_multiplier = 6.0
	# Every room is drawn, so that a gap between two boards shows the room below and not a hidden one.
	if OS.get_cmdline_user_args().has("--all-rooms"):
		Game.building._open_frames = 1 << 30
	main._env.fog_enabled = false
	main._env.glow_enabled = false
	var cam := Camera3D.new()
	cam.fov = 90.0
	cam.near = 0.03
	add_child(cam)
	var windows := Game.building.sky_holes()
	var map := Game.player.get_world_3d().navigation_map
	var space := Game.player.get_world_3d().direct_space_state
	var found := {}
	for room: String in SPOTS:
		for spot: Vector3 in SPOTS[room]:
			var at := NavigationServer3D.map_get_closest_point(map, spot)
			Game.player.place(at + Vector3.UP * 0.03, 0.0)
			Game.player._set_flashlight(false, true)
			cam.position = at + Vector3.UP * EYE
			for turn: Vector2 in [Vector2(0, 0), Vector2(90, 0), Vector2(180, 0), Vector2(270, 0), Vector2(0, 89), Vector2(0, -89)]:
				cam.rotation_degrees = Vector3(turn.y, turn.x, 0)
				cam.make_current()
				await _draw(8)
				cam.make_current()
				await RenderingServer.frame_post_draw
				var img := get_viewport().get_texture().get_image()
				for y in range(0, img.get_height(), 2):
					for x in range(0, img.get_width(), 2):
						var c := img.get_pixel(x, y)
						if c.r < 0.55 or c.b < 0.55 or c.g > minf(c.r, c.b) * 0.6:
							continue
						var way := cam.project_ray_normal(Vector2(x, y))
						var ask := PhysicsRayQueryParameters3D.create(cam.position, cam.position + way * 40.0)
						ask.exclude = [Game.player.get_rid()]
						var hit := space.intersect_ray(ask)
						if hit.is_empty() or _in_window(hit.position, windows):
							continue
						var key: Vector3 = (hit.position as Vector3).snapped(Vector3.ONE * 0.6)
						if not found.has(key):
							found[key] = {"dots": 0, "from": room, "eye": cam.position, "at": hit.position, "what": str((hit.collider as Node).name), "normal": hit.normal}
						found[key].dots += 1
	var keys := found.keys()
	keys.sort_custom(func(a: Vector3, b: Vector3) -> bool: return found[a].dots > found[b].dots)
	print("holes: ", keys.size())
	for k: Vector3 in keys.slice(0, 120):
		var h: Dictionary = found[k]
		print("%5d dots  at %.2f %.2f %.2f  normal %.0f %.0f %.0f  %s  seen from %s %.1f %.1f %.1f" % [h.dots, h.at.x, h.at.y, h.at.z, h.normal.x, h.normal.y, h.normal.z, h.what, h.from, h.eye.x, h.eye.y, h.eye.z])
	get_tree().quit()


func _in_window(p: Vector3, windows: Array[Dictionary]) -> bool:
	for w in windows:
		var n: Vector3 = w.normal
		var d: Vector3 = p - w.center
		if absf(d.dot(n)) > 0.7:
			continue
		var side := n.cross(Vector3.UP).normalized() if absf(n.y) < 0.9 else Vector3.RIGHT
		var up := side.cross(n).normalized()
		if absf(d.dot(side)) < w.size.x * 0.5 + 0.12 and absf(d.dot(up)) < w.size.y * 0.5 + 0.12:
			return true
	return false


func _draw(frames: int) -> void:
	for i in frames:
		await get_tree().process_frame
