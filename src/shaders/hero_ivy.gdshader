shader_type spatial;
render_mode cull_disabled, skip_vertex_transform, alpha_to_coverage;
// Ivy leaves, one MultiMesh for all eight kinds. The mesh only numbers its
// corners; where they lie comes from `shapes` (tools/models/corridor_ivy.py),
// so every leaf in a chunk is one draw, folded and curled in its own way.
// Instance colour: xyz = where the stalk meets the stem, in the leaf's own
// space, w = how much of the room the leaf still sees past the others.
// Custom data: x = kind + how young, y = drop below the hold, z = phase, w = tone.
//
// Light through the leaf is worked out in light() here. The engine's BACKLIGHT
// turns leaves black under spotlights in the mobile renderer.

#include "res://src/shaders/hero_ivy.gdshaderinc"

uniform sampler2D leaf_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D map_tex : filter_linear_mipmap, repeat_disable;    // normal x, normal y, light through, roughness
uniform vec4 shapes[320];

varying vec3 wn;
varying vec3 wt;
varying vec2 leaf_uv;
varying float stalk;
varying flat vec4 leaf;         // kind, youth, light that reaches it, tone
varying flat vec3 air_plus;
varying flat vec3 air_minus;
varying flat vec3 air_tone;
varying vec3 glow;              // light through the blade, relative to its own colour
varying float seen;

void vertex() {
	float kind = floor(INSTANCE_CUSTOM.x);
	leaf = vec4(kind, INSTANCE_CUSTOM.x - kind, COLOR.w, INSTANCE_CUSTOM.w);
	float phase = INSTANCE_CUSTOM.z;
	float own = phase * 5.0 + MODEL_MATRIX[3].x * 31.0 + MODEL_MATRIX[3].y * 47.0;
	vec3 p;
	vec3 n;
	if (UV.y == 0.0) {
		int at = int(kind) * 40 + int(UV.x + 0.5) * 2;
		p = shapes[at].xyz;
		n = shapes[at + 1].xyz;
		leaf_uv = vec2(shapes[at].w, shapes[at + 1].w);
		stalk = 0.0;
		// The blade nods on its stalk.
		p.z += sin(TIME * 2.6 + own) * p.y * sway * 0.9;
		p.x += sin(TIME * 1.9 + own * 1.7) * p.y * sway * 0.5;
	} else {
		// The stalk: a bent ribbon from the notch to the stem.
		float t = UV.x;
		vec3 knee = vec3(0.0, -0.45, 0.0) * length(COLOR.xyz);
		p = 2.0 * t * (1.0 - t) * knee + t * t * COLOR.xyz;
		p.x += UV.y * mix(0.016, 0.026, t);
		n = vec3(UV.y * 0.6, 0.0, 0.8);
		leaf_uv = vec2(0.0);
		stalk = 1.0;
	}
	mat3 turn = mat3(MODEL_MATRIX);
	vec3 wpos = (MODEL_MATRIX * vec4(p, 1.0)).xyz + ivy_swing(INSTANCE_CUSTOM.y, phase);
	wn = normalize(turn * n);
	wt = normalize(turn * vec3(1.0, 0.0, 0.0));
	vec3 plus;
	vec3 minus;
	vec3 tone;
	ivy_air(MODEL_MATRIX[3].xyz, plus, minus, tone);
	air_plus = plus;
	air_minus = minus;
	air_tone = tone;
	VERTEX = (VIEW_MATRIX * vec4(wpos, 1.0)).xyz;
	NORMAL = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);
}

void fragment() {
	vec3 n = normalize(wn);
	float face = FRONT_FACING ? 1.0 : -1.0;
	vec3 col;
	float through = 0.0;
	float rough = 0.55;
	ALPHA = 1.0;
	if (stalk > 0.5) {
		col = mix(vec3(0.085, 0.045, 0.030), vec3(0.075, 0.095, 0.035), leaf.y) * leaf.w;
	} else {
		vec2 at = (vec2(mod(leaf.x, 4.0), floor(leaf.x * 0.25)) + clamp(leaf_uv, vec2(0.006), vec2(0.994))) * vec2(0.25, 0.5);
		vec4 tex = texture(leaf_tex, at, -0.6);
		ALPHA = tex.a;
		vec4 map = texture(map_tex, at, -0.3);
		vec2 lean = (map.xy * 2.0 - 1.0) * 1.2;
		vec3 across = normalize(wt - n * dot(wt, n));
		n = normalize(n + across * lean.x + cross(n, across) * lean.y);
		rough = map.w;
		through = map.z;
		// Old leaves are blue-black, young ones yellow-green.
		vec3 tint = mix(vec3(0.74, 0.86, 0.92), vec3(2.0, 1.75, 0.95), leaf.y) * leaf.w;
		col = tex.rgb * tint;
		if (face < 0.0) {
			// The underside is paler and has no wax.
			col = mix(col, vec3(dot(col, vec3(0.3, 0.59, 0.11))) * vec3(1.0, 1.12, 0.78), 0.45) * 1.7;
			rough = min(rough + 0.25, 1.0);
		}
	}
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	ALPHA_ANTIALIASING_EDGE = 0.35;
	ALPHA_TEXTURE_COORDINATE = leaf_uv * 512.0;
	n *= face;
	ALBEDO = col;
	ROUGHNESS = rough;
	SPECULAR = 0.5;
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	seen = leaf.z;
	// Chlorophyll lets yellow-green pass and little else.
	glow = mix(vec3(0.55, 1.15, 0.12), vec3(1.3, 1.5, 0.25), leaf.y) * through;
	vec3 look = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	float on = light_levels.w;
	IRRADIANCE = vec4(air_tone * ivy_air_from(n, air_plus, air_minus) * seen, on);
	// What comes through from behind, and the room mirrored in the wax.
	vec3 mirrored = reflect(-look, n);
	float fresnel = 0.04 + 0.5 * pow(1.0 - clamp(dot(look, n), 0.0, 1.0), 5.0);
	EMISSION = air_tone * seen * on * (col * glow * ivy_air_from(-n, air_plus, air_minus)
			+ fresnel * (1.0 - rough) * ivy_air_from(mirrored, air_plus, air_minus));
}

void light() {
	float nl = dot(NORMAL, LIGHT);
	vec3 lit = LIGHT_COLOR * ATTENUATION * mix(0.35, 1.0, seen);
	DIFFUSE_LIGHT += lit * (max(nl, 0.0) + max(-nl, 0.0) * glow) / PI;
	if (nl > 0.0) {
		vec3 h = normalize(LIGHT + VIEW);
		float nh = clamp(dot(NORMAL, h), 0.0, 1.0);
		float lh = clamp(dot(LIGHT, h), 0.0, 1.0);
		float a = max(ROUGHNESS * ROUGHNESS, 0.02);
		float d = nh * nh * (a * a - 1.0) + 1.0;
		float spread = a * a / (PI * d * d);
		float shape = 0.25 / max(lh * lh * (ROUGHNESS + 0.5), 0.05);
		SPECULAR_LIGHT += lit * nl * SPECULAR_AMOUNT * min(spread * shape, 30.0) * (0.04 + 0.96 * pow(1.0 - lh, 5.0));
	}
}
