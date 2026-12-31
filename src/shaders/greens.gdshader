shader_type spatial;
render_mode cull_disabled, alpha_to_coverage;
// Everything that grows on the floor and out of the walls: moss, ferns, ivy
// seedlings, grass, mushrooms, lichen (tools/models/greens.py), all cut from one sheet.
// Vertex colour: r = how much of the room the leaf sees past the rest of the plant,
// g = how dead, b = how far it sways, a = how waxy (0 = part of a cushion of moss,
// which takes light as one soft mass).
// Custom data: x = tone, y = more death, z = phase.
//
// Light through a leaf is worked out in light() here: the engine's BACKLIGHT
// turns leaves black under spotlights in the mobile renderer.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D sheet : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D maps : filter_linear_mipmap, repeat_disable;     // normal x, normal y, light through, cavity
uniform float sway = 0.012;

varying vec3 wn;
varying vec3 wt;
varying vec3 wb;
varying vec3 day;
varying float inside;
varying float seen;
varying float through;
varying float fluff;

void vertex() {
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	mat3 turn = mat3(MODEL_MATRIX);
	wn = normalize(turn * NORMAL);
	wt = normalize(turn * TANGENT);
	wb = normalize(turn * BINORMAL);
	// A leaf hung in the air takes light from all round: read the room where the
	// plant opens, half the way it faces and half from above.
	vec4 air = air_light_at(wp, normalize(wn + vec3(0.0, 0.55, 0.0)));
	// Right under a hole in the roof the air is some ten times brighter than the
	// room, and full on it would bleach a leaf to mint. The plant's own leaves
	// share that light out between them, so it rises ever more slowly.
	day = air.rgb * vec3(1.04, 1.0, 0.84) / (1.0 + 0.55 * max(air.g, 0.0));
	inside = air.a;
	// A plot drawn as one mesh has no custom data: nothing but noughts.
	COLOR.r *= INSTANCE_CUSTOM.x > 0.0 ? INSTANCE_CUSTOM.x : 0.94;
	COLOR.g = min(COLOR.g + INSTANCE_CUSTOM.y, 1.0);
	float ph = INSTANCE_CUSTOM.z + wp.x * 2.3 + wp.z * 2.9;
	float gust = 0.55 + 0.45 * sin(TIME * 0.23 + INSTANCE_CUSTOM.z);
	vec3 push = vec3(sin(TIME * 1.1 + ph) + 0.4 * sin(TIME * 2.7 + ph * 2.3), 0.0, cos(TIME * 0.83 + ph * 1.3) + 0.4 * sin(TIME * 3.1 + ph * 1.9));
	VERTEX += (push * turn) / dot(turn[0], turn[0]) * (sway * COLOR.b * gust);
}

void fragment() {
	vec4 tex = texture(sheet, UV);
	vec4 map = texture(maps, UV);
	ALPHA = tex.a;
	// Thin shoots cover less of a pixel the farther off they are: ask for less of them.
	ALPHA_SCISSOR_THRESHOLD = mix(0.5, 0.22, smoothstep(0.7, 4.0, -VERTEX.z));
	ALPHA_ANTIALIASING_EDGE = 0.3;
	ALPHA_TEXTURE_COORDINATE = UV * 1024.0;
	fluff = 1.0 - smoothstep(0.0, 0.04, COLOR.a);
	vec2 lean = map.xy * 2.0 - 1.0;
	vec3 n = normalize(wn);
	// Leaves have two faces; a cushion only has an outside.
	n = FRONT_FACING || fluff > 0.5 ? n : -n;
	n = normalize(n + (wt * lean.x + wb * lean.y) * mix(0.9, 0.55, fluff));
	float lum = dot(tex.rgb, vec3(0.3, 0.59, 0.11));
	vec3 dead = lum * vec3(1.55, 0.92, 0.42) + vec3(0.012, 0.006, 0.002);
	float open = COLOR.r * mix(1.0, map.a, 0.75);
	seen = open * mix(1.0, open, fluff * 0.7);
	ALBEDO = mix(tex.rgb, dead, COLOR.g);
	// The sheet marks beads of water with all the light let through.
	float wet = smoothstep(0.90, 0.97, map.b);
	through = map.b * (1.0 - 0.6 * COLOR.g) * (1.0 - fluff) * (1.0 - wet);
	ROUGHNESS = mix(mix(0.92, 0.48, COLOR.a), 0.16, wet);
	SPECULAR = 0.5;
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	IRRADIANCE = vec4(day * mix(0.18, 1.0, sqrt(open)) * (0.75 + 0.25 * n.y), inside);
}

void light() {
	float nl = dot(NORMAL, LIGHT);
	// What lies deep in the plant is in the shade of the rest of it.
	vec3 lit = LIGHT_COLOR * ATTENUATION * mix(0.05, 1.0, seen) / PI;
	// Moss is all tips: light creeps round it. A leaf lets a little through, yellower.
	float front = max(mix(nl, (nl + 0.16) / 1.16, fluff), 0.0);
	DIFFUSE_LIGHT += lit * (front + max(-nl, 0.0) * through * vec3(0.42, 0.40, 0.10));
	if (nl > 0.0) {
		vec3 h = normalize(LIGHT + VIEW);
		float a = ROUGHNESS * ROUGHNESS;
		float nh = clamp(dot(NORMAL, h), 0.0, 1.0);
		float d = nh * nh * (a * a - 1.0) + 1.0;
		float lh = clamp(dot(LIGHT, h), 0.0, 1.0);
		SPECULAR_LIGHT += lit * nl * SPECULAR_AMOUNT * min(a * a / (d * d) * 0.25 / max(lh * lh * (ROUGHNESS + 0.5), 0.1), 24.0) * (0.04 + 0.96 * pow(1.0 - lh, 5.0));
	}
}
