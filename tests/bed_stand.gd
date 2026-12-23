extends Node3D
## The stand: each of the bedroom's own objects alone, as close as a face can get,
## in the game's renderer and materials. A raking torch, then dim daylight.
##
##   godot --rendering-method mobile res://tests/bed_stand.tscn -- --objects=toy_dog,music_box

const OUT := "res://tests/shots/"
## Where to look on the bigger things, and from which way: object -> [point, direction to stand off in].
const AIM := {
	"toy_dog": [Vector3(0.0, 0.11, 0.03), Vector3(0.35, 0.25, 0.9)], "toy_rabbit": [Vector3(0.0, 0.12, 0.03), Vector3(-0.35, 0.25, 0.9)], "toy_elephant": [Vector3(0.0, 0.07, 0.05), Vector3(0.5, 0.3, 0.8)],
	"toy_doll": [Vector3(0.0, 0.12, 0.03), Vector3(0.25, 0.25, 0.9)], "music_box": [Vector3(0.0, 0.05, 0.0), Vector3(-0.3, 0.6, 0.75)], "jewel_box": [Vector3(0.0, 0.05, 0.04), Vector3(0.35, 0.6, 0.75)],
	"shoe_l": [Vector3(0.0, 0.03, 0.0), Vector3(0.6, 0.6, 0.55)], "dolls_house": [Vector3(0.0, 0.17, 0.08), Vector3(0.4, 0.3, 0.85)], "lamp": [Vector3(0.0, 0.22, 0.0), Vector3(0.3, 0.2, 0.9)],
	"frame_bed": [Vector3(12.59, 4.22, 4.56), Vector3(-0.75, 0.15, 0.65)], "door_a": [Vector3(-0.02, 1.0, 0.6), Vector3(-0.9, 0.1, -0.35)],
}


func _ready() -> void:
	var objects := PackedStringArray()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--objects="):
			objects = a.trim_prefix("--objects=").split(",")
	var sky := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.012, 0.013, 0.014)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.7, 0.78, 0.8)
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	sky.environment = e
	add_child(sky)
	var torch := SpotLight3D.new()
	torch.spot_range = 6.0
	torch.spot_angle = 34.0
	torch.shadow_enabled = true
	torch.shadow_bias = 0.02
	torch.light_color = Color(1.0, 0.95, 0.86)
	add_child(torch)
	var floor := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(6, 6)
	floor.mesh = plane
	floor.material_override = Mats._prop("old_wood_floor", {"tex_size": 2.2, "tint": Color(0.7, 0.68, 0.64)})
	add_child(floor)
	var cam := Camera3D.new()
	cam.fov = 45.0
	cam.near = 0.02
	add_child(cam)
	cam.current = true
	for id in objects:
		var thing := BedKit.piece(id)
		add_child(thing)
		var box := thing.get_aabb()
		var aim: Array = AIM.get(id, [box.get_center(), Vector3(0.5, 0.55, 0.7)])
		var at: Vector3 = aim[0]
		var from := (aim[1] as Vector3).normalized()
		floor.visible = box.position.y > -0.05
		for shot: Array in [[0.5, true], [0.27, true], [0.5, false]]:
			cam.position = at + from * float(shot[0])
			cam.look_at(at, Vector3.UP)
			var side := from.cross(Vector3.UP).normalized()
			torch.position = at + from * 0.45 + side * 0.75 + Vector3.UP * (0.25 if from.y > 0.0 else -0.1)
			torch.look_at(at, Vector3.UP)
			torch.light_energy = 1.5 if shot[1] else 0.0
			e.ambient_light_energy = 0.05 if shot[1] else 0.4
			for i in 5:
				await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png(OUT + "obj_%s_%d%s.png" % [id, int(float(shot[0]) * 100), "" if shot[1] else "_day"])
		print("saved ", id)
		thing.free()
	get_tree().quit()
