#ifndef OPEN_SKY_KNOWN
#define OPEN_SKY_KNOWN
// The real sky (docs/swarm/HEAVENS.md), for every shader that needs it. All of this is only looked at while
// `real_sky` is 1. Brightness 1 is a white card under the old overcast, and the eye is already in it.

global uniform float real_sky;
global uniform vec3 beam_dir;         // towards the sun, or after dusk the moon
global uniform vec3 beam_light;       // on a white card held square to it
global uniform vec4 sky_red;
global uniform vec4 sky_green;
global uniform vec4 sky_blue;
global uniform sampler2D sky_look : repeat_enable, filter_linear;
global uniform float sky_look_power;
global uniform vec4 yard_air;         // the mist: how thick, how high it lies in metres (src/world/yard_sky.gd)

const float DISC = 0.00465;           // half the width of sun and moon, in radians

// The whole open sky, and the ground under it, on a white card that faces `n`.
vec3 sky_card(vec3 n) {
	vec4 v = vec4(n, 1.0);
	return max(vec3(dot(v, sky_red), dot(v, sky_green), dot(v, sky_blue)), vec3(0.0));
}

// How bright the sky is that way, without the discs. Below the horizon: what the horizon is.
vec3 sky_seen(vec3 d) {
	float down = sqrt(acos(clamp(d.y, 0.0, 1.0)) / 1.5707963);
	return textureLod(sky_look, vec2(atan(d.x, d.z) / 6.2831853 + 0.5, clamp(down, 0.016, 0.984)), 0.0).rgb * sky_look_power;
}

// Sun or moon itself, for whoever looks out through a gap. Cloud that hides it is in `beam_light` already.
vec3 sky_disc(vec3 d) {
	float off = length(d - beam_dir);
	float wide = max(fwidth(off), 1e-5);
	return min(beam_light * 46000.0, vec3(14.0)) * smoothstep(DISC + wide, DISC - wide, off);
}

// Too bright for the screen: each colour fills up by itself, as on film and as in heavens_sky, so that a low sun in the
// mist is gold before it is white.
vec3 film_holds(vec3 c) {
	float m = max(max(c.r, c.g), c.b);
	if (m <= 1.0) {
		return c;
	}
	float full = 1.1 * (pow(m, 0.35) - 1.0) + 0.01;
	return (1.0 - exp(-c / m * full)) / (1.0 - exp(-full)) * (2.0 - exp(1.0 - m));
}

// What a deep bank of mist shines with when you look towards `d`: the sky from every side at once, and the beam,
// which goes on mostly the way it came. Low sun has a long way through the mist, and reaches it weakened.
vec3 mist_shine(vec3 d) {
	vec3 all = max(vec3(sky_red.w, sky_green.w, sky_blue.w), vec3(0.0));      // the mean of all directions
	float high = max(beam_dir.y, 0.0);
	float left = exp(-0.32 * yard_air.x / (high + 0.045));
	float q = 1.49 - 1.4 * dot(d, beam_dir);
	float phase = 0.55 + 0.45 * 0.51 / (q * sqrt(q));
	return film_holds(all * 0.92 + beam_light * (left * phase * 0.25 + 0.5 * high * (1.0 - left)));
}

// What stands that way for somebody in the yard: the real sky, under it the trees, dark, with the mist between them.
vec3 yard_seen(vec3 d, float ragged) {
	return mix(sky_seen(normalize(vec3(d.x, max(d.y, 0.05), d.z))), mist_shine(d) * 0.42, smoothstep(0.52, 0.16, d.y + ragged));
}

// The yard's own ground from above: leaves and wet stone, by the sky and by the beam.
vec3 yard_below() {
	return (sky_card(vec3(0.0, 1.0, 0.0)) * 0.8 + beam_light * max(beam_dir.y, 0.0) * 0.5) * vec3(0.105, 0.092, 0.058);
}

// Looking out of the house: ground, wood, sky, and sun or moon when it stands there.
vec3 seen_outside(vec3 d, float ragged) {
	vec3 over = yard_seen(d, ragged) + sky_disc(d) * smoothstep(0.12, 0.40, d.y + ragged * 0.5 + 0.12);
	return mix(over, yard_below(), smoothstep(-0.04, -0.22, d.y));
}

// How much of what lies `far` metres off, `high` above the ground, the mist has taken.
float mist_takes(float far, float high) {
	return 1.0 - exp(-0.085 * yard_air.x * far * exp(-max(high, 0.0) / max(yard_air.y, 0.5)));
}

#endif
