"""The walls of the storeroom, the ward and the lobby, by the corridor's own recipe.

    blender -b --factory-startup --python-exit-code 3 -P tools/models/room_walls.py -- store|ward|lobby [--only=north,west] [--preview=PREFIX]

corridor_walls.py knows how fifty wet years take a wall apart: paint, skim, brown coat, brick.
Here it is told about other walls (paths, openings, how thick the coats may be) and what
happened to them. One mesh to a wall, the far copies are left to the engine's own levels
of detail, and each room gets its own two maps.

Writes, under assets/models/own/<room>/, <file>.glb with <file>_mask.png and <file>_relief.png.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ROOM = next(a for a in ARGS if a in ("store", "ward", "lobby"))
OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), "assets", "models", "own", ROOM)

src = open(os.path.join(HERE, "corridor_walls.py"), encoding="utf-8").read()


def swap(a, b):
    global src
    assert src.count(a) >= 1, "corridor_walls.py has changed here: " + a[:70]
    src = src.replace(a, b)


swap("\nmain()\n", "\n")
# Maps: as wide as asked, only as tall as the rows of walls need.
swap("PPM = 170.0", "PPM = CFG['ppm']")
swap("ATLAS = 2048\n", "ATLAS = CFG['wide']\nTALL = CFG['tall']\nROW = int(CFG['high'] * PPM + 0.5) + 2\n")
swap("H = 3.0\n", "H = CFG['high']\n")
swap("row * 512 + 1", "row * ROW + 1")
swap(")), 510\n", ")), ROW - 2\n")
swap("    assert row < 4\n", "    assert (row + 1) * ROW <= TALL, (row, ROW)\n")
swap("np.zeros((ATLAS, ATLAS, 4), np.uint8)", "np.zeros((TALL, ATLAS, 4), np.uint8)")
swap("np.full((ATLAS, ATLAS, 3), 128, np.uint8)", "np.full((TALL, ATLAS, 3), 128, np.uint8)")
swap("* PPM + py) / ATLAS", "* PPM + py) / TALL")
swap("PAINT_T, SKIM_T, BROWN_T = 0.0025, 0.004, 0.013", "PAINT_T, SKIM_T, BROWN_T = CFG['coats']")
swap("-0.0115 + 0.0009 * rock)", "-CFG['joint'] + 0.0009 * rock)")
# A wall may be lower than the room; its doors may have their casings outside the opening already (`cased`: how wide a strip lies hidden).
swap("np.minimum(y - 0.0005, H - 0.0005 - y)", "np.minimum(y - 0.0005, st.tall - 0.0005 - y)")
swap("+ 0.08 * f.noise(0.4, 0.4, 705), 2.45, 3.0)", "+ 0.08 * f.noise(0.4, 0.4, 705), st.tall - 0.55, st.tall)")
swap("(m[:, 1] < 2.92)", "(m[:, 1] < st.tall - 0.08)")
swap("for x in np.arange(max(f.s[0], e), f.s[-1], step) for y in (e, H - e)]", "for x in np.arange(max(f.s[0], e), f.s[-1], step) for y in (e, st.tall - e)]")
swap("smooth(self.door, 0.13, 0.17)", "smooth(self.door, CFG['cased'], CFG['cased'] + 0.04)")
swap("(self.door - 0.135)", "(self.door - CFG['cased'])")
# Where the wall is laths, not brick, there is only the dark between them.
swap('if st.name == "e":           # behind the plaster of the far wall there is only the dark\n        kind = np.where(f.sample(w.gouge, s, y) > 0.02, WOOD, kind)', "if st.lath:\n        kind = np.full_like(kind, WOOD)")
swap("0.02) if k == CONCRETE else 0.0", "0.02) if k == CONCRETE else float(st.lath)")
# Where the flat wall stays behind (`least`, out from it) nothing may sink into it; there the coats are
# thin, and the edge of a hole hangs further forward (`lip`) to make up the step.
swap("        return base + h, kind, r\n", "        return np.maximum(base + h, CFG['least'] + 0.0012 * np.clip(rock, 0, 2)), kind, r\n")
swap("+ rng.uniform(-0.0035, 0.0005)\n", "+ rng.uniform(-0.0035, 0.0005) * CFG['joint'] / 0.0115\n        base = max(base, CFG['least'] + 0.0016)\n")
swap("self.lB = 0.0035 * lift", "self.lB = CFG['lip'] * lift")
swap("        # Plaster that has let go", "        self.U = np.maximum(self.U, CFG['dip'])\n        # Plaster that has let go")
swap("(0.006 + 0.009 * r1 * r2, thick + 0.004)", "(0.006 + 0.009 * r1 * r2, thick + 0.004 + f.sample(w.lB, q[:, 0], q[:, 1]))")
swap('(1.5 if st.name == "w" else 1.0)', "st.coarse")
# The quiet places under the hands' marks are drawn as squares; their edges must not show as any.
swap("smooth(np.maximum(np.abs(s - fs), np.abs(y - fy)), r, r + 0.05)", "smooth(((s - fs) ** 4 + (y - fy) ** 4) ** 0.25 - 0.05 - 0.09 * np.abs(f.noise(0.3, None, 710)) - 0.03 * np.abs(f.noise(0.07, None, 711)), r, r + 0.05)")
# How much of each coat is gone, and how far it bellies off before it falls, wall by wall.
for coat, lk, was in (("brown", "lb", "0.055"), ("skim", "lk", "0.14"), ("paint", "lp", "0.28")):
    swap('cut("%s", %s, %s)' % (coat, lk, was), 'cut("%s", %s, st.lost["%s"])' % (coat, lk, coat))
swap("self.U + 0.009 * np.clip(", "self.U + st.belly * np.clip(")
# Small plates break off the edge of a big hole: without them it is as round as it was drawn.
swap("lb += 0.6 * (va - 0.5) + 0.6 * (vb - 0.5) + 0.35 * (vc - 0.5) + 0.2 * (vd - 0.5)", "lb += 0.8 * (va - 0.5) + 1.5 * (vb - 0.5) + 0.9 * (vc - 0.5) + 0.35 * (vd - 0.5)")
# Bricks are seen from further off than in the corridor: straight long edges, one rounded side.
swap("            if lod == 0 and vx:           # the long", "            if False and vx:           # the long")
swap("in (((front, lean(front)), (o, lean(o) - 0.0018), 0.7), ((o, lean(o) - 0.0018), (o, lean(o) - 0.016), 0.0)):", "in (((front, lean(front)), (o, lean(o) - 0.014), 0.35),):")
swap("BRICK, 1.0 if up == 0 else 0.4, chance", "BRICK, np.tile([0.15, 1.0, 1.0, 0.15], m), chance")
# Openings that do not reach the floor: a fourth number, where they begin.
swap("sorted((self.at(a), self.at(b)))) + (h,) for a, b, h in doors]", "sorted((self.at(q[0]), self.at(q[1])))) + (q[2],) for q in doors]\n        self.sills = [q[3] if len(q) > 3 else -9.0 for q in doors]")
swap("        for a, b, h in st.doors:\n            dx, dy = np.maximum(np.maximum(a - s, s - b), 0), np.maximum(y - h, 0)\n            out = np.maximum(np.maximum(a - s, s - b), y - h)",
     "        for (a, b, h), sill in zip(st.doors, st.sills):\n            dx, dy = np.maximum(np.maximum(a - s, s - b), 0), np.maximum(np.maximum(y - h, sill - y), 0) + 9.0 * (sill > 0)      # no casing round a window\n            out = np.maximum(np.maximum(np.maximum(a - s, s - b), y - h), sill - y)")
swap("    for a, b, h in st.doors:\n        rim += [(x, y) for y in np.arange(e, h, step)", "    for (a, b, h), sill in zip(st.doors, st.sills):\n        rim += [(x, sill - e) for x in np.arange(a - e, b + e, step) if sill > 0]\n        rim += [(x, y) for y in np.arange(max(e, sill), h, step)")
swap("for lod in (0, 1):\n            mesh = Mesh()", "for lod in (0,):\n            mesh = Mesh()")
swap("P.append(np.stack([xz[:, 0], y, xz[:, 1]], 1))", "P.append(np.stack([xz[:, 0], y + CFG['foot'], xz[:, 1]], 1))")
swap("np.stack([xz[:, 0], y, xz[:, 1]], 1), np.stack([t[:, 0], 0 * y", "np.stack([xz[:, 0], y + CFG['foot'], xz[:, 1]], 1), np.stack([t[:, 0], 0 * y")
swap('if not os.path.exists(os.path.join(OUT, "walls_craze.png")) or "--craze" in ARGS:', "if False:")
swap('ONLY is None or "skirting" in ONLY', "False")
swap('"walls_mask.png"), mask)', '"%s_mask.png" % CFG["file"]), mask)')
swap('"walls_relief.png"), relief)', '"%s_relief.png" % CFG["file"]), relief)')
swap('    write_glb(os.path.join(OUT, "walls.glb"), parts)\n', "    share_out(parts)\n")
swap('os.path.getsize(os.path.join(OUT, "walls.glb"))', '0.0 * near')

THICK = {"store": (0.0025, 0.0035, 0.013), "ward": (0.0024, 0.0015, 0.005), "lobby": (0.0026, 0.002, 0.0065)}
CFG = {
    "store": {"file": "plaster", "high": 3.0, "foot": 0.0, "ppm": 180.0, "wide": 2048, "tall": 1084, "joint": 0.0105, "lip": 0.0035, "dip": -0.02, "least": -0.03, "coarse": 1.0, "cased": 0.06},
    # Its paint faces the room 11 mm off the flat wall, for the marks of hands hang at 16.
    "ward": {"file": "plaster", "high": 3.0, "foot": 3.2, "ppm": 170.0, "wide": 2048, "tall": 1024, "joint": 0.0016, "lip": 0.007, "dip": -0.002, "least": -0.0078, "coarse": 1.7, "cased": 0.06},
    # Two storeys high, and as many triangles as fit; the big tongues of paint and the skirting are lobby_shell.py's.
    "lobby": {"file": "plaster", "high": 6.2, "foot": 0.0, "ppm": 98.0, "wide": 2048, "tall": 1220, "joint": 0.0016, "lip": 0.008, "dip": -0.002, "least": -0.0102, "coarse": 2.6, "cased": 0.012},
}[ROOM]
CFG["coats"] = THICK[ROOM]

cw = {"__name__": "corridor_walls_elsewhere", "__file__": os.path.join(HERE, "corridor_walls.py"), "CFG": CFG}
exec(compile(src, "corridor_walls.py", "exec"), cw)
np = cw["np"]
Strip = cw["Strip"]
cw["OUT"], cw["ARGS"] = OUT, ARGS
cw["ONLY"] = None


def strip(name, pts, seed, lost, doors=(), belly=0.009, flat=(), hero=None, tall=None, lath=False, coarse=None):
    """`lost`: the share of the brown coat, the skim and the paint that is gone. `hero`: where outlines are cut finer.
    `lath`: plastered on laths, not on brick."""
    if hero:
        cw["HERO"][name] = hero
    st = Strip(name, pts, list(doors), [], seed, flat)
    st.tall, st.lath, st.coarse = tall or CFG["high"], lath, coarse or CFG["coarse"]
    st.lost, st.belly = dict(zip(("brown", "skim", "paint"), lost)), belly
    st.bare = lost[2] >= 1.0          # never painted, or papered instead
    return st


cw["HERO"] = {}
SOUND, MOSS_AT, FLAPS, CRACKS, CUTS = [], [], [], [], {}
RIMS = []
SPLIT = {}               # which file a wall goes to, if not the room's own

if ROOM == "store":
    # Four metres by five, one door. The slab let go over the back wall, so that one is wettest; the racks
    # stood against the partition and kept the air off it. West is a partition of ours, the rest are walls.
    X0, X1, Z0, Z1, F = 11.75, 15.9, -0.8, 4.5, 0.02
    STRIPS = [
        strip("partition", [(X0 + F, Z1), (X0 + F, Z0)], 411, (0.09, 0.2, 0.42), hero=[(0.75, 2.45)]),
        strip("wall_north", [(X0, Z0 + F - 0.002), (X1, Z0 + F - 0.002)], 419, (0.07, 0.16, 1.0), belly=0.0),
        strip("wall_east", [(X1 - F, Z0), (X1 - F, Z1)], 431, (0.08, 0.18, 0.42)),
        strip("wall_south", [(X1, Z1 - F), (X0, Z1 - F)], 443, (0.07, 0.17, 0.42), doors=[(12.41, 13.69, 2.19)])]
    SPLIT = {"partition": "partition"}
    # (wall, along, height, half width, half height, paint, skim, brown): plus tears it off, minus holds it.
    ART = [("partition", 1.45, 2.2, 0.42, 0.3, 2.6, 2.0, 2.5), ("partition", 1.25, 1.8, 0.2, 0.4, 2.0, 1.6, 1.2), ("partition", 3.4, 0.8, 0.32, 0.62, 2.6, 2.0, 2.5), ("partition", -0.2, 1.95, 0.3, 0.5, 2.2, 1.9, 2.4), ("partition", 2.35, 1.5, 0.45, 0.6, -1.7, -1.4, -0.8),
           ("partition", 2.75, 2.45, 0.3, 0.25, 2.4, 1.4, 0.0), ("partition", 0.6, 1.5, 0.35, 0.7, -1.2, -1.0, -0.5),
           ("wall_north", 15.5, 1.2, 0.24, 0.78, 0, 2, 2.5), ("wall_north", 15.25, 0.4, 0.48, 0.3, 0, 2, 2.5), ("wall_north", 13.3, 2.3, 0.336, 0.24, 0, 2, 2.5), ("wall_north", 14.2, 1.3, 0.8, 0.8, 0, -1, -0.8), ("wall_north", 12.4, 1.3, 0.5, 0.9, 0, -0.8, -0.6),
           ("wall_east", 1.3, 1.65, 0.288, 0.78, 2.4, 2, 2.5), ("wall_east", 1.55, 1.15, 0.408, 0.264, 2.4, 2, 2.5), ("wall_east", -0.2, 0.6, 0.396, 0.456, 2.4, 2, 2.5), ("wall_east", 2.9, 1.5, 0.5, 0.8, -1.4, -1.2, -0.7), ("wall_east", 0.45, 1.6, 0.35, 0.7, -1.2, -1, -0.5),
           ("wall_south", 15, 1.75, 0.36, 0.54, 2.4, 2, 2.5), ("wall_south", 14.7, 1.2, 0.216, 0.48, 2.4, 2, 2.5), ("wall_south", 14.2, 2.4, 0.4, 0.3, -1.2, -1, -0.5)]
    BRICKS = [(st.name, 14.0 if st.along_x else 2.0, 1.5, 9.0) for st in STRIPS]
    MOSS_AT = [("wall_north", 13.3, 2.05, 0.3, 0.1), ("wall_north", 15.3, 0.25, 0.4, 0.2), ("partition", 3.4, 0.25, 0.25, 0.15)]
    FLAPS = [("partition", 1.75, 2.45), ("partition", 1.1, 2.4), ("partition", 2.55, 2.5), ("partition", 3.15, 1.35), ("wall_east", 1.05, 2.2), ("wall_east", 1.55, 2.2), ("wall_south", 14.75, 2.1)]
    RUNS = [("partition", 1.9, 0.1, 0.0, 0.9), ("partition", 0.95, 0.12, 0.0, 1.0), ("partition", -0.55, 0.14, 0.0, 1.0), ("partition", 3.0, 0.08, 0.6, 0.7),
            ("wall_north", 12.2, 0.14, 0.0, 1.0), ("wall_north", 13.5, 0.2, 0.0, 1.1), ("wall_north", 14.3, 0.16, 0.0, 1.1), ("wall_north", 15.4, 0.14, 0.0, 1.0),
            ("wall_east", -0.5, 0.14, 0.0, 1.0), ("wall_east", 0.9, 0.1, 0.0, 0.9), ("wall_east", 2.2, 0.1, 0.3, 0.8), ("wall_east", 3.7, 0.12, 0.0, 0.8), ("wall_south", 15.5, 0.12, 0.0, 0.9), ("wall_south", 14.0, 0.08, 0.3, 0.7)]
    CRACKS = [("partition", 2.6, 0.2, 84, 1.7), ("partition", 0.2, 0.3, 100, 1.3), ("wall_east", 2.5, 0.3, 80, 1.8), ("wall_south", 13.85, 2.3, 60, 0.7), ("wall_south", 12.3, 2.3, 118, 0.6)]
elif ROOM == "ward":
    # Rain comes in by the crack in the roof, creeps along the ceiling to the north wall and comes down behind the
    # first bed (x 4.6). The window sill leaks a little too. Everywhere else is dry: there the paint has only shrunk.
    WEST, EAST, NORTH, SOUTH, F = 0.1, 5.9, -0.8, 4.5, 0.0085
    STRIPS = [
        strip("ward_west", [(WEST + F, SOUTH), (WEST + F, NORTH)], 337, (0.12, 0.2, 0.36), doors=[(2.01, 0.59, 2.17, 0.83)], flat=[(-0.05, 1.5, 0.58)], hero=[(2.3, 3.6)]),
        strip("ward_north", [(WEST, NORTH + F), (EAST, NORTH + F)], 311, (0.08, 0.15, 0.3), flat=[(3.0, 1.1, 0.9), (3.1, 1.6, 0.9), (1.05, 1.72, 0.5), (1.85, 1.72, 0.5)], hero=[(0.4, 1.4)]),
        strip("ward_east", [(EAST - F, NORTH), (EAST - F, SOUTH)], 353, (0.05, 0.1, 0.27), coarse=3.2),
        strip("ward_south", [(EAST, SOUTH - F), (WEST, SOUTH - F)], 367, (0.05, 0.1, 0.27), coarse=3.2, doors=[(2.4, 3.6, 2.1)], flat=[(1.92, 1.35, 0.46), (4.0, 1.2, 0.38)])]
    ART = [("ward_west", 3.0, 1.4, 0.42, 0.6, 2.8, 2.4, 2.7), ("ward_west", 3.85, 2.45, 0.4, 0.35, 2.4, 1.8, 1.4), ("ward_west", 1.35, 0.48, 0.6, 0.28, 2.4, 2.2, 2.6), ("ward_west", 3.9, 1.2, 0.35, 0.5, -1.6, -1.3, -0.7), ("ward_west", 2.35, 2.3, 0.28, 0.35, -1.2, -1.0, -0.5), ("ward_west", 2.45, 0.6, 0.3, 0.3, 1.6, 1.0, 0.4),
           ("ward_north", 4.62, 1.75, 0.36, 0.7, 2.8, 2.3, 2.6), ("ward_north", 4.85, 0.55, 0.45, 0.32, 2.6, 2.2, 2.5), ("ward_north", 0.75, 0.42, 0.4, 0.28, 2.4, 2.0, 2.2), ("ward_north", 2.2, 2.62, 0.5, 0.25, 2.6, 2.0, 1.6), ("ward_north", 5.5, 2.2, 0.3, 0.45, -1.6, -1.2, -0.6), ("ward_north", 0.6, 1.9, 0.4, 0.4, -1.4, -1.1, -0.6), ("ward_north", 3.75, 2.65, 0.4, 0.25, 1.8, 1.2, 0.8),
           ("ward_east", 2.25, 1.75, 0.3, 0.36, 2.6, 2.4, 2.8), ("ward_east", -0.45, 1.6, 0.3, 0.8, 2.0, 1.4, 1.0), ("ward_east", 3.9, 2.5, 0.45, 0.3, 2.2, 1.6, 1.4), ("ward_east", 0.6, 1.5, 0.6, 0.6, -1.6, -1.2, -0.7), ("ward_east", 3.4, 1.2, 0.5, 0.6, -1.6, -1.2, -0.7),
           ("ward_south", 4.58, 1.0, 0.36, 0.42, 2.6, 2.4, 2.8), ("ward_south", 0.7, 1.7, 0.4, 0.6, 2.2, 1.6, 1.2), ("ward_south", 3.0, 2.6, 0.6, 0.2, 2.0, 1.4, 1.0), ("ward_south", 5.4, 1.4, 0.3, 0.6, -1.6, -1.2, -0.6)]
    BRICKS = [("ward_west", 3.05, 1.5, 0.42), ("ward_west", 1.5, 0.45, 0.4), ("ward_north", 4.65, 1.95, 0.55), ("ward_east", 2.25, 1.75, 0.5), ("ward_south", 4.58, 1.0, 0.4)]
    MOSS_AT = [("ward_north", 4.62, 1.15, 0.3, 0.14), ("ward_north", 4.8, 0.25, 0.6, 0.25), ("ward_west", 1.3, 0.7, 0.5, 0.08)]
    FLAPS = [("ward_west", 3.4, 1.9), ("ward_west", 2.7, 1.95), ("ward_west", 3.5, 1.5), ("ward_north", 4.25, 2.3), ("ward_north", 5.0, 2.2), ("ward_east", 2.0, 2.15)]
    RUNS = [("ward_north", 4.55, 0.22, 0.0, 1.2), ("ward_north", 4.95, 0.12, 0.0, 1.0), ("ward_north", 4.15, 0.1, 0.0, 0.8), ("ward_west", 1.6, 0.1, 0.0, 0.9), ("ward_west", 1.0, 0.12, 0.0, 0.8), ("ward_west", 3.55, 0.07, 1.2, 0.5)]
    CRACKS = [("ward_west", 2.1, 2.25, 125, 0.9), ("ward_west", 2.1, 0.78, 230, 0.7), ("ward_west", 0.5, 2.25, 60, 0.6), ("ward_east", 3.0, 0.3, 80, 1.6), ("ward_east", 1.4, 2.0, 60, 0.9), ("ward_south", 3.72, 2.2, 60, 0.7), ("ward_south", 2.28, 2.2, 118, 0.7), ("ward_north", 5.3, 0.3, 85, 1.5)]
elif ROOM == "lobby":
    # The glass roof went first. East, on the right as you come in, is the water's way down: plastered on laths, and
    # they are bare in places as big as a door. West, behind the chairs, is dry; the paint went where backs rubbed it.
    # North lies under the balcony. South, behind you, is the front: water ran down from every sill.
    WEST, EAST, NORTH, SOUTH, F = 0.1, 8.9, 8.1, 13.9, 0.011
    STRIPS = [
        strip("e", [(EAST - F, NORTH), (EAST - F, SOUTH)], 131, (0.17, 0.25, 0.42), lath=True, belly=0.016),
        strip("w", [(WEST + F, SOUTH), (WEST + F, NORTH)], 151, (0.06, 0.12, 0.3)),
        strip("n", [(WEST, NORTH + F), (EAST, NORTH + F)], 171, (0.1, 0.17, 0.32), doors=[(3.34, 4.76, 2.28), (6.42, 7.88, 2.28)], tall=2.985),
        strip("s", [(EAST, SOUTH - F), (WEST, SOUTH - F)], 191, (0.05, 0.1, 0.3), doors=[(3.79, 5.21, 2.28)] + [(x - 0.88, x + 0.88, 2.42, 0.9) for x in (1.95, 7.75)] + [(x - 0.88, x + 0.88, 5.42, 3.9) for x in (1.95, 4.75, 7.75)])]
    RIMS = [(10.55, 3.15, 0.92, 1.05), (12.3, 2.0, 0.46, 0.66), (9.35, 4.75, 0.40, 0.46), (11.8, 5.3, 0.42, 0.32)]
    ART = [("e", 10.55, 3.15, 0.95, 1.1, 2.8, 2.6, 3.4), ("e", 9.35, 4.75, 0.45, 0.5, 2.6, 2.4, 3.2), ("e", 12.3, 2.0, 0.5, 0.7, 2.8, 2.6, 3.4), ("e", 11.8, 5.3, 0.5, 0.36, 2.6, 2.2, 3.0), ("e", 11.0, 0.9, 0.55, 0.4, 2.0, 1.4, 0.8), ("e", 13.3, 3.9, 0.35, 0.8, 1.8, 1.2, 0.6),
           ("e", 8.65, 2.2, 0.38, 0.6, -1.6, -1.2, -0.8), ("e", 8.7, 0.9, 0.4, 0.35, -1.2, -1.0, -0.6), ("e", 11.45, 1.7, 0.26, 0.4, -1.6, -1.4, -1.2), ("e", 9.85, 1.6, 0.42, 0.45, -1.4, -1.2, -0.8), ("e", 13.3, 1.3, 0.4, 0.5, -1.4, -1.2, -0.8), ("e", 13.0, 5.0, 0.35, 0.3, -1.2, -1.0, -0.6),
           ("w", 12.95, 1.85, 0.36, 0.45, 2.4, 2.2, 2.6), ("w", 10.9, 0.45, 0.8, 0.22, 2.2, 1.6, 1.4), ("w", 9.3, 2.6, 0.45, 0.35, 2.4, 2.0, 2.4), ("w", 12.3, 4.6, 0.8, 0.5, 2.2, 1.8, 2.0), ("w", 8.6, 0.6, 0.35, 0.4, 2.0, 1.6, 1.8), ("w", 10.9, 1.7, 0.7, 0.7, -1.6, -1.3, -0.8), ("w", 9.6, 4.6, 0.7, 0.8, -1.2, -1.0, -0.6),
           ("n", 5.72, 1.4, 0.34, 0.62, 2.6, 2.2, 2.7), ("n", 5.6, 2.65, 0.5, 0.22, 2.0, 1.4, 1.0), ("n", 2.1, 0.75, 0.42, 0.32, 2.6, 2.4, 2.8), ("n", 8.35, 2.3, 0.35, 0.42, 2.6, 2.4, 2.8), ("n", 2.95, 2.62, 0.35, 0.22, 2.4, 2.2, 2.6), ("n", 1.3, 1.8, 0.7, 0.7, -1.6, -1.3, -0.8), ("n", 5.1, 1.0, 0.25, 0.7, -1.0, -0.8, -0.5), ("n", 2.7, 1.5, 0.3, 0.4, -1.0, -0.8, -0.5),
           ("s", 1.95, 0.5, 0.7, 0.3, 2.4, 2.0, 2.4), ("s", 7.75, 0.5, 0.6, 0.3, 2.4, 2.0, 2.4), ("s", 1.95, 3.3, 0.6, 0.4, 2.2, 1.6, 1.4), ("s", 4.75, 3.4, 0.7, 0.32, 2.2, 1.6, 1.4), ("s", 7.75, 3.2, 0.6, 0.45, 2.2, 1.6, 1.6), ("s", 6.4, 1.8, 0.28, 0.6, 2.4, 2.0, 2.2)]
    BRICKS = [("w", 12.95, 1.85, 0.45), ("w", 9.3, 2.6, 0.5), ("w", 12.3, 4.6, 0.9), ("n", 5.72, 1.4, 0.5), ("n", 2.1, 0.75, 0.42), ("n", 8.35, 2.3, 0.45), ("s", 1.95, 0.5, 0.8), ("s", 7.75, 0.5, 0.8), ("s", 6.4, 1.8, 0.5)]
    MOSS_AT = [("e", 10.6, 1.95, 0.7, 0.12), ("e", 12.3, 1.2, 0.4, 0.12), ("n", 5.7, 0.7, 0.3, 0.12), ("s", 1.95, 0.8, 0.8, 0.08), ("s", 7.75, 0.8, 0.8, 0.08)]
    FLAPS = [("e", 10.0, 4.0), ("e", 11.3, 3.9), ("w", 12.7, 2.3), ("n", 5.5, 2.0), ("n", 5.95, 1.95), ("n", 1.85, 1.05), ("n", 8.1, 2.7)]
    RUNS = [("e", 9.0, 0.16, 0.0, 1.0), ("e", 10.3, 0.22, 0.0, 1.1), ("e", 11.1, 0.16, 0.0, 1.0), ("e", 12.3, 0.2, 0.0, 1.1), ("e", 13.5, 0.14, 0.0, 0.9), ("w", 9.0, 0.12, 2.0, 0.7), ("w", 11.5, 0.12, 3.0, 0.7), ("w", 13.3, 0.12, 0.0, 0.8),
            ("n", 0.7, 0.12, 0.0, 0.8), ("n", 2.4, 0.1, 0.0, 0.8), ("n", 5.3, 0.14, 0.0, 1.0), ("n", 6.0, 0.12, 0.0, 1.0), ("n", 8.4, 0.14, 0.0, 0.9)] + [("s", x + d, 0.1, 0.0, 0.9) for x in (1.95, 7.75) for d in (-0.75, 0.1, 0.8)] + [("s", 4.75 + d, 0.09, 2.3, 0.8) for d in (-0.8, 0.8)]
    CRACKS = [("n", 3.2, 2.3, 120, 0.6), ("n", 4.9, 2.3, 60, 0.6), ("n", 6.3, 2.3, 120, 0.6), ("n", 8.0, 2.3, 60, 0.5), ("w", 11.6, 0.4, 85, 2.6), ("w", 10.1, 3.0, 70, 1.8), ("w", 13.5, 2.5, 100, 1.9), ("e", 13.6, 2.0, 95, 1.6), ("s", 2.95, 2.5, 60, 1.2), ("s", 6.75, 2.5, 120, 1.2)]
GOUGES = []


# ---------------------------------------------------------------- where the recipe must bend

made_sheet, made_tongues, made_tiles = cw["sheet_mesh"], cw["tongues"], cw["tiles"]


def sheet_mesh(w, sheet, mesh, lod, seams):
    if sheet == cw["PAINT"] and w.st.bare:
        return np.zeros((0, 2)), np.zeros(0), np.zeros((0, 2), int), None, None
    return made_sheet(w, sheet, mesh, lod, seams)


def tongues(w, mesh, v, d, b, count, big):
    if len(b):
        made_tongues(w, mesh, v, d, b, int(count / w.st.coarse), big)
        made_tongues(w, mesh, v, d, b, int(count * 2 / w.st.coarse ** 0.5), False)


def rims(w):
    """For lobby_shell.py's tongues, which hang from the real edge of each hole: how far it is from the middle, in
    the hole's own half widths, at 24 angles from the right, up and round;
    0 where it runs on into another hole."""
    f = w.f
    for x, y, rx, ry in RIMS:
        far = []
        for a in np.arange(24) * np.pi / 12:
            t = np.arange(0.3, 1.8, 0.01)
            whole = f.sample(w.oB, w.st.at(x) + t * rx * np.cos(a), np.clip(y + t * ry * np.sin(a), 0.0, w.st.tall)) < 0.001
            run = np.convolve(whole, np.ones(12), "valid") > 11.5
            far.append(float(t[np.argmax(run)]) if run.any() else 0.0)
        print("  rim %.2f %.2f: %s" % (x, y, ", ".join("%.2f" % v for v in far)))


def crumbs(w, mesh, lod):
    """What broke off and has not fallen yet: bits of the brown coat along the foot of every hole, a few up its sides."""
    if w.st.lath:
        rims(w)
    f, rng = w.f, np.random.default_rng([w.st.seed, 31])
    rim = (w.oB > 0.001) & (w.oB < 0.011) & (w.dom > 0.02)
    foot = np.roll(w.B, 4, axis=0) > 0           # the coat goes on just below: a ledge
    odds = (rim * (0.12 + foot)).ravel()
    n = min(int(odds.sum() * 0.012), int(90 / w.st.coarse))
    for k in rng.choice(odds.size, n, replace=False, p=odds / odds.sum()) if n else ():
        j, i = divmod(int(k), f.ns)
        s, y = float(f.s[i]), float(f.y[j])
        size = float(np.clip(0.006 * np.exp(rng.normal(0, 0.45)), 0.0035, 0.015))
        cw["stone"](w, mesh, s, y, w.back(np.array([s]), np.array([y]))[0][0] + 0.004 + size * 0.7, size, rng, cw["BROWN"])


def laths(w, mesh):
    """Split laths nailed up by eye over the dark, wherever the plaster has left them; some snapped, some gone."""
    f, rng, low = w.f, np.random.default_rng([w.st.seed, 61]), CFG["least"] + 0.0004
    y = 0.03
    while y < w.st.tall - 0.03:
        half, tilt = 0.0135 + rng.uniform(-0.002, 0.002), rng.normal(0, 0.008)
        bare = f.sample(w.dB, f.s.astype(float), np.full(f.ns, y)) < 0.02         # and on a little way under the coat
        ends = np.flatnonzero(np.diff(np.concatenate([[0], bare.astype(int), [0]])))
        for i0, i1 in zip(ends[::2], ends[1::2]):
            a, b = float(f.s[i0]), float(f.s[min(i1, f.ns - 1)])
            luck = rng.random()
            if b - a < 0.05 or luck < 0.09:
                continue
            spans = [(a, b, 0.0)]
            if luck < 0.3 and b - a > 0.3:         # snapped, and an end of it hangs
                cut = rng.uniform(a + 0.1, b - 0.1)
                spans = [(a, cut - rng.uniform(0, 0.05), rng.uniform(0, 0.03)), (cut + rng.uniform(0, 0.12), b, -rng.uniform(0, 0.05))]
            for s0, s1, drop in spans:
                n = max(1, int((s1 - s0) / 0.3))
                if s1 - s0 < 0.03:
                    continue
                t = np.linspace(0, 1, n + 1)
                s = s0 + (s1 - s0) * t
                loose = t if drop > 0 else 1 - t
                mid = y + tilt * (s - (a + b) / 2) - abs(drop) * loose ** 2 + rng.normal(0, 0.0012, n + 1)
                front = low + 0.0052 + rng.normal(0, 0.0006, n + 1) + 0.12 * abs(drop) * loose
                own = rng.random()
                for up, d0, d1, ny, nn in ((None, 0, 0, 0.0, 1.0), (1, 0, -0.0052, 1.0, 0.0), (-1, 0, -0.0052, -1.0, 0.0)):
                    lo, hi = (mid - half, mid + half) if up is None else (mid + up * half, mid + up * half)
                    S, Y = np.concatenate([s, s]), np.concatenate([lo, hi])
                    D = np.concatenate([front + d0, front + d1])
                    k = np.arange(n)
                    tri = np.concatenate([np.stack([k, k + 1, k + n + 2], 1), np.stack([k, k + n + 2, k + n + 1], 1)])
                    mesh.add(S, Y, D, 0.0, ny, nn, cw["WOOD"], 0.0, own, 0.0, tri)
        y += 0.0385 * rng.uniform(0.94, 1.06)


made_bricks = cw["bricks"]


def bricks(w, mesh, lod):
    laths(w, mesh) if w.st.lath else made_bricks(w, mesh, lod)


def tiles():
    """One piece to a wall, called what the wall is called."""
    return {(k[:-1] if len(v[0].cuts) == 2 else k): v for k, v in made_tiles().items()}


def dark(st, deep):
    """Behind each wall, inside its thickness, something dark: a slanting look through a hairline gap must end in it."""
    marks = sorted(set([0.0, st.length] + [q for dr in st.doors for q in dr[:2]]))
    P, N, T = [], [], []
    for s0, s1 in zip(marks, marks[1:]):
        gaps = sorted((max(sill, 0.0), h) for (a, b, h), sill in zip(st.doors, st.sills) if a - 1e-6 <= s0 and s1 <= b + 1e-6)
        y0 = 0.0
        for lo, hi in gaps + [(cw["H"], None)]:
            if lo - y0 > 0.01:
                p, q = (st.P[0] + st.dir[0] * v - st.nrm[0] * deep for v in (s0, s1))
                k = len(P)
                P += [(p[0], y0, p[1]), (q[0], y0, q[1]), (q[0], lo, q[1]), (p[0], lo, p[1])]
                N += [(st.nrm[0][0], 0, st.nrm[0][1])] * 4
                T += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
            y0 = hi if hi is not None else y0
    P, T = np.array(P, float) + (0, CFG["foot"], 0), np.array(T)
    if np.dot(np.cross(P[1] - P[0], P[2] - P[0]), N[0]) < 0:
        T = T[:, ::-1]
    col = np.tile(np.array([[(cw["CONCRETE"] + 16 * (abs(st.nrm[0][0]) > 0.5)) * 8, 0, 128, 0]]), (len(P), 1))
    return P, np.array(N, float), np.zeros((len(P), 2)), col, T


def share_out(parts):
    files = {}
    for name, mat, P, N, uv, col, T in parts:
        st = next(s for s in STRIPS if name.startswith(s.name))
        if ROOM == "store":
            P2, N2, uv2, col2, T2 = dark(st, 0.05)
            P, N, uv, col, T = np.concatenate([P, P2]), np.concatenate([N, N2]), np.concatenate([uv, uv2]), np.concatenate([col, col2]), np.concatenate([T, T2 + len(P)])
        if ROOM == "lobby":        # quarters, or a wall would be lit by more lamps than the phone's renderer allows it
            mid = P[T].mean(1)
            part = np.searchsorted({"n": (3.0, 6.0), "s": (3.05, 5.95)}.get(st.name, (11.0,)), mid[:, 0 if st.along_x else 2]) * 2 + (mid[:, 1] > 3.1)
            for k in np.unique(part):
                u, i = np.unique(T[part == k], return_inverse=True)
                files.setdefault(CFG["file"], []).append(("%s_%d" % (name, k), mat, P[u], N[u], uv[u], col[u], i.reshape(-1, 3)))
            print("  %s: %d triangles, out to %s %s" % (name, len(T), P.min(0).round(3), P.max(0).round(3)))
            continue
        files.setdefault(SPLIT.get(st.name, CFG["file"]), []).append((name, mat, P, N, uv, col, T))
        print("  %s: %d triangles, out to %s %s" % (name, len(T), P.min(0).round(3), P.max(0).round(3)))
    for name, mine in files.items():
        path = os.path.join(OUT, name + ".glb")
        cw["write_glb"](path, mine)
        print("wrote", path, sum(len(p[6]) for p in mine), "triangles, %.1f MB" % (os.path.getsize(path) / 1e6))


for key in ("STRIPS", "ART", "SOUND", "BRICKS", "MOSS_AT", "FLAPS", "RUNS", "GOUGES", "CRACKS", "CUTS", "sheet_mesh", "tongues", "tiles", "share_out", "bricks"):
    cw[key] = globals()[key]
cw["LATHS"], cw["rubble"] = [], crumbs
# Moss is only painted on: in these rooms it is seen from two metres or more.
for key in ("steel", "cushions", "moss_tufts"):
    cw[key] = lambda *_: None
cw["main"]()
