"""When the tool zooms in, does it still know where on the pack it is looking, and when a line of
print is cut off?
python tests/test_strips.py
"""

import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scanner'))
from read_pack import _ink, _small, _strip, pieces


def pack(bar):
    """A white pack with one black bar on it, where a line of print would be."""
    p = Image.new('RGB', (800, 1200), 'white')
    ImageDraw.Draw(p).rectangle([bar[0], bar[1], bar[2] - 1, bar[3] - 1], fill='black')
    return p


def bar_in(page):
    """Where the bar is in the strip, as shares of it, the way Florence-2 would say it."""
    # the corner shows the plain background, which can be dark too
    level = np.asarray(page.convert('L')).astype(float)
    dark = level < min(128, level[0, 0] / 2)
    ys, xs = np.where(dark.any(1))[0], np.where(dark.any(0))[0]
    return (
        xs[0] / page.width,
        ys[0] / page.height,
        (xs[-1] + 1) / page.width,
        (ys[-1] + 1) / page.height,
    )


flat, tall = [300, 500, 540, 540], [300, 300, 340, 540]
wrong, n = [], 0
ways = {
    'zoomed in': lambda b, t: _strip(pack(b), b, .6, t),
    'small and soft': lambda b, t: _small(pack(b), b, 44, 1.5, turn=t),
    'small, without colours': lambda b, t: _small(pack(b), b, 44, 1.5, 'grey', turn=t),
    'small, wide, only the ink': lambda b, t: _small(pack(b), b, 60, 2, 'ink', turn=t),
}
for name, look in ways.items():
    for bar, turns in ((flat, [0]), (tall, [90, 270])):
        for turn in turns:
            page, t, back = look(bar, turn)
            place, cut = back(bar_in(page))
            n += 1
            if t != turn or cut or max(abs(a - b) for a, b in zip(place, bar)) > 4:
                wrong.append(f'{name}, turned {turn}: {place} should be {bar}, cut {cut}')

cut_cases = [
    # name, the line, where the tool looks, how it is turned, where is it cut off?
    ('half the line is below the look', [300, 500, 540, 540], [300, 460, 540, 516], 0, 'bottom'),
    ('half the line is above the look', [300, 500, 540, 540], [300, 524, 540, 580], 0, 'top'),
    ('the end of the line is outside', [300, 500, 540, 540], [200, 500, 400, 540], 0, 'end'),
    ('the start of the line is outside', [300, 500, 540, 540], [400, 500, 640, 540], 0, 'start'),
    ('both ends are outside', [300, 500, 540, 540], [360, 500, 480, 540], 0, 'start end'),
    ('the whole line is inside', [300, 500, 540, 540], [290, 490, 550, 550], 0, ''),
    (
        'close to the bottom of the pack, but whole',
        [300, 1100, 540, 1140],
        [300, 1100, 540, 1140],
        0,
        '',
    ),
    (
        'right along the bottom of the pack',
        [300, 1142, 540, 1182],
        [300, 1142, 540, 1182],
        0,
        'bottom?',
    ),
    ('right along the top of the pack', [300, 18, 540, 58], [300, 18, 540, 58], 0, 'top?'),
    (
        'cut off by the bottom of the box itself',
        [300, 1160, 540, 1200],
        [300, 1160, 540, 1200],
        0,
        'bottom!',
    ),  # "!" = no other look can show the rest
    ('cut off by the right side of the box', [560, 500, 800, 540], [560, 500, 800, 540], 0, 'end!'),
    ('cut off by the left side of the box', [0, 500, 240, 540], [0, 500, 240, 540], 0, 'start!'),
    # "?" = there is a sliver of room round the pack, so a part may be out of sight
    ('ends right where the pack ends', [545, 500, 785, 540], [545, 500, 785, 540], 0, 'end?'),
    ('starts right where the pack starts', [15, 500, 255, 540], [15, 500, 255, 540], 0, 'start?'),
    ('ends well before the pack does', [480, 500, 720, 540], [480, 500, 720, 540], 0, ''),
    (
        'writing that goes up, and ends where the pack ends',
        [300, 15, 340, 255],
        [300, 15, 340, 255],
        270,
        'end?',
    ),
    (
        'writing that goes up, cut off by the top of the box',
        [300, 0, 340, 240],
        [300, 0, 340, 240],
        270,
        'end!',
    ),
    (
        'writing that goes down: it starts at the top',
        [300, 300, 340, 540],
        [300, 400, 340, 640],
        90,
        'start',
    ),
    (
        'writing that goes down: it ends at the bottom',
        [300, 300, 340, 540],
        [300, 200, 340, 400],
        90,
        'end',
    ),
    (
        'writing that goes up: it starts at the bottom',
        [300, 300, 340, 540],
        [300, 200, 340, 400],
        270,
        'start',
    ),
    (
        'writing that goes up: it ends at the top',
        [300, 300, 340, 540],
        [300, 400, 340, 640],
        270,
        'end',
    ),
    (
        'writing that goes up: its top is on the left',
        [300, 300, 340, 540],
        [324, 300, 380, 540],
        270,
        'top',
    ),
    (
        'writing that goes down: its top is on the right',
        [300, 300, 340, 540],
        [260, 300, 316, 540],
        90,
        'top',
    ),
]
for name, bar, where, turn, want in cut_cases:
    for page, _, back in (
        _strip(pack(bar), where, .1, turn),
        _small(pack(bar), where, 44, 1.5, False, room=.1, turn=turn),
    ):
        n += 1
        got = back(bar_in(page))[1]
        if got != want:
            wrong.append(f'{name}: cut off should be {want!r}, not {got!r}')
line, up = [300, 500, 540, 540], [300, 300, 340, 540]
beside_cases = [
    # name, the line, the box of another pack, how it is turned, what may be out of sight?
    ('ends right where the next pack begins', line, [560, 400, 1100, 1200], 0, 'end?'),
    ('starts right where the pack on the left ends', line, [-300, 400, 285, 1200], 0, 'start?'),
    (
        'ends a little past the start of that box, because a bottle does not fill its box',
        line,
        [480, 400, 1000, 1200],
        0,
        'end?',
    ),
    ('ends well before the next pack', line, [640, 400, 1100, 1200], 0, ''),
    ('the next pack stands lower', line, [560, 700, 1100, 1200], 0, ''),
    ('a pack in front may hide the lower half', line, [200, 536, 700, 1200], 0, 'bottom?'),
    ('a pack that hangs above may hide the upper half', line, [200, -300, 420, 505], 0, 'top?'),
    (
        'most of the line is on the next pack, so it belongs to that one',
        line,
        [320, 400, 1000, 1200],
        0,
        '',
    ),
    ('the other pack is far away', line, [1400, 400, 2000, 1200], 0, ''),
    (
        'writing that goes up, and ends where the pack above begins',
        up,
        [100, -500, 700, 285],
        270,
        'end?',
    ),
    (
        'writing that goes down, and starts where the pack above ends',
        up,
        [100, -500, 700, 285],
        90,
        'start?',
    ),
    (
        'writing that goes up, half hidden by the pack on the right',
        up,
        [338, 200, 900, 900],
        270,
        'bottom?',
    ),
]
for name, bar, other, turn, want in beside_cases:
    p = pack(bar)
    p.info['beside'] = [[-900, 0, -500, 1200], other]
    for page, _, back in (_strip(p, bar, .6, turn), _small(p, bar, 44, 1.5, False, turn=turn)):
        n += 1
        got = back(bar_in(page))[1]
        if got != want:
            wrong.append(f'{name}: out of sight should be {want!r}, not {got!r}')
# which way is up? An arrow that points down the pack must point right after a turn of 90
turned = Image.new('RGB', (800, 1200), 'white')
ImageDraw.Draw(turned).polygon([(310, 300), (330, 300), (320, 340)], fill='black')
for turn, side in ((90, 1), (270, 0)):
    n += 1
    page = np.asarray(_strip(turned, [300, 280, 340, 360], .1, turn)[0].convert('L')) < 128
    xs = np.where(page.any(0))[0]
    tall = page.sum(0)
    if (tall[xs[2]] > tall[xs[-3]]) != bool(side):
        wrong.append(
            f'turned {turn}: the picture is turned the other way than the start and the end say'
        )

for w, h in ((1201, 1328), (400, 1500), (1500, 400), (900, 900), (980, 1019), (330, 996)):
    # a date a fifth of a piece wide, anywhere on the pack, must fit whole inside one of the pieces
    for closer in (False, True):
        n += 1
        P = pieces(w, h, closer)
        # looking closer only helps on a big pack
        if bool(P) != (not closer or min(w, h) > 700):
            wrong.append(f'a {w} x {h} pack, closer {closer}: {len(P)} pieces')
        if not P:
            continue
        s = P[-1][2] - P[-1][0]
        date = .19 * s
        spots = [
            (x, y)
            for x in np.linspace(0, w - date - 1, 40)
            for y in np.linspace(0, h - date - 1, 40)
        ]
        if any(p[0] < 0 or p[1] < 0 or p[2] > w or p[3] > h for p in P):
            wrong.append(f'a piece of a {w} x {h} pack hangs over its edge')
        if not all(
            any(
                p[0] <= x and p[1] <= y and x + date <= p[2] and y + date <= p[3]
                for p in P[0 if closer else 1:]
            )
            for x, y in spots
        ):
            wrong.append(f'the pieces of a {w} x {h} pack, closer {closer}, cut a date in half')


def label(paper, picture, print_):
    """A label with a coloured shape behind a line of print."""
    p = Image.new('RGB', (600, 120), paper)
    d = ImageDraw.Draw(p)
    d.ellipse([200, -40, 420, 160], fill=picture)
    for x in range(40, 560, 40):
        d.rectangle([x, 40, x + 12, 80], fill=print_)
    return p


labels = [
    ('dark print over a green leaf', (225, 225, 220), (150, 200, 60), (25, 25, 30)),
    ('dark print over an orange logo', (230, 215, 205), (240, 160, 90), (30, 25, 25)),
    ('white print on blue', (90, 105, 180), (110, 125, 200), (235, 240, 255)),
    ('dark print on brown, with a bright edge', (90, 50, 40), (230, 230, 225), (20, 15, 15)),
]
for name, paper, picture, print_ in labels:
    n += 1
    a = np.asarray(_ink(label(paper, picture, print_), 40).convert('L'))
    inked, behind, plain = a[50:70, 42:50].max(), a[90:115, 290:330].min(), a[90:115, 20:60].min()
    if inked > 130 or behind < 240 or plain < 240:
        wrong.append(
            f'{name}: the print should be dark and all the rest white, but they are {inked}, '
            f'{behind} and {plain}'
        )
n += 1
if _ink(Image.new('RGB', (600, 120), (200, 200, 200)), 40) is not None:
    wrong.append('a plain label with no print has no ink to show')
print('WRONG:\n  ' + '\n  '.join(wrong) if wrong else f'{n} zooming cases, all right')
sys.exit(bool(wrong))
