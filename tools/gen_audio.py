#!/usr/bin/env python3
"""Synthesize every placeholder sound in assets/audio.

Nothing here is a recording and nothing is AI-generated: each clip is plain
maths (noise, sines, filters) so the build can be judged before real foley is
recorded. Replace any file with a recording of the same name and the game
picks it up. Extra takes are numbered: thud.wav, thud_2.wav, thud_3.wav.

    python tools/gen_audio.py              make every placeholder again
    python tools/gen_audio.py thud drip    only these clips
    python tools/gen_audio.py --check      which clips are still placeholders
    python tools/gen_audio.py --force ...  overwrite recordings too

Every file made here carries a mark. A file without it is taken for a recording
and never overwritten, and a clip that has one gets no placeholder takes beside it.

Needs only numpy.
"""
import os
import re
import struct
import sys
import wave
import zlib

import numpy as np

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "audio")
MARK = b"AFTERWARD placeholder"
rng = np.random.default_rng(1000)   # reseeded per take, so one clip never changes another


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


PEAK = {"room_tone_loop": 0.5, "gust": 0.5, "gust_2": 0.5}   # under everything, not over it


def save(name, x, sr=SR):
    peak = PEAK.get(name, 0.85)
    x = norm(np.asarray(x, dtype=float), peak)
    pcm = np.clip(x * 32767.0, -32768, 32767).astype("<i2")
    path = os.path.join(OUT, name + ".wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    note = MARK + b"\0" * (2 - len(MARK) % 2)
    info = b"INFO" + b"ISFT" + struct.pack("<I", len(note)) + note
    with open(path, "r+b") as f:
        f.seek(0, 2)
        f.write(b"LIST" + struct.pack("<I", len(info)) + info)
        size = f.tell()
        f.seek(4)
        f.write(struct.pack("<I", size - 8))
    print("%-18s %5.2fs  %6.1f kB" % (name, len(x) / sr, os.path.getsize(path) / 1024.0))


# ---------------------------------------------------------------- footsteps

def modes(n, freqs, t60, sr=SR):
    """A struck body: a few damped partials, a little different every time."""
    t = secs(n, sr)
    out = np.zeros(n)
    for i, f in enumerate(freqs):
        f = f * rng.uniform(0.93, 1.07)
        out += np.sin(2 * np.pi * f * t + rng.uniform(0, 0.6)) * decay(n, t60 * rng.uniform(0.7, 1.3) / (1 + 0.5 * i), sr) / (1 + 0.7 * i)
    return out


def grains(seconds, count, start, spread, lo, hi, t60=(0.004, 0.016), curve=1.4):
    """Grit, crushed leaf, splinters: many tiny bursts crowding one moment."""
    n = N(seconds)
    out = np.zeros(n)
    for _ in range(count):
        d = rng.uniform(*t60)
        g = max(32, N(d * 1.6))
        grain = shaped_noise(g / SR, rng.uniform(lo, (lo + hi) * 0.5), hi)[:g] * decay(g, d)
        place(out, grain, start + rng.uniform(0.0, 1.0) ** curve * spread, gain=rng.uniform(0.15, 1.0) ** 1.5)
    return out


def boot(seconds, roll, weight=1.0):
    """Heel, then sole: the two halves of every step. Phone speakers give nothing
    under 200 Hz, so the body of the step sits above its weight."""
    n = N(seconds)
    heel = shaped_noise(seconds, 60, 190) * decay(n, rng.uniform(0.06, 0.09)) * weight * 0.5
    heel += shaped_noise(seconds, 190, 700) * decay(n, rng.uniform(0.03, 0.05)) * weight * 0.55
    m = n - N(roll)
    sole = np.zeros(n)
    place(sole, shaped_noise(seconds, 70, 260)[:m] * decay(m, 0.06), roll, gain=0.45 * weight)
    return heel + sole


def step_tile():
    s = 0.36
    n = N(s)
    roll = rng.uniform(0.06, 0.1)
    out = boot(s, roll)
    out += modes(n, [235, 480, 1080], 0.045) * 0.4
    out += shaped_noise(s, 1400, 6500) * decay(n, 0.008) * 0.6
    m = n - N(roll)
    place(out, shaped_noise(s, 700, 3000)[:m] * decay(m, rng.uniform(0.025, 0.045)), roll, gain=0.28)
    out += grains(s, int(rng.integers(9, 20)), 0.015, 0.2, 2600, 9500) * 0.32
    return release(attack(out, 0.0015), 0.05)


def step_leaves():
    s = 0.48
    roll = rng.uniform(0.08, 0.13)
    out = grains(s, 30, 0.0, 0.1, 1500, 11000, (0.005, 0.02))
    out += grains(s, 34, roll, 0.2, 2200, 12000, (0.003, 0.014)) * 0.8
    for _ in range(int(rng.integers(1, 4))):          # a stem or a twig gives way
        place(out, click(rng.uniform(1100, 2600), 0.012, bright=1.6), rng.uniform(0.02, 0.22), gain=rng.uniform(0.3, 0.8))
    return release(attack(out + boot(s, roll) * 0.45, 0.003), 0.06)


def step_glass():
    s = 0.55
    n = N(s)
    roll = rng.uniform(0.07, 0.12)
    out = np.zeros(n)
    for _ in range(int(rng.integers(20, 32))):
        ping = click(rng.uniform(2600, 9800), rng.uniform(0.015, 0.09), bright=1.2)
        place(out, ping, rng.uniform(0.0, 1.0) ** 1.6 * 0.32, gain=rng.uniform(0.12, 0.9))
    out *= 0.45
    out += shaped_noise(s, 2300, 12000) * decay(n, rng.uniform(0.045, 0.075)) * 0.8
    out += grains(s, 40, roll, 0.2, 3200, 14000, (0.002, 0.009)) * 0.7      # the sole grinding it down
    return release(attack(out + boot(s, roll) * 0.5, 0.002), 0.05)


def step_water():
    s = 0.62
    n = N(s)
    slap = shaped_noise(s, 300, 4200) * decay(n, rng.uniform(0.1, 0.17))
    swirl = attack(shaped_noise(s, 900, 6500), 0.05) * decay(n, 0.4) * 0.22 * (0.6 + 0.4 * smooth_random(n, 18.0))
    out = slap + swirl
    for _ in range(int(rng.integers(5, 11))):         # bubbles, then drops falling back
        f0 = rng.uniform(420, 1500)
        m = N(rng.uniform(0.025, 0.06))
        tt = secs(m)
        blip = np.sin(2 * np.pi * (f0 * tt + f0 * rng.uniform(3, 8) * tt * tt)) * decay(m, 0.035)
        place(out, attack(blip, 0.001), rng.uniform(0.05, 0.48), gain=rng.uniform(0.1, 0.4))
    return release(attack(out + boot(s, 0.09) * 0.5, 0.004), 0.08)


def hunter_step():
    """Bare, heavy, and one foot that does not quite leave the floor."""
    s = 0.5
    n = N(s)
    t = secs(n)
    f = rng.uniform(56, 68)
    thump = np.sin(2 * np.pi * (f * t - 50 * t * t)) * decay(n, 0.15) * 0.6
    slap = shaped_noise(s, 260, 1700) * decay(n, rng.uniform(0.035, 0.055)) * 0.8
    out = thump + slap + modes(n, [145, 265, 420], 0.09) * 0.7     # what a floor slab passes on
    d = rng.uniform(0.16, 0.34)                       # the drag
    m = N(d)
    drag = shaped_noise(d, 700, 4200, slope=4.0)[:m] * np.sin(np.pi * secs(m) / d) ** 1.5 * (0.6 + 0.4 * smooth_random(m, 30.0))
    place(out, drag, rng.uniform(0.07, 0.13), gain=rng.uniform(0.05, 0.16))
    return release(attack(out, 0.003), 0.06)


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
    """A heavy door meeting its frame: panel, frame, then everything loose in it."""
    s = 0.7
    n = N(s)
    t = secs(n)
    f = rng.uniform(72, 84)
    boom = np.sin(2 * np.pi * (f * t - 38 * t * t)) * decay(n, rng.uniform(0.25, 0.35))
    knock = shaped_noise(s, 180, 900) * decay(n, 0.06) * 0.6
    out = boom * 0.6 + knock + modes(n, [165, 290, 540, 870], 0.1) * 0.8
    for _ in range(int(rng.integers(2, 6))):
        place(out, shaped_noise(0.06, 1300, 5200) * decay(N(0.06), 0.02), rng.uniform(0.012, 0.2), gain=rng.uniform(0.04, 0.16))
    return release(attack(out, 0.002), 0.08)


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

# The family's lullaby, written for this game: 12 bars of 3/4 in A minor.
# (beats, semitones above A). The music box plays it; its child hums it.
LULLABY = [
    (2, 7), (1, 5),            (2, 3), (1, 7),            (3, 2),
    (1, -1), (1, 2), (1, 5),   (2, 3), (1, 0),
    (2, 8), (1, 7),            (1, 5), (1, 8), (1, 12),   (3, 11),
    (2, 12), (1, 7),           (1, 8), (1, 5), (1, 2),    (2, 3), (1, 2),
    (3, 0),
]
# What the comb's low tines answer with, one bar each (played an octave down).
LULLABY_BASS = [(0, 7, 3), (0, 7, 3), (-5, 2, 7), (-5, 2, -1), (0, 7, 3), (-4, 3, 0),
                (5, 0, 8), (-5, 2, -1), (0, 7, 3), (5, 0, 8), (-5, 0, 2), (0, 7, 0)]


def hum_loop():
    """The lullaby as it is remembered fifty years on: three octaves down, mouth
    shut, half the speed, flat where it should lean up. It leaves out the last
    note. The box in the apartment always ran down before it got there."""
    sr = 16000
    beat = 0.98
    root = 110.0
    wrong = {15: 10, 10: 7.6}                         # the note the box's worn tooth hardly plays: it guessed
    breaths = {7: 0.9, 15: 1.2}                       # after these notes it has to breathe
    notes = []
    at = 1.0
    for i, (beats, semi) in enumerate(LULLABY[:-1]):
        d = beats * beat * rng.uniform(0.93, 1.09)
        notes.append((at, d, wrong.get(i, semi)))
        at += d + breaths.get(i, 0.0)
    seconds = at + 2.6
    n = N(seconds, sr)
    t = secs(n, sr)
    pitch = np.full(n, float(notes[0][2]))
    amp = np.zeros(n)
    for a, d, semi in notes:
        i, j = N(a, sr), min(n, N(a + d, sr))
        pitch[i:] = semi
        e = np.sin(np.pi * np.linspace(0.06, 0.94, j - i)) ** 0.45      # swells and sags, never held
        amp[i:j] = np.maximum(amp[i:j], release(attack(e, 0.16, sr), 0.22, sr) * rng.uniform(0.75, 1.0))
    # It slides between notes, and starts most of them from underneath.
    k = N(0.17, sr)
    pitch = np.convolve(np.pad(pitch, k, mode="edge"), np.ones(k) / k, mode="same")[k:-k]
    for a, d, _semi in notes[::2]:
        i = N(a, sr)
        m = N(0.3, sr)
        pitch[i:i + m] -= rng.uniform(0.3, 0.9) * np.linspace(1.0, 0.0, m) ** 2
    drift = -0.55 * np.sin(np.pi * t / seconds) ** 2                     # sinks as it goes, and finds itself again
    hz = root * 2.0 ** ((pitch + drift) / 12.0)
    hz *= 1.0 + 0.006 * np.sin(2 * np.pi * 4.3 * t) * amp + 0.006 * smooth_random(n, 1.3, sr)
    phase = 2 * np.pi * np.cumsum(hz) / sr
    voice = np.zeros(n)
    for h, g in [(1, 1.0), (2, 0.75), (3, 0.42), (4, 0.2), (5, 0.12), (6, 0.06), (7, 0.03)]:
        voice += g * np.sin(h * phase + rng.uniform(0, 6.28))
    creak = 1.0 - 0.35 * np.clip(smooth_random(n, 0.7, sr), 0, 1) * (0.5 + 0.5 * np.sign(np.sin(phase * 0.5)))
    voice *= amp * creak * (0.85 + 0.15 * smooth_random(n, 3.0, sr))
    air = shaped_noise(seconds, 350, 2400, sr, slope=3.0) * 0.3 * amp ** 1.4 * (0.7 + 0.3 * smooth_random(n, 6.0, sr))
    out = voice + air
    for i, gap in breaths.items():
        a = notes[i][0] + notes[i][1]
        m = N(gap, sr)
        out[N(a, sr):N(a, sr) + m] += shaped_noise(gap, 700, 3200, sr, slope=3.0)[:m] * np.sin(np.pi * np.linspace(0, 1, m)) ** 2 * 0.3
    m = N(1.5, sr)                                    # and one long one where the last note should be
    a = N(at + 0.6, sr)
    out[a:a + m] += shaped_noise(1.5, 450, 2200, sr, slope=3.0)[:m] * np.sin(np.pi * np.linspace(0, 1, m)) ** 1.5 * 0.34
    return out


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


# ---------------------------------------------------------------- the music box

BOX_SR = 32000


def tine(semi, level=1.0):
    """One tooth of the comb: a clamped steel bar, so its overtones are not harmonic.
    Every tooth is out by its own few cents, always the same few, and one is badly bent."""
    own = np.random.default_rng(500 + int(semi))
    cents = own.uniform(-11, 11) - (38 if semi == 5 else 0)
    f = 880.0 * 2.0 ** (semi / 12.0 + cents / 1200.0)
    t60 = 2.6 * (880.0 / f) ** 0.6
    n = N(t60 * 0.9, BOX_SR)
    t = secs(n, BOX_SR)
    out = np.sin(2 * np.pi * f * t) * decay(n, t60, BOX_SR)
    out += 0.3 * np.sin(2 * np.pi * f * 1.004 * t) * decay(n, t60 * 0.7, BOX_SR)
    for ratio, g, d in ((2.02, 0.06, 0.5), (6.27, 0.2, 0.09), (17.55, 0.05, 0.02)):
        if f * ratio < BOX_SR * 0.45:
            out += g * np.sin(2 * np.pi * f * ratio * t) * decay(n, t60 * d, BOX_SR)
    # The pin letting go, and the wooden box under it.
    out += shaped_noise(n / BOX_SR, 2500, 9000, BOX_SR)[:n] * decay(n, 0.006, BOX_SR) * 0.3
    out += np.sin(2 * np.pi * own.uniform(290, 380) * t) * decay(n, 0.06, BOX_SR) * 0.16
    return attack(release(out, 0.05, BOX_SR), 0.0006, BOX_SR) * level


def box_score():
    """(beat, semitone, level) for the whole tune."""
    score = []
    beat = 0
    for beats, semi in LULLABY:
        score.append((beat, semi, 1.0))
        beat += beats
    for bar, notes in enumerate(LULLABY_BASS):
        for i, semi in enumerate(notes):
            score.append((bar * 3 + i, semi - 12, 0.42 if i == 0 else 0.26))
    return sorted(score)


def box_ticks(times, n, wrap):
    """The governor whirring round: a dry little tick, four to a beat."""
    out = np.zeros(n)
    for i, at in enumerate(times):
        x = click(2100 if i % 2 else 2500, 0.006, BOX_SR, bright=1.5)
        (place_wrapped if wrap else place)(out, x, at, BOX_SR, gain=0.03 * rng.uniform(0.5, 1.3))
    return out


def music_box_loop():
    """The tune, on a mechanism that is wearing out: it drags once a turn, some pins
    are late, and the tooth for the highest reach of the tune hardly sounds any more."""
    beat = 0.62
    beats = 36
    # Time runs unevenly: the spring pulls hard, then sticks. Whole turns, so it loops.
    grid = np.linspace(0, beats, beats * 64 + 1)
    pace = 1.0 + 0.055 * np.sin(2 * np.pi * grid / 12.0) + 0.03 * np.sin(2 * np.pi * grid / 4.5)
    pace += 0.3 * np.exp(-(((grid - 22.2) / 0.35) ** 2))              # the snag, just before the top note
    clock = np.concatenate([[0.0], np.cumsum(pace[:-1] * beat / 64.0)])
    seconds = clock[-1]
    n = N(seconds, BOX_SR)
    out = np.zeros(n)
    when = lambda b: float(np.interp(b, grid, clock))
    for b, semi, level in box_score():
        late = abs(rng.normal(0.0, 0.007)) + (0.045 if rng.uniform() < 0.06 else 0.0)
        if semi == 11:
            level *= 0.3                              # the worn tooth
        place_wrapped(out, tine(semi, level * rng.uniform(0.8, 1.0)), when(b) + late, BOX_SR)
    return out + box_ticks([when(b) for b in np.arange(0, beats, 0.25)], n, True)


def music_box_stop():
    """The last phrase, each note later than the one before, until the spring has
    nothing left. It stops on the note before the last. It always did."""
    first = 24                                        # bar nine
    beats = 8                                         # to the B; the A it leads to never comes
    step = lambda b: 0.62 * (1.0 + 0.03 * b + 2.6 * (b / beats) ** 2.6)
    grid = np.arange(0, beats + 0.01, 0.25)
    clock = np.concatenate([[0.0], np.cumsum([step(b) * 0.25 for b in grid[:-1]])])
    when = lambda b: float(np.interp(b, grid, clock))
    n = N(clock[-1] + 3.2, BOX_SR)
    out = np.zeros(n)
    for b, semi, level in box_score():
        b -= first
        if b < 0 or b > beats:
            continue
        weak = 1.0 - 0.45 * (b / beats) ** 2
        if b == beats and semi < 0:
            continue                                  # one note, alone
        place(out, tine(semi, level * weak), when(b), BOX_SR)
    return release(out + box_ticks([when(b) for b in grid], n, False), 0.4, BOX_SR)


def music_box_wind():
    """Three turns of the key: the ratchet, and the spring complaining a little more each time."""
    sr = SR
    n = N(3.1, sr)
    out = np.zeros(n)
    at = 0.04
    for turn in range(3):
        teeth = 9 - turn
        span = 0.5 + 0.07 * turn
        for i in range(teeth):
            t = at + span * (i / teeth) ** 0.9 + rng.uniform(0, 0.008)
            place(out, click(rng.uniform(2300, 2900) + 160 * turn, 0.014, sr, bright=1.7), t, sr, gain=rng.uniform(0.6, 1.0))
            place(out, click(rng.uniform(620, 760), 0.03, sr, bright=0.3), t + 0.002, sr, gain=0.4)
        m = N(span + 0.1, sr)
        rub = shaped_noise(span + 0.1, 300, 1500, sr)[:m]
        creak = norm(resonator(rub, (380 + 90 * turn) * (1.0 + 0.25 * np.linspace(0, 1, m)), 18.0, sr), 1.0)
        place(out, creak * np.sin(np.pi * np.linspace(0, 1, m)), at, sr, gain=0.16 + 0.07 * turn)
        at += span + rng.uniform(0.3, 0.42)           # the hand lets go and takes hold again
    return out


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
    s = 0.36
    n = N(s)
    out = np.zeros(n)
    f = rng.uniform(560, 1150)
    m = N(rng.uniform(0.06, 0.1))
    tt = secs(m)
    blip = np.sin(2 * np.pi * (f * tt + f * rng.uniform(5.0, 8.0) * tt * tt)) * decay(m, 0.07)
    place(out, attack(blip, 0.002), 0.0)
    for _ in range(int(rng.integers(1, 4))):
        m2 = N(0.05)
        t2 = secs(m2)
        f2 = f * rng.uniform(1.4, 2.4)
        place(out, np.sin(2 * np.pi * (f2 * t2 + f2 * 7.0 * t2 * t2)) * decay(m2, 0.035), rng.uniform(0.04, 0.16), gain=rng.uniform(0.1, 0.4))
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
    body = modes(n, [208, 345, 590], 0.12)
    knock = shaped_noise(0.4, 250, 2400) * decay(n, 0.03) * 0.9
    out = attack(body + knock, 0.001)
    bounce = out[: N(0.2)] * rng.uniform(0.2, 0.45)
    place(out, bounce, rng.uniform(0.11, 0.18))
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
    rumble = shaped_noise(seconds, 34, 110, sr) * (0.7 + 0.3 * smooth_random(n, 0.25, sr)) * 0.55
    air = shaped_noise(seconds, 180, 900, sr, slope=2.0) * 0.16 * (0.6 + 0.4 * smooth_random(n, 0.15, sr))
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
    gap = rng.uniform(0.8, 1.25)
    for at, g in ((0.0, 1.0), (0.11 * gap, 0.55), (0.19 * gap, 0.35), (0.25 * gap, 0.2)):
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
    gap = rng.uniform(0.75, 1.2)
    for at, g in ((0.0, 1.0), (0.14 * gap, 0.4), (0.22 * gap, 0.22)):
        f = rng.uniform(3100, 3900)
        place(out, click(f, 0.16, bright=0.5), at, gain=g)
        place(out, click(f * 1.52, 0.1, bright=0.2), at, gain=g * 0.4)
    return attack(out, 0.0008)


def knock():
    """Furniture bumped: a hollow wooden knock."""
    s = 0.36
    n = N(s)
    out = modes(n, [138, 262, 455, 760], 0.085)
    out += shaped_noise(s, 300, 3400) * decay(n, 0.014) * 0.8
    if rng.uniform() < 0.6:                           # it rocks back
        back = out[: N(0.16)] * rng.uniform(0.15, 0.4)
        place(out, back.copy(), rng.uniform(0.09, 0.16))
    return release(attack(out, 0.001), 0.05)


def scrape():
    """Chair legs dragged a hand's width across tile."""
    n = N(0.5)
    grit = shaped_noise(0.5, 500, 5200, slope=4.0)
    chatter = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * rng.uniform(34.0, 58.0) * secs(n) + smooth_random(n, 7.0) * 2.0))
    tone = norm(resonator(grit * chatter, rng.uniform(640, 930), 5.0), 1.0)
    env = release(attack(np.ones(n), 0.03), 0.2)
    return (grit * chatter * 0.4 + tone * 0.8) * env


# ---------------------------------------------------------------- the building

def settle():
    """The building shifting: a slow timber groan, then a tick or two."""
    sr = 22050
    seconds = rng.uniform(2.2, 3.6)
    n = N(seconds, sr)
    rate = 5.0 + 17.0 * (0.5 + 0.5 * smooth_random(n, 0.5, sr))
    phase = np.cumsum(rate / sr) + smooth_random(n, 9.0, sr) * 0.6
    src = ((phase % 1.0) - 0.5) * 0.6 + np.diff(np.floor(phase), prepend=np.floor(phase[0])) * 3.0
    wob = smooth_random(n, 0.5, sr)
    f = rng.uniform(140, 230)
    groan = resonator(src, f * (1.0 + 0.1 * wob), 9.0, sr) + resonator(src, f * 2.2 * (1.0 + 0.14 * wob), 12.0, sr) * 0.5
    env = np.sin(np.pi * np.clip(secs(n, sr) / (seconds * 0.75), 0.0, 1.0)) ** 2
    out = norm(groan, 1.0) * env
    for _ in range(int(rng.integers(1, 5))):
        place(out, click(rng.uniform(700, 1500), 0.03, sr, bright=1.2), seconds * rng.uniform(0.55, 0.9), sr, gain=rng.uniform(0.12, 0.4))
    return release(out, 0.1, sr)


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


# ---------------------------------------------------------------- dread

def narrow(seconds, freqs, width, sr):
    """Tones that never hold still: each is a sliver of noise a few hertz wide."""
    n = N(seconds, sr)
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1.0 / sr)
    g = np.zeros_like(f)
    for i, (f0, amp) in enumerate(freqs):
        g += amp * np.exp(-(((f - f0) / width) ** 2))
    return norm(np.fft.irfft(spec * g, n), 1.0)


def dread_loop():
    """Under the floor. Two low tones a hair apart, and enough above them that a
    phone speaker, which has no bass at all, still passes something on."""
    sr = 22050
    seconds = 17.0
    n = N(seconds, sr)
    low = narrow(seconds, [(41.0, 1.0), (43.5, 0.9), (61.5, 0.6), (87.0, 0.6)], 0.5, sr) * 0.8
    mid = narrow(seconds, [(174.0, 1.0), (185.0, 0.8), (261.0, 0.5), (277.0, 0.35)], 1.1, sr) * 0.6
    air = shaped_noise(seconds, 120, 480, sr, slope=2.0) * 0.16 * (0.6 + 0.4 * smooth_random(n, 0.2, sr))
    return (low + mid) * (0.75 + 0.25 * smooth_random(n, 0.15, sr)) + air


def dread_near_loop():
    """The same thing, closer: thin, high, and slightly out of tune with itself."""
    sr = 22050
    seconds = 13.0
    n = N(seconds, sr)
    glass = narrow(seconds, [(311.0, 0.7), (329.0, 0.7), (466.0, 0.6), (494.0, 0.6), (932.0, 0.35), (988.0, 0.3), (1397.0, 0.16)], 1.6, sr)
    breath = shaped_noise(seconds, 500, 2200, sr, slope=2.0) * 0.12 * (0.5 + 0.5 * smooth_random(n, 0.5, sr))
    return glass * (0.7 + 0.3 * smooth_random(n, 0.35, sr)) + breath


# name, maker, sample rate, how many takes
CLIPS = [
    ("step_tile", step_tile, SR, 4), ("step_leaves", step_leaves, SR, 4), ("step_glass", step_glass, SR, 4),
    ("step_water", step_water, SR, 4), ("hunter_step", hunter_step, SR, 4),
    ("creak_loop", creak_loop, SR, 1), ("thud", thud, SR, 3), ("latch", latch, SR, 2), ("rattle", rattle, SR, 2),
    ("unlock", unlock, SR, 1), ("screech_loop", screech_loop, SR, 1), ("pop", pop, SR, 1), ("slide_loop", slide_loop, SR, 1),
    ("hum_loop", hum_loop, 16000, 1), ("nails_loop", nails_loop, SR, 1), ("breath_loop", breath_loop, 22050, 1),
    ("shriek", shriek, SR, 1), ("stun", stun, SR, 1),
    ("heartbeat", heartbeat, 22050, 1), ("flashlight_click", flashlight_click, SR, 1), ("pickup", pickup, SR, 2),
    ("whoosh", whoosh, SR, 2), ("caught", caught, SR, 1), ("drip", drip, SR, 4),
    ("room_tone_loop", room_tone_loop, 22050, 1), ("outside_loop", outside_loop, 32000, 1),
    ("glass_smash", glass_smash, SR, 2), ("clunk", clunk, SR, 3), ("paper", paper, SR, 2),
    ("tin", tin, SR, 3), ("clink", clink, SR, 3), ("knock", knock, SR, 4), ("scrape", scrape, SR, 3),
    ("settle", settle, 22050, 3), ("gust", gust, 22050, 2), ("rustle", rustle, SR, 3),
    ("dread_loop", dread_loop, 22050, 1), ("dread_near_loop", dread_near_loop, 22050, 1),
    ("music_box_loop", music_box_loop, BOX_SR, 1), ("music_box_wind", music_box_wind, SR, 1),
    ("music_box_stop", music_box_stop, BOX_SR, 1),
]


def files_of(name):
    """Every take of a clip on disk, whatever made it."""
    return [f for f in sorted(os.listdir(OUT)) if re.fullmatch(name + r"(_\d+)?\.(wav|ogg|mp3)", f)]


def is_placeholder(file):
    with open(os.path.join(OUT, file), "rb") as f:
        f.seek(0, 2)
        f.seek(max(0, f.tell() - 64))
        return MARK in f.read()


def main(args):
    global rng
    os.makedirs(OUT, exist_ok=True)
    if "--check" in args:
        for name, _fn, _sr, _takes in CLIPS:
            files = files_of(name)
            fake = sum(map(is_placeholder, files))
            state = "MISSING" if not files else "placeholder" if fake == len(files) else "recorded" if fake == 0 else "MIXED: delete the placeholder takes"
            print("%-18s %d take(s)  %s" % (name, len(files), state))
        return
    wanted = [a for a in args if a != "--force"]
    unknown = set(wanted) - {c[0] for c in CLIPS}
    if unknown:
        sys.exit("no such clip: " + ", ".join(sorted(unknown)))
    for name, fn, sr, takes in CLIPS:
        if wanted and name not in wanted:
            continue
        if any(not is_placeholder(f) for f in files_of(name)) and "--force" not in args:
            print("%-18s has a recording, left alone" % name)
            continue
        for take in range(1, takes + 1):
            file = name if take == 1 else "%s_%d" % (name, take)
            rng = np.random.default_rng(zlib.crc32(file.encode()))
            save(file, fn(), sr)


if __name__ == "__main__":
    main(sys.argv[1:])
