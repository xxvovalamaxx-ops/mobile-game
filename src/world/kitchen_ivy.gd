class_name KitchenIvy
extends RefCounted
## The corridor's ivy (HeroIvy: its leaf, its shader, its record of a plant) grown
## in the kitchen by tools/models/kitchen_ivy.py.

const DATA := "res://assets/models/own/kitchen/ivy.tres"
const NEAR := 3.2          ## Folded leaves and knotted stems up to here, measured to the middle of a clump.
const FOLDED := 0.38       ## The share of them that shows enough to be worth folding,
const FAR := 0.75          ## the share that is drawn at all from further off,
const SHADE := 0.3         ## and the share that throws the shadow.


static func build(b: Building) -> void:
	if b.for_baking:        # leaves move, so the baked light must not know them
		return
	var plant := load(DATA) as HeroIvy
	if plant == null:
		push_warning("Missing the kitchen's ivy: run tools/models/kitchen_ivy.py")
		return
	var table := plant.table()
	var blade := HeroIvy._blade(table)
	var stem := ShaderMaterial.new()
	stem.shader = HeroIvy.STEM
	stem.set_shader_parameter(&"bark_tex", Mats.tex("bark_brown_02", "diff"))
	stem.set_shader_parameter(&"bark_normal", Mats.tex("bark_brown_02", "nor_gl"))
	for m: ShaderMaterial in [blade, stem]:
		m.set_shader_parameter(&"sway", HeroIvy.SWAY)
		Mats._plants.append([m, HeroIvy.SWAY])
	var near := HeroIvy._near_mesh(table)
	var far := HeroIvy._far_mesh(table)
	for c in plant.chunks.size() / 4:
		var at := Vector3(plant.middles[c * 3], plant.middles[c * 3 + 1], plant.middles[c * 3 + 2])
		for side in 2:
			var count := plant.chunks[c * 4 + side * 2 + 1]
			if count == 0:
				continue
			var floats := plant.unpack(plant.chunks[c * 4 + side * 2], count)
			var room := AABB(Vector3(-1.2, -1.7, -3.1 + side * 3.0), Vector3(2.4, 3.2, 3.1))
			if count < HeroIvy.FEW:
				HeroIvy._show(b, far, floats, blade, at, room, 0.0, 0.0)
				continue
			HeroIvy._show(b, near, HeroIvy._part(floats, 0.0, FOLDED), blade, at, room, 0.0, NEAR)
			HeroIvy._show(b, far, HeroIvy._part(floats, FOLDED, 1.0), blade, at, room, 0.0, NEAR)
			HeroIvy._show(b, far, HeroIvy._part(floats, 0.0, FAR), blade, at, room, NEAR, 0.0)
			HeroIvy._show(b, far, HeroIvy._part(floats, 0.0, SHADE), blade, at, room, 0.0, 0.0).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	for id: String in KitchenSet.parts("ivy"):          # stems_near_6
		var bits := id.split("_")
		var mi := MeshInstance3D.new()
		mi.name = "Ivy_" + id
		mi.mesh = KitchenSet.parts("ivy")[id][0]
		mi.transform = KitchenSet.parts("ivy")[id][1]
		mi.material_override = stem
		mi.layers = Building.PLANT_LAYER
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.custom_aabb = AABB(Vector3(int(bits[2]) * 2.0 - 0.2, 0.0, 8.0), Vector3(2.4, 3.1, 6.0))
		if bits[1] == "near":
			HeroIvy.lighter(mi)
			mi.visibility_range_end = NEAR
		else:
			mi.visibility_range_begin = NEAR
		b._put(mi)
