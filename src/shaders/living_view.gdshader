shader_type spatial;
render_mode unshaded, shadows_disabled;
// What is outside the apartment's windows: a white morning and the crowns of the trees that have
// grown up to this floor (tools/models/living_view.py). A card in the window, looked up along the
// ray to where it would really be, so that near boughs slide across far ones as you walk.

uniform sampler2D far_tex : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D near_tex : source_color, repeat_enable, filter_linear_mipmap;
global uniform vec3 sky_left;             // night.gd: 1 by day
global uniform float real_sky;            // docs/swarm/HEAVENS.md: 1 while a real sun and moon light the world
global uniform vec4 sky_red;
global uniform vec4 sky_green;
global uniform vec4 sky_blue;
global uniform vec3 beam_dir;
global uniform vec3 beam_light;
global uniform sampler2D sky_look : filter_linear, repeat_enable;
global uniform float sky_look_power;
uniform float balcony = 0.0;             // 1: a railing and a wet slab outside, before the trees
uniform float energy = 2.1;

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	vec3 ray = normalize(wpos - CAMERA_POSITION_WORLD);
	vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), wnrm));
	float into = max(-dot(ray, wnrm), 0.18);
	vec2 slope = vec2(dot(ray, side), ray.y) / into;
	vec2 here = vec2(dot(wpos, side), wpos.y - 4.7);
	float air = sin(TIME * 0.43) * 0.6 + sin(TIME * 0.71 + 1.0) * 0.4;
	vec2 far = (here + slope * 9.0) / 17.0;
	vec3 col = texture(far_tex, vec2(far.x + 0.17 + far.y * air * 0.003, clamp(0.40 - far.y, 0.02, 0.98)), 1.0).rgb;
	vec2 near = (here + slope * 0.9) / 2.0;
	near.x += air * 0.006 * (near.y + 0.6);
	vec4 bough = texture(near_tex, vec2(near.x + 0.55, clamp(0.36 - near.y, 0.02, 0.98)), 1.2);
	col = mix(col, bough.rgb * 0.9, bough.a);
	if (balcony > 0.5) {
		// A step out stands the rail: flat bars a hand apart, one of them gone; under them the slab's edge.
		vec2 r = here + slope * 1.15;
		r.y += 1.5;
		float px = fwidth(r.x) + 0.0015;
		float bar = smoothstep(px, 0.0, abs(fract(r.x / 0.115) - 0.5) * 0.115 - 0.0065) * step(r.y, 1.0) * (1.0 - step(0.5, float(int(floor(r.x / 0.115)) == 3)));
		float rail = smoothstep(px, 0.0, abs(r.y - 1.0) - 0.020) + smoothstep(px, 0.0, abs(r.y - 0.12) - 0.011);
		float slab = smoothstep(px, -px, r.y - 0.02);
		col = mix(col, vec3(0.030, 0.029, 0.027), clamp(bar + rail, 0.0, 1.0));
		col = mix(col, vec3(0.115, 0.120, 0.112) * (0.7 + 0.5 * texture(far_tex, r * 0.7).g), slab);
	}
	// The mist takes the green out of it, and the whole of it is brighter than anything in the room.
	ALBEDO = mix(vec3(dot(col, vec3(0.3, 0.59, 0.11))), col, 0.92) * energy * vec3(1.0, 1.0, 0.97) + vec3(0.045);
	ALBEDO *= sky_left * mix(0.13, 1.0, step(0.9, sky_left.g));      // at two in the morning the leaves are only a darker dark
	if (real_sky > 0.5) {
		// The gaps between the leaves are the sky that is really there; the leaves have what it and the sun give them.
		// We see them from the house, from their dark side; only the sun behind them comes through.
		vec3 up = normalize(vec3(0.0, 1.0, 0.0) + wnrm * 2.0);
		vec3 lit = max(vec3(dot(vec4(up, 1.0), sky_red), dot(vec4(up, 1.0), sky_green), dot(vec4(up, 1.0), sky_blue)), vec3(0.0)) * 0.30;
		lit += beam_light * (0.02 + 0.12 * pow(max(dot(ray, beam_dir), 0.0), 4.0) + 0.25 * max(dot(wnrm, beam_dir), 0.0));
		vec3 air = texture(sky_look, vec2(atan(ray.x, ray.z) / TAU + 0.5, sqrt(acos(clamp(ray.y, 0.02, 1.0)) / (PI * 0.5)))).rgb * sky_look_power;
		ALBEDO = mix(col * lit, air, smoothstep(0.42, 0.66, dot(col, vec3(0.3, 0.59, 0.11))));
	}
}
