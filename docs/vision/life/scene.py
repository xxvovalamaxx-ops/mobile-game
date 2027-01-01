import sys, math, time; sys.path.insert(0, '/tmp/claude-0/s/480884139152/scratchpad/flesh')
import warnings; warnings.filterwarnings('ignore')
import bpy, mathutils, numpy as np
from grow import *
TEX = '/tmp/claude-0/s/480884139152/scratchpad/art/assets/textures/'
def Z(V): return np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)
def link(o): bpy.context.collection.objects.link(o); return o
def mesh(name, V, F, mat=None, at=None, smooth=True):
    me = bpy.data.meshes.new(name); F = np.asarray(F); n, k = F.shape; me.vertices.add(len(V)); me.vertices.foreach_set('co', Z(V).ravel()); me.loops.add(n * k); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(n) * k); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.full(n, smooth))
    for nm, v in (at or {}).items():
        if v.ndim == 1: a = me.attributes.new(nm, 'FLOAT', 'POINT'); a.data.foreach_set('value', v.astype(np.float32))
        else: a = me.attributes.new(nm, 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', v.astype(np.float32).ravel())
    o = link(bpy.data.objects.new(name, me)); 
    if mat: me.materials.append(mat)
    return o
class Mat:
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.b = s.t.nodes['Principled BSDF']; s.L = s.t.links
    def n(s, kind, props=None, **inp):
        x = s.t.nodes.new('ShaderNode' + kind)
        for k, v in (props or {}).items(): setattr(x, k, v)
        for k, v in inp.items(): s.to(v, x.inputs[int(k[1:]) if k[0] == 'i' and k[1:].isdigit() else k.replace('_', ' ')])
        return x
    def to(s, v, inp):
        if isinstance(v, bpy.types.NodeSocket): s.L.new(v, inp)
        elif isinstance(v, bpy.types.Node): s.L.new(v.outputs[0], inp)
        else: inp.default_value = v
    def attr(s, name, vec=True): a = s.n('Attribute', dict(attribute_name=name)); return a.outputs['Vector'] if vec else a.outputs['Fac']
    def math(s, op, a, b=0.): return s.n('Math', dict(operation=op), i0=a, i1=b).outputs[0]
    def ramp(s, f, a, b, x=0., y=1.): return s.n('MapRange', dict(interpolation_type='SMOOTHSTEP'), Value=f, From_Min=a, From_Max=b, To_Min=x, To_Max=y).outputs[0]
    def mix(s, f, a, b, mode='MIX'): x = s.n('Mix', dict(data_type='RGBA', blend_type=mode)); s.to(f, x.inputs[0]); s.to(a, x.inputs[6]); s.to(b, x.inputs[7]); return x.outputs[2]
    def noise(s, v, sc, det=4., rough=.55, dist=0.): return s.n('TexNoise', Vector=v, Scale=sc, Detail=det, Roughness=rough, Distortion=dist).outputs[0]
    def scale(s, v, k): return s.n('VectorMath', dict(operation='MULTIPLY'), i0=v, i1=k).outputs[0]
    def bump(s, h_, d, st=1., nor=None): x = s.n('Bump', Height=h_, Distance=d, Strength=st); (s.L.new(nor, x.inputs['Normal']) if nor is not None else None); return x.outputs[0]
    def set(s, **k):
        for a, v in k.items(): s.to(v, s.b.inputs[a.replace('_', ' ')])

def skin(sp_):
    q = lambda k, d: sp_.get(k, d); M = Mat('skin'); r = M.attr('rest'); base = M.attr('col'); wound = M.attr('wound', False); dirt = M.attr('dirt', False); blood = M.attr('blood', False); inside = M.attr('inside', False); sd = q('seed', 1) * 7.3; r = M.n('VectorMath', dict(operation='ADD'), i0=r, i1=(sd, sd * .3, 0)).outputs[0]
    pale = q('tone', (.50, .43, .335, 1)); g = M.n('RGBToBW', Color=base).outputs[0]; c = M.mix(q('waxy', .72), base, M.mix(1., pale, M.n('CombineColor', i0=M.math('MULTIPLY', g, 2.3), i1=M.math('MULTIPLY', g, 2.3), i2=M.math('MULTIPLY', g, 2.3)).outputs[0], 'MULTIPLY'))
    big = M.noise(r, 5.5, 5, .62, .6); mid = M.noise(r, 23, 5, .6, 1.2); fine_ = M.noise(r, 90, 4, .6)
    c = M.mix(M.math('MULTIPLY', M.ramp(big, .48, .68), min(1, .35 + q('bruise', .75))), c, (.13, .055, .075, 1)); c = M.mix(M.math('MULTIPLY', M.ramp(mid, .52, .72), .55), c, (.32, .17, .10, 1)); c = M.mix(M.math('MULTIPLY', M.ramp(fine_, .55, .75), .4), c, (.20, .105, .07, 1)); c = M.mix(M.math('MULTIPLY', M.ramp(M.noise(r, 9, 3, .5, .5), .56, .7), .45), c, (.42, .40, .27, 1))
    c = M.mix(M.math('MULTIPLY', M.attr('socket', False), .8), c, (.07, .022, .026, 1))
    # veins: the edges between cells, pulled out of true
    wv = M.n('VectorMath', dict(operation='ADD'), i0=r, i1=M.scale(M.n('TexNoise', Vector=r, Scale=14., Detail=3.).outputs[1], (.05, .05, .05))).outputs[0]
    vn = []
    for sc, w in ((13., .035), (34., .05)): e = M.n('TexVoronoi', dict(feature='DISTANCE_TO_EDGE'), Vector=M.scale(wv, (1, .45, 1)), Scale=sc).outputs[0]; vn.append(M.ramp(e, w, 0.))
    vm = M.ramp(M.noise(r, 6, 2), .42, .6); v = M.math('MULTIPLY', M.math('MAXIMUM', vn[0], M.math('MULTIPLY', vn[1], .5)), M.math('MULTIPLY', vm, q('veins', 1.))); c = M.mix(M.math('MULTIPLY', v, .55), c, (.075, .05, .085, 1))
    # dirt settles in the creases and on what touches the floor
    dn = M.ramp(M.noise(r, 40, 5, .7), .35, .62); c = M.mix(M.math('MULTIPLY', M.math('MULTIPLY', dirt, dn), .9), c, (.028, .02, .014, 1)); pores = M.n('TexVoronoi', dict(feature='F1'), Vector=r, Scale=520.).outputs[0]; crea = M.noise(M.scale(r, (1, 3.2, 1)), 170, 3, .6, .8)
    wn = M.ramp(M.math('ADD', wound, M.math('MULTIPLY', M.math('SUBTRACT', M.noise(r, 60, 5, .65), .5), .9)), .42, .6); wc = M.mix(M.ramp(M.noise(r, 130, 4, .6), .4, .62), (.045, .006, .006, 1), (.15, .026, .018, 1)); c = M.mix(wn, c, wc); rim = M.math('MULTIPLY', M.ramp(M.math('ADD', wound, M.math('MULTIPLY', M.math('SUBTRACT', M.noise(r, 60, 5, .65), .5), .9)), .22, .45), .6); 
    bn = M.ramp(M.math('ADD', blood, M.math('SUBTRACT', M.noise(M.scale(r, (1, .3, 1)), 55, 5, .7), .5)), .42, .55); c = M.mix(M.math('MULTIPLY', bn, .92), c, (.045, .004, .003, 1)); c = M.mix(inside, c, (.06, .008, .008, 1))
    wet = M.math('MAXIMUM', M.math('MAXIMUM', wn, M.math('MULTIPLY', bn, .8)), M.math('MULTIPLY', M.ramp(M.noise(r, 12, 4, .6), .45, .62), q('wet', .6)))
    h1 = M.math('ADD', M.math('MULTIPLY', pores, .5), M.math('MULTIPLY', crea, .9)); bk = q('bumpk', 1.); nor = M.bump(h1, .0011 * bk, .75); nor = M.bump(v, .0022 * bk, .8, nor); nor = M.bump(M.math('ADD', M.noise(r, 60, 5, .65), M.math('MULTIPLY', wn, -.6)), .004 * bk, .55, nor)
    M.set(Base_Color=c, Roughness=M.math('SUBTRACT', M.ramp(fine_, .3, .7, .52, .72), M.math('MULTIPLY', wet, .34)), Normal=nor, Subsurface_Weight=.16, Subsurface_Radius=(1., .32, .16), Subsurface_Scale=.012, Coat_Weight=M.math('MULTIPLY', wet, .55), Coat_Roughness=.16, Specular_IOR_Level=.45); return M.m

def simple(name, col, rough=.5, **k): M = Mat(name); M.set(Base_Color=(*col, 1), Roughness=rough, **k); return M.m
def tooth_mat(): M = Mat('teeth'); r = M.n('TexCoord').outputs['Object']; c = M.mix(M.ramp(M.noise(r, 160, 4), .35, .65), (.34, .25, .13, 1), (.10, .055, .025, 1)); M.set(Base_Color=c, Roughness=.28, Subsurface_Weight=.1, Subsurface_Scale=.003); return M.m
def cloth_mat(col, seed):
    M = Mat('rag'); r = M.attr('rest'); c = M.mix(M.ramp(M.noise(r, 6 + seed % 3, 6, .7), .35, .66), (*col, 1), (.022, .016, .011, 1)); c = M.mix(M.ramp(M.noise(r, 17, 5, .7, .8), .56, .66), c, (.04, .008, .006, 1)); w = M.n('TexWave', Vector=r, Scale=900.).outputs[1]; w2 = M.n('TexWave', dict(bands_direction='Y'), Vector=r, Scale=900.).outputs[1]; nor = M.bump(M.math('ADD', w, w2), .0006, .4); nor = M.bump(M.noise(r, 45, 5, .6), .006, .5, nor); M.set(Base_Color=c, Roughness=.86, Normal=nor, Sheen_Weight=.15); return M.m

def ball(c, r, fwd, mat, n=24):
    th, ph = np.meshgrid(np.linspace(0, np.pi, n), np.linspace(0, 2 * np.pi, 2 * n)); d = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], -1); k = 1 + .09 * np.exp(-(th / .42) ** 2) - .02 * np.exp(-(th / .2) ** 2); fr = frame(fwd, np.array([.1, 1, .1])); W = c + r * ((d * k[..., None]) @ np.stack([fr[:, 1], fr[:, 2], fr[:, 0]], 1).T); m_, n_ = W.shape[:2]; F = [(i * n_ + j, (i + 1) * n_ + j, (i + 1) * n_ + j + 1, i * n_ + j + 1) for i in range(m_ - 1) for j in range(n_ - 1)]; return mesh('eye', W.reshape(-1, 3), F, mat, dict(ang=th.ravel()))
def eye_mat(kind):
    M = Mat('eye'); a = M.attr('ang', False); r = M.n('TexCoord').outputs['Object']; sc = M.mix(M.ramp(M.noise(r, 260, 5, .7), .45, .62), (.42, .34, .22, 1), (.22, .035, .02, 1)); ir = M.mix(M.ramp(M.noise(r, 600, 3), .4, .6), (.30, .31, .27, 1), (.13, .14, .12, 1)) if kind == 'milk' else M.mix(M.ramp(M.noise(r, 600, 3), .4, .6), (.09, .06, .03, 1), (.03, .02, .01, 1)); c = M.mix(M.ramp(a, .5, .44), sc, ir); c = M.mix(M.ramp(a, .2, .16), c, (.16, .16, .14, 1) if kind == 'milk' else (.002, .002, .002, 1)); M.set(Base_Color=c, Roughness=.08, Coat_Weight=1., Coat_Roughness=.02); return M.m

def rounded(n=7): # a tooth: a tapered peg
    a = np.linspace(0, 2 * np.pi, 10, endpoint=False); V = []; prof = [(0, .8), (.25, 1.), (.6, .95), (.85, .7), (1., .28)]
    for y, r in prof: V += [(math.copysign(abs(math.cos(t)) ** .7, math.cos(t)) * r, y, math.copysign(abs(math.sin(t)) ** .7, math.sin(t)) * r * .62) for t in a]
    F = [(i * 10 + k, i * 10 + (k + 1) % 10, i * 10 + 10 + (k + 1) % 10, i * 10 + 10 + k) for i in range(4) for k in range(10)]; V.append((0, 1.03, 0)); F += [(40 + k, 40 + (k + 1) % 10, 50, 50) for k in range(10)]; return np.array(V), F
TV, TF = rounded()
def mouth(P, g, rng, long, mats):
    J = {}
    for nm, up in (('helper-upper-teeth', 1), ('helper-lower-teeth', -1)):
        A = P.V0[gv(nm)]; x0, x1 = A[:, 0].min(), A[:, 0].max(); zf, zb = A[:, 2].max(), A[:, 2].min(); y = A[:, 1].max() if up > 0 else A[:, 1].min(); yb = A[:, 1].min() if up > 0 else A[:, 1].max(); b = IX['head'] if up > 0 else IX['jaw']; V, F = [], []; n = 14
        for i in range(n):
            t = (i + .5) / n * math.pi; w = (x1 - x0) / 2; px, pz = -math.cos(t) * w * .9, zb + (zf - zb) * math.sin(t) ** .8 * .96; 
            if rng.random() < .16: continue
            wd = (.0044 if 4 <= i <= 9 else .0052) * (.8 + .35 * rng.random()); L = abs(y - yb) * (.62 + .5 * rng.random()) * long * (1.35 if i in (4, 9) else 1); q = TV * np.array([wd * 1.0, -up * L, wd]); q = q @ rot((0, 1, 0), 90 - math.degrees(t)).T @ rot((0, 0, 1), rng.normal() * 9).T @ rot((1, 0, 0), rng.normal() * 9).T; q += np.array([px, y - up * .001, pz]); F += [tuple(k + len(V) for k in f) for f in TF]; V += q.tolist()
        V = np.array(V); mesh('teeth', g.p[b] + (V - P.H[b]) @ (g.A[b] @ g.Sc[b]).T, F, mats['teeth'])
        # the gum they stand in
        t = np.linspace(.02, math.pi - .02, 40); C = np.stack([-np.cos(t) * (x1 - x0) / 2 * .9, np.full(40, y), zb + (zf - zb) * np.sin(t) ** .8 * .92], 1); ring = np.linspace(0, 2 * np.pi, 8, endpoint=False); G_ = np.concatenate([C[i] + .0062 * np.stack([np.sin(t[i]) * 0 + np.cos(ring) * -math.cos(t[i]), np.sin(ring) * 1.2, np.cos(ring) * math.sin(t[i])], 1) for i in range(40)]); GF = [(i * 8 + k, i * 8 + (k + 1) % 8, i * 8 + 8 + (k + 1) % 8, i * 8 + 8 + k) for i in range(39) for k in range(8)]; mesh('gum', g.p[b] + (G_ - P.H[b]) @ (g.A[b] @ g.Sc[b]).T, GF, mats['gum'])

def hair(P, g, spec, rng, n, length):
    """thin wet hair, hanging the way things hang"""
    HV = P.V0[gv('helper-hair')]; hd = P.W[:, IX['head']] > .8; tr = cKDTree(HV); d, _ = tr.query(P.V, distance_upper_bound=.035); ok = np.where(hd & (d < .03) & (P.V[:, 1] > P.H[IX['eye.L']][1] + .035))[0]
    if not len(ok): return
    pr = np.where(P.V[ok][:, 2] > P.V[ok][:, 2].max() - .07, .12, 1.); k = rng.choice(ok, n, p=pr / pr.sum()); b = IX['head']; T = lambda V: g.p[b] + (V - P.H[b]) @ (g.A[b] @ g.Sc[b]).T; Nr = normals(P.V, P.F)[k] @ g.A[b].T; X = T(P.V[k]); ctr = T((P.V[ok].mean(0) + np.array([0, -.035, 0]))[None])[0]; rad = np.linalg.norm(T(P.V[ok]) - ctr, axis=1).mean(); S = 18; pts = [X]; nc = max(1, n // 16); cen = P.V[rng.choice(ok, nc)]; clump = cKDTree(cen).query(P.V[k])[1]; cdir = rng.normal(size=(nc, 3)) * .4; mid = X.copy(); mid = T(cen)[clump]; L = length * (.35 + .9 * rng.random(n)); D = Nr * .8 + cdir[clump] * .5
    for i in range(S): D = D * .72 + np.array([0, -.55, 0]) + rng.normal(size=(n, 3)) * .05 + cdir[clump] * .05; D /= np.linalg.norm(D, axis=1, keepdims=True); X = X + D * (L / S)[:, None]; v = X - ctr; r = np.linalg.norm(v, axis=1); lo = r < rad * 1.03; X[lo] = ctr + v[lo] / r[lo, None] * rad * 1.03; pts.append(X)
    Q = np.stack(pts, 1); mean = np.zeros((nc, S + 1, 3)); cnt = np.bincount(clump, minlength=nc)[:, None, None]; np.add.at(mean, clump, Q); mean /= np.maximum(1, cnt); tt = np.linspace(0, 1, S + 1)[None, :, None] ** .7 * .86; Q = Q * (1 - tt) + mean[clump] * tt; cu = bpy.data.hair_curves.new('hair'); cu.add_curves([S + 1] * n); cu.position_data.foreach_set('vector', Z(Q.reshape(-1, 3)).ravel().astype(np.float32)); rr = np.tile(np.linspace(1, .25, S + 1), n) * .00016; a = cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT'); a.data.foreach_set('value', rr.astype(np.float32)); o = link(bpy.data.objects.new('hair', cu)); M = bpy.data.materials.new('hair'); M.use_nodes = True; nt = M.node_tree; hb = nt.nodes.new('ShaderNodeBsdfHairPrincipled'); hb.parametrization = 'COLOR'; hb.inputs['Color'].default_value = (*spec.get('haircol', (.12, .09, .065)), 1); hb.inputs['Roughness'].default_value = .22; nt.links.new(hb.outputs[0], nt.nodes['Material Output'].inputs[0]); cu.materials.append(M)

def rags(B, rng, spec):
    P = B['P']; rag(B, rng, spec, P, B['Vfine'], P.F, spec.get('rags', ['trousers']))
    for (g, sub), gr in zip(B['helpers'][1:], spec.get('grafts', [])):
        if gr['part'] == 'half' and ('shirt' in spec.get('rags', []) or 'gown' in spec.get('rags', [])): W = P.W[:, sub].sum(1); keep = W > .55; rag(B, rng, spec, P, g.skin(P.V, P.W, sub), P.F[keep[P.F].all(1)], ['shirt'])
def rag(B, rng, spec, P, V, F, kinds):
    N = normals(V, F); y = P.V[:, 1]; W = lambda *n: P.W[:, [IX[q] for q in n]].sum(1); J = lambda n: P.H[IX[n]][1]
    for kind in kinds:
        nz = noise(P.V + spec.get('seed', 1) * 1.7, 7) + .5 * noise(P.V + 4, 21); arms = W(*[ORD[i] for sd in 'LR' for i in subtree('upperarm01.' + sd)]) + W('head')
        if kind == 'trousers': kn = J('lowerleg01.L'); an = J('foot.L'); hem = kn - (kn - an) * spec.get('hem', .35); top = J('spine05') + .05; k = (y < top + .012 * nz) & (y > hem + .10 * nz) & (arms < .3); holes = (nz > .62) & (y < J('upperleg01.L') - .22); off = .009 + .012 * step(top, hem, y)
        elif kind == 'shirt': top = J('neck01') - .015; k = (y < top + .01 * nz) & (y > J('spine05') + .02 + .09 * nz) & (P.W[:, [i for sd in 'LR' for i in subtree('lowerarm01.' + sd)]].sum(1) < .2) & (W('head', 'neck02', 'neck03') < .3); k &= W('upperarm02.L', 'upperarm02.R') < .35 + .4 * nz; holes = (nz > spec.get('torn', .55)) & (P.V[:, 2] < P.H[IX['spine01']][2]) ; off = .008 + .010 * step(top, J('spine05'), y)
        elif kind == 'gown': top = J('neck01') - .03; hem = J('lowerleg01.L') - .05; k = (y < top + .01 * nz) & (y > hem + .14 * nz) & (arms < .55); holes = (nz > .72) & ((y < J('upperleg01.L') - .18) | (P.V[:, 2] < -.02)); off = .010 + .03 * step(top, hem, y)
        k &= ~holes; f = F[k[F].all(1)]; fold = noise(P.V * [1, .22, 1] + 2, 34); X = V + N * (off + .007 * fold + .003 * noise(P.V, 60))[:, None]; col = spec.get('cloth', (.10, .11, .13)); u = np.unique(f); mp = np.full(len(X), -1); mp[u] = np.arange(len(u)); o = mesh('rag', X[u], mp[f], cloth_mat(col, spec.get('seed', 1)), dict(rest=P.V[u])); m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = .0016; m.offset = 0

def flesh(spec, voxel=.0024):
    B = grow(spec, voxel); P, ps, rest, V, N = B['P'], B['ps'], B['rest'], B['V'], B['N']; rng = np.random.default_rng(spec.get('seed', 1) + 5); W = P.W[B['src']]; J = lambda n: P.H[IX[n]]
    low = 1 - step(.0, .16, V[:, 1]); hands = W[:, [i for sd in 'LR' for i in subtree('wrist.' + sd)]].sum(1); feet = W[:, [i for sd in 'LR' for i in subtree('foot.' + sd)]].sum(1); dirt = np.clip(low * .7 + hands * .75 + feet * .9 + .25 * step(.2, .7, noise(rest, 6)), 0, 1)
    lip = P.V0[gv('helper-upper-teeth')]; mc = np.array([0, lip[:, 1].min(), lip[:, 2].max()]); dm = np.linalg.norm(rest - mc, axis=1); inside = step(.034, .026, dm) * step(-.001, -.008, rest[:, 2] - mc[2]) * (np.linalg.norm((rest - mc) * [1, 1.3, .5], axis=1) < .03); blood = np.clip(step(.062, .024, np.linalg.norm((rest - mc) * [1, .8 , 1], axis=1) + .02 * np.maximum(0, rest[:, 1] - mc[1] - .01) / .02) * .72 * spec.get('gore', .8) + step(.22, .02, mc[1] - rest[:, 1]) * step(-.012, .004, mc[1] - rest[:, 1]) * np.exp(-(rest[:, 0] / .05) ** 2) * (N[:, 2] > -.2) * (rest[:, 2] > 0) * .5 * spec.get('gore', .8) + hands * .55 * spec.get('gore', .8), 0, 1)
    soc = np.max([np.exp(-(np.linalg.norm((rest - P.H[IX['eye.' + sd]]) * [1, 1.1, .5], axis=1) / .022) ** 2) for sd in 'LR'], 0); wound = np.clip(B['seam'] * .55 + step(.5, .85, noise(rest + spec.get('seed', 1) * 2.3, 6.5)) * spec.get('sores', .5) * (1 - .8 * (W[:, IX['head']] > .5)), 0, 1); at = dict(rest=rest, col=B['col'], wound=wound, dirt=dirt, blood=blood, inside=inside, socket=soc * step(.0, .02, rest[:, 2] - P.H[IX['eye.L']][2]))
    body = mesh('flesh', V, B['F'], skin(spec), at); mats = dict(teeth=tooth_mat(), gum=simple('gum', (.12, .015, .015), .25, Coat_Weight=.6)); em = eye_mat(spec.get('eyes', 'milk'))
    for g, sub in B['helpers']:
        if sub is not None and IX['head'] not in sub: continue
        b = IX['head']; T = lambda V_, b=b, g=g: g.p[b] + (V_ - P.H[b]) @ (g.A[b] @ g.Sc[b]).T
        for sd, nm in (('L', 'helper-l-eye'), ('R', 'helper-r-eye')) if spec.get('eyes', 1) else ():
            E = P.V0[gv(nm)]; c = (E.max(0) + E.min(0)) / 2; r = (E[:, 0].max() - E[:, 0].min()) / 2; ball(T(c[None])[0], r * 1.03 * np.cbrt(np.linalg.det(g.Sc[b])) , g.A[b] @ unit(np.array([.05 * SG[sd] + rng.normal() * .1, -.05 + rng.normal() * .08, 1.])), em)
        mouth(P, g, rng, spec.get('teeth', 1.), mats)
        if spec.get('hair', 0): hair(P, g, spec, rng, spec['hair'], spec.get('hairlen', .2))
    rags(B, rng, spec); B['body'] = body; return B

def pbr(name, folder, sc, tint=(1, 1, 1), rough=None, bump=1., dirt=True, disp=False):
    import os, glob
    M = Mat(name); d = TEX + folder + '/'; f = [x for x in os.listdir(d) if not x.endswith('.import')]; pick = lambda *k: next((d + x for x in f for q in k if q in x.lower()), None); uv = M.scale(M.n('TexCoord').outputs['Object'], (1 / sc,) * 3)
    def img(p, data=False): i = bpy.data.images.load(p, check_existing=True); i.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; x = M.n('TexImage', dict(image=i, projection='BOX', projection_blend=.2), Vector=uv); return x.outputs[0]
    c = img(pick('diff', 'albedo', 'col')); c = M.mix(1., c, (*tint, 1), 'MULTIPLY')
    if dirt: p = M.n('TexCoord').outputs['Object']; c = M.mix(M.math('MULTIPLY', M.ramp(M.noise(p, 1.6, 7, .68, .5), .42, .68), .8), c, (.018, .014, .010, 1)); c = M.mix(M.math('MULTIPLY', M.ramp(M.noise(M.scale(p, (3, 3, .35)), 2.2, 5, .6), .52, .7), .6), c, (.03, .022, .014, 1))
    arm = pick('arm', 'orm', 'hra'); r_ = pick('rough')
    if arm: M.set(Roughness=M.n('SeparateColor', i0=img(arm, True)).outputs[1])
    elif r_: M.set(Roughness=img(r_, True))
    nr = pick('nor')
    if nr: x = M.n('NormalMap', Color=img(nr, True), Strength=bump); M.L.new(x.outputs[0], M.b.inputs['Normal'])
    M.set(Base_Color=c); return M.m
def box(name, c, size, mat, bevel=.004):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.name = name; o.scale = size; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.data.materials.append(mat); m = o.modifiers.new('b', 'BEVEL'); m.width = bevel; m.segments = 2; return o
def light(kind, loc, to, e, col=(1, 1, 1), size=.3, **k):
    l = bpy.data.lights.new('l', kind); l.energy = e; l.color = col
    if kind == 'AREA': l.size = size
    else: l.shadow_soft_size = size
    for a, v in k.items(): setattr(l, a, v)
    o = link(bpy.data.objects.new('l', l)); o.location = loc; o.rotation_euler = (mathutils.Vector(to) - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o

def corridor(w=2.1, hgt=2.65, y0=-5, y1=6.5, seed=1, fog=.035):
    rng = np.random.default_rng(seed); wall = pbr('wall', 'worn_plaster_wall', 2.4, (.62, .66, .56)); low = pbr('low', 'green_metal_rust', 1.9, (.55, .62, .5), bump=.6) ; floor = pbr('floor', 'old_wood_floor', 2.2, (.55, .5, .45)); wood = pbr('wood', 'wood_peeling_paint_weathered', 1.4, (.62, .6, .55)); ceil = pbr('ceil', 'damaged_plaster', 2.6, (.6, .58, .52)); L = y1 - y0; my = (y0 + y1) / 2
    box('floor', (0, my, -.05), (w + .6, L, .1), floor); box('ceil', (0, my, hgt + .05), (w + .6, L, .1), ceil)
    for sx in (-1, 1):
        ds = [(-1.7, 0), (2.15, 1)] if sx < 0 else [(.35, 1), (4.2, 0)]; edges = [y0] + [v for d, _ in ds for v in (d - .46, d + .46)] + [y1]
        for i in range(0, len(edges), 2): a, b = edges[i], edges[i + 1]; box('wall', (sx * (w / 2 + .1), (a + b) / 2, hgt / 2), (.2, b - a, hgt), wall); box('skirt', (sx * (w / 2 - .008), (a + b) / 2, .07), (.022, b - a, .14), wood); box('rail', (sx * (w / 2 - .006), (a + b) / 2, 1.12), (.018, b - a, .05), wood)
        for d, op in ds:
            box('over', (sx * (w / 2 + .1), d, (hgt + 2.06) / 2), (.2, .92, hgt - 2.06), wall)
            for e in (-.46, .46): box('jamb', (sx * (w / 2 + .02), d + e, 1.03), (.09, .075, 2.06), wood)
            box('head', (sx * (w / 2 + .02), d, 2.09), (.09, 1.0, .075), wood)
            if op: o = box('leaf', (0, 0, 0), (.04, .86, 2.02), wood); o.location = (sx * (w / 2 + .32), d - .33, 1.01); o.rotation_euler = (0, 0, sx * 1.05)
            else:
                box('leaf', (sx * (w / 2 + .06), d, 1.01), (.04, .86, 2.02), wood)
                for zz, hh in ((.5, .62), (1.42, .86)): box('panel', (sx * (w / 2 + .036), d, zz), (.018, .56, hh), wood, .01)
    # pipes, a dead lamp, what fell off the walls
    pipe = pbr('pipe', 'rusty_metal_sheet', .9, (.6, .5, .45))
    for x, z, r in ((-.86, 2.45, .035), (-.76, 2.47, .022)): bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=L, location=(x, my, z), rotation=(math.pi / 2, 0, 0)); bpy.context.object.data.materials.append(pipe); bpy.ops.object.shade_smooth()
    for _ in range(260): sx = rng.choice([-1, 1]); x = sx * (w / 2 - abs(rng.normal()) * .22 - .02); s = abs(rng.normal()) * .022 + .006; o = box('chip', (x, rng.uniform(y0 + 1.5, y1), s * .3), (s * 2, s * 1.6, s * .6), wall if rng.random() < .7 else wood, .002); o.rotation_euler = (rng.normal() * .3, rng.normal() * .3, rng.random() * 6)
    box('endwall', (0, y1 + .1, hgt / 2), (w + .6, .2, hgt), wall); wm = Mat('win'); wm.set(Base_Color=(0, 0, 0, 1), Emission_Color=(.55, .72, 1., 1), Emission_Strength=5.); box('win', (.1, y1 - .01, 1.55), (.8, .02, 1.25), wm.m)
    for x in (-.31, .1, .51): box('bar', (x, y1 - .03, 1.55), (.045, .04, 1.3), wood)
    box('bar', (.1, y1 - .03, 1.75), (.85, .04, .04), wood)
    if fog:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, my, hgt / 2)); o = bpy.context.object; o.scale = (w + .55, L - .1, hgt - .02); m = bpy.data.materials.new('fog'); m.use_nodes = True; nt = m.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF']); v = nt.nodes.new('ShaderNodeVolumePrincipled'); v.inputs['Density'].default_value = fog; v.inputs['Anisotropy'].default_value = .45; nt.links.new(v.outputs[0], nt.nodes['Material Output'].inputs['Volume']); o.data.materials.append(m)

def camera(loc, to, lens=35, fstop=2.8, focus=None, roll=0):
    c = bpy.data.cameras.new('c'); c.lens = lens; o = link(bpy.data.objects.new('c', c)); o.location = loc; d = mathutils.Vector(to) - mathutils.Vector(loc); o.rotation_euler = (d.to_track_quat('-Z', 'Y') @ mathutils.Quaternion((0, 0, 1), math.radians(roll))).to_euler(); c.dof.use_dof = True; c.dof.focus_distance = focus or d.length; c.dof.aperture_fstop = fstop; bpy.context.scene.camera = o; return o
def start(w=800, h_=1000, spp=64):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.preferences.addon_enable(module='cycles'); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.max_bounces = 5; c.diffuse_bounces = 3; c.glossy_bounces = 2; c.volume_bounces = 0; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 3; sc.render.resolution_x = w; sc.render.resolution_y = h_; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.02, .025, .03, 1); sc.render.threads_mode = 'FIXED'; sc.render.threads = int(__import__('os').environ.get('TH', 4)); return sc
def shoot(path): bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)
