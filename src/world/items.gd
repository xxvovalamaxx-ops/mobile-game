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
		"shape": &"bottle", "color": Color(0.18, 0.32, 0.2), "value": 0,
	},
	&"jar_peaches": {
		"name": "Jar of peaches", "material": &"glass", "tags": [&"food", &"throwable", &"fragile", &"heavy"],
		"shape": &"jar", "color": Color(0.6, 0.38, 0.12), "value": 4,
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
		"shape": &"vial", "color": Color(0.45, 0.3, 0.12), "value": 5,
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
	&"note_reception": {
		"name": "Note taped to the desk", "material": &"paper", "tags": [&"readable", &"flammable"],
		"shape": &"paper", "color": Color(0.66, 0.62, 0.5), "value": 0,
		"text": "WARD 2 IS STAYING.\n\nDo not send the buses back for us. We have the lamps and we have each other.\n\n- M.",
	},
	&"note_kitchen": {
		"name": "Card pinned by the door", "material": &"paper", "tags": [&"readable", &"flammable"],
		"shape": &"paper", "color": Color(0.6, 0.58, 0.48), "value": 0,
		"text": "HOUSE RULES\n\nQuiet hours are all hours now.\nShoes off inside.\nHum so we know it is you.\nLeave the bottles where they stand.",
	},
	&"polaroid": {
		"name": "Photograph", "material": &"paper", "tags": [&"readable", &"flammable", &"rare"],
		"shape": &"paper", "color": Color(0.74, 0.72, 0.66), "value": 2,
		"text": "A photograph, nearly white with age.\n\nEleven people stand in a row on the front steps of this building.\n\nEvery face has been touched so many times that the paper has worn through.",
	},
}

## Loudness of a hard impact per material (scaled by impact speed).
const IMPACT_LOUDNESS := {
	&"glass": 50.0, &"metal": 48.0, &"wood": 38.0, &"plastic": 26.0,
	&"cloth": 8.0, &"paper": 4.0, &"organic": 14.0,
}


static func def(id: StringName) -> Dictionary:
	return DB.get(id, {})


static func display_name(id: StringName) -> String:
	return def(id).get("name", String(id))


static func has_tag(id: StringName, tag: StringName) -> bool:
	return (def(id).get("tags", []) as Array).has(tag)


## A small mesh that reads as the item at arm's length. Returns the node and
## sets `height` in the definition-independent result dictionary.
static func build_visual(id: StringName) -> Node3D:
	var d := def(id)
	var root := Node3D.new()
	var color: Color = d.get("color", Color(0.5, 0.5, 0.5))
	var rough := 0.25 if d.get("material", &"") == &"glass" else 0.6
	var metal := 0.6 if d.get("material", &"") == &"metal" else 0.0
	var mat := Mats.flat(color, rough, metal)
	match d.get("shape", &"box"):
		&"bottle":
			_cyl(root, 0.035, 0.035, 0.2, 0.1, mat)
			_cyl(root, 0.014, 0.03, 0.09, 0.245, mat)
		&"jar":
			_cyl(root, 0.05, 0.05, 0.13, 0.065, mat)
			_cyl(root, 0.045, 0.045, 0.02, 0.14, Mats.flat(Color(0.5, 0.42, 0.2), 0.5, 0.7))
		&"can":
			_cyl(root, 0.04, 0.04, 0.11, 0.055, mat)
		&"vial":
			_cyl(root, 0.022, 0.022, 0.09, 0.045, mat)
			_cyl(root, 0.012, 0.012, 0.02, 0.1, Mats.flat(Color(0.1, 0.1, 0.1)))
		&"battery":
			_cyl(root, 0.018, 0.018, 0.06, 0.03, mat)
			_cyl(root, 0.018, 0.018, 0.012, 0.064, Mats.flat(Color(0.6, 0.45, 0.2), 0.4, 0.8))
		&"roll":
			_cyl(root, 0.04, 0.04, 0.06, 0.03, mat)
		&"coil":
			var torus := TorusMesh.new()
			torus.inner_radius = 0.07
			torus.outer_radius = 0.12
			_mesh(root, torus, Vector3(0, 0.03, 0), mat)
		&"canister":
			_box(root, Vector3(0.14, 0.2, 0.08), Vector3(0, 0.1, 0), mat)
			_cyl(root, 0.015, 0.015, 0.03, 0.215, Mats.flat(Color(0.1, 0.1, 0.1)))
		&"tin":
			_box(root, Vector3(0.16, 0.05, 0.11), Vector3(0, 0.025, 0), mat)
		&"keys":
			var ring := TorusMesh.new()
			ring.inner_radius = 0.018
			ring.outer_radius = 0.024
			_mesh(root, ring, Vector3(0, 0.006, 0), mat)
			_box(root, Vector3(0.012, 0.004, 0.05), Vector3(0.03, 0.004, 0.02), mat).rotation.y = 0.5
			_box(root, Vector3(0.012, 0.004, 0.045), Vector3(0.035, 0.006, -0.01), mat).rotation.y = -0.7
		&"paper":
			_box(root, Vector3(0.15, 0.004, 0.1), Vector3(0, 0.002, 0), mat)
		_:
			_box(root, Vector3(0.1, 0.1, 0.1), Vector3(0, 0.05, 0), mat)
	return root


static func _mesh(root: Node3D, mesh: Mesh, pos: Vector3, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = pos
	root.add_child(mi)
	return mi


static func _cyl(root: Node3D, r_top: float, r_bottom: float, h: float, y: float, mat: Material) -> MeshInstance3D:
	var c := CylinderMesh.new()
	c.top_radius = r_top
	c.bottom_radius = r_bottom
	c.height = h
	c.radial_segments = 10
	c.rings = 1
	return _mesh(root, c, Vector3(0, y, 0), mat)


static func _box(root: Node3D, size: Vector3, pos: Vector3, mat: Material) -> MeshInstance3D:
	var b := BoxMesh.new()
	b.size = size
	return _mesh(root, b, pos, mat)
