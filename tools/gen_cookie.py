#!/usr/bin/env python3
"""Draw the flashlight's beam pattern (a "cookie" the spotlight projects).

Plain maths, like the audio: a hot centre, the dimmer ring a cheap reflector
throws around it, faint ripples, and a slightly uneven edge.

    python3 tools/gen_cookie.py
"""
import os

import numpy as np
from PIL import Image

SIZE = 256
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "textures", "cookie")


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def main():
    rng = np.random.default_rng(7)
    y, x = np.mgrid[0:SIZE, 0:SIZE]
    u = (x + 0.5) / SIZE * 2.0 - 1.0
    v = (y + 0.5) / SIZE * 2.0 - 1.0
    # The reflector is never quite centred.
    r = np.hypot(u - 0.015, v + 0.02)
    ang = np.arctan2(v, u)
    hot = np.exp(-((r / 0.4) ** 2.6))
    corona = 0.42 * (1.0 - smoothstep(0.3, 0.97, r)) ** 1.1
    ripples = 1.0 + 0.07 * np.sin(r * 58.0 + 0.6 * np.sin(ang * 3.0)) * smoothstep(0.35, 0.55, r)
    lobes = 1.0 + 0.05 * np.sin(ang * 5.0 + 1.3) + 0.04 * np.sin(ang * 2.0 - 0.4)
    # Low-frequency unevenness, like a scuffed lens.
    spec = np.fft.fft2(rng.standard_normal((SIZE, SIZE)))
    fx = np.fft.fftfreq(SIZE)[:, None]
    fy = np.fft.fftfreq(SIZE)[None, :]
    smudge = np.real(np.fft.ifft2(spec * np.exp(-(fx ** 2 + fy ** 2) / (2 * 0.012 ** 2))))
    smudge = 1.0 + 0.1 * smudge / np.max(np.abs(smudge))
    edge = 1.0 - smoothstep(0.9, 0.99, r * (1.0 + 0.015 * np.sin(ang * 7.0)))
    img = (hot + corona * ripples * lobes) * smudge * edge
    img = np.clip(img, 0.0, 1.0)
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray((img * 255.0 + 0.5).astype(np.uint8), "L").convert("RGB").save(os.path.join(OUT, "torch_cookie.png"), optimize=True)

    # Slats of daylight through a boarded window.
    h = np.linspace(0.0, 1.0, 64)[:, None] * np.ones((1, 64))
    gaps = np.zeros_like(h)
    for centre, width in ((0.16, 0.05), (0.4, 0.07), (0.63, 0.04), (0.86, 0.06)):
        gaps = np.maximum(gaps, 1.0 - smoothstep(width * 0.5, width * 0.5 + 0.025, np.abs(h - centre)))
    Image.fromarray((gaps * 255.0 + 0.5).astype(np.uint8), "L").convert("RGB").save(os.path.join(OUT, "slats.png"), optimize=True)
    print("cookies written")


if __name__ == "__main__":
    main()
