#ifndef STREET_SKY_KNOWN
#define STREET_SKY_KNOWN
global uniform vec3 sky_left;         // how much of the day is left (src/world/night.gd)
global uniform float as_day;          // 1 the dull day, 0 the night
#include "res://src/shaders/open_sky.gdshaderinc"
// Daylight in the yard on a wet, overcast morning. Nothing out here is in the light bake, and nothing
// that shades it moves: the scripts that model it (tools/models/front_kit.py) work out how much sky each
// spot sees, and this says what that sky sends. Brightest overhead, warmer where the mist glows on the left.

const vec3 STREET_GLOW = vec3(-0.622, 0.502, 0.602);
const vec3 STREET_MIST = vec3(0.665, 0.672, 0.620);     // the far end of everything (main.gd's fog is the same)

// The mist itself shines with what lights it, and at night that is next to nothing: a shade more than the trees in it.
vec3 mist_tone() {
	return STREET_MIST * sky_left * mix(0.20, 1.0, as_day);
}

// The same for whoever looks towards `d`: under the real sky mist is not one colour all round.
vec3 mist_towards(vec3 d) {
	if (real_sky > 0.5) {
		return mist_shine(d);
	} else {
		return mist_tone();
	}
}

// How much of what stands at `p` the mist has taken: nothing in the yard, a grey shape at 20 m, white at 35.
float street_mist(vec3 p) {
	float deep = clamp((length(p.xz - vec2(5.0, 19.0)) - 8.5) / 26.0, 0.0, 1.0);
	if (real_sky > 0.5) {
		return mist_takes(26.0 * deep, p.y);
	}
	return min(0.98 * smoothstep(-0.12, 0.88, deep) + 0.22 * smoothstep(0.02, 0.3, deep) * smoothstep(2.6, -0.2, p.y) - 0.05, 0.98);
}

vec3 street_sky(vec3 n) {
	if (real_sky > 0.5) {
		// The trees all round stand before the lowest fifth of it.
		return sky_card(n) * (0.82 + 0.12 * n.y);
	}
	float up = n.y * 0.5 + 0.5;
	vec3 sky = mix(vec3(0.165, 0.152, 0.112), vec3(0.93, 0.955, 0.92), up * up * (1.9 - 0.9 * up));
	return (sky + vec3(0.42, 0.385, 0.295) * smoothstep(-0.35, 1.0, dot(n, STREET_GLOW))) * sky_left;
}

// What does not see the sky sees the yard: leaves and stone, bright when the sun is on them. That is the light under
// a canopy and in the corners. `open`: the share that is sky.
vec3 street_bounce(vec3 n, float open) {
	if (real_sky > 0.5) {
		return (yard_below() * 0.62 + street_sky(n) * 0.05) * (1.0 - open) * (0.75 - 0.25 * n.y);
	}
	return vec3(0.0);
}

// Light on a surface that faces `n` and is roughened to `bumped`, seeing `open` of its share of the sky.
vec3 street_light(vec3 n, vec3 bumped, float open) {
	return street_sky(normalize(mix(n, bumped, 1.35))) * open + street_bounce(n, open);
}

// The sky again in a wet or glazed surface. `look` points to the eye.
vec3 street_gleam(vec3 look, vec3 bumped, float gloss, float open) {
	vec3 r = reflect(-look, bumped);
	float f = 0.03 + 0.97 * pow(1.0 - clamp(dot(look, bumped), 0.0, 1.0), 5.0);
	if (real_sky > 0.5) {
		return yard_seen(r, 0.0) * f * gloss * open;
	}
	// Trees stand all round: what is mirrored near the horizon is dark, except towards the glow.
	float high = smoothstep(0.02, 0.45, r.y + 0.25 * max(dot(r, STREET_GLOW), 0.0));
	return mix(vec3(0.06, 0.065, 0.05), vec3(0.85, 0.92, 0.93) * mix(0.35, 1.0, as_day), high) * f * gloss * open * sky_left;
}

#endif
