shader_type spatial;
render_mode cull_disabled;
// The corridor's sculpted walls (tools/models/corridor_walls.py). Every sheet is
// real geometry; this only says what each one is made of. Three scans are laid
// over the wall in metres, at sizes that never line up, and two small maps made
// with the mesh say where the edges, moss, water and hollows are.
//
// Vertex colour: r material (0..8, + 16 on faces that run along z), g broken edge,
// b chance, a how far the sheet has lifted off the wall. On bars UV runs along
// (metres) and round them instead.

#include "res://src/shaders/hero_light.gdshaderinc"
#include "res://src/shaders/planar.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D paint_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D paint_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D plaster_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D plaster_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D stone_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D stone_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D moss_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D mask_tex : hint_default_white, repeat_disable, filter_linear_mipmap_anisotropic;   // edge, moss, water, shade
uniform sampler2D relief_tex : hint_normal, repeat_disable, filter_linear_mipmap_anisotropic;

// Each scan's average, so what is left of it is only its pattern.
const vec3 PAINT_MEAN = vec3(0.242, 0.371, 0.357);
const vec3 PLASTER_MEAN = vec3(0.423, 0.402, 0.319);
const vec3 STONE_MEAN = vec3(0.060, 0.050, 0.042);

const float DADO = 1.25;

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
	vec3 n = normalize(wnrm);
	float back = FRONT_FACING ? 0.0 : 1.0;
	n = FRONT_FACING ? n : -n;
	// Metres along the wall and up it.
	vec2 p = side == 1 ? vec2(wpos.z + 3.7, -wpos.y) : vec2(wpos.x + floor(wpos.z) * 0.73, -wpos.y);
	vec3 t = side == 1 ? vec3(0.0, 0.0, 1.0) : vec3(1.0, 0.0, 0.0);
	t = normalize(t - n * dot(t, n) + n * 0.0001);
	vec3 b = normalize(vec3(0.0, 1.0, 0.0) - n * n.y + t * 0.0001);

	bool bar = kind == 5 || kind == 6;
	vec2 at = bar ? vec2(0.0) : UV;
	vec4 mask = texture(mask_tex, at);
	// A loose sheet hangs clear of the dirt and shade of the wall behind it.
	mask.r = mix(mask.r, COLOR.g, kind == 0 ? COLOR.a : 0.0);
	mask.a = mix(mask.a, 1.0, kind == 0 ? COLOR.a * 0.8 : 0.0);
	vec3 noise = vec3(texture(noise_tex, p * 0.09 + 0.31).r, texture(noise_tex, p * 0.43 + 0.17).r, texture(noise_tex, p * 2.3).r);
	vec4 age = hero_age(UV2);
	float wet = clamp(mask.b * (0.55 + 0.9 * noise.y) + age.x * 0.4, 0.0, 1.0);
	float edge = max(mask.r, COLOR.g);
	float shade = mask.a;

	vec2 dx = dFdx(p);
	vec2 dy = dFdy(p);
	vec3 col;
	vec3 m;
	float rough;
	if (kind == 0) {
		// Oil paint: sage above, darker to shoulder height, both bleached and gone chalky.
		vec2 q = p / 2.1;
		vec3 scan = pattern(textureGrad(paint_albedo, q, dx / 2.1, dy / 2.1).rgb, PAINT_MEAN, 0.3);
		m = normal_from_rg(textureGrad(paint_normal, q, dx / 2.1, dy / 2.1).rg, 1.3);
		vec2 q2 = p / 0.83;
		vec2 fine = textureGrad(plaster_normal, q2, dx / 0.83, dy / 0.83).rg;
		m.xy += (fine * 2.0 - 1.0) * 0.45;
		float band = smoothstep(DADO + 0.006, DADO - 0.006, wpos.y + (noise.z - 0.5) * 0.02);
		vec3 upper = mix(vec3(0.235, 0.25, 0.2), vec3(0.34, 0.34, 0.285), smoothstep(0.38, 0.68, noise.x * 0.55 + noise.y * 0.45));
		vec3 lower = mix(vec3(0.115, 0.14, 0.1), vec3(0.19, 0.2, 0.15), smoothstep(0.36, 0.66, noise.y * 0.6 + noise.x * 0.4));
		col = mix(upper, lower, band) * mix(vec3(1.0), scan, 0.85);
		col *= 1.0 - 0.22 * smoothstep(0.05, 0.0, abs(wpos.y - DADO + 0.045)) * band;
		// A lifted edge has dried out: paler, and powdery at the very rim.
		col = mix(col, vec3(0.4, 0.39, 0.33), 0.4 * COLOR.g + 0.3 * mask.r * mask.r * noise.z * 2.0);
		rough = 0.62 + 0.25 * (noise.z - 0.5) + 0.2 * COLOR.a;
	} else if (kind == 1) {
		// The plasterer's last thin coat: pale, chalky, scuffed.
		vec2 q = p / 1.35;
		vec3 scan = pattern(textureGrad(plaster_albedo, q, dx / 1.35, dy / 1.35).rgb, PLASTER_MEAN, 0.8);
		m = normal_from_rg(textureGrad(plaster_normal, q, dx / 1.35, dy / 1.35).rg, 1.5);
		vec2 q2 = p / 1.9;
		vec3 dirt = pattern(textureGrad(stone_albedo, q2, dx / 1.9, dy / 1.9).rgb, STONE_MEAN, 0.4);
		col = mix(vec3(0.33, 0.32, 0.275), vec3(0.47, 0.455, 0.4), smoothstep(0.35, 0.65, noise.y));
		col *= scan * mix(vec3(1.0), dirt, 0.4);
		rough = 0.92;
	} else if (kind == 2) {
		// Brown coat: sand, lime and whatever was in the bucket.
		vec2 q = p / 1.1;
		vec3 scan = pattern(textureGrad(stone_albedo, q, dx / 1.1, dy / 1.1).rgb, STONE_MEAN, 0.55);
		m = normal_from_rg(textureGrad(stone_normal, q, dx / 1.1, dy / 1.1).rg, 0.8);
		vec2 q2 = p / 0.6;
		m.xy += (textureGrad(plaster_normal, q2, dx / 0.6, dy / 0.6).rg * 2.0 - 1.0) * 1.2;
		col = mix(vec3(0.225, 0.21, 0.175), vec3(0.3, 0.28, 0.235), noise.y) * mix(vec3(1.0), scan, 0.75);
		col = mix(col, vec3(0.36, 0.34, 0.29), 0.45 * COLOR.g);
		rough = 0.95;
	} else if (kind == 5) {
		// Ribbed reinforcing bars, all rust: slanted ribs every 11 mm and a seam along each side.
		float r = texture(noise_tex, vec2(UV.x * 5.0, UV.y * 0.6) + COLOR.b).r;
		float r2 = texture(noise_tex, vec2(UV.x * 17.0, UV.y * 2.0) + COLOR.b).r;
		float half_turn = fract(UV.y * 2.0);
		float turn = UV.x / 0.0115 + half_turn * 1.3 + step(0.5, UV.y) * 0.5;
		float blur = clamp(1.0 - fwidth(UV.x) / 0.006, 0.0, 1.0);
		float rib = smoothstep(0.55, 0.95, cos(turn * 6.2832) * 0.5 + 0.5) * smoothstep(0.0, 0.12, half_turn) * smoothstep(1.0, 0.88, half_turn);
		float slope = -sin(turn * 6.2832) * smoothstep(0.1, 0.8, cos(turn * 6.2832) * 0.5 + 0.7) * smoothstep(0.0, 0.12, half_turn) * smoothstep(1.0, 0.88, half_turn);
		col = mix(vec3(0.045, 0.021, 0.013), vec3(0.17, 0.066, 0.026), smoothstep(0.36, 0.68, r * 0.6 + r2 * 0.4));
		col = mix(col, vec3(0.27, 0.11, 0.03), smoothstep(0.62, 0.8, r2) * 0.6);
		col *= 1.0 + (rib - 0.4) * 0.7 * blur;
		vec3 along = dFdx(wpos) * dFdy(UV).y - dFdy(wpos) * dFdx(UV).y;
		along *= sign(dFdx(UV).x * dFdy(UV).y - dFdy(UV).x * dFdx(UV).y);
		t = normalize(along - n * dot(along, n) + vec3(1e-6));
		b = cross(n, t);
		m = vec3(-slope * 0.75 * blur + (r2 - 0.5) * 0.7, (r - 0.5) * 0.7, 1.0);
		rough = 0.62 + 0.3 * r;
		shade = 1.0;
	} else if (kind == 6) {
		// Laths: grey split wood.
		float g = texture(noise_tex, vec2(p.x * 0.8, p.y * 30.0) + COLOR.b).r;
		col = mix(vec3(0.07, 0.055, 0.042), vec3(0.2, 0.17, 0.135), smoothstep(0.3, 0.7, g)) * mix(1.0, 0.35, step(COLOR.a, -1.0));
		m = vec3(0.0, (g - 0.5) * 0.8, 1.0);
		rough = 0.9;
	} else if (kind == 7) {
		// Crushed stones out of the concrete, each its own rock.
		vec2 q = p / 0.35 + COLOR.b * 7.0;
		vec3 scan = pattern(textureGrad(stone_albedo, q, dx / 0.35, dy / 0.35).rgb, STONE_MEAN, 0.4);
		vec3 rock = COLOR.b < 0.45 ? vec3(0.2, 0.2, 0.19) : (COLOR.b < 0.7 ? vec3(0.13, 0.135, 0.14) : (COLOR.b < 0.86 ? vec3(0.24, 0.17, 0.115) : vec3(0.3, 0.28, 0.24)));
		col = rock * mix(vec3(1.0), scan, 0.6);
		m = vec3((noise.z - 0.5) * 0.5, (noise.y - 0.5) * 0.5, 1.0);
		rough = 0.75;
	} else if (kind == 8) {
		col = mix(vec3(0.02, 0.027, 0.008), vec3(0.13, 0.15, 0.035), COLOR.g);
		m = vec3(0.0, 0.0, 1.0);
		rough = 0.95;
	} else {
		vec2 q = p / 0.9 + 0.37;
		vec3 scan = pattern(textureGrad(stone_albedo, q, dx / 0.9, dy / 0.9).rgb, STONE_MEAN, 0.6);
		m = normal_from_rg(textureGrad(stone_normal, q, dx / 0.9, dy / 0.9).rg, 1.25);
		vec3 base = vec3(0.215, 0.205, 0.18);
		if (kind == 4) {
			base = mix(vec3(0.2, 0.1, 0.066), vec3(0.16, 0.115, 0.085), COLOR.b) * (0.75 + 0.5 * COLOR.b);
		}
		col = base * mix(vec3(1.0), scan, 0.8);
		rough = 0.95;
	}
	m.xy += (texture(relief_tex, at).rg * 2.0 - 1.0) * vec2(sign(dot(t, cross(vec3(0.0, 1.0, 0.0), n))), 1.0) * (bar || kind >= 7 ? 0.0 : 1.15);

	// Water carried dirt, lime and rust down the wall and left them at its edges.
	float tide = smoothstep(0.08, 0.3, wet) * smoothstep(0.7, 0.35, wet);
	col *= mix(vec3(1.0), vec3(0.95, 0.8, 0.54), tide * (0.25 + 0.6 * noise.y));
	col *= mix(vec3(1.0), vec3(0.5, 0.5, 0.4), wet * 0.85);
	rough = mix(rough, 0.42, wet * 0.6 * (1.0 - 0.5 * COLOR.g));
	// Green film first, then moss.
	float green = smoothstep(0.3, 0.8, wet * 0.75 + noise.z * 0.3 + noise.x * 0.25);
	col = mix(col, col * vec3(0.62, 0.72, 0.3), green * 0.7);
	float moss = smoothstep(0.12, 0.42, mask.g * (0.7 + 0.6 * noise.z)) * (bar || kind == 8 ? 0.0 : (kind == 7 ? 0.6 : 1.0));
	vec2 mq = p / 0.31;
	vec3 fur = texture(moss_albedo, mq).rgb;
	float fl = dot(fur, vec3(0.33));
	vec3 cushion = mix(vec3(0.03, 0.037, 0.012), vec3(0.115, 0.125, 0.036), smoothstep(0.05, 0.42, fl + (noise.z - 0.5) * 0.35));
	col = mix(col, cushion, moss * 0.92);
	rough = mix(rough, 0.97, moss);
	m.xy *= 1.0 - 0.45 * moss;

	// Dust and dirt where a sheet ends, and the dry pale underside of a loose one.
	col *= 1.0 - 0.35 * mask.r * (1.0 - COLOR.g) * (kind == 0 ? 0.35 : 1.0);
	// Seen from behind, a tongue of paint shows the plaster dust it took with it.
	col = mix(col, vec3(0.3, 0.27, 0.215) * (0.7 + 0.5 * noise.z), kind == 0 ? back * 0.85 : 0.0);
	col = mix(col, vec3(dot(col, vec3(0.333))) * vec3(1.05, 1.0, 0.9), age.w * 0.25);

	vec3 bumped = normalize(t * m.x + b * m.y + n * max(m.z, 0.25));
	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);
	ALBEDO = col * mix(1.0, shade, 0.55);
	ROUGHNESS = rough;
	SPECULAR = 0.35;
	AO = shade;
	AO_LIGHT_AFFECT = 0.5;
	IRRADIANCE = hero_light(UV2, wpos, n, bumped);
}
