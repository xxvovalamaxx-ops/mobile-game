shader_type spatial;
// A black anodised torch, dead for decades: the colour has gone from every edge down to dull
// aluminium, the grip is knurled (vertex alpha), dust lies along the top. UV is in metres.
#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D order_tex : hint_default_white, repeat_enable, filter_linear_mipmap;
uniform vec3 coat : source_color = vec3(0.105, 0.107, 0.112);
uniform vec3 bare : source_color = vec3(0.56, 0.55, 0.53);
uniform vec3 dust_color : source_color = vec3(0.4, 0.37, 0.32);

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 order = texture(order_tex, UV * 7.0).rgb;
	vec3 fine = texture(order_tex, UV * vec2(19.0, 6.0)).rgb;
	float gone = COLOR.g * 1.25 - 0.67;       // edges bare from end to end, the flats only scratched
	float worn = 1.0 - smoothstep(gone - 0.09, gone + 0.09, order.r * 0.7 + fine.r * 0.3);
	vec2 bump = vec2(0.0);
	float pit = 0.0;
	if (COLOR.a > 0.5) {
		// Two sets of grooves crossing: little pyramids 1.3 mm across.
		vec2 g = vec2(UV.x + UV.y, UV.x - UV.y) / 0.0014;
		vec2 f = abs(fract(g) - 0.5) * 2.0;
		vec2 s = sign(fract(g) - 0.5);
		float soft = 1.0 / (1.0 + dot(fwidth(g), vec2(1.0)) * 1.6);      // melts away before it can shimmer
		bump = vec2(s.x + s.y, s.x - s.y) * 0.34 * soft;
		pit = max(f.x, f.y);
		worn = max(worn * (1.0 - pit), (1.0 - smoothstep(0.1, 0.45, pit)) * COLOR.g * 0.8 * soft);
	}
	float up = smoothstep(0.35, 0.95, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y) * smoothstep(0.75, 0.25, order.b * 0.6 + fine.r * 0.4);
	up = max(up * 0.55, pit * pit * 0.4 * COLOR.b);
	vec3 col = mix(coat * (0.7 + 0.6 * order.b), bare * (0.45 + 0.6 * order.b), worn);
	ALBEDO = mix(col, dust_color * 0.8, up * 0.62) * mix(0.35, 1.0, smoothstep(0.1, 0.85, COLOR.r));
	NORMAL = normalize(TANGENT * bump.x + BINORMAL * bump.y + NORMAL);
	ROUGHNESS = mix(mix(0.27 + 0.2 * order.g * order.b, 0.4, worn), 0.95, up);
	METALLIC = worn * 0.75 * (1.0 - up);
	SPECULAR = 0.5;
	AO = COLOR.r;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
