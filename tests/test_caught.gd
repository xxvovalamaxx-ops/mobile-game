extends RefCounted
## Checks for the extra "In its hand" (src/hunter/caught.gd, wants.gd): what happens from the moment it has you until you
## are let go or lie in the street. The real hunter catches the real player in the real building; nothing is called that
## a finger could not do. Called by run_tests.gd (`t`) in games of its own; alone with `-- --skip-intro --only=caught`,
## which also has you dragged out of more rooms.

const HALL := Vector3(3.0, 0.05, 6.3)
const LONG := 75.0                       # s: no way out takes longer
const FASTEST := deg_to_rad(80.0)        # a second: nobody's view is turned faster than this
const LEVEL := deg_to_rad(1.6)           # the horizon never tips by more

var t: Node
var c: Caught
var p: Player
var h: Hunter
var b: Building
var saves: RefCounted                    # test_save.gd: how a run is kept and taken up again

# What was seen while somebody watched every single step.
var black := 0.0
var turned := 0.0
var tipped := 0.0
var jumped := 0.0
var off_floor := 0.0
var off_at := Vector3.ZERO
var let_slip := 0.0                      # s its hand was not round your wrist while it pulled at it
var rooms: Array[StringName] = []
var opened := 0.0
var took := 0.0


func run(tests: Node) -> void:
	t = tests
	saves = load("res://tests/test_save.gd").new()
	saves.t = t
	DirAccess.make_dir_recursive_absolute(saves.DIR)
	saves._wipe()
	var shown := Game.drag_shown
	var motion := Game.camera_motion
	Game.drag_shown = true
	await _wanting()
	await _given()
	await _dropped()
	await _pulled_over()
	await _light()
	await _dragged()
	await _cut_short()
	await _closed_meanwhile()
	await _by_touch()
	await _switched_off()
	Game.drag_shown = shown
	Game.camera_motion = motion
	Game.touch_ui = false
	saves._wipe()
	DirAccess.remove_absolute(saves.DIR)
	Extras.forced = ""


## A new game with the switch on, and whatever else this whole run has on.
func start(on: bool = true) -> void:
	var wanted: PackedStringArray = ["caught"] if on else []
	for extra: Dictionary in Extras.LIST:
		if extra.id != &"caught" and Extras.on(extra.id):
			wanted.append(String(extra.id))
	Extras.forced = ",".join(wanted) if not wanted.is_empty() else "none"
	if t.main.saver.path != "":
		t.main.saver.forget()
	saves._wipe()
	await saves._start()
	_know()
	while not b.nav_ready():
		await t.frames(1)
	await t.frames(30)
	Game.director.set_physics_process(false)
	Game.state = Game.State.PLAYING
	p.input_locked = false


func _know() -> void:
	c = Caught.now
	p = t.player
	h = t.hunter
	b = t.b


## It walks into you there, with this in your pack.
func grab(at: Vector3, things: Array[StringName], beside: Vector3 = Vector3(0.6, 0.0, 0.0)) -> void:
	h.set_physics_process(false)
	p.has_pack = true
	p.inventory.assign(things)
	p.crouching = false
	p.place(at, -PI * 0.5)
	p._set_flashlight(true, true)
	c._mercy = 0.0
	h.global_position = at + beside
	h.velocity = Vector3.ZERO
	h.enraged = 0.0
	h.drowsy = 0.0
	h._set_state(Hunter.State.SEARCH)
	h._search_left = 9.0
	h._search_pause = 9.0
	h.set_physics_process(true)
	black = 0.0
	turned = 0.0
	tipped = 0.0
	jumped = 0.0
	off_floor = 0.0
	let_slip = 0.0
	rooms.clear()
	opened = 0.0
	took = 0.0
	for i in 10:
		await t.frames(1)
		if Game.state == Game.State.CAUGHT:
			break


## Watches every step until `until` says so or `most` seconds are over.
func watch(until: Callable, most: float) -> bool:
	var yaw := p.rotation.y
	var at := p.global_position
	var overlays: Overlays = t.main.overlays
	var left := int(most * 60.0)
	while left > 0 and not until.call():
		await t.frames(1)
		left -= 1
		took += 1.0 / 60.0
		black = maxf(black, overlays._fade.color.a)
		turned = maxf(turned, absf(angle_difference(yaw, p.rotation.y)) * 60.0)
		tipped = maxf(tipped, absf(asin(clampf(p.cam.global_basis.orthonormalized().x.y, -1.0, 1.0))))
		jumped = maxf(jumped, at.distance_to(p.global_position))
		yaw = p.rotation.y
		at = p.global_position
		opened = maxf(opened, b.entry_door.open_fraction())
		if c.step == Caught.Step.DRAG and c.time > 1.5 and h.to_global(h._body.joint("hand_L")).distance_to(c._grip()) > 0.2:
			let_slip += 1.0 / 60.0
		var room: StringName = t.g.room_at(at)
		if not rooms.has(room):
			rooms.append(room)
		if t.g.is_inside(at):
			var near := b.snap_to_nav(at)
			var off := Vector2(near.x - at.x, near.z - at.z).length()
			if off > off_floor:
				off_floor = off
				off_at = at
	return left > 0


func on_your_own() -> bool:
	return not Caught.held()


func holding() -> bool:
	return c.step == Caught.Step.HOLD


## Everything there is of `id`, wherever it is: with you, in a pack, in its hand, on the floor.
func count(id: StringName) -> int:
	var n := p.inventory.count(id) + c.keeps.count(id)
	for thing in b.find_children("*", "Pickup", true, false):
		if not thing.is_queued_for_deletion():
			n += (thing as Pickup).pack_items.count(id) if (thing as Pickup).is_pack else int((thing as Pickup).item_id == id)
	for l in b.find_children("*", "Loose", true, false):
		if not l.is_queued_for_deletion() and (l as Loose).item_id == id:
			n += 1
	return n


func pack_lying() -> Pickup:
	for thing in b.find_children("*", "Pickup", true, false):
		if (thing as Pickup).is_pack and not thing.is_queued_for_deletion():
			return thing
	return null


## It is that short of things, knows nothing it has not had, and nobody has paid it yet.
func mood(hunger: float, pain: float, bored: float) -> void:
	c.wants.hunger = hunger
	c.wants.pain = pain
	c.wants.bored = bored
	c.wants.took.clear()
	c.wants.paid = 0


# ------------------------------------------------------------ what it wants

func _wanting() -> void:
	print("\n== caught: what it is short of")
	await start()
	t.check(c != null and c.get_parent() == t.main, "with the switch on there is somebody to look after it")
	var child := HunterGenes.sound_hunter()
	var nurse := HunterGenes.light_hunter()
	mood(0.0, 0.0, 0.0)
	var full := c.wants.worth(&"can_beans", child)
	c.wants.hunger = 1.0
	var starving := c.wants.worth(&"can_beans", child)
	t.check(starving > full + 0.7, "food is worth more to it the hungrier it is", "%.2f, then %.2f" % [full, starving])
	mood(0.0, 1.0, 0.0)
	t.check(c.wants.worth(&"bandage", child) > c.wants.worth(&"can_beans", child), "hurt, it wants what mends")
	mood(0.0, 0.0, 0.5)
	t.check(c.wants.worth(&"battery", nurse) > c.wants.worth(&"can_beans", nurse) and c.wants.worth(&"can_beans", child) > c.wants.worth(&"family_photo", child), "one that sees light wants what shines, one that hears wants what rings")
	var first := c.wants.worth(&"alarm_clock", child)
	c.wants.have(&"alarm_clock")
	c.wants.bored = 0.5
	t.check(c.wants.worth(&"alarm_clock", child) < first * 0.6, "what it has had before is worth less", "%.2f, then %.2f" % [first, c.wants.worth(&"alarm_clock", child)])
	mood(0.3, 0.0, 0.2)
	h.state = Hunter.State.WANDER
	c.wants.live(h, 60.0)
	t.check(c.wants.hunger > 0.38 and c.wants.bored > 0.4, "it gets hungry and bored by living, whatever you do", "%.2f, %.2f" % [c.wants.hunger, c.wants.bored])
	h.state = Hunter.State.STUNNED
	c.wants.live(h, 0.5)
	t.check(c.wants.pain > 0.4, "and a bang beside its ear hurts for a while", "%.2f" % c.wants.pain)


# ------------------------------------------------------------ given

func _given() -> void:
	print("\n== caught: holding something out")
	mood(0.9, 0.0, 0.1)
	var catches := Game.catches
	await grab(HALL, [&"keys", &"can_beans", &"family_photo"])
	t.check(Game.state == Game.State.CAUGHT and Caught.held(), "it has you")
	t.check(not p.is_physics_processing() and p.input_locked, "and you do not walk off")
	await watch(holding, 4.0)
	var apart := Vector2(h.global_position.x - p.global_position.x, h.global_position.z - p.global_position.z).length()
	await watch(func() -> bool: return false, 1.5)
	apart = Vector2(h.global_position.x - p.global_position.x, h.global_position.z - p.global_position.z).length()
	var ahead := (-p.global_basis.z).dot((h.global_position - p.global_position).slide(Vector3.UP).normalized())
	t.check(apart > 0.6 and apart < 1.1 and ahead > 0.7, "an arm's length away, and you are looking at it", "%.2f m, %.2f" % [apart, ahead])
	var back := b.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(p.global_position + Vector3.UP * 1.2, p.global_position + Vector3.UP * 1.2 - c._face * 0.6, 1))
	t.check(c.low or not back.is_empty(), "with a wall at your back, or on the floor")
	t.check(h._body.now.hand[0].distance_to(h.to_local(c._grip())) < 0.35, "one of its hands is on your wrist", "%.2f m" % h._body.now.hand[0].distance_to(h.to_local(c._grip())))
	t.check(h._breath_db > -20.0, "and you hear it breathe", "%.0f dB" % h._breath_db)
	var was := count(&"can_beans")
	c.hold_out()
	await t.frames(20)
	t.check(c._hand == &"can_beans" and p._held.left.visible, "your free hand holds the first thing out", String(c._hand))
	await watch(on_your_own, 5.0)
	t.check(c.ended == &"fed" and Game.state == Game.State.PLAYING, "hungry, it takes the tin and lets go", "%s after %.1f s" % [c.ended, took])
	t.check(Game.catches == catches and t.g.is_inside(p.global_position) and p.has_pack, "you are where you were, with your pack, and were not thrown out")
	t.check(not p.has_item(&"can_beans") and p.has_item(&"family_photo") and p.has_item(&"keys") and count(&"can_beans") == was, "it has the tin and nothing else", str(p.inventory))
	t.check(black == 0.0, "not for one moment was it dark", "%.2f" % black)
	t.check(c.wants.hunger < 0.5, "and it is less hungry now", "%.2f" % c.wants.hunger)
	await t.sim(0.5)
	t.check(Game.state == Game.State.PLAYING and p.is_physics_processing() and not p.input_locked, "standing right beside you it does not take hold again at once")
	# What it got it carries home.
	p.place(Vector3(4.5, 0.05, 16.0), 0.0)
	h.set_physics_process(true)
	var waited := 0.0
	while not c.keeps.is_empty() and waited < 90.0:
		await t.sim(0.5)
		waited += 0.5
	var there: Pickup = null
	for thing in b.find_children("*", "Pickup", true, false):
		if (thing as Pickup).item_id == &"can_beans" and (thing as Pickup).global_position.distance_to(b.nest_pos) < 1.6:
			there = thing
	t.check(there != null, "later the tin lies where it lives, and can be fetched back", "%.0f s, %s" % [waited, str(h.global_position)])

	# The same tin, to one that is full and has had a few.
	mood(0.0, 0.0, 0.0)
	c.wants.took[&"can_beans"] = 6
	await grab(HALL, [&"can_beans"])
	await watch(holding, 4.0)
	c.hold_out()
	await watch(func() -> bool: return c._hand == &"", 4.0)
	await t.frames(5)
	var lies := false
	for l in b.loose:
		lies = lies or (is_instance_valid(l) and l.item_id == &"can_beans" and l.global_position.distance_to(p.global_position) < 3.0)
	t.check(Caught.held() and lies and not p.has_item(&"can_beans"), "full, it knocks it out of your hand and keeps hold of you")
	await watch(on_your_own, LONG)


# ------------------------------------------------------------ the pack, noise, light

func _dropped() -> void:
	print("\n== caught: letting the pack slide")
	await start()
	mood(0.8, 0.0, 0.0)
	await grab(HALL, [&"rope", &"jar_peaches", &"family_photo", &"keys"])
	await watch(holding, 4.0)
	await t.sim(0.6)
	c.drop_pack()
	t.check(not p.has_pack and pack_lying() != null, "the pack lies on the floor")
	await watch(on_your_own, 6.0)
	t.check(c.ended == &"pack" and Game.state == Game.State.PLAYING and Game.catches == 0, "it wants what is in there more than you", String(c.ended))
	var pack := pack_lying()
	t.check(c.keeps.has(&"jar_peaches") and not pack.pack_items.has(&"jar_peaches"), "it takes out what it is hungry for", str(c.keeps))
	t.check(pack.pack_items.has(&"family_photo") and p.has_item(&"keys"), "the rest stays in the pack, and your pocket is your own", str(pack.pack_items))
	t.check(h.state == Hunter.State.SEARCH, "and it goes on looking through it while you leave", str(h.state))
	p._collect(pack)
	t.check(p.has_pack and p.has_item(&"family_photo"), "whoever dares can take the pack back")


func _pulled_over() -> void:
	print("\n== caught: what stands near")
	await start()
	mood(0.0, 0.0, 0.0)
	c.wants.took[&"rope"] = 5
	var chair: Loose = null
	for l in b.loose:
		if is_instance_valid(l) and not l.small and l.size.y > 0.7 and l.mass < 12.0 and l.position.y < 1.5:
			chair = l
			break
	t.check(chair != null, "there is a chair somewhere")
	await grab(HALL, [&"rope"])
	await watch(holding, 4.0)
	await t.sim(1.0)
	# Stood on the free side, within reach.
	var side := p.global_basis * Vector3(-0.85, 0.0, -0.25)
	chair.global_transform = Transform3D(Basis(Vector3.UP, 0.4), p.global_position + side + Vector3.UP * (chair.size.y * 0.5 + 0.01))
	chair.linear_velocity = Vector3.ZERO
	chair.angular_velocity = Vector3.ZERO
	chair.wake()
	await t.sim(0.7)
	var stood := chair.global_basis.y.y
	var shock := c.shock
	var got: bool = c.pull_over(p.cam.unproject_position(chair.global_position))
	var most := 0.0
	var least := stood
	var listened := false
	for i in 90:
		await t.frames(1)
		most = maxf(most, c.shock)
		least = minf(least, chair.global_basis.y.y)
		listened = listened or c._gaze == &"noise"
	t.check(got and stood > 0.95 and least < 0.8, "your free hand pulls it over", "%.2f, then %.2f" % [stood, least])
	t.check(listened and (most > shock + 0.1 or on_your_own()), "it lets go of the thought of you for that", "%.2f, then %.2f" % [shock, most])

	# Something that bursts right beside it.
	if not on_your_own():
		await watch(on_your_own, LONG)
	await start()
	await grab(HALL, [&"rope"])
	await watch(holding, 4.0)
	NoiseBus.emit_noise(h.global_position + Vector3(1.0, 0.1, 0.0), 85.0, &"smash", null, true)
	await t.frames(3)
	t.check(c.ended == &"stun" and h.state == Hunter.State.STUNNED and Game.state == Game.State.PLAYING, "glass bursting at its feet costs it its hold, as anywhere else", "%s, %d" % [c.ended, h.state])


func _light() -> void:
	print("\n== caught: the torch")
	await start()
	mood(0.0, 0.0, 0.0)
	await grab(HALL, [&"rope"])
	await watch(holding, 4.0)
	c.torch()
	t.check(not p.flashlight_on, "your thumb still puts it out")
	await t.sim(3.5)
	t.check(Caught.held(), "to one that is blind that makes no difference")
	await start()
	_nurse()
	mood(0.0, 0.0, 0.0)
	await grab(HALL, [&"rope"])
	await watch(holding, 4.0)
	c.torch()
	await watch(on_your_own, 5.0)
	t.check(c.ended == &"dark" and p.has_item(&"rope"), "one that came for the light has nothing in its hand once it is out", String(c.ended))
	await grab(Vector3(3.0, 0.05, 3.0), [&"rope"])
	c.wants.took = {&"rope": 9}
	c.left = 1.0
	await watch(on_your_own, LONG)
	t.check(c.ended == &"out" and black == 0.0 and turned < FASTEST and Game.catches == 1 and not p.has_pack, "she drags you out like the other one", "%s, %.0f s, %.0f degrees a second" % [c.ended, took, rad_to_deg(turned)])


## The night nurse in the child's place.
func _nurse() -> void:
	h.set_physics_process(false)
	h.global_position = Vector3(0.0, -50.0, 0.0)
	var n: Hunter = Extras.kind(Nurse).new()
	t.main.add_child(n)
	Game.hunter = n
	t.hunter = n
	t.main.hunter = n
	h = n


# ------------------------------------------------------------ out

func _dragged() -> void:
	print("\n== caught: nothing for it")
	var from := {"the corridor": HALL, "the kitchen": Vector3(12.0, 0.05, 11.0), "the ward upstairs": Vector3(3.0, Building.UP + 0.05, 3.0)}
	if OS.get_cmdline_user_args().has("--only=caught"):
		from.merge({"the exam room": Vector3(3.0, 0.05, 3.0), "the lobby": Vector3(4.5, 0.05, 11.5), "the storeroom": Vector3(12.5, 0.05, 3.2),
			"the flat's living room": Vector3(12.0, Building.UP + 0.05, 10.0), "the bedroom": Vector3(12.0, Building.UP + 0.05, 3.0), "the stairs": Vector3(9.0, 0.05, 1.7)})
	for where: String in from:
		await start()
		mood(0.0, 0.0, 0.0)
		Game.camera_motion = where != "the kitchen"
		var spot := b.snap_to_nav(from[where]) + Vector3.UP * 0.05
		await grab(spot, [&"keys", &"rope", &"letters"], _beside(spot))
		c.wants.took = {&"rope": 9, &"letters": 9}
		c.left = 3.0
		var room: StringName = t.g.room_at(p.global_position)
		var on_time := await watch(on_your_own, LONG)
		await t.frames(2)
		t.check(on_time and c.ended == &"out", "from %s: it drags you off, all the way to the door" % where, "%s, %.0f s, through %s" % [c.ended, took, ", ".join(rooms)])
		t.check(black == 0.0, "  with your eyes open", "%.2f" % black)
		t.check(turned < FASTEST and tipped < LEVEL, "  never turned fast, never tipped over", "%.0f degrees a second, %.1f degrees" % [rad_to_deg(turned), rad_to_deg(tipped)])
		t.check(let_slip < took * 0.1, "  by the wrist, with its hand round it but for a corner or a door", "not for %.1f s of %.0f" % [let_slip, took])
		t.check(jumped < 0.09, "  every step of the way, none left out", "%.3f m at once" % jumped)
		t.check(off_floor < 0.6 and rooms.has(room) and rooms.has(&"lobby") and opened > 0.6, "  through the rooms and out of the front door", "%.2f m off the walked floor at %s, the door %.2f open" % [off_floor, off_at, opened])
		t.check(not t.g.is_inside(p.global_position) and Game.state == Game.State.PLAYING and not p.input_locked and p.is_physics_processing(), "  into the street, on your own feet", str(p.global_position))
		t.check(is_zero_approx(b.entry_door.value) and h.state == Hunter.State.WANDER and t.g.is_inside(h.global_position), "  the door is shut, and it is inside")
		var pack := pack_lying()
		t.check(not p.has_pack and p.inventory == [&"keys"] and pack != null and pack.pack_items == [&"rope", &"letters"] and Game.catches == 1, "  without your pack, and nothing else is gone", str(p.inventory))
		t.check(pack != null and pack.global_position.distance_to(spot) < 0.7, "  which lies where it got you", str(pack.global_position) if pack != null else "")
		var stood := p.global_position
		await t.sim(1.0)
		t.check(p.global_position.distance_to(stood) < 0.05 and p.is_on_floor(), "  and you stand there")
	Game.camera_motion = true


## Where it can stand beside `at`.
func _beside(at: Vector3) -> Vector3:
	var best := Vector3(0.6, 0.0, 0.0)
	var least := INF
	for i in 12:
		var off := Vector3(0.6, 0.0, 0.0).rotated(Vector3.UP, i * TAU / 12.0)
		var far := b.snap_to_nav(at + off).distance_to(at + off)
		if far < least - 0.02:
			least = far
			best = off
	return best


## For whoever gets ill from it: the same end, without the way.
func _cut_short() -> void:
	print("\n== caught: the comfort switch")
	await start()
	mood(0.0, 0.0, 0.0)
	Game.drag_shown = false
	await grab(HALL, [&"keys", &"rope"])
	c.wants.took = {&"rope": 9}
	c.left = 2.0
	var on_time := await watch(func() -> bool: return c.step == Caught.Step.CUT, 12.0)
	var there := p.global_position
	var gently := turned
	on_time = on_time and await watch(on_your_own, 2.0)
	await t.frames(2)
	t.check(on_time and c.ended == &"cut" and there.distance_to(HALL) < 2.0 and gently < FASTEST, "the way out is left out", "%s after %.1f s" % [c.ended, took])
	var pack := pack_lying()
	t.check(not t.g.is_inside(p.global_position) and p.inventory == [&"keys"] and not p.has_pack and pack != null and pack.pack_items == [&"rope"] and Game.catches == 1, "you lose exactly what everybody loses")
	await t.sim(2.0)
	t.check(is_zero_approx((t.main.overlays as Overlays)._fade.color.a) and Game.state == Game.State.PLAYING, "and see again at once")
	Game.drag_shown = true


# ------------------------------------------------------------ closing the game is no way out

func _closed_meanwhile() -> void:
	print("\n== caught: the app is closed")
	await start()
	mood(0.0, 0.0, 0.0)
	await grab(HALL, [&"keys", &"rope", &"coffee"])
	await watch(holding, 4.0)
	# It has had one thing already, not enough to let go.
	c.wants.hunger = 0.0
	c.wants.took = {&"rope": 9}
	c.wants.paid = 5
	c.hold_out()
	await t.sim(0.5)
	c.hold_out()
	await watch(func() -> bool: return c._hand == &"", 5.0)
	var given := c.keeps.duplicate()
	t.check(Caught.held() and given == [&"coffee"], "it takes a thing and wants more", str(given))
	var tins := count(&"coffee")
	var hunger := c.wants.hunger
	var had: int = c.wants.took.get(&"coffee", 0)
	saves.saver.notification(Node.NOTIFICATION_APPLICATION_PAUSED)
	await saves._start()
	_know()
	saves._continue()
	t.check(Game.state == Game.State.PLAYING and not Caught.held() and Game.catches == 1, "taken up again, it no longer has you")
	var pack := pack_lying()
	t.check(not t.g.is_inside(p.global_position) and p.inventory == [&"keys"] and pack != null and pack.pack_items == [&"rope"], "but you are outside without your pack", str(p.inventory))
	t.check(c.keeps == [&"coffee"] and count(&"coffee") == tins and int(c.wants.took.get(&"coffee", 0)) == had and absf(c.wants.hunger - hunger) < 0.05, "it still has what you gave it, and remembers it", "%s, %d of %d there, %d had and %d before, hunger %.2f and %.2f before" % [c.keeps, count(&"coffee"), tins, int(c.wants.took.get(&"coffee", 0)), had, c.wants.hunger, hunger])
	# And again, while it drags you.
	t.main.overlays.close_pause()
	await start()
	mood(0.0, 0.0, 0.0)
	await grab(HALL, [&"keys", &"rope"])
	c.wants.took = {&"rope": 9}
	c.left = 1.0
	await watch(func() -> bool: return c.step == Caught.Step.DRAG and c.time > 1.0, 12.0)
	saves.saver.notification(Node.NOTIFICATION_APPLICATION_PAUSED)
	await saves._start()
	_know()
	saves._continue()
	var packs := 0
	for thing in b.find_children("*", "Pickup", true, false):
		packs += int((thing as Pickup).is_pack)
	t.check(not t.g.is_inside(p.global_position) and p.inventory == [&"keys"] and not p.has_pack and packs == 1, "nor is closing it on the way to the door", "%d packs" % packs)
	t.main.overlays.close_pause()


# ------------------------------------------------------------ thumbs

func _by_touch() -> void:
	print("\n== caught: with two thumbs")
	await start()
	mood(0.0, 0.0, 0.0)
	c.wants.took = {&"rope": 9, &"battery": 9}
	var hud: Hud = t.main.hud
	hud.modal = false
	Game.touch_ui = true
	await t.frames(2)
	await grab(HALL, [&"rope", &"battery"])
	await watch(holding, 4.0)
	var glow: Vector2 = hud._buttons[&"light"].center
	t._finger(1, glow, true)
	await t.frames(3)
	t._finger(1, glow, false)
	await t.frames(2)
	t.check(not p.flashlight_on, "the torch button is the torch button")
	t.check(hud._button_visible(&"throw"), "the hand that throws is there, for there is something to hold out")
	var throw: Vector2 = hud._buttons[&"throw"].center
	t._finger(1, throw, true)
	await t.frames(3)
	t._finger(1, throw, false)
	await t.frames(2)
	t.check(c._hand == &"rope", "and it holds something out", String(c._hand))
	var eyes := hud.size * Vector2(0.7, 0.35)
	var yaw := p.rotation.y
	t._finger(2, eyes, true)
	for i in 8:
		t._slide(2, eyes + Vector2(20.0 * (i + 1), 0.0), Vector2(20.0, 0.0) * hud._s)
		await t.frames(1)
	t.check(angle_difference(yaw, p.rotation.y) < -0.3, "the other thumb looks round", "%.2f" % angle_difference(yaw, p.rotation.y))
	for i in 60:
		t._slide(2, eyes, Vector2(40.0, 0.0) * hud._s)
	await t.frames(3)
	t.check(absf(c._glance.x) <= Caught.GLANCE.x + 0.001, "but not over your own shoulder", "%.2f" % c._glance.x)
	t._finger(2, eyes, false)

	# Paused, it holds still too.
	var overlays: Overlays = t.main.overlays
	overlays.open_pause()
	var time := c.time
	await t.frames(30)
	t.check(overlays._pause.visible and c.time == time and Caught.held(), "it can be paused, and nothing goes on behind it")
	overlays.close_pause()
	await t.frames(3)

	# Pulling at it, and it lets go: the thumb is on the stick already.
	var stick := hud._stick_home
	t._finger(3, stick, true)
	await t.frames(1)
	t._slide(3, stick + Vector2(0.0, 80.0) * hud._s, Vector2(0.0, 80.0) * hud._s)
	await t.frames(2)
	t.check(c._struggle() > 0.9, "a thumb on the stick pulls against it", "%.2f" % c._struggle())
	c._let_go(&"noise")
	await t.frames(6)
	t.check(p.move_input.y < -0.5 and p.velocity.length() > 0.5, "let go, you are off without lifting it", "%.2f, %.1f m/s" % [p.move_input.y, p.velocity.length()])
	t._finger(3, stick, false)
	await t.frames(2)
	Game.touch_ui = false


# ------------------------------------------------------------ the switch

func _switched_off() -> void:
	print("\n== caught: the switch off")
	await start(false)
	t.check(c == null and not Caught.held() and not Caught.spares(), "nobody is there")
	p.has_pack = true
	p.inventory.assign([&"rope"])
	p.place(HALL, 0.0)
	h.global_position = HALL + Vector3(0.6, 0.0, 0.0)
	h._set_state(Hunter.State.SEARCH)
	h._search_left = 9.0
	h._search_pause = 9.0
	h.set_physics_process(true)
	await t.sim(1.2)
	t.check(Game.state == Game.State.CAUGHT and (t.main.overlays as Overlays)._fade.color.a > 0.99, "it is what it always was: black")
	await t.sim(3.0)
	t.check(Game.state == Game.State.PLAYING and not t.g.is_inside(p.global_position) and not p.has_pack, "and then the street")
	await start()
