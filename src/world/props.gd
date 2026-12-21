class_name Props
extends RefCounted
## Real models, scanned or artist-made (assets/CREDITS.md), ready to place.
##
## A model file often holds several pieces or variants laid out side by side
## (four fern clumps, seven light fittings). `build` returns the pieces you ask
## for re-centred so the origin is the middle of the base, which is where a
## thing touches the floor.

const PATH := "res://assets/models/%s/%s_1k.gltf"
const PLANTS: Array[String] = ["fern_02", "weed_plant_02", "shrub_03", "shrub_sorrel_01", "nettle_plant"]

## A thousand years of dust: every model is darkened a little, some a lot.
const AGE := Color(0.74, 0.73, 0.68)
const AGE_OF := {
	"steel_frame_shelves_01": Color(0.42, 0.37, 0.3),
	"mounted_fluorescent_lights": Color(0.42, 0.43, 0.4),
	"plastic_monobloc_chair_01": Color(0.62, 0.6, 0.52),
	"wall_clock": Color(0.55, 0.54, 0.48),
	"small_plastic_torch": Color(1, 1, 1),
	"covered_car": Color(0.8, 0.82, 0.74),
}
## Dense scans that sit in dark corners: draw them with fewer triangles.
const LOD_BIAS := {"old_bed_frame": 0.22, "wheelchair_01": 0.35, "covered_car": 0.6, "trashbag": 0.5, "plastic_bottle_gallon": 0.25,
	"korean_fire_extinguisher_01": 0.4, "SchoolChair_01": 0.6, "metal_stool_02": 0.5, "clipboard": 0.3, "pot_enamel_01": 0.4,
	"multi_cleaner_bottle": 0.4, "wooden_crate_01": 0.5, "dry_branches_medium_01": 0.5}
const LOD_BIAS_DEFAULT := 0.7

static var _parts: Dictionary = {}    # model -> Array of { name, mesh, xform, aabb }
static var _aged: Dictionary = {}     # material -> its dusty copy
static var _light: Dictionary = {}    # [mesh, keep] -> the same mesh with fewer triangles


static func parts(model: String) -> Array:
	if _parts.has(model):
		return _parts[model]
	var out: Array = []
	var scene := load(PATH % [model, model]) as PackedScene
	if scene == null:
		push_warning("Missing model: " + model)
		_parts[model] = out
		return out
	var root := scene.instantiate()
	_collect(root, Transform3D.IDENTITY, out)
	root.free()
	_parts[model] = out
	return out


static func _collect(node: Node, xf: Transform3D, out: Array) -> void:
	var local := xf
	if node is Node3D:
		local = xf * (node as Node3D).transform
	if node is MeshInstance3D and (node as MeshInstance3D).mesh != null:
		var mesh := (node as MeshInstance3D).mesh
		out.append({"name": String(node.name), "mesh": mesh, "xform": local, "aabb": local * mesh.get_aabb()})
	for child in node.get_children():
		_collect(child, local, out)


static func part_names(model: String) -> PackedStringArray:
	var names := PackedStringArray()
	for p: Dictionary in parts(model):
		names.append(p.name)
	return names


## A placeable copy. `only` keeps the pieces whose name contains that text;
## `height` scales the result to that many metres tall (0 keeps the model's
## own size). The node carries its final size in the meta field "size".
static func build(model: String, only: String = "", height: float = 0.0, shadows: bool = true, layers: int = 1) -> Node3D:
	var holder := Node3D.new()
	holder.name = model
	var chosen: Array = []
	var box := AABB()
	for p: Dictionary in parts(model):
		if only != "" and not (p.name as String).contains(only):
			continue
		box = (p.aabb as AABB) if chosen.is_empty() else box.merge(p.aabb)
		chosen.append(p)
	if chosen.is_empty():
		holder.set_meta(&"size", Vector3.ZERO)
		return holder
	var s := 1.0 if height <= 0.0 else height / maxf(box.size.y, 0.0001)
	var base := Vector3(box.position.x + box.size.x * 0.5, box.position.y, box.position.z + box.size.z * 0.5)
	var plant := PLANTS.has(model)
	for p: Dictionary in chosen:
		var mi := MeshInstance3D.new()
		mi.mesh = p.mesh
		mi.transform = Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * s), -base * s) * (p.xform as Transform3D)
		mi.layers = layers
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if plant:
			mi.material_override = Mats.plant(model)
		else:
			var tint: Color = AGE_OF.get(model, AGE)
			for surface in mi.mesh.get_surface_count():
				mi.set_surface_override_material(surface, _age(mi.mesh.surface_get_material(surface), tint))
			mi.lod_bias = LOD_BIAS.get(model, LOD_BIAS_DEFAULT)
		holder.add_child(mi)
	holder.set_meta(&"size", box.size * s)
	return holder


static func size_of(node: Node3D) -> Vector3:
	return node.get_meta(&"size", Vector3.ONE)


static func _age(mat: Material, tint: Color) -> Material:
	var base := mat as BaseMaterial3D
	if base == null or tint == Color(1, 1, 1):
		return mat
	var key := [mat, tint]
	if not _aged.has(key):
		var copy := base.duplicate() as BaseMaterial3D
		copy.albedo_color = base.albedo_color * tint
		copy.emission_enabled = false
		_aged[key] = copy
	return _aged[key]


## One plant variant as a mesh plus the transform that puts the middle of its
## base on the origin: what a MultiMesh needs to draw a whole bed of them.
## `keep` is the share of the scan's triangles to draw.
static func plant_piece(model: String, only: String, keep: float = 1.0) -> Dictionary:
	for p: Dictionary in parts(model):
		if (p.name as String).contains(only):
			var box: AABB = p.aabb
			var base := Vector3(box.position.x + box.size.x * 0.5, box.position.y, box.position.z + box.size.z * 0.5)
			return {"mesh": simplified(p.mesh, keep), "xform": Transform3D(Basis.IDENTITY, -base) * (p.xform as Transform3D)}
	return {}


## The importer stores simpler versions of every mesh but only picks between
## them for single objects. A bed of plants drawn in one call always gets the
## full scan, so this builds a mesh from the stored level nearest to `keep`
## (0..1 of the original triangles).
static func simplified(mesh: Mesh, keep: float) -> Mesh:
	if keep >= 0.99 or not mesh is ArrayMesh:
		return mesh
	var key := [mesh, snappedf(keep, 0.05)]
	if _light.has(key):
		return _light[key]
	var out := ArrayMesh.new()
	out.resource_name = mesh.resource_name
	for surface in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(surface)
		var full: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		var verts: int = (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
		var best := full
		var best_gap := absf(1.0 - keep)
		var levels: Array = []      # [edge length, indices], the importer's own
		var data: Dictionary = RenderingServer.mesh_get_surface(mesh.get_rid(), surface)
		for lod: Dictionary in data.get("lods", []):
			var bytes: PackedByteArray = lod.get("index_data", PackedByteArray())
			var index := PackedInt32Array()
			if verts <= 65535:
				for i in bytes.size() / 2:
					index.append(bytes.decode_u16(i * 2))
			else:
				for i in bytes.size() / 4:
					index.append(bytes.decode_u32(i * 4))
			levels.append([float(lod.get("edge_length", 0.0)), index])
			var gap := absf(float(index.size()) / maxf(float(full.size()), 1.0) - keep)
			if index.size() >= 3 and gap < best_gap:
				best = index
				best_gap = gap
		# Keep the levels below the chosen one, for distance and for shadows.
		var lower := {}
		for level: Array in levels:
			if (level[1] as PackedInt32Array).size() < best.size() and (level[1] as PackedInt32Array).size() >= 3:
				lower[level[0]] = level[1]
		arrays[Mesh.ARRAY_INDEX] = best
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], lower)
		out.surface_set_material(surface, mesh.surface_get_material(surface))
	_light[key] = out
	return out
