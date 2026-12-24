shader_type spatial;
// The clinic's yard (tools/models/front_ground.py): one picture of the ground round the path, in metres, and the
// forest floor it runs out into. Where water stands it mirrors the house: the wall's own picture, read where the
// reflected eye meets the wall.

#include "res://src/shaders/street_light.gdshaderinc"
#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/rain.gdshaderinc"
#include "res://src/shaders/water.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D map_albedo : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D map_normal : hint_normal, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D map_data : repeat_disable, filter_linear_mipmap;       // open sky, wet (over 0.75: standing water), moss
uniform sampler2D litter_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D litter_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D stone_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D stone_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D wall_albedo : source_color, repeat_disable, filter_linear_mipmap;
uniform sampler2D wall_data : repeat_disable, filter_linear_mipmap;
uniform vec4 map_rect = vec4(-3.7, 14.08, 16.384, 8.192);
uniform vec4 torch_at = vec4(0.0);   // position, energy (0 = off): set by src/world/water.gd
uniform vec4 torch_to = vec4(0.0, 0.0, -1.0, 0.77);
uniform bool sheet = true;          // false: only the forest floor beyond the picture

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

// The same leaves front_ground.py laid at the edges of the picture.
vec3 forest(vec2 p, out vec3 m) {
	vec2 q = vec2(p.x, -p.y) / 2.3;
	vec3 c = texture(litter_albedo, q).rgb;
	float big = texture(noise_tex, p * 0.061).r;
	float mid = texture(noise_tex, p * 0.33 + 0.4).r;
	c = mix(vec3(dot(c, vec3(0.333))), c, 0.62) * vec3(0.52, 0.55, 0.62) * (0.55 + 0.9 * mid);
	m = normal_from_rg(texture(litter_normal, q).rg, 1.2);
	return mix(c, vec3(0.030, 0.034, 0.012) * (0.5 + mid), smoothstep(0.52, 0.66, big) * 0.75);
}

void fragment() {
	vec2 p = wpos.xz;
	vec3 look = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	vec3 m;
	vec3 col = forest(p, m);
	vec3 data = vec3(1.0, 0.25, 0.3);
	if (sheet) {
		vec2 at = (p - map_rect.xy) / map_rect.zw;
		vec3 c = texture(map_albedo, at).rgb;
		vec3 n = normal_from_rg(texture(map_normal, at).rg, 1.0);
		vec3 d = texture(map_data, at).rgb;
		float close = clamp(1.5 - length(VERTEX) / 3.2, 0.0, 1.0) * (1.0 - smoothstep(0.7, 0.8, d.g));
		vec2 q = p / 0.61;
		c *= mix(1.0, clamp(0.55 + 7.5 * dot(texture(stone_albedo, q).rgb, vec3(0.333)), 0.5, 1.6), close);
		n.xy += (texture(stone_normal, q).rg * 2.0 - 1.0) * 0.5 * close;
		// The picture runs out into the leaves at its far edges, not in a line.
		vec2 from = min(p - map_rect.xy, map_rect.xy + map_rect.zw - p);
		float edge = smoothstep(0.1, 0.9, min(from.x, map_rect.y + map_rect.w - p.y) + (texture(noise_tex, p * 0.4).r - 0.5) * 0.9);
		col = mix(col, c, edge);
		m = normalize(mix(m, n, edge));
		data = mix(data, d, edge);
	}
	// The rain has found the low places: joints, sunk flags, the hollows between the leaves.
	float rain = rain_reaches(wpos);
	float low = texture(noise_tex, p * 0.23 + 0.17).r * 0.6 + texture(noise_tex, p * 0.9).r * 0.4;
	float lum = dot(col, vec3(0.3, 0.59, 0.11));
	float pool = data.g + rain * (1.05 * smoothstep(0.43, 0.60, low) - 0.30 * data.b - 0.35 * smoothstep(0.05, 0.22, lum) * smoothstep(0.62, 0.50, low));
	float dry = as_day;
	float water = smoothstep(mix(0.66, 0.70, dry), 0.80, pool) * (sheet || dry > 0.5 ? 1.0 : smoothstep(0.60, 0.70, low));      // among the leaves it seeps away
	col = soaked(col, rain * (1.0 - 0.6 * data.b));
	vec3 n = vec3(m.x, m.z, m.y);
	float swim = texture(noise_tex, p * 0.8 + vec2(TIME * 0.012, 0.0)).r - texture(noise_tex, p * 0.8 + vec2(0.31, TIME * 0.010)).r;
	vec2 rings = water > 0.0 ? rain_rings(p, TIME) * rain * smoothstep(9.0, 4.0, length(VERTEX)) : vec2(0.0);
	vec3 calm = normalize(vec3(swim * 0.030 + rings.x * 0.10, 1.0, swim * 0.022 + rings.y * 0.10));
	n = normalize(mix(n, calm, water));
	// Standing water shows its bottom, dark, and over it what is mirrored.
	col = mix(col, col * vec3(0.34, 0.33, 0.30), water);
	float gloss = clamp(max(data.g, rain * 0.75) * 1.1, 0.0, mix(0.8, 0.7, dry)) * (1.0 - data.b);
	vec3 shine = street_gleam(look, n, 0.42 * gloss, data.r);
	if (water > 0.0) {
		vec3 r = reflect(-look, n);
		vec3 seen = mix(vec3(0.05, 0.055, 0.042), vec3(0.62, 0.67, 0.66) * mix(0.25, 1.0, as_day), smoothstep(0.05, 0.55, r.y + (texture(noise_tex, r.xz * 1.3).r - 0.5) * 0.5)) * sky_left;
		if (real_sky > 0.5) {
			seen = yard_seen(r, (texture(noise_tex, r.xz * 1.3).r - 0.5) * 0.5);
		}
		float far = (14.1 - wpos.z) / min(r.z, -1e-3);
		vec3 hit = wpos + r * far;
		if (r.z < 0.0 && hit.y < 6.5 && hit.x > -0.1 && hit.x < 16.1) {
			vec2 w = vec2((hit.x + 0.15) / 16.384, 1.0 - (hit.y + 0.12) / 6.656);
			// The house, by what is left of the sky and by the torch that is on it.
			seen = textureLod(wall_albedo, w, 2.0).rgb * (street_sky(vec3(0.0, 0.0, 1.0)) * textureLod(wall_data, w, 0.0).r + vec3(1.0, 0.95, 0.88) * torch_falls(hit, vec3(0.0, 0.0, 1.0), torch_at, torch_to) * 0.32 * (1.0 - dry));
			if (real_sky > 0.5) {
				seen += textureLod(wall_albedo, w, 2.0).rgb * beam_light * max(beam_dir.z, 0.0) * 0.6;
			}
		}
		float f = 0.03 + 0.97 * pow(1.0 - clamp(dot(look, n), 0.0, 1.0), 5.0);
		shine = mix(shine, seen * f, water);
	}
	float mist = max(street_mist(wpos), 0.0);
	NORMAL = normalize(mat3(VIEW_MATRIX) * n);
	ALBEDO = col * (1.0 - mist);
	ROUGHNESS = mix(mix(0.93, mix(0.34, 0.5, dry), gloss), mix(0.07, 0.06, dry), water);
	SPECULAR = mix(mix(0.4, 0.3, dry), 0.5, water);
	AO = data.r;
	AO_LIGHT_AFFECT = real_sky > 0.5 ? 0.15 : 0.7;      // real shadows shade the real beam
	IRRADIANCE = vec4(street_light(vec3(0.0, 1.0, 0.0), n, 1.0), 1.0);
	EMISSION = (shine + col * street_bounce(vec3(0.0, 1.0, 0.0), data.r)) * (1.0 - mist) + mist_towards(-look) * mist;
}
