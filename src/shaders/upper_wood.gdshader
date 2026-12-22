shader_type spatial;
// Boards, sleepers, the guard and the handrail upstairs (tools/models/upper.py).
// First UV: metres along the grain, metres across from the middle of the piece.
// Vertex colour: r a number of its own, g freshly torn wood (on the handrail: how
// polished), b how open to the light, a what it is (0 bare, 1/3 painted, 2/3 handrail).
//
// The scan is of thirteen planks side by side: each of ours shows exactly one of them.

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/hero_light.gdshaderinc"
#include "res://src/shaders/upper_sky.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D plank_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D plank_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D paint_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D moss_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform float nails = 0.45;           // a pair at every sleeper, this far apart along x; 0 = none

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
	float torn = vcol.g;
	float open = vcol.b;
	bool painted = vcol.a > 0.2 && vcol.a < 0.5;
	bool rail = vcol.a > 0.5;
	if (rail) {
		torn = 0.0;
	}
	vec3 dx = dFdx(wpos);
	vec3 dy = dFdy(wpos);
	vec2 sx = dFdx(UV);
	vec2 sy = dFdy(UV);
	vec3 t = dx * sy.y - dy * sx.y;
	t *= sign(sx.x * sy.y - sy.x * sx.y);
	t = normalize(t - n * dot(t, n) + vec3(1e-6));
	vec3 b = cross(n, t);

	float plank = floor(own * 12.99);
	// 1.62 m of scan along the grain, its planks 0.125 wide; stay clear of the seams between them.
	vec2 g = vec2(UV.x / 1.62 + own * 5.37, 0.039 + (plank + 0.5 + clamp(UV.y / 0.125, -0.5, 0.5) * 0.80) / 13.0);
	vec3 scan = texture(plank_albedo, g).rgb;
	vec2 nrg = texture(plank_normal, g).rg;
	float g_scan = grey(scan);
	float n_mid = texture(noise_tex, wpos.xz * 0.31 + wpos.y * 0.23).r;
	float n_fine = texture(noise_tex, UV * vec2(1.3, 4.0) + own * 7.1).r;
	float grain = texture(noise_tex, UV * vec2(0.9, 26.0) + own * 3.3).r;

	float fibre = texture(noise_tex, UV * vec2(1.7, 95.0) + own * 5.1).r;

	// Softwood that lost its varnish: silver over brown, every board its own age.
	vec3 col = mix(scan, vec3(g_scan) * vec3(1.02, 1.0, 0.94), 0.66) * mix(0.36, 0.78, fract(own * 7.77)) * (0.62 + 0.62 * n_mid);
	col *= 0.72 + 0.55 * smoothstep(0.30, 0.68, grain);
	float rough = 0.86;
	// Old varnish survives in the hollow along the walls, brown and crazed.
	float varnish = rail ? 0.0 : smoothstep(0.50, 0.66, n_mid * 0.7 + n_fine * 0.35) * (1.0 - torn) * (painted ? 0.0 : 1.0);
	col = mix(col, col * vec3(0.62, 0.44, 0.27), varnish * 0.75);
	rough = mix(rough, 0.55, varnish * 0.7);
	if (painted) {
		// Grey-green oil paint, gone where hands and damp had it.
		vec3 flakes = texture(paint_albedo, vec2(UV.x * 0.62 + own * 3.1, wpos.x * 0.9 + UV.y + own * 1.9)).rgb;
		float hold = smoothstep(0.085, 0.045, flakes.r - flakes.b + 0.035 * (n_fine - 0.5)) * (1.0 - torn);
		col = mix(col, vec3(0.105, 0.113, 0.096) * (0.55 + 0.6 * n_mid + 0.35 * n_fine), hold * 0.92);
		rough = mix(rough, 0.62, hold);
	}
	// Torn fibres: pale and yellow once, fifty years duller now.
	col = mix(col, mix(vec3(0.165, 0.125, 0.080), vec3(0.070, 0.058, 0.043), n_fine) * (0.25 + 1.5 * fibre), torn * 0.85);

	float up = smoothstep(0.5, 0.95, n.y);
	if (rail) {
		// Dark with the grease of hands where they ran, dull varnish below.
		float polish = vcol.g * smoothstep(0.22, 0.52, n_mid * 0.5 + n_fine * 0.5 + 0.22 * vcol.g);
		vec3 oiled = mix(vec3(0.075, 0.042, 0.022), vec3(0.150, 0.088, 0.046), smoothstep(0.30, 0.70, grain * 0.7 + g_scan)) * (0.7 + 0.8 * g_scan);
		vec3 crazed = mix(vec3(0.052, 0.036, 0.025), col * 0.75, smoothstep(0.52, 0.68, n_fine * 0.5 + grain * 0.5));
		col = mix(crazed, oiled, polish);
		rough = mix(0.72, 0.27, polish);
		nrg = mix(nrg, vec2(0.5), polish * 0.65);
		// Dust has settled on it since, and lies thickest where nobody ever held on.
		float dust = up * (0.20 + 0.55 * smoothstep(0.38, 0.66, n_mid) * (1.0 - 0.5 * vcol.g));
		col = mix(col, vec3(0.150, 0.140, 0.118), dust * 0.55);
		rough = mix(rough, 0.90, dust * 0.60);
	} else {
		// A pair of nails at each sleeper, and the black the iron bled into the grain.
		if (nails > 0.0 && up > 0.5 && !painted) {
			float along = (fract(wpos.x / nails + 0.5) - 0.5) * nails + (fract(own * 91.0) - 0.5) * 0.012;
			vec2 q = vec2(along, abs(UV.y) - 0.038 - 0.006 * fract(own * 53.0));
			float d = length(q);
			float px = length(fwidth(wpos));
			float bleed = exp(-length(q * vec2(0.45, 1.6)) / 0.010) * (0.5 + n_fine);
			col *= 1.0 - 0.75 * clamp(bleed, 0.0, 1.0);
			float head = 1.0 - smoothstep(0.0042, 0.0050 + px, d);
			col = mix(col, vec3(0.050, 0.030, 0.021) * (0.7 + 0.8 * n_fine), head);
			nrg = mix(nrg, vec2(0.5) + q * 40.0, head * 0.6);
		}
		// Where the rain comes in: black wood, then moss along the joints.
		float rain = smoothstep(2.3, 0.7, length((wpos.xz - opening.xy) / vec2(1.0, 0.85))) * step(3.0, wpos.y);
		float wet = rain * smoothstep(0.34, 0.62, n_mid + 0.25 * rain) * max(up, 0.35);
		col *= mix(1.0, 0.42, wet);
		float shut = smoothstep(0.9, 0.4, open);
		float silt = up * smoothstep(0.40, 0.66, n_mid * 0.55 + n_fine * 0.35 + 0.30 * shut);
		col = mix(col, mix(vec3(0.125, 0.112, 0.090), vec3(0.052, 0.043, 0.032), wet), silt * 0.72);
		vec3 moss = texture(moss_albedo, wpos.xz * 1.7).rgb;
		float grows = up * smoothstep(0.66, 0.78, 0.42 * n_mid + 0.30 * n_fine + 0.24 * rain + 0.22 * shut);
		col = mix(col, mix(moss, vec3(grey(moss)), 0.30) * vec3(0.27, 0.275, 0.165) * (0.45 + 1.1 * n_fine), grows * 0.9);
		rough = mix(rough, 0.95, max(silt, grows) * 0.8);
		// A skin of water stands in the hollow of the boards.
		float film = wet * smoothstep(0.50, 0.70, n_mid * 0.6 + n_fine * 0.4 + 0.10) * (1.0 - grows);
		rough = mix(rough, 0.10, film);
		nrg = mix(nrg, vec2(0.5), film * 0.7);
	}
	col *= mix(0.22, 1.0, smoothstep(0.0, 0.8, open));

	vec3 m = normal_from_rg(nrg, 1.35);
	vec3 bumped = normalize(t * m.x - b * m.y * sign(dot(b, vec3(0.0, 0.0, 1.0)) + 0.001) + n * m.z);
	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);
	ALBEDO = col;
	ROUGHNESS = rough;
	SPECULAR = 0.45;
	AO = open;
	AO_LIGHT_AFFECT = 0.5;
	vec4 light = hero_light(UV2, wpos, n, bumped);
	if (lightmapped < 0.5) {
		light.rgb += sky_through(wpos, bumped) * mix(1.0, open, 0.7);
	}
	IRRADIANCE = light;
}
