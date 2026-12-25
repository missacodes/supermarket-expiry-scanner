"""Practice shelves where one pack stands in front of another, as happens in a shop. Nothing is
stuck on: every pack keeps its own date.
    short   a smaller pack in front of a bigger one
    tall    a pack about as tall, which hides a quarter to 60% of the pack behind it

They are for building the tool, so they use the packs of the other hidden-date shelves again. The
plan is kept in in_front.json.
python practice_shelf/make_in_front.py
"""

import json
import random
from multiprocessing import Pool

import cv2
import numpy as np
from PIL import Image

from make_hidden_fair import PRIVATE, outline, put, still_seen
from make_hidden_test import BOARDS, H, HERE, OUT, W, pack
from make_shelf import TODAY, answers, bay, expiry

PLAN, SHELVES = HERE / 'in_front.json', 10


def pair(rng, way, names, outlines, room, out_of_date):
    """The first two packs that fit. out_of_date = the packs whose date has passed. One of the two
    has passed and the other has not, because that is when a mix-up does harm.
    """
    for behind in names:
        for front in names:
            a, b = outlines[behind], outlines[front]
            if (
                (behind in out_of_date) == (front in out_of_date)
                or max(a['high'], b['high']) > 1850
            ):
                continue
            tall, wide = b['high'] / a['high'], b['wide'] / a['wide']
            if way == 'short' and tall < .7 and wide < .95:
                x = rng.uniform(-.3 * b['wide'], a['wide'] - .7 * b['wide'])
            elif way == 'tall' and .8 < tall < 1.2 and wide > .4:
                hidden = rng.uniform(.25, .6) * a['wide']
                x = hidden - b['wide'] if rng.random() < .5 else a['wide'] - hidden
            else:
                continue
            if max(a['wide'], x + b['wide']) - min(0, x) <= room:
                return {
                    'behind': behind,
                    'front': front,
                    'way': way,
                    'x': round(x),
                    'down': rng.randint(15, 100),
                }
    raise SystemExit(f'no packs left for: {way}')


def make_plan():
    rng, every = random.Random(1812), answers()
    names = sorted({
        q[k]
        for f in ('hidden', 'hidden_fair')
        for s in json.load(open(HERE / f'{f}.json'))
        for r in s['rows']
        for q in r
        for k in ('behind', 'front')
        if q[k] and q[k][-3:] not in PRIVATE
    })
    out_of_date = {n for n in names if expiry(every[n + '.jpg'], TODAY) < TODAY}
    with Pool(3) as pool:
        outlines = dict(pool.imap_unordered(outline, names))
    ways, shelves, left = ['short', 'tall'] * 2 * SHELVES, [], []
    rng.shuffle(ways)
    for i in range(SHELVES):
        rows = []
        for r in range(2):
            row = []
            for k in range(2):
                if len(left) < 30:  # most packs were used: start again with all of them
                    left = rng.sample(names, len(names))
                q = pair(rng, ways.pop(), left, outlines, W / 2 - 160, out_of_date)
                left = [n for n in left if n not in (q['behind'], q['front'])]
                row.append(q)
            rows.append(row)
        shelves.append({'name': f'front_{i + 1:02d}', 'rows': rows})
    return shelves


def draw_shelf(job):
    """Draw one shelf from the plan, and keep its right answers in a file beside it."""
    number, plan = job
    cv2.setNumThreads(1)
    rng, every = np.random.default_rng(1200 + number), answers()
    pic, truth = bay(W, H, BOARDS, rng), []
    for shelf, (row, board) in enumerate(zip(plan['rows'], BOARDS), 1):
        for k, q in enumerate(row):
            (a, date), b = pack(q['behind']), pack(q['front'])[0]
            high, wide = a.shape[:2]
            all_of_it = max(wide, q['x'] + b.shape[1]) - min(0, q['x'])
            start, floor = int(W * (k + .5) / 2 - all_of_it / 2 - min(0, q['x'])), board[0]
            back = put(pic, a, start, floor - high, board)
            front = put(pic, b, start + q['x'], floor + q['down'] - b.shape[0], board)
            x0, y0, x1, y1 = (int(v) for v in date)
            on_date = front[0][floor - high + y0:floor - high + y1, start + x0:start + x1]
            for name, box, hidden in (
                (q['behind'], still_seen(back[0], front[0], high, wide), float(on_date.mean())),
                (q['front'], front[1], 0),
            ):
                truth.append({
                    'pack': name,
                    'shelf': shelf,
                    'expiry': expiry(every[name + '.jpg'], TODAY).isoformat(),
                    # how much of the date is behind the other pack
                    'dates_covered': hidden > .05,
                    'hidden': round(hidden, 2),
                    'way': q['way'],
                    'box': box,
                })
    pic += rng.normal(0, 1.3, (H, W, 1))  # a little camera grain
    Image.fromarray(
        np.clip(pic, 0, 255).astype(np.uint8)
    ).save(OUT / f"{plan['name']}.jpg", quality=93, subsampling=0)
    json.dump(truth, open(OUT / f"{plan['name']}.answers.json", 'w'), indent=1)
    return plan['name']


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    if not PLAN.exists():
        json.dump(make_plan(), open(PLAN, 'w'), indent=1)
    with Pool(3) as pool:
        print(*pool.imap_unordered(draw_shelf, enumerate(json.load(open(PLAN)), 1)))
