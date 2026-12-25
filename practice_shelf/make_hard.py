"""Six harder practice shelves, closer to a real shop: the packs stand against each other, the same
product stands side by side, and there are made-up price labels under them. Still two shelves with
three packs on each, and one pack with its dates covered.
The packs are ones the tool has read before. These shelves test whether it still finds each pack,
and whether prices confuse it.
The plan is kept in hard.json, so the same shelves can be made again.
python practice_shelf/make_hard.py
"""

import json
import random
from pathlib import Path
from multiprocessing import Pool
import cv2
from make_shelf import make, ROOT
from make_twenty import width, WIDE

HERE = Path(__file__).resolve().parent


def plan(widths, many=6):
    rng = random.Random(8)
    packs = sorted(widths)
    out = []
    while len(out) < many:
        a, b, c, d, e = rng.sample(packs, 5)
        two = rng.choice([[a, a, b], [b, a, a]])
        three = [c, d, e]
        rows = rng.choice([[two, three], [three, two]])
        if all(.8 * WIDE < sum(widths[n] for n in r) + 60 <= WIDE for r in rows):
            out.append(
                {'name': f'hard_{len(out) + 1:02d}', 'rows': rows, 'covered': rng.choice(three)}
            )
            packs = [p for p in packs if p not in (a, b, c, d, e)]
    return out


def one(a):
    i, p = a
    cv2.setNumThreads(1)
    make(
        p['rows'], p['covered'], str(ROOT / 'work/shelves' / p['name']), seed=400 + i, crowded=True
    )
    return p['name']


if __name__ == '__main__':
    f = HERE / 'hard.json'
    with Pool(2) as pool:
        if not f.exists():
            names = sorted({
                n
                for g in ('twenty', 'fresh')
                for s in json.load(open(HERE / f'{g}.json'))
                for r in s['rows']
                for n in r
            })
            json.dump(plan(dict(zip(names, pool.map(width, names)))), open(f, 'w'), indent=1)
        print(*pool.imap_unordered(one, enumerate(json.load(open(f)), 1)))
