shader_type spatial;
render_mode cull_disabled;
// Concrete, iron and zinc on the street side (tools/models/front_stone.py): canopy, steps, sills, reveals, pipes.
// Vertex colour: r green on it, g water run over it, b freshly broken, a sky it sees. UV2: how much lime wash
// is left, a tone of its own.

#include "res://src/shaders/street_light.gdshaderinc"
#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/rain.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D base_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D base_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D raw_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D raw_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D moss_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform vec3 base_mean = vec3(0.13, 0.12, 0.10);
uniform vec3 raw_mean = vec3(0.060, 0.050, 0.042);
uniform vec3 base_tone = vec3(0.170, 0.162, 0.128);
uniform vec3 raw_tone = vec3(0.26, 0.225, 0.165);
uniform vec3 wash_tone = vec3(0.32, 0.312, 0.255);
uniform float base_size = 1.4;
uniform float raw_size = 0.6;
uniform float bump = 1.0;
uniform float smoothness = 0.0;       // zinc is smoother than stone

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	vec3 n = normalize(wnrm) * (FRONT_FACING ? 1.0 : -1.0);
	vec2 p;
	vec3 t;
	vec3 b;
	planar_frame(n, wpos + UV2.y * 3.7, p, t, b);
	vec3 noise = vec3(texture(noise_tex, p * 0.11 + 0.3).r, texture(noise_tex, p * 0.47 + 0.1).r, texture(noise_tex, p * 2.1).r);
	float thread = texture(noise_tex, vec2((abs(n.x) > abs(n.z) ? wpos.z : wpos.x) * 3.1, wpos.y * 0.16)).r;
	vec3 scan = texture(base_albedo, p / base_size).rgb / base_mean;
	vec3 m = normal_from_rg(texture(base_normal, p / base_size).rg, 1.1 * bump);
	vec3 col = base_tone * mix(vec3(1.0), mix(vec3(dot(scan, vec3(0.333))), scan, 0.35), 0.85) * (0.62 + 0.76 * noise.y) * (0.88 + 0.24 * UV2.y);
	// Lime wash, gone in scales.
	float left = smoothstep(-0.03, 0.03, UV2.x - (0.25 * noise.x + 0.45 * noise.y + 0.35 * noise.z) - 0.35 * COLOR.b);
	col = mix(col, wash_tone * (0.7 + 0.5 * noise.y) * mix(1.0, dot(scan, vec3(0.333)), 0.35), left);
	float broken = smoothstep(0.35, 0.65, COLOR.b + (noise.z - 0.5) * 0.7);
	vec3 inner = texture(raw_albedo, p / raw_size).rgb / raw_mean;
	col = mix(col, raw_tone * mix(vec3(1.0), inner, 0.8), broken);
	m.xy += (texture(raw_normal, p / raw_size).rg * 2.0 - 1.0) * (0.25 + broken) * bump;
	// Water: dark threads down the sides, a dark film on top.
	float run = COLOR.g * mix(smoothstep(0.30, 0.66, thread * 0.7 + noise.y * 0.3), 0.75, smoothstep(0.5, 0.8, abs(n.y)));
	col *= mix(vec3(1.0), vec3(0.34, 0.35, 0.29), clamp(run, 0.0, 1.0));
	float tuft = dot(texture(moss_albedo, p / 0.34).rgb, vec3(2.4));
	float film = COLOR.r * smoothstep(0.25, 0.7, noise.y * 0.6 + noise.z * 0.3 + COLOR.r * 0.35);
	col = mix(col, col * vec3(0.42, 0.47, 0.2) + vec3(0.010, 0.013, 0.003), clamp(film * 1.2, 0.0, 0.9));
	float moss = smoothstep(0.55, 0.85, COLOR.r * 0.8 + (noise.z - 0.5) * 0.8 + (tuft - 1.0) * 0.12);
	col = mix(col, mix(vec3(0.020, 0.024, 0.008), vec3(0.075, 0.080, 0.024), smoothstep(0.5, 1.6, tuft)), moss);

	vec3 bumped = normalize(t * m.x + b * m.y + n * m.z);
	// Soaked through. On top stands a thin skin of water, deepest where the stone is worn hollow.
	float rain = rain_reaches(wpos);
	float flat_top = smoothstep(0.72, 0.94, n.y);
	float hollow = smoothstep(0.38, 0.56, noise.y * 0.65 + noise.x * 0.35 + 0.06 * COLOR.g);
	float skin = flat_top * rain * hollow * (1.0 - moss);
	col = soaked(col, rain * mix(0.55 + 0.45 * thread, 1.0, flat_top) * (1.0 - 0.5 * moss));
	bumped = normalize(mix(bumped, n, skin * 0.92));
	if (skin > 0.05) {
		vec2 rings = rain_rings(wpos.xz, TIME) * rain * smoothstep(9.0, 4.0, length(VERTEX));
		bumped = normalize(bumped + vec3(rings.x, 0.0, rings.y) * 0.09 * skin);
	}
	float gloss = clamp(max(COLOR.g * 0.8, rain * (0.35 + 0.4 * flat_top)) + smoothness, 0.0, 1.0) * (1.0 - moss) * (1.0 - 0.6 * broken);
	vec3 look = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);
	ALBEDO = col;
	ROUGHNESS = mix(mix(0.92, mix(0.42, 0.5, as_day), gloss), 0.08, skin);
	SPECULAR = mix(0.35, 0.5, skin);
	AO = COLOR.a;
	AO_LIGHT_AFFECT = real_sky > 0.5 ? 0.15 : 0.7;      // real shadows shade the real beam
	IRRADIANCE = vec4(street_light(n, bumped, 1.0), 1.0);
	EMISSION = street_gleam(look, bumped, 0.35 * gloss, COLOR.a) + col * street_bounce(n, COLOR.a);
}
