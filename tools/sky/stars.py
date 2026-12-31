"""The stars, where they will stand in October 2126, and the glow of the Milky Way.

    python -I tools/sky/stars.py vb.tsv OUT_DIR

vb.tsv: star, magnitude, band (Q4892529 = V, Q6746395 = B), right ascension, declination (J2000, degrees), from Wikidata (CC0);
the query stands in tools/sky/README.md. Catalogue values: nothing here is invented, except the two outright errors left out below.
The Milky Way is not a photograph: it is a small model galaxy (disc, bulge, dust) looked at from the sun's place in it.

stars.bin: 256 x 256 cells of an octahedron laid flat, one star a cell: place in the cell (-0.3 to 1.3 cells), brightness, colour.
milky.bin: 128 x 128 of the same octahedron, 255 = 2e-7 of the game's unit.
"""
import sys, struct
import numpy as np

N, M = 256, 128
WRONG = {"Q9331379", "Q66477379"}         # "magnitude 1" at places where the eye sees no star at all
# arc seconds a year (in right ascension already times cos dec): only those that move further than a pixel in 126 years
MOVES = {"Q13415844": (-0.546, -1.223), "Q3409": (-0.546, -1.223), "Q12985": (-1.093, -2.000), "Q13034": (-0.715, -1.037), "Q13028": (-0.627, -0.046)}

def precess(v, years):
    T = years/100; a = np.pi/648000
    z1 = (2306.2181*T + 0.30188*T*T + 0.017998*T**3)*a; z2 = (2306.2181*T + 1.09468*T*T + 0.018203*T**3)*a; th = (2004.3109*T - 0.42665*T*T - 0.041833*T**3)*a
    def rz(t): return np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]])
    ry = np.array([[np.cos(th), 0, -np.sin(th)], [0, 1, 0], [np.sin(th), 0, np.cos(th)]])
    P = rz(z2) @ ry @ rz(z1)
    return v @ P.T, P

def flat(v):
    p = v[:, :2]/np.abs(v).sum(1)[:, None]
    s = np.where(p >= 0, 1.0, -1.0)
    return np.where(v[:, 2:3] < 0, (1 - np.abs(p[:, ::-1]))*s, p)*0.5 + 0.5

def round_(uv):
    p = uv*2 - 1; z = 1 - np.abs(p).sum(1)
    s = np.where(p >= 0, 1.0, -1.0)
    p = np.where(z[:, None] < 0, (1 - np.abs(p[:, ::-1]))*s, p)
    v = np.concatenate([p, z[:, None]], 1); return v/np.linalg.norm(v, axis=1)[:, None]

def main():
    V, B, at = {}, {}, {}
    for line in open(sys.argv[1]):
        s, m, band, ra, dec = line.rstrip("\n").split("\t")
        try: m = float(m); p = (float(ra), float(dec))
        except ValueError: continue
        if s in WRONG: continue
        t = V if band == "Q4892529" else B
        t.setdefault(s, []).append(m); at[s] = p
    ids = [s for s in V if s in B and float(np.median(V[s])) < 6.6]
    ra = np.radians([at[s][0] for s in ids]); de = np.radians([at[s][1] for s in ids])
    mag = np.array([float(np.median(V[s])) for s in ids]); bv = np.array([float(np.median(B[s])) for s in ids]) - mag
    for i, s in enumerate(ids):
        if s in MOVES:
            de[i] += np.radians(MOVES[s][1]*126.76/3600); ra[i] += np.radians(MOVES[s][0]*126.76/3600)/np.cos(de[i])
    v = np.stack([np.cos(de)*np.cos(ra), np.cos(de)*np.sin(ra), np.sin(de)], 1)
    # one star listed several times (as a pair, as each of the pair): the brightest entry stands for all within half a minute of arc
    order = np.argsort(mag); keep = []
    kept = np.zeros((0, 3))
    near = 2*np.sin(np.radians(0.5/60)/2)
    cells = {}
    for i in order:
        key = tuple(np.floor(v[i]/0.002).astype(int)); twin = False
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for j in cells.get((key[0] + dx, key[1] + dy, key[2] + dz), ()):
                        twin |= np.linalg.norm(v[i] - v[j]) < near
        if not twin: keep.append(i); cells.setdefault(key, []).append(i)
    keep = np.array(keep); print("listed", len(ids), "stars", len(keep))
    v, mag, bv = v[keep], mag[keep], bv[keep]
    for i in range(24): print("%6.2f  ra %8.3f dec %8.3f  B-V %5.2f" % (mag[i], np.degrees(np.arctan2(v[i, 1], v[i, 0])) % 360, np.degrees(np.arcsin(v[i, 2])), bv[i]))
    for lim in range(1, 7): print("brighter than", lim, int((mag < lim).sum()))
    v, P = precess(v, 126.76)
    pole = np.argmin(np.where(mag < 2.5, np.arccos(np.clip(v[:, 2], -1, 1)), 9)); print("nearest bright star to the pole: %.2f degrees" % np.degrees(np.arccos(v[pole, 2])))
    uv = flat(v)*N; c = np.minimum(uv.astype(int), N - 1); f = uv - c
    img = np.zeros((N, N, 4), np.uint8); lost = []
    for i in range(len(v)):                                       # brightest first
        # The shader looks into the four cells round a point, so a star near the edge of a taken cell may live in the next one.
        ways = [[0] + ([-1] if f[i, k] < 0.3 else []) + ([1] if f[i, k] > 0.7 else []) for k in (0, 1)]
        for dx, dy in sorted(((a, b) for a in ways[0] for b in ways[1]), key=lambda w: abs(w[0]) + abs(w[1])):
            x, y = c[i, 0] + dx, c[i, 1] + dy
            if 0 <= x < N and 0 <= y < N and not img[y, x, 2]:
                img[y, x] = (round((f[i, 0] - dx + 0.3)/1.6*255), round((f[i, 1] - dy + 0.3)/1.6*255), int(np.clip((8 - mag[i])/9.5*255, 1, 255)), int(np.clip((bv[i] + 0.3)/2.2*255, 0, 255)))
                break
        else:
            lost.append(round(float(mag[i]), 1))
    print("hidden beside a brighter one:", len(lost), "the brightest of them", lost[:12])
    open(sys.argv[2] + "/stars.bin", "wb").write(struct.pack("<II", N, N) + img.tobytes())

    # --- the Milky Way
    g = (np.arange(M) + 0.5)/M; U, W = np.meshgrid(g, g)
    e = round_(np.stack([U.ravel(), W.ravel()], 1)) @ P             # back to J2000
    G = np.array([[-0.0548755604, -0.8734370902, -0.4838350155], [0.4941094279, -0.4448296300, 0.7469822445], [-0.8676661490, -0.1980763734, 0.4559837762]])
    d = e @ G.T                                                     # x towards the middle of the galaxy, z its north
    rng = np.random.default_rng(5); waves = [(rng.normal(size=3)*k, rng.uniform(0, 6.28), k**-0.4) for k in (1.5, 2.2, 3.2, 4.5, 6.5, 9.5, 14, 20, 30) for _ in range(5)]
    calm = np.sqrt(sum(a*a for _, _, a in waves)/2); light = np.zeros(len(d)); dim = np.zeros(len(d)); s0 = 0.0
    for s1 in np.geomspace(0.03, 22, 90):
        s = (s0 + s1)/2; ds = s1 - s0; s0 = s1
        p = d*s; x = p[:, 0] - 8.2; R = np.hypot(x, p[:, 1]); z = p[:, 2] + 0.02
        clump = sum(a*np.sin(p @ k + f) for k, f, a in waves)/calm
        dust = 0.55*np.exp(-np.abs(z)/0.10)*np.exp(-(np.maximum(R, 3) - 8.2)/3.8)*np.exp(np.clip(1.1*clump - 0.6, -3, 2.0))
        # the dark lane from Cygnus to Centaurus: clouds a few hundred parsecs off, on this side of the next arm
        l = np.degrees(np.arctan2(p[:, 1], p[:, 0]))
        rift = np.exp(-((s - 0.55)/0.28)**2)*np.exp(-((np.degrees(np.arcsin(d[:, 2])) - 2.0 - 1.5*np.sin(np.radians(l*3)))/3.6)**2)*np.clip((l + 25)/15, 0, 1)*np.clip((88 - l)/12, 0, 1)
        dust = dust + 3.4*rift*np.exp(np.clip(1.0*clump - 0.4, -2.5, 1.2))
        arm = 1 + 0.35*np.cos(2*(np.arctan2(p[:, 1], x) - np.log(np.maximum(R, 0.5)/8.2)/np.tan(np.radians(13))) + 0.6)
        stars = np.exp(-(R - 8.2)/2.7)*(0.8*np.exp(-np.abs(z)/0.30) + 0.05*np.exp(-np.abs(z)/0.9))*arm + 9*np.exp(-np.sqrt((R/1.0)**2 + (z/0.7)**2)*1.6)
        dim += dust*ds/2; light += stars*ds*np.exp(-0.92*dim); dim += dust*ds/2
    cyg = np.argmax(d @ np.array([np.cos(np.radians(76)), np.sin(np.radians(76)), 0.02])); ref = np.percentile(light[(np.abs(d[:, 2]) < 0.08) & (d[:, 1] > 0.8)], 80)
    light = np.maximum(light - np.percentile(light, 20), 0)/ref*1.1e-7
    light = np.where(light > 1.2e-7, 1.2e-7*(light/1.2e-7)**0.6, light)     # the crowded middle is held within what is measured there
    print("milky way: Cygnus %.2g, brightest %.2g, poles %.2g" % (light[cyg], light.max(), light[np.argmax(d[:, 2])]))
    open(sys.argv[2] + "/milky.bin", "wb").write(struct.pack("<II", M, M) + np.clip(light/2e-7*255 + 0.5, 0, 255).astype(np.uint8).tobytes())

    if len(sys.argv) > 3:                                           # a look at it: the whole band, middle of the galaxy in the middle
        open(sys.argv[3], "wb").write(np.clip(light/2e-7*255, 0, 255).astype(np.uint8).tobytes())

if __name__ == "__main__":
    main()
