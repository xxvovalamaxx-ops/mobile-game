"""Builds one body from numbers: a person, then what changed in them. Everything grows out of human anatomy; nothing is added that a person does not have."""
import functools, math
import numpy as np, scipy.sparse as sp
from scipy.spatial import cKDTree
from PIL import Image
import human as h

R_ = h.rig(); ORD = R_['order']; IX = {n: i for i, n in enumerate(ORD)}; PAR = R_['parent']; NB = len(ORD); BASE = h.base(); BODY = BASE['F'][BASE['FG'] == 0]; BODYT = BASE['FT'][BASE['FG'] == 0]
def unit(v): return v / (np.linalg.norm(v) + 1e-12)
def rot(ax, deg):
    a = unit(np.array(ax, float)); t = math.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K
def frame(d, n): d = unit(d); n = unit(n - d * (n @ d)); return np.stack([d, n, np.cross(d, n)], 1)
def subtree(b): i = IX[b]; s = {i}; [s.add(k) for k in range(NB) if PAR[k] in s]; return sorted(s)

def split(F, nv):
    """one round of Catmull-Clark on quads, as a matrix"""
    nf = len(F); E = np.sort(np.stack([F, np.roll(F, -1, 1)], 2).reshape(-1, 2), 1); U, inv, cnt = np.unique(E, axis=0, return_inverse=True, return_counts=True); inv = inv.reshape(-1); ne = len(U); f = np.repeat(np.arange(nf), 4)
    FP = sp.csr_matrix((np.full(nf * 4, .25), (f, F.reshape(-1))), (nf, nv)); MID = sp.csr_matrix((np.full(ne * 2, .5), (np.repeat(np.arange(ne), 2), U.reshape(-1))), (ne, nv)); EF = sp.csr_matrix((np.ones(nf * 4), (inv, f)), (ne, nf))
    inn = cnt == 2; EP = sp.diags(np.where(inn, .5, 1.)) @ MID + sp.diags(np.where(inn, .25, 0.)) @ EF @ FP
    VF = sp.csr_matrix((np.ones(nf * 4), (F.reshape(-1), f)), (nv, nf)); VE = sp.csr_matrix((np.ones(ne * 2), (U.reshape(-1), np.repeat(np.arange(ne), 2))), (nv, ne)); n = np.maximum(1, np.asarray(VF.sum(1)).ravel()); ev = np.maximum(1, np.asarray(VE.sum(1)).ravel())
    used = np.asarray(VF.sum(1)).ravel() > 0; edge = np.zeros(nv, bool); edge[U[~inn].reshape(-1)] = True; VP = sp.diags(1 / n ** 2) @ VF @ FP + sp.diags(2 / n / ev) @ VE @ MID + sp.diags((n - 3) / n) @ sp.eye(nv)
    keep = sp.diags((~used | edge).astype(float)); VP = sp.diags((used & ~edge).astype(float)) @ VP + keep @ sp.eye(nv)
    e = inv.reshape(nf, 4) + nv; c = np.arange(nf) + nv + ne; F2 = np.stack([np.stack([F[:, k], e[:, k], c, e[:, k - 1]], 1) for k in range(4)], 1).reshape(-1, 4); return sp.vstack([VP, EP, FP]).tocsr(), F2

@functools.lru_cache(None)
def fine(level=2):
    nv = len(BASE['V']); F, FT, M, MT = BODY, BODYT, None, None; nt = len(BASE['UV'])
    for _ in range(level):
        m, F = split(F, nv if M is None else M.shape[0]); M = m if M is None else m @ M; m, FT = split(FT, nt if MT is None else MT.shape[0]); MT = m if MT is None else m @ MT
    uv = MT @ BASE['UV']; at = np.zeros((M.shape[0], 2)); at[F.reshape(-1)] = uv[FT.reshape(-1)]; W = M @ R_['W']; used = np.unique(F); return dict(M=M, F=F, uv=at, W=np.asarray(W), used=used)

def normals(V, F):
    a = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]) if F.shape[1] == 4 else np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V)
    for k in range(F.shape[1]): np.add.at(N, F[:, k], a)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)

rng0 = np.random.default_rng(7); _p = rng0.random((64, 64, 64)).astype(np.float32)
def noise(P, f):  # smooth value noise, -1..1
    q = P * f; i = np.floor(q).astype(int); t = q - i; t = t * t * (3 - 2 * t); o = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1): o = o + _p[(i[:, 0] + dx) & 63, (i[:, 1] + dy) & 63, (i[:, 2] + dz) & 63] * (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2])
    return o * 2 - 1
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

class Person:
    """the rest body, finely divided and wasted, plus its joints"""
    def __init__(s, who, gaunt=0., bloat=0., seed=1, extra=()):
        V0 = h.shape(who.get('sex', 1), who.get('age', .5), who.get('weight', .3), who.get('muscle', .4), who.get('height', .5), extra); s.H, s.T = h.joints(V0); s.V0 = V0 * h.S; s.H = s.H * h.S; s.T = s.T * h.S
        fi = fine(); V = fi['M'] @ s.V0; s.F = fi['F']; s.W = fi['W']; s.uv = fi['uv']; V = s.waste(V, gaunt, bloat, seed); s.V = V; s.seed = seed
    def bone(s, n): i = IX[n]; return s.H[i], s.T[i]
    def waste(s, V, g, bl, seed):
        W = s.W; J = lambda n: s.H[IX[n]]; X = V.copy()
        # limbs: the flesh goes between the joints, the joints stay
        for sd in 'LR':
            for a, b, bones, k in (('upperarm01.', 'lowerarm01.', ('upperarm01.', 'upperarm02.'), .52), ('lowerarm01.', 'wrist.', ('lowerarm01.', 'lowerarm02.'), .42), ('upperleg01.', 'lowerleg01.', ('upperleg01.', 'upperleg02.'), .55), ('lowerleg01.', 'foot.', ('lowerleg01.', 'lowerleg02.'), .45)):
                A, B = J(a + sd), J(b + sd); u = B - A; L = np.linalg.norm(u); u = u / L; w = W[:, [IX[q + sd] for q in bones]].sum(1); d = V - A; t = (d @ u) / L; per = d - np.outer(d @ u, u); m = w * np.clip(np.sin(np.pi * np.clip(t, .02, .98)), 0, 1) ** .6; X -= per * (m * k * g)[:, None]
        N = normals(X, s.F); tor = W[:, [IX[q] for q in ('spine05', 'spine04', 'spine03', 'spine02', 'spine01', 'breast.L', 'breast.R', 'clavicle.L', 'clavicle.R')]].sum(1); top, low = J('neck01')[1], J('spine05')[1]; y = (V[:, 1] - low) / (top - low); side = np.abs(V[:, 0]); ax = V[:, 0]; front = N[:, 2]
        # ribs run down and forward; the belly falls in under them
        rb = step(.36, .5, y) * (1 - step(.74, .9, y)) * tor * step(.012, .04, side) * (1 - .75 * step(.75, 1, np.abs(N[:, 1]))) * (.55 + .45 * step(.02, .07, V[:, 2] + .05)) ; wave = np.sin((V[:, 1] + .5 * V[:, 2] - .18 * side + .006 * noise(V, 11)) * 2 * np.pi / .031); X += N * (rb * g * (.0042 * np.maximum(wave, -.5) * (.75 + .5 * noise(V + 5, 8)) - .006))[:, None]
        belly = step(.0, .12, y) * (1 - step(.34, .5, y)) * tor; X += N * (belly * (np.maximum(front, 0) * (-.05 * g + .11 * bl) + (.05 * bl - .018 * g)))[:, None]
        # the spine stands out as a row of knuckles
        back = np.exp(-(V[:, 0] / .011) ** 2) * (N[:, 2] < 0) * tor; kn = np.maximum(0, np.sin(V[:, 1] * 2 * np.pi / .033)) ** .8; X += N * (back * g * (.004 + .013 * kn))[:, None]
        tr = np.exp(-((np.abs(V[:, 0]) - .035) / .018) ** 2) * (N[:, 2] < 0) * tor; X -= N * (tr * g * .008)[:, None]
        # lumps where something grows underneath
        lump = np.maximum(0, noise(V + seed * 3.1, 9) - .38) * 1.6 * tor; X += N * (lump * (.012 + .05 * bl))[:, None]
        # the face: cheeks and temples fall in
        hd = W[:, IX['head']]
        for sd in 'LR':
            e = J('eye.' + sd); d = V - e; r = np.linalg.norm(d * [1, 1, .55], axis=1); ring = step(.034, .02, r) * step(.0125, .0175, np.linalg.norm(d[:, :2] * [.9, 1.25], axis=1)) * (V[:, 2] > e[2]); X[:, 2] -= ring * .009 * (.35 + .65 * g)
            t = e + np.array([.032 * SG[sd], .02, -.02]); X[:, 0] -= SG[sd] * np.exp(-(np.linalg.norm(V - t, axis=1) / .024) ** 2) * .007 * g
        return X

class Pose:
    def __init__(s, P): s.P = P; s.A = np.repeat(np.eye(3)[None], NB, 0); s.p = P.H.copy(); s.Sc = np.repeat(np.eye(3)[None], NB, 0); s.loc = {}; s.fix = {}; s.glob = {}
    def size(s, names, l=1., g=1., u=None):
        for n in names: d = unit(s.P.T[IX[n]] - s.P.H[IX[n]]) if u is None else unit(u); s.Sc[IX[n]] = s.Sc[IX[n]] @ (g * np.eye(3) + (l - g) * np.outer(d, d))
    def solve(s, bones=None):
        for i in (range(NB) if bones is None else bones):
            n = ORD[i]; q = PAR[i]
            if n in s.fix: s.p[i], s.A[i] = s.fix[n]; continue
            Aq, pq = (s.A[q], s.p[q] + s.A[q] @ s.Sc[q] @ (s.P.H[i] - s.P.H[q])) if q >= 0 else (np.eye(3), s.P.H[i]); s.p[i] = pq; s.A[i] = s.glob[n] if n in s.glob else Aq @ s.loc.get(n, np.eye(3))
        return s
    def reach(s, a, m, e, target, pole, end=None):
        """two straight bones put their end on a point, bending toward pole"""
        P = s.P; ia, im, ie = IX[a], IX[m], IX[e]; r1, r2 = P.H[im] - P.H[ia], P.H[ie] - P.H[im]; L1, L2 = np.linalg.norm(s.Sc[ia] @ r1), np.linalg.norm(s.Sc[im] @ r2); S = s.p[ia]; d = np.asarray(target, float) - S; D = np.linalg.norm(d); D2 = np.clip(D, abs(L1 - L2) * 1.02 + 1e-4, (L1 + L2) * .995); d = d / D
        pl = np.asarray(pole, float); pl = unit(pl - d * (pl @ d)); c = (L1 * L1 + D2 * D2 - L2 * L2) / (2 * L1 * D2); E = S + d * (L1 * c) + pl * (L1 * math.sqrt(max(0, 1 - c * c))); W = S + d * D2
        n0 = np.cross(r1, r2); n1 = np.cross(E - S, W - E); s.glob[a] = frame(E - S, n1) @ frame(r1, n0).T; s.glob[m] = frame(W - E, n1) @ frame(r2, n0).T
        if end is not None: s.glob[e] = end
        s.solve(subtree(a)); return W
    def skin(s, V, W, bones=None):
        if bones is not None: W = W[:, bones]; W = W / np.maximum(1e-9, W.sum(1, keepdims=True)); ids = bones
        else: ids = range(NB)
        out = np.zeros_like(V)
        for k, i in enumerate(ids):
            w = W[:, k]; m = w > 1e-4
            if m.any(): out[m] += w[m, None] * (s.p[i] + (V[m] - s.P.H[i]) @ (s.A[i] @ s.Sc[i]).T)
        return out

FING = [1, 2, 3, 4, 5]
def hand(ps, sd, size=1., long=1., curl=20., spread=1.):
    P = ps.P; sub = subtree('wrist.' + sd); ps.size([ORD[i] for i in sub], size, size); fw = unit(P.H[IX['finger3-1.' + sd]] - P.H[IX['wrist.' + sd]]); ac = unit(P.H[IX['finger2-1.' + sd]] - P.H[IX['finger5-1.' + sd]]); nrm = np.cross(ac, fw)
    for f in FING:
        for k in (1, 2, 3):
            n = f'finger{f}-{k}.{sd}'
            if n in IX:
                ps.size([n], long, .92); d = unit(P.T[IX[n]] - P.H[IX[n]]); axis = np.cross(nrm, d) if f > 1 else np.cross(ac, d); c = curl * (.35 if k == 1 else 1.) * (1 if f > 1 else .6); ps.loc[n] = rot(axis, -c * (1 if sd == 'L' else -1) if False else c * SG[sd]) @ (rot(nrm, (f - 3) * -5 * spread * SG[sd]) if k == 1 and f > 1 else np.eye(3))
SG = {'L': 1, 'R': -1}
