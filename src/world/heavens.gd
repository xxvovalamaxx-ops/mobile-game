class_name Heavens
## The real sky over the clinic: where sun and moon stand at this hour, and how much light comes from every part of the sky.
## Extra "heavens". Off: nothing here runs, and `real_sky` is 0 for every shader.
##
## The place and the day are fixed facts (docs/swarm/HEAVENS.md): 48.5 degrees north, the front of the clinic looks to
## compass bearing 160, and the story begins on 5 October 2126, three days after a full moon. Hours are true local solar
## time: the sun is highest at 12.
##
## Unit of all light here: 1.0 is a white card under the white overcast the game was built with, about 2500 candela a
## square metre. A clear noon sun is near 10, a full moon near 0.00003. Nothing is brightened to look good: the eye does that (Eye).
##
## Sun and moon stand where the orbits put them (Meeus, Astronomical Algorithms, chapters 25 and 47, the larger terms),
## lifted by the air near the horizon as in life. The light is looked up in a table worked out from the physics of air
## (tools/sky), the same one the sky on the screen is drawn from (src/shaders/heavens_sky.gdshader).

const LATITUDE := 48.5
const FRONT := 160.0            # compass bearing of world +Z
const HOUR_LASTS := 180.0       # seconds of play for one hour outside
const NOON := 2497842.945608      # Julian day (terrestrial time) of true noon on 5 October 2126 at the clinic, 17 degrees east
const DAY := 0.99979            # from one true noon to the next, in October

const FULL_MOON := 1.98e-6      # its light against the sun's, at its mean distance
const MOON_TINT := Vector3(1.13, 0.98, 0.78)     # grey-brown rock, not a mirror
## The dark sky itself: air that glows faintly all night, and starlight. 22 magnitudes a square second.
const NIGHT_UP := Vector3(0.68, 0.72, 0.62) * 1.0e-7
const NIGHT_SIDE := Vector3(1.05, 1.02, 0.80) * 1.0e-7
const LAND := Vector3(0.12, 0.13, 0.08)
const LUM := Vector3(0.2126, 0.7152, 0.0722)

static var on := false
static var hour := 16.0         # 0..24
static var day := 0             # days since 5 October 2126

static var sun_dir := Vector3.UP       # towards it
static var moon_dir := Vector3.UP
static var moon_lit := 1.0             # share of its face that is lit
## A white card held square to it, after air and clouds, with the bright ring of sky close round it. Linear RGB.
static var sun_beam := Vector3.ZERO
static var moon_beam := Vector3.ZERO
## Brightness of the sky in direction d is about the sum of sides[i] * max(0, d towards i)^2, for d above the horizon.
## Order: +x -x +y +z -z. The five squares add up to 1 everywhere, so an even sky of brightness 1 has all five at 1.
static var sides := PackedVector3Array([Vector3.ONE, Vector3.ONE, Vector3.ONE, Vector3.ONE, Vector3.ONE])
static var ground := Vector3(0.1, 0.1, 0.08)      # brightness of the ground and the trees all round
static var cover := 0.0                # share of the sky that is clouded
static var rain := 0.0                 # 0..1, only under thick cover
static var forced := -1.0              # cover set by hand, for pictures and tests; below 0: the weather's own

# What only the sky on the screen needs.
static var sun_true := Vector3.UP                 # without the lift of the air
static var moon_true := Vector3.UP
static var stars_turn := Basis.IDENTITY           # from the equator (x: spring point, z: north pole) to the world
static var moon_face := Basis.IDENTITY            # x: the middle of the side it shows us, z: its north, in the world
static var moon_sun := Vector3.UP                 # from the moon towards the sun
static var sun_far := 1.0
static var moon_far := 1.0                        # its distance against the mean
static var moon_power := Vector3.ZERO             # its light against the sun's, this phase and distance

# Weather. The clouds are one pattern (tools/sky/clouds.py) cut at a height that changes over the hours. The shader and
# `_passes` read the same bytes, so the light on the ground goes at the moment the cloud meets the sun.
const WIND_LOW := Vector2(0.0088, -0.0031)        # km a second, world x and z: from the west-south-west
const WIND_HIGH := Vector2(0.023, -0.002)
static var ice := 0.0                             # share of the sky with high streaks
static var cut := Vector2(2.0, 2.0)               # where the pattern is cut: heaps, ice
static var drifts: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO, Vector2.ZERO, Vector2.ZERO, Vector2.ZERO, Vector2.ZERO]
static var light_dir := Vector3.UP                # what lights the clouds: the sun until it is gone for them too, then the moon
static var light_low := Vector3.ZERO              # its light at 2 km and at 8 km
static var light_high := Vector3.ZERO
static var over := Vector3.ZERO                   # light of the open sky on a level card, above the clouds
static var _heaps: PackedByteArray
static var _bare_sun := Vector3.ZERO              # the beams without clouds
static var _bare_moon := Vector3.ZERO

static var _suns: PackedFloat32Array              # heights of the sun in the table, degrees
static var _power: PackedFloat32Array
static var _fits: PackedFloat32Array
static var _beam: PackedFloat32Array
static var _rings: PackedFloat32Array             # the bright ring close round the body: it falls like the body's own light
static var _round := 0
static var _high := 0
static var _slices: Array[PackedVector3Array] = []       # the table once more for `look`, made when it is first asked for
static var _sun_at := Vector3.ZERO                # slice, share of the next one, strength
static var _moon_at := Vector3.ZERO


## Once per start. `at` below 0: late afternoon, a good two hours before sunset.
static func begin(at := -1.0) -> void:
	on = true
	hour = at if at >= 0.0 else 15.5
	day = 0
	_load()
	work_out()


static func tick(delta: float) -> void:
	hour += delta / HOUR_LASTS
	if hour >= 24.0:
		hour -= 24.0
		day += 1
	work_out()


static func work_out() -> void:
	if _suns.is_empty():
		_load()
	_stand_all()
	_sun_at = _find(sun_dir.y)
	_moon_at = _find(moon_dir.y)
	_bare_sun = _through(sun_dir.y, 0) + _ring_of(_sun_at)
	_bare_moon = (_through(moon_dir.y, 0) + _ring_of(_moon_at)) * moon_power
	sides[0] = NIGHT_SIDE
	sides[1] = NIGHT_SIDE
	sides[2] = NIGHT_UP
	sides[3] = NIGHT_SIDE
	sides[4] = NIGHT_SIDE
	_add_sky(_sun_at, sun_dir, Vector3.ONE)
	_add_sky(_moon_at, moon_dir, moon_power)
	over = sides[2] * 0.5 + (sides[0] + sides[1] + sides[3] + sides[4]) * 0.125
	_weather()
	sun_beam = _bare_sun * _passes(sun_dir) if _bare_sun.x > 0.0 else Vector3.ZERO
	moon_beam = _bare_moon * _passes(moon_dir) if _bare_moon.x > 0.0 else Vector3.ZERO
	# The land all round lies under all the clouds, not only under the one before the sun.
	var open := 1.0 - _covered()
	ground = (over + (_bare_sun * maxf(sun_dir.y, 0.0) + _bare_moon * maxf(moon_dir.y, 0.0)) * open) * LAND
	_clouds_there = cover > 0.0 or ice > 0.0
	if _clouds_there:
		_cloud_sides()
		ground = ((sides[2] * 0.5 + (sides[0] + sides[1] + sides[3] + sides[4]) * 0.125)
				+ (_bare_sun * maxf(sun_dir.y, 0.0) + _bare_moon * maxf(moon_dir.y, 0.0)) * open) * LAND


## How bright the sky is in one direction (without the discs of sun and moon), with an average of clouds in it.
static func look(d: Vector3) -> Vector3:
	if d.y <= 0.0:
		return ground
	var x := d.x * d.x
	var y := d.y * d.y
	var z := d.z * d.z
	var c := NIGHT_SIDE.lerp(NIGHT_UP, y)
	if _sun_at.z > 1.0e-10:
		c += _seen(_sun_at, sun_dir, d)
	if _moon_at.z * moon_power.y > _sun_at.z * 1.0e-4:
		c += _seen(_moon_at, moon_dir, d) * moon_power
	if _clouds_there:
		var i := 0 if d.x > 0.0 else 1
		var k := 3 if d.z > 0.0 else 4
		return c * (_gaps[i] * x + _gaps[2] * y + _gaps[k] * z) + _lit[i] * x + _lit[2] * y + _lit[k] * z
	return c


## What a white card facing `n` gets from the whole open sky and the ground.
static func card(n: Vector3) -> Vector3:
	var c := cards()
	var v := Vector4(n.x, n.y, n.z, 1.0)
	return Vector3(maxf(c[0].dot(v), 0.0), maxf(c[1].dot(v), 0.0), maxf(c[2].dot(v), 0.0))


## The same for every direction at once: red, green, blue, each dot(vec4(n, 1), this).
## Exact for the five lobes on a floor and, taken over all four, on the walls.
static func cards() -> Array[Vector4]:
	var round := sides[0] + sides[1] + sides[3] + sides[4]
	var level := round * 0.09375 + sides[2] * 0.125 + ground * 0.5
	var up := round * 0.03125 + sides[2] * 0.375 - ground * 0.5
	var x := (sides[0] - sides[1]) * 0.125
	var z := (sides[3] - sides[4]) * 0.125
	return [Vector4(x.x, up.x, z.x, level.x), Vector4(x.y, up.y, z.y, level.y), Vector4(x.z, up.z, z.z, level.z)]


# --- where they stand --------------------------------------------------------------------------------------------

static func _stand_all() -> void:
	var t := (NOON + (day + (hour - 12.0) / 24.0) * DAY - 2451545.0) / 36525.0
	# the sun
	var m := deg_to_rad(357.52911 + 35999.05029 * t)
	var node := deg_to_rad(125.04452 - 1934.136261 * t)
	var nod := -0.00478 * sin(node)
	var sun_long := deg_to_rad(280.46646 + 36000.76983 * t + 0.0003032 * t * t + (1.914602 - 0.004817 * t) * sin(m)
			+ (0.019993 - 0.000101 * t) * sin(2.0 * m) + 0.000289 * sin(3.0 * m) - 0.00569 + nod)
	# the moon: how far it is from the sun (d), from its nearest point (n), from its node (f)
	var l := deg_to_rad(218.3164477 + 481267.88123421 * t - 0.0015786 * t * t)
	var d := deg_to_rad(297.8501921 + 445267.1114034 * t - 0.0018819 * t * t)
	var n := deg_to_rad(134.9633964 + 477198.8675055 * t + 0.0087414 * t * t)
	var f := deg_to_rad(93.2720950 + 483202.0175233 * t - 0.0036539 * t * t)
	var d2 := 2.0 * d
	var e := 1.0 - 0.002516 * t
	var long := (6.288774 * sin(n) + 1.274027 * sin(d2 - n) + 0.658314 * sin(d2) + 0.213618 * sin(2.0 * n)
			- 0.185116 * e * sin(m) - 0.114332 * sin(2.0 * f) + 0.058793 * sin(d2 - 2.0 * n) + 0.057066 * e * sin(d2 - m - n)
			+ 0.053322 * sin(d2 + n) + 0.045758 * e * sin(d2 - m) - 0.040923 * e * sin(m - n) - 0.034720 * sin(d)
			- 0.030383 * e * sin(m + n) + 0.015327 * sin(d2 - 2.0 * f) - 0.012528 * sin(n + 2.0 * f) + 0.010980 * sin(n - 2.0 * f)
			+ 0.010675 * sin(2.0 * d2 - n) + 0.010034 * sin(3.0 * n) + 0.008548 * sin(2.0 * d2 - 2.0 * n)
			- 0.007888 * e * sin(d2 + m - n) - 0.006766 * e * sin(d2 + m) - 0.005163 * sin(d - n) + nod)
	var lat := (5.128122 * sin(f) + 0.280602 * sin(n + f) + 0.277693 * sin(n - f) + 0.173237 * sin(d2 - f)
			+ 0.055413 * sin(d2 - n + f) + 0.046271 * sin(d2 - n - f) + 0.032573 * sin(d2 + f) + 0.017198 * sin(2.0 * n + f)
			+ 0.009266 * sin(d2 + n - f) + 0.008822 * sin(2.0 * n - f) - 0.002235 * sin(l))
	var far := (385000.56 - 20905.355 * cos(n) - 3699.111 * cos(d2 - n) - 2955.968 * cos(d2) - 569.925 * cos(2.0 * n)
			+ 246.158 * cos(d2 - 2.0 * n) - 204.586 * cos(d2 - m) - 170.733 * cos(d2 + n) - 152.138 * cos(d2 - m - n)
			- 129.620 * cos(m - n) + 108.743 * cos(d) + 104.755 * cos(m + n) + 79.661 * cos(n - 2.0 * f))
	var moon_long := l + deg_to_rad(long)
	var moon_lat := deg_to_rad(lat)
	var tilt := deg_to_rad(23.4392911 - 0.0130042 * t + 0.00256 * cos(node))
	var ct := cos(tilt)
	var st := sin(tilt)
	# The clock is the sun's: at 12 it stands in the south. That fixes how far the whole sky has turned.
	var turned := deg_to_rad((hour - 12.0) * 15.0) + atan2(sin(sun_long) * ct, cos(sun_long))
	# equator -> south, west, up -> world
	var c := cos(turned)
	var s := sin(turned)
	var slat := sin(deg_to_rad(LATITUDE))
	var clat := cos(deg_to_rad(LATITUDE))
	var ax := _world(c * slat, s, c * clat)
	var ay := _world(s * slat, -c, s * clat)
	var az := _world(-clat, 0.0, slat)
	stars_turn = Basis(ax, ay, az)
	# the sun's path: x spring point, y a quarter further, z its pole
	var ey := ay * ct + az * st
	var ez := az * ct - ay * st
	sun_true = ax * cos(sun_long) + ey * sin(sun_long)
	var cb := cos(moon_lat)
	moon_true = ax * (cb * cos(moon_long)) + ey * (cb * sin(moon_long)) + ez * sin(moon_lat)
	moon_sun = (sun_true - moon_true * (far / 149597870.7)).normalized()
	# We stand on the ground, not in the middle of the earth.
	var from_here := moon_true * far - Vector3(0.0, 6371.0, 0.0)
	var near := from_here.length()
	moon_true = from_here / near
	sun_far = 1.0000010 * (1.0 - 0.000279) / (1.0 + 0.01670 * cos(m))
	var share := -moon_true.dot(moon_sun)                # cosine of the angle sun - moon - eye
	moon_lit = 0.5 + 0.5 * share
	moon_far = near / 384400.0
	var angle := rad_to_deg(acos(clampf(share, -1.0, 1.0)))
	moon_power = MOON_TINT * (FULL_MOON * exp(-0.9210340 * (0.026 * angle + 4.0e-9 * angle ** 4)) / (moon_far * moon_far))
	# Cassini's laws: its axis leans 1.54 degrees, always away from the tilt of its path.
	var om := l - f
	var lean := deg_to_rad(1.54242)
	var pole := ez * cos(lean) + (ey * cos(om) - ax * sin(om)) * sin(lean)
	var knot := -(ax * cos(om) + ey * sin(om))
	var front := knot * cos(f) + pole.cross(knot) * sin(f)
	moon_face = Basis(front, pole.cross(front), pole)
	sun_dir = lifted(sun_true)
	moon_dir = lifted(moon_true)


## South, west and up to world axes.
static func _world(south: float, west: float, up: float) -> Vector3:
	return Vector3(-south * _FX - west * _FY, up, south * _FY - west * _FX)

const _FX := 0.3420201433       # cos(70) and sin(70): world +X looks to bearing 70, +Z to 160
const _FY := 0.9396926208


## Air bends light down to us: a body on the horizon looks half a degree higher than it is.
static func lifted(d: Vector3) -> Vector3:
	var h := rad_to_deg(asin(clampf(d.y, -1.0, 1.0)))
	if h < -6.0:
		return d
	var at := maxf(h, -1.0)
	var lift := 0.017 / tan(deg_to_rad(at + 10.3 / (at + 5.11))) * clampf((h + 6.0) / 5.0, 0.0, 1.0)
	var up := sin(deg_to_rad(h + lift))
	var flat := sqrt(maxf(1.0 - up * up, 0.0)) / maxf(sqrt(d.x * d.x + d.z * d.z), 1e-6)
	return Vector3(d.x * flat, up, d.z * flat)


## `bearing`: degrees from north by east. `up`: sine of the height.
static func of_compass(bearing: float, up: float) -> Vector3:
	var a := deg_to_rad(bearing - FRONT)
	var flat := sqrt(maxf(1.0 - up * up, 0.0))
	return Vector3(-sin(a) * flat, up, cos(a) * flat)


# --- the light ---------------------------------------------------------------------------------------------------

static func _load() -> void:
	var air: Resource = load("res://assets/baked/sky/air.res")
	_suns = air.get_meta(&"suns")
	_power = air.get_meta(&"power")
	_fits = air.get_meta(&"sides")
	_beam = air.get_meta(&"beam")
	_round = air.get_meta(&"round")
	_high = air.get_meta(&"high")
	_rings = air.get_meta(&"ring")
	_heaps = air.get_meta(&"clouds")


## Where a body this high (sine) stands in the table: slice, share of the next, strength of its sky.
static func _find(up: float) -> Vector3:
	var h := rad_to_deg(asin(clampf(up, -1.0, 1.0)))
	var last := _suns.size() - 2
	if h < _suns[0]:
		# Deeper down than the table goes: it goes on fading as it did.
		return Vector3(0.0, 0.0, exp(_power[0] + (_power[1] - _power[0]) / (_suns[1] - _suns[0]) * (h - _suns[0])))
	var i := clampi(_suns.bsearch(h) - 1, 0, last)
	var share := clampf((h - _suns[i]) / (_suns[i + 1] - _suns[i]), 0.0, 1.0)
	return Vector3(i, share, exp(lerpf(_power[i], _power[i + 1], share)))


## What the air leaves of a body's own light, against sunlight above the air: on a card held square to it.
## `level` 0: here on the ground, 1: two kilometres up, 2: eight.
static func _through(up: float, level: int) -> Vector3:
	var h := rad_to_deg(asin(clampf(up, -1.0, 1.0)))
	if h <= -6.0:
		return Vector3.ZERO
	var x := (h + 6.0) * 4.0 if h < 6.0 else 48.0 + (h - 6.0) / 1.5
	var i := mini(int(x), 83)
	x = minf(x - i, 1.0)
	var k := (level * 85 + i) * 3
	return Vector3(lerpf(_beam[k], _beam[k + 3], x), lerpf(_beam[k + 1], _beam[k + 4], x), lerpf(_beam[k + 2], _beam[k + 5], x))


static func _fit(row: int, share: float, at: int) -> Vector3:
	var k := row * 42 + at
	return Vector3(lerpf(_fits[k], _fits[k + 42], share), lerpf(_fits[k + 1], _fits[k + 43], share), lerpf(_fits[k + 2], _fits[k + 44], share))


static func _ring_of(at: Vector3) -> Vector3:
	var k := int(at.x) * 3
	return Vector3(lerpf(_rings[k], _rings[k + 3], at.y), lerpf(_rings[k + 1], _rings[k + 4], at.y), lerpf(_rings[k + 2], _rings[k + 5], at.y)) * at.z


## The five lobes of the sky a body at `dir` makes.
static func _add_sky(at: Vector3, dir: Vector3, tint: Vector3) -> void:
	var row := int(at.x)
	var by := tint * at.z
	var flat := Vector2(dir.x, dir.z).normalized()
	sides[2] += _fit(row, at.y, 0) * by
	sides[0] += _side(row, at.y, flat.x) * by
	sides[1] += _side(row, at.y, -flat.x) * by
	sides[3] += _side(row, at.y, flat.y) * by
	sides[4] += _side(row, at.y, -flat.y) * by


## The lobe of a side whose turn from the body has this cosine. The table has one every 15 degrees.
static func _side(row: int, share: float, c: float) -> Vector3:
	var x := acos(clampf(c, -1.0, 1.0)) * 3.8197186
	var i := mini(int(x), 11)
	return _fit(row, share, 3 + i * 3).lerp(_fit(row, share, 6 + i * 3), x - i)


## The sky a body at `dir` makes in direction `d`, straight from the table: the same sum as in the shader.
static func _seen(at: Vector3, dir: Vector3, d: Vector3) -> Vector3:
	if _slices.is_empty():
		_unpack()
	var flat := sqrt(d.x * d.x + d.z * d.z)
	var turn := clampf((d.x * dir.x + d.z * dir.z) / maxf(flat * sqrt(dir.x * dir.x + dir.z * dir.z), 1e-9), -1.0, 1.0)
	var x := acos(turn) * 0.3183098862 * (_round - 1)
	var y := sqrt(acos(minf(flat, 1.0)) * 0.6366197724) * (_high - 1)
	var i := mini(int(x), _round - 2)
	var j := mini(int(y), _high - 2)
	x -= i
	y -= j
	var k := j * _round + i
	var l := k + _round
	var near := 1.0 - at.y
	var p := (1.0 - x) * (1.0 - y)
	var q := x * (1.0 - y)
	var r := (1.0 - x) * y
	var s := x * y
	var row := int(at.x)
	var a := _slices[row]
	var b := _slices[row + 1]
	var air := (a[k] * p + a[k + 1] * q + a[l] * r + a[l + 1] * s) * near + (b[k] * p + b[k + 1] * q + b[l] * r + b[l + 1] * s) * at.y
	row += _suns.size()
	a = _slices[row]
	b = _slices[row + 1]
	var haze := (a[k] * p + a[k + 1] * q + a[l] * r + a[l + 1] * s) * near + (b[k] * p + b[k + 1] * q + b[l] * r + b[l + 1] * s) * at.y
	return (air + haze * dust(d.dot(dir))) * at.z


## How dust spreads light, by the cosine of the turn it makes. The same three lobes as in tools/sky/air.py.
static func dust(c: float) -> float:
	return (0.80 * 0.4816 / pow(1.5184 - 1.44 * c, 1.5) + 0.12 * 0.1351 / pow(1.8649 - 1.86 * c, 1.5) + 0.08 * 0.9375 / pow(1.0625 + 0.5 * c, 1.5)) * 0.0795775


static func _unpack() -> void:
	for image in _sky_images():
		image.convert(Image.FORMAT_RGBF)
		_slices.append(image.get_data().to_vector3_array())


static func _sky_images() -> Array[Image]:
	var air: Resource = load("res://assets/baked/sky/air.res")
	var all: PackedByteArray = air.get_meta(&"sky")
	var size := _round * _high * 4
	var out: Array[Image] = []
	for i in all.size() / size:
		out.append(Image.create_from_data(_round, _high, false, Image.FORMAT_RGBE9995, all.slice(i * size, (i + 1) * size)))
	return out


# --- the clouds --------------------------------------------------------------------------------------------------

static func _weather() -> void:
	var h := day * 24.0 + hour
	# Three slow swings that never fall in step. The first evening is fair with some cloud, the night clears, rain comes the next morning.
	cover = clampf(0.47 + 0.30 * sin(h * TAU / 41.0 + 2.518) + 0.20 * sin(h * TAU / 17.3 + 2.202) + 0.10 * sin(h * TAU / 6.1 + 5.890), 0.0, 1.0)
	ice = clampf(0.45 + 0.35 * sin(h * TAU / 29.0 + 5.810) + 0.20 * sin(h * TAU / 9.7 + 2.210), 0.0, 1.0)
	if forced >= 0.0:
		cover = forced
		ice = minf(forced, ice)
	rain = smoothstep(0.90, 1.0, cover) * clampf(0.55 + 0.6 * sin(h * TAU / 2.3), 0.0, 1.0)
	cut.x = 0.9 + (0.1 - cover) * 4.2 if cover < 0.1 else (1.0 - cover if cover < 0.9 else 0.1 - (cover - 0.9) * 7.0)
	cut.y = 0.97 - 0.85 * ice
	var t := h * HOUR_LASTS
	var a := WIND_LOW * t
	var b := WIND_HIGH * t
	drifts[0] = (-a / 14.0).posmod(1.0)
	drifts[1] = (-a * 1.10 / 3.1).posmod(1.0)
	drifts[2] = (Vector2(a.y, -a.x) * 1.25 / 0.83).posmod(1.0)
	drifts[3] = (-b / 58.0).posmod(1.0)
	drifts[4] = (-Vector2(b.x * 0.94 + b.y * 0.342, b.y * 0.94 - b.x * 0.342) * 1.12 / 21.0).posmod(1.0)
	drifts[5] = (-b * 1.20 / 6.1).posmod(1.0)
	if sun_dir.y > -0.0785:
		light_dir = sun_dir
		light_low = _through(sun_dir.y, 1)
		light_high = _through(sun_dir.y, 2)
	else:
		light_dir = moon_dir
		light_low = _through(moon_dir.y, 1) * moon_power
		light_high = _through(moon_dir.y, 2) * moon_power


## The pattern at one place, as the graphics card reads it.
static func _pattern(at: Vector2, colour: int) -> float:
	var x := fposmod(at.x, 1.0) * 256.0 - 0.5
	var y := fposmod(at.y, 1.0) * 256.0 - 0.5
	var i := floori(x)
	var j := floori(y)
	x -= i
	y -= j
	var i0 := posmod(i, 256)
	var i1 := posmod(i + 1, 256)
	var j0 := posmod(j, 256) * 256
	var j1 := posmod(j + 1, 256) * 256
	return lerpf(lerpf(_heaps[(j0 + i0) * 3 + colour], _heaps[(j0 + i1) * 3 + colour], x),
			lerpf(_heaps[(j1 + i0) * 3 + colour], _heaps[(j1 + i1) * 3 + colour], x), y) / 255.0


## Share of a body's light that gets through the clouds that stand before it this moment. The same sums as in the shader.
static func _passes(d: Vector3) -> float:
	var up := maxf(d.y, 0.004)
	var left := 1.0
	if cover > 0.001:
		var t := 20390.0 / (6371.0 * up + sqrt(6371.0 * 6371.0 * up * up + 20390.0))
		var p := Vector2(d.x, d.z) * t
		var n := (_pattern(p / 14.0 + drifts[0], 0) + (_pattern(p / 3.1 + drifts[1], 1) - 0.5) * 0.34
				+ (_pattern(Vector2(-p.y, p.x) / 0.83 + drifts[2], 1) - 0.5) * 0.15)
		var x := maxf(n - cut.x, 0.0)
		left = exp(-62.0 * x * x / (x + 0.13) * (0.7 + 0.3 / (up + 0.12)))
	if ice > 0.001:
		var t := 102000.0 / (6371.0 * up + sqrt(6371.0 * 6371.0 * up * up + 102000.0))
		var p := Vector2(d.x, d.z) * t
		var x := maxf(_pattern(p / 58.0 + drifts[3], 2) * 0.60 + _pattern(Vector2(p.x * 0.94 + p.y * 0.342, p.y * 0.94 - p.x * 0.342) / 21.0 + drifts[4], 2) * 0.27
				+ _pattern(p / 6.1 + drifts[5], 2) * 0.13 - cut.y, 0.0)
		left *= exp(-3.9 * x * x / (x + 0.40) * 1.1)
	return left


## Share of the sky that heaps really hide on average: their rags let light through.
static func _covered() -> float:
	return cover * (0.58 + 0.42 * cover)


static func _ring(c: float, g: float) -> float:
	return (1.0 - g * g) / (12.5663706 * pow(1.0 + g * g - 2.0 * g * c, 1.5))


## The same as cloud_light in the shader.
static func _cloud_light(beam: Vector3, nu: float, sun_up: float, look_up: float, tau: float, before: float, peak: float) -> Vector3:
	var thin := exp(-0.30 * tau)
	var through := 1.0 / (1.0 + 0.14 * tau)
	var body := 1.0 - 0.65 * thin
	var level := lerpf(1.0, 0.43 + 0.86 * look_up, 1.0 - through)
	var share := (PI * peak * exp(-0.45 * before) * thin
			+ 0.50 * body * maxf(0.5 - 0.5 * nu, 0.0) * exp(-0.09 * before) * (1.0 - 0.75 * look_up)
			+ 0.20 * body * (1.0 - smoothstep(0.02, 0.20, sun_up)) * exp(-0.03 * before)
			+ maxf(sun_up, 0.0) * through * (1.0 - thin) * level)
	return (beam * share + over * (0.85 * through * level)) * Vector3(0.94, 1.0, 1.08).lerp(Vector3.ONE, through) + ground * (0.55 * (1.0 - thin))


const _TOWARDS: Array[Vector3] = [Vector3(0.906, 0.423, 0.0), Vector3(-0.906, 0.423, 0.0), Vector3(0.0, 1.0, 0.0), Vector3(0.0, 0.423, 0.906), Vector3(0.0, 0.423, -0.906)]
static var _clouds_there := false
static var _gaps := PackedFloat32Array([1.0, 1.0, 1.0, 1.0, 1.0])      # towards each side: how much of the bare sky is left
static var _lit := PackedVector3Array([Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO])      # and what the clouds shine there


## What an average cloud on each side does to the five lobes.
static func _cloud_sides() -> void:
	# measured on the pattern: this much water gives the light of all its lumps together, to about a fifth
	var tau := 0.7 * ((1.0 - cut.x) * 28.0 if cut.x > 0.0 else 28.0 - cut.x * 62.0)
	var veil := 0.80 * pow(ice, 3.3)
	for i in 5:
		var up := _TOWARDS[i].y
		var nu := _TOWARDS[i].dot(light_dir)
		var a := (1.0 - exp(-veil * (0.6 + 0.4 / (up + 0.15)))) * exp(-0.10 / (up + 0.05))
		var b := _covered() * exp(-0.023 / (up + 0.01))
		var lit := Vector3.ZERO
		if a > 0.0:
			lit = _cloud_light(light_high, nu, light_dir.y + 0.05, up, veil, veil, _ring(nu, 0.80) * 0.75 + 0.02) * (a * (1.0 - b))
		if b > 0.0:
			lit += _cloud_light(light_low, nu, light_dir.y, up, tau, tau, _ring(nu, 0.84) * 0.68 + 0.02) * b
		_lit[i] = lit
		_gaps[i] = (1.0 - a) * (1.0 - b)
		sides[i] = sides[i] * _gaps[i] + lit


# --- the sky on the screen ---------------------------------------------------------------------------------------

## The material for a Sky. Give that Sky a radiance size of 32: this one changes every frame, and nothing reads its reflections.
static func sky_material() -> ShaderMaterial:
	if _suns.is_empty():
		_load()
	var air: Resource = load("res://assets/baked/sky/air.res")
	var m := ShaderMaterial.new()
	m.shader = load("res://src/shaders/heavens_sky.gdshader")
	var images := _sky_images()
	var table := ImageTexture3D.new()
	table.create(Image.FORMAT_RGBE9995, _round, _high, images.size(), false, images)
	m.set_shader_parameter(&"air", table)
	for row: Array in [[&"stars", Image.FORMAT_RGBA8, false], [&"milky", Image.FORMAT_R8, false], [&"moon", Image.FORMAT_R8, true], [&"clouds", Image.FORMAT_RGB8, true]]:
		var size: Vector2i = air.get_meta(StringName(String(row[0]) + "_size"))
		var image := Image.create_from_data(size.x, size.y, false, row[1], air.get_meta(row[0]))
		if row[2]:
			image.generate_mipmaps()
		m.set_shader_parameter({&"stars": &"stars", &"milky": &"milky", &"moon": &"moon_map", &"clouds": &"heaps"}[row[0]], ImageTexture.create_from_image(image))
	return m


## Each frame: what has changed since the last. `eye_open`: Eye.open.
static func show(m: ShaderMaterial, eye_open: float) -> void:
	if m == null:
		return
	var e := eye_open
	m.set_shader_parameter(&"eye", e)
	m.set_shader_parameter(&"night_up", NIGHT_UP * e)
	m.set_shader_parameter(&"night_side", NIGHT_SIDE * e)
	m.set_shader_parameter(&"ground", ground * e)
	var n := _suns.size() * 2.0
	m.set_shader_parameter(&"sun_dir", sun_dir)
	m.set_shader_parameter(&"sun_at", Vector3((_sun_at.x + _sun_at.y + 0.5) / n, _sun_at.z * e if _sun_at.z > 1.0e-10 else 0.0, 0.0))
	var r := 0.0046525 / sun_far
	var h := asin(clampf(sun_dir.y, -1.0, 1.0))
	m.set_shader_parameter(&"sun_shape", Vector2(r, _pressed(sun_true)))
	m.set_shader_parameter(&"sun_top", _through(sin(maxf(h + r * 0.7, 0.0048)), 0) * (e / (r * r)))
	m.set_shader_parameter(&"sun_foot", _through(sin(maxf(h - r * 0.7, 0.0048)), 0) * (e / (r * r)))
	m.set_shader_parameter(&"moon_dir", moon_dir)
	var moon_sky := moon_power * _moon_at.z
	m.set_shader_parameter(&"moon_at", Vector3((_moon_at.x + _moon_at.y + 0.5) / n, _moon_at.z * e if moon_sky.y > _sun_at.z * 1.0e-4 else 0.0, 0.0))
	m.set_shader_parameter(&"moon_tint", moon_power)
	r = 0.0045201 / moon_far
	var angle := acos(clampf(2.0 * moon_lit - 1.0, -0.9999, 0.9999))
	var part := 1.0 - sin(angle * 0.5) * tan(angle * 0.5) * log(1.0 / tan(angle * 0.25))      # a grey ball of dust seen at this phase
	var through := _through(sin(maxf(asin(clampf(moon_dir.y, -1.0, 1.0)), 0.0048)), 0)
	var disc := through * moon_power * (e / (r * r * maxf(part, 0.02)))
	m.set_shader_parameter(&"moon_disc", disc)
	m.set_shader_parameter(&"moon_ash", through * Vector3(0.90, 0.99, 0.95) * (FULL_MOON * 1.0e-4 * pow(1.0 - moon_lit, 1.3) * e / (r * r * moon_far * moon_far)))
	m.set_shader_parameter(&"moon_shape", Vector3(r, _pressed(moon_true), maxf(disc.x, maxf(disc.y, disc.z)) * 1.45))
	m.set_shader_parameter(&"moon_sun", moon_sun)
	m.set_shader_parameter(&"moon_face", moon_face)
	m.set_shader_parameter(&"stars_turn", stars_turn)
	m.set_shader_parameter(&"seconds", hour * HOUR_LASTS)
	m.set_shader_parameter(&"light_dir", light_dir)
	m.set_shader_parameter(&"light_low", light_low * e)
	m.set_shader_parameter(&"light_high", light_high * e)
	m.set_shader_parameter(&"cloud_sky", over * e)
	m.set_shader_parameter(&"cut", Vector4(cut.x, cut.y, cover, ice))
	m.set_shader_parameter(&"drift_0", drifts[0])
	m.set_shader_parameter(&"drift_1", drifts[1])
	m.set_shader_parameter(&"drift_2", drifts[2])
	m.set_shader_parameter(&"drift_3", drifts[3])
	m.set_shader_parameter(&"drift_4", drifts[4])
	m.set_shader_parameter(&"drift_5", drifts[5])


## How flat the air presses a disc that stands here: 1 high up, 0.83 on the horizon.
static func _pressed(d: Vector3) -> float:
	var h := asin(clampf(d.y, -1.0, 1.0))
	var above := lifted(Vector3(cos(h + 0.004), sin(h + 0.004), 0.0))
	var below := lifted(Vector3(cos(h - 0.004), sin(h - 0.004), 0.0))
	return (asin(above.y) - asin(below.y)) / 0.008
