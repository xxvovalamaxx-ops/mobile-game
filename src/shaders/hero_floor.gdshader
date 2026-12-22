shader_type spatial;
// The corridor's stone tiles (tools/models/corridor_floor.py). The tiles, their
// cracks and the dirt between them are real geometry; this adds the stone's own
// skin, what soaked into it, and the water. The water is one level surface: it
// shows wherever the stone, down to the grain of its height map, lies lower.
//
// Vertex colour: r = which tile, g = 1 on its face, 0 down in the joint,
// b = 1 along a fresh break, a = 1 tile, 0.5 door sill, 0 the dirt below.
// Texture reads: 10 on dry floor, 11 in the wet.

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/hero_light.gdshaderinc"
#include "res://src/shaders/water.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D albedo_tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D hra_tex : hint_default_white, repeat_enable, filter_linear_mipmap_anisotropic;   // height, roughness, occlusion
uniform sampler2D soil_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D soil_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D moss_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D map_tex : hint_default_black, repeat_disable, filter_linear;   // water level; damp, then depth; shade; spilled soil
uniform vec4 map_rect = vec4(0.0, 4.6, 16.0, 3.4);
uniform vec3 tint : source_color = vec3(1.0);
uniform vec4 room_rect = vec4(0.0, 5.6, 16.0, 7.9);

// Set by src/world/water.gd, as for every other floor.
uniform vec4 puddles[6];             // where the game thinks water lies (drawn from the map instead)
uniform vec4 ripples[6];             // x, z, age in seconds (negative = none), strength
uniform vec4 spring = vec4(0.0);     // x, z, strength of water that keeps falling in one place
uniform float draught = 0.0;         // a gust moving through, 0..1
uniform float room_top = 3.0;
uniform vec3 wall_tone = vec3(0.34, 0.36, 0.27);   // what the walls look like in a mirror
uniform vec4 torch_at = vec4(0.0);   // position, energy (0 = off)
uniform vec4 torch_to = vec4(0.0, 0.0, -1.0, 0.77);
uniform vec4 hole = vec4(7.85, 6.3, 0.65, 0.5);       // the daylight in the ceiling: x, z, half its size
uniform vec4 far_door = vec4(6.3, 1.1, 0.7, 1.1);     // and at the far end: z, y, half its size
uniform float gleam = 2.6;
uniform vec4 walker = vec4(0.0);     // x, z, height of the one who stayed, 1 = in this room

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

// The torch-lit room upside down in the water.
vec3 mirror(vec3 from, vec3 dir, float blurred) {
	dir = normalize(vec3(dir.x, max(dir.y, 0.015), dir.z));
	vec3 facing;
	vec3 hit = box_exit(from, dir, vec3(room_rect.x, -0.1, room_rect.y), vec3(room_rect.z, room_top, room_rect.w), facing);
	vec2 spot = abs(facing.y) > 0.5 ? hit.xz : (abs(facing.x) > 0.5 ? vec2(hit.z, -hit.y) : vec2(hit.x, -hit.y));
	float blotch = textureLod(noise_tex, spot * 0.21 + vec2(0.37, 0.11), blurred * 4.0).r;
	vec3 seen = wall_tone * mix(0.35, 1.5, smoothstep(0.34, 0.64, blotch));
	// The painted band along the lower wall.
	seen *= mix(vec3(0.55, 0.72, 0.55), vec3(1.0), abs(facing.y) < 0.5 ? smoothstep(1.2 - blurred * 0.4, 1.3 + blurred * 0.4, hit.y) : 1.0);
	vec3 light = seen * torch_falls(hit, facing, torch_at, torch_to);
	if (walker.w > 0.0) {
		// Whoever stands between the water and the wall.
		float along = dot(walker.xy - from.xz, dir.xz) / max(dot(dir.xz, dir.xz), 1e-4);
		vec3 near = from + dir * along;
		float up = near.y / walker.z;
		float girth = up > 0.86 ? 0.13 : mix(0.17, 0.27, smoothstep(0.35, 0.75, up));
		float body = smoothstep(girth + 0.05, girth - 0.03, distance(near.xz, walker.xy)) * step(0.0, along) * step(up, 1.0) * step(along, distance(hit, from));
		light = mix(light, vec3(0.03, 0.028, 0.02) * torch_falls(near, normalize(torch_at.xyz - near), torch_at, torch_to), body);
	}
	return light;
}

float soft_box(vec2 d, vec2 wide, float soft) {
	vec2 e = 1.0 - smoothstep(wide - soft, wide + soft, abs(d));
	return e.x * e.y / (1.0 + soft * 1.6);
}

// Daylight in a wet floor: the hole overhead and the doorway at the end, as a
// film of water would show them. `rough` blurs them.
vec3 daylight_in(vec3 from, vec3 dir, float rough) {
	vec3 light = vec3(0.0);
	if (dir.y > 0.02) {
		float reach = (room_top - from.y) / dir.y;
		vec2 at = from.xz + dir.xz * reach;
		// The beam at x 6 hangs down in front of it.
		float beam = (6.0 - from.x) / (abs(dir.x) < 1e-3 ? 1e-3 : dir.x);
		float clear = beam > 0.0 && beam < reach ? 1.0 - smoothstep(2.6, 2.75, from.y + dir.y * beam) : 1.0;
		// Its rim is torn, and things hang in it.
		float torn = textureLod(noise_tex, at * 0.55, 0.0).r;
		at += (torn - 0.5) * vec2(0.9, -0.7);
		light += vec3(0.84, 0.95, 0.95) * 0.40 * soft_box(at - hole.xy, hole.zw, 0.08 + rough * reach * 0.55) * clear * smoothstep(0.30, 0.52, torn + rough * 0.3);
	}
	if (dir.x > 0.05) {
		vec3 at = from + dir * ((room_rect.z - from.x) / dir.x);
		light += vec3(0.42, 0.55, 0.68) * 0.09 * soft_box(vec2(at.z, at.y) - far_door.xy, far_door.zw, 0.05 + rough * 1.6);
	}
	return light * light_levels.x;
}

void fragment() {
	vec4 vcol = clamp(COLOR, 0.0, 1.0);      // on a sliver seen edge-on the card overshoots: white dashes
	vec3 n = normalize(wnrm);
	vec2 p = wpos.xz;
	float stone = smoothstep(0.2, 0.45, vcol.a);
	vec4 map = texture(map_tex, (p - map_rect.xy) / map_rect.zw);
	float n_large = texture(noise_tex, p * 0.09).r;
	// Whatever is laid on from above runs on down the sides instead of smearing.
	vec2 laid = p + wpos.y * vec2(0.9, 0.6);
	float n_fine = texture(noise_tex, laid * 0.83 + vec2(0.3, 0.6)).r;

	// How the scan lies on this stone: every tile has its own turn, so the
	// frame comes from the texture coordinates themselves.
	vec3 px = dFdx(wpos);
	vec3 py = dFdy(wpos);
	vec2 ux = dFdx(UV);
	vec2 uy = dFdy(UV);
	float turn = sign(ux.x * uy.y - uy.x * ux.y);
	vec3 t = normalize((px * uy.y - py * ux.y) * turn + vec3(1e-7, 0.0, 0.0));
	vec3 b = normalize((px * uy.x - py * ux.x) * turn + vec3(0.0, 0.0, 1e-7));

	// Water over stone, in millimetres.
	vec2 uv = UV;
	float grain = texture(hra_tex, uv).r - 0.5;
	float level = map.r * 0.04 - 0.032;
	float depth = (level - wpos.y) * 1000.0 - mix((n_fine - 0.5) * 9.0, grain * 1.7, stone);
	// On the faces of the tiles the outline is the sunken ground's own, so it
	// runs across joints and leaves corners dry; a crooked tile only bends it.
	float film = map.g * 24.0 - 14.0;
	float bent = map.g > 0.5 ? film + clamp(depth - film, -2.5, 2.5) * 0.30 - grain * 1.9 - (n_fine - 0.5) * 2.4 : -2.5;
	float face_up = stone * smoothstep(0.6, 0.95, vcol.g);
	depth = mix(depth, bent, face_up);

	vec3 wave = vec3(0.0);
	if (depth > -1.5) {
		wave.xy = film_slope(p, TIME, n_fine, 0.010 + draught * 0.035);
		for (int i = 0; i < 6; i++) {
			if (ripples[i].z >= 0.0) {
				wave += ring_train(p - ripples[i].xy, ripples[i].z, ripples[i].w * 0.55);
			}
		}
		if (spring.z > 0.0) {
			vec2 d = p - spring.xy;
			float r = max(length(d), 0.004);
			float swing = r * 88.0 - TIME * 15.0;
			wave += vec3(d / r * cos(swing), sin(swing)) * exp(-r * 4.2) * spring.z * 0.4;
		}
		// Looking down through a tilted skin, the stone below shifts.
		uv += wave.xy * clamp(depth, 0.0, 8.0) * 0.0022;
	}

	vec3 col = texture(albedo_tex, uv).rgb * tint;
	vec3 hra = texture(hra_tex, uv).rgb;
	vec2 nrg = texture(normal_tex, uv).rg;
	vec2 q = vec2(laid.x * 0.88 - laid.y * 0.47, laid.x * 0.47 + laid.y * 0.88) * 1.45;
	vec3 soil = texture(soil_albedo, q).rgb;
	vec3 lumps = normal_from_rg(texture(soil_normal, q).rg, 1.7);

	// Worn even: the scan is blotchier than a floor that has been walked on.
	col = mix(col, vec3(0.190, 0.176, 0.140) * tint, 0.56);
	// No two stones came out of the same bed.
	float tone = fract(vcol.r * 7.13);
	col = mix(col, vec3(dot(col, vec3(0.3, 0.59, 0.11))) * vec3(1.03, 1.0, 0.9), 0.25 + 0.5 * tone) * mix(0.80, 1.16, vcol.r);
	col *= 0.70 + 0.60 * n_large;
	// Dirt keeps to the rims and low places; a fresh break is paler than the face.
	float face = vcol.g;
	float rim = 1.0 - smoothstep(0.62, 1.0, face);
	col *= mix(vec3(1.0), vec3(0.62, 0.56, 0.46), rim * (1.0 - vcol.b) * smoothstep(0.25, 0.6, n_fine + rim * 0.2));
	col *= 1.0 - 0.45 * vcol.b * rim;
	col *= mix(0.35, 1.0, smoothstep(0.0, 0.5, face));

	// Fifty years of dust and seepage dried onto it, in patches.
	col *= mix(vec3(1.0), vec3(0.62, 0.53, 0.41), smoothstep(0.38, 0.72, n_fine * 0.55 + n_large * 0.35 + (0.5 - hra.r) * 0.35) * 0.75);
	// Soil spilled out of the banks and swept into the joints, and over their edges.
	float sill = stone * (1.0 - smoothstep(0.55, 0.8, vcol.a));
	float dust = map.a * 0.95 - sill * 0.2 + (n_fine - 0.5) * 0.95 + (0.5 - hra.r) * 0.45 + rim * mix(0.34, 0.12, vcol.b);
	float dirt = max(smoothstep(0.50, 0.66, dust), 1.0 - stone);
	float dusk = dot(soil, vec3(0.3, 0.59, 0.11));
	vec3 mould = (mix(soil, vec3(dusk) * vec3(1.35, 1.0, 0.68), 0.65) * 1.1 + vec3(0.016, 0.012, 0.008)) * mix(0.7, 1.4, n_fine);
	col = mix(col, mould, dirt * 0.93);
	float grow = smoothstep(0.56, 0.72, n_large * 0.62 + map.a * 0.24 + (1.0 - face) * 0.20 + (n_fine - 0.5) * 0.5 - vcol.b * 0.1);
	grow *= 1.0 - smoothstep(-1.0, 1.0, depth);
	col = mix(col, texture(moss_albedo, laid * 2.1).rgb * vec3(0.42, 0.46, 0.27), grow * 0.8);

	// Just above the water the stone has drawn it up and is dark with it.
	float soft = fwidth(depth);
	float pool = smoothstep(0.0, 0.30 + soft, depth);
	float damp = max(smoothstep(0.38, 0.66, 0.12 + min(map.g * 2.0, 1.0) + (tone - 0.5) * 0.62 + (n_fine - 0.5) * 1.15 + (0.5 - hra.r) * 0.55), smoothstep(-2.6, -0.1, depth));
	damp *= 1.0 - 0.25 * dirt * (1.0 - pool);
	col *= mix(1.0, 0.45, damp);
	float below = max(depth, 0.0);
	// Clear at the edge, brown with what is stirred up in it where it is deep.
	vec3 through = exp(-below * vec3(0.13, 0.155, 0.21)) * vec3(0.60, 0.585, 0.53);
	col = mix(col, (col * through + vec3(0.0120, 0.0092, 0.0060) * (1.0 - exp(-below * 0.22))) * (1.0 + wave.z * 1.2), pool);

	vec3 m = normal_from_rg(mix(nrg, vec2(0.5), dirt * 0.4), (1.0 + damp * 0.1) * mix(0.45, 1.0, smoothstep(0.3, 0.8, n.y)));
	vec3 bumped = normalize(t * m.x + b * m.y + n * m.z);
	bumped = normalize(mix(bumped, n + vec3(lumps.x * 0.88 - lumps.y * 0.47, 0.0, -lumps.x * 0.47 - lumps.y * 0.88), dirt));
	// The water's lip: where it stops it bends down to the stone, and that bend
	// is what draws its outline.
	vec3 r1 = cross(py, n);
	vec3 r2 = cross(n, px);
	float det = dot(px, r1);
	vec3 rise = sign(det) * (dFdx(depth) * r1 + dFdy(depth) * r2) / max(abs(det), 1e-9);
	float lip = pool * (1.0 - smoothstep(0.35, 1.3 + soft, depth)) * (1.0 - smoothstep(0.8, 2.6, soft));
	rise *= lip * 0.85 / max(length(rise), 30.0);
	bumped = normalize(mix(bumped, vec3(-wave.x - rise.x, 1.0, -wave.y - rise.z), pool));
	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);

	float shade = mix(map.b, 1.0, pool * 0.5);
	ALBEDO = col * mix(0.28, 1.0, shade);
	ROUGHNESS = mix(mix(mix(hra.g, 0.95, dirt), mix(0.10, 0.44, smoothstep(0.30, 0.72, hra.r * 0.6 + n_fine * 0.45)), damp), 0.05, pool);
	AO = mix(hra.b, 1.0, max(pool, damp * 0.5)) * shade;
	AO_LIGHT_AFFECT = 0.35;
	SPECULAR = mix(mix(0.4, 0.62, damp), 0.9, pool);
	// The broken side of a tile is rough all through and takes no polish.
	float broken = (1.0 - smoothstep(0.25, 0.7, n.y)) * (1.0 - pool);
	ROUGHNESS = mix(ROUGHNESS, 0.88, broken);
	SPECULAR = mix(SPECULAR, 0.25, broken);
	float shine = max(pool, damp);
	if (shine > 0.02) {
		vec3 eye = (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz;
		vec3 skin = normalize(mix(mix(n, bumped, 0.75), bumped, pool));
		vec3 back = reflect(-eye, skin);
		float grazing = 1.0 - clamp(dot(eye, skin), 0.0, 1.0);
		float g2 = grazing * grazing;
		float sheen = 0.04 + 0.96 * g2 * g2 * grazing;
		vec3 seen = daylight_in(wpos, back, ROUGHNESS) * gleam;
		if (torch_at.w > 0.0) {
			seen += mirror(wpos, back, 1.0 - pool) * mix(0.30, 1.0, pool);
		}
		EMISSION = seen * sheen * shine * mix(0.5, 1.0, shade);
	}
	IRRADIANCE = hero_light(UV2, wpos, n, bumped);
}
