#!/usr/bin/env python3
"""Synthesize assets/audio/roll_loop.wav: an old tin rolling over tile.

Plain maths like the rest (see gen_audio.py, whose helpers it uses), kept apart
so it can be made again without touching the other clips.

    python tools/gen_roll.py
"""
import numpy as np

import gen_audio as g

SECONDS = 2.0
TURNS = 8       # the game pitches the loop with how fast the tin really turns


def roll_loop():
    n = g.N(SECONDS)
    t = g.secs(n)
    turn = 2 * np.pi * TURNS / SECONDS * t
    # Louder once a turn, where the dent comes round.
    lean = 0.62 + 0.3 * np.cos(turn) + 0.12 * np.cos(2 * turn + 0.7)
    rumble = g.shaped_noise(SECONDS, 120, 620, slope=3.0)
    grit = g.shaped_noise(SECONDS, 1600, 6500, slope=3.0)
    # The hollow can rings along. Run it twice and keep the second pass: seamless.
    ring = g.resonator(np.tile(rumble + grit * 0.5, 2), 910, 16.0)[n:] * 0.05
    ring += g.resonator(np.tile(rumble + grit * 0.5, 2), 2240, 22.0)[n:] * 0.03
    out = rumble * 0.55 + grit * 0.1 + g.norm(ring, 0.6)
    out *= lean
    for k in range(TURNS):
        at = SECONDS * k / TURNS
        g.place_wrapped(out, g.click(1720 * g.rng.uniform(0.94, 1.06), 0.035, bright=0.7), at, gain=g.rng.uniform(0.22, 0.4))
        g.place_wrapped(out, g.click(1290 * g.rng.uniform(0.94, 1.06), 0.03, bright=0.5), at + 0.11, gain=g.rng.uniform(0.08, 0.2))
    return out


if __name__ == "__main__":
    g.save("roll_loop", roll_loop())
