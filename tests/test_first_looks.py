"""Does every pack still get its own box? What Florence-2 saw on some shelves is kept in
first_looks.json, as numbers only, so this needs no photo and no Florence-2.
python tests/test_first_looks.py

For each shelf the file holds:
    size    of the photo
    packs   the right boxes, drawn by the script that made the shelf, or by eye on a real shelf
    seen    [question, the part of the photo it was asked about, the boxes it gave]
    good    this many packs must get a good box
    boxes   and there may be no more boxes than this
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'scanner'))
from boxes import same
from find_packs import tidy

wrong, packs = [], 0
shelves = json.load(open(HERE / 'first_looks.json'))
for name, s in shelves.items():
    found = [(question, tuple(part), box) for question, part, boxes in s['seen'] for box in boxes]
    got = tidy(found, *s['size'])
    good = sum(any(same(b, p) >= .7 for b in got) for p in s['packs'])
    packs += len(s['packs'])
    if good < s['good'] or len(got) > s['boxes']:
        wrong.append(
            f"{name}: {good} good boxes, not {s['good']}, and {len(got)} in all, not {s['boxes']}"
        )
print(
    'WRONG:\n  ' + '\n  '.join(wrong)
    if wrong
    else f'{len(shelves)} shelves with {packs} packs, all right'
)
sys.exit(bool(wrong))
