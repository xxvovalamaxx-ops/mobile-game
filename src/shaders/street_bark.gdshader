shader_type spatial;
// Trunks, boughs and roots in the street: one scan wrapped round the limb, with
// moss creeping up from the ground and over whatever faces the sky.
// Vertex colour: r = how much sky reaches the spot, g = height above the root, 0..1 over 4 m.

uniform sampler2D albedo_tex : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D normal_tex : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D moss_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(0.78, 0.77, 0.7);
uniform float black_foot = 0.0;      // birch: the old bark at the bottom is split and black
uniform vec3 moss_tint : source_color = vec3(0.5, 0.58, 0.3);

uniform vec3 mist : source_color = vec3(0.79, 0.83, 0.74);

varying vec3 wn;

void vertex() {
	wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	vec4 vcol = clamp(COLOR, 0.0, 1.0);      // on a sliver seen edge-on the card overshoots: white dashes
	vec3 n = normalize(wn);
	float patchy = texture(noise_tex, UV * vec2(0.23, 0.13)).r;
	float moss = smoothstep(0.5, 0.72, patchy * 0.75 + n.y * 0.35 + 0.42 * (1.0 - vcol.g) - n.z * 0.1);
	vec3 bark = texture(albedo_tex, UV).rgb * tint;
	bark *= mix(1.0, 0.22, black_foot * smoothstep(0.28, 0.02, vcol.g + (patchy - 0.5) * 0.5));
	vec3 col = mix(bark, texture(moss_albedo, UV * 1.7).rgb * moss_tint, moss * 0.85);
	NORMAL_MAP = texture(normal_tex, UV).rgb;
	NORMAL_MAP_DEPTH = mix(1.5, 0.7, moss);
	ALBEDO = col;
	AO = vcol.r * (0.7 + 0.3 * n.y);
	AO_LIGHT_AFFECT = 0.4;
	ROUGHNESS = 0.92;
	SPECULAR = 0.25;
	// Crisp close by, then the mist takes over.
	float far = length(VERTEX);
	FOG = vec4(mist, 1.0 - exp(-far * 0.012 - max(far - 11.0, 0.0) * 0.042));
}
