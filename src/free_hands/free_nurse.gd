class_name FreeNurse
extends Nurse
## The nurse, when things can be put in her way. Word for word what free_hunter.gd adds to the child: a class has one parent.

var brawn := Brawn.new(self)


func _physics_process(delta: float) -> void:
	if not brawn.reeling(delta):
		super(delta)


func _notice(pos: Vector3, where: Vector3, level: float, thr: float) -> void:
	brawn.heard(level, thr)
	super(pos, where, level, thr)


func _set_state(s: int) -> void:
	brawn.let_go()
	super(s)


func _go(pos: Vector3) -> void:
	super(pos)
	brawn.stop_short()


func _move(delta: float, speed: float) -> bool:
	speed = brawn.wade(delta, speed)
	if speed <= 0.0:
		_stand(delta)
		return false
	return super(delta, speed)


func _work_door(delta: float) -> void:
	if _door is FreeDoor:
		brawn.work_door(delta)
	else:
		super(delta)      # a door nobody told about the extra: as it always was


func _footsteps(step: float, speed: float) -> void:
	var was := _step_dist
	super(step, speed)
	if _step_dist < was:
		brawn.crunch(speed)


func _check_touch() -> void:
	if not brawn.walled_off():
		super()
