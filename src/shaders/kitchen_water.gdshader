shader_type spatial;
render_mode blend_premul_alpha, depth_draw_opaque, specular_schlick_ggx;
// A sheet of standing water as its own mesh: in the kitchen sink, and over the
// tiles that sank in front of it. The look is that of every other floor
// (water.gdshaderinc); the depth comes from the shape of what it lies in.

#include "res://src/shaders/baked.gdshaderinc"
#include "res://src/shaders/water.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec4 bowl = vec4(0.0, 0.0, 0.3, 0.16);    // middle x, z and half sizes, in the mesh's own metres
uniform float deepest = 45.0;                      // millimetres in the middle
uniform bool hollow = false;                       // a dip in a floor, not a basin with walls: it runs out to nothing
uniform vec4 ring = vec4(0.0, 0.0, -1.0, 0.0);     // where the last drop landed, its age, its strength

varying vec3 wpos;
varying vec2 at;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	at = VERTEX.xz;
}

void fragment() {
	float silt = texture(noise_tex, at * (hollow ? 0.83 : 3.1)).r;
	float fine = texture(noise_tex, at * (hollow ? 2.9 : 11.0) + 0.4).r;
	float mm;
	if (hollow) {
		float r = length((at - bowl.xy) / bowl.zw) + (silt - 0.5) * 0.45;
		mm = deepest * (1.0 - smoothstep(0.30, 1.12, r)) - (fine - 0.5) * 2.2;
	} else {
		vec2 edge = bowl.zw - abs(at - bowl.xy);
		mm = deepest * smoothstep(0.0, 0.10, min(edge.x, edge.y));
	}
	float cover = pool_cover(mm, fwidth(mm));
	vec2 tilt = film_slope(at * (hollow ? 1.0 : 2.0), TIME, silt, 0.010);
	if (ring.z >= 0.0) {
		vec2 d = at - ring.xy;
		float r = max(length(d), 0.002);
		float off = r - 0.004 - ring.z * 0.16;
		float swell = exp(-off * off / 0.0003 - ring.z * 3.1) * ring.w;
		tilt += d / r * cos(off * 420.0) * swell * 0.25;
	}
	vec3 n = normalize(vec3(-tilt.x, 1.0, -tilt.y));
	NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(n, 0.0)).xyz);
	// Laid over what is really there, so the bottom shows through by itself.
	float veil = (1.0 - exp(-max(mm, 0.0) * 0.155)) * cover;
	ALBEDO = pool_colour(vec3(0.0), max(mm, 3.0), 0.0) * veil;
	ALPHA = veil;
	// Here and there the dust has parted: small clear spots that catch the torch.
	float clear = smoothstep(0.58, 0.72, fine) * smoothstep(0.8, 2.0, mm);
	ROUGHNESS = mix(pool_rough(silt * 0.7 + fine * 0.3), 0.075, clear);
	SPECULAR = POOL_SPECULAR * cover * (1.0 + clear);
	IRRADIANCE = air_light_at(wpos, vec3(0.0, 1.0, 0.0));
}
