class_name Items
extends RefCounted
## Item definitions. Every prop carries a material, tags and a state; rules read
## those instead of special-casing items (a `fragile` `glass` thing shatters and
## is loud whether it is a bottle or a jar).

const DB := {
	&"keys": {
		"name": "Ring of keys", "material": &"metal", "tags": [&"key", &"pocket"],
		"shape": &"keys", "color": Color(0.55, 0.5, 0.35), "value": 1,
	},
	&"bottle": {
		"name": "Glass bottle", "material": &"glass", "tags": [&"throwable", &"fragile"],
		"shape": &"bottle", "color": Color(0.17, 0.23, 0.11), "value": 0,
	},
	&"jar_peaches": {
		"name": "Jar of peaches", "material": &"glass", "tags": [&"food", &"throwable", &"fragile", &"heavy"],
		"shape": &"jar", "color": Color(0.33, 0.42, 0.31), "value": 4,
	},
	&"can_beans": {
		"name": "Tin of beans", "material": &"metal", "tags": [&"food", &"throwable"],
		"shape": &"can", "color": Color(0.36, 0.3, 0.24), "value": 3,
	},
	&"tin_antibiotics": {
		"name": "Sealed tin of antibiotics", "material": &"metal", "tags": [&"medical", &"sealed", &"rare"],
		"shape": &"tin", "color": Color(0.5, 0.52, 0.48), "value": 12,
	},
	&"water_bottle": {
		"name": "Bottle of water", "material": &"plastic", "tags": [&"drink"],
		"shape": &"bottle", "color": Color(0.5, 0.62, 0.66), "value": 3,
	},
	&"bandage": {
		"name": "Roll of bandage", "material": &"cloth", "tags": [&"medical"],
		"shape": &"roll", "color": Color(0.62, 0.6, 0.52), "value": 3,
	},
	&"antiseptic": {
		"name": "Antiseptic", "material": &"glass", "tags": [&"medical", &"fragile", &"flammable"],
		"shape": &"vial", "color": Color(0.3, 0.13, 0.03), "value": 5,
	},
	&"battery": {
		"name": "Battery", "material": &"metal", "tags": [&"conductive", &"powered"],
		"shape": &"battery", "color": Color(0.2, 0.22, 0.2), "value": 4,
	},
	&"lamp_oil": {
		"name": "Lamp oil", "material": &"metal", "tags": [&"flammable", &"heavy"],
		"shape": &"canister", "color": Color(0.42, 0.16, 0.1), "value": 8,
	},
	&"rope": {
		"name": "Coil of rope", "material": &"cloth", "tags": [&"flammable"],
		"shape": &"coil", "color": Color(0.42, 0.36, 0.24), "value": 4,
	},
	&"first_aid": {
		"name": "First aid tin", "material": &"metal", "tags": [&"medical", &"container"],
		"shape": &"tin", "color": Color(0.45, 0.14, 0.12), "value": 9,
	},
	# From the apartment. `weight` is in kilograms; `model` names the piece in Home.item.
	&"suitcase": {
		"name": "Suitcase", "material": &"wood", "tags": [&"container", &"heavy"],
		"shape": &"model", "model": "suitcase", "color": Color(0.24, 0.15, 0.1), "value": 3, "weight": 6.5,
	},
	&"radio": {
		"name": "Valve radio", "material": &"wood", "tags": [&"heavy", &"conductive"],
		"shape": &"model", "model": "radio", "color": Color(0.22, 0.14, 0.09), "value": 7, "weight": 5.8,
	},
	&"family_photo": {
		"name": "Photograph of a family", "material": &"paper", "tags": [&"flammable", &"rare"],
		"shape": &"model", "model": "family_photo", "color": Color(0.62, 0.55, 0.42), "value": 6, "weight": 0.01,
	},
	&"road_map": {
		"name": "Map with one road drawn over in red", "material": &"paper", "tags": [&"flammable", &"rare"],
		"shape": &"model", "model": "road_map", "color": Color(0.7, 0.66, 0.5), "value": 9, "weight": 0.07,
	},
	&"coffee": {
		"name": "Tin of coffee, never opened", "material": &"metal", "tags": [&"food", &"sealed", &"rare", &"throwable"],
		"shape": &"model", "model": "coffee", "color": Color(0.36, 0.1, 0.07), "value": 10, "weight": 0.62,
	},
	&"good_knife": {
		"name": "Good kitchen knife", "material": &"metal", "tags": [&"tool", &"sharp"],
		"shape": &"model", "model": "good_knife", "color": Color(0.5, 0.49, 0.46), "value": 8, "weight": 0.24,
	},
	&"candles": {
		"name": "Bundle of candles", "material": &"cloth", "tags": [&"flammable", &"light"],
		"shape": &"model", "model": "candles", "color": Color(0.66, 0.6, 0.44), "value": 5, "weight": 0.3,
	},
	&"child_scarf": {
		"name": "Small knitted scarf", "material": &"cloth", "tags": [&"flammable"],
		"shape": &"model", "model": "child_scarf", "color": Color(0.4, 0.2, 0.15), "value": 2, "weight": 0.12,
	},
	&"rabbit": {
		"name": "Stuffed rabbit", "material": &"cloth", "tags": [&"flammable"],
		"shape": &"model", "model": "rabbit", "color": Color(0.6, 0.55, 0.45), "value": 1, "weight": 0.18,
	},
	&"letters": {
		"name": "Letters tied with a ribbon", "material": &"paper", "tags": [&"flammable"],
		"shape": &"model", "model": "letters", "color": Color(0.66, 0.6, 0.48), "value": 2, "weight": 0.11,
	},
	&"plate": {
		"name": "Plate", "material": &"glass", "tags": [&"throwable", &"fragile"],
		"shape": &"plate", "model": "plate", "color": Color(0.76, 0.73, 0.66), "value": 0, "weight": 0.48,
	},
	&"supper_plate": {
		"name": "Plate, supper still on it", "material": &"glass", "tags": [&"throwable", &"fragile"],
		"shape": &"plate", "model": "supper", "color": Color(0.76, 0.73, 0.66), "value": 0, "weight": 0.5,
	},
	&"plate_stack": {
		"name": "Stack of plates", "material": &"glass", "tags": [&"throwable", &"fragile", &"heavy"],
		"shape": &"plate", "model": "plate_stack", "color": Color(0.76, 0.73, 0.66), "value": 1, "weight": 1.9,
	},
	&"coat_man": {
		"name": "Man's overcoat", "material": &"cloth", "tags": [&"warm", &"flammable"],
		"shape": &"model", "model": "coat_man", "color": Color(0.2, 0.19, 0.17), "value": 5, "weight": 2.6,
	},
	&"coat_woman": {
		"name": "Woman's red coat", "material": &"cloth", "tags": [&"warm", &"flammable"],
		"shape": &"model", "model": "coat_woman", "color": Color(0.3, 0.15, 0.14), "value": 5, "weight": 2.1,
	},
	&"coat_small": {
		"name": "Child's checked coat", "material": &"cloth", "tags": [&"warm", &"flammable"],
		"shape": &"model", "model": "coat_boy", "color": Color(0.18, 0.21, 0.25), "value": 3, "weight": 1.0,
	},
	&"scarf": {
		"name": "Red scarf", "material": &"cloth", "tags": [&"warm", &"flammable"],
		"shape": &"model", "model": "scarf", "color": Color(0.35, 0.14, 0.11), "value": 2, "weight": 0.25,
	},
	&"cup": {
		"name": "Cup", "material": &"glass", "tags": [&"throwable", &"fragile"],
		"shape": &"cup", "model": "cup", "color": Color(0.76, 0.73, 0.66), "value": 0, "weight": 0.21,
	},
	&"tumbler": {
		"name": "Glass", "material": &"glass", "tags": [&"throwable", &"fragile"],
		"shape": &"tumbler", "model": "tumbler", "color": Color(0.5, 0.56, 0.5), "value": 0, "weight": 0.19,
	},
	&"note_reception": {
		"name": "Note taped to the desk", "material": &"paper", "tags": [&"readable", &"flammable"],
		"shape": &"paper", "color": Color(0.66, 0.62, 0.5), "value": 0,
		"text": "WARD 2 IS STAYING.\n\nDo not send the buses back for us. We have the lamps and we have each other.\n\n- M.",
	},
	&"note_list": {
		"name": "Shopping list", "material": &"paper", "tags": [&"readable", &"flammable"],
		"shape": &"paper", "color": Color(0.64, 0.6, 0.48), "value": 0, "like": &"note_reception",
		"text": "milk\nbread\nmatches\n2 onions, if there are any\n\nsomething sweet (for waiting so nicely)",
	},
	&"note_kitchen": {
		"name": "Card pinned by the door", "material": &"paper", "tags": [&"readable", &"flammable"],
		"shape": &"paper", "color": Color(0.6, 0.58, 0.48), "value": 0,
		"text": "HOUSE RULES\n\nQuiet hours are all hours now.\nShoes off inside.\nHum so we know it is you.\nLeave the bottles where they stand.",
	},
	&"polaroid": {
		"name": "Photograph", "material": &"paper", "tags": [&"readable", &"flammable", &"rare"],
		"shape": &"paper", "color": Color(0.74, 0.72, 0.66), "value": 2,
		"text": "A photograph, nearly white with age.\n\nAn open door, and a made bed under a window. Up the side of the frame somebody has marked how tall, and when. The marks stop a little above the door handle.\n\nThat corner has been touched so many times that the paper has worn through.",
	},
	# The family's bedroom (dress_flat_bed.gd). Models in bed_kit.gd, weights in kilos.
	&"music_box": {"name": "Music box", "material": &"wood", "tags": [&"throwable", &"rare"], "piece": "music_box", "mass": 0.62, "value": 9},
	&"silver_locket": {"name": "Silver locket", "material": &"metal", "tags": [&"rare", &"pocket"], "piece": "silver_locket", "mass": 0.018, "value": 8},
	&"winter_gloves": {"name": "Small winter gloves", "material": &"cloth", "tags": [&"flammable"], "piece": "winter_gloves", "mass": 0.06, "value": 2},
	&"torch_battery": {"name": "Torch battery", "material": &"metal", "tags": [&"conductive", &"powered", &"throwable"], "piece": "torch_battery", "mass": 0.16, "value": 4},
	&"hairbrush": {"name": "Hairbrush", "material": &"wood", "tags": [&"throwable"], "piece": "hairbrush", "mass": 0.14, "value": 1},
	&"bedside_photo": {"name": "Framed photograph", "material": &"glass", "tags": [&"rare", &"throwable"], "piece": "photo_frame", "mass": 0.31, "value": 2},
	&"alarm_clock": {"name": "Alarm clock", "material": &"metal", "tags": [&"throwable"], "piece": "alarm_clock", "mass": 0.34, "value": 2},
	&"scent": {"name": "Scent bottle", "material": &"glass", "tags": [&"throwable"], "piece": "scent_a", "mass": 0.12, "value": 1},
	&"toy_bear": {"name": "Bear", "material": &"cloth", "tags": [&"throwable"], "ward": "toy", "mass": 0.25, "value": 1},
	&"toy_dog": {"name": "Toy dog", "material": &"cloth", "tags": [&"throwable"], "piece": "toy_dog", "mass": 0.28, "value": 1},
	&"toy_rabbit": {"name": "Rabbit", "material": &"cloth", "tags": [&"throwable"], "piece": "toy_rabbit", "mass": 0.21, "value": 1},
	&"toy_elephant": {"name": "Elephant", "material": &"cloth", "tags": [&"throwable"], "piece": "toy_elephant", "mass": 0.17, "value": 1},
	&"toy_doll": {"name": "Rag doll", "material": &"cloth", "tags": [&"throwable"], "piece": "toy_doll", "mass": 0.19, "value": 1},
	&"small_shoe": {"name": "Child's shoe", "material": &"cloth", "tags": [&"throwable"], "piece": "shoe_l", "mass": 0.11, "value": 0},
	# Off the floor, with the extra `fallen` (src/world/fallen.gd). Nothing else hands them out.
	&"fallen_lump": {"name": "Lump of plaster", "material": &"plaster", "tags": [&"throwable"], "fallen": "lump", "mass": 0.55, "value": 0},
	&"fallen_shard": {"name": "Piece of plaster", "material": &"plaster", "tags": [&"throwable"], "fallen": "shard", "mass": 0.6, "value": 0},
	&"fallen_brick": {"name": "Half a brick", "material": &"brick", "tags": [&"throwable", &"heavy"], "fallen": "brick", "mass": 1.6, "value": 0},
	&"child_drawing": {
		"name": "Folded drawing", "material": &"paper", "tags": [&"readable", &"flammable"], "piece": "child_drawing", "mass": 0.006, "value": 0,
		"text": "Wax crayon, folded in four.\n\nA house with a red roof, and a very large sun. Four people stand in front of it holding hands. The smallest has a brown bear in the other hand.",
	},
}

## Loudness of a hard impact per material (scaled by impact speed).
const IMPACT_LOUDNESS := {
	&"glass": 50.0, &"metal": 48.0, &"wood": 38.0, &"plastic": 26.0,
	&"cloth": 8.0, &"paper": 4.0, &"organic": 14.0, &"plaster": 36.0, &"brick": 46.0,
}


static var own: Dictionary = {}      # what this run's people wrote themselves (src/world/lived_in.gd)


static func def(id: StringName) -> Dictionary:
	return own.get(id, DB.get(id, {}))


static func display_name(id: StringName) -> String:
	return def(id).get("name", String(id))


static func has_tag(id: StringName, tag: StringName) -> bool:
	return (def(id).get("tags", []) as Array).has(tag)


const MODELS := "res://assets/models/own/items/items.glb"
const PAGE := "res://assets/models/own/items/items_%s_%s.jpg"
const SOLID := preload("res://src/shaders/item.gdshader")
const GLASS := preload("res://src/shaders/item_glass.gdshader")
const GLASS_FAR := preload("res://src/shaders/item_glass_far.gdshader")

## What a centimetre of each glass (or plastic) lets through (as light, not as a
## screen colour), what a centimetre of its contents does, and how much of the
## light they catch they give back.
const GLASSES := {
	&"bottle": {"through": Color(0.36, 0.48, 0.19), "body": 0.17},
	&"jar_peaches": {"through": Color(0.82, 0.93, 0.87), "drink": Color(0.86, 0.66, 0.30), "depth": 0.16, "murk": Color(0.11, 0.045, 0.009), "body": 0.10},
	&"antiseptic": {"through": Color(0.50, 0.17, 0.02), "drink": Color(0.6, 0.35, 0.15), "murk": Color(0.03, 0.012, 0.004), "body": 0.16},
	&"water_bottle": {"through": Color(0.80, 0.90, 0.92), "drink": Color(0.945, 0.955, 0.91), "murk": Color(0.055, 0.062, 0.034), "body": 0.12},
}

static var _pieces: Dictionary = {}     # item -> { kind -> Mesh }
static var _mats: Dictionary = {}


## The item as a real object standing on its own base, at true size: the same
## one on a shelf, in the hand and in the air (tools/models/items.py).
static func build_visual(id: StringName) -> Node3D:
	if def(id).has("model"):       # the household set: tools/models/living_*.py
		return Home.item(def(id).model)
	if id == &"can_beans":
		return _tin()
	if def(id).has("piece"):
		return BedKit.thing(def(id).piece)
	if def(id).has("fallen"):
		return Fallen.thing(def(id).fallen)
	if def(id).has("ward"):
		var holder := Node3D.new()
		holder.name = String(id)
		var body := DressWard.piece(def(id).ward)
		body.mesh = _coarser(body.mesh)
		holder.add_child(body)
		return holder
	var root := Node3D.new()
	root.name = String(id)
	if _pieces.is_empty():
		_load_pieces()
	var of: Dictionary = _pieces.get(def(id).get("like", id), {})       # a second sheet of the same pad
	if of.has(&"solid"):
		_part(root, "Solid", of[&"solid"][0], material_of(of[&"solid"][1]))
	if of.has(&"glass"):
		# Far wall, then near wall: two passes over the same few triangles.
		for near: bool in [false, true]:
			var mi := _part(root, "Near" if near else "Far", of[&"glass"][0], _glass(of[&"glass"][1], id, near))
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if of.is_empty():
		_mesh(root, BoxMesh.new(), Vector3(0, 0.05, 0), Mats.flat(Color(1, 0, 1))).scale = Vector3.ONE * 0.1
	return root


## The ward's own things are modelled for a face a hand's breadth away. In a pack, a hand or the air half will do.
static var _coarse := {}


static func _coarser(mesh: Mesh) -> Mesh:
	if mesh == null or _coarse.has(mesh):
		return _coarse.get(mesh)
	var whole := ImporterMesh.new()
	for s in mesh.get_surface_count():
		whole.add_surface(Mesh.PRIMITIVE_TRIANGLES, mesh.surface_get_arrays(s))
	whole.generate_lods(25.0, 60.0, [])
	var out := ArrayMesh.new()
	for s in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(s)
		if whole.get_surface_lod_count(s) > 0:
			arrays[Mesh.ARRAY_INDEX] = whole.get_surface_lod_indices(s, 0)
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	_coarse[mesh] = out
	return out


## The same thing for the player's own hand: lit by the light that is there for
## the hand, and never a hole in the beam. Its base is the origin still.
static func build_held(id: StringName) -> Node3D:
	var held := build_visual(id)
	for mi: MeshInstance3D in held.find_children("*", "MeshInstance3D", true, false):
		mi.layers = Building.MOVING_LAYER | HeldTorch.LAYER
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return held


## The tins belong to the storeroom's set. Until that is here a scanned one stands in.
static func _tin() -> Node3D:
	const STORE := "res://src/world/dress_store.gd"
	if ResourceLoader.exists(STORE):
		return (load(STORE) as GDScript).call(&"piece", "tins", "tin_text")
	var tin := Props.build("can_rusted", "", 0.11)
	for mi: MeshInstance3D in tin.get_children():
		mi.material_override = Mats.model(mi.mesh.surface_get_material(0) as BaseMaterial3D, Color(0.42, 0.35, 0.28))
	return tin


static func _load_pieces() -> void:
	var scene := (load(MODELS) as PackedScene).instantiate()
	for n in scene.find_children("*", "MeshInstance3D", true, false):
		var bits := String(n.name).rsplit("-", true, 1)
		var mesh := (n as MeshInstance3D).mesh
		var id := StringName(bits[0])
		if not _pieces.has(id):
			_pieces[id] = {}
		_pieces[id][StringName(bits[1])] = [mesh, mesh.surface_get_material(0).resource_name.get_slice("_", 0)]
	scene.free()


## One piece of an item: &"solid", &"glass", or what is left of it when the
## glass breaks: &"lid", &"label", &"peach". Null if it has none.
static func piece_mesh(id: StringName, kind: StringName) -> Mesh:
	if _pieces.is_empty():
		_load_pieces()
	return (_pieces.get(id, {}) as Dictionary).get(kind, [null])[0]


static func _part(root: Node3D, called: String, mesh: Mesh, mat: Material) -> MeshInstance3D:
	var mi := _mesh(root, mesh, Vector3.ZERO, mat)
	mi.name = called
	return mi


## One material per page of texture: everything on it shares it.
static func material_of(page: String) -> ShaderMaterial:
	if not _mats.has(page):
		_mats[page] = _paged(SOLID, page)
	return _mats[page]


static func _paged(shader: Shader, page: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = shader
	for map: Array in [[&"albedo_tex", "diff"], [&"normal_tex", "nor"], [&"arm_tex", "arm"]]:
		m.set_shader_parameter(map[0], load(PAGE % [page, map[1]]))
	return m


static func _glass(page: String, id: StringName, near: bool) -> ShaderMaterial:
	var key := "%s %s" % [id, near]
	if not _mats.has(key):
		var m := _paged(GLASS if near else GLASS_FAR, page)
		var kind: Dictionary = GLASSES.get(id, GLASSES[&"bottle"])
		m.set_shader_parameter(&"through", kind.through)
		m.set_shader_parameter(&"drink", kind.get("drink", Color.WHITE))
		m.set_shader_parameter(&"depth", kind.get("depth", 1.0))
		m.set_shader_parameter(&"murk", kind.get("murk", Color.BLACK))
		m.set_shader_parameter(&"body", kind.body)
		m.render_priority = 1 if near else 0
		_mats[key] = m
	return _mats[key]


static func _mesh(root: Node3D, mesh: Mesh, pos: Vector3, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = pos
	root.add_child(mi)
	return mi
