shader_type spatial;
render_mode cull_disabled;
// The corridor's sculpted walls (tools/models/corridor_walls.py). Every sheet is
// real geometry; this only says what each one is made of. Three scans are laid
// over the wall in metres, at sizes that never line up, and two small maps made
// with the mesh say where the edges, moss, water and hollows are.
//
// Vertex colour: r material (0..10, + 16 on faces that run along z), g broken edge,
// b chance, a how far the sheet has lifted off the wall. On bars UV runs along
// (metres) and round them instead.

#include "res://src/shaders/hero_light.gdshaderinc"
#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/joint.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D paint_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D paint_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D plaster_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D plaster_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D stone_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D stone_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D moss_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D mask_tex : hint_default_white, repeat_disable, filter_linear_mipmap_anisotropic;   // edge, moss, water, shade
uniform sampler2D craze_tex : repeat_enable, filter_linear_mipmap_anisotropic;          // old paint from close by: cracks, order of falling, chips
uniform sampler2D craze_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D relief_tex : hint_normal, repeat_disable, filter_linear_mipmap_anisotropic;

// Each scan's average, so what is left of it is only its pattern.
const vec3 PAINT_MEAN = vec3(0.242, 0.371, 0.357);
const vec3 PLASTER_MEAN = vec3(0.423, 0.402, 0.319);
const vec3 STONE_MEAN = vec3(0.060, 0.050, 0.042);

uniform float DADO = 1.25;           // height of the darker paint
uniform float dado = 0.65;           // and how much darker it is
uniform vec4 grease[3];              // places darkened by years of hands: xyz, and how far it reaches
uniform vec3 tint = vec3(1.0);       // a room's own soot and light
uniform float air_top = 99.0;        // above this (a hung ceiling) the air is as dark as just under it
uniform float smear = 0.0;           // how much of the render has stayed on the bricks, and how sooty they are
uniform float chalk = 0.0;           // how pale a broken edge is: lime that saw no dirt until it fell
uniform float skirt = 0.14;          // height of the skirting
uniform float foot = 0.0;           // the height of the floor these walls stand on
uniform float verdure = 1.0;        // how much of the green there is
uniform vec4 climb = vec4(0.0);      // or of the stairs: rise per metre of z, z where they start, z where they end, 1 = there are any

varying vec3 wpos;
varying vec3 wnrm;
varying flat int kind;
varying flat int side;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
	int code = int(COLOR.r * 255.0 / 8.0 + 0.5);
	side = code / 16;
	kind = code - side * 16;
}

// The pattern of a scan around 1, with some of its colour kept.
vec3 pattern(vec3 scan, vec3 mean, float colour) {
	vec3 p = scan / mean;
	return mix(vec3(dot(p, vec3(0.3, 0.59, 0.11))), p, colour);
}

void fragment() {
	float high = wpos.y - foot;           // above the floor, or above the step beside it
	if (climb.w > 0.0 && wpos.z < climb.y && wpos.z > climb.z && wpos.x < 8.0) {
		high -= (climb.y - wpos.z) * climb.x;
	}
	vec4 vcol = clamp(COLOR, 0.0, 1.0);      // on a sliver seen edge-on the card overshoots: white dashes
	vec3 n = normalize(wnrm);
	float back = FRONT_FACING ? 0.0 : 1.0;
	n = FRONT_FACING ? n : -n;
	// Metres along the wall and up it.
	vec2 p = side == 1 ? vec2(wpos.z + 3.7, -wpos.y) : vec2(wpos.x + floor(wpos.z) * 0.73, -wpos.y);
	vec3 t = side == 1 ? vec3(0.0, 0.0, 1.0) : vec3(1.0, 0.0, 0.0);
	t = normalize(t - n * dot(t, n) + n * 0.0001);
	vec3 b = normalize(vec3(0.0, 1.0, 0.0) - n * n.y + t * 0.0001);

	bool bar = kind == 5 || kind == 6 || kind == 9;
	vec2 at = bar ? vec2(0.0) : UV;
	float steep = kind == 0 ? 0.0 : smoothstep(0.75, 0.25, side == 1 ? abs(n.x) : abs(n.z));
	vec4 mask = texture(mask_tex, at, steep * 4.0);
	// A loose sheet hangs clear of the dirt and shade of the wall behind it.
	mask.r = mix(mask.r, vcol.g, kind == 0 ? vcol.a : 0.0);
	mask.a = mix(mask.a, 1.0, kind == 0 ? vcol.a * 0.8 : 0.0);
	vec3 noise = vec3(texture(noise_tex, p * 0.09 + 0.31).r, texture(noise_tex, p * 0.43 + 0.17).r, texture(noise_tex, p * 2.3).r);
	vec4 age = hero_age(UV2);
	float wet = clamp(mask.b * (0.55 + 0.9 * noise.y) + age.x * 0.4, 0.0, 1.0);
	float edge = max(mask.r, vcol.g);
	float shade = mask.a;

	// Into a hole the scans run on along its sides instead of smearing.
	p += vec2(0.83, 0.57) * (side == 1 ? wpos.x : wpos.z) * (kind == 0 ? 0.0 : 1.0);
	vec2 dx = dFdx(p) * 0.75;      // a touch sharper than the textbook: film grain hides what shimmers
	vec2 dy = dFdy(p) * 0.75;
	vec3 col;
	vec3 m;
	float rough;
	if (kind == 0) {
		// Oil paint, several coats: sage above, darker to shoulder height, both bleached and chalky.
		vec2 q = p / 2.1;
		vec3 scan = pattern(textureGrad(paint_albedo, q, dx / 2.1, dy / 2.1).rgb, PAINT_MEAN, 0.1);
		m = normal_from_rg(textureGrad(paint_normal, q, dx / 2.1, dy / 2.1).rg, 1.2);
		float band = smoothstep(DADO + 0.006, DADO - 0.006, high + (noise.z - 0.5) * 0.02);
		vec3 upper = mix(vec3(0.185, 0.187, 0.148), vec3(0.272, 0.268, 0.217), smoothstep(0.36, 0.66, noise.x * 0.5 + noise.y * 0.5));
		vec3 lower = mix(vec3(0.12, 0.126, 0.095), vec3(0.185, 0.184, 0.142), smoothstep(0.36, 0.66, noise.y * 0.6 + noise.x * 0.4));
		col = mix(upper, lower, band * dado) * mix(vec3(1.0), scan * scan, 0.8);
		col *= 1.0 - 0.22 * smoothstep(0.05, 0.0, abs(high - DADO + 0.045)) * band;
		float hands = 0.0;
		for (int i = 0; i < 3; i++) {
			hands = max(hands, clamp((grease[i].w - distance(wpos, grease[i].xyz)) / max(grease[i].w * 0.7, 0.001), 0.0, 1.0));
		}
		col *= mix(vec3(1.0), vec3(0.42, 0.36, 0.29), clamp(hands * (0.55 + 0.9 * (noise.y - 0.2)), 0.0, 0.9));
		// Chips have dropped out of the top coat, most of them near a tear, and an older coat shows.
		vec2 cq = p / 0.8;
		vec2 cx = dx / 0.8;
		vec2 cy = dy / 0.8;
		vec3 cz = textureGrad(craze_tex, cq, cx, cy).rgb;
		float close = clamp(1.4 - (length(dx) + length(dy)) / 0.006, 0.0, 1.0);
		float loose = 0.4 * edge * (0.4 + noise.y) + 0.38 * smoothstep(0.62, 0.82, noise.y * 0.75 + noise.z * 0.25) + 0.1 * wet;
		float soft = 0.015 + (abs(cx.x) + abs(cy.y) + abs(cx.y) + abs(cy.x)) * 6.0;
		float gone = smoothstep(-soft, soft, loose - cz.g);
		vec3 older = mix(vec3(0.255, 0.218, 0.142), vec3(0.37, 0.35, 0.275), smoothstep(0.4, 0.6, noise.x + (cz.b - 0.5) * 0.3));
		col *= 0.9 + 0.2 * cz.b;
		col = mix(col, older * mix(vec3(1.0), scan, 0.5), gone * 0.65);
		col *= 1.0 - 0.6 * cz.r * close * (1.0 - gone);
		m.xy += (textureGrad(craze_normal, cq, cx, cy).rg * 2.0 - 1.0) * 1.5 * (1.0 - 0.6 * gone);
		if (close > 0.0) {      // further off these slopes are flattened anyway: two reads less
			float gx = smoothstep(-soft, soft, loose - textureGrad(craze_tex, cq + vec2(0.0016, 0.0), cx, cy).g);
			float gy = smoothstep(-soft, soft, loose - textureGrad(craze_tex, cq + vec2(0.0, 0.0016), cx, cy).g);
			m.xy += vec2(gx - gone, gone - gy) * 0.9 * close;
		}
		// The rim of the sheet: grey dirt over chalk, no two hands of it alike.
		col = mix(col, mix(vec3(0.13, 0.12, 0.095), older, cz.b * 0.6 + noise.z * 0.5), 0.75 * vcol.g);
		rough = 0.6 + 0.3 * (noise.z - 0.5) + 0.25 * gone + 0.1 * vcol.a;
	} else if (kind == 1) {
		// The plasterer's last thin coat, with what is left of a distemper on it: cream here, ochre there.
		vec2 q = p / 1.35;
		vec3 scan = pattern(textureGrad(plaster_albedo, q, dx / 1.35, dy / 1.35).rgb, PLASTER_MEAN, 0.4);
		vec2 q2 = p / 0.71;
		m = normal_from_rg(textureGrad(stone_normal, q2, dx / 0.71, dy / 0.71).rg, 0.4);
		vec2 cq = p / 0.8 + 0.41;
		vec3 cz = textureGrad(craze_tex, cq, dx / 0.8, dy / 0.8).rgb;
		m.xy += (textureGrad(craze_normal, cq, dx / 0.8, dy / 0.8).rg * 2.0 - 1.0) * 0.9;
		vec3 dirt = pattern(textureGrad(stone_albedo, q2, dx / 0.71, dy / 0.71).rgb, STONE_MEAN, 0.3);
		col = mix(vec3(0.205, 0.178, 0.122), vec3(0.262, 0.235, 0.172), noise.z);
		col = mix(col, vec3(0.35, 0.337, 0.29), smoothstep(0.5, 0.62, noise.y * 0.6 + noise.x * 0.4));
		col = mix(col, vec3(0.19, 0.165, 0.13), smoothstep(0.3, 0.05, cz.g) * 0.7);
		col *= scan * mix(vec3(1.0), dirt, 0.55) * (1.0 - 0.45 * cz.r);
		float grit = texture(noise_tex, p * 11.0).r;
		col = mix(col, mix(vec3(0.085, 0.074, 0.056), vec3(0.24, 0.215, 0.17), smoothstep(0.35, 0.68, grit)) * (1.0 + 0.6 * chalk * smoothstep(0.42, 0.66, noise.z)), 0.9 * vcol.g);
		m.xy += (vec2(grit, noise.z) - 0.5) * 3.0 * vcol.g;
		rough = 0.92;
	} else if (kind == 2) {
		// Brown coat: sand, lime and whatever was in the bucket.
		vec2 q = p / 1.1;
		vec3 scan = pattern(textureGrad(stone_albedo, q, dx / 1.1, dy / 1.1).rgb, STONE_MEAN, 0.55);
		m = normal_from_rg(textureGrad(stone_normal, q, dx / 1.1, dy / 1.1).rg, 0.62);
		vec2 q2 = p.yx / 0.37;
		m.xy += (textureGrad(stone_normal, q2, dx.yx / 0.37, dy.yx / 0.37).gr * 2.0 - 1.0) * vec2(1.0, -1.0) * 0.36;
		m.xy += (texture(noise_tex, p * 13.0).r - texture(noise_tex, p * 13.0 + vec2(0.012, 0.0)).r) * vec2(3.0, 2.4) * clamp(1.0 - length(dx) / 0.003, 0.0, 1.0);
		col = mix(vec3(0.17, 0.15, 0.12), vec3(0.245, 0.22, 0.178), noise.y) * mix(vec3(1.0), scan, 0.75);
		float grit = texture(noise_tex, p * 9.0).r;
		col *= mix(1.0, 0.45 + 1.0 * smoothstep(0.3, 0.7, grit), vcol.g);
		col = mix(col, vec3(0.345, 0.32, 0.262) * (0.45 + 1.1 * smoothstep(0.3, 0.7, grit)), 0.65 * chalk * vcol.g * smoothstep(0.3, 0.6, noise.z));
		m.xy += (vec2(grit, noise.z) - 0.5) * 3.0 * vcol.g;
		rough = 0.95;
	} else if (kind == 5) {
		// Ribbed reinforcing bars, all rust: slanted ribs every 11 mm and a seam along each side.
		float r = texture(noise_tex, vec2(UV.x * 5.0, UV.y * 0.6) + vcol.b).r;
		float r2 = texture(noise_tex, vec2(UV.x * 17.0, UV.y * 2.0) + vcol.b).r;
		float half_turn = fract(UV.y * 2.0);
		float turn = UV.x / 0.0135 + half_turn * 0.7 + step(0.5, UV.y) * 0.5;
		float blur = clamp(1.0 - fwidth(UV.x) / 0.006, 0.0, 1.0);
		float rib = smoothstep(0.55, 0.95, cos(turn * 6.2832) * 0.5 + 0.5) * smoothstep(0.0, 0.12, half_turn) * smoothstep(1.0, 0.88, half_turn);
		float slope = -sin(turn * 6.2832) * smoothstep(0.1, 0.8, cos(turn * 6.2832) * 0.5 + 0.7) * smoothstep(0.0, 0.12, half_turn) * smoothstep(1.0, 0.88, half_turn);
		col = mix(vec3(0.045, 0.021, 0.013), vec3(0.17, 0.066, 0.026), smoothstep(0.36, 0.68, r * 0.6 + r2 * 0.4));
		col = mix(col, vec3(0.27, 0.11, 0.03), smoothstep(0.62, 0.8, r2) * 0.6);
		col *= 1.0 + (rib - 0.4) * 0.4 * blur;
		vec3 along = dFdx(wpos) * dFdy(UV).y - dFdy(wpos) * dFdx(UV).y;
		along *= sign(dFdx(UV).x * dFdy(UV).y - dFdy(UV).x * dFdx(UV).y);
		t = normalize(along - n * dot(along, n) + vec3(1e-6));
		b = cross(n, t);
		m = vec3(-slope * 0.6 * blur + (r2 - 0.5) * 0.7, (r - 0.5) * 0.7, 1.0);
		rough = 0.62 + 0.3 * r;
		shade = 1.0;
	} else if (kind == 6) {
		// Laths: grey split wood; with alpha, the dark behind them.
		float g = texture(noise_tex, vec2(p.x * 0.8, p.y * 30.0) + vcol.b).r;
		col = mix(vec3(0.07, 0.055, 0.042), vec3(0.2, 0.17, 0.135), smoothstep(0.3, 0.7, g)) * mix(1.0, 0.1, vcol.a);
		m = vec3(0.0, (g - 0.5) * 0.8, 1.0);
		rough = 0.9;
	} else if (kind == 9) {
		// Skirting: grey paint on a deal board, knocked by fifty years of trolleys before the fifty of rain.
		vec2 grain = vec2(p.x * 1.7, p.y * 21.0) + vcol.b * 3.0;
		float g = texture(noise_tex, grain).r;
		vec3 wood = mix(vec3(0.045, 0.039, 0.032), vec3(0.115, 0.103, 0.086), smoothstep(0.3, 0.7, g));
		vec2 cq = p.yx / 0.62;
		vec3 cz = textureGrad(craze_tex, cq, dx.yx / 0.62, dy.yx / 0.62).rgb;
		float low = smoothstep(0.1, 0.0, high);
		float ledge = smoothstep(0.35, 0.8, n.y);
		float worn = 0.16 + 0.45 * smoothstep(0.45, 0.7, noise.y) + 0.28 * low + 0.22 * smoothstep(0.1, 0.13, high);
		float gone = smoothstep(-0.03, 0.03, worn - cz.g);
		float gx = smoothstep(-0.03, 0.03, worn - textureGrad(craze_tex, cq + vec2(0.0, 0.002), dx.yx / 0.62, dy.yx / 0.62).g);
		float gy = smoothstep(-0.03, 0.03, worn - textureGrad(craze_tex, cq + vec2(0.002, 0.0), dx.yx / 0.62, dy.yx / 0.62).g);
		col = mix(mix(vec3(0.066, 0.071, 0.068), vec3(0.112, 0.116, 0.107), noise.z) * (1.0 - 0.5 * cz.r), wood, gone);
		m = vec3((gx - gone) * 0.8, (gone - gy) * 0.8 + (g - 0.5) * 1.1 * gone, 1.0);
		m.xy += (textureGrad(craze_normal, cq, dx.yx / 0.62, dy.yx / 0.62).gr * 2.0 - 1.0) * (1.0 - gone);
		// Wet dirt has crept up from the floor, dust and moss lie along the top.
		col = mix(col, vec3(0.045, 0.037, 0.026), clamp(low * (0.7 + 0.9 * noise.z), 0.0, 1.0));
		col = mix(col, mix(vec3(0.2, 0.185, 0.15), vec3(0.06, 0.072, 0.02), smoothstep(0.45, 0.6, noise.y)), ledge * 0.8);
		rough = mix(0.6, 0.92, max(gone, ledge));
	} else if (kind == 7) {
		// Crushed stones out of the concrete, each its own rock.
		vec2 q = p / 0.35 + vcol.b * 7.0;
		vec3 scan = pattern(textureGrad(stone_albedo, q, dx / 0.35, dy / 0.35).rgb, STONE_MEAN, 0.4);
		vec3 rock = vcol.b < 0.45 ? vec3(0.2, 0.2, 0.19) : (vcol.b < 0.7 ? vec3(0.135, 0.134, 0.128) : (vcol.b < 0.86 ? vec3(0.24, 0.17, 0.115) : vec3(0.3, 0.28, 0.24)));
		col = rock * mix(vec3(1.0), scan, 0.6);
		m = vec3((noise.z - 0.5) * 0.5, (noise.y - 0.5) * 0.5, 1.0);
		rough = 0.75;
	} else if (kind == 8) {
		// Moss: dark between the cushions, bright at the tips, yellow where it is drying out.
		// The fur is noise at 1 to 4 mm, in the colour and in the slope.
		float near = clamp(1.3 - length(dx) / 0.004, 0.0, 1.0);
		float f1 = texture(noise_tex, p * 17.0).r;
		float f2 = texture(noise_tex, p * 41.0 + 0.37).r;
		float fur = mix(0.5, smoothstep(0.3, 0.7, f1 * 0.5 + f2 * 0.5), near);
		float tip = clamp(vcol.g * 0.75 + (fur - 0.5) * 0.85 + 0.1, 0.0, 1.0);
		vec3 bright = mix(vec3(0.075, 0.093, 0.02), vec3(0.135, 0.12, 0.036), smoothstep(0.42, 0.68, noise.y));
		col = mix(vec3(0.012, 0.016, 0.005), bright, tip * tip * 1.1);
		shade = 0.35 + 0.65 * tip;
		m = vec3((texture(noise_tex, p * 41.0 + vec2(0.39, 0.37)).r - f2) * 6.0 * near, (f2 - texture(noise_tex, p * 41.0 + vec2(0.37, 0.39)).r) * 6.0 * near, 1.0);
		rough = 1.0;
	} else {
		vec2 q = p / 0.9 + 0.37;
		vec3 scan = pattern(textureGrad(stone_albedo, q, dx / 0.9, dy / 0.9).rgb, STONE_MEAN, 0.6);
		m = normal_from_rg(textureGrad(stone_normal, q, dx / 0.9, dy / 0.9).rg, 1.25);
		vec3 base = vec3(0.215, 0.205, 0.18);
		if (kind == 3 && vcol.a > 0.01) {
			// Broken concrete: crushed stone of three quarries in dirty sand. The chips of the craze map are the stones.
			vec2 gq = p / 0.31 + 0.13;
			vec3 gz = textureGrad(craze_tex, gq, dx / 0.31, dy / 0.31).rgb;
			vec2 gn = textureGrad(craze_normal, gq, dx / 0.31, dy / 0.31).rg * 2.0 - 1.0;
			float sand = texture(noise_tex, p * 15.0).r;
			vec3 stones = gz.b < 0.45 ? vec3(0.150, 0.150, 0.142) : (gz.b < 0.75 ? vec3(0.098, 0.097, 0.092) : vec3(0.185, 0.142, 0.100));
			vec3 paste = mix(vec3(0.075, 0.066, 0.052), vec3(0.165, 0.150, 0.122), smoothstep(0.3, 0.7, sand));
			vec3 raw = mix(stones * (0.75 + 0.5 * sand), paste, max(smoothstep(0.1, 0.5, gz.r), smoothstep(0.46, 0.56, noise.z)));
			base = mix(base, raw, vcol.a);
			m.xy += (gn * 2.2 + (vec2(sand, texture(noise_tex, p * 15.0 + 0.37).r) - 0.5) * 2.0) * vcol.a;
		}
		if (kind == 4) {
			// Bricks: one fired harder than the next, sooty in front, raw red where a corner broke.
			base = mix(vec3(0.15, 0.074, 0.048), vec3(0.088, 0.056, 0.045), fract(vcol.b * 7.0));
			base = mix(base, vec3(0.16, 0.122, 0.086), 0.5 * step(0.8, vcol.b));
			base = mix(base, vec3(0.135, 0.12, 0.096), 0.75 * smoothstep(0.42, 0.62, noise.z * 0.6 + noise.y * 0.4) * (1.0 - vcol.g));
			base = mix(base, vec3(0.2, 0.082, 0.047), 0.7 * vcol.g);
			// Plaster never comes away clean: its grey skin stays in the pores and over whole bricks.
			float skin = smoothstep(0.62, 0.38, noise.z * 0.45 + noise.y * 0.35 + texture(noise_tex, p * 9.0).r * 0.35 - 0.05 + 0.12 * fract(vcol.b * 13.0));
			base = mix(base * mix(1.0, 0.8, smear), vec3(0.185, 0.168, 0.135) * (0.7 + 0.6 * noise.z), skin * smear * (1.0 - 0.4 * vcol.g));
			m.xy *= 0.45 + 0.4 * smear * skin;
			shade = mix(shade, 1.0, 0.5 * (1.0 - smear));
		} else if (kind == 10) {
			base = mix(vec3(0.15, 0.138, 0.112), vec3(0.27, 0.255, 0.21), noise.z);         // lime mortar, dirty
			base *= 1.0 - 0.45 * smear;
			m.xy *= 0.6;
		}
		col = base * mix(vec3(1.0), scan, kind == 3 ? 0.8 : 0.5);
		rough = 0.95;
	}
	if (!(bar || (kind >= 7 && kind != 10) || kind == 4)) {      // one kind to a triangle: all of it reads, or none, and the picture is the same
		m.xy += (texture(relief_tex, at).rg * 2.0 - 1.0) * vec2(sign(dot(t, cross(vec3(0.0, 1.0, 0.0), n))), 1.0) * (1.15 * (kind == 0 ? 1.0 : smoothstep(0.35, 0.8, side == 1 ? abs(n.x) : abs(n.z))));
	}

	// Water carried dirt, lime and rust down the wall and left them at its edges.
	float tide = smoothstep(0.08, 0.3, wet) * smoothstep(0.7, 0.35, wet);
	col *= mix(vec3(1.0), vec3(0.95, 0.8, 0.54), tide * (0.25 + 0.6 * noise.y));
	col *= mix(vec3(1.0), vec3(0.5, 0.5, 0.4), wet * 0.85);
	rough = mix(rough, 0.42, wet * 0.6 * (1.0 - 0.5 * vcol.g));
	// Green film first, then moss.
	// Green keeps low, where the wall dries last; higher up a run leaves only its dark streak.
	float low = smoothstep(1.45, 0.25, high + (noise.x - 0.5) * 1.1);
	float green = max(low, smoothstep(0.05, 0.3, mask.g)) * smoothstep(0.34, 0.74, wet * 0.8 + (noise.z - 0.5) * 0.8 + noise.y * 0.35) * (kind >= 5 ? 0.0 : 1.0);
	col = mix(col, col * vec3(0.44, 0.47, 0.2) + vec3(0.013, 0.015, 0.0035), green * verdure * 0.85 * (1.0 - 0.5 * vcol.g));
	float tuft = dot(texture(moss_albedo, p / 0.31).rgb, vec3(0.33));
	float moss = smoothstep(0.2, 0.5, mask.g * 0.9 + (noise.z - 0.5) * 0.9 + (tuft - 0.16) * 2.2 + (texture(noise_tex, p * 7.0).r - 0.5) * 0.7 - 0.14 - 0.22 * (1.0 - verdure)) * step(0.02, mask.g) * (bar || kind == 8 ? 0.0 : (kind == 7 ? 0.6 : 1.0));
	vec3 cushion = mix(vec3(0.02, 0.024, 0.008), vec3(0.072, 0.077, 0.025), smoothstep(0.05, 0.42, tuft + (noise.z - 0.5) * 0.35));
	col = mix(col, cushion, moss * 0.92);
	rough = mix(rough, 0.97, moss);
	m.xy *= 1.0 - 0.45 * moss;

	// Dust and dirt where a sheet ends, and the dry pale underside of a loose one.
	col *= 1.0 - 0.35 * mask.r * (1.0 - vcol.g) * (kind == 0 ? 0.35 : 1.0);
	// Seen from behind, a tongue of paint shows the plaster dust it took with it.
	col = mix(col, vec3(0.3, 0.27, 0.215) * (0.7 + 0.5 * noise.z), kind == 0 ? back * 0.85 : 0.0);
	col = mix(col, vec3(dot(col, vec3(0.333))) * vec3(1.05, 1.0, 0.9), age.w * 0.25);

	m.xy *= min(1.0, 0.8 / max(length(m.xy), 0.001));      // no ledges sharper than a scan can hold
	vec3 bumped = normalize(t * m.x + b * m.y + n * max(m.z, 0.25));
	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);
	float joint = joint_dirt(high, skirt, kind == 9, noise);
	col *= mix(vec3(1.0), JOINT, joint);
	shade *= 1.0 - 0.45 * joint;
	ALBEDO = col * tint * mix(1.0, shade, 0.55);
	ROUGHNESS = rough;
	SPECULAR = 0.35;
	AO = shade;
	AO_LIGHT_AFFECT = 0.5;
	IRRADIANCE = hero_light(UV2, vec3(wpos.x, min(wpos.y, foot + air_top), wpos.z), n, bumped);
}
