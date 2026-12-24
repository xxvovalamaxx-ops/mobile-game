class_name FreeThrown
extends Thrown
## An item in flight that can hit the hunter, a laid table, or something soft.


func _ready() -> void:
	super()
	collision_mask |= FreeLoose.HUNTER


func _on_hit(body: Node) -> void:
	if _done:
		return
	if body is Hunter:
		Brawn.struck(body as Hunter, _prev_velocity, mass)
	elif body is Still:
		(body as Still).knock.call_deferred(global_position, _prev_velocity, true)
	var soft := Matter.softness(body, global_position)
	if soft <= 0.0:
		super(body)
		return
	var speed := _prev_velocity.length() * (1.0 - soft * 0.75)
	if Items.has_tag(item_id, &"fragile") and speed > SMASH_SPEED:
		super(body)
		return
	_done = true
	if speed > 1.0:
		var k := clampf(speed / 8.0, 0.2, 1.0)
		var of: StringName = Items.def(item_id).get("material", &"wood")
		Sfx.play_at(Loose.HIT_CLIP.get(of, &"clunk") if soft < 0.6 else &"rustle", global_position, lerpf(-14.0, 0.0, k) - soft * 10.0, Sfx.rpitch(1.0, 0.15), 4.0)
		NoiseBus.emit_noise(global_position, float(Items.IMPACT_LOUDNESS.get(of, 30.0)) * k * (1.0 - soft * 0.9), &"impact", self, true)
	_land.call_deferred()
