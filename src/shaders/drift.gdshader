shader_type spatial;
render_mode cull_disabled;
// What lies along the foot of the walls (tools/models/drifts.py), one mesh to a room: dirt in
// the joint, dead leaves, flakes of paint, grit. UV says which: a leaf 0..1 (its place in the
// atlas), dirt 2 + how far out from the wall it lies, anything solid 4.
// Vertex colour: rgb half its colour (a leaf: half its tone), a how much light gets down to it.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D leaf_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;

varying vec4 daylight;
varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 n = normalize(mat3(MODEL_MATRIX) * NORMAL);
	daylight = mix(air_light_at(wpos, n), air_light_at(wpos, -n), UV.x < 1.5 ? 0.35 : 0.0);
}

void fragment() {
	vec4 vcol = clamp(COLOR, 0.0, 1.0);
	vec3 col = vcol.rgb * 2.0;
	float rough = 0.9;
	float shade = vcol.a;
	if (UV.x < 1.5) {
		vec4 leaf = texture(leaf_tex, UV);
		if (leaf.a < 0.42) {
			discard;
		}
		float lum = dot(leaf.rgb, vec3(0.3, 0.59, 0.11));
		col *= FRONT_FACING ? leaf.rgb : mix(leaf.rgb, vec3(lum) * vec3(1.25, 1.0, 0.70), 0.22);
		rough = 0.68;
	} else {
		// Close by every grain is seen; further off they run together.
		float near = clamp(1.4 - length(fwidth(wpos)) / 0.004, 0.0, 1.0);
		float broad = texture(noise_tex, wpos.xz * 1.9).r - 0.5;
		float lump = texture(noise_tex, wpos.xz * 11.0 + 0.37).r - 0.5;
		float grain = mix(0.0, texture(noise_tex, wpos.xz * 43.0 + 0.11).r - 0.5, near);
		if (UV.x < 3.5) {
			// It has no edge: it breaks up into crumbs, and those lie further and further apart.
			float out_ = UV.x - 2.0;
			if (1.02 - out_ + broad * 0.9 + lump * 1.5 + grain * 1.9 < 0.52) {
				discard;
			}
			col *= 0.85 + 1.1 * lump + 1.7 * grain;
			NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4(lump * 1.6 + grain * 2.0, 0.0, (broad - lump) * 1.2 - grain * 2.0, 0.0)).xyz);
			rough = 0.95;
		} else {
			col *= 0.95 + 0.8 * lump + 0.8 * grain;
		}
	}
	ALBEDO = max(col, vec3(0.0)) * mix(0.45, 1.0, shade);
	AO = shade;
	AO_LIGHT_AFFECT = 0.5;
	ROUGHNESS = rough;
	SPECULAR = 0.3;
	IRRADIANCE = daylight;
}
