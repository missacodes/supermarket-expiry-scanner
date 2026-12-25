"""How close must staff stand to read milk? Milk prints its date smaller than any other pack.

There is no close, free-to-use photo of UK milk. So this takes 18 real bottles from the photo of an
M&S fridge, and prints a made-up date over each real one: just as small, in the same place, in dots.
Then it makes the photo that staff would get from closer by. It is blurred as much as the real one:
from the real distance, no made-up date can be read either.

    python marking/how_near_milk.py date 800 950 1100 1350    the reader alone, shown exactly where
            the date is. The numbers say how many dots long a bottle looks
    python marking/how_near_milk.py shelf 1350 work/shelves    makes a photo of the two top rows,
            13 bottles, with the right answers beside it. Then scan it like any other shelf
"""

import datetime as dt
import json
import random
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'scanner'), str(ROOT / 'practice_shelf')]
from make_uk import DOTS, in_dots

TODAY = dt.date(2023, 5, 5)  # the day the photo was taken
LARGER = 5  # the bottles are kept this many times larger, so new print stays sharp
LONG = 469  # how many dots long a bottle is in the real photo
# the real print, in dots: a digit, digit to digit, line to line
TALL, STEP, NEXT_LINE = 6.4, 3.9, 8
INK = (62, 62, 68)
BLUR = (1.0, 1.25)  # as sharp as the real photo, and a bit less sharp
# where the print is on each bottle: left, top, right, bottom, in dots from the bottle's own corner.
# Seen by eye. Bottle 61 is left out, because its print touches the green ribbon
PRINT = {
    46: (52, 436, 114, 450),
    47: (50, 439, 112, 454),
    48: (44, 440, 105, 456),
    49: (39, 438, 103, 453),
    50: (83, 436, 139, 454),
    51: (82, 436, 141, 451),
    52: (64, 399, 124, 414),
    53: (44, 404, 105, 417),
    54: (38, 406, 96, 420),
    55: (47, 409, 107, 423),
    56: (73, 409, 132, 424),
    57: (46, 412, 107, 426),
    58: (49, 405, 110, 420),
    62: (47, 344, 105, 359),
    63: (37, 350, 96, 364),
    64: (34, 359, 93, 373),
    65: (40, 370, 101, 383),
    66: (46, 375, 107, 390),
}
TOP_ROWS, AREA = range(46, 59), (1370, 625, 2535, 1705)
DOTS['('], DOTS[')'] = bytes.fromhex('00001C2241'), bytes.fromhex('41221C0000')


def fridge():
    """The photo, and the box round each pack, counted from 1."""
    packs = json.load(open(ROOT / 'work/real/by_eye.json'))['real_1_mands']
    photo = Image.open(ROOT / 'work/real/real_1_mands.jpg').convert('RGB')
    return photo, {i: p['box'] for i, p in enumerate(packs, 1)}


def without_print(a, box):
    """The bottle with its own date wiped out: the paper around it, spread over it."""
    x0, y0, x1, y1 = box
    mask = np.zeros(a.shape[:2], np.uint8)
    mask[y0:y1, x0:x1] = 255
    k = 1 / LARGER
    small = cv2.inpaint(
        cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_AREA),
        cv2.resize(mask, None, fx=k, fy=k, interpolation=cv2.INTER_NEAREST),
        5,
        cv2.INPAINT_TELEA,
    )
    clean = cv2.resize(small, a.shape[1::-1], interpolation=cv2.INTER_CUBIC)
    soft = cv2.GaussianBlur(mask, (0, 0), 4)[..., None] / 255
    return a * (1 - soft) + cv2.GaussianBlur(clean, (0, 0), 6) * soft


def new_date(photo, box, i):
    """Bottle i, five times larger, with a made-up date. Also that date, and where it is."""
    rng = random.Random(i)
    big = photo.crop(box)
    big = big.resize((big.width * LARGER, big.height * LARGER), Image.LANCZOS)
    x0, y0, x1, y1 = (LARGER * v for v in PRINT[i])
    a = without_print(np.array(big), (x0 - 10, y0 - 8, min(big.width, x1 + 12), y1 + 8))
    date = TODAY + dt.timedelta(days=rng.randint(-14, 14))
    ink = np.zeros(a.shape[:2], np.float32)
    for n, text in enumerate(
        (f'{date:%d/%m/%Y} GS003', f'{rng.randint(0, 23):02d}:{rng.randint(0, 59):02d}(S4)B')
    ):
        line = in_dots(
            text, TALL * LARGER, rng, 3
        ).resize((round(STEP * LARGER * len(text)), round(TALL * LARGER * 8 / 7)), Image.LANCZOS)
        y = round(y0 + n * NEXT_LINE * LARGER)
        there = ink[y:y + line.height, x0:x0 + line.width]
        line = np.asarray(line, np.float32)[:there.shape[0], :there.shape[1]] / 255
        there[:] = np.maximum(there, line)
    turn = cv2.getRotationMatrix2D((x0, y0), rng.uniform(0, 2.5), 1)
    ink = cv2.GaussianBlur(cv2.warpAffine(ink, turn, a.shape[1::-1]), (0, 0), 1.2)
    ink = .95 * np.clip(1.1 * ink, 0, 1)[..., None]
    at = [x0 - 6, y0 - 8, x0 + round(10 * STEP * LARGER) + 10, y0 + round(TALL * LARGER) + 8]
    return (
        Image.fromarray((a * (1 - ink) + np.array(INK) * ink).clip(0, 255).astype(np.uint8)),
        date,
        at,
    )


def photographed(picture, k, blur, seed):
    """The same thing on a phone photo: this much smaller, a little blurred, with a little grain."""
    p = picture.resize((round(picture.width * k), round(picture.height * k)), Image.LANCZOS)
    a = np.asarray(p.filter(ImageFilter.GaussianBlur(blur)), np.float32)
    grain = np.random.default_rng(seed).normal(0, 2.2, a.shape[:2])[..., None]
    return Image.fromarray((a + grain).clip(0, 255).astype(np.uint8))


def one_shelf(long, blur=BLUR[0]):
    """The two top rows as one photo, with a bottle this many dots long. Also the right answers."""
    photo, boxes = fridge()
    x0, y0, x1, y1 = AREA
    big = photo.crop(AREA).resize(((x1 - x0) * LARGER, (y1 - y0) * LARGER), Image.LANCZOS)
    k, answers = long / LONG / LARGER, []
    for i in TOP_ROWS:
        bottle, date, at = new_date(photo, boxes[i], i)
        b = [LARGER * (v - o) for v, o in zip(boxes[i], (x0, y0, x0, y0))]
        # only the part with the new print: the rest of the bottle is there already
        part = [
            max(0, at[0] - 40),
            max(0, at[1] - 30),
            min(bottle.width, at[0] + 360),
            min(bottle.height, at[1] + 110),
        ]
        big.paste(bottle.crop(part), (b[0] + part[0], b[1] + part[1]))
        answers.append({
            'pack': f'milk_{i}',
            'box': [round(v * k) for v in b],
            'expiry': str(date),
            'dates_covered': False,
        })
    return photographed(big, k, blur, 7), answers


def the_reader_alone(florence, sizes):
    from dates import read_dates
    from read_pack import STRIP, _strip
    photo, boxes = fridge()
    bottles = {i: new_date(photo, boxes[i], i) for i in PRINT}
    for blur in BLUR:
        for long in sizes:
            strips = []
            for i, (bottle, _, at) in bottles.items():
                k = long / bottle.height
                p = photographed(bottle, k, blur, i)
                strips += [_strip(p, [v * k for v in at], room)[0] for room in (.6, 1.5)]
            right = wrong = 0
            for n in range(0, len(strips), 8):
                for m, lines in enumerate(florence.read(florence.look(strips[n:n + 8], *STRIP)), n):
                    found = read_dates(lines[0][0], TODAY)[0] if lines else []
                    ways = {day for date in found for day in date['ways']}
                    true = list(bottles.values())[m // 2][1]
                    right += true in ways
                    wrong += bool(ways) and true not in ways
            print(
                f'blur {blur}, a bottle {long} dots long, digits {TALL / LONG * long:.0f} dots '
                f'tall: {right} of {len(strips)} looks right, {wrong} wrong',
                flush=True,
            )


if __name__ == '__main__':
    job, *rest = sys.argv[1:]
    if job == 'shelf':
        picture, answers = one_shelf(int(rest[0]))
        to = Path(rest[1])
        picture.save(to / f'milk_{rest[0]}.jpg', quality=93)
        (to / f'milk_{rest[0]}.answers.json').write_text(json.dumps(answers, indent=1))
        print(f'{len(answers)} bottles, {picture.width} by {picture.height} dots')
    else:
        from florence import Florence
        the_reader_alone(Florence(), [int(v) for v in rest])
