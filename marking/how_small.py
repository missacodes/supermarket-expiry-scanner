"""How big and how sharp does a date have to be before Florence-2 can read it?

Practice photos only. Each one is shrunk until its digits are a set number of dots tall, then
blurred the way a phone photo from further back is.
Then the tool's reader is shown the date. The right answers are used to find the date and to mark
it, so this measures the reader alone, at its best.

    python marking/how_small.py 0 1 1.5     (how much blur, in dots)
"""

import datetime as dt
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'scanner'), str(ROOT / 'practice_shelf')]
from PIL import Image, ImageFilter, ImageOps
from dates import read_dates
from florence import Florence
from read_pack import STRIP, _strip
from right_answer import expiry

A = json.load(open(ROOT / 'work/practice/answers.json'))
today = dt.date(2021, 11, 1)
picks = []
# never a locked photo: only the practice copies are listed
for p in sorted((ROOT / 'work/practice/photos').glob('*.jpg')):
    a = next((a for a in A[p.name]['ann'] if a['cls'] == 'exp'), None)
    if not a or 'dmy_ann' not in a or len(a['dmy_ann']) < 3:
        continue
    d = next(z['bbox'] for z in a['dmy_ann'] if z['cls'] == 'day')
    tall = d[3] - d[1]
    b = a['bbox']
    if (
        tall >= 32
        and b[2] - b[0] > 2.5 * (b[3] - b[1])
        and not isinstance(expiry(A[p.name]), type(None))
    ):
        picks.append((p, b, tall))
random.Random(7).shuffle(picks)
picks = picks[:50]
assert len(picks) == 50, len(picks)
f = Florence()
for blur in map(float, sys.argv[1:]):
    for want in (8, 12, 16, 24):
        strips = []
        for p, b, tall in picks:
            im = ImageOps.exif_transpose(Image.open(p)).convert('RGB')
            k = want / tall
            im = im.resize(
                (max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS
            ).filter(ImageFilter.GaussianBlur(blur))
            strips += [_strip(im, [v * k for v in b], r)[0] for r in (.6, 1.5)]
        said = f.read(f.look(strips, *STRIP))
        right = wrong = 0
        for i, (p, b, tall) in enumerate(picks):
            got = [
                set(d for x in read_dates(l[0][0], today)[0] for d in x['ways']) if l else set()
                for l in said[2 * i:2 * i + 2]
            ]
            true = expiry(A[p.name])
            right += sum(true in g for g in got)
            wrong += sum(bool(g) and true not in g for g in got)
        n = 2 * len(picks)
        print(
            f'blur {blur}, digits {want:2} dots tall: right {right / n:4.0%}, wrong date '
            f'{wrong / n:4.0%}, nothing {1 - (right + wrong) / n:4.0%}',
            flush=True,
        )
