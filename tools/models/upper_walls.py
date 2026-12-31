"""The walls of the stairs and of the upper hall, by the corridor's own recipe.

    python tools/models/upper_walls.py low|up [-- --only=la0,la1] [--preview=PREFIX]     (inside Blender: -P ... -- low)

corridor_walls.py knows how fifty wet years take a wall apart: paint, skim, brown coat,
brick. This tells it about other walls (paths, openings, a floor that climbs) and what
happened to them, then lets it work. Each storey has its own two maps.

What happened here: the roof over the hall let go, and since then all the rain of the
building has come in at x 8, z 6. It ran along the boards to the head of the stairs, down
the steps, and stood in the nook under the landing. So the walls are worst by the hole and
along the flight, and nearly whole at the far west end.

Writes assets/models/own/upper/walls_low.glb (zone stairs), walls_well.glb (zone stairs, above
the landing), walls_up.glb (zone upper) and walls_low|up_mask.png, _relief.png.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
PART = "up" if "up" in ARGS else "low"
BASE = {"low": 0.0, "up": 3.2}[PART]
OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), "assets", "models", "own", "upper")
RUN, RISE = 4.25 / 16, 0.2

src = open(os.path.join(HERE, "corridor_walls.py"), encoding="utf-8").read()


def swap(a, b, count=1):
    global src
    assert src.count(a) >= 1, "corridor_walls.py has changed here: " + a[:70]
    src = src.replace(a, b) if count == 0 else src.replace(a, b, count)


swap("\nmain()\n", "\n")
swap("PPM = 170.0", "PPM = 120.0")
swap("ATLAS = 2048", "ATLAS = 1536")
swap("row * 512 + 1", "row * 364 + 1")
swap(")), 510\n", ")), 362\n")
swap("    assert row < 4\n", "    assert (row + 1) * 364 <= ATLAS, row\n")
# A wall may be low, and may stand on a flight of stairs.
swap("np.minimum(y - 0.0005, H - 0.0005 - y)", "np.minimum(y - 0.0005 - st.foot(s), st.tall - 0.0005 - y)")
swap("low = 1.0 - smooth(y + 0.13", "low = 1.0 - smooth(y - st.ground(s) + 0.13")
swap("fade = 1.0 - smooth(y + 0.22", "fade = 1.0 - smooth(y - self.st.ground(f.s[None, :]) + 0.22")
swap("tall = 1.0 - smooth(y + 0.3", "tall = 1.0 - smooth(y - self.st.ground(f.s[None, :]) + 0.3")
swap('        axis = 0 if self.along_x else 1\n', '        if c >= 100.0:\n            return c - 100.0          # metres along it, for walls that turn\n        axis = 0 if self.along_x else 1\n')
swap("np.stack([xz[:, 0], y, xz[:, 1]], 1), np.stack([t[:, 0], 0 * y", "np.stack([xz[:, 0], y + BASE, xz[:, 1]], 1), np.stack([t[:, 0], 0 * y")
swap("P.append(np.stack([xz[:, 0], y, xz[:, 1]], 1))", "P.append(np.stack([xz[:, 0], y + BASE, xz[:, 1]], 1))")
a, b = src.index("    runs = [(\"n\", 0.1, 1.44"), src.index("    pos, nrm = [], []\n    for wall, a, b, off in runs:")
src = src[:a] + "    runs = SKIRTS\n" + src[b:]
swap('z = {"n": (along, NORTH + o), "s": (along, SOUTH - o), "e": (EAST - o, along), "w": (WEST + o, along)}[wall]', "z = SKIRT_AT[wall](along, o)")
swap("ring[:, j] = np.stack([z[0], y, z[1]], 1)", "ring[:, j] = np.stack([z[0], y + BASE, z[1]], 1)")
swap('if not os.path.exists(os.path.join(OUT, "walls_craze.png")) or "--craze" in ARGS:', "if False:")
swap('"walls_mask.png"), mask)', '"walls_%s_mask.png" % PART), mask)')
swap('"walls_relief.png"), relief)', '"walls_%s_relief.png" % PART), relief)')
swap('    write_glb(os.path.join(OUT, "walls.glb"), parts)\n', "    share_out(parts)\n")
swap('os.path.getsize(os.path.join(OUT, "walls.glb"))', '0.0 * near')
swap('ONLY is None or "skirting" in ONLY', "ONLY is None")

cw = {"__name__": "corridor_walls_elsewhere", "__file__": os.path.join(HERE, "corridor_walls.py")}
exec(compile(src, "corridor_walls.py", "exec"), cw)
np = cw["np"]
Strip = cw["Strip"]
cw["BASE"], cw["PART"], cw["OUT"], cw["ARGS"] = BASE, PART, OUT, ARGS
cw["ONLY"] = next((q[7:].split(",") for q in ARGS if q.startswith("--only=")), None)


def strip(name, pts, doors=(), cuts=(), seed=1, tall=3.0, climb=None):
    """`climb(s)` is the height of the steps along the wall, where it stands on them."""
    st = Strip(name, pts, list(doors), [c for c in cuts], seed)
    st.tall = tall
    st.ground = (lambda s: np.maximum(climb(s), 0.0)) if climb else (lambda s: 0.0 * s)
    st.foot = (lambda s: np.maximum(climb(s) - 0.34, 0.0)) if climb else (lambda s: 0.0 * s)
    return st


up_at = lambda z: np.where((z > 0.25) & (z < 4.52), (4.5 - z) / RUN * RISE + 0.05, 0.0)
if PART == "low":
    STRIPS = [
        strip("la", [(6.1, 4.5), (6.1, -0.83)], cuts=[2.5, 0.25], seed=211, climb=lambda s: up_at(4.5 - s)),
        strip("lb", [(7.9, 0.27), (7.9, 4.53)], cuts=[2.5], seed=223, climb=lambda s: up_at(0.27 + s)),
        strip("lc", [(9.93, 4.5), (6.07, 4.5)], doors=[(6.6, 7.7, 2.1), (8.5, 9.6, 2.1)], cuts=[8.0], seed=227),
        strip("ld", [(8.1, 4.53), (8.1, 0.25), (6.07, 0.25)], cuts=[102.2, 104.2], seed=229),
        strip("le", [(6.07, -0.8), (9.93, -0.8)], cuts=[8.0], seed=233),
        strip("lf", [(9.90, -0.83), (9.90, 4.53)], cuts=[1.8], seed=239)]
    ZONE = lambda n: "walls_low"
    # (wall, along, height, half width, half height, paint, skim, brown): plus tears it off, minus holds it.
    ART = [("la", 3.55, 1.75, 0.45, 0.5, -1.6, -1.2, -0.6), ("la", 2.55, 2.35, 0.50, 0.40, 3.2, 2.6, 2.6), ("la", 1.30, 2.75, 0.5, 0.2, 2.0, 1.6, 0.6), ("la", 4.25, 0.75, 0.22, 0.55, 2.6, 1.8, 0.8),
           ("lb", 3.75, 1.45, 0.35, 0.55, 3.4, 2.6, 2.8), ("lb", 2.70, 2.10, 0.45, 0.5, -1.8, -1.3, -0.6), ("lb", 1.55, 2.60, 0.45, 0.3, 2.6, 2.0, 1.2),
           ("lc", 8.10, 1.5, 0.3, 0.8, 1.8, 1.4, 1.4), ("lc", 7.15, 2.55, 0.5, 0.25, 1.6, 1.0, 0.3), ("ld", 103.0, 1.0, 0.6, 0.5, 2.2, 1.8, 1.8), ("ld", 105.3, 1.3, 0.5, 0.8, 1.6, 1.6, 1.4),
           ("le", 7.2, 0.9, 0.7, 0.7, 2.2, 2.0, 2.2), ("le", 9.1, 1.9, 0.5, 0.6, -1.2, -1.0, -0.4), ("lf", 3.1, 1.2, 0.6, 0.6, 2.0, 1.6, 1.8), ("lf", 0.6, 2.2, 0.5, 0.5, 1.4, 1.0, 0.4)]
    BRICKS = [("la", 2.55, 2.35, 0.75), ("lb", 3.75, 1.45, 0.7), ("lc", 8.10, 1.5, 0.6), ("ld", 103.0, 1.0, 0.8), ("le", 7.2, 0.9, 0.9), ("lf", 3.1, 1.2, 0.8)]
    MOSS_AT = [("la", 3.0, 1.25, 0.35, 0.16), ("lb", 3.75, 1.05, 0.25, 0.12), ("la", 1.2, 2.55, 0.4, 0.16), ("le", 7.0, 0.3, 0.8, 0.4)]
    FLAPS = [("la", 2.95, 2.75), ("la", 2.2, 2.7), ("lb", 3.95, 2.0), ("lb", 3.5, 1.95), ("lf", 3.4, 1.9)]
    RUNS = [("la", 3.0, 0.12, 0.0, 1.0), ("la", 1.75, 0.10, 0.0, 1.0), ("la", 0.7, 0.14, 0.0, 1.1), ("lb", 3.3, 0.10, 0.0, 1.0), ("lb", 1.0, 0.14, 0.0, 1.1), ("lb", 4.3, 0.08, 0.0, 0.9),
            ("lc", 8.0, 0.14, 0.0, 1.0), ("lc", 9.8, 0.10, 0.0, 0.9), ("ld", 101.0, 0.10, 0.0, 0.9), ("ld", 104.6, 0.16, 0.0, 1.1), ("le", 6.4, 0.16, 0.0, 1.1), ("le", 8.3, 0.12, 0.0, 1.0), ("lf", 0.0, 0.14, 0.0, 1.0), ("lf", 2.2, 0.10, 0.0, 0.8)]
    GOUGES = [("lb", 3.75, 0.0, 1.55, 0.15, 0.24, 0.07)]
    CRACKS = [("la", 3.9, 1.0, 60, 1.1), ("la", 1.7, 2.2, 100, 0.8), ("lb", 3.1, 1.3, 75, 1.4), ("lb", 1.2, 2.5, 120, 0.6), ("lc", 7.78, 2.2, 60, 0.8), ("lc", 6.5, 2.2, 120, 0.7), ("lc", 8.42, 2.2, 110, 0.7), ("le", 8.6, 0.3, 80, 1.6), ("lf", 1.4, 0.4, 95, 1.6)]
    SKIRTS = [("ld", 0.40, 4.44, 0.03), ("le", 8.0, 9.90, 0.05), ("lf", -0.75, 2.1, 0.02), ("lf", 2.14, 4.45, 0.06)]
    SKIRT_AT = {"ld": lambda u, o: (8.1 + o, u), "le": lambda u, o: (u, -0.8 + o), "lf": lambda u, o: (9.90 - o, u)}
    # The ring beam between the storeys, and the ends of slabs.
    QUADS = [((6.103, 3.0, 4.5), (6.103, 3.0, 0.2), 0.2, (1, 0, 0)), ((7.897, 3.0, 4.5), (7.897, 3.0, 0.25), 0.2, (-1, 0, 0)), ((6.05, 3.0, 4.497), (8.0, 3.0, 4.497), 0.2, (0, 0, -1)), ((6.1, 3.0, 0.253), (7.9, 3.0, 0.253), 0.17, (0, 0, 1))]
else:
    STRIPS = [
        strip("ua", [(6.1, 4.48), (6.1, 0.26)], cuts=[2.4], seed=311),
        strip("ub", [(7.9, 0.25), (7.9, 4.53)], cuts=[], seed=313, tall=1.0),
        strip("ha", [(0.07, 4.7), (6.1, 4.7), (6.1, 4.47)], doors=[(2.4, 3.6, 2.1)], cuts=[3.0, 4.8], seed=317),
        strip("hb", [(6.1, 0.28), (6.1, -0.8), (9.90, -0.8), (9.90, 4.7), (10.13, 4.7)], cuts=[103.0, 105.0, 107.6], seed=331),
        strip("hd", [(10.10, 4.67), (10.10, 7.93)], doors=[(6.2, 7.3, 2.1)], cuts=[], seed=337),
        strip("he", [(10.13, 7.9), (9.0, 7.9), (9.0, 8.12)], cuts=[], seed=347),
        strip("hf", [(0.1, 8.0), (0.1, 4.67)], cuts=[], seed=349),
        strip("hp", [(8.1, 4.53), (8.1, 0.25), (7.9, 0.25)], cuts=[], seed=353, tall=1.0)]
    ZONE = lambda n: "walls_well" if n[:2] in ("ua", "ub") else "walls_up"
    ART = [("ha", 4.75, 1.55, 0.55, 0.75, 3.0, 2.6, 2.8), ("ha", 5.60, 2.3, 0.35, 0.5, 2.8, 2.0, 0.8), ("ha", 1.25, 1.4, 0.8, 0.9, -1.6, -1.2, -0.6), ("ha", 3.95, 1.2, 0.25, 0.7, -1.4, -1.0, -0.4), ("ha", 5.55, 0.8, 0.3, 0.4, -1.0, -0.8, 0.0),
           ("ua", 2.3, 1.5, 0.7, 0.8, 2.8, 2.4, 2.4), ("ua", 3.9, 1.8, 0.4, 0.8, -1.4, -1.0, -0.4), ("ua", 1.0, 2.5, 0.5, 0.35, 2.4, 1.6, 0.6),
           ("hb", 102.6, 1.7, 0.7, 0.6, 2.2, 1.8, 1.8), ("hb", 104.3, 1.2, 0.5, 0.9, -1.4, -1.0, -0.4), ("hb", 107.4, 1.6, 0.8, 0.7, 2.6, 2.2, 2.4), ("hb", 109.6, 2.2, 0.5, 0.5, 2.8, 2.2, 1.2),
           ("hd", 5.35, 1.6, 0.4, 0.75, 3.2, 2.6, 3.0), ("hd", 6.7, 2.6, 0.7, 0.25, 2.6, 2.0, 1.0), ("hd", 7.7, 1.3, 0.2, 0.8, 1.6, 1.2, 0.6), ("he", 9.6, 1.9, 0.4, 0.6, 2.4, 1.8, 1.4), ("hf", 6.55, 1.95, 0.62, 0.62, 4.2, 3.8, 4.2), ("hf", 7.35, 0.9, 0.35, 0.5, 2.6, 2.2, 1.0), ("hf", 5.15, 2.45, 0.35, 0.4, 3.4, 2.4, 1.2), ("hf", 5.6, 1.1, 0.4, 0.5, -1.8, -1.4, -0.6), ("hf", 7.5, 2.1, 0.3, 0.5, -1.4, -1.0, -0.4),
           ("ub", 2.0, 0.5, 0.6, 0.35, 2.2, 1.8, 1.2), ("hp", 2.6, 0.45, 0.6, 0.35, 2.2, 1.8, 1.6)]
    BRICKS = [("ha", 4.75, 1.55, 0.9), ("ua", 2.3, 1.5, 0.9), ("hb", 102.6, 1.7, 0.8), ("hb", 107.4, 1.6, 0.95), ("hd", 5.35, 1.6, 0.8), ("he", 9.6, 1.9, 0.6), ("hf", 6.55, 1.95, 1.0), ("hp", 2.6, 0.45, 0.6), ("ub", 2.0, 0.5, 0.6)]
    MOSS_AT = [("ha", 5.7, 0.7, 0.3, 0.6), ("ha", 4.6, 0.95, 0.3, 0.15), ("hd", 5.3, 0.9, 0.3, 0.2), ("hb", 109.9, 1.0, 0.4, 0.7), ("ua", 2.4, 0.9, 0.5, 0.2), ("hd", 7.6, 0.6, 0.2, 0.5)]
    FLAPS = [("ha", 4.35, 2.2), ("ha", 5.2, 2.3), ("ua", 2.9, 2.2), ("ua", 1.8, 2.3), ("hb", 107.0, 2.3), ("hd", 5.1, 2.3), ("hf", 7.05, 2.45), ("hf", 6.2, 2.5), ("hf", 5.3, 2.7)]
    RUNS = [("ha", 5.75, 0.15, 0.0, 1.1), ("ha", 4.45, 0.12, 0.0, 1.0), ("ha", 1.0, 0.10, 0.5, 0.8), ("ha", 2.1, 0.08, 0.0, 0.8), ("ua", 3.1, 0.14, 0.0, 1.0), ("ua", 1.6, 0.12, 0.0, 1.0), ("ua", 0.6, 0.10, 0.0, 0.8),
            ("hb", 101.3, 0.12, 0.0, 0.9), ("hb", 103.4, 0.10, 0.0, 0.8), ("hb", 106.4, 0.12, 0.0, 0.9), ("hb", 108.6, 0.14, 0.0, 1.1), ("hb", 110.1, 0.14, 0.0, 1.1), ("hd", 5.0, 0.16, 0.0, 1.1), ("hd", 5.9, 0.10, 0.0, 1.0), ("hd", 7.55, 0.10, 0.0, 1.0), ("he", 9.3, 0.12, 0.0, 1.0),
            ("hf", 5.1, 0.12, 0.0, 1.1), ("hf", 7.3, 0.14, 0.0, 1.1), ("hf", 6.2, 0.09, 0.0, 0.9)]
    GOUGES = [("ha", 6.02, 0.0, 0.95, 0.17, 0.34, 0.085), ("hb", 110.36, 0.0, 1.5, 0.13, 0.26, 0.07), ("hf", 6.9, 0.0, 1.75, 0.22, 0.30, 0.035)]
    CRACKS = [("ha", 2.28, 2.24, 120, 0.8), ("ha", 3.72, 2.24, 60, 0.85), ("ha", 0.7, 0.4, 80, 1.9), ("ha", 5.1, 0.3, 95, 1.2), ("hd", 6.08, 2.24, 118, 0.7), ("hd", 7.42, 2.24, 60, 0.7), ("ua", 3.6, 0.2, 75, 1.8), ("ua", 1.3, 0.3, 100, 1.6), ("hb", 104.9, 0.3, 85, 2.0), ("hb", 106.0, 1.0, 70, 1.4), ("hf", 5.8, 0.3, 95, 1.6), ("hf", 7.1, 1.4, 60, 1.6), ("hf", 6.1, 2.4, 140, 0.9)]
    SKIRTS = [("ha", 0.15, 1.6, 0.0), ("ha", 1.64, 2.24, 0.05), ("ha", 3.76, 4.5, 0.02), ("ha", 5.0, 5.86, 0.10), ("hy", 6.15, 9.90, 0.03), ("hx", -0.75, 1.9, 0.0), ("hx", 1.96, 4.62, 0.07), ("hd", 4.75, 6.04, 0.08), ("hf", 4.75, 7.92, 0.02)]
    SKIRT_AT = {"ha": lambda u, o: (u, 4.7 + o), "hy": lambda u, o: (u, -0.8 + o), "hx": lambda u, o: (9.90 - o, u), "hd": lambda u, o: (10.10 - o, u), "hf": lambda u, o: (0.1 + o, u)}
    # Behind the linings of the two doors.
    QUADS = [((2.397, 0, 4.5), (2.397, 0, 4.7), 2.1, (1, 0, 0)), ((3.603, 0, 4.5), (3.603, 0, 4.7), 2.1, (-1, 0, 0)), ((10.2, 0, 6.197), (10.10, 0, 6.197), 2.1, (0, 0, 1)), ((10.2, 0, 7.303), (10.10, 0, 7.303), 2.1, (0, 0, -1))]
    LIDS = [((2.4, 2.103, 4.5), (3.6, 2.103, 4.7), (0, -1, 0)), ((10.10, 2.103, 6.2), (10.2, 2.103, 7.3), (0, -1, 0))]


def backs(d, keep=lambda name: True):
    """Every wall as plain rectangles round its openings, `d` out from its face."""
    quads = []
    for st in STRIPS:
        if not keep(st.name):
            continue
        marks = sorted(set([0.0, st.length] + list(st.S[1:-1]) + [q for dr in st.doors for q in dr[:2]]))
        for s0, s1 in zip(marks, marks[1:]):
            if s1 - s0 < 1e-4:
                continue
            k = int(np.clip(np.searchsorted(st.S, (s0 + s1) / 2) - 1, 0, len(st.dir) - 1))
            y0 = max([dr[2] for dr in st.doors if dr[0] - 1e-6 <= s0 and s1 <= dr[1] + 1e-6] + [0.0])
            p, q = (st.P[k] + st.dir[k] * (v - st.S[k]) + st.nrm[k] * d for v in (s0, s1))
            quads.append(((p[0], y0, p[1]), (q[0], y0, q[1]), st.tall - y0, (st.nrm[k][0], 0, st.nrm[k][1])))
    return quads


def plain(name, quads, lids, kind, out):
    pos, nrm = [], []
    for p, q, high, n in quads:
        p, q = np.array(p, float), np.array(q, float)
        pos.append([p, q, q + (0, high, 0), p + (0, high, 0)])
        nrm.append(n)
    for p, q, n in lids:
        pos.append([p, (q[0], p[1], p[2]), q, (p[0], p[1], q[2])])
        nrm.append(n)
    P, T = [], []
    for i, (q, n) in enumerate(zip(pos, nrm)):
        q = np.array(q, float)
        if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), n) < 0:
            q = q[::-1]
        P.append(q)
        T += [(i * 4, i * 4 + 1, i * 4 + 2), (i * 4, i * 4 + 2, i * 4 + 3)]
    P, N = np.concatenate(P) + (0, BASE, 0), np.repeat(np.array(nrm, float), 4, 0)
    col = np.tile(np.array([[0, 0, 128, 0]]), (len(P), 1))
    col[:, 0] = (cw[kind] + 16 * (np.abs(N[:, 0]) > 0.5)) * 8
    out.append((name, "walls", P, N, np.zeros((len(P), 2)), col, np.array(T)))


def fillers(out):
    """Linings of the openings, ends of slabs; behind every wall something dark, should a crack go through;
    and (`shade`) the flat faces a finger's width back, which throw the walls' shadows for almost nothing."""
    well = lambda n: n in ("ua", "ub")
    if PART == "low":
        plain("fillers", QUADS + backs(-0.095), [], "CONCRETE", out)
        plain("shade", backs(-0.03), [], "CONCRETE", out)
    else:
        plain("fillers", QUADS + backs(-0.045, lambda n: not well(n)), LIDS, "CONCRETE", out)
        plain("shade", backs(-0.03, lambda n: not well(n)), [], "CONCRETE", out)
        plain("wellfillers", backs(-0.045, well), [], "CONCRETE", out)
        plain("wellshade", backs(-0.03, well), [], "CONCRETE", out)


def steel(w, mesh, lod):
    """In every deep hole: a standing bar, and the ties that held it, bent where something hit them."""
    st, sides, step = w.st, 10 if lod == 0 else 5, 0.03 if lod == 0 else 0.12
    for i, (name, x, on, y, hw, hh, deep) in enumerate(GOUGES):
        c = (st.at(x) if name == st.name else -9.0) + on
        if not w.f.s[0] < c < w.f.s[-1]:
            continue
        rng = np.random.default_rng([st.seed, 77 + i])
        cw["bar"](w, mesh, [(c + 0.2 * hw, y - hh - 0.05, -deep), (c + 0.25 * hw, y - hh * 0.5, -deep * 0.5), (c + 0.2 * hw, y, -deep * 0.42), (c + 0.22 * hw, y + hh * 0.5, -deep * 0.5), (c + 0.2 * hw, y + hh + 0.05, -deep)], 0.008, sides, cw["RUST"], step, 1 + i)
        for k, f in enumerate((-0.5, 0.05, 0.55)):
            out = 0.02 * rng.random() - 0.01 + (0.03 if k == 0 else 0)
            cw["bar"](w, mesh, [(c + hw * 1.1, y + f * hh, -deep), (c, y + f * hh, -deep * 0.42 + 0.013), (c - hw * 0.7, y + f * hh - 0.004, -deep * 0.3 + out), (c - hw * (1.25 - 0.3 * k), y + f * hh - 0.012, -deep * 0.5 + 2 * out)], 0.0058, sides, cw["RUST"], step, 20 + i * 3 + k)


def share_out(parts):
    files = {}
    for p in parts:
        name = "walls_low" if PART == "low" else ("walls_up" if p[0] in ("skirting", "fillers", "shade") else "walls_well" if p[0].startswith("well") else ZONE(p[0]))
        files.setdefault(name, []).append(p)
    for name, mine in files.items():
        path = os.path.join(OUT, name + ".glb")
        cw["write_glb"](path, mine)
        print("wrote", path, "near", sum(len(p[6]) for p in mine if not p[0].endswith("_far")), "far", sum(len(p[6]) for p in mine if p[0].endswith("_far")), "%.1f MB" % (os.path.getsize(path) / 1e6))


for key in ("STRIPS", "ART", "BRICKS", "MOSS_AT", "FLAPS", "RUNS", "GOUGES", "CRACKS", "SKIRTS", "SKIRT_AT", "fillers", "steel", "share_out"):
    cw[key] = globals()[key]
cw["SOUND"], cw["LATHS"], cw["CUTS"], cw["HERO"] = [], [], {}, {}
cw["main"]()
