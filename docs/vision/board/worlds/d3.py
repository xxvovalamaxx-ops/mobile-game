from sets import *
# the nightmare: whatever it dreams, it is running from it, and you are in the way
begin(820, 900, 16); hall(4, 2.1); 
def P(p): spine(p, 26, 5); neck(p, -30, -10); arm(p, 'L', 96, 20, 16, 20); arm(p, 'R', 78, 26, 34, -10); leg(p, 'L', 52, 4, 50); leg(p, 'R', -22, 4, 40); fingers(p, 'L', (6, 16, 12)); fingers(p, 'R', (10, 24, 20))
b = Body((.06, 2.15, 0), 5, dict(sex=1, age=.55, weight=.2, muscle=.35, height=.6), P, shut=1., mouth=1.25, gaunt=.9, top=(.32, .32, .34), legs=(.22, .24, .30), hair=.10, seed=8, loose=.018, tears=.2, skin=.46, extra=[('expression/units/caucasian/eyebrows-left-inner-up', 1.), ('expression/units/caucasian/eyebrows-right-inner-up', 1.), ('expression/units/caucasian/mouth-retraction', .5)])
c = b.f(b.head(b.P.H[IX['eye.L']] * [0, 1, 1])); c[2] -= .10; eye((.10, .30, 1.36), (c[0] + .02, c[1], c[2] - .12), 21); torch((.38, .35, 1.2), (c[0], c[1], c[2] - .1), 46, 66); light('AREA', (0, 7, 2.6), (0, 2, 1), 30, (.5, .68, 1), 1.); draw('d3', 1.05)
