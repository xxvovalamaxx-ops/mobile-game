shader_type spatial;
render_mode unshaded, shadows_disabled;
// What is outside the apartment's windows: a white morning, mist, and the crowns of the trees
// that have grown up to this floor. A card in the window, looked up along the ray to where it
// would really be, so that near boughs slide across far ones as you walk (cf. skyhole.gdshader).

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 sky : source_color = vec3(0.86, 0.90, 0.88);
uniform float energy = 1.35;

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

float crown(vec2 at, float size, float blow) {
	at += vec2(sin(TIME * 0.5 + at.y * 0.4), cos(TIME * 0.41 + at.x * 0.5)) * blow;
	return texture(noise_tex, at * 0.09 / size).r * 0.44 + texture(noise_tex, at * 0.33 / size).r * 0.34 + texture(noise_tex, at * 1.3 / size).r * 0.22;
}

void fragment() {
	vec3 ray = normalize(wpos - CAMERA_POSITION_WORLD);
	vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), wnrm));
	float into = max(-dot(ray, wnrm), 0.15);
	vec2 slope = vec2(dot(ray, side), ray.y) / into;
	vec2 here = vec2(dot(wpos, side), wpos.y - 4.6);
	vec3 col = sky * energy * mix(0.86, 1.0, smoothstep(-0.2, 0.5, slope.y));
	// Far crowns are only a darker white; the near ones have leaves, the last of them yellow.
	vec2 far = here + slope * 26.0;
	float f = smoothstep(0.50, 0.44, crown(far, 5.0, 0.0) + smoothstep(-2.0, 7.0, far.y) * 0.17 - 0.03);
	col = mix(col, sky * energy * vec3(0.66, 0.70, 0.66), f);
	vec2 mid = here + slope * 11.0;
	float g = smoothstep(0.505, 0.445, crown(mid + 7.0, 2.4, 0.02) + smoothstep(-1.0, 5.0, mid.y) * 0.16 - 0.02);
	col = mix(col, vec3(0.245, 0.265, 0.185) * energy, g * 0.88);
	vec2 near = here + slope * 4.0;
	float c = crown(near + 3.0, 1.0, 0.03);
	float h = smoothstep(0.455, 0.415, c + smoothstep(-0.6, 2.2, near.y) * 0.07);
	float leaf = texture(noise_tex, near * 2.6).r;
	vec3 blade = mix(vec3(0.060, 0.070, 0.032), vec3(0.255, 0.215, 0.085), smoothstep(0.50, 0.68, leaf));
	col = mix(col, blade * energy, h * smoothstep(0.34, 0.5, leaf + 0.08));
	ALBEDO = col;
}
