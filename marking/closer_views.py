"""Closer views of the real shop shelves. Does each pack get a box from where the tool asks staff to
stand?

The three photos in work/real were taken from too far away, and there are no closer ones. But
Florence-2 shrinks every picture to 768 by 768 dots. So for finding packs, a piece cut out of a
sharp photo is as good as a photo taken from closer. The dates in it stay too small to read.

Each view is as big as the frame that "Move closer" draws, blown up to the size of a whole photo. It
is saved in work/box_shelves, with the packs counted by eye. A pack is marked in one view only: the
one where it is closest to the middle.

    python marking/closer_views.py
"""

import json
import math
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scanner'))
from boxes import inside

# how many times closer the tool said to stand
TIMES = {'real_1_mands': 2.64, 'real_2_tesco': 3.34, 'real_3_wellcome': 3.19}


def views(w, h, times):
    """The pieces of the photo, spread evenly, that cover all of it."""
    n, wide, high = math.ceil(times), round(w / times), round(h / times)
    return [
        (x, y, x + wide, y + high)
        for y in (round(k * (h - high) / (n - 1)) for k in range(n))
        for x in (round(k * (w - wide) / (n - 1)) for k in range(n))
    ]


def from_middle(box, view):
    """How far the pack is from the middle of the view."""
    return math.hypot(*(
        (box[k] + box[k + 2] - view[k] - view[k + 2]) / (view[k + 2] - view[k]) for k in (0, 1)
    ))


def cut(name, packs):
    """Save every view that has a pack to mark. Returns how many views and packs that makes."""
    photo = Image.open(ROOT / f'work/real/{name}.jpg').convert('RGB')
    w, h = photo.size
    every, best = views(w, h, TIMES[name]), {}
    for i, p in enumerate(packs):
        whole = [v for v in every if inside(p['box'], v) >= .95]
        if whole:
            best[i] = min(whole, key=lambda v: from_middle(p['box'], v))
    made = [v for v in every if v in best.values()]
    for k, v in enumerate(made, 1):
        bigger = w / (v[2] - v[0])
        answers = [
            {
                'pack': i + 1,
                'kind': p['kind'],
                'mark': best.get(i) == v,
                # only the part of the pack that is in view
                'box': [
                    round((min(max(p['box'][s], v[s % 2]), v[s % 2 + 2]) - v[s % 2]) * bigger)
                    for s in range(4)
                ],
            }
            for i, p in enumerate(packs)
            if inside(p['box'], v) > .05
        ]
        out = ROOT / f"work/box_shelves/close_{name.split('_')[2]}_{k:02d}"
        photo.crop(v).resize((w, h), Image.LANCZOS).save(f'{out}.jpg', quality=92)
        Path(f'{out}.answers.json').write_text(json.dumps(answers, indent=1))
    return len(made), len(best)


if __name__ == '__main__':
    by_eye = json.load(open(ROOT / 'work/real/by_eye.json'))
    for name in TIMES:
        n, packs = cut(name, by_eye[name])
        print(f'{name}: {n} views with {packs} of its {len(by_eye[name])} packs')
