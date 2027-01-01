"""people, animals and clothes for the storyboard. Bodies are the CC0 MakeHuman body, posed and dressed here."""
from kit import *
import body as bd, human as hu
from body import Person, Pose, IX, step, noise
from grow import skincol
def Zb(V): V = np.asarray(V, float); return np.stack([V[..., 0], -V[..., 2], V[..., 1]], -1)
def smooth(V, F, m, k, a=.6):
    import scipy.sparse as sp
    n = len(V); e = np.concatenate([F[:, [i, (i + 1) % 4]] for i in range(4)]); e = np.concatenate([e, e[:, ::-1]]); A = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)); A.data[:] = 1; A = sp.diags(1 / np.maximum(1, np.asarray(A.sum(1)).ravel())) @ A; V = V.copy()
    for _ in range(k): V += (A @ V - V) * (a * m)[:, None]
    return V
def put(name, V, F, mat, col=None):
    u = np.unique(F); mp = np.full(len(V), -1); mp[u] = np.arange(len(u)); me = bpy.data.meshes.new(name); me.from_pydata(V[u].tolist(), [], mp[F].tolist()); me.materials.append(mat); o = link(bpy.data.objects.new(name, me)); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    if col is not None: c = me.attributes.new('col', 'FLOAT_VECTOR', 'POINT'); c.data.foreach_set('vector', col[u].astype(np.float32).ravel())
    return o
def skin_mat(dirt=.6):
    M = Mat('pskin'); p = M.n('NewGeometry').outputs['Position']; d = M.ramp(M.noise(p, 22, 5, .7), .45, .7); M.set(Base_Color=M.mix(M.math('MULTIPLY', d, dirt), M.attr('col'), (.04, .03, .024, 1)), Roughness=.6, Normal=M.bump(M.noise(p, 160, 3, .6), .002, .5)); return M.m
def eye_mat(iris=(.12, .09, .06)): 
    M = Mat('eye'); a = M.attr('col'); M.set(Base_Color=a, Roughness=.12, Specular_IOR_Level=.7); return M.m
TOP = ['spine05', 'spine04', 'spine03', 'spine02', 'spine01', 'breast.L', 'breast.R', 'clavicle.L', 'clavicle.R', 'shoulder01.L', 'shoulder01.R', 'upperarm01.L', 'upperarm01.R', 'upperarm02.L', 'upperarm02.R']; SLEEVE = ['lowerarm01.L', 'lowerarm01.R', 'lowerarm02.L', 'lowerarm02.R']
LEGS = ['root', 'pelvis.L', 'pelvis.R', 'upperleg01.L', 'upperleg01.R', 'upperleg02.L', 'upperleg02.R']; SHIN = ['lowerleg01.L', 'lowerleg01.R', 'lowerleg02.L', 'lowerleg02.R']
class Body:
    def __init__(s, at=(0, 0, 0), yaw=0., who=None, pose=None, skin=.42, gaunt=.4, shut=0., mouth=0., extra=(), top=(.10, .10, .12), legs=(.07, .07, .08), loose=.012, sleeves=True, hair=.05, hairlen=0., scale=1., lose=(), warp=None, foot=True, dirt=.6, seed=1, pitch=0., roll=0., tears=0., eyes=True, iris=(.10, .07, .045), wear=0.):
        who = who or dict(sex=1., age=.4, weight=.3, muscle=.4, height=.5); TT = [('expression/units/caucasian/eye-left-closure', shut), ('expression/units/caucasian/eye-right-closure', shut), ('expression/units/caucasian/mouth-open', mouth)] + list(extra); P = s.P = Person(who, gaunt, 0, seed, TT); ps = s.ps = Pose(P); 
        for sd, k in (('L', -1), ('R', 1)): ps.loc['upperarm01.' + sd] = rot((0, 0, 1), k * 38)
        if pose: pose(ps)
        ps.solve(); V = ps.skin(P.V, P.W); w = lambda ns: P.W[:, [IX[n] for n in ns]].sum(1); use = np.ones(len(V), bool)
        for b in lose: use &= P.W[:, bd.subtree(b)].sum(1) < .5
        if warp: V = warp(V, P, ps)
        if wear: hd = P.W[:, bd.subtree('head')].sum(1) * step(-.02, .02, P.V[:, 2] - P.H[IX['head']][2] - .0); V = smooth(V, P.F, np.clip(hd, 0, 1), int(wear), .9)
        A = rot((0, 0, 1), yaw) @ rot((1, 0, 0), pitch) @ rot((0, 1, 0), roll); lo = V[P.F[use[P.F].all(1)]].reshape(-1, 3)[:, 1].min() if foot else 0.; s.f = f = lambda q: (Zb(np.asarray(q, float) - [0, lo, 0]) * scale) @ A.T + np.array(at, float); s.A = A; s.scale = scale; F = P.F[use[P.F].all(1)]; N = bd.normals(V, P.F); col = skincol(who, P.uv); col = np.clip(col * (skin / max(.05, col.mean())), 0, .9); s.V = V; s.N = N
        cloth = np.zeros(len(V), bool)
        hipy = P.H[IX['upperleg01.L']][1]
        def wearit(m, c, push, k, nm, flare=0.):
            if tears: m = m & (noise(P.V * [1, .6, 1] + seed * 7, 9) > -1 + tears * 1.15)
            f_ = F[m[F].all(1)]
            if not len(f_): return
            Q = smooth(V, P.F, smooth(m.astype(float)[:, None], P.F, np.ones(len(V)), 4)[:, 0], k, .95); N2 = smooth(bd.normals(Q, P.F), P.F, np.ones(len(V)), 12); fold = noise(P.V * [1.5, .5, 1.5] + 3 * seed, 13) + .7 * noise(P.V * [1, .45, 1] + seed, 30); low = step(hipy + .30, hipy - .05, P.V[:, 1]); Q = Q + N2 * (push * (1 + .55 * fold) * (1 + flare * low))[:, None]; put(nm, f(Q), f_, clay(max(c), tuple(x / max(c) for x in c), .95, .7, 9), None); inner = smooth(m.astype(float)[:, None], P.F, np.ones(len(V)), 8)[:, 0] > .985; cloth[inner] = True
        if legs: wearit(w(LEGS + SHIN) > .5, legs, loose * 1.5, 46, 'legs')
        if top: wearit((w(TOP + (SLEEVE if sleeves else [])) > .5) | ((w(LEGS + TOP) > .6) & (P.V[:, 1] > hipy - .06) & (np.abs(P.V[:, 0]) < .24)), top, loose * 2.3, 60, 'top', .5)
        F = F[~cloth[F].all(1)]; put('skin', f(V), F, skin_mat(dirt), col)
        i = IX['head']; H = lambda q: ps.p[i] + (np.asarray(q, float) - P.H[i]) @ ps.A[i].T; s.head = H
        if eyes and not shut and not any(b in lose for b in ('head', 'neck01', 'spine01')):
            for sd in 'LR':
                c0 = P.H[IX['eye.' + sd]]; n = 24; th, ph = np.meshgrid(np.linspace(0, np.pi, n), np.linspace(0, 2 * np.pi, n)); d = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], -1).reshape(-1, 3); r = np.degrees(np.arccos(np.clip(d[:, 2], -1, 1))); c = np.where((r < 11)[:, None], .004, np.where((r < 27)[:, None], np.array(iris), .62)); g = np.arange(n * n).reshape(n, n); q = np.stack([g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1]], -1).reshape(-1, 4); E = c0 + d * .0126 - [0, 0, .0008]; E = H(E) if not warp else warp(H(E), P, ps, True); put('eye', f(E), q, eye_mat(), np.clip(c, 0, 1))
        if hair: s.hair(hair, hairlen, use, seed, warp)
    def hair(s, c, ln, use, seed, warp):
        P = s.P; e = P.H[IX['eye.L']]; y, z, x = P.V[:, 1] - e[1], P.V[:, 2] - e[2], np.abs(P.V[:, 0]); hd = P.W[:, bd.subtree('head')].sum(1) > .5; line = .062 - .16 * step(.02, -.09, z) ; m = hd & (y > line + .006 * noise(P.V, 60)) & use; F = P.F[m[P.F].all(1)]; mat = clay(c, (1, .9, .8), .7, .3, 60)
        if not len(F): return
        V = s.V + s.N * (.006 + .004 * noise(P.V, 45))[:, None]; put('hair', s.f(V), F, mat)
        if ln: 
            r = np.random.default_rng(seed); idx = np.unique(F); idx = idx[((z[idx] < -.085) | (x[idx] > .064)) & (y[idx] > -.10)]; idx = idx[r.integers(0, len(idx), 420)]; up = s.ps.A[IX['head']]
            for i in idx[:420]:
                p = s.V[i] + s.N[i] * .006; d = s.N[i] * .6 + np.array([0, -.4, 0]); q = [p]; L = ln * r.uniform(.6, 1.1)
                for _ in range(6): d = unit(d + np.array([0, -.55, 0]) + r.normal(size=3) * .10); p = p + d * L / 6; q.append(p)
                tube(s.f(np.array(q)), np.linspace(.0022, .0008, 7) * s.scale, mat, 4)
    def j(s, n, tail=False): i = IX[n]; p = s.ps.p[i] if not tail else s.ps.p[i] + s.ps.A[i] @ (s.P.T[i] - s.P.H[i]); return s.f(p)
def bend(ps, bone, ax, deg): ps.loc[bone] = rot(ax, deg) @ ps.loc.get(bone, np.eye(3))
def spine(ps, fwd=0., side=0., twist=0.):
    for b in ('spine05', 'spine04', 'spine03', 'spine02', 'spine01'): ps.loc[b] = rot((1, 0, 0), fwd / 5) @ rot((0, 0, 1), side / 5) @ rot((0, 1, 0), twist / 5)
def neck(ps, fwd=0., side=0., twist=0.):
    for b in ('neck01', 'neck02', 'neck03', 'head'): ps.loc[b] = rot((1, 0, 0), fwd / 4) @ rot((0, 0, 1), side / 4) @ rot((0, 1, 0), twist / 4)
def arm(ps, sd, fwd=0., out=0., elbow=0., twist=0.):
    k = 1 if sd == 'L' else -1; ps.loc['upperarm01.' + sd] = rot((1, 0, 0), -fwd) @ rot((0, 0, 1), k * out) @ rot((0, 0, 1), -38 * k); ps.loc['lowerarm01.' + sd] = rot((0, 1, 0), twist * k) @ rot((1, 0, 0), -elbow)
def leg(ps, sd, fwd=0., out=0., knee=0., foot=0.): k = 1 if sd == 'L' else -1; ps.loc['upperleg01.' + sd] = rot((1, 0, 0), -fwd) @ rot((0, 0, 1), k * out); ps.loc['lowerleg01.' + sd] = rot((1, 0, 0), knee); ps.loc['foot.' + sd] = rot((1, 0, 0), foot)
def fingers(ps, sd, c=(20, 25, 18)): 
    P = ps.P; H = lambda n: P.H[IX[n]]; f = unit(H('finger3-1.' + sd) - H('wrist.' + sd)); ac = unit(H('finger2-1.' + sd) - H('finger5-1.' + sd)); n = unit(np.cross(ac, f)) * (1 if sd == 'L' else -1)
    for k in range(2, 6):
        for q in (1, 2, 3): b = f'finger{k}-{q}.{sd}'; d = unit(P.T[IX[b]] - P.H[IX[b]]); ps.loc[b] = rot(np.cross(d, -n), c[q - 1] * (1 + .08 * (k - 3)))
def blob(chains, mat, voxel=.014, sm=6, name='blob'):
    """soft bodies out of chains of balls: [[(x, y, z, r), ...], ...]"""
    V, F = [], []; n = 10; th, ph = np.meshgrid(np.linspace(0, np.pi, n), np.linspace(0, 2 * np.pi, n + 1)[:-1]); d = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], -1).reshape(-1, 3); g = np.arange(n * n).reshape(n, n); q = np.stack([g, np.roll(g, -1, 0)], -1); T = np.concatenate([np.stack([q[:, :-1, 0], q[:, 1:, 0], q[:, 1:, 1], q[:, :-1, 1]], -1).reshape(-1, 4)]); k = 0
    for ch in chains:
        ch = np.array(ch, float)
        for a, b in zip(ch[:-1], ch[1:]):
            m = max(2, int(np.linalg.norm(b[:3] - a[:3]) / (.35 * min(a[3], b[3])) + 1))
            for t in np.linspace(0, 1, m): c = a + (b - a) * t; V.append(c[:3] + d * c[3]); F.append(T + k); k += len(d)
    me = bpy.data.meshes.new(name); me.from_pydata(np.concatenate(V).tolist(), [], np.concatenate(F).tolist()); me.materials.append(mat); o = link(bpy.data.objects.new(name, me)); m = o.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = voxel; m.use_smooth_shade = True; m = o.modifiers.new('s', 'SMOOTH'); m.factor = .6; m.iterations = sm; return o
def surface(o): 
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh(); n = len(me.vertices); V = np.empty(n * 3); N = np.empty(n * 3); me.vertices.foreach_get('co', V); me.vertices.foreach_get('normal', N); ev.to_mesh_clear(); M = np.array(o.matrix_world); return V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], N.reshape(-1, 3) @ M[:3, :3].T
def fur(o, n, mat, ln=.03, down=.6, keep=None, w=.0016, lay=None):
    V, N = surface(o); 
    if keep is not None: m = keep(V); V, N = V[m], N[m]
    i = rng.integers(0, len(V), n); p, nn = V[i], N[i]; d = nn * .55 + np.array([0, 0, -down]) * 1. + (np.array(lay) if lay is not None else 0) + rng.normal(size=(n, 3)) * .25; d /= np.linalg.norm(d, axis=1, keepdims=True); L = ln * rng.uniform(.5, 1.3, (n, 1)); s = np.cross(d, rng.normal(size=(n, 3))); s /= np.linalg.norm(s, axis=1, keepdims=True); Q = np.stack([p - s * w, p + s * w, p + d * L], 1).reshape(-1, 3); me = bpy.data.meshes.new('fur'); me.from_pydata(Q.tolist(), [], np.arange(3 * n).reshape(-1, 3).tolist()); me.materials.append(mat); return link(bpy.data.objects.new('fur', me))
def lathe(rings, mat, fold=.02, open_=0., seed=0, n=120, wr=9):
    """cloth hanging round something: rings [(x, y, z, rx, ry)] from top to bottom; open_: degrees left open in front (-Y)"""
    R = np.array(rings, float); m = 50; t = np.linspace(0, len(R) - 1, m); R = np.stack([np.interp(t, np.arange(len(R)), R[:, k]) for k in range(5)], 1); a = np.radians(np.linspace(-90 + open_ / 2, 270 - open_ / 2, n)); V = []; ph = np.random.default_rng(seed).uniform(0, 6, 4)
    for i, (x, y, z, rx, ry) in enumerate(R): u = i / (m - 1); f = fold * u * (np.sin(a * wr + ph[0] + u * 1.2) + .6 * np.sin(a * wr * 1.7 + ph[1]) + .4 * np.sin(a * 3 + ph[2] + u * 3)); V.append(np.stack([x + (rx + f) * np.cos(a), y + (ry + f) * np.sin(a), z + .012 * u * np.sin(a * 5 + ph[3])], 1))
    V = np.concatenate(V); g = np.arange(m * n).reshape(m, n); F = np.stack([g[:-1, :-1].ravel(), g[1:, :-1].ravel(), g[1:, 1:].ravel(), g[:-1, 1:].ravel()], 1); return put('cloth', V, F, mat)
def stage(w=(.24, (1, .97, .9)), f=.15, back=1.9, light_=(0, 0, 1.1), e=200, size=60, cool=40):
    box((0, back, 3), (16, .1, 7), clay(w[0], w[1], scale=1.1)); box((0, 0, -.05), (16, 14, .1), clay(f, scale=2)); scatter(110, (-2.6, -2.4, 2.6, 1.6), .028, clay(.3))
def look(c, dist, h=1.35, lens=28, side=.4, e=200, size=58, cool=40, torch_side=.8): eye((c[0] + side, c[1] - dist, h), c, lens); torch((c[0] + torch_side, c[1] - dist * .96, h + .55), c, e * dist ** 1.6 / 4, size); cool and light('AREA', (c[0] - 2.4, c[1] + 1.3, c[2] + 1.5), c, cool, (.55, .7, 1), 1.)
