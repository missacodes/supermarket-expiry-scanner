"""Photograph a practice shelf a second time, the way a person would: a little tilted, a little
closer or further, brighter or darker, not quite as sharp.
If the tool really reads the dates, it gives the same answers twice.
python practice_shelf/second_photo.py NAMES...    makes work/shelves/again_NAME.jpg, with the
        answers moved to match
"""

import json
import sys
import zlib
from pathlib import Path
import cv2
import numpy as np

SHELVES = Path(__file__).resolve().parents[1] / 'work/shelves'


def second(photo, rng):
    """Returns the new photo, and how each place in the old one moved."""
    h, w = photo.shape[:2]
    turn, near = rng.uniform(-1.6, 1.6), rng.uniform(.95, 1.04)
    M = np.vstack([cv2.getRotationMatrix2D((w / 2, h / 2), turn, near), [0, 0, 1]])
    M[:2, 2] += rng.uniform(-.012, .012, 2) * w
    # the phone is never held quite straight
    corners = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    lean = corners + np.float32(rng.uniform(-.008, .008, (4, 2)) * w)
    M = cv2.getPerspectiveTransform(corners, lean) @ M
    out = cv2.warpPerspective(
        photo,
        M,
        (w, h),
        flags=cv2.INTER_AREA if near < 1 else cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REFLECT,
    )
    out = cv2.GaussianBlur(out, (0, 0), rng.uniform(.5, 1.1)).astype(np.float32)
    # light from one side
    out *= rng.uniform(.86, 1.12) * (1 + rng.uniform(-.03, .03, 3))
    side = np.linspace(-1, 1, w)[None, :, None] * rng.uniform(-.06, .06)
    out *= 1 + side
    return (
        np.clip(out + rng.normal(0, rng.uniform(1.5, 3.5), out.shape), 0, 255).astype(np.uint8), M
    )


def moved(box, M):
    x0, y0, x1, y1 = box
    p = cv2.perspectiveTransform(np.float32([[[x0, y0], [x1, y0], [x1, y1], [x0, y1]]]), M)[0]
    return [round(float(v)) for v in (*p.min(0), *p.max(0))]


def make(name):
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    photo, M = second(cv2.imread(str(SHELVES / f'{name}.jpg')), rng)
    cv2.imwrite(str(SHELVES / f'again_{name}.jpg'), photo, [cv2.IMWRITE_JPEG_QUALITY, 88])
    A = json.load(open(SHELVES / f'{name}.answers.json'))
    for a in A:
        a['box'] = moved(a['box'], M)
    json.dump(A, open(SHELVES / f'again_{name}.answers.json', 'w'), indent=1)
    print('again_' + name, end=' ', flush=True)


if __name__ == '__main__':
    for n in sys.argv[1:]:
        make(n)
    print()
