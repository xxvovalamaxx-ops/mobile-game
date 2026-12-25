// What the leaves and the stems of the corridor's ivy share (src/world/hero_ivy.gd).

#include "res://src/shaders/baked.gdshaderinc"

uniform float sway = 0.03;      // Mats.set_wind turns this up when a draught comes through
uniform float street = 0.0;     // 1 for a plant out in the yard, under the open sky (hero_front.gd)

// How far a point has swung that hangs `drop` metres below its hold. Everything
// on one shoot shares a phase, so leaves stay on their stem.
vec3 ivy_swing(float drop, float phase) {
	float gust = 0.55 + 0.45 * sin(TIME * 0.21 + phase * 0.3);
	vec2 to = vec2(sin(TIME * 0.9 + phase) + 0.3 * sin(TIME * 2.3 + phase * 2.1), cos(TIME * 0.71 + phase * 1.7));
	to *= drop * (0.3 + 0.7 * min(drop, 1.2)) * gust * sway;
	return vec3(to.x, 0.0, to.y);
}

// The light in the air here, kept as how much comes from each of six sides
// and one colour, so the pixels can ask for any direction without a lookup.
void ivy_air(vec3 wpos, out vec3 plus, out vec3 minus, out vec3 tone) {
	if (street > 0.5 && real_sky > 0.5) {
		vec3 all = max(vec3(sky_red.w, sky_green.w, sky_blue.w), vec3(1e-9));
		float whole = dot(all, vec3(0.3, 0.59, 0.11));
		for (int axis = 0; axis < 3; axis++) {
			vec3 n = vec3(0.0);
			n[axis] = 1.0;
			plus[axis] = dot(street_sky(n), vec3(0.3, 0.59, 0.11));
			minus[axis] = dot(street_sky(-n), vec3(0.3, 0.59, 0.11));
		}
		tone = all / whole;
		return;
	}
	if (street > 0.5) {
		// The overcast sky of street_light.gdshaderinc from the same six sides.
		plus = vec3(0.34, 0.98, 0.50);
		minus = vec3(0.47, 0.09, 0.34);
		tone = vec3(0.95, 1.01, 0.99) * sky_left;
		return;
	}
	vec3 lum = vec3(0.3, 0.59, 0.11);
	float stack = air_cells.z * 6.0;
	vec3 sum = vec3(0.0);
	for (int axis = 0; axis < 3; axis++) {
		for (int back = 0; back < 2; back++) {
			vec3 n = vec3(0.0);
			n[axis] = back == 0 ? 1.0 : -1.0;
			vec3 p = (wpos + n * 0.10 - air_origin) / air_size;
			float deep = clamp(p.z * air_cells.z, 0.5, air_cells.z - 0.5) + float(axis * 2 + back) * air_cells.z;
			vec3 got = layers_to_light(textureLod(air_light, vec3(p.xy, deep / stack), 0.0));
			if (torch_air_on > 0.5) {
				got += textureLod(torch_air, vec3(p.xy, deep / stack), 0.0).rgb;
			}
			sum += got;
			if (back == 0) {
				plus[axis] = dot(got, lum);
			} else {
				minus[axis] = dot(got, lum);
			}
		}
	}
	tone = sum / max(dot(sum, lum), 1e-4);
}

float ivy_air_from(vec3 n, vec3 plus, vec3 minus) {
	return dot(n * n, mix(minus, plus, step(vec3(0.0), n)));
}
