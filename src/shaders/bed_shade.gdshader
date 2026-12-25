shader_type spatial;
render_mode unshaded, depth_draw_never, shadows_disabled;
// The dark there is under and behind furniture. Either a picture of the whole room
// (tools/models/bed_shade.py) or, for something that can be moved, a soft patch of its own.

uniform sampler2D shade_tex : hint_default_white, repeat_disable, filter_linear_mipmap;
uniform bool patch_only = true;

void fragment() {
	float open;
	if (patch_only) {
		vec2 q = abs(UV * 2.0 - 1.0);
		open = 1.0 - pow(clamp(1.0 - length(max(q - 0.45, 0.0)) / 0.55, 0.0, 1.0), 1.6);
	} else {
		open = smoothstep(0.02, 0.92, texture(shade_tex, UV).r);
	}
	ALBEDO = vec3(0.0);
	ALPHA = 0.80 * (1.0 - open);
}
