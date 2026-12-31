extends RefCounted
## What stands between a point and the sun: every shadow caster on the way, nearest first. For `--sunray=x,y,z;x,y,z` of shots.gd.


static func ask(root: Node, at: Vector3, towards: Vector3) -> String:
	var hits: Array = []
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		if mi.mesh == null or mi.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF or mi.layers & RealLight.CASTS == 0 or not mi.is_visible_in_tree():
			continue
		var back := mi.global_transform.affine_inverse()
		var tm := mi.mesh.generate_triangle_mesh()
		if tm == null:
			continue
		var hit := tm.intersect_segment(back * (at + towards * 0.02), back * (at + towards * 40.0))
		if not hit.is_empty():
			var p := mi.global_transform * (hit.position as Vector3)
			hits.append([at.distance_to(p), "%s at %.2f m (%.2f %.2f %.2f)" % [String(root.get_path_to(mi)).right(60), at.distance_to(p), p.x, p.y, p.z]])
	hits.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	return "  ".join(hits.slice(0, 3).map(func(h: Array) -> String: return h[1])) if not hits.is_empty() else "free"
