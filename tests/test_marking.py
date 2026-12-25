"""Is the marking fair? On real shop photos nobody may count a mistake as something smaller.
Made-up shelves only.
python tests/test_marking.py
"""

import collections
import contextlib
import csv
import datetime as dt
import io
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'marking'))
import mark_real
import mark_shelf
import shop_photos
import timed_test

wrong, n = [], 0


def check(name, got, want):
    global n
    n += 1
    if got != want:
        wrong.append(f'{name}: {got}, but it should be {want}')


# four packs: the first has its own red box; the next two share one green box; the last has none
OLD, SHARED_OLD, SHARED_NEW, ALONE = (
    [0, 0, 100, 200], [200, 0, 300, 200], [310, 0, 410, 200], [600, 0, 700, 200]
)
BOXES = [
    {'box': [2, 2, 99, 198], 'state': 'out', 'date': '2027-01-01', 'why': 'has passed'},
    {'box': [195, 0, 415, 200], 'state': 'fine', 'date': '2027-02-01', 'why': 'has not passed'},
]
SCAN = {'today': '2027-01-03', 'seconds': 1, 'packs': BOXES}


def colours(dates, boxes=BOXES):
    """What the marking says about the four packs, when these are the dates a person reads."""
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        (t / 'work/real').mkdir(parents=True)
        (t / 'work/scans').mkdir()
        eye = [
            {'box': b, 'kind': 'milk', 'date': d}
            for b, d in zip((OLD, SHARED_OLD, SHARED_NEW, ALONE), dates)
        ]
        (t / 'work/real/by_eye.json').write_text(json.dumps({'made_up': eye}))
        (t / 'work/scans/made_up_scanned.json').write_text(json.dumps({**SCAN, 'packs': boxes}))
        mark_real.ROOT = t
        m = mark_real.mark('made_up', t / 'work/scans')
    return (
        m['colours'], [(c[0], c[3], c[4]) for c in m['clear']], [(d[0], d[3]) for d in m['doubt']]
    )


all_, clear, doubt = colours(['2027-01-01', '2027-01-02', '2027-02-01', '2027-01-01'])
check(
    'real shelf: old food in the green box of its neighbour is the worst mistake',
    clear,
    [(1, 'red', 'red'), (2, 'red', 'green'), (3, 'green', 'no box'), (4, 'red', 'no box')],
)
check('real shelf: every pack is counted once', sum(all_.values()), 4)
_, _, doubt = colours(['2027-01-01', None, '2027-02-01', None])
check('real shelf: no date in view, but in a green box', doubt, [(2, 'green')])
_, clear, _ = colours(
    ['2027-01-01', '2027-01-02', '2027-02-01', '2027-01-01'],
    [BOXES[0], {**BOXES[1], 'box': [240, 0, 415, 200]}],
)
check('real shelf: only just touched by a green box', clear[1], (2, 'red', 'no box'))


def shop(rows):
    """The table for the same four packs, from answers.csv."""
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        (t / 'work/scans').mkdir(parents=True)
        (t / 'by_eye.json').write_text(json.dumps({'shop_1': [OLD, SHARED_OLD, SHARED_NEW, ALONE]}))
        (t / 'work/scans/shop_1_scanned.json').write_text(json.dumps(SCAN))
        with open(t / 'answers.csv', 'w', newline='') as f:
            csv.writer(f).writerows([
                ['photo', 'pack', 'kind', 'date'],
                *(['shop_1', i, *r] for i, r in enumerate(rows, 1)),
            ])
        shop_photos.ROOT, shop_photos.W, shop_photos.ANSWERS = t, t, t / 'answers.csv'
        try:
            return dict(shop_photos.table()[0])
        except SystemExit as e:
            return str(e)


check(
    'shop photo: the same shelf',
    shop([
        ('use by', '01/01/2027'), ('use by', '2/1/27'), ('best before', '1 Feb 2027'), ('none', '')
    ]),
    {
        ('out of date', 'red'): 1,
        ('out of date', 'green'): 1,
        ('fine', 'no box'): 1,
        ('no date in view', 'no box'): 1,
    },
)
check(
    'shop photo: a date nobody can read, in a green box',
    shop(
        [('use by', '01/01/2027'), ('none', ''), ('use by', '01/02/2027'), ('none', '')]
    ).get(('no date in view', 'green')),
    1,
)
for name, row in (
    ('left empty', ('', '')),
    ('a kind without a date', ('use by', '')),
    ('none, but with a date', ('none', '01/02/2027')),
    ('a kind that does not exist', ('milk', '')),
):
    said = shop([('use by', '01/01/2027'), row, ('none', ''), ('none', '')])
    check(f'answers.csv: {name}', isinstance(said, str) and 'shop_1 pack 2' in said, True)

TODAY = dt.date(2027, 1, 3)
for text, want in (
    ('28/12/2026', '2026-12-28'), ('28/12/26', '2026-12-28'), ('2026-12-28', '2026-12-28'),
    ('28 DEC', '2026-12-28'), ('28DEC', '2026-12-28'), ('28/12', '2026-12-28'),
    ('05 January', '2027-01-05'), ('5.1', '2027-01-05'), ('29 FEB 2028', '2028-02-29'),
):
    check(f'a person writes {text}', str(shop_photos.day(text, TODAY)), want)

# a video of three seconds, ten pictures a second. The phone moves, so all but one picture in every
# second is blurred, and the sharp one is never at the same place
SHARP = {0: 3, 1: 8, 2: 0}
with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    size = (320, 480)
    film = cv2.VideoWriter(str(t / 'shop.mp4'), cv2.VideoWriter_fourcc(*'mp4v'), 10, size)
    for i in range(30):
        # a grey wall with one line of "print", and a square that tells which picture it is
        page = np.full((size[1], size[0], 3), 200, np.uint8)
        cv2.putText(page, '12 MAY', (40, 200), cv2.FONT_HERSHEY_SIMPLEX, 2, (20, 20, 20), 5)
        if i % 10 != SHARP[i // 10]:
            page = cv2.GaussianBlur(page, (0, 0), 6)
        page[400:, :160] = 8 * i
        film.write(page)
    film.release()
    shop_photos.W = t / 'shop'
    shop_photos.stills(t / 'shop.mp4')
    kept = sorted((t / 'shop/stills').iterdir())
    check(
        'video: one picture for every second',
        [f.name for f in kept],
        [f'second_{s:03}.jpg' for s in SHARP],
    )
    for f, (second, place) in zip(kept, SHARP.items()):
        square = np.asarray(Image.open(f).convert('L'))[420:460, 40:120].mean()
        check(
            f'video: the sharpest picture of second {second}',
            round(square / 8),
            10 * second + place,
        )
        check(f'video: no details left in {f.name}', len(Image.open(f).getexif()), 0)
    (t / 'no_video.mp4').write_text('this is not a video')
    try:
        shop_photos.stills(t / 'no_video.mp4')
        said = 'nothing'
    except SystemExit as e:
        said = str(e)
    check('video: a file that is not a video', 'cannot open' in said, True)

# an iPhone photo: saved as HEIC, taken upright, with the place and the phone's name in it
if shutil.which('sips'):
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        (t / 'in').mkdir()
        page = Image.new('RGB', (400, 300), 'white')
        page.paste((200, 30, 30), (0, 0, 100, 300))
        details = Image.Exif()
        details[0x0112] = 6  # it was saved lying on its side: the red part belongs at the top
        details[0x0110] = 'iPhone'
        details.get_ifd(0x8769)[0x9003] = '2026:12:28 10:15:00'
        details.get_ifd(0x8825).update({1: 'N', 2: (51.0, 30.0, 0.0), 3: 'W', 4: (0.0, 7.0, 0.0)})
        page.save(t / 'photo.jpg', exif=details, quality=95)
        subprocess.run(
            [
                'sips', *'-s format heic'.split(), str(t / 'photo.jpg'), '--out',
                str(t / 'in/IMG_0001.HEIC')
            ],
            check=True,
            capture_output=True,
        )
        place = dict(Image.open(t / 'photo.jpg').getexif().get_ifd(0x8825))
        check('iPhone photo: this test begins with a place in it', len(place), 4)
        shop_photos.W = t / 'shop'
        shop_photos.prepare(t / 'in')
        clean = Image.open(t / 'shop/shop_1.jpg')
        check('iPhone photo: the right way up', clean.size, (300, 400))
        check('iPhone photo: red at the top', clean.getpixel((150, 40))[1] < 90, True)
        check('iPhone photo: white below', clean.getpixel((150, 300))[1] > 230, True)
        check('iPhone photo: no place, no name', len(clean.getexif()), 0)
        check(
            'iPhone photo: the day it was taken is kept apart',
            json.load(open(t / 'shop/days.json')),
            {'shop_1': '2026-12-28'},
        )

# the real timed test: ten new shelves, after two practice shelves that were scanned before
with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    timed_test.ROOT, timed_test.OUT, timed_test.SHELVES = t, t / 'timed', t / 'shelves'
    for folder in ('shelves', 'work/scans/v8', 'work/scans/final'):
        (t / folder).mkdir(parents=True)
    for shelf, folder, why in (
        ('p4_01', 'v8', 'a practice shelf'),
        ('p4_02', 'v8', 'a practice shelf'),
        ('final_01', 'final', 'the final test'),
    ):
        Image.new('RGB', (800, 300), 'white').save(t / f'shelves/{shelf}.jpg')
        (t / f'shelves/{shelf}.answers.json').write_text(json.dumps([{'box': OLD}]))
        (
            t / f'work/scans/{folder}/{shelf}_scanned.json'
        ).write_text(json.dumps({'packs': [{**BOXES[0], 'why': why}]}))
    try:
        plan = timed_test.prepare(
            [('p4_01', False), ('p4_02', True), ('final_01', True)], t / 'work/scans/final', TODAY
        )
        got = [r['packs'][0].get('why') for r in plan]
    except FileNotFoundError as e:
        got = f'stopped: no {Path(e.filename).name}'
    check(
        'timed test: practice first, then the real ones',
        got,
        [None, 'a practice shelf', 'the final test'],
    )



def made_up(*scanned):
    """The table for made-up shelves of the same four packs. The first two are out of date, the
    third is fine and the date of the last one is covered. Gives the table and the words printed.
    """
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        (t / 'work/shelves').mkdir(parents=True)
        for i, scan in enumerate(scanned):
            (t / f'work/shelves/s{i}.answers.json').write_text(json.dumps([
                {'pack': f'test_{j:05}', 'expiry': day, 'dates_covered': hidden, 'box': box}
                for j, (day, hidden, box) in enumerate((
                    ('2027-01-01', False, OLD), ('2027-01-02', False, SHARED_OLD),
                    ('2027-01-03', False, SHARED_NEW), ('2027-01-01', True, ALONE)
                ))
            ]))
            (t / f's{i}_scanned.json').write_text(json.dumps({**SCAN, **scan}))
        mark_shelf.ROOT = t
        with contextlib.redirect_stdout(io.StringIO()) as said:
            table = mark_shelf.mark([f's{i}' for i in range(len(scanned))], t)
    return {k: v for k, v in table.items() if v}, said.getvalue()


def box(where, state):
    return {'box': where, 'state': state, 'why': 'made up'}


RIGHT = [box(OLD, 'out'), box(SHARED_OLD, 'out'), box(SHARED_NEW, 'fine'), box(ALONE, 'no date')]
ALL_RIGHT = {
    ('out of date', 'red'): 2,
    ('fine', 'green'): 1,  # it runs out today, so it is still fine
    ('date covered', 'orange'): 1,
}
table, said = made_up({'packs': RIGHT})
check('practice shelf: every pack right', table, ALL_RIGHT)
check('practice shelf: passed', ('Right colour: 4 of 4' in said, 'not passed' in said), (True, False))
table, said = made_up({'packs': [box(OLD, 'fine'), *RIGHT[1:]]})
check('practice shelf: an old pack shown green', table.get(('out of date', 'green')), 1)
check('practice shelf: the worst mistake is named first', 'shown green: 1 of 2' in said, True)
table, _ = made_up({'packs': [RIGHT[0], BOXES[1], RIGHT[3]]})
check(
    'practice shelf: an old pack in the green box of its neighbour',
    table.get(('out of date', 'green')),
    1,
)
table, _ = made_up({'packs': []})
check('practice shelf: no boxes at all', sum(v for (_, c), v in table.items() if c == 'no box'), 4)
table, said = made_up({'packs': RIGHT}, {'packs': [], 'closer': 1.5})
check('practice shelf: "Move closer" is not in the table', table, ALL_RIGHT)
check(
    'practice shelf: "Move closer" is not right either',
    'Right colour: 4 of 8' in said and 'not passed' in said,
    True,
)

# the score: no out-of-date pack green, and at least 9 in 10 packs the right colour
for name, (red, green, orange, wrong_ones, on_green, unread), want in (
    ('108 of 120', (50, 48, 10, 12, 0, 0), (108, 120, True)),
    ('107 of 120', (49, 48, 10, 13, 0, 0), (107, 120, False)),
    ('119 of 120, but one old pack green', (59, 50, 10, 0, 1, 0), (119, 120, False)),
    ('all right, but one shelf not read', (40, 50, 10, 0, 0, 12), (100, 112, False)),
    ('nothing scanned', (0, 0, 0, 0, 0, 0), (0, 0, False)),
):
    table = collections.Counter({
        ('out of date', 'red'): red,
        ('fine', 'green'): green,
        ('date covered', 'orange'): orange,
        ('out of date', 'orange'): wrong_ones,
        ('out of date', 'green'): on_green,
    })
    check(f'the score: {name}', mark_shelf.score(table, unread), want)

print('WRONG:\n  ' + '\n  '.join(wrong) if wrong else f'{n} marking cases, all right')
sys.exit(bool(wrong))
