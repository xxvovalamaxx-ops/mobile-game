#ifndef STREET_SKY_KNOWN
#define STREET_SKY_KNOWN
// Daylight in the yard on a wet, overcast morning. Nothing out here is in the light bake, and nothing
// that shades it moves: the scripts that model it (tools/models/front_kit.py) work out how much sky each
// spot sees, and this says what that sky sends. Brightest overhead, warmer where the mist glows on the left.

const vec3 STREET_GLOW = vec3(-0.622, 0.502, 0.602);
const vec3 STREET_MIST = vec3(0.60, 0.645, 0.625);     // the far end of everything (main.gd's fog is the same)

vec3 street_sky(vec3 n) {
	float up = n.y * 0.5 + 0.5;
	vec3 sky = mix(vec3(0.075, 0.076, 0.060), vec3(0.80, 0.87, 0.88), up * up * (1.9 - 0.9 * up));
	return sky + vec3(0.30, 0.275, 0.215) * smoothstep(-0.35, 1.0, dot(n, STREET_GLOW));
}

// Light on a surface that faces `n` and is roughened to `bumped`, seeing `open` of its share of the sky.
vec3 street_light(vec3 n, vec3 bumped, float open) {
	return street_sky(normalize(mix(n, bumped, 1.35))) * open;
}

// The sky again in a wet or glazed surface. `look` points to the eye.
vec3 street_gleam(vec3 look, vec3 bumped, float gloss, float open) {
	vec3 r = reflect(-look, bumped);
	float f = 0.03 + 0.97 * pow(1.0 - clamp(dot(look, bumped), 0.0, 1.0), 5.0);
	// Trees stand all round: what is mirrored near the horizon is dark, except towards the glow.
	float high = smoothstep(0.02, 0.45, r.y + 0.25 * max(dot(r, STREET_GLOW), 0.0));
	return mix(vec3(0.06, 0.065, 0.05), vec3(0.85, 0.92, 0.93), high) * f * gloss * open;
}

#endif
