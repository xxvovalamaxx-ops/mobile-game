shader_type spatial;
render_mode cull_disabled;
// Machine lace, fifty years by a window: tablecloth, throw and curtains
// (tools/models/living_lace.py). The net repeats; along every hem runs the
// scalloped edging. Rotten where the sun and the rain reached it, and the
// curtains move in the draught that Mats.set_wind sends through the building.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D field_tex : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D edge_tex : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(0.86, 0.82, 0.72);
uniform float rot = 0.45;          // how much has fallen out of it
uniform float dust = 0.6;
uniform float through = 0.9;       // daylight showing through the threads
uniform float sway = 0.0;          // metres at the hem; 0 = lies still
uniform float gust = 0.0;

varying vec3 wpos;

void vertex() {
	if (sway > 0.0) {
		float low = clamp(-VERTEX.y / 1.9, 0.0, 1.0);
		vec3 at = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
		float t = TIME * 0.9 + at.x * 1.7 + at.z * 2.3;
		float push = (0.35 + gust * 1.6) * (0.6 + 0.4 * sin(t * 0.37));
		VERTEX.z += low * low * sway * push * (1.0 + 0.6 * sin(t + UV.x * 5.0 - low * 2.6) + 0.25 * sin(t * 2.3 + UV.x * 11.0));
		VERTEX.x += low * low * sway * 0.4 * push * sin(t * 0.8 + low * 2.0);
	}
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	bool edging = UV2.y < 0.15;
	vec2 at = edging ? vec2(UV2.x / 0.30, 1.0 - clamp(UV2.y / 0.15, 0.004, 0.996)) : UV / 0.30;
	// The gradients of the unbroken cloth, or the seam between the two patterns sparkles.
	vec2 gx = dFdx(UV) / 0.30;
	vec2 gy = dFdy(UV) / 0.30;
	vec4 lace = edging ? textureGrad(edge_tex, at, gx, gy) : textureGrad(field_tex, at, gx, gy);
	vec4 n = texture(noise_tex, UV * 0.9 + vec2(0.31, 0.77));
	float fine = texture(noise_tex, UV * 6.0).r;
	float gone = smoothstep(0.60, 0.63, n.r * 0.75 + fine * 0.25 + (rot - 0.5) * 0.2 + 0.05 * smoothstep(0.5, 0.0, UV2.y));
	float far = clamp(length(gx) * 3.5, 0.0, 1.0);        // beyond the net's own size it reads as thin cloth
	ALPHA = lace.a * (1.0 - gone) + far * 0.12 * (1.0 - gone);
	ALPHA_SCISSOR_THRESHOLD = 0.34;
	vec3 col = lace.rgb * tint * mix(0.62, 1.1, n.r);
	float tide = smoothstep(0.44, 0.47, n.r) * smoothstep(0.52, 0.485, n.r);
	col = mix(col, col * vec3(0.62, 0.45, 0.28), tide * 0.7);
	vec3 w = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
	col = mix(col, vec3(0.215, 0.188, 0.148) * (0.7 + fine * 0.6), clamp(w.y, 0.0, 1.0) * dust * (0.5 + n.r));
	ALBEDO = col;
	ROUGHNESS = 0.95;
	SPECULAR = 0.2;
	IRRADIANCE = air_light_at(wpos, w);
	vec4 behind = air_light_at(wpos - w * 0.12, -w);
	EMISSION = col * behind.rgb * behind.a * through;
}
