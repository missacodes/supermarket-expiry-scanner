"""When one box holds more than one pack, does each get its own box? Made-up answers, so Florence-2
is not needed. test_twins.py does the same with made-up pictures.
python tests/test_two_in_one.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scanner'))
from PIL import Image
from two_in_one import along_one_side, fill, in_front, one_each, sharing, whole_shelf

wrong = []
whole, left, right, top, low = (
    [5, 5, 995, 995], [5, 5, 490, 995], [500, 5, 995, 995], [5, 5, 995, 520], [5, 510, 995, 995]
)
close = [  # what Florence-2 sees in a close-up of one box, and the packs that share it
    ('one pack', [whole], []),
    ('nothing', [], []),
    ('two packs side by side', [left, right], [left, right]),
    ('two packs stacked', [low, top], [top, low]),
    ('two packs, and a loose box round both', [whole, left, right], [left, right]),
    ('a short pack beside a tall one', [left, [500, 700, 995, 995]], [left, [500, 700, 995, 995]]),
    (
        'a flat pack beside a tall one',
        [[5, 5, 490, 995], [500, 820, 995, 990]],
        [[5, 5, 490, 995], [500, 820, 995, 990]],
    ),
    (
        'three in a row',
        [[5, 5, 330, 995], [340, 5, 660, 995], [670, 5, 995, 995]],
        [[5, 5, 330, 995], [340, 5, 660, 995], [670, 5, 995, 995]],
    ),
    ('a label in the middle of a pack', [whole, [200, 300, 800, 600]], []),
    ('a lid and a label do not share the pack', [[5, 5, 995, 200], [200, 400, 800, 700]], []),
    (
        'a picture on the left of a pack, not down to the floor',
        [[5, 5, 480, 600], [500, 5, 995, 995]],
        [],
    ),
    ('two things with a wide gap', [[5, 5, 300, 995], [700, 5, 995, 995]], []),
]
upright = lambda *ends: [[x0, 5, x1, 995] for x0, x1 in ends]
flat = lambda *ends: [[5, y0, 995, y1] for y0, y1 in ends]
for name, seen, together in [  # just enough, and just not enough
    ('a narrow pack', upright((5, 135), (140, 995)), True),
    ('a strip is no pack', upright((5, 95), (100, 995)), False),
    ('a strip along the floor is no pack', [left, [500, 880, 995, 995]], False),
    ('stacked, one half as wide as the other', [[5, 5, 600, 495], [5, 500, 995, 995]], True),
    ('stacked, one too narrow', [[5, 5, 450, 495], [5, 500, 995, 995]], False),
    ('the first starts a little late', upright((70, 490), (500, 995)), True),
    ('the first starts too late', upright((90, 490), (500, 995)), False),
    ('a small gap', upright((5, 400), (540, 995)), True),
    ('a gap that is too wide', upright((5, 400), (560, 995)), False),
    ('they overlap a little', upright((5, 600), (500, 995)), True),
    ('they overlap too much', upright((5, 650), (500, 995)), False),
    ('a narrow one between two others', upright((5, 500), (505, 630), (655, 995)), True),
    ('no pack there, only a strip', upright((5, 500), (475, 590), (670, 995)), False),
    (
        'two low packs that leave the box half empty',
        [[5, 300, 490, 995], [500, 300, 995, 995]],
        False,
    ),
    ('six in a row', upright(*((5 + 165 * i, 165 + 165 * i) for i in range(6))), True),
]:
    if sharing(seen) != (seen if together else []):
        wrong.append(f'close look, {name}: {sharing(seen)}')
if sharing([left, right, *flat((5, 330), (340, 660), (670, 995))]) != [left, right]:
    wrong.append('close look: two halves say more than three slices')
for name, seen, want in close:
    if sharing(seen) != want:
        wrong.append(f'close look, {name}: {sharing(seen)}')

jar, again_jar, bag = [32, 283, 537, 987], [40, 290, 530, 980], [5, 5, 990, 985]
card, card_seen_whole = [173, 805, 826, 998], [173, 805, 826, 985]
front = [  # what the three questions see in one box: packs in front, and other things in front
    ('a pack alone', [[bag], [bag], [bag]], [], []),
    ('nothing', [[], [], []], [], []),
    ('a jar in front of a bag', [[bag, jar], [again_jar], [jar, bag]], [jar], []),
    ('only two questions see the jar', [[jar], [bag], [jar]], [], []),
    ('one question sees it twice, one not at all', [[jar, again_jar], [jar], []], [], []),
    (
        'the three do not mean the same thing',
        [[jar], [[32, 600, 537, 987]], [[400, 283, 900, 987]]],
        [],
        [],
    ),
    ('a price card', [[bag], [bag], [card]], [], [card]),
    (
        'a card that does not reach the edge is only a label',
        [[bag], [bag], [card_seen_whole]],
        [],
        [],
    ),
    (
        'a jar and a price card',
        [[jar], [jar], [jar, [600, 850, 950, 998]]],
        [jar],
        [[600, 850, 950, 998]],
    ),
    ('a label that does not reach the bottom', [[[200, 300, 800, 900]]] * 3, [], []),
    ('something tiny', [[[400, 900, 500, 998]]] * 3, [], []),
    ('still too small', [[[400, 850, 580, 990]]] * 3, [], []),
    ('a small pack', [[[400, 790, 580, 990]]] * 3, [[400, 790, 580, 990]], []),
    ('the third sees only its lower half', [[jar], [jar], [[32, 600, 537, 987]]], [], []),
    ('almost the whole picture is the pack itself', [[[20, 60, 960, 998]]] * 3, [], []),
    ('two packs in front', [[jar, [600, 400, 950, 980]]] * 3, [jar, [600, 400, 950, 980]], []),
]
for name, answers, packs, things in front:
    if in_front(answers) != (packs, things):
        wrong.append(f'in front, {name}: {in_front(answers)}')

one, part = [17, 36, 984, 960], [17, 35, 575, 960]
warning = [  # only one of two packs is seen: is there a warning?
    ('one pack', [[one], [one], [one]], 0),
    ('two questions see the left one', [[one], [one, part], [part]], 1),
    ('only one question does', [[one], [one, part], [one]], 0),
    ('the right one', [[one], [[476, 17, 976, 919]], [[478, 17, 975, 917]]], 1),
    ('the lower one', [[[20, 500, 980, 985]], [one], [[22, 502, 978, 980]]], 1),
    ('two questions, but not the same part', [[part], [[17, 35, 400, 960]], [one]], 0),
    ('a label in the middle', [[[200, 30, 700, 970]]] * 3, 0),
    ('a label that does not reach the bottom', [[[20, 30, 500, 850]]] * 3, 0),
    ('it starts a little lower', [[[20, 55, 500, 970]]] * 3, 1),
    ('a label that does not reach the top', [[[20, 70, 500, 970]]] * 3, 0),
    ('it starts a little to the right', [[[50, 30, 500, 970]]] * 3, 1),
    ('it touches neither side', [[[70, 30, 500, 970]]] * 3, 0),
    ('a third of the box', [[[20, 30, 340, 970]]] * 3, 1),
    ('a narrow stripe', [[[20, 30, 240, 970]]] * 3, 0),
    ('nearly all of it', [[[20, 30, 790, 970]]] * 3, 0),
]
for name, answers, want in warning:
    if bool(along_one_side(answers)) != bool(want):
        wrong.append(f'warning, {name}: {along_one_side(answers)}')


for name, parts, want in [  # do they reach all four sides of the box?
    ('just', [[50, 50, 700, 940], [165, 348, 940, 940]], True),
    ('not the left side', [[70, 18, 787, 960], [165, 348, 975, 978]], False),
    ('not the top', [[23, 70, 787, 960], [165, 348, 975, 978]], False),
    ('not the right side', [[23, 18, 787, 960], [165, 348, 920, 978]], False),
    ('not the bottom', [[23, 18, 787, 920], [165, 348, 975, 920]], False),
]:
    if fill(parts) != want:
        wrong.append(f'do they fill the box, {name}: {not want}')


# ---- a box round a whole shelf. What one question saw on a real one is the first case
quorn = [[0, 0, 988, 998], [190, 0, 623, 411], [263, 244, 668, 605], [626, 0, 982, 310]]
quorn += [[243, 794, 635, 998], [674, 299, 787, 469], [243, 794, 636, 998]]
four = [[0, 0, 300, 400], [320, 0, 600, 400], [620, 0, 980, 400], [0, 500, 400, 900]]
shelf = [
    ('four packs and a price rail', [quorn[:1], quorn, quorn[:1]], True),
    ('the same, seen by the last question', [quorn[:1], quorn[:1], quorn], True),
    ('one of the four was seen by another question', [quorn[:4], quorn[4:], quorn[:1]], False),
    ('four things apart', [four, [], []], True),
    ('three things apart', [four[:3], [], []], False),
    ('three things, two of them seen twice', [four[:3] + four[:2], [], []], False),
    (
        'four small things, like the letters of a name',
        [[[100 * i, 0, 100 * i + 90, 400] for i in range(8)], [], []],
        False,
    ),
    ('three things and the whole box', [[*four[:3], [0, 0, 1000, 1000]], [], []], False),
    (
        'three things and one that lies half over another',
        [[*four[:3], [150, 0, 450, 400]], [], []],
        False,
    ),
    ('a little less than half over another', [[*four[:3], [0, 215, 300, 615]], [], []], True),
    ('a little more than half over another', [[*four[:3], [0, 185, 300, 585]], [], []], False),
    (
        'four things a little over a twentieth',
        [[[260 * i - 260, 0, 260 * i - 5, 200] for i in (1, 2, 3)] + [[0, 400, 255, 600]], [], []],
        True,
    ),
    (
        'four things a little under it',
        [[[260 * i - 260, 0, 260 * i - 15, 200] for i in (1, 2, 3)] + [[0, 400, 245, 600]], [], []],
        False,
    ),
    (
        'one of the four fills more than half',
        [[[0, 0, 1000, 590], *([x, 600, x + 300, 1000] for x in (0, 310, 620))], [], []],
        True,
    ),
    (
        'three things under a pack that nearly fills the box',
        [[[0, 0, 1000, 610], *([x, 620, x + 300, 1000] for x in (0, 310, 620))], [], []],
        False,
    ),
    ('nothing at all', [[], [], []], False),
]
for name, answers, want in shelf:
    if whole_shelf(answers) != want:
        wrong.append(f'a whole shelf, {name}')


class Eyes:
    """Stands in for Florence-2. answers = for each round, for each question, what it sees in every
    picture, from 0 to 1000.
    """

    def __init__(self, *rounds):
        self.rounds, self.asked = rounds, 0

    def look(self, pictures):
        self.saw = [p.size for p in pictures]
        return pictures

    def ask(self, seen, task, words, sizes, longest):
        r, q = divmod(self.asked, 3)
        self.asked += 1
        found = self.rounds[r][q] if r < len(self.rounds) else [whole]
        return [
            {'bboxes': [[v * s / 1000 for v, s in zip(b, (w, h, w, h))] for b in found]}
            for _, (w, h) in zip(seen, sizes)
        ]


photo, box = Image.new('RGB', (1000, 1000)), [100, 100, 500, 900]


def near(got, want):
    return (
        len(got) == len(want)
        and all(abs(g - w) < 12 for a, b in zip(got, want) for g, w in zip(a, b))
    )


rounds = [
    (
        'all three questions see two packs',
        [[left, right]] * 3,
        [[100, 100, 298, 900], [300, 100, 500, 900]],
    ),
    (
        'two of three see two packs',
        [[left, right], [whole], [left, right]],
        [[100, 100, 298, 900], [300, 100, 500, 900]],
    ),
    ('only one sees two packs', [[left, right], [whole], [whole]], [box]),
    ('one pack', [[whole]] * 3, [box]),
    (
        'a jar in front: the box of the pack behind stays',
        [[whole, jar]] * 3,
        [box, [101, 321, 319, 902]],
    ),
    (
        'two that cover each other partly, and fill the box: the big box goes',
        [[whole, [23, 18, 787, 960], [165, 348, 975, 978]]] * 3,
        [[97, 103, 422, 881], [158, 375, 502, 896]],
    ),
    ('a price card gets no box', [[whole], [whole], [whole, card]], [box]),
    (
        'one question sees two packs, another sees three: the two count',
        [upright((5, 300), (310, 995)), upright((5, 400), (410, 700), (710, 995)), [whole]],
        [[100, 100, 217, 900], [221, 100, 500, 900]],
    ),
]
for name, answers, want in rounds:
    got = [p['box'] for group in one_each(Eyes(answers), photo, [box]) for p in group]
    if not near(got, want):
        wrong.append(f'each its own box, {name}: {got}')
# may there be a second pack in the box?
for name, answers, others, want in [
    ('one pack', [[whole]] * 3, [], [False]),
    ('two questions see only the left one', [[whole], [whole, part], [part]], [], [True]),
    (
        'that part is the next pack, which has a box',
        [[whole], [part], [part]],
        [[90, 90, 345, 900]],
        [False, True],  # that next pack gets the same answers here, and nothing explains them
    ),
    (
        'the next pack covers less than half of that part',
        [[whole], [part], [part]],
        [[90, 90, 200, 900]],
        [True, True],
    ),
    (
        'the part is a jar in front, seen by all three',
        [[whole, [17, 35, 575, 995]]] * 3,
        [],
        [False, False],
    ),
]:
    got = one_each(Eyes(answers), photo, [box, *others])
    got = [p['two'] for group in got for p in group]
    if got != want:
        wrong.append(f'a second pack in the box, {name}: {got}')
# one box round a whole shelf gets the warning, on the photo too
[[got]] = one_each(Eyes([[whole], four, [whole]]), photo, [box])
if not got['two']:
    wrong.append(f'no warning for a whole shelf: {got}')
# the box is cut in two. Then only two questions see that the left half holds two packs again
first, second = [[left, right]] * 3, [[whole], [whole, part], [part]]
got = one_each(Eyes(first, second), photo, [box])
if [p['two'] for group in got for p in group] != [True, True]:
    wrong.append(f'a second pack in a half: {got}')
# it goes on cutting for three rounds. What is left after that may still hold more than one
got = one_each(Eyes(*[[[left, right]] * 3] * 9), photo, [[0, 100, 1000, 900]])
if [p['two'] for group in got for p in group] != [True] * 8:
    wrong.append(f'three rounds: {got}')
# a sliver of room round the box, so Florence-2 sees where the pack ends
eyes = Eyes([[whole]] * 3)
one_each(eyes, photo, [box])
if eyes.saw != [(424, 824)]:
    wrong.append(f'room round the box: {eyes.saw}')
# the pack knows where the price card is, on the photo
[[got]] = one_each(Eyes([[whole], [whole], [whole, card]]), photo, [box])
if not near(got['things'], [[161, 757, 437, 914]]):
    wrong.append(f'the place of a price card: {got}')
# the jar and the bag belong together, and the next box is a group of its own
got = one_each(Eyes([[whole, jar]] * 3), photo, [box, [520, 100, 920, 900]])
if [len(group) for group in got] != [2, 2]:
    wrong.append(f'a pack and the pack in front of it are one group: {got}')
many = sum(map(len, (close, front, warning, rounds, shelf))) + 16 + 5 + 5 + 5 + 1
print('WRONG:\n  ' + '\n  '.join(wrong) if wrong else f'{many} two-in-one cases, all right')
sys.exit(bool(wrong))
