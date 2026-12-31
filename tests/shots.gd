extends Node
## Renders a set of reference views to tests/shots/ so the look can be checked
## without a phone in hand.
##
##   godot --rendering-method mobile res://tests/shots.tscn -- --skip-intro [--touch] [--only=name,name] [--count] [--without=room,room]
##
## Each shot prints its triangle and draw-call counts. `--count` adds where
## the triangles are (per room, heaviest first) and which rooms each view draws.
## The frames after a jump redraw shadow maps, so a count can read high;
## standing still it settles lower.

const OUT := "res://tests/shots/"
const Weigh := preload("res://tests/weigh.gd")

var main: Node
var player: Player
var hunter: Hunter
var only: PackedStringArray = []
var _over := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			only = a.trim_prefix("--only=").split(",")
	# --debug=paint shows surfaces without light, --debug=light shows light without surfaces.
	for a in OS.get_cmdline_user_args():
		if a == "--debug=paint":
			get_viewport().debug_draw = Viewport.DEBUG_DRAW_UNSHADED
		elif a == "--debug=light":
			get_viewport().debug_draw = Viewport.DEBUG_DRAW_LIGHTING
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

	if OS.get_cmdline_user_args().has("--no-lamps"):
		# Without a bake for this layout live lamps stand in, and each redraws the room for its
		# shadows. This leaves only what a baked build would draw, so the counts mean something.
		for lamp: Array in Game.building._day_lights:
			(lamp[0] as Light3D).visible = false
	# --hide=group leaves something out, to see what it costs.
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--hide="):
			for n in get_tree().get_nodes_in_group(a.trim_prefix("--hide=")):
				(n as Node3D).visible = false
	if OS.get_cmdline_user_args().has("--void"):
		# Whatever lies outside every wall turns pink: a pink dot indoors is a crack you can see through.
		main._env.background_mode = Environment.BG_COLOR
		main._env.background_color = Color(1.0, 0.0, 1.0)
		main._env.background_energy_multiplier = 6.0
		main._env.fog_enabled = false
		main._env.glow_enabled = false
		(main.get_node("Lens") as CanvasLayer).visible = false
	if OS.get_cmdline_user_args().has("--count"):
		_stats()
		print("shade bodies: %d ms to make" % ShadeBody.took)
	# --without=corridor,lobby takes rooms out of the picture, to see what each one costs a view.
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--without="):
			for z in a.trim_prefix("--without=").split(","):
				if Game.building._zones.has(StringName(z)):
					(Game.building._zones[StringName(z)] as Node3D).position.y = -300.0
	if Game.building.baked == null:
		# No bake for this layout: the flat boxes are still drawn and would hide the sculpted walls.
		for part: Dictionary in Game.building.shell:
			if part.a.y < 2.9 and part.b.y > 0.1 and part.b.z > 4.4 and part.a.z < 8.2 and (part.mesh as MeshInstance3D).material_override.shader == Mats.WALL and Hero.kind_of(Vector3.BACK) == &"wall" and not Game.building.hero_meshes.is_empty():
				if minf(absf(part.b.z - 4.7), absf(part.a.z - 7.9)) < 0.2 or part.a.x > 15.7 or part.b.x < 0.2:
					(part.mesh as MeshInstance3D).visible = false
	await view("01_street", Vector3(4.5, 0.05, 19.6), 0.0, 0.02, not Night.is_day(), 0.0)
	await view("02_at_the_door", Vector3(4.6, 0.05, 15.6), 0.0, -0.05, not Night.is_day(), 0.0)
	Game.building.entry_door.auto_close = 0.0
	Game.building.entry_door.value = 1.2
	Game.building.entry_door._apply()
	await view("03_door_open", Vector3(4.6, 0.05, 15.6), 0.0, -0.05, not Night.is_day(), 0.0)
	Game.building.entry_door.force_closed()
	await view("04_lobby_dark", Vector3(4.5, 0.05, 13.2), 0.0, 0.05, false, 1.0)
	await view("05_lobby_torch", Vector3(4.5, 0.05, 13.2), 0.0, 0.05, true, 1.0)
	await view("06_lobby_desk", Vector3(5.6, 0.05, 11.6), -0.5, -0.25, true, 1.0)
	await view("07_corridor_east", Vector3(0.7, 0.05, 6.3), -PI * 0.5, -0.03, true, 1.0)
	place_hunter(Vector3(11.5, 0.02, 6.3), PI * 0.5, Hunter.State.WANDER)
	await view("08_corridor_it_wanders", Vector3(4.0, 0.05, 6.3), -PI * 0.5, 0.0, true, 1.0)
	place_hunter(Vector3(8.0, 0.02, 6.3), PI * 0.5, Hunter.State.LISTEN)
	await view("09_corridor_it_listens", Vector3(4.6, 0.05, 6.3), -PI * 0.5, 0.0, true, 1.0)
	place_hunter(Vector3(6.4, 0.02, 6.3), PI * 0.5, Hunter.State.HUNT)
	await view("10_corridor_it_hunts", Vector3(4.6, 0.05, 6.3), -PI * 0.5, 0.0, true, 1.0)
	place_hunter(Vector3(6.6, 0.02, 6.9), PI * 0.5, Hunter.State.LISTEN)
	await view("24_it_close", Vector3(4.9, 0.05, 6.3), -PI * 0.5, 0.06, true, 1.0)
	place_hunter(Vector3(6.3, 0.02, 6.5), -PI * 0.5 + 0.5, Hunter.State.WANDER)
	await view("25_it_back", Vector3(4.9, 0.05, 6.3), -PI * 0.5, 0.0, true, 1.0)
	place_hunter(Game.building.nest_pos, 2.2, Hunter.State.DORMANT)
	await view("11_kitchen_fridge", Vector3(13.95, 0.05, 11.1), -0.85, -0.1, true, 1.0)
	await view("12_kitchen_wide", Vector3(10.0, 0.05, 8.8), -2.3, -0.08, true, 1.0)
	await view("13_exam", Vector3(4.05, 0.05, 4.1), 0.35, -0.1, true, 1.0)
	# The exam room from everywhere a player stands. Close to a wall the torch turns itself down, which takes a second.
	for v: Array in [["x_exam_door", Vector3(3.55, 0.05, 5.6), 0.08, -0.05],
			["x_exam_left", Vector3(4.0, 0.05, 3.2), 1.35, -0.12],
			["x_exam_back", Vector3(1.6, 0.05, 1.75), -2.35, -0.08],
			["x_exam_corner", Vector3(2.6, 0.05, 1.6), 0.85, 0.12],
			["x_exam_right", Vector3(3.4, 0.05, 1.6), -0.75, -0.05],
			["x_exam_desk", Vector3(1.75, 0.05, 2.6), 2.05, -0.42],
			["x_exam_sink", Vector3(4.95, 0.05, 2.75), -2.2, -0.25],
			["x_exam_heap", Vector3(1.9, 0.05, 1.9), 0.62, -0.38],
			["x_exam_cabinet", Vector3(3.6, 0.05, 0.75), -0.2, -0.16],
			["x_exam_scale", Vector3(4.75, 0.05, 0.6), -0.45, -0.1]]:
		if wants(v[0]):
			player.place(v[1], v[2])
			player._head.rotation.x = v[3]
			player._pitch = v[3]
			player._set_flashlight(true, true)
			await wait(80)
			await view(v[0], v[1], v[2], v[3], true, 1.0)
	await view("14_stairs", Vector3(7.15, 0.05, 5.6), 0.0, 0.2, true, 1.0)
	await view("15_upper_hall", Vector3(9.6, Building.UP + 0.05, 6.8), PI * 0.5, -0.05, true, 1.0)
	await view("16_balcony_down", Vector3(4.5, Building.UP + 0.05, 7.4), PI, -0.6, false, 1.0)
	await view("17_ward_nest", Vector3(4.2, Building.UP + 0.05, 3.0), 0.85, -0.2, true, 1.0)
	place_hunter(Vector3(4.5, Building.UP + 0.02, 7.3), PI, Hunter.State.WANDER)
	await view("18_lobby_it_is_above", Vector3(4.5, 0.05, 12.6), 0.0, 0.42, false, 1.0)
	await view("19_store", Vector3(13.0, 0.05, 3.7), 0.0, -0.1, true, 1.0)
	# Water, from a crouch: the light has to rake across it.
	place_hunter(Game.building.nest_pos, 2.2, Hunter.State.DORMANT)
	await low_view("x_water_corridor", Vector3(5.75, 0.05, 6.75), -PI * 0.5, -0.36)
	await low_view("x_water_lobby", Vector3(4.6, 0.05, 12.75), 0.05, -0.34)
	await view("x_water_run", Vector3(11.9, 0.05, 6.5), -2.36, -0.22, true, 1.0)
	if wants("x_water_prints"):
		# It came through the puddle and went on; so did you.
		for i in 8:
			Game.building.water.step(Vector3(7.65 + i * 0.72, 0.02, 6.1), Vector3.RIGHT, Water.BARE, 1.0)
			Game.building.water.step(Vector3(7.2 - i * 0.6, 0.02, 7.0), Vector3.LEFT, Water.BOOT, 1.0)
		await view("x_water_prints_yours", Vector3(3.7, 0.05, 6.9), -PI * 0.5, -0.42, true, 1.0)
		await view("x_water_prints_its", Vector3(8.0, 0.05, 6.9), -PI * 0.5, -0.4, true, 1.0)
	if wants("x_water_splash"):
		# A drop's crown, held still at its tallest and a moment later.
		Game.building.set_physics_process(false)
		for held: Array in [[0.07, Vector3(6.8, 0.004, 6.22)], [0.14, Vector3(6.75, 0.004, 6.45)]]:
			Game.building.water.splash(held[1], 1.2)
			for i in Game.building.water._splash_age.size():
				if Game.building.water._splash_age[i] == 0.0:
					Game.building.water._splash_pool[i].set_instance_shader_parameter(&"age", held[0])
					Game.building.water._splash_age[i] = held[0]
		await low_view("x_water_splash", Vector3(6.2, 0.05, 6.3), -PI * 0.5, -0.75)
		Game.building.set_physics_process(true)
	# The extra "water": from where the owner's pictures stand, and the torch turned down into it.
	await view("x_pool_path", Vector3(4.45, 0.05, 21.4), 0.02, -0.16, not Night.is_day(), 0.0)
	await view("x_pool_steps", Vector3(3.6, 0.05, 18.3), -0.22, -0.30, not Night.is_day(), 0.0)
	await view("x_pool_corridor", Vector3(1.6, 0.05, 6.3), -PI * 0.5 - 0.10, -0.20, true, 1.0)
	await view("x_pool_lobby", Vector3(4.05, 0.05, 13.75), -0.22, -0.20, true, 1.0)
	await view("x_pool_lobby_off", Vector3(4.05, 0.05, 13.75), -0.22, -0.20, false, 1.0)
	await view("x_pool_kitchen", Vector3(10.1, 0.05, 8.75), -2.35, -0.36, true, 1.0)
	await view("x_pool_store", Vector3(13.2, 0.05, 4.1), 0.0, -0.30, true, 1.0)
	await view("x_pool_thrown", Vector3(5.6, 0.05, 6.0), -PI * 0.5 - 0.25, -0.42, true, 1.0)
	var pools := Game.building.get_node_or_null(^"StandingWater")
	if pools != null and wants("x_pool_ring"):
		# A foot went in a third of a second ago.
		pools.set_physics_process(false)
		for p in pools.pools:
			if p.name == &"lobby":
				p.rings[0] = Vector4(3.75, 11.75, 0.34, 1.3)
				p.rings[1] = Vector4(3.35, 11.05, 0.80, 1.3)
				p.mat.set_shader_parameter(&"ripples", p.rings)
		await low_view("x_pool_ring", Vector3(3.9, 0.05, 13.0), 0.10, -0.40)
		pools.set_physics_process(true)
	place_hunter(Vector3(9.3, 0.02, 6.75), PI * 0.5, Hunter.State.LISTEN)
	await low_view("x_water_it_mirrored", Vector3(5.55, 0.05, 6.3), -PI * 0.5, -0.08)

	# The corridor's ceiling, from a ladder and from the floor.
	place_hunter(Game.building.nest_pos, 2.2, Hunter.State.DORMANT)
	await view("x_ceiling_up", Vector3(6.6, 0.05, 6.3), -PI * 0.5, 0.85, false, 1.0)
	await view("x_ceiling_up_torch", Vector3(6.9, 0.05, 6.8), -PI * 0.5 + 0.35, 0.95, true, 1.0)
	# What is left of the wing beyond the torn doorway: from down the corridor, from three steps, and leaning in.
	await view("x_wing_9m", Vector3(6.9, 0.05, 6.3), -PI * 0.5, -0.03, true, 1.0)
	await view("x_wing_3m", Vector3(12.9, 0.05, 6.15), -PI * 0.5, -0.05, true, 1.0)
	await view("x_wing_door", Vector3(15.05, 0.05, 5.95), -PI * 0.5 - 0.12, -0.04, true, 1.0)
	await view("x_wing_left", Vector3(15.0, 0.05, 6.75), -PI * 0.5 + 0.42, -0.02, true, 1.0)
	await view("x_wing_dark", Vector3(12.9, 0.05, 6.15), -PI * 0.5, -0.05, false, 1.0)
	await ladder_view("x_walls_lintel", Vector3(2.9, 2.35, 7.2), -PI * 0.5 - 0.85, 0.05)
	await ladder_view("x_ceiling_lid", Vector3(2.55, 1.75, 6.3), -PI * 0.5, 0.30)
	await ladder_view("x_ceiling_plate", Vector3(3.5, 2.35, 6.5), -PI * 0.5 + 0.35, 0.60)
	await ladder_view("x_ceiling_lamp", Vector3(6.75, 2.05, 6.75), -PI * 0.5 + 0.45, 0.35)
	await ladder_view("x_ceiling_pipe", Vector3(4.55, 2.30, 7.05), -PI * 0.5 - 0.75, 0.25)
	await ladder_view("x_ceiling_door", Vector3(12.9, 1.65, 6.3), -PI * 0.5, -0.05)
	await ladder_view("x_ceiling_roof", Vector3(6.4, 4.9, 6.3), -PI * 0.5, 0.45)

	for id: StringName in [&"flat_front", &"flat_living", &"flat_bed"]:
		Game.building.doors[id].value = 1.5
		Game.building.doors[id]._apply()
	await view("30_flat_door", Vector3(8.6, Building.UP + 0.05, 6.8), -PI * 0.5, -0.03, true, 1.0)
	await view("31_flat_hall", Vector3(10.6, Building.UP + 0.05, 7.2), -PI * 0.5 + 0.12, -0.05, false, 1.0)
	await view("32_flat_living", Vector3(11.5, Building.UP + 0.05, 8.5), PI + 0.35, -0.06, false, 1.0)
	await view("x_living_wide", Vector3(12.0, Building.UP + 0.05, 8.9), PI - 0.02, -0.12, false, 1.0)
	await view("x_living_sofa", Vector3(13.0, Building.UP + 0.05, 9.5), 2.21, -0.13, true, 1.0)
	await view("x_living_table", Vector3(12.55, Building.UP + 0.05, 10.55), PI + 0.95, -0.36, true, 1.0)
	await view("x_living_corner", Vector3(12.9, Building.UP + 0.05, 9.9), -PI * 0.5 - 0.75, -0.12, true, 1.0)
	await view("x_living_dresser", Vector3(12.75, Building.UP + 0.05, 10.9), -0.18, -0.10, true, 1.0)
	await view("x_living_coats", Vector3(11.9, Building.UP + 0.05, 6.35), PI + 0.59, -0.32, true, 1.0)
	await view("x_living_heap", Vector3(12.35, Building.UP + 0.05, 6.35), -PI * 0.5 - 0.08, -0.18, true, 1.0)
	await view("x_living_chest", Vector3(11.75, Building.UP + 0.05, 6.35), 0.55, -0.38, true, 1.0)
	await low_view("x_living_low", Vector3(12.05, Building.UP + 0.05, 9.75), 2.55, -0.30)
	await low_view("x_living_rabbit", Vector3(11.75, Building.UP + 0.05, 6.75), PI * 0.5 - 0.28, -0.52)
	await view("33_flat_bed", Vector3(12.0, Building.UP + 0.05, 4.2), -0.2, -0.06, false, 1.0)
	await view("x_bed_owner", Vector3(12.05, Building.UP + 0.05, 4.25), -0.42, -0.24, true, 1.0)
	await view("x_bed_torch", Vector3(12.0, Building.UP + 0.05, 4.2), -0.2, -0.10, true, 1.0)
	await view("x_bed_frame", Vector3(12.00, Building.UP + 0.05, 5.30), -0.50, -0.30, true, 1.0)
	await view("x_bed_marks", Vector3(12.10, Building.UP + 0.05, 4.95), -0.92, -0.74, true, 1.0)
	await view("x_bed_cot", Vector3(11.40, Building.UP + 0.05, 0.72), 0.85, -0.60, true, 1.0)
	await view("x_bed_table", Vector3(14.45, Building.UP + 0.05, 1.15), -PI * 0.5 + 0.32, -0.42, true, 1.0)
	await view("x_bed_corner", Vector3(13.6, Building.UP + 0.05, 1.0), -0.95, -0.30, true, 1.0)
	await view("x_bed_wide", Vector3(14.6, Building.UP + 0.05, 3.5), 0.85, -0.16, true, 1.0)
	await view("x_bed_night", Vector3(12.45, Building.UP + 0.05, 0.62), 1.88, -0.42, true, 1.0)
	await view("x_bed_chest", Vector3(14.30, Building.UP + 0.05, 3.25), -0.98, -0.45, true, 1.0)
	Game.hunter.visible = false      # the nest without its owner
	await view("x_bed_toy", Vector3(1.75, Building.UP + 0.05, 0.98), 0.85, -0.95, true, 1.0)
	Game.hunter.visible = true
	await view("x_torch_down", Vector3(4.0, 0.05, 6.3), -PI * 0.5, -0.9, true, 1.0)
	await view("x_torch_off", Vector3(4.5, 0.05, 13.2), 0.0, -0.1, false, 1.0)

	# The corridor's floor (src/world/hero_floor.gd), close to and by torchlight.
	place_hunter(Game.building.nest_pos, 2.2, Hunter.State.DORMANT)
	await low_view("x_floor_square", Vector3(2.7, 0.05, 6.85), -PI * 0.5, -0.42)
	await low_view("x_floor_bank", Vector3(4.3, 0.05, 6.75), -PI * 0.5 + 0.85, -0.55)
	await low_view("x_floor_south", Vector3(4.6, 0.05, 6.7), -PI * 0.5 - 0.75, -0.5)
	await view("x_floor_down", Vector3(3.2, 0.05, 6.8), -PI * 0.5, -0.8, true, 1.0)
	await view("x_floor_sill", Vector3(3.9, 0.05, 6.6), PI - 0.25, -0.75, true, 1.0)
	await view("x_floor_back", Vector3(9.5, 0.05, 6.8), PI * 0.5, -0.25, true, 1.0)

	await _physics_views()
	await _item_views()
	await _door_views()

	# Close by the corridor's walls, the torch raking along them, without the plants in front.
	if wants("x_walls"):
		for n in (Game.building._zones[&"corridor"] as Node3D).find_children("*", "MultiMeshInstance3D", true, false):
			(n as Node3D).visible = false
	await view("x_walls_near", Vector3(0.7, 0.05, 6.3), -PI * 0.5 + 0.5, -0.03, true, 1.0)
	await view("x_walls_close", Vector3(2.75, 0.05, 5.35), -0.6, -0.1, true, 1.0)
	await view("x_walls_pillar", Vector3(5.32, 0.05, 5.46), -PI * 0.25, -0.5, true, 1.0)
	await view("x_walls_foot", Vector3(4.2, 0.05, 6.1), -0.8, -0.4, true, 1.0)
	await view("x_walls_south", Vector3(0.7, 0.05, 6.3), -PI * 0.5 - 0.5, -0.03, true, 1.0)
	await view("x_walls_solid", Vector3(7.6, 0.05, 6.1), -PI + 0.65, -0.05, true, 1.0)
	await view("x_walls_far", Vector3(12.4, 0.05, 6.3), -PI * 0.5, 0.0, true, 1.0)

	# The ivy by torchlight, an arm away: the thick corner, a garland, and the two
	# masses that frame the corridor.
	await view("x_ivy_corner", Vector3(5.00, 0.05, 5.52), -0.55, 0.28, true, 1.0)
	await view("x_ivy_garland", Vector3(5.12, 0.05, 5.50), -PI * 0.5, 0.30, true, 1.0)
	await view("x_ivy_by_camera", Vector3(1.75, 0.05, 6.95), -2.48, 0.22, true, 1.0)
	await view("x_ivy_under", Vector3(6.55, 0.05, 6.3), -PI * 0.5, 0.80, false, 1.0)
	await view("x_ivy_far_end", Vector3(12.6, 0.05, 6.3), -PI * 0.5 + 0.30, 0.12, true, 1.0)

	# What grows low down (src/world/greens.gd), from a crouch.
	await low_view("x_green_roots", Vector3(5.1, 0.05, 5.7), -PI * 0.5 + 0.75, -0.35)
	await low_view("x_green_lobby", Vector3(2.0, 0.05, 11.6), PI * 0.5 + 0.9, -0.3)
	await low_view("x_green_lobby_mid", Vector3(5.6, 0.05, 11.6), 0.9, -0.22)
	await low_view("x_green_exam", Vector3(2.3, 0.05, 1.2), 0.85, -0.35)
	await low_view("x_green_upper", Vector3(2.4, Building.UP + 0.05, 6.0), 0.5, -0.3)
	await low_view("x_green_stairs", Vector3(8.6, 0.05, 3.4), -0.75, -0.3)

	await view("x_street_spawn", Game.building.spawn_pos, 0.0, 0.04, false, 0.0)
	await view("x_street_back", Vector3(4.5, 0.05, 14.75), PI, 0.04, false, 0.0)
	await view("x_street_left", Vector3(4.5, 0.05, 19.6), 0.75, 0.05, false, 0.0)
	await view("x_street_right", Vector3(4.5, 0.05, 19.6), -0.95, 0.05, false, 0.0)
	await view("x_street_up", Vector3(4.5, 0.05, 17.2), 0.35, 0.42, false, 0.0)

	place_hunter(Vector3(12.0, 0.02, 6.8), PI * 0.5, Hunter.State.WANDER)      # out of the way
	await view("x_ward_door", Vector3(2.75, Building.UP + 0.05, 4.25), 0.0, -0.1, true, 1.0)
	await view("x_ward_nest", Vector3(2.75, Building.UP + 0.05, 1.85), 0.85, -0.32, true, 1.0)
	await view("x_ward_beds", Vector3(2.2, Building.UP + 0.05, 3.8), -0.95, -0.16, true, 1.0)
	await view("x_ward_floor", Vector3(2.35, Building.UP + 0.05, 3.3), -0.62, -0.62, true, 1.0)
	await view("x_ward_hoard", Vector3(1.75, Building.UP + 0.05, 2.75), 1.45, -0.42, true, 1.0)
	await view("x_ward_bed", Vector3(1.95, Building.UP + 0.05, 1.45), 0.68, -0.72, true, 1.0)
	await view("x_ward_wall", Vector3(3.3, Building.UP + 0.05, 1.6), 0.12, -0.18, true, 1.0)
	place_hunter(Game.building.nest_pos, 2.2, Hunter.State.DORMANT)
	await view("x_ward_asleep", Vector3(3.0, Building.UP + 0.05, 2.7), 0.62, -0.24, true, 1.0)
	# The upper storey (src/world/dress_upper.gd): up through the hole, round it, over it.
	await view("x_upper_through", Vector3(6.6, 0.05, 6.3), -PI * 0.5, 0.88, true, 1.0)
	await view("x_upper_through_dark", Vector3(6.6, 0.05, 6.3), -PI * 0.5, 0.88, false, 1.0)
	await view("x_upper_under", Vector3(7.5, 0.05, 6.3), -PI * 0.5, 1.2, false, 1.0)
	await view("x_upper_west", Vector3(4.4, Building.UP + 0.05, 6.5), -PI * 0.5, -0.12, true, 1.0)
	await view("x_upper_edge", Vector3(6.75, Building.UP + 0.05, 6.9), -PI * 0.5 + 0.45, -0.75, true, 1.0)
	await view("x_upper_sky", Vector3(6.2, Building.UP + 0.05, 6.0), -PI * 0.5, 0.42, false, 1.0)
	await view("x_upper_walkway", Vector3(9.0, Building.UP + 0.05, 1.2), PI, -0.1, true, 1.0)
	await view("x_upper_landing", Vector3(7.0, Building.UP + 0.05, -0.3), PI, -0.5, true, 1.0)
	await view("x_upper_steps", Vector3(7.0, 0.9, 3.6), 0.25, -0.35, true, 1.0)
	place_hunter(Game.building.nest_pos, 2.2, Hunter.State.DORMANT)
	await view("x_lobby_wide", Vector3(4.15, 0.05, 13.5), -0.02, 0.2, false, 1.0)
	await view("x_lobby_west", Vector3(4.6, 0.05, 12.0), 1.0, 0.03, true, 1.0)
	await view("x_lobby_mound", Vector3(4.0, 0.05, 13.4), -0.32, -0.32, false, 1.0)
	await view("x_lobby_heart", Vector3(4.15, 0.05, 12.6), -0.62, -0.62, true, 1.0)
	await view("x_lobby_up", Vector3(3.6, 0.05, 13.0), -0.45, 0.85, false, 1.0)
	await view("x_lobby_behind", Vector3(6.1, 0.05, 8.75), -PI * 0.5 - 0.1, -0.3, true, 1.0)
	await view("x_lobby_south", Vector3(4.2, 0.05, 9.2), PI + 0.35, -0.12, true, 1.0)
	# The foot of the walls, where the dirt and the leaves lie.
	for corner: Array in [["x_drift_lobby", Vector3(1.9, 0.05, 9.9), 0.785], ["x_drift_corridor", Vector3(4.9, 0.05, 6.1), -0.75], ["x_drift_exam", Vector3(1.7, 0.05, 0.8), 0.785],
			["x_drift_kitchen", Vector3(10.6, 0.05, 12.3), 2.356], ["x_drift_store", Vector3(14.5, 0.05, 3.1), -2.356], ["x_drift_ward", Vector3(4.4, Building.UP + 0.05, 0.8), -0.785],
			["x_fallen_side", Vector3(4.7, 0.05, 6.6), 0.9], ["x_fallen_east", Vector3(10.9, 0.05, 6.2), -2.0], ["x_fallen_stairs", Vector3(7.05, 0.05, 5.0), 0.0],
			["x_drift_upper", Vector3(1.6, Building.UP + 0.05, 6.3), 0.785], ["x_drift_flat", Vector3(14.3, Building.UP + 0.05, 1.0), -0.785]]:
		await view(corner[0], corner[1], corner[2], -0.5, true, 1.0)
	# The great pieces of what fell (tools/models/fallen_great.py).
	for great: Array in [["x_great_heap", Vector3(4.9, 0.05, 6.35), -2.23, -0.34], ["x_great_hang", Vector3(3.0, 0.05, 6.6), -0.95, -0.02], ["x_great_door", Vector3(4.1, 0.05, 11.5), -2.55, -0.36],
			["x_great_lobby", Vector3(5.5, 0.05, 13.3), -0.72, -0.30], ["x_great_kitchen", Vector3(11.55, 0.05, 10.9), 3.0, -0.30], ["x_great_exam", Vector3(2.5, 0.05, 1.75), 0.75, -0.38]]:
		await view(great[0], great[1], great[2], great[3], true, 1.0)
	var kitchen_door: Draggable = Game.building.doors[&"kitchen"]
	kitchen_door.value = -1.72
	kitchen_door._apply()
	await view("x_kitchen_door", Vector3(11.0, 0.05, 6.6), PI + 0.34, -0.07, true, 1.0)      # the owner's picture 3
	kitchen_door.force_closed()
	await view("x_kitchen_shut", Vector3(11.0, 0.05, 6.6), PI + 0.34, -0.07, true, 1.0)      # what the corridor alone costs from there
	await view("x_kitchen_units", Vector3(11.55, 0.05, 8.75), PI + 0.62, -0.14, true, 1.0)
	await view("x_kitchen_tap", Vector3(12.55, 0.05, 9.42), -1.92, -0.72, true, 1.0)
	await view("x_kitchen_far", Vector3(11.7, 0.05, 11.3), PI + 0.2, -0.05, true, 1.0)
	await view("x_kitchen_table", Vector3(11.3, 0.05, 12.3), 0.95, -0.3, true, 1.0)
	await view("x_kitchen_pantry", Vector3(13.8, 0.05, 12.9), -0.35, -0.08, true, 1.0)
	for d in Game.building.draggables:
		if d.name == "FridgeDoor":
			d.value = -1.75
			d._apply()
			await view("x_kitchen_fridge_open", Vector3(14.0, 0.05, 9.95), -1.35, -0.18, true, 1.0)
			d.force_closed()

	if wants("23_hud"):
		NoiseBus.emit_noise(player.global_position, 38.0, &"step", player, true)
		Game.tension = 0.7
		main.hud.wake()
		await view("23_hud", Vector3(4.6, 0.05, 6.3), -PI * 0.5, 0.0, true, 1.0)
	# The hands at work: walking, running, low down, at a door, picking up, throwing.
	await hands("x_hand_idle", 0.0, 0.0, 0.0, false, &"", 0.0)
	await hands("x_hand_walk", 2.2, 0.5, 0.0, false, &"", 0.0)
	await hands("x_hand_run", 3.9, 0.55, 0.0, false, &"", 0.0)
	await hands("x_hand_crouch", 0.6, 0.3, 1.0, false, &"", 0.0)
	await hands("x_hand_door", 0.0, 0.0, 0.0, true, &"", 0.0)
	await hands("x_hand_pick", 0.0, 0.0, 0.0, false, &"pick", 0.24)
	await hands("x_hand_throw", 0.0, 0.0, 0.0, false, &"throw", 0.20)
	if Extras.on(&"hands"):
		await (load("res://tests/shots_hands.gd") as GDScript).new().run(self)

	# The rest of the interface (only with --touch): buttons down, cues, and left alone.
	if wants("x_hud_pressed"):
		player.inventory.append(&"bottle")
		player.crouching = true
		Game.tension = 1.0
		main.hud.wake()
		main.hud._fingers[7] = {"role": &"button", "id": &"throw"}
		main.hud._stick_id = 8
		main.hud._stick_origin = main.hud._stick_home + Vector2(20, -14)
		main.hud._stick_vec = Vector2(0.45, -0.8)
		await wait(90)
		await view("x_hud_pressed", Vector3(4.6, 0.05, 6.3), -PI * 0.5, 0.0, true, 1.0)
		main.hud._release_all()
		player.crouching = false
	if wants("x_hud_idle"):
		Game.tension = 0.0
		main.hud._awake_left = 0.0
		await wait(200)
		await view("x_hud_idle", Vector3(4.6, 0.05, 6.3), -PI * 0.5, 0.0, true, 1.0)
	await view("x_hud_cue_door", Vector3(4.6, 0.05, 15.4), 0.0, -0.1, false, 0.0)
	await view("x_hud_cue_store", Vector3(13.0, 0.05, 6.9), 0.0, -0.1, true, 1.0)
	await view("x_hud_cue_note", Vector3(5.6, 0.05, 11.6), -0.5, -0.25, true, 1.0)
	if wants("20_note"):
		Game.note_opened.emit("Card pinned by the door", Items.def(&"note_kitchen").text)
		await snap("20_note")
		main.overlays._close_note()
	if wants("21_pause"):
		main.overlays.open_pause()
		await snap("21_pause")
		main.overlays._pause.visible = false
		main.overlays._extras.visible = true
		await snap("21_pause_extras")
		main.overlays._extras.visible = false
		main.overlays.close_pause()
	if wants("22_summary"):
		main.overlays.show_summary({"time": 312.0, "loudest_label": "the fridge door", "catches": 1,
			"items": [&"tin_antibiotics", &"jar_peaches", &"jar_peaches", &"bandage"], "notes": 2})
		await snap("22_summary")
	if wants("x_save_start"):      # the start screen, with a run to go back to
		main.overlays._summary.visible = false
		main.overlays.play_intro(true)
		await snap("x_save_start")
	# The hunter, state by state, then its face at an arm's length.
	for v: Array in [["x_creature_face", Vector3(5.72, 0.02, 6.28), Hunter.State.LISTEN, 0.10], ["x_creature_face3", Vector3(5.72, 0.02, 6.28), Hunter.State.CATCHING, 0.02],
			["x_creature_wander", Vector3(7.2, 0.02, 7.0), Hunter.State.WANDER, 0.0], ["x_creature_search", Vector3(6.9, 0.02, 6.3), Hunter.State.SEARCH, 0.0],
			["x_creature_stunned", Vector3(6.8, 0.02, 6.3), Hunter.State.STUNNED, 0.0]]:
		if wants(v[0]):
			place_hunter(v[1], PI * 0.5, v[2])
			await view(v[0], Vector3(4.9, 0.05, 6.3), -PI * 0.5, v[3], true, 1.0)
	# The turnaround: front, his side, back.
	var turn := 0
	for yaw: float in [PI * 0.5, PI, -PI * 0.5]:
		var shot: String = "x_creature_turn%d" % turn
		turn += 1
		if wants(shot):
			place_hunter(Vector3(7.3, 0.02, 6.3), yaw, Hunter.State.LISTEN)
			await view(shot, Vector3(4.9, 0.05, 6.3), -PI * 0.5, -0.24, true, 1.0)
	if wants("x_creature_run"):
		place_hunter(Vector3(6.9, 0.02, 5.9), PI, Hunter.State.HUNT)
		await view("x_creature_run", Vector3(4.9, 0.05, 6.3), -PI * 0.5, -0.1, true, 1.0)
	if wants("x_creature_asleep"):
		place_hunter(Game.building.nest_pos, 2.2, Hunter.State.DORMANT)
		await view("x_creature_asleep", Vector3(2.7, Building.UP + 0.05, 2.7), 0.83, -0.42, true, 1.0)
	# Its parts, each alone, with a lamp raking from the side: name, joint, offset
	# from it, where the lens stands from there (direction, metres), jaw or not.
	# How it sinks into the corridor: 4 and 10 m off without the torch, 10 m with it.
	for o: Array in [["x_creature_dark4", 4.6, false], ["x_creature_dark10", 1.4, false], ["x_creature_torch4", 4.6, true], ["x_creature_torch10", 1.4, true]]:
		if wants(o[0]):
			place_hunter(Vector3(float(o[1]) + (4.0 if String(o[0]).ends_with("4") else 10.0), 0.02, 6.3), PI * 0.5, Hunter.State.LISTEN)
			await view(o[0], Vector3(o[1], 0.05, 6.3), -PI * 0.5, -0.02, o[2], 1.0)
	# Its head, framed as in the owner's close-up (the whole picture is 0.97 m wide at
	# the face), in that picture's light; from its right; and by the torch at 0.3 m.
	for o: Array in [["x_head_pair", Vector3(0.0, -0.03, -1.0), 1.4, Vector3(0.15, 1.35, -0.15), 5.0, 1.6], ["x_head_side", Vector3(1.0, 0.05, -0.12), 1.4, Vector3(0.3, 1.35, -0.4), 5.0, 1.6],
			["x_head_three", Vector3(-0.72, 0.15, -0.80), 1.2, Vector3(0.15, 1.35, -0.15), 5.0, 1.6], ["x_head_torch", Vector3(0.05, -0.12, -1.0), 0.46, Vector3.ZERO, 0.0, 2.2]]:
		if wants(o[0]):
			place_hunter(Vector3(7.3, 0.02, 6.3), PI * 0.5, Hunter.State.LISTEN)
			await portrait(o[0], o[1], o[2], o[3], o[4], o[5])
	if wants("obj_creature") or Array(only).any(func(x: String) -> bool: return x.begins_with("obj_creature")):
		place_hunter(Vector3(7.3, 0.02, 6.3), PI * 0.5, Hunter.State.LISTEN)
		for o: Array in [["frill", "head", Vector3(-0.10, 0.09, -0.14), Vector3(-0.15, 0.25, -1.0), 0.34], ["skull", "head", Vector3(0.0, 0.11, -0.15), Vector3(0.0, 0.35, -1.0), 0.36],
				["mouth", "head", Vector3(0.0, -0.05, -0.14), Vector3(0.0, 0.02, -1.0), 0.28], ["chest", "chest", Vector3(0.0, 0.06, -0.12), Vector3(0.10, 0.05, -1.0), 0.52],
				["hand", "hand_R", Vector3(0.0, -0.09, -0.03), Vector3(0.75, 0.10, -0.75), 0.36], ["foot", "foot_R", Vector3(0.0, -0.04, -0.09), Vector3(0.45, 0.75, -0.8), 0.40],
				["tendril", "arm_L", Vector3(0.0, 0.14, 0.0), Vector3(-0.35, 0.25, -1.0), 0.42], ["shoulder", "arm_R", Vector3(0.03, 0.03, 0.0), Vector3(0.95, 0.22, -0.55), 0.42],
				["jeans", "hips", Vector3(0.0, -0.18, -0.12), Vector3(0.12, 0.05, -1.0), 0.72], ["jeansback", "hips", Vector3(0.0, -0.12, 0.12), Vector3(0.0, 0.05, 1.0), 0.60],
				["face", "head", Vector3(0.0, 0.03, -0.12), Vector3(0.0, 0.05, -1.0), 0.70]]:
			if not wants("obj_creature_" + String(o[0])):
				continue
			await closeup("obj_creature_" + String(o[0]), hunter.to_global(hunter._body.joint(o[1]) + o[2]), hunter.global_basis * (o[3] as Vector3).normalized(), o[4], -0.12 if o[1] == "head" else 0.55)     # the torch is held lower than its face
	# From the lobby into the corridor and on into the exam room, half a metre at a time: nothing may jump.
	# Run it once more with --no-cull and compare.
	for i in 16:
		await view("x_walk_%02d" % i, Vector3(4.05, 0.05, 10.6 - i * 0.5), 0.0, -0.05, true, 1.0)
	get_tree().paused = false
	print("all shots done", "" if _over == 0 else ", %d OVER their limit" % _over)
	get_tree().quit(0 if _over == 0 else 1)
	print("all shots done")
	# Closing the window politely can hang for minutes while the driver still compiles; the pictures are on disk.
	OS.kill(OS.get_process_id())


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
	await _store_views()
	await view("x_physics_drawer", Vector3(11.4, 0.05, 11.9), PI, -0.72, true, 1.0)


## The storeroom, as in the owner's pictures: from its door, just inside, and with a face to the loaded shelf.
func _store_views() -> void:
	if not only.is_empty() and not Array(only).any(func(o: String) -> bool: return o.begins_with("x_store") or "x_store".contains(o)):
		return
	var door: Draggable = Game.building.doors[&"store"]
	door.value = door.max_value
	door._apply()
	await wait(20)
	await view("x_store_door", Vector3(13.2, 0.05, 5.5), 0.02, -0.08, true, 1.0)
	await view("x_store_in", Vector3(13.0, 0.05, 4.0), 0.0, -0.1, true, 1.0)
	await view("x_store_dark", Vector3(13.0, 0.05, 4.0), 0.0, -0.05, false, 1.0)
	await view("x_store_west", Vector3(13.75, 0.05, 2.5), 0.95, -0.12, true, 1.0)
	await view("x_store_back", Vector3(13.35, 0.05, 1.6), -0.35, -0.2, true, 1.0)
	await view("x_store_up", Vector3(13.2, 0.05, 2.9), -0.15, 0.42, true, 1.0)
	# The three rooms' ceilings, as you see them when you look up from the floor.
	await view("x_lid_kitchen", Vector3(10.2, 0.05, 9.6), -2.45, 0.38, true, 1.0)
	await view("x_lid_exam", Vector3(4.6, 0.05, 3.9), 0.62, 0.42, true, 1.0)
	await view("x_lid_store", Vector3(12.6, 0.05, 4.0), -0.30, 0.36, true, 1.0)
	await view("x_lid_ward", Vector3(4.6, Building.UP + 0.05, 3.9), 0.72, 0.42, true, 1.0)
	await view("x_store_floor", Vector3(13.45, 0.05, 3.2), -0.25, -0.6, true, 1.0)
	await view("x_store_shelf", Vector3(14.05, 0.05, 2.15), -PI * 0.5, -0.62, true, 1.0)
	door.value = 0.0
	door._apply()
	await view("x_store_pier", Vector3(12.95, 0.05, 2.9), 2.45, -0.1, true, 1.0)
	door.force_closed()
## The corridor's joinery (src/world/hero_doors.gd), from as near as a face gets.
func _door_views() -> void:
	# The floor under two doors, where rooms meet.
	await view("x_sill_front", Vector3(4.55, 0.05, 15.4), 0.0, -0.80, false, 0.0)
	if wants("x_sill_bed"):
		var bed: Draggable = Game.building.doors[&"flat_bed"]
		bed.value = 1.4
		bed._apply()
		await view("x_sill_bed", Vector3(12.0, Building.UP + 0.05, 3.5), PI, -0.55, true, 1.0)
	place_hunter(Game.building.nest_pos, 2.2, Hunter.State.DORMANT)
	await view("x_doors_casing", Vector3(3.02, 0.05, 5.2), -0.75, -0.1, true, 1.0)
	await view("x_doors_foot", Vector3(2.9, 0.05, 5.4), -0.72, -0.95, true, 1.0)
	await view("x_doors_hinge", Vector3(4.0, 0.05, 5.0), -0.84, 0.06, true, 1.0)
	await view("x_doors_leaf", Vector3(3.55, 0.05, 5.2), -0.78, -0.16, true, 1.0)
	await view("x_doors_near", Vector3(1.9, 0.05, 6.3), -PI * 0.5 + 0.68, -0.08, true, 1.0)
	await view("x_doors_blind", Vector3(6.3, 0.05, 6.0), -PI * 0.5 - 0.95, -0.1, true, 1.0)
	await view("x_doors_passage", Vector3(7.7, 0.05, 6.2), -PI * 0.5 + 0.8, -0.05, true, 1.0)
	await view("x_doors_lobby", Vector3(2.2, 0.05, 6.2), -PI * 0.5 - 0.7, -0.05, true, 1.0)
	await view("x_doors_exam_side", Vector3(3.0, 0.05, 2.4), PI + 0.4, 0.0, true, 1.0)
	await _iron_views()
	await _pop_views()
	# The street face: from the gate, and up close.
	# The letters on the canopy (src/world/canopy_sign.gd): from the path with the torch up, close under them, and the loose one.
	await view("x_sign_path", Vector3(4.5, 0.05, 18.6), 0.0, 0.50, true, 0.0)
	await view("x_sign_close", Vector3(4.55, 0.05, 17.35), 0.12, 0.74, true, 0.0)
	await view("x_sign_loose", Vector3(5.45, 0.05, 17.05), -0.22, 0.72, true, 0.0)
	await view("x_front_gate", Vector3(4.3, 0.05, 22.0), 0.0, 0.05, not Night.is_day(), 0.0)
	await view("x_front_wet", Vector3(3.2, 0.05, 18.4), -0.35, -0.30, not Night.is_day(), 0.0)
	await view("x_front_left", Vector3(2.9, 0.05, 17.2), 0.42, 0.05, not Night.is_day(), 0.0)
	await view("x_front_right", Vector3(6.0, 0.05, 17.6), -0.50, 0.10, false, 0.0)
	await view("x_front_porch", Vector3(4.2, 0.05, 16.4), -0.12, 0.12, false, 0.0)
	await view("x_front_wall", Vector3(6.75, 0.05, 15.1), 0.05, 0.12, false, 0.0)
	await view("x_front_ivy", Vector3(8.6, 0.05, 15.7), -0.65, 0.05, false, 0.0)
	await view("x_front_sill", Vector3(7.4, 0.05, 15.2), 0.1, -0.12, false, 0.0)
	await view("x_front_ground", Vector3(4.4, 0.05, 18.0), 0.5, -0.75, false, 0.0)
	await view("x_front_yard", Vector3(4.4, 0.05, 16.0), PI + 0.5, -0.08, false, 0.0)
	await view("x_front_carport", Vector3(8.2, 0.05, 19.8), -0.85, 0.0, false, 0.0)
	await view("x_front_torch", Vector3(6.9, 0.05, 14.95), 0.42, 0.10, true, 0.0)
	await view("x_front_birch", Vector3(3.3, 0.05, 18.2), 0.75, 0.02, false, 0.0)
	# Sky, sun and moon from the yard and through every kind of opening.
	await view("x_yard_west", Vector3(7.2, 0.05, 18.6), PI * 0.5, 0.06, false, 0.0)
	await view("x_yard_south", Vector3(4.6, 0.05, 15.6), PI - 0.2, 0.16, false, 0.0)
	Game.building.entry_door.value = 1.4
	Game.building.entry_door._apply()
	await view("x_yard_out", Vector3(4.5, 0.05, 11.9), PI, 0.0, false, 1.0)
	Game.building.entry_door.force_closed()
	await view("x_yard_kitchen", Vector3(12.9, 0.05, 10.2), PI - 0.12, -0.05, false, 1.0)
	await view("x_yard_flat", Vector3(12.8, Building.UP + 0.05, 9.4), PI, -0.08, false, 1.0)
	await view("x_yard_ward", Vector3(3.0, Building.UP + 0.05, 2.0), PI * 0.5 - 0.1, -0.05, false, 1.0)
	await view("x_yard_hole", Vector3(9.9, 0.05, 6.3), PI * 0.5, 0.50, false, 1.0)
	await view("x_yard_lobby", Vector3(4.4, 0.05, 8.8), PI, 0.42, false, 1.0)


## The iron on every door (src/world/iron.gd), from as near as a face gets: [name, eye, what it looks at, door that is opened, how far].
func _iron_views() -> void:
	for v: Array in [["x_iron_blind_hinge", Vector3(6.78, 1.72, 7.46), Vector3(6.635, 1.78, 7.88)], ["x_iron_blind_knob", Vector3(7.42, 1.12, 7.45), Vector3(7.61, 0.98, 7.88)],
			["x_iron_exam_hinge", Vector3(4.38, 1.60, 4.98), Vector3(4.55, 1.78, 4.50)], ["x_iron_exam_foot", Vector3(4.36, 0.62, 4.95), Vector3(4.55, 0.30, 4.50)],
			["x_iron_exam_knob", Vector3(3.95, 1.22, 3.72), Vector3(4.27, 0.98, 3.56)], ["x_iron_exam_strike", Vector3(3.82, 1.12, 4.86), Vector3(3.53, 0.98, 4.52)],
			["x_iron_kitchen_hinge", Vector3(11.22, 1.62, 8.45), Vector3(11.03, 1.78, 8.03)], ["x_iron_kitchen_lock", Vector3(11.80, 1.15, 8.42), Vector3(11.98, 0.99, 8.03)],
			["x_iron_store_knob", Vector3(13.30, 1.18, 5.08), Vector3(13.53, 0.98, 4.63)], ["x_iron_kitchen_open", Vector3(11.75, 1.30, 7.45), Vector3(12.08, 1.0, 8.02), &"kitchen", -1.2],
			["x_iron_front_out", Vector3(4.75, 1.20, 14.5), Vector3(4.98, 1.0, 14.03)], ["x_iron_front_in", Vector3(4.25, 1.62, 13.5), Vector3(4.0, 1.78, 13.97)], ["x_iron_front_bolt", Vector3(4.75, 1.40, 13.42), Vector3(4.92, 1.25, 13.97)],
			["x_iron_flat_hinge", Vector3(9.75, 4.90, 7.02), Vector3(10.17, 4.98, 7.25), &"flat_front", 0.0], ["x_iron_bed_hook", Vector3(11.85, 4.85, 4.05), Vector3(12.05, 4.82, 4.57), &"flat_bed", 0.0], ["x_iron_lobby_knob", Vector3(7.45, 1.18, 8.55), Vector3(7.63, 0.98, 8.12)]]:
		if not wants(v[0]):
			continue
		var d: Draggable = Game.building.doors[v[3]] if v.size() > 3 else null
		var was := d.value if d != null else 0.0
		if d != null:
			d.value = v[4]
			d._apply()
		var way := ((v[2] as Vector3) - (v[1] as Vector3))
		await ladder_view(v[0], v[1], atan2(-way.x, -way.z), asin(way.normalized().y))
		if d != null:
			d.value = was
			d._apply()


## Walking up to the exam room's cabinet: nothing about it may change on the way, so the triangles must not step.
func _pop_views() -> void:
	if not wants("x_exam_pop"):
		return
	var near := Game.building.find_children("Exam_cabinet", "MeshInstance3D", true, false)[0] as MeshInstance3D
	var mid := near.global_transform * near.mesh.get_aabb().get_center()
	for off: float in [1.6, 2.6, 2.8, 3.6, 4.6]:
		var eye := Vector3(mid.x, 1.65, mid.z) + Vector3(sin(-0.12), 0.0, cos(0.12)) * sqrt(off * off - pow(1.65 - mid.y, 2.0))
		var way := mid - eye
		await ladder_view("x_exam_pop_%d" % roundi(off * 10.0), eye, atan2(-way.x, -way.z), asin(way.normalized().y))


## Things you can pick up, where they lie, held out in front, and in the air (src/world/items.gd).
func _item_views() -> void:
	# Wherever the storeroom put them: an arm's length off, from the middle of the room.
	for id: StringName in [&"lamp_oil", &"first_aid", &"rope", &"battery", &"water_bottle"]:
		for p in Game.building.find_children("*", "StaticBody3D", true, false):
			if not p is Pickup or (p as Pickup).item_id != id or Game.graph.room_at((p as Pickup).global_position) != &"store":
				continue
			var at := (p as Pickup).global_position
			var away := Vector3(13.0 - at.x, 0.0, 2.2 - at.z).normalized()
			var from := at + away * 0.85
			await view("x_items_store_" + String(id), Vector3(from.x, 0.05, from.z), atan2(away.x, away.z), -atan2(1.62 - at.y, 0.85), true, 1.0)
			break
	await view("x_items_note", Vector3(10.75, 0.05, 7.05), PI, -0.12, true, 1.0)
	await view("x_items_desk", Vector3(6.75, 0.05, 10.75), 0.0, -0.62, true, 1.0)
	await view("x_items_locker", Vector3(1.25, Building.UP + 0.05, 2.75), PI * 0.5, -0.72, true, 1.0)
	var held := Node3D.new()
	add_child(held)
	for id: StringName in [&"bottle", &"jar_peaches", &"note_reception", &"first_aid"]:
		if not wants("x_items_hand_" + String(id)):
			continue
		player.place(Vector3(3.2, 0.05, 6.3), -PI * 0.5)
		var thing := Items.build_held(id)
		held.add_child(thing)
		player._pitch = -0.12
		player._head.rotation.x = -0.12
		await wait(3)
		held.global_transform = player.cam.global_transform * Transform3D(Basis.from_euler(Vector3(1.1 if id == &"note_reception" else 0.25, 0.3, 0.12)), Vector3(-0.12, -0.17, -0.42))
		await view("x_items_hand_" + String(id), Vector3(3.2, 0.05, 6.3), -PI * 0.5, -0.12, true, 1.0)
		thing.queue_free()
	held.queue_free()
	if wants("x_items_shards"):
		player.place(Vector3(1.0, 0.05, 6.3), -PI * 0.5)
		for toss: Array in [[&"bottle", Vector3(3.2, 0.9, 6.05), Vector3(0.5, -5.5, 0.1)], [&"jar_peaches", Vector3(3.35, 0.9, 6.5), Vector3(0.3, -5.5, 0.0)]]:
			var t := Thrown.create(toss[0])
			Game.building.add_child(t)
			t.global_position = toss[1]
			t.linear_velocity = toss[2]
		for i in 330:
			await get_tree().physics_frame
		await low_view("x_items_shards", Vector3(2.75, 0.05, 6.3), -PI * 0.5, -0.62)
	if wants("x_items_flight"):
		var flying: Array = []
		for toss: Array in [[&"bottle", Vector3(4.5, 1.45, 6.1)], [&"jar_peaches", Vector3(4.7, 1.2, 6.65)], [&"can_beans", Vector3(4.6, 1.75, 6.5)]]:
			var t := Thrown.create(toss[0])
			Game.building.add_child(t)
			t.freeze = true
			t.global_transform = Transform3D(Basis.from_euler(Vector3(1.0, 0.4, 0.9) * (1.0 + flying.size())), toss[1])
			flying.append(t)
		await view("x_items_flight", Vector3(3.2, 0.05, 6.3), -PI * 0.5, 0.0, true, 1.0)
		for t: Thrown in flying:
			t.queue_free()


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


## `--who`: what is really drawn in this view, dearest first (tests/weigh.gd).
func _who() -> void:
	for g: GeometryInstance3D in Game.building.find_children("*", "MeshInstance3D", true, false):
		if g.has_meta(&"lump"):
			var th: Array = (Game.building.get_node("PortalCull") as PortalCull)._things.filter(func(x: PortalCull.Thing) -> bool: return x.g == g)
			if not th.is_empty() and not th[0].off:
				print("   lump %s %d triangles %.1f m off, of %s" % [g.get_parent().name, (g as MeshInstance3D).mesh.surface_get_array_index_len(0) / 3, (Game.building.get_node("PortalCull") as PortalCull).gap_to(th[0].box), g.get_meta(&"lump")])
	print(Weigh.table(Weigh.view(get_tree(), get_viewport().get_camera_3d(), player._light)))
	var cull := Game.building.get_node("PortalCull") as PortalCull
	# `--at=x,y`: what lies under that pixel, nearest first, and how plain it is drawn.
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--at="):
			var cam := get_viewport().get_camera_3d()
			var spot := arg.trim_prefix("--at=").split_floats(",")
			var from := cam.project_ray_origin(Vector2(spot[0], spot[1]))
			var along := cam.project_ray_normal(Vector2(spot[0], spot[1]))
			var under: Array = []
			for t: PortalCull.Thing in cull._things:
				if is_instance_valid(t.g) and t.g.is_visible_in_tree():
					var hit: Variant = t.box.intersects_ray(from, along)
					if hit != null:
						under.append([from.distance_to(hit), "%s/%s plain %d off %s bias %.2f rows %s" % [t.g.get_parent().name, t.g.name, t.plain, t.off, t.now, t.rows]])
			under.sort_custom(func(x: Array, y: Array) -> bool: return x[0] < y[0])
			for u: Array in under:
				print("   at %.1f m  %s" % u)
	# And what the light edition leaves out though it is in sight.
	for t: PortalCull.Thing in cull._things:
		if is_instance_valid(t.g) and t.off and t.chosen and t.drawer == null and t.g.is_visible_in_tree() and not t.dark:
			print("   out %s/%s  %.2f m wide, %.1f m off, %d triangles" % [t.g.get_parent().name, t.g.name, t.box.get_longest_axis_size(), cull.gap_to(t.box), t.full])


## What this view asks for, before detail levels: triangles by kind of thing, for the
## picture and for the torch's shadow, heaviest first.
func _weigh() -> void:
	var eye := player.cam.global_position
	var seen := {}
	var shadow := {}
	var planes := player.cam.get_frustum()
	for z: StringName in Game.building._zones:
		var holder: Node3D = Game.building._zones[z]
		if not holder.visible:
			continue
		for n: GeometryInstance3D in holder.find_children("*", "GeometryInstance3D", true, false):
			if not n.is_visible_in_tree():
				continue
			var mesh: Mesh = (n as MultiMeshInstance3D).multimesh.mesh if n is MultiMeshInstance3D else ((n as MeshInstance3D).mesh if n is MeshInstance3D else null)
			if mesh == null:
				continue
			var box := n.global_transform * n.get_aabb()
			var far := eye.distance_to(box.get_center())
			if (n.visibility_range_begin > 0.0 and far < n.visibility_range_begin) or (n.visibility_range_end > 0.0 and far > n.visibility_range_end):
				continue
			var out := false
			for plane: Plane in planes:
				out = out or plane.is_point_over(box.get_support(-plane.normal))
			var tris := _faces(mesh) * ((n as MultiMeshInstance3D).multimesh.instance_count if n is MultiMeshInstance3D else 1)
			var kind := "%s/%s" % [z, String(n.get_meta(&"hero")).get_file().get_basename() if n.has_meta(&"hero") else (mesh.resource_name if mesh.resource_name != "" else String(n.name))]
			kind = kind.rstrip("0123456789_")
			if not out and n.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
				seen[kind] = int(seen.get(kind, 0)) + tris
			if n.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF and far < 20.0:
				shadow[kind] = int(shadow.get(kind, 0)) + tris
	for part: Array in [["picture", seen], ["shadow", shadow]]:
		var rows: Array = []
		var total := 0
		for k: String in part[1]:
			rows.append([part[1][k], k])
			total += int(part[1][k])
		rows.sort_custom(func(x: Array, y: Array) -> bool: return x[0] > y[0])
		var line := "  %s %d:" % [part[0], total]
		for i in mini(16, rows.size()):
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
	# Stopped in the middle of a stride, facing whatever it last heard ahead of it.
	var pace: float = {Hunter.State.WANDER: Hunter.SPEED_WANDER, Hunter.State.INVESTIGATE: Hunter.SPEED_INVESTIGATE,
			Hunter.State.HUNT: Hunter.SPEED_HUNT, Hunter.State.SEARCH: Hunter.SPEED_SEARCH}.get(state, 0.0)
	hunter.velocity = -hunter.global_basis.z * pace
	hunter.last_heard_time = Game.now()
	hunter.last_heard_pos = pos - hunter.global_basis.z * 3.0
	hunter._gait = 0.62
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
	await wait(2)
	for i in 40:
		player._update_bounce(1.0 / 30.0)      # the eye has got used to the light
	await snap(shot)


## With the eye at an exact place in the air, torch on.
func ladder_view(shot: String, eye: Vector3, yaw: float, pitch: float) -> void:
	if not wants(shot):
		return
	player.set_physics_process(false)
	await view(shot, eye - Vector3(0.0, player._eye, 0.0), yaw, pitch, true, 1.0)
	player.set_physics_process(true)


## One moment of the hands, held still. The player is stopped so that nothing moves them on.
func hands(shot: String, speed: float, phase: float, crouched: float, pushing: bool, task: StringName, after: float) -> void:
	if not wants(shot):
		return
	player.place(Vector3(0.7, 0.05, 6.3), -PI * 0.5)
	player._pitch = -0.05
	player._head.rotation.x = -0.05
	player._set_flashlight(true, true)
	main._inside_mix = 1.0
	await wait(3)
	player.set_process(false)
	var held := player._held
	for i in 60:
		held.move(1.0 / 60.0, speed, phase, 1.0, crouched, pushing, 0.0, 1.0)
	if task == &"pick":
		held.reach(Vector3(0.05, -0.35, -1.1))
	elif task == &"throw":
		held.fling()
	for i in int(after * 60.0):
		held.move(1.0 / 60.0, speed, phase, 1.0, crouched, pushing, 0.0, 1.0)
	player._rig.position = Player.HAND_REST + held.shift
	player._rig.global_basis = player.cam.global_basis * Basis.from_euler(held.turn)
	await snap(shot)
	player.set_process(true)


## Down by the floor with the torch on, two rings already spreading in front.
func low_view(shot: String, pos: Vector3, yaw: float, pitch: float) -> void:
	if not wants(shot):
		return
	player.crouching = true
	player._eye = 0.62
	var ahead := pos + Vector3(-sin(yaw), 0.0, -cos(yaw)) * 1.5
	Game.building.ripple_at(ahead + Vector3(0.12, 0.0, 0.2), 1.0)
	await wait(18)
	Game.building.ripple_at(ahead - Vector3(0.25, 0.0, 0.18), 1.2)
	await view(shot, pos, yaw, pitch, true, 1.0)
	player.crouching = false


## One thing seen from close by, lit from the side by a lamp like the torch.
## The hunter's head from `from` (in its own space), `far` metres off, lit by a lamp
## `above` it and a weaker one beside the lens.
func portrait(shot: String, from: Vector3, far: float, above: Vector3, high: float, low: float) -> void:
	player.place(Vector3(4.0, 0.05, 6.3), -PI * 0.5)
	player._set_flashlight(false, true)
	main._inside_mix = 1.0
	var xf := hunter._body._head.global_transform.orthonormalized()
	var at := xf * Vector3(-0.007, 0.042 if far > 0.6 else -0.02, -0.157)
	var cam := Camera3D.new()
	cam.fov = 22.0 if far > 0.6 else 46.0
	cam.near = 0.03
	add_child(cam)
	cam.global_position = at + xf.basis * from.normalized() * far
	cam.look_at(at, xf.basis.y)
	cam.current = true
	var lamps: Array[SpotLight3D] = []
	for l: Array in [[xf * above, high], [cam.global_position + cam.global_basis * Vector3(0.16, -0.14, 0.0), low]]:
		if l[1] > 0.0:
			var lamp := SpotLight3D.new()
			lamp.light_energy = l[1]
			lamp.light_color = Color(1.0, 0.95, 0.87)
			lamp.spot_range = 5.0
			lamp.spot_angle = 34.0
			lamp.shadow_enabled = true
			add_child(lamp)
			lamp.global_position = l[0]
			lamp.look_at(at + Vector3(0.001, 0.0, 0.0))
			lamps.append(lamp)
	await wait(4)
	await snap(shot)
	for lamp in lamps:
		lamp.queue_free()
	cam.queue_free()
	player.cam.current = true


func closeup(shot: String, at: Vector3, from: Vector3, far: float, up := 0.55) -> void:
	player.place(Vector3(4.0, 0.05, 6.3), -PI * 0.5)
	player._set_flashlight(false, true)
	main._inside_mix = 1.0
	var cam := Camera3D.new()
	cam.fov = 46.0
	cam.near = 0.03
	add_child(cam)
	cam.global_position = at + from * far
	cam.look_at(at)
	cam.current = true
	var lamp := SpotLight3D.new()
	lamp.light_energy = 2.2
	lamp.light_color = Color(1.0, 0.94, 0.84)
	lamp.spot_range = 4.0
	lamp.spot_angle = 40.0
	lamp.shadow_enabled = true
	add_child(lamp)
	lamp.global_position = at + from * 0.75 + cam.global_basis.x * 0.65 + Vector3.UP * up
	lamp.look_at(at)
	await wait(4)
	await snap(shot)
	lamp.queue_free()
	cam.queue_free()
	player.cam.current = true


## With the real sky (`--extras=heavens`), `--hours=15.5,17.2,2` takes the same view at each of these hours; `--torch=off` puts the torch away.
func snap(shot: String) -> void:
	if main.real_light != null:
		var hours := PackedStringArray()
		for a in OS.get_cmdline_user_args():
			if a.begins_with("--hours="):
				hours = a.trim_prefix("--hours=").split(",")
			elif a == "--torch=off":
				player._set_flashlight(false, true)
			elif a.begins_with("--lapse="):      # from,to,pictures: a whole day in a film, from one spot
				await _lapse(shot, a.trim_prefix("--lapse=").split_floats(","))
				return
		for h in hours:
			main.real_light.set_hour(h.to_float())
			await wait(30)
			main.real_light.settle()
			await _snap("%s_%05.2f" % [shot, h.to_float()])
		if not hours.is_empty():
			return
		await wait(20)
		main.real_light.settle()
		await wait(20)
	await _snap(shot)


func _lapse(shot: String, how: PackedFloat64Array) -> void:
	var seen := -1.0
	for i in int(how[2]):
		var at := lerpf(how[0], how[1], i / (how[2] - 1.0))
		Heavens.day = int(at / 24.0)
		main.real_light.set_hour(fposmod(at, 24.0))
		# The eye follows as it would if the hours really passed so fast, and does not twitch with every cloud.
		seen = main.real_light.seen if seen < 0.0 else exp(lerpf(log(seen), log(main.real_light.seen), 0.12))
		Eye.settle(seen)
		main.real_light._tell()
		await RenderingServer.frame_post_draw
		await get_tree().process_frame
		Eye.settle(seen)
		main.real_light._tell()
		await RenderingServer.frame_post_draw
		var img := get_viewport().get_texture().get_image()
		img.resize(1280, 720, Image.INTERPOLATE_BILINEAR)
		img.save_jpg(OUT + "%s_lapse_%04d.jpg" % [shot, i], 0.92)
	print("saved ", shot, " as a film of ", int(how[2]), " pictures")


func _snap(shot: String) -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--sunray="):
			for spot in arg.trim_prefix("--sunray=").split(";"):
				var c := spot.split_floats(",")
				print("saved from ", spot, ": ", preload("res://tests/sun_ray.gd").ask(main, Vector3(c[0], c[1], c[2]), Heavens.sun_dir))
	for i in 8:
		await get_tree().physics_frame      # which rooms are drawn is decided here, not by the picture's own clock
	await wait(14)     # long enough for the still shadow maps to settle: the counts are steady-state
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.save_png(OUT + shot + ".png")
	if OS.get_cmdline_user_args().has("--who"):
		_who()
	if OS.get_cmdline_user_args().has("--count"):
		var line := " "
		for z: StringName in Game.building._zones:
			var holder: Node3D = Game.building._zones[z]
			line += " %s=%s/%d" % [z, "on" if holder.visible else "off", holder.find_children("*", "GeometryInstance3D", true, false).size()]
		print(line)
		_weigh()
	print("saved ", shot, "  tris ", int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)),
		"  draws ", int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)),
		"  objects ", int(Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME)), "  ", _parts())
	# In the light edition (--light) the numbered views are held to what a phone can draw.
	if Edition.light() and shot.left(2).is_valid_int() and (Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) > Weigh.TRIANGLES or Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME) > Weigh.DRAWS):
		_over += 1
		print("OVER ", shot, ": the limit is ", Weigh.TRIANGLES, " triangles and ", Weigh.DRAWS, " draws")


## The same counters apart: what the picture itself draws, and what the shadow maps redraw for it.
func _parts() -> String:
	var rid := get_viewport().get_viewport_rid()
	var out := ""
	for part: Array in [["picture", RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE], ["shadow", RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW]]:
		out += "%s %d/%d  " % [part[0], RenderingServer.viewport_get_render_info(rid, part[1], RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME),
			RenderingServer.viewport_get_render_info(rid, part[1], RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)]
	return out
