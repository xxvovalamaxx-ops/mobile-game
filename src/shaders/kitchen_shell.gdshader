shader_type spatial;
render_mode cull_disabled;
// The kitchen's broken plaster and paint (tools/models/kitchen_shell.py), painted by
// position: scans in true metres, laid at sizes that never line up.
// Vertex colour: r what it is (0 ceiling paint, 1 wall paint, 2 plaster coat, 3 lath,
// 4 the dark behind, 5 board), g torn edge, b a number of its own, a how far it has lifted.

#include "res://src/shaders/baked.gdshaderinc"
#include "res://src/shaders/planar.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D paint_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D paint_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D plaster_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D plaster_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform float room_top = 3.0;
uniform float gain = 1.0;

const float PAINT_MEAN = 0.34;
const float PLASTER_MEAN = 0.25;

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	vec3 n = normalize(FRONT_FACING ? wnrm : -wnrm);
	int kind = int(COLOR.r * 8.0 + 0.5);
	float edge = COLOR.g;
	float own = COLOR.b;
	float lift = COLOR.a;
	vec2 uv;
	vec3 t;
	vec3 b;
	planar_frame(n, wpos, uv, t, b);
	float big = texture(noise_tex, uv * 0.13 + 0.31).r;
	float mid = texture(noise_tex, uv * 0.61 + 0.17).r;
	float fine = texture(noise_tex, uv * 3.7 + 0.53).r;
	float grit = texture(noise_tex, uv * 17.0).r;
	// Water runs down a wall and spreads across a ceiling.
	bool over = abs(n.y) > 0.6;
	float run = over ? mid : texture(noise_tex, uv * vec2(1.25, 0.15) + 0.71).r;
	float high = 1.0 - smoothstep(0.0, 1.6, room_top - wpos.y);
	float low = 1.0 - smoothstep(0.05, 0.9, wpos.y);
	float wet = smoothstep(0.46, 0.72, run * 0.6 + big * 0.4 + (over ? 0.0 : high * 0.08 + low * 0.14));

	vec2 q = uv / 1.35;
	vec3 scan = texture(paint_albedo, q).rgb;
	float pl = dot(texture(plaster_albedo, uv / 0.62).rgb, vec3(0.3, 0.59, 0.11)) / PLASTER_MEAN;
	vec3 m;
	vec3 col;
	float rough;
	float pattern = clamp(dot(scan, vec3(0.3, 0.59, 0.11)) / PAINT_MEAN, 0.35, 1.7);
	if (kind <= 1) {
		vec3 dry = kind == 0 ? mix(vec3(0.33, 0.32, 0.28), vec3(0.23, 0.215, 0.18), mid) : mix(vec3(0.255, 0.248, 0.200), vec3(0.140, 0.142, 0.102), smoothstep(0.3, 0.7, big * 0.6 + mid * 0.4));
		col = dry * mix(1.0, pattern, 0.8) * (0.86 + 0.28 * own);
		col = mix(col, col * vec3(0.62, 0.54, 0.40), wet * 0.75);
		// The tide each soaking left behind it.
		float tide = 1.0 - smoothstep(0.0, 0.05, abs(run * 0.6 + big * 0.4 - 0.535));
		col = mix(col, vec3(0.10, 0.075, 0.045), tide * 0.3 * smoothstep(0.35, 0.65, mid));
		col = mix(col, vec3(0.035, 0.034, 0.024), smoothstep(0.62, 0.78, fine * 0.55 + mid * 0.45) * 0.65);
		// Algae where it stays damp: low down, and along the shores of the holes.
		col = mix(col, vec3(0.062, 0.068, 0.030), smoothstep(0.50, 0.70, mid * 0.42 + fine * 0.30 + low * 0.20 + edge * 0.10 + high * 0.05) * 0.7 * float(!over));
		col = mix(col, vec3(0.38, 0.36, 0.30), lift * 0.28);
		col *= 1.0 - 0.35 * smoothstep(0.25, 0.7, edge) * (1.0 - lift);
		if (edge > 0.93) {
			col = mix(vec3(0.34, 0.32, 0.265), vec3(0.17, 0.14, 0.10), grit);
		}
		m = normal_from_rg(texture(paint_normal, q).rg, 1.2);
		m.xy += (texture(plaster_normal, uv / 0.41).rg * 2.0 - 1.0) * 0.35;
		rough = mix(0.72, 0.5, wet) + 0.15 * (fine - 0.5);
		if (!FRONT_FACING) {
			col = vec3(0.24, 0.205, 0.155) * (0.6 + 0.6 * fine);
			rough = 0.95;
		}
	} else if (kind == 2 || kind == 4) {
		col = mix(vec3(0.205, 0.185, 0.148), vec3(0.108, 0.094, 0.071), smoothstep(0.3, 0.7, mid)) * mix(1.0, pl, 0.9);
		col = mix(col, vec3(0.052, 0.042, 0.029), wet * 0.65);
		col = mix(col, vec3(0.033, 0.040, 0.016), smoothstep(0.55, 0.72, mid * 0.5 + fine * 0.3 + low * 0.28) * 0.75 * float(!over));
		col = mix(col, vec3(0.27, 0.25, 0.205), smoothstep(0.75, 1.0, edge) * 0.45 * (0.5 + grit));
		col *= kind == 4 ? 0.16 : 1.0;
		m = normal_from_rg(texture(plaster_normal, uv / 0.62).rg, 1.8);
		rough = 0.95;
	} else {
		// Sawn wood, its grain along UV's second axis.
		float g1 = texture(noise_tex, vec2(UV.x * 26.0, UV.y * 0.7) + own * 9.0).r;
		float g2 = texture(noise_tex, vec2(UV.x * 90.0, UV.y * 2.1) + own * 5.0).r;
		col = mix(vec3(0.040, 0.029, 0.020), vec3(0.155, 0.122, 0.088), smoothstep(0.3, 0.7, g1 * 0.6 + g2 * 0.4)) * (0.65 + 0.6 * own);
		col = mix(col, vec3(0.03, 0.024, 0.017), wet * 0.5);
		m = vec3((g2 - 0.5) * 0.9, 0.0, 1.0);
		rough = 0.9;
	}
	vec3 bumped = normalize(t * m.x + b * m.y + n * max(m.z, 0.25));
	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);
	ALBEDO = col * gain;
	ROUGHNESS = clamp(rough, 0.08, 1.0);
	SPECULAR = 0.35;
	AO = 1.0 - 0.5 * smoothstep(0.3, 0.7, edge) * (1.0 - lift) * float(edge < 0.93);
	AO_LIGHT_AFFECT = 0.5;
	IRRADIANCE = air_light_at(wpos + n * 0.02, bumped);
}
