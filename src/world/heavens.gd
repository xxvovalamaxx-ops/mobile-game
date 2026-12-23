class_name Heavens
## The real sky over the clinic: where sun and moon stand at this hour, and how much light comes from every part of the sky.
## Extra "heavens". Off: nothing here runs, and `real_sky` is 0 for every shader.
##
## The place and the day are fixed facts (docs/swarm/HEAVENS.md): 48.5 degrees north, the front of the clinic looks to
## compass bearing 160, and the story begins on 14 October 2126. Hours are true local solar time: the sun is highest at 12.
##
## Unit of all light here: 1.0 is a white card under the white overcast the game was built with, about 2500 candela a
## square metre. A clear noon sun is near 10, a full moon near 0.00003. Nothing is brightened to look good: the eye does that (Eye).
##
## THIS IS THE FIRST ROUGH VERSION, right in its directions and orders of magnitude, so that everybody can plug in.
## SKY replaces the inside; the names and units below stay.

const LATITUDE := 48.5
const FRONT := 160.0            # compass bearing of world +Z
const HOUR_LASTS := 180.0       # seconds of play for one hour outside

static var on := false
static var hour := 16.0         # 0..24
static var day := 0             # days since 14 October 2126

static var sun_dir := Vector3.UP       # towards it
static var moon_dir := Vector3.UP
static var moon_lit := 1.0             # share of its face that is lit
## A white card held square to it, after air and clouds. Linear RGB.
static var sun_beam := Vector3.ZERO
static var moon_beam := Vector3.ZERO
## Brightness of the sky in direction d is about the sum of sides[i] * max(0, d towards i)^2, for d above the horizon.
## Order: +x -x +y +z -z. The five squares add up to 1 everywhere, so an even sky of brightness 1 has all five at 1.
static var sides := PackedVector3Array([Vector3.ONE, Vector3.ONE, Vector3.ONE, Vector3.ONE, Vector3.ONE])
static var rain := 0.0                 # 0..1, only under thick cloud
static var ground := Vector3(0.1, 0.1, 0.08)      # brightness of the ground and the trees all round


## Once per start. `at` below 0: late afternoon, two hours before sunset.
static func begin(at := -1.0) -> void:
	on = true
	hour = at if at >= 0.0 else 15.5
	day = 0
	work_out()


static func tick(delta: float) -> void:
	hour += delta / HOUR_LASTS
	if hour >= 24.0:
		hour -= 24.0
		day += 1
	work_out()


static func work_out() -> void:
	sun_dir = _stand(-8.1 - 0.37 * (day + hour / 24.0), (hour - 12.0) * 15.0)
	moon_dir = _stand(17.0, (hour - 2.5) * 15.0 - day * 12.2)
	moon_lit = 0.86
	var high := sun_dir.y
	var red := exp(-0.10 / maxf(high + 0.03, 0.012))
	sun_beam = Vector3(red, pow(red, 1.6), pow(red, 2.9)) * 11.0 * smoothstep(-0.015, 0.01, high)
	moon_beam = Vector3(1.0, 0.95, 0.87) * 2.4e-5 * smoothstep(0.0, 0.15, moon_dir.y)
	var up := Vector3(0.62, 0.80, 1.05) * maxf(1.3 * smoothstep(-0.31, 0.45, high) ** 3.4, 1.2e-7 + 2.0e-7 * maxf(moon_dir.y, 0.0))
	var glow := Vector3(1.0, 0.62, 0.36) * 0.5 * exp(-pow((high - 0.02) / 0.12, 2.0))
	for i in 5:
		var side: Vector3 = [Vector3.RIGHT, Vector3.LEFT, Vector3.UP, Vector3.BACK, Vector3.FORWARD][i]
		sides[i] = up * (1.0 if i == 2 else 1.35) + glow * maxf(side.dot(Vector3(sun_dir.x, 0.0, sun_dir.z).normalized()), 0.0)
	ground = (card(Vector3.UP) + sun_beam * maxf(high, 0.0) + moon_beam * maxf(moon_dir.y, 0.0)) * Vector3(0.12, 0.13, 0.08)


## How bright the sky is in one direction (without the discs of sun and moon).
static func look(d: Vector3) -> Vector3:
	if d.y <= 0.0:
		return ground
	return sides[0 if d.x > 0.0 else 1] * d.x * d.x + sides[2] * d.y * d.y + sides[3 if d.z > 0.0 else 4] * d.z * d.z


## What a white card facing `n` gets from the whole open sky and the ground.
static func card(n: Vector3) -> Vector3:
	var c := cards()
	var v := Vector4(n.x, n.y, n.z, 1.0)
	return Vector3(maxf(c[0].dot(v), 0.0), maxf(c[1].dot(v), 0.0), maxf(c[2].dot(v), 0.0))


## The same for every direction at once: red, green, blue, each dot(vec4(n, 1), this).
static func cards() -> Array[Vector4]:
	var out: Array[Vector4] = []
	for k in 3:
		var level := (sides[0][k] + sides[1][k] + sides[3][k] + sides[4][k]) * 0.0833 + sides[2][k] * 0.1667
		out.append(Vector4((sides[0][k] - sides[1][k]) * 0.1875, (level - ground[k] * 0.5), (sides[3][k] - sides[4][k]) * 0.1875, level + ground[k] * 0.5))
	return out


## The sky on the screen, once it is painted (null: a plain one stands in), and what changes in it from frame to frame.
static func sky_material() -> ShaderMaterial:
	return null


static func show(_material: ShaderMaterial, _eye_open: float) -> void:
	pass


## World direction of a body with this declination, so many degrees past south (negative: before).
static func _stand(declination: float, past: float) -> Vector3:
	var dec := deg_to_rad(declination)
	var h := deg_to_rad(past)
	var lat := deg_to_rad(LATITUDE)
	var south := cos(dec) * cos(h) * sin(lat) - sin(dec) * cos(lat)
	var west := cos(dec) * sin(h)
	var up := cos(dec) * cos(h) * cos(lat) + sin(dec) * sin(lat)
	return of_compass(rad_to_deg(atan2(west, south)) + 180.0, up)


## `bearing`: degrees from north by east. `up`: sine of the height.
static func of_compass(bearing: float, up: float) -> Vector3:
	var a := deg_to_rad(bearing - FRONT)
	var flat := sqrt(maxf(1.0 - up * up, 0.0))
	return Vector3(-sin(a) * flat, up, cos(a) * flat)
