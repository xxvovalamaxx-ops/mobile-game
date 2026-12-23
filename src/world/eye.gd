class_name Eye
## The eye that looks at all this. Between noon and a moonlit room there is a factor of a million; a screen shows a hundred.
## The eye opens within half a minute or more in the dark and closes within a second in the light, and that is what `open` is:
## every light is multiplied by it before it reaches a surface. In the real dark it also stops seeing colour (`rods`).

const BRIGHTEST := 1200.0       # it cannot open further than this against the plain overcast day

static var open := 1.0
static var rods := 0.0          # 0: full colour, 1: only light and dark


## `seen`: how bright the surroundings are, in Heavens units.
static func adapt(seen: float, delta: float) -> void:
	var want := wanted(seen)
	var speed := 1.1 if want < open else 0.045      # shutting is quick, opening is slow
	open = exp(lerpf(log(open), log(want), 1.0 - exp(-delta * speed)))
	rods = smoothstep(120.0, BRIGHTEST * 0.8, open)


## Where it settles. It never makes a night into a day: the dark stays darker than the bright.
static func wanted(seen: float) -> float:
	return clampf(0.34 * pow(maxf(seen, 1e-9) / 0.34, -0.82), 0.05, BRIGHTEST)


static func settle(seen: float) -> void:
	open = wanted(seen)
	rods = smoothstep(120.0, BRIGHTEST * 0.8, open)
