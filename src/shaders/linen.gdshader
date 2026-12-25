shader_type spatial;
render_mode cull_disabled;
// The long curtains by the balcony (tools/models/living_lace.py, drape_*): grey linen, sun-rotten along its
// folds, brown where the rain blew in, mould climbing from the hem. The sun behind it makes it glow a little.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D weave_tex : repeat_enable, filter_linear_mipmap;       // rg lean, b height
uniform vec3 tint : source_color = vec3(0.50, 0.475, 0.42);
uniform float gust = 0.0;

varying vec3 wpos;
varying flat float own;

void vertex() {
	UV.y = 1.0 - UV.y;          // metres, and the exporter counts them from 1 downwards
	UV2.y = 1.0 - UV2.y;
	own = fract(dot(MODEL_MATRIX[3].xyz, vec3(3.17, 0.0, 5.71)));
	float low = clamp(-VERTEX.y / 2.4, 0.0, 1.0);
	float t = TIME * 0.7 + own * 9.0;
	VERTEX.z += low * low * 0.030 * (0.25 + gust * 1.8) * (0.7 + sin(t + UV.x * 4.0 - low * 2.2) * 0.6);
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec4 n = texture(noise_tex, UV * 0.55 + own);
	float fine = texture(noise_tex, UV * 5.0 + own).r;
	float streak = texture(noise_tex, vec2(UV.x * 4.0, UV.y * 0.18) + own * 3.0).r;
	vec3 weave = texture(weave_tex, UV * 9.0).rgb - 0.5;
	// Rents along the threads, wider towards the hem; and the hem itself in rags.
	float fall = clamp(1.0 - UV2.y / 2.4, 0.0, 1.0);
	float slit = texture(noise_tex, vec2(UV.x * 3.1, UV.y * 0.22) + own * 7.0).r * 0.7 + texture(noise_tex, UV * vec2(9.0, 1.3) + own).r * 0.3;
	float hem = 0.030 * texture(noise_tex, vec2(UV.x * 7.0, own)).r + 0.045 * smoothstep(0.55, 0.75, texture(noise_tex, vec2(UV.x * 1.7, own + 0.3)).r);
	ALPHA = 1.0 - max(smoothstep(0.0, 0.012, slit + 0.10 * fall * fall - 0.70), step(UV2.y, hem));
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	vec3 col = tint * (0.62 + 0.35 * n.r + 0.18 * (fine - 0.5)) * (1.0 + weave.b * 0.9);
	col *= mix(vec3(1.0), vec3(0.74, 0.62, 0.46), smoothstep(0.46, 0.66, streak) * 0.75);
	float tide = smoothstep(0.47, 0.50, n.r) * smoothstep(0.55, 0.515, n.r);
	col *= mix(vec3(1.0), vec3(0.66, 0.54, 0.40), tide * 0.35);
	float mould = smoothstep(0.62, 0.72, fine * 0.55 + texture(noise_tex, UV * 23.0).r * 0.45 + 0.20 * smoothstep(0.7, 0.0, UV2.y));
	col = mix(col, vec3(0.040, 0.041, 0.032), mould * 0.7);
	col *= 1.0 - 0.45 * smoothstep(0.35, 0.0, UV2.y);
	vec2 rg = weave.rg * 0.7;
	NORMAL = normalize(TANGENT * rg.x + BINORMAL * rg.y + NORMAL);
	ALBEDO = col;
	ROUGHNESS = 0.97;
	SPECULAR = 0.15;
	vec3 w = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
	IRRADIANCE = air_light_at(wpos, w);
	vec4 behind = air_light_at(wpos - w * 0.15, -w);
	EMISSION = col * behind.rgb * behind.a * 0.22;
}

void light() {
	float front = max(dot(NORMAL, LIGHT), 0.0);
	float back = max(-dot(NORMAL, LIGHT), 0.0) * 0.24;
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * (front + back) / PI;
}
