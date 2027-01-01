from sets import *
# the tenant of the ninth floor never stopped growing
begin(1200, 860, 16); hall(4, 2.1, end=False); papers(14, (-.9, .8, .9, 6)); sc = 14.2; W = dict(sex=1, age=.6, weight=.62, muscle=.4, height=.5); P0 = Person(W, .1, 0, 1, []); e = P0.H[IX['eye.L']] * [0, 1, 1]; ro = 9; A = rot((0, 0, 1), 4) @ rot((0, 1, 0), ro); at = np.array([.0, 7.2, 1.52]) - A @ (Zb(e) * sc)
b = Body(tuple(at), 4, W, None, skin=.44, gaunt=.1, mouth=.25, scale=sc, roll=ro, foot=False, top=None, legs=None, hair=.07, dirt=.75, iris=(.16, .12, .07), extra=[('expression/units/caucasian/eyebrows-left-inner-up', .8), ('expression/units/caucasian/eyebrows-right-inner-up', .8), ('expression/units/caucasian/eye-left-opened-up', .5), ('expression/units/caucasian/eye-right-opened-up', .5)])
eye((.10, .4, 1.5), (.0, 8, 1.36), 27); torch((.42, .5, 1.25), (.02, 7.6, 1.36), 1050, 36, soft=.5); light('AREA', (0, 4.6, 2.75), (0, 6.6, 1.2), 10, (.6, .75, 1), .8); draw('e1', 1.05)
