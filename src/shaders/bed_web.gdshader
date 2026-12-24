shader_type spatial;
render_mode cull_disabled, depth_draw_never;
// Old cobweb (tools/models/bed_webs.py): grey thread and the dust it has caught. It is seen by
// the light that goes along it, and from a step further off hardly at all. It lies in the shadow of what
// stands before it: a sun behind a wall must not light the corners.

#include "res://src/shaders/baked.gdshaderinc"

uniform float grey = 1.0;             // how light the dust on it is, against the bedroom's
uniform sampler2D web_tex : repeat_disable, filter_linear_mipmap_anisotropic;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec2 in_from_edge = vec2(fract(UV.x * 2.0), UV.y);
	float slack = in_from_edge.x * in_from_edge.y * 4.0 * (1.0 - min(length(in_from_edge), 1.0));
	VERTEX += vec3(sin(TIME * 0.6 + wpos.y * 3.0), 0.0, cos(TIME * 0.47 + wpos.x * 2.0)) * 0.006 * slack;
}

void fragment() {
	float thread = texture(web_tex, UV).r;
	float away = -VERTEX.z;
	ALPHA = clamp(thread * mix(0.95, 0.62, smoothstep(0.6, 3.5, away)), 0.0, 0.85);
	ALBEDO = vec3(0.235, 0.225, 0.195) * grey;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	vec3 n = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
	IRRADIANCE = air_light_at(wpos, n);
}

void light() {
	// A thread has no side that is turned away from a lamp.
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * 0.55 / PI;
}
