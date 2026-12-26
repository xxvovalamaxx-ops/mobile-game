from sets import *
# every last word that was said in this building, from two hundred beaks
begin(1000, 860, 14); wall = clay(.32, (1, .96, .86), scale=.9); st = clay(.26, scale=2); nose = clay(.4); rail = clay(.10, metal=.5); box((0, 3.9, 2.4), (5, .1, 5), wall); [box((s * 1.35, 1.5, 2.4), (.1, 6, 5), wall) for s in (-1, 1)]; box((0, -.6, -.05), (2.7, 3, .1), st); top = flight((0, .2, 0), 0, 11, st, nose, 2.3, rail=rail); box((0, 3.55, top[2] - .05), (2.7, 1.1, .1), st); box((0, 3.83, top[2] + 1.05), (.95, .06, 2.1), clay(.1))
b = blob([[(0, .13, .075, .018), (0, .06, .078, .040), (0, -.02, .085, .050), (0, -.055, .135, .030), (0, -.068, .175, .024)], [(0, -.088, .172, .010), (0, -.115, .165, .004)], [(0, .10, .07, .020), (0, .22, .055, .012)]] + [[(s * .042, .02, .09, .022), (s * .036, .16, .07, .012)] for s in (-1, 1)] + [[(s * .018, -.01, .045, .006), (s * .018, -.015, .004, .005)] for s in (-1, 1)], clay(.30, (.88, .94, 1), .6, .4, 30), .0055, 3, 'bird'); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(b.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(b); ms = [me]
for v in (.12, .46): m2 = me.copy(); m2.materials.clear(); m2.materials.append(clay(v, (.9, .95, 1), .6, .4, 30)); ms.append(m2)
cam = np.array([.1, -2.2, 1.35]); E = Many(); ey = []
def bird(p):
    d = cam - p; yw = math.degrees(math.atan2(d[1], d[0])) + 90 + rng.normal() * 9; o = link(bpy.data.objects.new('b', ms[rng.choice(3, p=[.55, .3, .15])])); s = rng.uniform(1.0, 1.35); o.location = p; o.rotation_euler = (0, 0, math.radians(yw)); o.scale = (s,) * 3; A = rot((0, 0, 1), yw); [ey.append(p + A @ (np.array([q * .0215, -.078, .180]) * s)) for q in (-1, 1)]
for k in range(11):
    for x in np.arange(-1.05, 1.06, .185): rng.random() < .80 and bird(np.array([x + rng.normal() * .03, .2 + (k + .5) * .265 + rng.normal() * .03, (k + 1) * .178]))
for _ in range(34): bird(np.array([rng.uniform(-1.2, 1.2), rng.uniform(-.75, .1), 0]))
for s in (-1, 1): [bird(np.array([s * 1.13, .2 + t * 11 * .265, .97 + t * 11 * .178])) for t in np.linspace(.04, .96, 13)]
for x in np.arange(-1.1, 1.2, .2): bird(np.array([x, 3.3, top[2]]))
for p in ey: E.add(p, (.007, .007, .007))
E.out(glow((1, .55, .25), 4.)); eye(tuple(cam), (0, 1.5, .95), 21); torch((.45, -2.1, 1.3), (0, 1.6, .95), 260, 62, soft=.6); light('AREA', (0, 3.4, 4.4), (0, 1, .5), 40, (.55, .7, 1), 1.); draw('c2')
