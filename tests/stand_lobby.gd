extends Node
## One thing at a time: the lobby's own objects from as near as a player can put
## their face, under a raking torch and under dim daylight from above.
##
##   godot --rendering-method mobile res://tests/stand_lobby.tscn -- --skip-intro [--only=phone,lamp] [--lit=torch]

const OUT := "res://tests/shots/"
const TOP := 1.035
const UP := 3.2

# name: what to look at, from where (offset), where the raking torch stands (offset)
const VIEWS := {
	"chair": [Vector3(0.55, 0.42, 9.92), Vector3(0.95, 0.42, 0.55), Vector3(0.5, 0.75, -1.0)],
	"chair_near": [Vector3(0.62, 0.46, 9.95), Vector3(0.3, 0.22, 0.16), Vector3(0.1, 0.25, -0.7)],
	"tipped": [Vector3(1.2, 0.2, 10.35), Vector3(0.75, 0.55, 0.55), Vector3(1.0, 0.7, -0.8)],
	"row": [Vector3(0.6, 0.45, 9.9), Vector3(2.0, 0.75, 1.9), Vector3(1.8, 1.1, 0.4)],
	"counter": [Vector3(6.35, 0.65, 10.1), Vector3(-0.85, 0.75, 1.55), Vector3(1.6, 0.9, 1.2)],
	"counter_hole": [Vector3(6.24, 0.5, 10.1), Vector3(-0.12, 0.12, 0.6), Vector3(0.8, 0.3, 0.4)],
	"counter_corner": [Vector3(5.86, TOP, 10.08), Vector3(-0.32, 0.2, 0.34), Vector3(0.7, 0.24, 0.35)],
	"lamp": [Vector3(7.95, TOP + 0.24, 9.66), Vector3(-0.5, 0.18, 0.5), Vector3(0.6, 0.5, 0.6)],
	"lamp_near": [Vector3(7.88, TOP + 0.36, 9.74), Vector3(-0.2, -0.04, 0.24), Vector3(0.5, 0.3, 0.4)],
	"phone": [Vector3(8.4, TOP + 0.05, 9.84), Vector3(-0.22, 0.36, 0.42), Vector3(0.45, 0.3, 0.55)],
	"phone_near": [Vector3(8.45, TOP + 0.06, 9.9), Vector3(-0.02, 0.19, 0.18), Vector3(-0.5, 0.2, 0.2)],
	"ledger": [Vector3(6.95, TOP + 0.02, 9.68), Vector3(0.05, 0.4, 0.38), Vector3(-0.75, 0.28, 0.1)],
	"board": [Vector3(0.12, 1.66, 9.0), Vector3(1.1, 0.0, 0.1), Vector3(0.35, 0.35, 1.2)],
	"board_near": [Vector3(0.12, 1.75, 9.2), Vector3(0.34, 0.0, 0.05), Vector3(0.12, 0.25, 0.6)],
	"cupboard": [Vector3(8.39, 1.0, 8.4), Vector3(-0.9, 0.45, 1.9), Vector3(-1.4, 0.8, 0.8)],
	"files": [Vector3(8.2, 1.36, 8.42), Vector3(-0.12, 0.08, 0.52), Vector3(-0.6, 0.35, 0.4)],
	"radiator": [Vector3(1.95, 0.4, 13.75), Vector3(0.75, 0.5, -1.0), Vector3(-1.0, 0.6, -0.6)],
	"railing": [Vector3(2.95, UP + 0.6, 8.0), Vector3(-0.5, 0.35, -0.85), Vector3(0.9, 0.5, -0.7)],
	"railing_near": [Vector3(3.02, UP + 0.98, 8.0), Vector3(-0.16, 0.16, -0.3), Vector3(0.5, 0.2, -0.3)],
	"dead_door": [Vector3(7.15, 1.2, 8.1), Vector3(-0.5, 0.15, 1.1), Vector3(-1.1, 0.4, 0.5)],
	"birch_foot": [Vector3(5.3, 0.15, 11.0), Vector3(-0.9, 0.7, 0.9), Vector3(1.1, 0.8, 0.9)],
	"birch_bark": [Vector3(5.3, 1.2, 11.02), Vector3(-0.3, 0.05, 0.42), Vector3(0.6, 0.3, 0.45)],
	"tiles": [Vector3(4.75, 0.02, 11.3), Vector3(-0.4, 0.42, 0.45), Vector3(-0.9, 0.28, -0.2)],
	"curtain": [Vector3(5.62, 1.9, 8.3), Vector3(-0.2, 0.1, 0.75), Vector3(-0.9, 0.5, 0.7)],
	"watch": [Vector3(1.72, 0.5, 13.18), Vector3(0.9, 0.6, -0.85), Vector3(-0.8, 0.9, -0.9)],
	"bed": [Vector3(6.85, 0.05, 8.5), Vector3(0.0, 1.15, 0.75), Vector3(1.0, 0.7, 0.4)],
	"clock": [Vector3(0.12, 2.5, 9.55), Vector3(0.7, -0.1, 0.1), Vector3(0.4, 0.5, 0.6)],
}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var only: PackedStringArray = []
	var lits := ["torch", "day"]
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			only = a.trim_prefix("--only=").split(",")
		elif a.begins_with("--lit="):
			lits = [a.trim_prefix("--lit=")]
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	var main: Node = load("res://scenes/main.tscn").instantiate()
	add_child(main)
	for i in 100:
		await get_tree().process_frame
	Game.hunter.set_physics_process(false)
	Game.director.set_physics_process(false)
	Game.hunter.global_position = Game.building.nest_pos
	var player := Game.player
	player.place(Vector3(3.6, 0.05, 9.0), 0.0)
	player._set_flashlight(false, true)
	player.visible = false
	var cam := Camera3D.new()
	cam.fov = 48.0
	cam.near = 0.02
	add_child(cam)
	cam.make_current()
	var torch := _lamp(34.0, Color(1.0, 0.97, 0.9))
	var sky := _lamp(50.0, Color(0.78, 0.9, 0.95))
	for shot: String in VIEWS:
		if not only.is_empty() and not only.has(shot):
			continue
		var at: Vector3 = VIEWS[shot][0]
		cam.global_position = at + VIEWS[shot][1]
		cam.look_at(at)
		torch.global_position = at + VIEWS[shot][2]
		torch.look_at(at)
		sky.global_position = at + Vector3(0.15, minf(2.4, 5.9 - at.y), 0.2)
		sky.look_at(at, Vector3.RIGHT)
		for lit: String in lits:
			torch.visible = lit == "torch"
			sky.visible = lit == "day"
			torch.light_energy = 1.7 * pow((VIEWS[shot][2] as Vector3).length(), 0.9)
			sky.light_energy = 1.6
			main._inside_mix = 1.0
			for i in 8:
				await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png(OUT + "stand_%s_%s.png" % [shot, lit])
			print("saved ", shot, " ", lit)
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
