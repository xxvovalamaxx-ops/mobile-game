class_name Night
## Two in the morning, rain, no moon to speak of. The building was lit and baked for a dull day; this is how much of
## that day's light is left. Everything that shows sky or daylight multiplies by it: the bake (Building), the yard
## (street_light.gdshaderinc), and each shader that draws sky by itself (`sky_left`).
##
## `-- --day` shows the old day, for looking at walls and finding holes.

const LEFT := Vector3(0.115, 0.124, 0.134)      # of the open sky: enough for the shape of a roof against it, no more
const INDOORS := 0.050                          # of what came in through windows and holes
const LEAST := 0.0065                           # what the eye makes out where nothing comes in at all

static var _day := -1


static func is_day() -> bool:
	if _day < 0:
		_day = 1 if OS.get_cmdline_user_args().has("--day") else 0
	return _day == 1


## What the open sky still gives, by colour.
static func sky() -> Vector3:
	return Vector3.ONE if is_day() else LEFT


static func tinted(c: Color) -> Color:
	var s := sky()
	return Color(c.r * s.x, c.g * s.y, c.b * s.z, c.a)


## The mist, and the sky down where it meets it: lit by nothing but that sky.
static func mist(c: Color) -> Color:
	var t := tinted(c)
	return t if is_day() else Color(t.r * 0.20, t.g * 0.20, t.b * 0.20, c.a)


static func set_sky() -> void:
	RenderingServer.global_shader_parameter_set(&"sky_left", sky())
