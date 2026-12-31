shader_type spatial;
render_mode cull_disabled;
// Paper out of one sheet of prints (tools/models/exam_paper.py): charts, the ledger, cards, labels.
// Vertex colour: r how open the spot is, g how stained, b dust.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D sheet_tex : source_color, repeat_disable, filter_linear_mipmap_anisotropic;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 face = NORMAL;      // the engine has already turned it on a back face
	vec3 up_n = (INV_VIEW_MATRIX * vec4(face, 0.0)).xyz;
	vec2 q = wpos.xy + wpos.zz * vec2(0.7, 0.9);
	float n1 = texture(noise_tex, q * 2.3).r;
	float n3 = texture(noise_tex, q * 31.0).r;
	vec3 col = texture(sheet_tex, UV).rgb * vec3(0.55, 0.53, 0.49);
	col = mix(vec3(0.24, 0.205, 0.145) * (0.8 + 0.4 * n3), col, FRONT_FACING ? 1.0 : 0.0);
	col *= mix(1.0, 0.6, COLOR.g * smoothstep(0.4, 0.7, n1));
	float dust = smoothstep(0.5, 0.98, up_n.y) * COLOR.b * smoothstep(0.35, 0.7, n1 * 0.6 + n3 * 0.4);
	col = mix(col, vec3(0.2, 0.18, 0.14), dust * 0.6);
	float shut = COLOR.r;
	col *= mix(0.4, 1.0, smoothstep(0.05, 0.7, shut));
	vec3 n = normalize(face + (INV_VIEW_MATRIX * vec4(vec3(n3 - 0.5, n1 - 0.5, 0.0), 0.0)).xyz * 0.12);
	NORMAL = n;
	ALBEDO = col;
	ROUGHNESS = 0.94;
	SPECULAR = 0.2;
	AO = shut;
	AO_LIGHT_AFFECT = 0.4;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz);
}
