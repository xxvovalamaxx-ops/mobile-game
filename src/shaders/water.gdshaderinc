// Shallow water: how its skin tilts, and what it mirrors. There is no screen
// space reflection on phones and the captures are taken once with the torch
// off, so the torch's light on the walls is worked out from the room's box.

// Tilt of water that is never quite still: three small waves, no texture.
vec2 film_slope(vec2 p, float t, float warp, float amount) {
	float w = warp * 6.0;
	vec3 c = cos(vec3(dot(p, vec2(17.0, 6.0)) + t * 0.9 + w, dot(p, vec2(-9.0, 21.0)) - t * 1.2 + w * 1.4, dot(p, vec2(31.0, -19.0)) + t * 1.9 - w));
	return (vec2(17.0, 6.0) * c.x + vec2(-9.0, 21.0) * c.y + vec2(31.0, -19.0) * c.z * 0.6) * (amount * 0.045);
}

// One drop's rings: two or three low waves that widen and are gone in a second.
// Returns the tilt in xy and the height in z; trains add up, so they interfere.
vec3 ring_train(vec2 d, float age, float strength) {
	float r = max(length(d), 0.004);
	float off = r - 0.02 - age * 0.32;
	float wide = 0.026 + age * 0.045;
	float swell = exp(-off * off / (wide * wide) - age * 3.1) * strength * 0.5 / (1.0 + r * 2.0);
	float turn = off * 6.283 / (0.034 + age * 0.018);
	return vec3(d / r * cos(turn), sin(turn)) * swell;
}

// Where water keeps falling: a drop now and again, never twice on one spot.
vec3 drip_rings(vec2 d, float t, float strength) {
	vec2 beat = t * vec2(1.27, 0.83) + vec2(0.0, 0.41);
	vec2 drop = floor(beat);
	vec4 miss = fract(sin(drop.xxyy * vec4(12.99, 78.23, 39.35, 11.13)) * 43758.5) - 0.5;
	vec2 age = fract(beat) / vec2(1.27, 0.83);
	return ring_train(d - miss.xy * 0.07, age.x, strength) + ring_train(d - miss.zw * 0.07, age.y, strength * 0.7);
}

// ---------------------------------------------------------------- standing water
// The same on every floor: rain that has stood on dirt, 2 to 5 mm of it, brown
// as weak tea. You see the bottom through it. It has no outline: at its edge it
// is thinner than the grain of the stone. Depths are in millimetres.

// How far the film has closed over the grain.
float pool_cover(float mm, float soft) {
	return smoothstep(0.0, 1.0 + soft, mm);
}

// `bottom` is the wet stone under it, `churn` the height of a passing wave.
vec3 pool_colour(vec3 bottom, float mm, float churn) {
	mm = clamp(mm, 0.0, 14.0);
	return (bottom * 0.74 * exp(-mm * vec3(0.125, 0.150, 0.190)) + vec3(0.0140, 0.0112, 0.0078) * (1.0 - exp(-mm * 0.13))) * (1.0 + churn);
}

// Dust, silt and pollen lie on all of it: murky, never a mirror, and no hard
// line between a dull patch and a clear one.
float pool_rough(float dust) {
	return mix(0.12, 0.31, smoothstep(0.25, 0.80, dust));
}

// What share of the light water throws back, looked at from this steeply.
float pool_mirror(float cosine) {
	float g = 1.0 - clamp(cosine, 0.0, 1.0);
	float g2 = g * g;
	return 0.02 + 0.75 * g2 * g2 * g;      // the scum on it takes the rest
}

const float POOL_SPECULAR = 0.25;     // the engine's way of saying the same 0.02

// How wet through a thing is that lies in or beside a pool (x, z, radii; radius 0 = none).
float soaked_by(vec4 one, vec4 two, vec3 at, float ragged) {
	if (at.y > 0.12 || one.z <= 0.0) {
		return 0.0;
	}
	float r = length((at.xz - one.xy) / one.zw);
	r = two.z > 0.0 ? min(r, length((at.xz - two.xy) / two.zw)) : r;
	return 1.0 - smoothstep(0.98, 1.24, r + ragged);
}
const vec3 SOAKED = vec3(0.50, 0.44, 0.35);     // what is left of its colour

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
