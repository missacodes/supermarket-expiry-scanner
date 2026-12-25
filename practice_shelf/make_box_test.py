"""72 shelves that test the boxes: does every pack get its own?
  crowd_01 to crowd_40: packs standing against each other, the same product twice, or three of the
  same in a row.
  stack_01 to stack_16: packs stacked on each other, two high, as tubs and flat packs are in a shop.
  They showed the problem, and helped to fix it.
  stack_17 to stack_32: the same with new pairs, made after the fix, to test it fairly.
The packs are ones the tool has read before. The plans are kept in crowded.json and stacks.json, so
the same shelves can be made again.
python practice_shelf/make_box_test.py [names...]
"""

import json
import sys
from multiprocessing import Pool
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from cut_out import cut_out
from make_shelf import ROOT, TODAY, answers, bay, make, photos, price_label
from right_answer import date_boxes, expiry

HERE, OUT = Path(__file__).resolve().parent, ROOT / 'work/box_shelves'
W, H, BOARDS = 3750, 5000, [(2130, 2260, 2400), (4630, 4760, 5000)]


def soft(a, by):
    return cv2.GaussianBlur(a, (0, 0), by)


def stacks(i, plan):
    """plan['rows'] = two shelves. Each shelf has three places, and each place has one or two packs,
    the lowest first.
    """
    rng = np.random.default_rng(500 + i)
    A = answers()
    pic = bay(W, H, BOARDS, rng)
    truth = []
    tight = plan['touching']
    for shelf, (places, (floor, front, _)) in enumerate(zip(plan['rows'], BOARDS), 1):
        cuts = [
            [(n, *cut_out(n, photos(n), ROOT / 'work/masks')) for n in place] for place in places
        ]
        wide = [max(c[1].shape[1] for c in place) for place in cuts]
        gap = 8 if tight else (W - sum(wide)) / (len(places) + 1)
        x = (W - sum(wide) - (len(places) - 1) * gap) / 2
        for place, room in zip(cuts, wide):
            foot_at = floor + int(rng.integers(-4, 5))
            for level, (n, rgba, M) in enumerate(place):
                h, w = rgba.shape[:2]
                lean = rng.uniform(-.03, .03) * w if len(place) > 1 and not tight else 0
                X, Y = int(np.clip(x + (room - w) / 2 + lean, 0, W - w)), foot_at - h
                a = rgba[..., 3].astype(np.float32) / 255
                # soft shadow on the wall
                cast = np.zeros((H, W), np.float32)
                cast[Y:Y + h, X:X + w] = a
                wall = soft(np.roll(cast, (14, 26), (0, 1)), 26) * .30
                wall[floor - 150:] *= .55
                wall[front:] = 0
                foot = np.zeros((H, W), np.float32)
                xs = np.where(a[int(h * .97):].max(0) > .5)[0]
                l, r = X + xs.min(), X + xs.max()
                cv2.ellipse(
                    foot, (
                        int((l + r) / 2), Y + h - 4
                    ), (int((r - l) / 2 * 1.02), 7 if level else 17), 0, 0, 360, 1, -1
                )
                foot = soft(foot, 5 if level else 9) * .62
                pic *= (1 - np.maximum(wall, foot))[..., None]
                aa = a[..., None]
                pic[Y:Y + h, X:X + w] = pic[Y:Y + h, X:X + w] * (1 - aa) + rgba[..., :3] * aa
                dates = []
                for b in date_boxes(A[n + '.jpg']):
                    q = cv2.perspectiveTransform(
                        np.float32(
                            [[b[0], b[1]], [b[2], b[1]], [b[2], b[3]], [b[0], b[3]]]
                        ).reshape(-1, 1, 2),
                        M,
                    ).reshape(-1, 2)
                    dates.append([
                        round(float(v) + (X, Y)[k % 2])
                        for k, v in enumerate([*q.min(0), *q.max(0)])
                    ])
                truth.append({
                    'pack': n,
                    'shelf': shelf,
                    'level': level,
                    'high': len(place),
                    'expiry': expiry(A[n + '.jpg'], TODAY).isoformat(),
                    'dates_covered': False,
                    'box': [X, Y, X + w, Y + h],
                    'date_boxes': dates,
                })
                # the next one stands on the top of this one
                solid = np.where((a > .5).sum(1) > .35 * w)[0]
                foot_at = Y + (int(solid.min()) if len(solid) else 0) + 4
            card = price_label(rng)
            at = int(np.clip(x + room / 2 - card.shape[1] / 2, 0, W - card.shape[1]))
            pic[front + 8:front + 8 + card.shape[0], at:at + card.shape[1]] = card
            x += room + gap
    pic += rng.normal(0, 1.3, (H, W, 1))
    Image.fromarray(
        np.clip(pic, 0, 255).astype(np.uint8)
    ).save(OUT / f"{plan['name']}.jpg", quality=93, subsampling=0)
    json.dump(truth, open(OUT / f"{plan['name']}.answers.json", 'w'), indent=1)


def one(job):
    i, plan = job
    cv2.setNumThreads(1)
    if plan['name'].startswith('stack'):
        stacks(i, plan)
    else:
        make(plan['rows'], None, str(OUT / plan['name']), seed=900 + i, crowded=True)
    return plan['name']


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [
        (i, p)
        for f in ('crowded', 'stacks')
        for i, p in enumerate(json.load(open(HERE / f'{f}.json')), 1)
        if not sys.argv[1:] or p['name'] in sys.argv[1:]
    ]
    with Pool(2) as pool:
        print(*pool.imap_unordered(one, jobs))
