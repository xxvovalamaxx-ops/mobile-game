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
uniform sampler2D shapes : filter_nearest, repeat_disable;            // a row per kind, two texels per corner

varying vec3 wn;
varying vec3 wt;
varying vec2 leaf_uv;
varying float stalk;
varying flat vec4 leaf;         // kind, youth, light that reaches it, tone
varying flat float wet;         // some hang in the drip, some in the dry
varying flat vec3 air_plus;
varying flat vec3 air_minus;
varying flat vec3 air_tone;
varying vec3 glow;              // light through the blade, relative to its own colour
varying float seen;
varying vec3 skin;              // the blade without the water on it

void vertex() {
	float kind = floor(INSTANCE_CUSTOM.x);
	leaf = vec4(kind, INSTANCE_CUSTOM.x - kind, COLOR.w, INSTANCE_CUSTOM.w);
	float phase = INSTANCE_CUSTOM.z;
	float own = phase * 5.0 + MODEL_MATRIX[3].x * 31.0 + MODEL_MATRIX[3].y * 47.0;
	wet = fract(own * 0.377);
	wet = (1.0 - leaf.y) * wet * wet;
	vec3 p;
	vec3 n;
	if (UV.y == 0.0) {
		ivec2 at = ivec2(int(UV.x + 0.5) * 2, int(kind));
		vec4 a = texelFetch(shapes, at, 0);
		vec4 b = texelFetch(shapes, at + ivec2(1, 0), 0);
		p = a.xyz;
		n = b.xyz;
		leaf_uv = vec2(a.w, b.w);
		// No two alike: each is twisted, cupped and curled a little in its own way.
		vec3 bend = (fract(vec3(own, own * 1.71, own * 2.93) * 0.618) - 0.5) * vec3(0.62, 0.70, 0.50);
		p.z += bend.x * p.x * p.y + bend.y * p.x * p.x + bend.z * p.y * p.y;
		n = normalize(n - vec3(bend.x * p.y + 2.0 * bend.y * p.x, bend.x * p.x + 2.0 * bend.z * p.y, 0.0));
		stalk = 0.0;
		// The blade nods on its stalk.
		p.z += sin(TIME * 2.6 + own) * p.y * sway * 0.9;
		p.x += sin(TIME * 1.9 + own * 1.7) * p.y * sway * 0.5;
	} else {
		// The stalk: a bent ribbon from the notch to the stem.
		float t = UV.x;
		vec3 knee = vec3(0.0, -0.45, 0.0) * length(COLOR.xyz);
		p = 2.0 * t * (1.0 - t) * knee + t * t * COLOR.xyz;
		p.x += UV.y * mix(0.012, 0.019, t * t);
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
	vec3 dry = n;
	float drop = 0.0;
	vec3 col;
	float through = 0.0;
	float rough = 0.8;
	ALPHA = 1.0;
	if (stalk > 0.5) {
		col = mix(vec3(0.060, 0.044, 0.026), vec3(0.070, 0.092, 0.034), clamp(leaf.y * 1.4, 0.0, 1.0)) * leaf.w;
	} else {
		vec2 at = (vec2(mod(leaf.x, 4.0), floor(leaf.x * 0.25)) + clamp(leaf_uv, vec2(0.006), vec2(0.994))) * vec2(0.25, 0.5);
		vec4 tex = texture(leaf_tex, at, -0.6);
		ALPHA = tex.a;
		// The underside has no water on it and duller veins: read it blurred.
		vec4 map = texture(map_tex, at, face > 0.0 ? -0.3 : 1.6);
		vec2 lean = map.xy * 2.0 - 1.0;
		drop = face > 0.0 ? smoothstep(0.16, 0.09, map.w) : 0.0;
		vec3 across = normalize(wt - n * dot(wt, n));
		vec3 along = cross(n, across);
		dry = normalize(n + (across * lean.x + along * lean.y) * mix(0.9, 0.12, drop));
		n = normalize(n + across * lean.x + along * lean.y);
		// A film of water fills the fine grain.
		rough = mix(map.w, map.w * 0.62, wet);
		through = map.z;
		// Old leaves are blue-black, young ones yellow-green.
		vec3 tint = leaf.x > 5.5 ? vec3(leaf.w) : mix(vec3(0.60, 0.64, 0.48), vec3(1.7, 1.5, 0.80), leaf.y) * leaf.w;
		col = tex.rgb * tint * mix(0.72, 1.35, smoothstep(0.8, 5.0, -VERTEX.z));      // small leaves lose light to their own cut-out edges
		col = mix(vec3(dot(col, vec3(0.3, 0.59, 0.11))), col, 0.9);      // measured against the picture: greyer, paler
		if (face < 0.0) {
			// The underside is paler and has no wax.
			col = mix(col, vec3(dot(col, vec3(0.3, 0.59, 0.11))) * vec3(1.0, 1.12, 0.78), 0.35) * 1.4;
			rough = max(rough + 0.2, 0.6);
		}
	}
	float under_sky = leaf.z;
	if (street > 0.5) {
		// Out here there is a hundred times the light: old leaves are nearly black-green, and what is behind them black.
		col *= vec3(1.02, 0.90, 0.56);
		under_sky = leaf.z * mix(0.22, 1.0, leaf.z);
		through *= 0.35;
	}
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	ALPHA_ANTIALIASING_EDGE = 0.35;
	ALPHA_TEXTURE_COORDINATE = leaf_uv * 512.0;
	// Far off a leaf is smaller than its own ripples: they blur the gleam.
	rough = mix(rough, 0.85, smoothstep(1.2, 5.0, -VERTEX.z));
	n *= face;
	dry *= face;
	ALBEDO = col;
	ROUGHNESS = rough;
	SPECULAR = 0.5;
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	seen = under_sky;
	skin = normalize((VIEW_MATRIX * vec4(dry, 0.0)).xyz);
	// Chlorophyll lets yellow-green pass and little else.
	glow = (leaf.x > 5.5 && leaf.x < 6.5 ? vec3(0.8, 0.6, 0.35) : mix(vec3(0.75, 1.10, 0.22), vec3(1.3, 1.45, 0.30), leaf.y)) * through;
	vec3 look = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	float on = max(light_levels.w, street);
	IRRADIANCE = vec4(air_tone * ivy_air_from(dry, air_plus, air_minus) * seen, on);
	// What comes through from behind, and the room mirrored in the wax. The sky is
	// a small bright patch, so its mirror image is far brighter than its average.
	vec3 mirrored = reflect(-look, n);
	float fresnel = 0.045 + 0.6 * pow(1.0 - clamp(dot(look, n), 0.0, 1.0), 5.0);
	float all = ivy_air_from(vec3(0.577), air_plus, air_minus) + ivy_air_from(vec3(-0.577), air_plus, air_minus);
	float bright = ivy_air_from(mirrored, air_plus, air_minus);
	bright *= 0.4 + 1.3 * bright / max(all, 1e-4);
	// (the sheen breaks up along the veins)
	float shine = 1.0 - rough;
	// A blade scatters what falls on it from anywhere, so light from straight
	// overhead still fills a leaf that hangs upright.
	vec3 top = max(air_plus, air_minus);
	float behind = mix(ivy_air_from(-dry, air_plus, air_minus), max(top.x, max(top.y, top.z)), 0.28);
	EMISSION = air_tone * seen * on * (col * glow * behind + fresnel * shine * shine * (mix(0.6, 0.3, leaf.y) + 1.6 * wet + 3.0 * drop) * (0.2 + 1.1 * through) * bright);
	if (street * real_sky > 0.5) {
		LIGHT_VERTEX = VERTEX + (VIEW_MATRIX * vec4(beam_dir, 0.0)).xyz * 0.05;      // or no sun would ever shine through a leaf: it lies in its own shadow
	}
}

void light() {
	float nl = dot(NORMAL, LIGHT);
	vec3 lit = LIGHT_COLOR * ATTENUATION * mix(0.12, 1.0, seen);
	float on_skin = dot(skin, LIGHT);
	DIFFUSE_LIGHT += lit * (max(on_skin, 0.0) + max(-on_skin, 0.0) * glow) / PI;
	if (nl > 0.0) {
		vec3 h = normalize(LIGHT + VIEW);
		float nh = clamp(dot(NORMAL, h), 0.0, 1.0);
		float lh = clamp(dot(LIGHT, h), 0.0, 1.0);
		float a = max(ROUGHNESS * ROUGHNESS, 0.02);
		float d = nh * nh * (a * a - 1.0) + 1.0;
		float spread = a * a / (PI * d * d);
		float shape = 0.25 / max(lh * lh * (ROUGHNESS + 0.5), 0.05);
		SPECULAR_LIGHT += lit * nl * SPECULAR_AMOUNT * min(spread * shape, street * real_sky > 0.5 ? 5.0 : 30.0) * (0.04 + 0.96 * pow(1.0 - lh, 5.0));
	}
}
