shader_type spatial;
render_mode blend_add, cull_disabled, shadows_disabled, depth_draw_never, fog_disabled, specular_schlick_ggx;
// Water letting go of the canopy's rail and letters: a bead gathers at the edge, lets go, falls and breaks on the ground.
// It has no light of its own: added to what is behind it, and dark unless the torch or the sky is on it.
// VERTEX: where it gathers. UV: the corner. UV2.x: 1 for the splash. UV2.y: its own chance.

#include "res://src/shaders/street_light.gdshaderinc"

uniform float ground = -0.165;

varying float seen;

void vertex() {
	float chance = UV2.y;
	float drop = VERTEX.y - ground;
	float fall = sqrt(drop * 2.0 / 9.81);
	float beat = mix(1.7, 5.2, fract(chance * 7.31));
	float t = mod(TIME + chance * 61.0, beat);
	vec2 c = UV * 2.0 - 1.0;
	vec3 p = VERTEX;
	vec3 side = normalize(vec3(CAMERA_POSITION_WORLD.z - p.z, 0.0, p.x - CAMERA_POSITION_WORLD.x));
	float wide = max(0.0016, length(CAMERA_POSITION_WORLD - p) * 0.0009);
	float gather = beat - fall - 0.35;            // hanging, then falling, then broken
	if (UV2.x < 0.5) {
		float air = max(t - gather, 0.0);
		float grown = smoothstep(0.0, gather, t);
		p.y -= min(4.905 * air * air, drop);
		float long_ = 0.004 * grown + 0.016 * 9.81 * air;            // what a sixtieth of a second smears it into
		p += side * c.x * wide * (0.5 + 0.5 * grown) + vec3(0.0, c.y * (0.003 + long_ * 0.5), 0.0);
		seen = grown * step(t, gather + fall) * (air > 0.0 ? 0.55 : 0.9);
	} else {
		float age = (t - gather - fall) / 0.35;
		p.y = ground + 0.004;
		p += side * c.x * (0.006 + age * 0.040) + vec3(0.0, (c.y * 0.5 + 0.5) * (0.006 + 0.045 * age), 0.0);
		seen = step(0.0, age) * (1.0 - age) * 0.6;
	}
	seen *= 1.0 - as_day;
	NORMAL = normalize((vec4(0.0, 0.3, 1.0, 0.0) * MODEL_MATRIX).xyz);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(p, 1.0)).xyz;
}

void fragment() {
	vec2 q = UV * 2.0 - 1.0;
	ALBEDO = vec3(0.78, 0.84, 0.86);
	ALPHA = seen * (1.0 - q.x * q.x) * (1.0 - q.y * q.y);
	ROUGHNESS = 0.2;
	IRRADIANCE = vec4(street_sky(vec3(0.0, 1.0, 0.0)), 1.0);
}
