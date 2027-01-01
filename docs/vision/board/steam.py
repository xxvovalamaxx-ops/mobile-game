import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
r = np.random.default_rng(11); I = np.asarray(Image.open('board/w_grate.png').convert('RGB'), float) / 255; H, W = I.shape[:2]; yy, xx = np.mgrid[0:H, 0:W].astype(float)
n = lambda s, a=1.: (lambda q: q / q.std())(gaussian_filter(r.normal(size=(H, W)), (s * a, s)))
D = np.zeros((H, W))
for x0, x1, y0, top, k in ((612, 725, 482, 60, .75), (628, 770, 512, 40, .85), (668, 905, 590, 10, 1.)):   # three grates: left, right, foot, how high the breath goes
    t = np.clip((y0 - yy) / (y0 - top), 0, 1.2); cx = (x0 + x1) / 2 + 26 * np.sin(t * 5 + x0) * t + 60 * t ** 1.5; w = (x1 - x0) / 2 * (1 + 1.5 * t); u = (xx - cx) / w; wx = n(26, 1.6) * 24 * t; wy = n(20) * 14; q = n(9, 2.4) * .6 + n(24, 2.0) + n(4, 2.) * .25; q = map_coordinates(q, [yy + wy, xx + wx], order=1, mode='reflect'); body = np.exp(-np.abs(u) ** 2.6 * 1.3) * np.clip((y0 + 8 - yy) / 46, 0, 1) ** 1.4 * np.clip(1.15 - t, 0, 1) ** .9; D = 1 - (1 - D) * (1 - np.clip(body * k * np.clip(.62 + .42 * q, 0, 1.25), 0, .93))
g = np.asarray(Image.fromarray(r.normal(size=(int(H * 1.6), int(W * 1.6))).astype(np.float32)).rotate(0)); g = gaussian_filter(g, (.75, 6)); g = np.asarray(Image.fromarray(g.astype(np.float32)).rotate(58, resample=2)); g = g[(g.shape[0] - H) // 2:, (g.shape[1] - W) // 2:][:H, :W]; g = g / g.std(); chalk = np.clip(.60 + .30 * g, .12, 1.05); glow = np.clip(1.25 - np.hypot((xx - 760) / 620, (yy - 470) / 420), .25, 1); T = np.clip(D * (.35 + .65 * chalk) * glow, 0, 1)[..., None]
O = I * (1 - .85 * T) + np.array([.86, .87, .88]) * T * .92; Image.fromarray((np.clip(O, 0, 1) * 255).astype(np.uint8)).save('board/w_platform.png')
