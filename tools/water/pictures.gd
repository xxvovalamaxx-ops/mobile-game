extends Node
## Takes the pictures that standing water mirrors: each room's walls and ceiling, and the front of the house, seen square
## on, as bare colour (a plain light from the camera, nothing else). Once, here; the game only looks them up
## (src/shaders/standing_water.gdshader).
##
##   bash heavy.sh 420 godot --path . --rendering-method mobile --audio-driver Dummy res://tools/water/pictures.tscn -- --skip-intro
##
## Run it again when a wall, a door or the front changes. Writes assets/textures/standing_water/<place>_mirror.png
## (colour; alpha: rooms = how much open sky shines through there, yard = 1 where there is house) and mirrors.json
## (where in the picture each side lies).

const OUT := "res://assets/textures/standing_water/"

## place: [low corner, high corner, how far before each side the camera stands (-z, +z, -x, +x, top), pixels a metre,
## the sides (-z, +z, top, -x, +x) with the open air behind them: a gap there is sky, in the others it is a dark room]
const ROOMS := {
	"corridor": [Vector3(0.05, 0.0, 4.72), Vector3(15.95, 2.95, 7.88), [1.0, 1.0, 1.4, 1.2, 1.0], 64.0, [2]],
	"lobby": [Vector3(0.1, 0.0, 8.1), Vector3(8.9, 6.4, 13.95), [2.35, 1.1, 1.2, 3.3, 2.0], 64.0, [1, 2]],
	"kitchen": [Vector3(9.12, 0.0, 8.12), Vector3(13.3, 2.95, 13.95), [1.0, 1.0, 1.1, 1.0, 1.0], 96.0, [1]],
	"store": [Vector3(10.1, 0.0, -0.8), Vector3(15.9, 2.9, 4.5), [1.0, 0.7, 1.2, 1.0, 0.9], 80.0, [2]],
}
const HOUSE := [Rect2(-0.2, -0.2, 16.5, 6.75), 14.08, 100.0]                    # x, y of what is seen; its plane; pixels a metre
const CANOPY := [Vector3(2.60, 2.70, 14.1), Vector3(6.40, 3.32, 15.66)]          # its fascia is a second picture, in front of the wall

var b: Building
var view: SubViewport
var cam: Camera3D
var lamp: DirectionalLight3D
var said := {}


func _ready() -> void:
	var main: Node = load("res://scenes/main.tscn").instantiate()
	add_child(main)
	for i in 40:
		await get_tree().process_frame
	b = Game.building
	b._open_frames = 1 << 30
	for i in 3:
		await get_tree().physics_frame
	b.set_physics_process(false)
	b.set_process(false)
	if b.water != null:
		b.water.set_process(false)
		b.water.visible = false
	Game.player.visible = false
	Game.player.set_physics_process(false)
	Game.hunter.visible = false
	Game.hunter.set_physics_process(false)
	for l in b.loose:      # they get moved about
		if is_instance_valid(l):
			l.visible = false
	for n in get_tree().root.find_children("*", "Light3D", true, false):
		(n as Light3D).visible = false
	for n in get_tree().root.find_children("*", "GPUParticles3D", true, false) + get_tree().root.find_children("*", "CPUParticles3D", true, false):
		(n as Node3D).visible = false
	for room: StringName in b.floors:
		(b.floors[room] as ShaderMaterial).set_shader_parameter("torch_at", Vector4.ZERO)
	view = SubViewport.new()
	view.transparent_bg = true
	view.mesh_lod_threshold = 0.0
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	view.msaa_3d = Viewport.MSAA_4X
	add_child(view)
	cam = Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color.BLACK
	env.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	cam.environment = env
	view.add_child(cam)
	cam.current = true
	lamp = DirectionalLight3D.new()
	lamp.light_specular = 0.0
	add_child(lamp)
	for place: String in ROOMS:
		await _room(place)
	await _house()
	var f := FileAccess.open(OUT + "mirrors.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(said))
	f.close()
	print("pictures done")
	OS.kill(OS.get_process_id())      # as tests/shots.gd: the way out hangs


## One look, `wide` x `high` metres, from `at` along `along`.
func _take(at: Vector3, along: Vector3, up: Vector3, wide: float, high: float, scale: float, deep: float) -> Image:
	view.size = Vector2i(roundi(wide * scale), roundi(high * scale))
	cam.size = high
	cam.keep_aspect = Camera3D.KEEP_HEIGHT
	cam.near = 0.001
	cam.far = deep
	cam.look_at_from_position(at, at + along, up)
	lamp.basis = Basis.looking_at(along, up)
	for i in 3:
		await RenderingServer.frame_post_draw
	return view.get_texture().get_image()


func _light(colour: bool) -> void:
	lamp.visible = colour
	BakedLight.set_levels(0.0, 0.0, 0.0, true)
	RenderingServer.global_shader_parameter_set(&"sky_left", Vector3.ZERO if colour else Vector3.ONE)


func _room(place: String) -> void:
	var lo: Vector3 = ROOMS[place][0]
	var hi: Vector3 = ROOMS[place][1]
	var back: Array = ROOMS[place][2]
	var s: float = ROOMS[place][3]
	var mid := (lo + hi) * 0.5
	var big := hi - lo
	# Side: camera, direction, up, width, height. Each picture's left is where the camera's left is.
	var sides := [
		[Vector3(mid.x, mid.y, lo.z + back[0]), Vector3.FORWARD, Vector3.UP, big.x, big.y, back[0]],
		[Vector3(mid.x, mid.y, hi.z - back[1]), Vector3.BACK, Vector3.UP, big.x, big.y, back[1]],
		[Vector3(mid.x, hi.y - back[4], mid.z), Vector3.UP, Vector3.FORWARD, big.x, big.z, back[4]],
		[Vector3(lo.x + back[2], mid.y, mid.z), Vector3.LEFT, Vector3.UP, big.z, big.y, back[2]],
		[Vector3(hi.x - back[3], mid.y, mid.z), Vector3.RIGHT, Vector3.UP, big.z, big.y, back[3]],
	]
	var w := roundi(maxf(big.x, big.z * 2.0) * s)
	var y := 0
	var corners: Array[Vector2i] = []
	for i in 5:
		corners.append(Vector2i(roundi(big.z * s) if i == 4 else 0, y))
		if i != 3:
			y += roundi((big.z if i == 2 else big.y) * s)
	var sheet := Image.create_empty(w, y, false, Image.FORMAT_RGBA8)
	var rects := []
	for i in 5:
		var side: Array = sides[i]
		_light(true)
		var colour: Image = await _take(side[0], side[1], side[2], side[3], side[4], s, float(side[5]) + 0.6)
		_light(false)
		var shine: Image = await _take(side[0], side[1], side[2], side[3], side[4], s, float(side[5]) + 0.6)
		var airy: bool = (ROOMS[place][4] as Array).has(i)
		colour.convert(Image.FORMAT_RGBA8)
		shine.convert(Image.FORMAT_RGBA8)
		for v in colour.get_height():
			for u in colour.get_width():
				var c := colour.get_pixel(u, v)
				var t := shine.get_pixel(u, v)
				# Nothing there at all, or something that shines with the sky by itself: that is sky.
				c.a = maxf(t.get_luminance(), 1.0 if t.a < 0.5 and airy else 0.0)
				colour.set_pixel(u, v, c)
		sheet.blit_rect(colour, Rect2i(Vector2i.ZERO, colour.get_size()), corners[i])
		rects.append([(corners[i].x + 0.5) / w, (corners[i].y + 0.5) / y, (colour.get_width() - 1.0) / w, (colour.get_height() - 1.0) / y])
	sheet.save_png(OUT + place + "_mirror.png")
	said[place] = {"lo": [lo.x, lo.y, lo.z], "hi": [hi.x, hi.y, hi.z], "sides": rects}
	print("%s %d x %d" % [place, w, y])


func _house() -> void:
	var r: Rect2 = HOUSE[0]
	var s: float = HOUSE[2]
	var plane: float = HOUSE[1]
	var lo: Vector3 = CANOPY[0]
	var hi: Vector3 = CANOPY[1]
	_light(true)
	var mid := r.get_center()
	var wall: Image = await _take(Vector3(mid.x, mid.y, plane + 0.85), Vector3.FORWARD, Vector3.UP, r.size.x, r.size.y, s, 1.6)
	var face: Image = await _take(Vector3((lo.x + hi.x) * 0.5, (lo.y + hi.y) * 0.5, hi.z + 0.25), Vector3.FORWARD, Vector3.UP, hi.x - lo.x, hi.y - lo.y, s, 0.9)
	var under: Image = await _take(Vector3((lo.x + hi.x) * 0.5, lo.y - 0.5, (lo.z + hi.z) * 0.5), Vector3.UP, Vector3.FORWARD, hi.x - lo.x, hi.z - lo.z, s, 0.8)
	var w := wall.get_width()
	var h := wall.get_height() + maxi(face.get_height(), under.get_height())
	var sheet := Image.create_empty(w, h, false, Image.FORMAT_RGBA8)
	var rects := []
	var at := Vector2i.ZERO
	for img: Image in [wall, face, under]:
		img.convert(Image.FORMAT_RGBA8)
		sheet.blit_rect(img, Rect2i(Vector2i.ZERO, img.get_size()), at)
		rects.append([(at.x + 0.5) / w, (at.y + 0.5) / h, (img.get_width() - 1.0) / w, (img.get_height() - 1.0) / h])
		at = Vector2i(0 if img == wall else face.get_width() + 4, wall.get_height())
	sheet.save_png(OUT + "yard_mirror.png")
	said["yard"] = {"wall": [r.position.x, r.position.y, r.size.x, r.size.y], "plane": plane, "lo": [lo.x, lo.y, lo.z], "hi": [hi.x, hi.y, hi.z], "sides": rects}
	print("yard %d x %d" % [w, h])
