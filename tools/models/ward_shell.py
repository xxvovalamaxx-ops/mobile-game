"""The ward's walls, ceiling and floorboards, after the rain has had fifty years at them.

  blender -b --factory-startup -P tools/models/ward_shell.py -- [--only walls|ceiling|floor] [--look out.png]

The kitchen's recipe (kitchen_shell.py, kitchen_form.py): plaster blown off its laths in places, oil paint
over it in plates that crack and curl; the walls' own are made by room_walls.py. True positions in the game's metres.
One history. Rain comes in by the crack in the roof (3.3, 1.9). It creeps along the ceiling to the
north wall and comes down behind the first bed; it drips on the boards under the crack, and they
have gone. The window sill leaks a little too. Everywhere else is dry, and only the air got at it.
A corner's colour says what it is (Body.bare): r kind, g torn edge, b its own number, a how far
lifted; on a floorboard a is how bare feet have walked it.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy                                                         # noqa: E402
import numpy as np                                                 # noqa: E402
import kitchen_kit as kit                                          # noqa: E402
from kitchen_form import Body, Grid, cells, distance, fbm, flat, jag, perlin, smooth, turned   # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ONLY = ARGS[ARGS.index("--only") + 1] if "--only" in ARGS else ""
OUT = os.path.join(kit.ROOT, "assets", "models", "own", "ward")
KINDS = dict(ceiling=0, paint=1, coat=2, lath=3, dark=4, board=5, plank=6, joist=7)
H = 3.0
UP = 3.2
WEST, EAST, NORTH, SOUTH = 0.1, 5.9, -0.8, 4.5
CRACK = (3.3, 1.9)
TRAIL = [(3.0, 4.6), (2.92, 3.8), (2.62, 2.9), (2.25, 2.1), (1.9, 1.5), (1.5, 1.0)]

kit.reset()


def laths(b, at, along, up, x0, x1, y0, y1, rng, whole=0.72):
    """Split laths nailed up by eye, a finger between them; some have snapped."""
    m0 = np.stack([np.array(along, float), np.array(up, float), np.cross(along, up)], 1)
    y = y0
    while y < y1:
        tilt = rng.normal(0, 0.012)
        cut = x0 + (x1 - x0) * rng.uniform(0.3, 0.7) if rng.random() > whole else None
        for s0, s1 in ([(x0, x1)] if cut is None else [(x0, cut - rng.uniform(0.0, 0.05)), (cut + rng.uniform(0.0, 0.07), x1)]):
            if s1 - s0 < 0.03:
                continue
            c = at(np.array([[(s0 + s1) / 2, y]]), np.array([0.0052]))[0]
            m = m0 @ turned(0, rng.normal(0, 0.10) if cut else 0, tilt + (rng.normal(0, 0.05) if cut else 0))
            hx, hy = (s1 - s0) / 2, 0.0145 + rng.uniform(-0.002, 0.002)
            k = len(b.parts)
            b.block((-hx, -hy, -0.0036), (hx, hy, 0.0036), "lath", 0.001, grain=0, wob=0.0016, seed=int(abs(y) * 900) % 97, step=0.16)
            q, t, mat, flow, _ = b.parts[k]
            b.parts[k] = (c + q @ m.T, t, mat, flow, np.broadcast_to(np.array((0, 0, float(rng.random()), 0)), (len(q), 4)))
        y += 0.0385


# The skirting still in place: from, to, lean, how far it stands off, tip, seed, and a number for each of its two parts.
BOARDS = {
    "north": ((WEST, UP, NORTH), (1, 0, 0), [(0.0, 1.5513, 0.0269, 0.0017, 0.0, 0, 0.605, 0.165), (1.5533, 2.8226, 0.0142, 0.0035, -0.0028, 18, 0.196, 0.13), (2.8246, 4.8895, 0.0183, 0.0023, -0.0011, 17, 0.441, 0.36)]),
    "west": ((WEST, UP, SOUTH), (0, 0, -1), [(0.0, 1.9175, 0.0087, 0.009, -0.0006, 0, 0.485, 0.461), (1.9195, 4.2658, 0.0462, 0.0074, -0.0055, 44, 0.376, 0.716), (4.2678, 5.3, 0.0497, 0.007, -0.0075, 28, 0.829, 0.472)]),
    "east": ((EAST, UP, NORTH), (0, 0, 1), [(0.0, 1.128, 0.0328, 0.0022, 0.005, 0, 0.809, 0.671), (1.13, 2.6459, 0.0061, 0.0058, 0.0021, 79, 0.901, 0.624), (4.7851, 5.3, 0.0169, 0.0085, -0.0019, 64, 0.284, 0.649)]),
    "south": ((EAST, UP, SOUTH), (-1, 0, 0), [(0.0, 1.234, 0.0149, 0.0111, -0.0041, 0, 0.202, 0.003), (3.66, 5.3626, 0.0428, 0.0118, -0.0096, 65, 0.549, 0.896), (5.3646, 5.8, 0.0257, 0.0022, 0.0084, 15, 0.246, 0.348)]),
}


def walls():
    """Only what stands against them, let go of here and there: the plaster itself is room_walls.py's."""
    b = Body("skirting")
    for origin, along, lengths in BOARDS.values():
        at = flat(origin, along, (0, 1, 0))
        for s0, s1, lean, slip, tip, seed, *own in lengths:
            m = np.stack([np.array(along, float), np.array((0, 1.0, 0)), np.cross(along, (0, 1, 0))], 1) @ turned(lean, 0, tip)
            for (lo, hi), mine in zip((((0, 0.004, 0.0), (0, 0.128, 0.017)), ((0, 0.128, 0.0), (0, 0.146, 0.011))), own):
                k = len(b.parts)
                hx = (s1 - s0) / 2 - 0.002
                b.block((-hx, lo[1], lo[2]), (hx, hi[1], hi[2]), "board", 0.003, grain=0, wob=0.0014, seed=seed, step=0.11)
                q, t, mat, flow, _ = b.parts[k]
                b.parts[k] = (at(np.array([[(s0 + s1) / 2, 0.0]]), np.array([0.0105 + slip]))[0] + q @ m.T, t, mat, flow, np.broadcast_to(np.array((0, 0, mine, 0)), (len(q), 4)))
    return [b]


def turned_in(x, z, grow=0.0):
    """Below 1 inside the crack in the roof (ward_roof.py makes its edge; it hangs turned by 0.25)."""
    a = 0.25
    dx, dz = x - CRACK[0], z - CRACK[1]
    u, v = dx * math.cos(a) - dz * math.sin(a), dx * math.sin(a) + dz * math.cos(a)
    return np.hypot(u / (0.90 + grow), v / (0.48 + grow))


def ceiling():
    b = Body("flakes")
    at = flat((WEST, UP + H, NORTH), (1, 0, 0), (0, 0, 1))      # looks down
    g = Grid(0.0, 0.0, 5.8, 5.3, 0.0045)
    X, Z = g.x + WEST, g.y + NORTH
    wx, wy = jag(g.x, g.y, 505, 0.6, 1.4)
    WX, WZ = wx + WEST, wy + NORTH
    # The way the water went: out from the crack, and along to the wall behind the first bed.
    t = np.clip(((WX - 3.5) * 1.0 + (WZ - 1.6) * -2.4) / (1.0 + 2.4 * 2.4) / 1.0, 0, 1)
    path = np.hypot(WX - (3.5 + t * 1.1), WZ - (1.6 - t * 2.45))
    soaked = np.maximum(1 - smooth(0.9, 2.0, turned_in(WX, WZ)), 0.9 * (1 - smooth(0.12, 0.55, path)))
    # Plaster: down round the crack, and in one more place it let go of the laths on its own.
    lost = np.minimum((turned_in(WX, WZ, 0.13) - 1) * 0.55 + 0.05 * fbm(wx, wy, 1.8, 3, 77), (np.hypot((WX - 4.62) / 0.42, (WZ + 0.35) / 0.5) - 1) * 0.4 + 0.05 * fbm(wx, wy, 2.2, 3, 78))
    lost = np.minimum(lost, (np.hypot((WX - 1.55) / 0.3, (WZ - 3.4) / 0.22) - 1) * 0.24 + 0.04 * fbm(wx, wy, 3.0, 3, 79))
    whole = g.inside(0.0) - 0.002
    sag = 0.03 * np.exp(-np.clip(lost, 0, 1) / 0.16) * smooth(-0.2, 0.5, fbm(g.x, g.y, 1.1, 2, 80))      # it bellies before it falls
    b.sheet(np.minimum(whole, lost), g, at, 0.012, "coat", depth=lambda p: 0.001 + g.read(sag, p) + 0.0012 * perlin(p[:, 0] * 17, p[:, 1] * 17, 5), step=0.26, tol=0.0085, small=0.004, ring=0, wob=0.004)
    rng = np.random.default_rng(505)
    for x0, x1, z0, z1 in ((3.9, 5.35, -0.79, 0.32), (1.1, 2.0, 3.05, 3.75)):
        v = np.array([(x0 - WEST, z0 - NORTH), (x1 - WEST, z0 - NORTH), (x1 - WEST, z1 - NORTH), (x0 - WEST, z1 - NORTH)])
        b.add(at(v, np.full(4, 0.0005)), [(0, 1, 2), (0, 2, 3)], "dark", v)
        laths(b, at, (1, 0, 0), (0, 0, 1), x0 - WEST, x1 - WEST, z0 - NORTH + 0.02, z1 - NORTH, rng, 0.62)
    cx, cz, own, crack = cells(wx, wy, 0.46, 509)
    F = 0.135 + 0.17 * fbm(wx, wy, 0.95, 4, 560) + 0.010 * fbm(wx, wy, 7, 3, 561) - 0.16 * soaked
    F = np.minimum(np.minimum(np.minimum(F, whole), np.minimum(whole, lost) - 0.012), crack - 0.0035 - 0.012 * smooth(0.45, 1.0, own) * smooth(-0.3, 0.5, fbm(wx, wy, 3, 3, 563)))
    F = np.where(own > 0.93, -1.0, F).astype(np.float32)
    near = distance(F > 0, g.g, 0.20)
    way = own * 47.0
    free = smooth(0.66, 0.70, own)
    out_ = np.clip((wx - cx) * np.cos(way) + (wy - cz) * np.sin(way) + 0.13, 0, 0.5)
    hang = np.clip(out_ * 0.012 * (1 - free) + free * (0.10 + 1.5 * np.mod(own * 13.7, 1.0)) * out_ ** 1.7, 0, 0.21).astype(np.float32)
    soft = smooth(0.2, 0.8, fbm(g.x, g.y, 2.6, 2, 564))

    def droop(p):
        k = 1 - np.clip(g.read(near, p) / 0.13, 0, 1)
        return 0.0142 + g.read(sag, p) + g.read(hang, p) + (0.0035 + 0.020 * g.read(soft, p)) * k ** 2.0
    b.sheet(F, g, at, 0.003, "ceiling", depth=droop, step=0.16, tol=0.0105, small=0.016, ring=(0.026,), own=lambda p: g.read(own, p), under="coat",
            lift=lambda p: np.clip((droop(p) - 0.014) / 0.08, 0, 1), wob=0.0008)
    return [b]


# ---------------------------------------------------------------- the floor

PITCH, GAP, THICK, BAY = 0.137, 0.0035, 0.021, 0.44


def off_trail(x, z):
    best = np.full(np.shape(x), 9.0)
    for (ax, az), (bx, bz) in zip(TRAIL, TRAIL[1:]):
        dx, dz = bx - ax, bz - az
        t = np.clip(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1)
        best = np.minimum(best, np.hypot(x - ax - dx * t, z - az - dz * t))
    return best


def eaten(x, z):
    """Above 0 the wood has rotted right through."""
    a = 0.36 - np.hypot((x - 3.62) / 1.25, (z - 1.72) / 0.8) * 0.36
    b = 0.17 - np.hypot((x - 4.4) / 0.75, (z + 0.55) / 0.5) * 0.17
    c = 0.05 - np.hypot((x - 0.18) / 0.5, (z - 1.5) / 0.9) * 0.05
    return np.maximum(np.maximum(a, b), c)


def floor():
    b = Body("boards")
    rng = np.random.default_rng(808)
    at = flat((0, UP - THICK, 0), (1, 0, 0), (0, 0, -1))
    n = int(math.ceil((EAST - WEST) / PITCH))
    for i in range(n):
        x0, x1 = WEST + i * PITCH + GAP * 0.5, min(WEST + (i + 1) * PITCH - GAP * 0.5, EAST)
        z = NORTH - rng.uniform(0.0, 2.0)
        while z < SOUTH:
            z1 = NORTH + round((z + rng.uniform(1.6, 3.4) - NORTH) / BAY) * BAY
            a, c = max(z, NORTH), min(z1, SOUTH)
            z = z1
            if c - a < 0.05:
                continue
            g = Grid(x0, -c + 0.0012, x1, -a - 0.0012, 0.004)
            Z = -g.y
            seed = int(rng.integers(1, 900))
            # Rot goes along the grain: far down a board, hardly across it, in long splinters.
            split = fbm(g.x * 9.0, Z * 0.9, 1.0, 4, 40 + i * 3) * 0.10 + fbm(g.x * 26.0, Z * 2.2, 1.0, 3, 60 + i * 5) * 0.05
            rot = eaten(g.x, Z) + split
            F = np.minimum(g.inside(0.0015) - 0.0010 - 0.0022 * np.maximum(fbm(g.x * 3.0, Z, 6.0, 3, seed), 0), -rot * 0.5)
            soft = smooth(-0.22, 0.0, eaten(g.x, Z) + split * 0.6)
            settle = rng.uniform(-0.0032, 0.0010) - (0.012 * rng.random() if eaten((x0 + x1) / 2, (a + c) / 2) > -0.1 else 0.0)
            cup, tip = rng.uniform(-0.2, 1.0) * 0.0026, rng.normal(0, 0.0016)
            mid = (x0 + x1) / 2
            free = rng.random() < 0.10                    # one end has sprung its nails

            def top(p, settle=settle, cup=cup, tip=tip, mid=mid, soft=soft, g=g, a=a, c=c, free=free, seed=seed):
                u = (p[:, 0] - mid) / (PITCH / 2)
                k = g.read(soft, p)
                q = -p[:, 1]
                spring = 0.011 * smooth(0.35, 0.0, (q - a)) if free else 0.0
                walked = np.exp(-(off_trail(p[:, 0], q) / 0.27) ** 2)
                return settle + cup * u * u * (1 - walked) + tip * u - 0.0016 * walked - 0.020 * k ** 2 + spring + 0.0009 * perlin(p[:, 0] * 9, q * 3, seed) - 0.004 * k * np.abs(perlin(p[:, 0] * 60, q * 6, seed + 3))
            tone = float(rng.random())
            b.sheet(F, g, at, THICK, "plank", edge="plank", depth=top, step=(0.055, 0.20), tol=0.0032, small=4e-4, ring=0.0, own=tone, under=None,
                    lift=lambda p: np.exp(-(off_trail(p[:, 0], -p[:, 1]) / 0.30) ** 2) * (0.8 + 0.4 * perlin(p[:, 0] * 5, p[:, 1] * 1.7, 9)), wob=0.0018, fine=0.12 if eaten(mid, (a + c) / 2) > -0.3 else 0.0)
    # What it is nailed to, and the dark between: seen where the boards have gone.
    z = NORTH + 0.02
    while z < SOUTH:
        for lo, hi in ((WEST, 2.2), (2.2, EAST)) if abs(z - 1.4) > 1.7 else ((2.2, EAST), (WEST, 2.2)):
            wet = float(eaten(np.array([(lo + hi) / 2]), np.array([z]))[0])
            b.block((lo, UP - THICK - 0.185, z - 0.024), (hi, UP - THICK - 0.002 - (0.006 if wet > 0 else 0), z + 0.024), "joist", 0.004, grain=0, wob=0.006, seed=int(z * 50) % 90, step=0.32, mask=(0, 0, float(rng.random()), 0))
        z += BAY
    v = np.array([(WEST, -SOUTH), (EAST, -SOUTH), (EAST, -NORTH), (WEST, -NORTH)])
    b.add(flat((0, UP - THICK - 0.10, 0), (1, 0, 0), (0, 0, -1))(v, np.zeros(4)), [(0, 1, 2), (0, 2, 3)], "dark", v)
    # Lengths of board that broke away and lie across the hole.
    for x, z, yaw, ln, y, roll in ((3.35, 1.45, 0.5, 0.55, -0.005, 0.12), (3.95, 1.95, -0.35, 0.42, -0.05, -0.3), (3.05, 2.35, 1.3, 0.34, 0.006, 0.05), (4.25, 1.5, 1.05, 0.6, 0.004, 0.08)):
        g = Grid(-0.062, -ln / 2, 0.062, ln / 2, 0.004)
        F = np.minimum(g.inside(0.001), (ln / 2 - np.abs(g.y)) - 0.05 + 0.09 * fbm(g.x * 30, g.y * 2, 1.0, 3, int(ln * 100)))
        s = Body("s")
        s.sheet(F, g, flat((0, 0, 0), (1, 0, 0), (0, 0, -1)), 0.017, "plank", edge="plank", step=(0.05, 0.16), tol=0.003, small=4e-4, ring=0.0, own=float(rng.random()), under="plank", wob=0.0022, fine=0.08)
        m = turned(roll, yaw, rng.normal(0, 0.05))
        for q, t, mat, flow, mask in s.parts:
            b.parts.append((np.array((x, UP + y, z)) + q @ m.T, t, mat, flow, mask))
    return [b]


def ship(name, bodies, angle=35, keep=1.0):
    obs = [b.bare(KINDS, angle) for b in bodies]
    if keep < 1.0:      # fewer cuts where nothing bends
        for ob in obs:
            m = ob.modifiers.new("fewer", "DECIMATE")
            m.ratio = keep
            bpy.context.view_layer.objects.active = ob
            with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
                bpy.ops.object.modifier_apply(modifier=m.name)
    kit.pick(obs)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + ".glb"), export_format='GLB', use_selection=True, export_materials='NONE', export_vertex_color='ACTIVE', export_yup=True, export_apply=True)
    print("total", sum(len(o.data.polygons) for o in obs), "tris", name, flush=True)


for name, make, angle, keep in (("walls", walls, 35, 0.55), ("ceiling", ceiling, 62, 0.62), ("floor", floor, 40, 0.30)):
    if ONLY in ("", name):
        ship(name, make(), angle, keep)
