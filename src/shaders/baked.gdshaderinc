// Baked daylight (src/world/baked_light.gd). Two layers: rgb is the daylight
// that is always there, a is what an open front door adds.

#include "res://src/shaders/street_light.gdshaderinc"

global uniform sampler3D air_light : filter_linear, repeat_disable;
global uniform sampler3D torch_air : filter_linear, repeat_disable;
global uniform float torch_air_on;
global uniform vec3 air_origin;
global uniform vec3 air_size;
global uniform vec3 air_cells;
global uniform vec4 light_levels;    // daylight, front door, least light, 1 = there is a bake

const vec3 STREET_LIGHT = vec3(0.93, 1.0, 0.95);

vec3 layers_to_light(vec4 baked) {
	vec3 light = baked.rgb * light_levels.x + STREET_LIGHT * (baked.a * light_levels.y) + vec3(0.8, 1.0, 0.95) * light_levels.z;
	// Under an open roof things get a hundred times the light the room gets. The eye holds that back: nothing
	// changes in the dim, and beyond 0.3 it climbs ever slower, never past 0.8.
	float most = max(light.r, max(light.g, light.b));
	float over = max(most - 0.3, 0.0);
	return light * ((min(most, 0.3) + over / (1.0 + over / 0.5)) / max(most, 1e-4));
}

// What the torch's light does after its first landing (src/world/torch_air.gd), on a surface facing `n`. Nothing without that extra.
vec3 torch_light_at(vec3 wpos, vec3 n) {
	if (torch_air_on < 0.5) {
		return vec3(0.0);
	}
	vec3 p = (wpos + n * 0.13 - air_origin) / air_size;
	if (any(lessThan(p, vec3(0.0))) || any(greaterThan(p, vec3(1.0)))) {
		return vec3(0.0);
	}
	float deep = clamp(p.z * air_cells.z, 0.5, air_cells.z - 0.5);
	float stack = air_cells.z * 6.0;
	vec3 slab = vec3(n.x >= 0.0 ? 0.0 : 1.0, n.y >= 0.0 ? 2.0 : 3.0, n.z >= 0.0 ? 4.0 : 5.0);
	vec3 share = n * n;
	return textureLod(torch_air, vec3(p.xy, (deep + slab.x * air_cells.z) / stack), 0.0).rgb * share.x
			+ textureLod(torch_air, vec3(p.xy, (deep + slab.y * air_cells.z) / stack), 0.0).rgb * share.y
			+ textureLod(torch_air, vec3(p.xy, (deep + slab.z * air_cells.z) / stack), 0.0).rgb * share.z;
}

// Light arriving at a point in the building's air on a surface facing `n`.
// Out in the street that is the open sky. Returns it with a = how much of it is known here
// (0 indoors as long as there is no bake).
vec4 air_light_at(vec3 wpos, vec3 n) {
	vec3 p = (wpos + n * 0.13 - air_origin) / air_size;
	vec3 room = step(vec3(0.0), p) * step(p, vec3(1.0));
	// The outer face of the front door is in the street, though the door is not.
	float inside = room.x * room.y * room.z * light_levels.w * smoothstep(14.35, 14.05, wpos.z + max(n.z, 0.0) * 0.32);
	float outside = smoothstep(14.05, 14.35, wpos.z + max(n.z, 0.0) * 0.32);
	vec3 open = outside > 0.0 ? street_light(n, n, 1.0) : vec3(0.0);
	if (inside <= 0.0) {
		return vec4(open, outside);
	}
	// Six slabs stacked in depth: +x -x +y -y +z -z. Keep clear of the joins.
	float deep = clamp(p.z * air_cells.z, 0.5, air_cells.z - 0.5);
	float stack = air_cells.z * 6.0;
	vec3 slab = vec3(n.x >= 0.0 ? 0.0 : 1.0, n.y >= 0.0 ? 2.0 : 3.0, n.z >= 0.0 ? 4.0 : 5.0);
	vec3 share = n * n;
	vec4 got = textureLod(air_light, vec3(p.xy, (deep + slab.x * air_cells.z) / stack), 0.0) * share.x
			+ textureLod(air_light, vec3(p.xy, (deep + slab.y * air_cells.z) / stack), 0.0) * share.y
			+ textureLod(air_light, vec3(p.xy, (deep + slab.z * air_cells.z) / stack), 0.0) * share.z;
	return vec4((layers_to_light(got) * inside + open * outside) / (inside + outside) + torch_light_at(wpos, n), min(inside + outside, 1.0));
}

// The fallen wing beyond the corridor's far doorway (hero_ceiling.gd). No bake knows it: what light there
// is comes in from the corridor and is gone within a step or two. By night there is none.
vec4 buried_light_at(vec3 wpos, vec3 n) {
	return vec4(air_light_at(vec3(min(wpos.x, 15.6), wpos.yz), n).rgb * 0.25 * exp(-max(wpos.x - 15.9, 0.0) * 2.2), 1.0);
}
