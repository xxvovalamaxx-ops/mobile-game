shader_type spatial;
// Old painted plaster: peeling paint, damp rising from the floor, water streaks.
// World-space projection, so walls need no UVs.

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 paint_color : source_color = vec3(0.45, 0.49, 0.43);
uniform vec3 under_color : source_color = vec3(0.27, 0.25, 0.22);
uniform vec3 moss_color : source_color = vec3(0.10, 0.17, 0.07);
uniform float peel = 0.5;
uniform float damp = 0.6;
uniform float storey_height = 3.2;

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	vec3 an = abs(wnrm);
	bool flat_face = an.y > 0.5;
	vec2 uv = flat_face ? wpos.xz : (an.x > 0.5 ? wpos.zy : wpos.xy);
	float n_large = texture(noise_tex, uv * 0.045).r;
	float n_mid = texture(noise_tex, uv * 0.17 + vec2(0.37, 0.11)).r;
	float n_fine = texture(noise_tex, uv * 0.9 + vec2(0.71, 0.53)).r;

	// Paint comes away in ragged patches; the curled edge throws a thin shadow.
	float n_det = texture(noise_tex, uv * 0.47 + vec2(0.13, 0.67)).r;
	float v = n_mid * 0.5 + n_large * 0.28 + n_det * 0.22 + (peel - 0.5) * 0.3;
	float peel_mask = smoothstep(0.572, 0.584, v);
	float lip = smoothstep(0.545, 0.572, v) * (1.0 - peel_mask);
	vec3 paint = paint_color * (0.84 + 0.32 * n_fine) * (1.0 - 0.3 * lip);
	// Hairline cracks in the paint that is still holding on.
	float crack = texture(noise_tex, uv * 1.9 + vec2(0.31, 0.77)).r;
	paint *= 1.0 - 0.22 * smoothstep(0.492, 0.5, crack) * (1.0 - smoothstep(0.5, 0.508, crack));
	vec3 under = under_color * (0.75 + 0.5 * n_fine);
	vec3 col = mix(paint, under, peel_mask);

	float wet = 0.0;
	if (!flat_face) {
		float h = mod(wpos.y + 0.001, storey_height);
		float low = smoothstep(1.5, 0.0, h) * (0.45 + 0.9 * n_large);
		float high = smoothstep(storey_height - 0.9, storey_height - 0.15, h) * 0.45;
		float streak = texture(noise_tex, vec2(uv.x * 0.55, uv.y * 0.035) + vec2(0.2)).r;
		float streaks = smoothstep(0.56, 0.8, streak) * 0.7;
		wet = clamp((low + high) * damp + streaks * damp * 0.6, 0.0, 1.0);
		col *= mix(1.0, 0.62, streaks * damp);
	} else {
		wet = smoothstep(0.5, 0.75, n_large) * damp * 0.8;
	}
	col = mix(col, moss_color * (0.5 + n_fine), wet * 0.8);

	ALBEDO = col;
	ROUGHNESS = mix(0.95, 0.6, wet);
	SPECULAR = 0.3;
}
