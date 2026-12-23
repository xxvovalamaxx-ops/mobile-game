shader_type spatial;
render_mode unshaded, shadows_disabled;
// The dark beyond the broken doorway at the end of the corridor: cold mist in
// three sheets, worked out on one flat card, so it costs almost nothing and still
// slides behind the frame as you walk. It is darker than the corridor on purpose.
// You see that it goes on; you do not see where.

global uniform vec3 sky_left;         // how much of the day is left (src/world/night.gd)
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 mist : source_color = vec3(0.190, 0.194, 0.178);
uniform vec3 deep : source_color = vec3(0.078, 0.084, 0.078);
uniform float power = 1.0;
uniform vec2 opening = vec2(6.3, 0.70);          // z of its middle, half its width

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

// Something upright standing in the mist.
float post(vec2 p, float at, float wide, float lean) {
	return smoothstep(wide, wide * 0.45, abs(p.x - at - lean * p.y));
}

void fragment() {
	vec3 dir = normalize(wpos - CAMERA_POSITION_WORLD);
	dir /= max(dir.x, 0.2);
	// Where this line of sight passes three sheets of mist beyond the wall.
	vec2 p0 = (wpos + dir * 0.20).zy - vec2(opening.x, 0.0);
	vec2 p1 = (wpos + dir * 0.9).zy - vec2(opening.x, 0.0);
	vec2 p2 = (wpos + dir * 2.6).zy - vec2(opening.x, 0.0);
	vec2 p3 = (wpos + dir * 6.0).zy - vec2(opening.x, 0.0);
	float m1 = texture(noise_tex, p1 * vec2(0.32, 0.50) + vec2(TIME * 0.009, -TIME * 0.004)).r;
	float m2 = texture(noise_tex, p2 * vec2(0.21, 0.36) + vec2(-TIME * 0.006, 0.37)).r;
	float m3 = texture(noise_tex, p3 * vec2(0.10, 0.17) + vec2(0.61, TIME * 0.002)).r;
	// Far off a little light lies on the mist, low down and to one side.
	float glow = smoothstep(-1.6, 0.9, p3.y) * smoothstep(4.6, 0.9, p3.y) * smoothstep(3.0, 0.2, abs(p3.x - 0.5));
	vec3 col = mix(deep * 0.55, mist, clamp(glow * (0.40 + 1.0 * m3), 0.0, 1.0));
	// What stands in it: a stump of wall, a bent post, a fallen beam.
	float things = max(post(p3, -1.25, 0.30, 0.02) * smoothstep(3.0, 2.4, p3.y + m3), post(p3, 1.15, 0.075, 0.12));
	things = max(things, smoothstep(0.10, 0.04, abs(p3.y - 1.75 + p3.x * 0.42)) * smoothstep(1.4, 1.1, abs(p3.x)));
	things = max(things, smoothstep(0.25, -0.15, p3.y + 0.5 - 0.8 * m3));
	col = mix(col, deep * 0.6, things * 0.75);
	col += mist * smoothstep(0.42, 0.90, m2) * 0.22 * smoothstep(2.4, 0.1, p2.y);
	col += mist * smoothstep(0.45, 0.95, m1) * 0.16 * smoothstep(1.7, 0.0, p1.y);
	// The jambs, the head and the sill of a thick wall, in shadow.
	float inner = min(opening.y - abs(p0.x), min(2.2 - p0.y, p0.y + 0.2));
	col *= mix(0.30, 1.0, smoothstep(-0.02, 0.16, inner));
	ALBEDO = col * power * sky_left;
}
