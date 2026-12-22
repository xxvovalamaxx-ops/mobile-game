// Shallow water: how its skin tilts, and what it mirrors. There is no screen
// space reflection on phones and the captures are taken once with the torch
// off, so the torch's light on the walls is worked out from the room's box.

// Tilt of water that is never quite still: three small waves, no texture.
vec2 film_slope(vec2 p, float t, float warp, float amount) {
	float w = warp * 6.0;
	vec3 c = cos(vec3(dot(p, vec2(17.0, 6.0)) + t * 0.9 + w, dot(p, vec2(-9.0, 21.0)) - t * 1.2 + w * 1.4, dot(p, vec2(31.0, -19.0)) + t * 1.9 - w));
	return (vec2(17.0, 6.0) * c.x + vec2(-9.0, 21.0) * c.y + vec2(31.0, -19.0) * c.z * 0.6) * (amount * 0.045);
}

// One drop's rings: a short train of waves that widens, lengthens and dies.
// Returns the tilt in xy and the height in z; trains add up, so they interfere.
vec3 ring_train(vec2 d, float age, float strength) {
	float r = max(length(d), 0.004);
	float off = r - 0.03 - age * 0.36;
	float wide = 0.045 + age * 0.075;
	float swell = exp(-off * off / (wide * wide) - age * 1.35) * strength / (1.0 + r * 1.6);
	float turn = off * 6.283 / (0.042 + age * 0.02);
	return vec3(d / r * cos(turn), sin(turn)) * swell;
}

// Where a ray from inside a box leaves it. `facing` is that side's inward normal.
vec3 box_exit(vec3 from, vec3 dir, vec3 lo, vec3 hi, out vec3 facing) {
	vec3 safe = mix(vec3(-1.0), vec3(1.0), step(vec3(0.0), dir)) * max(abs(dir), vec3(1e-4));
	vec3 reach = (mix(lo, hi, step(vec3(0.0), dir)) - from) / safe;
	float first = min(reach.x, min(reach.y, reach.z));
	facing = -sign(safe) * step(reach, vec3(first));
	return from + dir * first;
}

// The torch on a surface: its beam, as the engine's own spotlight falls off,
// and the wide dim spill round it.
// `at` = position, energy; `to` = direction, cosine of the cone's half angle.
float torch_falls(vec3 p, vec3 facing, vec4 at, vec4 to) {
	vec3 ray = p - at.xyz;
	float d = max(length(ray), 0.05);
	ray /= d;
	float reach = max(1.0 - pow(d / 19.0, 4.0), 0.0);
	float ahead = dot(ray, to.xyz);
	float cone = clamp((ahead - to.w) / (1.0 - to.w), 0.0, 1.0);
	float spill = 0.2 * smoothstep(0.2, 0.9, ahead) / (1.0 + d * 0.4);
	return at.w * reach * reach * pow(d, -0.85) * (cone * cone + spill) * max(dot(-ray, facing), 0.0);
}
