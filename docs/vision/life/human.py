"""One grown human body from the CC0 MakeHuman data: shape by age, sex, weight and muscle; bones, weights, eyes, teeth."""
import json, os, re, functools
import numpy as np
MH = '/home/user/makehumancommunity/makehuman/makehuman/data/'
S = .1  # their unit is a decimetre

@functools.lru_cache(None)
def base():
    V, UV, F, FT, FG, g = [], [], [], [], [], None; groups = []
    for l in open(MH + '3dobjs/base.obj'):
        p = l.split()
        if not p: continue
        if p[0] == 'v': V.append([float(x) for x in p[1:4]])
        elif p[0] == 'vt': UV.append([float(x) for x in p[1:3]])
        elif p[0] == 'g':
            if p[1] not in groups: groups.append(p[1])
            g = groups.index(p[1])
        elif p[0] == 'f':
            q = [x.split('/') for x in p[1:5]]; F.append([int(x[0]) - 1 for x in q] + ([-1] if len(q) == 3 else [])); FT.append([int(x[1]) - 1 for x in q] + ([-1] if len(q) == 3 else [])); FG.append(g)
    return dict(V=np.array(V), UV=np.array(UV), F=np.array(F), FT=np.array(FT), FG=np.array(FG), groups=groups)

@functools.lru_cache(None)
def target(name):
    ix, d = [], []
    for l in open(MH + 'targets/' + name + '.target'):
        if l[0] == '#' or not l.strip(): continue
        p = l.split(); ix.append(int(p[0])); d.append([float(x) for x in p[1:4]])
    return np.array(ix, int), np.array(d)

@functools.lru_cache(None)
def rig():
    sk = json.load(open(MH + 'rigs/default.mhskel')); w = json.load(open(MH + 'rigs/default_weights.mhw'))['weights']
    order, bones = [], sk['bones']
    def visit(n):
        if n in order: return
        if bones[n]['parent']: visit(bones[n]['parent'])
        order.append(n)
    for n in bones: visit(n)
    n = len(base()['V']); W = np.zeros((n, len(order)), np.float32)
    for k, q in w.items():
        if k in order:
            for i, v in q: W[i, order.index(k)] = v
    W[W.sum(1) == 0, 0] = 1; W /= W.sum(1, keepdims=True)
    return dict(order=order, parent=[order.index(bones[b]['parent']) if bones[b]['parent'] else -1 for b in order], head=[bones[b]['head'] for b in order], tail=[bones[b]['tail'] for b in order], joints=sk['joints'], W=W)

def shape(sex=1., age=.5, weight=.5, muscle=.5, height=.5, extra=()):
    """sex 0 woman, 1 man; age 0 = 25 years, 1 = old; weight and muscle 0..1, .5 is average."""
    V = base()['V'].copy()
    def put(name, k):
        if abs(k) > 1e-3:
            i, d = target(name)
            if len(i): V[i] += d * k
    def tri(v): return {'min': max(0, 1 - 2 * v), 'average': 1 - abs(2 * v - 1), 'max': max(0, 2 * v - 1)}
    for sx, ks in (('female', 1 - sex), ('male', sex)):
        for ag, ka in (('young', 1 - age), ('old', age)):
            put(f'macrodetails/caucasian-{sx}-{ag}', ks * ka)
            for m, km in tri(muscle).items():
                for w, kw in tri(weight).items():
                    put(f'macrodetails/universal-{sx}-{ag}-{m}muscle-{w}weight', ks * ka * km * kw)
                    hn = 'maxheight' if height > .5 else 'minheight'; put(f'macrodetails/height/{sx}-{ag}-{m}muscle-{w}weight-{hn}', ks * ka * km * kw * abs(height * 2 - 1))
    for name, k in extra: put(name, k)
    return V

def joints(V):
    r = rig(); J = {k: V[v].mean(0) for k, v in r['joints'].items()}
    return np.array([J[h] for h in r['head']]), np.array([J[t] for t in r['tail']])
