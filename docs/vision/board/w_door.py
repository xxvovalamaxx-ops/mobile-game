from kit import *
# the hall: one door after another, and somebody who has been knocking for fifty years
begin(1600, 700, 24); wall = clay(.36, (1, .97, .86), scale=.9); fl = clay(.15, scale=3); dk = clay(.13, (.9, .78, .66), rough=.5); fr = clay(.24, (.9, .85, .75)); br = clay(.5, (1, .8, .45), metal=1, rough=.35)
box((0, 7, -.05), (2.1, 18, .1), fl); box((0, 7, 2.85), (2.1, 18, .1), wall); box((0, 14.5, 1.4), (2.2, .1, 2.9), wall)
for s in (-1, 1): box((s * 1.1, 7, 1.4), (.1, 18, 2.9), wall); box((s * 1.04, 7, .09), (.03, 18, .18), fr); box((s * 1.04, 7, .98), (.03, 18, .06), fr)
for k in range(5):
    apartment_door((-1.05, 2.0 + k * 2.5, 0), 90, dk, fr, br, number=str(9) + 'ABCDE'[k]); apartment_door((1.05, 3.1 + k * 2.5, 0), -90, dk, fr, br, number=str(9) + 'FGHJK'[k])
B = Many(); [B.add((rng.uniform(-.9, .9), rng.uniform(1, 12), .012), (.21, .28, .002), rng.uniform(0, 180), rng.normal() * 3, rng.normal() * 3) for _ in range(26)]; B.out(clay(.55, wear=.3)); scatter(260, (-1, 0, 1, 13), .022, clay(.4)); cyl((0, 5, 2.8), (0, 5, 2.35), .01, dk); cyl((0, 5, 2.36), (0, 5, 2.24), .16, clay(.3), .1)
kin('b5', (-.52, 7.0, 0), -90, dark=1.2); eye((.42, .0, 1.5), (-.22, 7, 1.12), 26); torch((.5, .1, 1.3), (-.45, 7, 1.05), 700, 34); light('AREA', (0, 14, 2.6), (0, 8, 0), 26, (.5, .68, 1), 1.); draw('w_door')
