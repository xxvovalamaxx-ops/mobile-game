class_name Fallen
extends RefCounted
## An extra (`fallen`, src/core/extras.gd): what fifty years dropped on the floors. Plaster off the walls
## and ceilings, laths, glass and papers, heaped where they came down, pushed aside where somebody walks and
## trodden to powder there (tools/models/fallen.py, fallen_papers.py; the shader is fallen.gdshader).
##
## The heaps are plain meshes in their rooms, a few metres to a piece: PortalCull hides them with the room
## and ShadeBody joins the shadows of the bigger ones to the rest of the still things. The high ones (fallen_great.py)
## are low hills to climb over, away from every way through; what stands taller than that is walked round. The best pieces are
## loose: a foot sends them off, three kinds can be picked up and thrown. It all crunches underfoot, and
## the creature hears that; under its own feet you hear it too.
##
## Nothing here is loaded or made unless the switch is on.

const DIR := "res://assets/models/own/fallen/%s.glb"
const ROOMS: Array[StringName] = [&"corridor", &"lobby", &"exam", &"stairs", &"kitchen"]
const SMALL_TO := 4.2           # metres beyond the end of its stretch: past this a crumb is two pixels
const FILM_TO := 6.0            # and the powder a shade of the tiles
const CRUNCH := 9.0             # louder than bare tile by this much; glass is 16
const GRIT := 0.74              # and the sound of it: glass underfoot, but lower
const WEIGHT := {"lump": 0.55, "shard": 0.6, "brick": 1.6, "slab_a": 2.1, "slab_b": 1.8, "slab_c": 1.4, "lath": 0.11}
const TAKEN := {"lump": &"fallen_lump", "shard": &"fallen_shard", "brick": &"fallen_brick"}     # what a hand can close round
## Room, piece, where, turned. fallen.py keeps these spots clear (KEEP).
const LOOSE := [
	[&"corridor", "slab_a", Vector2(5.50, 5.42), 0.4], [&"corridor", "lump", Vector2(2.75, 5.45), 1.2], [&"corridor", "shard", Vector2(3.05, 7.05), 2.2], [&"corridor", "brick", Vector2(2.35, 7.25), 0.7],
	[&"corridor", "slab_b", Vector2(9.75, 5.45), 1.9], [&"corridor", "lath", Vector2(9.45, 7.02), 0.3], [&"corridor", "lump", Vector2(12.45, 6.98), 2.6], [&"corridor", "brick", Vector2(8.95, 7.30), 1.5],
	[&"corridor", "shard", Vector2(14.75, 5.65), 0.2], [&"corridor", "slab_c", Vector2(12.05, 5.45), 2.9],
	[&"lobby", "slab_a", Vector2(3.40, 9.95), 1.1], [&"lobby", "slab_c", Vector2(5.95, 12.35), 0.5], [&"lobby", "lump", Vector2(2.15, 8.85), 2.0], [&"lobby", "shard", Vector2(6.05, 13.05), 1.7],
	[&"lobby", "brick", Vector2(5.35, 8.75), 0.9], [&"lobby", "lath", Vector2(2.15, 11.2), 2.4],
	[&"exam", "slab_b", Vector2(1.15, 0.55), 0.8], [&"exam", "lump", Vector2(1.95, 0.75), 1.9], [&"exam", "shard", Vector2(4.35, 2.15), 2.7],
	[&"stairs", "lump", Vector2(9.55, 2.65), 0.6], [&"stairs", "brick", Vector2(8.45, 2.95), 2.1],
]
## Where it lies thick enough to be heard: room by room, x0, z0, x1, z1. Glass is a surface of its own.
const GRITTY := [
	[1.7, 4.75, 3.7, 6.0], [2.3, 6.9, 3.9, 7.9], [4.3, 4.75, 6.5, 6.35], [6.2, 6.9, 8.6, 7.9], [8.5, 4.75, 9.9, 5.9], [8.6, 6.7, 10.1, 7.9], [10.6, 4.75, 12.0, 5.8], [14.3, 4.75, 15.8, 6.4],
	[7.6, 8.2, 8.9, 13.2], [0.1, 12.0, 1.4, 13.8], [1.3, 8.1, 3.0, 9.0], [5.0, 8.1, 6.4, 9.0], [2.3, 10.0, 3.3, 11.3], [5.6, 11.2, 6.9, 12.3],
	[0.1, -0.8, 2.3, 0.9], [2.0, -0.8, 3.2, -0.1], [4.3, -0.1, 5.9, 1.7],
	[9.2, 10.9, 10.8, 12.3], [10.7, 12.5, 12.1, 13.8], [6.1, 1.9, 6.8, 3.2], [7.3, 3.2, 7.9, 4.3], [8.1, 1.9, 9.9, 3.8], [9.1, 12.9, 10.1, 13.9],
]
const GLASSY := [[3.1, 13.2, 5.95, 13.9]]

static var _mat: ShaderMaterial
static var _dust: ShaderMaterial
static var _glass: ShaderMaterial
static var _pieces: Dictionary = {}       # name -> Mesh
static var crunched := 0                  # steps of the creature that were heard so


static func material() -> ShaderMaterial:
	if _mat == null:
		_mat = ShaderMaterial.new()
		_mat.shader = load("res://src/shaders/fallen.gdshader")
		_mat.set_shader_parameter(&"noise_tex", Mats.noise())
		_mat.set_shader_parameter(&"craze_tex", load(HeroWalls.DIR + "walls_craze.png"))
		_mat.set_shader_parameter(&"paper_tex", load("res://assets/models/own/fallen/papers.jpg"))
		_mat.set_shader_parameter(&"skin_tex", load("res://assets/textures/cracked_concrete_wall/cracked_concrete_wall_diff.jpg"))
		_mat.set_shader_parameter(&"skin_normal", load("res://assets/textures/cracked_concrete_wall/cracked_concrete_wall_nor_gl.jpg"))
		_mat.set_shader_parameter(&"coat_tex", load("res://assets/textures/grey_plaster_02/grey_plaster_02_diff.jpg"))
		_mat.set_shader_parameter(&"plank_tex", load("res://assets/models/own/corridor/wood_albedo.png"))
	return _mat


static func dust() -> ShaderMaterial:
	if _dust == null:
		_dust = ShaderMaterial.new()
		_dust.shader = load("res://src/shaders/fallen_dust.gdshader")
		_dust.set_shader_parameter(&"noise_tex", Mats.noise())
	return _dust


## Long pieces of window glass: the shards' own shader, a little greener for being thick.
static func glass() -> ShaderMaterial:
	if _glass == null:
		_glass = ShaderMaterial.new()
		_glass.shader = load("res://src/shaders/shard.gdshader")
		_glass.set_shader_parameter(&"noise_tex", Mats.noise())
		_glass.set_shader_parameter(&"color", Color(0.40, 0.50, 0.45))
	return _glass


static func build(b: Building) -> void:
	if b.for_baking:
		return
	var kept := b._zone
	for room in ROOMS:
		b._zone = room
		var meshes := _open(String(room))
		for called: String in meshes:
			if called.begins_with("solid"):
				_solid(b, meshes[called], "%s_%s" % [called, room])
				continue
			var mi := _shown(meshes[called])
			mi.name = "Fallen_" + called
			var half := mi.mesh.get_aabb().get_longest_axis_size() * 0.5
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if called.begins_with("shade"):           # the bare outlines of the bigger ones: all that a shadow shows of them
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			elif called.begins_with("small"):
				mi.visibility_range_end = SMALL_TO + half
			elif called.begins_with("film"):
				mi.material_override = dust()
				mi.visibility_range_end = FILM_TO + half
			elif called.begins_with("glass"):
				mi.material_override = glass()
			b._put(mi)
	for entry: Array in LOOSE:
		b._zone = entry[0]
		_lay(b, entry[1], entry[2], entry[3])
	b._zone = kept
	for r: Array in GLASSY:
		b._surface(r[0], r[1], r[2], r[3], &"glass")
	for r: Array in GRITTY:
		b._surface(r[0], r[1], r[2], r[3], &"plaster")


static func _open(file: String) -> Dictionary:
	var out := {}
	var scene := load(DIR % file) as PackedScene
	if scene == null:
		push_warning("Nothing has fallen in %s: run tools/models/fallen.py" % file)
		return out
	var root := scene.instantiate()
	for n in root.find_children("*", "MeshInstance3D", true, false):
		out[String(n.name)] = (n as MeshInstance3D).mesh
	root.free()
	return out


## A heap is a hill of its own height: feet go up it, a lump that is thrown on it stays there. What stands
## taller is an obstacle like a shelf, and the creature's map knows about it.
static func _solid(b: Building, mesh: Mesh, called: String) -> void:
	var body := StaticBody3D.new()
	body.name = "Fallen_" + called
	body.collision_layer = 1
	body.collision_mask = 0
	var cs := CollisionShape3D.new()
	if called.begins_with("solid_stop"):
		var room := mesh.get_aabb()
		var box := BoxShape3D.new()
		box.size = room.size
		cs.shape = box
		cs.position = room.get_center()
		body.collision_layer = 1 << 6
		body.add_to_group(&"nav")
	else:
		var hill := ConvexPolygonShape3D.new()
		hill.points = mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		cs.shape = hill
	body.add_child(cs)
	b.add_child(body)


static func _shown(mesh: Mesh) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = material()
	mi.lod_bias = 8.0            # made as coarse as it may be; the importer's simpler versions lose whole pieces
	return mi


## One of the pieces by itself, standing on its own foot. For the hand, the air and the floor alike.
static func thing(called: String) -> Node3D:
	if _pieces.is_empty():
		_pieces = _open("loose")
	var holder := Node3D.new()
	holder.name = called
	holder.add_child(_shown(_pieces[called]))
	return holder


static func _lay(b: Building, called: String, at: Vector2, yaw: float) -> void:
	var visual := thing(called)
	var size := Loose.bounds(visual)
	var l := b._add_loose(visual, size, Vector3(at.x, 0.0, at.y), yaw, &"wood" if called == "lath" else &"plaster", WEIGHT[called], true, false)
	for g in l.find_children("*", "MeshInstance3D", true, false):
		(g as MeshInstance3D).visibility_range_end = 11.0
	if TAKEN.has(called):
		l.as_item(TAKEN[called])


## Its own weight on the same grit: heard, and nothing more.
static func under_its_feet(b: Building, at: Vector3, haste: float) -> void:
	var on := b.surface_at(at)
	if on == &"plaster" or on == &"glass":
		crunched += 1
		Sfx.play_at(&"step_glass", at + Vector3.UP * 0.1, lerpf(-19.0, -8.0, haste), Sfx.rpitch(GRIT * 0.9 if on == &"plaster" else 0.9, 0.1), 3.0)
