// How a lamp falls on something small enough to hold up to your face. The torch
// is made for a corridor: at arm's length it is fifteen times too bright and a
// letter would be a blank white sheet. An eye would have closed down by then,
// so what comes in over a comfortable amount is let in ever more slowly.

const float EASY = 2.6;        // up to here a light is what it is
const float ROOM = 2.4;        // and past it, however bright, at most this much is added

void light() {
	float ndl = clamp(dot(NORMAL, LIGHT), 0.0, 1.0);
	vec3 come = LIGHT_COLOR * ATTENUATION / PI;
	float much = max(max(come.r, come.g), max(come.b, 0.0001));
	float over = max(much - EASY, 0.0);
	come *= (min(much, EASY) + over / (1.0 + over / ROOM)) / much;
	DIFFUSE_LIGHT += come * ndl * (1.0 - METALLIC);
	vec3 h = normalize(VIEW + LIGHT);
	float ndh = clamp(dot(NORMAL, h), 0.0, 1.0);
	float ldh = clamp(dot(LIGHT, h), 0.0, 1.0);
	float a = max(ROUGHNESS * ROUGHNESS, 0.004);
	float d = ndh * ndh * (a * a - 1.0) + 1.0;
	float lobe = a * a / (d * d * max(ldh * ldh, 0.1) * (ROUGHNESS * 4.0 + 2.0));
	vec3 f0 = mix(vec3(0.045), ALBEDO, METALLIC);
	SPECULAR_LIGHT += come * ndl * min(lobe, 60.0) * f0 * SPECULAR_AMOUNT * SHINE;
}
