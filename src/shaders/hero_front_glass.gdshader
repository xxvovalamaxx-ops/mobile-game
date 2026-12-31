shader_type spatial;
render_mode cull_disabled, depth_draw_never;
// What is left of the panes: fifty years of dirt, and the sky in them. Vertex colour: r dirt, g a broken edge, a sky it sees.

#include "res://src/shaders/street_light.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	vec3 n = normalize(wnrm) * (FRONT_FACING ? 1.0 : -1.0);
	vec3 look = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	float cloud = texture(noise_tex, wpos.xy * 1.3 + COLOR.r).r;
	float run = texture(noise_tex, vec2(wpos.x * 6.0, wpos.y * 0.5)).r;
	float dirt = clamp(COLOR.r * (0.4 + 1.0 * cloud) + 0.35 * smoothstep(0.5, 0.75, run) + 0.1, 0.0, 1.0);
	// Old glass is never flat: what it mirrors swims a little.
	vec3 bent = normalize(n + vec3(cloud - 0.5, run - 0.5, 0.0) * 0.10);
	vec3 r = reflect(-look, bent);
	float f = 0.045 + 0.955 * pow(1.0 - clamp(dot(look, bent), 0.0, 1.0), 5.0);
	float trees = texture(noise_tex, vec2(r.x * 1.7, r.y * 0.5)).r;
	vec3 seen = mix(vec3(0.05, 0.055, 0.042), vec3(0.80, 0.86, 0.86), smoothstep(0.10, 0.42, r.y + (trees - 0.5) * 0.9));
	if (real_sky > 0.5) {
		seen = yard_seen(r, (trees - 0.5) * 0.9);
	}
	ALBEDO = vec3(0.0);
	ROUGHNESS = 0.2;
	SPECULAR = 0.5;
	NORMAL = normalize(mat3(VIEW_MATRIX) * bent);
	vec3 film = mix(vec3(0.060, 0.062, 0.046), vec3(0.150, 0.146, 0.112), smoothstep(0.35, 0.8, dirt)) * street_sky(n);
	EMISSION = (film * (0.35 + 0.65 * dirt) + (vec3(0.042, 0.050, 0.042) * COLOR.g + seen * f * 0.75) * sky_left) * COLOR.a;
	if (real_sky > 0.5) {
		// The film of dirt takes the sun as well; behind the glass it is as dark as it is.
		vec3 dust = mix(vec3(0.060, 0.062, 0.046), vec3(0.150, 0.146, 0.112), smoothstep(0.35, 0.8, dirt)) * (0.35 + 0.65 * dirt);
		ALBEDO = dust;
		EMISSION = (dust * street_sky(n) + vec3(0.042, 0.050, 0.042) * COLOR.g * street_sky(n) + seen * f * 0.75) * COLOR.a;
	}
	IRRADIANCE = vec4(0.0, 0.0, 0.0, 1.0);
	ALPHA = clamp(0.22 + 0.80 * dirt + f + 0.6 * COLOR.g, 0.0, 0.97);
}
