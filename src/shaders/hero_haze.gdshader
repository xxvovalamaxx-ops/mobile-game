shader_type spatial;
render_mode unshaded, shadows_disabled;
// Two pieces of outdoors for the corridor. In the far doorway: the morning mist
// beyond it, three sheets deep, worked out on one flat card so it costs almost
// nothing and still slides behind the frame as you walk. Over the hole in the
// ceiling: plain sky.

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 mist : source_color = vec3(0.40, 0.49, 0.54);
uniform vec3 deep : source_color = vec3(0.09, 0.125, 0.155);
uniform float power = 1.0;
uniform bool sky = false;
uniform float middle = 6.75;          // z of the middle of the doorway

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

// A trunk or a post standing in the mist.
float post(vec2 p, float at, float wide, float lean) {
	return smoothstep(wide, wide * 0.55, abs(p.x - at - lean * p.y));
}

void fragment() {
	if (sky) {
		float cloud = texture(noise_tex, wpos.xz * 0.7 + TIME * 0.004).r;
		ALBEDO = mist * power * (0.65 + 0.7 * cloud);
	} else {
		vec3 dir = normalize(wpos - CAMERA_POSITION_WORLD);
		dir /= max(dir.x, 0.2);
		// Where this line of sight passes three sheets of mist beyond the wall.
		vec2 p1 = (wpos + dir * 0.7).zy - vec2(middle, 0.0);
		vec2 p2 = (wpos + dir * 2.4).zy - vec2(middle, 0.0);
		vec2 p3 = (wpos + dir * 6.0).zy - vec2(middle, 0.0);
		float m1 = texture(noise_tex, p1 * vec2(0.32, 0.50) + vec2(TIME * 0.009, -TIME * 0.004)).r;
		float m2 = texture(noise_tex, p2 * vec2(0.21, 0.36) + vec2(-TIME * 0.006, 0.37)).r;
		float m3 = texture(noise_tex, p3 * vec2(0.10, 0.17) + vec2(0.61, TIME * 0.002)).r;
		// Far off, the light: brightest a little above the ground, dying upwards into leaves.
		float up = p3.y;
		float glow = smoothstep(-1.3, 1.1, up) * smoothstep(5.6, 1.6, up) * (0.62 + 0.75 * m3);
		vec3 col = mix(deep, mist, clamp(glow, 0.0, 1.0));
		float trees = max(post(p3, -1.05, 0.17, 0.05), max(post(p3, 0.62, 0.12, -0.07), post(p3, 1.75, 0.22, 0.03)));
		trees = max(trees, smoothstep(0.52, 0.70, m3 * 0.5 + texture(noise_tex, p3 * 0.45).r * 0.42 + smoothstep(1.8, 4.2, up) * 0.30));
		col = mix(col, deep * 1.15, trees * 0.62);
		float close = post(p2, 0.36, 0.045, 0.16);
		col = mix(col, deep * 0.8, close * 0.55);
		col = mix(col, mist * 0.62, smoothstep(0.35, 0.85, m2) * 0.45 * smoothstep(2.6, 0.2, p2.y));
		col = mix(col, mist * 0.50, smoothstep(0.40, 0.9, m1) * 0.35 * smoothstep(2.0, 0.0, p1.y));
		// The jambs of a thick wall, in shadow.
		float jamb = smoothstep(0.40, 0.56, abs((wpos + dir * 0.18).z - middle));
		col *= 1.0 - 0.80 * jamb;
		col *= smoothstep(-0.05, 0.55, (wpos + dir * 0.18).y) * 0.75 + 0.25;
		ALBEDO = col * power;
	}
}
