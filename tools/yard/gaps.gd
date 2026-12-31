extends Node
## Looks at every window and hole of the clinic square on and draws what is in the way: boards, bars, broken edges.
## The beams of sun and moon (src/world/yard_sky.gd) stand only where this is white. Run again when a window changes:
##   godot --headless --path . res://tools/yard/gaps.tscn
## Red: past what hangs at the inner edge. Green: past what hangs at the outer one.

const CELL := 64
const YardSky := preload("res://src/world/yard_sky.gd")
const CLEAR := ["daylight", "shaft", "glass", "void", "skyhole", "store_hole", "towers", "skyline", "mist", "rain", "yard_", "water", "web", "far"]


func _ready() -> void:
	var b := Building.new()
	add_child(b)
	b.assemble()
	await get_tree().process_frame
	var holes := YardSky.openings(b)
	var grid := YardSky.GAP_CELLS
	var out := Image.create(CELL * grid.x, CELL * grid.y, false, Image.FORMAT_RGB8)
	out.fill(Color(1, 1, 1))
	var things: Array[MeshInstance3D] = []
	for n in b.find_children("*", "MeshInstance3D", true, false):
		var g := n as MeshInstance3D
		if g.mesh != null and not g.has_meta(&"shell") and g.is_visible_in_tree() and g.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY and g.visibility_range_begin <= 0.0:
			things.append(g)
	for i in mini(holes.size(), grid.x * grid.y):
		if holes[i].get("door", false):
			continue
		var at := Vector2i(i % grid.x, i / grid.x) * CELL
		var seen := _look(holes[i], things)
		for y in CELL:
			for x in CELL:
				var k := y * CELL + x
				out.set_pixel(at.x + x, at.y + y, Color(1.0 - seen[k], 1.0 - seen[k + CELL * CELL], 0.0))
		var open := Vector3.ZERO
		for k in CELL * CELL:
			open += Vector3(1.0 - seen[k], 1.0 - seen[k + CELL * CELL], (1.0 - seen[k]) * (1.0 - seen[k + CELL * CELL]))
		print("opening %d at %s: per cent open inside, outside, both %s" % [i, holes[i].middle, (open * 100.0 / (CELL * CELL)).round()])
	out.save_png("res://assets/textures/street/gaps.png")
	get_tree().quit()


func _look(o: Dictionary, things: Array[MeshInstance3D]) -> PackedFloat32Array:
	var seen := PackedFloat32Array()
	seen.resize(CELL * CELL * 2)
	var middle: Vector3 = o.middle
	var axes := Basis(o.across, o.upward, o.outward)
	var into := Transform3D(axes, middle).affine_inverse()
	var deep: float = o.deep
	# The windows are pictures laid on whole walls: only what hangs before them counts.
	var bands := [[-0.15, 0.10 if o.outward == Vector3.UP else 0.022, o.size, Vector2.ZERO], [deep - 0.12, deep + 0.25, o.outer, o.get("shift", Vector2.ZERO)]]
	var outside := 1 if absf((o.outward as Vector3).x) > 0.9 else 2      # nothing was hung on the end walls: nobody sees them from out there
	var reach := maxf((o.outer as Vector2).length(), (o.size as Vector2).length()) + deep + 0.5
	for g in things:
		var box := g.global_transform * g.mesh.get_aabb()
		if not box.grow(0.01).intersects(AABB(middle - Vector3.ONE * reach, Vector3.ONE * reach * 2.0)):
			continue
		for s in g.mesh.get_surface_count():
			var m := g.get_active_material(s) as ShaderMaterial
			if m != null and m.shader != null:
				var clear := false
				for word: String in CLEAR:
					clear = clear or m.shader.resource_path.get_file().contains(word)
				if clear:
					continue
			var arrays := g.mesh.surface_get_arrays(s)
			var corners: PackedVector3Array = (into * g.global_transform) * (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array)
			var index := PackedInt32Array()
			if arrays[Mesh.ARRAY_INDEX] != null:
				index = arrays[Mesh.ARRAY_INDEX]
			if index.is_empty():
				index = PackedInt32Array(range(corners.size()))
			for t in range(0, index.size(), 3):
				var p := corners[index[t]]
				var q := corners[index[t + 1]]
				var r := corners[index[t + 2]]
				for k in outside:
					var band: Array = bands[k]
					if maxf(p.z, maxf(q.z, r.z)) < band[0] or minf(p.z, minf(q.z, r.z)) > band[1]:
						continue
					_fill(seen, k * CELL * CELL, p, q, r, band)
	return seen


func _fill(seen: PackedFloat32Array, page: int, p: Vector3, q: Vector3, r: Vector3, band: Array) -> void:
	var size: Vector2 = band[2]
	var shift: Vector2 = band[3]
	var a := Vector2((p.x - shift.x) / size.x + 0.5, 0.5 - (p.y - shift.y) / size.y) * CELL
	var b := Vector2((q.x - shift.x) / size.x + 0.5, 0.5 - (q.y - shift.y) / size.y) * CELL
	var c := Vector2((r.x - shift.x) / size.x + 0.5, 0.5 - (r.y - shift.y) / size.y) * CELL
	var x0 := maxi(ceili(minf(a.x, minf(b.x, c.x)) - 0.5), 0)
	var x1 := mini(floori(maxf(a.x, maxf(b.x, c.x)) - 0.5), CELL - 1)
	var y0 := maxi(ceili(minf(a.y, minf(b.y, c.y)) - 0.5), 0)
	var y1 := mini(floori(maxf(a.y, maxf(b.y, c.y)) - 0.5), CELL - 1)
	var whole := (b - a).cross(c - a)
	if x0 > x1 or y0 > y1 or absf(whole) < 1e-6:
		return
	for y in range(y0, y1 + 1):
		for x in range(x0, x1 + 1):
			var at := Vector2(x + 0.5, y + 0.5)
			var u := (at - a).cross(c - a) / whole
			var v := (b - a).cross(at - a) / whole
			if u >= 0.0 and v >= 0.0 and u + v <= 1.0:
				var z := p.z + (q.z - p.z) * u + (r.z - p.z) * v
				if z > band[0] and z < band[1]:
					seen[page + y * CELL + x] = 1.0
