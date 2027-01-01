from sets import *
begin(820, 900, 18); stage(); W = dict(sex=0., age=.25, weight=.34, muscle=.35, height=.5)
b = Body((0, 0, 0), 9, W, lambda p: neck(p, 4, -7), hairlen=.24, top=(.34, .11, .09), legs=(.08, .11, .18), hair=.07, seed=3, wear=1500, eyes=False, skin=.46)
c = b.f(b.head(b.P.H[IX['eye.L']] * [0, 1, 1])); eye((c[0] + .10, c[1] - .56, c[2] + .0), (c[0] + .01, c[1], c[2] - .035), 40); torch((c[0] + .34, c[1] - .62, c[2] + .22), (c[0], c[1], c[2] - .06), 6.5, 60); light('AREA', (c[0] - .8, c[1] + .1, c[2] + .3), tuple(c), 3., (.55, .7, 1), .4); draw('b2', 1.05)
