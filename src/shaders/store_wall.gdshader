shader_type spatial;
render_mode cull_disabled;
// The storeroom's walls (tools/models/store_room.py), made and coloured the way the corridor's
// are (hero_walls.gdshader) with the same scans, at half its texture reads. Every sheet is real
// geometry. Vertex colour: r open to the air, g broken edge, b damp, a 1 paint / 0 plaster.
#include "res://src/shaders/hero_light.gdshaderinc"
#include "res://src/shaders/joint.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D paint_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D plaster_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D stone_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D stone_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D craze_tex : repeat_enable, filter_linear_mipmap;          // old paint close by: cracks, order of falling, chips
uniform sampler2D craze_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D moss_tex : source_color, repeat_enable, filter_linear_mipmap;

const vec3 PAINT_MEAN = vec3(0.242, 0.371, 0.357);
const vec3 PLASTER_MEAN = vec3(0.423, 0.402, 0.319);
const vec3 STONE_MEAN = vec3(0.060, 0.050, 0.042);
const float DADO = 1.25;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

vec3 pattern(vec3 scan, vec3 mean, float colour) {
	vec3 p = scan / mean;
	return mix(vec3(dot(p, vec3(0.3, 0.59, 0.11))), p, colour);
}

void fragment() {
	vec2 p = vec2(UV.x, -UV.y);
	vec3 noise = vec3(texture(noise_tex, p * 0.09 + 0.31).r, texture(noise_tex, p * 0.43 + 0.17).r, texture(noise_tex, p * 2.3).r);
	float streak = texture(noise_tex, vec2(p.x * 1.1, p.y * 0.07)).r;
	float wet = clamp(COLOR.b * (0.35 + 1.1 * streak) + smoothstep(0.56, 0.8, streak) * 0.5, 0.0, 1.0);
	float edge = COLOR.g;
	vec3 cz = texture(craze_tex, p / 0.8).rgb;
	vec2 cn = texture(craze_normal, p / 0.8).rg * 2.0 - 1.0;
	vec3 col;
	vec2 m;
	float rough;
	if (COLOR.a > 0.5) {
		// Oil paint, sage once, bleached and chalky; darker to shoulder height.
		vec3 scan = pattern(texture(paint_albedo, p / 2.1).rgb, PAINT_MEAN, 0.1);
		float band = smoothstep(DADO + 0.006, DADO - 0.006, wpos.y + (noise.z - 0.5) * 0.02);
		vec3 upper = mix(vec3(0.2, 0.207, 0.172), vec3(0.335, 0.337, 0.288), smoothstep(0.36, 0.66, noise.x * 0.5 + noise.y * 0.5));
		vec3 lower = mix(vec3(0.13, 0.14, 0.11), vec3(0.228, 0.23, 0.185), smoothstep(0.36, 0.66, noise.y * 0.6 + noise.x * 0.4));
		col = mix(upper, lower, band) * mix(vec3(1.0), scan * scan, 0.75);
		float loose = 0.03 + 0.5 * smoothstep(0.56, 0.76, noise.y * 0.7 + noise.z * 0.3) + 0.12 * wet;
		float gone = smoothstep(-0.03, 0.03, loose - cz.g);
		vec3 older = mix(vec3(0.225, 0.192, 0.128), vec3(0.32, 0.302, 0.24), smoothstep(0.4, 0.6, noise.x + (cz.b - 0.5) * 0.3));
		col = mix(col * (0.88 + 0.24 * cz.b), older, gone * 0.85);
		col *= 1.0 - 0.6 * cz.r * (1.0 - gone);
		col = mix(col, vec3(0.12, 0.11, 0.088) + older * 0.3 * noise.z, 0.75 * edge);
		// From behind, a tongue of paint shows the plaster dust it took with it.
		col = FRONT_FACING ? col : vec3(0.24, 0.215, 0.17) * (0.7 + 0.5 * noise.z);
		m = cn * 1.5 * (1.0 - 0.6 * gone);
		rough = 0.58 + 0.3 * (noise.z - 0.5) + 0.25 * gone;
	} else {
		// Lime plaster, thin coat over coarse: cream here, grey there, sand along a break.
		vec3 scan = pattern(texture(plaster_albedo, p / 1.35).rgb, PLASTER_MEAN, 0.4);
		vec3 dirt = pattern(texture(stone_albedo, p / 0.71).rgb, STONE_MEAN, 0.3);
		m = (texture(stone_normal, p / 0.71).rg * 2.0 - 1.0) * (0.55 + 0.5 * edge) + cn * 0.8 * (1.0 - edge);
		col = mix(vec3(0.17, 0.152, 0.112), vec3(0.235, 0.215, 0.165), noise.z);
		col = mix(col, vec3(0.36, 0.35, 0.31), smoothstep(0.48, 0.64, noise.y * 0.6 + noise.x * 0.4));
		col *= scan * mix(vec3(1.0), dirt, 0.6) * (1.0 - 0.45 * cz.r);
		float grit = texture(noise_tex, p * 11.0).r;
		col = mix(col, mix(vec3(0.075, 0.066, 0.052), vec3(0.21, 0.19, 0.152), smoothstep(0.35, 0.68, grit)), 0.85 * edge);
		m += (vec2(grit, noise.z) - 0.5) * 2.4 * edge;
		rough = 0.93;
	}
	// Water carried dirt and rust down the wall and left them at its edges; where it stays, growth.
	float tide = smoothstep(0.08, 0.3, wet) * smoothstep(0.75, 0.4, wet);
	col *= mix(vec3(1.0), vec3(0.9, 0.77, 0.56), tide * (0.3 + 0.6 * noise.y));
	col *= mix(vec3(1.0), vec3(0.42, 0.42, 0.35), wet * 0.85);
	rough = mix(rough, 0.45, wet * 0.5 * (1.0 - edge));
	float green = smoothstep(0.62, 1.0, wet * 0.8 + (noise.z - 0.5) * 0.7 + noise.y * 0.35);
	float tuft = dot(texture(moss_tex, p / 0.31).rgb, vec3(0.33));
	col = mix(col, mix(vec3(0.03, 0.034, 0.014), vec3(0.1, 0.105, 0.042), smoothstep(0.05, 0.42, tuft)), green * 0.8);
	col *= mix(vec3(1.0), JOINT, joint_dirt(wpos.y, 0.0, false, noise));
	float shut = COLOR.r;
	ALBEDO = col * vec3(0.54, 0.5, 0.435) * mix(0.35, 1.0, smoothstep(0.1, 0.85, shut));
	m *= min(1.0, 0.8 / max(length(m), 0.001));
	vec3 flat_n = NORMAL;
	NORMAL = normalize(TANGENT * m.x + BINORMAL * m.y + NORMAL);
	ROUGHNESS = rough;
	SPECULAR = 0.35;
	AO = shut;
	AO_LIGHT_AFFECT = 0.5;
	IRRADIANCE = hero_light(UV2, vec3(wpos.x, min(wpos.y, 2.25), wpos.z), (INV_VIEW_MATRIX * vec4(flat_n, 0.0)).xyz, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
