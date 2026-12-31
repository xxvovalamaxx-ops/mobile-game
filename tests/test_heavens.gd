extends RefCounted
## Checks for src/world/heavens.gd: the sky stands where it really stands, its light is steady, and what lights the
## rooms is what one sees. Called by run_tests.gd (`t`); by itself: `res://tests/x_bench_sky.tscn -- --check`.
##
## The positions are held against two published sources: the worked examples in Meeus, Astronomical Algorithms (1992),
## and NASA/JPL Horizons (DE441) for a place at 48.5 N 17 E on the very days of the game.

const LUM := Heavens.LUM
## Horizons, airless, seen from the ground. Hours UT after 5 October 2126 0:00, then bearing and height of the sun, of the moon, share lit.
const HORIZONS := [
	[0.0, 27.515837, -42.920634, 151.620543, 52.665021, 0.8957597],
	[6.0, 108.159879, 9.404993, 265.375575, 23.525180, 0.8849455],
	[21.0, NAN, NAN, 92.325445, 23.230994, 0.8368146],
	[24.0, NAN, NAN, 134.263475, 49.964094, 0.8296064],
	[30.0, NAN, NAN, 257.706683, 32.348922, 0.8166138],
	[45.0, NAN, NAN, 82.766848, 16.562042, 0.7591577],
]

var t: Node


func run(tests: Node) -> void:
	t = tests
	print("\n== the sky: where it stands and what it gives")
	var was := [Heavens.on, Heavens.hour, Heavens.day]
	Heavens.on = true
	_known_dates()
	_this_october()
	_steady()
	_agrees()
	_cost()
	Heavens.hour = was[1]
	Heavens.day = was[2]
	Heavens.work_out()
	Heavens.on = was[0]


func _at(day: int, hour: float) -> void:
	Heavens.day = day + floori(hour / 24.0)
	Heavens.hour = fposmod(hour, 24.0)
	Heavens.work_out()


func _at_julian(jd: float) -> void:
	var past := (jd - Heavens.NOON) / Heavens.DAY + 0.5
	_at(floori(past), (past - floorf(past)) * 24.0)


## Right ascension and declination, degrees, seen from the middle of the earth.
func _on_equator(d: Vector3) -> Vector2:
	var e := Heavens.stars_turn.transposed() * d
	return Vector2(fposmod(rad_to_deg(atan2(e.y, e.x)), 360.0), rad_to_deg(asin(e.z)))


func _apart(a: Vector2, b: Vector2) -> float:
	return Vector2((a.x - b.x) * cos(deg_to_rad(a.y)), a.y - b.y).length()


func _known_dates() -> void:
	_at_julian(2448908.5)
	var sun := _apart(_on_equator(Heavens.sun_true), Vector2(198.38083, -7.78507))
	_at_julian(2448724.5)
	var far := Heavens.moon_far * 384400.0
	var moon := _apart(_on_equator((Heavens.moon_true * far + Vector3(0.0, 6371.0, 0.0)).normalized()), Vector2(134.688470, 13.768368))
	t.check(sun < 0.01 and moon < 0.03, "sun and moon stand where the book has them on 13 October and 12 April 1992", "off by %.4f and %.4f degrees" % [sun, moon])


func _this_october() -> void:
	var worst_sun := 0.0
	var worst_moon := 0.0
	var worst_lit := 0.0
	for row: Array in HORIZONS:
		# 69 seconds: the clock of the orbits against the turning earth, as Horizons has it for that year.
		_at_julian(2497842.5 + (row[0] + 69.18 / 3600.0) / 24.0)
		if not is_nan(row[1]):
			worst_sun = maxf(worst_sun, rad_to_deg(Heavens.sun_true.angle_to(Heavens.of_compass(row[1], sin(deg_to_rad(row[2]))))))
		worst_moon = maxf(worst_moon, rad_to_deg(Heavens.moon_true.angle_to(Heavens.of_compass(row[3], sin(deg_to_rad(row[4]))))))
		worst_lit = maxf(worst_lit, absf(Heavens.moon_lit - row[5]))
	t.check(worst_sun < 0.03 and worst_moon < 0.05 and worst_lit < 0.002, "and where JPL Horizons has them over the clinic in October 2126",
			"off by %.3f and %.3f degrees, share lit by %.4f" % [worst_sun, worst_moon, worst_lit])
	_at(0, 12.0)
	var south := Heavens.sun_dir
	t.check(absf(rad_to_deg(asin(south.y)) - 36.8) < 0.15 and south.z > 0.6, "the noon sun stands 37 degrees high before the front", "%s" % south)
	_at(0, 17.0)
	t.check(Heavens.sun_dir.x < -0.8 and Heavens.sun_dir.y > 0.0, "the evening sun comes from the left of the front", "%s" % Heavens.sun_dir)
	var up := 0.0
	for i in 96:
		_at(0, 15.5 + i * 0.25)
		if Heavens.moon_dir.y > 0.0 and Heavens.sun_dir.y < 0.0:
			up += 0.25
	_at(0, 23.0)
	t.check(up > 8.0 and Heavens.moon_lit > 0.6, "the first night has its moon", "up %.1f hours of the dark, %.0f %% lit" % [up, Heavens.moon_lit * 100.0])


## Every light, in one row of numbers.
func _lights() -> PackedFloat32Array:
	var out := PackedFloat32Array()
	for v: Vector3 in [Heavens.sun_beam, Heavens.moon_beam, Heavens.sides[0], Heavens.sides[1], Heavens.sides[2], Heavens.sides[3], Heavens.sides[4], Heavens.ground]:
		out.append(v.dot(LUM))
	return out


func _steady() -> void:
	Heavens.forced = 0.0
	# Light only falls while the sun goes down.
	var before := INF
	var rises := 0
	for i in 390:
		_at(0, 12.0 + i / 60.0)
		var all := (Heavens.card(Vector3.UP) + Heavens.sun_beam * maxf(Heavens.sun_dir.y, 0.0)).dot(LUM)
		if all > before * 1.0005:
			rises += 1
		before = all
	t.check(rises == 0, "from noon to dark the light only falls", "%d minutes it rose" % rises)
	# In two whole days no minute falls out of line with the one before and the one after it: neither at sunrise nor at
	# moonset nor at midnight. (Dusk itself is quick: a seventh of the light goes every minute.)
	var rows: Array[PackedFloat32Array] = []
	var worst := 0.0
	var where := ""
	for i in 2 * 24 * 60:
		_at(0, i / 60.0)
		rows.append(_lights())
		if i < 2:
			continue
		var a := rows[i - 2]
		var b := rows[i - 1]
		var c := rows[i]
		var whole := b[2] + b[3] + b[4] + b[5] + b[6] + b[0] * 0.3 + b[1] * 0.3
		for k in b.size():
			var kink := absf(b[k] - (a[k] + c[k]) * 0.5) / whole
			if kink > worst:
				worst = kink
				where = "%d at %.2f h" % [k, (i - 1) / 60.0]
	t.check(worst < 0.02, "nothing jumps from one minute to the next in two days", "at most %.1f %% out of line (light %s)" % [worst * 100.0, where])
	Heavens.forced = -1.0


## The light the five lobes give a floor and four walls against the sky itself, added up direction by direction; and that
## `card` says the same of the floor and of the four walls together (one wall alone it can only tell roughly: four numbers).
func _by_lobes(n: Vector3) -> Vector3:
	var s := Heavens.sides
	var all := s[0] + s[1] + s[3] + s[4]
	if n.y > 0.5:
		return s[2] * 0.5 + all * 0.125
	var i := (0 if n.x > 0.0 else 1) if n.x != 0.0 else (3 if n.z > 0.0 else 4)
	var across := (s[3] + s[4]) if n.x != 0.0 else (s[0] + s[1])
	return s[2] * 0.125 + s[i] * 0.25 + across * 0.0625


func _agrees() -> void:
	var worst := 0.0
	var where := ""
	var floors := 0.0
	var walls := 0.0
	for clouds: float in [0.0, 0.5]:
		Heavens.forced = clouds
		for hour: float in [12.0, 15.5, 17.2, 17.8, 18.4, 23.0, 6.0]:
			_at(0, hour)
			for n: Vector3 in [Vector3.UP, Vector3.RIGHT, Vector3.LEFT, Vector3.BACK, Vector3.FORWARD]:
				var sum := Vector3.ZERO
				for i in 24:
					var e := pow((i + 0.5) / 24.0, 2.0) * PI * 0.5
					var de := 2.0 * (i + 0.5) / 24.0 * PI * 0.5 / 24.0
					for k in 48:
						var f := (k + 0.5) / 48.0 * TAU
						var d := Vector3(cos(e) * cos(f), sin(e), cos(e) * sin(f))
						if d.dot(n) > 0.0:
							sum += Heavens.look(d) * d.dot(n) * cos(e) * de * TAU / 48.0 / PI
				# the bright ring close round the sun and the moon is part of their beams
				var ring := Heavens._ring_of(Heavens._sun_at) * maxf(n.dot(Heavens.sun_dir), 0.0) + Heavens._ring_of(Heavens._moon_at) * Heavens.moon_power * maxf(n.dot(Heavens.moon_dir), 0.0)
				var told := (_by_lobes(n) + ring).dot(LUM)
				walls += (Heavens.card(n) - Heavens.ground * (0.5 - 0.5 * n.y) - _by_lobes(n)).dot(LUM) / _by_lobes(n).dot(LUM) if n.y == 0.0 else 0.0
				if n.y == 1.0:
					floors = maxf(floors, absf(Heavens.card(n).dot(LUM) / _by_lobes(n).dot(LUM) - 1.0))
				var off := absf(told / maxf(sum.dot(LUM), 1e-12) - 1.0)
				if off > 0.2:
					print("      %s at %.1f h, cover %.1f: %s for %s" % [n, hour, clouds, told, sum.dot(LUM)])
				if off > worst:
					worst = off
					where = "%s at %.1f h, cover %.1f: %s for %s" % [n, hour, clouds, told, sum.dot(LUM)]
	Heavens.forced = -1.0
	t.check(floors < 0.001 and absf(walls) / 56.0 < 0.08, "card() tells the light of the lobes", "floor %.4f, walls on average %+.3f off" % [floors, walls / 56.0])
	t.check(worst < 0.25, "the light on floors and walls is the light of the sky one sees", "at most %.0f %% off (%s)" % [worst * 100.0, where])


func _cost() -> void:
	_at(0, 17.0)
	var began := Time.get_ticks_usec()
	for i in 500:
		Heavens.hour = 17.0 + i * 0.001
		Heavens.work_out()
	var each := (Time.get_ticks_usec() - began) / 500.0
	began = Time.get_ticks_usec()
	for i in 1000:
		Heavens.look(Vector3(0.6, 0.3, 0.74))
	var glance := (Time.get_ticks_usec() - began) / 1000.0
	var sky := Heavens.sky_material()
	began = Time.get_ticks_usec()
	for i in 200:
		Heavens.show(sky, 1.0 + i * 0.01)
	var told := (Time.get_ticks_usec() - began) / 200.0
	t.check(each < 200.0 and glance < 20.0 and told < 300.0, "working it all out is cheap", "%.0f microseconds, %.1f for a look in one direction, %.0f to tell the shader" % [each, glance, told])
