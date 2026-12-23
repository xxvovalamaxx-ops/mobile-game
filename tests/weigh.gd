extends RefCounted
## What a view costs, worked out thing by thing the way the renderer does it: what is held back
## (portal_cull.gd), which copies the distance picks, which detail level each mesh gets, for the picture
## and for the torch's shadow map. It needs no graphics card, so the tests can hold every view to a limit;
## tests/shots.gd prints it beside the engine's own counters, which it meets within a few percent.

const SIZE := Vector2i(1600, 900)      # the picture the limits are meant for
const TRIANGLES := 350000        # what a view may cost,
const DRAWS := 260               # in all

static var _levels := {}
static var _least := 0.0


## {picture: [triangles, draws], shadow: [triangles, draws], rows: name -> [the four, nearest, detail levels]}
static func view(tree: SceneTree, cam: Camera3D, lamp: SpotLight3D) -> Dictionary:
	var told := {}
	var held := {}
	var cull := Game.building.get_node_or_null("PortalCull") as PortalCull
	if cull != null:
		for t: PortalCull.Thing in cull._things + cull._body:
			if is_instance_valid(t.g):
				told[t.g] = t
				if t.unseen:
					held[t.g] = true
	var eye := cam.global_position
	var wide := Vector2(cam.get_viewport().get_texture().get_size())
	var spread := 2.0 * tan(deg_to_rad(cam.fov) * 0.5) * wide.x / wide.y
	_least = cam.get_viewport().mesh_lod_threshold / wide.x
	var passes: Array = [_cone(cam.global_transform, atan(spread * 0.5), deg_to_rad(cam.fov) * 0.5, cam.far)]
	if lamp != null and lamp.visible:
		passes.append(_cone(lamp.global_transform, deg_to_rad(lamp.spot_angle), deg_to_rad(lamp.spot_angle), lamp.spot_range))
	var sums := [0, 0, 0, 0]
	var once := {}             # the same mesh in the same paint is one draw, however often it stands there
	var rows := {}
	for n in tree.root.find_children("*", "GeometryInstance3D", true, false):
		var g := n as GeometryInstance3D
		if held.has(g) or not g.is_visible_in_tree():
			continue
		var mesh: Mesh = null
		var many := 1
		if g is MeshInstance3D:
			mesh = (g as MeshInstance3D).mesh
		elif g is MultiMeshInstance3D and (g as MultiMeshInstance3D).multimesh != null:
			mesh = (g as MultiMeshInstance3D).multimesh.mesh
			many = (g as MultiMeshInstance3D).multimesh.visible_instance_count
			many = many if many >= 0 else (g as MultiMeshInstance3D).multimesh.instance_count
			if told.has(g) and (told[g] as PortalCull.Thing).thin:
				many = roundi(many * (PortalCull.FEWER if Edition.light() else 0.4))
		if mesh == null:
			continue
		var box := PortalCull._box(g)
		for step in passes.size():
			if step == 0 and (g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY or not _in_range(g, eye)):
				continue
			if step == 1:
				var t: PortalCull.Thing = told.get(g)
				if g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF or lamp.light_cull_mask & g.layers == 0 or (t != null and t.throws and not t.thrown):
					continue
			var out := false
			for p: Plane in passes[step]:
				if p.distance_to(box.get_support(-p.normal)) > 0.0:
					out = true
					break
			if out:
				continue
			var bias: float = ((told[g] as PortalCull.Thing).now if told.has(g) and not held.has(g) and (told[g] as PortalCull.Thing).now > 0.0 else g.lod_bias) * _girth(g)
			var off := (box.position - eye).max(eye - box.end).max(Vector3.ZERO).length()
			var tris := 0
			var draws := 0
			for i in mesh.get_surface_count():
				tris += _chosen(mesh, i, off * spread, bias) * many
				var same := [step, mesh, i, null if not g is MeshInstance3D else (g as MeshInstance3D).get_active_material(i)]
				if g is MultiMeshInstance3D or not once.has(same):
					draws += 1
				once[same] = true
			sums[step * 2] += tris
			sums[step * 2 + 1] += draws
			var key := _called(g, mesh)
			var row: Array = rows.get(key, [0, 0, 0, 0, INF, "", 0])
			row[step * 2] += tris
			row[step * 2 + 1] += draws
			row[4] = minf(row[4], off)
			if tris >= int(row[6]):
				row[6] = tris
				row[5] = "x%d bias %.2f" % [many, bias]
				for i in mesh.get_surface_count():
					row[5] += " | " + " ".join((_steps(mesh, i) as Array).map(func(l: Array) -> String: return "%.0f:%d" % [float(l[0]) * 1000.0, l[1]]))
			rows[key] = row
	return {"picture": [sums[0], sums[1]], "shadow": [sums[2], sums[3]], "triangles": sums[0] + sums[2], "draws": sums[1] + sums[3], "rows": rows}


static func table(found: Dictionary, most := 400) -> String:
	var rows: Dictionary = found.rows
	var keys := rows.keys()
	keys.sort_custom(func(a: String, b: String) -> bool: return rows[a][0] + rows[a][2] + (rows[a][1] + rows[a][3]) * 1200 > rows[b][0] + rows[b][2] + (rows[b][1] + rows[b][3]) * 1200)
	var out := "   who: picture %d/%d  shadow %d/%d" % [found.picture[0], found.picture[1], found.shadow[0], found.shadow[1]]
	for k: String in keys.slice(0, most):
		out += "\n   who %-50s picture %6d/%-3d shadow %6d/%-3d  at %.1f m  %s" % ([k] + (rows[k] as Array).slice(0, 6))
	return out


## Planes whose far sides are out of sight: left, right, up, down, and the end of it.
static func _cone(from: Transform3D, wide: float, high: float, far: float) -> Array[Plane]:
	var x := from.basis.x.normalized()
	var y := from.basis.y.normalized()
	var z := from.basis.z.normalized()
	var out: Array[Plane] = [Plane(-z, from.origin - z * far), Plane(z, from.origin)]
	for side: Array in [[x, wide], [-x, wide], [y, high], [-y, high]]:
		out.append(Plane((side[0] as Vector3) * cos(side[1]) + z * sin(side[1]), from.origin))
	return out


static func _in_range(g: GeometryInstance3D, eye: Vector3) -> bool:
	var far := eye.distance_to(PortalCull._box(g).get_center())
	if far < g.visibility_range_begin or (g.visibility_range_end > 0.0 and far > g.visibility_range_end):
		return false
	# The near copy of something: shown while the other is not.
	if not g.visibility_parent.is_empty():
		var other := g.get_node_or_null(g.visibility_parent) as GeometryInstance3D
		return other == null or not _in_range(other, eye)
	return true


static func _chosen(mesh: Mesh, surface: int, off: float, scale: float) -> int:
	var steps := _steps(mesh, surface)
	var chosen: int = steps[0][1]
	for level: Array in steps.slice(1):
		if float(level[0]) * scale / maxf(off, 0.00001) > _least:
			break
		chosen = level[1]
	return chosen


## The detail levels of a surface: [how far it strays, triangles].
static func _steps(mesh: Mesh, surface: int) -> Array:
	var key := [mesh, surface]
	if not _levels.has(key):
		var data := RenderingServer.mesh_get_surface(mesh.get_rid(), surface)
		var wide: int = 2 if int(data.get("vertex_count", 0)) <= 65536 else 4
		var count: int = data.get("index_count", 0)
		var steps: Array = [[0.0, (count if count > 0 else int(data.get("vertex_count", 0))) / 3]]
		for level: Dictionary in data.get("lods", []):
			steps.append([level.edge_length, (level.index_data as PackedByteArray).size() / wide / 3])
		_levels[key] = steps
	return _levels[key]


static func _girth(g: Node3D) -> float:
	var s := g.global_basis.get_scale().abs()
	return maxf(s.x, maxf(s.y, s.z))


static func _called(g: GeometryInstance3D, mesh: Mesh) -> String:
	var top: Node = g
	while top.get_parent() != null and not String(top.get_parent().name).begins_with("Zone_") and top.get_parent() != Game.building and not top.get_parent() is Player and top.get_parent() != g.get_tree().root:
		top = top.get_parent()
	var part := "" if top == g else "/" + String(g.name)
	if g is MultiMeshInstance3D:
		part = "/" + mesh.resource_name
	return "%s/%s%s" % [String(top.get_parent().name).trim_prefix("Zone_") if top.get_parent() else "", String(top.name).rstrip("0123456789@"), part.rstrip("0123456789@")]
