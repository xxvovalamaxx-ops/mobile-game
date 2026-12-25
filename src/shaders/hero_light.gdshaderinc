// Daylight for hero geometry (src/world/hero.gd). Where the mesh stands in for a
// flat face it reads that face's patch of the lightmap; until it has been baked,
// and for anything that merely stands in the room, it reads the light in the air.

#include "res://src/shaders/shell_light.gdshaderinc"

instance uniform float lightmapped = 0.0;

// `n` is the surface as modelled, `bumped` the same with the normal map, both in world space.
vec4 hero_light(vec2 uv2, vec3 wpos, vec3 n, vec3 bumped) {
	return lightmapped > 0.5 ? shell_light_at(uv2, n, bumped) + vec4(torch_light_at(wpos, bumped), 0.0) : air_light_at(wpos, bumped);
}

// What the years did here: x water, y plaster lost, z growth, w dust. Zero until baked.
vec4 hero_age(vec2 uv2) {
	return lightmapped > 0.5 ? textureLod(shell_age, uv2, 0.0) : vec4(0.0);
}
