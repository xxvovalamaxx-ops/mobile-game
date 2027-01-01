from kit import *
SET = dict(b4=(-28, 0), b0=(16, 0), k1=(0, 0), b1=(-12, 0), b6=(10, 0), c0=(0, 0), c1=(0, 0), d0=(0, 0), d2=(0, 0), b2=(20, 0), d4=(0, 0), c5=(0, 0), d1=(0, 0), d6=(0, 0), d7=(0, 0), b5=(0, 0))
for n in sys.argv[1:]:
    begin(760, 860, 16, 3); w = clay(.24, (1, .97, .9), scale=1.1); box((0, 1.9, 3), (14, .1, 7), w); box((0, 0, -.05), (14, 12, .1), clay(.15, scale=2)); scatter(120, (-2.4, -2, 2.4, 1.4), .03, clay(.3)); o, j = kin(n, (0, 0, 0), SET[n][0], dark=1.15); V = np.array([v.co[:] for v in o.data.vertices]); lo, hi = np.quantile(V, .002, 0), np.quantile(V, .998, 0); c = (lo + hi) / 2; s = max((hi[2] - lo[2]) * 1.0, (hi[0] - lo[0]) * 1.12)
    d = s * .86 + .24; eye((c[0] + .25, c[1] - d - .3, c[2] + .30), (c[0], c[1], c[2] + .05), 26); torch((c[0] + .9, c[1] - d, c[2] + 1.0), tuple(c), 128 * d ** 1.6 / 2, 74); light('AREA', (c[0] - 2.2, c[1] + 1.2, c[2] + 1.4), tuple(c), 40, (.55, .7, 1), 1.); draw('p_' + n, .92)
