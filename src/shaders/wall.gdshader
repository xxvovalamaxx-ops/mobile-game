shader_type spatial;
// Scanned plaster for walls and ceilings, projected in world space so nothing
// needs UVs. The sound plaster is one scan; where the damp got in, a second
// scan of plaster that has blown and fallen away shows through. On top: the
// ghost of a painted band along the lower wall, streaks, algae, and the dark
// that gathers where wall meets floor.

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/shell_light.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D base_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D base_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D base_arm : hint_default_white, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D paint_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;   // the damaged scan
uniform sampler2D paint_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D moss_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 tint : source_color = vec3(1.0);
uniform vec3 paint_tint : source_color = vec3(1.0);   // colour of the painted band
uniform float tex_size = 2.4;        // metres covered by one tile of the scan
uniform float dado = 1.25;           // height of the painted band; 0 = none
uniform float peel = 0.5;            // how much of the wall has lost its skin
uniform float damp = 0.6;
uniform float storey_height = 3.2;
uniform float normal_strength = 1.0;
uniform float fade = 0.55;            // how far the paint has bleached towards grey
uniform float relief = 0.007;         // metres the sound plaster stands proud of the broken
uniform float paper = 0.0;            // wallpaper: how strong its small printed pattern still is
uniform vec3 paper_tint : source_color = vec3(0.5, 0.42, 0.28);
uniform bool indoors = true;         // false: the street side, lit by the sun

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
	vec2 tuv = uv / tex_size;

	vec3 sound = texture(base_albedo, tuv).rgb;
	sound = mix(sound, vec3(dot(sound, vec3(0.3, 0.59, 0.11))), fade) * tint;
	if (paper > 0.0) {
		// A printed paper of the sixties: thin stripes with a sprig between them,
		// bleached in patches, hung in strips whose seams have started to lift.
		vec2 cell = vec2(uv.x / 0.105, uv.y / 0.15);
		cell.y += 0.5 * mod(floor(cell.x), 2.0);
		vec2 q = (fract(cell) - 0.5) * vec2(0.105, 0.15);
		float petal = 0.016 + 0.006 * cos(atan(q.y, q.x) * 5.0);
		float soft = max(fwidth(wpos.x) + fwidth(wpos.y) + fwidth(wpos.z), 0.0008);
		float sprig = 1.0 - smoothstep(petal - soft, petal + soft, length(q));
		sprig = max(sprig, (1.0 - smoothstep(0.0016, 0.0016 + soft, abs(q.x))) * step(q.y, 0.05) * step(0.0, q.y));
		float line = 1.0 - smoothstep(0.0022, 0.0022 + soft, 0.0525 - abs(q.x));
		float seam = abs(fract(uv.x / 0.53) - 0.5) * 0.53;
		float kept = paper * (0.55 + 0.5 * texture(noise_tex, uv * 0.13 + vec2(0.17, 0.63)).r) * (1.0 - smoothstep(0.01, 0.04, soft));
		sound = mix(sound, sound * paper_tint * 1.5, max(sprig, line * 0.6) * kept);
		sound *= 1.0 - 0.35 * smoothstep(0.004, 0.0, 0.265 - seam);
	}
	vec2 nrg = texture(base_normal, tuv).rg;
	vec3 arm = texture(base_arm, tuv).rgb;
	float rough = arm.g;

	float n_large = texture(noise_tex, uv * 0.04).r;
	float n_mid = texture(noise_tex, uv * 0.21 + vec2(0.37, 0.11)).r;
	float n_fine = texture(noise_tex, uv * 1.3 + vec2(0.71, 0.53)).r;

	bool upright = abs(n.y) < 0.5;
	float h = mod(wpos.y + 0.001, storey_height);
	float low = upright ? smoothstep(1.6, 0.0, h) : 0.0;
	float high = upright ? smoothstep(storey_height - 1.1, storey_height - 0.15, h) : 0.35;

	// Indoors the damage has causes: tools/bake/age.py followed the rain in and
	// wrote down where it ran. x water, y plaster lost, z growth, w dust.
	bool aged = indoors && light_levels.w > 0.5;
	vec4 age = aged ? textureLod(shell_age, UV2, 0.0) : vec4(0.0);

	// Blown plaster: in patches, more of it low down and under the ceiling.
	vec3 hurt = texture(paint_albedo, tuv * 0.9 + vec2(0.31, 0.17)).rgb;
	float hurt_lum = dot(hurt, vec3(0.33));
	float patch_mask = n_large * 0.62 + n_mid * 0.3 + n_fine * 0.08 + (low * 0.2 + high * 0.14) + (peel - 0.5) * 0.3;
	if (aged) {
		// Sound where it stayed dry, gone where water ran, ragged in between.
		patch_mask = (n_large * 0.3 + n_mid * 0.45 + n_fine * 0.25) * 0.86 + age.y * 0.42 + (peel - 0.5) * 0.12;
	}
	float broken = smoothstep(0.56, 0.6, patch_mask + (0.5 - hurt_lum) * 0.22);
	hurt = mix(hurt, vec3(hurt_lum), 0.35);
	vec3 col = mix(sound, hurt * tint * 0.8, broken);
	// Dirt sits in the step where the plaster ends, and its edge is freshly pale.
	float lip = broken * (1.0 - broken) * 4.0;
	col *= 1.0 - 0.45 * lip * smoothstep(0.35, 0.65, broken);
	col *= 1.0 + 0.35 * lip * smoothstep(0.65, 0.35, broken);
	nrg = mix(nrg, texture(paint_normal, tuv * 0.9 + vec2(0.31, 0.17)).rg, broken);

	float wet = 0.0;
	float shade = 1.0;
	if (upright) {
		if (dado > 0.0) {
			// What is left of the oil paint on the lower wall.
			float band = smoothstep(dado + 0.01, dado - 0.01, h + (n_fine - 0.5) * 0.025);
			float held = band * (1.0 - broken) * smoothstep(0.3, 0.42, n_mid * 0.6 + n_fine * 0.4 + 0.12);
			col = mix(col, col * paint_tint * 1.5, held * 0.85);
			rough = mix(rough, 0.55, held * 0.6);
			// A grubby line where hands and trolleys rubbed along the band.
			col *= 1.0 - 0.2 * smoothstep(0.1, 0.0, abs(h - dado + 0.08)) * band;
		}
		float streak = texture(noise_tex, vec2(uv.x * 0.6, uv.y * 0.03) + vec2(0.2)).r;
		float streaks = 0.6 * smoothstep(0.58, 0.8, streak + (n_fine - 0.5) * 0.12) * smoothstep(0.2, 1.4, storey_height - h + n_mid);
		streaks = aged ? smoothstep(0.25, 0.9, age.x + (streak - 0.5) * 0.5) : streaks;
		wet = clamp((low * (0.5 + 0.8 * n_mid) + high * 0.45) * damp + streaks * damp * 0.5, 0.0, 1.0);
		col *= mix(1.0, 0.62, streaks * damp);
		// Rooms are darkest where wall meets floor and ceiling.
		shade = mix(0.45, 1.0, smoothstep(0.0, 0.5, h)) * mix(0.7, 1.0, smoothstep(0.0, 0.55, storey_height - 0.2 - h));
	} else {
		wet = smoothstep(0.45, 0.75, n_large) * damp * 0.8;
	}

	if (aged) {
		wet = clamp(age.x * (0.75 + 0.5 * n_mid), 0.0, 1.0);
		// Minerals and rust the water carried and left behind at its edges.
		float tide = smoothstep(0.1, 0.28, age.x) * smoothstep(0.62, 0.3, age.x);
		col = mix(col, col * vec3(1.0, 0.8, 0.52), tide * (0.35 + 0.5 * n_mid));
		col = mix(col, vec3(dot(col, vec3(0.333))) * vec3(1.05, 1.0, 0.9), age.w * 0.3);
	}
	col *= mix(1.0, 0.6, wet * 0.8);
	// Algae follows the wet; moss takes hold in the broken plaster and the corners.
	float algae = smoothstep(0.5, 0.85, wet * (0.5 + 0.9 * n_mid) + (n_fine - 0.5) * 0.3 + broken * 0.12);
	algae = aged ? smoothstep(0.3, 0.62, age.z * 0.9 + (n_fine - 0.5) * 0.45 + (n_mid - 0.5) * 0.4 + broken * 0.06) : algae;
	vec3 moss = texture(moss_albedo, tuv * 2.1).rgb;
	col = mix(col, moss * vec3(0.42, 0.46, 0.3), algae * 0.85);

	vec3 m = normal_from_rg(nrg, normal_strength);
	vec3 bumped = normalize(t * m.x + b * m.y + n * m.z);
	// The step itself: tilt the surface by the slope of the broken edge.
	float height = -broken * relief;
	vec3 px = dFdx(wpos);
	vec3 py = dFdy(wpos);
	vec3 r1 = cross(py, n);
	vec3 r2 = cross(n, px);
	float det = dot(px, r1);
	vec3 slope = sign(det) * (dFdx(height) * r1 + dFdy(height) * r2) / max(abs(det), 1e-7);
	slope *= min(1.0, 1.6 / max(length(slope), 1e-4));
	slope *= 1.0 - smoothstep(0.003, 0.012, length(fwidth(wpos)));     // far off it would only sparkle
	bumped = normalize(bumped - slope);
	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);
	ALBEDO = col * shade;
	ROUGHNESS = mix(rough, 0.4, wet * 0.6);
	AO = arm.r * shade;
	AO_LIGHT_AFFECT = 0.55;
	SPECULAR = 0.4;
	IRRADIANCE = indoors ? shell_light_at(UV2, n, bumped) + vec4(torch_light_at(wpos, bumped), 0.0) : vec4(0.0);
}
