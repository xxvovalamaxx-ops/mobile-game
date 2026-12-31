shader_type spatial;
render_mode cull_back;
// The family's furniture (tools/models/bed_furniture.py). UV is metres along the
// grain, so the scan or veneer stays sharp at arm's length; UV2 is the object's own
// patch of a small picture that knows its shape: r how open to the air, g edges
// that get rubbed, b where dust can lie.
// Two layers: a finish (varnish, or paint when coat.a = 1) and what is under it.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D albedo_tex : source_color, hint_default_white, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D shape_tex : hint_default_white, repeat_disable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(1.0);
uniform vec2 tex_size = vec2(1.0);
uniform float normal_strength = 1.0;
uniform vec4 coat : source_color = vec4(1.0, 1.0, 1.0, 0.0);   // a = 1: painted, and the texture is what the paint covers
uniform vec3 bare : source_color = vec3(0.5, 0.42, 0.32);      // what shows where a varnish has gone
uniform float wear = 0.5;
uniform float cloud = 0.5;            // varnish gone milky with damp
uniform float dust = 0.8;
uniform vec3 dust_tint = vec3(0.205, 0.182, 0.146);
uniform float rough = 0.42;
uniform float metallic = 0.0;

varying vec3 wpos;
varying float up;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	up = normalize(mat3(MODEL_MATRIX) * NORMAL).y;
}

void fragment() {
	vec3 form = texture(shape_tex, UV2).rgb;
	float broad = texture(noise_tex, UV * 0.9 + vec2(0.2, 0.6)).r;
	float fine = texture(noise_tex, UV * vec2(3.1, 7.3)).r;
	vec3 tex = texture(albedo_tex, UV / tex_size).rgb;
	float lum = dot(tex, vec3(0.3, 0.59, 0.11));
	// Rubbed through first along the edges, then in long patches.
	float grain = texture(noise_tex, UV * vec2(1.3, 19.0) + 0.7).r;      // it lets go along the grain
	float w = form.g * 0.95 + (fine - 0.5) * 0.30 + (grain - 0.5) * 0.70 + (broad - 0.5) * 0.22 + wear * 0.5 - 0.1;
	float aa = clamp(fwidth(w), 0.01, 0.12);
	float gone = smoothstep(0.62 - aa, 0.62 + aa, w);
	vec3 finish = mix(tex * tint, coat.rgb * (0.86 + 0.24 * broad), coat.a);
	vec3 under = mix(bare * (0.55 + 1.9 * lum), tex * tint, coat.a);
	vec3 col = mix(finish, under, gone);
	float milky = smoothstep(0.42, 0.88, broad + (grain - 0.5) * 0.30 + (fine - 0.5) * 0.2) * cloud * (1.0 - gone) * (1.0 - coat.a);
	col = mix(col, vec3(0.20, 0.165, 0.125), milky * 0.34);
	float lip = smoothstep(0.54, 0.62, w) * (1.0 - gone);
	col *= 1.0 + 0.25 * lip * coat.a - 0.35 * lip * (1.0 - coat.a);
	float r = mix(rough + milky * 0.35, 0.92, gone);
	float metal = metallic * mix(1.0, gone, coat.a);
	// Grime keeps to the corners; dust lies where nothing has been put down since.
	float deep = 1.0 - form.r;
	col *= 1.0 - 0.55 * smoothstep(0.25, 0.9, deep);
	float lie = smoothstep(0.35, 0.9, up) * form.b * dust * (0.70 + 0.45 * fine);
	float film = 0.13 * dust * smoothstep(-0.5, 0.6, up);
	float d = clamp(max(lie, film), 0.0, 0.95);
	col = mix(col, dust_tint * (0.80 + 0.35 * fine), d);
	r = mix(r, 0.97, d);

	vec2 rg = (texture(normal_tex, UV / tex_size).rg * 2.0 - 1.0) * normal_strength * (1.0 - 0.75 * d) * mix(1.0, 0.45 + 0.55 * gone, coat.a);
	NORMAL = normalize(TANGENT * rg.x + BINORMAL * rg.y + NORMAL * sqrt(max(1.0 - dot(rg, rg), 0.04)));
	ALBEDO = col;
	ROUGHNESS = r;
	METALLIC = metal * (1.0 - d);
	SPECULAR = 0.45;
	AO = form.r;
	AO_LIGHT_AFFECT = 0.45;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
