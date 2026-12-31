shader_type spatial;
render_mode cull_disabled;
// Upholstery (tools/models/exam_furniture.py): oxblood hide gone hard, the stuffing
// that shows where it has split, the canvas under it, the board it is nailed to.
// Vertex colour: r how open the spot is, g how worn, b dust, a which of these it is
// (0 hide, 0.25 stuffing, 0.5 canvas, 0.75 board, 1 crumbs of plaster). UV in metres.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D craze_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D craze_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform vec3 hide = vec3(0.043, 0.0235, 0.0155);

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	int kind = int(COLOR.a * 4.0 + 0.5);
	vec3 face = NORMAL;      // the engine has already turned it on a back face
	vec3 up_n = (INV_VIEW_MATRIX * vec4(face, 0.0)).xyz;
	vec2 dx = dFdx(UV);
	vec2 dy = dFdy(UV);
	float near = clamp(1.4 - (length(dx) + length(dy)) / 0.0022, 0.0, 1.0);
	float n1 = texture(noise_tex, UV * 1.9 + 0.13).r;
	float n2 = texture(noise_tex, UV * 11.0).r;
	float n3 = texture(noise_tex, UV * 57.0 + 0.3).r;
	vec3 col;
	vec2 m = vec2(0.0);
	float rough = 0.95;
	float spec = 0.25;
	if (kind == 0) {
		vec2 cuv = UV / 0.14;                 // the paint map again, small: this is how old hide cracks
		vec3 cz = texture(craze_tex, cuv).rgb;
		vec2 grain = texture(craze_normal, UV / 0.052).rg * 2.0 - 1.0;
		vec2 crack = texture(craze_normal, cuv).rg * 2.0 - 1.0;
		col = hide * mix(0.7, 1.35, n1) * (0.85 + 0.3 * cz.b);
		// The finish has rubbed off where people lay and where the hide bends; raw suede shows.
		float gone = COLOR.g * 0.98 - 0.09;
		float order = cz.g * 0.6 + smoothstep(0.28, 0.72, n2) * 0.4;
		float soft = 0.02 + (length(dx) + length(dy)) * 9.0;
		float bare = 1.0 - smoothstep(gone - soft, gone + soft, order);
		vec3 suede = mix(vec3(0.066, 0.041, 0.025), vec3(0.125, 0.086, 0.053), n3 * 0.6 + n2 * 0.4);
		col = mix(col, suede, bare * 0.92);
		float line = cz.r * near * smoothstep(0.0, 0.35, COLOR.g + n1 - 0.35);
		col = mix(col, mix(vec3(0.02, 0.011, 0.007), suede * 0.9, 0.35), line * 0.8);
		// Bloom of mildew, in rings.
		float mould = smoothstep(0.55, 0.7, n1 * 0.55 + n2 * 0.45) * (1.0 - 0.5 * bare);
		col = mix(col, vec3(0.13, 0.13, 0.1), mould * smoothstep(0.35, 0.7, n3) * 0.55);
		m = grain * 0.42 * near + crack * (0.35 + 0.75 * line);
		rough = mix(0.42 + 0.2 * n2, 0.93, max(bare, mould * 0.8));
		spec = mix(0.42, 0.2, bare);
	} else if (kind == 1) {
		// Horsehair and flock, felted into lumps: short hairs lying every way, not a weave.
		vec2 bent = UV + (vec2(n1, n2) - 0.5) * 0.05;
		float f1 = texture(noise_tex, vec2(bent.x * 71.0 + bent.y * 40.0, bent.y * 17.0 - bent.x * 9.0)).r;
		float f2 = texture(noise_tex, vec2(bent.x * 15.0 - bent.y * 12.0, bent.y * 83.0 + bent.x * 31.0)).r;
		float f3 = texture(noise_tex, UV * 160.0).r;
		float fibre = max(f1, f2) * 0.75 + f3 * 0.25;
		col = mix(vec3(0.074, 0.052, 0.030), vec3(0.150, 0.108, 0.064), smoothstep(0.36, 0.78, fibre));
		col *= mix(0.5, 1.15, smoothstep(0.3, 0.7, n2)) * mix(0.55, 1.1, smoothstep(0.35, 0.6, n1));
		m = vec2(f1 - 0.5, f2 - 0.5) * 0.9 * near;
	} else if (kind == 2) {
		float w = sin(UV.x * 4200.0) * sin(UV.y * 4200.0) * near;
		col = mix(vec3(0.150, 0.132, 0.095), vec3(0.235, 0.215, 0.165), n2 * 0.5 + n1 * 0.5) * (0.92 + 0.2 * w);
		// Damp climbed it and dried, over and over: brown edges inside each other, black mildew in the wet end.
		float tide = n1 * 0.7 + n2 * 0.3 + COLOR.g * 0.22;
		col *= mix(vec3(1.0), vec3(0.60, 0.51, 0.38), smoothstep(0.44, 0.62, tide) * 0.6 + smoothstep(0.60, 0.66, tide) * 0.35);
		col = mix(col, vec3(0.03, 0.029, 0.022), smoothstep(0.55, 0.75, n2 * 0.6 + n3 * 0.3 + COLOR.g * 0.22) * smoothstep(0.35, 0.8, COLOR.g) * 0.85);
		m = (vec2(n3, n2) - 0.5) * 0.35;
	} else if (kind == 3) {
		float g = texture(noise_tex, vec2(UV.x * 1.6, UV.y * 42.0)).r;
		col = mix(vec3(0.05, 0.034, 0.021), vec3(0.17, 0.125, 0.08), smoothstep(0.3, 0.7, g));
		m = vec2(0.0, g - 0.5) * 0.8;
	} else {
		// Plaster off the ceiling: whitewash on its face, crazed and tide-marked, sand and hair where it broke.
		vec3 cz = texture(craze_tex, UV / 0.33).rgb;
		vec3 face_ = mix(vec3(0.235, 0.222, 0.18), vec3(0.345, 0.335, 0.285), smoothstep(0.3, 0.7, n1)) * (0.8 + 0.35 * n2);
		face_ *= 1.0 - 0.55 * cz.r * near;
		face_ = mix(face_, vec3(0.12, 0.098, 0.065), smoothstep(0.5, 0.58, n1 * 0.6 + n2 * 0.4) * smoothstep(0.72, 0.58, n1 * 0.6 + n2 * 0.4) * 0.6);
		vec3 raw = mix(vec3(0.125, 0.108, 0.08), vec3(0.215, 0.19, 0.148), n3 * 0.6 + n2 * 0.4);
		float raw_ = smoothstep(0.45, 0.75, COLOR.g + (0.45 - cz.g) * 0.5);
		col = mix(face_, raw, raw_);
		m = (vec2(n3, n2) - 0.5) * mix(0.15, 0.7, raw_) + (texture(craze_normal, UV / 0.33).rg * 2.0 - 1.0) * 0.6 * (1.0 - raw_);
	}
	float dust = smoothstep(0.4, 0.97, up_n.y) * COLOR.b * smoothstep(0.2, 0.62, n2 * 0.45 + n3 * 0.2 + n1 * 0.55 - 0.1) * (kind == 4 ? 0.3 : 1.0);
	col = mix(col, mix(vec3(0.050, 0.043, 0.031), vec3(0.098, 0.085, 0.062), n3), dust * 0.6);
	rough = mix(rough, 0.97, dust);
	m *= 1.0 - 0.35 * dust;
	float shut = COLOR.r;
	col *= mix(0.3, 1.0, smoothstep(0.08, 0.8, shut));
	vec3 n = normalize(TANGENT * m.x + BINORMAL * m.y + face);
	NORMAL = n;
	ALBEDO = col;
	ROUGHNESS = rough;
	SPECULAR = spec * (1.0 - 0.5 * dust);
	AO = shut;
	AO_LIGHT_AFFECT = 0.5;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz);
}
