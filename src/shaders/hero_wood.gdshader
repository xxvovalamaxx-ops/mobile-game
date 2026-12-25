shader_type spatial;
// Old oil paint on old wood: the corridor's casings and doors (tools/models/
// corridor_doors.py). One shared board, 1.02 x 0.51 m, cut from scans of real
// ones (corridor_doors_paint.py), says how well the paint holds at every
// millimetre; the mesh says how much of it has gone from here: 0 a whole coat,
// 0.36 the flakes exactly as they were scanned, 1 none.

#include "res://src/shaders/hero_light.gdshaderinc"
#include "res://src/shaders/street_light.gdshaderinc"

uniform vec3 wood_tone = vec3(1.0);     // rain and sun turn a board browner or greyer
uniform bool street = false;          // joinery of the front (hero_front.gd): lit by the open sky on its outer side
uniform sampler2D street_data : repeat_disable, filter_linear_mipmap;      // the wall's own map of how much sky it sees
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D plank_tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic;      // rgb bare wood, a hold of the paint
uniform sampler2D plank_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;    // relief of the wood
uniform sampler2D coat_tex : repeat_enable, filter_linear_mipmap_anisotropic;                     // rg relief of the paint, b its light and dark, 0.5 on average
uniform vec3 casing_paint = vec3(0.335, 0.338, 0.288);     // linear: grey-white gone green
uniform vec3 door_paint = vec3(0.187, 0.186, 0.153);
uniform vec3 casing_under = vec3(0.175, 0.180, 0.150);      // the coat before the last one
uniform vec3 door_under = vec3(0.108, 0.104, 0.08);
uniform float thick = 0.0011;         // metres of paint: many coats
uniform float patchy = 0.06;          // wear that comes and goes over a hand's breadth
uniform bool planar = false;          // for the working doors (door_leaf.gd), which have no uv of their own
instance uniform float seed = 0.0;

const vec2 PLANK = vec2(1.024, 0.512);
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
		told = vec4(0.1 + COLOR.r * 0.28 + 0.2 * smoothstep(0.6, 0.05, VERTEX.y), COLOR.g, smoothstep(0.6, 0.05, VERTEX.y) * 0.8, 0.0);
		board = vec2(COLOR.a, 1.0);
	}
}

void fragment() {
	vec4 told_ = clamp(told, 0.0, 1.0);     // smoothed edges read a little beyond the triangle
	vec4 wood = texture(plank_tex, UV, -0.7);
	float broad = texture(noise_tex, UV * vec2(0.65, 0.55) + board.x).r;
	float runs = texture(noise_tex, UV * vec2(0.16, 3.5) + board.x * 3.0).r;     // what water drew down the board

	// Is there paint here? Far off, where one pixel covers many slivers, a share of it.
	float wear = told_.r + (broad - 0.5) * patchy * step(0.001, told_.r);
	vec2 foot = fwidth(UV) * TEXELS;
	float far = log2(max(max(foot.x, foot.y), 1.0));
	float close = clamp(1.0 - far * 0.4, 0.0, 1.0);
	float soft = clamp(fwidth(wood.a) * 0.7, 0.004, 0.12);              // one pixel wide, wherever the edge runs
	wear = mix(wear, (wear - 0.5) / (1.0 + 0.09 * far) + 0.5, smoothstep(0.05, 0.3, wear));      // averaging has drawn the map towards its middle
	float paint = smoothstep(-soft, soft, wood.a - wear);

	// The paint is a real skin over the wood. Where there is none, look past its
	// edge down to the wood: what lies between is the broken side of the paint.
	float hold = wood.a;
	vec3 n = normalize(NORMAL);
	vec2 at = UV;
	float side = 0.0;
	vec2 fibre = vec2(0.0);
	float specks = 0.5;
	if (close > 0.01) {     // within a couple of metres; levels by hand, since this is a branch
		vec3 to_eye = normalize(VIEW);
		vec2 slant = vec2(dot(to_eye, TANGENT), -dot(to_eye, BINORMAL)) / max(dot(to_eye, n), 0.3);
		vec2 deep = UV - slant * thick / PLANK * close;
		vec4 under_eye = textureLod(plank_tex, deep, max(far - 0.7, 0.0));
		side = smoothstep(-soft, soft, under_eye.a - wear) * (1.0 - paint) * close;
		wood.rgb = under_eye.rgb;
		at = mix(deep, UV, paint);
		// The same plank three times finer: single fibres, for a face held up to it.
		fibre = (textureLod(plank_normal, at * vec2(2.3, 3.6) + 0.37, far + 1.4).rg * 2.0 - 1.0) * close;
		specks = textureLod(noise_tex, UV * vec2(9.0, 7.0), 0.0).r;
	}

	// The skin's edge catches the torch, and shades the wood beside it.
	vec2 px = 1.0 / TEXELS;
	float paint_u = smoothstep(-soft, soft, texture(plank_tex, UV + vec2(px.x * 1.5, 0.0), -0.7).a - wear);
	float paint_v = smoothstep(-soft, soft, texture(plank_tex, UV + vec2(0.0, px.y * 2.5), -0.7).a - wear);
	float brink = smoothstep(0.04, 0.0, wood.a - wear);                 // on the paint, how near its edge
	float shade = smoothstep(0.14, 0.03, wear - hold) * (1.0 - paint);  // on the wood, how close under it
	vec2 lip = vec2(paint - paint_u, paint_v - paint) * (0.3 / (1.0 + far));

	vec3 coat = texture(coat_tex, UV).rgb;
	vec2 bump = mix(texture(plank_normal, at).rg * 2.0 - 1.0 + fibre * 0.3, (coat.rg * 2.0 - 1.0) * 0.8 + fibre * 0.05, paint) + lip;
	wood.rgb *= clamp(1.0 + fibre.y * 0.3 - abs(fibre.y) * 0.4, 0.4, 1.3);
	vec3 bumped = normalize(TANGENT * bump.x + BINORMAL * bump.y + n * sqrt(max(1.0 - dot(bump, bump), 0.12)));
	NORMAL = bumped;

	// The top coat, and the one before it where only the last has flaked.
	vec3 top = mix(casing_paint, door_paint, board.y) * (0.92 + 0.13 * board.x);
	vec3 under = mix(casing_under, door_under, board.y);
	// The coat before shows as a thin band round every bare place.
	float second = 1.0 - smoothstep(0.012, 0.012 + soft * 2.0, wood.a - wear);
	vec3 skin = mix(top, under, second) * mix(1.0, coat.b * 2.0, 0.75);
	skin *= (0.86 + 0.28 * specks) * (1.0 - 0.3 * abs(fibre.y));
	skin = mix(skin, skin * vec3(0.93, 0.86, 0.7), smoothstep(0.45, 0.75, broad));      // yellowed in patches
	skin *= mix(0.66, 1.06, smoothstep(0.28, 0.66, broad * 0.75 + runs * 0.25));     // hands, damp, soot: never evenly
	float iron = clamp(told_.a * (0.45 + 1.1 * runs), 0.0, 1.0);
	skin *= 1.0 + 0.28 * brink * brink * close;                          // the broken edge is clean
	vec3 bare = wood.rgb * wood_tone * (0.9 + 0.2 * board.x);
	bare = mix(bare, bare * vec3(0.86, 0.66, 0.47), clamp(told_.a * 1.2, 0.0, 0.55));      // brown under the hinges
	bare *= 1.0 - (0.25 + 0.3 * close) * shade;                         // in the shadow of the lip
	bare = mix(bare, mix(under, top, 0.5) * 0.72, side);                 // the coats, end on
	vec3 col = mix(bare, skin, paint);

	// Fifty years: dirt that ran down, dirt nobody reached, rust from nails, damp from the floor.
	float grime = smoothstep(0.42, 0.74, runs) * 0.2 + 0.1;
	grime += 0.10 * board.y * paint * (0.4 + 1.2 * broad);              // doors were handled, casings were not
	col *= 1.0 - grime * vec3(0.8, 0.85, 0.95);
	// Chalk: paint that has let go of its oil is matt and pale in the grain, and has no colour left to speak of.
	float chalk = paint * board.y * smoothstep(0.35, 0.7, specks * 0.5 + runs * 0.5);
	col = mix(col, vec3(1.03, 1.0, 0.90) * dot(col, vec3(0.3, 0.59, 0.11)) * 1.12, (street ? 0.25 : 0.55) * chalk);
	col *= 1.0 - told_.g * vec3(0.72, 0.76, 0.8);
	col = mix(col, vec3(0.078, 0.042, 0.0235) * (0.4 + 1.2 * broad), iron * smoothstep(0.34, 0.56, runs) * 0.9);
	float wet = told_.b;
	float moss = smoothstep(0.56, 0.8, wet * (0.18 + 0.75 * broad + 0.55 * runs) + (1.0 - paint) * 0.08 * wet);
	col *= 1.0 - 0.6 * wet * (0.4 + 0.6 * broad);
	col = mix(col, vec3(0.036, 0.043, 0.016) * (0.35 + 1.3 * runs), moss * mix(0.7, 0.4, board.y));

	ALBEDO = col;
	ROUGHNESS = clamp(mix(0.88, mix(0.5 + 0.18 * board.y, 0.72 + 0.12 * board.y, clamp(grime + 1.0 - coat.b * 2.0, 0.0, 1.0)), paint) + told_.g * 0.15 + moss * 0.2 - wet * 0.1 * (1.0 - moss), 0.3, 1.0);
	SPECULAR = mix(0.25, 0.28, paint);       // old paint is chalk: more than this and the torch burns it white
	AO = (1.0 - told_.g * 0.7) * (1.0 - 0.4 * shade);
	AO_LIGHT_AFFECT = 0.45;
	vec3 wn = (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz;
	vec3 wb = (INV_VIEW_MATRIX * vec4(bumped, 0.0)).xyz;
	IRRADIANCE = hero_light(vec2(0.0), wpos, wn, wb);
	// The light in the air is the sky's, and colder than what the walls beside a door are baked with:
	// left as it is, grey paint turns blue in the shade. Some of the cold comes off here.
	IRRADIANCE.rgb = mix(IRRADIANCE.rgb, vec3(1.06, 1.0, 0.86) * dot(IRRADIANCE.rgb, vec3(0.3, 0.59, 0.11)), 0.6);
	if (street) {
		float open = texture(street_data, vec2((wpos.x + 0.15) / 16.384, 1.0 - (wpos.y + 0.12) / 6.656)).r;
		open = mix(open, 0.8, smoothstep(14.35, 14.8, wpos.z));      // away from the wall its map says nothing
		float outer = smoothstep(14.02, 14.2, wpos.z + max(wn.z, 0.0) * 0.32);
		IRRADIANCE = vec4(mix(IRRADIANCE.rgb * IRRADIANCE.a, street_light(wn, wb, open), outer), 1.0);
	}
}
