"""storyboard kit: blocks out a shot in 3D, lights it with one torch, and draws it as chalk on black paper.
World here: Blender's (Z up, metres). The camera is the eyes. See the end of the file for what one frame looks like."""
import sys, os, math, json, time; sys.path.insert(0, '/tmp/claude-0/s/480884139152/scratchpad/flesh')
import warnings; warnings.filterwarnings('ignore')
import bpy, mathutils, numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter, zoom
import scene as sc_
from scene import mesh, Mat, start as start_, light, link, rot, unit, frame, normals
import hands as hn
KIN = '/tmp/claude-0/s/480884139152/scratchpad/flesh/kin/'; OUT = '/tmp/claude-0/s/480884139152/scratchpad/film2/board/'; TEX = '/tmp/claude-0/s/480884139152/scratchpad/art/assets/textures/'
rng = np.random.default_rng(5)
def begin(w=1280, h=544, spp=24, seed=5):
    global rng; rng = np.random.default_rng(seed); s = start_(w, h, spp); s.world.node_tree.nodes['Background'].inputs[0].default_value = (.010, .013, .018, 1); s.cycles.max_bounces = 4; return s
_m = {}
def clay(v=.3, tint=(1, .97, .92), rough=.8, wear=.5, scale=2., metal=0., name=None):
    """a plain matt stuff of brightness v with stains on it (v .02 black, .8 white)"""
    M = Mat(name or 'clay'); p = M.n('NewGeometry').outputs['Position']; c = [v * t for t in tint]; a = M.mix(M.math('MULTIPLY', M.ramp(M.noise(p, scale, 6, .65, .4), .4, .66), wear), (*c, 1), (*[x * .28 for x in c], 1)); M.set(Base_Color=a, Roughness=rough, Metallic=metal, Normal=M.bump(M.noise(p, scale * 9, 5, .6), .02, .35)); return M.m
def tex(folder, sc=2., tint=(1, 1, 1), **k): return sc_.pbr(folder, folder, sc, tint, **k)   # a photographed surface; folders in TEX, boxes only
def glow(col=(1, .6, .3), e=3.): M = Mat('glow'); M.set(Base_Color=(0, 0, 0, 1), Emission_Color=(*col, 1), Emission_Strength=e); return M.m
def glass(v=.02, rough=.05): M = Mat('glass'); M.set(Base_Color=(v, v, v, 1), Roughness=rough, Specular_IOR_Level=.8); return M.m
def water(rough=.03, v=.01):
    M = Mat('water'); p = M.n('NewGeometry').outputs['Position']; M.set(Base_Color=(v, v * 1.1, v * 1.1, 1), Roughness=rough, Specular_IOR_Level=.7, Normal=M.bump(M.noise(p, 3.5, 3, .5), .02, .15)); return M.m
def box(c, size, mat, yaw=0., bevel=.004, pitch=0., roll=0.): o = sc_.box('b', (0, 0, 0), size, mat, bevel); o.location = c; o.rotation_euler = (math.radians(pitch), math.radians(roll), math.radians(yaw)); return o
def cyl(a, b, r, mat, r2=None, n=20):
    a, b = np.array(a, float), np.array(b, float); d = b - a; u = unit(d); s = unit(np.cross(u, [0, 0, 1.] if abs(u[2]) < .9 else [1., 0, 0])); t = np.cross(u, s); r2 = r if r2 is None else r2; an = np.linspace(0, 2 * np.pi, n, endpoint=False); ring = lambda p, q: p + q * (np.cos(an)[:, None] * s + np.sin(an)[:, None] * t); V = np.concatenate([ring(a, r), ring(b, r2), [a], [b]]); F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]; T = [(2 * n, (i + 1) % n, i) for i in range(n)] + [(2 * n + 1, n + i, n + (i + 1) % n) for i in range(n)]; me = bpy.data.meshes.new('c'); me.from_pydata(V.tolist(), [], F + T); me.materials.append(mat); o = link(bpy.data.objects.new('c', me)); [setattr(p, 'use_smooth', i < n) for i, p in enumerate(me.polygons)]; return o
def tube(pts, r, mat, n=10):
    """a bent pipe, cable, root or vine through these points (r: one radius or one for each point)"""
    P = np.array(pts, float); R = np.full(len(P), r) if np.isscalar(r) else np.array(r, float); c = bpy.data.curves.new('t', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = 1.; c.bevel_resolution = 3; s = c.splines.new('POLY'); s.points.add(len(P) - 1)
    for i, p in enumerate(P): s.points[i].co = (*p, 1); s.points[i].radius = R[i]
    c.materials.append(mat); return link(bpy.data.objects.new('t', c))
def sheet(corners, mat, bump=.0, n=60, seed=0):
    """a four-cornered sheet (cloth, ground, water, a fallen ceiling), rumpled by bump metres"""
    q = np.array(corners, float); u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n)); u, v = u.ravel()[:, None], v.ravel()[:, None]; P = (1 - u) * (1 - v) * q[0] + u * (1 - v) * q[1] + u * v * q[2] + (1 - u) * v * q[3]; nn = unit(np.cross(q[1] - q[0], q[3] - q[0])); 
    from body import noise
    P = P + nn * (bump * (noise(P + seed * 7.3 + 50, 1.3) + .5 * noise(P + seed + 90, 4)))[:, None]; g = np.arange(n * n).reshape(n, n); F = np.stack([g[:-1, :-1].ravel(), g[:-1, 1:].ravel(), g[1:, 1:].ravel(), g[1:, :-1].ravel()], 1); me = bpy.data.meshes.new('s'); me.from_pydata(P.tolist(), [], F.tolist()); me.materials.append(mat); o = link(bpy.data.objects.new('s', me)); [setattr(p, 'use_smooth', True) for p in me.polygons]; return o
def scatter(n, area, size, mat, z=0., flat=.4):
    """rubble, leaves, paper: n little pieces inside area (x0, y0, x1, y1)"""
    V, F = [], []
    for _ in range(n):
        s = size * (.4 + abs(rng.normal())); c = np.array([rng.uniform(area[0], area[2]), rng.uniform(area[1], area[3]), z + s * flat * .4]); A = rot(rng.normal(size=3), rng.uniform(0, 25)) @ rot((0, 0, 1), rng.uniform(0, 360)); b = np.array([(x, y, w) for w in (-1, 1) for y in (-1, 1) for x in (-1, 1)]) * [s, s * rng.uniform(.4, 1), s * flat] * .5; b *= 1 + rng.normal(size=(8, 3)) * .18; k = len(V); V += (c + b @ A.T).tolist(); F += [[k + i for i in f] for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))]
    me = bpy.data.meshes.new('r'); me.from_pydata(V, [], F); me.materials.append(mat); return link(bpy.data.objects.new('r', me))
def leaves(n, at, spread, mat, size=.05, drop=0.):
    """n leaves round the points in `at` (list of points), hanging out by `spread`"""
    A = np.array(at, float); c = A[rng.integers(0, len(A), n)] + rng.normal(size=(n, 3)) * spread - np.array([0, 0, 1]) * abs(rng.normal(size=(n, 1))) * drop; V, F = [], []
    for p in c: s = size * rng.uniform(.5, 1.3); R = rot(rng.normal(size=3), rng.uniform(0, 180)); q = np.array([(0, -1, 0), (.55, -.2, .12), (.35, .5, .05), (0, 1, -.1), (-.35, .5, .05), (-.55, -.2, .12)]) * s; k = len(V); V += (p + q @ R.T).tolist(); F += [(k, k + 1, k + 2, k + 3), (k, k + 3, k + 4, k + 5)]
    me = bpy.data.meshes.new('l'); me.from_pydata(V, [], F); me.materials.append(mat); return link(bpy.data.objects.new('l', me))
def vines(starts, mat_stem, mat_leaf, length=2., down=True, leaf=.05, thick=.008, wander=.25, dense=60):
    pts = []
    for s in starts:
        p = np.array(s, float); q = [p.copy()]; d = np.array([0, 0, -1. if down else 1.])
        for _ in range(int(length / .12)): d = unit(d + rng.normal(size=3) * wander * [1, .3, .4]); d[2] = -abs(d[2]) if down else abs(d[2]); p = p + d * .12; q.append(p.copy())
        tube(q, np.linspace(thick, thick * .3, len(q)), mat_stem, 6); pts += q
    if dense: leaves(dense * len(starts), pts, .05, mat_leaf, leaf)
    return pts
def kin(name, at, yaw=0., pitch=0., scale=1., dark=1.):
    """one of the sixteen grown bodies: k1 b0 b1 b2 b4 b5 b6 c0 c1 c5 d0 d1 d2 d4 d6 d7. yaw 0 looks towards -Y."""
    j = json.load(open(KIN + name + '.json')); raw = open(KIN + name + '.bin', 'rb').read(); g = lambda k, t=np.float32: np.frombuffer(raw, t, j['data'][k][1], j['data'][k][0]); P = g('pos').reshape(-1, 3) * scale; uv = g('uv').reshape(-1, 2); T = g('tri', np.int32).reshape(-1, 3)[:, ::-1]; Q = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1); A = rot((0, 0, 1), yaw) @ rot((1, 0, 0), pitch); Q = Q @ A.T + np.array(at); me = bpy.data.meshes.new('kin'); me.from_pydata(Q.tolist(), [], T.tolist()); l = me.uv_layers.new(); l.data.foreach_set('uv', np.stack([uv[T.ravel(), 0], 1 - uv[T.ravel(), 1]], 1).ravel()); [setattr(p, 'use_smooth', True) for p in me.polygons]
    M = Mat('kin'); im = bpy.data.images.load(KIN + name + '_color.jpg'); c = M.n('TexImage', dict(image=im)).outputs[0]; ns = bpy.data.images.load(KIN + name + '_normal.jpg'); ns.colorspace_settings.name = 'Non-Color'; nm = M.n('NormalMap', Color=M.n('TexImage', dict(image=ns)).outputs[0]); M.set(Base_Color=M.mix(1., c, (dark * .8, dark * .76, dark * .7, 1), 'MULTIPLY'), Roughness=.5, Normal=nm.outputs[0], Subsurface_Weight=.1, Subsurface_Scale=.01); me.materials.append(M.m); o = link(bpy.data.objects.new('kin', me))
    if 'hpos' in j['data']:
        hp = g('hpos').reshape(-1, 3) * scale; ht = g('htri', np.int32).reshape(-1, 3); hq = np.stack([hp[:, 0], -hp[:, 2], hp[:, 1]], 1) @ A.T + np.array(at); hm = bpy.data.meshes.new('kh'); hm.from_pydata(hq.tolist(), [], ht.tolist()); hm.materials.append(clay(.05, rough=.6, wear=0)); link(bpy.data.objects.new('kh', hm))
    return o, j
def hand(side='R', curl=(20, 30, 20), forward=(0, 1, 0), back=(0, 0, 1), at=(0, 0, 0), thumb=1., skin=.34, sleeve=True, arm=.30, who=None, cuff=(.05, .055, .06)):
    """my own hand: `at` is the middle of the palm, `forward` where the fingers point, `back` where the back of the hand looks; curl is the bend of the three finger joints in degrees (0 flat, 50/70/45 a fist)"""
    Y = lambda v: np.array([v[0], v[2], -v[1]], float); h = hn.one(who or dict(sex=1., age=.25, weight=.35, muscle=.5, height=.5), 'young', 'caucasian', side, curl, Y(forward), Y(back), Y(at), .15, thumb); V = np.stack([h['V'][:, 0], -h['V'][:, 2], h['V'][:, 1]], 1); f = [tuple(q) if q[2] != q[3] else tuple(q[:3]) for q in h['F'].tolist()]; me = bpy.data.meshes.new('hand'); me.from_pydata(V.tolist(), [], f); c = me.attributes.new('col', 'FLOAT_VECTOR', 'POINT'); c.data.foreach_set('vector', (h['col'] * skin / max(.02, h['col'].mean())).astype(np.float32).ravel()); M = Mat('hand'); p = M.n('NewGeometry').outputs['Position']; d = M.ramp(M.noise(p, 45, 5, .7), .45, .7); M.set(Base_Color=M.mix(M.math('MULTIPLY', d, .75), M.attr('col'), (.03, .022, .016, 1)), Roughness=.6, Subsurface_Weight=.12, Subsurface_Scale=.008, Normal=M.bump(M.noise(p, 300, 3, .6), .0012, .5)); me.materials.append(M.m); o = link(bpy.data.objects.new('hand', me)); [setattr(q, 'use_smooth', True) for q in me.polygons]
    if sleeve: a = np.array(at, float); u = -unit(np.array(forward, float)); cyl(a + u * .115, a + u * (.115 + arm), .040, clay(cuff[1], (1, 1, 1.05), .95, .5, 14), .062, 28); cyl(a + u * .108, a + u * .135, .043, clay(cuff[1] * .7, rough=.95), .043, 28)
    return o
def torch(at, to, e=90., size=38, col=(1, .84, .62), soft=.35): return light('SPOT', at, to, e, col, .02, spot_size=math.radians(size), spot_blend=soft)
def moon(direction=(-.4, .5, -.8), e=.05, col=(.55, .68, 1.)): l = bpy.data.lights.new('m', 'SUN'); l.energy = e; l.color = col; l.angle = .02; o = link(bpy.data.objects.new('m', l)); o.rotation_euler = mathutils.Vector(direction).to_track_quat('-Z', 'Y').to_euler(); return o
def eye(loc, to, lens=24, roll=0): return sc_.camera(loc, to, lens, 22., None, roll)   # 24 mm on a wide frame: what a person sees
def fog(c, size, d=.03): return sc_link_fog(c, size, d)
def sc_link_fog(c, size, d, sc=1.6, seed=0.):
    """a cloud: thick in the middle, torn by noise, nothing at the rim"""
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.scale = size; m = bpy.data.materials.new('fog'); m.use_nodes = True; nt = m.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF']); n = lambda k, **p: [x := nt.nodes.new('ShaderNode' + k), [setattr(x, a, b) for a, b in p.items()]][0]; L = nt.links.new
    v = n('VolumePrincipled'); v.inputs['Anisotropy'].default_value = .4; tc = n('TexCoord'); ln = n('VectorMath', operation='LENGTH'); L(tc.outputs['Object'], ln.inputs[0]); f = n('MapRange', interpolation_type='SMOOTHSTEP'); f.inputs['From Min'].default_value = .5; f.inputs['From Max'].default_value = .08; L(ln.outputs['Value'], f.inputs['Value']); g = n('NewGeometry'); a = n('VectorMath', operation='ADD'); a.inputs[1].default_value = (seed, seed * 2, 0); L(g.outputs['Position'], a.inputs[0]); q = n('TexNoise'); q.inputs['Scale'].default_value = sc; q.inputs['Detail'].default_value = 5; q.inputs['Distortion'].default_value = .8; L(a.outputs[0], q.inputs['Vector']); r = n('MapRange'); r.inputs['From Min'].default_value = .40; r.inputs['From Max'].default_value = .66; L(q.outputs[0], r.inputs['Value']); x = n('Math', operation='MULTIPLY'); L(f.outputs[0], x.inputs[0]); L(r.outputs[0], x.inputs[1]); y = n('Math', operation='MULTIPLY'); y.inputs[1].default_value = d; L(x.outputs[0], y.inputs[0]); L(y.outputs[0], v.inputs['Density']); L(v.outputs[0], nt.nodes['Material Output'].inputs['Volume']); o.data.materials.append(m); o['fog'] = 1; bpy.context.scene.cycles.volume_step_rate = 2.; return o
def _emit(kind):
    m = bpy.data.materials.new(kind); m.use_nodes = True; nt = m.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF']); e = nt.nodes.new('ShaderNodeEmission'); g = nt.nodes.new('ShaderNodeNewGeometry'); out = nt.nodes['Material Output']
    if kind == 'nor': a = nt.nodes.new('ShaderNodeVectorMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = (.5,) * 3; a.inputs[2].default_value = (.5,) * 3; nt.links.new(g.outputs['Normal'], a.inputs[0]); nt.links.new(a.outputs[0], e.inputs[0])
    else: c = nt.nodes.new('ShaderNodeCameraData'); a = nt.nodes.new('ShaderNodeMath'); a.operation = 'LOGARITHM'; b = nt.nodes.new('ShaderNodeMath'); b.operation = 'MULTIPLY_ADD'; b.inputs[1].default_value = .1; b.inputs[2].default_value = .4; nt.links.new(c.outputs['View Distance'], a.inputs[0]); a.inputs[1].default_value = 2.718; nt.links.new(a.outputs[0], b.inputs[0]); nt.links.new(b.outputs[0], e.inputs[0])
    nt.links.new(e.outputs[0], out.inputs['Surface']); return m
def draw(name, light_=1., lines=1., warm=.8, keep=False, dim=.10):
    """render and draw. light_: exposure of the drawing; lines: how strong the chalk lines; dim: how much of the dark still shows as faint lines"""
    s = bpy.context.scene; t = time.time(); r = s.render; r.image_settings.file_format = 'PNG'; p = OUT + '_' + name; s.view_settings.exposure = math.log2(max(1e-3, light_)); r.filepath = p + '_c.png'; bpy.ops.render.render(write_still=True); vl = s.view_layers[0]; bg = s.world.node_tree.nodes['Background'].inputs[0].default_value; s.world.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1); sp = s.cycles.samples; s.cycles.samples = 6; s.cycles.use_denoising = False; vt, lk = s.view_settings.view_transform, s.view_settings.look; s.view_settings.look = 'None'; s.view_settings.view_transform = 'Raw'; s.view_settings.exposure = 0; r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '32'
    for o in s.objects: o.hide_render = bool(o.get('fog'))
    for k in ('nor', 'dep'): vl.material_override = _emit(k); r.filepath = f'{p}_{k}.exr'; bpy.ops.render.render(write_still=True)
    vl.material_override = None; r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = '8'; s.cycles.samples = sp; s.cycles.use_denoising = True; s.view_settings.view_transform, s.view_settings.look = vt, lk; s.world.node_tree.nodes['Background'].inputs[0].default_value = bg
    chalk(name, lines, warm, dim)
    if not keep: [os.remove(p + e) for e in ('_nor.exr', '_dep.exr', '_c.png')]
    print('drawn', name, round(time.time() - t, 1), flush=True)
def _exr(f):
    im = bpy.data.images.load(f, check_existing=False); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)[::-1, :, :3].copy()
def chalk(name, lines=1., warm=.8, dim=.16):
    p = OUT + '_' + name; C = np.asarray(Image.open(p + '_c.png').convert('RGB'), np.float32) / 255; N = _exr(p + '_nor.exr'); D = _exr(p + '_dep.exr')[..., 0]; H, W = D.shape; r = np.random.default_rng(3); Z = np.exp((D - .4) / .1)
    def ndiff(a, w): e = np.zeros((H, W)); e[:, 1:-1] += np.abs(a[:, 2:] - a[:, :-2]).sum(-1); e[1:-1] += np.abs(a[2:] - a[:-2]).sum(-1); return np.clip(e / w, 0, 1)
    def zcurve(z, w): q = 1 / np.maximum(z, .05); e = np.zeros((H, W)); e[:, 1:-1] += np.abs(q[:, 2:] + q[:, :-2] - 2 * q[:, 1:-1]); e[1:-1] += np.abs(q[2:] + q[:-2] - 2 * q[1:-1]); return np.clip(e / np.maximum(q, .02) / w, 0, 1)   # 1/z is straight on any flat wall, so only true edges are left
    N = gaussian_filter(N, (.8, .8, 0)); wob = np.stack([gaussian_filter(r.normal(size=(H, W)), 16) for _ in range(2)]); wob = wob / np.abs(wob).max() * 2.4; yy, xx = np.mgrid[0:H, 0:W]; at = lambda a, dx, dy: a[np.clip((yy + dy).round().astype(int), 0, H - 1), np.clip((xx + dx).round().astype(int), 0, W - 1)]
    e = np.maximum(ndiff(N, .8), zcurve(Z, .035)); e = gaussian_filter(e, .55); E = np.clip(at(e, wob[0], wob[1]) ** 1.2 * 1.25 + .5 * at(e, wob[1] * 1.6 + 1.2, wob[0] * 1.3 - .8), 0, 1)
    L = C @ np.array([.3, .59, .11]); g = np.clip(L, 0, 1) ** .8; paper = gaussian_filter(r.normal(size=(H, W)), .8); paper /= paper.std(); a = np.deg2rad(38); n0 = r.normal(size=(int(H * 1.6), int(W * 1.6))); hatch = gaussian_filter(n0, (.75, 7)); from scipy.ndimage import rotate; hatch = rotate(hatch, 32, reshape=False, order=1); oy, ox = (hatch.shape[0] - H) // 2, (hatch.shape[1] - W) // 2; hatch = hatch[oy:oy + H, ox:ox + W]; hatch /= hatch.std(); grain = .5 * paper + .8 * hatch
    stroke = 1 / (1 + np.exp(-(g * 8. - 2.1 - grain * 1.0) * 1.4)); smudge = gaussian_filter(g, 2.2); tone = np.clip(smudge * .52 + stroke * g ** .5 * .62, 0, 1); lit = gaussian_filter(g, 12); far = np.clip(1.15 - .012 * Z, .35, 1.); lv = np.clip(E * (dim + np.clip(lit * 1.7, 0, .95)) * lines * far * (.62 + .38 * (paper > -.5)), 0, 1); T = 1 - (1 - tone) * (1 - lv * .9)
    ch = np.clip(C / np.maximum(.04, L[..., None]), .5, 1.75); col = 1 + (ch - 1) * warm * .6; base = np.array([.062, .061, .066]); I = base * (1 + .07 * paper[..., None]) + T[..., None] * col * np.array([.96, .94, .90]); v = 1 - .16 * (((xx / W - .5) * 1.9) ** 4 + ((yy / H - .5) * 1.9) ** 4); Image.fromarray((np.clip(I * v[..., None], 0, 1) * 255).astype(np.uint8)).save(OUT + name + '.png')
