"""Mark scanned shelves against the right answers. Only marks: the tool never sees this file or the
answers.
A pack with no box of its own counts as "no box". But if it is out of date or its date is covered,
and it sits inside a green box drawn round several packs, it counts as green, because staff would
leave it on the shelf.

    python marking/mark_shelf.py shelf_01 mixed_b ...     (reads work/scans or pictures, and
            work/shelves)
    Put --scans FOLDER first to mark the scans in another folder.
"""

import collections
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROWS, COLS = ['out of date', 'fine', 'date covered'], ['red', 'green', 'orange', 'no box']
COLOUR = {'out': 'red', 'fine': 'green', 'no date': 'orange', 'not sure': 'orange'}


def same(a, b):
    i = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    return i / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i)


def inside(a, b):
    return (
        max(0, min(a[2], b[2]) - max(a[0], b[0]))
        * max(0, min(a[3], b[3]) - max(a[1], b[1]))
        / ((a[2] - a[0]) * (a[3] - a[1]))
    )


def score(table, unread=0):
    """How many packs have the right colour, of how many, and whether that is good enough. The score
    was chosen before the final test: no out-of-date pack shown green, and at least 9 in 10 packs
    the right colour. Packs the tool did not read, because it said "Move closer", are not right.
    """
    right = (
        table['out of date', 'red'] + table['fine', 'green'] + table['date covered', 'orange']
    )
    every = sum(table.values()) + unread
    return right, every, not table['out of date', 'green'] and 10 * right >= 9 * every > 0


def mark(names, scans):
    """Compare every scanned shelf with the right answers, pack by pack."""
    table, stopped, unread = collections.Counter(), [], 0
    for name in names:
        found = (
            [
                p
                for p in (scans / f'{name}_scanned.json', scans / f'{name}_closer.json')
                if p.exists()
            ]
            or [ROOT / 'pictures' / f'{name}_scanned.json']
        )
        scan = max(found, key=lambda p: p.stat().st_mtime)  # the newest scan of this shelf
        S = json.load(open(scan))
        T = json.load(open(ROOT / f'work/shelves/{name}.answers.json'))
        today = dt.date.fromisoformat(S['today'])
        used = set()
        print(f"\n{name}: {len(T)} packs, {len(S['packs'])} boxes, {S['seconds']} seconds")
        if S.get('closer') and not S['packs']:
            print('  The tool said "Move closer", so it read no packs.')
            stopped.append(name)
            unread += len(T)
            continue
        for t in T:
            i, fit = None, 0
            if S['packs']:
                i = max(range(len(S['packs'])), key=lambda i: same(t['box'], S['packs'][i]['box']))
                fit = same(t['box'], S['packs'][i]['box'])
            row = (
                'date covered'
                if t['dates_covered']
                else 'out of date'
                if dt.date.fromisoformat(t['expiry']) < today
                else 'fine'
            )
            col = COLOUR[S['packs'][i]['state']] if fit > .7 and i not in used else 'no box'
            if col != 'no box':
                used.add(i)
            elif (
                row != 'fine'
                and any(
                    COLOUR[q['state']] == 'green' and inside(t['box'], q['box']) > .7
                    for q in S['packs']
                )
            ):
                col = 'green'
            table[row, col] += 1
            want = {'out of date': 'red', 'fine': 'green', 'date covered': 'orange'}[row]
            print(
                f"  {'OK   ' if col == want else 'CHECK'} {t['pack'][5:]} true "
                f"{t['expiry'] if not t['dates_covered'] else 'covered':10} -> {col:8} box fit "
                f"{fit:.0%} | {S['packs'][i]['why'] if S['packs'] else 'no box on this shelf'}"
            )
        if len(S['packs']) > len(used):
            print('  EXTRA boxes:', [p['box'] for i, p in enumerate(S['packs']) if i not in used])
    print(
        '\nWORST MISTAKE, out of date shown green:',
        table['out of date', 'green'],
        'of',
        sum(table['out of date', c] for c in COLS),
    )
    if stopped:
        print('Told to move closer, so not in the table:', *stopped)
    right, every, enough = score(table, unread)
    print(
        f'Right colour: {right} of {every}. The score, no out-of-date pack green and at least '
        f"9 in 10 right: {'passed' if enough else 'not passed'}"
    )
    print(f"{'':14}" + ''.join(f'{c:>10}' for c in COLS))
    for r in ROWS:
        print(f'{r:14}' + ''.join(f'{table[r, c]:>10}' for c in COLS))
    return table


if __name__ == '__main__':
    names, scans = sys.argv[1:], ROOT / 'work/scans'
    if names[:1] == ['--scans']:
        scans, names = ROOT / names[1], names[2:]
    mark(names, scans)
