"""Sixteen more practice shelves with UK dates, for a fair test: other packs, and labels the tool
was never improved on. Still made up, so still not proof. Only photos of real UK packs can be that.
How often each way of writing a date comes up follows 142 photos of real UK packs, looked at by eye:
8 in 10 show only "22 JAN". New here: "PACKED ON" next to "USE BY", reduced stickers, times right
behind the date, dates without any words, months only, grey ink, dates that run up the pack, and
print straight on the pack instead of on a label.
The plan is kept in uk_more.json, so the same shelves can be made again.
python practice_shelf/make_uk_more.py
"""

import calendar
import datetime as dt
import json
import random
from multiprocessing import Pool
from pathlib import Path
import cv2
import numpy as np
from cut_out import cut_out
from make_shelf import ROOT, TODAY, answers, date_boxes, photos
from make_twenty import GAP, WIDE, width
from make_uk import SOLID, one, stick

HERE = Path(__file__).resolve().parent
FONTS = SOLID + [
    'Andale Mono.ttf', 'Verdana Bold.ttf', 'Tahoma Bold.ttf', 'Trebuchet MS Bold.ttf', 'Impact.ttf'
]
WRITTEN = {  # how a date is written, and how many in 100 are written that way
    '%d %b': 56,
    '%d%b': 5,
    '%d %b %y': 8,
    '%d/%m/%Y': 12,
    '%d %b?': 4,
    '%d %B': 3,
    '%d %b %Y': 4,
    '%b %Y': 4,
    '%d/%m/%y': 2,
    '%d.%m.%y': 2,
}
# packs whose own print shows a name, an email or a signature
PRIVATE = {86, 122, 148, 169, 193, 495, 506, 537, 539, 580, 622, 647}


def two_ways(day, how):
    """Can this date be read in another way too? 25/10/21 could also be 21 October 2025. By the
    rules the tool may then say "not sure". A year with four digits, or a month in letters, is
    clear.
    """
    return how in ('%d/%m/%y', '%d.%m.%y') and 18 <= day.day <= 26


def one_label(rng):
    """Make up one label: what it says, how it is printed, and the use-by date it really has."""
    use = TODAY + dt.timedelta(days=rng.choice([-1, 0, 1] + [*range(-45, 46)]))
    how = rng.choices(list(WRITTEN), list(WRITTEN.values()))[0]
    if how == '%b %Y':  # a month only: it is fine until the last day of that month
        use = (TODAY.replace(day=15) + dt.timedelta(days=30 * rng.randint(-3, 5)))
        use = use.replace(day=calendar.monthrange(use.year, use.month)[1])
    # small letters now and then, capitals otherwise
    say = lambda day: (day.strftime(how[:-1]) if how.endswith('?') else day.strftime(how).upper())
    dots, words = (
        rng.random() < .5,
        rng.choices(
            ['USE BY', 'USE BY:', 'Use by', 'BEST BEFORE', 'BBE', ''], [34, 8, 14, 14, 5, 25]
        )[0],
    )
    if how == '%b %Y' and words:
        words = rng.choice(['BEST BEFORE END', 'BBE', 'BEST BEFORE END:'])
    clock = f'{rng.randint(0, 23):02d}:{rng.randint(0, 59):02d}'
    code = rng.choice([
        f'L{rng.randint(1000, 9999)} {clock}',
        f'{clock} {rng.choice("ABCD")}{rng.randint(1, 9)}',
        f'{rng.choice("ABCDEFG")}{rng.randint(100, 999)}',
        clock,
        f'L{rng.randint(1, 365):03d} {rng.randint(1, 9)}',
    ])
    date = say(use)
    same_line = rng.random() < .2  # the time right behind the date
    if same_line:
        behind = [clock, f'L{rng.randint(1, 9)} {clock}', f'{clock} P{rng.randint(1, 9)}']
        date = f'{date} {rng.choice(behind)}'
    if not words:
        lines = [('date', date)]
    elif rng.random() < .55:
        lines = [('date', f'{words} {date}')]
    else:
        lines = [('text', words), ('date', date)]
    before = lambda a, b: say(use - dt.timedelta(days=rng.randint(a, b)))
    extra = rng.random()
    if how != '%b %Y' and words and extra < .2:
        made = f'{rng.choice(["PACKED ON", "PACKED", "Packed on:"])} {before(3, 9)}'
        lines.insert(rng.choice([0, len(lines)]), ('date', made))
    elif how != '%b %Y' and words and extra < .35:
        lines.insert(0, ('date', f'DISPLAY UNTIL {before(1, 4)}'))
    if not same_line and rng.random() < .65:
        lines.append(('code', code))
    if rng.random() < .6:
        pounds = f'£{rng.randint(1, 9)}.{rng.choice(["00", "25", "50", "75"])}'
        lines.append((
            'text',
            rng.choice([
                f'{rng.randint(200, 900)}g   {pounds}',
                f'0.{rng.randint(210, 980)} kg   £{rng.randint(4, 19)}.{rng.randint(10, 99)}/kg',
                '1.136 litres   2 pints',
                'Serves 4   35-40 mins',
                '6 x 25g',
                'Save 1/3',
                f'2 for £{rng.randint(3, 6)}',
                'UK GB 4021 EC',
                '1.7% fat',
                'Freeze by date shown',
            ]),
        ))
    if rng.random() < .12:
        now = f'{rng.randint(20, 95)}p'
        lines.insert(0, ('text', f'WAS £{rng.randint(1, 5)}.{rng.randint(10, 99)} NOW {now}'))
        lines.insert(0, ('text', 'REDUCED TO CLEAR'))
    elif rng.random() < .4:
        lines.insert(
            0,
            (
                'text',
                rng.choice([
                    'KEEP REFRIGERATED',
                    'Keep below 5°C',
                    'Once opened, use within 2 days',
                    'Keep frozen at -18°C',
                    'Consume within 3 days of opening',
                ]),
            ),
        )
    look = rng.random()
    reduced = lines[0][1] == 'REDUCED TO CLEAR'
    ink = rng.choice([(24, 24, 26), (24, 24, 26), (38, 44, 92), (92, 92, 98)])
    return {
        'expiry': use.isoformat(),
        'two ways': two_ways(use, how),
        'lines': lines,
        'dots': dots and not reduced,
        'tall': rng.randint(22, 44),
        'font': rng.choice(FONTS),
        'left': rng.random() < .5,
        'turn': round(rng.uniform(-6, 6) + (90 if rng.random() < .05 else 0), 1),
        'blur': round(rng.uniform(.5, 1.3), 2),
        # "own": print straight on the pack, on its own colour
        'paper': (250, 222, 70)
        if reduced
        else 'own'
        if look < .45
        else (
            (30, 40, 110)
            if look < .53
            else rng.choice([(247, 246, 242), (252, 252, 250), (238, 236, 228), (226, 233, 240)])
        ),
        'ink': (246, 246, 240) if .45 <= look < .53 and not reduced else ink,
    }


def fits(n, labels):
    """The first of these labels that fits on the pack, over its old date."""
    rgba, M = cut_out(n, photos(n), ROOT / 'work/masks')
    q = np.concatenate([
        cv2.perspectiveTransform(
            np.float32([[x, y] for x in b[::2] for y in b[1::2]]).reshape(-1, 1, 2), M
        ).reshape(-1, 2)
        for b in date_boxes(answers()[n + '.jpg'])
    ])
    old = [*q.min(0), *q.max(0)]
    for l in labels:
        if l['paper'] == 'own':
            # the colour the pack has round its old date, and ink that can be seen on it
            x0, y0, x1, y1 = (
                max(0, int(v)) for v in (old[0] - 60, old[1] - 60, old[2] + 60, old[3] + 60)
            )
            near = rgba[y0:y1, x0:x1]
            paper = np.median(near[near[..., 3] > 250][:, :3], axis=0)
            l['paper'] = [int(v) for v in paper]
            if paper.mean() < 120:
                l['ink'] = [246, 246, 240]
        if stick(rgba, old, l, 0):
            return l
    return None


def plan(widths, many=16):
    rng = random.Random(1512)
    packs = sorted(widths)
    rng.shuffle(packs)
    out = []
    while len(out) < many:
        for _ in range(4000):
            six = rng.sample(packs, 6)
            rows = [six[:3], six[3:]]
            if all(sum(widths[n] for n in r) + 4 * GAP <= WIDE for r in rows):
                break
        # a pack with no room for a label is never used
        labels = {n: fits(n, [one_label(rng) for _ in range(8)]) for n in six}
        packs = [p for p in packs if p not in six or labels[p]]
        if all(labels.values()):
            packs = [p for p in packs if p not in six]
            out.append({'name': f'uk_{len(out) + 9:02d}', 'rows': rows, 'labels': labels})
    return out


if __name__ == '__main__':
    f = HERE / 'uk_more.json'
    of = lambda g: {n for s in json.load(open(HERE / f'{g}.json')) for r in s['rows'] for n in r}
    with Pool(2) as pool:
        if not f.exists():
            names = sorted(
                n for n in (of('twenty') | of('fresh')) - of('uk') if int(n[-5:]) not in PRIVATE
            )
            json.dump(plan(dict(zip(names, pool.map(width, names)))), open(f, 'w'), indent=1)
        print(*pool.imap_unordered(one, enumerate(json.load(open(f)), 9)))
