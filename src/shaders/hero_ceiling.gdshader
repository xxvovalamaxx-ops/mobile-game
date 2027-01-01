shader_type spatial;
// The corridor's lid (src/world/hero_ceiling.gd, tools/models/corridor_ceiling.py):
// plaster, what paint still clings to it, the concrete of the beams, brick, and
// the timber above. The mesh carries the shape; this gives it its surface.
//
// Vertex colour: r a number of its own for every plate, g how freshly broken,
// b how open to the room, a what it is (0 plaster, 1/3 paint, 2/3 concrete, 1 brick).

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/hero_light.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D marks_tex : repeat_disable, filter_linear_mipmap_anisotropic;    // r water, g distance to a hairline, b grime
uniform sampler2D base_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D base_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D skin_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D skin_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D broken_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;    // stones in paste, half a metre of it
uniform sampler2D broken_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D moss_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 tint : source_color = vec3(1.0);
uniform vec3 skin_tint : source_color = vec3(1.0);
uniform float tex_size = 1.5;
uniform bool timber = false;          // the first UV is metres along and across the grain
uniform vec4 lid = vec4(0.0, 4.55, 16.0, 3.5);      // where the map of marks lies: x, z, length, width
uniform bool buried = false;          // the fallen wing: soaked through, and lit by nothing but the torch
uniform bool loose = false;           // a plate of paint that hangs: the map knows the water in it, but not its edges
// Until the light is baked: the sky over the broken roof as one large lamp (its middle and
// half its size), and the opening it reaches this mesh through (x, z, half length, half width).
uniform vec3 sky_at = vec3(7.9, 6.42, 6.3);
uniform vec2 sky_half = vec2(0.9, 0.9);
uniform vec4 opening = vec4(7.85, 6.3, 0.55, 0.42);
uniform vec3 sky_color : source_color = vec3(0.8, 0.92, 1.0);
uniform float sky_power = 0.0;

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

float grey(vec3 c) {
	return dot(c, vec3(0.3, 0.59, 0.11));
}

void fragment() {
	vec4 vcol = clamp(COLOR, 0.0, 1.0);      // on a sliver seen edge-on the card overshoots: white dashes
	vec3 n = normalize(wnrm);
	float own = vcol.r;
	float raw = vcol.g;
	float open = vcol.b;
	float kind = vcol.a;
	vec2 uv;
	vec3 t;
	vec3 b;
	// Rubble bends its normals round its corners: what the scan is laid on is the face itself.
	planar_frame(buried ? cross(dFdx(wpos), dFdy(wpos)) : n, wpos, uv, t, b);
	float n_mid = texture(noise_tex, uv * 0.31 + own * 3.7).r;
	float n_fine = texture(noise_tex, uv * 2.3 + vec2(0.71, 0.53)).r;
	float px = length(fwidth(wpos));
	vec3 col;
	vec2 nrg;
	float rough = 0.92;
	float strength = 1.0;
	float wet = 0.0;
	float shade = open;
	float wet_in = 0.0;

	if (timber) {
		vec2 g = (UV + vec2(own * 5.3, own * 2.9)) / 1.3;
		vec3 dx = dFdx(wpos);
		vec3 dy = dFdy(wpos);
		vec2 sx = dFdx(UV);
		vec2 sy = dFdy(UV);
		t = normalize(dx * sy.y - dy * sx.y + vec3(1e-6));
		t = normalize(t - n * dot(t, n));
		b = cross(n, t);
		vec3 scan = texture(base_albedo, g).rgb;
		nrg = texture(base_normal, g).rg;
		// Old softwood that has been wet and dried many times: grey over brown.
		col = mix(scan, vec3(grey(scan)), 0.62) * tint * (0.6 + 0.8 * n_mid) * (0.75 + 0.5 * own);
		wet = smoothstep(0.45, 0.8, n_mid + 0.2 * (own - 0.5)) * 0.5;
	} else {
		// Every plate shows its own piece of the scan, turned its own way.
		float turn = own * 6.28318;
		mat2 spin = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn)));
		vec2 tuv = spin * uv / tex_size + vec2(own * 7.31, own * 3.17);
		bool painted = kind > 0.2 && kind < 0.5;
		bool concrete = kind > 0.5 && kind < 0.85;
		bool brick = kind > 0.85;
		bool above = kind < 0.5 && wpos.y > 2.9 && !buried;
		vec4 marks = above ? texture(marks_tex, (wpos.xz - lid.xy) / lid.zw) : vec4(smoothstep(0.42, 0.8, n_mid) * 0.8, 1.0, 0.25 + 0.4 * n_fine, 0.0);
		if (buried) {
			marks = vec4(0.12 + 0.58 * smoothstep(0.38, 0.62, n_mid), 1.0, 0.30 + 0.45 * n_fine, 0.0);
		}
		if (loose) {
			marks = vec4(marks.r * 0.8, 1.0, 0.10 + 0.25 * n_fine, 1.0);
		}
		vec4 age = hero_age(UV2);

		// A broken face of concrete shows its stones; everything else the plain scan. One or the other is read.
		bool stony = concrete && raw > 0.35;
		vec2 buv = stony ? uv / 0.48 : tuv;
		vec2 bdx = stony ? dFdx(uv) / 0.48 : dFdx(tuv);
		vec2 bdy = stony ? dFdy(uv) / 0.48 : dFdy(tuv);
		vec3 bare = stony ? textureGrad(broken_albedo, buv, bdx, bdy).rgb : textureGrad(base_albedo, buv, bdx, bdy).rgb;
		// Only a plate that was painted, or concrete with islands of paint on it, reads the scan of the paint. A plate is all one or the other.
		vec3 kept = painted || concrete ? texture(skin_albedo, tuv * 0.83 + 0.37).rgb : vec3(0.0);
		vec2 bare_n = stony ? textureGrad(broken_normal, buv, bdx, bdy).rg : textureGrad(base_normal, buv, bdx, bdy).rg;
		vec2 kept_n = painted || concrete ? texture(skin_normal, tuv * 0.83 + 0.37).rg : vec2(0.5);
		// Paint on a painted plate has worn through in freckles; on concrete it survives in islands.
		float hold = painted ? smoothstep(0.17, 0.25, grey(kept) * 0.55 + 0.42 * n_fine + 0.06 - 0.12 * marks.r) : 0.0;
		hold = concrete ? smoothstep(0.50, 0.55, n_mid * 0.75 + n_fine * 0.25 + 0.10 * (grey(kept) - 0.4)) * 0.9 : hold;
		hold *= 1.0 - raw;
		vec3 rubble = bare * (0.78 + 0.5 * n_mid);
		bare = mix(bare, vec3(grey(bare)), 0.62) * tint;
		// The paint is one coat somebody rolled on: quieter than the scan of it.
		kept = mix(vec3(grey(kept)), kept, 0.22);
		kept = mix(vec3(0.27), kept, 0.42) * skin_tint;
		col = mix(bare, kept, hold);
		nrg = mix(bare_n, kept_n, hold);
		if (brick) {
			// Under fifty years of dust and the smears of its own mortar.
			vec3 clay = mix(vec3(0.105, 0.058, 0.040), vec3(0.155, 0.098, 0.072), own);
			col = mix(clay, vec3(0.17, 0.16, 0.14), smoothstep(0.38, 0.72, n_mid * 0.6 + n_fine * 0.5)) * (0.5 + 1.6 * grey(bare));
		}
		// A broken face. Plaster crumbles to chalk and sand; concrete is stones in a grey paste.
		vec3 chalk = mix(vec3(0.27, 0.255, 0.215), vec3(0.13, 0.12, 0.10), smoothstep(0.30, 0.70, n_fine)) * (0.6 + 0.9 * grey(bare));
		col = mix(col, stony ? rubble : chalk, stony ? smoothstep(0.35, 0.6, raw) : raw * (brick ? 0.3 : 0.9));
		col *= 0.82 + 0.36 * own;
		if (stony) {
			// Damp stays in the creases; moss sits on the lips where light and rain reach.
			float crease = smoothstep(0.85, 0.35, open);
			col *= 1.0 - 0.52 * crease;
			wet_in = crease * 0.7;
			float lip = smoothstep(0.05, 0.55, n.y + 0.35 * (n_mid - 0.5)) * smoothstep(0.40, 0.58, n_mid * 0.5 + n_fine * 0.5);
			col = mix(col, vec3(0.040, 0.050, 0.018) * (0.5 + 1.2 * n_fine), lip * (buried ? 0.0 : 0.9));      // but none where it is always dark
			// Lime has run out of it and dried on the way down.
			float lime = smoothstep(0.66, 0.78, texture(noise_tex, vec2((wpos.x + wpos.z) * 1.9, wpos.y * 0.5)).r);
			col = mix(col, vec3(0.30, 0.295, 0.27), lime * 0.35);
		}
		if (above) {
			// Dirt has gathered in the step under the edge of the paint, and the edge itself has yellowed.
			float from_paint = (marks.a - 0.5) * 0.08;
			col *= 1.0 - 0.45 * (1.0 - hold) * smoothstep(-0.016, -0.001, from_paint) * (1.0 - raw);
			col = mix(col, col * vec3(0.80, 0.74, 0.60), hold * smoothstep(0.026, 0.004, from_paint));
		}

		// Water: a dark heart, and at its edge the faint brown line where it kept drying.
		wet = max(max(marks.r, age.x), 0.0);
		float ragged = wet + (n_fine - 0.5) * 0.14 + (n_mid - 0.5) * 0.16;
		float tide = smoothstep(0.17, 0.25, ragged) * smoothstep(0.38, 0.27, ragged) + 0.5 * smoothstep(0.52, 0.58, ragged) * smoothstep(0.68, 0.59, ragged);
		col = mix(col, col * vec3(0.72, 0.62, 0.46), tide * 0.65);
		col *= mix(vec3(1.0), vec3(0.52, 0.51, 0.45), smoothstep(0.30, 0.85, ragged));
		// Mould in the damp, in dots that run together; green where it has the light.
		float mould = smoothstep(0.74, 1.02, wet * 0.55 + n_fine * 0.75 + marks.b * 0.10);
		col = mix(col, vec3(0.024, 0.026, 0.021), mould * 0.62);
		float rising = above ? 0.0 : 0.30 * smoothstep(1.3, 0.1, wpos.y);       // damp comes up out of the floor
		float green = smoothstep(0.66, 0.90, wet * 0.6 + n_mid * 0.6 + age.z * 0.5 + rising) * (1.0 - raw * 0.35) * (buried ? 0.08 : 1.0);
		vec3 moss = texture(moss_albedo, uv * 1.7).rgb;
		col = mix(col, mix(moss, vec3(grey(moss)), 0.35) * vec3(0.46, 0.46, 0.33), green * 0.55);
		// Hairlines: half a millimetre to a millimetre and a half, wider than a pixel or gone;
		// and the grime that every crack draws in along both its sides.
		float line = marks.g * 0.04;
		float width = 0.0005 + 0.0012 * n_mid;
		float hair = (1.0 - smoothstep(width, width + max(px * 0.8, 0.0012), line)) * min(1.0, width * 2.5 / max(px, 0.0008));
		float sooty = smoothstep(0.013, 0.0, line + (n_fine - 0.5) * 0.010);
		col *= 1.0 - (0.62 * hair + 0.42 * sooty * (1.0 - hair)) * (1.0 - raw);
		shade *= 1.0 - 0.60 * marks.b * marks.b;
		col *= mix(vec3(1.0), vec3(0.60, 0.59, 0.55), marks.b * 0.75);
		rough = mix(0.93, 0.70, hold);
		strength = mix(1.25, 0.75, hold);
		strength = stony ? 1.25 : strength;
	}

	vec3 m = normal_from_rg(nrg, strength);
	vec3 bumped = normalize(t * m.x + b * m.y + n * m.z);
	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);
	ALBEDO = col;
	ROUGHNESS = buried ? mix(rough, 0.30, clamp(0.25 + wet * 0.75 + 0.25 * n.y, 0.0, 0.9)) : mix(rough, 0.42, max(wet * 0.5, wet_in));
	SPECULAR = buried ? 0.5 : 0.35;
	AO = shade;
	AO_LIGHT_AFFECT = 0.6;

	vec4 light = buried ? buried_light_at(wpos, bumped) : hero_light(UV2, wpos, n, bumped);
	if (buried) {
		RADIANCE = vec4(light.rgb * 0.5, 1.0);      // and no sky in its puddles
	}
	if (sky_power > 0.0 && lightmapped < 0.5) {
		vec3 near = vec3(clamp(wpos.x, sky_at.x - sky_half.x, sky_at.x + sky_half.x), sky_at.y, clamp(wpos.z, sky_at.z - sky_half.y, sky_at.z + sky_half.y));
		vec3 to = near - wpos;
		float past = length(max(abs(wpos.xz - opening.xy) - opening.zw, vec2(0.0)));
		float size = 4.0 * sky_half.x * sky_half.y;
		float lit = max(dot(bumped, normalize(to)), 0.0) * size / (size + 3.14 * dot(to, to)) * smoothstep(0.42, 0.10, past);
		// And what the lit dust and the wet floor below throw back up.
		float halo = 0.012 * exp(-past * 1.7) * (0.6 - 0.4 * bumped.y);
		light.rgb += sky_color * (sky_power * (lit + halo)) * mix(1.0, shade, 0.7);
	}
	IRRADIANCE = light;
}
