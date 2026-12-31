shader_type spatial;
// The storeroom's shelving, cabinet and ceiling bars: see store_steel.gdshaderinc.
#include "res://src/shaders/store_steel.gdshaderinc"

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 bump;
	vec3 face = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
	old_steel(UV, COLOR, face, ALBEDO, bump, ROUGHNESS, METALLIC);
	NORMAL = normalize(TANGENT * bump.x + BINORMAL * bump.y + NORMAL * bump.z);
	float shut = COLOR.r;
	ALBEDO *= mix(0.42, 1.0, smoothstep(0.1, 0.85, shut));      // dirt keeps to the corners
	AO = shut;
	AO_LIGHT_AFFECT = 0.45;
	SPECULAR = 0.42;
	IRRADIANCE = air_light_at(vec3(wpos.x, min(wpos.y, 2.25), wpos.z), (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
