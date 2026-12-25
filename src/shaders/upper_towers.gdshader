shader_type spatial;
render_mode unshaded, shadows_disabled, fog_disabled;
// What you see through the torn roof: an overcast sky and two rings of empty towers
// (tools/models/upper_towers.py). One card lies over the hole; for each pixel the line of
// sight is followed out to each ring's own distance and looked up in a picture of the whole
// sky taken from the middle of the hole, so near and far towers part as you walk.

global uniform vec3 sky_left;         // how much of the day is left (src/world/night.gd)
global uniform float as_day;          // 1 the dull day, 0 the night
#include "res://src/shaders/open_sky.gdshaderinc"
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D towers : source_color, repeat_disable, filter_linear_mipmap;      // near ring left, far ring right
uniform vec3 zenith : source_color = vec3(0.945, 0.95, 0.925);
uniform vec3 haze : source_color = vec3(0.83, 0.845, 0.815);
uniform vec3 eye = vec3(7.9, 4.2, 6.3);        // where the picture was taken from
uniform vec2 rings = vec2(21.0, 62.0);         // how far off they stand
uniform float widest = 78.0;                   // degrees from straight up to the rim of the picture
uniform float power = 0.95;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

vec4 ring(vec3 from, vec3 dir, float away, float page) {
	// Out to a wall standing `away` round the middle of the hole.
	float a = max(dot(dir.xz, dir.xz), 1e-5);
	float b = dot(from.xz, dir.xz);
	float t = (sqrt(max(b * b - a * (dot(from.xz, from.xz) - away * away), 0.0)) - b) / a;
	vec3 q = normalize(from + dir * t);
	float tilt = acos(clamp(q.y, -1.0, 1.0)) / radians(widest);
	vec2 disc = tilt * normalize(q.xz + vec2(1e-6));
	vec2 uv = vec2(0.5) + 0.5 * vec2(disc.x, -disc.y) * min(1.0, 0.985 / max(tilt, 1e-4));
	vec4 c = texture(towers, vec2((uv.x + page) * 0.5, uv.y));
	c.a *= smoothstep(0.02, 0.10, tilt);
	return c;
}

void fragment() {
	vec3 o = CAMERA_POSITION_WORLD;
	vec3 dir = normalize(wpos - o);
	vec2 up = dir.xz / max(dir.y, 0.12);
	float cloud = texture(noise_tex, up * 0.13 + TIME * 0.0009).r * 0.65 + texture(noise_tex, up * 0.37 - TIME * 0.0016).r * 0.35;
	vec3 col = mix(haze * 0.80, zenith * 1.10, smoothstep(0.28, 0.70, cloud));
	vec4 far = ring(o - eye, dir, rings.y, 1.0);
	vec4 near = ring(o - eye, dir, rings.x, 0.0);
	col = mix(col, far.rgb, far.a);
	// Drift of mist between the two rings.
	col = mix(col, haze, 0.18 * smoothstep(0.35, 0.65, cloud));
	col = mix(col, near.rgb, near.a);
	ALBEDO = col * power * sky_left * mix(0.30, 1.0, as_day);
	if (real_sky > 0.5) {
		// The picture was taken under an even sky; what looks this way is lit from behind the eye, or it is not.
		vec3 n = normalize(vec3(-dir.x, 0.12, -dir.z));
		vec3 lit = sky_card(n) * 1.25 + beam_light * max(dot(n, beam_dir), 0.0) * 1.1;
		col = sky_seen(dir) + sky_disc(dir);
		col = mix(col, mix(far.rgb * lit, mist_shine(dir), mist_takes(rings.y * 0.5, dir.y * 24.0)), far.a);
		col = mix(col, mix(near.rgb * lit, mist_shine(dir), mist_takes(rings.x * 0.5, dir.y * 12.0)), near.a);
		ALBEDO = col;
	}
}
