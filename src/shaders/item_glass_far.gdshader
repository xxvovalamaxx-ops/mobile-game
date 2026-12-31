shader_type spatial;
render_mode blend_premul_alpha, depth_draw_never, cull_front;
// The far wall of a bottle, seen through the near one.
#define FAR_SIDE
#include "res://src/shaders/item_glass.gdshaderinc"
