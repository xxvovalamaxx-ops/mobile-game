// Daylight through the torn roof of the upper hall, as one large soft lamp: the light
// in the air (baked) is too coarse to shape a broken edge an arm's length across.

#include "res://src/shaders/open_sky.gdshaderinc"

uniform vec3 sky_color : source_color = vec3(0.80, 0.92, 1.0);
uniform float sky_power = 2.2;
uniform vec4 opening = vec4(8.22, 6.30, 1.5, 1.18);      // x, z, half length, half width of the hole in the roof
const float LID = 6.2;

vec3 sky_through(vec3 p, vec3 n) {
	vec2 past = max(abs(p.xz - opening.xy) - opening.zw, vec2(0.0));
	float light;
	if (p.y > LID - 0.05) {
		// In the break itself: half the sky, less the deeper under the slab.
		light = 0.5 * (0.75 + 0.6 * n.y) * smoothstep(0.55, 0.0, length(past) - (p.y - LID) * 0.6);
	} else {
		vec3 to = vec3(clamp(p.x, opening.x - opening.z, opening.x + opening.z), LID + 0.1, clamp(p.z, opening.y - opening.w, opening.y + opening.w)) - p;
		// Aim between the nearest point of the opening and its middle.
		to = mix(to, vec3(opening.x, LID + 0.1, opening.y) - p, 0.45);
		float r2 = dot(to, to);
		vec3 d = to / sqrt(r2);
		float size = 4.0 * opening.z * opening.w;
		light = max(dot(n, d), 0.0) * d.y * size / (3.14 * r2 + size);
		// The bright boards below throw a little back up.
		light += 0.020 * exp(-length(past) * 0.9) * (0.55 - 0.45 * n.y);
		// Down in the corridor only what comes on through the second hole.
		light *= p.y > 3.0 ? 1.0 : 0.55 * smoothstep(1.3, 0.5, length(p.xz - vec2(7.85, 6.3)));
	}
	// The baked air already holds most of it: then this only gives edges their shape.
	if (real_sky > 0.5) {
		return sky_card(vec3(0.0, 1.0, 0.0)) * light * 0.30;
	}
	return sky_left * sky_color * (sky_power * light * mix(1.0, 0.30, light_levels.w));
}
