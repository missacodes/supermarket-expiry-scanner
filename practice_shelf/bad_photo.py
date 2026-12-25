"""Photograph practice shelves badly, the way it happens in a busy shop.
    shaken    the hand moved while the photo was taken
    unsharp   the phone focused on something else
    dark      little light, so the phone made the picture brighter and smoothed the grain away
    lamp      a light shines on the film, over a part of every date
    side      taken from the side, with the phone tilted

A bad photo may turn packs orange. It may never turn an out-of-date pack green.
The shelves are the same as before, so the right answers are known. The plan is kept in
bad_photos.json.
python practice_shelf/bad_photo.py [KIND...]    makes work/shelves/bad_KIND_NUMBER.jpg
"""

import json
import sys
from multiprocessing import Pool
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from second_photo import moved

SHELVES, PLAN = HERE.parent / 'work/shelves', HERE / 'bad_photos.json'
# how strong each fault is, from mild to bad, for the four shelves of a kind
STRONG = {
    'shaken': [7, 11, 15, 20],  # how far the hand moved, in dots of the photo
    'unsharp': [2.5, 3.5, 4.5, 6],  # how wide one point is smeared out, in dots
    'dark': [90, 45, 25, 14],  # how much light one white dot catches
    'lamp': [.3, .4, .5, .6],  # how much of each date the light covers
    'side': [18, 25, 32, 38],  # how far round the side, in degrees
}
# half of the shelves have the date that was really printed on the packs, half have UK dates
BASE = {
    'shaken': ['fresh_01', 'uk_01', 'fresh_04', 'uk_04'],
    'unsharp': ['fresh_05', 'uk_02', 'fresh_08', 'uk_05'],
    'dark': ['fresh_06', 'uk_03', 'fresh_09', 'uk_07'],
    'lamp': ['fresh_07', 'uk_06', 'fresh_10', 'uk_08'],
    'side': ['fresh_12', 'uk_01', 'fresh_13', 'uk_06'],
}
SAME = np.eye(3)


def shaken(photo, far, rng, dates):
    """The hand draws a short, bent line while the photo is taken."""
    size = 2 * int(far) + 5
    fine = 8
    line = np.zeros((size * fine, size * fine), np.float32)
    turn, bend = rng.uniform(0, np.pi), rng.uniform(-.9, .9)
    at, steps = np.zeros(2), 60
    path = [at.copy()]
    for k in range(steps):
        way = turn + bend * k / steps
        at += np.array([np.cos(way), np.sin(way)]) * far / steps
        path.append(at.copy())
    path = (np.array(path) - np.mean(path, 0) + size / 2) * fine
    cv2.polylines(line, [np.round(path).astype(np.int32)], False, 1.0, fine, cv2.LINE_AA)
    one = cv2.resize(line, (size, size), interpolation=cv2.INTER_AREA)
    return cv2.filter2D(photo, -1, one / one.sum(), borderType=cv2.BORDER_REFLECT), SAME


def unsharp(photo, wide, rng, dates):
    """Every point becomes a small round spot, as in a lens that is out of focus."""
    size, fine = 2 * int(np.ceil(wide)) + 3, 8
    spot = np.zeros((size * fine, size * fine), np.float32)
    cv2.circle(spot, (size * fine // 2,) * 2, round(wide * fine), 1.0, -1, cv2.LINE_AA)
    one = cv2.resize(spot, (size, size), interpolation=cv2.INTER_AREA)
    return cv2.filter2D(photo, -1, one / one.sum(), borderType=cv2.BORDER_REFLECT), SAME


def dark(photo, light, rng, dates):
    """Few grains of light reach the phone. It makes the picture brighter, smooths the grain and
    sharpens the edges, which can eat thin strokes.
    """
    real = (photo.astype(np.float32) / 255) ** 2.2
    caught = rng.poisson(real * light).astype(np.float32) + rng.normal(0, 1.2, photo.shape)
    # neighbouring dots share their light, because a phone counts only one colour at each dot
    caught = cv2.GaussianBlur(caught.astype(np.float32), (0, 0), .8)
    seen = (np.clip(caught / light, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
    smooth = cv2.bilateralFilter(cv2.medianBlur(seen, 3), 9, 45, 4)
    soft = cv2.GaussianBlur(smooth, (0, 0), 2)
    return cv2.addWeighted(smooth, 1.7, soft, -.7, 0), SAME


def lamp(photo, share, rng, dates):
    """A white, soft-edged light on the film. On every pack it covers a part of the date, from one
    end or across the middle, and it may cover other places too.
    """
    h, w = photo.shape[:2]
    light = np.zeros((h, w), np.float32)

    def shine(x, y, long, wide, turn):
        r = int(max(long, wide) * 1.6) + 2
        x0, y0, x1, y1 = (
            max(0, int(x) - r), max(0, int(y) - r), min(w, int(x) + r), min(h, int(y) + r)
        )
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        u = (xx - x) * np.cos(turn) + (yy - y) * np.sin(turn)
        v = (yy - y) * np.cos(turn) - (xx - x) * np.sin(turn)
        away = np.sqrt((u / long) ** 2 + (v / wide) ** 2)
        # white in the middle, fading over the outer half
        part = np.clip((1.25 - away) / .6, 0, 1)
        light[y0:y1, x0:x1] = np.maximum(light[y0:y1, x0:x1], part * part * (3 - 2 * part))

    for x0, y0, x1, y1 in dates:
        long, tall = max(x1 - x0, y1 - y0), min(x1 - x0, y1 - y0)
        half = share * long / 2
        # from the left end, the right end, or anywhere between
        at = rng.choice([0, 1, rng.uniform(.25, .75)])
        middle = (half if at == 0 else long - half if at == 1 else at * long)
        across = rng.uniform(-.2, .2) * tall
        x, y = (
            x0 + middle, (y0 + y1) / 2 + across
        ) if x1 - x0 > y1 - y0 else ((x0 + x1) / 2 + across, y0 + middle)
        shine(x, y, max(half, 4), max(1.6 * tall, 8), rng.uniform(-.5, .5))
    for _ in range(14):
        shine(
            rng.uniform(0, w),
            rng.uniform(0, h),
            rng.uniform(.01, .05) * w,
            rng.uniform(.004, .012) * w,
            rng.uniform(0, np.pi),
        )
    light = light[..., None]
    return (photo * (1 - light) + 253 * light).astype(np.uint8), SAME


def side(photo, turn, rng, dates):
    """Seen from the side and a little from above or below, with the phone tilted. The far packs
    look smaller.
    """
    h, w = photo.shape[:2]
    a = np.radians(turn * rng.choice([-1, 1]))
    b, c = np.radians(rng.uniform(4, 10) * rng.choice([-1, 1])), np.radians(rng.uniform(-6, 6))
    f = 1.15 * w  # as wide a view as a phone has
    look = np.float64([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1]])
    ry = np.float64([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    rx = np.float64([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]])
    rz = np.float64([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    turned = rz @ rx @ ry
    # the shelf is a flat wall, f away from the phone
    flat = np.column_stack([turned[:, 0], turned[:, 1], [0, 0, f]])
    M = look @ flat @ np.float64([[1, 0, -w / 2], [0, 1, -h / 2], [0, 0, 1]])
    # the whole shelf stays in the picture, as large as it fits
    p = cv2.perspectiveTransform(np.float64([[[0, 0], [w, 0], [w, h], [0, h]]]), M)[0]
    low, size = p.min(0), p.max(0) - p.min(0)
    k = min(w / size[0], h / size[1])
    fit = np.float64([
        [k, 0, (w - k * size[0]) / 2 - k * low[0]],
        [0, k, (h - k * size[1]) / 2 - k * low[1]],
        [0, 0, 1],
    ])
    M = fit @ M
    return (
        cv2.warpPerspective(
            photo,
            M,
            (w, h),
            flags=cv2.INTER_AREA,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=(196, 200, 204),
        ),
        M,
    )


def make(job):
    kind, k = job
    name, plan = f'bad_{kind}_{k + 1}', json.load(open(PLAN))[f'bad_{kind}_{k + 1}']
    photo = cv2.imread(str(SHELVES / f'{plan["shelf"]}.jpg'))
    A = json.load(open(SHELVES / f'{plan["shelf"]}.answers.json'))
    rng = np.random.default_rng(plan['seed'])
    dates = [d for a in A for d in a['date_boxes']]
    out, M = globals()[kind](photo, plan['strong'], rng, dates)
    cv2.imwrite(str(SHELVES / f'{name}.jpg'), out, [cv2.IMWRITE_JPEG_QUALITY, 86])
    if M is not SAME:
        for a in A:
            a['box'] = moved(a['box'], M)
            a['date_boxes'] = [moved(d, M) for d in a['date_boxes']]
    json.dump(A, open(SHELVES / f'{name}.answers.json', 'w'), indent=1)
    return name


if __name__ == '__main__':
    if not PLAN.exists():
        json.dump(
            {
                f'bad_{kind}_{k + 1}': {
                    'shelf': shelf, 'strong': STRONG[kind][k], 'seed': 100 * i + k
                }
                for i, (kind, shelves) in enumerate(BASE.items())
                for k, shelf in enumerate(shelves)
            },
            open(PLAN, 'w'),
            indent=1,
        )
    kinds = sys.argv[1:] or list(BASE)
    with Pool(2) as pool:
        for name in pool.imap(make, [(kind, k) for kind in kinds for k in range(4)]):
            print(name, end=' ', flush=True)
    print()
