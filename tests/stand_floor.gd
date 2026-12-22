extends Node
## One thing at a time: the corridor floor's own objects from as near as a player
## can put their face, under a raking torch and under dim daylight from above.
##
##   godot --rendering-method mobile res://tests/stand_floor.tscn -- --skip-intro [--only=root,crack]

const OUT := "res://tests/shots/"

# name: what to look at, from where (offset), where the raking torch stands (offset)
const VIEWS := {
	"plan_west": [Vector3(4.3, 0.0, 6.3), Vector3(0.0, 2.75, 0.01), Vector3(-1.8, 1.6, 0.6)],
	"plan_east": [Vector3(6.6, 0.0, 6.3), Vector3(0.0, 2.75, 0.01), Vector3(-1.8, 1.6, 0.6)],
	"root": [Vector3(5.72, 0.05, 5.25), Vector3(-0.42, 0.34, 0.48), Vector3(-0.9, 0.42, -0.1)],
	"root_near": [Vector3(5.70, 0.05, 5.30), Vector3(-0.12, 0.17, 0.18), Vector3(-0.6, 0.25, -0.1)],
	"owner_14": [Vector3(5.62, 0.02, 5.42), Vector3(-0.72, 0.42, 0.42), Vector3(-0.7, 0.9, 0.9)],
	"owner_05": [Vector3(5.60, 0.10, 5.45), Vector3(-1.9, 0.75, 1.15), Vector3(-1.6, 1.3, 1.6)],
	"south": [Vector3(5.75, 0.05, 7.20), Vector3(-0.62, 0.42, -0.62), Vector3(-0.9, 0.45, 0.1)],
	"puddle": [Vector3(4.40, 0.0, 6.70), Vector3(-0.62, 0.40, 0.10), Vector3(-1.1, 0.5, 0.5)],
	"sill": [Vector3(4.05, 0.0, 4.72), Vector3(-0.15, 0.38, 0.55), Vector3(0.8, 0.3, 0.45)],
	"heap": [Vector3(2.95, 0.03, 5.05), Vector3(0.25, 0.36, 0.45), Vector3(0.9, 0.35, 0.3)],
	"tile": [Vector3(3.75, 0.0, 6.35), Vector3(-0.15, 0.42, 0.28), Vector3(0.9, 0.28, 0.35)],
	"stones": [Vector3(5.48, 0.03, 5.02), Vector3(-0.30, 0.30, 0.40), Vector3(-0.8, 0.40, 0.1)],
	"crack": [Vector3(3.83, 0.0, 6.12), Vector3(-0.32, 0.30, 0.26), Vector3(0.6, 0.25, 0.5)],
	"crack_near": [Vector3(3.83, 0.0, 6.14), Vector3(-0.15, 0.15, 0.13), Vector3(0.6, 0.25, 0.5)],
	"crack_dry": [Vector3(3.83, 0.0, 7.19), Vector3(-0.32, 0.30, -0.26), Vector3(0.6, 0.25, -0.5)],
	"rim": [Vector3(4.10, 0.0, 6.48), Vector3(-0.22, 0.24, -0.16), Vector3(0.7, 0.30, 0.5)],
	"leaf_beech": [Vector3(3.64, 0.008, 5.65), Vector3(-0.13, 0.17, 0.12), Vector3(-0.5, 0.22, 0.4)],
	"leaf_linden": [Vector3(3.0, 0.008, 7.11), Vector3(-0.13, 0.17, -0.12), Vector3(-0.5, 0.22, -0.4)],
	"leaf_oak": [Vector3(3.45, 0.008, 5.83), Vector3(-0.13, 0.17, 0.12), Vector3(0.5, 0.22, 0.4)],
	"leaf_elm": [Vector3(7.41, 0.008, 5.72), Vector3(-0.13, 0.17, 0.12), Vector3(-0.5, 0.22, 0.4)],
	"fern": [Vector3(6.12, 0.15, 5.20), Vector3(-0.35, 0.35, 0.55), Vector3(-0.8, 0.6, 0.9)],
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
	var cam := Camera3D.new()
	cam.fov = 48.0
	cam.near = 0.02
	add_child(cam)
	cam.make_current()
	var torch := SpotLight3D.new()
	torch.spot_range = 9.0
	torch.spot_angle = 34.0
	torch.spot_angle_attenuation = 0.8
	torch.spot_attenuation = 0.9
	torch.light_color = Color(1.0, 0.97, 0.9)
	torch.shadow_enabled = true
	torch.shadow_bias = 0.02
	torch.shadow_normal_bias = 0.4
	add_child(torch)
	var sky := SpotLight3D.new()
	sky.spot_range = 9.0
	sky.spot_angle = 50.0
	sky.light_color = Color(0.78, 0.9, 0.95)
	sky.shadow_enabled = true
	add_child(sky)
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
			get_viewport().get_texture().get_image().save_png(OUT + "stand_%s_%s.png" % [shot, lit])
			print("saved ", shot, " ", lit, "  tris ", int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)))
	get_tree().quit()
