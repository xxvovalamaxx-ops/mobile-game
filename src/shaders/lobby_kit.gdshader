shader_type spatial;
// Made things that have stood for fifty years: tube steel, varnished ply,
// laminate, Bakelite, cast iron. One material for all of them, so a chair is one
// draw. The model (tools/models/lobby_kit.py) says what each piece is made of and
// where it is exposed; this lays a coat over an undercoat over the bare stuff,
// and decides where each has let go. The step between two layers has a real height.
//   COLOR.r  exposed edge     COLOR.g  deep corner
//   COLOR.b  what it is, as slot / 31     COLOR.a  a tone for each piece
//   UV       metres along and across the grain

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D wood_tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D rust_tex : source_color, repeat_enable, filter_linear_mipmap;
uniform vec4 coat[18];       // colour in linear light; a: 1 lets the grain show through (varnish)
uniform vec4 under[18];      // a: how much sooner an edge loses its coat
uniform vec4 bare[18];       // a: how far gone it is overall
uniform vec4 matter[18];     // roughness of the coat, of the bare stuff; metal; 1 = rusts, 0 = wood or the like
uniform vec3 wood_mean = vec3(0.42, 0.26, 0.14);
uniform vec3 rust_mean = vec3(0.12, 0.07, 0.045);
uniform vec3 dust_colour = vec3(0.17, 0.155, 0.125);
instance uniform float seed = 0.0;
instance uniform float dust = 0.8;
instance uniform float damp = 0.0;      // stood near the hole in the roof

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	int slot = clamp(int(COLOR.b * 31.0 + 0.5), 0, 17);
	vec4 a = coat[slot];
	vec4 u = under[slot];
	vec4 c = bare[slot];
	vec4 m = matter[slot];
	float tone = COLOR.a;
	vec2 uv = UV + vec2(seed * 0.37, seed * 0.73);
	vec3 wood = texture(wood_tex, uv * 2.0).rgb / wood_mean;
	vec3 rust = texture(rust_tex, uv * 3.1).rgb / rust_mean;
	vec3 grain = mix(wood, rust, m.w);
	float lum = dot(grain, vec3(0.33));
	// Varnish and veneer fail along the grain; paint and plating in blots.
	vec2 way = mix(vec2(0.34, 1.9), vec2(1.0), m.w);
	float broad = texture(noise_tex, uv * way * 0.8).r;
	float fine = texture(noise_tex, uv * way * 4.9 + 0.31).r;
	float grit = texture(noise_tex, uv * 23.0 + 0.77).r;

	// Edges first; steel also where water sat in a joint; and it spreads from there.
	float gone = broad * 0.62 + fine * 0.3 + grit * 0.08 + (lum - 1.0) * 0.03
			+ COLOR.r * u.a + COLOR.g * m.w * 0.07 + c.a + damp * 0.06;
	float w = fwidth(gone) * 0.9 + 0.006;
	float to_under = smoothstep(0.605 - w, 0.605 + w, gone);
	float to_bare = smoothstep(0.65 - w, 0.65 + w, gone);

	vec3 skin = a.rgb * mix(vec3(1.0), grain, a.a) * (0.78 + 0.44 * tone) * (0.86 + 0.28 * broad);
	if (slot == 10) {       // bookcloth: every binder its own colour
		skin = mix(mix(vec3(0.05, 0.062, 0.075), vec3(0.095, 0.034, 0.026), step(0.45, tone)), vec3(0.085, 0.075, 0.045), step(0.72, tone)) * (0.7 + 0.6 * fine);
	}
	float ring = 0.0;
	if (slot == 17) {       // polished stone: grains of three sorts, a vein, and what was spilt on it in twenty years
		float a1 = texture(noise_tex, UV * 21.0 + 0.13).r;
		float a2 = texture(noise_tex, UV * 33.0 + 0.57).r;
		skin *= 0.72 + 0.5 * broad;
		skin = mix(skin, vec3(0.140, 0.132, 0.112), smoothstep(0.54, 0.66, a1) * 0.55);
		skin = mix(skin, vec3(0.030, 0.029, 0.026), smoothstep(0.54, 0.64, a2) * 0.65);
		skin *= 1.0 - 0.45 * smoothstep(0.016, 0.0, abs(texture(noise_tex, UV * 0.55 + 0.41).r - 0.5));
		float spilt = smoothstep(0.50, 0.66, texture(noise_tex, UV * 0.62 + 0.83).r + (fine - 0.5) * 0.12);
		skin = mix(skin, vec3(0.044, 0.034, 0.022), spilt * 0.62);
		for (int i = 0; i < 4; i++) {      // cups stood here
			vec2 at = vec2[](vec2(0.92, -0.18), vec2(1.02, -0.27), vec2(2.18, -0.22), vec2(1.76, -0.44))[i];
			float r = length(UV - at) + (broad - 0.5) * 0.006;
			ring = max(ring, smoothstep(0.0045, 0.001, abs(r - 0.039)) * smoothstep(0.3, 0.6, fine + 0.12));
		}
		skin = mix(skin, vec3(0.030, 0.021, 0.013), ring * 0.7);
	}
	if (slot == 15) {       // cork: crumbs pressed together, light and nearly black, some fallen out
		float bit = texture(noise_tex, UV * 27.0 + 0.21).r;
		float hole = texture(noise_tex, UV * 41.0 + 0.66).r;
		skin *= (0.62 + 0.85 * smoothstep(0.38, 0.64, bit)) * (1.0 - 0.75 * smoothstep(0.60, 0.68, hole));
	}
	vec3 col = mix(skin, u.rgb * (0.7 + 0.6 * fine), to_under);
	col = mix(col, c.rgb * mix(vec3(1.0), grain, 0.85) * (0.65 + 0.7 * grit), to_bare);
	// Rust bleeds a little past the chip it came from.
	float halo = smoothstep(0.54, 0.605, gone) * (1.0 - to_under) * m.w;
	col = mix(col, col * vec3(0.72, 0.5, 0.34), halo * 0.7);
	// Water has run down it, and dirt went with it.
	float runs = texture(noise_tex, vec2((wpos.x + wpos.z) * 3.1, wpos.y * 0.23) + seed * 0.11).r;
	float steep = 1.0 - abs(wnrm.y);
	col *= 1.0 - 0.38 * steep * smoothstep(0.5, 0.72, runs + damp * 0.12);
	col *= 1.0 - COLOR.g * 0.72;

	// Dust lies on whatever faces up, and a film of it everywhere.
	// It is thin where air moves and thick in the corners of a seat, never an even coat.
	float still = smoothstep(0.32, 0.72, broad * 0.55 + fine * 0.3 + grit * 0.15 + COLOR.g * 0.5);
	float lying = smoothstep(0.35, 0.95, wnrm.y) * dust * mix(0.12, 1.0, still);
	col = mix(col, dust_colour * (0.6 + 0.55 * fine), clamp(lying * 0.62 + 0.05 * dust, 0.0, 0.85));

	// The height of all that, as a bend of the surface.
	float h = -0.00016 * (to_under + to_bare) + 0.00006 * lum * mix(a.a, 1.0, to_bare) + 0.00018 * to_bare * m.w * (grit + lum * 0.4) + 0.00004 * lying * grit;
	vec3 sx = dFdx(VERTEX);
	vec3 sy = dFdy(VERTEX);
	vec3 n = normalize(NORMAL);
	vec3 r1 = cross(sy, n);
	vec3 r2 = cross(n, sx);
	float det = dot(sx, r1);
	vec3 bend = sign(det) * (dFdx(h) * r1 + dFdy(h) * r2);
	// Far off, or seen along the surface, a pixel spans the whole step: let it go flat.
	float close = clamp(1.5 - (length(sx) + length(sy)) / 0.0016, 0.0, 1.0);
	NORMAL = normalize(max(abs(det), 1e-12) * n - bend * close);

	ALBEDO = col;
	ROUGHNESS = clamp(mix(mix(m.x + (fine - 0.5) * 0.18, 0.8, to_under), m.y, to_bare) + lying * 0.45 + COLOR.g * 0.15, 0.07, 1.0);
	METALLIC = m.z * (1.0 - to_under) * (1.0 - lying);
	AO = 1.0 - COLOR.g * 0.75;
	AO_LIGHT_AFFECT = 0.45;
	SPECULAR = 0.45;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
