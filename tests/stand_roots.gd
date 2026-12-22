extends Node
## One thing at a time: the roots at the corridor's pillars from as near as a player
## can put their face, under a raking torch and under dim daylight from above.
##
##   godot --rendering-method mobile res://tests/stand_roots.tscn -- --skip-intro [--only=big,fork] [--bare]
##
## `--bare` hides everything but the roots, to see their own outline.

const OUT := "res://tests/shots/"

# name: what to look at, from where (offset), where the raking torch stands (offset)
const VIEWS := {
	"big": [Vector3(6.05, 0.05, 5.12), Vector3(-0.22, 0.30, 0.33), Vector3(-0.7, 0.35, 0.1)],
	"big_near": [Vector3(6.05, 0.05, 5.12), Vector3(-0.10, 0.16, 0.17), Vector3(-0.6, 0.28, 0.05)],
	"fork": [Vector3(5.66, 0.02, 5.60), Vector3(-0.20, 0.32, 0.33), Vector3(-0.75, 0.35, 0.2)],
	"fork_near": [Vector3(5.66, 0.02, 5.60), Vector3(-0.09, 0.17, 0.16), Vector3(-0.6, 0.25, 0.2)],
	"threads": [Vector3(5.45, 0.01, 5.30), Vector3(-0.16, 0.34, 0.33), Vector3(-0.7, 0.35, 0.2)],
	"threads_near": [Vector3(5.45, 0.01, 5.30), Vector3(-0.08, 0.17, 0.16), Vector3(-0.6, 0.25, 0.2)],
	"crown": [Vector3(5.85, 0.08, 4.95), Vector3(-0.25, 0.32, 0.55), Vector3(-0.8, 0.5, 0.5)],
	"cluster": [Vector3(5.75, 0.02, 5.35), Vector3(-0.75, 0.40, 0.75), Vector3(-0.9, 0.75, 0.55)],
	"pillar": [Vector3(5.85, 0.10, 5.25), Vector3(-1.7, 0.85, 1.35), Vector3(-1.5, 1.2, 1.4)],
	"plan": [Vector3(5.9, 0.0, 5.45), Vector3(0.0, 2.1, 0.01), Vector3(-1.5, 1.5, 0.8)],
	"south": [Vector3(5.85, 0.10, 7.35), Vector3(-1.7, 0.85, -1.35), Vector3(-1.5, 1.2, -1.4)],
	"south_near": [Vector3(5.85, 0.05, 7.35), Vector3(-0.35, 0.36, -0.45), Vector3(-0.8, 0.5, -0.5)],
	"south_plan": [Vector3(5.9, 0.0, 7.15), Vector3(0.0, 2.1, 0.01), Vector3(-1.5, 1.5, -0.8)],
	"west_n": [Vector3(1.75, 0.05, 5.10), Vector3(-0.55, 0.50, 0.80), Vector3(-0.8, 0.7, 0.6)],
	"west_s": [Vector3(1.75, 0.05, 7.50), Vector3(-0.55, 0.50, -0.80), Vector3(-0.8, 0.7, -0.6)],
	"east_n": [Vector3(10.0, 0.05, 5.10), Vector3(-0.65, 0.50, 0.80), Vector3(-0.8, 0.7, 0.6)],
	"east_s": [Vector3(10.0, 0.05, 7.50), Vector3(-0.65, 0.50, -0.80), Vector3(-0.8, 0.7, -0.6)],
}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var only: PackedStringArray = []
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			only = a.trim_prefix("--only=").split(",")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	var main: Node = load("res://scenes/main.tscn").instantiate()
	add_child(main)
	for i in 100:
		await get_tree().process_frame
	Game.hunter.set_physics_process(false)
	Game.director.set_physics_process(false)
	Game.hunter.global_position = Game.building.nest_pos
	var player := Game.player
	player.place(Vector3(3.0, 0.05, 6.3), -PI * 0.5)
	player._set_flashlight(false, true)
	player.visible = false
	Game.building.water.set_process(false)
	if OS.get_cmdline_user_args().has("--bare"):
		for n in main.find_children("*", "GeometryInstance3D", true, false):
			if n.name.contains("_near") or n.name.contains("_hair"):
				continue
			(n as GeometryInstance3D).visible = false
	var cam := Camera3D.new()
	cam.fov = 48.0
	cam.near = 0.02
	add_child(cam)
	cam.make_current()
	var torch := _lamp(34.0, Color(1.0, 0.97, 0.9))
	var sky := _lamp(50.0, Color(0.78, 0.9, 0.95))
	var floor_mat: ShaderMaterial = Game.building.floors[&"corridor"]
	for shot: String in VIEWS:
		if not only.is_empty() and not only.has(shot):
			continue
		var at: Vector3 = VIEWS[shot][0]
		var off: Vector3 = VIEWS[shot][1]
		cam.global_position = at + off
		cam.look_at(at, Vector3.UP if absf(off.normalized().y) < 0.98 else Vector3.FORWARD)
		torch.global_position = at + VIEWS[shot][2]
		torch.look_at(at)
		sky.global_position = at + Vector3(0.15, 2.4, -0.2)
		sky.look_at(at, Vector3.RIGHT)
		for lit: String in ["torch", "day"]:
			torch.visible = lit == "torch"
			sky.visible = lit == "day"
			torch.light_energy = 1.7 * pow((VIEWS[shot][2] as Vector3).length(), 0.9)
			sky.light_energy = 1.6
			var from := torch if lit == "torch" else sky
			var dir := -from.global_basis.z
			floor_mat.set_shader_parameter("torch_at", Vector4(from.global_position.x, from.global_position.y, from.global_position.z, from.light_energy))
			floor_mat.set_shader_parameter("torch_to", Vector4(dir.x, dir.y, dir.z, cos(deg_to_rad(from.spot_angle))))
			main._inside_mix = 1.0
			for i in 12:
				await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png(OUT + "roots_%s_%s.png" % [shot, lit])
			print("saved ", shot, " ", lit, "  tris ", int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)))
	get_tree().quit()


func _lamp(angle: float, color: Color) -> SpotLight3D:
	var l := SpotLight3D.new()
	l.spot_range = 9.0
	l.spot_angle = angle
	l.spot_angle_attenuation = 0.8
	l.spot_attenuation = 0.9
	l.light_color = color
	l.shadow_enabled = true
	l.shadow_bias = 0.02
	l.shadow_normal_bias = 0.4
	add_child(l)
	return l
