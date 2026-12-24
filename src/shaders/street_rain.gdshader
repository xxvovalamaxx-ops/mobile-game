shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, shadows_disabled, depth_draw_never, fog_disabled;
// Thin steady rain over the yard: a box of drops that goes where the eye goes, so a few
// hundred are enough. The drops themselves stay put in the world; only the box moves.
// VERTEX is where the drop starts in the box, UV its corner, UV2.x 1 = a splash on the
// ground, UV2.y its own chance.

global uniform vec3 sky_left;         // how much of the day is left (src/world/night.gd)
global uniform float as_day;          // 1 the dull day, 0 the night
#include "res://src/shaders/open_sky.gdshaderinc"
uniform vec3 color : source_color = vec3(0.70, 0.76, 0.76);
uniform float strength = 0.40;
uniform vec3 box = vec3(13.0, 6.0, 13.0);
uniform float ground = -0.17;
uniform float wall = 14.25;              // the clinic's street wall: none falls behind it
uniform vec4 porch = vec4(2.6, 6.6, 14.0, 15.5);         // x from, x to, z from, z to
uniform vec4 bay = vec4(9.6, 14.5, 16.2, 18.4);          // the ambulance bay's roof
uniform vec3 lean = vec3(0.7, -7.6, -0.4);               // metres a second

varying float seen;

float open_sky(vec3 p) {
	float under = step(porch.x, p.x) * step(p.x, porch.y) * step(porch.z, p.z) * step(p.z, porch.w) * step(p.y, 3.0);
	under = max(under, step(bay.x, p.x) * step(p.x, bay.y) * step(bay.z, p.z) * step(p.z, bay.w) * step(p.y, 2.7));
	return step(wall, p.z) * step(ground, p.y) * (1.0 - under);
}

void vertex() {
	vec3 eye = CAMERA_POSITION_WORLD;
	vec2 c = UV * 2.0 - 1.0;
	vec3 p;
	if (UV2.x < 0.5) {
		vec3 way = lean * (0.85 + 0.3 * UV2.y);
		vec3 low = eye - box * 0.5;
		p = low + mod(VERTEX + way * TIME - low, box);
		vec3 along = normalize(way);
		float away = length(p - eye);
		vec3 side = normalize(cross(along, eye - p));
		float wide = max(0.0011, away * 0.0011);
		seen = open_sky(p) * strength * (0.0011 / wide * 0.6 + 0.4) * smoothstep(0.35, 1.2, away) * smoothstep(box.x * 0.5, box.x * 0.36, away);
		p += side * c.x * wide + along * c.y * 0.12;
	} else {
		float beat = TIME * (2.6 + UV2.y) + UV2.y * 17.0;
		vec2 jump = fract(sin(floor(beat) * vec2(12.99, 78.23) + UV2.y * 311.0) * 43758.5);
		float age = fract(beat);
		vec2 low = eye.xz - 3.5;
		vec2 at = low + mod(VERTEX.xz + jump * 7.0 - low, vec2(7.0));
		p = vec3(at.x, ground + 0.004, at.y);
		seen = open_sky(p + vec3(0.0, 0.01, 0.0)) * strength * 1.5 * smoothstep(0.30, 0.0, age) * smoothstep(3.5, 2.4, length(at - eye.xz));
		vec3 side = normalize(vec3(eye.z - p.z, 0.0, p.x - eye.x));
		p += side * c.x * (0.005 + age * 0.045) + vec3(0.0, (c.y * 0.5 + 0.5) * (0.006 + age * 0.05), 0.0);
	}
	VERTEX = (inverse(MODEL_MATRIX) * vec4(p, 1.0)).xyz;
}

void fragment() {
	vec2 q = UV * 2.0 - 1.0;
	ALBEDO = color;
	ALPHA = seen * (1.0 - q.x * q.x) * (1.0 - q.y * q.y);
	if (real_sky > 0.5) {
		// A drop shows what is behind it, turned over; and it falls only when it rains.
		ALBEDO = mist_shine(-(INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz) * 1.15;
		ALPHA *= 1.0 - as_day;
	}
}
