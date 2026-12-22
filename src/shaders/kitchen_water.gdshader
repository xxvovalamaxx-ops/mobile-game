shader_type spatial;
render_mode depth_draw_opaque, specular_schlick_ggx;
// Water that has stood in the sink for years: brown, thin at the edge and nearly
// black over the drain, with the tap's ring going out across it.

#include "res://src/shaders/baked.gdshaderinc"
#include "res://src/shaders/water.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec4 bowl = vec4(0.0, 0.0, 0.3, 0.16);    // middle x, z and half sizes, in the mesh's own metres
uniform vec4 ring = vec4(0.0, 0.0, -1.0, 0.0);     // where the last drop landed, its age, its strength

varying vec3 wpos;
varying vec2 at;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	at = VERTEX.xz;
}

void fragment() {
	vec2 edge = bowl.zw - abs(at - bowl.xy);
	float deep = smoothstep(0.0, 0.10, min(edge.x, edge.y));
	float silt = texture(noise_tex, at * 3.1).r;
	vec2 tilt = film_slope(at * 2.0, TIME, silt, 0.010);
	if (ring.z >= 0.0) {
		vec2 d = at - ring.xy;
		float r = max(length(d), 0.002);
		float off = r - 0.004 - ring.z * 0.16;
		float swell = exp(-off * off / 0.0003 - ring.z * 2.2) * ring.w;
		tilt += d / r * cos(off * 420.0) * swell * 0.4;
	}
	// A skin of dust and oil, broken where the drops land.
	float skin = smoothstep(0.42, 0.85, texture(noise_tex, at * 2.3 + 0.4).r * 0.7 + texture(noise_tex, at * 11.0).r * 0.3) * 0.5;
	vec3 n = normalize(vec3(-tilt.x, 1.0, -tilt.y));
	NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(n, 0.0)).xyz);
	ALBEDO = mix(mix(vec3(0.014, 0.0085, 0.004), vec3(0.0030, 0.0020, 0.0011), deep), vec3(0.016, 0.012, 0.0075), skin * 0.5);
	ALPHA = mix(0.66, 0.94, deep);
	ROUGHNESS = mix(0.03, 0.22, skin);
	SPECULAR = 0.55;
	IRRADIANCE = air_light_at(wpos, vec3(0.0, 1.0, 0.0));
}
