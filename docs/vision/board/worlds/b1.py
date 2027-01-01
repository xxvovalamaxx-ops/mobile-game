from sets import *
# the same woman, again and again: a copy of a copy of a copy
begin(1400, 760, 14); L = hall(4, 5.2, y0=-3, doors=False, end=True); br = clay(.5, (1, .8, .45), metal=1, rough=.35)
W = dict(sex=0., age=.25, weight=.34, muscle=.35, height=.5); K = dict(who=W, hairlen=.22, top=(.34, .11, .09), legs=(.08, .11, .18), hair=.07, seed=3)
def st(a=0): return lambda p: (neck(p, 2 + a), arm(p, 'L', 3, 4, 8), arm(p, 'R', 5, 4, 10), fingers(p, 'L', (16, 22, 16)), fingers(p, 'R', (16, 22, 16)))
def tear(V, P, ps, eye_=False):   # like a page that was pulled while it was being copied
    y = V[:, 1]; q = V.copy(); q[:, 0] += .13 * step(1.02, 1.045, y) - .21 * step(1.30, 1.32, y) + .15 * step(1.50, 1.515, y) + .05 * np.sin(y * 9); q[:, 1] += .16 * step(1.1, 1.6, y); q[:, 0] *= 1 + .35 * step(.7, .3, y) * 0; return q
Body((-1.72, 3.0, 0), 6, pose=st(), **K); Body((-.95, 3.35, 0), 3, pose=st(2), wear=70, **K); Body((.0, 3.05, 0), 0, pose=st(4), wear=700, eyes=False, **K)
Body((.92, 3.35, 0), -3, pose=st(3), wear=120, **K); Body((1.06, 3.30, .05), -9, pose=lambda p: (neck(p, 8, 14), arm(p, 'L', 24, 16, 30), arm(p, 'R', -8, 4, 6)), wear=160, eyes=False, **K); Body((1.90, 3.0, 0), -6, pose=st(6), warp=tear, eyes=False, wear=300, **K)
papers(20, (-2.4, .5, 2.4, 8)); eye((.05, .05, 1.50), (.08, 3.2, 1.12), 22.5); torch((.5, -.7, 1.5), (.05, 3.1, 1.0), 250, 88, soft=.6); light('AREA', (0, L - .4, 2.6), (0, 3, 1), 60, (.5, .68, 1), 1.5); draw('b1')
