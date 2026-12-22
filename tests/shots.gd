extends Node
## Renders a set of reference views to tests/shots/ so the look can be checked
## without a phone in hand.
##
##   godot --rendering-method mobile res://tests/shots.tscn -- --skip-intro [--touch] [--only=name,name] [--count]
##
## Each shot prints its triangle and draw-call counts. `--count` adds where
## the triangles are (per room, heaviest first) and which rooms each view draws.
## The frames after a jump redraw shadow maps, so a count can read high;
## standing still it settles lower.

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
	# Keep the editor from importing the screenshots as game textures.
	var ignore := FileAccess.open(OUT + ".gdignore", FileAccess.WRITE)
	if ignore != null:
		ignore.close()
	main = load("res://scenes/main.tscn").instantiate()
	add_child(main)
	await wait(100)     # past the frames that draw every room for the reflection captures
	player = Game.player
	hunter = Game.hunter
	hunter.set_physics_process(false)
	Game.director.set_physics_process(false)

	if OS.get_cmdline_user_args().has("--count"):
		_stats()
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
	place_hunter(Vector3(6.6, 0.02, 6.9), PI * 0.5, Hunter.State.LISTEN)
	await view("24_it_close", Vector3(4.9, 0.05, 6.8), -PI * 0.5, 0.06, true, 1.0)
	place_hunter(Vector3(6.3, 0.02, 6.5), -PI * 0.5 + 0.5, Hunter.State.WANDER)
	await view("25_it_back", Vector3(4.9, 0.05, 6.8), -PI * 0.5, 0.0, true, 1.0)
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

	await _physics_views()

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
	print("all shots done")
	get_tree().quit()


## Things that have been broken, thrown and pushed (src/world/shatter.gd, door_leaf.gd).
func _physics_views() -> void:
	if wants("x_physics_smash"):
		player.place(Vector3(1.0, 0.05, 6.8), -PI * 0.5)
		for toss: Array in [[&"bottle", Vector3(2.5, 1.3, 6.9), Vector3(2.4, -5.5, -0.3)], [&"jar_peaches", Vector3(3.2, 1.3, 7.3), Vector3(0.6, -6.0, 0.2)],
				[&"can_beans", Vector3(2.3, 0.9, 7.3), Vector3(1.0, -3.0, 0.1)]]:
			var t := Thrown.create(toss[0])
			Game.building.add_child(t)
			t.global_position = toss[1]
			t.linear_velocity = toss[2]
		for i in 330:
			await get_tree().physics_frame
		await view("x_physics_smash", Vector3(2.35, 0.05, 6.95), -PI * 0.5, -0.98, true, 1.0)
	var kitchen: Draggable = Game.building.doors[&"kitchen"]
	kitchen.value = 0.95
	kitchen._apply()
	await view("x_physics_door", Vector3(10.95, 0.05, 6.0), PI + 0.42, -0.14, true, 1.0)
	await view("x_physics_handle", Vector3(10.9, 0.05, 7.6), PI + 0.75, -0.42, true, 1.0)
	kitchen.force_closed()
	await view("x_physics_store", Vector3(12.9, 0.05, 7.4), 0.0, -0.12, true, 1.0)
	if wants("x_physics_slam"):
		Game.building.doors[&"store"]._on_shut(3.0)
	await view("x_physics_slam", Vector3(12.7, 0.05, 6.9), 0.0, 0.1, true, 1.0)
	if wants("x_physics_drawer"):
		for d in Game.building.draggables:
			if d.mode == Draggable.Mode.SLIDE and d.position.z > 13.0:
				d.value = d.max_value * 0.7
				d._apply()
	await view("x_physics_drawer", Vector3(11.4, 0.05, 11.9), PI, -0.72, true, 1.0)


## Where the triangles are: per room, the heaviest things in it.
func _stats() -> void:
	for z: StringName in Game.building._zones:
		var rows: Array = []
		var total := 0
		for n in (Game.building._zones[z] as Node3D).find_children("*", "GeometryInstance3D", true, false):
			var tris := 0
			var label := String(n.name)
			if n is MultiMeshInstance3D:
				var mm := (n as MultiMeshInstance3D).multimesh
				tris = _faces(mm.mesh) * mm.instance_count
				label = "%d x %s" % [mm.instance_count, mm.mesh.resource_name if mm.mesh.resource_name != "" else mm.mesh.get_class()]
			elif n is MeshInstance3D and (n as MeshInstance3D).mesh != null:
				tris = _faces((n as MeshInstance3D).mesh)
				label = String(n.get_parent().name) + "/" + label
			total += tris
			rows.append([tris, label])
		rows.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
		var line := "%s: %d tris;" % [z, total]
		for i in mini(6, rows.size()):
			line += "  %s %d" % [rows[i][1], rows[i][0]]
		print(line)


func _faces(mesh: Mesh) -> int:
	var n := 0
	for i in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(i)
		var index: Variant = arrays[Mesh.ARRAY_INDEX]
		if index != null and (index as PackedInt32Array).size() > 0:
			n += (index as PackedInt32Array).size() / 3
		else:
			n += (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size() / 3
	return n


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
	await wait(14)     # long enough for the still shadow maps to settle: the counts are steady-state
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.save_png(OUT + shot + ".png")
	if OS.get_cmdline_user_args().has("--count"):
		var line := " "
		for z: StringName in Game.building._zones:
			var holder: Node3D = Game.building._zones[z]
			line += " %s=%s/%d" % [z, "on" if holder.visible else "off", holder.find_children("*", "GeometryInstance3D", true, false).size()]
		print(line)
	print("saved ", shot, "  tris ", int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)),
		"  draws ", int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)),
		"  objects ", int(Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME)))
