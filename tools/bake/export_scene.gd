extends Node
## Step 1 of the light bake: write the building out for the path tracer.
##
##   godot --headless res://tools/bake/export_scene.tscn -- --out=/some/empty/dir
##
## Writes, as raw little-endian floats with a JSON index:
##   shell.f32   the shell's faces: corner, edge u, edge v, normal, chart, albedo
##   solid.f32   every other still thing, as triangles with an albedo
##   door.f32    the front door's leaf, in its own space
## plus scene.json: windows, skylight, chart sizes, light grid and its cells.

const TEXELS := 20.0        # lightmap texels per metre
const ATLAS := 2048
## Rooms that are looked at closest get light traced at photo density.
const FINE := {"corridor": 90.0}
const CELL := 0.25          # light grid spacing
const PAD := 2

var out := ""


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.trim_prefix("--out=")
	if out == "":
		push_error("say where: -- --out=DIR")
		get_tree().quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	var b := Building.new()
	b.for_baking = true
	add_child(b)
	b.assemble()
	await get_tree().process_frame

	var info := {"layout": b.shell_layout(), "texels": TEXELS, "atlas": ATLAS}
	_shell(b, info)
	_solids(b, info)
	_grid(b, info)
	info["windows"] = b.window_spots.map(func(w: Dictionary) -> Dictionary:
		return {"center": _v(w.center), "normal": _v(w.normal), "size": [w.size.x, w.size.y], "dir": _v(w.dir), "power": w.power, "boards": w.boards, "color": [w.color.r, w.color.g, w.color.b]})
	info["openings"] = b.sky_holes().map(func(w: Dictionary) -> Dictionary:
		return {"center": _v(w.center), "normal": _v(w.normal), "size": [w.size.x, w.size.y]})
	info["lights"] = b.bake_lights.map(func(l: Dictionary) -> Dictionary:
		return {"at": _v(l.at), "facing": _v(l.facing), "size": [l.size.x, l.size.y], "level": l.level, "color": [l.color.r, l.color.g, l.color.b]})
	var door := b.entry_door
	info["door"] = {"hinge": _v(door.global_position), "yaw": door.base_yaw, "open": door.max_value}
	var f := FileAccess.open(out.path_join("scene.json"), FileAccess.WRITE)
	f.store_string(JSON.stringify(info))
	f.close()
	print("exported to ", out)
	get_tree().quit()


func _v(p: Vector3) -> Array:
	return [p.x, p.y, p.z]


# ---------------------------------------------------------------- the shell

## Sort every face of every shell box: which are ever seen, from which room,
## and where each lands in the lightmap.
func _shell(b: Building, info: Dictionary) -> void:
	var boxes: Array[AABB] = []
	for s: Dictionary in b.shell:
		boxes.append(AABB(s.a, s.b - s.a))
	var faces := b.shell_faces()
	var charts := []
	var zones := PackedStringArray()
	for i in faces.size():
		var f: Dictionary = faces[i]
		zones.append(_faces_room(b, boxes, f))
		var w := 0
		var h := 0
		if zones[i] != "":
			var density: float = FINE.get(zones[i], TEXELS)
			w = maxi(2, ceili((f.u as Vector3).length() * density) + 1)
			h = maxi(2, ceili((f.v as Vector3).length() * density) + 1)
		charts.append([i, w, h, 0, 0])
	# Shelf packing, tallest first: plain, and always the same answer.
	var order := charts.filter(func(c: Array) -> bool: return c[1] > 0)
	order.sort_custom(func(p: Array, q: Array) -> bool: return p[2] > q[2] if p[2] != q[2] else (p[1] > q[1] if p[1] != q[1] else p[0] < q[0]))
	var x := PAD
	var y := PAD
	var shelf := 0
	for c: Array in order:
		if x + int(c[1]) + PAD > ATLAS:
			x = PAD
			y += shelf + PAD * 2
			shelf = 0
		c[3] = x
		c[4] = y
		x += int(c[1]) + PAD * 2
		shelf = maxi(shelf, c[2])
	print("lightmap: %d of %d faces seen, %d rows of %d used" % [order.size(), faces.size(), y + shelf + PAD, ATLAS])
	if y + shelf + PAD > ATLAS:
		push_error("The lightmap is too small for the shell: lower TEXELS or raise ATLAS.")
	var data := PackedFloat32Array()
	for i in faces.size():
		var f: Dictionary = faces[i]
		var col := _albedo(f.material)
		for p: Vector3 in [f.corner, f.u, f.v, f.normal]:
			data.append_array([p.x, p.y, p.z])
		data.append_array([charts[i][3], charts[i][4], charts[i][1], charts[i][2], col.r, col.g, col.b])
	_store("shell.f32", data)
	_hero(b, faces, charts, zones, info)
	info["faces"] = faces.size()
	info["zones"] = Array(zones)


## Sculpted walls and floors: give each its place in the lightmap, keep that copy
## for the game, and hand its triangles to the tracer instead of the flat faces.
func _hero(b: Building, faces: Array[Dictionary], charts: Array, zones: PackedStringArray, info: Dictionary) -> void:
	var data := PackedFloat32Array()
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://assets/baked/hero"))
	for mi in b.hero_meshes:
		var lit := Hero.with_light_uv(b, mi, faces, charts, zones, ATLAS)
		ResourceSaver.save(lit, Hero.LIT % mi.get_meta(&"hero"), ResourceSaver.FLAG_COMPRESS)
		for s in lit.get_surface_count():
			var arrays := lit.surface_get_arrays(s)
			var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var uv2: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV2]
			var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			var col := _albedo(mi.get_active_material(s))
			for i in index.size() / 3:
				for k in 3:
					var p := mi.global_transform * verts[index[i * 3 + k]]
					data.append_array([p.x, p.y, p.z])
				for k in 3:
					data.append_array([uv2[index[i * 3 + k]].x, uv2[index[i * 3 + k]].y])
				data.append_array([col.r, col.g, col.b])
	_store("hero.f32", data)
	info["hero_tris"] = data.size() / 18
	info["hero"] = range(faces.size()).filter(func(i: int) -> bool: return b.hero_covers(zones[i], faces[i].normal))
	print("sculpted: %d triangles stand in for %d flat faces" % [data.size() / 18, (info["hero"] as Array).size()])


## The room a face looks into, or "" if it is buried or looks outdoors.
func _faces_room(b: Building, boxes: Array[AABB], f: Dictionary) -> String:
	for i in 7:
		for k in 7:
			var p: Vector3 = f.corner + f.u * ((i + 0.5) / 7.0) + f.v * ((k + 0.5) / 7.0) + f.normal * 0.02
			if p.x < 0.0 or p.x > 16.0 or p.z < -0.9 or p.z > 14.0 or p.y < -0.01 or p.y > Building.TOP + 0.21:
				continue
			var buried := false
			for box in boxes:
				if box.has_point(p):
					buried = true
					break
			if buried:
				continue
			var room := b.graph.room_at(p + f.normal * 0.15)
			if room == &"outside":
				continue
			return b.zone_of(room)
	return ""


# ------------------------------------------------- everything else that is still

func _solids(b: Building, info: Dictionary) -> void:
	var data := PackedFloat32Array()
	var door := PackedFloat32Array()
	var shell_meshes := {}
	for s: Dictionary in b.shell:
		shell_meshes[s.mesh] = true
	for n in b.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		if mi.mesh == null or mi.has_meta(&"hero") or shell_meshes.has(mi) or mi.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:
			continue
		if _under(mi, "Loose") or _under(mi, "Pickup"):
			continue
		var in_door := b.entry_door.is_ancestor_of(mi)
		var xf := (b.entry_door.global_transform.affine_inverse() if in_door else Transform3D.IDENTITY) * mi.global_transform
		for surface in mi.mesh.get_surface_count():
			var mat := mi.get_active_material(surface)
			# The crowns outdoors are too solid as shapes to stand in for leaves.
			if mat == Mats.get_mat(&"canopy"):
				continue
			var col := _albedo(mat)
			var arrays := mi.mesh.surface_get_arrays(surface)
			var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var index: Variant = arrays[Mesh.ARRAY_INDEX]
			var order: PackedInt32Array = index if index != null and (index as PackedInt32Array).size() > 0 else PackedInt32Array(range(verts.size()))
			var into := door if in_door else data
			for i in order.size() / 3:
				var a := xf * verts[order[i * 3]]
				var c := xf * verts[order[i * 3 + 1]]
				var d := xf * verts[order[i * 3 + 2]]
				into.append_array([a.x, a.y, a.z, c.x, c.y, c.z, d.x, d.y, d.z, col.r, col.g, col.b])
			if in_door:
				door = into
			else:
				data = into
	_store("solid.f32", data)
	_store("door.f32", door)
	info["solid_tris"] = data.size() / 12
	info["door_tris"] = door.size() / 12
	print("still things: %d triangles, front door: %d" % [data.size() / 12, door.size() / 12])


func _under(n: Node, kind: String) -> bool:
	var p := n
	while p != null and p != self:
		if (kind == "Loose" and p is Loose) or (kind == "Pickup" and p is Pickup):
			return true
		p = p.get_parent()
	return false


# ---------------------------------------------------------------- light grid

## Cells of air between the floors and the roof; 1 = open air, 0 = inside a wall.
func _grid(b: Building, info: Dictionary) -> void:
	var origin := Vector3(-0.05, -0.1, -0.95)
	var cells := Vector3i(ceili(16.1 / CELL), ceili(6.4 / CELL), ceili(15.3 / CELL))
	var open := PackedByteArray()
	open.resize(cells.x * cells.y * cells.z)
	open.fill(1)
	for s: Dictionary in b.shell:
		var lo := ((s.a as Vector3) - origin) / CELL - Vector3(0.5, 0.5, 0.5)
		var hi := ((s.b as Vector3) - origin) / CELL - Vector3(0.5, 0.5, 0.5)
		for z in range(maxi(0, ceili(lo.z - 0.04)), mini(cells.z - 1, floori(hi.z + 0.04)) + 1):
			for y in range(maxi(0, ceili(lo.y - 0.04)), mini(cells.y - 1, floori(hi.y + 0.04)) + 1):
				for x in range(maxi(0, ceili(lo.x - 0.04)), mini(cells.x - 1, floori(hi.x + 0.04)) + 1):
					open[x + cells.x * (y + cells.y * z)] = 0
	var f := FileAccess.open(out.path_join("open.u8"), FileAccess.WRITE)
	f.store_buffer(open)
	f.close()
	info["grid"] = {"origin": _v(origin), "cells": [cells.x, cells.y, cells.z], "cell": CELL}
	print("light grid: %s, %d open" % [cells, open.count(1)])


# ---------------------------------------------------------------- what colour things are

var _means: Dictionary = {}


## The average colour light picks up from a material, in linear light.
func _albedo(mat: Material) -> Color:
	if mat is BaseMaterial3D:
		var bm := mat as BaseMaterial3D
		return _mean(bm.albedo_texture) * bm.albedo_color.srgb_to_linear()
	var sm := mat as ShaderMaterial
	if sm == null:
		return Color(0.3, 0.3, 0.3)
	var tint := Color(1, 1, 1)
	if sm.get_shader_parameter(&"tint") is Color:
		tint = sm.get_shader_parameter(&"tint")
	elif sm.get_shader_parameter(&"tint") is Vector3:      # already linear
		var t: Vector3 = sm.get_shader_parameter(&"tint")
		tint = Color(t.x, t.y, t.z).linear_to_srgb()
	for map in [&"base_albedo", &"albedo_tex"]:
		if sm.get_shader_parameter(map) is Texture2D:
			# Damp, dirt and litter take about a quarter off the clean scan.
			return _mean(sm.get_shader_parameter(map)) * tint.srgb_to_linear() * (1.0 if sm.shader == Mats.MODEL else 0.75)
	for key in [&"color", &"color_a"]:
		if sm.get_shader_parameter(key) is Color:
			return (sm.get_shader_parameter(key) as Color).srgb_to_linear()
	return Color(0.2, 0.2, 0.2)


func _mean(tex: Texture2D) -> Color:
	if tex == null:
		return Color(1, 1, 1)
	if _means.has(tex):
		return _means[tex]
	var img: Image
	if tex.resource_path.begins_with("res://") and not tex.resource_path.contains("::"):
		img = Image.load_from_file(ProjectSettings.globalize_path(tex.resource_path))
	else:
		img = tex.get_image()
	var c := Color(0.3, 0.3, 0.3)
	if img != null and not img.is_empty():
		if img.is_compressed():
			img.decompress()
		img.convert(Image.FORMAT_RGB8)
		img.srgb_to_linear()
		img.resize(64, 64, Image.INTERPOLATE_LANCZOS)
		c = Color(0, 0, 0)
		for y in 64:
			for x in 64:
				c += img.get_pixel(x, y) / 4096.0
	c.a = 1.0
	_means[tex] = c
	return c


func _store(file: String, data: PackedFloat32Array) -> void:
	var f := FileAccess.open(out.path_join(file), FileAccess.WRITE)
	f.store_buffer(data.to_byte_array())
	f.close()
