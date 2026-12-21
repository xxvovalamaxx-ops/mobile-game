shader_type spatial;
render_mode cull_disabled;
// One quad per leaf, drawn through a MultiMesh. The instance colour is the tint.

uniform float roughness = 0.6;
varying vec3 tint;

void vertex() {
	tint = COLOR.rgb;
}

void fragment() {
	vec2 p = UV - vec2(0.5);
	float w = 0.44 * pow(sin(clamp(UV.y, 0.0, 1.0) * 3.14159), 0.7);
	if (abs(p.x) > w) {
		discard;
	}
	ALBEDO = tint * (0.7 + 0.5 * smoothstep(0.0, 0.25, abs(p.x)));
	ROUGHNESS = roughness;
	SPECULAR = 0.35;
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
}
