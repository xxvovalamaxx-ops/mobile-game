shader_type spatial;
render_mode cull_disabled;
// One dead leaf, drawn through a MultiMesh: a flat outline that is folded along
// its midrib and curled here, so no two of them lie alike. The mesh lies in its
// own x/z with the stalk at z = 0. Instance colour: rgb tone, a = how much light
// gets down to it. Custom data: x = cell of the atlas, y = curl along the
// midrib in radians, z = fold, w = wet (0..1), plus 2 if it lies face down.

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap, repeat_disable;
uniform sampler2D map_tex : hint_default_black, repeat_disable, filter_linear;   // r = water level, as in hero_floor.gdshader
uniform vec4 map_rect = vec4(0.0, 4.6, 16.0, 3.4);
uniform bool pools = true;         // false where there is no such map (the yard)
uniform float bright = 1.0;

varying flat vec4 tone;
varying flat float wet;
varying vec4 daylight;
varying vec3 wpos;
varying vec3 across;
varying vec3 along;

vec3 bend(vec2 q, float curl, float fold, float odd) {
	float a = abs(q.x);
	float side = q.x < 0.0 ? -1.0 : 1.0;
	// Each half turns up from the midrib, and rolls further towards its margin and the tip.
	float lift = fold * (1.0 + 0.25 * side * odd) + a * (0.7 + q.y) * fold * 1.6;
	float x = side * a * cos(lift);
	float y = a * sin(lift) + sin(q.y * 10.0 + odd * 20.0 + side) * a * 0.09;
	// The whole blade wraps round a circle that touches it a little before the middle.
	float k = abs(curl) < 0.05 ? 0.05 : curl;
	float th = (q.y - 0.45) * k * (0.75 + 0.5 * q.y);
	return vec3(x + sin(th) * odd * 0.12, 1.0 / k - cos(th) * (1.0 / k - y), sin(th) * (1.0 / k - y));
}

void vertex() {
	float down = step(1.5, INSTANCE_CUSTOM.w);
	wet = INSTANCE_CUSTOM.w - down * 2.0;
	tone = COLOR;
	float odd = fract(COLOR.r * 91.7) * 2.0 - 1.0;
	vec2 roll = vec2(INSTANCE_CUSTOM.y * 1.35, INSTANCE_CUSTOM.z * 1.25);     // curl and fold
	vec2 q = VERTEX.xz;
	vec3 at = bend(q, roll.x, roll.y, odd);
	vec3 dx = bend(q + vec2(q.x < 0.0 ? -0.03 : 0.03, 0.0), roll.x, roll.y, odd) - at;
	dx *= q.x < 0.0 ? -1.0 : 1.0;
	vec3 dz = bend(q + vec2(0.0, 0.03), roll.x, roll.y, odd) - at;
	NORMAL = normalize(cross(dz, dx));
	VERTEX = at;
	mat3 m = mat3(MODEL_MATRIX);
	across = normalize(m * dx);
	along = normalize(m * dz);
	vec3 wn = normalize(m * NORMAL);
	vec3 wp = (MODEL_MATRIX * vec4(at, 1.0)).xyz;
	wpos = wp;
	daylight = mix(air_light_at(wp, wn), air_light_at(wp, -wn), 0.35);
	float cell = floor(INSTANCE_CUSTOM.x * 8.0);
	UV = (vec2(mod(cell, 4.0), floor(cell / 4.0)) + UV) * vec2(0.25, 0.5);
	COLOR.r = down;
}

void fragment() {
	vec4 vcol = clamp(COLOR, 0.0, 1.0);      // on a sliver seen edge-on the card overshoots: white dashes
	vec4 leaf = texture(albedo_tex, UV);
	if (leaf.a < 0.42) {
		discard;
	}
	vec3 col = leaf.rgb * bright;
	// The underside is paler and duller, with the ribs standing out.
	bool under = FRONT_FACING == (vcol.r > 0.5);
	float lum = dot(col, vec3(0.3, 0.59, 0.11));
	col = under ? mix(col, vec3(lum) * vec3(1.25, 1.0, 0.70), 0.22) * 1.0 : col;
	// Wet through, it is darker but its colour comes up: ochre and copper, not grey.
	col *= tone.rgb * mix(vec3(1.12, 1.0, 0.86), vec3(0.80, 0.625, 0.45), wet);
	// The part of it that hangs below the water goes brown, with a bright line where it dips in.
	float under_by = (texture(map_tex, (wpos.xz - map_rect.xy) / map_rect.zw).r * 0.04 - 0.032 - wpos.y) * 1000.0;
	under_by = pools ? under_by : -10.0;
	float sunk = smoothstep(-0.2, 0.3, under_by);
	col = mix(col, col * 0.55 * exp(-max(under_by, 0.0) * vec3(0.12, 0.15, 0.2)) + vec3(0.018, 0.0135, 0.008) * (1.0 - exp(-max(under_by, 0.0) * 0.25)), sunk);
	vec3 m = normal_from_rg(texture(normal_tex, UV).rg, 1.45);
	vec3 n = normalize(cross(along, across));
	vec3 bumped = normalize(across * m.x + along * m.y + n * m.z);
	vec3 eye = (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz;
	bumped *= dot(n, eye) < 0.0 ? -1.0 : 1.0;
	ALBEDO = col * mix(0.25, 1.0, tone.a);
	AO = tone.a;
	float slick = max(wet, smoothstep(-3.0, 0.0, under_by));
	bumped = normalize(mix(bumped, vec3(0.0, 1.0, 0.0), sunk));
	ROUGHNESS = mix(mix(0.66, mix(0.17, 0.46, smoothstep(0.04, 0.22, lum + (leaf.g - leaf.b) * 0.3)), slick), 0.08, sunk);
	SPECULAR = mix(0.30, 0.55, slick);
	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);
	IRRADIANCE = daylight;
}
