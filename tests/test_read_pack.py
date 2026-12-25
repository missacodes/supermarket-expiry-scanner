"""Florence-2 stops after a set number of letters. Does a line it did not finish ever count as a
whole date? A pretend Florence-2, so this takes no time.
python tests/test_read_pack.py
"""

import datetime as dt
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scanner'))
from decide import decide
from read_pack import read_packs

TODAY = dt.date(2021, 10, 20)


class Pretend:
    """Always points at the same spot, and always reads the same lines there. When the real one runs
    out of room in the middle of a line, it never gets to say where that line is.
    """

    def __init__(self, in_one_go, *lines):
        self.in_one_go, self.lines = in_one_go, lines

    def look(self, pictures, width=768, height=768):
        return np.arange(len(pictures))

    def ask(self, seen, task, words='', sizes=None, longest=64):
        return [
            {'bboxes': [[.3 * w, .4 * h, .7 * w, .5 * h]], 'quad_boxes': [], 'labels': []}
            for w, h in sizes
        ]

    def read(self, seen, by_line=False, shape=None):
        lines = self.lines if by_line else [(self.in_one_go, False)]
        return [
            [
                (text, [.99] * len(text), (.2, .3 + .2 * k, .8, .45 + .2 * k) if finished else None)
                for k, (text, finished) in enumerate(lines)
            ]
            for _ in seen
        ]


cases = [
    # name, read in one go, each line and whether it was finished, the state, the date
    ('a finished line', 'USE BY 16 JAN', [('USE BY 16 JAN', True)], 'fine', '2022-01-16'),
    (
        'it stopped after 16 JAN, so a year may follow',
        'USE BY 16 JAN',
        [('USE BY 16 JAN', False)],
        'not sure',
        None,
    ),
    (
        'it stopped in the middle of the year',
        'USE BY 16 JAN 20',
        [('USE BY 16 JAN 20', False)],
        'not sure',
        None,
    ),
    (
        'it stopped after the date, in the code',
        'USE BY 16/08/2022 L97',
        [('USE BY 16/08/2022 L97', False)],
        'fine',
        '2022-08-16',
    ),
    (
        'the date is on a line it did finish',
        'USE BY 16/08/2022 L97',
        [('USE BY 16/08/2022', True), ('L97', False)],
        'fine',
        '2022-08-16',
    ),
    ('line by line it read nothing', 'USE BY 16 JAN', [], 'not sure', None),
]
wrong = []
for name, in_one_go, lines, state, date in cases:
    spots = read_packs(Pretend(in_one_go, *lines), [Image.new('RGB', (900, 1200), 'white')], TODAY)
    d = decide(spots[0], TODAY)
    if d['state'] != state or str(d['date']) != str(date):
        wrong.append(
            f"{name}: {d['state']} {d['date']}, but it should be {state} {date}. {d['why']}"
        )
print('WRONG:\n  ' + '\n  '.join(wrong) if wrong else f'{len(cases)} unfinished lines, all right')
sys.exit(bool(wrong))
