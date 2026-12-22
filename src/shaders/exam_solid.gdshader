shader_type spatial;
// Everything hard in the exam room, in one material (tools/models/exam_furniture.py).
// Vertex colour: r how open the spot is, g how far gone, b dust, a what it is made of
// in eighths: 0 enamelled steel, 1 plated steel, 2 iron, 3 rubber, 4 china, 5 dark
// glass, 6 card, 7 cloth, 8 brass. UV is in metres. The map of old paint made for the
// corridor's walls says which chip falls first, so a broken edge stays sharp close by.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D rust_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D craze_tex : repeat_enable, filter_linear_mipmap;          // r cracks, g order of falling, b chance
uniform vec3 coat = vec3(0.245, 0.237, 0.19);      // the enamel, once white
uniform float wear = 0.045;                        // more or less gone than the mesh says

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	int kind = int(COLOR.a * 8.0 + 0.5);
	vec3 up_n = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
	vec2 dx = dFdx(UV);
	vec2 dy = dFdy(UV);
	float near = clamp(1.4 - (length(dx) + length(dy)) / 0.003, 0.0, 1.0);
	float n1 = texture(noise_tex, UV * 1.3 + 0.21).r;
	float n2 = texture(noise_tex, UV * 8.7).r;
	float n3 = texture(noise_tex, UV * 43.0 + 0.4).r;
	vec2 cuv = UV / 0.27;
	vec3 cz = texture(craze_tex, cuv).rgb;
	float order = clamp(cz.g * 0.45 + smoothstep(0.28, 0.72, n2) * 0.55, 0.0, 1.0);
	// Rust starts somewhere and spreads: whole hands of it here, clean enamel there.
	float g = clamp((COLOR.g + wear) * mix(0.25, 1.75, smoothstep(0.32, 0.66, n1 * 0.7 + n2 * 0.3)), 0.0, 1.0);
	// Rust, from nearly black where it is thick to orange where it is fresh.
	vec3 rust = mix(vec3(0.03, 0.0135, 0.008), vec3(0.135, 0.052, 0.02), smoothstep(0.3, 0.68, n2 * 0.45 + n3 * 0.55));
	rust = mix(rust, vec3(0.27, 0.115, 0.032), smoothstep(0.58, 0.78, n3) * 0.45);
	float n4 = texture(noise_tex, UV * 131.0).r;
	rust *= 0.72 + 0.6 * n4;
	vec2 rn = texture(rust_normal, UV / 0.21).rg * 2.0 - 1.0;
	rn += (vec2(n4, n3) - 0.5) * 2.2 * near;
	// Runs of dirt and rust, only where they could run: a few broad ones, thin ones inside them.
	float broad = texture(noise_tex, vec2(UV.x * 4.7, UV.y * 0.31) + 0.13).r;
	float thin = texture(noise_tex, vec2(UV.x * 21.0, UV.y * 1.3)).r;
	float run = smoothstep(0.50, 0.70, broad * 0.62 + thin * 0.38) * smoothstep(0.30, 0.62, n1) * (1.0 - smoothstep(0.3, 0.8, abs(up_n.y)));
	vec3 col;
	vec2 m = vec2(0.0);
	float rough = 0.5;
	float metal = 0.0;
	float spec = 0.45;
	if (kind == 0 || kind == 1 || kind == 8) {
		float gone = kind == 0 ? g * 1.08 - 0.05 : g * 0.95 - 0.02;
		float soft = 0.012 + (length(dx) + length(dy)) * 5.0;
		float hold = smoothstep(gone - soft, gone + soft, order);
		// The lip of the enamel, felt from its slope.
		float e = 0.0045;
		float ox = texture(craze_tex, cuv + vec2(e, 0.0)).g * 0.45 + smoothstep(0.28, 0.72, n2) * 0.55;
		float oy = texture(craze_tex, cuv + vec2(0.0, e)).g * 0.45 + smoothstep(0.28, 0.72, n2) * 0.55;
		m = vec2(hold - smoothstep(gone - soft, gone + soft, ox), smoothstep(gone - soft, gone + soft, oy) - hold) * 0.7 * near;
		float weep = 1.0 - smoothstep(gone, gone + 0.30, order + (n4 - 0.5) * 0.2);
		if (kind == 0) {
			vec3 skin = coat * mix(vec3(1.0), vec3(0.86, 0.73, 0.5), smoothstep(0.3, 0.7, n1) * 0.9) * (0.70 + 0.42 * n2);
			skin *= mix(vec3(1.0), vec3(0.42, 0.36, 0.27), run * (0.35 + 0.55 * n1));      // grey runs
			skin = mix(skin, vec3(0.17, 0.082, 0.032) * (0.6 + n3), clamp(weep * weep * 0.9 + run * smoothstep(0.06, 0.35, g) * 0.75, 0.0, 1.0));
			skin *= 1.0 - 0.45 * cz.r * near;
			rough = mix(0.8, 0.36 + 0.22 * n1 + 0.25 * weep, hold);
			// Between them the grey primer, a finger wide where the enamel went last.
			float bare = smoothstep(gone - 0.10 - soft, gone - 0.10 + soft, order + (n3 - 0.5) * 0.16);
			vec3 primer = mix(vec3(0.095, 0.102, 0.098), vec3(0.155, 0.15, 0.13), n3);
			primer = mix(primer, rust, smoothstep(0.42, 0.7, n2 * 0.4 + n4 * 0.6) * 0.8);
			col = mix(mix(rust, primer, bare), skin, hold);
			spec = mix(0.25, 0.5, hold);
		} else {
			vec3 plate = kind == 1 ? vec3(0.33, 0.32, 0.3) : vec3(0.27, 0.175, 0.07);
			vec3 dull = kind == 1 ? vec3(0.13, 0.115, 0.09) : vec3(0.07, 0.048, 0.024);
			float haze = clamp(weep * 0.8 + smoothstep(0.38, 0.7, n1) * 0.55 + run * 0.3, 0.0, 1.0);
			col = mix(kind == 1 ? rust : dull * 0.7, mix(plate, dull, haze * 0.85), hold);
			metal = hold * (1.0 - haze) * 0.55;
			rough = mix(0.85, 0.24 + 0.4 * haze + 0.12 * n3, hold);
		}
		m += rn * (1.0 - hold) * 0.9 + rn * 0.06 * hold;
	} else if (kind == 2) {
		col = rust * (0.8 + 0.4 * n1);
		col = mix(col, vec3(0.075, 0.078, 0.074), smoothstep(0.55, 0.85, order) * (1.0 - g) * 0.8);
		m = rn * 1.1 + (vec2(n3, n2) - 0.5) * 0.5;
		rough = 0.78 + 0.18 * n3;
	} else if (kind == 3) {
		col = vec3(0.021, 0.02, 0.018) + 0.035 * smoothstep(0.45, 0.8, n2) * g;
		col += 0.05 * cz.r * g * near;
		m = (vec2(n3, n2) - 0.5) * 0.3;
		rough = 0.72;
		spec = 0.3;
	} else if (kind == 4) {
		// Glaze: fine cracks gone brown, and where water stood a crust of lime and iron.
		col = vec3(0.225, 0.215, 0.178) * mix(vec3(1.0), vec3(0.9, 0.84, 0.68), n1);
		col *= 1.0 - 0.55 * cz.r * near * smoothstep(0.35, 0.65, n1);
		// What water left behind: brown film everywhere, rust where it ran, sludge where it stood.
		float stain = smoothstep(0.10, 0.80, COLOR.g * (0.45 + 0.75 * n2 + 0.5 * n1) + run * 0.30 * (0.3 + n1));
		col *= mix(vec3(1.0), vec3(0.56, 0.475, 0.335), smoothstep(0.36, 0.66, n1 * 0.55 + n2 * 0.45) * 0.85);
		col = mix(col, mix(vec3(0.115, 0.075, 0.038), vec3(0.05, 0.034, 0.021), smoothstep(0.45, 0.95, g)), stain * 0.92);
		// Iron out of the pipes: orange where it ran, nearly black where it lay; and where the glaze has
		// flown off, the biscuit has drunk it all.
		float iron = smoothstep(0.30, 0.75, COLOR.g * 0.75 + (broad - 0.5) * 1.1 + (thin - 0.5) * 0.7 + (n2 - 0.5) * 0.5);
		col = mix(col, mix(vec3(0.145, 0.066, 0.024), vec3(0.052, 0.027, 0.014), smoothstep(0.45, 0.7, n2 * 0.6 + n3 * 0.4)), iron * smoothstep(0.12, 0.4, COLOR.g) * 0.9);
		float flown = 1.0 - smoothstep(COLOR.g * 0.34 - 0.035, COLOR.g * 0.34 - 0.015, order);
		col = mix(col, mix(vec3(0.075, 0.052, 0.034), vec3(0.15, 0.12, 0.085), n4), flown);
		stain = max(stain, max(iron * 0.8, flown));
		float film = smoothstep(0.35, 0.65, n2 * 0.6 + n1 * 0.4);
		rough = mix(0.14, 0.5, clamp(film * 0.6 + stain, 0.0, 1.0));
		m = (vec2(n3, n2) - 0.5) * 0.12 * (film + stain);
		spec = 0.55;
	} else if (kind == 5) {
		col = mix(vec3(0.016, 0.006, 0.0022), vec3(0.03, 0.026, 0.02), smoothstep(0.4, 0.7, n2) * 0.7);
		rough = mix(0.07, 0.45, smoothstep(0.42, 0.68, n2 * 0.7 + n1 * 0.3));
		spec = 0.7;
	} else if (kind == 6) {
		// Card and combed mortar: brown, tide-marked, soft at the edges. Wholly gone it is a brick out of the wall.
		col = mix(vec3(0.17, 0.12, 0.072), vec3(0.29, 0.22, 0.14), n2) * (0.8 + 0.4 * n3);
		float tide = smoothstep(0.46, 0.5, n1) * smoothstep(0.6, 0.5, n1);
		col = mix(col, vec3(0.075, 0.048, 0.027), tide * 0.6 + smoothstep(0.5, 1.0, g) * 0.35);
		m = (vec2(n3, n2) - 0.5) * 0.5;
		if (COLOR.g > 0.97) {
			col = mix(vec3(0.078, 0.039, 0.027), vec3(0.135, 0.075, 0.051), n2 * 0.6 + n4 * 0.4);
			col = mix(col, vec3(0.05, 0.034, 0.028), smoothstep(0.55, 0.75, n1) * 0.7);
			col = mix(col, vec3(0.165, 0.146, 0.115) * (0.7 + 0.6 * n3), smoothstep(0.52, 0.60, n1 * 0.8 + cz.g * 0.2) * 0.8);      // the mortar it lay in
			m = (vec2(n4, n3) - 0.5) * 1.0 * near;
		}
		rough = 0.95;
		spec = 0.2;
	} else {
		col = mix(vec3(0.22, 0.195, 0.14), vec3(0.3, 0.282, 0.228), n2);
		col = mix(col, vec3(0.13, 0.09, 0.05), smoothstep(0.45, 0.8, n1 * 0.6 + g * 0.45) * 0.7);
		col *= 1.0 - 0.5 * cz.r * near;
		m = (vec2(n3, n2) - 0.5) * 0.7;
		rough = 0.95;
		spec = 0.2;
	}
	// What the air has laid on it since, thinner where a draught gets at it.
	float dust = smoothstep(0.35, 0.95, up_n.y) * COLOR.b * smoothstep(0.12, 0.62, n2 * 0.55 + n3 * 0.25 + n1 * 0.45 - 0.12);
	col = mix(col, mix(vec3(0.115, 0.1, 0.075), vec3(0.2, 0.18, 0.14), n3), dust * 0.86);
	rough = mix(rough, 0.97, dust);
	metal *= 1.0 - dust;
	spec *= 1.0 - 0.6 * dust;
	m *= 1.0 - 0.5 * dust;

	float shut = COLOR.r;
	col *= mix(0.32, 1.0, smoothstep(0.08, 0.8, shut));      // dirt keeps to the corners
	vec3 n = normalize(TANGENT * m.x + BINORMAL * m.y + NORMAL);
	NORMAL = n;
	ALBEDO = col;
	ROUGHNESS = rough;
	METALLIC = metal;
	SPECULAR = spec;
	AO = shut;
	AO_LIGHT_AFFECT = 0.5;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz);
}
