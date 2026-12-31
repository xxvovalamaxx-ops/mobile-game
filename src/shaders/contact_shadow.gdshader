shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// What baked light cannot do for a thing that moves: the dark it stands in.
// One soft pool under the body and a tighter one under each foot.

uniform vec2 foot_l = vec2(0.0);       // metres from the middle of the quad
uniform vec2 foot_r = vec2(0.0);
uniform vec2 press = vec2(1.0);        // 1 = that foot is on the ground
uniform vec3 body = vec3(0.0, 0.0, 0.42);  // middle, and radius
uniform float strength = 0.6;
uniform float width = 1.8;

float pool(vec2 d, float r) {
	float k = clamp(1.0 - dot(d, d) / (r * r), 0.0, 1.0);
	return k * k;
}

void fragment() {
	vec2 p = (UV - 0.5) * width;
	float a = pool(p - body.xy, body.z) * 0.55;
	a = max(a, pool(p - foot_l, 0.21) * press.x * 0.9);
	a = max(a, pool(p - foot_r, 0.21) * press.y * 0.9);
	ALBEDO = vec3(0.0);
	ALPHA = a * strength;
}
