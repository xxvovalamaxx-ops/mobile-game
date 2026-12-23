class_name Eye
## The eye that looks at all this. Between noon and a moonlit room there is a factor of a million; a screen shows a hundred.
## The eye opens within half a minute or more in the dark and closes within a second in the light, and that is what `open` is:
## every light is multiplied by it before it reaches a surface. In the real dark it also stops seeing colour (`rods`).

const BRIGHTEST := 32000.0      # it cannot open further than this against the plain overcast day: starlight stays black indoors

static var open := 1.0
static var rods := 0.0          # 0: full colour, 1: only light and dark


## `seen`: how bright the surroundings are, in Heavens units.
static func adapt(seen: float, delta: float) -> void:
	var want := wanted(seen)
	if want < open:      # shutting takes a second
		open = exp(lerpf(log(open), log(want), 1.0 - exp(-delta * 1.6)))
	else:                # opening: twice as far with every second as far as a dim room goes, then slowly, most of a minute into the real dark
		open = exp(move_toward(log(open), log(want), delta * lerpf(0.75, 0.11, smoothstep(40.0, 130.0, open))))
	rods = _rods()


## Where it settles. It never makes a night into a day: the dark stays darker than the bright.
static func wanted(seen: float) -> float:
	var s := maxf(seen, 1e-9)
	return clampf(0.9 / s if s > 1.0 else 0.9 * pow(s, -0.82), 0.05, BRIGHTEST)


static func settle(seen: float) -> void:
	open = wanted(seen)
	rods = _rods()


static func _rods() -> float:
	return smoothstep(5.0, 9.0, log(open))      # colour begins to go at 150 and is gone at 8000
