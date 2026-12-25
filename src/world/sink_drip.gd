class_name SinkDrip
extends Node3D
## The kitchen tap: one drop at a time swells under the nozzle, lets go, and rings
## the brown water in the bowl. It has been doing this for fifty years.

var fall := 0.27                 # from the nozzle to the water
var water: ShaderMaterial        # told where the last drop landed
var ring_at := Vector2.ZERO      # that spot, in the water mesh's own metres

var _drop: MeshInstance3D
var _wait := 1.0
var _speed := -1.0               # below zero: still hanging
var _age := -1.0


func _ready() -> void:
	_drop = MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 0.0034
	sm.height = 0.0086
	sm.radial_segments = 10
	sm.rings = 6
	_drop.mesh = sm
	_drop.material_override = Mats.get_mat(&"water_drop")
	_drop.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_drop)


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	if _age >= 0.0:
		_age += delta
		if _age > 2.5:
			_age = -1.0
		water.set_shader_parameter(&"ring", Vector4(ring_at.x, ring_at.y, _age, 1.0))
	if _speed < 0.0:
		_wait -= delta
		var swell := clampf(1.0 - _wait / 1.4, 0.0, 1.0)
		_drop.visible = swell > 0.0
		# It hangs by a neck that lengthens until it cannot hold.
		_drop.scale = Vector3(1.0, 1.0 + 0.9 * smoothstep(0.75, 1.0, swell), 1.0) * maxf(swell, 0.05)
		_drop.position.y = -0.0035 * _drop.scale.y
		if _wait <= 0.0:
			_speed = 0.0
		return
	_speed += 9.8 * delta
	_drop.position.y -= _speed * delta
	_drop.scale = Vector3(0.95, 1.0 + _speed * 0.25, 0.95)
	if _drop.position.y <= -fall:
		_drop.visible = false
		_speed = -1.0
		_wait = randf_range(1.6, 3.4)
		_age = 0.0
		Sfx.play_at(&"drip", global_position + Vector3.DOWN * fall, -15.0, Sfx.rpitch(1.15, 0.2), 2.0)
