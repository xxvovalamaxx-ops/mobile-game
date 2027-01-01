from sk import *
MODELS = '/tmp/claude-0/s/480884139152/scratchpad/gd/assets/models/'
class Many:
    """many boxes in one mesh"""
    def __init__(s): s.V, s.F = [], []
    def add(s, c, size, yaw=0., pitch=0., roll=0.):
        h = np.array(size, float) / 2; b = np.array([(x, y, z) for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)]) * h
        if yaw or pitch or roll: b = b @ (rot((0, 0, 1), yaw) @ rot((0, 1, 0), roll) @ rot((1, 0, 0), pitch)).T
        k = len(s.V); s.V += (b + np.array(c, float)).tolist(); s.F += [[k + i for i in f] for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))]; return s
    def out(s, mat, M=None):
        me = bpy.data.meshes.new('many'); V = np.array(s.V); V = V if M is None else V @ M[0].T + M[1]; me.from_pydata(V.tolist(), [], s.F); me.materials.append(mat); return link(bpy.data.objects.new('many', me))
def place(yaw, at): return rot((0, 0, 1), yaw), np.array(at, float)
def model(name, at, yaw=0., scale=1., mat=None, pitch=0., roll=0.):
    """one of the scanned things of the game; feet on `at`"""
    import glob; f = [x for e in ('*.gltf', '*.glb') for x in glob.glob(MODELS + name + '/**/' + e, recursive=True)][0]; old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f); new = [o for o in bpy.data.objects if o not in old]; e = bpy.data.objects.new('at', None); link(e)
    for o in new:
        if o.parent is None: o.parent = e
        if mat and o.type == 'MESH': o.data.materials.clear(); o.data.materials.append(mat)
    e.location = at; e.rotation_euler = (math.radians(pitch), math.radians(roll), math.radians(yaw)); e.scale = (scale,) * 3; return e
def facade(at, yaw, w, floors, bays, wall, trim, pane, fh=3.3, base=4.6, depth=12., broken=.3, cornice=.7, warm=None):
    """a prewar front: stone base, brick above, sash windows, a cornice. `at` is the left foot of the front, the front looks to -Y before yaw"""
    W, T, G = Many(), Many(), Many(); H = base + floors * fh; bw = w / bays; ww, wh = bw * .46, fh * .56; W.add((w / 2, depth / 2 + .45, H / 2), (w, depth, H)); 
    for f in range(floors):
        z = base + f * fh; W.add((w / 2, .22, z + fh * .12), (w, .45, fh * .24)); W.add((w / 2, .22, z + fh * .9), (w, .45, fh * .2))
        for b in range(bays + 1): W.add((np.clip(b * bw, bw * .27, w - bw * .27) if 0 < b < bays else (bw * .135 if b == 0 else w - bw * .135), .22, z + fh / 2), (bw * (.54 if 0 < b < bays else .27), .45, fh))
        for b in range(bays):
            cx, cz = (b + .5) * bw, z + fh * .52; T.add((cx, -.03, z + fh * .225), (ww * 1.25, .16, .12))
            if rng.random() > broken: T.add((cx, .3, cz), (.05, .05, wh)).add((cx, .3, cz), (ww, .05, .06)); G.add((cx, .36, cz), (ww, .02, wh))
            else: T.add((cx + rng.normal() * .1, .28, cz + rng.normal() * .3), (ww, .05, .06), 0, 0, rng.normal() * 9)
    W.add((w / 2, .22, base * .9), (w, .5, base * .2)); [W.add(((b + .5) * w / 5 + (0 if b < 2 else w / 5), .22, base * .4), (w / 5 * .8, .5, base * .82)) for b in (0, 1, 2, 3)]
    T.add((w / 2, -.05, base), (w + .2, .6, .28)); T.add((w / 2, -.2, H + .1), (w + .5, 1.1, .4)); T.add((w / 2, 0, H - .35), (w + .1, .5, .3)); [T.add(((k + .5) * w / (bays * 3), -.3, H - .18), (.16, .6, .32)) for k in range(bays * 3)]
    M = place(yaw, at); W.out(wall, M); T.out(trim, M); G.out(pane, M); return M, H
def fire_escape(M, x, floors, mat, base=4.6, fh=3.3, w=3.):
    B = Many()
    for f in range(floors):
        z = base + f * fh + fh * .16; B.add((x, -.55, z), (w, 1.05, .05)); [B.add((x, -1.05, z + q), (w, .03, .03)) for q in (.5, .95)]; [B.add((x + s * w / 2, -.55, z + .95), (.03, 1.05, .03)) for s in (-1, 1)]; [B.add((x - w / 2 + k * w / 14, -1.05, z + .48), (.018, .018, .95)) for k in range(15)]
        if f: [B.add((x + s_ - w * .25 + w * .5 * .5, -.55 + .0, z - fh / 2), (.05, .06, fh * 1.18), 0, 0, 33) for s_ in (0,)]; [B.add((x - .95 + 1.9 * (k + .5) / 11, -.55, z - fh + fh * (k + .5) / 11), (.2, .5, .03)) for k in range(11)]
    return B.out(mat, M)
def water_tank(at, wood, iron, s=1.):
    x, y, z = at; cyl((x, y, z + 3 * s), (x, y, z + 7 * s), 2.1 * s, wood, 2.0 * s, 26); cyl((x, y, z + 7 * s), (x, y, z + 8.5 * s), 2.3 * s, wood, .1, 26); [cyl((x, y, z + q * s), (x, y, z + (q + .08) * s), 2.16 * s, iron, None, 26) for q in (3.4, 4.2, 5, 5.8, 6.5)]; B = Many(); [B.add((x + a * 1.5 * s, y + b * 1.5 * s, z + 1.5 * s), (.2 * s, .2 * s, 3 * s)) for a in (-1, 1) for b in (-1, 1)]; B.add((x, y, z + 3 * s), (4 * s, 4 * s, .2 * s)); B.out(iron)
def car(at, yaw, body, glass_, dark, flat=0., taxi=None):
    """a sedan that stood for fifty years: rims in the mud, roof sagging"""
    prof = np.array([(-2.3, .35), (-2.32, .72), (-2.2, .92), (-1.35, 1.0), (-.72, 1.42 - flat), (.55, 1.44 - flat), (1.35, 1.05), (2.2, .93), (2.33, .7), (2.3, .35)]); V, F = [], []; n = len(prof); 
    for x, k in ((-.86, 1), (.86, 1)):
        for i, (y, z) in enumerate(prof): V.append((x * (.80 if z > 1.2 else 1 if .4 < z < 1.02 else .96), y, z))
    F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]; A, p = place(yaw, at); me = bpy.data.meshes.new('car'); me.from_pydata((np.array(V) @ A.T + p).tolist(), [], F); me.materials.append(body); link(bpy.data.objects.new('car', me)); G = Many()
    for s in (-1, 1): G.add((s * .80, -.45, 1.19 - flat / 2), (.06, .85, .30 - flat)).add((s * .80, .42, 1.19 - flat / 2), (.06, .78, .30 - flat))
    G.add((0, -1.04, 1.2), (1.35, .05, .5), 0, -55).add((0, .98, 1.22), (1.35, .05, .55), 0, 60); G.out(glass_, (A, p)); W = Many()
    for s in (-1, 1):
        for y in (-1.42, 1.42): a = np.array([s * .80, y, .27]) @ A.T + p; b = np.array([s * .90, y, .27]) @ A.T + p; cyl(a, b, .31, dark, None, 20)
    for y in (-2.33, 2.33): W.add((0, y, .55), (1.7, .1, .16))
    W.out(dark, (A, p))
    if taxi: Many().add((0, 0, 1.53 - flat), (.55, .2, .16)).out(taxi, (A, p))
def tree(at, h, bark, leaf, lean=(0, 0), seed=0, n=2600, size=.13, bare=False):
    r = np.random.default_rng(seed); tips = []
    def limb(p, d, l, rad, k):
        q = [p]; 
        for _ in range(6): d = unit(d + r.normal(size=3) * .13 + [0, 0, .05]); p = p + d * l / 6; q.append(p)
        tube(q, np.linspace(rad, rad * .62, 7), bark, 8)
        if k == 0 or rad < .012: tips.extend(q[2:]); return
        for _ in range(r.integers(2, 4)): limb(p, unit(d + r.normal(size=3) * .62 + [0, 0, .12]), l * r.uniform(.6, .82), rad * .58, k - 1)
        if k < 3: tips.extend(q[3:])
    limb(np.array(at, float), unit(np.array([lean[0], lean[1], 1.])), h * .36, h * .022, 4)
    if not bare: leaves(n, tips, h * .035, leaf, size)
    return tips
def grass(area, n, mat, h=.5, z=0., keep=None):
    V, F = [], []
    for _ in range(n):
        p = np.array([rng.uniform(area[0], area[2]), rng.uniform(area[1], area[3]), z])
        if keep and not keep(p): continue
        a = rng.uniform(0, 6.3); d = np.array([math.cos(a), math.sin(a), 0]); hh = h * rng.uniform(.4, 1.3); b = rng.normal(size=3) * [.3, .3, 0] * hh; w = .006 + .008 * hh; k = len(V); V += [p - d * w, p + d * w, p + b * .4 + [0, 0, hh * .6] + d * w * .7, p + b * .4 + [0, 0, hh * .6] - d * w * .7, p + b + [0, 0, hh]]; F += [(k, k + 1, k + 2, k + 3), (k + 3, k + 2, k + 4)]
    me = bpy.data.meshes.new('g'); me.from_pydata([list(map(float, v)) for v in V], [], F); me.materials.append(mat); return link(bpy.data.objects.new('g', me))
def apartment_door(c, yaw, mat, frame_, brass, w=.91, h=2.06, open_=0., number=None, hinge=1):
    """a steel-clad door in a steel frame, with knob, two locks and a peephole. c: middle of the threshold; the door looks to -Y before yaw"""
    A, p = place(yaw, c); F = Many(); [F.add((s * (w / 2 + .05), .0, h / 2), (.1, .16, h + .1)) for s in (-1, 1)]; F.add((0, 0, h + .05), (w + .2, .16, .1)); F.out(frame_, (A, p)); R = rot((0, 0, 1), open_ * -hinge); hx = np.array([hinge * w / 2, 0, 0]); D = Many(); L = lambda q: (np.array(q, float) - hx) @ R.T + hx
    for z, hh in ((h * .27, h * .40), (h * .74, h * .40)): D.add((0, -.03, z), (w * .68, .012, hh))
    D.add((0, 0, h / 2), (w - .01, .045, h - .01)); D.V = [L(v).tolist() for v in D.V]; D.out(mat, (A, p)); g = lambda q: L(q) @ A.T + p
    k = -hinge * (w / 2 - .075); cyl(g((k, -.02, .98)), g((k, -.075, .98)), .012, brass); cyl(g((k, -.06, .98)), g((k, -.10, .98)), .030, brass, .024); [cyl(g((k, -.02, z)), g((k, -.036, z)), .026, brass) for z in (1.16, 1.36)]; cyl(g((0, -.02, 1.52)), g((0, -.034, 1.52)), .014, brass)
    if number: text(number, g((0, -.036, 1.66)), yaw, .085, brass)
    return A, p, g
def text(s, at, yaw, size, mat, font=None, align='CENTER', thick=.003):
    c = bpy.data.curves.new('txt', 'FONT'); c.body = s; c.size = size; c.extrude = thick; c.align_x = align; c.align_y = 'CENTER'
    if font: c.font = bpy.data.fonts.load('/tmp/claude-0/s/480884139152/scratchpad/film/fonts/' + font)
    c.materials.append(mat); o = link(bpy.data.objects.new('txt', c)); o.location = at; o.rotation_euler = (math.pi / 2, 0, math.radians(yaw)); return o
def flight(at, yaw, n, mat, nose, w=1.15, rise=.178, run=.265, rail=None, sides=True):
    """a flight of n steps going up along +Y before yaw; returns the point where it ends"""
    B, N = Many(), Many(); [(B.add((0, (k + .5) * run, (k + 1) * rise - rise / 2 - .0), (w, run, rise)), N.add((0, k * run - .008, (k + 1) * rise - .012), (w, .05, .03))) for k in range(n)]; M = place(yaw, at); B.out(mat, M); N.out(nose, M)
    if rail:
        A, p = M
        for s in ((-1, 1) if sides else (1,)): q = lambda k, z: np.array([s * (w / 2 - .02), k * run, k * rise + z]) @ A.T + p; cyl(q(0, .95), q(n, .95), .022, rail); [cyl(q(k + .5, .1), q(k + .5, .95), .008, rail, None, 6) for k in range(n)]
    return np.array([0, n * run, n * rise]) @ M[0].T + M[1]
