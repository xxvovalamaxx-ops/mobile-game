extends Node3D
## Dev tool: one item at a time, as close as a face can get, in the game's own
## light and materials: with the torch raking across it, and in dim daylight.
##
##   godot --rendering-method mobile res://tests/stand_items.tscn -- --only=bottle,jar [--spin]

const OUT := "res://tests/shots/"
const LYING: Array[StringName] = [&"note_reception", &"polaroid", &"keys", &"rope"]

var torch: SpotLight3D
var spill: SpotLight3D
var day: SpotLight3D
var fill: OmniLight3D
var cam: Camera3D
var only: PackedStringArray = []


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			only = a.trim_prefix("--only=").split(",")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.012, 0.013, 0.012)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.72, 0.68)
	env.ambient_light_energy = 0.1
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.35
	env.glow_enabled = true
	env.glow_intensity = 0.55
	env.glow_strength = 0.95
	env.glow_bloom = 0.02
	env.glow_hdr_threshold = 1.1
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.12
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	cam = Camera3D.new()
	cam.near = 0.02
	cam.fov = 40.0
	add_child(cam)
	cam.current = true
	torch = _spot(Color(1.0, 0.97, 0.9), 34.0, 1.6)
	day = _spot(Color(0.8, 0.9, 0.95), 40.0, 3.0)
	fill = OmniLight3D.new()
	fill.omni_range = 6.0
	fill.light_specular = 0.1
	add_child(fill)
	_room()
	for id: StringName in Items.DB.keys() + [&"pack"]:
		if only.is_empty() or Array(only).any(func(o: String) -> bool: return String(id).contains(o)):
			await _show(id)
	get_tree().quit()


func _spot(color: Color, angle: float, soft: float) -> SpotLight3D:
	var l := SpotLight3D.new()
	l.spot_range = 8.0
	l.spot_angle = angle
	l.spot_attenuation = 0.9
	l.light_color = color
	l.shadow_enabled = true
	l.shadow_bias = 0.02
	l.shadow_blur = soft
	add_child(l)
	return l


## A shelf and the wall behind it: glass is judged by what shows through it.
func _room() -> void:
	for part: Array in [[Vector3(1.6, 0.03, 0.5), Vector3(0, -0.015, 0), &"wood"], [Vector3(3.0, 2.0, 0.05), Vector3(0, 0.4, -0.3), &"concrete"]]:
		var mi := MeshInstance3D.new()
		var box := BoxMesh.new()
		box.size = part[0]
		mi.mesh = box
		mi.position = part[1]
		mi.material_override = Mats.get_mat(part[2])
		add_child(mi)


func _show(id: StringName) -> void:
	var thing := Items.build_visual(id)
	add_child(thing)
	var size := Loose.bounds(thing)
	if id == &"note_kitchen":
		thing.rotation = Vector3(PI * 0.5, 0, 0)
		thing.position = Vector3(0, size.z * 0.5 + 0.03, -0.27)
	else:
		thing.rotation.y = 0.35
	var mid := thing.position + Vector3(0, size.y * 0.5 if id != &"note_kitchen" else 0.0, 0)
	var big := maxf(maxf(size.x, size.y), size.z)
	var low := 0.95 if LYING.has(id) else 0.22
	# Half a metre off with the torch from one side, then as near as an eye can
	# focus with the torch where the hand holds it, then daylight.
	for v: Array in [["a", 0.5, 0.0], ["b", 0.25, 0.25], ["c", 0.42, -0.5]]:
		var far: float = maxf(v[1], big * (1.12 if v[0] != "b" else 0.75) * (1.5 if big > 0.32 else 1.0))
		var dir := Vector3(sin(v[2]) * cos(low), sin(low), cos(v[2]) * cos(low))
		cam.look_at_from_position(mid + dir * far, mid)
		cam.fov = 40.0 if v[0] != "b" or big > 0.16 else 26.0
		var right := cam.global_basis.x
		var lamp := cam.global_position + (Vector3(-0.45, 0.25, 0.0) if v[0] == "a" else right * 0.16 - cam.global_basis.y * 0.16)
		lamp.y = maxf(lamp.y, 0.06)      # never under the shelf
		torch.look_at_from_position(lamp, mid)
		day.look_at_from_position(mid + Vector3(-0.5, 1.5, 0.9), mid)
		fill.position = mid + Vector3(0.8, 0.7, 1.2)
		torch.light_energy = 0.0 if v[0] == "c" else (0.9 if v[0] == "a" else 0.55)
		day.light_energy = 1.1 if v[0] == "c" else 0.0
		fill.light_energy = 0.1 if v[0] == "c" else 0.035
		for i in 9:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(OUT + "%s_%s.png" % [id, v[0]])
	print("saved ", id, "  size ", size, "  tris ", int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)), "  draws ", int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)))
	thing.queue_free()
	await get_tree().process_frame
