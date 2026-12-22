extends RefCounted
## Checks for the roots at the corridor's pillars: src/world/hero_roots.gd,
## tools/models/roots.py. Called by run_tests.gd (`t`).

const STEP := 0.02        # nobody trips over what is lower than this...
const WALL := 0.45        # ...and nobody walks closer to a wall than this
const DOORS := {4.7: [[3.5, 4.6], [6.6, 7.7], [8.5, 9.6], [12.5, 13.6]], 7.9: [[3.5, 4.6], [11.0, 12.1]]}


func run(t: Node) -> void:
	print("\n== the roots at the pillars")
	var parts := {}
	var sum := {}
	var highest := 0.0
	for n in t.main.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		var mat := mi.get_surface_override_material(0) as ShaderMaterial if mi.mesh != null and mi.get_surface_override_material_count() > 0 else null
		if mat == null or mat.shader not in [HeroRoots.BARK, HeroRoots.MUD]:
			continue
		var bits := String(mi.name).split("_")
		parts[String(mi.name)] = mi
		for s in mi.mesh.get_surface_count():
			var arrays := mi.mesh.surface_get_arrays(s)
			sum[bits[1]] = int(sum.get(bits[1], 0)) + (arrays[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
			for v: Vector3 in arrays[Mesh.ARRAY_VERTEX]:
				var p := mi.global_transform * v
				if p.y > highest and _off_wall(p) > WALL:
					highest = p.y
	var whole := true
	for cluster: String in ["n1", "s1", "n6", "s6", "n10", "s10"]:
		for part: String in ["near", "far", "hair", "mud"]:
			whole = whole and parts.has(cluster + "_" + part)
	t.check(whole, "six clusters, each with a near and a far version, threads and soil", str(sum))
	if not whole:
		return
	t.check(highest <= STEP, "nothing stands higher than 2 cm where people walk", "%.1f mm" % (highest * 1000.0))
	t.check(sum.near + sum.hair + sum.mud < 42000 and sum.far <= 6200, "they keep to their budget", str(sum))
	var near: MeshInstance3D = parts.n6_near
	var far: MeshInstance3D = parts.n6_far
	t.check(near.visibility_range_end > 3.0 and is_equal_approx(near.visibility_range_end, far.visibility_range_begin), "the far version takes over where the near one stops")


## How far from the nearest wall or pillar, seen from above.
func _off_wall(p: Vector3) -> float:
	var best := INF
	for face: float in DOORS:
		var out := (p.z - face) * (1.0 if face < 6.0 else -1.0)
		var from := 0.0
		for gap: Array in DOORS[face] + [[16.0, 16.0]]:
			best = minf(best, Vector2(maxf(out, 0.0), maxf(maxf(from - p.x, p.x - gap[0]), 0.0)).length())
			from = gap[1]
		for x: float in [1.6, 6.0, 10.0, 14.15]:
			best = minf(best, Vector2(maxf(out - 0.16, 0.0), maxf(absf(p.x - x) - 0.16, 0.0)).length())
	return best
