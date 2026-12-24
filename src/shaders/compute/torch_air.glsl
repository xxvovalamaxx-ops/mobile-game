#[compute]
#version 450
// The torch's light on its way through the building's air (src/world/torch_air.gd). Three jobs in one file, chosen by `job.x`:
//   0  from every lit spot straight to every cell, as far as nothing stands between (one bounce, worked out exactly)
//   1  what the surfaces give back of that, from cell to cell: two bounces and more (one step a time, several in a frame)
//   2  both together, as every surface reads it (torch_light_at in baked.gdshaderinc)
// A cell keeps six values: slab d of `spots` and `whole` is the light that arrives on a surface looking along way d,
// slab d of `was` and `next` is the light that leaves the cell along way d. Ways: +x -x +y -y +z -z.

layout(local_size_x = 5, local_size_y = 13, local_size_z = 2) in;

layout(set = 0, binding = 0) uniform sampler3D air;                       // how much gets through along x, y, z; a: the air is open
layout(set = 0, binding = 1) uniform sampler3D tints;                     // the colour of what light meets, six ways stacked along z
layout(set = 0, binding = 2, rgba16f) uniform restrict image3D spots;
layout(set = 0, binding = 3, rgba16f) uniform restrict readonly image3D was;
layout(set = 0, binding = 4, rgba16f) uniform restrict writeonly image3D next;
layout(set = 0, binding = 5, rgba16f) uniform restrict writeonly image3D whole;
layout(set = 0, binding = 6, std430) restrict readonly buffer Lit {
	ivec4 count;
	vec4 lit[96];       // three for each spot: where and how wide (square metres / pi), which way it looks, what it gives back
} lit;
layout(push_constant, std430) uniform Now {
	ivec4 cells;        // w: the job
	vec4 origin;        // w: the size of a cell
	vec4 how;           // x: share of the new light taken this time, y: what is too little to follow, z: how straight light goes on
} now;

const ivec3 WAY[6] = ivec3[](ivec3(1, 0, 0), ivec3(-1, 0, 0), ivec3(0, 1, 0), ivec3(0, -1, 0), ivec3(0, 0, 1), ivec3(0, 0, -1));

ivec3 slab(ivec3 c, int d) {
	return ivec3(c.xy, c.z + now.cells.z * d);
}

bool in_grid(ivec3 c) {
	return all(greaterThanEqual(c, ivec3(0))) && all(lessThan(c, now.cells.xyz));
}

// How much of the light gets from a to b, both in cells.
float clear(vec3 a, vec3 b) {
	vec3 way = b - a;
	float far = length(way);
	vec3 share = abs(way) / max(far, 1e-4);
	share /= share.x + share.y + share.z;
	int steps = int(ceil(far * 1.25));
	float left = 1.0;
	ivec3 last = ivec3(floor(a));
	for (int i = 1; i <= steps; i++) {
		ivec3 c = ivec3(floor(a + way * (float(i) / float(steps))));
		if (c == last) {
			continue;
		}
		last = c;
		vec4 got = texelFetch(air, c, 0);
		left *= got.a < 0.5 ? 0.0 : dot(got.rgb, share);
		if (left < 0.03) {
			return 0.0;
		}
	}
	return left;
}

void straight(ivec3 c) {
	vec3 light[6] = vec3[](vec3(0.0), vec3(0.0), vec3(0.0), vec3(0.0), vec3(0.0), vec3(0.0));
	vec3 here = vec3(c) + 0.5;
	for (int i = 0; i < lit.count.x; i++) {
		vec4 place = lit.lit[i * 3];
		vec3 looks = lit.lit[i * 3 + 1].xyz;
		vec3 gives = lit.lit[i * 3 + 2].rgb;
		vec3 spot = (place.xyz - now.origin.xyz) / now.origin.w;
		vec3 to = (spot - here) * now.origin.w;
		float far = dot(to, to);
		float back = -dot(looks, to);
		if (back <= 0.0 || max(gives.r, max(gives.g, gives.b)) < now.how.y * (far + place.w)) {
			continue;
		}
		float dist = sqrt(far);
		vec3 dir = to / max(dist, 1e-3);
		// Light is taken in where the air is open: a step off the surface it comes from.
		vec3 got = gives * (back / max(dist, 1e-3)) / (far + place.w) * clear(here, spot + looks * 0.75);
		for (int d = 0; d < 6; d++) {
			light[d] += got * max(dot(vec3(WAY[d]), dir), 0.0);
		}
	}
	for (int d = 0; d < 6; d++) {
		vec3 old = imageLoad(spots, slab(c, d)).rgb;
		imageStore(spots, slab(c, d), vec4(mix(old, light[d], now.how.x), 1.0));
	}
}

void onward(ivec3 c, vec4 here) {
	vec3 comes[6];
	vec3 up[6];         // what the surface that way gives back
	for (int d = 0; d < 6; d++) {
		ivec3 from = c - WAY[d];
		comes[d] = in_grid(from) && texelFetch(air, from, 0).a > 0.5 ? imageLoad(was, slab(from, d)).rgb : vec3(0.0);
	}
	vec3 all_in = vec3(0.0);
	for (int d = 0; d < 6; d++) {
		ivec3 to = c + WAY[d];
		vec4 there = in_grid(to) ? texelFetch(air, to, 0) : vec4(1.0);
		float wall = there.a < 0.5 ? 1.0 : 1.0 - here[d / 2];       // furniture in the cell throws some of it back too
		vec3 lands = imageLoad(was, slab(c, d)).rgb + imageLoad(spots, slab(c, d ^ 1)).rgb;
		up[d] = lands * wall * texelFetch(tints, slab(c, d), 0).rgb;
		all_in += up[d];
	}
	for (int d = 0; d < 6; d++) {
		vec3 side = vec3(0.0);
		for (int m = 0; m < 6; m++) {
			if (m / 2 != d / 2) {
				side += comes[m] * here[m / 2];
			}
		}
		vec3 out_ = now.how.z * comes[d] * here[d / 2] + (1.0 - now.how.z) * 0.25 * side + 0.2 * (all_in - up[d]);
		imageStore(next, slab(c, d), vec4(out_, 1.0));
	}
}

vec3 both(ivec3 c, int d) {
	return imageLoad(spots, slab(c, d)).rgb + imageLoad(was, slab(c, d ^ 1)).rgb;
}

void main() {
	ivec3 c = ivec3(gl_GlobalInvocationID);
	if (!in_grid(c)) {
		return;
	}
	vec4 here = texelFetch(air, c, 0);
	int job = now.cells.w;
	if (job == 2) {
		// A cell inside a wall takes the light of the air its side of the wall looks into, so nothing shines through.
		for (int d = 0; d < 6; d++) {
			vec3 got = vec3(0.0);
			if (here.a > 0.5) {
				got = both(c, d);
			} else {
				ivec3 front = c + WAY[d];
				if (in_grid(front) && texelFetch(air, front, 0).a > 0.5) {
					got = both(front, d);
				} else {
					float n = 0.0;
					for (int e = 0; e < 6; e++) {
						ivec3 to = c + WAY[e];
						if (e != (d ^ 1) && in_grid(to) && texelFetch(air, to, 0).a > 0.5) {
							got += both(to, d);
							n += 1.0;
						}
					}
					got /= max(n, 1.0);
				}
			}
			imageStore(whole, slab(c, d), vec4(got, 1.0));
		}
		return;
	}
	if (here.a < 0.5) {
		return;
	}
	if (job == 0) {
		straight(c);
	} else {
		onward(c, here);
	}
}
