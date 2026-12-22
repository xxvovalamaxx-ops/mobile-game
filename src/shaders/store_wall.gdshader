shader_type spatial;
// The storeroom's walls (tools/models/store_room.py): old oil paint, sage gone grey, over
// plaster. Green in the mesh's colour is how much paint is gone, blue how damp it is there.
// Stands in for the flat walls, so it takes their patch of the light bake when there is one.
#include "res://src/shaders/hero_light.gdshaderinc"

uniform sampler2D plaster_tex : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D plaster_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D moss_tex : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D order_tex : hint_default_white, repeat_enable, filter_linear_mipmap;   // store_steel_data: which bit lets go first
uniform vec3 paint : source_color = vec3(0.455, 0.46, 0.425);
uniform vec3 dado : source_color = vec3(0.33, 0.34, 0.305);
uniform float dado_height = 1.22;
uniform vec3 stain : source_color = vec3(0.24, 0.19, 0.13);

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uv = UV / 1.35;
	vec3 order = texture(order_tex, uv).rgb;
	vec3 broad = texture(order_tex, UV / vec2(1.9, 7.0) + vec2(0.31, 0.12)).rgb;      // stretched tall: what water did on its way down
	vec3 raw = texture(plaster_tex, UV / 1.1).rgb;
	vec2 rough_n = texture(plaster_normal, UV / 1.1).rg * 2.0 - 1.0;
	float gone = clamp(COLOR.g, 0.0, 1.0) * 1.1 - 0.05;
	// Paint comes away in continents with a coast of their own, not in speckles.
	float far = texture(order_tex, UV / 4.6 + vec2(0.17, 0.63)).r;
	float field = far * 0.6 + order.r * 0.27 + broad.r * 0.13;
	gone = (gone - 0.5) * 0.72 + 0.5;
	float hold = smoothstep(gone - 0.004, gone + 0.006, field);
	float e = 1.5 / 1024.0;
	vec2 slope = vec2(texture(order_tex, uv + vec2(e, 0.0)).r, texture(order_tex, uv + vec2(0.0, e)).r) - order.r;
	float lip = smoothstep(gone - 0.02, gone, field) * (1.0 - smoothstep(gone + 0.004, gone + 0.025, field));
	float line = smoothstep(dado_height - 0.004, dado_height + 0.004, UV.y + (order.b - 0.5) * 0.01);
	vec3 skin = mix(dado, paint, line) * (0.62 + 0.62 * order.b);
	// A second coat under the first shows where only the top one went.
	float under = smoothstep(gone + 0.05, gone + 0.042, field);
	skin = mix(skin, vec3(0.2, 0.195, 0.165) * (0.6 + 0.6 * order.b), under * 0.6);
	vec3 col = mix(raw * vec3(0.8, 0.79, 0.76) * (0.75 + 0.45 * order.b), skin, hold);
	// Water runs, dirt, and growth where it stays wet.
	float run = smoothstep(0.52, 0.95, broad.r) * 0.7 + smoothstep(0.6, 0.2, broad.b) * 0.35;
	col = mix(col, col * stain * 2.2, clamp(run * (0.45 + COLOR.b * 0.7), 0.0, 0.85));
	float wet = COLOR.b;
	float green = smoothstep(0.42, 0.85, wet + (order.b - 0.5) * 0.7 + (0.5 - hold) * 0.12);
	vec3 moss = texture(moss_tex, UV / 0.7).rgb;
	col = mix(col, moss * vec3(0.42, 0.42, 0.32), green * 0.7);
	col *= mix(0.4, 1.0, smoothstep(0.1, 0.8, COLOR.r));
	ALBEDO = col;
	vec3 n = vec3(mix(rough_n * 1.1, rough_n * 0.3, hold) + vec2(-slope.x, slope.y) * lip * 14.0, 1.0);
	vec3 flat_n = NORMAL;
	NORMAL = normalize(TANGENT * n.x + BINORMAL * n.y + NORMAL * n.z);
	ROUGHNESS = mix(0.93, 0.6 + 0.25 * order.g - 0.2 * run, hold * (1.0 - green));
	SPECULAR = 0.35;
	AO = COLOR.r;
	AO_LIGHT_AFFECT = 0.4;
	IRRADIANCE = hero_light(UV2, wpos, (INV_VIEW_MATRIX * vec4(flat_n, 0.0)).xyz, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
