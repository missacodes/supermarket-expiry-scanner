"""Does the tool put one box round each pack? Made-up boxes only, so Florence-2 is not needed.
python tests/test_find_packs.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scanner'))
import find_packs as finder
from find_packs import (
    BIG,
    FOODS,
    PACKS,
    SMALL,
    find_packs,
    first_look,
    fits_in,
    look_at,
    mostly_milk,
    pieces,
    price_labels,
    shelf_edge,
    tidy,
)

W, H = 3750, 5000
WHOLE, LEFT, RIGHT, CLOSE = (
    (0, 0, W, H), (0, 0, 1875, 1875), (1875, 0, 3750, 1875), (400, 1000, 1400, 2000)
)


# each question sees it in this many places
def seen(box, times, by=PACKS):
    return [(q, place, box) for q in by for place in (WHOLE, LEFT, RIGHT, CLOSE)[:times]]


bottle, jar, tin = [300, 700, 1000, 2000], [1300, 1300, 2100, 2010], [2500, 1200, 3200, 1990]
tub, lid, body = [2500, 1480, 3450, 2140], [2510, 1480, 3440, 1770], [2620, 1740, 3340, 2140]
box = [400, 900, 1700, 2000]
pouch, in_front = [2014, 3283, 2864, 4635], [2483, 4174, 3612, 4657]
carton, tall, its_lid = [488, 1146, 1367, 1538], [400, 300, 1400, 2800], [405, 300, 1395, 900]
wafers = [[450 + 240 * i, 1500, 650 + 240 * i, 1900] for i in range(5)]
four = [[300 + 650 * i, 700, 900 + 650 * i, 2000] for i in range(4)]

cases = [
    (
        'three packs, one box each',
        seen(bottle, 1) + seen(jar, 2) + seen(tin, 2),
        [bottle, jar, tin],
    ),
    (
        'a loose box round the row does not swallow the packs',
        seen(bottle, 1) + seen(jar, 2) + seen(tin, 2) + seen([290, 690, 3210, 2015], 1, ['foods']),
        [bottle, jar, tin],
    ),
    (
        'the same, when the loose box was seen twice',
        seen(bottle, 2)
        + seen(jar, 2)
        + seen(tin, 2)
        + seen([290, 690, 3210, 2015], 1, ['kinds', 'foods']),
        [bottle, jar, tin],
    ),
    (
        'two packs side by side in a loose box',
        seen(jar, 2) + seen(tin, 2) + seen([1290, 1190, 3210, 2015], 1, ['kinds']),
        [jar, tin],
    ),
    (
        'a loose box that hangs down past the shelf edge',
        seen(bottle, 2) + seen(jar, 2) + seen(tin, 2) + seen([290, 690, 3740, 2300], 1, ['kinds']),
        [bottle, jar, tin],
    ),
    (
        'a tub and its lid are one pack',
        seen(tub, 2, ['kinds', 'foods'])
        + seen(tub, 1, ['products'])
        + seen(lid, 2, ['kinds', 'foods'])
        + seen(lid, 1, ['products'])
        + seen(body, 1, ['foods']),
        [tub],
    ),
    (
        'wafers printed on a big box are not packs',
        seen(box, 2) + [f for w in wafers for f in [(q, CLOSE, w) for q in PACKS]],
        [box],
    ),
    (
        'a row of cakes printed high up on a box is not a row',
        seen(box, 1, ['kinds'])
        + [f for w in wafers for f in [(q, CLOSE, [w[0], 1000, w[2], 1400]) for q in PACKS]],
        [box],
    ),
    (
        'a pack that stands half in front of another',
        seen(pouch, 2) + seen(in_front, 1) + seen([2012, 3277, 3619, 4661], 1, ['kinds', 'foods']),
        [pouch, in_front],
    ),
    (
        'two parts that show nearly the same are not two packs',
        seen(box, 1) + seen([410, 900, 1100, 1990], 1) + seen([700, 910, 1390, 1995], 1),
        [box],
    ),
    (
        'one look drew the box far too tall',
        seen(carton, 2, ['kinds', 'foods']) + seen([488, 51, 1367, 1536], 1, ['foods']),
        [carton],
    ),
    (
        'a wide lid that was seen more often, from closer by',
        seen(tall, 1) + seen(its_lid, 2),
        [tall],
    ),
    (
        'a label on a pack gets no box of its own',
        seen(bottle, 2) + seen([400, 1200, 900, 1700], 2, ['kinds']),
        [bottle],
    ),
    (
        'the shelf itself, from one edge of the photo to the other',
        seen(bottle, 1) + [(q, WHOLE, [1, 1957, 3744, 2422]) for q in PACKS],
        [bottle],
    ),
    (
        'a strip of several shelves, from the top of the photo to the bottom',
        seen(bottle, 1) + [(q, WHOLE, [2, 45, 280, 4955]) for q in PACKS],
        [bottle],
    ),
    (
        'a wide pack that touches one edge of the photo',
        seen(bottle, 1) + [(q, WHOLE, [1100, 1957, 3749, 2422]) for q in PACKS],
        [bottle, [1100, 1957, 3749, 2422]],
    ),
    (
        'the front edge of a shelf, with four bottles standing on it',
        [f for b in four for f in seen(b, 1)] + seen([250, 1960, 3000, 2300], 1, ['foods']),
        four,
    ),
    (
        'a long flat pack with two bottles on it keeps its box',
        [f for b in four[:2] for f in seen(b, 1)] + seen([250, 1960, 2300, 2300], 1, ['foods']),
        [*four[:2], [250, 1960, 2300, 2300]],
    ),
    (
        'so does a long flat pack under four bottles that stand on another shelf',
        [f for b in four for f in seen(b, 1)] + seen([250, 2400, 3000, 2740], 1, ['foods']),
        [*four, [250, 2400, 3000, 2740]],
    ),
    (
        'a price card gets no box',
        seen(bottle, 2)
        + seen([1200, 2050, 1500, 2200], 2, ['price'])
        + seen([1200, 2050, 1500, 2200], 1, ['kinds']),
        [bottle],
    ),
]
wrong = []
for name, found, want in cases:
    got = tidy(found, W, H)
    if sorted(got) != sorted(want):
        wrong.append(f'{name}: got {got}')


# only the question "anything" saw this. Is it a pack? The bottle is sure to be one
def thing(box, times, price=0):
    return {'box': box, 'anything': times, 'price': price}


def beside(gap, high=1300, up=0, wide=700):
    return [1000 + gap, 2000 - up - high, 1000 + gap + wide, 2000 - up]


def above(gap, aside=0, wide=700):
    return [300 + aside, 700 - gap - 1300, 300 + aside + wide, 700 - gap]


for name, t, want in [
    ('right beside it, just as big', thing(beside(50), 1), True),
    ('a small overlap', thing(beside(-150), 1), True),
    ('they overlap too much', thing(beside(-200), 1), False),
    ('a little lower than the bottle', thing(beside(50, 1080), 1), True),
    ('too low, seen once', thing(beside(50, 1000), 1), False),
    ('as low, but seen twice', thing(beside(50, 1000), 2), True),
    ('far too low, seen twice', thing(beside(50, 840), 2), False),
    ('narrower', thing(beside(50, wide=580), 1), True),
    ('too narrow', thing(beside(50, wide=540), 1), False),
    ('two bottles away', thing(beside(1650), 1), True),
    ('three bottles away', thing(beside(1850), 1), False),
    ('it stands a little higher', thing(beside(50, up=350), 1), True),
    ('it hangs in the air', thing(beside(50, up=430), 1), False),
    ('on top of it', thing(above(20), 1), True),
    ('on top, with a small gap', thing(above(280), 1), True),
    ('on top, with a wide gap', thing(above(360), 1), False),
    ('on top, a little lower', thing(above(-250), 1), True),
    ('right under it: more likely a price label', thing([300, 2050, 1000, 3350], 1), False),
    ('on top, a little to the side', thing(above(20, 160), 1), True),
    ('on top, too far to the side', thing(above(20, 190), 1), False),
    ('far away, but seen three times', thing([2900, 3000, 3700, 4500], 3), True),
    ('far away, seen twice', thing([2900, 3000, 3700, 4500], 2), False),
    ('far away and too big, seen three times', thing([2700, 3000, 3700, 4500], 3), False),
    (
        'far away, seen three times, once as a price label',
        thing([2900, 3000, 3700, 4500], 3, 1),
        False,
    ),
]:
    cases.append(name)
    if fits_in(t, [bottle]) != want:
        wrong.append(f'only "anything" saw it, {name}: {not want}')

# the closer pieces: the first begins at the edge, the last ends at the edge, and each overlaps the
# next by about half
for w, h in ((3750, 5000), (5000, 3750), (4032, 3024), (2912, 5184), (3000, 3000), (4000, 6100)):
    for share in (BIG, SMALL):
        cut, side = pieces(w, h, share), round(min(w, h) * share)
        cases.append(f'pieces of {w} x {h}')
        for k, long in ((0, w), (1, h)):
            starts = sorted({p[k] for p in cut})
            steps = [b - a for a, b in zip(starts, starts[1:])]
            if (
                (starts[0], starts[-1] + side) != (0, long)
                or not .37 * side < max(steps) < .53 * side
                or any((p[2] - p[0], p[3] - p[1]) != (side, side) for p in cut)
            ):
                wrong.append(f'pieces of {w} x {h}: they start at {starts}, {side} wide')


class Eyes:
    """Stands in for Florence-2: it sees the same in every place, and counts how often it had to
    look.
    """

    def __init__(self, *boxes):
        self.boxes, self.looks, self.asked = boxes, 0, []

    def look(self, pictures):
        self.looks += len(pictures)
        return pictures

    def ask(self, seen, task, words, sizes, longest):
        self.asked.append((task, words, sizes, longest))
        return [{'bboxes': [list(b) for b in self.boxes]} if self.boxes else {} for _ in seen]


class Photo:
    size, width, height = (W, H), W, H

    def crop(self, place):
        return place


# a box cut off by the edge of a piece is thrown away, unless that is the edge of the photo too
one = [50, 60, 500, 900]
corners = [(x, y, x + 1000, y + 1000) for x in (0, 1000, W - 1000) for y in (0, 1000, H - 1000)]
for name, b, on in [
    ('whole', one, corners),
    ('cut off on the left', [5, 60, 500, 900], [p for p in corners if p[0] == 0]),
    ('cut off at the top', [50, 5, 500, 900], [p for p in corners if p[1] == 0]),
    ('cut off on the right', [50, 60, 995, 900], [p for p in corners if p[2] == W]),
    ('cut off at the bottom', [50, 60, 500, 995], [p for p in corners if p[3] == H]),
    ('just whole', [13, 13, 987, 987], corners),
]:
    want = {
        (q, p, (b[0] + p[0], b[1] + p[1], b[2] + p[0], b[3] + p[1]))
        for q in finder.QUESTIONS
        for p in on
    }
    cases.append(name)
    if {(q, p, tuple(o)) for q, p, o in look_at(Eyes(b), Photo(), corners)} != want:
        wrong.append(f'a box {name}: {look_at(Eyes(b), Photo(), corners)[:3]}')


def halves(photo, b):
    across = (b[0] + b[2]) // 2
    return [[b[0], b[1], across, b[3]], [across, b[1], b[2], b[3]]]


def pack(box, things=(), two=False):
    return {'box': box, 'things': list(things), 'two': two}


# What the close look and the search for twins say is given here. test_two_in_one.py tests how they
# find out
short, price = [700, 1300, 990, 1990], [600, 1900, 800, 2020]
for name, groups, twins, want in [
    (
        'the same pack twice gets two boxes, in reading order',
        [[pack(jar)], [pack(bottle)]],
        True,
        [pack(b) for b in halves(0, bottle) + halves(0, jar)],
    ),
    (
        'a part that is inside another box gets no box of its own',
        [[pack(bottle)], [pack([700, 750, 990, 1990])]],
        False,
        [pack(bottle)],
    ),
    (
        'a pack in front keeps its box, though it lies inside the box of the pack behind it',
        [[pack(bottle, [price]), pack(short)]],
        False,
        [pack(bottle, [price]), pack(short)],
    ),
    (
        'unless it had a box of its own already',
        [[pack(bottle), pack(short)], [pack([690, 1290, 1000, 2000])]],
        False,
        [pack(bottle)],
    ),
    ('there may be a second pack', [[pack(bottle, two=True)]], False, [pack(bottle, two=True)]),
    (
        'the second pack was a twin, and now each has its own box',
        [[pack(bottle, two=True)]],
        True,
        [pack(b) for b in halves(0, bottle)],
    ),
    (
        'a pack with another in front of it is not cut in halves',
        [[pack(bottle), pack(short)]],
        True,
        [pack(bottle), pack(short)],
    ),
]:
    finder.apart = halves if twins else lambda photo, b: [b]
    finder.one_each = lambda florence, photo, boxes: groups
    cases.append(name)
    got = find_packs(Eyes(), Photo(), seen(bottle, 2))
    if got != want:
        wrong.append(f'{name}: {got}')
finder.apart = lambda photo, b: [b]
finder.one_each = lambda florence, photo, boxes: [[pack(b)] for b in boxes]

# each question is asked about each place, with the size of that place
eyes = Eyes()
first_look(eyes, Photo())
cases.append('the first look')
if (
    eyes.looks != 1 + len(pieces(W, H, BIG))
    or {s for *_, sizes, _ in eyes.asked for s in sizes} != {(W, H), (1875, 1875)}
    # one picture may hold more things than a piece of it, so Florence-2 may say more about it
    or [longest for *_, longest in eyes.asked] != [600] * 5 + [400] * 5
):
    wrong.append(f'the first look: {eyes.looks} looks')

for name, found, more in [
    ('big packs: no closer pieces', seen(bottle, 2) + seen(jar, 2) + seen(tin, 2), False),
    (
        'small packs: closer pieces',
        seen([300, 700, 600, 1100], 2) + seen([900, 760, 1200, 1100], 2),
        True,
    ),
    ('nothing found: closer pieces', [], True),
]:
    eyes = Eyes()
    find_packs(eyes, Photo(), found)
    cases.append(name)
    if (eyes.looks > 0) != more:
        wrong.append(f'{name}: {eyes.looks} more looks')


class Names(Eyes):
    """Sees four foods in every picture, and says what they are."""

    def ask(self, seen, task, words, sizes, longest):
        four = {'bboxes': [[200 * i + 10, 100, 200 * i + 90, 300] for i in range(4)]}
        if words == FOODS:
            four['labels'] = ['bottles of milk', 'cheese', 'milk', 'pots of yoghurt']
        return [four] * len(sizes)


found = look_at(Names(), Photo(), [(0, 0, W, H)])
cases.append('what Florence-2 calls milk is noted, and does not change the boxes')
if (
    [f[2] for f in found if f[0] == 'milk'] != [[10, 100, 90, 300], [410, 100, 490, 300]]
    or tidy(found, W, H) != tidy([f for f in found if f[0] != 'milk'], W, H)
):
    wrong.append(f'milk: {found}')
for foods, milk, want in [
    (96, 21, True), (26, 4, False), (10, 2, False), (9, 2, True), (0, 0, False), (1, 1, True)
]:
    cases.append(f'{milk} of {foods} foods are milk')
    named = [('foods', WHOLE, bottle)] * foods + [('milk', WHOLE, bottle)] * milk
    if mostly_milk(named) != want:
        wrong.append(cases[-1])


class Reads(Eyes):
    """Reads the same writing on every picture."""

    def ask(self, seen, task, words='', sizes=None, longest=64):
        return [self.says] * len(seen)


label, flat = [400, 2010, 800, 2250], [1400, 2020, 2000, 2300]
wide = [350, 2010, 2050, 2350]
two = [[300, 700, 1000, 2000], [1200, 700, 1900, 2000]]  # two packs, 700 x 1300
for name, spot, taken in [
    ('smaller than the packs, just', [350, 2010, 950, 2610], True),
    ('not much smaller than the packs', [350, 2010, 960, 2620], False),
    ('flat, just', [300, 2010, 1300, 2402], True),
    ('not flat', [300, 2010, 1270, 2402], False),
    ('a little over half as high as the pack', [500, 2010, 800, 2780], True),
    ('nearly as high as the pack', [500, 2010, 800, 2800], False),
    ('its top a little inside the pack', [400, 1940, 800, 2180], True),
    ('its top well inside the pack', [400, 1930, 800, 2170], False),
    ('a small gap under the pack', [400, 2150, 800, 2390], True),
    ('a wide gap under the pack', [400, 2160, 800, 2400], False),
    ('a little more than half of it under the pack', [105, 2010, 505, 2250], True),
    ('a little less than half of it under the pack', [95, 2010, 495, 2250], False),
]:
    eyes = Reads()
    eyes.says = 'CHEESE £2.20'
    cases.append(name)
    if price_labels(eyes, Photo(), [*two, spot]) != [spot] * taken:
        wrong.append(f'a price label, {name}')


def standing(*packs, high=300, wide=400):
    """The front edge of a shelf, 2800 dots wide, and the packs on it: (where, how far they reach
    below its top).
    """
    board = [100, 2000, 2900, 2000 + high]
    return board, [board, *([x, 1000 + y, x + wide, 2000 + y] for x, y in packs)]


three = [(200, 0), (700, 0), (1200, 0)]
for name, (board, packs), want in [
    ('three packs on it', standing(*three), True),
    ('two packs on it', standing(*three[:2]), False),
    ('one stands a little past its end', standing((28, 0), *three[1:]), True),
    ('one stands well past its end', standing((12, 0), *three[1:]), False),
    ('one ends a little above it', standing((200, -45), *three[1:]), True),
    ('one ends well above it', standing((200, -55), *three[1:]), False),
    ('one reaches a little below its top', standing((200, 115), *three[1:]), True),
    ('one reaches well below its top', standing((200, 125), *three[1:]), False),
    ('two of them overlap a little', standing(*three[:2], (984, 0)), True),
    ('two of them overlap by a third', standing(*three[:2], (968, 0)), False),
    ('a high board', standing(*three, high=690), True),
    ('too high for a board', standing(*three, high=710), False),
    ('the packs fill enough of it', standing(*three, wide=380), True),
    ('the packs fill too little of it', standing(*three, wide=368), False),
]:
    cases.append(name)
    if shelf_edge(board, packs) != want:
        wrong.append(f'the front edge of a shelf, {name}')
for name, says, packs, want in [
    ('a price label under a pack', 'SUPER BERRY SMOOTHIE£2.20', [bottle, jar, label], [label]),
    ('a wide price label under two packs', 'BURGERS £4.50', [bottle, jar, wide], [wide]),
    ('a small flat pack under a pack', 'HAM USE BY 12.10.20', [bottle, jar, flat], []),
    ('its date without a day looks like a price', 'HAM 12.20', [bottle, jar, flat], []),
    ('a price on a pack that nothing stands on', 'ONLY £1.00', [bottle, jar, lid], []),
    ('a price on a pack as big as the others', 'ONLY £1.00', [jar, [1300, 2020, 2100, 2700]], []),
    ('no packs at all', '£2.20', [], []),
]:
    eyes = Reads()
    eyes.says = says
    cases.append(name)
    got = price_labels(eyes, Photo(), packs)
    if got != want:
        wrong.append(f'{name}: {got}')
print('WRONG:\n  ' + '\n  '.join(wrong) if wrong else f'{len(cases)} box cases, all right')
sys.exit(bool(wrong))
