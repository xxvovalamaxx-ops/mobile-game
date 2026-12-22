shader_type spatial;
// Scanned floor with what a thousand years leave on it: tiles that have
// cracked, sunk and tipped, leaf litter banked against the walls, moss in the
// joints, and thin water that finds the low places first.
//
// Texture reads: 12 on dry floor, 13 under water.

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/shell_light.gdshaderinc"
#include "res://src/shaders/water.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D albedo_tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D arm_tex : hint_default_white, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D litter_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D litter_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D moss_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 tint : source_color = vec3(1.0);
uniform vec3 litter_tint : source_color = vec3(0.8, 0.72, 0.6);
uniform float tex_size = 2.0;
uniform float moss_amount = 0.5;
uniform float wet_amount = 0.6;
uniform float litter_amount = 0.5;
uniform float base_roughness = 1.0;
uniform bool indoors = true;         // false: the yard, lit by the sun
// x0, z0, x1, z1 of the room: dirt gathers along its edges.
uniform vec4 room_rect = vec4(-1000.0, -1000.0, 1000.0, 1000.0);

// Set by src/world/water.gd.
uniform vec3 tiles = vec3(0.0);      // tiles across one repeat of the scan (0 = not tiled), and where the first joint is
uniform vec4 puddles[6];             // x, z, radius x, radius z (radius 0 = unused)
uniform vec4 ripples[6];             // x, z, age in seconds (negative = none), strength
uniform vec4 spring = vec4(0.0);     // x, z, strength of water that keeps falling in one place
uniform float draught = 0.0;         // a gust moving through, 0..1
uniform vec3 murk = vec3(2.3, 1.7, 2.1);           // what standing water swallows of each colour
uniform float room_top = 3.0;
uniform vec3 band_tone = vec3(0.55, 0.72, 0.55);   // and the painted band along the lower half of them
uniform vec3 wall_tone = vec3(0.34, 0.36, 0.27);   // what the walls look like in a mirror
uniform vec4 torch_at = vec4(0.0);   // position, energy (0 = off)
uniform vec4 torch_to = vec4(0.0, 0.0, -1.0, 0.77);
uniform vec4 walker = vec4(0.0);     // x, z, height of the one who stayed, 1 = in this room

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

vec4 dice(vec2 id) {
	vec4 p = fract(id.xyxy * vec4(0.1031, 0.1030, 0.0973, 0.1099));
	p += dot(p, p.wzxy + 33.33);
	return fract((p.xxyz + p.yzzw) * p.zywx);
}

// The torch-lit room upside down in the water.
vec3 mirror(vec3 from, vec3 dir) {
	dir = normalize(vec3(dir.x, max(dir.y, 0.015), dir.z));
	vec3 facing;
	vec3 hit = box_exit(from, dir, vec3(room_rect.x, -0.1, room_rect.y), vec3(room_rect.z, room_top, room_rect.w), facing);
	vec2 spot = abs(facing.y) > 0.5 ? hit.xz : (abs(facing.x) > 0.5 ? vec2(hit.z, -hit.y) : vec2(hit.x, -hit.y));
	float blotch = textureLod(noise_tex, spot * 0.21 + vec2(0.37, 0.11), 0.0).r;
	vec3 seen = wall_tone * mix(0.35, 1.5, smoothstep(0.34, 0.64, blotch));
	// The painted band along the lower wall.
	seen *= abs(facing.y) < 0.5 && hit.y < 1.25 ? band_tone : vec3(1.0);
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

void fragment() {
	vec3 n = normalize(wnrm);
	vec2 uv;
	vec3 t;
	vec3 b;
	planar_frame(n, wpos, uv, t, b);
	vec2 tuv = uv / tex_size;
	vec2 p = wpos.xz;
	float kept = indoors ? 1.0 : 0.0;    // roofed: less grows and less blows in than outside

	float n_large = texture(noise_tex, p * 0.06).r;
	float n_fine = texture(noise_tex, p * 0.55 + vec2(0.3, 0.6)).r;
	float n_wet = texture(noise_tex, p * 0.11 + vec2(0.71, 0.13)).r;
	float n_drift = texture(noise_tex, p * 0.19 + vec2(0.52, 0.21)).r;
	float edge = min(min(p.x - room_rect.x, room_rect.z - p.x), min(p.y - room_rect.y, room_rect.w - p.y));
	float near_wall = 1.0 - smoothstep(0.0, 1.0, edge);

	// How high the water would stand here, on the scale of the tiles' own
	// height below: 0 the bottom of a joint, about 0.7 the face of a tile.
	float level = smoothstep(0.5, 0.74, n_wet) * wet_amount * 0.75;
	for (int i = 0; i < 6; i++) {
		if (puddles[i].z > 0.0) {
			float r = length((p - puddles[i].xy) / puddles[i].zw) + (n_fine - 0.5) * 0.5;
			level = max(level, 1.2 * (1.0 - smoothstep(0.4, 1.3, r)));
		}
	}
	level *= step(0.5, n.y);

	vec3 wave = vec3(0.0);
	if (level > 0.05) {
		wave.xy = film_slope(p, TIME, n_fine, 0.012 + draught * 0.035);
		for (int i = 0; i < 6; i++) {
			if (ripples[i].z >= 0.0) {
				wave += ring_train(p - ripples[i].xy, ripples[i].z, ripples[i].w * 0.55);
			}
		}
		if (spring.z > 0.0) {
			vec2 d = p - spring.xy;
			float r = max(length(d), 0.004);
			float turn = r * 88.0 - TIME * 15.0;
			wave += vec3(d / r * cos(turn), sin(turn)) * exp(-r * 4.2) * spring.z * 0.4;
		}
		// Looking down through a tilted skin, the tile below shifts.
		tuv -= wave.xy * min(level, 1.0) * 0.045 / tex_size;
	}

	vec3 col = texture(albedo_tex, tuv).rgb * tint;
	vec2 nrg = texture(normal_tex, tuv).rg;
	vec3 arm = texture(arm_tex, tuv).rgb;

	// No two tiles lie quite level, and some have broken in two.
	float bed = 0.62 * smoothstep(0.6, 0.95, arm.r) + n_fine * 0.12;
	vec2 lean = vec2(0.0);
	if (tiles.x > 0.0 && n.y > 0.5) {
		vec2 g = tuv * tiles.x - tiles.yz;
		vec2 id = floor(g);
		vec2 at = g - id - 0.5;
		vec4 h = dice(id);
		float cut = dot(at, vec2(cos(h.z * 6.283), sin(h.z * 6.283))) - (h.w - 0.5) * 0.5 + (n_fine - 0.5) * 0.3;
		float broken = step(0.56, h.x);
		h = mix(h, h.wxyz, step(0.0, cut) * broken);
		float soft = fwidth(tuv.x + tuv.y) * tiles.x;
		float crack = broken * (1.0 - smoothstep(0.006, 0.02 + soft, abs(cut))) * (1.0 - smoothstep(0.04, 0.25, soft));
		float joint = smoothstep(0.012, 0.04, 0.5 - max(abs(at.x), abs(at.y)));
		lean = (h.xy - 0.5) * 0.09;
		bed = (0.5 + 0.34 * h.w + dot(at, lean) * 2.5 + (n_fine - 0.5) * 0.12) * min(smoothstep(0.7, 0.92, arm.r), joint) * (1.0 - crack);
		col = mix(col, vec3(dot(col, vec3(0.3, 0.59, 0.11))), 0.35) * (0.9 + 0.6 * h.y) * (1.0 - 0.6 * crack);
	}

	float grow = n_large + near_wall * 0.16 + (1.0 - arm.r) * mix(0.2, 1.1, kept) + (n_fine - 0.5) * 0.4 * kept;
	float from = 0.68 - moss_amount * 0.3 + kept * 0.17;
	float moss = smoothstep(from, from + mix(0.16, 0.09, kept), grow);
	col = mix(col, texture(moss_albedo, tuv * 1.7).rgb * 0.5, moss * 0.8);

	// Leaf litter: the scan's own brightness breaks up the edge of each drift.
	vec3 lit_col = texture(litter_albedo, tuv * 1.25).rgb;
	float lum = dot(lit_col, vec3(0.33));
	float drift = n_drift * 0.62 + n_fine * 0.2 + near_wall * mix(0.26, 0.34, kept) + (lum - 0.2) * 0.5;
	float bank = 0.66 - litter_amount * 0.34 + kept * 0.09;
	float litter = smoothstep(bank, bank + 0.08, drift);
	col = mix(col, lit_col * litter_tint, litter);
	nrg = mix(nrg, texture(litter_normal, tuv * 1.25).rg, litter);
	bed += litter * 0.35 + moss * 0.1;

	// The joints fill first, then the sunk tiles; what is just above the water
	// has drawn it up and is dark with it.
	float depth = level - bed;
	float grain = fwidth(depth);
	float pool = smoothstep(0.0, 0.025 + grain, depth) * step(0.001, level);
	float damp = smoothstep(-0.42, -0.02, depth) * smoothstep(0.03, 0.2, level);
	col *= mix(1.0, 0.5, damp);
	col *= mix(vec3(1.0), exp(-max(depth, 0.0) * murk) * (1.0 + wave.z * 1.6), pool);

	vec3 m = normal_from_rg(nrg, 1.0 + damp * 0.4);
	m.xy += vec2(-lean.x, lean.y) * (1.0 - litter);
	vec3 bumped = normalize(t * m.x + b * m.y + n * m.z);
	// The water's lip: where it stops it bends down to the tile, and that bend
	// is what draws its outline.
	vec3 px = dFdx(wpos);
	vec3 py = dFdy(wpos);
	vec3 r1 = cross(py, n);
	vec3 r2 = cross(n, px);
	float det = dot(px, r1);
	vec3 rise = sign(det) * (dFdx(depth) * r1 + dFdy(depth) * r2) / max(abs(det), 1e-7);
	float lip = pool * (1.0 - smoothstep(0.03, 0.1 + grain, depth)) * (1.0 - smoothstep(0.08, 0.3, grain));
	rise *= lip * 0.3 / max(length(rise), 0.5);       // more than this and every pool wears a white rim
	bumped = normalize(mix(bumped, vec3(-wave.x - rise.x, 1.0, -wave.y - rise.z), pool));
	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);

	float contact = mix(0.5, 1.0, smoothstep(0.0, 0.55, edge));
	ALBEDO = col * contact;
	ROUGHNESS = mix(mix(arm.g * base_roughness, 0.27, damp), 0.09, pool);
	AO = mix(arm.r, 1.0, pool) * contact;
	AO_LIGHT_AFFECT = 0.5;
	SPECULAR = mix(mix(0.45, 0.65, damp), 1.0, pool);
	if (pool > 0.01 && torch_at.w > 0.0) {
		vec3 eye = (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz;
		float grazing = 1.0 - clamp(dot(eye, bumped), 0.0, 1.0);
		EMISSION = mirror(wpos, reflect(-eye, bumped)) * (0.045 + 0.955 * grazing * grazing * grazing * grazing) * pool;
	}
	IRRADIANCE = indoors ? shell_light_at(UV2, n, bumped) : vec4(0.0);
}
