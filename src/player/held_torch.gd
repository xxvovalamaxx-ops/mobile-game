class_name HeldTorch
extends Node3D
## The black torch and the bare hand round it (tools/models/build_hand_torch.py).
## The origin is the middle of the lens and the beam leaves along -Z.
##
## Nothing here casts a shadow: the lamp sits in the lens, and a hand-shaped
## hole in the beam would give it away.

const MODEL := preload("res://assets/models/own/hand_torch/hand_torch.glb")
const LAYER := 1 << 11          # only what is held: `_fill` lights this and nothing else
const WARM := Color(1.0, 0.95, 0.85)

var lit := false:
	set(on):
		lit = on
		lens.emission_enabled = on
		glare.visible = on
		_fill.visible = on
var lens := StandardMaterial3D.new()
var glare := MeshInstance3D.new()

var _fill := OmniLight3D.new()


## `flare` is the first stretch of the beam, drawn thicker so you see where it starts.
func build(flare: Mesh) -> void:
	var held := MODEL.instantiate() as Node3D
	add_child(held)
	lens.albedo_color = Color(0.5, 0.52, 0.5)
	lens.roughness = 0.15
	lens.emission = WARM
	lens.emission_energy_multiplier = 6.0
	for mi: MeshInstance3D in held.find_children("*", "MeshInstance3D", true, false):
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.layers = Building.MOVING_LAYER | LAYER
		for i in mi.mesh.get_surface_count():
			var from := mi.mesh.surface_get_material(i) as BaseMaterial3D
			mi.set_surface_override_material(i, lens if String(mi.name).begins_with("Lens") else Mats.model(from, Color.WHITE))
	_add_glare(flare)
	# What the lit room gives back to the hand. The real bounce lamp sits out at
	# the wall, too far to pick knuckles and knurling out of the dark.
	_fill.position = Vector3(-0.22, 0.3, -0.25)
	_fill.omni_range = 1.2
	_fill.omni_attenuation = 1.0
	_fill.light_energy = 0.26
	_fill.light_color = Color(1.0, 0.95, 0.86)
	_fill.light_cull_mask = LAYER
	_fill.shadow_enabled = false
	add_child(_fill)
	lit = false


## The lens itself faces away from the player, so its glow is shown by the damp
## air in front of it: a soft disc that peeks out round the rim, and the flare.
func _add_glare(flare: Mesh) -> void:
	var fade := Gradient.new()
	fade.colors = PackedColorArray([WARM, Color(0.30, 0.28, 0.24), Color(0.05, 0.047, 0.04), Color.BLACK])
	fade.offsets = PackedFloat32Array([0.0, 0.34, 0.62, 1.0])
	var disc := GradientTexture2D.new()
	disc.gradient = fade
	disc.fill = GradientTexture2D.FILL_RADIAL
	disc.fill_from = Vector2(0.5, 0.5)
	disc.fill_to = Vector2(1.0, 0.5)
	disc.width = 64
	disc.height = 64
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_texture = disc
	mat.albedo_color = Color(0.55, 0.55, 0.55)
	var quad := QuadMesh.new()
	quad.size = Vector2(0.17, 0.17)
	glare.mesh = quad
	glare.material_override = mat
	glare.position.z = -0.012
	glare.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(glare)
	var cone := MeshInstance3D.new()
	cone.mesh = flare
	var thick := Mats.get_mat(&"beam").duplicate() as ShaderMaterial
	thick.set_shader_parameter(&"strength", 0.32)
	cone.material_override = thick
	cone.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	glare.add_child(cone)
