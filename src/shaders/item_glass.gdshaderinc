// Thick old glass without a look at the screen behind it.
//
// What you see of a bottle is where its wall bends the light. Looking through
// the middle you cross the wall straight on; towards the edge you look along
// it, through ever more glass, until the inner face turns the light right round
// and you see no further: that is the dark band down each side, and it is how
// wide the band is that tells the eye how thick the glass is. All of it follows
// from two radii, so it is worked out here and costs nothing to look up.
//
// The blend is "premultiplied": ALPHA is only how much of the room behind is
// held back, and everything lit (dirt, colour, glints) is added on top at full
// strength. So clear glass can still shine.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D albedo_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap;
uniform sampler2D arm_tex : hint_default_white, filter_linear_mipmap;
uniform vec3 through = vec3(0.75, 0.86, 0.7);        // what a centimetre of the glass lets by
uniform vec3 drink = vec3(0.9);                      // and a centimetre of what is in it
uniform float depth = 1.0;                           // how much of the way across is drink: less where something floats in it
uniform vec3 murk = vec3(0.0);                       // the colour a deep drink gives back
uniform float body = 0.12;                           // how much of the light the glass keeps comes back out, coloured
uniform float glint = 0.5;

varying vec3 wpos;

#ifdef FAR_SIDE
const float SHINE = 0.35;
#else
const float SHINE = 1.0;
#endif
#include "res://src/shaders/item_light.gdshaderinc"

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 arm = texture(arm_tex, UV).rgb;
	vec4 dirt = vec4(texture(albedo_tex, UV).rgb, arm.b);
	vec3 smooth_n = normalize(NORMAL);
	float facing = clamp(abs(dot(smooth_n, VIEW)), 0.0, 1.0);
	vec2 rg = texture(normal_tex, UV).rg * 2.0 - 1.0;
#ifdef FAR_SIDE
	rg = -rg * 0.6;
#endif
	NORMAL = normalize(TANGENT * rg.x + BINORMAL * rg.y + smooth_n * sqrt(max(1.0 - dot(rg, rg), 0.04)));
	float inner = COLOR.r;          // inner radius as a share of the outer
	float cm = COLOR.b * 10.0;      // outer radius in centimetres
	float rim = 1.0 - inner * inner;
	float f2 = facing * facing;
	// The wall's ripples move the edge of the band about, as they do.
	float bent = f2 + dot(rg, vec2(0.35)) * (1.0 - facing);
	float wall = cm * (facing - sqrt(max(f2 - rim, 0.0)));
	float band = smoothstep(rim * 1.02, rim * 0.72, bent) * (1.0 - COLOR.g * 0.8);
	const vec3 EYE = vec3(0.3, 0.5, 0.2);
	vec3 glass = pow(through, vec3(wall));
	float across = cm * inner * facing * 2.0 * depth;
	vec3 wet = mix(vec3(1.0), pow(drink, vec3(across)), COLOR.g);
	vec3 pass = glass * wet;
	float seen = dot(pass, EYE) * (1.0 - band * 0.85) * (1.0 - dirt.a);
	// Light that went into the glass and could not get out the way it came: it
	// shows as the glass's own colour, darker the deeper it had to go.
	vec3 own = pow(through, vec3(1.2 + wall)) * body * (1.0 - dot(glass, EYE) + band * 0.5);
	// A thin bright line where the band meets the clear middle, and one at the very edge.
	own += pow(through, vec3(0.7)) * exp(-pow((bent - rim * 1.06) / (rim * 0.10 + 0.012), 2.0)) * 0.05 * (1.0 - COLOR.g);
	own += through * smoothstep(0.035, 0.0, f2) * 0.08;
	own += murk * (1.0 - dot(wet, EYE)) * COLOR.g;
#ifdef FAR_SIDE
	// Seen through the near wall as well.
	own *= glass * (1.0 - COLOR.g);
	dirt.rgb *= pass * 0.8;
	SPECULAR = glint * 0.55 * dot(pass, EYE);
#else
	SPECULAR = glint;
#endif
#ifndef FAR_SIDE
	// The room itself, mirrored along the edges: with no lamp on it this is all
	// that says glass.
	vec3 sent = (INV_VIEW_MATRIX * vec4(reflect(-VIEW, NORMAL), 0.0)).xyz;
	vec4 room = air_light_at(wpos, sent);
	float mirror = 0.05 + 0.75 * pow(1.0 - facing, 4.0);
	EMISSION = room.rgb * room.a * mirror * (1.0 - dirt.a) * 0.7;
#endif
	ALBEDO = mix(own, dirt.rgb, dirt.a);
	ALPHA = 1.0 - seen;
	ROUGHNESS = arm.g;
	METALLIC = 0.0;
	IRRADIANCE = air_light_at(wpos, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
