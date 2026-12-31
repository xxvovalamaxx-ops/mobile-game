shader_type spatial;
render_mode cull_disabled, world_vertex_coords;
// One quad per leaf, drawn through a MultiMesh, cut from scans of real leaves.
// Instance colour is the tint. Custom data: x = atlas cell (negative = a bare
// stem), y = how far it swings, z = phase shared by everything on one creeper,
// w = for a stem, how far its upper end swings.
// No BACKLIGHT here: in the mobile renderer it turns leaves black under spotlights.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D atlas : source_color, filter_linear_mipmap, repeat_disable;
uniform float roughness = 0.6;
uniform float wind = 0.05;

varying vec3 tint;
varying float cell;
varying vec2 leaf_uv;
varying vec4 daylight;

void vertex() {
	tint = COLOR.rgb;
	cell = INSTANCE_CUSTOM.x;
	leaf_uv = UV;
	float tip = 1.0 - UV.y;
	float weight = INSTANCE_CUSTOM.y;
	float ph = INSTANCE_CUSTOM.z;
	float gust = 0.55 + 0.45 * sin(TIME * 0.21 + ph * 0.3);
	float hang = cell < 0.0 ? mix(INSTANCE_CUSTOM.w, weight, tip) : weight;
	vec2 swing = vec2(sin(TIME * 0.9 + ph), cos(TIME * 0.71 + ph * 1.7)) * hang * gust;
	vec2 flutter = vec2(sin(TIME * 4.3 + ph * 7.0 + VERTEX.y * 9.0), cos(TIME * 3.7 + ph * 5.0 + VERTEX.x * 9.0)) * tip * min(weight * 4.0, 1.0) * 0.12;
	if (cell < 0.0) {
		flutter = vec2(0.0);
	}
	VERTEX.xz += (swing + flutter) * wind;
	// A leaf is thin: take the light on both its faces.
	vec3 wn = normalize(NORMAL);
	daylight = mix(air_light_at(VERTEX, wn), air_light_at(VERTEX, -wn), 0.4);
	if (cell >= 0.0) {
		UV = (vec2(mod(cell, 4.0), floor(cell / 4.0)) + UV) * vec2(0.25, 0.5);
	}
}

void fragment() {
	if (cell < 0.0) {
		ALBEDO = tint;
	} else {
		vec4 tex = texture(atlas, UV);
		if (tex.a < 0.5) {
			discard;
		}
		// Keep the scan's veins and blemishes; take the hue mostly from the tint.
		float lum = dot(tex.rgb, vec3(0.3, 0.59, 0.11));
		vec3 chroma = tex.rgb / max(lum, 0.04);
		vec3 col = mix(tint, tint * chroma, 0.5) * (0.3 + 1.9 * lum);
		// A leaf is darker at the stalk and where it curls away.
		float across = abs(leaf_uv.x - 0.5) * 2.0;
		col *= mix(0.55, 1.0, smoothstep(0.95, 0.35, leaf_uv.y)) * (1.0 - 0.3 * across * across);
		ALBEDO = col;
		NORMAL = normalize(NORMAL + TANGENT * (leaf_uv.x - 0.5) * 0.9);
	}
	ROUGHNESS = roughness;
	SPECULAR = 0.3;
	IRRADIANCE = daylight;
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
}
