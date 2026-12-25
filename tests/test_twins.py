"""Does the tool see that one box holds the same pack twice? Made-up pictures of packs, so
Florence-2 is not needed.
python tests/test_twins.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scanner'))
import cv2
import numpy as np
from PIL import Image
from two_in_one import apart, may_be_two


def pack(seed, w=600, h=400, date='22/01/2022', stripes=False):
    """A made-up pack: a coloured front with a few shapes, some words, and a date."""
    r = np.random.default_rng(seed)
    a = np.zeros((h, w, 3), np.uint8) + r.integers(90, 230, 3).astype(np.uint8)
    if stripes:
        for y in range(20, h, 40):
            a[y:y + 12] = r.integers(0, 255, 3)
        for x in range(30, w, 60):
            a[:, x:x + 6] = 240
        return a
    for _ in range(7):
        x, y, s = int(r.integers(0, w)), int(r.integers(0, h)), int(r.integers(25, 110))
        c = [int(v) for v in r.integers(0, 255, 3)]
        if r.random() < .5:
            cv2.circle(a, (x, y), s, c, -1)
        else:
            cv2.rectangle(a, (x, y), (x + 2 * s, y + s), c, -1)
    for i in range(3):
        cv2.putText(
            a,
            ''.join(chr(int(v)) for v in r.integers(65, 91, 7)),
            (int(r.integers(10, w // 3)), 70 + i * h // 3),
            0,
            1.6,
            (0, 0, 0),
            5,
        )
    cv2.rectangle(a, (w - 230, h - 60), (w - 10, h - 15), (250, 250, 250), -1)
    cv2.putText(a, date, (w - 222, h - 27), 0, 1, (0, 0, 0), 2)
    return a


def again(a, seed):
    """The same pack beside the first one: it leans a little, the light comes from another side, and
    it is a bit softer.
    """
    r = np.random.default_rng(seed)
    h, w = a.shape[:2]
    q = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    p = q + (r.uniform(-.02, .02, (4, 2)) * [w, h]).astype(np.float32)
    b = cv2.warpPerspective(
        a, cv2.getPerspectiveTransform(p, q), (w, h), borderMode=cv2.BORDER_REPLICATE
    ).astype(np.float32)
    b *= (1 + r.uniform(-.2, .2) * np.linspace(-1, 1, w)[None, :, None]) * r.uniform(.8, 1.15)
    return np.clip(cv2.GaussianBlur(b, (0, 0), 1.5), 0, 255).astype(np.uint8)


def shelf(rows):
    """rows of packs, packed tight, on a bigger grey photo. Gives the photo and the one box round
    them all.
    """
    a = np.concatenate([np.concatenate(r, 1) for r in rows], 0)
    h, w = a.shape[:2]
    photo = np.full((h + 300, w + 500, 3), 200, np.uint8)
    photo[120:120 + h, 250:250 + w] = a
    return Image.fromarray(photo), [250, 120, 250 + w, 120 + h]


a, b, tall = pack(1), pack(2), pack(3, 300, 700)
cases = [
    ('one pack stays one box', [[a]], 1),
    ('another pack stays one box', [[tall]], 1),
    ('the same pack twice, stacked', [[a], [again(a, 1)]], 2),
    ('the same pack twice, side by side', [[tall, again(tall, 2)]], 2),
    ('twins with different dates', [[a], [again(pack(1, date='05/12/2021'), 3)]], 2),
    ('three in a row', [[tall, again(tall, 4), again(tall, 5)]], 3),
    ('three stacked', [[a], [again(a, 6)], [again(a, 7)]], 3),
    ('four: two rows of two', [[a, again(a, 8)], [again(a, 9), again(a, 10)]], 4),
    ('two different packs are not twins', [[a], [b]], 1),
    ('stripes and lines are not twins', [[pack(4, stripes=True)]], 1),
    ('a pack with nothing printed on it', [[np.full((500, 400, 3), 235, np.uint8)]], 1),
    ('a flat, wide pack', [[pack(5, 900, 120)]], 1),
    ('something tiny', [[a[:20, :200]]], 1),
]
wrong = []
for name, rows, want in cases:
    photo, box = shelf(rows)
    got = apart(photo, box)
    w, h = box[2] - box[0], box[3] - box[1]
    if len(got) != want:
        wrong.append(f'{name}: {len(got)} boxes, not {want}')
        continue
    if want > 1:  # every pack must lie in one of the boxes, and the boxes must not overlap
        size = [(b[2] - b[0]) * (b[3] - b[1]) for b in got]
        if abs(sum(size) - w * h) > .01 * w * h or max(size) > 1.03 * min(size):
            wrong.append(f'{name}: the boxes do not share the space fairly, {got}')


def flavour(a, seed):
    """The same design in another flavour: other colours, and another picture in the middle."""
    r = np.random.default_rng(seed)
    b = a[..., [2, 0, 1]].copy()
    h, w = b.shape[:2]
    cv2.circle(b, (w // 2, h // 2), h // 5, [int(v) for v in r.integers(0, 255, 3)], -1)
    return b


def tray(a, share=.25):
    """The bottom of the picture is hidden behind the front of a cardboard tray."""
    a = a.copy()
    h = a.shape[0]
    a[round((1 - share) * h):] = (90, 160, 210)
    return a


big, c = pack(11, 700, 500), pack(12, 700, 500)
two_by_two = np.concatenate(
    [np.concatenate([big, again(big, 21)], 1), np.concatenate([again(big, 22), again(big, 23)], 1)],
    0,
)
maybe = [
    ('one pack', big, False),
    ('another pack', c, False),
    ('a tall pack', tall, False),
    ('a checked pattern gets the warning too: that only costs a look', pack(4, stripes=True), True),
    ('a pack with nothing printed on it', np.full((500, 400, 3), 235, np.uint8), False),
    (
        'a twin below, with its lower half hidden',
        np.concatenate([big, again(big, 24)[:250]], 0),
        True,
    ),
    (
        'a twin beside, with its far half hidden',
        np.concatenate([big, again(big, 25)[:, :350]], 1),
        True,
    ),
    ('two flavours of one design', np.concatenate([big, flavour(again(big, 26), 5)], 1), True),
    ('two by two, in a tray that hides the lower ones', tray(two_by_two), True),
]
for name, a, want in maybe:
    if may_be_two(Image.fromarray(a)) != want:
        wrong.append(f'may be two? {name}: {not want}')
print(
    'WRONG:\n  ' + '\n  '.join(wrong)
    if wrong
    else f'{len(cases) + len(maybe)} pictures of packs, all right'
)
sys.exit(bool(wrong))
