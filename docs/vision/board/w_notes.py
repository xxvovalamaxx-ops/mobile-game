from kit import *
# the other side of the door: a chair, a blanket, and everything that was pushed under it
begin(1400, 640, 24); wall = clay(.34, (1, .95, .84), scale=.9); fl = clay(.17, (1, .8, .6), scale=2); dk = clay(.20, (.95, .85, .7), rough=.5); fr = clay(.30, (.95, .9, .8)); br = clay(.5, (1, .8, .45), metal=1, rough=.35); pap = clay(.62, wear=.35, scale=6)
box((0, 0, -.05), (6, 7, .1), fl); box((-2.0, 1.6, 1.4), (3.0, .1, 2.9), wall); box((2.0, 1.6, 1.4), (3.0, .1, 2.9), wall); box((0, 1.6, 2.5), (1.4, .1, .8), wall); box((-2.4, 0, 1.4), (.1, 7, 2.9), wall)
A, p, g = apartment_door((0, 1.56, 0), 0, dk, fr, br); [box((.32, 1.50, z), (.17, .05, .09), br) for z in (1.18, 1.38, 1.56)]; tube([(.36, 1.47, 1.62), (.42, 1.45, 1.52), (.5, 1.46, 1.60)], .006, br)
o = cyl((0, 1.533, 1.50), (0, 1.531, 1.50), .075, clay(.05, rough=.25, wear=0)); [cyl((s * .20, 1.533, 1.32), (s * .20, 1.531, 1.32), .055, clay(.09, rough=.3, wear=0)) for s in (-1, 1)]
B = Many(); 
for k in range(75): a = abs(rng.normal()) * .55; B.add((rng.normal() * (.22 + a * .5), 1.50 - a, .006 + .0022 * k * (a < .4)), (.105 + .1 * (k % 3 == 0), .15 + .08 * (k % 4 == 0), .0016), rng.uniform(0, 180), rng.normal() * 5, rng.normal() * 5)
B.out(pap); model('SchoolChair_01', (-.10, .30, 0), 180, 1.)
scatter(90, (-2, -1, 2, 1.4), .015, clay(.4)); eye((1.25, -2.5, 1.5), (-.02, 1.4, .78), 27); light('AREA', (2.6, -1.4, 2.2), (-.1, 1.4, .5), 26, (.62, .76, 1), .25); torch((.9, -1.5, 1.2), (0, 1.5, .8), 70, 40); draw('w_notes', 1.1)
