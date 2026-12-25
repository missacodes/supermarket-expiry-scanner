"""Packs that touch: does a date ever count for the wrong pack? Stand-ins for Florence-2, so this
takes no time.
python tests/test_scan.py
"""

import contextlib
import datetime as dt
import io
import json
import sys
import tempfile
import types
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scanner'))
import scan as S

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'marking'))
import azure_shelves as A
from decide import out_of_sight
from move_closer import times_closer

TODAY, PHOTO = dt.date(2021, 11, 1), Image.new('RGB', (1000, 800), 'white')


def found(*boxes, things=(), two=False):
    """The packs as find_packs() gives them. things = what stands in front of the first one. two =
    does the close look warn that there may be two packs in the first box?
    """
    return [
        {'box': b, 'things': [] if i else list(things), 'two': two and not i}
        for i, b in enumerate(boxes)
    ]


def shelf(*packs, twins=False, **first):
    """packs = (box, [(printed date, where on the photo)]). Every look reads every date clearly.
    twins = the same print shows twice in every box. first = what is known about the first pack.
    """
    S.first_look = lambda *a: []
    S.tidy = lambda *a: []
    S.times_closer = lambda *a: 0
    S.mostly_milk = lambda *a: False
    S.find_packs = lambda *a: found(*(b for b, _ in packs), **first)
    S.may_be_two = lambda *a: twins

    def read(florence, crops, today):
        out = []
        for (b, dates), crop in zip(packs, crops):
            room = .015 * max(b[2] - b[0], b[3] - b[1])
            x, y = max(0, round(b[0] - room)), max(0, round(b[1] - room))
            lines = []
            for t, w in dates:
                place = [w[0] - x, w[1] - y, w[2] - x, w[3] - y]
                lines.append((
                    t,
                    [.99] * len(t),
                    place,
                    ' '.join(
                        ('start?', 'top?', 'end?', 'bottom?')[k]
                        for k in out_of_sight(place, crop.size, crop.info['beside'])
                    ),
                ))
            out.append(
                [{
                    'box': [0, 0, *crop.size],
                    'looks': [[(' '.join(t for t, *_ in lines), [.99] * 99, None), *lines]] * 3,
                }]
                if lines
                else []
            )
        return out

    S.read_packs = read
    return [p['state'] for p in S.scan(None, PHOTO, TODAY)[1]]


# they stand clear of the edge of the photo, just
left, right, over = [5, 5, 500, 795], [502, 5, 995, 795], [440, 5, 995, 795]
short = [100, 500, 400, 795]  # stands in front of the left one
cases = [
    (
        'two packs side by side, each with its own date',
        shelf(
            (left, [('2021.08.16', [100, 300, 300, 330])]),
            (right, [('2022.08.16', [600, 300, 800, 330])]),
        ),
        ['out', 'fine'],
    ),
    (
        'made and use-by on one pack',
        shelf(
            (left, [('2020.08.16', [100, 300, 300, 330]), ('2022.08.16', [100, 340, 300, 370])]),
            (right, []),
        ),
        ['fine', 'no date'],
    ),
    (
        "the neighbour's later date shows inside an out-of-date pack's box",
        shelf(
            (left, [('2021.08.16', [100, 300, 300, 330]), ('2022.08.16', [445, 300, 498, 330])]),
            (over, [('2022.08.16', [445, 300, 645, 330])]),
        ),
        ['not sure', 'fine'],
    ),
    (
        "only the neighbour's date can be read",
        shelf(
            (left, [('2022.08.16', [445, 300, 498, 330])]),
            (over, [('2022.08.16', [445, 300, 645, 330])]),
        ),
        ['not sure', 'fine'],
    ),
    (
        'a fine date, but the box may hold two packs',
        shelf(
            (left, [('2022.08.16', [100, 300, 300, 330])]),
            (right, [('2021.08.16', [600, 300, 800, 330])]),
            twins=True,
        ),
        ['not sure', 'out'],
    ),
    (
        'the close look warns that there may be two packs in the first box',
        shelf(
            (left, [('2022.08.16', [100, 300, 300, 330])]),
            (right, [('2022.08.16', [600, 300, 800, 330])]),
            two=True,
        ),
        ['not sure', 'fine'],
    ),
    (
        'the same warning, but the date has passed: still take it off the shelf',
        shelf((left, [('2021.08.16', [100, 300, 300, 330])]), two=True),
        ['out'],
    ),
    *[
        (
            f'a pack cut off by the {side} edge of the photo',
            [shelf((box, [(date, [200, 300, 400, 330])])) for date in ('2022.08.16', '2021.08.16')],
            [['not sure'], ['out']],
        )
        for side, box in (
            ('left', [4, 100, 600, 700]),
            ('top', [100, 3, 600, 700]),
            ('right', [100, 100, 996, 700]),
            ('bottom', [100, 100, 600, 797]),
        )
    ],
    (
        'a pack that stands clear of all four edges',
        shelf(([5, 4, 995, 796], [('2022.08.16', [200, 300, 400, 330])])),
        ['fine'],
    ),
    (
        'the boxes overlap, but the dates are well inside',
        shelf(
            (left, [('2021.08.16', [100, 300, 300, 330])]),
            (over, [('2022.08.16', [600, 300, 800, 330])]),
        ),
        ['out', 'fine'],
    ),
    (
        'the edge of the pack behind runs through the pack in front, but it hides nothing there',
        shelf(
            (left, [('2021.08.16', [100, 100, 300, 130])]),
            ([260, 500, 560, 795], [('2022.08.16', [330, 700, 498, 730])]),
        ),
        ['out', 'fine'],
    ),
    (
        'the pack in front hides the year',
        shelf(
            (left, [('24 JAN', [320, 300, 430, 330])]),
            (over, [('2022.08.16', [600, 300, 800, 330])]),
        ),
        ['not sure', 'fine'],
    ),
    (
        'the pack in front hides the day',
        shelf(
            (left, [('2020.08.16', [100, 300, 300, 330])]),
            ([480, 0, 1000, 800], [('AUG 2021', [502, 300, 640, 330])]),
        ),
        ['out', 'not sure'],
    ),
    (
        'the pack in front hides nothing: the date is complete',
        shelf(
            (left, [('24 JAN 2022', [250, 300, 430, 330])]),
            (over, [('2022.08.16', [600, 300, 800, 330])]),
        ),
        ['fine', 'fine'],
    ),
    (
        'a short pack in front, with its own date. Nothing can be read on the pack behind it',
        shelf(
            (left, [('2022.08.16', [150, 600, 350, 630])]),
            (short, [('2022.08.16', [150, 600, 350, 630])]),
        ),
        ['not sure', 'fine'],
    ),
    (
        'the pack behind is out of date, and the pack in front is fine',
        shelf(
            (left, [('2021.08.16', [100, 200, 300, 230]), ('2022.08.16', [150, 600, 350, 630])]),
            (short, [('2022.08.16', [150, 600, 350, 630])]),
        ),
        ['not sure', 'fine'],
    ),
    (
        'both have a date, and each look at the big box reads only the one behind',
        shelf(
            (left, [('2021.08.16', [100, 200, 300, 230])]),
            (short, [('2022.08.16', [150, 600, 350, 630])]),
        ),
        ['out', 'fine'],
    ),
    (
        'the short pack in front hides the lower half of the date',
        shelf((left, [('2022.08.16', [150, 485, 350, 515])]), (short, [])),
        ['not sure', 'no date'],
    ),
    (
        'a date on a price card in front of the pack',
        shelf((left, [('12 NOV 2021', [150, 700, 350, 730])]), things=[[100, 660, 400, 815]]),
        ['not sure'],
    ),
    (
        'a price card hides the lower half of the date',
        shelf((left, [('2022.08.16', [150, 640, 350, 670])]), things=[[100, 660, 400, 815]]),
        ['not sure'],
    ),
    (
        'a price card hides the year',
        shelf((left, [('24 JAN', [150, 700, 250, 730])]), things=[[260, 660, 480, 815]]),
        ['not sure'],
    ),
    (
        'a price card that hides nothing',
        shelf((left, [('2022.08.16', [150, 300, 350, 330])]), things=[[100, 660, 400, 815]]),
        ['fine'],
    ),
]


class Azure:
    """A stand-in for Azure: it gives back the lines of writing that lie on the picture it is sent.
    """

    def __init__(self, *lines):
        self.lines = lines

    def read(self, picture):
        x, y = picture.info.get('from', (0, 0))
        inside = [
            (t, [.99] * len(t), [w[0] - x, w[1] - y, w[2] - x, w[3] - y]) for t, w in self.lines
        ]
        return {
            'seconds': 1,
            'size': picture.size,
            'lines': [
                l
                for l in inside
                if 0 <= (l[2][0] + l[2][2]) / 2 <= picture.width
                and 0 <= (l[2][1] + l[2][3]) / 2 <= picture.height
            ],
        }


def three_ways(on_shelf, *lines):
    """Azure with one picture of the whole shelf, with one of each pack, and in the tool itself: does
    its reading get the same rules every time? In the tool, Florence-2 only finds the packs.
    """
    shelf()
    real, S.find_packs, S.read_packs = Image.Image.crop, lambda *a: on_shelf, None

    def crop(picture, box):
        new = real(picture, box)
        new.info['from'] = box[:2]
        return new

    Image.Image.crop = crop
    try:
        ways = [w for w, _ in A.both_ways(Azure(*lines), PHOTO, on_shelf, TODAY).values()]
        ways.append(S.scan(None, PHOTO, TODAY, azure=Azure(*lines))[1])
        return [[p['state'] for p in packs] for packs in ways]
    finally:
        Image.Image.crop = real


cases += [
    (
        'Azure: each pack with its own date',
        three_ways(
            found(left, right),
            ('2021.08.16', [100, 300, 300, 330]),
            ('2022.08.16', [600, 300, 800, 330]),
        ),
        [['out', 'fine']] * 3,
    ),
    (
        'Azure: a pack cut off by the edge of the photo',
        three_ways(found([0, 5, 500, 795]), ('2022.08.16', [100, 300, 300, 330])),
        [['not sure']] * 3,
    ),
    (
        'Azure: the pack in front hides the year',
        three_ways(
            found(left, over),
            ('24 JAN', [320, 300, 430, 330]),
            ('2022.08.16', [600, 300, 800, 330]),
        ),
        [['not sure', 'fine']] * 3,
    ),
    (
        'Azure: the date lies where the two boxes overlap',
        three_ways(found(left, [380, 5, 995, 795]), ('2022.08.16', [390, 300, 490, 330])),
        [['not sure', 'not sure']] * 3,
    ),
    (
        'Azure: the date is on a price card in front of the pack',
        three_ways(
            found(left, things=[[100, 660, 400, 815]]), ('12 NOV 2021', [150, 700, 350, 730])
        ),
        [['not sure']] * 3,
    ),
    (
        'Azure: there may be two packs in the box',
        three_ways(found(left, two=True), ('2022.08.16', [100, 300, 300, 330])),
        [['not sure']] * 3,
    ),
]


def judged_from(text, things=(), others=()):
    """One pack, with one line of writing. Does something in front of it, or the pack next to it,
    get in the way? Returns its colour and the reason.
    """
    S.may_be_two = lambda *a: False
    packs = found(left, *others, things=things)
    line = (text, [.99] * len(text), [100, 660, 300, 690], '')
    read = [[{'box': left, 'looks': [[line]] * 3}]] + [[] for _ in others]
    cuts = [(PHOTO, (0, 0, *PHOTO.size))] * len(packs)
    first = S.not_the_neighbours(S.judged(packs, cuts, read, TODAY))[0]
    return first['state'], first['why']


# the writing is 30 dots high. These boxes begin 18 dots down, and 12 dots down
less_than_half, more_than_half = [0, 678, 500, 800], [0, 672, 500, 800]
fine = ('fine', '16 Aug 2022 has not passed')
on_card = ('not sure', 'The date may be on something in front of this pack')
next_door = ('not sure', 'The date may belong to the pack next to it')
only_made = ('not sure', 'Only the day it was made could be read: 16 Aug 2021')
cases += [
    ('nothing in the way', judged_from('2022.08.16'), fine),
    ('40% on a price card', judged_from('2022.08.16', things=[less_than_half]), fine),
    ('60% on a price card', judged_from('2022.08.16', things=[more_than_half]), on_card),
    ('40% on the next pack', judged_from('2022.08.16', others=[less_than_half]), fine),
    ('60% on the next pack', judged_from('2022.08.16', others=[more_than_half]), next_door),
    (
        'it lies half inside the next box, so that pack may hide something',
        judged_from('2022.08.16', others=[[0, 400, 900, 800]]),
        next_door,
    ),
    (
        'it lies inside the box of the pack behind it, which hides nothing',
        judged_from('2022.08.16', others=[[0, 100, 900, 800]]),
        fine,
    ),
    # a pack that already has a reason keeps it
    ('made on, and a card', judged_from('PRD 2021.08.16', things=[more_than_half]), only_made),
    ('made on, next door', judged_from('PRD 2021.08.16', others=[more_than_half]), only_made),
]


def scan_with(closer, **how):
    """What does scan() give, and what does it tell someone who watches? Two packs."""
    shelf((left, [('2021.08.16', [100, 300, 300, 330])]), (right, []))
    S.times_closer = lambda *a: closer
    told = []
    times, packs = S.scan(
        None, PHOTO, TODAY, watch=lambda boxes, packs: told.append((boxes, len(packs))), **how
    )
    return times, [p['state'] for p in packs], told


def with_small_print(tall):
    """A photo that seems close enough, but the date on one pack is only this many dots tall."""
    shelf((left, [('2021.08.16', [100, 300, 100 + 6 * tall, 300 + tall])]), (right, []))
    S.times_closer = lambda *a: 0
    times, packs = S.scan(None, PHOTO, TODAY)
    return round(times, 1), packs[0]['state'], 'Move closer' in packs[0]['why']


def seen_from(long, milk):
    """A photo in which the packs look this many dots long. How many times closer must staff stand?
    """
    shelf((left, []))
    S.tidy = lambda *a: [[0, 0, 100, long]] * 6
    S.times_closer, S.mostly_milk = times_closer, lambda *a: milk
    return round(S.scan(None, PHOTO, TODAY)[0], 2)


def watched(closer):
    """The same with Azure as the reader. Also how many pictures were sent to it."""
    sent, reader = [], Azure(('2021.08.16', [100, 300, 300, 330]))
    real, reader.read = reader.read, lambda picture: sent.append(1) or real(picture)
    return *scan_with(closer, azure=reader), len(sent)


cases += [
    (
        'Azure, and someone who watches: one picture is sent, and all packs come at once',
        watched(0)[2:],
        ([([left, right], 0), ([left, right], 2)], 1),
    ),
    ('Azure, but the photo is too far away: nothing is sent', watched(2), (2, [], [], 0)),
    ('food at 1,000 dots', seen_from(1000, False), 0),
    ('milk at 1,000 dots', seen_from(1000, True), 1.4),
    ('milk at 1,200 dots', seen_from(1200, True), 0),
    ('food at 500 dots', seen_from(500, False), 2.2),
    ('milk at 500 dots', seen_from(500, True), 2.8),
    ('print that is too small', with_small_print(12), (1.9, 'not sure', True)),
    ('print that is big enough', with_small_print(24), (0, 'out', False)),
    ('taken from too far away', scan_with(2), (2, [], [])),
    (
        'too far away, but scan it all the same',
        scan_with(2, anyway=True),
        (2, ['out', 'no date'], [([left, right], 0), ([left, right], 2)]),
    ),
    (
        'close enough',
        scan_with(0),
        (0, ['out', 'no date'], [([left, right], 0), ([left, right], 2)]),
    ),
]


readers = []  # who read the dates the last time the command ran?


def command(*words, closer=0, packs=(), small=False):
    """Run the command itself. Returns what it prints, the files it makes, and whether it ends with
    the advice to move closer. small = only some of the dates are too small to read.
    """
    sys.modules['florence'] = types.SimpleNamespace(Florence=lambda: None)
    readers.clear()
    S.Azure = lambda: 'the cloud'
    real, S.scan = (
        S.scan,
        lambda florence, photo, today, anyway, azure: readers.append(azure) or (
            closer, [dict(p) for p in packs] if anyway or small or not closer else []
        ),
    )
    with tempfile.TemporaryDirectory() as home:
        PHOTO.save(f'{home}/shelf.jpg')
        sys.argv, said = (
            ['scan.py', f'{home}/shelf.jpg', '--out', f'{home}/out', *words], io.StringIO()
        )
        try:
            with contextlib.redirect_stdout(said):
                S.main()
        finally:
            S.scan = real
        made = sorted(p.name for p in Path(home, 'out').iterdir())
        for p in Path(home, 'out').glob('*.json'):
            made.append(len(json.load(open(p))['packs']))
    said = said.getvalue().strip()
    return said.split('.')[0].split(' in ')[0], made, 'stand' in said.split('\n')[-1].lower()


one = {'box': left, 'state': 'out', 'date': dt.date(2021, 8, 16), 'why': 'It has passed', 'at': []}
files = ['shelf_reasons.jpg', 'shelf_scanned.jpg', 'shelf_scanned.json', 1]
cases += [
    ('the command', command(packs=[one]), ('1 packs', files, False)),
    ('the command finds nothing', command(), ('No packs found', [], False)),
    ('Azure reads the dates', (command(), list(readers))[1], ['the cloud']),
    (
        'unless Florence-2 has to do it',
        (command('--reader', 'florence'), list(readers))[1],
        [None],
    ),
    (
        'the command, from too far away',
        command(closer=2),
        ('Move closer', ['shelf_closer.jpg'], True),
    ),
    (
        'the command, from too far away, all the same',
        command('--anyway', closer=2, packs=[one]),
        ('1 packs', files, True),
    ),
    (
        'the command, when some of the dates are too small',
        command(closer=1.9, packs=[one], small=True),
        ('1 packs', files, True),
    ),
]
wrong = [f'{name}: got {got}, wanted {want}' for name, got, want in cases if got != want]
print('WRONG:\n  ' + '\n  '.join(wrong) if wrong else f'{len(cases)} scanning cases, all right')
sys.exit(bool(wrong))
