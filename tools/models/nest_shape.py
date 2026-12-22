"""The shape of the nest in the ward, shared by the wood (ward_nest.py) and what fills it (ward_heap.py)."""
import math

import numpy as np

from meshkit import fbm, lerp, smooth, unit

X, UPW, Z = np.eye(3)
OPEN = math.radians(50)                                          # which way its mouth faces
MOUTH = np.array([math.cos(OPEN), 0.0, math.sin(OPEN)])
AXIS = np.array([math.cos(OPEN - math.pi / 2), 0.0, math.sin(OPEN - math.pi / 2)])   # from foot to foot, right as you face it
WIDE, TALL, DEEP = 1.08, 1.13, 1.1


def dome(tau, f, k=1.0, foot=0.0):
    """On the hood: tau runs over the arch from the right foot (0) to the left (pi),
    f tilts the arch from the floor behind (0) up to the lip over the mouth."""
    c, s = math.cos(f), math.sin(f)
    out = 1.0 / math.sqrt((c / DEEP) ** 2 + (s / TALL) ** 2)
    ring = -MOUTH * c + UPW * s
    p = AXIS * (math.cos(tau) * WIDE * k) + ring * (max(math.sin(tau), 0.0) ** 0.85 * out * k)
    p = p + MOUTH * foot * (1.0 - math.sin(tau)) ** 2
    p = p + unit(p + 1e-6) * 0.045 * fbm(p[0], p[1], p[2], 1.6)
    p[1] = max(p[1], 0.008)
    return p


def lip(tau):
    return math.radians(99 + 8.0 * fbm(math.cos(tau), math.sin(tau), 2.0, 1.8))


def corner(p):      # it fills its corner: nothing may poke through the two walls behind it
    p[0], p[2] = max(p[0], -1.185 + 0.02 * p[1]), max(p[2], -1.285 + 0.02 * p[1])
    return p


def rim(a):
    """Half-ellipse in front of the mouth: radius and height at bearing a."""
    d = a - OPEN
    return 1.0 / math.sqrt((math.sin(d) / WIDE) ** 2 + (math.cos(d) / 0.98) ** 2), 0.1 + 0.19 * abs(math.sin(d)) ** 2.5


def cross(a, psi, k=1.0):
    r, h = rim(a)
    p = np.array([math.cos(a), 0.0, math.sin(a)]) * (r + 0.15 * k * math.cos(psi))
    p[1] = max(h * 0.5 + h * 0.52 * k * math.sin(psi), 0.006)
    return p


def bowl(x, z):
    """The floor of it: leaves trodden flat where the bed stands, banked up behind."""
    a = math.atan2(z, x)
    d = (a - OPEN + math.pi) % math.tau - math.pi
    r = math.hypot(x, z)
    edge, h = rim(OPEN + min(max(d, -1.57), 1.57))
    u = r / edge
    top = h * 0.8 * smooth(0.6, 0.98, u) * (1.0 - smooth(1.0, 1.2, u)) if abs(d) < 1.75 else 0.24 * smooth(0.5, 0.95, u)
    along, deep = x * AXIS[0] + z * AXIS[2], x * MOUTH[0] + z * MOUTH[2] - 0.02
    bed = smooth(0.8, 0.64, abs(along)) * smooth(0.46, 0.3, abs(deep))
    return max((0.05 * (1.0 - smooth(1.0, 1.2, u)) + top + 0.045 * fbm(x, 0.0, z, 4.5) + 0.02 * fbm(x, 4.0, z, 12.0)) * (1.0 - bed) + 0.03 * bed, 0.0)


def lining(s, t):
    a, r = s * math.tau, t * 1.26
    x, z = r * math.cos(a), r * math.sin(a)
    return corner(np.array((x, bowl(x, z) if t < 0.999 else -0.01, z))), (x, z), 0.45 + 0.5 * fbm(x, 5.0, z, 2.2), 0.0


def abed(x, y, z):
    return AXIS * x + MOUTH * (z + 0.02) + UPW * y
