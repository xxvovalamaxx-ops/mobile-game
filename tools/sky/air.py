"""The air over the clinic, worked out once: how bright and what colour the sky is in every direction for every height of
the sun, and what is left of the sun's own light. Nothing in here is a picked colour.

Rayleigh, aerosol (a clear October day, nobody has burnt anything for fifty years) and ozone, 17 wavelengths, a round
earth, scattering of all orders. Air scatters by the Rayleigh law at every order (its two moments are kept exactly); light
scattered by dust more than once is carried by its first two moments. Shadows of the earth (twilight, the belt of Venus) come out by themselves.

    python tools/sky/air.py DIR part       part: columns, order2 ... order7, sky0 ... sky3    (about a minute each, results stay in DIR)
    python tools/sky/air.py DIR all        whatever is still missing

Numbers for sunlight, ozone and air: the measured standard spectra (ASTM E490 rounded to 20 nm, Serdyuchenko ozone) as used
in E. Bruneton's published model. Eye: CIE 1931 as fitted by Wyman, Sloan and Shirley (2013).
"""
import sys, os, time
import numpy as np

NM = np.arange(390, 711, 20.0)
SUN = np.interp(NM, np.arange(360, 721, 10), [1.11776,1.14259,1.01249,1.14716,1.72765,1.73054,1.6887,1.61253,1.91198,2.03474,2.02042,2.02212,
    1.93377,1.95809,1.91686,1.8298,1.8685,1.8931,1.85149,1.8504,1.8341,1.8345,1.8147,1.78158,1.7533,1.6965,1.68194,1.64654,1.6048,1.52143,
    1.55622,1.5113,1.474,1.4482,1.41018,1.36775,1.34188])                                                 # W / m2 / nm above the air
O3 = np.interp(NM, np.arange(360, 721, 10), np.array([1.18e-27,2.182e-28,2.818e-28,6.636e-28,1.527e-27,2.763e-27,5.52e-27,8.451e-27,1.582e-26,
    2.316e-26,3.669e-26,4.924e-26,7.752e-26,9.016e-26,1.48e-25,1.602e-25,2.139e-25,2.755e-25,3.091e-25,3.5e-25,4.266e-25,4.672e-25,4.398e-25,
    4.701e-25,5.019e-25,4.305e-25,3.74e-25,3.215e-25,2.662e-25,2.238e-25,1.852e-25,1.473e-25,1.209e-25,9.423e-26,7.455e-26,6.566e-26,5.105e-26]))
GROUND, TOP = 6360.0, 6460.0                                   # km
HR, HM = 8.0, 1.2
BR = 1.24062e-3*(NM/1000)**-4                                  # scattering of air, per km at sea level
DUST = 0.075                                                   # optical depth at 550 nm
BME = DUST/HM*(NM/550)**-1.2                                   # what dust takes out of the beam
BMS = BME*0.94                                                 # what of it is only turned aside
OZONE = 2.687e20*295/15.0*1000/1000                            # molecules / m2 per km at the peak of the layer: 295 Dobson, 15 km thick
BO = O3*OZONE
LAND = 0.11                                                    # woods and grass

def g_eye(x, a, m, s1, s2):
    s = np.where(x < m, s1, s2); return a*np.exp(-0.5*((x - m)*s)**2)
EYE = np.stack([g_eye(NM, 0.362, 442.0, 0.0624, 0.0374) + g_eye(NM, 1.056, 599.8, 0.0264, 0.0323) + g_eye(NM, -0.065, 501.1, 0.0490, 0.0382),
                g_eye(NM, 0.821, 568.8, 0.0213, 0.0247) + g_eye(NM, 0.286, 530.9, 0.0613, 0.0322),
                g_eye(NM, 1.217, 437.0, 0.0845, 0.0278) + g_eye(NM, 0.681, 459.0, 0.0385, 0.0725)])
RGB = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]]) @ EYE*20.0*683.0/2500.0
"""spectral radiance (W/m2/nm/sr) @ RGB.T = linear sRGB, 1.0 = 2500 cd/m2"""

def density(h):
    h = np.maximum(h, 0)
    return np.stack([np.exp(-h/HR), np.exp(-h/HM), np.maximum(0, 1 - np.abs(h - 25)/15)], -1)

def out_of(col):
    """light left after these columns (km of sea level air, dust, ozone)"""
    return np.exp(-(col[..., 0:1]*BR + col[..., 1:2]*BME + col[..., 2:3]*BO))

def to_top(r, mu):
    return -r*mu + np.sqrt(np.maximum(r*r*(mu*mu - 1) + TOP*TOP, 0))

def to_ground(r, mu):
    """distance to the ground, inf where the ray misses it"""
    d = r*r*(mu*mu - 1) + GROUND*GROUND
    return np.where((mu < 0) & (d >= 0), np.maximum(-r*mu - np.sqrt(np.maximum(d, 0)), 0), np.inf)

# --- columns from a point out to space, by height and by the angle above the point's own horizon
CH, CA = 64, 160
C_H = (np.linspace(0, 1, CH)**2)*(TOP - GROUND)
C_A = (np.linspace(0, 1, CA)**2)*np.pi*0.62                     # radians above the horizon

def dip(r): return np.arccos(np.clip(GROUND/r, -1, 1))

def columns():
    r = GROUND + C_H[:, None]
    mu = np.sin(C_A[None, :] - dip(r))
    L = to_top(r, mu)
    n = 600
    out = np.zeros((CH, CA, 3))
    # steps close together where the ray is lowest
    x, w = np.polynomial.legendre.leggauss(12)
    low = np.clip(-r*mu, 0, L)                                 # the lowest point of the ray
    for a, b in ((np.zeros_like(L), low), (low, L)):
        for k in range(24):
            s0, s1 = (k/24)**2, ((k + 1)/24)**2
            for xi, wi in zip(x, w):
                s = s0 + (s1 - s0)*(xi + 1)/2
                t = (b - (b - a)*s) if a is not low else (a + (b - a)*s)
                rr = np.sqrt(r*r + t*t + 2*r*t*mu)
                out += density(rr - GROUND)*((b - a)*(s1 - s0)*wi/2)[..., None]
    return out

def look_up(tab, r, angle):
    """columns towards a direction `angle` radians above the point's horizon"""
    x = np.sqrt(np.clip((r - GROUND)/(TOP - GROUND), 0, 1))*(CH - 1)
    y = np.sqrt(np.clip(angle/(np.pi*0.62), 0, 1))*(CA - 1)
    i = np.minimum(x.astype(int), CH - 2); j = np.minimum(y.astype(int), CA - 2)
    x = (x - i)[..., None]; y = (y - j)[..., None]
    return (tab[i, j]*(1 - x) + tab[i + 1, j]*x)*(1 - y) + (tab[i, j + 1]*(1 - x) + tab[i + 1, j + 1]*x)*y

DISC = np.radians(0.2666)
def sunlight(tab, r, mus):
    """share of sunlight that reaches a point, the disc cut by the horizon included"""
    a = np.arcsin(np.clip(mus, -1, 1)) + dip(r)
    x = np.clip(a/DISC, -1, 1)
    part = 0.5 + (x*np.sqrt(1 - x*x) + np.arcsin(x))/np.pi
    return out_of(look_up(tab, r, np.maximum(a, DISC*0.35)))*part[..., None]

def rayleigh(c): return 3/(16*np.pi)*(1 + c*c)
def dust(c):
    """two lobes: small haze and the bright ring close round the sun"""
    hg = lambda g: (1 - g*g)/(4*np.pi*(1 + g*g - 2*g*c)**1.5)
    return 0.80*hg(0.72) + 0.12*hg(0.93) + 0.08*hg(-0.25)
G_DUST = 0.80*0.72 + 0.12*0.93 - 0.08*0.25

# --- light scattered more than once: moments of the light arriving at a height, for a height of the sun
M_H = (np.linspace(0, 1, 22)**1.8)*60.0
M_S = np.radians(np.concatenate([np.arange(-30, -8, 2.0), np.arange(-8, 8, 1.0), np.arange(8, 81, 6.0)]))
def direction_grid():
    x, w = np.polynomial.legendre.leggauss(14)
    # denser near the horizon: two halves
    up = np.concatenate([-(x + 1)[::-1]**2/4, (x + 1)**2/4]); wu = np.concatenate([(w*(x + 1)/2)[::-1], w*(x + 1)/2])
    nf = 12; f = (np.arange(nf) + 0.5)/nf*np.pi
    U, F = np.meshgrid(up, f, indexing="ij"); W = (wu[:, None]*np.full(nf, 2*np.pi/nf))
    s = np.sqrt(1 - U*U)
    return np.stack([s*np.cos(F), s*np.sin(F), U], -1).reshape(-1, 3), W.reshape(-1)      # x towards the sun, z up

def along(r, mus, w, steps, bend=2.0):
    """points along rays from radius r, sun cosine mus, direction w (..., 3). Returns lengths, step weights, local radius, local sun, direction in the local frame"""
    mu = w[..., 2]
    end = np.minimum(to_ground(r, mu), to_top(r, mu))
    x, g = np.polynomial.legendre.leggauss(steps)
    s = ((x + 1)/2)**bend; ds = g/2*bend*((x + 1)/2)**(bend - 1)
    t = end[..., None]*s; dt = end[..., None]*ds
    r = np.broadcast_to(r, mu.shape)[..., None]; mu = mu[..., None]; ms = np.broadcast_to(mus, w.shape[:-1])[..., None]
    rr = np.sqrt(r*r + t*t + 2*r*t*mu)
    sun = np.stack([np.sqrt(np.maximum(1 - ms*ms, 0)), 0*ms, ms], -1)                       # ..., 1, 3
    up = (t[..., None]*w[..., None, :] + np.stack([0*r, 0*r, r], -1))/rr[..., None]
    m = np.clip((up*sun).sum(-1), -1, 1)
    side = sun - m[..., None]*up; side /= np.maximum(np.linalg.norm(side, axis=-1, keepdims=True), 1e-9)
    ww = w[..., None, :]
    a = (ww*side).sum(-1); c = (ww*up).sum(-1); b2 = np.maximum(1 - a*a - c*c, 0)
    return t, dt, end, rr, m, (a, b2, c)

def pick(M, rr, m):
    """moments at these points"""
    h = np.clip(rr - GROUND, 0, 60)
    x = (h/60)**(1/1.8)*(len(M_H) - 1); i = np.minimum(x.astype(int), len(M_H) - 2); x = (x - i)[..., None, None]
    e = np.clip(np.arcsin(m), M_S[0], M_S[-1]); j = np.clip(np.searchsorted(M_S, e) - 1, 0, len(M_S) - 2)
    y = ((e - M_S[j])/(M_S[j + 1] - M_S[j]))[..., None, None]
    return (M[i, j]*(1 - x) + M[i + 1, j]*x)*(1 - y) + (M[i, j + 1]*(1 - x) + M[i + 1, j + 1]*x)*y

def gather(tab, M, r, mus, w, steps, split=False):
    """light arriving at r from direction w. M None: sunlight scattered once. Otherwise: scattered out of the moments M."""
    t, dt, end, rr, m, (a, b2, c) = along(r, mus, w, steps)
    d = density(rr - GROUND)
    # column from the eye to each point: add up between the points
    col = np.cumsum(d*dt[..., None], -2) - 0.5*d*dt[..., None]
    T = out_of(col)*dt[..., None]
    land = np.isfinite(to_ground(np.broadcast_to(r, w.shape[:-1]), w[..., 2]))
    if M is None:
        nu = (w[..., 0]*np.sqrt(np.maximum(1 - mus*mus, 0)) + w[..., 2]*mus)[..., None]
        S = sunlight(tab, rr, m)*SUN*T
        R = (S*d[..., 0:1]*BR).sum(-2)*rayleigh(nu); D = (S*d[..., 1:2]*BMS).sum(-2)
        ms = m[..., -1]
        hit = (sunlight(tab, np.full_like(ms, GROUND + 0.001), ms)*SUN*np.maximum(ms, 0)[..., None]*LAND/np.pi)*out_of((d*dt[..., None]).sum(-2))*land[..., None]
        return (R + hit, D) if split else R + hit + D*dust(nu)
    q = pick(M, rr, m)                                         # ..., 7, wavelengths
    a, b2, c = a[..., None], b2[..., None], c[..., None]
    ray = 3/(16*np.pi)*(q[..., 0, :] + a*a*q[..., 3, :] + b2*q[..., 4, :] + c*c*q[..., 5, :] + 2*a*c*q[..., 6, :])
    dus = 1/(4*np.pi)*(q[..., 0, :] + 3*G_DUST*(a*q[..., 1, :] + c*q[..., 2, :]))
    L = ((ray*d[..., 0:1]*BR + np.maximum(dus, 0)*d[..., 1:2]*BMS)*T).sum(-2)
    low = pick(M, np.full_like(m[..., -1], GROUND), m[..., -1])
    # what comes down on the ground: from the moments, half the light plus half the upward pull
    down = np.maximum(0.25*low[..., 0, :] + 0.5*low[..., 2, :] + 0.25*(low[..., 5, :]*3 - low[..., 0, :])*0.625, 0)
    return L + down*LAND/np.pi*out_of((d*dt[..., None]).sum(-2))*land[..., None]

def moments(tab, M):
    W, ww = direction_grid()
    out = np.zeros((len(M_H), len(M_S), 7, len(NM)))
    basis = np.stack([np.ones(len(W)), W[:, 0], W[:, 2], W[:, 0]**2, W[:, 1]**2, W[:, 2]**2, W[:, 0]*W[:, 2]])*ww
    for i, h in enumerate(M_H):
        r = GROUND + max(h, 0.002)
        w = np.broadcast_to(W[None], (len(M_S), len(W), 3)); ms = np.sin(M_S)[:, None]
        out[i] = np.einsum("kd,sdl->skl", basis, gather(tab, M, r, ms, w, 28))
    return out

# --- the sky as seen from the clinic
SUNS = np.array([-18,-16.5,-15,-13.5,-12,-11,-10,-9,-8,-7,-6,-5,-4.25,-3.5,-2.75,-2,-1.5,-1,-0.5,0,0.5,1,1.5,2,3,4,5,6.5,8,10,12.5,15,18,22,26,30,35,40,45,50,55,60.0])
ROUND, HIGH = 24, 48                                            # azimuths from the sun, heights: y = sqrt(height / 90)
def sky_directions():
    f = np.linspace(0, np.pi, ROUND); e = np.linspace(0, 1, HIGH)**2*np.pi/2
    E_, F = np.meshgrid(np.maximum(e, np.radians(0.02)), f, indexing="ij")
    return np.stack([np.cos(E_)*np.cos(F), np.cos(E_)*np.sin(F), np.sin(E_)], -1)

def main():
    where, part = sys.argv[1], sys.argv[2]
    os.makedirs(where, exist_ok=True)
    f = lambda n: os.path.join(where, n + ".npy")
    parts = ["columns"] + ["order%d" % k for k in range(2, 8)] + ["sky%d" % k for k in range(4)]
    for p in ([part] if part != "all" else [p for p in parts if not os.path.exists(f(p))]):
        t0 = time.time()
        if p == "columns":
            np.save(f(p), columns())
        elif p.startswith("order"):
            k = int(p[5:]); tab = np.load(f("columns"))
            np.save(f(p), moments(tab, None if k == 2 else np.load(f("order%d" % (k - 1)))))
        else:
            k = int(p[3:]); tab = np.load(f("columns"))
            orders = [np.load(f("order%d" % n)) for n in range(2, 8)]
            tail = np.sum(orders[-1], (0, 1, 2))/np.maximum(np.sum(orders[-2], (0, 1, 2)), 1e-30)
            M = sum(orders) + orders[-1]*tail/(1 - tail)         # everything after the seventh follows as a series
            w = sky_directions(); out = []
            for e in SUNS[k::4]:
                ms = np.full((1, 1), np.sin(np.radians(e)))
                R, D = gather(tab, None, GROUND + 0.05, ms, w, 72, True)
                out.append(np.stack([R + gather(tab, M, GROUND + 0.05, ms, w, 48), D]))
            np.save(f(p), np.array(out))
        print(p, "%.0f s" % (time.time() - t0), flush=True)

if __name__ == "__main__":
    main()
