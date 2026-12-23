shader_type canvas_item;
render_mode unshaded;
// The camera, over everything but the interface: a little softness and colour
// split towards the corners, cool shadows under warm light, dark corners, and
// grain that lives in the shadows the way film's does.

uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_linear;
uniform float vignette = 0.55;
uniform float grain = 0.05;
uniform float split = 0.0009;
uniform vec3 balance = vec3(1.0, 0.985, 1.03);   // measured against all 15 of the owner's pictures
uniform vec3 air = vec3(0.0115, 0.0125, 0.0120);     // the floor of a small sensor at night: its noise, not mist. Measured on the owner's night pictures
uniform vec3 shadow_tint = vec3(0.985, 1.0, 1.01);
uniform vec3 light_tint = vec3(1.01, 1.0, 0.985);

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

void fragment() {
	vec2 c = UV - vec2(0.5);
	float far = dot(c, c);
	vec2 off = c * far * split * 8.0;
	vec3 col;
	col.g = texture(screen, SCREEN_UV).g;
	col.r = texture(screen, SCREEN_UV + off).r;
	col.b = texture(screen, SCREEN_UV - off).b;
	col = col * balance * (1.0 - air) + air;
	float lum = dot(col, vec3(0.3, 0.59, 0.11));
	col *= mix(shadow_tint, light_tint, smoothstep(0.05, 0.6, lum));
	col *= 1.0 - smoothstep(0.3, 0.95, length(c * vec2(1.0, 0.82)) * 1.35) * vignette;
	float g = hash(floor(FRAGCOORD.xy * 0.8) + floor(TIME * 24.0) * 17.0) - 0.5;
	col += g * grain * (1.0 - smoothstep(0.0, 0.7, lum)) * (0.35 + lum * 2.0);
	COLOR = vec4(col, 1.0);
}
