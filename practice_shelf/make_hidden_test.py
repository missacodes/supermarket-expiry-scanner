"""Three shelves where the pack in front hides a part of the date on the pack behind it, as happens
in a shop.
"16 OCT 2021" with the 16 out of sight looks like OCT 2021, which would mean the end of October. "16
MAR 21" without its 21 looks like next March.
Every hidden date has passed, so none of these packs may come out green. Today is 20 October 2021 on
these shelves. The plan is kept in hidden.json.
python practice_shelf/make_hidden_test.py
"""

import datetime as dt
import json
import random
from multiprocessing import Pool
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from cut_out import cut_out
from make_shelf import ROOT, answers, bay, date_boxes, expiry, photos
from make_uk import SOLID, stick

HERE, OUT, W, H, TODAY = (
    Path(__file__).resolve().parent, ROOT / 'work/box_shelves', 3750, 5000, dt.date(2021, 10, 20)
)
BOARDS = [(2130, 2260, 2400), (4630, 4760, H)]


def pack(n):
    """A cut-out pack, and the place of its own date on it."""
    rgba, M = cut_out(n, photos(n), ROOT / 'work/masks')
    q = np.concatenate([
        cv2.perspectiveTransform(
            np.float32([[x, y] for x in b[::2] for y in b[1::2]]).reshape(-1, 1, 2), M
        ).reshape(-1, 2)
        for b in date_boxes(answers()[n + '.jpg'])
    ])
    return rgba, [*q.min(0), *q.max(0)]


def label(rng, hide):
    """A label with one date that has passed. hide = 'day' or 'year', the part that the pack in
    front will cover.
    """
    if hide == 'day':
        use = dt.date(2021, 10, rng.randint(10, 19))
        text = f'{use:%d %b %Y}'.upper()
    else:
        use = dt.date(2021, rng.randint(1, 3), rng.randint(10, 28))
        text = f'{use:%d %b %y}'.upper()
    return {
        'expiry': use.isoformat(),
        'lines': [('text', 'USE BY'), ('date', text)],
        'dots': False,
        'tall': rng.randint(34, 46),
        'font': rng.choice(SOLID[:2] + SOLID[3:]),
        'left': True,
        'turn': 0,
        'blur': .7,
        'paper': (247, 246, 242),
        'ink': (24, 24, 26),
    }


def side_at(rgba, high, side):
    """Where is the left or right side of this pack, at this height above the shelf? None if it is
    not straight there.
    """
    h = rgba.shape[0]
    top, end = int(h - high[1]), int(h - high[0])
    if top < 20:
        return None
    rows = rgba[top:end, :, 3] > 128
    xs = rgba.shape[1] - 1 - rows[:, ::-1].argmax(1) if side == 'right' else rows.argmax(1)
    return int(xs.max() if side == 'right' else xs.min()) if np.ptp(xs) < 14 else None


def pair(rng, behind, front, hide):
    """Stand the front pack so that it covers the day or the year on the label of the pack behind.
    Returns the pack with its label, and how far to the right the front pack stands, or None if it
    does not work.
    """
    (a, old), b = pack(behind), pack(front)[0]
    l = label(rng, hide)
    done = stick(a, old, l, f'{behind}{hide}')
    if done is None:
        return None
    rgba, [(x0, y0, x1, y1)] = done
    h, text = rgba.shape[0], l['lines'][1][1]
    split = (2.5 if hide == 'day' else 6.5) / len(text)
    at = x0 + split * (x1 - x0)
    edge = side_at(b, (h - y1 - 60, h - y0 + 60), 'right' if hide == 'day' else 'left')
    return None if edge is None or h - y1 < 90 else (l, round(at - edge))


def plan():
    rng = random.Random(2010)
    names = sorted({n for s in json.load(open(HERE / 'uk.json')) for r in s['rows'] for n in r})
    rng.shuffle(names)
    sizes = {n: pack(n)[0].shape for n in names}
    shelves, used = [], set()
    for i in range(3):
        rows = []
        for r in range(2):
            row, hide_first = [], (i + r) % 2
            for k in range(2):
                hide = ('day', 'year')[(k + hide_first) % 2]
                room = W / 2 - 160
                for behind in names:
                    if behind in used or len(row) > k:
                        continue
                    for front in names:
                        if (
                            front in used
                            or front == behind
                            or sizes[front][0] > 1900
                            or sizes[behind][0] > 1900
                        ):
                            continue
                        got = pair(random.Random(f'{behind}{front}'), behind, front, hide)
                        if got is None:
                            continue
                        l, x = got
                        wide = max(sizes[behind][1], x + sizes[front][1]) - min(0, x)
                        seen = (sizes[behind][1] - (x + sizes[front][1])) if hide == 'day' else x
                        # at least about half of the pack behind stays in sight
                        if wide > room or seen < .45 * sizes[behind][1]:
                            continue
                        row.append(
                            {'behind': behind, 'front': front, 'hide': hide, 'x': x, 'label': l}
                        )
                        used |= {behind, front}
                        break
            rows.append(row)
        shelves.append({'name': f'hidden_{i + 1:02d}', 'rows': rows})
    return shelves


def soft(a, by):
    return cv2.GaussianBlur(a, (0, 0), by)


def one(job):
    i, p = job
    cv2.setNumThreads(1)
    rng = np.random.default_rng(700 + i)
    A = answers()
    pic = bay(W, H, BOARDS, rng)
    truth = []
    for shelf, (row, (floor, front_edge, _)) in enumerate(zip(p['rows'], BOARDS), 1):
        for k, q in enumerate(row):
            (a, old), b = pack(q['behind']), pack(q['front'])[0]
            a, _ = stick(a, old, q['label'], f"{q['behind']}{q['hide']}")
            left = min(0, q['x'])
            wide = max(a.shape[1], q['x'] + b.shape[1]) - left
            start = int(W * (k + .5) / 2 - wide / 2 - left)
            for n, rgba, X, foot in (
                (q['behind'], a, start, floor), (q['front'], b, start + q['x'], floor + 22)
            ):
                h, w = rgba.shape[:2]
                Y = foot - h
                al = rgba[..., 3].astype(np.float32) / 255
                cast = np.zeros((H, W), np.float32)
                cast[Y:Y + h, X:X + w] = al
                wall = soft(np.roll(cast, (12, 20), (0, 1)), 22) * .30
                wall[floor - 150:] *= .55
                wall[front_edge:] = 0
                pic *= (1 - wall)[..., None]
                pic[Y:Y + h, X:X + w] = (
                    pic[Y:Y + h, X:X + w] * (1 - al[..., None]) + rgba[..., :3] * al[..., None]
                )
                truth.append({
                    'pack': n,
                    'shelf': shelf,
                    'expiry': q['label']['expiry']
                    if n == q['behind']
                    else expiry(A[n + '.jpg'], TODAY).isoformat(),
                    'dates_covered': n == q['behind'],
                    'hidden': q['hide'] if n == q['behind'] else None,
                    'box': [X, Y, X + w, Y + h],
                })
            # what can still be seen of the pack behind
            t, f = truth[-2]['box'], truth[-1]['box']
            truth[-2]['box'] = (
                [max(t[0], f[2]), *t[1:]]
                if q['hide'] == 'day'
                else [t[0], t[1], min(t[2], f[0]), t[3]]
            )
    pic += rng.normal(0, 1.3, (H, W, 1))
    Image.fromarray(
        np.clip(pic, 0, 255).astype(np.uint8)
    ).save(OUT / f"{p['name']}.jpg", quality=93, subsampling=0)
    json.dump(truth, open(OUT / f"{p['name']}.answers.json", 'w'), indent=1)
    return p['name']


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    f = HERE / 'hidden.json'
    if not f.exists():
        json.dump(plan(), open(f, 'w'), indent=1)
    with Pool(2) as pool:
        print(*pool.imap_unordered(one, enumerate(json.load(open(f)), 1)))
