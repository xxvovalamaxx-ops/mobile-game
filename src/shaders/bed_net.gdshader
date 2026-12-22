shader_type spatial;
render_mode cull_disabled, depth_draw_opaque;
// The net at the bedroom window: thread you can see through, rotted into holes along
// its folds and frayed at the foot. The daylight behind it comes through the thread.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;

varying vec3 wpos;

void vertex() {
	float loose = 1.0 - UV.y / 1.6;
	VERTEX.z += sin(TIME * 0.7 + UV.x * 5.0) * 0.010 * loose;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float broad = texture(noise_tex, UV * vec2(0.8, 0.45) + 0.2).r;
	float mid = texture(noise_tex, UV * vec2(5.0, 2.1)).r;
	float fine = texture(noise_tex, UV * vec2(31.0, 17.0)).r;
	// Holes: more of them low down, where the damp stood.
	float rot = broad * 0.45 + mid * 0.38 + fine * 0.17 + 0.16 * smoothstep(0.75, 0.0, UV.y);
	float whole = smoothstep(0.660, 0.630, rot) * smoothstep(0.0, 0.05, UV.y - 0.035 * mid - 0.04 * fine);
	float hem = smoothstep(1.57, 1.585, UV.y);
	// Thread: a fine mesh with a woven spray every hand's breadth.
	vec2 cell = abs(fract(UV * vec2(160.0, 160.0)) - 0.5);
	float mesh = mix(0.42, smoothstep(0.30, 0.46, max(cell.x, cell.y)), clamp(1.0 - length(fwidth(UV)) * 260.0, 0.0, 1.0));
	vec2 q = vec2(fract(UV.x / 0.13 + 0.5 * floor(UV.y / 0.13)), fract(UV.y / 0.13)) - 0.5;
	float spray = smoothstep(0.02, -0.02, length(q) - 0.24 - 0.10 * cos(atan(q.y, q.x) * 5.0));
	float edge = abs(dot(NORMAL, VIEW));
	float body = clamp(mesh * 0.55 + spray * 0.36 + hem * 0.5, 0.0, 1.0);
	ALPHA = clamp(mix(0.92, body, 0.35 + 0.65 * edge), 0.0, 0.95) * whole;
	vec3 col = mix(vec3(0.36, 0.33, 0.255), vec3(0.20, 0.155, 0.095), smoothstep(0.42, 0.66, broad * 0.6 + mid * 0.4 + 0.12 * smoothstep(0.6, 0.0, UV.y)));
	ALBEDO = col * (0.8 + 0.3 * fine);
	NORMAL = FRONT_FACING ? NORMAL : -NORMAL;
	ROUGHNESS = 1.0;
	SPECULAR = 0.1;
	vec3 n = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
	vec4 front = air_light_at(wpos, n);
	vec4 behind = air_light_at(wpos + vec3(0.0, 0.0, 0.12), vec3(0.0, 0.0, -1.0));
	IRRADIANCE = vec4(max(front.rgb, behind.rgb * 0.75), front.a);
}
