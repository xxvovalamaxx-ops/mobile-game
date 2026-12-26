from sets import *
# the walker: the same circle, every night, for fifty years
begin(1000, 860, 14); y = room(5.6, 4.6); R = 1.25
def ring(o0, o1, z, v, nz, sd):
    n = 260; a = np.linspace(0, 2 * np.pi, n, endpoint=False); r_ = np.random.default_rng(sd); q = lambda k, amp: sum(amp / (i + 1) * np.sin(a * f + r_.uniform(0, 6)) for i, f in enumerate(k)); A = R + o0 + q((3, 7, 13, 29, 47), nz); B = R + o1 + q((2, 5, 11, 31, 53), nz)
    V = np.concatenate([np.stack([k * np.cos(a), k * np.sin(a) * .92, np.full(n, z)], 1) for k in (A, B)]); g = np.arange(2 * n).reshape(2, n); put('track', V, np.stack([g[0], np.roll(g[0], -1), np.roll(g[1], -1), g[1]], 1), clay(v, (1, .80, .55), .6, .7, 7))
ring(-.30, .30, .002, .27, .035, 1); ring(-.22, .21, .003, .38, .03, 2); ring(-.12, .11, .004, .54, .03, 3); B = Many(); [B.add((-2.8 + k * .09, 0, .0055), (.005, 4.4, .002)) for k in range(62)]; B.out(clay(.05))
table((1.95, 1.75, 0), .8, .6); chair((-2.2, 1.6, 0), 200)
b = Body((-1.16, .38, 0), 14, dict(sex=0, age=.85, weight=.25, muscle=.25, height=.5), lambda p: (spine(p, 10), neck(p, 26, 12), arm(p, 'L', 30, 6, 24), arm(p, 'R', 16, 6, 18), leg(p, 'L', 20, 3, 6), leg(p, 'R', -16, 3, 22), fingers(p, 'L'), fingers(p, 'R')), shut=1., hair=.42, hairlen=.30, top=(.42, .41, .38), legs=None, gaunt=.85, seed=6, loose=.02)
h = b.j('upperleg01.L') * .5 + b.j('upperleg01.R') * .5; A = rot((0, 0, 1), 14); lathe([(h[0], h[1], h[2] + .14, .17, .15), (h[0], h[1], h[2] - .04, .22, .20), (h[0], h[1], h[2] - .32, .27, .27), (h[0], h[1], h[2] - .52, .31, .31)], clay(.42, (1, .97, .9), .95, .6, 9), .022, 0, 5)
papers(5, (1, -1.6, 2.4, 0)); eye((.75, -2.45, 1.95), (-.25, .25, .62), 23); torch((.9, -2.5, 1.9), (-.3, .5, .5), 150, 60); light('AREA', (0, 2.9, 1.9), (0, 0, .4), 60, (.55, .7, 1), 1.2); draw('d2')
