// It has been raining for hours. What that does to stone, plaster and dirt in the yard: soaked through it goes dark,
// and on whatever lies flat stands a skin of water, thin on the high places, deep enough to mirror in the low ones.

const vec4 RAIN_PORCH = vec4(2.7, 6.5, 13.9, 15.35);      // dry under the canopy: x from, to, z from, to

// How much of the rain reaches a spot. The wind carries some in under the canopy's edge.
float rain_reaches(vec3 p) {
	vec2 in_from = min(p.xz - RAIN_PORCH.xz, RAIN_PORCH.yw - p.xz);
	float under = smoothstep(-0.10, 0.45, min(in_from.x, in_from.y)) * step(p.y, 2.9);
	return (1.0 - 0.72 * under) * (1.0 - step(0.99, sky_left.g));      // the day keeps its drier look
}

// Wet stone keeps its colour and loses half its light.
vec3 soaked(vec3 col, float wet) {
	float l = dot(col, vec3(0.3, 0.59, 0.11));
	return mix(col, mix(vec3(l), col, 1.18) * 0.50, wet);
}

// The tilt of water under falling drops: every cell gets one now and then, never twice on one spot.
vec2 rain_rings(vec2 p, float t) {
	vec2 tilt = vec2(0.0);
	for (int layer = 0; layer < 2; layer++) {
		vec2 q = p * (layer == 0 ? 3.1 : 4.7) + float(layer) * 7.3;
		vec2 cell = floor(q);
		vec4 h = fract(sin(vec4(dot(cell, vec2(127.1, 311.7)), dot(cell, vec2(269.5, 183.3)), dot(cell, vec2(419.2, 371.9)), dot(cell, vec2(91.3, 57.1)))) * 43758.5);
		float beat = t * (0.9 + 0.8 * h.z) + h.w * 9.0;
		float age = fract(beat);
		vec2 miss = fract(h.xy + floor(beat) * vec2(0.618, 0.382)) * 0.5 + 0.25;
		vec2 d = fract(q) - miss;
		float r = max(length(d), 0.01);
		float ring = r - age * 0.42;
		tilt += d / r * sin(ring * 46.0) * exp(-ring * ring * 260.0) * (1.0 - age) * (1.0 - age) * smoothstep(0.5, 0.36, max(abs(fract(q.x) - 0.5), abs(fract(q.y) - 0.5)));
	}
	return tilt;
}
