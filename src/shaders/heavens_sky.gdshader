shader_type sky;
// The sky as it stands over the clinic at this moment (src/world/heavens.gd hands everything over in `show`).
// Every number here is light: 1.0 = 2500 cd/m2 times the opening of the eye. The air is looked up, never marched:
// tools/sky/air.py worked it out. heavens.gd does the same sums on the processor (`look`, `_clouds_before`): change both or none.

uniform sampler3D air : filter_linear, repeat_disable;       // azimuth from the body, height, height of the body (twice: air, then dust)
uniform sampler2D stars : filter_nearest, repeat_disable;
uniform sampler2D milky : filter_linear, repeat_disable;
uniform sampler2D moon_map : filter_linear_mipmap, repeat_disable;
uniform sampler2D heaps : filter_linear_mipmap, repeat_enable;

uniform float eye = 1.0;
uniform vec3 night_up;                  // the glow of the night itself, eye included
uniform vec3 night_side;
uniform vec3 ground;
uniform vec3 sun_dir;
uniform vec3 sun_at;                    // where in the table, how strong
uniform vec3 sun_top;                   // the disc, upper and lower edge
uniform vec3 sun_foot;
uniform vec2 sun_shape = vec2(0.00465, 1.0);       // radius, and how much the air presses it flat
uniform vec3 moon_dir;
uniform vec3 moon_at;
uniform vec3 moon_tint;
uniform vec3 moon_disc;                 // brightness of its face where the sun stands overhead
uniform vec3 moon_ash;                  // the earth's light on its dark side
uniform vec3 moon_shape = vec3(0.0045, 1.0, 2.0);  // radius, flatness, brightest point of the face
uniform vec3 moon_sun;
uniform mat3 moon_face;
uniform mat3 stars_turn;
uniform float seconds = 0.0;
// clouds
uniform vec3 light_dir;                 // the sun, or at night the moon
uniform vec3 light_low;                 // its light up there, at 2 km and at 8 km
uniform vec3 light_high;
uniform vec3 cloud_sky;                 // light from the whole sky, from above
uniform vec4 cut = vec4(2.0, 2.0, 0.0, 0.0);       // where the pattern is cut: heaps, ice; share of the sky they take
uniform vec2 drift_0;
uniform vec2 drift_1;
uniform vec2 drift_2;
uniform vec2 drift_3;
uniform vec2 drift_4;
uniform vec2 drift_5;

const float ROUND = 24.0;
const float HIGH = 48.0;
const float CELLS = 256.0;

float dust(float c) {
	vec3 k = vec3(1.5184, 1.8649, 1.0625) + vec3(-1.44, -1.86, 0.5) * c;
	return dot(vec3(0.0306595, 0.0012901, 0.0059683), 1.0 / (k * sqrt(k)));
}

vec3 air_light(vec3 d, float high, vec3 body, vec3 at) {
	float x = acos(clamp(dot(d.xz, body.xz) / max(length(d.xz) * length(body.xz), 1e-6), -1.0, 1.0)) / PI;
	vec3 p = vec3((x * (ROUND - 1.0) + 0.5) / ROUND, (high * (HIGH - 1.0) + 0.5) / HIGH, at.x);
	return (textureLod(air, p, 0.0).rgb + textureLod(air, p + vec3(0.0, 0.0, 0.5), 0.0).rgb * dust(dot(d, body))) * at.y;
}

// Too bright for the screen: each colour fills up by itself, slowly, as on film. A red sun turns to gold and then to white.
vec3 hold(vec3 c) {
	float m = max(max(c.r, c.g), c.b);
	if (m <= 1.0) {
		return c;
	}
	float full = 1.1 * (pow(m, 0.35) - 1.0) + 0.01;
	vec3 hue = (1.0 - exp(-c / m * full)) / (1.0 - exp(-full));
	hue = mix(hue, vec3(1.0), 1.0 - exp(-0.045 * log2(m)));
	return hue * (2.0 - 1.0 / m);            // 1 stays 1, ten becomes 1.9: the glare keeps its shape
}

vec2 flat_out(vec3 e) {
	vec2 p = e.xy / (abs(e.x) + abs(e.y) + abs(e.z));
	return (e.z < 0.0 ? (1.0 - abs(p.yx)) * vec2(p.x >= 0.0 ? 1.0 : -1.0, p.y >= 0.0 ? 1.0 : -1.0) : p) * 0.5 + 0.5;
}

vec3 round_up(vec2 uv) {
	vec2 p = uv * 2.0 - 1.0;
	float z = 1.0 - abs(p.x) - abs(p.y);
	if (z < 0.0) {
		p = (1.0 - abs(p.yx)) * vec2(p.x >= 0.0 ? 1.0 : -1.0, p.y >= 0.0 ? 1.0 : -1.0);
	}
	return normalize(vec3(p, z));
}

// The true stars. Each is a point: its light is spread over the pixels it falls on, whatever the size of the screen.
vec3 star_light(vec3 e, float px, float thick) {
	vec2 g = flat_out(e) * CELLS - 0.5;
	vec2 base = floor(g);
	vec3 sum = vec3(0.0);
	float s2 = 0.36 * px * px;
	for (int i = 0; i < 4; i++) {
		vec2 c = base + vec2(float(i & 1), float(i >> 1));
		// over the edge of the laid-out octahedron one comes back in on the same side, mirrored
		if (c.x < 0.0 || c.x >= CELLS) {
			c = vec2(c.x < 0.0 ? 0.0 : CELLS - 1.0, CELLS - 1.0 - c.y);
		}
		if (c.y < 0.0 || c.y >= CELLS) {
			c = vec2(CELLS - 1.0 - c.x, c.y < 0.0 ? 0.0 : CELLS - 1.0);
		}
		vec4 s = texelFetch(stars, ivec2(c), 0);
		if (s.b > 0.0) {
			vec3 away = round_up((c + s.rg * 1.6 - 0.3) / CELLS) - e;
			float r2 = dot(away, away) / s2;
			if (r2 < 18.0) {
				float light = exp2(-1.3287712 * (8.0 - s.b * 9.5)) * 8.5e-10 / (TAU * s2);
				float shake = 1.0 + thick * 0.045 * sin(seconds * (7.0 + 6.0 * s.r) + 50.0 * s.g) * sin(seconds * (11.0 + 5.0 * s.g) + 90.0 * s.r);
				sum += mix(vec3(0.76, 0.98, 1.55), vec3(1.42, 0.93, 0.42), s.a) * light * max(shake, 0.2) * exp(-0.5 * r2);
			}
		}
	}
	return sum;
}

float ring(float c, float g) {
	float k = 1.0 + g * g - 2.0 * g * c;
	return (1.0 - g * g) / (4.0 * PI * k * sqrt(k));
}

// Water in the way, from how far the pattern stands over the cut: thin rags at the edge, a dense middle.
float water(float over) {
	float x = max(over, 0.0);
	return 62.0 * x * x / (x + 0.13);
}

// How thick the heaps are over a point of their floor, in kilometres from here.
float heap_at(vec2 p) {
	float n = textureLod(heaps, p / 14.0 + drift_0, 0.0).r + (textureLod(heaps, p / 3.1 + drift_1, 0.0).g - 0.5) * 0.34;
	return water(n - cut.x);
}

// Light that leaves a cloud towards us: white water, lit from there, `tau` thick here and `before` thick on the lit side.
vec3 cloud_light(vec3 beam, float nu, float sun_up, float look_up, float tau, float before, float peak, float relief, float head) {
	float thin = exp(-0.30 * tau);
	float through = 1.0 / (1.0 + 0.14 * tau);
	float rim = PI * peak * exp(-0.45 * before) * thin;
	float body = 1.0 - 0.65 * thin;                // a thin veil throws little back to the side
	float side = 0.50 * body * max(0.5 - 0.5 * nu, 0.0) * exp(-0.09 * before) * (1.0 - 0.75 * look_up);
	float under = 0.20 * body * (1.0 - smoothstep(0.02, 0.20, sun_up)) * exp(-0.03 * before);
	float level = mix(1.0, 0.43 + 0.86 * look_up, 1.0 - through);
	float base = max(sun_up, 0.0) * through * (1.0 - thin) * level;
	// A closed grey sky looks neutral, not yellow like the sunlight above it. This one factor is set by eye, not worked out.
	vec3 blue = mix(vec3(0.94, 1.0, 1.08), vec3(1.0), through);
	return blue * (beam * (rim + (side * (1.0 + 0.75 * head) + under) * (1.0 + 0.85 * relief) + base * (1.0 + 0.45 * relief) * (1.0 + 0.55 * head)) + cloud_sky * (0.85 * through * level)) + ground * (0.55 * (1.0 - thin));
}

void sky() {
	vec3 d = EYEDIR;
	float up = max(d.y, 0.0);
	float high = sqrt(acos(clamp(length(d.xz), 0.0, 1.0)) / (0.5 * PI));
	vec3 dv = vec3(d.x, up, d.z);
	vec3 c = mix(night_side, night_up, up * up);
	if (sun_at.y > 0.0) {
		c += air_light(dv, high, sun_dir, sun_at);
	}
	if (moon_at.y > 0.0) {
		c += air_light(dv, high, moon_dir, moon_at) * moon_tint;
	}

	if (!AT_CUBEMAP_PASS) {
		float px = max(length(fwidth(EYEDIR)) * 0.7071, 1e-6);
		float thick = 1.0 / (up + 0.025);                 // how much air one looks through
		vec3 left = exp(-vec3(0.105, 0.165, 0.27) * thick);
		vec3 far = vec3(0.0);                             // everything behind the air
		// the moon
		vec3 o = d - moon_dir;
		float shade = 1.0;
		float reach = moon_shape.x + 2.0 * px;
		if (dot(o, o) < reach * reach && dot(d, moon_dir) > 0.0) {
			vec3 side = normalize(cross(moon_dir, vec3(0.0, 1.0, 0.0)));
			vec3 above = cross(side, moon_dir);
			vec2 q = vec2(dot(o, side), dot(o, above) / moon_shape.y) / moon_shape.x;
			float r = length(q);
			float inside = clamp((1.0 - r) * moon_shape.x / px + 0.5, 0.0, 1.0);
			q *= min(1.0, 0.999 / max(r, 1e-5));
			float mu = sqrt(max(1.0 - dot(q, q), 0.0));
			vec3 n = side * q.x + above * q.y - moon_dir * mu;
			vec3 b = n * moon_face;
			// grain of its rough ground at the edge of its night
			float rock = textureLod(moon_map, vec2(b.y, -b.z) / ((1.0 + b.x) * 2.47) + 0.5, max(log2(px / moon_shape.x * 110.0), 0.0)).r * 1.992;
			float mu0 = dot(n, moon_sun);
			float lit = mu0 > 0.0 ? 2.0 * mu0 / (mu0 + mu + 0.02) : 0.0;
			vec3 face = moon_disc * (rock * lit) + moon_ash * rock;
			// Far over what the screen holds, its plains would drown in white. An eye looks at it by itself: the brightest
			// point is held at the top, the rest keeps its order, and what is dark stays as dark as it is.
			float m = max(max(face.r, face.g), face.b);
			float top = moon_shape.z;
			if (top > 2.0 && m > 0.0) {
				face *= max(min(m, 0.15), 2.0 * pow(m / top, 0.72)) / m;
			}
			far += face * inside;
			shade = 1.0 - inside;
		}
		// the stars: air bends them up near the horizon as well
		if (eye > 3.0 && shade > 0.0 && d.y > -0.005) {
			vec3 e = normalize(vec3(d.x, d.y - 0.000291 / (up + 0.029), d.z)) * stars_turn;
			vec3 night = star_light(e, px, thick);
			night += vec3(1.02, 1.0, 0.92) * (texture(milky, flat_out(e)).r * 2.0e-7);
			far += night * left * (eye * shade);
		}
		// the sun
		o = d - sun_dir;
		reach = sun_shape.x + 2.0 * px;
		if (dot(o, o) < reach * reach && dot(d, sun_dir) > 0.0) {
			vec3 side = normalize(cross(sun_dir, vec3(0.0, 1.0, 0.0)));
			vec3 above = cross(side, sun_dir);
			vec2 q = vec2(dot(o, side), dot(o, above) / sun_shape.y) / sun_shape.x;
			float r = length(q);
			float inside = clamp((1.0 - r) * sun_shape.x / px + 0.5, 0.0, 1.0);
			float mu = sqrt(max(1.0 - r * r, 0.0));
			vec3 limb = (1.0 - vec3(0.50, 0.62, 0.76) * (1.0 - mu)) / vec3(0.833, 0.793, 0.747);
			far += mix(sun_foot, sun_top, clamp(q.y * 0.5 + 0.5, 0.0, 1.0)) * limb * inside;
		}
		vec3 bare = c;
		far *= smoothstep(-0.0015, 0.0005, d.y);
		c += far;
		// clouds: ice first, it is the higher one
		float nu = dot(d, light_dir);
		if (cut.w > 0.001 && up > 0.004) {
			float t = 102000.0 / (6371.0 * up + sqrt(6371.0 * 6371.0 * up * up + 102000.0));
			vec2 p = d.xz * t;
			float n = texture(heaps, p / 58.0 + drift_3).b * 0.60 + texture(heaps, vec2(p.x * 0.94 + p.y * 0.342, p.y * 0.94 - p.x * 0.342) / 21.0 + drift_4).b * 0.27 + texture(heaps, p / 6.1 + drift_5).b * 0.13;
			float x = max(n - cut.y, 0.0);
			float tau = 3.9 * x * x / (x + 0.40);
			float a = 1.0 - exp(-tau * (0.6 + 0.4 / (up + 0.15)));
			float halo = exp(-pow((nu - 0.9235) / 0.0055, 2.0)) * 0.30 + smoothstep(0.932, 0.915, nu) * smoothstep(0.80, 0.92, nu) * 0.05;
			vec3 s = cloud_light(light_high, nu, light_dir.y + 0.05, up, tau, tau, ring(nu, 0.80) * 0.75 + 0.02 + halo, 0.0, 0.0);
			s = mix(bare, s, exp(-t / 160.0));
			c = mix(c, s, a) + far * (exp(-tau * 1.1) - 1.0 + a);
		}
		if (cut.z > 0.001 && up > 0.004) {
			float t = 20390.0 / (6371.0 * up + sqrt(6371.0 * 6371.0 * up * up + 20390.0));
			vec2 p = d.xz * t;
			vec4 broad = texture(heaps, p / 14.0 + drift_0);
			float n = broad.r + (texture(heaps, p / 3.1 + drift_1).g - 0.5) * 0.34 + (texture(heaps, vec2(-p.y, p.x) / 0.83 + drift_2).g - 0.5) * 0.15;
			float tau = water(n - cut.x);
			if (tau > 0.0) {
				vec2 to = light_dir.xz / max(light_dir.y, 0.22) * 0.22;
				float next = heap_at(p + to);
				float before = 0.4 * tau + 0.9 * next;
				float relief = clamp((tau - next) / (tau + next + 1.5), -1.0, 1.0);        // this lump leans towards the light, or away
				// far off one sees them from the side: the near edge is the dark foot, the far edge the bright head
				float hither = heap_at(p - d.xz / max(length(d.xz), 1e-5) * min(0.16 + 0.02 * t, 0.6));
				float head = clamp((hither - tau) / (hither + tau + 2.0), -1.0, 1.0) * (1.0 - up);
				float a = 1.0 - exp(-tau * (0.7 + 0.3 / (up + 0.12)));
				vec3 s = cloud_light(light_low, nu, light_dir.y, up, tau, before, ring(nu, 0.84) * 0.68 + 0.02, relief, head);
				c = mix(c, mix(bare, s, exp(-t / 70.0)), a);
			}
		}
	}
	c = mix(ground, c, smoothstep(-0.006, 0.0, d.y));
	c = hold(c);
	// The buffer has 1024 steps up to 2.0: a night sky lies between two of them. Spread it.
	float grain = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))));
	COLOR = max(c + (grain - 0.5) * (2.0 / 1023.0), vec3(0.0));
}
