from sets import *
# you break into a flat, and the dead person on the floor is wearing your jacket
begin(1000, 760, 14); y = room(5, 4.2); OR = (.50, .20, .05); table((1.3, .9, 0)); chair((.55, 1.0, 0), 60); papers(12, (-2, -1, 2, 1.6))
b = Body((.12, 1.12, .16), 12, dict(sex=1, age=.3, weight=.32, muscle=.42, height=.5), lambda p: (neck(p, 8, 0, 32), arm(p, 'L', 8, 38, 40), arm(p, 'R', 60, 28, 30), leg(p, 'L', 6, 8, 12), leg(p, 'R', 34, 10, 58), fingers(p, 'L', (24, 34, 24))), pitch=-90, foot=False, top=OR, legs=(.09, .10, .13), hair=.09, gaunt=.95, skin=.30, shut=1., loose=.018, seed=2, dirt=.9)
V = [np.array(v.co) for o in bpy.data.objects if o.name.startswith(('skin', 'top', 'legs', 'hair')) for v in list(o.data.vertices)[::50]]; lo = np.quantile(np.array(V)[:, 2], .01); [setattr(o, 'location', (0, 0, -lo + .01)) for o in bpy.data.objects if o.name.startswith(('skin', 'top', 'legs', 'hair', 'eye'))]
hand('L', (18, 22, 16), (.10, 1, -.34), (-.25, .35, 1), (-.22, -.60, 1.02), skin=.42, cuff=(1, .0, .0), arm=.75); 
J = clay(.50, (1, .4, .1), .95, .5, 14)
for o in bpy.data.objects:
    if o.type == 'MESH' and len(o.data.vertices) and not o.name.startswith(('skin', 'top', 'legs', 'hair', 'eye', 'hand')):
        c = np.array(o.matrix_world) @ np.append(np.mean([v.co for v in o.data.vertices], 0), 1); (c[1] < -.62 and .7 < c[2] < 1.2 and abs(c[0]) < .8) and (o.data.materials.clear(), o.data.materials.append(J))
light('AREA', (.1, -1.5, 1.7), (-.3, -.75, .95), 1.6, (1, .84, .62), .3)
eye((.05, -1.35, 1.58), (.06, .85, .22), 24); torch((.45, -1.15, 1.2), (.08, .8, .12), 95, 52); light('AREA', (0, 2.6, 1.8), (0, 0, .4), 34, (.55, .7, 1), 1.2); draw('b3')
