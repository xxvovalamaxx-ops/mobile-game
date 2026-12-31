shader_type spatial;
render_mode unshaded, shadows_disabled;
// What you see through the two torn slabs: an overcast sky and the empty towers
// round the clinic, going grey with distance. One card lies over the hole in the
// roof; for each pixel the line of sight is followed out to a few boxes, so the
// towers stand up straight, lean in as you look up, and cost nothing elsewhere.

global uniform vec3 sky_left;         // how much of the day is left (src/world/night.gd)
global uniform float as_day;          // 1 the dull day, 0 the night
#include "res://src/shaders/open_sky.gdshaderinc"
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 zenith : source_color = vec3(0.86, 0.90, 0.91);
uniform vec3 haze : source_color = vec3(0.74, 0.79, 0.79);
uniform float power = 0.9;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

// Where a ray from `o` enters the box: distance, and which face. Far away if it misses.
vec2 tower(vec3 o, vec3 inv, vec3 lo, vec3 hi) {
	vec3 a = (lo - o) * inv;
	vec3 b = (hi - o) * inv;
	vec3 near = min(a, b);
	vec3 far = max(a, b);
	float t = max(max(near.x, near.y), near.z);
	return t > 0.0 && t < min(min(far.x, far.y), far.z) ? vec2(t, near.x >= t ? 0.0 : (near.z >= t ? 1.0 : 2.0)) : vec2(1e5, 0.0);
}

void fragment() {
	vec3 o = CAMERA_POSITION_WORLD;
	vec3 dir = normalize(wpos - o);
	vec2 up = dir.xz / max(dir.y, 0.1);
	float cloud = texture(noise_tex, up * 0.16 + TIME * 0.0009).r * 0.65 + texture(noise_tex, up * 0.45 - TIME * 0.0016).r * 0.35;
	vec3 col = mix(haze * 0.86, zenith * 1.12, smoothstep(0.28, 0.68, cloud));
	vec3 inv = 1.0 / (dir + vec3(1e-5));
	// Middle of the hole is about (7.9, 6.3). They are tall and close; that is why it feels like a well.
	vec2 hit = tower(o, inv, vec3(30.0, 0.0, -9.0), vec3(48.0, 74.0, 7.0));
	float own = 1.0;
	vec2 next = tower(o, inv, vec3(-34.0, 0.0, -26.0), vec3(-13.0, 62.0, -8.0));
	if (next.x < hit.x) { hit = next; own = 2.0; }
	next = tower(o, inv, vec3(21.0, 0.0, 24.0), vec3(37.0, 58.0, 41.0));
	if (next.x < hit.x) { hit = next; own = 3.0; }
	next = tower(o, inv, vec3(3.0, 0.0, -52.0), vec3(24.0, 108.0, -34.0));
	if (next.x < hit.x) { hit = next; own = 4.0; }
	next = tower(o, inv, vec3(-42.0, 0.0, 14.0), vec3(-22.0, 88.0, 36.0));
	if (next.x < hit.x) { hit = next; own = 5.0; }
	vec3 stone = vec3(0.0);
	if (hit.x < 9e4) {
		vec3 p = o + dir * hit.x;
		float side = hit.y < 0.5 ? p.z : p.x;
		vec2 cell = vec2(side / 2.3, p.y / 3.0) + own * 0.37;
		vec2 f = fract(cell);
		vec2 soft = clamp(fwidth(cell) * 1.2, vec2(0.02), vec2(0.4));
		float gone = texture(noise_tex, floor(cell) * 0.137 + own * 0.21).r;
		float wear = texture(noise_tex, vec2(side, p.y) * 0.021 + own * 0.3).r;
		// Floor slabs as thin pale bands, parapets under dark rooms, here and there a front that has fallen in.
		float room = smoothstep(0.40, 0.40 + soft.y, f.y) * smoothstep(0.97, 0.97 - soft.y, f.y) * smoothstep(0.14, 0.14 + soft.x, f.x) * smoothstep(0.94, 0.94 - soft.x, f.x);
		room = max(room, smoothstep(0.57, 0.61, gone) * smoothstep(0.12, 0.12 + soft.y, f.y));
		vec3 wall = mix(vec3(0.30, 0.31, 0.29), vec3(0.15, 0.16, 0.145), smoothstep(0.35, 0.65, wear)) * (hit.y < 0.5 ? 1.0 : 0.78);
		wall *= 0.80 + 0.35 * smoothstep(0.10, 0.02, f.y);
		wall = mix(wall, vec3(0.045, 0.05, 0.05) + 0.05 * gone, room * 0.85);
		// Creeper hangs down them from every ledge.
		float creeper = smoothstep(0.54, 0.66, texture(noise_tex, vec2(side * 0.060, p.y * 0.019) + own * 0.7).r + 0.16 * (1.0 - f.y) - 0.05);
		wall = mix(wall, vec3(0.050, 0.075, 0.030) * (0.7 + wear), creeper * 0.8);
		stone = wall;
		// Broken tops: the wall gives way to air in bites.
		float mist = 1.0 - exp(-hit.x * 0.0125);
		col = mix(wall * 1.6, col, clamp(mist + 0.10, 0.0, 1.0));
	}
	ALBEDO = col * power * sky_left * mix(0.30, 1.0, as_day);
	if (real_sky > 0.5) {
		col = sky_seen(dir) + sky_disc(dir);
		if (hit.x < 9e4) {
			vec3 n = hit.y < 0.5 ? vec3(-sign(dir.x), 0.0, 0.0) : (hit.y < 1.5 ? vec3(0.0, 0.0, -sign(dir.z)) : vec3(0.0, -1.0, 0.0));
			// Each face by its own half of the sky, and by the sun if it looks that way. Air lies between, more of it low down.
			vec3 lit = sky_card(n) * 0.8 + beam_light * max(dot(n, beam_dir), 0.0);
			col = mix(stone * lit, mist_shine(dir), mist_takes(hit.x * 0.5, (o + dir * hit.x).y * 0.5) * 0.8);
		}
		ALBEDO = col;
	}
}
