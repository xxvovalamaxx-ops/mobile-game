"""spec -> flesh: a person, what changed, how it stands; one skin over all of it"""
import sys, math, time; sys.path.insert(0, '/tmp/claude-0/s/480884139152/scratchpad/flesh')
import numpy as np, scipy.sparse as sp, bpy
from scipy.spatial import cKDTree
from body import *
GR = {n: i for i, n in enumerate(BASE['groups'])}
def gv(*n): return np.unique(BASE['F'][np.isin(BASE['FG'], [GR[q] for q in n])])
SKINS = '/tmp/claude-0/s/480884139152/scratchpad/mh/package/public/data/skins/'
def skincol(who, uv):
    ag = 'old' if who.get('age', .5) > .55 else 'middleage' if who.get('age', .5) > .2 else 'young'; sx = 'male' if who.get('sex', 1) > .5 else 'female'; im = np.asarray(Image.open(f"{SKINS}{ag}_caucasian_{sx}/textures/{ag}_lightskinned_{sx}_diffuse.png").convert('RGB'), np.float32) / 255; h_, w_ = im.shape[:2]; x = np.clip(uv[:, 0], 0, 1) * (w_ - 1); y = (1 - np.clip(uv[:, 1], 0, 1)) * (h_ - 1); x0, y0 = x.astype(int), y.astype(int); x1, y1 = np.minimum(x0 + 1, w_ - 1), np.minimum(y0 + 1, h_ - 1); fx, fy = (x - x0)[:, None], (y - y0)[:, None]; return ((im[y0, x0] * (1 - fx) + im[y0, x1] * fx) * (1 - fy) + (im[y1, x0] * (1 - fx) + im[y1, x1] * fx) * fy) ** 2.2

def cut(F, keep):
    """faces wholly inside keep, with every open rim closed by a fan"""
    f = F[keep[F].all(1)]; return f
def cap(V, F):
    E = np.stack([F, np.roll(F, -1, 1)], 2).reshape(-1, 2); S = set(map(tuple, E.tolist())); open_ = [(a, b) for a, b in S if (b, a) not in S]; nx = {b: a for a, b in open_}; V = list(V); T = []
    while nx:
        k = next(iter(nx)); loop = [k]; c = nx.pop(k)
        while c != k and c in nx: loop.append(c); c = nx.pop(c)
        if len(loop) > 2: m = np.mean([V[i] for i in loop], 0); V.append(m); q = len(V) - 1; T += [(loop[i], loop[(i + 1) % len(loop)], q, q) for i in range(len(loop))]
    return np.array(V), np.concatenate([F, np.array(T, int).reshape(-1, 4)])

def grow(s, voxel=.0024, log=print):
    t0 = time.time(); q = lambda k, d=1.: s.get(k, d); who = s['who']; ey = q('lids', .9); es = q('eyes', 1.); big = max(0, es - 1) * 2; shut = 1. if es == 0 else 0.; ey = 0 if shut else ey; ear = q('ears', .45); nose = q('nose', .3); TT = [('expression/units/caucasian/eye-left-closure', shut), ('expression/units/caucasian/eye-right-closure', shut), ('eyes/l-eye-scale-incr', big), ('eyes/r-eye-scale-incr', big), ('ears/l-ear-scale-incr', max(0, ear - .5) * 2.4), ('ears/r-ear-scale-incr', max(0, ear - .5) * 2.4), ('ears/l-ear-scale-decr', max(0, .4 - ear) * 2.4), ('ears/r-ear-scale-decr', max(0, .4 - ear) * 2.4), ('nose/nose-scale-depth-decr', max(0, .28 - nose) * 3.4), ('nose/nose-scale-vert-incr', max(0, nose - .4) * 1.8)]; P = Person(who, q('gaunt', .8), q('bloat', 0), q('seed', 1), [('expression/units/caucasian/eye-left-opened-up', ey), ('expression/units/caucasian/eye-right-opened-up', ey), ('cheek/l-cheek-volume-decr', q('gaunt', .8)), ('cheek/r-cheek-volume-decr', q('gaunt', .8)), ('cheek/l-cheek-bones-incr', q('gaunt', .8) * .8), ('cheek/r-cheek-bones-incr', q('gaunt', .8) * .8)] + TT + list(s.get('extra_targets', ()))); rng = np.random.default_rng(q('seed', 1)); ps = Pose(P); H = lambda n: P.H[IX[n]]
    def limbs(ps, arm, fore, hs, fl, curl, gir=1.):
        for sd in 'LR':
            k = s.get('lop', {}).get(sd, 1.); u = H('lowerarm01.' + sd) - H('upperarm01.' + sd); ps.size(['upperarm01.' + sd, 'upperarm02.' + sd], arm * k, gir, u); u = H('wrist.' + sd) - H('lowerarm01.' + sd); ps.size(['lowerarm01.' + sd, 'lowerarm02.' + sd], fore * k, gir * .97, u); hand(ps, sd, hs * (k ** .5), fl, curl)
    limbs(ps, q('arm'), q('fore'), q('hand'), q('finger'), q('curl', 24))
    for sd in 'LR':
        u = H('lowerleg01.' + sd) - H('upperleg01.' + sd); ps.size(['upperleg01.' + sd, 'upperleg02.' + sd], q('leg'), 1, u); u = H('foot.' + sd) - H('lowerleg01.' + sd); ps.size(['lowerleg01.' + sd, 'lowerleg02.' + sd], q('shin'), 1, u)
    SP = ['spine05', 'spine04', 'spine03', 'spine02', 'spine01']; ps.size(SP, q('torso'), 1, (0, 1, 0)); NK = ['neck01', 'neck02', 'neck03']; ps.size(NK, q('neck'), .92 if q('neck') > 1.2 else 1, (0, 1, .15)); hd = [ORD[i] for i in subtree('head')]; ps.size(hd, q('head'), q('head')); X = (1, 0, 0)
    ps.loc['jaw'] = rot(X, q('jaw', 8)) ; ps.size(['jaw'], q('jawlen'), 1.02)
    # standing: the pelvis hangs over the feet, the back carries the rest, hands go where the stance puts them
    st = q('stance', 'stand'); legL = q('leg') * np.linalg.norm(H('lowerleg01.L') - H('upperleg01.L')) + q('shin') * np.linalg.norm(H('foot.L') - H('lowerleg01.L')); ank = H('foot.L')[1] - P.V0[gv('body')][:, 1].min(); pit, curlb, hp, nk = {'stand': (q('pitch', 14), q('hunch', 40), .95, -q('look', 45)), 'quad': (q('pitch', 72), q('hunch', 18), q('squat', .62), -q('look', 88)), 'crab': (-105, -40, .5, q('look', -10)), 'crawl': (84, -22, .16, -62)}[st]
    root = np.array([0, legL * hp + ank + .09, 0.]); tw = q('twist', 0); ps.fix['root'] = (root, rot((0, 1, 0), tw) @ rot((0, 0, 1), q('lean', 0)) @ rot(X, pit)); 
    for i, n in enumerate(SP[1:]): ps.loc[n] = rot(X, curlb / 4) @ rot((0, 1, 0), -tw * .2) @ rot((0, 0, 1), q('sway', 0) / 4)
    for n in NK: ps.loc[n] = rot(X, nk / 4.2)
    ps.loc['head'] = rot(X, nk / 4.2) @ rot((0, 0, 1), q('tilt', 12)) @ rot((0, 1, 0), q('turn', 0) - tw * .4); ps.solve(); RL = min(np.linalg.norm(ps.Sc[IX['upperarm01.' + sd]] @ (H('lowerarm01.' + sd) - H('upperarm01.' + sd))) + np.linalg.norm(ps.Sc[IX['lowerarm01.' + sd]] @ (H('wrist.' + sd) - H('lowerarm01.' + sd))) for sd in 'LR')
    if st in ('quad', 'crab', 'crawl'):
        for _ in range(60):
            sy = max(ps.p[IX['upperarm01.' + sd]][1] for sd in 'LR'); need = RL * (.86 if st != 'crawl' else .55)
            if sy - .05 <= need: break
            root = root - np.array([0, .012, 0]); pit += 1.1 if st == 'quad' and pit < 100 else 0
            if root[1] < .2: pit += 1
            root[1] = max(root[1], .17); ps.fix['root'] = (root, rot((0, 1, 0), tw) @ rot((0, 0, 1), q('lean', 0)) @ rot(X, pit)); ps.solve()
    # feet
    for k, sd in enumerate('LR'):
        sg = SG[sd]; hip = ps.p[IX['upperleg01.' + sd]]; stp = q('step', .16) * (1 if k == 0 else -1); w = {'stand': .06, 'quad': .16, 'crab': .2, 'crawl': .22}[st] * q('wide', 1.); fx = hip[0] + sg * w; fz = {'stand': root[2] + stp, 'quad': root[2] + .02 + stp, 'crab': root[2] + .42 + stp * .5, 'crawl': root[2] - legL * .62 + stp * 2}[st]; tg = np.array([fx, ank * 1.0, fz]); pole = np.array([sg * (.25 if st == 'stand' else .9), .3, 1.]) if st != 'crab' else np.array([sg * .3, 1, .4]); ft = rot((0, 1, 0), sg * (12 if st == 'stand' else 35))
        if st == 'crawl': ft = rot((0, 1, 0), sg * 30) @ rot(X, 50); tg[1] = ank * .8
        ps.reach('upperleg01.' + sd, 'lowerleg01.' + sd, 'foot.' + sd, tg, pole, ft)
    # hands
    def flat(sd, yaw=0, up=0):  # palm to the ground, fingers forward
        fw = unit(H('finger3-1.' + sd) - H('wrist.' + sd)); ac = unit(H('finger2-1.' + sd) - H('finger5-1.' + sd)); n = unit(np.cross(ac, fw)) * SG[sd]; return rot((0, 1, 0), yaw) @ rot(X, up) @ frame((0, 0, 1.), (0, 1., 0)) @ frame(fw, n * PALM).T
    def hang(sd, tg, up=0): return None
    for k, sd in enumerate('LR'):
        sg = SG[sd]; sh = ps.p[IX['upperarm01.' + sd]]; stp = q('step', .16) * (-1 if k == 0 else 1); reachL = np.linalg.norm(ps.Sc[IX['upperarm01.' + sd]] @ (H('lowerarm01.' + sd) - H('upperarm01.' + sd))) + np.linalg.norm(ps.Sc[IX['lowerarm01.' + sd]] @ (H('wrist.' + sd) - H('lowerarm01.' + sd))); hh = .05 * q('hand')
        grab = s.get('grab', {}).get(sd)
        if grab is not None: tg = sh + np.array(grab, float) * np.array([sg, 1, 1]) * reachL; ps.reach('upperarm01.' + sd, 'lowerarm01.' + sd, 'wrist.' + sd, tg, (sg * 1., -.6, -.2)); ps.loc['wrist.' + sd] = rot(X, -20); ps.solve(subtree('wrist.' + sd)); continue
        if st == 'stand' and sh[1] > reachL * 1.02 + hh: tg = sh + np.array([sg * .1, -reachL * .955, reachL * (.16 + .12 * stp / .16)]); ps.reach('upperarm01.' + sd, 'lowerarm01.' + sd, 'wrist.' + sd, tg, (sg * .5, 0, -1)); continue
        d = {'stand': (sg * .12, .3 + stp), 'quad': (sg * .14 * q('wide', 1.), .1 + stp), 'crab': (sg * .2, -.12 + stp * .5), 'crawl': (sg * .16, .3 + stp * 1.6)}[st]; tg = np.array([sh[0] + d[0], hh, sh[2] + d[1]]); ps.reach('upperarm01.' + sd, 'lowerarm01.' + sd, 'wrist.' + sd, tg, (sg * 1., .5, -.7) if st != 'crab' else (sg, .2, -1), flat(sd, sg * (18 if st != 'crab' else 150), 12))
    fi = fine(); body = fi['used']; V = ps.skin(P.V, P.W); parts = [(V, P.F, np.arange(len(V)), np.zeros(len(V)))]; Vr = P.V; helpers = [(ps, None)]; N = normals(V, P.F); log('posed', round(time.time() - t0, 1))
    # what grew where it should not: another arm, another head, half of somebody else
    for j, gph in enumerate(s.get('grafts', [])):
        part = gph['part']; sd = gph.get('side', 'L'); rootb = {'arm': 'upperarm01.' + sd, 'head': 'neck02', 'half': 'spine03', 'leg': 'upperleg01.' + sd}[part]; sub = subtree(rootb); W = P.W[:, sub].sum(1); g = Pose(P); k = gph.get('size', 1.)
        limbs(g, q('arm') * gph.get('long', 1), q('fore') * gph.get('long', 1), q('hand'), q('finger'), gph.get('curl', 30))
        for i in sub: g.Sc[i] = g.Sc[i] * k
        lo, hi = H('spine05')[1], H('neck01')[1]; a = math.radians(gph.get('around', 90)); y = lo + (hi - lo) * gph.get('up', .7); c = np.array([0, y, H('spine03')[2]]); dr = np.array([math.sin(a), 0, math.cos(a)]); tor = P.W[:, [IX[n] for n in ('spine05', 'spine04', 'spine03', 'spine02', 'spine01', 'breast.L', 'breast.R', 'clavicle.L', 'clavicle.R', 'root', 'pelvis.L', 'pelvis.R')]].sum(1) > .5; d = P.V - c; al = d @ dr; off = np.linalg.norm(d - np.outer(al, dr), axis=1); off[~tor | (al < 0)] = 9; i = int(np.argmin(off)); at, n = V[i], N[i]; up = np.array([0, 1., 0])
        if part == 'arm' or part == 'leg':
            g.fix[rootb] = (at - n * .035 * k, np.eye(3)); g.solve(sub); L = np.linalg.norm(g.Sc[IX[rootb]] @ (H('lowerarm01.' + sd) - H('upperarm01.' + sd))) + np.linalg.norm(g.Sc[IX['lowerarm01.' + sd]] @ (H('wrist.' + sd) - H('lowerarm01.' + sd))); tg = at + unit(n + np.array(gph.get('to', (0, -.6, .3)), float)) * L * gph.get('ext', .8); ground = tg[1] < .05 * q('hand'); tg[1] = max(tg[1], .05 * q('hand') * k); g.reach(rootb, 'lowerarm01.' + sd, 'wrist.' + sd, tg, gph.get('pole', n * .6 + np.array([0, .5, -.6])), flat(sd, SG[sd] * 20, 12) if ground else None)
        else:
            f = unit(np.array(gph.get('face', (0, 0, 1.)), float)); u = unit(n * gph.get('out', .8) + up * .5); fr = frame(u, f); A = fr @ frame((0, 1., 0), (0, 0, 1.)).T @ rot((0, 0, 1), gph.get('tilt', 0)); g.fix[rootb] = (at - n * gph.get('sink', .05) * k, A); g.loc['jaw'] = rot(X, gph.get('jaw', 14)); g.solve(sub)
            if part == 'half':
                for sd in 'LR': sg = SG[sd]; sh = g.p[IX['upperarm01.' + sd]]; tg = sh + np.array(gph.get('hands', {}).get(sd, (sg * .15, -.35, .25))); tg[1] = max(tg[1], .05); g.reach('upperarm01.' + sd, 'lowerarm01.' + sd, 'wrist.' + sd, tg, (sg, -.2, -.5))
        keep = W > .5; F = cut(P.F, keep); Vg = g.skin(P.V, P.W, sub); Vg, F = cap(Vg, F); idx = np.concatenate([np.arange(len(P.V)), np.full(len(Vg) - len(P.V), F[0, 0])]); parts.append((Vg, F, idx, np.full(len(Vg), j + 1.))); helpers.append((g, sub))
    # one skin over everything
    VV, FF, src, tag, n0 = [], [], [], [], 0
    for V_, F_, id_, t_ in parts: u = np.unique(F_); mp = np.full(len(V_), -1); mp[u] = np.arange(len(u)) + n0; VV.append(V_[u]); FF.append(mp[F_]); src.append(id_[u]); tag.append(t_[u]); n0 += len(u)
    A, F, src, tag = np.concatenate(VV), np.concatenate(FF), np.concatenate(src), np.concatenate(tag); me = bpy.data.meshes.new('raw'); fl = [f if f[2] != f[3] else f[:3] for f in F.tolist()]; me.from_pydata(A.tolist(), [], fl); o = bpy.data.objects.new('raw', me); bpy.context.collection.objects.link(o); m = o.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = voxel; ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me2 = ev.to_mesh(); nv = len(me2.vertices); Vn = np.empty(nv * 3); me2.vertices.foreach_get('co', Vn); Vn = Vn.reshape(-1, 3); me2.calc_loop_triangles(); T = np.empty(len(me2.loop_triangles) * 3, int); me2.loop_triangles.foreach_get('vertices', T); T = T.reshape(-1, 3); ev.to_mesh_clear(); bpy.data.objects.remove(o); log('one skin', nv, round(time.time() - t0, 1))
    tree = cKDTree(A); D, I = tree.query(Vn, 6); w = 1 / (D + 1e-4) ** 2; w /= w.sum(1, keepdims=True); rest = (P.V[src[I]] * w[..., None]).sum(1); col = (skincol(who, P.uv)[src[I]] * w[..., None]).sum(1); own = tag[I[:, 0]]
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); Adj = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (nv, nv)); Adj.data[:] = 1; Adj = sp.diags(1 / np.maximum(1, np.asarray(Adj.sum(1)).ravel())) @ Adj
    seam = np.zeros(nv); 
    if len(parts) > 1:
        near = [cKDTree(A[tag == j]).query(Vn, distance_upper_bound=.06)[0] for j in range(len(parts))]
        for j in range(1, len(parts)): dj, dh = near[j], np.min([near[k] for k in range(len(parts)) if k != j], 0); seam = np.maximum(seam, 1 - step(.0, .035, np.maximum(dj, dh)))
        for it in range(30): Vn += (Adj @ Vn - Vn) * (seam * .6)[:, None]
    for it in range(2): Vn += (Adj @ Vn - Vn) * .35
    Nn = normals(Vn, T); org = Vn * np.array([1, 1, 1.])
    # cords and tears around what grew; small flaws everywhere
    Vn += Nn * ((np.abs(noise(rest * [1, .35, 1] + 3, 60)) * -.0016 + .0008) * (1 + 2 * seam) + noise(rest + 9, 130) * .0004)[:, None]
    k = q('scale')
    if k != 1:
        Vn *= k; V = V * k; 
        for g, _ in helpers: g.p *= k; g.Sc *= k
    return dict(V=Vn, F=T, N=Nn, rest=rest, col=col, seam=seam, own=own, src=src[I[:, 0]], P=P, ps=ps, helpers=helpers, spec=s, Vfine=V, Nfine=N)
PALM = 1
