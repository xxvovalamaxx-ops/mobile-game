"""The clinic's papers, as they lie on its floor: eight sheets of 1974, printed, typed on, written on by hand, rained on.

    python tools/models/fallen_papers.py

Writes assets/models/own/fallen/papers.jpg, 2048 x 1448, four sheets by two, each in the proportions of A4. Needs ffmpeg for
the lettering (drawtext); paper, lines, stains and mould are made here. No names: where one stood the ink has run.
"""
import os
import subprocess
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "models", "own", "fallen")
W, H = 1024, 1448                 # one sheet while it is drawn: 4.88 pixels to the millimetre
MM = W / 210.0
FONTS = {"type": "cour.ttf", "print": "times.ttf", "bold": "timesbd.ttf", "small": "arial.ttf", "hand": "Inkfree.ttf"}
HEAD = "DISTRICT CLINIC No. 4"


# ---------------------------------------------------------------- what stands on them
# (ink, font, x mm, y mm, height mm, text). ink: p printed, t typed, h by hand. Lines: (x0, y0, x1, y1, how dark).

def table(x0, y0, wide, rows, high):
    """The ruling of a form."""
    out, x = [], x0
    for w in [0] + list(wide):
        x += w
        out.append((x, y0, x, y0 + rows * high, 0.55))
    return out + [(x0, y0 + k * high, x, y0 + k * high, 0.8 if k in (0, 1, rows) else 0.4) for k in range(rows + 1)]


CARD = dict(paper=(0.80, 0.74, 0.60), text=[
    ("p", "bold", 20, 16, 5.2, HEAD), ("p", "small", 150, 17, 2.6, "Form 025/2"), ("p", "bold", 62, 30, 7.5, "PATIENT'S CARD"),
    ("p", "print", 20, 50, 4.2, "Surname, first name\n\nBorn\n\nAddress\n\nPlace of work"), ("h", "hand", 48, 58, 6.0, "3 / IV 1931"), ("h", "hand", 48, 66.5, 5.6, "Block 11, stair 2"), ("h", "hand", 62, 75, 5.6, "cannery, night shift"),
    ("p", "print", 20, 92, 4.2, "Date            Complaint, findings, treatment                                            Signed"),
    ("h", "hand", 20, 102, 5.4, "14.10.74\n\n\n21.10.74\n\n\n4.11.74\n\n\n18.11.74\n\n2.12.74"),
    ("h", "hand", 50, 102, 5.4, "cough 3 weeks, worse at night. T 37.6\nchest: fine rales, left base\nX-ray. Bed rest. Calcium chloride 10 ml\nT 37.2, sleeps badly. Says it is the damp\nshadow on film smaller\ncontinue. Come in 2 weeks\nno fever. Hears humming in left ear\nears clear. Referred to Dr. on Ward 2\n\ndid not come\ndid not come. Card to archive")],
    lines=[(62, 55, 188, 55, 0.5), (46, 64, 188, 64, 0.5), (46, 72.5, 188, 72.5, 0.5), (58, 81, 188, 81, 0.5), (18, 89, 192, 89, 0.9), (18, 98, 192, 98, 0.9), (46, 89, 46, 280, 0.5), (168, 89, 168, 280, 0.5)] + [(18, 98 + 8.2 * k, 192, 98 + 8.2 * k, 0.28) for k in range(1, 23)],
    run=[(62, 47, 70, 9)])

CHART = dict(paper=(0.84, 0.80, 0.69), text=[
    ("p", "bold", 20, 14, 5.0, HEAD), ("p", "bold", 54, 24, 6.4, "TEMPERATURE AND PULSE"), ("p", "print", 20, 38, 4.2, "Ward              Bed              Admitted                                  Diagnosis"),
    ("h", "hand", 33, 36.5, 5.6, "2"), ("h", "hand", 56, 36.5, 5.6, "7"), ("h", "hand", 88, 36.5, 5.6, "9.XI.74"), ("h", "hand", 148, 36.5, 5.6, "pneumonia, l."),
    ("p", "small", 20, 53, 2.9, "Day"), ("h", "hand", 36, 51, 4.8, "9    10    11    12    13    14    15    16    17    18    19"), ("p", "small", 19, 60, 2.8, "P    T\n\n140  41\n\n\n120  40\n\n\n100  39\n\n\n 80  38\n\n\n 60  37\n\n\n 50  36"),
    ("p", "print", 20, 188, 4.2, "Breathing\n\nPressure\n\nStool\n\nDiet table No."), ("h", "hand", 52, 186, 5.0, "28   28   30   26   24   22   20   20   18   18"), ("h", "hand", 52, 195.5, 5.0, "110/70      105/70      110/70      115/75"), ("h", "hand", 60, 213, 5.4, "13")],
    lines=[(34 + 14 * k, 50, 34 + 14 * k, 180, 0.6) for k in range(12)] + [(34 + 7 * k, 58, 34 + 7 * k, 180, 0.22) for k in range(23)] + [(18, 58 + 4.07 * k, 188, 58 + 4.07 * k, 0.55 if k % 5 == 0 else 0.2) for k in range(31)] + [(18, 50, 188, 50, 0.8)],
    curves=[([(37, 92), (44, 74), (51, 84), (58, 70), (65, 82), (72, 72), (79, 90), (86, 78), (93, 104), (100, 95), (107, 120), (114, 112), (121, 132), (128, 128), (135, 142), (142, 138), (149, 146), (163, 145)], (0.13, 0.15, 0.36)),
            ([(37, 112), (51, 100), (65, 104), (79, 98), (93, 118), (107, 126), (121, 140), (135, 150), (149, 148), (163, 152)], (0.52, 0.10, 0.08))])

LAB = dict(paper=(0.79, 0.76, 0.68), text=[
    ("p", "bold", 20, 16, 5.0, HEAD), ("p", "print", 20, 24, 4.2, "Laboratory"), ("p", "bold", 62, 36, 6.4, "BLOOD COUNT  No."), ("h", "hand", 124, 34.5, 6.2, "1183"), ("p", "print", 20, 50, 4.2, "Date                                 Ward                       Sent by"), ("h", "hand", 34, 48.5, 5.4, "22 Nov 74"), ("h", "hand", 86, 48.5, 5.4, "2"),
    ("p", "print", 24, 64, 4.0, "Haemoglobin\n\nRed cells\n\nColour index\n\nWhite cells\n\nEosinophils\n\nBands\n\nSegmented\n\nLymphocytes\n\nMonocytes\n\nSedimentation\n\nRemarks"),
    ("p", "print", 108, 64, 4.0, "g/l\n\nx 10 12/l\n\n\n\nx 10 9/l\n\n%\n\n%\n\n%\n\n%\n\n%\n\nmm/h"),
    ("h", "hand", 76, 62.5, 5.4, "118"), ("h", "hand", 76, 72, 5.4, "3.9"), ("h", "hand", 76, 81.5, 5.4, "0.9"), ("h", "hand", 76, 91, 5.4, "11.4  !"), ("h", "hand", 76, 100, 5.4, "2"), ("h", "hand", 76, 109, 5.4, "8"), ("h", "hand", 76, 118.5, 5.4, "61"), ("h", "hand", 76, 128, 5.4, "22"), ("h", "hand", 76, 137.5, 5.4, "7"), ("h", "hand", 76, 147, 5.4, "34"),
    ("h", "hand", 60, 157, 5.4, "repeat in 10 days"), ("p", "print", 20, 186, 4.2, "Laboratory assistant"), ("p", "small", 20, 270, 2.6, "Form 224.  Printing works No. 2.  Order 1140.  50 000.  1972")],
    lines=table(20, 60, (52, 34, 84), 11, 9.36) + [(62, 191, 130, 191, 0.5)], run=[(66, 183, 50, 8), (138, 47, 44, 7)])

TYPED = dict(paper=(0.82, 0.77, 0.64), text=[
    ("p", "bold", 20, 16, 5.0, HEAD), ("t", "type", 20, 30, 4.23, "No. 61                                     12 November 1974"),
    ("t", "type", 20, 46, 4.23, "TO ALL WARDS AND THE KITCHEN\n\nRe: heating\n\nThe boiler house has coal for nineteen days.\nFrom Monday the corridors, the lobby and the\nstore will not be heated.\n\n1. Doors to the corridor are to be kept shut.\n2. Beds are to be moved away from outer walls.\n3. Hot water: 7 to 8 and 19 to 20 only.\n4. Blankets are issued against signature, one\n   to a bed. The ward sister keeps the list.\n5. Children's ward keeps its stove. Ashes are\n   to be carried out by the staff on duty.\n\nWater standing in the roof over the hall was\nreported on 3 October and again on 28 October.\nThe district has been informed.\n\nThis is to be read out at the morning round and\npinned up by the reception.\n\n\n\nHead physician"),
    ("h", "hand", 118, 92, 5.6, "and who carries ours?")], lines=[(20, 23, 190, 23, 0.8), (70, 205, 130, 205, 0.45)], run=[(74, 196, 44, 11)])

ROSTER = dict(paper=(0.81, 0.77, 0.66), text=[
    ("p", "bold", 20, 14, 5.0, HEAD), ("p", "bold", 58, 24, 6.2, "DUTY ROSTER, WARD 2"), ("h", "hand", 146, 23, 6.0, "Nov. 74"), ("p", "print", 23, 38, 4.0, "Date      Day, 8 to 20                Night, 20 to 8              Remarks"),
    ("h", "hand", 23, 46.5, 5.0, "\n".join(str(k) for k in range(4, 26))), ("h", "hand", 42, 46.5, 5.0, "sister + 2\nsister + 2\nsister + 1\nsister + 1\nsister + 2\n2\n2\nsister + 1\nsister + 1\nsister\nsister\nsister + 1\n1\n1\nsister\nsister\nsister\n1\n1\n-\nsister\n-"),
    ("h", "hand", 92, 46.5, 5.0, "1\n1\n1\n1\n1\n1\n1\n1\n1\n1\n1\n1\nswap with 19th\n1\n1\n1\n1\nsame again\nsame again\nsame\nsame\nsame"), ("h", "hand", 142, 46.5, 5.0, "\nlamp in 3 out\n\n\n\nno water\n\n\n26 beds\n\nbus did not come\n\n\n\n\n31 beds\n\n\nwindows nailed\n\n\nquiet")],
    lines=table(20, 36, (18, 50, 50, 52), 24, 7.6)[:5] + [(20, 36 + 6.15 * k + (2.6 if k else 0), 190, 36 + 6.15 * k + (2.6 if k else 0), 0.75 if k < 2 else 0.3) for k in range(25)])

STOCK = dict(paper=(0.77, 0.73, 0.58), text=[
    ("p", "bold", 58, 14, 6.0, "LINEN AND STORES"), ("h", "hand", 24, 14, 5.4, "p. 38"), ("p", "print", 23, 28, 3.9, "Date        Article                                   In          Out       Left      Received by"),
    ("h", "hand", 23, 37, 4.9, "1.11\n1.11\n4.11\n4.11\n5.11\n8.11\n8.11\n11.11\n12.11\n12.11\n15.11\n15.11\n18.11\n18.11\n19.11\n20.11\n22.11\n22.11\n25.11"),
    ("h", "hand", 44, 37, 4.9, "sheets\npillow cases\nblankets, wool\nsoap, household, kg\nlamp oil, l\nbandage 7 x 14\ngauze, m\ncandles\nmatches, boxes\nblankets, wool\nsheets, worn, for rags\nboards, for windows\nnails, kg\nlamp oil, l\ncandles\nsugar, kg\njars, 0.5 l\nblankets, wool\nkeys, set"),
    ("h", "hand", 104, 37, 4.9, "\n\n\n10\n40\n200\n\n100\n50\n\n\n24\n3\n\n\n\n\n\n"), ("h", "hand", 124, 37, 4.9, "60\n60\n30\n4\n12\n80\n45\n40\n20\n30\n40\n24\n3\n18\n60\n6\n40\nall\n1"), ("h", "hand", 142, 37, 4.9, "140\n155\n64\n6\n28\n120\n90\n60\n30\n34\n100\n0\n0\n10\n0\n2\n12\n0\n1")],
    lines=table(20, 26, (20, 60, 20, 18, 18, 36), 32, 7.7)[:7] + [(20, 26 + 5.0 * k * 1.17 + (3.6 if k else 0), 192, 26 + 5.0 * k * 1.17 + (3.6 if k else 0), 0.7 if k < 2 else 0.28) for k in range(42)], run=[(158, 36, 30, 105)])

FOLDER = dict(paper=(0.52, 0.42, 0.28), text=[
    ("p", "bold", 46, 40, 8.0, HEAD), ("p", "bold", 52, 84, 11.0, "CASE HISTORY"), ("p", "print", 40, 116, 6.0, "No.\n\nWard\n\nBegun\n\nClosed"), ("h", "hand", 74, 113, 9.0, "207 / 74"), ("h", "hand", 74, 129.5, 9.0, "2"), ("h", "hand", 74, 146, 9.0, "9. XI. 74"),
    ("p", "small", 40, 260, 3.2, "Keep 25 years")], lines=[(66, 124, 160, 124, 0.7), (66, 141, 160, 141, 0.7), (66, 158, 160, 158, 0.7), (66, 175, 160, 175, 0.7), (30, 30, 180, 30, 0.9), (30, 30, 30, 270, 0.9), (180, 30, 180, 270, 0.9), (30, 270, 180, 270, 0.9)])

BACK = dict(paper=(0.83, 0.79, 0.68), text=[("h", "hand", 24, 40, 6.6, "bread\nmatches\nwool, grey, 2 skeins\nask about the stove pipe\nboots, size 31\n\nTuesday - no buses\nWednesday - no buses"), ("h", "hand", 110, 190, 6.6, "4 lamps x 6 nights = 24\nhave 10")], lines=[], ghost=True)

SHEETS = [CARD, CHART, LAB, TYPED, ROSTER, STOCK, FOLDER, BACK]


# ---------------------------------------------------------------- drawing

def lettering(blocks):
    """How much ink lies where, 0..1, drawn by ffmpeg."""
    if not blocks:
        return np.zeros((H, W), np.float32)
    with tempfile.TemporaryDirectory() as tmp:
        steps = []
        for i, (font, x, y, size, text) in enumerate(blocks):
            with open(os.path.join(tmp, "%d.txt" % i), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
            steps.append("drawtext=fontfile='C\\:/Windows/Fonts/%s':textfile=%d.txt:expansion=none:fontcolor=white:fontsize=%.1f:line_spacing=%.1f:x=%.1f:y=%.1f"
                         % (FONTS[font], i, size * MM, 0.0 if font == "type" else size * MM * 0.0, x * MM, y * MM))
        with open(os.path.join(tmp, "f.txt"), "w", encoding="utf-8") as fh:
            fh.write(",".join(steps))
        raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=%dx%d:d=0.04:r=25" % (W, H), "-/vf", "f.txt", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                             cwd=tmp, stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(raw, np.uint8)[:W * H].reshape(H, W).astype(np.float32) / 255


def blur(a, s):
    f = np.fft.rfft2(a)
    ky, kx = np.fft.fftfreq(a.shape[0])[:, None], np.fft.rfftfreq(a.shape[1])[None, :]
    return np.fft.irfft2(f * np.exp(-2 * (np.pi * s) ** 2 * (kx * kx + ky * ky)), a.shape).astype(np.float32)


def clouds(rng, lam, power=1.9):
    """Noise about 0, spread 1: nothing coarser than `lam` pixels."""
    f = np.fft.rfft2(rng.standard_normal((H, W)))
    k = np.hypot(np.fft.fftfreq(H)[:, None], np.fft.rfftfreq(W)[None, :])
    a = np.fft.irfft2(f / np.maximum(k, 1.0 / lam) ** power * (k > 0), (H, W))
    return ((a - a.mean()) / a.std()).astype(np.float32)


def smooth(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def stroke(ink, x0, y0, x1, y1, dark, wide=0.32):
    n = int(max(abs(x1 - x0), abs(y1 - y0)) * MM) + 1
    t = np.linspace(0, 1, n * 2)
    x, y = (x0 + (x1 - x0) * t) * MM, (y0 + (y1 - y0) * t) * MM
    r = max(1, int(round(wide * MM)))
    for d in range(r):
        i, j = (np.clip(y.astype(int) + (d if abs(x1 - x0) > abs(y1 - y0) else 0), 0, H - 1), np.clip(x.astype(int) + (0 if abs(x1 - x0) > abs(y1 - y0) else d), 0, W - 1))
        ink[i, j] = np.maximum(ink[i, j], dark)


def sheet(k, s):
    rng = np.random.default_rng(700 + k)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    layers = {}
    for ink in "pth":
        layers[ink] = lettering([q[1:] for q in s["text"] if q[0] == ink])
    for x0, y0, x1, y1, dark in s["lines"]:
        stroke(layers["p"], x0, y0, x1, y1, dark)
    # Printing is patchy, a typewriter uneven, a pen presses and lifts.
    layers["p"] *= 0.72 + 0.14 * clouds(rng, 60, 1.2)
    layers["t"] *= np.clip(0.78 + 0.22 * clouds(rng, 26, 1.0), 0.2, 1)
    layers["h"] *= np.clip(0.8 + 0.2 * clouds(rng, 40, 1.2), 0.25, 1)
    # Water: where it stood the ink has run and the dirt has dried in rings along its edge.
    pool = clouds(rng, 420, 2.1) + 0.16 * clouds(rng, 60, 1.6)
    soaked = smooth(pool, 0.35, 0.6)
    rings = sum(np.exp(-((pool - at) / wide) ** 2) * dark for at, wide, dark in ((0.35, 0.035, 0.9), (0.62, 0.02, 0.35), (1.15, 0.05, 0.6), (-0.7, 0.02, 0.3)))
    for x, y, w, h in s.get("run", []):               # the names went first
        gone = smooth(np.minimum(np.minimum(xx - x * MM, (x + w) * MM - xx), np.minimum(yy - y * MM, (y + h) * MM - yy)) + 14 * clouds(rng, 40, 1.5), 0, 30)
        soaked = np.maximum(soaked, gone)
        layers["h"] = layers["h"] * (1 - gone) + gone * np.clip(0.42 + 0.22 * blur(clouds(rng, 90, 1.8), 6), 0, 0.8) * smooth(clouds(rng, 60, 1.6), -0.6, 0.8)
    paper = np.array(s["paper"], np.float32) * (1 + 0.018 * clouds(rng, 8, 0.6) + 0.03 * clouds(rng, 200, 1.8))[..., None]
    if s.get("ghost"):       # the other side shows through
        through = lettering([q[1:] for q in TYPED["text"] if q[0] == "t"])[:, ::-1]
        paper *= (1 - 0.13 * blur(through, 1.6))[..., None]
    for ink, colour in (("p", (0.10, 0.095, 0.09)), ("t", (0.085, 0.08, 0.09)), ("h", (0.12, 0.13, 0.33))):
        a = layers[ink]
        spread = blur(a, 5.0) * 1.5
        a = a * (1 - soaked * (0.55 if ink == "h" else 0.2)) + spread * soaked * (0.75 if ink == "h" else 0.12)
        a = np.clip(a * 1.12, 0, 0.95)[..., None]
        paper = paper * (1 - a) + np.array(colour, np.float32) * a
    for pts, colour in s.get("curves", []):
        line = np.zeros((H, W), np.float32)
        for a, b in zip(pts, pts[1:]):
            stroke(line, *a, *b, 1.0, 0.5)
        line = (blur(line, 0.8) * 1.3 * (1 - 0.6 * soaked))[..., None].clip(0, 0.9)
        paper = paper * (1 - line) + np.array(colour, np.float32) * line
    # Fifty years: brown from the edges in, foxing, mould where it stayed wet, mud from a shoe.
    edge = np.minimum(np.minimum(xx, W - xx), np.minimum(yy, H - yy)) / MM + 5 * clouds(rng, 120, 1.7)
    brown = 0.5 * (1 - smooth(edge, 0, 26)) + 0.28 * soaked + rings
    paper *= 1 - brown.clip(0, 1)[..., None] * np.array((0.26, 0.40, 0.58), np.float32)
    fox = smooth(clouds(rng, 9, 1.3), 2.5, 3.6) * smooth(clouds(rng, 160, 1.8), -0.3, 1.2)
    paper *= 1 - fox[..., None] * np.array((0.3, 0.5, 0.62), np.float32)
    mould = 0.8 * smooth(clouds(rng, 22, 1.5) + 1.1 * (pool - 1.2), 1.9, 3.0)
    paper = paper * (1 - 0.7 * mould[..., None]) + np.array((0.15, 0.155, 0.125), np.float32) * 0.7 * mould[..., None]
    mud = smooth(clouds(rng, 130, 1.9) + 0.25 * clouds(rng, 8, 0.9), 1.9, 2.5)
    paper = paper * (1 - 0.75 * mud[..., None]) + np.array((0.23, 0.19, 0.14), np.float32) * 0.75 * mud[..., None]
    # Folded in four once.
    for at, axis in ((H * 0.5, yy), (W * 0.5, xx)):
        crease = np.exp(-((axis - at + 1.5 * clouds(rng, 200, 1.8)) / 1.6) ** 2) * (0.5 + 0.3 * clouds(rng, 30, 1.2))
        paper *= 1 - 0.28 * crease.clip(0, 1)[..., None]
    return paper.clip(0, 1)


def main():
    os.makedirs(OUT, exist_ok=True)
    done = [sheet(k, s) for k, s in enumerate(SHEETS)]
    page = np.concatenate([np.concatenate(done[i:i + 4], 1) for i in (0, 4)], 0)
    page = page.reshape(H, 2, W * 2, 2, 3).mean((1, 3)) if page.shape[0] == 2 * H else page
    raw = (page * 255 + 0.5).astype(np.uint8)
    path = os.path.join(OUT, "papers.jpg")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (raw.shape[1], raw.shape[0]), "-i", "-", "-frames:v", "1", "-update", "1", "-q:v", "2", path], input=raw.tobytes(), check=True)
    print("wrote", path, raw.shape, os.path.getsize(path) // 1024, "KB")


if __name__ == "__main__":
    sys.exit(main())
