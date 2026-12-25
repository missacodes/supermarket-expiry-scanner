"""Does the tool ask staff to move closer at the right times, and by the right amount? Made-up packs
only.
python tests/test_move_closer.py
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scanner'))
from PIL import Image
from decide import SMALLEST
from move_closer import (
    AIM,
    AIM_MILK,
    BLUE,
    NEAR,
    NEAR_MILK,
    NIGHT,
    WHITE,
    in_words,
    picture,
    times_closer,
    times_for_the_print,
)


def pack(long, lying=False):
    return [0, 0, long, 100] if lying else [0, 0, 100, long]


cases = [
    ('small packs: move closer', [pack(NEAR // 2)] * 9, True),
    ('big packs: close enough', [pack(NEAR * 2)] * 6, False),
    ('just big enough', [pack(NEAR)] * 6, False),
    ('just too small', [pack(NEAR - 1)] * 6, True),
    ('packs lying on their side count the same', [pack(NEAR * 2, lying=True)] * 6, False),
    ('one small pot among big packs: still fine', [pack(NEAR * 2)] * 5 + [pack(NEAR // 3)], False),
    (
        'one big sign among small packs: still too far',
        [pack(NEAR // 2)] * 5 + [pack(NEAR * 4)],
        True,
    ),
    ('no packs seen: it says nothing about distance', [], False),
]
wrong = [name for name, packs, want in cases if bool(times_closer(packs)) != want]
for long in range(100, NEAR, 50):  # do what it says, and the next photo must be close enough
    if times_closer([pack(long * times_closer([pack(long)]))]):
        wrong.append(f'following the advice from {long} dots is not enough')
    if times_closer([pack(long * times_closer([pack(long)], True))], True):
        wrong.append(f'following the advice for milk from {long} dots is not enough')
    if picture(Image.new('RGB', (400, 300)), times_closer([pack(long)])).size[0] != 400:
        wrong.append(f'picture from {long} dots')
# two shelves with three packs on each, on an ordinary phone, look about 890 dots long. That is fine
if times_closer([pack(890)] * 6):
    wrong.append('two ordinary shelves are close enough')
# from 500 dots, one date in five could not be read (marking/how_near.py)
if not times_closer([pack(500)] * 6):
    wrong.append('packs of 500 dots are too small')
# milk needs a closer photo than other food
if times_closer([pack(1000)] * 6) or not times_closer([pack(1000)] * 6, milk=True):
    wrong.append('1,000 dots is enough for other food, but not for milk')
# and never so close that two rows no longer fit in an upright phone photo, 4,032 dots high
for aim in (AIM, AIM_MILK):
    if 2 * 1.3 * aim > 4032:
        wrong.append(f'two rows of packs of {aim} dots do not fit in one photo')
# In a real shop, a milk date was 6.4 dots tall on a bottle of 469 dots. After moving closer it must
# be
# at least 18 dots tall: when tested, all of those were read right
if 6.4 / 469 * AIM_MILK < 18:
    wrong.append('one more photo is not enough for milk')
# and a photo is only close enough for milk if the print is not too small to trust
if 6.4 / 469 * NEAR_MILK < SMALLEST:
    wrong.append('milk that seems close enough is not')


def small(tall, lying=False, flag=True):
    """A pack with one doubtful date on it, this many dots tall."""
    at = [100, 100, 100 + 6 * tall, 100 + tall]
    return {'small': flag, 'at': [[at[1], at[0], at[3], at[2]] if lying else at]}


for name, packs, want in [
    ('no packs', [], 0),
    ('nothing was too small', [small(12, flag=False)] * 3, 0),
    ('small print: a little closer', [small(15)], 'a little closer'),
    ('half of the size it needs', [small(11)], 'about twice as close'),
    ('writing that runs up counts the same', [small(11, lying=True)], 'about twice as close'),
    ('the middle one counts', [small(7), small(11), small(16)], 'about twice as close'),
    (
        'one that has no place is left out',
        [{'small': True, 'at': []}, small(11)],
        'about twice as close',
    ),
    ('and nothing is left', [{'small': True, 'at': []}], 0),
]:
    times = times_for_the_print(packs)
    if (in_words(times) if times else 0) != want:
        wrong.append(f'print size, {name}: {times}')
for tall in range(5, 18):  # do what it says, and every date can be read
    if tall * times_for_the_print([small(tall)]) < 20:
        wrong.append(f'following the advice for print of {tall} dots is not enough')
if (
    [in_words(t) for t in (1.4, 2.1, 2.9, 4.2, 9)]
    != [
        'a little closer',
        'about twice as close',
        'about three times as close',
        'about four times as close',
        'much closer',
    ]
):
    wrong.append('words')
# The picture staff see. A plain photo makes it easy to tell what was drawn on it
PLAIN = (120, 160, 140)


def alike(dots, colour, by=3):
    """Which dots have this colour?"""
    return (abs(np.asarray(dots).astype(int) - colour) <= by).all(-1)


for size in ((800, 600), (600, 800)):
    for times in (1.3, 2.1, 3.2, 8):
        name, (w, h) = f'the picture for {times} times closer, photo {size}', size
        page = np.asarray(picture(Image.new('RGB', size, PLAIN), times))
        # the frame shows exactly the part that will fill the next photo
        clear = alike(page[:h], PLAIN)
        across, down = clear[h // 2], clear[:, w // 2]
        for part, whole, dots in (('wide', w, across), ('high', h, down)):
            where = np.flatnonzero(dots)
            if not len(where):
                wrong.append(f'{name}: nothing is clear')
                continue
            if abs(len(where) - whole / times) > 2 or abs(where[0] + where[-1] + 1 - whole) > 2:
                wrong.append(
                    f'{name}: the frame is {len(where)} dots {part}, not {whole / times:.0f}'
                )
        # round the frame it is darker, and only the corners are drawn
        x, y = round(w * (1 - 1 / times) / 2), round(h * (1 - 1 / times) / 2)
        if not .25 * sum(PLAIN) < page[h // 2, x // 2].sum() < .6 * sum(PLAIN):
            wrong.append(f'{name}: too dark or too light outside the frame')
        for cx in (x, w - x - 1):
            for cy in (y, h - y - 1):
                if not alike(page[cy, cx], WHITE, 12):
                    wrong.append(f'{name}: a corner is missing')
        if alike(page[h // 2, max(0, x - 3):x + 4], WHITE, 60).any():
            wrong.append(f'{name}: the frame is closed at the sides')
        # the message stands below the photo, nothing is cut off, and it is big enough to read
        strip = page[h:]
        drawn = ~alike(strip, NIGHT, 12)
        rows, columns = np.flatnonzero(drawn.any(1)), np.flatnonzero(drawn.any(0))
        if columns[0] < .02 * w or columns[-1] > .97 * w:
            wrong.append(f'{name}: the message is cut off, {columns[0]} to {columns[-1]} of {w}')
        if rows[0] < .01 * w or rows[-1] > len(strip) - .01 * w:
            wrong.append(f'{name}: the message is cut off, {rows[0]} to {rows[-1]} of {len(strip)}')
        if len(columns) < .6 * w or not alike(strip, BLUE, 12).any():
            wrong.append(f'{name}: the message or its arrow is missing')
        lines = np.diff(np.concatenate([[0], drawn[:, round(.22 * w):].any(1), [0]]).astype(int))
        high = np.flatnonzero(lines < 0) - np.flatnonzero(lines > 0)
        if len(high) != 4 or high.min() < .02 * w:
            wrong.append(f'{name}: {len(high)} lines of writing, the smallest {high.min()} dots')
print(
    'WRONG: ' + '; '.join(wrong)
    if wrong
    else f'{len(cases)} distance cases, all right, and following the advice is always enough'
)
sys.exit(bool(wrong))
