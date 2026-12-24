shader_type spatial;
render_mode cull_disabled;
// What has dropped on the floors (tools/models/fallen.py): plaster with its paint on one side, the white
// coat and the sand behind it, laths, window glass, brick, paper, powder. An ordinary lit surface: the torch,
// a lamp or a beam of sun falls on it as on anything else; what is left of the sky comes from the baked air.
//
// UV: metres over the piece; for paper its place in the sheet of papers, for sawn wood its place on the board. UV2: what it is, how wet it lies.
// The powder between the pieces is fallen_dust.gdshader. Colour: rgb half its tone, a = how much light gets there.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D craze_tex : repeat_enable, filter_linear_mipmap_anisotropic;      // old paint: cracks, order of falling, chips
uniform sampler2D paper_tex : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D skin_tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic;       // a scan of old paint letting go of its plaster, and its relief
uniform sampler2D skin_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D coat_tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic;       // a scan of sand and lime
uniform sampler2D plank_tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic;      // the corridor's old boards: rgb bare wood, a hold of the paint

const float SKIN = 1.35;        // metres of wall to the scan

varying flat int kind;
varying vec4 daylight;
varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	kind = int(UV2.x + 0.5);
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
	daylight = air_light_at(wpos, wnrm);
}

void fragment() {
	vec4 vcol = clamp(COLOR, 0.0, 1.0);
	vec3 col = vcol.rgb * 2.0;
	float shade = vcol.a;
	float wet = clamp(UV2.y, 0.0, 1.0);
	float near = clamp(1.4 - length(fwidth(wpos)) / 0.004, 0.0, 1.0);      // grains are seen from close by; further off they run together
	float broad = texture(noise_tex, wpos.xz * 0.7 + wpos.y).r - 0.5;
	float lump = texture(noise_tex, UV * 9.0 + 0.37).r - 0.5;
	float grain = (texture(noise_tex, UV * 37.0 + 0.11).r - 0.5) * near;
	float level = smoothstep(0.55, 0.95, wnrm.y * (FRONT_FACING ? 1.0 : -1.0));
	vec2 slope = vec2(0.0);
	float rough = 0.93;
	float shine = 0.3;
	float dirt = 0.34 + 1.0 * broad;         // fifty years have settled on whatever looks up
	if (kind == 0) {
		// Its paint, as an old wall was scanned: cracked, let go in scales, the plaster showing brown under it.
		vec3 skin = texture(skin_tex, UV / SKIN).rgb;
		float stain = texture(noise_tex, UV * 1.3 + 0.71).r - 0.5;
		col *= mix(vec3(dot(skin, vec3(0.3, 0.55, 0.15))), skin * vec3(0.94, 1.02, 1.22), 0.45) / 0.56;
		col *= 1.0 + 0.55 * stain;
		col *= mix(vec3(1.0), vec3(0.74, 0.58, 0.38), smoothstep(0.0, 0.16, stain) * 0.75);      // where the leak came through
		slope = (texture(skin_normal, UV / SKIN).rg * 2.0 - 1.0) * vec2(1.3, -1.3);
		rough = 0.78;
	} else if (kind == 1) {
		// Lime and chalk, broken: white under the dirt, and only where nothing has rubbed it since.
		col *= 0.88 + 0.6 * lump + 1.0 * grain;
		slope = vec2(grain, lump) * 1.8;
		dirt *= 0.9;
	} else if (kind == 2) {
		// The coat that held it to the wall: sand, lime, hair; lying on its face it shows the ridges that sat between the laths.
		float key = sin(UV.y * 163.0 + lump * 2.6 + broad * 2.0);
		float ridged = level * smoothstep(-0.12, 0.05, broad);
		col *= texture(coat_tex, UV / 0.9).rgb / vec3(0.25, 0.215, 0.165) * (0.95 + 0.4 * lump + 0.8 * grain);
		col *= 1.0 - 0.42 * ridged * smoothstep(0.35, -0.7, key);
		slope = vec2(grain * 1.6, lump * 1.6 + ridged * cos(UV.y * 163.0 + lump * 2.6) * 0.55);
	} else if (kind == 3) {
		float fibre = texture(noise_tex, vec2(UV.x * 1.3, UV.y * 34.0)).r - 0.5;
		col *= 0.95 + 1.5 * fibre + 0.4 * lump;
		slope = vec2(0.0, fibre * 1.2);
		rough = 0.88;
		dirt *= 0.7;
	} else if (kind == 4) {
		// Glass on a dirty floor: what is under it, darker, and the light that slides off the top.
		float film = smoothstep(-0.12, 0.2, lump + broad);
		col = mix(col, vec3(0.075, 0.068, 0.054), film * 0.55);
		rough = mix(0.05, 0.55, film * 0.7);
		shine = 0.55;
		dirt *= 0.35;
	} else if (kind == 5) {
		// Chewed at the edges by damp and whatever lives here.
		vec2 on = fract(UV * vec2(4.0, 2.0));
		float rim = min(min(on.x, 1.0 - on.x), min(on.y, 1.0 - on.y) * 1.414);
		float bite = texture(noise_tex, UV * vec2(9.0, 6.4) + 0.2).r - 0.5 + 0.5 * (texture(noise_tex, UV * vec2(41.0, 29.0)).r - 0.5);
		if (rim < 0.012 + bite * 0.11) {
			discard;
		}
		vec3 sheet = texture(paper_tex, UV).rgb;
		float lum = dot(sheet, vec3(0.3, 0.59, 0.11));
		sheet = FRONT_FACING ? sheet : vec3(lum) * vec3(0.9, 0.82, 0.66);
		col = sheet * vcol.rgb * 2.0 * 0.52;
		slope = vec2(lump, broad) * 0.5;
		rough = 0.8;
		dirt = dirt * 0.8 + 0.12 * smoothstep(0.05, 0.0, rim);
	} else if (kind == 10 || kind == 11) {
		// Sawn wood; on a door's moulding what is left of the paint.
		vec4 plank = texture(plank_tex, UV);
		float runs = texture(noise_tex, vec2(UV.x * 0.8, UV.y * 9.0)).r - 0.5;
		vec3 bare = plank.rgb * (0.72 + 0.5 * runs);
		slope = vec2(plank.g - 0.2 + 0.4 * lump, runs) * 0.6;
		rough = 0.86;
		if (kind == 11) {
			float hold = smoothstep(-0.03, 0.03, plank.a - 0.40 - 0.30 * (texture(noise_tex, UV * vec2(1.3, 2.1)).r - 0.5));
			col = mix(bare, col * (0.85 + 0.4 * lump), hold);
			rough = mix(0.86, 0.6, hold);
		} else {
			col *= bare;
		}
		dirt *= 0.75;
	} else if (kind == 12) {
		// Iron that has gone to scale: dark where it still holds, orange where it lets go.
		float scale = smoothstep(-0.10, 0.16, broad * 0.6 + lump);
		col = mix(col * 0.55, col * vec3(1.35, 1.45, 1.3), scale) * (0.9 + 1.0 * grain);
		slope = vec2(lump, grain) * 1.4;
		rough = 0.78 + 0.15 * scale;
		dirt *= 0.55;
	} else if (kind == 13) {
		// Lining paper: its old paint on one side, on the other brown paper with the wall's lime still on it.
		vec3 cz = texture(craze_tex, UV / 0.55).rgb;
		float stain = texture(noise_tex, UV * 1.7 + 0.4).r - 0.5;
		if (FRONT_FACING) {
			col *= (0.8 + 0.35 * cz.b + 0.5 * lump) * (1.0 - 0.4 * cz.r * near);
		} else {
			col = mix(vec3(0.150, 0.124, 0.088), vec3(0.205, 0.186, 0.148), smoothstep(-0.30, 0.35, lump * 0.5 + stain + broad)) * (0.95 + 0.5 * grain);
		}
		col *= mix(vec3(1.0), vec3(0.72, 0.58, 0.42), smoothstep(-0.10, 0.35, stain + broad) * 0.7);
		slope = vec2(lump, stain) * 0.7;
		rough = 0.84;
	} else if (kind == 8) {
		rough = 0.12;
		shine = 0.5;
		dirt = 0.0;
	} else {
		// Brick: the skin of the face, raw where it broke, mortar in the pores.
		col = mix(col * (0.85 + 1.2 * lump + 1.2 * grain), vec3(0.19, 0.175, 0.142), 0.5 * smoothstep(0.02, 0.2, broad + lump));
		slope = vec2(grain, lump) * 1.6;
		dirt *= 0.7;
	}
	col = mix(max(col, vec3(0.0)), vec3(0.082, 0.071, 0.053) * (0.85 + 0.9 * lump + 0.8 * grain), clamp(dirt, 0.0, 0.8) * (0.35 + 0.65 * level));
	// Soaked it is half as bright, and slick on top.
	col *= mix(vec3(1.0), vec3(0.47, 0.44, 0.38), wet * 0.95);
	rough = mix(rough, 0.24, wet * wet * 0.75 * level);
	shine = mix(shine, 0.5, wet);
	// The piece lies any way up: which way its UV runs is read off the picture. (On a broken end it runs nowhere.)
	vec3 across = dFdx(VERTEX);
	vec3 upward = dFdy(VERTEX);
	vec2 ua = dFdx(UV);
	vec2 ub = dFdy(UV);
	float turn = ua.x * ub.y - ua.y * ub.x;
	vec3 along_u = (across * ub.y - upward * ua.y) * sign(turn);
	vec3 along_v = (upward * ua.x - across * ub.x) * sign(turn);
	vec3 bent = along_u * inversesqrt(max(dot(along_u, along_u), 1e-20)) * slope.x + along_v * inversesqrt(max(dot(along_v, along_v), 1e-20)) * slope.y;
	NORMAL = normalize(NORMAL + bent * step(0.02 * length(ua) * length(ub) + 1e-16, abs(turn)));
	NORMAL = normalize(NORMAL + VIEW * max(0.12 - dot(NORMAL, VIEW), 0.0));      // bent past the edge of what one can see it would flash
	ALBEDO = col * mix(0.4, 1.0, shade);
	ROUGHNESS = clamp(rough, 0.05, 1.0);
	SPECULAR = shine;
	AO = shade;
	AO_LIGHT_AFFECT = 0.5;
	IRRADIANCE = clamp(daylight, vec4(0.0), vec4(1.0));      // a sliver seen edge-on reads beyond its corners
}
