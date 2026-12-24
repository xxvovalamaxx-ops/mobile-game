shader_type spatial;
render_mode blend_premul_alpha, depth_draw_never;
// Rain that has stood for years in the low places of a floor (the extra "water", src/world/standing_water.gd): one flat
// sheet a room, laid over what is there. How deep it is comes from a picture of the real floor's hollows
// (tools/water/hollows.py), so its outline is where level water cuts the slabs as they lie.
//
// What it mirrors: a room is a box, the yard is the front of the house. The reflected eye is followed to the side it
// meets, that side's own colours are read there (tools/water/pictures.gd) and lit as it is lit now: by the bake, by the
// sky, and by the torch, wherever that points. So the image keeps its place in the water as you walk, and costs one or
// two reads. Nothing is drawn twice.

#include "res://src/shaders/baked.gdshaderinc"
#include "res://src/shaders/rain.gdshaderinc"
#include "res://src/shaders/water.gdshaderinc"

global uniform float real_sky;
global uniform sampler2D sky_look : filter_linear, repeat_disable;
global uniform float sky_look_power;
global uniform vec3 beam_dir;
global uniform vec3 beam_light;

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D hollow_tex : repeat_disable, filter_linear_mipmap;      // depth, damp, silt
uniform sampler2D mirror_tex : source_color, repeat_disable, filter_linear_mipmap;
uniform sampler2D bark_tex : source_color, repeat_enable, filter_linear_mipmap;
uniform vec4 rect;                       // of the hollows: x, z, width, depth
uniform bool yard = false;
uniform vec3 lo;                         // the room; in the yard the canopy over the door
uniform vec3 hi;
uniform vec4 sides[5];                   // where each lies in the mirror's picture: -z +z top -x +x; yard: wall, fascia, underside
uniform vec4 wall;                       // yard: x, y, width, height of the wall in its picture
uniform float plane = 14.1;              // yard: and where it stands
uniform vec4 stems[4];                   // tree trunks near it: foot x, z, how thick, 1 = birch (0 thick: none)
uniform vec4 leans[4];                   // the same trunk 3 m up: x, z, how thick, how high it goes
uniform vec4 open_to[2];                 // holes the rain falls through: x, z, x, z
uniform vec4 ripples[6];                 // x, z, age, strength (age < 0: none)
uniform vec4 spring = vec4(0.0);         // where water keeps falling: x, z, strength
uniform vec4 torch_at = vec4(0.0);       // as in floor.gdshader
uniform vec4 torch_to = vec4(0.0, 0.0, -1.0, 0.77);
uniform vec3 torch_tone = vec3(1.0, 0.97, 0.9);
uniform float torch_spill = 1.0;         // the lamp that throws its light sideways
uniform bool night_glass = false;        // which of the two patterns its glass throws
uniform vec4 glow_at = vec4(0.0);        // the lamp that stands for what lit walls throw back: position, energy
uniform vec3 glow_tone = vec3(0.97, 0.98, 0.9);
uniform vec4 walker = vec4(0.0);         // x, z, height of the one who stayed, 1 = in this room
uniform float draught = 0.0;

varying vec3 wpos;
varying float open_water;         // told to light() by fragment(): how much of this spot is bare water

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	// The hollows say where the water is. A hair nearer to the eye, so that slabs that only just lie under it do not flicker through.
	vec3 to_eye = CAMERA_POSITION_WORLD - wpos;
	float far = length(to_eye);
	VERTEX += to_eye / max(far, 0.01) * min(0.006 + 0.0022 * far, 0.03);
}

vec3 bit(int side, vec2 at, float lod, out float a) {
	vec4 got = textureLod(mirror_tex, sides[side].xy + clamp(at, vec2(0.0), vec2(1.0)) * sides[side].zw, lod);
	a = got.a;
	return got.rgb;
}

float thins(float d, float range, float how) {
	float k = d / range;
	k *= k;
	k = max(1.0 - k * k, 0.0);
	return k * k * pow(max(d, 0.05), -how);
}

// The player's lamps on a surface, as the engine adds them up (src/player/player.gd): beam, spill, and the walls' own glow.
vec3 torch_on(vec3 p, vec3 facing) {
	if (torch_at.w <= 0.0) {
		return vec3(0.0);
	}
	vec3 ray = p - torch_at.xyz;
	float d = max(length(ray), 0.05);
	ray /= d;
	float square = max(dot(-ray, facing), 0.0);
	float ahead = dot(ray, torch_to.xyz);
	float edge = torch_to.w;
	float cone = ahead > edge ? 1.0 - pow(max((1.0 - ahead) / (1.0 - edge), 1e-4), 0.9) : 0.0;
	float off = sqrt(max(1.0 - ahead * ahead, 0.0)) / max(ahead, 0.05) * edge / sqrt(1.0 - edge * edge);
	float glass = night_glass ? 0.96 * pow(max(1.0 - off, 0.0), 1.9) : smoothstep(0.66, 0.20, off);
	vec3 sum = torch_tone * square * (torch_at.w * thins(d, 19.0, 0.85) * cone * glass + torch_spill * thins(d, 9.0, 1.3) * smoothstep(0.17, 0.75, ahead));
	vec3 glow = glow_at.xyz - p;
	float g = length(glow);
	return sum + glow_tone * glow_at.w * thins(g, night_glass ? 9.0 : 6.0, 1.1) * max(dot(glow, facing) / max(g, 0.05), 0.0);
}

vec3 open_sky(vec3 dir) {
	if (real_sky > 0.5) {
		vec2 at = vec2(atan(dir.x, dir.z) / TAU + 0.5, sqrt(acos(clamp(dir.y, 0.0, 1.0)) / (PI * 0.5)));
		return textureLod(sky_look, at, 0.0).rgb * sky_look_power;
	}
	return vec3(0.62, 0.67, 0.66) * mix(0.25, 1.0, as_day) * sky_left;
}

// The trunks and the one who walks: round things between the water and the walls. Returns how much they hide.
float standing(vec3 from, vec3 dir, float blurred, inout float first, inout vec3 seen) {
	float flat_way = max(dot(dir.xz, dir.xz), 1e-5);
	float hides = 0.0;
	for (int i = 0; i < 4; i++) {
		if (stems[i].z <= 0.0) {
			continue;
		}
		float t = dot(stems[i].xy - from.xz, dir.xz) / flat_way;
		// It leans: once more, with where it is at the height the ray gets there.
		vec2 foot = mix(stems[i].xy, leans[i].xy, (from.y + dir.y * t) / 3.0);
		t = dot(foot - from.xz, dir.xz) / flat_way;
		float up = from.y + dir.y * t;
		foot = mix(stems[i].xy, leans[i].xy, up / 3.0);
		float thick = max(mix(stems[i].z, leans[i].z, up / 3.0), 0.01);
		vec2 off = from.xz + dir.xz * t - foot;
		float side = dot(off, vec2(dir.z, -dir.x)) / sqrt(flat_way) / thick;      // -1 .. 1 across it
		float soft = 0.04 + blurred * t / thick * 0.10;
		float is = smoothstep(1.0 + soft, 1.0 - soft, abs(side)) * step(0.05, t) * step(t, first) * smoothstep(leans[i].w, leans[i].w - 0.4, up);
		if (is <= 0.0) {
			continue;
		}
		float turned = asin(clamp(side, -1.0, 1.0));
		vec2 back = -normalize(dir.xz);
		vec3 out_dir = vec3(back * cos(turned) + vec2(dir.z, -dir.x) / sqrt(flat_way) * sin(turned), 0.0).xzy;
		vec3 at = vec3(foot.x, up, foot.y) + out_dir * thick;
		vec3 bark = textureLod(bark_tex, vec2((turned + atan(back.x, back.y)) / TAU * 2.0, up * 0.55), 1.0 + blurred * t).rgb;
		bark = stems[i].w > 0.5 ? bark * 0.8 : vec3(dot(bark, vec3(0.333))) * vec3(0.20, 0.18, 0.145);
		bark *= mix(0.45, 1.0, smoothstep(0.0, 0.7, up));      // the foot of it is dark with wet
		seen = mix(seen, bark * (air_light_at(at, out_dir).rgb + torch_on(at, out_dir)), is * (1.0 - hides));
		hides = max(hides, is);
	}
	if (walker.w > 0.0) {
		float t = dot(walker.xy - from.xz, dir.xz) / flat_way;
		vec3 near = from + dir * t;
		float up = near.y / walker.z;
		float girth = up > 0.86 ? 0.13 : mix(0.17, 0.27, smoothstep(0.35, 0.75, up));
		float is = smoothstep(girth + 0.05, girth - 0.03, distance(near.xz, walker.xy)) * step(0.0, t) * step(up, 1.0) * step(t, first);
		vec3 round = normalize(vec3(near.x - walker.x, 0.0, near.z - walker.y) * 2.0 - vec3(dir.x, 0.0, dir.z));
		seen = mix(seen, vec3(0.062, 0.040, 0.028) * (air_light_at(near, round).rgb + torch_on(near, round)), is);
		hides = max(hides, is);
	}
	return hides;
}

vec3 room_seen(vec3 from, vec3 dir, float rough) {
	vec3 facing;
	vec3 hit = box_exit(from, dir, vec3(lo.x, -0.2, lo.z), hi, facing);
	vec3 u = (hit - lo) / (hi - lo);
	int side = facing.z > 0.5 ? 0 : (facing.z < -0.5 ? 1 : (abs(facing.y) > 0.5 ? 2 : (facing.x > 0.5 ? 3 : 4)));
	vec2 at = side == 0 ? vec2(u.x, 1.0 - u.y) : (side == 1 ? vec2(1.0 - u.x, 1.0 - u.y) : (side == 2 ? vec2(1.0 - u.x, u.z) : (side == 3 ? vec2(1.0 - u.z, 1.0 - u.y) : vec2(u.z, 1.0 - u.y))));
	float reach = distance(from, hit);
	float sky;
	vec3 seen = bit(side, at, log2(1.0 + reach * rough * 16.0), sky);
	seen = seen * (air_light_at(hit, facing).rgb + torch_on(hit, facing)) + open_sky(vec3(dir.x, max(dir.y, 0.25), dir.z)) * sky * sky;
	standing(from, dir, rough * 8.0, reach, seen);
	return seen;
}

vec3 yard_seen(vec3 from, vec3 dir, float rough) {
	// Wood all round: dark near the ground, the sky above it, with bare twigs between.
	float twigs = textureLod(noise_tex, vec2(atan(dir.x, dir.z) * 1.9, dir.y * 1.1), 0.0).r;
	float high = smoothstep(0.10, 0.62, dir.y + (twigs - 0.5) * 0.55);
	vec3 seen = mix(real_sky > 0.5 ? open_sky(dir) * 0.10 : vec3(0.05, 0.055, 0.042) * sky_left, open_sky(dir), high);
	float first = 60.0;
	if (dir.z < -1e-3) {
		float far = (plane - from.z) / dir.z;
		vec3 hit = from + dir * far;
		float a = 0.0;
		vec3 c = vec3(0.0);
		vec3 facing = vec3(0.0, 0.0, 1.0);
		vec2 at = vec2((hit.x - wall.x) / wall.z, 1.0 - (hit.y - wall.y) / wall.w);
		if (all(greaterThan(at, vec2(0.0))) && all(lessThan(at, vec2(1.0)))) {
			c = bit(0, at, log2(1.0 + far * rough * 24.0), a);
			c *= hit.x > lo.x && hit.x < hi.x && hit.y < lo.y ? 0.62 : 1.0;      // under the canopy
		}
		// The canopy stands out in front of it: first its edge, then its underside.
		float to_edge = (hi.z - from.z) / dir.z;
		vec3 edge = from + dir * to_edge;
		float to_under = (lo.y - from.y) / max(dir.y, 1e-3);
		vec3 under = from + dir * to_under;
		float a2;
		if (from.z > hi.z && edge.x > lo.x && edge.x < hi.x && edge.y > lo.y && edge.y < hi.y) {
			vec3 c2 = bit(1, vec2((edge.x - lo.x) / (hi.x - lo.x), 1.0 - (edge.y - lo.y) / (hi.y - lo.y)), log2(1.0 + to_edge * rough * 24.0), a2);
			if (a2 > 0.4) {
				c = c2;
				a = a2;
				hit = edge;
				far = to_edge;
			}
		} else if (under.x > lo.x && under.x < hi.x && under.z > lo.z && under.z < hi.z) {
			vec3 c2 = bit(2, vec2(1.0 - (under.x - lo.x) / (hi.x - lo.x), (under.z - lo.z) / (hi.z - lo.z)), log2(1.0 + to_under * rough * 24.0), a2);
			if (a2 > 0.4) {
				c = c2;
				a = a2;
				hit = under;
				far = to_under;
				facing = vec3(0.0, -1.0, 0.0);
			}
		}
		if (a > 0.0) {
			vec3 light = (facing.y < 0.0 ? street_light(facing, facing, 0.6) : street_light(facing, facing, 0.75)) + torch_on(hit, facing);
			light += real_sky * beam_light * max(dot(beam_dir, facing), 0.0);      // sun or moon full on the front
			seen = mix(seen, c * light, smoothstep(0.2, 0.8, a));
			first = mix(first, far, step(0.5, a));
		}
	}
	standing(from, dir, rough * 8.0, first, seen);
	return seen;
}

void fragment() {
	vec2 p = wpos.xz;
	vec3 look = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	vec4 hollow = texture(hollow_tex, (p - rect.xy) / rect.zw);
	float fine = texture(noise_tex, p * 3.7).r;
	float slow = texture(noise_tex, p * 0.41 + vec2(0.31, 0.77)).r;
	float mm = (hollow.r - 0.25) * 32.0 + (fine - 0.5) * 2.4;
	float cover = smoothstep(0.0, 0.25 + fwidth(mm), mm);
	float damp = clamp(hollow.g * (0.72 + 0.6 * fine), 0.0, 1.0);

	// How its skin tilts: hardly at all, until something falls into it.
	vec3 wave = vec3(film_slope(p, TIME, slow, 0.0022 + draught * 0.030), 0.0);
	if (cover > 0.0) {
		for (int i = 0; i < 6; i++) {
			if (ripples[i].z >= 0.0) {
				wave += ring_train(p - ripples[i].xy, ripples[i].z, ripples[i].w * 1.3);
			}
		}
		if (spring.z > 0.0) {
			wave += drip_rings(p - spring.xy, TIME, spring.z);
		}
		float rain = yard ? rain_reaches(wpos) : 0.0;
		for (int i = 0; i < 2; i++) {
			vec2 in_from = min(p - open_to[i].xy, open_to[i].zw - p);
			rain = max(rain, smoothstep(-0.12, 0.35, min(in_from.x, in_from.y)) * (1.0 - as_day) * 0.7 * step(0.01, open_to[i].z));
		}
		if (rain > 0.0) {
			wave.xy += rain_rings(p, TIME) * rain * 0.040 * smoothstep(11.0, 3.0, length(VERTEX));
		}
	}
	vec3 n = normalize(vec3(-wave.x, 1.0, -wave.y));
	NORMAL = normalize(mat3(VIEW_MATRIX) * n);

	// Dust, pollen and what the leaves gave off: a skin on it in the still corners. Elsewhere it is clean.
	float scum = smoothstep(0.52, 0.74, slow + (fine - 0.5) * 0.3) * 0.55 + hollow.b * 0.5;
	float rough = 0.03 + 0.10 * scum;
	float facing_it = clamp(dot(look, n), 0.0, 1.0);
	float g = 1.0 - facing_it;
	// A little more than clean water sends back (0.02 and the fifth power): there is a film on it, and years of silt just below.
	float back = 0.035 + 0.95 * pow(g, 3.4);
	vec3 r = reflect(-look, n);
	r = normalize(vec3(r.x, max(r.y, 0.012), r.z));
	vec3 seen = vec3(0.0);
	if (cover > 0.01) {
		seen = yard ? yard_seen(wpos, r, rough) : room_seen(wpos, r, rough);
	}

	// Through it: brown as tea, the floor soaked dark below. Round it: stone that has drawn it up, and silt it left.
	float deep = clamp(mm, 0.0, 24.0);
	float hides = 1.0 - 0.46 * exp(-deep * 0.075);      // wet stone is dark at once, whatever stands on it
	vec3 tea = vec3(0.0085, 0.0066, 0.0044) * (1.0 - exp(-deep * 0.13));
	float mud = clamp(hollow.b * smoothstep(0.30, 0.62, fine * 0.6 + slow * 0.5), 0.0, 1.0) * smoothstep(5.0, 1.0, deep);
	vec3 silt = vec3(0.060, 0.049, 0.034) * (0.55 + 0.9 * fine);
	float veil = mix(damp * 0.36, hides, cover);
	// Under a ring the light gathers and thins on the bottom.
	float gather = clamp(1.0 + wave.z * 5.0, 0.4, 2.2);
	vec3 body = tea * cover * gather;
	hides = clamp(hides + (1.0 - gather) * 0.22, 0.0, 1.0);
	body = mix(body, silt * mix(1.0, 0.62, cover), mud * 0.62);
	veil = mix(veil, 1.0, mud * 0.62);
	float clear = 1.0 - mud * 0.75;

	open_water = cover * clear;
	ALBEDO = body;
	ALPHA = veil;
	EMISSION = seen * back * cover * clear;
	ROUGHNESS = mix(0.42, rough + 0.03, cover);
	SPECULAR = 0.0;                                   // light() does it: the captures know nothing of the torch, and are left out
	IRRADIANCE = air_light_at(wpos, vec3(0.0, 1.0, 0.0));
}

void light() {
	float nl = max(dot(NORMAL, LIGHT), 0.0);
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * nl / PI;
	// The lamp itself, or the moon, in the water.
	vec3 h = normalize(LIGHT + VIEW);
	float nh = max(dot(NORMAL, h), 0.0);
	float a = ROUGHNESS * ROUGHNESS + 0.003;
	float d = nh * nh * (a * a - 1.0) + 1.0;
	float spread = min(a * a / (PI * d * d), LIGHT_IS_DIRECTIONAL ? 600.0 : 12.0);
	float f = 1.0 - max(dot(LIGHT, h), 0.0);
	SPECULAR_LIGHT += LIGHT_COLOR * ATTENUATION * nl * spread * (0.02 + 0.98 * f * f * f * f * f) * 0.25 * open_water * min(SPECULAR_AMOUNT, 1.0);
}
