shader_type spatial;
render_mode cull_disabled;
// The bedroom of the flat (tools/models/bed_shell.py): plaster, four papers over it, a
// ceiling half down, floorboards. The ward's recipe (ward_shell.gdshader), painted by
// position; the water comes from one corner of the roof and from the window.
// Vertex colour: r what it is (0 ceiling paint, 1 paper, 2 plaster coat, 3 lath, 4 the dark
// behind, 6 floorboard, 7 joist), g torn edge, b a number of its own (paper: a quarter for
// each layer, oldest first), a how far lifted, or for a board how much it has been walked.
// A paper's UV is where on the wall it was hung, in metres, so what hangs loose keeps its print.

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
uniform sampler2D print_old : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D print_mid : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D print_new : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform float gain = 1.0;

const vec3 PAINT_MEAN = vec3(0.242, 0.371, 0.357);
const vec3 STONE_MEAN = vec3(0.060, 0.050, 0.042);
const vec2 LEAK = vec2(15.9, -0.8);
const float ROLL = 0.53;

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

// How wet this spot has been: rain through the north-east corner of the roof, down both
// walls beside it and onto the boards; and what ran off the window, down the wall below it.
float rained(vec3 w) {
	vec2 q = (w.xz - LEAK) / vec2(1.95, 1.45);
	float corner = 0.52 * (1.0 - smoothstep(0.35, 1.35, length(q)));      // damp, not a hole
	float under = 1.0 - smoothstep(0.62, 1.10, abs(w.x - 13.0));
	float sill = under * (1.0 - smoothstep(-0.70, -0.45, w.z)) * (1.0 - smoothstep(3.75, 4.05, w.y));
	float jambs = (1.0 - smoothstep(0.05, 0.30, abs(abs(w.x - 13.0) - 0.74))) * (1.0 - smoothstep(-0.74, -0.6, w.z)) * (1.0 - smoothstep(5.2, 5.6, w.y));
	return max(corner, max(sill * 0.9, jambs * 0.45));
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
	float torn = smoothstep(0.86, 0.96, edge);       // on the broken side itself
	float own = vcol.b;
	float lift = vcol.a;
	vec2 p;
	vec3 t;
	vec3 b;
	planar_frame(n, wpos, p, t, b);
	p.x += floor(dot(wpos, t.zyx) * 0.5) * 0.73;     // no two walls start alike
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
	wet = clamp(wet * max(leak * mix(fade, 1.0, 0.5), low * 0.6) + smoothstep(0.5, 1.0, rain + (noise.y - 0.5) * 0.9) * 0.55, 0.0, 1.0);

	vec3 m;
	vec3 col;
	float rough;
	vec2 cq = p / 0.8;
	vec3 cz = texture(craze_tex, cq).rgb;
	float close = clamp(1.4 - (length(dFdx(p)) + length(dFdy(p))) / 0.006, 0.0, 1.0);
	if (kind == 1) {
		int layer = int(own * 4.0);
		float mine = fract(own * 4.0);
		vec2 q = vec2(UV.x, -UV.y) / ROLL;
		vec3 print = layer == 2 ? texture(print_new, q).rgb : (layer == 1 ? texture(print_mid, q).rgb : texture(print_old, q).rgb);
		// Printed in distemper: it has rubbed and bled away in clouds, and in places there is only the ground left.
		vec3 ground = layer == 2 ? textureLod(print_new, q, 7.0).rgb : (layer == 1 ? textureLod(print_mid, q, 7.0).rgb : textureLod(print_old, q, 7.0).rgb);
		print = mix(print, ground, 0.30 + 0.62 * smoothstep(0.40, 0.62, noise.x * 0.45 + noise.y * 0.55));
		m = normal_from_rg(texture(paint_normal, p / 2.1).rg, layer == 2 ? 0.55 : 0.35);
		m.xy += (texture(noise_tex, UV * 19.0).r - texture(noise_tex, UV * 19.0 + vec2(0.012, 0.0)).r) * vec2(2.4, 2.0) * close;     // rag paper, not card
		// Bleached where the window reached it; its own strip a little darker or lighter than the next.
		float grey = dot(print, vec3(0.3, 0.59, 0.11));
		float bleach = 0.34 + 0.45 * smoothstep(0.38, 0.62, noise.x * 0.6 + noise.y * 0.4);
		// Where a picture hung over the big bed the roses are as they were bought.
		vec2 frame = abs(vec2(wpos.z - 2.30, wpos.y - room_floor - 1.70)) - vec2(0.235, 0.185);
		float hung = (1.0 - smoothstep(-0.004, 0.006, max(frame.x, frame.y))) * (1.0 - step(10.2, wpos.x)) * float(layer == 2);
		float smoke = smoothstep(0.05, 0.0, abs(max(frame.x, frame.y))) * (1.0 - step(10.2, wpos.x)) * float(layer == 2);
		col = mix(print, vec3(grey) * vec3(1.05, 1.0, 0.86), bleach * (1.0 - hung));
		col *= (0.80 + 0.22 * mine) * (0.72 + 0.42 * noise.y) * mix(0.86, 1.05, hung);
		col *= 1.0 - 0.22 * smoke;
		col *= mix(1.0, 0.70 + 0.5 * cz.b, 0.5);
		// Foxing, and the brown a wall sweats out through its paper.
		float fox = smoothstep(0.60, 0.74, noise.z * 0.62 + grit * 0.38);
		col = mix(col, col * vec3(0.72, 0.54, 0.34), fox * (0.25 + 0.6 * smoothstep(0.4, 0.65, noise.y)));
		col *= mix(vec3(1.0), vec3(0.62, 0.50, 0.35), smoothstep(0.42, 0.68, noise.y * 0.55 + noise.x * 0.45) * 0.85);
		// Lamp smoke high up, hands and beds low down, and fifty years of dust gone brown over all of it.
		float reek = smoothstep(0.95, 0.02, room_top - wpos.y + (noise.x - 0.5) * 1.1);
		float low_ = smoothstep(0.80, 0.0, wpos.y - room_floor + (noise.y - 0.5) * 0.7);
		col *= mix(vec3(1.0), vec3(0.50, 0.43, 0.33), reek) * mix(vec3(1.0), vec3(0.58, 0.50, 0.38), low_);
		col = mix(col, vec3(dot(col, vec3(0.3, 0.59, 0.11))) * vec3(1.03, 1.0, 0.90), 0.38);
		col *= vec3(0.80, 0.745, 0.625) * mix(1.0, 0.70 + 0.55 * smoothstep(0.25, 0.7, noise.x), 0.8);
		// Drops that ran, dried, and ran again: narrow brown tracks from the ceiling down, some all the way.
		float track = smoothstep(0.60, 0.70, texture(noise_tex, vec2(p.x * 3.7, p.y * 0.045) + 0.37).r) * (1.0 - smoothstep(0.3, 2.6, room_top - wpos.y + (noise.x - 0.5) * 3.0));
		col *= mix(vec3(1.0), vec3(0.60, 0.46, 0.29), track * (0.45 + 0.5 * noise.z));
		float hand = (1.0 - smoothstep(0.02, 0.36, min(abs(wpos.x - 12.80), abs(wpos.x - 11.30)))) * smoothstep(4.35, 4.45, wpos.z) * (1.0 - smoothstep(0.15, 0.55, abs(wpos.y - room_floor - 1.12)));
		col *= mix(vec3(1.0), vec3(0.50, 0.43, 0.34), hand * (0.35 + 0.8 * (noise.y - 0.2)));
		// Its torn edge is bare pulp, pale; dirt lies against the step below it.
		vec3 pulp = vec3(0.30, 0.255, 0.185) * (0.7 + 0.5 * grit);
		col = mix(col, pulp, 0.55 * smoothstep(0.80, 0.95, edge) * (0.4 + 0.6 * noise.z));
		col = mix(col, pulp * 0.8, torn * 0.6);
		rough = 0.90 - 0.10 * mine;
		if (!FRONT_FACING) {
			// The back: brown lining, combed with paste, bits of the old paper still on it.
			float comb = texture(noise_tex, UV * vec2(9.0, 0.8)).r;
			col = mix(vec3(0.150, 0.102, 0.060), vec3(0.300, 0.228, 0.145), smoothstep(0.32, 0.68, comb * 0.55 + noise.z * 0.45));
			col = mix(col, texture(print_mid, q).rgb * 0.8, smoothstep(0.60, 0.64, noise.y * 0.7 + noise.z * 0.3) * 0.8);
			rough = 0.96;
		}
	} else if (kind == 0) {
		// Whitewash gone to bone.
		vec3 scan = pattern(texture(paint_albedo, p / 2.1).rgb, PAINT_MEAN, 0.08);
		m = normal_from_rg(texture(paint_normal, p / 2.1).rg, 1.2);
		float tone = smoothstep(0.36, 0.66, noise.x * 0.5 + noise.y * 0.5);
		col = mix(vec3(0.185, 0.175, 0.145), vec3(0.315, 0.302, 0.255), tone);
		col *= mix(vec3(1.0), scan * scan, 0.8) * (0.86 + 0.28 * own);
		// Chips out of the top coat, most of them near a tear, and an older coat in them.
		float loose = 0.03 + 0.42 * edge * (0.45 + noise.y) + 0.5 * smoothstep(0.54, 0.74, noise.y * 0.7 + noise.z * 0.3) + 0.12 * wet;
		float soft = 0.02 + (length(dFdx(cq)) + length(dFdy(cq))) * 6.0;
		float gone = smoothstep(-soft, soft, loose - cz.g);
		float gx = smoothstep(-soft, soft, loose - texture(craze_tex, cq + vec2(0.0016, 0.0)).g);
		float gy = smoothstep(-soft, soft, loose - texture(craze_tex, cq + vec2(0.0, 0.0016)).g);
		vec3 older = mix(vec3(0.235, 0.205, 0.142), vec3(0.34, 0.325, 0.262), smoothstep(0.4, 0.6, noise.x + (cz.b - 0.5) * 0.3));
		col *= 0.9 + 0.2 * cz.b;
		col = mix(col, older * mix(vec3(1.0), scan, 0.5), gone * 0.85);
		col *= 1.0 - 0.6 * cz.r * close * (1.0 - gone);
		m.xy += (texture(craze_normal, cq).rg * 2.0 - 1.0) * 1.5 * (1.0 - 0.6 * gone);
		m.xy += vec2(gx - gone, gone - gy) * 0.9 * close;
		// Dirt settles along a tear; the broken side itself is chalk under grey dust.
		col *= 1.0 - 0.3 * smoothstep(0.2, 0.7, edge) * (1.0 - lift) * (1.0 - torn);
		col = mix(col, mix(vec3(0.15, 0.135, 0.105), older, cz.b * 0.5 + noise.z * 0.5), 0.75 * torn);
		if (over) {      // lamp smoke, and the brown tide marks of every leak there ever was
			col *= vec3(0.70, 0.635, 0.515) * mix(0.72, 1.12, smoothstep(0.3, 0.7, noise.x));
			float mark = smoothstep(0.50, 0.53, noise.y * 0.6 + noise.x * 0.4) * smoothstep(0.60, 0.54, noise.y * 0.6 + noise.x * 0.4);
			col *= mix(vec3(1.0), vec3(0.66, 0.50, 0.33), mark * 0.8);
		}
		rough = 0.62 + 0.3 * (noise.z - 0.5) + 0.25 * gone + 0.1 * lift;
		if (!FRONT_FACING) {
			// Seen from behind, a tongue of paint shows the plaster dust it took with it.
			col = vec3(0.265, 0.235, 0.185) * (0.7 + 0.5 * noise.z);
			rough = 0.95;
		}
	} else if (kind == 2 || kind == 4) {
		// Brown coat: sand, lime and whatever was in the bucket.
		vec3 scan = pattern(texture(stone_albedo, p / 1.1).rgb, STONE_MEAN, 0.5);
		m = normal_from_rg(texture(stone_normal, p / 1.1).rg, 0.8);
		m.xy += (texture(stone_normal, p.yx / 0.37).gr * 2.0 - 1.0) * vec2(1.0, -1.0) * 0.55;
		m.xy += (texture(noise_tex, p * 13.0).r - texture(noise_tex, p * 13.0 + vec2(0.012, 0.0)).r) * vec2(5.0, 4.0) * close;
		col = mix(vec3(0.15, 0.132, 0.104), vec3(0.232, 0.208, 0.166), noise.y) * mix(vec3(1.0), scan, 0.75);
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
		vec3 scan = texture(plank_albedo, bq.yx / 0.62).rgb;
		m = normal_from_rg(texture(plank_normal, bq.yx / 0.62).gr, 0.9);
		float g1 = texture(noise_tex, vec2(UV.x * 21.0, UV.y * 0.55) + own * 9.0).r;
		float g2 = texture(noise_tex, vec2(UV.x * 120.0, UV.y * 1.9) + own * 5.0).r;
		float lum = dot(scan, vec3(0.3, 0.59, 0.11));
		col = mix(vec3(lum) * vec3(1.05, 1.0, 0.92), scan, 0.35) * (0.45 + 0.75 * g1 + 0.45 * (g2 - 0.5)) * (0.72 + 0.6 * own) * vec3(0.92, 0.86, 0.76);
		m.x += (g2 - 0.5) * 0.7 * close;
		float dust = smoothstep(0.35, 0.65, noise.y * 0.6 + noise.x * 0.4) * (1.0 - lift);
		col = mix(col, vec3(0.150, 0.140, 0.118) * (0.8 + 0.4 * grit), dust * 0.42 * (1.0 - rain));
		col = mix(col, col * vec3(1.28, 1.16, 0.98) + vec3(0.012, 0.009, 0.005), lift * 0.75);
		// Nails, two to a joist, each with its little rust.
		vec2 nail = vec2(abs(fract((wpos.x - 10.1) / 0.137) - 0.5) - 0.32, fract((wpos.z + 0.78) / 0.44 + 0.5) - 0.5) * vec2(0.137, 0.44);
		float nd = length(nail);
		col = mix(col, vec3(0.045, 0.026, 0.016), smoothstep(0.016, 0.003, nd + (grit - 0.5) * 0.008) * 0.75);
		col = mix(col, vec3(0.030, 0.026, 0.022), smoothstep(0.0042, 0.003, nd));
		col *= mix(1.0, 0.30, smoothstep(0.35, 0.95, rain + (g1 - 0.5) * 0.7));
		col *= mix(1.0, 0.45 + 0.5 * g2, torn);
		rough = mix(0.9, 0.50, lift * 0.8);
	} else {
		// Sawn wood, its grain along UV's second axis.
		float g1 = texture(noise_tex, vec2(UV.x * 26.0, UV.y * 0.7) + own * 9.0).r;
		float g2 = texture(noise_tex, vec2(UV.x * 90.0, UV.y * 2.1) + own * 5.0).r;
		col = mix(vec3(0.060, 0.046, 0.034), vec3(0.195, 0.160, 0.122), smoothstep(0.3, 0.7, g1 * 0.6 + g2 * 0.4)) * (0.65 + 0.6 * own);
		col *= kind == 7 ? mix(0.55, 0.3, rain) : 1.0;
		m = vec3((g2 - 0.5) * 0.9, 0.0, 1.0);
		rough = 0.9;
	}

	// Water carried dirt, lime and rust with it and left them at its edges.
	float tide = smoothstep(0.08, 0.3, wet) * smoothstep(0.7, 0.35, wet);
	col *= mix(vec3(1.0), vec3(0.95, 0.80, 0.54), tide * (0.25 + 0.6 * noise.y));
	col *= mix(vec3(1.0), vec3(0.5, 0.48, 0.38), wet * 0.85);
	rough = mix(rough, 0.45, wet * 0.6 * (1.0 - torn));
	// Green film first, then moss, only where the water stays. A ceiling grows black mould instead.
	float green = smoothstep(0.46, 0.9, wet * 0.8 + (noise.z - 0.5) * 0.7 + noise.y * 0.32) * float(kind < 3);
	col = mix(col, over ? col * vec3(0.32, 0.31, 0.26) : col * vec3(0.55, 0.55, 0.33) + vec3(0.014, 0.0145, 0.006), green * 0.7 * (1.0 - 0.5 * torn));
	float tuft = dot(texture(moss_albedo, p / 0.31).rgb, vec3(0.33));
	// On paper it is mould: black specks first, then a bloom that joins them.
	if (kind == 1) {
		float spots = smoothstep(0.50, 0.60, noise.z * 0.42 + grit * 0.36 + noise.y * 0.22 + rain * 0.16 + wet * 0.08 - 0.10);
		col = mix(col, mix(vec3(0.020, 0.021, 0.016), vec3(0.060, 0.064, 0.036), noise.y), spots * smoothstep(0.12, 0.5, rain) * 0.88);
	}
	float bed = (wet * 0.5 + rain * 0.16 + smoothstep(0.3, 0.7, edge) * 0.10 * rain) * float((!over && kind < 3) || kind == 6);
	bool underfoot = kind == 6 || (kind == 4 && wpos.y < room_floor);
	if (underfoot) {      // on the boards it lies in carpets, with bare black wood between
		bed = rain * 0.70 - 0.06 + (smoothstep(0.42, 0.58, noise.x) - 0.35) * 0.42 * rain;
	}
	float moss = smoothstep(0.42, 0.72, bed + (noise.z - 0.5) * 0.6 + (tuft - 0.16) * 1.5 + (noise.y - 0.5) * 0.5);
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
