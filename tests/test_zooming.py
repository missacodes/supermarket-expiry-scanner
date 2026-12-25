"""Does the tool find a date wherever it is printed on a pack, and does it zoom in as it should?

The packs are drawn, and so is Florence-2: a pretend one, that really looks at the pictures it gets.
A line of print is a coloured bar. The colour says which line it is, and how far along it you are.
So the pretend Florence-2 knows how big the line looks in each picture, which way up it is, and
which letters are cut off. It can only read print that is the right way up, and not too small or too
big.
python tests/test_zooming.py          (--keep, to save the looks as they are now)
"""

import datetime as dt
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scanner'))
from boxes import area, inside
from decide import decide
from read_pack import read_packs

TODAY = dt.date(2022, 4, 5)
SEES, READS, TOO_BIG = 10, 14, 150  # how many dots tall print must look, in the picture it is given
DOTTED = 62  # print made of dots falls apart when it is shown bigger than this
GREY, STEP = 120, 17


def line(text, x, y, tall, turn=0, shy=False, dotted=False):
    """One line of print, with its corner here. turn = 90 if it runs down the pack, 270 if it runs
    up. shy = asked for a date, Florence-2 does not point at it.
    """
    long = round(.55 * tall * len(text))
    w, h = (tall, long) if turn else (long, tall)
    return {
        'text': text,
        'box': [x, y, x + w, y + h],
        'turn': turn,
        'shy': shy,
        'most': DOTTED if dotted else TOO_BIG,
    }


def drawn(lines, size, first=0):
    """A pack with these lines on it. first = the number of its first line: each has its own colour.
    """
    a = np.full((size[1], size[0], 3), GREY, np.uint8)
    for i, l in enumerate(lines, first):
        x0, y0, x1, y1 = l['box']
        along = np.linspace(0, 255, (y1 - y0) if l['turn'] else (x1 - x0))
        if l['turn'] == 270:
            along = along[::-1]
        bar = np.broadcast_to(along[:, None] if l['turn'] else along[None], (y1 - y0, x1 - x0))
        there = a[max(0, y0):y1, max(0, x0):x1]
        bar = bar[max(0, -y0):, max(0, -x0):][:there.shape[0], :there.shape[1]]
        there[..., 0], there[..., 1], there[..., 2] = 255, bar, 15 + STEP * i
    return Image.fromarray(a)


class Pretend:
    """Knows what each colour says, but not where anything is."""

    def __init__(self, packs):
        self.lines = [l for pack in packs for l in pack]
        self.looks = []  # how tall and how wide the date looked in every picture

    def see(self, picture, width, height, lines):
        a = np.asarray(picture.convert('RGB').resize((width, height), Image.BICUBIC)).astype(int)
        out = []
        for i, l in enumerate(lines):
            sure = (a[..., 0] > 235) & (abs(a[..., 2] - 15 - STEP * i) < 7)
            if sure.sum() < 12:
                continue
            ys, xs = np.where(sure)
            y0, x0 = max(0, ys.min() - 14), max(0, xs.min() - 14)
            near = a[y0:ys.max() + 15, x0:xs.max() + 15, 0] > (255 + GREY) / 2
            down, across = np.where(near.any(1))[0], np.where(near.any(0))[0]
            box = [x0 + across[0], y0 + down[0], x0 + across[-1] + 1, y0 + down[-1] + 1]
            # which way does the writing run?
            along = a[..., 1]
            flat = along[sure & (np.arange(width) < np.median(xs))]
            rest = along[sure & (np.arange(width) >= np.median(xs))]
            right = rest.mean() - flat.mean() if len(flat) and len(rest) else 0
            top = along[sure & (np.arange(height)[:, None] < np.median(ys))]
            low = along[sure & (np.arange(height)[:, None] >= np.median(ys))]
            down = low.mean() - top.mean() if len(top) and len(low) else 0
            upright = right > abs(down)
            n, start, end = len(l['text']), along[sure].min() / 255, along[sure].max() / 255
            text = l['text'][round(start * n + .2):round(end * n - .2) + (end > .98)]
            tall = box[3] - box[1] if abs(right) > abs(down) else box[2] - box[0]
            out.append({**l, 'seen': text, 'at': box, 'tall': tall, 'upright': upright})
        return out

    def look(self, pictures, width=768, height=768):
        seen = np.empty(len(pictures), object)
        for i, p in enumerate(pictures):
            seen[i] = {'lines': self.see(p, width, height, self.lines), 'size': (width, height)}
            dates = [l for l in seen[i]['lines'] if l['text'] == self.lines[0]['text']]
            self.looks.append([int(dates[0]['tall']), len(dates[0]['seen'])] if dates else 0)
        return seen

    def ask(self, seen, task, words='', sizes=None, longest=64):
        out = []
        for s, size in zip(seen, sizes):
            k = [size[j % 2] / s['size'][j % 2] for j in range(4)]
            place = lambda l: [v * q for v, q in zip(l['at'], k)]
            some = [l for l in s['lines'] if l['tall'] >= SEES]
            if task == '<OCR_WITH_REGION>':
                # it lists the writing from top to bottom, until it runs out of room
                some = sorted(some, key=lambda l: l['at'][1])[:longest // 27]
                some = [l for l in some if l['upright']]
                b = [place(l) for l in some]
                out.append({
                    'quad_boxes': [[x0, y0, x1, y0, x1, y1, x0, y1] for x0, y0, x1, y1 in b],
                    'labels': [l['seen'] for l in some],
                })
            else:
                date = re.compile(r'[0-9]{1,2}[/ ]([0-9]{1,2}|[A-Z]{3})')
                out.append(
                    {'bboxes': [place(l) for l in some if date.search(l['text']) and not l['shy']]}
                )
        return out

    def read(self, seen, by_line=False, shape=None):
        out = []
        for s in seen:
            w, h = s['size']
            some = [
                l
                for l in s['lines']
                if l['upright'] and READS <= l['tall'] <= l['most'] and l['seen']
            ]
            some.sort(key=lambda l: l['at'][1])
            share = lambda b: (b[0] / w, b[1] / h, b[2] / w, b[3] / h)
            if by_line:
                out.append([(l['seen'], [.99] * len(l['seen']), share(l['at'])) for l in some])
            else:
                text = ' '.join(l['seen'] for l in some)
                out.append([(text, [.99] * len(text), None)] if text else [])
        return out


def scanned(*packs, size=(800, 1200)):
    """What the tool makes of these packs, and every look it took."""
    florence = Pretend(packs)
    first = [sum(map(len, packs[:i])) for i in range(len(packs))]
    spots = read_packs(florence, [drawn(p, size, k) for p, k in zip(packs, first)], TODAY)
    return [decide(s, TODAY) for s in spots], florence.looks


EXP = 'EXP 16/08/2022'
WORDS = [
    'KEEP COOL', 'SERVES 2 TO 4', 'NET 500 G', 'LOT 4471 B', 'STORE FLAT', '1250 KJ', 'OPEN 3 D'
]
MIDDLE = line(EXP, 300, 600, 40)
OTHER = [line(t, 100, 100 + 110 * i, 36) for i, t in enumerate(WORDS)]
fine = ('fine', '2022-08-16')
cases = [
    # name, what is printed, the state and the date
    ('a date in the middle', [MIDDLE], *fine),
    ('it runs down the pack', [line(EXP, 60, 400, 36, turn=90)], *fine),
    ('it runs up the pack', [line(EXP, 700, 400, 36, turn=270)], *fine),
    ('small print', [line(EXP, 300, 600, 17)], *fine),
    ('printed in dots', [line(EXP, 300, 600, 40, dotted=True)], *fine),
    ('under other writing, and hard to spot', [line(EXP, 300, 1000, 30, shy=True), *OTHER], *fine),
    ('tiny print: found, but too small to trust', [line(EXP, 300, 600, 9)], 'not sure', None),
    ('right along the bottom edge', [line(EXP, 20, 1140, 40)], 'not sure', None),
    (
        'the edge of the pack cuts the date off',
        [line('USE BY 16 AUG 2021', 514, 600, 40)],
        'not sure',
        None,
    ),
    ('no date, only other writing', OTHER, 'no date', None),
    ('nothing printed at all', [line('XXXX', 300, 600, 40)], 'no date', None),
    (
        'the day it was made, far away from the date',
        [line('16/03/2022', 100, 1000, 40), line(EXP, 300, 200, 40)],
        'not sure',  # it may belong to another pack
        None,
    ),
    (
        'two dates under each other',
        [line('16/08/2022', 300, 660, 40), line('16/03/2022', 300, 600, 40)],
        *fine,
    ),
]
# how tall the date looked in every picture of it, for a few of these. A change here means that the
# tool looks at packs in another way, and then the practice shelves have to be scanned again
KNOWN = ROOT / 'tests/zooming.json'


def about_the_same(a, b):
    return (
        len(a) == len(b)
        and all(
            x == y if not x or not y else abs(x[0] - y[0]) < 3 and abs(x[1] - y[1]) < 2
            for x, y in zip(a, b)
        )
    )


def main(keep):
    wrong, now = [], {}
    for name, lines, state, date in cases:
        (d,), now[name] = scanned(lines)
        if (d['state'], str(d['date']) if d['date'] else None) != (state, date):
            wrong.append(
                f"{name}: {d['state']} {d['date']}, but should be {state} {date}. {d['why']}"
            )
        true = [l['box'] for l in lines if '16' in l['text']]
        for place in d['at'] if d['date'] else []:
            # the place holds one of the dates, and not much more
            if not any(inside(box, place) > .9 and area(place) < 3 * area(box) for box in true):
                wrong.append(f'{name}: the date is not at {place}, but at {true}')
    # many packs at once: every pack must get its own date
    days = [dt.date(2022, 1, 10) + dt.timedelta(days=9 * i) for i in range(14)]
    many, _ = scanned(
        *[
            [line(f'EXP {day:%d/%m/%Y}', 40 + 20 * i, 80 + 70 * i, 24 + 2 * i)]
            for i, day in enumerate(days)
        ]
    )
    if [d['date'] for d in many] != days:
        wrong.append(f'14 packs at once: {[str(d["date"]) for d in many]}')
    if keep:
        KNOWN.write_text(json.dumps(now, default=int))
    for name, looks in json.loads(KNOWN.read_text()).items():
        if not about_the_same(looks, now[name]):
            wrong.append(f'{name}: the looks changed from {looks} to {now[name]}')
    looks = sum(len(l) for l in now.values())
    print(
        'WRONG:\n  ' + '\n  '.join(map(str, wrong))
        if wrong
        else f'{len(cases) + 1} packs, every date found, and {looks} looks as before'
    )
    return bool(wrong)


if __name__ == '__main__':
    sys.exit(main(keep='--keep' in sys.argv))
