class_name FreePlayer
extends Player
## The player with two hands that close on anything loose (carry.gd).
##
## No new button: a finger resting on a thing takes hold of it, a tap puts it down where you point, and
## the throw button throws whatever is in the hands. Resting the thumb on that button takes the next
## thing out of the pack instead, to be stood somewhere.

const REACH_FOR := INTERACT_MASK | Loose.BIG | Loose.SMALL       # anything loose as well
const HOLD_TIME := 0.32                   # s a finger rests on a thing before the hands close on it

var hands := Carry.new(self)              # what is being carried or dragged

var _mark := Node3D.new()                 # stands where one of the small things (still.gd) is looked at
var _on_still: Still                      # and which one that is
var _on_shape := 0
var _mouse_down := 0.0
var _throwing: StringName = &""           # out of the pack and in the hand, about to be let go
var _throw_left := 0.0


func _ready() -> void:
	super()
	_mark.top_level = true
	add_child(_mark)


func pitch() -> float:
	return _pitch


func hand() -> FreeHand:
	return _held as FreeHand


func place(pos: Vector3, yaw: float) -> void:
	hands.drop()
	super(pos, yaw)


func speed_for(mag: float) -> float:
	return hands.slow(super(mag))


func _physics_process(delta: float) -> void:
	super(delta)
	hands.tick(delta)
	if _throwing != &"":
		_throw_left -= delta
		if _throw_left <= 0.0:
			_let_fly()


func _process(delta: float) -> void:
	super(delta)
	if _mouse_tap and Game.ui_now() - _mouse_down > HOLD_TIME:
		_mouse_tap = false
		hold(_screen_center())


func _carry(delta: float) -> void:
	hand().aside = hands.aside
	hands.show(hand())
	super(delta)


# ------------------------------------------------------------ pointing at things

func _ray(screen_pos: Vector2) -> Dictionary:
	var from := cam.project_ray_origin(screen_pos)
	var to := from + cam.project_ray_normal(screen_pos) * REACH
	var q := PhysicsRayQueryParameters3D.create(from, to, REACH_FOR)
	q.exclude = [get_rid()] if hands.held == null else [get_rid(), hands.held.get_rid()]
	var space := get_world_3d().direct_space_state
	var hit := space.intersect_ray(q)
	# Ledges that only hold small things up are not there for the eye.
	for i in 4:
		if hit.is_empty() or not hit.collider is StaticBody3D or (hit.collider as StaticBody3D).collision_layer != Loose.SMALL:
			break
		var past: Array[RID] = q.exclude
		past.append(hit.rid)
		q.exclude = past
		hit = space.intersect_ray(q)
	return hit


func pick(screen_pos: Vector2, fuzz: float = 0.0) -> Dictionary:
	var offsets: Array[Vector2] = [Vector2.ZERO]
	if fuzz > 0.0:
		for i in 6:
			offsets.append(Vector2.from_angle(i * TAU / 6.0) * fuzz)
	for off in offsets:
		var hit := _ray(screen_pos + off)
		if hit.is_empty():
			continue
		var node := hit.collider as Node3D
		if node is Draggable or node is Pickup or node is Loose or node is Still:
			return {"node": node, "point": hit.position, "shape": hit.shape}
	return {}


func _update_focus() -> void:
	_on_still = null
	if input_locked:
		focus = null
		return
	var hit := pick(_screen_center(), 26.0)
	if hit.is_empty() or (hands.held != null and not hit.node is Draggable):
		focus = null
		return
	focus = hit.node
	focus_point = hit.point
	if focus is Still:
		_on_still = focus
		_on_shape = hit.shape
		_mark.global_position = focus_point + Vector3.DOWN * 0.07
		focus = _mark


## True when what is looked at can be moved but does not belong in a pack.
func focus_is_plain() -> bool:
	return is_instance_valid(focus) and (focus == _mark or (focus is Loose and (focus as Loose).item_id == &""))


# ------------------------------------------------------------ taking hold

## A finger that rests on a thing takes hold of it, whatever it is: &"carry" when
## it is up in the hands, &"haul" when it only moves while the finger stays.
func hold(screen_pos: Vector2) -> StringName:
	if input_locked or grabbed != null or hands.busy():
		return &""
	var hit := pick(screen_pos, 30.0)
	var node: Node3D = hit.get("node")
	if node == null or node is Draggable:
		return &""
	if node is Still:
		node = (node as Still).take(hit.shape)
	return _grip(node)


func _grip(node: Node3D) -> StringName:
	var how := hands.take(node)
	if how != &"":
		focus = null
		Game.vibrate(14, 0.35)
	return how


## With something in the hands a tap puts it down there. A small thing off a shelf becomes a thing of
## its own first; everything else is as it always was.
func tap(screen_pos: Vector2) -> void:
	if input_locked:
		return
	if hands.held != null:
		hands.put_down(screen_pos)
		return
	var hit := pick(screen_pos, 30.0)
	var still := hit.get("node") as Still
	var shape: int = hit.get("shape", 0)
	if hit.is_empty() and focus == _mark and is_instance_valid(_on_still):
		still = _on_still
		shape = _on_shape
	if still == null:
		super(screen_pos)
		return
	var l := still.take(shape)
	if l != null:
		_collect_loose(l)


func _collect(p: Pickup) -> void:
	var had := inventory.size()
	var lay := p.global_transform.translated_local(Vector3.UP * Loose.bounds(p.get_child(0)).y * 0.5)
	super(p)
	if not p.is_pack and inventory.size() > had:
		_stow(p.item_id, lay)


## What is worth keeping goes in the pack; the rest goes in the hands.
func _collect_loose(l: Loose) -> void:
	if l.item_id == &"":
		if _grip(l) == &"haul":
			hands.drop()        # that takes a finger that stays
		return
	if Items.has_tag(l.item_id, &"readable"):
		_read(l.item_id)
		return
	var room := inventory.size() < capacity()
	if room:
		(l as FreeLoose).free_jam()
		Matter.unsettle(l as FreeLoose)
	super(l)
	if room:
		_stow(l.item_id, l.global_transform)


func _read(id: StringName) -> void:
	var d := Items.def(id)
	Sfx.play(&"paper", -6.0, Sfx.rpitch())
	var title: String = d.get("name", "")
	if not Game.notes_read.has(title):
		Game.notes_read.append(title)
	Game.note_opened.emit(title, d.get("text", ""))


# ------------------------------------------------------------ what the hand shows

func reach_for(at: Vector3) -> void:
	_held.reach(cam.to_local(at))


func palm_world() -> Vector3:
	return cam.global_transform * hand().palm


## The hand is seen to take it. `middle` is where the middle of it lay.
func _stow(id: StringName, middle: Transform3D) -> void:
	var copy := _copy(id)
	hand().stow(copy[0], middle, copy[1])


## Something to look at in the hand, round its own middle, and how thick it is.
func _copy(id: StringName) -> Array:
	var vis := Items.build_held(id)
	var size := Loose.bounds(vis)
	vis.position.y -= size.y * 0.5
	var holder := Node3D.new()
	holder.add_child(vis)
	return [holder, minf(size.x, size.z)]


# ------------------------------------------------------------ throwing

func can_throw() -> bool:
	return hands.held != null or super()


## Which thing in the pack comes to hand first: glass, then anything that flies.
func _next_throw() -> int:
	var idx := inventory.find(&"bottle")
	if idx == -1:
		for i in inventory.size():
			if Items.has_tag(inventory[i], &"throwable"):
				return i
	return idx


## Not thrown but taken out of the pack, to be stood somewhere.
func draw_item() -> void:
	var idx := _next_throw()
	if input_locked or hands.busy() or idx == -1:
		return
	var l := Loose.from_item(inventory[idx]) as FreeLoose
	inventory.remove_at(idx)
	Game.building.add_child(l)
	Game.building.loose.append(l)
	l.hear()
	l.global_transform = Transform3D(Basis(Vector3.UP, rotation.y), cam.global_transform * Vector3(-0.2, -0.45, -0.4))
	_grip(l)


func throw_item() -> void:
	if input_locked:
		return
	if hands.held != null:
		if not Carry.needs_both(hands.held):
			_held.fling()
		hands.hurl()
		return
	var idx := _next_throw()
	if idx == -1 or _throwing != &"" or hands.busy():
		return
	# It leaves the fingers when they open, not when the button is pressed.
	_throwing = inventory[idx]
	_throw_left = FreeHand.LET_GO
	var copy := _copy(_throwing)
	hand().fling(copy[0], copy[1])


func _let_fly() -> void:
	var idx := inventory.find(_throwing)
	_throwing = &""
	if idx == -1:
		return
	var id: StringName = inventory[idx]
	inventory.remove_at(idx)
	var t := Thrown.create(id)
	get_parent().add_child(t)
	t.global_position = _out_of_hand()
	t.linear_velocity = -cam.global_basis.z * 9.5 + Vector3.UP * 2.2 + velocity * 0.5
	Sfx.play(&"whoosh", -10.0, Sfx.rpitch())


## Where the fingers are, or short of the wall they would be in.
func _out_of_hand() -> Vector3:
	var from := cam.global_position
	var to := palm_world()
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, 1))
	return to if hit.is_empty() else (hit.position as Vector3) + (from - to).normalized() * 0.09


# ------------------------------------------------------------ desktop input

func _unhandled_input(event: InputEvent) -> void:
	super(event)
	if Game.touch_ui or not Game.playing():
		return
	if event is InputEventMouseButton and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
		if event.pressed:
			_mouse_down = Game.ui_now()
		elif hands.hauled != null:
			hands.drop()
	elif event is InputEventKey and event.pressed and not event.echo and (event as InputEventKey).physical_keycode == KEY_R:
		draw_item()
