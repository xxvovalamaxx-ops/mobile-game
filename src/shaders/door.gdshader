shader_type spatial;
// An old painted door: two coats of oil paint over a pale primer over wood.
// The joiner's mesh says where edges are exposed and corners are deep
// (door_leaf.gd); this decides where the paint has let go.

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D peel_tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D peel_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 paint : source_color = vec3(0.33, 0.39, 0.33);
uniform vec3 primer : source_color = vec3(0.5, 0.49, 0.43);
uniform vec3 timber : source_color = vec3(0.33, 0.285, 0.23);
uniform float tex_size = 0.95;
uniform float worn = 0.0;             // more or less paint gone overall
uniform vec2 hand = vec2(1.0, 1.0);   // where palms have pushed it, metres from the hinge
instance uniform float seed = 0.0;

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
	float exposed = vcol.r;
	float dirt = vcol.g;
	float tone = vcol.a;
	vec3 n = normalize(onrm);
	vec2 uv;
	vec3 t;
	vec3 b;
	planar_frame(n, opos, uv, t, b);
	if (vcol.b < 0.5) {     // the scan's grain runs sideways: turn it up the board
		uv = vec2(-uv.y, uv.x);
		vec3 old_t = t;
		t = -b;
		b = old_t;
	}
	uv += vec2(seed * 0.37 + tone * 3.1, seed * 0.73 + tone * 1.7);
	vec3 scan = texture(peel_tex, uv / tex_size).rgb;
	float lum = dot(scan, vec3(0.3, 0.59, 0.11));
	float broad = texture(noise_tex, uv * 0.55).r;
	float fine = texture(noise_tex, uv * vec2(1.7, 3.6) + 0.31).r;
	// Water has been running down it: the same dirt, drawn out into streaks.
	float runs = texture(noise_tex, vec2(opos.x * 1.9 + seed, opos.y * 0.11 + seed * 0.3)).r;

	// How far gone the paint is here: edges first, then low down where the wet
	// stood, and round the handle.
	float low = smoothstep(0.75, 0.05, opos.y);
	float palm = smoothstep(0.24, 0.03, distance(opos.xy, hand));
	float gone = broad * 0.62 + fine * 0.38 + exposed * 0.2 + low * 0.13 + palm * 0.08 + worn;
	gone += (smoothstep(0.9, 1.35, scan.r / (scan.b + 0.02)) - 0.35) * 0.12;     // the scan's own flakes break the outline
	float to_primer = smoothstep(0.655, 0.675, gone);
	float to_wood = smoothstep(0.7, 0.725, gone);

	vec3 coat = paint * (0.84 + tone * 0.16) * (0.72 + 1.5 * lum) * (0.86 + 0.28 * broad);
	vec3 bare = timber * (0.35 + 2.7 * lum);
	vec3 col = mix(mix(coat, primer * (0.7 + 0.5 * fine), to_primer), bare, to_wood);
	// A lifted lip of paint throws a thin line of shadow.
	col *= 1.0 - 0.45 * to_primer * (1.0 - to_primer) * 4.0;
	// Dirt in the corners and down the runs, tide marks from the floor up, a
	// green film in the damp.
	col *= mix(1.0, 0.42, smoothstep(0.44, 0.68, runs * 0.75 + broad * 0.3));
	col = mix(col, vec3(dot(col, vec3(0.3, 0.59, 0.11))) * vec3(0.96, 1.0, 0.86), 0.3);
	col *= 1.0 - dirt * (0.55 + 0.4 * broad);
	float damp = max(low * smoothstep(0.35, 0.7, broad + low * 0.2), smoothstep(0.58, 0.78, runs) * 0.6);
	col = mix(col, vec3(0.055, 0.066, 0.034) * (0.6 + fine), damp * 0.55);
	col *= 1.0 - 0.22 * palm * (1.0 - to_wood);

	ALBEDO = col;
	vec3 m = normal_from_rg(texture(peel_normal, uv / tex_size).rg, mix(0.32, 1.0, to_wood));
	NORMAL = normalize(mat3(VIEW_MATRIX * MODEL_MATRIX) * normalize(t * m.x + b * m.y + n * m.z));
	ROUGHNESS = mix(mix(0.5, 0.72, fine), 0.92, max(to_primer, dirt * 0.8));
	METALLIC = 0.0;
	SPECULAR = 0.42;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
