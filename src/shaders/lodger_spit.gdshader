shader_type spatial;
render_mode cull_back, shadows_disabled;
// Threads of slime: each a thin tube between two points that move; w of `from` is how thick, w of `to` how far it sags,
// or, below nought, the size of the drop that hangs at its end.
uniform vec4 from[8];
uniform vec4 to[8];
void vertex() {
	int i = int(UV.x + 0.5); float s = UV.y; vec4 a = from[i]; vec4 b = to[i];
	vec3 at = mix(a.xyz, b.xyz, s); float r = a.w * (0.35 + 1.9 * exp(-s * 16.0));
	if (b.w >= 0.0) { at.y -= b.w * 4.0 * s * (1.0 - s); r = a.w * (0.35 + 1.9 * (exp(-s * 16.0) + exp(-(1.0 - s) * 16.0)) + 0.8 * exp(-pow((s - 0.55) * 11.0, 2.0))); }
	else { float d = -b.w; float l = max(distance(a.xyz, b.xyz), 0.001); float x = (1.0 - s) * l; r = max(r, sqrt(max(d * d - (x - d) * (x - d), 0.0))); r *= step(s, 0.999); }
	vec3 y = normalize(b.xyz - a.xyz + vec3(0.0, -1e-5, 0.0)); vec3 x = normalize(cross(y, vec3(0.31, 0.1, 0.94))); vec3 z = cross(x, y);
	vec3 n = x * NORMAL.x + z * NORMAL.z; VERTEX = at + n * r; NORMAL = n;
}
void fragment() { ALBEDO = vec3(0.16, 0.12, 0.075); ROUGHNESS = 0.06; SPECULAR = 0.75; BACKLIGHT = vec3(0.22, 0.16, 0.10); }
