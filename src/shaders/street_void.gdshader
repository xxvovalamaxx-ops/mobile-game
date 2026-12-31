shader_type spatial;
render_mode unshaded;
// What is behind a window you cannot enter: a dark room worked out from the
// angle you look in at, so it slides past the frame like a real one. No
// geometry behind it. Vertex colour r = how much of the sky the room still gets.

global uniform vec3 sky_left;         // how much of the day is left (src/world/night.gd)
global uniform float as_day;          // 1 the dull day, 0 the night
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
const vec3 ROOM = vec3(3.0, 3.1, 3.4);

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec4 vcol = clamp(COLOR, 0.0, 1.0);      // on a sliver seen edge-on the card overshoots: white dashes
	vec3 dir = normalize(wpos - CAMERA_POSITION_WORLD);
	dir = sign(dir) * max(abs(dir), vec3(1e-4));
	vec3 cell = vec3(floor((wpos.x - 0.45) / ROOM.x) * ROOM.x + 0.45, wpos.y > 3.2 ? 3.2 : 0.0, wpos.z - ROOM.z);
	// The far side of the box along each axis; the nearest one is what you see.
	vec3 t = (cell + step(vec3(0.0), dir) * ROOM - wpos) / dir;
	float hit = min(t.x, min(t.y, dir.z < 0.0 ? t.z : 100.0));
	vec3 p = wpos + dir * hit;
	bool back = hit == t.z;
	bool flat_face = hit == t.y;
	vec2 uv = flat_face ? p.xz : (back ? p.xy : p.zy);
	float stain = texture(noise_tex, uv * 0.13).r * 0.7 + texture(noise_tex, uv * 0.6).r * 0.3;
	float into = (wpos.z - p.z) / ROOM.z;
	vec3 col = mix(vec3(0.05, 0.062, 0.05), vec3(0.02, 0.028, 0.024), smoothstep(0.35, 0.65, stain));
	col *= flat_face ? (dir.y < 0.0 ? 1.5 : 0.7) : 1.0;
	col *= mix(1.3, 0.35, clamp(into, 0.0, 1.0));
	// A roof with a hole in it: grey light from the far side of the room.
	col += vec3(0.04, 0.056, 0.046) * vcol.r * (0.35 + stain) * smoothstep(0.1, 1.0, into) * smoothstep(0.0, 1.0, (p.y - cell.y) / ROOM.y + 0.35);
	ALBEDO = col * vec3(0.30, 0.28, 0.25) * sky_left;      // after the yard's daylight the eye makes out next to nothing in there
}
