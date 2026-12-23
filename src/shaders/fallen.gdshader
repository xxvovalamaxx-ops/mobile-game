shader_type spatial;
render_mode cull_disabled;
// What has dropped on the floors (tools/models/fallen.py): plaster with its paint on one side, the white
// coat and the sand behind it, laths, window glass, brick, paper, powder. An ordinary lit surface: the torch,
// a lamp or a beam of sun falls on it as on anything else; what is left of the sky comes from the baked air.
//
// UV: metres over the piece; for paper its place in the sheet of papers. UV2: what it is, how wet it lies
// (for powder and dirt: how far out from the middle, 0..1). Colour: rgb half its tone, a = how much light gets there.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D craze_tex : repeat_enable, filter_linear_mipmap_anisotropic;      // old paint: cracks, order of falling, chips
uniform sampler2D paper_tex : source_color, repeat_disable, filter_linear_mipmap_anisotropic;

varying flat int kind;
varying vec4 daylight;
varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	kind = int(UV2.x + 0.5);
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
	daylight = air_light_at(wpos, wnrm);
}

void fragment() {
	vec4 vcol = clamp(COLOR, 0.0, 1.0);
	vec3 col = vcol.rgb * 2.0;
	float shade = vcol.a;
	float wet = clamp(UV2.y, 0.0, 1.0);
	float near = clamp(1.4 - length(fwidth(wpos)) / 0.004, 0.0, 1.0);      // grains are seen from close by; further off they run together
	float broad = texture(noise_tex, wpos.xz * 0.7 + wpos.y).r - 0.5;
	float lump = texture(noise_tex, UV * 9.0 + 0.37).r - 0.5;
	float grain = (texture(noise_tex, UV * 37.0 + 0.11).r - 0.5) * near;
	float level = smoothstep(0.55, 0.95, wnrm.y * (FRONT_FACING ? 1.0 : -1.0));
	vec2 slope = vec2(0.0);
	float rough = 0.93;
	float shine = 0.3;
	float dirt = 0.40 + 1.0 * broad;         // fifty years have settled on whatever looks up
	if (kind == 0) {
		// Its paint, crazed; where a chip has gone the white coat shows.
		vec3 cz = texture(craze_tex, UV / 0.55).rgb;
		float gone = smoothstep(-0.03, 0.03, 0.10 + 0.34 * (lump + 0.5) + 0.2 * broad - cz.g);
		col *= 0.86 + 0.28 * cz.b + 0.4 * lump;
		col *= 1.0 - 0.6 * cz.r * near * (1.0 - gone);
		col = mix(col, vec3(0.255, 0.238, 0.195) * (0.9 + 0.8 * lump), gone * 0.8);
		slope = vec2(cz.b - 0.5, cz.r) * 0.35 * near;
		rough = 0.68 + 0.2 * gone;
	} else if (kind == 1) {
		// Lime and chalk, broken: white under the dirt, and only where nothing has rubbed it since.
		col *= 0.88 + 0.9 * lump + 1.1 * grain;
		slope = vec2(grain, lump) * 1.8;
		dirt *= 0.75;
	} else if (kind == 2) {
		// The coat that held it to the wall: sand, lime, hair; lying on its face it shows the ridges that sat between the laths.
		float key = sin(UV.y * 163.0 + lump * 2.6 + broad * 2.0);
		float ridged = level * smoothstep(-0.12, 0.05, broad);
		col *= 0.9 + 1.0 * lump + 1.3 * grain;
		col *= 1.0 - 0.42 * ridged * smoothstep(0.35, -0.7, key);
		slope = vec2(grain * 1.6, lump * 1.6 + ridged * cos(UV.y * 163.0 + lump * 2.6) * 0.55);
	} else if (kind == 3) {
		float fibre = texture(noise_tex, vec2(UV.x * 1.3, UV.y * 34.0)).r - 0.5;
		col *= 0.95 + 1.5 * fibre + 0.4 * lump;
		slope = vec2(0.0, fibre * 1.2);
		rough = 0.88;
		dirt *= 0.7;
	} else if (kind == 4) {
		// Glass on a dirty floor: what is under it, darker, and the light that slides off the top.
		float film = smoothstep(-0.12, 0.2, lump + broad);
		col = mix(col, vec3(0.075, 0.068, 0.054), film * 0.55);
		rough = mix(0.05, 0.55, film * 0.7);
		shine = 0.55;
		dirt *= 0.35;
	} else if (kind == 5) {
		// Chewed at the edges by damp and whatever lives here.
		vec2 on = fract(UV * vec2(4.0, 2.0));
		float rim = min(min(on.x, 1.0 - on.x), min(on.y, 1.0 - on.y) * 1.414);
		float bite = texture(noise_tex, UV * vec2(9.0, 6.4) + 0.2).r - 0.5 + 0.5 * (texture(noise_tex, UV * vec2(41.0, 29.0)).r - 0.5);
		if (rim < 0.012 + bite * 0.11) {
			discard;
		}
		vec3 sheet = texture(paper_tex, UV).rgb;
		float lum = dot(sheet, vec3(0.3, 0.59, 0.11));
		sheet = FRONT_FACING ? sheet : vec3(lum) * vec3(0.9, 0.82, 0.66);
		col = sheet * vcol.rgb * 2.0 * 0.62;
		slope = vec2(lump, broad) * 0.5;
		rough = 0.8;
		dirt = dirt * 0.8 + 0.12 * smoothstep(0.05, 0.0, rim);
	} else if (kind == 6 || kind == 7) {
		// Powder and washed-up dirt have no edge: they break up into grains that lie further and further apart.
		float out_ = wet;
		wet = 0.0;
		float hold = kind == 6 ? 1.02 - out_ * 1.0 + broad * 1.1 : 1.05 - out_;
		if (hold + lump * 1.6 + grain * 2.2 < 0.42) {
			discard;
		}
		col *= 0.85 + 1.0 * lump + 1.5 * grain;
		slope = vec2(grain * 1.8, lump * 1.4);
		dirt = kind == 6 ? 0.12 + 0.45 * out_ : 0.0;
	} else if (kind == 8) {
		rough = 0.12;
		shine = 0.5;
		dirt = 0.0;
	} else {
		// Brick: the skin of the face, raw where it broke, mortar in the pores.
		col = mix(col * (0.85 + 1.2 * lump + 1.2 * grain), vec3(0.19, 0.175, 0.142), 0.5 * smoothstep(0.02, 0.2, broad + lump));
		slope = vec2(grain, lump) * 1.6;
		dirt *= 0.7;
	}
	col = mix(max(col, vec3(0.0)), vec3(0.082, 0.071, 0.053) * (0.85 + 0.9 * lump + 0.8 * grain), clamp(dirt, 0.0, 0.8) * (0.35 + 0.65 * level));
	// Soaked it is half as bright, and slick on top.
	col *= mix(vec3(1.0), vec3(0.47, 0.44, 0.38), wet * 0.95);
	rough = mix(rough, 0.24, wet * wet * 0.75 * level);
	shine = mix(shine, 0.5, wet);
	NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4(slope.x, 0.0, slope.y, 0.0)).xyz);
	ALBEDO = col * mix(0.4, 1.0, shade);
	ROUGHNESS = clamp(rough, 0.05, 1.0);
	SPECULAR = shine;
	AO = shade;
	AO_LIGHT_AFFECT = 0.5;
	IRRADIANCE = daylight;
}
