shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, fog_disabled;
// What fifty years of rain drew on the plaster: dark runs under sills and
// ledges, green where the wall never dries. UV.y: 0 where the water starts.
// Not blend_mul: the mobile renderer halves what a shader writes, so a multiply
// darkens even where it means to leave the wall alone.

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 soot : source_color = vec3(0.27, 0.27, 0.22);
uniform vec3 algae : source_color = vec3(0.26, 0.31, 0.15);

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec4 vcol = clamp(COLOR, 0.0, 1.0);      // on a sliver seen edge-on the card overshoots: white dashes
	float run = texture(noise_tex, vec2(wpos.x * 0.42, wpos.y * 0.025)).r;
	float fine = texture(noise_tex, vec2(wpos.x * 1.9, wpos.y * 0.06 + 0.3)).r;
	float reach = 0.25 + 1.5 * smoothstep(0.3, 0.75, run);       // some runs get much further than others
	float wet = smoothstep(reach, reach * 0.2, UV.y) * smoothstep(0.0, 0.04, UV.y) * smoothstep(1.0, 0.7, UV.y);
	wet *= 0.45 + 0.8 * smoothstep(0.35, 0.65, fine);
	wet *= smoothstep(0.0, 0.14, UV.x) * smoothstep(1.0, 0.86, UV.x) * vcol.a;
	vec3 mark = mix(soot, algae, smoothstep(0.42, 0.62, texture(noise_tex, wpos.xy * 0.13).r));
	ALBEDO = mark;
	ALPHA = clamp(wet, 0.0, 1.0) * 0.68;
}
