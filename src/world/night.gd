class_name Night
## The game has two times of day, side by side: the dull day it was built and baked for, and two in the morning, in rain,
## with no moon to speak of. The player chooses (pause screen, Extras, from the next start on); the day is what you
## get if you never touch it. Neither may change the other: whatever is made for one asks `is_day()` first.
##
## At night this is how much of that day's light is left. Everything that shows sky or daylight multiplies by it: the bake
## (Building), the yard (street_light.gdshaderinc), and each shader that draws sky by itself (`sky_left`).
##
## `-- --day` and `-- --night` choose from the command line, for pictures and tests.

const LEFT := Vector3(0.115, 0.124, 0.134)      # of the open sky: enough for the shape of a roof against it, no more
const INDOORS := 0.050                          # of what came in through windows and holes
const LEAST := 0.0065                           # what the eye makes out where nothing comes in at all

static var _day := true


static func is_day() -> bool:
	return _day


## Once per start, before anything is built.
static func choose() -> void:
	var args := OS.get_cmdline_user_args()
	var was := _day
	if args.has("--night"):
		Extras._on[&"night"] = true
	elif args.has("--day"):
		Extras._on[&"night"] = false
	_day = not (Extras.on(&"night") or Extras.on(&"heavens"))      # under the real sky the torch and the camera are the night's; the light is real_light.gd's
	if was != _day:
		Mats._cache.erase(&"beam")      # made once and kept, in the other one's colour


## The one value or the other.
static func pick(day: Variant, night: Variant) -> Variant:
	return day if _day else night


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
	RenderingServer.global_shader_parameter_set(&"as_day", 1.0 if is_day() else 0.0)
