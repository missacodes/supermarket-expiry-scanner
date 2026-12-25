"""Does every pack get a box of its own? Marks the boxes only, not the colours.
The worst case is one box round two packs, because a fresh one can hide an old one. So that is
counted first.

    python marking/mark_boxes.py RESULTS.json ... [--which]

RESULTS = {shelf: {"boxes": [...]}}. The right answers come from work/box_shelves, work/shelves, or
work/real (real shop photos, marked by eye). close_... are closer views of those photos, where a
pack is marked in one view only (closer_views.py).
--which also lists every pack that did not get one good box.
"""

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scanner'))
from find_packs import inside, same

WAYS = ('shares a box', 'no box', 'box does not fit', 'cut up', 'one good box')


def packs_on(shelf):
    real = json.load(open(ROOT / 'work/real/by_eye.json'))
    if shelf in real:
        return real[shelf]
    places = [ROOT / 'work' / d / f'{shelf}.answers.json' for d in ('box_shelves', 'shelves')]
    return json.load(open(next(f for f in places if f.exists())))


def mark(packs, boxes, good):
    """What happened to each pack, and how many boxes are on nothing."""
    out, used = [], set()
    for p in packs:
        fit = [same(b, p) for b in boxes]
        best = max(fit, default=0)
        around = [i for i, b in enumerate(boxes) if inside(p, b) > .6]
        mine = fit.index(best) if best else None
        shared = (
            mine in around
            and any(
                o != p
                and inside(o, boxes[mine]) > .6
                and max(boxes, key=lambda b: same(b, o)) == boxes[mine]
                for o in packs
            )
        )
        pieces = [i for i, b in enumerate(boxes) if inside(b, p) > .6]
        out.append((
            WAYS[0]
            if shared
            else WAYS[3]
            if len(pieces) > 1
            else WAYS[4]
            if best > good
            else WAYS[1]
            if best < .3 and not around
            else WAYS[2],
            round(best, 2),
        ))
        used |= {*around, *pieces, *([fit.index(best)] if best > .3 else [])}
    return out, len(boxes) - len(used)


if __name__ == '__main__':
    results = {}
    for f in sys.argv[1:]:
        if f != '--which':
            results.update(json.load(open(f)))
    for kind in sorted({n.split('_')[0] for n in results}):
        shelves = {}
        for n, r in results.items():
            if n.split('_')[0] == kind:
                packs = packs_on(n)
                got, spare = mark(
                    [p['box'] for p in packs], r['boxes'], .5 if kind in ('real', 'close') else .8
                )
                shelves[n] = {
                    i: g for i, (p, g) in enumerate(zip(packs, got), 1) if p.get('mark', True)
                }, spare
        c = Counter(way for packs, _ in shelves.values() for way, _ in packs.values())
        print(
            f"{kind}: {len(shelves)} photos, {sum(c.values())} packs.  "
            + ',  '.join(f'{way} {c[way]}' for way in WAYS)
            + f".  Boxes on nothing: {sum(n for _, n in shelves.values())}"
        )
        if '--which' in sys.argv:
            print(
                *(
                    f'    {n} pack {i}: {way} ({fit})'
                    for n, (packs, _) in sorted(shelves.items())
                    for i, (way, fit) in packs.items()
                    if way != WAYS[4]
                ),
                sep='\n',
            )
