shader_type spatial;
render_mode cull_disabled;
// The apartment's paper, plaster, brick and boards (tools/models/living_shell.py), painted by
// position: the ward's recipe (ward_shell.gdshader) with wallpaper for paint. Rain comes in at
// the south-east corner of the living room and at the far end of the hall; the rest is dry.
// Vertex colour: r what it is (0 distemper, 1 the family's paper, 2 plaster, 3 lath, 4 the dark
// behind, 5 painted board, 6 floorboard, 7 brick, or under the floor a joist, 8 older paper),
// g torn edge, b a number of its own, a how far it has lifted, or for a board how much it is walked.

#include "res://src/shaders/baked.gdshaderinc"
#include "res://src/shaders/planar.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D paint_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D paint_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D stone_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D stone_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D moss_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D craze_tex : repeat_enable, filter_linear_mipmap_anisotropic;          // cracks, order of falling, chips
uniform sampler2D craze_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform float room_top = 6.2;
uniform float room_floor = 3.2;
uniform sampler2D plank_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D plank_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform float gain = 1.0;
uniform float plain = 0.86;            // how far fifty years have bleached the print out of the last paper

uniform sampler2D paper_top : source_color, repeat_enable, filter_linear_mipmap_anisotropic;   // the roses
uniform sampler2D paper_old : source_color, repeat_enable, filter_linear_mipmap_anisotropic;   // left half stripes, right half newspaper
const vec3 PAINT_MEAN = vec3(0.242, 0.371, 0.357);
const float HALL = 8.0;              // north of this z is the hall
const vec3 STONE_MEAN = vec3(0.060, 0.050, 0.042);

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

// How wet this spot has been. Living room: the corner by the broken window, from the ceiling
// down; the sill; the boards under it. Hall: under the hole at its far end. A little by the east sill.
float rained(vec3 w) {
	if (w.z < HALL) {
		return 1.0 - smoothstep(0.55, 2.5, length((w.xz - vec2(14.7, 6.4)) * vec2(0.95, 0.9)));
	}
	vec2 q = (w.xz - vec2(15.75, 13.75)) * vec2(0.85, 1.0);
	float high = smoothstep(room_floor + 0.2, room_top - 0.3, w.y);
	float corner = 1.0 - smoothstep(0.35, mix(1.5, 2.3, high), length(q));
	float sill = (1.0 - smoothstep(0.55, 1.05, abs(w.x - 14.35))) * smoothstep(12.7, 13.7, w.z) * (1.0 - smoothstep(room_floor + 0.5, room_floor + 0.95, w.y));
	float east = (1.0 - smoothstep(0.4, 0.9, abs(w.z - 10.9))) * smoothstep(15.5, 15.85, w.x) * (1.0 - smoothstep(room_floor + 0.5, room_floor + 0.8, w.y)) * 0.6;
	return max(corner, max(sill, east));
}

// The pattern of a scan around 1, with some of its colour kept.
vec3 pattern(vec3 scan, vec3 mean, float colour) {
	vec3 p = scan / mean;
	return mix(vec3(dot(p, vec3(0.3, 0.59, 0.11))), p, colour);
}

void fragment() {
	vec4 vcol = clamp(COLOR, 0.0, 1.0);      // on a sliver seen edge-on the card overshoots: white dashes
	vec3 n = normalize(FRONT_FACING ? wnrm : -wnrm);
	int kind = int(vcol.r * 8.0 + 0.5);
	float edge = vcol.g;
	float torn = smoothstep(0.86, 0.96, edge) * float(kind != 1 && kind != 8);       // on the broken side itself
	float own = vcol.b;
	float lift = vcol.a;
	vec2 p;
	vec3 t;
	vec3 b;
	planar_frame(n, wpos, p, t, b);
	if (kind == 1 || kind == 8) {      // what grew on paper went with it when it curled
		p = UV + vec2(floor(wnrm.x * 1.5 + wnrm.z * 3.0) * 2.3, 0.0);
	}
	p.x += floor(dot(wpos, t.zyx) * 0.5) * 0.73 * float(kind != 1 && kind != 8);     // no two walls start alike
	vec3 noise = vec3(texture(noise_tex, p * 0.09 + 0.31).r, texture(noise_tex, p * 0.43 + 0.17).r, texture(noise_tex, p * 2.3).r);
	float grit = texture(noise_tex, p * 11.0).r;
	// Water runs down a wall and spreads across a ceiling.
	bool over = abs(n.y) > 0.6;
	float high = 1.0 - smoothstep(0.0, 1.3, room_top - wpos.y);
	float low = (1.0 - smoothstep(0.02, 0.6, wpos.y - room_floor)) * 0.35;
	float rain = rained(wpos);
	float run = over ? noise.y : texture(noise_tex, p * vec2(0.62, 0.05) + 0.71).r * 0.65 + texture(noise_tex, p * vec2(2.3, 0.11) + 0.13).r * 0.35;
	// A wall is wet where something above it leaks, not all along: a few runs, dying out as they go down.
	float leak = rain;
	float fade = 0.35 + 0.65 * smoothstep(2.4, 0.2, room_top - wpos.y + (noise.y - 0.5) * 2.0);
	float wet = smoothstep(0.45, 0.68, run * 0.72 + noise.x * 0.28 + (over ? 0.0 : high * 0.05 + low * 0.13)) * (0.6 + 0.7 * noise.y);
	wet = clamp(wet * max(leak * mix(fade, 1.0, 0.5), low * 0.6) + smoothstep(0.45, 1.0, rain + (noise.x - 0.5) * 0.8 + (noise.y - 0.5) * 0.22) * 0.55, 0.0, 1.0);

	vec3 m;
	vec3 col;
	float rough;
	vec2 cq = p / 0.8;
	vec3 cz = texture(craze_tex, cq).rgb;
	float close = clamp(1.4 - (length(dFdx(p)) + length(dFdy(p))) / 0.006, 0.0, 1.0);
	bool hall = wpos.z < HALL;
	if (kind == 0) {
		// Distemper: chalk and size, brushed on every spring, grey with fifty years of nobody.
		vec3 scan = pattern(texture(paint_albedo, p / 2.1).rgb, PAINT_MEAN, 0.06);
		m = normal_from_rg(texture(paint_normal, p / 2.1).rg, 1.1);
		float tone = smoothstep(0.36, 0.66, noise.x * 0.5 + noise.y * 0.5);
		col = mix(vec3(0.225, 0.208, 0.168), vec3(0.335, 0.316, 0.262), tone) * mix(vec3(1.0), scan * scan, 0.7) * (0.88 + 0.24 * own);
		float chip = smoothstep(-0.03, 0.03, 0.03 + 0.42 * edge * (0.45 + noise.y) + 0.45 * smoothstep(0.56, 0.74, noise.y * 0.7 + noise.z * 0.3) - cz.g);
		col = mix(col, vec3(0.30, 0.272, 0.21) * (0.7 + 0.5 * noise.z), chip * 0.8);
		col *= 1.0 - 0.55 * cz.r * close * (1.0 - chip);
		m.xy += (texture(craze_normal, cq).rg * 2.0 - 1.0) * 1.3;
		col = mix(col, vec3(0.24, 0.215, 0.165), 0.7 * torn);
		rough = 0.93;
		if (!FRONT_FACING) {
			col = vec3(0.265, 0.235, 0.185) * (0.7 + 0.5 * noise.z);
		}
	} else if (kind == 1 || kind == 8) {
		// Paper. Its own coordinates (metres along the wall, and down it) go with it when it curls.
		vec2 at = vec2(UV.x, UV.y);
		vec3 ink;
		if (kind == 1) {
			ink = texture(paper_top, at / 0.27 + vec2(0.0, floor(own * 7.0) * 0.5)).rgb * vec3(0.70, 0.63, 0.545);
			ink = hall ? ink * vec3(0.84, 0.86, 0.82) : ink;
			// Bleached: the reds went first.
			float sun = smoothstep(0.25, 0.75, noise.x * 0.6 + noise.y * 0.4);
			ink = mix(ink, vec3(dot(ink, vec3(0.3, 0.59, 0.11))) * vec3(1.08, 1.0, 0.80), 0.20 + 0.30 * sun);
			ink = mix(ink, vec3(0.268, 0.236, 0.176) * (0.86 + 0.28 * noise.y), plain);
		} else {
			bool news = own > 0.5;
			vec2 cell = news ? vec2(at.x / 0.30, at.y / 0.60) : vec2(at.x / 0.26, at.y / 0.52);
			vec2 half_ = vec2(clamp(fract(cell.x), 0.004, 0.996) * 0.5 + (news ? 0.5 : 0.0), cell.y + (news ? floor(cell.x) * 0.37 : 0.0));      // no sheet hangs level with the next
			ink = textureGrad(paper_old, half_, dFdx(cell) * vec2(0.5, 1.0), dFdy(cell) * vec2(0.5, 1.0)).rgb;
			// Fifty years behind the other paper took the green out of it; newsprint went grey.
			float lum = dot(ink, vec3(0.3, 0.59, 0.11));
			ink = mix(ink, lum * (news ? vec3(1.06, 1.0, 0.88) : vec3(1.12, 1.0, 0.80)), 0.72) * 0.92;
			// Paste, and the pulp of what was torn off it.
			ink = mix(ink, vec3(0.30, 0.268, 0.205), smoothstep(0.50, 0.62, noise.y * 0.6 + noise.z * 0.4) * 0.65);
		}
		float fibre = texture(noise_tex, at * vec2(38.0, 9.0)).r;
		// Real walls are not cloudy: what fifty years did to them has edges. The scan of an old painted wall brings
		// its scuffs, runs and pits; noise only shifts the whole a little.
		vec3 scuffs = clamp(pattern(texture(paint_albedo, p / 1.55 + 0.37).rgb, PAINT_MEAN, 0.0), 0.35, 1.7);
		vec3 pits = clamp(pattern(texture(paint_albedo, p.yx / 0.43).rgb, PAINT_MEAN, 0.0), 0.5, 1.5);
		col = ink * (0.76 + 0.16 * noise.y) * (0.93 + 0.14 * own) * (0.90 + 0.20 * fibre) * mix(vec3(1.0), scuffs, 0.55) * mix(vec3(1.0), pits, 0.30 * close);
		m = normal_from_rg(texture(paint_normal, p / 1.55 + 0.37).rg, 0.55);
		// The plaster's unevenness and the paste's blisters come through it.
		m.xy += (texture(stone_normal, p / 0.8).rg * 2.0 - 1.0) * 0.30;
		float hill = texture(noise_tex, p * 1.9).r;
		m.xy += vec2(texture(noise_tex, p * 1.9 + vec2(0.006, 0.0)).r - hill, texture(noise_tex, p * 1.9 + vec2(0.0, 0.006)).r - hill) * 1.1;
		// Browned at every edge, foxed, greasy where hands and heads were.
		col *= mix(vec3(1.0), vec3(0.62, 0.50, 0.34), smoothstep(0.05, 0.75, edge + (noise.z - 0.5) * 0.35) * 0.75);
		// Foxing comes in swarms, most of it no bigger than a match head.
		float fox = smoothstep(0.60, 0.70, texture(noise_tex, p * 19.0).r * 0.55 + texture(noise_tex, p * 7.3).r * 0.25 + grit * 0.20) * smoothstep(0.50, 0.68, noise.x * 0.7 + noise.y * 0.3);
		col = mix(col, col * vec3(0.66, 0.50, 0.33), fox * 0.7);
		if (!hall && kind == 1) {
			// What fifty suppers did to the wall by the stove.
			float grease = (1.0 - smoothstep(0.3, 1.5, length(vec2(wpos.z - 9.5, wpos.y - room_floor - 1.35)))) * smoothstep(14.9, 15.6, wpos.x);
			col *= mix(vec3(1.0), vec3(0.50, 0.38, 0.23), grease * (0.5 + 0.6 * noise.y));
			// And above the sofa, where four heads leant.
			float heads = (1.0 - smoothstep(0.05, 0.26, abs(wpos.y - room_floor - 0.98))) * smoothstep(0.42, 0.62, texture(noise_tex, vec2(wpos.z * 0.9, 0.3)).r) * step(wpos.x, 9.3) * (1.0 - smoothstep(0.75, 1.0, abs(wpos.z - 10.35)));
			col *= 1.0 - 0.30 * heads;
		}
		rough = 0.90;
		if (!FRONT_FACING) {
			// The back of it: grey pulp, old paste in brushstrokes, a skin of plaster it took along.
			float brush = texture(noise_tex, UV * vec2(5.0, 11.0)).r;
			col = mix(vec3(0.235, 0.202, 0.148), vec3(0.300, 0.270, 0.212), smoothstep(0.3, 0.7, brush * 0.35 + noise.y * 0.65)) * (0.80 + 0.25 * noise.z) * (0.88 + 0.24 * fibre);
			rough = 0.95;
		}
	} else if (kind == 7 && wpos.y > room_floor) {
		// Brick and the lime it was laid in, grey with dust, the odd one burnt dark.
		vec3 scan = pattern(texture(stone_albedo, p / 0.7).rgb, STONE_MEAN, 0.4);
		m = normal_from_rg(texture(stone_normal, p / 0.7).rg, 1.0);
		col = mix(vec3(0.090, 0.044, 0.030), vec3(0.175, 0.088, 0.056), own) * mix(vec3(1.0), scan, 0.7) * (0.75 + 0.5 * noise.z);
		col = mix(col, vec3(0.25, 0.225, 0.175), smoothstep(0.50, 0.66, noise.z * 0.6 + grit * 0.4) * 0.65);
		rough = 0.95;
	} else if (kind == 2 || kind == 4) {
		// Brown coat: sand, lime and whatever was in the bucket.
		vec3 scan = pattern(texture(stone_albedo, p / 1.1).rgb, STONE_MEAN, 0.5);
		m = normal_from_rg(texture(stone_normal, p / 1.1).rg, 0.8);
		m.xy += (texture(stone_normal, p.yx / 0.37).gr * 2.0 - 1.0) * vec2(1.0, -1.0) * 0.55;
		m.xy += (texture(noise_tex, p * 13.0).r - texture(noise_tex, p * 13.0 + vec2(0.012, 0.0)).r) * vec2(5.0, 4.0) * close;
		col = mix(vec3(0.15, 0.132, 0.104), vec3(0.232, 0.208, 0.166), noise.y) * mix(vec3(1.0), scan, 0.75);
		col *= over && kind == 2 ? 1.35 : 1.0;           // a ceiling keeps a skin of lime where the distemper went
		col *= mix(1.0, 0.45 + smoothstep(0.3, 0.7, grit), torn);
		m.xy += (vec2(grit, noise.z) - 0.5) * 3.0 * torn;
		col *= kind == 4 ? 0.14 : 1.0;
		if (kind == 4 && wpos.y < room_floor) {
			// Under the boards: ash and sand, tipped in to deaden the floor, wet through now.
			float lump = texture(noise_tex, p * 2.3).r * 0.5 + texture(noise_tex, p * 9.0).r * 0.35 + grit * 0.25;
			col = mix(vec3(0.010, 0.008, 0.007), vec3(0.044, 0.036, 0.027), smoothstep(0.35, 0.85, lump));
			m.x += (texture(noise_tex, p * 9.0).r - texture(noise_tex, p * 9.0 + vec2(0.02, 0.0)).r) * 9.0 * close;
			m.y += (texture(noise_tex, p * 9.0).r - texture(noise_tex, p * 9.0 + vec2(0.0, 0.02)).r) * 9.0 * close;
		}
		rough = 0.95;
	} else if (kind == 6) {
		// A deal floorboard: varnish long gone, grey where only air got at it, black where rain did,
		// and polished again down the one way it is still walked.
		vec2 bq = vec2(UV.x + own * 7.0, UV.y * 0.42 + own * 3.0);
		vec2 sq = bq.yx / 0.62;
		if (!hall) {      // oak blocks: each cut from the middle of one plank of the scan, not across two
			sq.y = (floor(own * 12.99) + 0.16 + 0.68 * clamp(UV.x / 0.07, 0.0, 1.0)) / 13.0;
		}
		vec3 scan = texture(plank_albedo, sq).rgb;
		m = normal_from_rg(texture(plank_normal, sq).gr, 0.9);
		float g1 = texture(noise_tex, vec2(UV.x * 21.0, UV.y * 0.55) + own * 9.0).r;
		float g2 = texture(noise_tex, vec2(UV.x * 120.0, UV.y * 1.9) + own * 5.0).r;
		float lum = dot(scan, vec3(0.3, 0.59, 0.11));
		col = mix(vec3(lum) * vec3(1.10, 0.98, 0.84), scan, 0.55) * (0.45 + 0.75 * g1 + 0.45 * (g2 - 0.5)) * (0.72 + 0.6 * own) * vec3(0.92, 0.86, 0.76);
		m.x += (g2 - 0.5) * 0.7 * close;
		float dust = smoothstep(0.35, 0.65, noise.y * 0.6 + noise.x * 0.4) * (1.0 - lift);
		col = mix(col, vec3(0.150, 0.140, 0.118) * (0.8 + 0.4 * grit), dust * 0.42 * (1.0 - rain));
		col = mix(col, col * vec3(1.28, 1.16, 0.98) + vec3(0.012, 0.009, 0.005), lift * 0.75);
		// Nails, two to a joist, each with its little rust.
		vec2 on = hall ? vec2(wpos.z - 4.6, wpos.x - 10.32) : vec2(wpos.x - 9.1, wpos.z - 8.02);
		vec2 nail = vec2(abs(fract(on.x / 0.128) - 0.5) - 0.32, fract(on.y / 0.44 + 0.5) - 0.5) * vec2(0.128, 0.44);
		float nd = length(nail);
		if (hall) {
			col = mix(col, vec3(0.045, 0.026, 0.016), smoothstep(0.016, 0.003, nd + (grit - 0.5) * 0.008) * 0.75);
			col = mix(col, vec3(0.030, 0.026, 0.022), smoothstep(0.0042, 0.003, nd));
		} else {
			// Varnish that outlasted the family: amber where nothing touched it, rubbed off down the way they walked.
			float coat = (1.0 - smoothstep(0.25, 0.85, lift + (noise.y - 0.5) * 0.7)) * (1.0 - rain);
			col = mix(col, col * vec3(1.05, 0.72, 0.42), coat * 0.75) * (1.0 - 0.45 * smoothstep(0.3, 0.6, edge));
		}
		col *= mix(1.0, 0.30, smoothstep(0.35, 0.95, rain + (g1 - 0.5) * 0.7));
		col *= mix(1.0, 0.45 + 0.5 * g2, torn);
		rough = mix(0.9, 0.50, lift * 0.8);
	} else {
		// Sawn wood, its grain along UV's second axis.
		float g1 = texture(noise_tex, vec2(UV.x * 26.0, UV.y * 0.7) + own * 9.0).r;
		float g2 = texture(noise_tex, vec2(UV.x * 90.0, UV.y * 2.1) + own * 5.0).r;
		col = mix(vec3(0.060, 0.046, 0.034), vec3(0.195, 0.160, 0.122), smoothstep(0.3, 0.7, g1 * 0.6 + g2 * 0.4)) * (0.65 + 0.6 * own);
		if (kind == 5) {
			// Skirting and frames: cream once. The paint cracked along the grain and across it, and came off scale by scale.
			vec2 fq = vec2(UV.x * 1.9, UV.y * 0.85) + own * 3.0;
			vec3 fz = texture(craze_tex, fq).rgb;
			float bare = texture(noise_tex, vec2(UV.x * 2.6, UV.y * 0.9) + own * 5.0).r * 0.62 + noise.y * 0.22 + g1 * 0.16;
			float gone = smoothstep(0.44, 0.66, bare - 0.05 * own + 0.12 * rain) * 1.15 - fz.g;
			float soft = max(fwidth(gone), 0.03);
			float paint = 1.0 - smoothstep(-soft, soft, gone);
			vec3 coat = vec3(0.300, 0.283, 0.228) * (0.62 + 0.30 * noise.y + 0.10 * g2);
			coat *= 1.0 - 0.45 * fz.r * clamp(1.4 - (length(dFdx(UV)) + length(dFdy(UV))) / 0.003, 0.0, 1.0);
			col = mix(col * 1.15, coat, paint);
			col *= 1.0 - 0.30 * paint * (1.0 - smoothstep(0.0, 0.10 + soft, -gone)) * close;      // the lifted rim of each scale
		}
		col *= kind == 7 ? mix(0.55, 0.3, rain) : 1.0;
		m = vec3((g2 - 0.5) * 0.9, 0.0, 1.0);
		rough = 0.9;
	}

	// Water carried dirt, lime and rust with it and left them at its edges.
	float tide = smoothstep(0.08, 0.3, wet) * smoothstep(0.7, 0.35, wet);
	col *= mix(vec3(1.0), vec3(0.92, 0.79, 0.59), tide * (0.25 + 0.6 * noise.y));
	col *= mix(vec3(1.0), vec3(0.5, 0.48, 0.38), wet * 0.85);
	rough = mix(rough, 0.45, wet * 0.6 * (1.0 - torn));
	// Green film first, then moss, only where the water stays. A ceiling grows black mould instead.
	float green = smoothstep(0.46, 0.9, wet * 0.8 + (noise.y - 0.5) * 0.7 + noise.x * 0.32) * float(kind < 3 || kind == 8);
	col = mix(col, over ? col * vec3(0.32, 0.31, 0.26) : col * vec3(0.52, 0.51, 0.36) + vec3(0.010, 0.0100, 0.005), green * 0.62 * (1.0 - 0.5 * torn));
	// Mould starts as pinpricks at the edge of the damp and runs together in the middle of it.
	float colony = smoothstep(0.30, 1.10, wet * 0.85 + rain * 0.45 + (noise.x - 0.5) * 0.55) * float(kind < 3 || kind == 8);
	float speck = texture(noise_tex, p * 5.3 + 0.4).r * 0.22 + texture(noise_tex, p * 24.0).r * 0.46 + texture(noise_tex, p * 57.0).r * 0.32;
	float mould = smoothstep(0.64 - 0.13 * colony, 0.72 - 0.12 * colony, speck) * smoothstep(0.0, 0.25, colony);
	col *= mix(vec3(1.0), vec3(0.27, 0.275, 0.245), mould * 0.80) * (1.0 - 0.10 * colony);
	float tuft = dot(texture(moss_albedo, p / 0.31).rgb, vec3(0.33));
	float bed = (wet * 0.5 + rain * 0.16 + smoothstep(0.3, 0.7, edge) * 0.10 * rain) * float((!over && (kind < 3 || kind == 8)) || kind == 6);
	bool underfoot = kind == 6 || (kind == 4 && wpos.y < room_floor);
	if (underfoot) {      // on the boards it lies in carpets, with bare black wood between
		bed = rain * 0.70 - 0.06 + (smoothstep(0.42, 0.58, noise.x) - 0.35) * 0.42 * rain;
	}
	if (!underfoot && !over) {      // on a wall there is nothing for it to hold but the ledges and the torn edges down low
		bed *= 0.25 + 0.75 * max(clamp(n.y * 3.0, 0.0, 1.0), smoothstep(1.0, 0.15, wpos.y - room_floor));
	}
	float moss = smoothstep(0.42, 0.72, bed + (noise.z - 0.5) * 0.6 + (tuft - 0.16) * 1.5 + (noise.y - 0.5) * 0.5);
	moss *= smoothstep(0.03, 0.26, bed);      // the scan's own light and dark must not grow any where it is dry
	col = mix(col, mix(vec3(0.024, 0.026, 0.012), vec3(0.078, 0.078, 0.034), smoothstep(0.05, 0.42, tuft + (noise.z - 0.5) * 0.35)) * (underfoot ? 1.5 : 1.0), moss * 0.9);
	rough = mix(rough, 0.97, moss);
	m.xy *= 1.0 - 0.45 * moss;

	m.xy *= min(1.0, 0.8 / max(length(m.xy), 0.001));
	vec3 bumped = normalize(t * m.x + b * m.y + n * max(m.z, 0.25));
	if (kind == 6) {
		rough = mix(rough, 0.30, smoothstep(0.55, 1.0, rain + (noise.z - 0.5) * 0.8) * (1.0 - moss));      // it has not dried since the last rain
	}
	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);
	ALBEDO = col * gain;
	ROUGHNESS = clamp(rough, 0.08, 1.0);
	SPECULAR = 0.35;
	AO = 1.0 - 0.5 * smoothstep(0.3, 0.7, edge) * (1.0 - lift) * (1.0 - torn);
	AO_LIGHT_AFFECT = 0.5;
	IRRADIANCE = air_light_at(wpos + n * 0.02, bumped);
}
