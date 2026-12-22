shader_type spatial;
// Concrete, plaster and the paint that still clings to it, upstairs (tools/models/upper.py).
// Kin of hero_ceiling.gdshader, so the slab looks the same from both storeys.
//
// Vertex colour: r a number of its own for every piece, g how freshly broken,
// b how open to the room, a what it is (0 plaster, 1/3 paint, 2/3 concrete).

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/hero_light.gdshaderinc"
#include "res://src/shaders/upper_sky.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D base_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D base_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D skin_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D skin_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D broken_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;    // stones in paste, half a metre of it
uniform sampler2D broken_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D moss_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(0.86, 0.862, 0.825);
uniform vec3 skin_tint : source_color = vec3(0.92, 0.915, 0.84);
uniform float tex_size = 1.5;
uniform float moss_amount = 1.0;
uniform float grime = 0.0;            // how much of the broken faces the years have dirtied over
uniform float tread = 0.0;            // 1 on the stairs: feet have polished the middle of the steps

varying vec3 wpos;
varying vec3 wnrm;
varying vec3 opos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
	opos = VERTEX;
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
	bool painted = kind > 0.2 && kind < 0.5;
	bool concrete = kind > 0.5;
	vec2 uv;
	vec3 t;
	vec3 b;
	planar_frame(n, wpos, uv, t, b);
	float n_mid = texture(noise_tex, uv * 0.31 + own * 3.7).r;
	float n_fine = texture(noise_tex, uv * 2.3 + vec2(0.71, 0.53)).r;
	// Each plate shows its own piece of the scan, turned its own way.
	float turn = own * 6.28318;
	mat2 spin = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn)));
	vec2 tuv = spin * uv / tex_size + vec2(own * 7.31, own * 3.17);
	vec4 age = hero_age(UV2);

	bool stony = concrete && raw > 0.35;
	vec2 buv = stony ? uv / 0.48 : tuv;
	vec2 bdx = stony ? dFdx(uv) / 0.48 : dFdx(tuv);
	vec2 bdy = stony ? dFdy(uv) / 0.48 : dFdy(tuv);
	vec3 bare = stony ? textureGrad(broken_albedo, buv, bdx, bdy).rgb : textureGrad(base_albedo, buv, bdx, bdy).rgb;
	vec2 nrg = stony ? textureGrad(broken_normal, buv, bdx, bdy).rg : textureGrad(base_normal, buv, bdx, bdy).rg;
	float rough = 0.93;
	float strength = 1.25;
	vec3 rubble = bare * (0.78 + 0.5 * n_mid) * (1.0 - grime * (0.45 + 0.55 * smoothstep(0.62, 0.35, n_fine)));
	bare = mix(bare, vec3(grey(bare)), 0.62) * tint;
	vec3 col = bare;
	float hold = 0.0;
	if (painted) {
		vec3 kept = texture(skin_albedo, tuv * 0.83 + 0.37).rgb;
		hold = smoothstep(0.17, 0.25, grey(kept) * 0.55 + 0.42 * n_fine + 0.05) * (1.0 - raw);
		kept = mix(vec3(0.27), mix(vec3(grey(kept)), kept, 0.22), 0.42) * skin_tint;
		col = mix(bare, kept, hold);
		nrg = mix(nrg, texture(skin_normal, tuv * 0.83 + 0.37).rg, hold);
		rough = mix(0.93, 0.70, hold);
		strength = mix(1.25, 0.75, hold);
	}
	// A broken face. Plaster crumbles to chalk and sand; concrete is stones in a grey paste.
	vec3 chalk = mix(vec3(0.27, 0.255, 0.215), vec3(0.13, 0.12, 0.10), smoothstep(0.30, 0.70, n_fine)) * (0.6 + 0.9 * grey(bare));
	col = mix(col, stony ? rubble : chalk, stony ? smoothstep(0.35, 0.6, raw) : raw * 0.9);
	col *= 0.82 + 0.36 * own;
	// Up at the hole every broken edge has fifty years of soot and rain on it; clean chalk would shine like wire.
	col *= mix(1.0, concrete ? 0.66 : 0.34, raw * smoothstep(5.6, 6.1, wpos.y));

	if (tread > 0.0) {
		bool step_ = concrete && raw < 0.9;
		col *= concrete ? (stony ? 0.72 : 0.62) : 0.52;
		// Both sides of every step and the band up the walls were painted once a year; the middle was left to the feet.
		float side = concrete ? smoothstep(0.52, 0.60, abs(wpos.x - 7.0) + 0.06 * (n_mid - 0.5)) : (painted ? 1.0 : 0.0) * step(0.89, abs(wpos.x - 7.0));
		float coat = side * smoothstep(0.42, 0.49, n_mid * 0.45 + n_fine * 0.42 + 0.20 * grey(bare) + 0.08 * (1.0 - n.y)) * (1.0 - raw) * smoothstep(0.2, 0.7, open);
		col = mix(col, vec3(0.062, 0.067, 0.056) * (0.6 + 0.7 * n_mid + 0.4 * n_fine), coat * 0.92);
		rough = mix(rough, 0.55, coat);
		strength = mix(strength, 0.7, coat);
		// Water has come down the middle of the flight every winter: a clean pale thread, dark and green at its banks.
		float bend = 7.02 + 0.13 * sin(wpos.y * 2.3 + 1.0) + 0.10 * (texture(noise_tex, vec2(wpos.y * 0.21, 0.37)).r - 0.5);
		float off = abs(wpos.x - bend) + 0.10 * (n_fine - 0.5);
		float run = step_ ? smoothstep(0.20, 0.10, off) : 0.0;
		float bank = step_ ? smoothstep(0.40, 0.24, off) * (1.0 - run) : 0.0;
		col = mix(col, col * vec3(0.46, 0.44, 0.36), bank * 0.85 + run * 0.5);
		col = mix(col, vec3(0.034, 0.038, 0.016) * (0.5 + n_fine), bank * smoothstep(0.45, 0.62, n_fine) * 0.8);
		rough = mix(rough, 0.24, run * 0.85);
		strength = mix(strength, 0.6, run);
	}

	// Rain comes in under the hole in the roof and runs from there.
	float rain = smoothstep(2.6, 0.6, length((wpos.xz - opening.xy) / vec2(1.0, 0.85))) * step(3.0, wpos.y);
	float damp = max(age.x, smoothstep(0.42, 0.80, n_mid + 0.30 * rain) * (0.45 + 0.55 * rain));
	float ragged = damp + (n_fine - 0.5) * 0.14;
	float tide = smoothstep(0.17, 0.25, ragged) * smoothstep(0.38, 0.27, ragged);
	col = mix(col, col * vec3(0.72, 0.62, 0.46), tide * 0.6);
	col *= mix(vec3(1.0), vec3(0.50, 0.49, 0.44), smoothstep(0.30, 0.85, ragged));
	float mould = smoothstep(0.72, 1.0, damp * 0.55 + n_fine * 0.75) * step(n.y, 0.4);
	col = mix(col, vec3(0.024, 0.026, 0.021), mould * 0.6);
	// Dirt keeps to creases and lies on whatever faces up, except where feet took it away.
	float crease = smoothstep(0.85, 0.30, open);
	col *= 1.0 - (stony ? 0.50 : 0.62) * crease;
	float flat_up = smoothstep(0.55, 0.95, n.y);
	float walked = tread * exp(-pow((wpos.x - 7.02) / 0.52, 2.0)) * flat_up;
	vec3 silt = mix(vec3(0.115, 0.102, 0.080), vec3(0.060, 0.050, 0.037), smoothstep(0.35, 0.65, n_fine * 0.6 + n_mid * 0.4));
	float dirt = flat_up * smoothstep(0.30, 0.75, 0.30 + 0.25 * tread + 0.55 * n_mid + 0.35 * crease - 0.52 * walked);
	col = mix(col, silt * (0.8 + 0.5 * grey(bare)), dirt * (stony ? 0.45 : 0.80));
	col = mix(col, col * 1.22, walked * (1.0 - dirt));
	rough = mix(rough, 0.58, walked * (1.0 - dirt) * (0.4 + 0.6 * n_fine));
	// Moss on ledges and in corners where there is both rain and light.
	vec3 moss = texture(moss_albedo, uv * 1.7).rgb;
	float grows = smoothstep(0.60, 0.72, 0.45 * n_mid + 0.30 * n_fine + 0.18 * crease + 0.42 * rain * (0.35 + 0.65 * max(n.y, 0.0)) + age.z * 0.4 + 0.10 * max(n.y, 0.0)) * moss_amount * (1.0 - walked);
	col = mix(col, mix(moss, vec3(grey(moss)), 0.30) * vec3(0.27, 0.275, 0.165) * (0.45 + 1.1 * n_fine), grows * 0.88);
	strength = mix(strength, 1.7, grows);
	// Whatever has lain here for fifty years has the grey of its own dust on it, and the damp of the boards below.
	col *= mix(0.62, 1.0, smoothstep(0.30, 0.62, n_mid * 0.6 + n_fine * 0.4)) * (n.y < -0.5 ? 1.0 : 0.86);
	// Lime has run out of the cracks and dried on the way down.
	float lime = smoothstep(0.66, 0.78, texture(noise_tex, vec2((wpos.x + wpos.z) * 1.9, wpos.y * 0.5)).r) * (1.0 - abs(n.y));
	col = mix(col, vec3(0.30, 0.295, 0.27), lime * mix(0.35, 0.10, tread));

	vec3 m = normal_from_rg(nrg, strength);
	vec3 bumped = normalize(t * m.x + b * m.y + n * m.z);
	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);
	ALBEDO = col;
	float wet = rain * smoothstep(0.45, 0.75, n_mid + 0.25 * crease) * (1.0 - grows);
	ROUGHNESS = mix(rough, 0.30, wet * 0.8);
	SPECULAR = 0.35;
	AO = open;
	AO_LIGHT_AFFECT = 0.6;
	vec4 light = hero_light(UV2, wpos, n, bumped);
	if (lightmapped < 0.5) {
		light.rgb += sky_through(wpos, bumped) * mix(1.0, open, 0.7);
	}
	IRRADIANCE = light;
}
