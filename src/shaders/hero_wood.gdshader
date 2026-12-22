shader_type spatial;
// Old oil paint on old wood: the corridor's casings and doors (tools/models/
// corridor_doors.py). One shared plank, 2.05 x 1.02 m, says how the grain runs
// and how well the paint holds at every millimetre; the mesh says how much of
// it has gone from here. So the paint always ends where a sliver ends.

#include "res://src/shaders/hero_light.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D plank_tex : source_color, repeat_enable, filter_linear_mipmap;      // rgb bare wood, a hold of the paint
uniform sampler2D plank_normal : hint_normal, repeat_enable, filter_linear_mipmap;    // relief of the wood
uniform sampler2D coat_tex : repeat_enable, filter_linear_mipmap;                     // rg relief of the paint, b its cracks
uniform vec3 casing_paint = vec3(0.45, 0.44, 0.39);      // linear
uniform vec3 door_paint = vec3(0.125, 0.155, 0.158);
uniform vec3 casing_under = vec3(0.17, 0.2, 0.155);      // the coat before the last one
uniform vec3 door_under = vec3(0.33, 0.32, 0.26);
uniform float patchy = 0.12;          // wear that comes and goes over a hand's breadth
uniform bool planar = false;          // for the working doors (door_leaf.gd), which have no uv of their own
instance uniform float seed = 0.0;

const vec2 PLANK = vec2(2.048, 1.024);
const vec2 TEXELS = vec2(2048.0);

varying vec3 wpos;
varying vec4 told;      // wear, dirt, damp, rust
varying vec2 board;     // a tone for each board, 0 casing .. 1 door

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	told = COLOR;
	board = UV2;
	if (planar) {
		// Colour here is: exposed, dirt, grain runs across, tone of the board.
		bool across = COLOR.b > 0.5;
		vec3 along = across ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 1.0, 0.0);
		vec3 side = abs(NORMAL.z) > 0.5 ? along.yxz : vec3(0.0, 0.0, 1.0);
		if (abs(dot(NORMAL, along)) > 0.9) {
			along = side.yxz;
		}
		UV = vec2(dot(VERTEX, along), dot(VERTEX, side)) / PLANK + vec2(seed * 0.37 + COLOR.a * 3.1, seed * 0.73 + COLOR.a * 1.7);
		TANGENT = along;
		BINORMAL = -side;
		told = vec4(0.24 + COLOR.r * 0.34 + 0.22 * smoothstep(0.7, 0.05, VERTEX.y), COLOR.g, smoothstep(0.6, 0.05, VERTEX.y) * 0.8, 0.0);
		board = vec2(COLOR.a, 1.0);
	}
}

void fragment() {
	vec4 wood = texture(plank_tex, UV);
	vec3 coat = texture(coat_tex, UV).rgb;
	float broad = texture(noise_tex, UV * vec2(1.3, 1.1) + board.x).r;
	float runs = texture(noise_tex, UV * vec2(0.32, 7.0) + board.x * 3.0).r;     // what water drew down the board

	// Is there paint here? Far off, where one pixel covers many slivers, a share of it.
	float wear = told.r + (broad - 0.5) * patchy * step(0.001, told.r);
	vec2 foot = fwidth(UV) * TEXELS;
	float far = log2(max(max(foot.x, foot.y), 1.0));
	float soft = min(0.02 + 0.055 * far, 0.32);
	float paint = smoothstep(-soft, soft, wood.a - wear);

	// The paint stands a millimetre proud; its broken edge catches the torch.
	vec2 px = 1.0 / TEXELS;
	float paint_u = smoothstep(-soft, soft, texture(plank_tex, UV + vec2(px.x, 0.0)).a - wear);
	float paint_v = smoothstep(-soft, soft, texture(plank_tex, UV + vec2(0.0, px.y * 1.5)).a - wear);
	float around = smoothstep(-0.12, 0.12, texture(plank_tex, UV, 2.6).a - wear);
	vec2 lip = vec2(paint - paint_u, paint_v - paint) * (0.75 / (1.0 + far));

	vec2 bump = mix(texture(plank_normal, UV).rg * 2.0 - 1.0, coat.rg * 2.0 - 1.0, paint) + lip;
	vec3 n = normalize(NORMAL);
	vec3 bumped = normalize(TANGENT * bump.x + BINORMAL * bump.y + n * sqrt(max(1.0 - dot(bump, bump), 0.12)));
	NORMAL = bumped;

	// The top coat, and the one before it where only the last has flaked.
	vec3 top = mix(casing_paint, door_paint, board.y) * (0.86 + 0.2 * board.x);
	vec3 under = mix(casing_under, door_under, board.y);
	float second = (1.0 - smoothstep(0.045, 0.06 + soft, wood.a - wear)) * smoothstep(0.42, 0.6, broad);
	vec3 skin = mix(top, under, second);
	skin *= mix(1.0, 0.36, coat.b * 0.85);                               // dirt sits in its cracks
	skin = mix(skin, skin * vec3(0.8, 0.73, 0.56), smoothstep(0.45, 0.75, broad));      // yellowed in patches
	vec3 bare = wood.rgb * (0.82 + 0.3 * board.x);
	bare *= 1.0 - 0.62 * around * (1.0 - paint);                         // in the shadow of the lip
	vec3 col = mix(bare, skin, paint);

	// Fifty years: dirt that ran down, dirt nobody reached, rust from nails, damp from the floor.
	float grime = smoothstep(0.42, 0.74, runs) * 0.5 + 0.12;
	col *= 1.0 - grime * vec3(0.8, 0.85, 0.95);
	col *= 1.0 - told.g * vec3(0.72, 0.76, 0.8);
	float iron = clamp(told.a * (0.45 + 1.1 * runs), 0.0, 1.0);
	col = mix(col, vec3(0.105, 0.042, 0.016), iron * 0.8);
	float wet = told.b;
	float moss = smoothstep(0.35, 0.75, wet * (0.45 + 1.1 * broad) + (1.0 - paint) * 0.1 * wet);
	col *= 1.0 - 0.45 * wet * (0.4 + 0.6 * broad);
	col = mix(col, vec3(0.052, 0.064, 0.022) * (0.55 + 0.9 * runs), moss * 0.72);

	ALBEDO = col;
	ROUGHNESS = clamp(mix(0.88, mix(0.46, 0.68, max(grime, coat.b)), paint) + told.g * 0.15 + moss * 0.2 - wet * 0.1 * (1.0 - moss), 0.3, 1.0);
	SPECULAR = mix(0.3, 0.45, paint);
	AO = (1.0 - told.g * 0.7) * (1.0 - 0.4 * around * (1.0 - paint));
	AO_LIGHT_AFFECT = 0.45;
	IRRADIANCE = hero_light(vec2(0.0), wpos, (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz, (INV_VIEW_MATRIX * vec4(bumped, 0.0)).xyz);
}
