"""Make 20 upright practice shelves: two shelves, three packs on each, and one pack with its dates
covered.
The packs were picked by eye. Chance decides which pack goes where, so the tool's reading plays no
part.
100 packs show their date, and all 100 are different. The 20 covered packs use what is left over,
then some of the 100 again.
The plan is kept in twenty.json, so the same shelves can be made again.
python practice_shelf/make_twenty.py [which shelves, like 3 7 12]
With --final it makes the 20 shelves of the final test, the same way, from the half that was locked
away (traces_final.json, final.json).
"""

import json
import random
import sys
from pathlib import Path
from multiprocessing import Pool
import cv2
from cut_out import TRACES, cut_out
from make_shelf import make, photos, ROOT

SHELVES, WIDE, GAP = 20, 3750, 70


def width(n):
    return cut_out(n, photos(n), ROOT / 'work/masks')[0].shape[1]


def plan(widths, seed=20, called='p4'):
    rng = random.Random(seed)
    packs = sorted(widths)
    rng.shuffle(packs)
    shown = packs[:SHELVES * 5]
    hidden = packs[SHELVES * 5:]
    hidden += rng.sample(shown, SHELVES - len(hidden))
    while True:  # shuffle until every shelf fits
        rng.shuffle(shown)
        rng.shuffle(hidden)
        out = []
        for s in range(SHELVES):
            for _ in range(200):
                six = shown[s * 5:s * 5 + 5] + [hidden[s]]
                rng.shuffle(six)
                rows = [six[:3], six[3:]]
                if (
                    len(set(six)) == 6
                    and all(sum(widths[n] for n in r) + 4 * GAP <= WIDE for r in rows)
                ):
                    out.append(
                        {'name': f'{called}_{s + 1:02d}', 'rows': rows, 'covered': hidden[s]}
                    )
                    break
            else:
                break
        if len(out) == SHELVES:
            return out


def one(a):
    i, p = a
    cv2.setNumThreads(1)
    make(
        p['rows'],
        p['covered'],
        str(ROOT / 'work/shelves' / p['name']),
        seed=(300 if p['name'].startswith('final') else 100) + i,
    )
    return p['name']


if __name__ == '__main__':
    final = sys.argv[1:2] == ['--final']
    here = Path(__file__).resolve().parent
    f = here / ('final.json' if final else 'twenty.json')
    names = (
        sorted(json.load(open(here / 'traces_final.json')))
        if final
        else sorted(n for n, t in TRACES.items() if 'batch' not in t)
    )
    with Pool(4) as pool:
        if not f.exists():
            json.dump(
                plan(dict(zip(names, pool.map(width, names))), *((21, 'final') if final else ())),
                open(f, 'w'),
                indent=1,
            )
        which = [int(v) for v in sys.argv[1 + final:]]
        print(
            *pool.imap_unordered(
                one,
                [(i, p) for i, p in enumerate(json.load(open(f)), 1) if i in which or not which],
            )
        )
