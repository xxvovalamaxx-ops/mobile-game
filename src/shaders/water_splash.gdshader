shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
// A drop landing: a small crown stands up and tears, a few droplets fly and
// fall back. One mesh, moved entirely by `age`.
// UV.x: 0 crown, 1 droplet. UV.y: how far up the crown. UV2: direction out.
// COLOR: r uneven rim, g speed out, b speed up.

#include "res://src/shaders/baked.gdshaderinc"

instance uniform float age = 9.0;
instance uniform float power = 1.0;

varying vec3 wpos;
varying float veil;

void vertex() {
	vec3 out_dir = vec3(UV2.x, 0.0, UV2.y);
	if (UV.x < 0.5) {
		float k = clamp(age / 0.19, 0.0, 1.0);
		float tall = 0.05 * power * (0.45 + 0.75 * COLOR.r) * 4.0 * k * (1.0 - k);
		VERTEX = out_dir * (0.008 + 0.036 * sqrt(k) * power) * (1.0 + 0.4 * UV.y * (0.4 + k)) + vec3(0.0, UV.y * tall, 0.0);
		NORMAL = normalize(out_dir + vec3(0.0, 0.6, 0.0));
		veil = (1.0 - k) * (0.35 + 0.65 * UV.y);
	} else {
		float up = COLOR.b * 2.0 * power;
		float y = up * age - 4.9 * age * age;
		float speed = abs(up - 9.8 * age);
		VERTEX = VERTEX * vec3(1.0, 1.0 + speed * 0.7, 1.0) * step(0.0, y) + out_dir * COLOR.g * power * age + vec3(0.0, max(y, 0.0), 0.0);
		veil = 1.0;
	}
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	ALBEDO = vec3(0.17, 0.17, 0.15);      // clear water: it shows the dim floor behind it, and only its glints are bright
	ALPHA = 0.5 * veil;
	ROUGHNESS = 0.08;
	SPECULAR = 0.9;
	IRRADIANCE = air_light_at(wpos, vec3(0.0, 1.0, 0.0));
}
