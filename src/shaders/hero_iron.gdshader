shader_type spatial;
// Hinges, locks, screws and nails of the corridor's doors: iron rusted right
// through its plating, brass knobs gone dull, moss in the knuckles. Mapped by
// position, since nothing here is bigger than a hand.

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/hero_light.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D albedo_tex : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D normal_tex : hint_normal, repeat_enable, filter_linear_mipmap;
uniform float tex_size = 0.34;

varying vec3 opos;
varying vec3 onrm;
varying vec3 wpos;

void vertex() {
	opos = VERTEX;
	onrm = NORMAL;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec4 vcol = clamp(COLOR, 0.0, 1.0);      // on a sliver seen edge-on the card overshoots: white dashes
	vec2 uv;
	vec3 t;
	vec3 b;
	vec3 face = normalize(onrm);
	planar_frame(face, opos, uv, t, b);
	vec3 scan = texture(albedo_tex, uv / tex_size).rgb;
	float lum = dot(scan, vec3(0.3, 0.59, 0.11));
	float broad = texture(noise_tex, uv * 2.1 + 0.7).r;
	vec2 fuv = uv * 26.0 + 0.3;
	float fine = texture(noise_tex, fuv).r;
	// Scale and pits: rust is never smooth.
	vec2 rough_at = vec2(texture(noise_tex, fuv + vec2(0.012, 0.0)).r, texture(noise_tex, fuv - vec2(0.0, 0.012)).r) - fine;
	float brass = vcol.r;
	float mossy = vcol.b;

	// Deep brown rust, lighter where it is newest, a little grey steel still under it.
	float young = smoothstep(0.52, 0.72, fine * 0.5 + broad * 0.5);
	vec3 rust = mix(vec3(0.028, 0.0172, 0.0128), vec3(0.074, 0.041, 0.027), young * 0.85) * (0.5 + 2.2 * lum) * (0.6 + 0.8 * fine);
	vec3 steel = vec3(0.075, 0.079, 0.08) * (0.4 + 1.2 * lum + 0.5 * fine);
	float plated = smoothstep(0.56, 0.66, broad) * smoothstep(0.62, 0.42, fine);
	vec3 col = mix(rust, steel, plated * 0.85);
	float shine = plated * 0.4;
	// Brass: brown with age, yellow where palms went.
	float worn = smoothstep(0.35, 0.95, fine * 0.5 + vcol.g * 0.5);
	col = mix(col, mix(vec3(0.06, 0.044, 0.026), vec3(0.24, 0.16, 0.066), worn) * (0.7 + 0.6 * fine), brass);
	shine = mix(shine, 0.5 + 0.4 * worn, brass);
	float rough = mix(mix(0.92, 0.6, plated), mix(0.62, 0.36, worn), brass);
	col *= 1.0 - 0.88 * vcol.a;                      // the slot of a screw, the ring it sits in

	// Moss: cushions where the mesh has them, a green breath on the iron round about.
	float moss = max(step(0.9, mossy), smoothstep(0.62, 0.74, broad * 0.75 + fine * 0.25 + (mossy - 0.35) * 0.4) * step(0.01, mossy) * 0.6);
	float leafy = texture(noise_tex, uv * 95.0).r;
	col = mix(col, mix(vec3(0.012, 0.017, 0.005), vec3(0.088, 0.108, 0.024), leafy * leafy * 1.5) , moss);

	ALBEDO = col;
	METALLIC = shine * (1.0 - moss);
	ROUGHNESS = mix(rough, 1.0, moss);
	SPECULAR = 0.4;
	vec3 m = normal_from_rg(texture(normal_tex, uv / tex_size).rg, mix(1.4, 0.35, brass));
	m.xy -= rough_at * vec2(1.0, 1.0) * mix(1.7, 0.6, brass) * (1.0 + moss * 3.0) * (1.0 - 0.7 * plated * (1.0 - moss));
	vec3 n = normalize(mat3(MODEL_MATRIX) * normalize(t * m.x + b * m.y + face * m.z));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	IRRADIANCE = hero_light(vec2(0.0), wpos, normalize(mat3(MODEL_MATRIX) * face), n);
}
