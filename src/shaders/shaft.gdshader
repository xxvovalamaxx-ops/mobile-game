shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled;
// Faint light shaft under the broken skylight.

uniform vec3 color : source_color = vec3(0.55, 0.7, 0.72);
uniform float strength = 0.1;

void fragment() {
	float side = sin(clamp(UV.x, 0.0, 1.0) * 3.14159);
	float fall = mix(1.0, 0.35, UV.y);
	ALBEDO = color;
	ALPHA = strength * side * side * fall;
}
