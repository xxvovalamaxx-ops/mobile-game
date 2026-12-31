shader_type spatial;
render_mode cull_disabled, depth_draw_never;
// The same lace hung in a window: blended, because it is the light through it that makes a curtain.

#define SHEER
#include "res://src/shaders/lace.gdshaderinc"
