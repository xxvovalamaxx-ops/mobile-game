shader_type canvas_item;
render_mode blend_mul;
// The camera: darkened corners and a little moving grain over everything.

uniform float vignette = 0.5;
uniform float grain = 0.06;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

void fragment() {
	vec2 c = UV - vec2(0.5);
	float v = 1.0 - smoothstep(0.35, 0.95, length(c * vec2(1.0, 0.82)) * 1.35) * vignette;
	float g = hash(floor(FRAGCOORD.xy * 0.75) + floor(TIME * 24.0) * 17.0);
	COLOR = vec4(vec3(v * (1.0 - grain * g)), 1.0);
}
