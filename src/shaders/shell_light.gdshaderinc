// The lightmap of the building's own walls, floors and ceilings (read with UV2).

#include "res://src/shaders/baked.gdshaderinc"

global uniform sampler2D shell_light : filter_linear, repeat_disable;    // daylight
global uniform sampler2D shell_age : filter_linear, repeat_disable;
global uniform sampler2D shell_lean : filter_linear, repeat_disable;     // rgb: where the light comes from, a: light through the front door

const float DOOR_PEAK = 1.25;        // tools/bake/repack.gd has it too

// UV2 is measured on a square; repack.gd cuts the empty foot off the maps.
vec2 shell_uv(vec2 uv2) {
	vec2 size = vec2(textureSize(shell_light, 0));
	return vec2(uv2.x, uv2.y * size.x / size.y);
}

// `n` is the flat face, `bumped` the same with the scan's relief. The lean map
// says where the light comes from, so relief shows even with the torch off.
vec4 shell_light_at(vec2 uv2, vec3 n, vec3 bumped) {
	vec2 at = shell_uv(uv2);
	vec4 side = textureLod(shell_lean, at, 0.0);
	vec4 baked = vec4(textureLod(shell_light, at, 0.0).rgb, side.a * side.a * DOOR_PEAK);
	vec3 lean = side.rgb * 2.0 - 1.0;
	float relief = (1.0 + dot(lean, bumped) * 1.4) / max(1.0 + dot(lean, n) * 1.4, 0.2);
	return vec4(layers_to_light(baked) * clamp(relief, 0.25, 2.2), light_levels.w);
}
