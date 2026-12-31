extends RefCounted
## Checks for the second monster (src/hunter/nurse.gd): she sees light and hardly hears.
## Called by run_tests.gd (`t`). She stands in for the child while they run, in the corridor.

var t: Node


func run(tests: Node) -> void:
	t = tests
	print("\n== the nurse: light brings her")
	var child: Hunter = t.hunter
	var player: Player = t.player
	var torch := player.flashlight_on
	var caught := Game.catches
	child.set_physics_process(false)
	t.deafen(true)
	var n := Nurse.new()
	t.main.add_child(n)
	n.set_physics_process(false)
	Game.hunter = n
	n.global_position = Vector3(11.0, 0.05, 6.3)
	n.rotation.y = PI * 0.5               # facing west, down the corridor
	player.place(Vector3(3.0, 0.05, 6.3), -PI * 0.5)
	player._set_flashlight(false, true)
	await t.frames(3)
	t.check(n.sight(player.torch_ray()).is_empty(), "in the dark she does not see you eight metres off")
	player._set_flashlight(true, true)
	await t.frames(3)
	var far := n.sight(player.torch_ray())
	t.check(not far.is_empty() and far.level > Nurse.THRESHOLD, "with the torch on, she does", "%.1f" % float(far.get("level", 0.0)))
	n.state = Hunter.State.WANDER
	n._see()
	n._see()
	t.check(n.state == Hunter.State.LISTEN, "first she stops and stares", "state %d" % n.state)
	n._next_thought = 0.0
	n._see()
	t.check(n.state == Hunter.State.INVESTIGATE, "then she comes", "state %d" % n.state)
	n._next_thought = 0.0
	n._see()
	t.check(n.state == Hunter.State.HUNT, "and if the light stays on, she hunts", "state %d" % n.state)
	n.rotation.y = -PI * 0.5
	t.check(not n._in_view(player.head_position()), "straight behind her she is blind")
	n.rotation.y = PI * 0.5

	# The torch turned to the wall: she goes to the patch of light, not to you.
	n.global_position = Vector3(8.0, 0.05, 6.3)
	player.place(Vector3(3.0, 0.05, 6.3), -PI * 0.25)
	await t.frames(3)
	var ray := player.torch_ray()
	t.check(ray.size() == 2 and ray[1].length() > 0.99, "the torch says where it points")

	# In her eyes from close by: she stops, and then she is worse.
	n.global_position = Vector3(6.0, 0.05, 6.3)
	player.place(Vector3(3.0, 0.05, 6.3), -PI * 0.5)
	player._pitch = 0.12
	player._head.rotation.x = 0.12
	await t.frames(3)
	n.state = Hunter.State.INVESTIGATE
	n.enraged = 0.0
	n.glare = 0.0
	for i in 3:
		n._see()
	t.check(n.state == Hunter.State.STUNNED, "the beam in her eyes holds her", "state %d, in her eyes: %s" % [n.state, n._in_her_eyes(player.torch_ray())])
	n.state = Hunter.State.INVESTIGATE
	n.enraged = 20.0
	n.glare = 0.0
	n._next_thought = 0.0
	for i in 4:
		n._see()
	t.check(n.state == Hunter.State.HUNT, "but not twice in a row")

	# Nearly deaf.
	var step: float = t.level_at(Vector3(3.0, 0.1, 6.3), 20.0, Vector3(7.0, 1.5, 6.3))
	n.state = Hunter.State.WANDER
	n.enraged = 0.0
	child.state = Hunter.State.WANDER
	child.enraged = 0.0
	t.check(step < n.threshold() and step >= child.threshold(), "she does not hear a walk the child would", "%.1f against %.1f and %.1f" % [step, n.threshold(), child.threshold()])
	t.check(not n._deafened_by_a_bang(), "breaking glass does not stop her")
	t.check(Game.catches == caught, "nobody was caught while looking")

	player._pitch = 0.0
	player._head.rotation.x = 0.0
	player._set_flashlight(torch, true)
	NoiseBus.noise_emitted.disconnect(n._on_noise)
	Game.hunter = child
	n.queue_free()
	child.set_physics_process(true)
	t.deafen(false)
	await t.frames(2)
