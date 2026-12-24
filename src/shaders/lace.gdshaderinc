// Shared by lace.gdshader (laid on a table, cut out) and lace_sheer.gdshader (curtains, seen through).

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D field_tex : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D edge_tex : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(0.445, 0.425, 0.385);
uniform float rot = 0.45;          // how much has fallen out of it
uniform float dust = 0.6;
uniform float through = 0.9;       // daylight showing through the threads
uniform float sway = 0.0;          // metres at the hem; 0 = lies still
uniform float gust = 0.0;

varying vec3 wpos;
varying flat float own;

void vertex() {
	UV.y = 1.0 - UV.y;          // metres, and the exporter counts them from 1 downwards
	UV2.y = 1.0 - UV2.y;
	own = fract(dot(MODEL_MATRIX[3].xyz, vec3(3.17, 0.0, 5.71)));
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
#ifdef SHEER
	// Sun rots a curtain along its threads: rents that open towards the hem, never the same two.
	float slit = texture(noise_tex, vec2(UV.x * 2.3, UV.y * 0.20) + own * 7.0).r * 0.66 + texture(noise_tex, UV * vec2(8.0, 1.5) + own * 3.0).r * 0.34;
	float fall = clamp(1.0 - UV2.y / 1.9, 0.0, 1.0);
	gone = smoothstep(0.0, 0.025, slit + (rot - 0.5) * 0.16 + 0.13 * fall * fall - 0.665);
#endif
	float far = clamp(max(length(gx), length(gy)) * 3.5, 0.0, 1.0);        // beyond the net's own size it reads as thin cloth
#ifdef SHEER
	// Each thread is thinner than a pixel from two metres off, so it is seen as a haze; and where a
	// fold turns its side to you there is more of it to look through.
	float side = clamp(abs(dot(normalize(NORMAL), normalize(VIEW))), 0.10, 1.0);
	ALPHA = (1.0 - pow(1.0 - clamp(lace.a * 0.62 + 0.15 + far * 0.06, 0.0, 0.97), 0.55 + 0.45 / side)) * (1.0 - gone);
#else
	ALPHA = (lace.a + far * 0.36) * (1.0 - gone);
	ALPHA_SCISSOR_THRESHOLD = 0.34;
#endif
	vec3 col = lace.rgb * tint * mix(0.62, 1.1, n.r);
#ifdef SHEER
	col *= 1.35;
#endif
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
