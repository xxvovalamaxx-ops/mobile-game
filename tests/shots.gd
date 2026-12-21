extends Node
## Renders a set of reference views to tests/shots/ so the look can be checked
## without a phone in hand.
##
##   godot --rendering-method mobile res://tests/shots.tscn -- --skip-intro [--touch] [--only=name,name]

const OUT := "res://tests/shots/"

var main: Node
var player: Player
var hunter: Hunter
var only: PackedStringArray = []


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			only = a.trim_prefix("--only=").split(",")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	main = load("res://scenes/main.tscn").instantiate()
	add_child(main)
	await wait(30)
	player = Game.player
	hunter = Game.hunter
	hunter.set_physics_process(false)
	Game.director.set_physics_process(false)

	await view("01_street", Vector3(4.5, 0.05, 19.6), 0.0, 0.02, false, 0.0)
	await view("02_at_the_door", Vector3(4.6, 0.05, 15.6), 0.0, -0.05, false, 0.0)
	Game.building.entry_door.auto_close = 0.0
	Game.building.entry_door.value = 1.2
	Game.building.entry_door._apply()
	await view("03_door_open", Vector3(4.6, 0.05, 15.6), 0.0, -0.05, false, 0.0)
	Game.building.entry_door.force_closed()
	await view("04_lobby_dark", Vector3(4.5, 0.05, 13.2), 0.0, 0.05, false, 1.0)
	await view("05_lobby_torch", Vector3(4.5, 0.05, 13.2), 0.0, 0.05, true, 1.0)
	await view("06_lobby_desk", Vector3(5.6, 0.05, 11.6), -0.5, -0.25, true, 1.0)
	await view("07_corridor_east", Vector3(1.2, 0.05, 6.8), -PI * 0.5, -0.03, true, 1.0)
	place_hunter(Vector3(11.5, 0.02, 6.8), PI * 0.5, Hunter.State.WANDER)
	await view("08_corridor_it_wanders", Vector3(4.0, 0.05, 6.8), -PI * 0.5, 0.0, true, 1.0)
	place_hunter(Vector3(8.0, 0.02, 6.8), PI * 0.5, Hunter.State.LISTEN)
	await view("09_corridor_it_listens", Vector3(4.6, 0.05, 6.8), -PI * 0.5, 0.0, true, 1.0)
	place_hunter(Vector3(6.4, 0.02, 6.8), PI * 0.5, Hunter.State.HUNT)
	await view("10_corridor_it_hunts", Vector3(4.6, 0.05, 6.8), -PI * 0.5, 0.0, true, 1.0)
	place_hunter(Game.building.nest_pos, 2.2, Hunter.State.DORMANT)
	await view("11_kitchen_fridge", Vector3(13.0, 0.05, 10.6), -1.2, -0.1, true, 1.0)
	await view("12_kitchen_wide", Vector3(10.0, 0.05, 8.8), -2.3, -0.08, true, 1.0)
	await view("13_exam", Vector3(3.0, 0.05, 5.0), 0.2, -0.1, true, 1.0)
	await view("14_stairs", Vector3(9.0, 0.05, 4.8), 0.0, 0.25, true, 1.0)
	await view("15_upper_hall", Vector3(11.0, Building.UP + 0.05, 6.8), PI * 0.5, -0.05, true, 1.0)
	await view("16_balcony_down", Vector3(4.5, Building.UP + 0.05, 7.4), PI, -0.6, false, 1.0)
	await view("17_ward_nest", Vector3(4.2, Building.UP + 0.05, 3.9), 0.85, -0.2, true, 1.0)
	place_hunter(Vector3(4.5, Building.UP + 0.02, 7.3), PI, Hunter.State.WANDER)
	await view("18_lobby_it_is_above", Vector3(4.5, 0.05, 12.6), 0.0, 0.42, false, 1.0)
	await view("19_store", Vector3(13.0, 0.05, 4.6), 0.0, -0.1, true, 1.0)

	if wants("23_hud"):
		NoiseBus.emit_noise(player.global_position, 38.0, &"step", player, true)
		Game.tension = 0.7
		await view("23_hud", Vector3(4.6, 0.05, 6.8), -PI * 0.5, 0.0, true, 1.0)
	if wants("20_note"):
		Game.note_opened.emit("Card pinned by the door", Items.def(&"note_kitchen").text)
		await snap("20_note")
		main.overlays._close_note()
	if wants("21_pause"):
		main.overlays.open_pause()
		await snap("21_pause")
		main.overlays.close_pause()
	if wants("22_summary"):
		main.overlays.show_summary({"time": 312.0, "loudest_label": "the fridge door", "catches": 1,
			"items": [&"tin_antibiotics", &"jar_peaches", &"jar_peaches", &"bandage"], "notes": 2})
		await snap("22_summary")
	get_tree().paused = false
	get_tree().quit()


func wants(shot: String) -> bool:
	if only.is_empty():
		return true
	for o in only:
		if shot.contains(o):
			return true
	return false


func wait(n: int) -> void:
	for i in n:
		await get_tree().process_frame


func place_hunter(pos: Vector3, yaw: float, state: int) -> void:
	hunter.global_position = pos
	hunter.rotation.y = yaw
	hunter.state = state
	hunter.state_time = 1.3
	for i in 40:
		hunter._animate(0.05)


func view(shot: String, pos: Vector3, yaw: float, pitch: float, torch: bool, inside: float) -> void:
	if not wants(shot):
		return
	player.place(pos, yaw)
	player._pitch = pitch
	player._head.rotation.x = pitch
	player._set_flashlight(torch, true)
	main._inside_mix = inside
	await wait(3)
	player._rig_basis = player.cam.global_basis
	main._inside_mix = inside
	await snap(shot)


func snap(shot: String) -> void:
	await wait(6)
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.save_png(OUT + shot + ".png")
	print("saved ", shot)
