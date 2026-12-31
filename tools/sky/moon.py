"""The face of the moon from the Clementine map (NASA / USGS, public domain), as seen from the front.

    python tools/sky/moon.py clementine_2048.png OUT_DIR        (needs ffmpeg to open the picture)

moon.bin: 384 x 384, one channel. Seen from above its middle (0 N, 0 E) and rolled out so that 12 degrees round the edge are
on it too: the moon nods. uv = 0.5 + 0.5 * (east, north) / (1 + front) / 1.235. 128 = its mean brightness.
"""
import sys, struct, subprocess
import numpy as np

SIZE, REACH = 384, 1.235
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", sys.argv[1], "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
a = np.frombuffer(raw, np.uint8).reshape(1024, 2048).astype(float)

def soft(x, n):
    for ax in (0, 1):
        x = sum(np.roll(x, k, ax) for k in range(-n, n + 1))/(2*n + 1)
    return x
# holes between the strips: filled from round about
bad = a < 14
bad = soft(bad.astype(float), 1) > 0
w = (~bad).astype(float); near = soft(soft(a*w, 5), 5)/np.maximum(soft(soft(w, 5), 5), 1e-3)
a = np.where(bad, near, a)
# near the poles the camera saw long shadows, not dark ground
lat = np.abs(90 - (np.arange(1024) + 0.5)*180/1024)[:, None]
k = np.clip((lat - 58)/16, 0, 1); level = np.median(a[(lat[:, 0] > 50) & (lat[:, 0] < 60)])
a = a*(1 - k) + (level*0.55 + 0.45*np.clip(soft(a, 6), 60, 130))*k
a = a + 30                                                    # the map was stretched for print: dark plains reflect about half as much as the highlands
g = (np.arange(SIZE) + 0.5)/SIZE*2 - 1
X, Y = np.meshgrid(g, -g)                                      # first row north
q = np.hypot(X, Y)*REACH; t = 2*np.arctan(q); s = np.where(q > 0, np.sin(t)/np.maximum(q/REACH, 1e-9), 0)
east, north, front = X*s, Y*s, np.cos(t)
la = np.arcsin(np.clip(north, -1, 1)); lo = np.arctan2(east, front)
def take(lo, la):
    x = (lo/(2*np.pi) + 0.5)*2048 - 0.5; y = (0.5 - la/np.pi)*1024 - 0.5
    i = np.floor(x).astype(int); j = np.clip(np.floor(y).astype(int), 0, 1022); x = x - i; y = np.clip(y - j, 0, 1)
    p = lambda jj, ii: a[jj, ii % 2048]
    return (p(j, i)*(1 - x) + p(j, i + 1)*x)*(1 - y) + (p(j + 1, i)*(1 - x) + p(j + 1, i + 1)*x)*y
h = 2.0/SIZE*0.25
out = take(lo, la)
disc = front > 0
weight = front*(1 + front)**2*disc                                # share of the disc one sees
out = out/((out*weight).sum()/weight.sum())
print("dark plains", np.percentile(out[disc], 5), "highlands", np.percentile(out[disc], 80), "brightest", out[disc].max())
open(sys.argv[2] + "/moon.bin", "wb").write(struct.pack("<II", SIZE, SIZE) + np.clip(out*128 + 0.5, 0, 255).astype(np.uint8).tobytes())
