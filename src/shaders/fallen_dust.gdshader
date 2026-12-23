shader_type spatial;
render_mode cull_disabled, depth_draw_never, shadows_disabled;
// What was plaster before people walked on it, and the dirt washed up against the bigger pieces
// (tools/models/fallen.py): a film over the tiles, thick in the middle and thinning out in grains.
// UV: metres. UV2: 6 powder or 7 dirt, how far out it lies 0..1. Colour: rgb half its tone.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;

varying vec4 daylight;
varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	daylight = air_light_at(wpos, vec3(0.0, 1.0, 0.0));
}

void fragment() {
	float powder = step(UV2.x, 6.5);
	float out_ = clamp(UV2.y, 0.0, 1.0);
	float broad = texture(noise_tex, wpos.xz * 1.3).r - 0.5;
	float lump = texture(noise_tex, wpos.xz * 7.0 + 0.37).r - 0.5;
	float fine = texture(noise_tex, wpos.xz * 29.0 + 0.11).r - 0.5;
	float grain = texture(noise_tex, wpos.xz * 83.0 + 0.61).r - 0.5;
	// Powder lies in the joints and on the rough of the tile, and has been rubbed off its smooth.
	float lies = 0.62 - 0.85 * out_ * out_ + broad * 1.5 + lump * 1.1;
	float thick = smoothstep(0.0, 0.75, lies) * clamp(0.72 + fine * 1.7 + grain * 1.9, 0.0, 1.0);
	float grime = (1.0 - out_) * (1.0 - out_) * clamp(1.0 + fine * 1.2, 0.0, 1.0);
	ALPHA = mix(grime * 0.9, thick * 0.78 * smoothstep(1.0, 0.8, out_), powder);
	ALBEDO = max(COLOR.rgb * 2.0 * (0.92 + 0.7 * lump + 0.9 * fine + 0.8 * grain), vec3(0.0));
	NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4(fine * 0.9 + grain * 0.7, 0.0, lump * 0.8 - grain * 0.7, 0.0)).xyz);
	ROUGHNESS = 0.95;
	SPECULAR = 0.25;
	IRRADIANCE = daylight;
}
