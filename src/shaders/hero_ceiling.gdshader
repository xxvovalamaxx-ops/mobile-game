shader_type spatial;
// The corridor's lid (src/world/hero_ceiling.gd, tools/models/corridor_ceiling.py):
// plaster, what paint still clings to it, the concrete of the beams, brick, and
// the timber above. The mesh carries the shape; this gives it its surface.
//
// Vertex colour: r a number of its own for every plate, g how freshly broken,
// b how open to the room, a what it is (0 plaster, 1/3 paint, 2/3 concrete, 1 brick).

#include "res://src/shaders/planar.gdshaderinc"
#include "res://src/shaders/hero_light.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D marks_tex : repeat_disable, filter_linear_mipmap_anisotropic;    // r water, g distance to a hairline, b grime
uniform sampler2D base_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D base_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D skin_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D skin_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D moss_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(1.0);
uniform vec3 skin_tint : source_color = vec3(1.0);
uniform float tex_size = 1.5;
uniform bool timber = false;          // the first UV is metres along and across the grain
uniform vec4 lid = vec4(0.0, 5.5, 16.0, 2.5);      // where the map of marks lies: x, z, length, width
// Daylight through the second hole: middle of the opening, and half its size.
uniform vec3 sky_at = vec3(6.99, 3.13, 6.6);
uniform vec2 sky_half = vec2(0.36, 0.42);
uniform vec3 sky_color : source_color = vec3(0.8, 0.93, 0.95);
uniform float sky_power = 0.0;

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

float grey(vec3 c) {
	return dot(c, vec3(0.3, 0.59, 0.11));
}

void fragment() {
	vec3 n = normalize(wnrm);
	float own = COLOR.r;
	float raw = COLOR.g;
	float open = COLOR.b;
	float kind = COLOR.a;
	vec2 uv;
	vec3 t;
	vec3 b;
	planar_frame(n, wpos, uv, t, b);
	float n_mid = texture(noise_tex, uv * 0.31 + own * 3.7).r;
	float n_fine = texture(noise_tex, uv * 2.3 + vec2(0.71, 0.53)).r;
	float px = length(fwidth(wpos));
	vec3 col;
	vec2 nrg;
	float rough = 0.92;
	float strength = 1.0;
	float wet = 0.0;
	float shade = open;

	if (timber) {
		vec2 g = (UV + vec2(own * 5.3, own * 2.9)) / 1.3;
		vec3 dx = dFdx(wpos);
		vec3 dy = dFdy(wpos);
		vec2 sx = dFdx(UV);
		vec2 sy = dFdy(UV);
		t = normalize(dx * sy.y - dy * sx.y + vec3(1e-6));
		t = normalize(t - n * dot(t, n));
		b = cross(n, t);
		vec3 scan = texture(base_albedo, g).rgb;
		nrg = texture(base_normal, g).rg;
		// Old softwood that has been wet and dried many times: grey over brown.
		col = mix(scan, vec3(grey(scan)), 0.45) * tint * (0.6 + 0.8 * n_mid) * (0.75 + 0.5 * own);
		wet = smoothstep(0.45, 0.8, n_mid + 0.2 * (own - 0.5)) * 0.5;
	} else {
		// Every plate shows its own piece of the scan, turned its own way.
		float turn = own * 6.28318;
		mat2 spin = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn)));
		vec2 tuv = spin * uv / tex_size + vec2(own * 7.31, own * 3.17);
		bool painted = kind > 0.2 && kind < 0.5;
		bool concrete = kind > 0.5 && kind < 0.85;
		bool brick = kind > 0.85;
		bool above = kind < 0.5 && wpos.y > 2.9;
		vec3 marks = above ? texture(marks_tex, (wpos.xz - lid.xy) / lid.zw).rgb : vec3(smoothstep(0.42, 0.8, n_mid) * 0.8, 1.0, 0.25 + 0.4 * n_fine);
		vec4 age = hero_age(UV2);

		vec3 bare = texture(base_albedo, tuv).rgb;
		vec3 kept = texture(skin_albedo, tuv * 0.83 + 0.37).rgb;
		vec2 bare_n = texture(base_normal, tuv).rg;
		vec2 kept_n = texture(skin_normal, tuv * 0.83 + 0.37).rg;
		// Paint on a painted plate has worn through in freckles; on concrete it survives in islands.
		float hold = painted ? smoothstep(0.23, 0.31, grey(kept) * 0.75 + 0.36 * n_fine - 0.10 * marks.r) : 0.0;
		hold = concrete ? smoothstep(0.50, 0.55, n_mid * 0.75 + n_fine * 0.25 + 0.10 * (grey(kept) - 0.4)) * 0.9 : hold;
		hold *= 1.0 - raw;
		bare = mix(bare, vec3(grey(bare)), 0.35) * tint;
		kept = mix(kept, vec3(grey(kept)), 0.72) * skin_tint;
		col = mix(bare, kept, hold);
		nrg = mix(bare_n, kept_n, hold);
		if (brick) {
			col = mix(vec3(0.17, 0.075, 0.045), vec3(0.24, 0.13, 0.085), own) * (0.55 + 1.5 * grey(bare));
		}
		// Broken plaster is chalk and sand: paler than the face, never clean.
		vec3 chalk = mix(vec3(0.34, 0.31, 0.255), vec3(0.17, 0.15, 0.12), smoothstep(0.35, 0.7, n_fine)) * (0.6 + 0.9 * grey(bare));
		col = mix(col, chalk, raw * (brick ? 0.3 : 0.8));
		col *= 0.80 + 0.40 * own;

		// Water: a dark heart, and at its edge the brown line where it kept drying.
		wet = max(marks.r, age.x);
		float ragged = wet + (n_fine - 0.5) * 0.16 + (n_mid - 0.5) * 0.12;
		float tide = smoothstep(0.16, 0.26, ragged) * smoothstep(0.40, 0.27, ragged) + 0.6 * smoothstep(0.52, 0.58, ragged) * smoothstep(0.68, 0.59, ragged);
		col = mix(col, col * vec3(0.62, 0.45, 0.25), tide * 0.8);
		col *= mix(vec3(1.0), vec3(0.50, 0.47, 0.38), smoothstep(0.28, 0.85, ragged));
		// Mould in the damp, in dots that run together; green where it has the light.
		float mould = smoothstep(0.66, 0.92, wet * 0.55 + n_fine * 0.75 + marks.b * 0.10);
		col = mix(col, vec3(0.022, 0.024, 0.018), mould * 0.72);
		float green = smoothstep(0.62, 0.84, wet * 0.6 + n_mid * 0.6 + age.z * 0.5) * (1.0 - raw * 0.5);
		col = mix(col, texture(moss_albedo, uv * 1.7).rgb * vec3(0.40, 0.44, 0.28), green * 0.55);
		// Hairlines: half a millimetre to a millimetre and a half, wider than a pixel or gone.
		float line = marks.g * 0.04;
		float width = 0.0006 + 0.0013 * n_mid;
		float hair = (1.0 - smoothstep(width, width + max(px * 0.8, 0.0012), line)) * min(1.0, width * 2.5 / max(px, 0.0008));
		col *= 1.0 - 0.72 * hair * (1.0 - raw);
		shade *= 1.0 - 0.55 * marks.b * marks.b;
		col *= mix(vec3(1.0), vec3(0.62, 0.60, 0.55), marks.b * 0.7);
		rough = mix(0.93, 0.72, hold);
		strength = mix(1.25, 0.9, hold);
	}

	vec3 m = normal_from_rg(nrg, strength);
	vec3 bumped = normalize(t * m.x + b * m.y + n * m.z);
	NORMAL = normalize(mat3(VIEW_MATRIX) * bumped);
	ALBEDO = col;
	ROUGHNESS = mix(rough, 0.45, wet * 0.5);
	SPECULAR = 0.35;
	AO = shade;
	AO_LIGHT_AFFECT = 0.6;

	vec4 light = hero_light(UV2, wpos, n, bumped);
	if (sky_power > 0.0) {
		// The sky seen through the hole, as one lamp at its nearest point.
		vec3 near = vec3(clamp(wpos.x, sky_at.x - sky_half.x, sky_at.x + sky_half.x), sky_at.y, clamp(wpos.z, sky_at.z - sky_half.y, sky_at.z + sky_half.y));
		vec3 to = near - wpos;
		float away = length(to.xz);
		float lit = max(dot(bumped, to / max(length(to), 0.01)), 0.0) / (1.0 + 6.0 * dot(to, to)) * smoothstep(0.55, 0.12, away);
		// And what the lit dust below the hole throws back up.
		float halo = 0.030 * exp(-away * 2.6) * smoothstep(2.3, 2.8, wpos.y);
		light.rgb += sky_color * (sky_power * (lit + halo));
	}
	IRRADIANCE = light;
}
