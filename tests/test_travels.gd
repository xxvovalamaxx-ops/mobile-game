extends RefCounted
## The extra `travels` (src/world/torch_air.gd): its cells fit the building, its lamps' light is counted as the engine counts it, doors block it.

var t: Node


func run(tests: Node) -> void:
	t = tests
	print("\n== the torch's light goes on")
	var b: Building = t.b
	var c := load(TorchCells.PATH) as TorchCells
	t.check(c != null and c.layout == b.shell_layout(), "the cells were cut for this very building")
	var n := c.cells.x * c.cells.y * c.cells.z
	t.check(c.air.size() == n * 4 and c.tints.size() == n * 18, "every cell knows its air and its six walls")
	t.check(TorchAir.now == null, "without a graphics card, or without the switch, the old lamp does it")
	t.check(TorchAir.exposure() == 1.0 or TorchAir.now != null, "and the torch is as bright as ever")
	var a := TorchAir.new()
	a.cells = c
	var floor_ := a.tint_at(Vector3(5.0, 0.0, 6.3), Vector3.UP)
	var wall := a.tint_at(Vector3(5.0, 1.4, 7.9), Vector3.FORWARD)
	t.check(wall.get_luminance() > floor_.get_luminance() * 1.5, "plaster gives back more than the dirty floor", "%.2f and %.2f" % [wall.get_luminance(), floor_.get_luminance()])
	var lamp: SpotLight3D = t.player._light
	t.check(TorchAir._falls_off(lamp, 2.0, 0.0) > TorchAir._falls_off(lamp, 4.0, 0.0) * 1.5, "twice as far it is weaker")
	t.check(TorchAir._falls_off(lamp, 2.0, deg_to_rad(lamp.spot_angle)) < 0.001, "and at the rim of the beam it is gone")
	var door: Draggable = b.doors.values()[0]
	var was := door.value
	var free := 0
	for shut: float in [door.max_value, 0.0]:
		door.value = shut
		door._apply()
		var air := c.air.duplicate()
		a.close_off(air, door)
		var blocked := 0
		for i in range(0, air.size(), 4):
			blocked += 1 if mini(air[i], air[i + 2]) < mini(c.air[i], c.air[i + 2]) else 0
		if shut > 0.0:
			free = blocked
		else:
			t.check(blocked > 8 and free > 8, "a door takes its light away with it, open or shut", "%d and %d cells" % [free, blocked])
	door.value = was
	door._apply()
	a.free()
