"""Which parts of the sky are traced. No Blender in here: heavens.py and heavens_pack.py both read it."""
import math

FRONT = 160.0       # compass bearing of +z (heavens.gd has it too)
# Where sun and moon can stand at 48.5 degrees north: height, first and last bearing, how many.
RINGS = ((3.0, 50.0, 310.0, 13), (13.0, 60.0, 300.0, 12), (24.0, 70.0, 290.0, 10), (36.0, 84.0, 276.0, 8), (49.0, 102.0, 258.0, 5), (64.0, 150.0, 210.0, 2))
SIDES = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1))


def directions():
    out = []
    for height, first, last, count in RINGS:
        for i in range(count):
            bearing = first if count == 1 else first + (last - first) * i / (count - 1)
            a, e = math.radians(bearing - FRONT), math.radians(height)
            out.append((-math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)))
    return out


def layers():
    return [f"side{i}" for i in range(5)] + ["ground"] + [f"sun{i:02d}" for i in range(len(directions()))]
