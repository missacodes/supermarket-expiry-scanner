"""Where on a pack does the tool look for a date, and how does it show each spot to Florence-2? A
pretend Florence-2, so this takes no time.
python tests/test_looks.py
"""

import datetime as dt
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scanner'))
import read_pack as R

TODAY = dt.date(2021, 10, 20)
PACK = Image.new('RGB', (1000, 1000), 'white')
good, bad = 0, 0


def check(what, got, want):
    global good, bad
    good, bad = good + (got == want), bad + (got != want)
    if got != want:
        print('WRONG', what, 'got', got, 'wanted', want)


# ---- could a date fit in this box?
for what, pack, box, want in (
    ('a speck, 20 dots long', PACK, [0, 0, 20, 10], False),
    ('just longer than a speck', PACK, [0, 0, 21, 10], True),
    ('a thread, 5 dots thick', PACK, [0, 0, 100, 5], False),
    ('just thicker than a thread', PACK, [0, 0, 100, 6], True),
    ('a block, just under 12% of the pack', PACK, [0, 0, 346, 346], True),
    ('a block, just over 12% of the pack', PACK, [0, 0, 347, 347], False),
    ('a line of writing may be bigger', PACK, [0, 0, 1000, 240], True),
    ('too thick to be one line', PACK, [0, 0, 1000, 260], False),
    ('just under 30% of a flat pack', Image.new('RGB', (2000, 300)), [0, 0, 1790, 100], True),
    ('just over 30% of a flat pack', Image.new('RGB', (2000, 300)), [0, 0, 1810, 100], False),
):
    check(what, R._could_be(box, pack), want)

# ---- two boxes round the same place?
for what, box, want in (
    ('just over 45% of it', [54, 0, 154, 100], True),
    ('just under 45% of it', [56, 0, 156, 100], False),
    ('beside it', [150, 0, 250, 100], False),
    ('below it', [0, 150, 100, 250], False),
    ('far away in both ways', [300, 300, 400, 400], False),
):
    check(what, R._same_spot([0, 0, 100, 100], box), want)
check('three boxes, two places', len(R._group([[0, 0, 9, 9], [1, 1, 9, 9], [50, 50, 60, 60]])), 2)

# ---- did an earlier look show this line already, and not much else?
line = [100, 100, 200, 140]
for what, look, want in (
    ('the same place', line, True),
    ('91% of its length', [109, 100, 300, 140], True),
    ('89% of its length', [111, 100, 300, 140], False),
    ('over 80% of its height', [100, 107, 300, 160], True),
    ('under 80% of its height', [100, 109, 300, 160], False),
    ('a look just under 2.5 times as high', [100, 100, 300, 199], True),
    ('a look just over 2.5 times as high: too far away', [100, 100, 300, 201], False),
):
    check('seen before: ' + what, R._framed(line, look), want)
spot = {'group': [line]}
check(
    'only new places',
    R._not_seen([[line], [[500, 500, 600, 540]]], [spot]),
    [[[500, 500, 600, 540]]],
)

# ---- the lines of numbers at one spot
group = [[100, 100, 300, 200]]
top, below = [100, 100, 300, 140], [100, 150, 300, 190]
for what, found, want in (
    ('one line, seen twice', [('12 MAY', top, 0), ('12 MAY 21', top, 0)], ['12 MAY 21']),
    ('two lines', [('12 MAY 21', top, 0), ('L97', below, 0)], ['12 MAY 21', 'L97']),
    (
        'two dates side by side',
        [('12.05.21', [100, 100, 190, 140], 0), ('19.05.2021', [210, 100, 300, 140], 0)],
        ['19.05.2021', '12.05.21'],
    ),
    (
        'they share 45% of their length: one line',
        [('1234', [100, 100, 200, 140], 0), ('123', [155, 100, 255, 140], 0)],
        ['1234'],
    ),
    (
        'they share 35% of their length: two',
        [('1234', [100, 100, 200, 140], 0), ('123', [165, 100, 265, 140], 0)],
        ['1234', '123'],
    ),
    (
        'they share 45% of their height: one line',
        [('1234', [100, 100, 200, 140], 0), ('123', [100, 122, 200, 162], 0)],
        ['1234'],
    ),
    (
        'they share 35% of their height: two',
        [('1234', [100, 100, 200, 140], 0), ('123', [100, 126, 200, 166], 0)],
        ['1234', '123'],
    ),
    ('turned another way', [('1234', top, 90), ('123', top, 270)], ['1234', '123']),
    ('to the right of the spot', [('1234', [400, 100, 500, 140], 0)], []),
    ('under the spot', [('1234', [100, 300, 200, 340], 0)], []),
    ('35% of it at the spot, across', [('1234', [265, 100, 365, 140], 0)], ['1234']),
    ('25% of it at the spot, across', [('1234', [275, 100, 375, 140], 0)], []),
    ('35% of it at the spot, down', [('1234', [100, 186, 200, 226], 0)], ['1234']),
    ('25% of it at the spot, down', [('1234', [100, 190, 200, 230], 0)], []),
    (
        'never more than three',
        [('1' * (9 - k), [100, 100 + 25 * k, 300, 120 + 25 * k], 0) for k in range(4)],
        ['1' * 9, '1' * 8, '1' * 7],
    ),
):
    check('lines: ' + what, [l['text'] for l in R._lines(found, group)], want)


# ---- how a spot is shown: which way it is turned, and how much of the pack is in the picture
def shown(looks):
    return [(turn, back((0, 0, 1, 1))[0]) for _, turn, back in looks]


def about(what, looks, want):
    got = shown(looks)
    near = (
        len(got) == len(want)
        and all(
            a[0] == b[0] and max(abs(m - n) for m, n in zip(a[1], b[1])) <= 1
            for a, b in zip(got, want)
        )
    )
    check(what, near or got, True)


long, tall, block = [300, 500, 540, 540], [300, 300, 340, 540], [400, 400, 600, 500]
about(
    'two quick looks, the second one wide',
    R._glances(PACK, [long]),
    [(0, [284, 484, 556, 556]), (0, [200, 476, 640, 564])],
)
about(
    'two quick looks at sideways writing',
    R._glances(PACK, [tall]),
    [(90, [280, 280, 360, 560]), (270, [280, 280, 360, 560])],
)
about(
    'three more looks',
    R._more(PACK, [long]),
    [(0, [276, 476, 564, 564]), (0, [240, 476, 600, 564]), (0, [260, 476, 580, 564])],
)
about(
    'four more looks at sideways writing',
    R._more(PACK, [tall]),
    [(t, [300 - r, 300 - r, 340 + r, 540 + r]) for r in (32, 60) for t in (90, 270)],
)
about(
    'a second chance for one line: twice, whole',
    R._second_chance(PACK, [long]),
    [(0, [280, 480, 560, 560])] * 2,
)
about(
    'a second chance for sideways writing',
    R._second_chance(PACK, [tall]),
    [(90, [280, 280, 360, 560]), (270, [280, 280, 360, 560])],
)
about(
    'a second chance for a block: whole, wide, and two halves',
    R._second_chance(PACK, [block]),
    [
        (0, [350, 350, 650, 550]),
        (0, [0, 350, 1000, 550]),
        (0, [386, 386, 613, 468]),
        (0, [386, 431, 613, 513]),
    ],
)
for what, box, turns in (
    ('just over 1.6 times as high as wide', [300, 300, 340, 366], [90, 270]),
    ('just under', [300, 300, 340, 362], [0, 0]),
):
    check('sideways? ' + what, [t for t, _ in shown(R._glances(PACK, [box]))], turns)
    check('and with more looks', {t for t, _ in shown(R._more(PACK, [box]))}, {*turns})
    check('and later', {t for t, _ in shown(R._second_chance(PACK, [box]))}, {*turns})

# ---- is a line cut off by the edge of a look? A look 240 dots wide, on a strip of 320, at a line
# 40
# dots high
_, _, back = R._strip(PACK, [300, 480, 540, 560], 0)
for gap, want in ((1, 'end'), (3, 'end'), (5, '')):
    said = back((.25, .25, (280 - gap) / 320, .75))
    check(f'it stops {gap} dots before the edge', said, ([340, 500, 540 - gap, 540], want))
check('a line without any height was cut off', back((.25, .5, .75, .5))[1], 'top bottom')

# ---- each line of numbers is shown small and soft six times, but only once
spot = {'group': [long], 'numbers': [('16/08/2022', long, 0)], 'done': []}
about('six looks at a whole date', R._small_lines(PACK, spot), [(0, [280, 480, 560, 560])] * 6)
check('not again', R._small_lines(PACK, spot), [])
spot['numbers'] = [('16/08/2022 L97', [290, 500, 570, 540], 0)]
check('a little longer: not again', len(R._small_lines(PACK, spot)), 0)
spot['numbers'] = [('16/08/2022 L97 12:30', [240, 500, 540, 540], 0)]
check('much longer: yes', len(R._small_lines(PACK, spot)), 6)
spot['numbers'] = [('16/08/2022', [240, 480, 540, 542], 0)]
check('much higher: yes', len(R._small_lines(PACK, spot)), 6)
spot['numbers'] = [('16/08/2022', [600, 500, 840, 540], 0)]
spot['group'] = [[240, 480, 840, 542]]
check('the same size somewhere else: yes', len(R._small_lines(PACK, spot)), 6)
for text, wide in (('2022', True), ('20221', False), ('16 AUG', False), ('97', True)):
    spot = {'group': [long], 'numbers': [(text, long, 0)], 'done': []}
    left = min(place[0] for _, place in shown(R._small_lines(PACK, spot)))
    check(f'all it read is {text}: look wider?', left < 250, wide)

# ---- only the print
spot = {'group': [long], 'numbers': [('16/08/2022', [300, 500, 440, 540], 0)], 'done': []}
about('the line it saw', R._only_the_print(PACK, spot, ((44, 1.5),)), [(0, [280, 480, 460, 560])])
spot['numbers'] = []
about(
    'no line: the whole spot',
    R._only_the_print(PACK, spot, ((44, 1.5),)),
    [(0, [280, 480, 560, 560])],
)
spot['group'] = [tall]
check('sideways', [t for t, _ in shown(R._only_the_print(PACK, spot, ((44, 1.5),)))], [90])
label = Image.new('RGB', (600, 200), (90, 140, 60))
label.paste((20, 20, 20), (280, 80, 285, 120))
page = np.asarray(R._small(label, [250, 80, 320, 120], 44, 1.5, 'ink')[0].convert('L'))
check('only the print: white paper', int(page[0, 0]) == 255 and int(np.median(page)) == 255, True)
check('only the print: dark print', int(page.min()) < 100, True)


# ---- a second opinion is only asked at the place that shows the date
def seen_at(text, box):
    look = [(text, [.99] * len(text), box, '')]
    return {'group': [box], 'box': box, 'looks': [look, look], 'numbers': [(text, box, 0)]}


date, code = seen_at('USE BY 16/08/2022', long), seen_at('L97 1234', [300, 800, 540, 840])
check('only where the date is', R._where_it_is([code, date], TODAY), [date])
check('no date, no second opinion', R._where_it_is([code], TODAY), [])


# ---- the whole search, with a pretend Florence-2 that writes down what it was asked
class Pretend:
    """Points at one spot on every pack, and reads there what that pack says."""

    def __init__(self, *says):
        self.says, self.asked, self.most, self.by_line = says, [], 0, 0

    def look(self, pictures, width=768, height=768):
        assert len(pictures), 'nothing to look at'
        self.most = max(self.most, len(pictures))
        return np.array([p.getpixel((0, 0))[0] for p in pictures])

    def ask(self, seen, task, words='', sizes=None, longest=64):
        assert len(seen), 'nothing to ask about'
        self.asked.append((task, longest, sorted({*seen.tolist()})))
        return [
            {'bboxes': [[.3 * w, .4 * h, .7 * w, .5 * h]], 'quad_boxes': [], 'labels': []}
            for w, h in sizes
        ]

    def read(self, seen, by_line=False, shape=None):
        assert len(seen), 'nothing to read'
        self.by_line += by_line * len(seen)
        return [
            [(self.says[k], [.99] * len(self.says[k]), (.2, .3, .8, .5) if by_line else None)]
            for k in seen.tolist()
        ]


def packs(n, size=(900, 900)):
    """Each pack has its own shade, so the pretend Florence-2 knows which one it sees."""
    return [Image.new('RGB', size, (k, k, k)) for k in range(n)]


f = Pretend('USE BY 16/08/2022', 'fresh milk')
read = R.read_packs(f, packs(2), TODAY)
check('two packs, two answers', [bool(r) for r in read], [True, True])
small = [who for task, longest, who in f.asked if longest == 600]
check('the small print is read only on the pack that is not settled', small, [[1]])
for text, closely in (
    ('fresh milk', False), ('L97', False), ('L9712', True), ('BEST BEFORE', True)
):
    f = Pretend(text)
    R.read_packs(f, packs(1), TODAY)
    check(f'{text}: read line by line?', f.by_line > 0, closely)
R.read_packs(f := Pretend('fresh milk'), packs(1, (300, 300)), TODAY)
check('a small pack is not searched from closer by', len(f.asked), 4)
f = Pretend(*['USE BY 16/08/2022'] * 14)
check('14 packs, 14 answers', len(R.read_packs(f, packs(14), TODAY)), 14)
check('never more than 12 packs at once', max(len(who) for *_, who in f.asked), 12)
print(f'{good} right, {bad} wrong')
sys.exit(bad > 0)
