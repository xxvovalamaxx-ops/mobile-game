shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back;
// Broken glass: nearly clear face on, coloured where you look along it, and
// bright on the broken edge (vertex colour red), which is all you see of a
// shard on a dark floor.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
const float SHINE = 1.6;
#include "res://src/shaders/item_light.gdshaderinc"

uniform vec3 color : source_color = vec3(0.2, 0.32, 0.2);

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec4 vcol = clamp(COLOR, 0.0, 1.0);      // on a sliver seen edge-on the card overshoots: white dashes
	float edge = vcol.r;
	float graze = pow(1.0 - clamp(abs(dot(NORMAL, VIEW)), 0.0, 1.0), 3.0);
	// A thousand years of dust came down with it.
	float film = texture(noise_tex, wpos.xz * 2.7).r;
	ALBEDO = mix(color * (0.16 + film * 0.30), color * 0.85 + 0.012, max(edge, graze * 0.6));
	ALPHA = clamp(mix(0.30 + film * 0.22 + graze * 0.45, 0.92, edge), 0.0, 1.0);
	ROUGHNESS = 0.13 + film * 0.14;
	METALLIC = 0.0;
	SPECULAR = 0.8;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
