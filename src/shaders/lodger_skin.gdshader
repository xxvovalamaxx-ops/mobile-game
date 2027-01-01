shader_type spatial;
render_mode cull_disabled;               // here and there a fold of the skin lies the other way up: it has two sides, like skin
// the lodger on a phone: baked film skin, real pores close up, a wet film on top, a little red light in the mouth
uniform sampler2D colour : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D folds : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D orm : filter_linear_mipmap;
uniform sampler2D mask : filter_linear_mipmap;
uniform sampler2D pores : filter_linear_mipmap, repeat_enable;
uniform float wet = 1.0;
uniform float breath = 0.0;
uniform vec3 flesh = vec3(0.0);        // which way, and how far, the soft parts lag behind just now
varying vec3 rest;
float lump(vec2 p) { vec2 i = floor(p); vec2 f = p - i; f = f * f * (3.0 - 2.0 * f); vec4 h = fract(sin(vec4(dot(i, vec2(12.99, 78.23)), dot(i + vec2(1.0, 0.0), vec2(12.99, 78.23)), dot(i + vec2(0.0, 1.0), vec2(12.99, 78.23)), dot(i + vec2(1.0, 1.0), vec2(12.99, 78.23)))) * 43758.5); return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y); }
float near_to(vec3 at, float r) { vec3 d = rest - at; return exp(-dot(d, d) / (r * r)); }
void vertex() {
	rest = CUSTOM0.xyz;            // where this point is on the model as it was made: x, back, up from the middle
	float ribs = near_to(vec3(-0.09, 0.42, 0.42), 0.30);
	float soft = max(near_to(vec3(-0.07, 0.50, 0.20), 0.24), 0.8 * max(near_to(vec3(-0.34, 0.12, 0.46), 0.15), max(near_to(vec3(0.24, 0.28, 0.74), 0.15), near_to(vec3(-0.10, 0.02, 0.60), 0.13))));
	VERTEX += NORMAL * ribs * (breath * 0.013 - 0.004) + flesh * soft;
}
void fragment() {
	if (dot(NORMAL, VIEW) < -0.1) { NORMAL = -NORMAL; }
	vec3 c = texture(colour, UV).rgb; vec3 o = texture(orm, UV).rgb; vec3 m = texture(mask, UV).rgb;
	// pores lie on the body, not on the screen: two of three planes, the strongest one wins
	vec3 g = abs(normalize(cross(dFdx(rest), dFdy(rest)))); vec2 p = g.x > g.y && g.x > g.z ? rest.yz : (g.y > g.z ? rest.xz : rest.xy);
	vec3 d = texture(pores, p * 3.3).rgb; float near = 1.0 - smoothstep(2.2, 5.0, -VERTEX.z); float s = near * (1.0 - m.g) * (1.0 - 0.6 * m.r);
	vec3 n = texture(folds, UV).rgb; n.xy += (d.xy - 0.5) * 0.85 * s;
	float dip = (d.z - 0.5) * s;
	// From the waist down the baked skin is smooth and even, and a torch made polished metal of it. There the same hide lies in big folds, dull, dark with
	// dirt, and wet only in places.
	float low = (1.0 - smoothstep(0.10, 0.44, rest.z)) * (1.0 - m.g) * (1.0 - m.r); vec3 b = texture(pores, p.yx * 0.95 + 0.37).rgb; float far = 1.0 - smoothstep(6.0, 12.0, -VERTEX.z);
	float patch_ = lump(p * 9.0) * 0.6 + lump(p * 23.0 + 4.0) * 0.4; float fold = (b.z - 0.5) * low * far; n.xy += (b.xy - 0.5) * 1.5 * low * far;
	c = mix(c, c * mix(vec3(0.42, 0.32, 0.26), vec3(0.95, 0.83, 0.76), patch_), low);
	ALBEDO = c * (1.0 + 0.9 * dip + 1.5 * fold); NORMAL_MAP = n; NORMAL_MAP_DEPTH = 1.0;
	float damp = mix(1.0, smoothstep(0.52, 0.70, patch_), low);
	ROUGHNESS = clamp(o.g + 0.17 - 0.25 * dip + low * (0.34 - 0.24 * damp - 0.5 * fold), 0.16, 1.0); SPECULAR = 0.34; AO = o.r; AO_LIGHT_AFFECT = 0.35;
	CLEARCOAT = 0.30 * m.b * wet * mix(1.0, 0.10 + 0.75 * damp, low); CLEARCOAT_ROUGHNESS = mix(0.26 - 0.2 * dip, 0.10, m.r);
	BACKLIGHT = vec3(0.10, 0.012, 0.008) * m.r;
}
