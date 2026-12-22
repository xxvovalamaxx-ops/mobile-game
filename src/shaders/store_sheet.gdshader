shader_type spatial;
// Ceiling board, wallpaper, veneer: one atlas (store_sheet_*), dirt and shade from the mesh.
#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D albedo_tex : source_color, repeat_disable, filter_linear_mipmap_anisotropic;     // the ceiling is always seen at a slant
uniform sampler2D normal_tex : hint_normal, repeat_disable, filter_linear_mipmap;
uniform sampler2D arm_tex : hint_default_white, repeat_disable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(1.0);
uniform vec3 core : source_color = vec3(0.5, 0.45, 0.36);      // what it is made of inside, seen along a break
uniform float core_from = 0.7;
uniform float relief = 1.0;
uniform bool lengths = false;           // wallpaper: UV is in metres, and its square metre of the atlas is folded out over the wall
uniform sampler2D soil_tex : repeat_enable, filter_linear_mipmap;
uniform float soil = 0.0;               // mud and water that got to it on the floor
uniform vec3 dust_color : source_color = vec3(0.47, 0.43, 0.37);

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 at = UV;
	vec2 gx = dFdx(UV);
	vec2 gy = dFdy(UV);
	if (lengths) {
		at = vec2(0.0005, 0.5005) + fract(UV) * 0.499;
		gx *= 0.499;
		gy *= 0.499;
	}
	vec3 col = textureGrad(albedo_tex, at, gx, gy).rgb * tint;
	vec2 rg = (textureGrad(normal_tex, at, gx, gy).rg * 2.0 - 1.0) * relief;
	if (lengths) {
		// Damp and soot that know nothing of the pattern's metre; darker up under the ceiling.
		float damp = texture(soil_tex, UV * 0.33 + 0.2).r * 0.8 + texture(soil_tex, UV * vec2(1.9, 1.1)).r * 0.2;
		col *= mix(1.0, 0.5, smoothstep(0.42, 0.62, damp)) * mix(1.0, 0.6, smoothstep(1.3, 2.5, UV.y));
	}
	float lum = dot(col, vec3(0.33));
	float broken = smoothstep(core_from - 0.12, core_from + 0.12, COLOR.g + (lum - 0.2) * 0.8);
	col = mix(col, core * (0.5 + lum * 1.6), broken);
	float up = smoothstep(0.5, 0.95, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y) * COLOR.b;
	col = mix(col, dust_color * (0.6 + lum), up * smoothstep(0.35, 0.05, abs(rg.x) + lum * 0.4) * 0.5);
	if (soil > 0.0) {
		float mud = texture(soil_tex, wpos.xz * 0.83).r * 0.55 + texture(soil_tex, wpos.zx * 3.7 + 0.3).r * 0.45;
		col *= mix(vec3(1.0), vec3(0.3, 0.26, 0.2), smoothstep(0.34, 0.72, mud) * soil);
	}
	ALBEDO = col * mix(0.32, 1.0, smoothstep(0.08, 0.85, COLOR.r));
	NORMAL = normalize(TANGENT * rg.x + BINORMAL * rg.y + NORMAL);
	ROUGHNESS = mix(textureGrad(arm_tex, at, gx, gy).g, 0.95, max(up * 0.7, broken));
	SPECULAR = 0.35;
	AO = COLOR.r;
	AO_LIGHT_AFFECT = 0.5;
	// Under the ceiling, take the light of this room: a hand above it the grid already has the bedroom's.
	IRRADIANCE = air_light_at(vec3(wpos.x, min(wpos.y, 2.25), wpos.z), (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
