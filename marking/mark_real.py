"""Mark the real shelves against the count by eye. Only marks: the tool never sees this file or the
count.

    python marking/mark_real.py real_1_mands real_2_tesco real_3_wellcome     (reads work/scans and
            work/real/by_eye.json)
    Put --scans FOLDER first to mark the scans in another folder.

A pack is found when one box, and only one, covers about the same place (a fit of at least a half).
"""

import collections
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COLOUR = {'out': 'red', 'fine': 'green', 'no date': 'orange', 'not sure': 'orange'}


def over(a, b):
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))


def size(a):
    return (a[2] - a[0]) * (a[3] - a[1])


def same(a, b):
    i = over(a, b)
    return i / (size(a) + size(b) - i)


def match(packs, boxes):
    """Pair packs with boxes, best fit first, each used once."""
    pairs = sorted(
        (
            (same(p['box'], b['box']), i, j)
            for i, p in enumerate(packs)
            for j, b in enumerate(boxes)
        ),
        reverse=True,
    )
    mine, theirs = {}, set()
    for fit, i, j in pairs:
        if fit >= .5 and i not in mine and j not in theirs:
            mine[i] = j
            theirs.add(j)
    return mine


def shown(pack, right, boxes, own):
    """What staff see on this pack: its colour, and the box that colour comes from. right = the
    colour it should have. own = the number of its own box, if it has one.
    A pack without a box of its own can sit inside a green box drawn round several packs. Staff
    would leave it on the shelf. So unless it really is fine, that counts as green.
    """
    if own is not None:
        return COLOUR[boxes[own]['state']], boxes[own]
    for b in boxes if right != 'green' else ():
        if COLOUR[b['state']] == 'green' and over(pack, b['box']) > .7 * size(pack):
            return 'green', b
    return 'no box', None


def mark(name, scans=ROOT / 'work/scans'):
    S = json.load(open(scans / f'{name}_scanned.json'))
    eye = json.load(open(ROOT / 'work/real/by_eye.json'))[name]
    today = dt.date.fromisoformat(S['today'])
    pair = match(eye, S['packs'])
    n = collections.Counter()
    clear = []
    doubt = []
    for i, e in enumerate(eye):
        readable = e['date'] and e['date'] != 'blurry'
        right = (
            'orange'
            if not readable
            else 'red'
            if dt.date.fromisoformat(e['date']) < today
            else 'green'
        )
        got, t = shown(e['box'], right, S['packs'], pair.get(i))
        n[got] += 1
        if readable:
            clear.append((i + 1, e['kind'], e['date'], right, got, t and t['date'], t and t['why']))
        elif got in ('red', 'green'):
            doubt.append((
                i + 1,
                e['kind'],
                'blurry' if e['date'] else 'no date in view',
                got,
                t['date'],
                t['why'],
            ))
    extra = [
        (j + 1, COLOUR[p['state']], p['why'])
        for j, p in enumerate(S['packs'])
        if j not in pair.values()
    ]
    return {
        'name': name,
        'today': S['today'],
        'seconds': S['seconds'],
        'packs': len(eye),
        'boxes': len(S['packs']),
        'found': len(pair),
        'colours': dict(n),
        'clear': clear,
        'doubt': doubt,
        'extra': extra,
    }


if __name__ == '__main__':
    all_of, names, scans = collections.Counter(), sys.argv[1:], ROOT / 'work/scans'
    if names[:1] == ['--scans']:
        scans, names = ROOT / names[1], names[2:]
    for name in names:
        m = mark(name, scans)
        c = m['colours']
        print(
            f"\n{name}: {m['packs']} packs by eye. The tool drew {m['boxes']} boxes and found "
            f"{m['found']} of the "
            f"packs{', in %.0f seconds' % m['seconds'] if m['seconds'] else ''}."
        )
        print(
            '  packs by colour:',
            ', '.join(f'{k} {c.get(k, 0)}' for k in ('red', 'green', 'orange', 'no box')),
        )
        for i, kind, date, right, got, read, why in m['clear']:
            print(
                f"  {'OK   ' if got == right and read == date else 'WRONG' if got in ('red', 'green') and got != right else 'date?' if got == right else '-    '} pack {i} {kind}: a person reads {date}, so {right}. Tool: {got}, {why}"
            )
        for d in m['doubt']:
            print('  CHECK pack %d %s (%s): tool says %s, %s | %s' % d)
        print(
            f"  {len(m['extra'])} other boxes:",
            collections.Counter(e[1] for e in m['extra']),
            [e for e in m['extra'] if e[1] != 'orange'],
        )
        for k, v in c.items():
            all_of[k] += v
        all_of['packs'] += m['packs']
        all_of['found'] += m['found']
        all_of['boxes'] += m['boxes']
        all_of['clear'] += len(m['clear'])
        all_of['clear, right colour'] += sum(x[3] == x[4] for x in m['clear'])
        all_of['shown green, but out'] += sum(x[3] == 'red' and x[4] == 'green' for x in m['clear'])
    print('\nALL:', dict(all_of))
