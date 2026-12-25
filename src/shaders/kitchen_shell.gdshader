shader_type spatial;
render_mode cull_disabled;
// The kitchen's broken plaster and paint (tools/models/kitchen_shell.py), painted by
// position. The recipe is the corridor's (hero_walls.gdshader), with its scans and its
// sheet of cracks and chips; where that reads its stains from a map, this works them out.
// Vertex colour: r what it is (0 ceiling paint, 1 wall paint, 2 plaster coat, 3 lath,
// 4 the dark behind, 5 board), g torn edge, b a number of its own, a how far it has lifted.

#include "res://src/shaders/baked.gdshaderinc"
#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/water.gdshaderinc"
#include "res://src/shaders/joint.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D paint_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D paint_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D stone_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D stone_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D moss_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D craze_tex : repeat_enable, filter_linear_mipmap_anisotropic;          // cracks, order of falling, chips
uniform sampler2D craze_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform float room_top = 3.0;
uniform float gain = 1.0;
uniform vec4 pools[2];       // standing water on the floor (x, z, radii): plaster that fell into it is soaked

const vec3 PAINT_MEAN = vec3(0.242, 0.371, 0.357);
const vec3 STONE_MEAN = vec3(0.060, 0.050, 0.042);

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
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
	float low = 1.0 - smoothstep(0.02, 0.85, wpos.y);
	float run = over ? noise.y : texture(noise_tex, p * vec2(0.62, 0.05) + 0.71).r * 0.65 + texture(noise_tex, p * vec2(2.3, 0.11) + 0.13).r * 0.35;
	// A wall is wet where something above it leaks, not all along: a few runs, dying out as they go down.
	float leak = smoothstep(0.46, 0.60, texture(noise_tex, vec2(p.x * 0.31 + 0.2, 0.37)).r);
	float fade = 0.35 + 0.65 * smoothstep(2.4, 0.2, room_top - wpos.y + (noise.y - 0.5) * 2.0);
	float wet = smoothstep(0.45, 0.68, run * 0.72 + noise.x * 0.28 + (over ? 0.0 : high * 0.05 + low * 0.13)) * (0.6 + 0.7 * noise.y);
	wet = clamp(wet * (over ? 1.0 : max(leak * fade, low * 0.8)), 0.0, 1.0);

	vec3 m;
	vec3 col;
	float rough;
	vec2 cq = p / 0.8;
	vec3 cz = texture(craze_tex, cq).rgb;
	float close = clamp(1.4 - (length(dFdx(p)) + length(dFdy(p))) / 0.006, 0.0, 1.0);
	if (kind <= 1) {
		// Oil paint gone to chalk: bone on the ceiling, grey with a little olive on the walls.
		vec3 scan = pattern(texture(paint_albedo, p / 2.1).rgb, PAINT_MEAN, 0.08);
		m = normal_from_rg(texture(paint_normal, p / 2.1).rg, 1.2);
		float tone = smoothstep(0.36, 0.66, noise.x * 0.5 + noise.y * 0.5);
		col = kind == 0 ? mix(vec3(0.225, 0.212, 0.175), vec3(0.375, 0.362, 0.31), tone) : mix(vec3(0.185, 0.186, 0.148), vec3(0.345, 0.342, 0.285), tone);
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
		rough = 0.95;
	} else {
		// Sawn wood, its grain along UV's second axis.
		float g1 = texture(noise_tex, vec2(UV.x * 26.0, UV.y * 0.7) + own * 9.0).r;
		float g2 = texture(noise_tex, vec2(UV.x * 90.0, UV.y * 2.1) + own * 5.0).r;
		col = mix(vec3(0.060, 0.046, 0.034), vec3(0.195, 0.160, 0.122), smoothstep(0.3, 0.7, g1 * 0.6 + g2 * 0.4)) * (0.65 + 0.6 * own);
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
	float bed = (wet * 0.42 + low * 0.34 + smoothstep(0.3, 0.7, edge) * 0.12) * float(!over && kind < 3);
	float moss = smoothstep(0.42, 0.72, bed + (noise.z - 0.5) * 0.6 + (tuft - 0.16) * 1.5 + (noise.y - 0.5) * 0.5);
	col = mix(col, mix(vec3(0.024, 0.026, 0.012), vec3(0.078, 0.078, 0.034), smoothstep(0.05, 0.42, tuft + (noise.z - 0.5) * 0.35)), moss * 0.9);
	rough = mix(rough, 0.97, moss);
	m.xy *= 1.0 - 0.45 * moss;

	m.xy *= min(1.0, 0.8 / max(length(m.xy), 0.001));
	vec3 bumped = normalize(t * m.x + b * m.y + n * max(m.z, 0.25));
	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);
	float soaked = soaked_by(pools[0], pools[1], wpos, (bumped.x + bumped.z) * 0.12);
	col *= mix(vec3(1.0), JOINT, joint_dirt(wpos.y, 0.138, kind == 5, noise));
	ALBEDO = col * gain * mix(vec3(1.0), SOAKED * 0.8, soaked);
	ROUGHNESS = mix(clamp(rough, 0.08, 1.0), 0.40, soaked);
	SPECULAR = 0.35;
	AO = 1.0 - 0.5 * smoothstep(0.3, 0.7, edge) * (1.0 - lift) * (1.0 - torn);
	AO_LIGHT_AFFECT = 0.5;
	IRRADIANCE = air_light_at(wpos + n * 0.02, bumped);
}
