"""Everything printed or written in the exam room, on one sheet of 1024 x 2048.

    blender -b --factory-startup -P tools/models/exam_paper.py

A child's height chart (1.6 m, 1024 pixels to the metre), an eye chart, two pages of the day's
ledger, a patient's form and card, blank paper, six labels. Letters are Blender's own font,
handwriting is a wandering line; paper, foxing, damp and creases are noise. Nothing is taken
from anywhere. The regions are named in exam_furniture.py (SHEETS). Writes assets/models/own/exam/paper.png.
"""
import math
import os
import struct
import sys
import zlib

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from exam_kit import OUT, field                    # noqa: E402

W, H = 1024, 2048
rng = np.random.default_rng(41)
img = np.zeros((H, W, 3), np.float32)
img[:] = (0.43, 0.385, 0.275)                       # linear, old paper
ink = np.zeros((H, W), np.float32)                 # 0..1
hand = np.zeros((H, W), np.float32)
red = np.zeros((H, W), np.float32)


def text(layer, body, x, y, size, centre=False, strength=1.0, squeeze=1.0):
    """Letters `size` pixels high with their foot at (x, y)."""
    cu = bpy.data.curves.new("t", 'FONT')
    cu.body, cu.size, cu.resolution_u = body, 1.0, 3
    ob = bpy.data.objects.new("t", cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    v = np.array([(q.co.x, q.co.y) for q in me.vertices], float)
    me.calc_loop_triangles()
    tri = np.array([t.vertices[:] for t in me.loop_triangles])
    bpy.data.objects.remove(ob)
    if not len(v):
        return
    k = size / 0.69
    wide = (v[:, 0].max() + v[:, 0].min()) * k * squeeze
    px, py = x + v[:, 0] * k * squeeze - (wide / 2 if centre else 0), y - v[:, 1] * k
    for t in tri:
        a, b, c = [(px[i], py[i]) for i in t]
        x0, x1, y0, y1 = int(min(a[0], b[0], c[0])), int(max(a[0], b[0], c[0])) + 2, int(min(a[1], b[1], c[1])), int(max(a[1], b[1], c[1])) + 2
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
        if x1 <= x0 or y1 <= y0:
            continue
        n = 4
        gx, gy = np.meshgrid((np.arange((x1 - x0) * n) + 0.5) / n + x0, (np.arange((y1 - y0) * n) + 0.5) / n + y0)
        s = lambda p, q: (gx - p[0]) * (q[1] - p[1]) - (gy - p[1]) * (q[0] - p[0])
        d1, d2, d3 = s(a, b), s(b, c), s(c, a)
        ins = ((d1 >= 0) & (d2 >= 0) & (d3 >= 0)) | ((d1 <= 0) & (d2 <= 0) & (d3 <= 0))
        cov = ins.reshape(y1 - y0, n, x1 - x0, n).mean((1, 3))
        layer[y0:y1, x0:x1] = np.minimum(layer[y0:y1, x0:x1] + cov * strength, 1.0)


def line(layer, pts, r, strength=1.0):
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        x0, x1, y0, y1 = int(min(ax, bx) - r - 1), int(max(ax, bx) + r + 2), int(min(ay, by) - r - 1), int(max(ay, by) + r + 2)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
        if x1 <= x0 or y1 <= y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        l2 = max((bx - ax) ** 2 + (by - ay) ** 2, 1e-6)
        t = np.clip(((gx - ax) * (bx - ax) + (gy - ay) * (by - ay)) / l2, 0, 1)
        d = np.hypot(gx - ax - t * (bx - ax), gy - ay - t * (by - ay))
        layer[y0:y1, x0:x1] = np.maximum(layer[y0:y1, x0:x1], np.clip(r + 0.5 - d, 0, 1) * strength)


def scrawl(x, y, wide, size, strength=0.95):
    """A line of somebody's quick handwriting: joined arches, tall and long letters among them, on a slant."""
    end = x + wide
    while x < end - size:
        pts, px = [(0.0, 0.0)], 0.0
        for _ in range(int(rng.integers(2, 9))):
            w = rng.uniform(0.26, 0.48)
            kind = rng.random()
            if kind < 0.5:                    # an arch or two: n, m, u, i
                h = rng.uniform(0.30, 0.42)
                pts += [(px + w * 0.35, h), (px + w * 0.62, h * 0.8), (px + w * 0.7, 0.02)]
            elif kind < 0.7:                  # a round one
                h = rng.uniform(0.32, 0.42)
                pts += [(px + w * 0.8, h * 0.9), (px + w * 0.3, h), (px + w * 0.15, h * 0.3), (px + w * 0.5, 0.0), (px + w * 0.85, h * 0.7), (px + w * 0.9, 0.05)]
            elif kind < 0.88:                 # a loop upwards: l, h, k, t
                h = rng.uniform(0.75, 1.0)
                pts += [(px + w * 0.5, h * 0.6), (px + w * 0.75, h), (px + w * 0.45, h * 0.95), (px + w * 0.4, 0.05)]
            else:                             # and one down: g, y, p
                pts += [(px + w * 0.3, 0.36), (px + w * 0.55, 0.05), (px + w * 0.4, -0.45), (px + w * 0.1, -0.35), (px + w * 0.6, 0.02)]
            px += w
            pts.append((px, rng.uniform(0.0, 0.08)))
        p = np.array(pts)
        fine = []
        for k in range(len(p) - 1):
            a, b, c, d = p[max(k - 1, 0)], p[k], p[k + 1], p[min(k + 2, len(p) - 1)]
            for t in np.linspace(0, 1, 5)[:-1]:
                fine.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
        q = np.array(fine)
        if x + px * size > end:
            break
        line(hand, list(zip(x + (q[:, 0] + 0.28 * q[:, 1]) * size, y - q[:, 1] * size)), size * 0.038 + 0.22, strength * rng.uniform(0.75, 1.0))
        x += px * size + size * rng.uniform(0.28, 0.5)


def height_chart(x0, x1, y0, y1):
    ppm = (y1 - y0) / 1.58                          # printed for 0.52 m to 2.10 m
    at = lambda m: y0 + (2.10 - m) * ppm
    for cm in range(54, 210):
        y = at(cm / 100)
        ln = 78 if cm % 10 == 0 else (46 if cm % 5 == 0 else 26)
        line(ink, [(x0 + 12, y), (x0 + 12 + ln, y)], 1.3 if cm % 10 == 0 else 0.55, 0.95)
        if cm % 10 == 0:
            text(ink, str(cm), x0 + 100, y + 14, 29, False, 0.92)
    line(ink, [(x0 + 12, y0 + 6), (x0 + 12, y1 - 6)], 1.4, 0.95)
    # One child, year after year. A clinic's pencil: a dash and a date nobody can read now.
    for m, tag in ((0.86, 1), (0.94, 1), (1.02, 1), (1.09, 1), (1.15, 1), (1.20, 1)):
        y = at(m) + rng.uniform(-1, 1)
        line(hand, [(x0 + 60, y), (x0 + 98, y + rng.uniform(-1.5, 1.5))], 1.1, 0.95)
        scrawl(x0 + 150, y + 5, 40, 13, 0.8)


def eye_chart(x0, x1, y0, y1):
    c = (x0 + x1) / 2
    y = y0 + 96
    for row, size in (("E", 74), ("H P", 56), ("T N Z", 43), ("L C D F", 32), ("P E O H T", 25), ("F D N Z C L", 19), ("O H T E P D N", 14), ("Z L F C O P H T", 10)):
        text(ink, row, c, y, size, True, 0.97)
        y += size * 0.55 + 36
    line(ink, [(x0 + 30, y - 58), (x1 - 30, y - 58)], 1.2, 0.8)


def ledger(x0, x1, y0, y1, seed, until):
    for k in range(17):
        y = y0 + 44 + k * 21
        line(red if k == 0 else ink, [(x0 + 8, y), (x1 - 8, y)], 0.45, 0.4)
    for f in (0.13, 0.62, 0.8):
        line(red, [(x0 + (x1 - x0) * f, y0 + 14), (x0 + (x1 - x0) * f, y1 - 10)], 0.45, 0.6)
    for k in range(until):                          # the day stops half way down the page
        y = y0 + 60 + k * 21
        scrawl(x0 + 10, y, 18, 10)
        scrawl(x0 + 44, y, rng.uniform(70, 125), 12)
        scrawl(x0 + 184, y, rng.uniform(20, 40), 11)
        if rng.random() < 0.8:
            scrawl(x0 + 236, y, rng.uniform(18, 40), 11)


def form(x0, x1, y0, y1, rows):
    text(ink, "DISTRICT CLINIC 4", x0 + 14, y0 + 26, 11, False, 0.85)
    line(ink, [(x0 + 12, y0 + 34), (x1 - 12, y0 + 34)], 0.9, 0.8)
    for k in range(rows):
        y = y0 + 58 + k * 26
        if y > y1 - 14:
            break
        text(ink, ["NAME", "AGE", "HEIGHT", "WEIGHT", "SEEN BY", "NOTES", "", "", "", "", "", ""][k % 12], x0 + 14, y, 6.5, False, 0.75)
        line(ink, [(x0 + 66, y + 2), (x1 - 14, y + 2)], 0.45, 0.55)
        if k not in (4, 9):
            scrawl(x0 + 72, y - 1, rng.uniform(60, x1 - x0 - 100), 11)


def labels():
    for k, name in enumerate(("TINCT. IODI", "SPIRITUS", "AQ. DEST.", "AC. BORIC", "GLYCER.", "CHLOROF.")):
        x0, y0 = int((0.7832 + 0.1 * (k % 2)) * W), int((0.33 + 0.045 * (k // 2)) * H)
        x1, y1 = x0 + 94, y0 + 87
        for r in (4, 7):
            line(ink, [(x0 + r, y0 + r), (x1 - r, y0 + r), (x1 - r, y1 - r), (x0 + r, y1 - r), (x0 + r, y0 + r)], 0.5 if r == 7 else 0.9, 0.85)
        text(ink, name, (x0 + x1) / 2, y0 + 36, 10, True, 0.95, 0.92)
        scrawl(x0 + 18, y0 + 58, 56, 11)
        line(ink, [(x0 + 16, y0 + 66), (x1 - 16, y0 + 66)], 0.4, 0.5)


px = lambda r: (int(r[0] * W), int(r[2] * W), int(r[1] * H), int(r[3] * H))
from exam_furniture import SHEETS                  # noqa: E402
height_chart(*px(SHEETS["chart"]))
eye_chart(*px(SHEETS["eyes"]))
ledger(*px(SHEETS["left"]), 1, 15)
ledger(*px(SHEETS["right"]), 2, 7)
form(*px(SHEETS["form"]), 12)
form(*px(SHEETS["card"]), 8)
labels()

gx, gy = np.meshgrid(np.arange(W) / 1024.0, np.arange(H) / 1024.0)
fold = lambda a, lo, hi: np.clip((a - lo) / (hi - lo), 0, 1)
big, mid, fine = field(gx, gy, 5.0, 1, 4), field(gx, gy, 21.0, 2, 4), field(gx, gy, 130.0, 3, 3)
img *= (1.0 + 0.10 * mid + 0.07 * fine)[..., None]
print("ink", ink.mean(), "hand", hand.mean())
faded = np.clip(0.95 - 0.35 * fold(big, 0.0, 0.8), 0.3, 1)[..., None]
img = img * (1 - ink[..., None] * faded * (1 - np.array([0.055, 0.05, 0.045])))
img = img * (1 - red[..., None] * faded * (1 - np.array([0.42, 0.1, 0.07])))
img = img * (1 - hand[..., None] * faded * (1 - np.array([0.045, 0.045, 0.085])))
# Damp: tide marks one inside the other, foxing, mould, dirt off fingers.
for lev, dark in ((0.05, 0.30), (0.32, 0.22), (0.6, 0.25)):
    f = big + 0.35 * mid
    ringed = np.exp(-((f - lev) / 0.035) ** 2) * 0.55 + fold(f, lev, lev + 0.05) * 0.5
    img *= 1 - (ringed * dark)[..., None] * np.array([0.55, 0.85, 1.25])
fox = fold(field(gx, gy, 60.0, 7, 2), 0.95, 1.35)
img *= 1 - fox[..., None] * np.array([0.35, 0.6, 0.8])
mould = fold(field(gx, gy, 9.0, 9, 5), 0.55, 0.95) * fold(field(gx, gy, 95.0, 11, 2), 0.1, 0.6)
img *= 1 - mould[..., None] * np.array([0.72, 0.7, 0.72])
crease = np.exp(-(np.abs(field(gx, gy, 7.0, 13, 2)) / 0.02) ** 2)
img *= 1 - 0.16 * crease[..., None]
img = np.clip(img, 0.01, 0.9)
out = np.where(img < 0.0031308, img * 12.92, 1.055 * img ** (1 / 2.4) - 0.055)
out = (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)
raw = b"".join(b"\0" + out[i].tobytes() for i in range(H))
chunk = lambda tag, data: struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "paper.png"), "wb") as fh:
    fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 8)) + chunk(b"IEND", b""))
print("paper.png", os.path.getsize(os.path.join(OUT, "paper.png")) // 1024, "KB")
