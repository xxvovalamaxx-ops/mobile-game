shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled;
// The thread of drops of water_fall.gdshader under the real sun and moon (the extra "heavens"): the same drops in the same
// places, but clear water has no colour of its own. It shows the room behind it, a little of the light round it, and it
// flashes where the sun, the moon or the torch truly strikes it, shadows and all.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec2 span = vec2(0.05, 6.0);  // metres

varying vec3 wpos;
varying float side;
varying float flash;                  // how this drop happens to stand to the light: told to light() by fragment()

void vertex() {
	vec3 top = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	vec2 to_eye = normalize(CAMERA_POSITION_WORLD.xz - top.xz + vec2(1e-4));
	vec3 across = vec3(to_eye.y, 0.0, -to_eye.x);
	side = (UV.x - 0.5) * span.x;
	wpos = top + across * side - vec3(0.0, UV.y * span.y, 0.0);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(wpos, 1.0)).xyz;
	NORMAL = vec3(to_eye.x, 0.0, to_eye.y);
	TANGENT = across;
}

void fragment() {
	float y = UV.y * span.y;
	float left = TIME - (sqrt(0.16 + 19.6 * y) - 0.4) / 9.8;
	float beads = texture(noise_tex, vec2(left * 8.0, 0.31)).r;
	float flow = texture(noise_tex, vec2(left * 0.13, 0.77)).r;    // it comes and goes
	// Each drop leaves the lip from its own spot and keeps to its own line.
	float stray = texture(noise_tex, vec2(left * 2.6, 0.55)).r - 0.5;
	float x = side - stray * 0.09 * smoothstep(0.1, 2.5, y);
	float thin = mix(0.0045, 0.0026, smoothstep(0.0, 1.2, y));
	float whole = 1.0 - smoothstep(0.25, 1.1, y);
	float drop = smoothstep(0.56, 0.62, beads + (flow - 0.5) * 0.5);
	float width = thin * mix(0.6 + drop * 1.1, 1.0, whole);
	// Never thinner than about a pixel, only fainter.
	float px = fwidth(side);
	float body = smoothstep(max(width, px), max(width, px) * 0.4, abs(x)) * min(1.0, width / px);
	NORMAL = normalize(NORMAL + normalize(TANGENT) * clamp(x / width, -1.0, 1.0) * 0.9);
	flash = 0.25 + 1.5 * smoothstep(0.60, 0.72, beads);
	ALBEDO = vec3(0.055, 0.058, 0.057);
	ALPHA = body * mix(drop, 0.45 + 0.55 * drop, whole) * mix(0.42, 0.26, smoothstep(0.5, 4.0, y));
	ROUGHNESS = 0.5;
	SPECULAR = 0.0;
	IRRADIANCE = air_light_at(wpos, vec3(0.0, 1.0, 0.0));
}

void light() {
	// A drop is a lens: most of a beam goes on ahead, a little comes out on every side.
	float through = max(dot(-LIGHT, VIEW), 0.0);
	SPECULAR_LIGHT += LIGHT_COLOR * ATTENUATION * min(SPECULAR_AMOUNT, 1.0) * (0.035 + 0.45 * through * through * through * through) * flash;
}
