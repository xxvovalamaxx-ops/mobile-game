from sets import *
# the lobby at night: nobody here has been awake for fifty years
begin(1400, 760, 10); st = clay(.30, (1, .96, .9), scale=.5); fl = Mat('marble'); p = fl.n('NewGeometry').outputs['Position']; fl.set(Base_Color=fl.mix(fl.ramp(fl.noise(p, 1.2, 6, .7), .4, .7), (.10, .10, .105, 1), (.035, .035, .04, 1)), Roughness=.22); dk = clay(.05, metal=.5)
box((0, 20, -.05), (60, 70, .1), fl.m); [box((s * 7.5, 6 + k * 7, 8), (1.3, 1.3, 16), st) for s in (-1, 1) for k in range(5)]; [box((s * 17, 20, 8), (.4, 70, 16), st) for s in (-1, 1)]; B = Many(); [B.add((-17 + i * 1.7, 46, 8), (.12, .12, 16)) for i in range(21)]; [B.add((0, 46, z), (34, .12, .12)) for z in range(2, 16, 2)]; B.out(dk); box((0, 46.4, 8), (36, .05, 16), glow((.35, .48, .75), .10)); G = Many(); [G.add((-6 + i * 1.5, 24, .55), (.25, 1.4, 1.1)) for i in range(9)]; G.out(dk)
var = []; cols = [(.10, .10, .13), (.24, .21, .17), (.28, .10, .09), (.13, .17, .22), (.33, .32, .29), (.08, .08, .08)]
for v in range(6):
    old = set(bpy.data.objects); f, sd = (16, 8, 22, 12, 14, 20)[v], (6, -10, 0, 9, -5, 12)[v]
    Body((0, 0, 0), 0, dict(sex=(1, 0, 1, 0, 1, 0)[v], age=(.4, .7, .9, .3, .5, .6)[v], weight=(.3, .4, .5, .3, .6, .2)[v], muscle=.4, height=(.62, .55, .6, .55, .7, .55)[v]), lambda p: (spine(p, f, sd), neck(p, 21 - f * .55, -sd), arm(p, 'L', f * .8 + 2, 3, 8), arm(p, 'R', f * .7, 2, 10), leg(p, 'L', 2, 3, 8, -4), leg(p, 'R', 3, 3, 10, -5), fingers(p, 'L', (22, 30, 22)), fingers(p, 'R', (18, 26, 18))), shut=1., hair=(.06, .3, .4, .05, .09, .2)[v], hairlen=(0, .16, 0, .26, 0, .2)[v], top=cols[v], legs=cols[(v + 3) % 6], gaunt=.7, seed=v + 1, loose=.016)
    new = [o for o in bpy.data.objects if o not in old]; bpy.ops.object.select_all(action='DESELECT'); ms = [o for o in new if o.type == 'MESH']; var.append([o.data for o in new]); mats = [o.matrix_world.copy() for o in new]; [bpy.data.objects.remove(o) for o in new]
def inst(k, at, yaw, s=1.):
    for d in var[k]: o = link(bpy.data.objects.new('i', d)); o.location = at; o.rotation_euler = (0, 0, math.radians(yaw)); o.scale = (s,) * 3
for k_, x_, y_, w_ in ((0, -.95, 2.75, 6), (3, .55, 3.35, -4), (2, 1.75, 2.75, -10), (4, -.25, 4.5, 3), (1, -2.2, 3.2, 12)): inst(k_, (x_, y_, 0), w_)
for r in range(1, 9):
    for c in np.arange(-6, 7):
        if r < 2 and abs(c) < 2.6: continue
        if rng.random() < .13: continue
        inst(rng.integers(0, 6), (c * 1.02 + rng.normal() * .13 + (r % 2) * .4, 2.7 + r * 1.35 + rng.normal() * .15, 0), rng.normal() * 9, rng.uniform(1.0, 1.06))
eye((.15, 0, 1.62), (.1, 6, 1.75), 21); torch((.35, -1.3, 1.75), (.2, 4, 1.25), 560, 50, soft=.5); draw('d1', 1.25)
