"""two people who held hands: python hands.py out w h spp [fuse 0..1] [cam]"""
from scene import *
import os
SK = SKINS
def tone(ag, race, sx, uv):
    sh = dict(caucasian='light', african='dark', asian='light')[race]; im = np.asarray(Image.open(f"{SK}{ag}_{race}_{sx}/textures/{ag}_{sh}skinned_{sx}_diffuse.png").convert('RGB'), np.float32) / 255; h_, w_ = im.shape[:2]; x = np.clip(uv[:, 0], 0, 1) * (w_ - 1); y = (1 - np.clip(uv[:, 1], 0, 1)) * (h_ - 1); x0, y0 = x.astype(int), y.astype(int); x1, y1 = np.minimum(x0 + 1, w_ - 1), np.minimum(y0 + 1, h_ - 1); fx, fy = (x - x0)[:, None], (y - y0)[:, None]; return ((im[y0, x0] * (1 - fx) + im[y0, x1] * fx) * (1 - fy) + (im[y1, x0] * (1 - fx) + im[y1, x1] * fx) * fy) ** 2.2
def one(who, ag, race, sd, curl, fw, back, at, gaunt, thumb=1.):
    P = Person(who, gaunt, 0, 1); ps = Pose(P); hand(ps, sd, 1., 1., 0, .5); H = lambda n: P.H[IX[n]]
    f = unit(H('finger3-1.' + sd) - H('wrist.' + sd)); ac = unit(H('finger2-1.' + sd) - H('finger5-1.' + sd)); n = unit(np.cross(ac, f)) * SG[sd]
    for k in range(2, 6):
        for j in (1, 2, 3): b = f'finger{k}-{j}.{sd}'; d = unit(P.T[IX[b]] - P.H[IX[b]]); ax = np.cross(d, -n); ps.loc[b] = rot(ax, curl[j - 1] * (1 + .06 * (k - 3)))
    for j in (1, 2, 3): b = f'finger1-{j}.{sd}'; d = unit(P.T[IX[b]] - P.H[IX[b]]); ps.loc[b] = rot(np.cross(d, -n), thumb * [30, 8, 4][j - 1]) @ rot(np.cross(d, -ac), thumb * [-4, 44, 50][j - 1])
    ps.solve(); V = ps.skin(P.V, P.W); sub = subtree('lowerarm01.' + sd); keep = P.W[:, sub].sum(1) > .5; F = cut(P.F, keep); M = frame(fw, back) @ frame(f, n).T; palm = H('wrist.' + sd) + f * .062; X = np.array(at) + (V - palm) @ M.T
    X2, F = cap(X, F); u = np.unique(F); mp = np.full(len(X2), -1); mp[u] = np.arange(len(u)); col = np.concatenate([tone(ag, race, 'female' if who['sex'] < .5 else 'male', P.uv), np.zeros((len(X2) - len(X), 3)) + .2]); rs = np.concatenate([P.V, np.zeros((len(X2) - len(X), 3))]); jp = {b: np.array(at) + (ps.p[IX[b]] - palm) @ M.T for b in [ORD[i] for i in subtree('wrist.' + sd)]}
    N = normals(X2, F); return dict(V=X2[u], F=mp[F], col=col[u], rest=rs[u], N=N[u], J=jp, M=M)
def fuse(hs, voxel, d):
    A = np.concatenate([h['V'] + h['N'] * d for h in hs]); A0 = np.concatenate([h['V'] for h in hs]); n0 = 0; F = []
    for h in hs: F.append(h['F'] + n0); n0 += len(h['V'])
    F = np.concatenate(F); tag = np.concatenate([np.full(len(h['V']), i) for i, h in enumerate(hs)]); me = bpy.data.meshes.new('raw'); me.from_pydata(A.tolist(), [], [f if f[2] != f[3] else f[:3] for f in F.tolist()]); o = link(bpy.data.objects.new('raw', me)); m = o.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = voxel; ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me2 = ev.to_mesh(); nv = len(me2.vertices); V = np.empty(nv * 3); me2.vertices.foreach_get('co', V); V = V.reshape(-1, 3); me2.calc_loop_triangles(); T = np.empty(len(me2.loop_triangles) * 3, int); me2.loop_triangles.foreach_get('vertices', T); T = T.reshape(-1, 3); ev.to_mesh_clear(); bpy.data.objects.remove(o)
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); Adj = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (nv, nv)); Adj.data[:] = 1; Adj = sp.diags(1 / np.maximum(1, np.asarray(Adj.sum(1)).ravel())) @ Adj
    for _ in range(3): V += (Adj @ V - V) * .5
    N = normals(V, T); 
    for _ in range(6): N = Adj @ N
    N /= np.linalg.norm(N, axis=1, keepdims=True); V = V - N * d; D = np.stack([cKDTree(h['V']).query(V)[0] for h in hs], 1); seam = 1 - step(.0, .011, D.max(1)); 
    for _ in range(40): V += (Adj @ V - V) * (seam * .6)[:, None]
    tr = cKDTree(A0); dd, I = tr.query(V, 5); w = 1 / (dd + 1e-4) ** 2; w /= w.sum(1, keepdims=True); col = np.concatenate([h['col'] for h in hs]); rest = np.concatenate([h['rest'] + i * 3 for i, h in enumerate(hs)]); c = (col[I] * w[..., None]).sum(1); own = (tag[I] * w).sum(1)
    k = own.copy()
    for _ in range(260): k += (Adj @ k - k) * .9
    return V, T, c, k, seam, Adj
if __name__ == '__main__':
    out, w, h_, spp = sys.argv[1], *(int(x) for x in sys.argv[2:5]); d = float(sys.argv[5]) if len(sys.argv) > 5 else .0025; t = time.time(); sc = start(w, h_, spp)
    a = one(dict(sex=0., age=.95, weight=.25, muscle=.25, height=.4), 'old', 'caucasian', 'L', (12, 26, 20), (1, -.10, -.55), (.05, 1, .12), (0, .0135, 0), .35)
    b = one(dict(sex=1., age=.1, weight=.35, muscle=.55, height=.5), 'young', 'african', 'L', (40, 70, 50), (-1, -.06, -.62), (-.03, -1, -.10), (.004, -.0135, .002), .1, 1.25)
    V, T, c, k, seam, Adj = fuse([a, b], .0011, d); kk = step(.12, .88, k + .22 * noise(V, 70) * (1 - np.abs(2 * k - 1)))[:, None]; ca = np.array([.56, .36, .27]); cb = np.array([.115, .052, .030]); g = c / np.maximum(.02, c.mean(1, keepdims=True) * 0 + np.where(k[:, None] < .5, a['col'].mean(0), b['col'].mean(0))); g = np.clip(g, .45, 1.7)
    for _ in range(4): g += (Adj @ g - g) * .5
    col = (ca * (1 - kk) + cb * kk) * g; rest = V.copy(); z = np.zeros(len(V)); low = step(.0, -.02, V[:, 1]); spc = dict(waxy=0., bruise=.05, veins=.35, wet=.12, seed=3, bumpk=.45); print('fused', len(V), round(time.time() - t, 1))
    N = normals(V, T); tend = noise(rest * [1, 1, 1], 45); V = V + N * (seam * (.0007 * tend))[:, None]; mesh('flesh', V, T, skin(spc), dict(rest=rest, col=col, wound=seam * .06, dirt=z + .06, blood=z, inside=z, socket=z))
    # the ring that would not come off
    J = a['J']; p0, p1 = J['finger4-1.L'], J['finger4-2.L']; dr = unit(p1 - p0); q = p0 + (p1 - p0) * .52; R = frame(dr, np.array([0, 1., 0])); sec = np.linspace(0, 2 * np.pi, 96, endpoint=False); near = V[np.abs((V - q) @ dr) < .0012]; r = np.quantile(np.linalg.norm((near - q)[np.linalg.norm(near - q, axis=1) < .014] - np.outer((near - q)[np.linalg.norm(near - q, axis=1) < .014] @ dr, dr), axis=1), .5) if len(near) else .0085; print('finger', r); mn = np.linspace(0, 2 * np.pi, 16, endpoint=False); RV = np.array([q + R[:, 1] * math.cos(s) * (r * .985 + .0011 * math.cos(m)) + R[:, 2] * math.sin(s) * (r * .985 + .0011 * math.cos(m)) + dr * .0016 * math.sin(m) for s in sec for m in mn]); RF = [(i * 16 + j, ((i + 1) % 96) * 16 + j, ((i + 1) % 96) * 16 + (j + 1) % 16, i * 16 + (j + 1) % 16) for i in range(96) for j in range(16)]; gold = simple('gold', (.70, .43, .15), .24, Metallic=1.); mesh('ring', RV, RF, gold)
    # what they lie on
    gx, gz = np.meshgrid(np.linspace(-.6, .6, 700), np.linspace(-.6, .6, 700)); G = np.stack([gx.ravel(), np.zeros(gx.size), gz.ravel()], 1); hv = V[V[:, 1] < .01]; tr = cKDTree(hv[:, [0, 2]]); dd, ii = tr.query(G[:, [0, 2]], 1); under = np.full(len(G), .02); lowy = {}; base = V[:, 1].min(); sag = np.exp(-(dd / .03) ** 2); G[:, 1] = base + .004 + .020 * (1 - sag) * .6 + .010 * noise(G + 3, 9) * (1 - .8 * sag) + .005 * noise(G + 1, 24) * (1 - .8 * sag); gi = np.arange(700 * 700).reshape(700, 700); GF = np.stack([gi[:-1, :-1].ravel(), gi[1:, :-1].ravel(), gi[1:, 1:].ravel(), gi[:-1, 1:].ravel()], 1)
    M = Mat('wool'); co = M.n('TexCoord').outputs['Object']; w1 = M.n('TexWave', Vector=co, Scale=420., Distortion=1.2, Detail=2.).outputs[1]; w2 = M.n('TexWave', dict(bands_direction='Y'), Vector=co, Scale=420., Distortion=1.2, Detail=2.).outputs[1]; fz = M.noise(co, 900, 3, .7); cc = M.mix(M.ramp(M.noise(co, 14, 5, .6), .35, .7), (.060, .066, .075, 1), (.030, .032, .036, 1)); M.set(Base_Color=cc, Roughness=.95, Normal=M.bump(M.math('ADD', M.math('ADD', w1, w2), M.math('MULTIPLY', fz, .8)), .0011, .8), Sheen_Weight=.35, Sheen_Roughness=.4); mesh('bed', G, GF, M.m)
    light('AREA', (-.55, .55, .62), (0, 0, 0), 7.5, (1, .78, .55), .28); light('AREA', (.75, .25, .35), (0, 0, 0), 2.2, (.55, .70, 1.), .5); light('AREA', (.1, -.6, .30), (0, 0, .02), .5, (.8, .85, 1.), .4); bpy.context.scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.004, .005, .006, 1)
    cams = dict(high=((.03, -.27, .37), (.005, .006, .008), 66, 9.), wide=((.02, -.36, .30), (0, .005, .004), 60, 9.), near=((-.05, -.20, .145), (.004, .004, .012), 75, 8.), top=((0, -.10, .46), (0, .01, 0), 62, 11.)); cl, ct, le, fs = cams[os.environ.get('CAM', 'wide')]; camera(cl, ct, le, fs); shoot(out); print('done', round(time.time() - t, 1))
