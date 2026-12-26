from sets import *
begin(900, 1000, 16); y = room(5.4, 4.2, win=False); wood = clay(.30, (1, .72, .45)); steel = clay(.45, metal=.9, rough=.35); tape = clay(.55, (1, .98, .9)); lea = clay(.10, (1, .6, .4))
def P(p): spine(p, 8, 5); neck(p, -2, -14); arm(p, 'L', 16, 14, 34); arm(p, 'R', 34, 10, 50); leg(p, 'L', 4, 5, 3); leg(p, 'R', 8, 3, 10); fingers(p, 'L', (14, 20, 14))
b = Body((0, 0, .0), 8, dict(sex=1, age=.75, weight=.3, muscle=.45, height=.6), P, gaunt=.7, top=(.24, .23, .20), legs=(.10, .11, .15), sleeves=False, tears=.25, lose=('lowerleg01.L', 'lowerarm01.R'), hair=.12, extra=[('expression/units/caucasian/mouth-corner-puller', .8)], foot=True, seed=4)
# he lost a leg and used a chair; he lost a hand and used what was in the kitchen
k = b.j('lowerleg01.L'); q = np.array([k[0] + .03, k[1] + .02, -.44]); 
R = Body.__init__
base = min(b.j('foot.R', True)[2], b.j('foot.R')[2]) - .06; cyl(k + [0, 0, .10], (k[0] + .02, k[1] - .02, base + .02), .024, wood, .017); cyl(k + [.07, .02, .02], (k[0] + .16, k[1] + .10, base + .02), .02, wood, .015); cyl(k + [-.05, .05, .02], (k[0] - .06, k[1] + .16, base + .02), .02, wood, .015); box((k[0] + .03, k[1] + .03, k[2] - .16), (.24, .20, .022), wood); [cyl(k + [0, 0, z], k + [0, 0, z + .022], .066 - .004 * i, lea if i % 2 else tape) for i, z in enumerate((-.03, .01, .05, .09))]
e = b.j('lowerarm01.R'); d = unit(np.array([-.30, -.62, -.36])); w = e + d * .27; cyl(e - d * .05, w, .030, wood, .020); [cyl(e + d * t, e + d * (t + .02), .048 - .1 * t, tape if i % 2 else lea) for i, t in enumerate((-.03, .01, .05, .09))]
for a, l, fl in ((-24, .27, 1), (-9, .31, 0), (6, .24, 1), (21, .20, 0)): v = rot((0, 0, 1), a) @ d; s = w + v * .02; cyl(s, s + v * .09, .009, wood); (box(s + v * (.09 + l / 2), (.030, l, .003), steel, math.degrees(math.atan2(v[1], v[0])) - 90, .001, math.degrees(math.asin(v[2]))) if fl else [cyl(s + v * .09, s + v * (.09 + l * .62), .004, steel)] + [cyl(s + v * (.09 + l * .62) + np.array([o, 0, 0]), s + v * (.09 + l) + np.array([o, 0, 0]), .0025, steel) for o in (-.012, -.004, .004, .012)])
u = b.j('spine03'); [tube([b.j('clavicle.L', True) + [.0, -.07, .05], u + [s * .02, -.17, .02], b.j('pelvis.R', True) + [0, -.12, .16]], .012, lea) for s in (0,)]
box((-1.4, 1.95, 1.3), (1.5, .08, .9), clay(.26, (1, .8, .55))); [cyl((-2.0 + .24 * i, 1.88, 1.62), (-2.0 + .24 * i, 1.88, 1.30 + .06 * (i % 3)), .014, steel) for i in range(6)]
bpy.context.view_layer.update(); scatter(60, (-2, -1.4, 2, 1.6), .03, clay(.4)); look((.02, 0, .72 + base * .3), 2.25, 1.15, 26, .25, 210, 62, 30); draw('a1', 1.05)
