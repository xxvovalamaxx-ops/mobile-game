shader_type spatial;
render_mode blend_mix, depth_draw_never, shadows_disabled;
// A foot in fifty years of dust (src/world/tracks.gd). Where the sole came down the dust is gone and the floor
// shows, darker and a little smooth; what it pushed aside lies round it as a pale rim. The same numbers that say
// how strong it smells say how sharp it looks: `lasts` is Tracks.LASTS.
// Instance data: x = how well it took, y = when, z = chance + how much plaster was on the sole (in eighths),
// w = -left/+right of 1 a boot, 2 a long bare foot, 3 and 4 the same with washed soles; 5: the two heels of somebody dragged, 6: out of a puddle.
// UV.y = 0 at the toes.

#include "res://src/shaders/baked.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform float now = 0.0;
uniform float lasts = 110.0;

varying flat vec4 data;
varying vec3 wpos;

float oval(vec2 p, vec2 at, vec2 size) {
	return 1.0 - length((p - at) / size);
}

void vertex() {
	data = INSTANCE_CUSTOM;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	// These floors are crooked by a few millimetres. Same place on the screen, a finger nearer to the eye.
	vec3 seen = (VIEW_MATRIX * vec4(wpos, 1.0)).xyz;
	POSITION = PROJECTION_MATRIX * vec4(seen * (1.0 - 0.018 / max(length(seen), 0.2)), 1.0);
}

void fragment() {
	float kind = abs(data.w);
	float heels = step(4.5, kind);
	float washed = mix(step(2.5, kind), step(5.5, kind), heels);
	float bare = step(1.5, kind - washed * 2.0);
	vec2 p = vec2((UV.x - 0.5) * -2.0 * sign(data.w), (0.5 - UV.y) * 2.0) * 1.12;     // a margin for the rim
	float chance = heels > 0.5 ? 0.0 : fract(data.z);      // one line, however many marks it is made of
	float pale = floor(data.z) / 7.0;
	float sole;
	if (heels > 0.5) {
		// Two strokes, never quite straight, that go on in the next mark. Where a heel caught and jumped there is nothing.
		float weave = texture(noise_tex, wpos.xz * 0.45).r - 0.5;
		float skip = texture(noise_tex, wpos.xz * 1.3 + 0.37).r;
		sole = 1.0 - abs(abs(p.x + weave * 0.5) - 0.55) / 0.24 - smoothstep(0.62, 0.80, skip);
	} else if (bare < 0.5) {
		sole = max(oval(p, vec2(0.02, 0.36), vec2(0.86, 0.66)), oval(p, vec2(-0.03, -0.64), vec2(0.68, 0.38)));
		sole = max(sole, oval(p, vec2(-0.06, -0.2), vec2(0.56, 0.6)) * 0.8);
	} else {
		sole = max(oval(p, vec2(0.0, 0.2), vec2(0.56, 0.34)), oval(p, vec2(-0.05, -0.74), vec2(0.36, 0.25)));
		sole = max(sole, oval(p, vec2(-0.24, -0.3), vec2(0.24, 0.62)));
		float toe = clamp(floor((p.x + 0.8) / 0.32), 0.0, 4.0);
		sole = max(sole, oval(p, vec2((toe - 2.0) * 0.32, 0.7 - 0.0175 * toe * toe + 0.08 * toe), vec2(0.13, 0.24)));
	}
	float fresh = exp(-max(now - data.y, 0.0) / lasts);
	float gone = smoothstep(420.0, 640.0, now - data.y);
	float patchy = texture(noise_tex, wpos.xz * 2.1 + chance).r - 0.5;
	float grain = texture(noise_tex, wpos.xz * 23.0 + chance * 3.0).r - 0.5;
	float shape = sole - patchy * 0.62 - grain * 0.55;
	// The dust comes down again: an old one has no edges left.
	float on = smoothstep(0.0, mix(0.50, 0.16, fresh), shape);
	// Dark floors show the pale rim and what stood between the treads, light ones the dark where the dust is gone.
	float rim = smoothstep(-0.34, -0.03, shape) * (1.0 - on) * clamp(0.62 + patchy * 2.2 + grain * 1.2, 0.0, 1.0);
	float tread = bare < 0.5 && heels < 0.5 ? smoothstep(0.30, 0.72, abs(fract(p.y * 4.6 + 0.2) - 0.5) * 2.0) * step(0.1, abs(p.y + 0.27)) : 0.0;
	float between = tread * on * fresh * clamp(0.55 + patchy * 1.5 + grain * 1.5, 0.0, 1.0);
	float line = smoothstep(-0.10, 0.02, shape) * smoothstep(0.16, 0.04, shape);    // what a wet sole leaves when it has dried

	vec3 floor_tone = vec3(0.028, 0.027, 0.022);
	vec3 dust = vec3(0.33, 0.31, 0.255) * (1.0 + grain);
	vec3 plaster = vec3(0.46, 0.45, 0.41) * (1.0 + grain * 0.8);
	vec3 pressed = mix(floor_tone, plaster, pale);
	float there = mix(max(on * mix(0.86, 0.75, pale), rim * 0.52), line * 0.62 + on * 0.20, washed);
	there *= 1.0 - heels * smoothstep(0.80, 0.98, abs(p.y));      // where the next one takes over (0.85: Tracks.drag makes them longer than they are apart)
	ALBEDO = mix(dust, pressed, mix(clamp(on - between * 0.75, 0.0, 1.0), 0.25, washed));
	ALPHA = clamp(there * sqrt(data.x) * mix(0.55, 1.0, fresh) * (1.0 - gone), 0.0, 1.0);
	ROUGHNESS = mix(0.95, mix(0.40, 0.9, pale), on);
	SPECULAR = 0.5;
	IRRADIANCE = air_light_at(wpos, vec3(0.0, 1.0, 0.0));
}
