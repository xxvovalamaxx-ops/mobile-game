"""genes -> a body the game can walk: one mesh with bones, one set of maps. python kin.py seed index name [tris] [texture size]"""
from port import dress
import frill
from frill import *
import json, os, struct
t0 = time.time(); seed, idx, name = sys.argv[1], int(sys.argv[2]), sys.argv[3]; TRIS = int(sys.argv[4]) if len(sys.argv) > 4 else 46000; TX = int(sys.argv[5]) if len(sys.argv) > 5 else 2048
FL = os.path.dirname(os.path.abspath(__file__)); src = json.load(open(f'{FL}/{seed}' if seed.endswith('.json') else f'{FL}/pick_{seed}.json'))[idx]; sp_ = dress(src['spec']) if not src.get('dressed') else src['spec']; start(64, 64, 1); sc = bpy.context.scene
say = lambda *a: print(name, *a, round(time.time() - t0, 1), flush=True)
B = flesh(sp_, .0030); P, ps = B['P'], B['ps']; V, own, srcv = B['V'], B['own'].astype(int), B['src']; say('flesh', len(V)); rng = np.random.default_rng(sp_['seed'])
_sh = frill.shelf; frill.shelf = lambda r, w: _sh(r, w, 22, 7)
if sp_.get('growth', 0) > .05: grow_on(B, sp_['growth'], rng, sp_.get('scale', 1.))
# ---- bones: the person's, and those of everything that was grown on
FN = [f'finger{f}-{k}' for f in range(1, 6) for k in (1, 2, 3)]; keep = set(['root', 'spine05', 'spine04', 'spine03', 'spine02', 'spine01', 'neck01', 'neck02', 'head', 'jaw'] + [b + '.' + s for s in 'LR' for b in ['clavicle', 'shoulder01', 'upperarm01', 'lowerarm01', 'wrist'] + FN + ['upperleg01', 'lowerleg01', 'foot']]); main = [i for i, n in enumerate(ORD) if n in keep]
bones = []; cols = []  # (name, parent, position), and for each graft the map from old bones to new
def fold_map(ok, base):
    m = np.full(NB, -1); ks = {i: base + j for j, i in enumerate(ok)}
    for i in range(NB):
        k = i
        while k >= 0 and k not in ks: k = PAR[k]
        m[i] = ks[k] if k >= 0 else -1
    return m, ks
m0, k0 = fold_map(main, 0)
for i in main: p = PAR[i]; bones.append([ORD[i], int(m0[p]) if p >= 0 else -1, ps.p[i].tolist()])
maps = [m0]; grafts = []; tr = cKDTree(V[own == 0]); so = np.where(own == 0)[0]
for j, ((g, sub), gr) in enumerate(zip(B['helpers'][1:], sp_.get('grafts', []))):
    ok = [i for i in main if i in set(sub)]
    if gr['part'] == 'head': ok = [IX[n] for n in ('neck02', 'head', 'jaw')]
    base = len(bones); mj, kj = fold_map(ok, base); root = ok[0]; host = int(m0[np.argmax(P.W[srcv[so[tr.query(g.p[root])[1]]]])]); mj[mj < 0] = base
    for i in ok: p = PAR[i]; q = mj[p] if (p >= 0 and p in set(sub) and i != root) else host; bones.append([f'g{j}:{ORD[i]}', int(q), g.p[i].tolist()])
    maps.append(mj); grafts.append(dict(part=gr['part'], base=base, n=len(ok), host=host, side=gr.get('side', 'L')))
NBN = len(bones); PW = np.asarray(P.W, np.float32)
def weigh(vid, tag):
    o = np.zeros((len(vid), NBN), np.float32)
    for j, m in enumerate(maps):
        k = np.where(tag == j)[0]
        if len(k): np.add.at(o.T, m, np.zeros((NB, len(k)), np.float32)) if False else None; w = PW[vid[k]]; t = np.zeros((len(k), NBN), np.float32); np.add.at(t.T, m, w.T); o[k] = t
    return o
unZ = lambda X: np.stack([X[:, 0], X[:, 2], -X[:, 1]], 1)
def co(o): me = o.data; a = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', a); a = a.reshape(-1, 3); return unZ(a)
# ---- the body made light enough for a phone
body = B['body']; md = body.modifiers.new('d', 'DECIMATE'); md.ratio = min(1, TRIS / len(B['F'])); ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); n = len(ev.vertices); C = np.empty(n * 3); ev.vertices.foreach_get('co', C); C = unZ(C.reshape(-1, 3)); ev.calc_loop_triangles(); T = np.empty(len(ev.loop_triangles) * 3, int); ev.loop_triangles.foreach_get('vertices', T); T = T.reshape(-1, 3); hi = {}
for a in ('rest', 'col', 'wound', 'dirt', 'blood', 'inside', 'socket'): d = body.data.attributes[a]; k = 3 if d.data_type == 'FLOAT_VECTOR' else 1; x = np.empty(len(V) * k, np.float32); d.data.foreach_get('vector' if k == 3 else 'value', x); hi[a] = x.reshape(-1, 3) if k == 3 else x
tree = cKDTree(V); D, I = tree.query(C, 5); w = 1 / (D + 1e-4) ** 2; w /= w.sum(1, keepdims=True); lowat = {a: (x[I] * (w[..., None] if x.ndim > 1 else w)).sum(1) for a, x in hi.items()}; skinmat = body.data.materials[0]; bpy.data.objects.remove(body); say('light', len(T))
WL = sum(weigh(srcv[I[:, k]], own[I[:, k]]) * w[:, [k]] for k in range(5)); e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); Ad = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)); Ad.data[:] = 1; Ad = sp.diags(1 / np.maximum(1, np.asarray(Ad.sum(1)).ravel())) @ Ad; sm = (B['seam'][I] * w).sum(1)[:, None]
for it in range(14): WL += (Ad @ WL - WL) * (.12 + .7 * sm)
parts = [mesh('low', C, T, skinmat, lowat)]; weights = [WL]
# ---- what is worn, looked with, bitten with, and what grows on it
finetree = cKDTree(P.V); heads = [(ps, 0)] + [(g, j + 1) for j, (g, sub) in enumerate(B['helpers'][1:]) if IX['head'] in sub]; seq = lambda k: sorted([o for o in bpy.data.objects if o.type == 'MESH' and o.name.split('.')[0] == k], key=lambda o: o.name)
def rigid(o, b): W = np.zeros((len(o.data.vertices), NBN), np.float32); W[:, b] = 1; parts.append(o); weights.append(W)
for i, o in enumerate(seq('eye')): rigid(o, maps[heads[i // 2][1]][IX['head']])
for i, (a, b_) in enumerate(zip(seq('teeth'), seq('gum'))): hd = heads[i // 2][1]; k = maps[hd][IX['head'] if i % 2 == 0 else IX['jaw']]; rigid(a, k); rigid(b_, k)
for o in seq('rag'):
    o.modifiers.clear(); x = np.empty(len(o.data.vertices) * 3, np.float32); o.data.attributes['rest'].data.foreach_get('vector', x); vid = finetree.query(x.reshape(-1, 3))[1]; tg = own[tree.query(co(o))[1]]; tg = np.full(len(vid), np.bincount(tg).argmax()); r = max(.05, min(1, 9000 / (2 * len(o.data.polygons)))); Wr = weigh(vid, tg); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = r; X0 = co(o); ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); q = np.empty(len(ev.vertices) * 3); ev.vertices.foreach_get('co', q); q = unZ(q.reshape(-1, 3)); ev.calc_loop_triangles(); tt = np.empty(len(ev.loop_triangles) * 3, int); ev.loop_triangles.foreach_get('vertices', tt); j = cKDTree(X0).query(q)[1]; o2 = mesh('ragl', q, tt.reshape(-1, 3), o.data.materials[0], dict(rest=x.reshape(-1, 3)[j])); parts.append(o2); weights.append(Wr[j]); bpy.data.objects.remove(o)
for o in seq('growth'):
    o.modifiers.clear(); X = co(o); ns = 22 * 7 * 2; c0 = X.reshape(-1, ns, 3)[:, ::7].mean(1); j = tree.query(c0)[1]; Wg = weigh(srcv[j], own[j]); parts.append(o); weights.append(np.repeat(Wg, ns, 0))
# hair, as strips
HV, HU, HW, HT = [], [], [], []; nh = 0
for o in [o for o in bpy.data.objects if o.type == 'CURVES']:
    q = np.empty(len(o.data.points) * 3, np.float32); o.data.position_data.foreach_get('vector', q); q = unZ(q.reshape(-1, 3)).reshape(-1, 19, 3)[:420, ::2]; j = int(np.argmin([np.linalg.norm(q[:, 0].mean(0) - g.p[IX['head']]) for g, _ in heads])); b = maps[heads[j][1]][IX['head']]; S_ = q.shape[1]; d = np.gradient(q, axis=1); sd_ = np.cross(d, q - q[:, :1].mean(0) + 1e-4); sd_ /= np.linalg.norm(sd_, axis=2, keepdims=True) + 1e-9; tt = np.linspace(0, 1, S_)[None, :, None]; wd = .0021 * sp_.get('scale', 1.) * (1 - tt * .8); HV.append(np.stack([q - sd_ * wd, q + sd_ * wd], 2).reshape(-1, 3)); HU.append(np.stack(np.broadcast_arrays(np.array([0., 1.])[None, None, :], np.linspace(0, 1, S_)[None, :, None], np.arange(len(q))[:, None, None]), -1).reshape(-1, 3)); HW.append(np.full(len(q) * S_ * 2, b)); a = (np.arange(len(q))[:, None] * S_ + np.arange(S_ - 1)[None]).ravel() * 2 + nh; HT.append(np.stack([a, a + 2, a + 1, a + 1, a + 2, a + 3], 1).reshape(-1, 3)); nh += len(HV[-1])
# ---- one object, one sheet of maps
for o in bpy.data.objects: o.select_set(False)
off = np.cumsum([0] + [len(o.data.vertices) for o in parts]); WA = np.concatenate(weights)
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; assert len(o.data.vertices) == off[-1]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.0012, area_weight=.2); bpy.ops.object.mode_set(mode='OBJECT'); say('joined', len(o.data.vertices), 'bones', NBN)
im = {}
def bake(kind, size, spp, **k):
    i = bpy.data.images.new(kind, size, size); i.colorspace_settings.name = 'sRGB' if kind == 'color' else 'Non-Color'
    for m in o.data.materials:
        nd = m.node_tree.nodes.get('BAKE') or m.node_tree.nodes.new('ShaderNodeTexImage'); nd.name = 'BAKE'; nd.image = i; m.node_tree.nodes.active = nd
    sc.cycles.samples = spp; sc.world.light_settings.distance = .35; sc.cycles.use_denoising = False; bpy.ops.object.bake(margin=6, **k); a = np.empty(size * size * 4, np.float32); i.pixels.foreach_get(a); a = a.reshape(size, size, 4)[::-1, :, :3]; say(kind); return a
def save(a, f, q=92): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{FL}/kin/{name}_{f}.jpg', quality=q)
o.select_set(True); save(bake('color', TX, 3, type='DIFFUSE', pass_filter={'COLOR'}), 'color'); save(bake('normal', TX, 2, type='NORMAL'), 'normal', 95); ro = bake('rough', TX // 2, 2, type='ROUGHNESS')[..., 0]; ao = bake('ao', TX // 4, 5, type='AO')[..., 0]; ao = np.asarray(Image.fromarray((np.clip(ao, 0, 1) * 255).astype(np.uint8)).resize(ro.shape[::-1], Image.BICUBIC), np.float32) / 255; save(np.stack([ao, ro, ro * 0], -1), 'surface')
# ---- written out: corners split where the maps are cut
me = o.data; me.calc_loop_triangles(); nt = len(me.loop_triangles); L_ = np.empty(nt * 3, int); me.loop_triangles.foreach_get('loops', L_); lv = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', lv); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); mi = np.empty(nt, int); me.loop_triangles.foreach_get('material_index', mi); key = np.concatenate([lv[:, None].astype(np.float64), np.round(uv, 5)], 1); u, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); vi = u[:, 0].astype(int); nr = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('normal', nr); pos = co(o)[vi]; nr = unZ(nr.reshape(-1, 3))[vi]; tri = inv[L_].reshape(-1, 3)[:, ::-1]
i4 = np.argsort(-WA, 1)[:, :4]; w4 = np.take_along_axis(WA, i4, 1); w4 /= w4.sum(1, keepdims=True)
blob = bytearray(); H = {}
def put(k, a, dt): a = np.ascontiguousarray(a, dt); H[k] = [len(blob), int(a.size)]; blob.extend(a.tobytes())
put('pos', pos, '<f4'); put('nor', nr, '<f4'); put('uv', np.stack([uv[first][:, 0], 1 - uv[first][:, 1]], 1), '<f4'); put('bone', i4[vi], '<i4'); put('wt', w4[vi], '<f4'); put('tri', tri, '<i4')
if HV: put('hpos', np.concatenate(HV), '<f4'); put('huv', np.concatenate(HU), '<f4'); put('hbone', np.concatenate(HW), '<i4'); put('htri', np.concatenate(HT), '<i4')
faces = [dict(head=int(maps[t][IX['head']]), jaw=int(maps[t][IX['jaw']]), graft=t - 1, fwd=(g.A[IX['head']] @ np.array([0, 0, 1.])).tolist(), up=(g.A[IX['head']] @ np.array([0, 1., 0])).tolist()) for g, t in heads]
lo, hi_ = np.quantile(V, .002, 0), np.quantile(V, .998, 0)
json.dump(dict(name=name, bones=bones, grafts=grafts, faces=faces, stance=sp_['stance'], scale=sp_.get('scale', 1.), haircol=sp_['haircol'], height=float(hi_[1]), lo=lo.tolist(), hi=hi_.tolist(), growth=sp_.get('growth', 0), wet=sp_.get('wet', .5), data=H, about={k: v for k, v in src.items() if k not in ('spec', 'genes')}), open(f'{FL}/kin/{name}.json', 'w')); open(f'{FL}/kin/{name}.bin', 'wb').write(bytes(blob)); say('done', len(vi), 'verts', nt, 'tris', len(blob) // 1024, 'KB')
