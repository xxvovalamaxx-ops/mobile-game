"""The pattern the clouds are cut from. Three maps that join at their edges, 256 x 256, one byte a point:
  red    heaps: broad billows with clear gaps. Spread evenly over 0..1, so that cutting it at 1 - c leaves c of the sky clouded
  green  the small lumps on them, middle 0.5
  blue   high ice: long combed streaks, spread evenly like red

    python tools/sky/clouds.py OUT_DIR
"""
import sys, struct
import numpy as np
N = 256
rng = np.random.default_rng(14)
Y, X = np.meshgrid((np.arange(N) + 0.5)/N, (np.arange(N) + 0.5)/N, indexing="ij")

def slopes(nx, ny, x=X, y=Y):
    """gradient noise that repeats after nx, ny cells"""
    a = rng.uniform(0, 2*np.pi, (ny, nx)); gx, gy = np.cos(a), np.sin(a)
    u, v = (x % 1)*nx, (y % 1)*ny; i, j = np.floor(u).astype(int), np.floor(v).astype(int); u, v = u - i, v - j
    f = lambda t: t*t*t*(t*(t*6 - 15) + 10)
    d = lambda di, dj: gx[(j + dj) % ny, (i + di) % nx]*(u - di) + gy[(j + dj) % ny, (i + di) % nx]*(v - dj)
    return (d(0, 0)*(1 - f(u)) + d(1, 0)*f(u))*(1 - f(v)) + (d(0, 1)*(1 - f(u)) + d(1, 1)*f(u))*f(v)

def lumps(n, x=X, y=Y):
    """round heads, packed side by side: 1 in the middle of each, 0 between"""
    p = rng.uniform(0, 1, (n, n, 2)); u, v = (x % 1)*n, (y % 1)*n; i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    best = np.full(x.shape, 9.0)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            q = p[(j + b) % n, (i + a) % n]
            best = np.minimum(best, (i + a + q[..., 0] - u)**2 + (j + b + q[..., 1] - v)**2)
    return 1 - np.sqrt(best)

def even(a):
    r = np.empty(a.size); r[np.argsort(a.ravel(), kind="stable")] = (np.arange(a.size) + 0.5)/a.size
    return r.reshape(a.shape)

wx = X + 0.030*slopes(5, 5) + 0.012*slopes(11, 11); wy = Y + 0.030*slopes(5, 5) + 0.012*slopes(11, 11)
broad = slopes(3, 3, wx, wy) + 0.55*slopes(6, 6, wx, wy) + 0.30*slopes(12, 12, wx, wy)
heap = 0.62*lumps(9, wx, wy) + 0.30*lumps(19, wx, wy) + 0.16*lumps(39, wx, wy)
red = even(broad*1.05 + heap*0.62 + 0.05*slopes(48, 48))
green = 0.55*lumps(7, wx, wy) + 0.30*lumps(16, wx, wy) + 0.20*lumps(34, wx, wy) + 0.22*slopes(24, 24) + 0.12*slopes(60, 60)
green = np.clip(0.5 + (green - green.mean())/green.std()*0.17, 0, 1)
sx = X + 0.05*slopes(3, 3) + 0.02*slopes(7, 7); sy = Y + 0.06*slopes(3, 3) + 0.02*slopes(8, 8)
comb = slopes(3, 9, sx, sy) + 0.6*slopes(4, 22, sx, sy) + 0.42*slopes(6, 46, sx, sy) + 0.28*slopes(9, 90, sx, sy)
blue = even(0.55*comb + 0.9*slopes(3, 3, sx, sy) + 0.3*slopes(7, 7, sx, sy))
img = (np.stack([red, green, blue], -1)*255 + 0.5).astype(np.uint8)
open(sys.argv[1] + "/clouds.bin", "wb").write(struct.pack("<II", N, N) + img.tobytes())
