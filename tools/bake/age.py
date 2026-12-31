#!/usr/bin/env python3
"""The ageing bake: fifty years of weather, worked out instead of painted.

    blender -b --factory-startup -P age.py -- SCENE_DIR [--drops 60000]   (or any Python with numpy)

Rain comes in where the building is open. Every drop is followed as it spreads
under a ceiling, runs down a wall, crosses a floor and seeps through to the
room below, and leaves a little water wherever it goes. Damp then creeps up
and out from what stayed wet. With the traced daylight that gives, for every
spot on the walls, floors and ceilings:

  r  water   how much has run or stood here
  g  loss    how much paint and plaster that has cost
  b  growth  what lives there now: it needs water AND light
  a  dust    what settled where nothing ever washed it off

Runs after pack.py (it reads atlas.rgbah) and writes age.rgba8 beside it, in
the lightmap's own layout, so the shaders look both up with the same UV2.
"""
import hashlib
import json
import os
import sys

import numpy as np

CELL = 0.05          # metres per texel along a face, near enough
LUM = np.array((0.2126, 0.7152, 0.0722))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    folder = argv[0]
    drops = int(argv[argv.index("--drops") + 1]) if "--drops" in argv else 60000
    rng = np.random.default_rng(1961)
    info = json.load(open(os.path.join(folder, "scene.json")))
    f = np.fromfile(os.path.join(folder, "shell.f32"), np.float32).reshape(-1, 19).astype(np.float64)
    size = info["atlas"]
    real, real_size = f, size
    f, size = coarse(f)          # the weather is worked out at 5 cm whatever the light's density
    faces = Faces(f, size)

    # Following the drops takes minutes and depends only on the building, not on its light:
    # keep the answer for as long as the building, the leaks and this file stay the same.
    same = hashlib.sha1(f.tobytes() + repr((leaks(info), drops)).encode() + open(__file__, "rb").read()).hexdigest()[:16]
    kept = os.path.join(folder, f"water_{same}.npy")
    if os.path.exists(kept):
        w = np.load(kept)
        print("the rain fell as before")
    else:
        water = np.zeros((size, size))
        for src in leaks(info):
            n = max(200, int(drops * src["share"]))
            p = src["at"] + (rng.random((n, 3)) - 0.5) * src["spread"]
            rain(faces, water, p, src["on"], rng)
        for _ in range(2):          # a drop is wider than the line it was followed along
            water = blur(water, faces.owner)
        # Compare by order of magnitude: a drip for fifty years still leaves a mark.
        w = np.log1p(water * 60.0 / np.percentile(water[water > 0], 99))
        w = np.clip(w / np.log1p(60.0), 0, 1)
        w = np.maximum(w, creep(faces, w, 14))
        np.save(kept, w)
    # Rising damp: outside walls and ground floors never quite dry at the foot.
    foot = faces.up_from_floor
    rise = np.where(faces.kind == WALL, 0.42 * np.exp(-foot / 0.28) * (faces.pos[..., 1] < 3.1), 0.0)
    w = np.maximum(w, rise)

    light = np.fromfile(os.path.join(folder, "atlas.rgbah"), np.float16).reshape(real_size, real_size, 4).astype(np.float64)
    light = resample(light[..., :3] @ LUM + light[..., 3] * 0.5, real, f, size)
    sun = np.clip(light / 0.35, 0, 1) ** 0.6

    loss = np.clip((w - 0.16) / 0.5, 0, 1) ** 1.1
    loss = np.where(faces.kind == CEILING, np.clip(loss * 1.25, 0, 1), loss)
    growth = np.clip(w * 1.5, 0, 1) * np.clip(sun * 1.35 + 0.05, 0, 1)
    dust = np.clip(1.0 - w * 3.0, 0, 1) * np.where(faces.kind == FLOOR, 1.0, 0.35)

    out = np.stack([w, loss, growth, dust], -1)
    out = np.stack([resample(out[..., k], f, real, real_size) for k in range(4)], -1)
    big = Faces(real, real_size)
    out = grow_edges(out, big.owner >= 0, big.grown)
    (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8).tofile(os.path.join(folder, "age.rgba8"))
    on = faces.owner >= 0
    print(f"aged: water {w[on].mean():.3f}, plaster lost {loss[on].mean():.3f}, growth {growth[on].mean():.3f}, still dry {100 * (w[on] < 0.08).mean():.0f}%")


def coarse(f, texels=20.0, size=1024):
    """The same faces, packed again at an even 5 cm."""
    f = f.copy()
    seen = np.nonzero(f[:, 14] > 0)[0]
    w = np.maximum(2, np.ceil(np.linalg.norm(f[:, 3:6], axis=1) * texels).astype(int) + 1)
    h = np.maximum(2, np.ceil(np.linalg.norm(f[:, 6:9], axis=1) * texels).astype(int) + 1)
    x, y, shelf = 2, 2, 0
    for i in sorted(seen, key=lambda i: (-h[i], -w[i], i)):
        if x + w[i] + 2 > size:
            x, y, shelf = 2, y + shelf + 4, 0
        f[i, 12:16] = x, y, w[i], h[i]
        x += w[i] + 4
        shelf = max(shelf, h[i])
    assert y + shelf + 2 <= size, "the ageing map is too small for the building"
    return f, size


def resample(a, source, target, size):
    """Carry a map from one packing of the faces to another, face by face."""
    out = np.zeros((size, size))
    for s, t in zip(source[:, 12:16].astype(int), target[:, 12:16].astype(int)):
        if s[2] <= 0 or t[2] <= 0:
            continue
        u = np.linspace(0, s[2] - 1, t[2])
        v = np.linspace(0, s[3] - 1, t[3])
        u0, v0 = np.minimum(u.astype(int), s[2] - 2), np.minimum(v.astype(int), s[3] - 2)
        fu, fv = u - u0, (v - v0)[:, None]
        p = a[s[1]:s[1] + s[3], s[0]:s[0] + s[2]]
        top = p[v0][:, u0] * (1 - fu) + p[v0][:, u0 + 1] * fu
        low = p[v0 + 1][:, u0] * (1 - fu) + p[v0 + 1][:, u0 + 1] * fu
        out[t[1]:t[1] + t[3], t[0]:t[0] + t[2]] = top * (1 - fv) + low * fv
    return out


FLOOR, WALL, CEILING = 0, 1, 2


class Faces:
    """Every seen face of the building as texels that know where they are."""

    def __init__(self, f, size):
        self.f, self.size = f, size
        self.owner = np.full((size, size), -1)
        self.grown = np.zeros((size, size), bool)
        self.pos = np.zeros((size, size, 3))
        self.kind = np.full((size, size), -1)
        self.up_from_floor = np.zeros((size, size))
        self.boxes = []
        for i, row in enumerate(f):
            x, y, w, h = row[12:16].astype(int)
            if w <= 0:
                continue
            a, b = np.meshgrid(np.arange(w) / (w - 1), np.arange(h) / (h - 1))
            p = row[0:3] + row[3:6] * a[..., None] + row[6:9] * b[..., None]
            ny = row[10]
            kind = FLOOR if ny > 0.5 else CEILING if ny < -0.5 else WALL
            self.owner[y:y + h, x:x + w] = i
            self.grown[max(y - 2, 0):y + h + 2, max(x - 2, 0):x + w + 2] = True
            self.pos[y:y + h, x:x + w] = p
            self.kind[y:y + h, x:x + w] = kind
            lo = p.reshape(-1, 3).min(0)
            storey = 3.2 if lo[1] > 3.0 else 0.0
            self.up_from_floor[y:y + h, x:x + w] = np.maximum(p[..., 1] - storey, 0)
            self.boxes.append((i, kind, lo, p.reshape(-1, 3).max(0), row[9:12]))
        self.by_kind = {k: [b for b in self.boxes if b[1] == k] for k in (FLOOR, WALL, CEILING)}

    def mark(self, water, face, p, amount):
        """Leave water at points p lying on one face."""
        row = self.f[face]
        x, y, w, h = row[12:16].astype(int)
        u, v = row[3:6], row[6:9]
        a = np.clip((p - row[0:3]) @ u / (u @ u), 0, 1)
        b = np.clip((p - row[0:3]) @ v / (v @ v), 0, 1)
        np.add.at(water, (y + np.rint(b * (h - 1)).astype(int), x + np.rint(a * (w - 1)).astype(int)), amount)

    def land(self, p, kind, reach):
        """For each point, the nearest face of `kind` under it (floor), over it
        (ceiling) or beside it (wall), and the spot on that face. -1 = none."""
        face = np.full(len(p), -1)
        best = np.full(len(p), reach)
        spot = p.copy()
        for i, _k, lo, hi, n in self.by_kind[kind]:
            axis = int(np.argmax(np.abs(n)))
            others = [q for q in range(3) if q != axis]
            inside = np.all((p[:, others] >= lo[others] - 0.03) & (p[:, others] <= hi[others] + 0.03), axis=1)
            d = (p[:, axis] - lo[axis]) * n[axis]         # in front of the face is positive
            ok = inside & (d > -0.12) & (d < best)
            best[ok] = d[ok]
            face[ok] = i
            spot[ok] = p[ok]
            spot[ok, axis] = lo[axis]
        return face, spot


def leaks(info):
    """Where the weather gets in, and how much of it."""
    out = [
        # The skylight: rain straight down, and more running in off its rim.
        {"at": np.array((4.5, 6.1, 11.25)), "spread": np.array((2.9, 0.0, 2.4)), "share": 0.34, "on": "air"},
        {"at": np.array((4.5, 6.18, 9.96)), "spread": np.array((3.2, 0.0, 0.14)), "share": 0.08, "on": "ceiling"},
        {"at": np.array((4.5, 6.18, 12.54)), "spread": np.array((3.2, 0.0, 0.14)), "share": 0.07, "on": "ceiling"},
        {"at": np.array((2.96, 6.18, 11.25)), "spread": np.array((0.14, 0.0, 2.6)), "share": 0.07, "on": "ceiling"},
        {"at": np.array((6.04, 6.18, 11.25)), "spread": np.array((0.14, 0.0, 2.6)), "share": 0.07, "on": "ceiling"},
        # The crack over the ward and the hole at the end of the upper hall.
        {"at": np.array((3.4, 6.18, 2.5)), "spread": np.array((2.2, 0.0, 0.5)), "share": 0.09, "on": "ceiling"},
        {"at": np.array((14.4, 6.18, 6.8)), "spread": np.array((1.4, 0.0, 1.2)), "share": 0.12, "on": "ceiling"},
        # Where the roof and the floor below it fell in: straight down to the corridor, and in off both rims.
        {"at": np.array((7.9, 6.1, 6.3)), "spread": np.array((1.9, 0.0, 1.9)), "share": 0.14, "on": "air"},
        {"at": np.array((7.9, 6.18, 5.22)), "spread": np.array((2.2, 0.0, 0.14)), "share": 0.03, "on": "ceiling"},
        {"at": np.array((7.9, 6.18, 7.38)), "spread": np.array((2.2, 0.0, 0.14)), "share": 0.03, "on": "ceiling"},
        {"at": np.array((7.85, 2.98, 5.72)), "spread": np.array((1.5, 0.0, 0.12)), "share": 0.03, "on": "ceiling"},
        {"at": np.array((7.85, 2.98, 6.88)), "spread": np.array((1.5, 0.0, 0.12)), "share": 0.03, "on": "ceiling"},
        # A gutter that has been overflowing into the north wall, and a burst main in the corridor.
        {"at": np.array((9.0, 6.0, -0.78)), "spread": np.array((1.6, 0.1, 0.0)), "share": 0.04, "on": "wall"},
        {"at": np.array((12.9, 2.95, 7.3)), "spread": np.array((0.8, 0.0, 0.7)), "share": 0.04, "on": "ceiling"},
    ]
    # Fifty years on, a flat roof leaks in more places than anyone would mend.
    for x, z in ((1.2, 6.4), (4.9, 7.3), (4.4, 5.1), (9.5, 7.4), (0.9, 9.6), (8.3, 13.2), (5.4, 0.2), (9.2, 2.2)):
        out.append({"at": np.array((x, 6.18, z)), "spread": np.array((0.5, 0.0, 0.4)), "share": 0.022, "on": "ceiling"})
    for w in info["windows"]:
        # Driven rain gets past every sill.
        c, n = np.array(w["center"]), np.array(w["normal"])
        side = np.abs(np.cross((0, 1, 0), n)) * w["size"][0]
        out.append({"at": c + n * 0.03 - np.array((0, w["size"][1] * 0.5 + 0.03, 0)), "spread": side + 1e-6, "share": 0.012 if w.get("boards", True) else 0.03, "on": "wall"})
    return out


def rain(faces, water, p, on, rng, depth=0):
    """Follow drops until they dry out or soak away."""
    if len(p) == 0 or depth > 7:
        return
    if on == "air":
        # Falling: some of it is blown about on the way down.
        p = p + rng.normal(0, 0.05, p.shape) * (1, 0, 1)
        face, spot = faces.land(p, FLOOR, 7.0)
        hit = face >= 0
        cross_floor(faces, water, face[hit], spot[hit], rng, depth)
    elif on == "ceiling":
        face, p = faces.land(p, CEILING, 0.4)
        heading = rng.random(len(p)) * 2 * np.pi
        alive = face >= 0
        life = rng.exponential(1.1, len(p))         # metres it creeps before it lets go
        while alive.any():
            i = np.nonzero(alive)[0]
            put(faces, water, face[i], p[i], 0.6)
            heading[i] += rng.normal(0, 0.5, len(i))
            q = p[i] + np.stack([np.cos(heading[i]), np.zeros(len(i)), np.sin(heading[i])], 1) * CELL
            life[i] -= CELL
            nf, ns = faces.land(q - (0, 0.02, 0), CEILING, 0.1)
            left = nf < 0                           # reached a wall or an edge
            if left.any():
                wf, ws = faces.land(q[left] - (0, 0.06, 0), WALL, 0.14)
                run_down(faces, water, wf[wf >= 0], ws[wf >= 0], rng, depth)
                rain(faces, water, q[left][wf < 0] - (0, 0.1, 0), "air", rng, depth + 1)
            p[i] = np.where(left[:, None], p[i], ns)
            face[i] = np.where(left, face[i], nf)
            alive[i[left]] = False
            tired = i[~left][life[i[~left]] <= 0]
            alive[tired] = False
            rain(faces, water, p[tired] - (0, 0.05, 0), "air", rng, depth + 1)
    else:
        face, p = faces.land(p, WALL, 0.2)
        run_down(faces, water, face[face >= 0], p[face >= 0], rng, depth)


def run_down(faces, water, face, p, rng, depth):
    """A run of water on a wall: straight down, joining others, drying as it goes."""
    if len(p) == 0:
        return
    # Drops that start close together end up in the same few runs.
    lane = 0.22
    side = np.abs(faces.f[face, 9:12]) < 0.5
    side[:, 1] = False
    shift = rng.normal(0, 0.03, (len(p), 1))
    p = p + side * ((np.round(p / lane) * lane - p) * rng.uniform(0.3, 0.95, (len(p), 1)) + shift)
    alive = np.ones(len(p), bool)
    life = rng.exponential(3.4, len(p))
    while alive.any():
        i = np.nonzero(alive)[0]
        put(faces, water, face[i], p[i], 1.0)
        q = p[i] - (0, CELL, 0) + side[i] * rng.normal(0, 0.006, (len(i), 1))
        life[i] -= CELL
        nf, ns = faces.land(q, WALL, 0.06)
        end = nf < 0
        if end.any():
            out = q[end] + faces.f[face[i[end]], 9:12] * 0.06 + (0, 0.1, 0)
            ff, fs = faces.land(out, FLOOR, 3.4)
            ok = ff >= 0
            cross_floor(faces, water, ff[ok], fs[ok], rng, depth)
        p[i] = np.where(end[:, None], p[i], ns)
        face[i] = np.where(end, face[i], nf)
        alive[i[end | (life[i] <= 0)]] = False


def cross_floor(faces, water, face, p, rng, depth):
    """On a floor water wanders to where it can lie, and some goes through it."""
    if len(p) == 0:
        return
    low = hollows(p)
    alive = np.ones(len(p), bool)
    life = rng.exponential(0.7, len(p))
    while alive.any():
        i = np.nonzero(alive)[0]
        put(faces, water, face[i], p[i], 0.8)
        q = p[i] + rng.normal(0, CELL * 0.9, (len(i), 3)) * (1, 0, 1)
        nl = hollows(q)
        uphill = (nl > low[i]) & (rng.random(len(i)) < 0.7)
        q[uphill] = p[i][uphill]
        nf, ns = faces.land(q + (0, 0.02, 0), FLOOR, 0.1)
        ok = nf >= 0
        p[i] = np.where(ok[:, None], ns, p[i])
        face[i] = np.where(ok, nf, face[i])
        low[i] = np.where(ok & ~uphill, nl, low[i])
        life[i] -= CELL
        alive[i[life[i] <= 0]] = False
    # Upstairs, every other drop finds a crack and comes out of the ceiling below.
    through = (p[:, 1] > 3.0) & (rng.random(len(p)) < 0.5)
    rain(faces, water, p[through] - (0, 0.24, 0), "ceiling", rng, depth + 1)


def hollows(p):
    """No old floor is level: a gentle, fixed lie of the land in metres."""
    x, z = p[:, 0], p[:, 2]
    return 0.012 * (np.sin(x * 1.31 + 0.7) * np.cos(z * 1.13 + 1.9) + 0.6 * np.sin(x * 2.7 + z * 2.1) + 0.4 * np.cos(x * 4.9 - z * 3.7))


def put(faces, water, face, p, amount):
    for k in np.unique(face):
        s = face == k
        faces.mark(water, k, p[s], amount)


def creep(faces, w, rounds):
    """Damp spreads through plaster a hand's width past where water ran."""
    out = w.copy()
    for _ in range(rounds):
        best = np.zeros_like(out)
        for dy, dx in ROUND:
            q = np.roll(out, (dy, dx), (0, 1)) * (0.9 if dx == 0 or dy == 0 else 0.86)
            best = np.maximum(best, np.where(np.roll(faces.owner, (dy, dx), (0, 1)) == faces.owner, q, 0))
        out = np.maximum(out, best - 0.004)
    return np.where(faces.owner >= 0, out, 0)


ROUND = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]


def blur(a, owner):
    total, n = a * 4.0, np.full(a.shape, 4.0)
    for dy, dx in ROUND:
        k = (np.roll(owner, (dy, dx), (0, 1)) == owner) * (2.0 if dx == 0 or dy == 0 else 1.0)
        total += np.roll(a, (dy, dx), (0, 1)) * k
        n += k
    return total / n


def grow_edges(img, known, want):
    known = known.copy()
    img = img * known[..., None]
    for _ in range(3):
        total, n = np.zeros_like(img), np.zeros(known.shape)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            k = np.roll(known, (dy, dx), (0, 1))
            total += np.roll(img, (dy, dx), (0, 1)) * k[..., None]
            n += k
        new = want & ~known & (n > 0)
        img[new] = total[new] / n[new][:, None]
        known |= new
    return img


main()
