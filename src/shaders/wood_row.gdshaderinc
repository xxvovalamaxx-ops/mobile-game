// A row of the wood's own pictures (tools/models/front_trees.py, forest.png) worked out in a pixel: what stands
// outside a window or round a hole in the roof, without a mesh behind it.
// `p`: metres along the row and metres above the ground. `fine`: metres to a pixel. `around`: so many places and it
// begins again, for a ring; 0 for a straight row. Gives back how much is covered, and how bright the picture is there.
vec2 wood_row(sampler2D pictures, vec2 p, float fine, float gap, float tall, float own, float around) {
	float along = p.x / gap + own;
	float level = clamp(log2(max(fine, 1e-5) * float(textureSize(pictures, 0).y) / tall) - 0.8, 0.0, 6.0);
	vec2 got = vec2(0.0);
	for (int k = 0; k < 3; k++) {
		float place = floor(along) + float(k) - 1.0;
		float name = around > 0.0 ? mod(place, around) : place;
		vec3 h = fract(sin(vec3(name, name + 41.7, name + 97.3) * 12.9898 + own * 7.1) * 43758.5453);
		float high = tall * (0.8 + 0.4 * h.y);
		float v = 1.0 - p.y / high;
		float u = (along - place - 0.2 - 0.6 * h.x) * gap / (high * 0.5) * (h.z < 0.5 ? 1.0 : -1.0) + 0.5;
		u += sin(TIME * 0.6 + h.x * 9.0) * 0.004 * (1.0 - v);
		if (u > 0.01 && u < 0.99 && v > 0.0 && v < 1.0) {
			vec4 t = textureLod(pictures, vec2((floor(h.y * 2.99) + u) * 0.25, v), level);
			got = mix(got, vec2(1.0, t.r), smoothstep(0.12, 0.42, t.a));
		}
	}
	return got;
}
