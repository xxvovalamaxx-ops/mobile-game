shader_type spatial;
// What stands on the storeroom's shelves. One mesh wears two skins, told apart by the
// vertex alpha: 0 is tinplate gone to rust, 1 is paper or cardboard from the atlas.
#include "res://src/shaders/store_steel.gdshaderinc"

uniform sampler2D paper_tex : source_color, repeat_disable, filter_linear_mipmap;
uniform sampler2D paper_normal : hint_normal, repeat_disable, filter_linear_mipmap;
uniform sampler2D paper_arm : hint_default_white, repeat_disable, filter_linear_mipmap;
uniform vec3 paper_tint : source_color = vec3(1.0);

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 bump;
	vec3 face = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
	if (COLOR.a > 0.5) {
		bump = vec3(texture(paper_normal, UV).rg * 2.0 - 1.0, 0.0);
		bump.z = sqrt(max(1.0 - dot(bump.xy, bump.xy), 0.05));
		vec3 col = texture(paper_tex, UV).rgb * paper_tint;
		float up = smoothstep(0.5, 0.95, face.y) * COLOR.b;
		ALBEDO = mix(col, dust_color * 0.8, up * 0.4) * mix(1.0, 0.5, COLOR.g * COLOR.g);
		ROUGHNESS = texture(paper_arm, UV).g;
		METALLIC = 0.0;
	} else {
		old_steel(UV, COLOR, face, ALBEDO, bump, ROUGHNESS, METALLIC);
	}
	NORMAL = normalize(TANGENT * bump.x + BINORMAL * bump.y + NORMAL * bump.z);
	float shut = COLOR.r;
	ALBEDO *= mix(0.35, 1.0, smoothstep(0.1, 0.9, shut));
	AO = shut;
	AO_LIGHT_AFFECT = 0.5;
	SPECULAR = mix(0.42, 0.22, COLOR.a);
	IRRADIANCE = air_light_at(vec3(wpos.x, min(wpos.y, 2.25), wpos.z), (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
