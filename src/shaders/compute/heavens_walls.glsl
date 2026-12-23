#[compute]
#version 450
// The lightmap of walls, floors and ceilings at this moment. The open sky was traced for every texel; what sun and moon
// throw about after their first bounce is soft, and is read from the air in front of the wall.

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

layout(set = 0, binding = 0) uniform sampler2DArray layers;     // side0..4, ground
layout(set = 0, binding = 1) uniform sampler2D spots;           // where this texel lies in the building; a = 1 + which of the six ways it faces, 0 = nowhere
layout(set = 0, binding = 2) uniform sampler3D bounce;
layout(set = 0, binding = 3) uniform sampler2D was;             // the old bake: a = through the open front door
layout(set = 0, binding = 4, rgba16f) uniform restrict writeonly image2D walls;
layout(set = 0, binding = 5, std430) restrict readonly buffer Now {
	ivec4 count;
	vec4 part[32];
} now;
layout(push_constant, std430) uniform Size {
	ivec4 cells;
	vec4 origin;        // a: size of a cell
} size;

const vec3 WAYS[6] = vec3[](vec3(1, 0, 0), vec3(-1, 0, 0), vec3(0, 1, 0), vec3(0, -1, 0), vec3(0, 0, 1), vec3(0, 0, -1));

void main() {
	ivec2 at = ivec2(gl_GlobalInvocationID.xy);
	ivec2 wide = imageSize(walls);
	if (at.x >= wide.x || at.y >= wide.y) {
		return;
	}
	vec4 spot = texelFetch(spots, at, 0);
	if (spot.a < 0.5) {
		imageStore(walls, at, vec4(0.0));
		return;
	}
	vec3 light = vec3(0.0);
	for (int i = 0; i < now.count.y; i++) {
		light += texelFetch(layers, ivec3(at, int(now.part[i].a)), 0).rgb * now.part[i].rgb;
	}
	int way = int(spot.a + 0.5) - 1;
	vec3 cells = vec3(size.cells.xyz);
	vec3 p = (spot.xyz + WAYS[way] * 0.13 - size.origin.xyz) / size.origin.a;
	float deep = clamp(p.z, 0.5, cells.z - 0.5) + cells.z * float(way);
	light += textureLod(bounce, vec3(p.xy / cells.xy, deep / (cells.z * 6.0)), 0.0).rgb;
	imageStore(walls, at, vec4(light, textureLod(was, (vec2(at) + 0.5) / vec2(wide), 0.0).a));
}
