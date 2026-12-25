"""More upright practice shelves, from packs the tool has never seen: a fair check of the changes
made on the first twenty.
Made the same way: two shelves, three packs on each, one pack with its dates covered. The packs were
traced before looking at how the tool reads them.
Chance decides which pack goes where. The covered packs come from the first shelves (only ones that
were never covered before).
The plan is kept in fresh.json, so the same shelves can be made again.
python practice_shelf/make_fresh.py [which shelves, like 3 7 12]
"""

import json
import random
import sys
from pathlib import Path
from multiprocessing import Pool
import cv2
from cut_out import TRACES
from make_shelf import make, ROOT
from make_twenty import width, WIDE, GAP

HERE = Path(__file__).resolve().parent
SEED = 21


def plan(widths):
    twenty = json.load(open(HERE / 'twenty.json'))
    hidden_before = {s['covered'] for s in twenty}
    rng = random.Random(SEED)
    new = sorted(n for n, t in TRACES.items() if t.get('batch') == 2)
    rng.shuffle(new)
    many = len(new) // 5
    shown = new[:many * 5]
    hidden = rng.sample(
        sorted({n for s in twenty for r in s['rows'] for n in r} - hidden_before), many
    )
    while True:  # shuffle until every shelf fits
        rng.shuffle(shown)
        rng.shuffle(hidden)
        out = []
        for s in range(many):
            for _ in range(200):
                six = shown[s * 5:s * 5 + 5] + [hidden[s]]
                rng.shuffle(six)
                rows = [six[:3], six[3:]]
                if all(sum(widths[n] for n in r) + 4 * GAP <= WIDE for r in rows):
                    out.append({'name': f'fresh_{s + 1:02d}', 'rows': rows, 'covered': hidden[s]})
                    break
            else:
                break
        if len(out) == many:
            return out


def one(a):
    i, p = a
    cv2.setNumThreads(1)
    make(p['rows'], p['covered'], str(ROOT / 'work/shelves' / p['name']), seed=200 + i)
    return p['name']


if __name__ == '__main__':
    f = HERE / 'fresh.json'
    with Pool(3) as pool:
        if not f.exists():
            names = sorted(TRACES)
            json.dump(plan(dict(zip(names, pool.map(width, names)))), open(f, 'w'), indent=1)
        which = [int(v) for v in sys.argv[1:]]
        print(
            *pool.imap_unordered(
                one,
                [(i, p) for i, p in enumerate(json.load(open(f)), 1) if i in which or not which],
            )
        )
