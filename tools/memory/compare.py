#!/usr/bin/env python3
"""Is the picture the same? Two folders of pictures with the same names, one line each:

    python tools/memory/compare.py FULL OTHER [--worst=DIR]        (numpy and ffmpeg)

  same    share of dots that are equal to the last bit
  most    largest difference of one dot, of 255
  block   largest mean difference of an 8 x 8 block, of 255: what an eye finds first
  ssim    mean, and the worst 8 x 8 window
  flip    mean, and the worst block, 0 to 1: how much a person sees when the two take turns on the screen (Andersson and others,
          "FLIP: A Difference Evaluator for Alternating Images", 2020; 67 dots per degree)
--worst writes the four worst places of each pair side by side, enlarged three times.
"""
import glob
import os
import subprocess
import sys

import numpy as np


def read(path):
    size = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip().split(",")
    w, h = int(size[0]), int(size[1])
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 3)


def write(path, img):
    h, w = img.shape[:2]
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, h), "-i", "-", path], input=img.astype(np.uint8).tobytes())


def line(a, k, axis):
    r = len(k) // 2
    a = np.pad(a, [(r, r) if i == axis else (0, 0) for i in range(a.ndim)], mode="edge")
    n = a.shape[axis] - 2 * r
    return sum(np.take(a, np.arange(i, i + n), axis) * k[i] for i in range(len(k)))


WHITE = np.array([0.950428545, 1.0, 1.088900371])
TO_XYZ = np.array([[0.4123907993, 0.3575843394, 0.1804807884], [0.2126390059, 0.7151686788, 0.0721923154], [0.0193308187, 0.1191947798, 0.9505321522]])


def lab(xyz):
    t = xyz / WHITE
    d = 6 / 29
    f = np.where(t > d ** 3, np.cbrt(np.maximum(t, 0)), t / (3 * d * d) + 4 / 29)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def hunt(c):
    return np.stack([c[..., 0], 0.01 * c[..., 0] * c[..., 1], 0.01 * c[..., 0] * c[..., 2]], -1)


def hyab(a, b):
    return np.abs(a[..., 0] - b[..., 0]) + np.hypot(a[..., 1] - b[..., 1], a[..., 2] - b[..., 2])


def flip(a, b, ppd=67.0):
    lin = [np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4) for x in (a / 255.0, b / 255.0)]
    seen, bright = [], []
    # How fine a pattern the eye still tells apart, for light and for the two pairs of colours: sums of two bells each.
    bells = [[(1.0, 0.0047), (0.0, 1e-5)], [(1.0, 0.0053), (0.0, 1e-5)], [(34.1, 0.04), (13.5, 0.025)]]
    r = int(np.ceil(3 * np.sqrt(0.04 / (2 * np.pi ** 2)) * ppd))
    x = np.arange(-r, r + 1) / ppd
    for l in lin:
        t = (l @ TO_XYZ.T) / WHITE
        opp = np.stack([116 * t[..., 1] - 16, 500 * (t[..., 0] - t[..., 1]), 200 * (t[..., 1] - t[..., 2])], -1)
        bright.append((opp[..., 0] + 16) / 116)
        out = []
        for i in range(3):
            got, whole = 0, 0
            for amp, wide in bells[i]:
                if amp == 0:
                    continue
                k = np.exp(-np.pi ** 2 * x ** 2 / wide)
                weight = amp * np.pi / wide
                got = got + weight * line(line(opp[..., i], k, 0), k, 1)
                whole += weight * k.sum() ** 2
            out.append(got / whole)
        y = (out[0] + 16) / 116
        xyz = np.stack([y + out[1] / 500, y, y - out[2] / 200], -1) * WHITE
        rgb = np.clip(xyz @ np.linalg.inv(TO_XYZ).T, 0, 1)
        seen.append(hunt(lab(rgb @ TO_XYZ.T)))
    far = hyab(hunt(lab(np.array([[0.0, 1.0, 0.0]]) @ TO_XYZ.T)), hunt(lab(np.array([[0.0, 0.0, 1.0]]) @ TO_XYZ.T)))[0] ** 0.7
    d = hyab(*seen) ** 0.7
    d = np.where(d < 0.4 * far, d * 0.95 / (0.4 * far), 0.95 + (d - 0.4 * far) / (far - 0.4 * far) * 0.05)
    # Edges and points that are in one picture only.
    sd = 0.5 * 0.082 * ppd
    r = int(np.ceil(3 * sd))
    x = np.arange(-r, r + 1)
    g = np.exp(-x ** 2 / (2 * sd * sd))
    g0 = g / g.sum()
    g1 = -x * g
    g1 = g1 / g1[g1 > 0].sum()
    g2 = (x ** 2 / sd ** 2 - 1) * g
    g2 = np.where(g2 > 0, g2 / g2[g2 > 0].sum(), g2 / -g2[g2 < 0].sum())
    feel = []
    for k in (g1, g2):
        n = [np.hypot(line(line(y, k, 1), g0, 0), line(line(y, k, 0), g0, 1)) for y in bright]
        feel.append(np.abs(n[0] - n[1]))
    f = np.clip((np.maximum(*feel) / np.sqrt(2)) ** 0.5, 0, 1)
    return np.clip(d, 0, 1) ** (1 - f)


def blocks(d, n=8):
    h, w = d.shape[0] // n * n, d.shape[1] // n * n
    return d[:h, :w].reshape(h // n, n, w // n, n).mean(axis=(1, 3))


def ssim(a, b):
    a, b = (x @ [0.2126, 0.7152, 0.0722] for x in (a.astype(float), b.astype(float)))
    m = [blocks(x) for x in (a, b, a * a, b * b, a * b)]
    va, vb, cov = m[2] - m[0] ** 2, m[3] - m[1] ** 2, m[4] - m[0] * m[1]
    c1, c2 = 6.5025, 58.5225
    return (2 * m[0] * m[1] + c1) * (2 * cov + c2) / ((m[0] ** 2 + m[1] ** 2 + c1) * (va + vb + c2))


def main():
    one, two = sys.argv[1:3]
    to = next((a[8:] for a in sys.argv if a.startswith("--worst=")), "")
    print("%-22s %8s %5s %7s %8s %7s %8s %7s" % ("", "same", "most", "block", "ssim", "worst", "flip", "worst"))
    for f in sorted(glob.glob(os.path.join(one, "*.png"))):
        g = os.path.join(two, os.path.basename(f))
        if not os.path.exists(g):
            continue
        a, b = read(f), read(g)
        d = np.abs(a.astype(int) - b.astype(int))
        s, p = ssim(a, b), flip(a, b)
        b8 = blocks(d.max(axis=2).astype(float))
        print("%-22s %7.3f%% %5d %7.2f %8.5f %7.4f %8.5f %7.4f" % (os.path.basename(f)[:-4], (d.max(axis=2) == 0).mean() * 100, d.max(), b8.max(), s.mean(), s.min(), p.mean(), blocks(p).max()))
        if to:
            os.makedirs(to, exist_ok=True)
            left = b8.copy()
            rows = []
            for _ in range(4):
                y, x = np.unravel_index(np.argmax(left), left.shape)
                left[max(y - 12, 0):y + 13, max(x - 12, 0):x + 13] = 0
                y, x = min(max(y * 8 - 60, 0), a.shape[0] - 128), min(max(x * 8 - 60, 0), a.shape[1] - 200)
                cut = np.concatenate([a[y:y + 128, x:x + 200], np.full((128, 4, 3), 255), b[y:y + 128, x:x + 200]], 1)
                rows.append(np.concatenate([cut, np.full((4, cut.shape[1], 3), 255)], 0))
            write(os.path.join(to, os.path.basename(f)), np.concatenate(rows, 0).repeat(3, 0).repeat(3, 1))


if __name__ == "__main__":
    main()
