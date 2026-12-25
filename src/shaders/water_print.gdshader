shader_type spatial;
render_mode blend_mix, depth_draw_never, shadows_disabled;
// A wet footprint drying on the floor. No texture: the sole is drawn from a few
// ellipses. Instance data: x = how wet it still is, y = 0 a boot, 1 a long bare
// foot, z = chance, w = -1 left, 1 right. UV.y = 0 at the toes.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;

varying flat vec4 data;
varying vec3 wpos;

float oval(vec2 p, vec2 at, vec2 size) {
	return 1.0 - length((p - at) / size);
}

void vertex() {
	data = INSTANCE_CUSTOM;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	// -1..1 both ways, toes at +y, big toe towards the middle of the body.
	vec2 p = vec2((UV.x - 0.5) * -2.0 * data.w, (0.5 - UV.y) * 2.0);
	float sole;
	if (data.y < 0.5) {
		sole = max(oval(p, vec2(0.02, 0.36), vec2(0.86, 0.66)), oval(p, vec2(-0.03, -0.64), vec2(0.68, 0.38)));
		sole = max(sole, oval(p, vec2(-0.06, -0.2), vec2(0.56, 0.6)) * 0.8);
		// What is left of the tread.
		sole -= 0.3 * smoothstep(0.55, 0.8, abs(fract(p.y * 5.5) - 0.5) * 2.0) * step(0.1, abs(p.y + 0.27));
	} else {
		sole = max(oval(p, vec2(0.0, 0.2), vec2(0.56, 0.34)), oval(p, vec2(-0.05, -0.74), vec2(0.36, 0.25)));
		sole = max(sole, oval(p, vec2(-0.24, -0.3), vec2(0.24, 0.62)));
		// Five toes, too long and spread too wide.
		float toe = clamp(floor((p.x + 0.8) / 0.32), 0.0, 4.0);
		float splay = (toe - 2.0) * 0.32;
		sole = max(sole, oval(p, vec2(splay, 0.7 - 0.05 * toe * toe * 0.35 + 0.08 * toe), vec2(0.13, 0.24)));
	}
	float patchy = texture(noise_tex, wpos.xz * 2.3 + data.z).r;
	// It dries from the rim and the high spots inwards.
	float dry = 1.0 - data.x;
	float wet = smoothstep(0.0, 0.16, sole - dry * 0.5 - (patchy - 0.42) * (0.35 + dry));
	ALBEDO = vec3(0.012, 0.013, 0.01);
	ALPHA = wet * mix(0.3, 0.86, data.x);
	ROUGHNESS = 0.22;
	SPECULAR = 0.6;
	IRRADIANCE = air_light_at(wpos, vec3(0.0, 1.0, 0.0));
}
