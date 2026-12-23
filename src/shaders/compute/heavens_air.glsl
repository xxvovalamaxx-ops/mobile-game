#[compute]
#version 450
// The light in the building's air at this moment: every traced part of the sky, times how bright that part is now.
// Out: `whole`, what everything that moves or stands in a room reads (air_light), and `bounce`, only what sun and moon
// give after their first bounce, for the walls (heavens_walls.glsl).

layout(local_size_x = 5, local_size_y = 13, local_size_z = 6) in;

layout(set = 0, binding = 0) uniform sampler2DArray layers;     // x, then y + cells.y * (z + cells.z * way); one picture per part of the sky
layout(set = 0, binding = 1) uniform sampler3D was;             // the old bake: a = through the open front door
layout(set = 0, binding = 2, rgba16f) uniform restrict writeonly image3D whole;
layout(set = 0, binding = 3, rgba16f) uniform restrict writeonly image3D bounce;
layout(set = 0, binding = 4, std430) restrict readonly buffer Now {
	ivec4 count;        // x: how many below, y: how many of them come from the open sky (they stand first)
	vec4 part[32];      // rgb: brightness now, a: which picture
} now;
layout(push_constant, std430) uniform Size { ivec4 cells; } size;

void main() {
	ivec3 at = ivec3(gl_GlobalInvocationID);
	ivec3 cells = size.cells.xyz;
	if (at.x >= cells.x || at.y >= cells.y || at.z >= cells.z * 6) {
		return;
	}
	ivec2 where = ivec2(at.x, at.y + cells.y * at.z);
	vec3 sky = vec3(0.0);
	vec3 beam = vec3(0.0);
	for (int i = 0; i < now.count.x; i++) {
		vec4 kept = texelFetch(layers, ivec3(where, int(now.part[i].a)), 0) * 255.0;      // heavens_pack.py, rgbe()
		vec3 got = kept.rgb * exp2(kept.a - 136.0) * now.part[i].rgb;
		if (i < now.count.y) {
			sky += got;
		} else {
			beam += got;
		}
	}
	imageStore(whole, at, vec4(sky + beam, texelFetch(was, at, 0).a));
	imageStore(bounce, at, vec4(beam, 1.0));
}
