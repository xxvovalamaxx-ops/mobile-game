shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
// The torch's beam hanging in damp air: a long cone, brightest at the lens, with
// slow curls of mist in it, specks of dust that flash, and no edge to point to.

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 color : source_color = vec3(0.93, 0.98, 0.95);
uniform float strength = 0.10;       // a hint of damp air, not fog: more than this turns the blacks grey

varying float along;
varying vec3 wpos;

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

void vertex() {
	along = UV.y;     // 0 at the lens, 1 at the far end
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float facing = abs(dot(normalize(NORMAL), normalize(VIEW)));
	float body = facing * facing * (3.0 - 2.0 * facing);
	// Light thins with the square of the distance, but there is more air to look through.
	// (to be seen as a beam it has to reach: two thirds of it carry, then it hands over to the pool of light)
	float fade = (0.36 / (0.26 + along)) * smoothstep(0.95, 0.25, along) * smoothstep(0.0, 0.02, along);
	// The mist belongs to the room, not to the torch: it stays put as the beam sweeps through.
	vec2 drift = vec2(TIME * 0.018, -TIME * 0.011);
	float haze = texture(noise_tex, wpos.xy * 0.42 + wpos.zz * vec2(0.31, 0.17) + drift).r;
	float curl = texture(noise_tex, wpos.zy * 1.15 + wpos.xx * vec2(0.4, 0.23) - drift * 1.7).r;
	float mist = 0.35 + 1.1 * smoothstep(0.3, 0.75, haze * 0.65 + curl * 0.35);
	// Dust: a few cells at a time catch the light and lose it again.
	vec2 cell = vec2(UV.x * 90.0, along * 60.0 - TIME * 0.35);
	float speck = hash(floor(cell));
	vec2 off = fract(cell) - 0.5;
	float glint = step(0.985, speck) * smoothstep(0.32, 0.0, length(off)) * (0.5 + 0.5 * sin(TIME * 3.0 + speck * 900.0));
	ALBEDO = color * (strength * body * fade * mist + glint * 0.1 * smoothstep(0.9, 0.1, along) * body);
}
