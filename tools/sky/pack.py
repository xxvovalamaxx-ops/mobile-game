"""Turns the worked-out air (air.py) into what the game reads: assets/baked/sky/air.bin -> build.gd -> assets/baked/sky/air.res

    python tools/sky/pack.py DIR OUT.bin

One file of little endian words, in the order of `write` below:
  suns      heights of the sun the table was worked out for, degrees
  strength  log of the light such a sky gives a level white card (green channel weighs most); all below is divided by it
  sides     for each height: +y rgb, then rgb for a side 0, 15, 30 ... 180 degrees from the sun
  beam      the sun's own light on a white card held square to it, at the ground, at 2 km and at 8 km (clouds see it longer)
  ring      for each height of the sun: the bright ring within 18 degrees of it, on a card held square to it
  sky       the sky itself, azimuth from the sun x height x sun, shared-exponent colour; first all light but dust's first
            scattering, then dust's, without its angle law (the shader and heavens.gd put that back)
"""
import sys, struct
import numpy as np
import air

LUM = np.array((0.2126, 0.7152, 0.0722))

def fine_sphere(n=96, m=192):
    x, w = np.polynomial.legendre.leggauss(n)
    v = (x + 1)/2; e = v**2*np.pi/2; we = w/2*2*v*np.pi/2*np.cos(e)
    f = (np.arange(m) + 0.5)/m*2*np.pi
    return e, we, f, 2*np.pi/m

def lobes(e, f):
    x, y, z = np.cos(e)[:, None]*np.cos(f), np.sin(e)[:, None]*np.ones_like(f), np.cos(e)[:, None]*np.sin(f)
    d = np.stack([x, y, z], -1)
    B = np.stack([np.maximum(x, 0)**2, np.maximum(-x, 0)**2, y*y, np.maximum(z, 0)**2, np.maximum(-z, 0)**2], -1)
    return d, B

def resample(tab, e, f):
    """tab[height, azimuth, ...] at heights e and azimuths f from the sun"""
    v = np.sqrt(e/(np.pi/2))*(air.HIGH - 1); i = np.minimum(v.astype(int), air.HIGH - 2); v = (v - i)[:, None, None]
    a = np.abs((f + np.pi) % (2*np.pi) - np.pi)/np.pi*(air.ROUND - 1); j = np.minimum(a.astype(int), air.ROUND - 2); a = (a - j)[None, :, None]
    g = lambda ii, jj: tab[ii[:, None], jj[None, :]]
    return (g(i, j)*(1 - v) + g(i + 1, j)*v)*(1 - a) + (g(i, j + 1)*(1 - v) + g(i + 1, j + 1)*v)*a

def bounded(A, b, low):
    """least squares with every unknown at or above `low`: five unknowns, so simply every way of pinning some of them. b, low: (n, many)"""
    r = b - A @ low; best = np.full(b.shape[1], np.inf); x = np.zeros_like(low)
    for pins in range(32):
        free = [i for i in range(5) if not pins >> i & 1]
        y = np.zeros_like(low)
        if free: y[free] = np.linalg.pinv(A[:, free]) @ r
        err = ((A @ y - r)**2).sum(0); err[(y < -1e-12).any(0)] = np.inf
        x = np.where(err < best, y, x); best = np.minimum(best, err)
    return x + low

WORST = []
CLOSE = 18.0
def fit(R, D, height):
    """the five lobes for a sun at bearing 0 from +x: they must give floors and walls their true light first, then look right.
    None may fall under a third of what the sky really shows on that side: a hole in the roof must never see black"""
    e, we, f, wf = fine_sphere(48, 96)
    d, B = lobes(e, f); W = (we[:, None]*wf*np.ones_like(f)).reshape(-1); B = B.reshape(-1, 5); dd = d.reshape(-1, 3)
    N = np.array([[0, 1, 0], [1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1.0]])
    cards = np.stack([np.maximum(dd @ n, 0)*W/np.pi for n in N])
    near = np.stack([W*(dd @ n > 0.8) for n in N[[1, 2, 0, 3, 4]]]); near /= near.sum(1)[:, None]
    weigh = np.array([7.0, 4, 4, 4, 4])[:, None]                  # there is more floor in a house than any one wall
    A = np.concatenate([B*np.sqrt(W)[:, None]*0.2, cards @ B*weigh])
    turns = np.arange(13)/12*np.pi; got = []; ring = []
    for t in turns:
        g = f - t
        nu = np.sin(e)[:, None]*np.sin(height) + np.cos(e)[:, None]*np.cos(height)*np.cos(g)
        # the bright ring close round the sun falls as the sun's own light does: it is counted with the beam (`ring`)
        haze = resample(D, e, g); full = air.dust(nu)
        calm = full - np.maximum(full - air.dust(np.cos(np.radians(CLOSE))), 0)*np.clip(np.degrees(height)/2, 0, 1)
        L = (resample(R, e, g) + haze*calm[..., None]).reshape(-1, 3)
        ring.append((haze*(full - calm)[..., None]).reshape(-1, 3).T @ W/np.pi)
        x = bounded(A, np.concatenate([L*np.sqrt(W)[:, None]*0.2, cards @ L*weigh]), near @ L*0.35)
        got.append(x)
        want = cards @ L @ LUM; off = cards @ B @ x @ LUM/want - 1; WORST.append(off[[0, 1]])
    got = np.array(got)                                         # turn, lobe, rgb;   +x stands `turn` from the sun
    return np.concatenate([got[:, 2].mean(0)] + list(got[:, 0])), np.mean(ring, 0)

def rgbe(c):
    c = np.clip(c, 0, 65408.0); m = c.max(-1)
    e = np.maximum(-16, np.floor(np.log2(np.maximum(m, 1e-30)))) + 16
    d = 2.0**(e - 24)
    over = np.floor(m/d + 0.5) == 512; e = np.where(over, e + 1, e); d = np.where(over, d*2, d)
    q = np.minimum(np.floor(c/d[..., None] + 0.5), 511).astype(np.uint32)
    return (e.astype(np.uint32) << 27) | (q[..., 2] << 18) | (q[..., 1] << 9) | q[..., 0]

def inside(c):
    """colours a screen cannot show keep their brightness and give up a little of their purity"""
    y = (c @ LUM)[..., None]; low = c.min(-1, keepdims=True)
    k = np.where(low < 0, y/np.maximum(y - low, 1e-30), 1.0)
    return y + (c - y)*k

BEAM_AT = np.concatenate([np.arange(-6, 6, 0.25), np.arange(6, 60.1, 1.5)])

def main():
    d, out = sys.argv[1], sys.argv[2]
    n = len(air.SUNS)
    raw = np.zeros((n, 2, air.HIGH, air.ROUND, len(air.NM)))
    for k in range(4): raw[k::4] = np.load(f"{d}/sky{k}.npy")
    rgb = np.maximum(inside(raw @ air.RGB.T), 0)
    tab = np.load(f"{d}/columns.npy")
    fits, power, rings = [], [], []
    for i, h in enumerate(np.radians(air.SUNS)):
        c, r = fit(rgb[i, 0], rgb[i, 1], h)
        level = (c[:3]*0.5 + (c[3:39].reshape(12, 3).mean(0) + c[6:].reshape(12, 3).mean(0))*0.25) @ LUM                   # light on a level card
        fits.append(c/level); rings.append(r/level); power.append(np.log(level)); rgb[i] /= level
    beam = []
    for km in (0.05, 2.0, 8.0):
        s = np.sin(np.radians(BEAM_AT))
        beam.append(np.maximum(inside(air.sunlight(tab, np.full(len(s), air.GROUND + km), s)*air.SUN @ air.RGB.T/np.pi), 0))
    space = air.SUN @ air.RGB.T/np.pi
    print("sun above the air", space, "lux", space @ LUM*np.pi*2500)
    off = np.array(WORST).reshape(n, 13, 2)*100
    for i in range(0, n, 3): print(air.SUNS[i], "floor %+.0f %%, walls by their turn from the sun" % off[i, 0, 0], off[i, ::2, 1].round())
    print("worst normalised value", rgb.max(), "smallest fit", np.min(fits))
    sky = np.concatenate([rgbe(rgb[:, 0]), rgbe(rgb[:, 1])])
    with open(out, "wb") as f:
        def write(a, t="<f4"): f.write(np.asarray(a).astype(t).tobytes())
        write([n, air.ROUND, air.HIGH, len(BEAM_AT)], "<u4")
        write(air.SUNS); write(power); write(np.array(fits)); write(np.array(beam)); write(space); write(np.array(rings)); write(sky, "<u4")
    np.set_printoptions(precision=3, suppress=True, linewidth=180)
    for i in range(0, n, 3): print(air.SUNS[i], "level %.4g" % np.exp(power[i]), "up", fits[i][:3], "side", fits[i][3:6], "across", fits[i][21:24], "away", fits[i][39:42], "ring", rings[i], "ring/beam", (rings[i] @ LUM)*np.exp(power[i])/max(1e-9, np.interp(air.SUNS[i], BEAM_AT, beam[0] @ LUM)))

if __name__ == "__main__":
    main()
