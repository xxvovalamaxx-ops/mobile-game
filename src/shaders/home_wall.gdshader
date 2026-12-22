shader_type spatial;
// The papered walls of the flat (tools/models/bed_walls.py): plaster, a brown
// lining, and a printed paper that let go where the rain came in. UV reads one
// small picture per room, r torn, g damp, b mould; the noise gives each edge its
// fingertip detail, so the picture can stay small.

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/hero_light.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D mask_tex : hint_default_black, repeat_disable, filter_linear_mipmap;
uniform sampler2D albedo_tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D plaster_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D plaster_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform vec3 plaster_tint : source_color = vec3(1.0);
uniform vec3 tint : source_color = vec3(1.0);   // the light bake reads this and albedo_tex
uniform float roll = 0.53;           // metres: how wide the paper is, and how soon it repeats
uniform float plaster_size = 1.7;
uniform float thickness = 0.0009;    // paper and lining together, thickened a little so the torch finds it

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	vec3 n = normalize(wnrm);
	vec2 uv;
	vec3 t;
	vec3 b;
	planar_frame(n, wpos, uv, t, b);
	vec3 gone = texture(mask_tex, UV).rgb;
	vec2 broad = texture(noise_tex, uv * 0.31 + vec2(0.13, 0.41)).rr;
	float mid = texture(noise_tex, uv * 1.15 + vec2(0.57, 0.23)).r;
	float fine = texture(noise_tex, uv * 5.3 + vec2(0.71, 0.09)).r;

	// Three edges, each a little further in: print, lining, bare plaster.
	float e = gone.r + (mid - 0.5) * 0.34 + (fine - 0.5) * 0.13;
	float aa = clamp(fwidth(e), 0.004, 0.08);
	float torn = smoothstep(0.5 - aa, 0.5 + aa, e);
	float off = smoothstep(0.468 - aa, 0.468 + aa, e + (fine - 0.5) * 0.06);

	vec3 paper = texture(albedo_tex, uv / roll).rgb * tint;
	float grey = dot(paper, vec3(0.3, 0.59, 0.11));
	paper = mix(paper, vec3(grey) * vec3(1.06, 1.0, 0.86), 0.25 + 0.5 * smoothstep(0.35, 0.7, broad.x));   // bleached in patches
	float seam = abs(fract(uv.x / roll + 0.5) - 0.5) * roll;
	paper *= 1.0 - 0.45 * smoothstep(0.0022, 0.0006, seam) * smoothstep(0.35, 0.6, mid);
	// Water: a brown field with a darker line where it stopped each time.
	float g = gone.g + (broad.x - 0.5) * 0.42 + (mid - 0.5) * 0.14;
	float wet = smoothstep(0.30, 0.75, g);
	float tide = smoothstep(0.31, 0.38, g) * smoothstep(0.46, 0.39, g) + 0.6 * smoothstep(0.60, 0.64, g) * smoothstep(0.70, 0.65, g);
	paper *= mix(vec3(1.0), vec3(0.66, 0.55, 0.40), wet);
	paper *= mix(vec3(1.0), vec3(0.58, 0.40, 0.23), tide * (0.35 + 0.6 * fine));
	vec3 lining = vec3(0.205, 0.150, 0.092) * (0.7 + 0.6 * fine) * mix(1.0, 0.7, wet);
	vec3 plaster = texture(plaster_albedo, uv / plaster_size).rgb * plaster_tint * (0.72 + 0.56 * mid);
	plaster *= mix(vec3(1.0), vec3(0.62, 0.52, 0.40), wet * 0.8);

	vec3 col = mix(mix(paper, lining, off), plaster, torn);
	// Dirt collects under each lip, and its broken edge is paler than its face.
	float lip = smoothstep(0.43, 0.468, e) * (1.0 - off);
	col *= 1.0 + 0.16 * lip;
	col *= 1.0 - 0.5 * smoothstep(0.585, 0.5, e) * torn;
	// Mould: specks first, then a skin.
	float m = gone.b * 0.72 + (fine - 0.5) * 0.7 + (mid - 0.5) * 0.35;
	float specks = smoothstep(0.40, 0.56, m);
	col = mix(col, mix(vec3(0.030, 0.032, 0.022), vec3(0.075, 0.085, 0.040), mid), specks * 0.86);
	// Fifty years of dust and lamp smoke, thickest high up and in the corners.
	float h = mod(wpos.y + 0.001, 3.2);
	float shade = mix(0.62, 1.0, smoothstep(0.0, 0.45, h)) * mix(0.72, 1.0, smoothstep(0.0, 0.6, 3.0 - h));
	col *= shade * (0.86 + 0.26 * broad.x);

	vec2 rg = texture(plaster_normal, uv / plaster_size).rg;
	vec3 mapped = normal_from_rg(rg, mix(0.32, 1.1, torn));
	vec3 bumped = normalize(t * mapped.x + b * mapped.y + n * mapped.z);
	// The thickness of the sheets, and the blisters where the paste failed.
	float height = -(off + torn) * 0.5 * thickness + (1.0 - off) * 0.0011 * smoothstep(0.30, 0.46, e) * smoothstep(0.35, 0.65, mid);
	vec3 px = dFdx(wpos);
	vec3 py = dFdy(wpos);
	vec3 r1 = cross(py, n);
	vec3 r2 = cross(n, px);
	float det = dot(px, r1);
	vec3 slope = sign(det) * (dFdx(height) * r1 + dFdy(height) * r2) / max(abs(det), 1e-7);
	slope *= min(1.0, 1.3 / max(length(slope), 1e-4));
	slope *= 1.0 - smoothstep(0.002, 0.008, length(fwidth(wpos)));
	bumped = normalize(bumped - slope);

	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);
	ALBEDO = col;
	ROUGHNESS = mix(mix(0.86, 0.96, torn), 0.62, wet * 0.5 * (1.0 - specks));
	SPECULAR = 0.35;
	AO = shade;
	AO_LIGHT_AFFECT = 0.4;
	IRRADIANCE = hero_light(UV2, wpos, n, bumped);
}
