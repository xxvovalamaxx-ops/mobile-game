extends "res://tests/shots.gd"
## The apartment by itself, quickly: everything else is sent away before the first frame.
##   ... res://tests/x_bench_living.tscn -- --skip-intro "--at=name,d|t|l,x,y,z,yaw,pitch;name,c,x,y,z,fx,fy,fz,far" [--count] [--who]
## d by daylight, t with the torch, l crouching with the torch, c one thing from close by.

const KEEP: Array[StringName] = [&"flat_living", &"flat_hall", &"flat_bed", &"flat_front", &"upper"]


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	var began := Time.get_ticks_msec()
	main = load("res://scenes/main.tscn").instantiate()
	var game := GDScript.new()
	game.source_code = FileAccess.get_file_as_string("res://src/main.gd").replace("Building.new()", "load(\"res://tests/x_bench_flat.gd\").new()")
	game.reload()
	main.set_script(game)
	add_child(main)
	var b := Game.building
	print("flat_ built in ", Time.get_ticks_msec() - began, " ms")
	for z: StringName in b._zones:
		if not KEEP.has(z):
			(b._zones[z] as Node3D).position.y = -300.0
	for p in b.find_children("*", "ReflectionProbe", true, false):
		if (p as Node3D).global_position.x < 8.5 or (p as Node3D).global_position.y < 3.0:
			p.queue_free()
	for lamp: Array in b._day_lights:
		var l := lamp[0] as Light3D
		if l.global_position.y < 3.0 or l.global_position.x < 7.0:
			l.visible = false
	await wait(40)
	player = Game.player
	hunter = Game.hunter
	hunter.set_physics_process(false)
	hunter.visible = false
	Game.director.set_physics_process(false)
	for id: StringName in [&"flat_front", &"flat_living", &"flat_bed"]:
		for d in b.find_children("Door_" + String(id), "", true, false):
			(d as Draggable).auto_close = 0.0
			(d as Draggable).value = 1.45
			(d as Draggable)._apply()
	for n in b.find_children("*", "MultiMeshInstance3D", true, false):
		if (n as MultiMeshInstance3D).multimesh == null or (n as MultiMeshInstance3D).multimesh.mesh == null:
			print("flat_ NULL MESH ", n.get_path())
	if OS.get_cmdline_user_args().has("--void"):       # only what this room itself puts up; everything open is pink
		for s: Dictionary in b.shell:
			(s.mesh as Node3D).visible = false
		main._env.background_mode = Environment.BG_COLOR
		main._env.background_color = Color(1.0, 0.0, 1.0)
		main._env.background_energy_multiplier = 6.0
		main._env.fog_enabled = false
		main._env.glow_enabled = false
	if OS.get_cmdline_user_args().has("--bare"):       # as after a bake: no stand-in lamps, so the counts mean something
		for lamp: Array in b._day_lights:
			(lamp[0] as Light3D).visible = false
	if OS.get_cmdline_user_args().has("--day") and Night.is_day():        # roughly what the bake will put there
		BakedLight.set_levels(1.0, 0.0, 0.10, false)
		for w: Array in HeroLiving.WINDOWS:
			for off: float in [0.5, 1.7]:
				var o := OmniLight3D.new()
				o.position = (w[0] as Vector3) + Vector3.FORWARD.rotated(Vector3.UP, 0.0) * 0.0 + Basis(Vector3.UP, w[1]) * Vector3(0.0, -0.1, off)
				o.omni_range = 7.5
				o.omni_attenuation = 1.1
				o.light_energy = 0.42
				o.light_specular = 0.3
				o.light_color = Color(0.90, 0.95, 0.90)
				b.add_child(o)
	if OS.get_cmdline_user_args().has("--count"):
		_stats()
	for a in OS.get_cmdline_user_args():
		if not a.begins_with("--at="):
			continue
		for v in a.trim_prefix("--at=").split(";", false):
			var f := v.split(",")
			var at := Vector3(float(f[2]), float(f[3]), float(f[4]))
			match f[1]:
				"c":
					await closeup(f[0], at, Vector3(float(f[5]), float(f[6]), float(f[7])).normalized(), float(f[8]))
				"l":
					await low_view(f[0], at, float(f[5]), float(f[6]))
				_:
					await view(f[0], at, float(f[5]), float(f[6]), f[1] == "t", 1.0)
	print("all shots done")
	OS.kill(OS.get_process_id())      # it can hang for minutes while closing, and hold up the queue


func closeup(shot: String, at: Vector3, from: Vector3, far: float, up := 0.55) -> void:
	player.place(Vector3(12.0, Building.UP + 0.05, 9.0), 0.0)       # the rooms are drawn for whoever stands in them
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


## The bench has no portal cull; the plain table is all it needs.
func _who() -> void:
	print(Weigh.table(Weigh.view(get_tree(), get_viewport().get_camera_3d(), player._light)))
