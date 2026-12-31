// Dominant-axis planar mapping for boxy geometry: one fetch per map, no UVs.
// `t` follows +U and `b` follows the top of the image, as normal maps expect.
void planar_frame(vec3 n, vec3 p, out vec2 uv, out vec3 t, out vec3 b) {
	vec3 an = abs(n);
	if (an.y >= an.x && an.y >= an.z) {
		uv = p.xz;
		t = vec3(1.0, 0.0, 0.0);
		b = vec3(0.0, 0.0, -1.0);
	} else if (an.x >= an.z) {
		uv = vec2(p.z, -p.y);
		t = vec3(0.0, 0.0, 1.0);
		b = vec3(0.0, 1.0, 0.0);
	} else {
		uv = vec2(p.x, -p.y);
		t = vec3(1.0, 0.0, 0.0);
		b = vec3(0.0, 1.0, 0.0);
	}
}

// Normal maps are stored as two channels; rebuild the third.
vec3 normal_from_rg(vec2 rg, float strength) {
	vec2 xy = (rg * 2.0 - 1.0) * strength;
	return vec3(xy, sqrt(max(1.0 - dot(xy, xy), 0.04)));
}
