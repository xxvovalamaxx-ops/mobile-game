// Where a wall meets its skirting, and the skirting the floor, there is a dark line in every old
// room: mop water, dust and damp have gone into that joint for fifty years and none came out.
// `high`: metres above the floor; `board`: how high the skirting stands; `is_board`: this is the
// skirting itself. Gives 0 (clean) .. 1; `noise` is the usual three octaves, broad to fine.
// No local here may be called `foot`: in a shader with a uniform of that name it reads the uniform.

float joint_dirt(float high, float board, bool is_board, vec3 noise) {
	float ragged = (noise.y - 0.5) * 0.30 + (noise.z - 0.5) * 0.20;
	float mopped = smoothstep(0.050 + ragged * 0.12, 0.002, high);
	if (is_board) {
		return max(mopped, 0.55 * smoothstep(board - 0.010, board - 0.002, high));      // and the dust along its top
	}
	float over = high - board;
	float line = smoothstep(0.022, 0.004, abs(over - 0.004));
	float soaked = smoothstep(0.24, -0.02, over + ragged) * 0.75;
	return clamp(max(max(line * 0.9, soaked), mopped), 0.0, 1.0);
}

const vec3 JOINT = vec3(0.26, 0.225, 0.18);      // what is left of the colour under it
