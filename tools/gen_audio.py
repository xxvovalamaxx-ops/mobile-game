#!/usr/bin/env python3
"""Synthesize every placeholder sound in assets/audio.

Nothing here is a recording and nothing is AI-generated: each clip is plain
maths (noise, sines, filters) so the build can be judged before real foley is
recorded. Replace any file with a recording of the same name and the game
picks it up.

    python tools/gen_audio.py

Needs only numpy.
"""
import os
import wave

import numpy as np

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "audio")
rng = np.random.default_rng(1000)


# ---------------------------------------------------------------- helpers

def N(seconds, sr=SR):
    """Seconds to a whole number of samples (rounded the same way everywhere)."""
    return int(round(seconds * sr))


def secs(n, sr=SR):
    return np.arange(int(n)) / sr


def norm(x, peak=0.9):
    m = np.max(np.abs(x))
    return x * (peak / m) if m > 1e-9 else x


def band_gain(f, lo, hi, slope=6.0):
    """Smooth band-pass gain curve (slope: steepness of the skirts)."""
    f = np.maximum(f, 1e-6)
    g = 1.0 / (1.0 + (lo / f) ** slope) if lo > 0 else np.ones_like(f)
    g = g / (1.0 + (f / hi) ** slope) if hi > 0 else g
    return g


def shaped_noise(seconds, lo, hi, sr=SR, slope=6.0, tilt=0.0):
    """Noise with a chosen spectrum, built in the frequency domain.

    Because it is made with an inverse FFT the result is exactly periodic, so
    it loops with no seam.
    """
    n = N(seconds, sr)
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1.0 / sr)
    g = band_gain(f, lo, hi, slope)
    if tilt != 0.0:
        g = g * np.maximum(f, 20.0) ** tilt
    return norm(np.fft.irfft(spec * g, n), 1.0)


def decay(n, t60, sr=SR):
    """Exponential decay envelope that falls 60 dB in t60 seconds."""
    return np.exp(-6.91 * secs(n, sr) / t60)


def attack(x, seconds, sr=SR):
    n = min(len(x), max(1, N(seconds, sr)))
    x = x.copy()
    x[:n] *= np.linspace(0.0, 1.0, n)
    return x


def release(x, seconds, sr=SR):
    n = min(len(x), max(1, N(seconds, sr)))
    x = x.copy()
    x[-n:] *= np.linspace(1.0, 0.0, n)
    return x


def place(buf, x, at, sr=SR, gain=1.0):
    i = N(at, sr)
    j = min(len(buf), i + len(x))
    if j > i:
        buf[i:j] += x[: j - i] * gain


def place_wrapped(buf, x, at, sr=SR, gain=1.0):
    """Add x into a loop buffer, wrapping around the end."""
    i = N(at, sr) % len(buf)
    idx = (i + np.arange(len(x))) % len(buf)
    np.add.at(buf, idx, x * gain)


def resonator(x, freq, q, sr=SR):
    """State-variable band-pass. `freq` may be a number or a per-sample array."""
    n = len(x)
    f = np.broadcast_to(np.asarray(freq, dtype=float), (n,))
    coef = 2.0 * np.sin(np.pi * np.minimum(f, sr * 0.22) / sr)
    damp = 1.0 / q
    out = np.empty(n)
    low = 0.0
    bnd = 0.0
    for i in range(n):
        low += coef[i] * bnd
        high = x[i] - low - damp * bnd
        bnd += coef[i] * high
        out[i] = bnd
    return out


def smooth_random(n, rate_hz, sr=SR):
    """A slow random curve in -1..1 that is periodic over n samples."""
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1.0 / sr)
    spec *= np.exp(-((f / rate_hz) ** 2))
    spec[0] = 0.0
    return norm(np.fft.irfft(spec, n), 1.0)


def click(freq, t60, sr=SR, bright=0.5):
    n = N(t60 * 1.2, sr)
    t = secs(n, sr)
    body = np.sin(2 * np.pi * freq * t) + 0.5 * np.sin(2 * np.pi * freq * 2.31 * t)
    tick = rng.standard_normal(n) * decay(n, 0.004, sr) * bright
    return (body * decay(n, t60, sr) + tick) * 0.7


def save(name, x, sr=SR, peak=0.85):
    x = norm(np.asarray(x, dtype=float), peak)
    pcm = np.clip(x * 32767.0, -32768, 32767).astype("<i2")
    path = os.path.join(OUT, name + ".wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    print("%-18s %5.2fs  %6.1f kB" % (name, len(x) / sr, os.path.getsize(path) / 1024.0))


# ---------------------------------------------------------------- footsteps

def step_tile():
    n = N(0.22)
    thump = shaped_noise(0.22, 55, 190) * decay(n, 0.09)
    scuff = shaped_noise(0.22, 900, 3200) * decay(n, 0.05) * 0.25
    grit = shaped_noise(0.22, 3000, 9000) * decay(n, 0.03) * 0.08
    return attack(thump + scuff + grit, 0.002)


def step_leaves():
    n = N(0.36)
    out = np.zeros(n)
    for _ in range(26):
        g = int(rng.uniform(0.004, 0.02) * SR)
        grain = shaped_noise(g / SR, rng.uniform(1800, 4000), 11000)[:g] * decay(g, rng.uniform(0.006, 0.02))
        place(out, grain, rng.uniform(0.0, 0.22) ** 1.3, gain=rng.uniform(0.3, 1.0))
    thump = shaped_noise(0.36, 60, 160) * decay(n, 0.08) * 0.35
    return attack(out + thump, 0.003)


def step_glass():
    n = N(0.42)
    out = np.zeros(n)
    for _ in range(22):
        f = rng.uniform(2800, 9500)
        ping = click(f, rng.uniform(0.02, 0.09), bright=1.2)
        place(out, ping, rng.uniform(0.0, 0.2) ** 1.4, gain=rng.uniform(0.2, 1.0))
    crunch = shaped_noise(0.42, 2500, 12000) * decay(n, 0.06) * 0.8
    thump = shaped_noise(0.42, 60, 170) * decay(n, 0.08) * 0.4
    return attack(out * 0.5 + crunch + thump, 0.002)


def step_water():
    n = N(0.5)
    t = secs(n)
    splash = shaped_noise(0.5, 350, 3800) * decay(n, 0.16)
    swirl = shaped_noise(0.5, 1500, 7000) * decay(n, 0.3) * 0.25 * (0.5 + 0.5 * np.sin(2 * np.pi * 14 * t))
    out = splash + swirl
    for _ in range(5):
        f0 = rng.uniform(500, 1300)
        m = N(0.05)
        tt = secs(m)
        blip = np.sin(2 * np.pi * (f0 * tt + f0 * 6.0 * tt * tt)) * decay(m, 0.04)
        place(out, blip, rng.uniform(0.04, 0.3), gain=0.3)
    thump = shaped_noise(0.5, 55, 150) * decay(n, 0.08) * 0.5
    return attack(out + thump, 0.004)


def hunter_step():
    n = N(0.3)
    t = secs(n)
    thump = np.sin(2 * np.pi * (62 * t - 55 * t * t)) * decay(n, 0.13)
    slap = shaped_noise(0.3, 380, 1700) * decay(n, 0.045) * 0.55
    drag = attack(shaped_noise(0.3, 900, 4000), 0.08) * decay(n, 0.25) * 0.12
    return attack(thump + slap + drag, 0.003)


# ---------------------------------------------------------------- doors

def stick_slip(seconds, rate_lo, rate_hi, rate_wobble_hz):
    """Irregular pulse train: what a dry hinge does."""
    n = N(seconds)
    rate = rate_lo + (rate_hi - rate_lo) * (0.5 + 0.5 * smooth_random(n, rate_wobble_hz))
    phase = np.cumsum(rate / SR)
    phase += smooth_random(n, 9.0) * 0.6
    saw = (phase % 1.0) - 0.5
    pulses = np.diff(np.floor(phase), prepend=np.floor(phase[0]))
    return saw * 0.6 + pulses * 3.0, rate


def creak_loop():
    seconds = 2.6
    n = N(seconds)
    src, _ = stick_slip(seconds, 16, 58, 0.9)
    wob = smooth_random(n, 0.7)
    out = resonator(src, 640 * (1.0 + 0.12 * wob), 14.0)
    out += resonator(src, 1130 * (1.0 + 0.16 * wob), 18.0) * 0.6
    out += resonator(src, 1980 * (1.0 + 0.1 * wob), 22.0) * 0.3
    out *= 0.65 + 0.35 * smooth_random(n, 1.6)
    return crossfade_loop(out, 0.25)


def screech_loop():
    seconds = 2.4
    n = N(seconds)
    src, _ = stick_slip(seconds, 70, 190, 1.3)
    wob = smooth_random(n, 1.1)
    out = resonator(src, 1750 * (1.0 + 0.09 * wob), 30.0)
    out += resonator(src, 2720 * (1.0 + 0.13 * wob), 34.0) * 0.8
    out += resonator(src, 4100 * (1.0 + 0.07 * wob), 26.0) * 0.5
    out += resonator(src, 410 * (1.0 + 0.2 * wob), 6.0) * 0.5
    out = np.tanh(norm(out, 1.0) * 2.4)
    out *= 0.7 + 0.3 * smooth_random(n, 2.2)
    return crossfade_loop(out, 0.2)


def slide_loop():
    seconds = 2.0
    n = N(seconds)
    scrape = shaped_noise(seconds, 260, 1700, slope=4.0)
    flutter = 0.6 + 0.4 * smooth_random(n, 11.0)
    rumble = shaped_noise(seconds, 60, 220) * 0.6
    return scrape * flutter + rumble


def crossfade_loop(x, fade_s):
    """Make a non-periodic signal loop by folding its tail into its head."""
    f = N(fade_s)
    head = x[:f].copy()
    tail = x[-f:].copy()
    ramp = np.linspace(0.0, 1.0, f)
    out = x[: len(x) - f].copy()
    out[:f] = head * ramp + tail * (1.0 - ramp)
    return out


def thud():
    n = N(0.55)
    t = secs(n)
    boom = np.sin(2 * np.pi * (78 * t - 40 * t * t)) * decay(n, 0.3)
    knock = shaped_noise(0.55, 180, 900) * decay(n, 0.06) * 0.7
    rattle = shaped_noise(0.55, 1500, 5000) * decay(n, 0.12) * 0.12
    return attack(boom + knock + rattle, 0.002)


def latch():
    n = N(0.16)
    out = np.zeros(n)
    place(out, click(2600, 0.02, bright=1.5), 0.0)
    place(out, click(1500, 0.04, bright=1.0), 0.045, gain=0.8)
    return out


def rattle():
    n = N(0.75)
    out = np.zeros(n)
    at = 0.0
    while at < 0.55:
        place(out, click(rng.uniform(1300, 2500), rng.uniform(0.02, 0.05), bright=1.2), at, gain=rng.uniform(0.5, 1.0))
        place(out, shaped_noise(0.05, 120, 500) * decay(N(0.05), 0.03), at, gain=0.5)
        at += rng.uniform(0.04, 0.11)
    return out


def unlock():
    n = N(0.9)
    out = np.zeros(n)
    for i in range(5):
        place(out, click(rng.uniform(3200, 5200), 0.012, bright=1.4), 0.03 + i * 0.045, gain=0.45)
    place(out, click(900, 0.09, bright=1.0), 0.36)
    place(out, shaped_noise(0.2, 90, 400) * decay(N(0.2), 0.1), 0.36, gain=1.2)
    return out


def pop():
    n = N(0.8)
    t = secs(n)
    boom = np.sin(2 * np.pi * (95 * t - 60 * t * t)) * decay(n, 0.22)
    crack = shaped_noise(0.8, 700, 6000) * decay(n, 0.035) * 1.3
    ring = (np.sin(2 * np.pi * 512 * t) + 0.6 * np.sin(2 * np.pi * 1187 * t) + 0.4 * np.sin(2 * np.pi * 1930 * t)) * decay(n, 0.5) * 0.3
    suck = attack(shaped_noise(0.8, 300, 1500), 0.01) * decay(n, 0.12) * 0.4
    return attack(boom + crack + ring + suck, 0.001)


# ---------------------------------------------------------------- the one who stayed

def hum_loop():
    """A closed-mouth hum: a few notes of a tune it no longer remembers."""
    sr = 22050
    seconds = 11.0
    n = N(seconds, sr)
    t = secs(n, sr)
    # (start, end, semitones above the root). Gaps between notes are breaths.
    notes = [(0.3, 1.9, 0), (2.1, 3.0, 3), (3.1, 4.6, 2), (5.6, 6.6, 0), (6.7, 7.4, -2), (7.5, 9.6, 0)]
    root = 104.0
    pitch = np.full(n, root)
    amp = np.zeros(n)
    for a, b, st in notes:
        i, j = N(a, sr), N(b, sr)
        pitch[i:] = root * 2 ** (st / 12.0)
        e = np.ones(j - i)
        e = release(attack(e, 0.22, sr), 0.35, sr)
        amp[i:j] = np.maximum(amp[i:j], e)
    # Glide between notes instead of stepping.
    k = N(0.09, sr)
    pitch = np.convolve(np.pad(pitch, k, mode="edge"), np.ones(k) / k, mode="same")[k:-k]
    pitch *= 1.0 + 0.006 * np.sin(2 * np.pi * 4.6 * t) + 0.004 * smooth_random(n, 1.5, sr)
    phase = 2 * np.pi * np.cumsum(pitch / sr)
    voice = np.zeros(n)
    for h, g in [(1, 1.0), (2, 0.5), (3, 0.22), (4, 0.1), (5, 0.05)]:
        voice += g * np.sin(h * phase + rng.uniform(0, 6.28))
    voice *= amp * (0.85 + 0.15 * smooth_random(n, 3.0, sr))
    air = shaped_noise(seconds, 300, 1800, sr) * 0.035 * (0.3 + amp)
    return voice + air


def nails_loop():
    seconds = 3.0
    n = N(seconds)
    scratch = shaped_noise(seconds, 2400, 9000, slope=4.0)
    grain = np.abs(smooth_random(n, 60.0)) ** 1.5
    press = 0.45 + 0.55 * (0.5 + 0.5 * smooth_random(n, 0.8))
    out = scratch * grain * press
    for _ in range(9):
        place_wrapped(out, click(rng.uniform(2500, 6000), 0.01, bright=1.5), rng.uniform(0, seconds), gain=0.35)
    return out


def breath_loop():
    sr = 22050
    seconds = 3.4
    n = N(seconds, sr)
    t = secs(n, sr)
    cycle = (t / seconds) % 1.0
    inhale = np.clip(np.sin(np.pi * np.clip(cycle / 0.38, 0, 1)), 0, 1) ** 1.5
    exhale = np.clip(np.sin(np.pi * np.clip((cycle - 0.45) / 0.5, 0, 1)), 0, 1) ** 1.2
    hi = shaped_noise(seconds, 900, 3600, sr, slope=4.0)
    lo = shaped_noise(seconds, 350, 1500, sr, slope=4.0)
    rasp = 0.75 + 0.25 * np.sign(np.sin(2 * np.pi * 31 * t + 3 * smooth_random(n, 4.0, sr)))
    return hi * inhale * 0.7 + lo * exhale * rasp


def shriek():
    n = N(1.15)
    t = secs(n)
    f = 520 + 900 * np.clip(t / 0.22, 0, 1) ** 0.6 - 260 * np.clip((t - 0.5) / 0.65, 0, 1)
    f *= 1.0 + 0.03 * np.sin(2 * np.pi * 37 * t) + 0.02 * smooth_random(n, 20.0)
    phase = 2 * np.pi * np.cumsum(f / SR)
    tone = np.sin(phase + 1.8 * np.sin(phase * 0.5)) + 0.5 * np.sin(2.0 * phase + 0.7 * np.sin(phase * 1.5))
    rough = shaped_noise(1.15, 1200, 6500) * 0.55
    env = attack(np.ones(n), 0.025) * decay(n, 1.5)
    out = np.tanh((tone + rough) * 1.6) * env
    return release(out, 0.2)


def stun():
    n = N(1.5)
    t = secs(n)
    f = 880 - 560 * np.clip(t / 1.3, 0, 1) ** 0.7
    f *= 1.0 + 0.06 * np.sin(2 * np.pi * 23 * t)
    phase = 2 * np.pi * np.cumsum(f / SR)
    tone = np.sin(phase + 2.2 * np.sin(phase * 0.5))
    choke = 0.55 + 0.45 * np.sign(np.sin(2 * np.pi * 19 * t + 4 * smooth_random(n, 3.0)))
    rough = shaped_noise(1.5, 700, 4200) * 0.6
    env = attack(np.ones(n), 0.015) * decay(n, 1.7)
    return release(np.tanh((tone * choke + rough) * 1.4) * env, 0.25)


# ---------------------------------------------------------------- body and hands

def heartbeat():
    sr = 22050
    n = N(0.3, sr)
    t = secs(n, sr)
    beat = np.sin(2 * np.pi * (64 * t - 70 * t * t)) * decay(n, 0.2, sr)
    skin = shaped_noise(0.3, 40, 140, sr) * decay(n, 0.1, sr) * 0.3
    return release(attack(beat + skin, 0.006, sr), 0.05, sr)


def flashlight_click():
    n = N(0.09)
    out = np.zeros(n)
    place(out, click(3400, 0.012, bright=1.6), 0.0)
    place(out, click(1250, 0.03, bright=0.6), 0.004, gain=0.6)
    return out


def pickup():
    n = N(0.26)
    rustle = shaped_noise(0.26, 1400, 7000, slope=4.0) * attack(np.ones(n), 0.05) * decay(n, 0.22) * (0.5 + 0.5 * np.abs(smooth_random(n, 40.0)))
    tick = np.zeros(n)
    place(tick, click(1700, 0.02, bright=0.8), 0.11, gain=0.5)
    return rustle + tick


def whoosh():
    n = N(0.38)
    t = secs(n)
    src = rng.standard_normal(n)
    sweep = 500 + 2600 * np.sin(np.pi * np.clip(t / 0.38, 0, 1)) ** 2
    out = resonator(src, sweep, 2.5)
    return out * np.sin(np.pi * np.clip(t / 0.38, 0, 1)) ** 1.5


def caught():
    n = N(2.6)
    t = secs(n)
    boom = np.sin(2 * np.pi * (58 * t - 14 * t * t)) * decay(n, 1.1)
    hit = shaped_noise(2.6, 90, 1800) * decay(n, 0.12) * 1.2
    rush = shaped_noise(2.6, 500, 5000) * decay(n, 0.5) * 0.5
    ring = (np.sin(2 * np.pi * 3620 * t) + 0.5 * np.sin(2 * np.pi * 3655 * t)) * attack(np.ones(n), 0.25) * decay(n, 3.2) * 0.2
    return release(attack(boom + hit + rush + ring, 0.001), 0.5)


def drip():
    n = N(0.32)
    out = np.zeros(n)
    m = N(0.09)
    tt = secs(m)
    blip = np.sin(2 * np.pi * (760 * tt + 5200 * tt * tt)) * decay(m, 0.07)
    place(out, attack(blip, 0.002), 0.0)
    m2 = N(0.05)
    t2 = secs(m2)
    place(out, np.sin(2 * np.pi * (1300 * t2 + 9000 * t2 * t2)) * decay(m2, 0.04), 0.06, gain=0.35)
    place(out, shaped_noise(0.2, 1500, 6000) * decay(N(0.2), 0.05), 0.0, gain=0.12)
    return out


def glass_smash():
    n = N(1.5)
    out = np.zeros(n)
    crack = shaped_noise(1.5, 1200, 14000, slope=4.0) * decay(n, 0.09) * 1.6
    body = shaped_noise(1.5, 200, 900) * decay(n, 0.05) * 0.8
    for _ in range(70):
        f = rng.uniform(2200, 11000)
        ping = click(f, rng.uniform(0.03, 0.22), bright=0.8)
        place(out, ping, rng.uniform(0.0, 1.0) ** 2.2 * 0.9, gain=rng.uniform(0.08, 0.6))
    return attack(out + crack + body, 0.001)


def clunk():
    n = N(0.4)
    t = secs(n)
    body = (np.sin(2 * np.pi * 210 * t) + 0.6 * np.sin(2 * np.pi * 347 * t)) * decay(n, 0.11)
    knock = shaped_noise(0.4, 250, 2400) * decay(n, 0.03) * 0.9
    out = attack(body + knock, 0.001)
    bounce = out[: N(0.2)] * 0.35
    place(out, bounce, 0.17)
    return out


def paper():
    n = N(0.45)
    crinkle = shaped_noise(0.45, 2000, 12000, slope=4.0)
    grains = np.abs(smooth_random(n, 55.0)) ** 2.5
    env = attack(np.ones(n), 0.04) * decay(n, 0.5)
    return crinkle * grains * env


# ---------------------------------------------------------------- ambience

def room_tone_loop():
    """What an empty building sounds like: pressure, and air moving somewhere."""
    sr = 22050
    seconds = 12.0
    n = N(seconds, sr)
    rumble = shaped_noise(seconds, 28, 95, sr) * (0.7 + 0.3 * smooth_random(n, 0.25, sr))
    air = shaped_noise(seconds, 200, 900, sr, slope=2.0) * 0.1 * (0.6 + 0.4 * smooth_random(n, 0.15, sr))
    hiss = shaped_noise(seconds, 2500, 8000, sr, slope=2.0) * 0.012
    t = secs(n, sr)
    # A faint beating tone, as if the structure itself were holding a note.
    tone = (np.sin(2 * np.pi * 57.0 * t) + np.sin(2 * np.pi * 57.5 * t)) * 0.06
    return rumble + air + hiss + tone


def outside_loop():
    """Wind through a lot of leaves, and a few birds that do not care."""
    sr = 32000
    seconds = 16.0
    n = N(seconds, sr)
    gust = 0.45 + 0.55 * (0.5 + 0.5 * smooth_random(n, 0.18, sr))
    leaves = shaped_noise(seconds, 1800, 9000, sr, slope=2.0) * gust ** 1.6
    wind = shaped_noise(seconds, 120, 700, sr, slope=2.0) * (0.5 + 0.5 * smooth_random(n, 0.1, sr)) * 0.8
    out = leaves * 0.55 + wind
    for _ in range(11):
        at = rng.uniform(0.3, seconds - 1.2)
        f0 = rng.uniform(2300, 4600)
        reps = rng.integers(2, 6)
        gain = rng.uniform(0.03, 0.12)
        for r in range(reps):
            m = int(rng.uniform(0.05, 0.11) * sr)
            tt = secs(m, sr)
            bend = rng.uniform(-9000, 9000)
            chirp = np.sin(2 * np.pi * (f0 * tt + bend * tt * tt)) * np.sin(np.pi * tt / tt[-1]) ** 2
            place(out, chirp, at + r * rng.uniform(0.1, 0.16), sr, gain)
    return out


# ---------------------------------------------------------------- loose things

def tin():
    """An empty can knocked over on tile: thin, bright, with a short rattle."""
    n = N(0.55)
    out = np.zeros(n)
    for at, g in ((0.0, 1.0), (0.11, 0.55), (0.19, 0.35), (0.25, 0.2)):
        f = rng.uniform(1700, 2300)
        ping = click(f, 0.09, bright=0.9)
        ping2 = click(f * 2.76, 0.05, bright=0.3)
        place(out, ping, at, gain=g)
        place(out, ping2, at, gain=g * 0.5)
    place(out, shaped_noise(0.3, 2500, 9000) * decay(N(0.3), 0.04), 0.0, gain=0.5)
    return attack(out, 0.0008)


def clink():
    """Glass against tile, not breaking."""
    n = N(0.5)
    out = np.zeros(n)
    for at, g in ((0.0, 1.0), (0.14, 0.4), (0.22, 0.22)):
        f = rng.uniform(3100, 3900)
        place(out, click(f, 0.16, bright=0.5), at, gain=g)
        place(out, click(f * 1.52, 0.1, bright=0.2), at, gain=g * 0.4)
    return attack(out, 0.0008)


def knock():
    """Furniture bumped: a hollow wooden knock."""
    n = N(0.3)
    t = secs(n)
    body = (np.sin(2 * np.pi * 140 * t) + 0.7 * np.sin(2 * np.pi * 265 * t) + 0.3 * np.sin(2 * np.pi * 610 * t)) * decay(n, 0.07)
    tap = shaped_noise(0.3, 300, 3200) * decay(n, 0.02)
    return attack(body + tap * 0.8, 0.001)


def scrape():
    """Chair legs dragged a hand's width across tile."""
    n = N(0.5)
    grit = shaped_noise(0.5, 500, 5200, slope=4.0)
    chatter = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 46.0 * secs(n) + smooth_random(n, 7.0) * 2.0))
    tone = norm(resonator(grit * chatter, 780, 5.0), 1.0)
    env = release(attack(np.ones(n), 0.03), 0.2)
    return (grit * chatter * 0.4 + tone * 0.8) * env


# ---------------------------------------------------------------- the building

def settle():
    """The building shifting: a slow timber groan, then a tick or two."""
    seconds = 2.8
    n = N(seconds)
    src, _ = stick_slip(seconds, 7, 26, 0.5)
    wob = smooth_random(n, 0.5)
    groan = resonator(src, 190 * (1.0 + 0.1 * wob), 9.0) + resonator(src, 420 * (1.0 + 0.14 * wob), 12.0) * 0.5
    env = np.sin(np.pi * np.clip(secs(n) / 2.0, 0.0, 1.0)) ** 2
    out = norm(groan, 1.0) * env
    for at in (2.05, 2.3):
        place(out, click(rng.uniform(900, 1400), 0.03, bright=1.2), at + rng.uniform(0.0, 0.2), gain=0.35)
    return out


def gust():
    """Wind finding its way through the building."""
    sr = 22050
    seconds = 5.0
    n = N(seconds, sr)
    swell = np.sin(np.pi * secs(n, sr) / seconds) ** 2 * (0.7 + 0.3 * smooth_random(n, 0.8, sr))
    low = shaped_noise(seconds, 90, 520, sr, slope=2.0)
    whistle = norm(resonator(shaped_noise(seconds, 400, 2400, sr), 760 * (1.0 + 0.2 * smooth_random(n, 0.4, sr)), 9.0, sr), 1.0)
    return (low + whistle * 0.35) * swell


def rustle():
    """Something small moving through dry leaves."""
    n = N(0.9)
    crinkle = shaped_noise(0.9, 1800, 11000, slope=3.0)
    grains = np.abs(smooth_random(n, 38.0)) ** 2.2
    env = np.sin(np.pi * secs(n) / 0.9) ** 1.5
    return crinkle * grains * env


CLIPS = [
    ("step_tile", step_tile, SR), ("step_leaves", step_leaves, SR), ("step_glass", step_glass, SR),
    ("step_water", step_water, SR), ("hunter_step", hunter_step, SR),
    ("creak_loop", creak_loop, SR), ("thud", thud, SR), ("latch", latch, SR), ("rattle", rattle, SR),
    ("unlock", unlock, SR), ("screech_loop", screech_loop, SR), ("pop", pop, SR), ("slide_loop", slide_loop, SR),
    ("hum_loop", hum_loop, 22050), ("nails_loop", nails_loop, SR), ("breath_loop", breath_loop, 22050),
    ("shriek", shriek, SR), ("stun", stun, SR),
    ("heartbeat", heartbeat, 22050), ("flashlight_click", flashlight_click, SR), ("pickup", pickup, SR),
    ("whoosh", whoosh, SR), ("caught", caught, SR), ("drip", drip, SR),
    ("room_tone_loop", room_tone_loop, 22050), ("outside_loop", outside_loop, 32000),
    ("glass_smash", glass_smash, SR), ("clunk", clunk, SR), ("paper", paper, SR),
    ("tin", tin, SR), ("clink", clink, SR), ("knock", knock, SR), ("scrape", scrape, SR),
    ("settle", settle, SR), ("gust", gust, 22050), ("rustle", rustle, SR),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, fn, sr in CLIPS:
        save(name, fn(), sr)


if __name__ == "__main__":
    main()
