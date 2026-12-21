shader_type spatial;
// Cracked tile or slab floor with dirt, moss and standing water.
// Puddles are passed in as ellipses so wet patches line up with gameplay zones.

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 tile_a : source_color = vec3(0.36, 0.37, 0.33);
uniform vec3 tile_b : source_color = vec3(0.27, 0.29, 0.26);
uniform vec3 grout_color : source_color = vec3(0.07, 0.07, 0.06);
uniform vec3 moss_color : source_color = vec3(0.09, 0.15, 0.06);
uniform float tile_size = 0.4;
uniform float moss_amount = 0.5;
uniform float wet_amount = 0.6;
uniform vec4 puddles[4];   // x, z, radius x, radius z (radius 0 = unused)

varying vec3 wpos;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uv = wpos.xz / tile_size;
	vec2 id = floor(uv);
	vec2 f = fract(uv);
	float edge = min(min(f.x, 1.0 - f.x), min(f.y, 1.0 - f.y));
	float grout = 1.0 - smoothstep(0.0, 0.03, edge);
	float n_large = texture(noise_tex, wpos.xz * 0.06).r;
	float n_fine = texture(noise_tex, wpos.xz * 0.55 + vec2(0.3, 0.6)).r;
	float n_wet = texture(noise_tex, wpos.xz * 0.11 + vec2(0.71, 0.13)).r;

	vec3 tile = mix(tile_a, tile_b, hash(id)) * (0.75 + 0.5 * n_fine);
	float missing = step(0.94, hash(id + vec2(7.3, 1.9)));
	// A dark crack wandering across some tiles.
	float crack_line = abs(f.x - 0.5 - (n_fine - 0.5) * 0.9);
	float crack = step(0.8, hash(id + vec2(2.1, 9.4))) * (1.0 - smoothstep(0.0, 0.025, crack_line));
	vec3 col = mix(tile, grout_color, max(max(grout, missing * 0.9), crack * 0.8));

	float moss = smoothstep(0.62 - moss_amount * 0.25, 0.8 - moss_amount * 0.25, n_large + grout * 0.12);
	col = mix(col, moss_color * (0.5 + n_fine), moss * 0.75);

	float wet = smoothstep(0.46, 0.6, n_wet) * wet_amount;
	for (int i = 0; i < 4; i++) {
		if (puddles[i].z > 0.0) {
			vec2 d = (wpos.xz - puddles[i].xy) / puddles[i].zw;
			float r = length(d) + (n_fine - 0.5) * 0.35;
			wet = max(wet, 1.0 - smoothstep(0.8, 1.0, r));
		}
	}
	wet *= 1.0 - moss * 0.6;

	ALBEDO = col * mix(1.0, 0.5, wet);
	ROUGHNESS = mix(0.88, 0.06, wet * (1.0 - missing));
	SPECULAR = mix(0.4, 0.7, wet);
}
