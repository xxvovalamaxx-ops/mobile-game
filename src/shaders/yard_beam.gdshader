shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled, skip_vertex_transform;
// Sun or moon standing in the dust of a room (src/world/yard_sky.gd). One opening, one body of air: everything that
// lies down the beam from the hole, as far as the floor or the wall it lands on. The mesh is a unit box; it is laid
// out here from where the beam comes from now. For each pixel the line of sight is followed through it, and at each step
// the gap it must have come through is looked up in a picture of the boards (tools/yard/gaps.gd).

#include "res://src/shaders/open_sky.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D gaps : repeat_disable, filter_linear;       // r: open past the boards inside, g: past those outside
uniform vec4 cell = vec4(0.0, 0.0, 1.0, 1.0);                  // this opening's part of it; no width: nothing in the way
uniform vec3 middle;                 // of the opening, on the inside
uniform vec3 across = vec3(1.0, 0.0, 0.0);
uniform vec3 upward = vec3(0.0, 1.0, 0.0);
uniform vec3 outward = vec3(0.0, 0.0, 1.0);
uniform vec2 size = vec2(1.0);
uniform float deep = 0.2;            // from there out to the second edge the light has to pass,
uniform vec2 outer = vec2(1.0);      // which is this wide,
uniform vec2 shift = vec2(0.0);      // and need not be straight before the first
uniform vec3 room_lo;
uniform vec3 room_hi;
uniform float dust = 0.0034;         // share of the light a metre of this air throws aside: an old house, nobody sweeps
uniform float open = 1.0;            // a door, ajar

const int STEPS = 9;

varying vec3 wpos;
varying flat float within;

// How far a point can go that way before it leaves the room.
float leaves(vec3 p, vec3 way) {
	vec3 w = sign(way) * max(abs(way), vec3(1e-4));
	vec3 t = max((room_lo - p) / w, (room_hi - p) / w);
	return max(min(t.x, min(t.y, t.z)), 0.0);
}

void vertex() {
	vec3 p = middle + across * VERTEX.x * size.x + upward * VERTEX.y * size.y;
	p += -beam_dir * leaves(p, -beam_dir) * VERTEX.z;
	wpos = p;
	VERTEX = (VIEW_MATRIX * vec4(p, 1.0)).xyz;
	// Is the eye in it?
	vec3 e = CAMERA_POSITION_WORLD;
	float side = dot(beam_dir, outward);
	float back = dot(middle - e, outward) / max(side, 1e-3);
	vec3 q = e + beam_dir * back - middle;
	vec2 at = abs(vec2(dot(q, across) / size.x, dot(q, upward) / size.y));
	within = side > 0.0 && back > -0.1 && max(at.x, at.y) < 0.55 && all(greaterThan(e, room_lo - 0.1)) && all(lessThan(e, room_hi + 0.1)) ? 1.0 : 0.0;
}

// The two crossings of a line with a slab a..b wide.
void clip(float from, float slope, float a, float b, inout vec2 span) {
	float s = abs(slope) < 1e-5 ? 1e-5 : slope;
	vec2 t = (vec2(a, b) - from) / s;
	span = vec2(max(span.x, min(t.x, t.y)), min(span.y, max(t.x, t.y)));
}

void fragment() {
	vec3 eye = CAMERA_POSITION_WORLD;
	vec3 look = normalize(wpos - eye);
	float side = max(dot(beam_dir, outward), 1e-3);
	// Along the line of sight everything runs evenly: how far down the beam, and where the light came through.
	float back0 = dot(middle - eye, outward) / side;
	float back1 = -dot(look, outward) / side;
	vec3 q0 = eye + beam_dir * back0 - middle;
	vec3 q1 = look + beam_dir * back1;
	vec2 at0 = vec2(dot(q0, across), dot(q0, upward));
	vec2 at1 = vec2(dot(q1, across), dot(q1, upward));
	vec2 slide = vec2(dot(beam_dir, across), dot(beam_dir, upward)) * deep / side;
	vec2 span = vec2(0.05, 60.0);
	clip(back0, back1, 0.0, 60.0, span);
	for (int k = 0; k < 2; k++) {
		clip(at0[k], at1[k], -0.5 * size[k], 0.5 * size[k], span);
		clip(at0[k] + slide[k], at1[k], shift[k] - 0.5 * outer[k], shift[k] + 0.5 * outer[k], span);
	}
	for (int k = 0; k < 3; k++) {
		clip(eye[k], look[k], room_lo[k], room_hi[k], span);
	}
	float far = span.y - span.x;
	if (far <= 0.0) {
		discard;
	}
	// One side of the box is enough: the near one from without, the far one from within, or when the near one lies
	// between the eye and the player's own hand: then the hand covers the light behind it as it should.
	float here = length(wpos - eye);
	bool nearer = abs(here - span.x) < abs(here - span.y);
	if (nearer == (within > 0.5 || span.x < 0.95)) {
		discard;
	}
	float grain = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))));
	float sum = 0.0;
	for (int i = 0; i < STEPS; i++) {
		float s = span.x + far * (float(i) + grain) / float(STEPS);
		vec2 at = at0 + at1 * s;
		float got = 1.0;
		if (cell.z > 0.0) {
			vec2 a = clamp(at / size + 0.5, 0.01, 0.99);
			vec2 b = clamp((at + slide - shift) / outer + 0.5, 0.01, 0.99);
			got = textureLod(gaps, cell.xy + vec2(a.x, 1.0 - a.y) * cell.zw, 0.0).r * textureLod(gaps, cell.xy + vec2(b.x, 1.0 - b.y) * cell.zw, 0.0).g;
		}
		// Low sun has come through the trees: patches of it, that swim a little.
		vec2 wood = (at + slide * 40.0) * 0.9;
		float bough = textureLod(noise_tex, wood * 0.16 + vec2(sin(TIME * 0.4) * 0.004, TIME * 0.0011), 0.0).r;
		got *= mix(1.0, smoothstep(0.36, 0.56, bough), smoothstep(0.62, 0.30, beam_dir.y));
		vec3 p = eye + look * s;
		// The dust hangs in veils and drifts; between them there is next to none.
		float veil = textureLod(noise_tex, p.xy * 0.21 + p.z * 0.13 + vec2(TIME * 0.006, -TIME * 0.004), 0.0).r;
		float puff = textureLod(noise_tex, p.zy * 0.83 + p.x * 0.37 + vec2(-TIME * 0.011, -TIME * 0.007), 0.0).r;
		// Its edges are soft: broken edges, twigs and the dust itself throw the light about.
		vec2 rim = smoothstep(vec2(0.5), vec2(0.27), abs(at / size)) * smoothstep(vec2(0.5), vec2(0.30), abs((at + slide - shift) / outer));
		sum += got * (0.10 + 1.7 * smoothstep(0.30, 0.68, veil * 0.62 + puff * 0.38)) * rim.x * rim.y * smoothstep(0.15, 1.1, s);
	}
	float c = dot(look, beam_dir);
	float bent = 1.36 - 1.2 * c;
	float phase = 0.35 + 0.65 * 0.64 / (bent * sqrt(bent));
	ALBEDO = beam_light * (sum / float(STEPS) * far * dust * phase * 0.25 * open);
	ALPHA = 1.0;
}
