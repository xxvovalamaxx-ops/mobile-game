shader_type spatial;
render_mode cull_disabled, specular_disabled;
// Boughs, ivy and undergrowth out in the street: cards cut from an atlas of
// real leaves (tools/models/foliage_cards.py). The mesh carries the shape of
// the whole crown in its normals, so a hundred cards shade as one mass.
// Vertex colour: r = how much sky reaches the leaf, g = age, b = how far it sways.

uniform sampler2D atlas : source_color, filter_linear_mipmap, repeat_disable;
uniform vec3 tint = vec3(0.86, 1.0, 0.66);
uniform vec3 to_sun = vec3(-0.6, 0.5, 0.6);
uniform vec3 sun_color : source_color = vec3(1.0, 0.95, 0.7);
uniform float sway = 1.0;
uniform vec3 mist : source_color = vec3(0.79, 0.83, 0.74);

varying vec3 wn;
varying vec3 wpos;

void vertex() {
	wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
	float ph = VERTEX.x * 0.7 + VERTEX.z * 0.9;
	float gust = 0.6 + 0.4 * sin(TIME * 0.23 + ph * 0.2);
	VERTEX.x += (sin(TIME * 0.9 + ph) + 0.35 * sin(TIME * 2.9 + ph * 3.1 + VERTEX.y * 2.0)) * COLOR.b * sway * gust;
	VERTEX.z += (cos(TIME * 0.7 + ph * 1.3) + 0.35 * sin(TIME * 3.3 + ph * 2.3 + VERTEX.y * 2.0)) * COLOR.b * sway * gust;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec4 vcol = clamp(COLOR, 0.0, 1.0);      // on a sliver seen edge-on the card overshoots: white dashes
	vec4 tex = texture(atlas, UV);
	// A card seen from its edge is a comb of streaks: drop it. And leaves thin
	// out in the smaller mip levels, so ask for less of them far off.
	vec3 plane = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
	float edge_on = smoothstep(0.3, 0.12, abs(dot(plane, normalize(VERTEX))));
	if (tex.a < mix(0.5, 0.3, smoothstep(6.0, 34.0, -VERTEX.z)) + edge_on) {
		discard;
	}
	float lum = dot(tex.rgb, vec3(0.3, 0.59, 0.11));
	vec3 green = mix(tex.rgb, vec3(lum), 0.25) * tint;
	vec3 col = mix(green * vec3(0.32, 0.52, 0.44), green * vec3(2.1, 1.75, 0.75), vcol.g);
	float open = vcol.r;
	vec3 n = normalize(wn + vec3(lum - 0.15, 0.0, 0.15 - lum) * 0.8);
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ALBEDO = col * mix(0.45, 1.0, open);
	// The sky is above: undersides and the insides of crowns are dark.
	AO = open * (0.74 + 0.26 * n.y);
	AO_LIGHT_AFFECT = 0.45;
	ROUGHNESS = 0.62;
	// Sun behind a leaf shows through it.
	float through = max(dot(normalize(wpos - CAMERA_POSITION_WORLD), to_sun), 0.0);
	through *= through;
	// (and the thin yellow ones let some of the sky through whichever way you look).
	EMISSION = col * sun_color * (through * through * open * open * 1.3 + 0.55 * vcol.g * vcol.g * open);
	// Crisp close by, then the mist takes over.
	float far = length(VERTEX);
	FOG = vec4(mist, 1.0 - exp(-far * 0.012 - max(far - 11.0, 0.0) * 0.042));
}
