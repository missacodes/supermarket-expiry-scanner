"""Do the boxes, marks and labels say what they must, without covering a date?
python tests/test_draw.py
"""

import datetime as dt
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scanner'))
import draw as D
from draw import LOOK, draw

DAY = dt.date(2022, 3, 31)
W, H = 1500, 2000
pack = lambda box, state='out', at=(): {
    'box': box, 'state': state, 'date': DAY if state in ('out', 'fine') else None, 'at': list(at)
}
CASES = [  # what is on the shelf, the packs, and whether every pack has room for a label with words
    ('one pack', [pack([500, 900, 1000, 1500])], True),
    ('one flat pack', [pack([400, 1000, 1000, 1080])], True),
    ('a pack at the very top of the photo', [pack([500, 5, 1000, 700])], True),
    (
        'two packs stacked',
        [pack([400, 600, 1000, 1000], 'fine'), pack([400, 1000, 1000, 1400])],
        True,
    ),
    (
        'stacked, the date at the top of the lower one',
        [
            pack([400, 600, 1000, 1000], 'fine'),
            pack([400, 1000, 1000, 1400], at=[[600, 1010, 850, 1060]]),
        ],
        True,
    ),
    (
        'stacked, dates at the top and the bottom',
        [
            pack([400, 600, 1000, 1000], 'fine'),
            pack([400, 1000, 1000, 1400], at=[[600, 1010, 850, 1100], [600, 1300, 850, 1390]]),
        ],
        False,
    ),
    (
        'two packs side by side, touching',
        [pack([300, 800, 750, 1400]), pack([750, 800, 1200, 1400], 'no date')],
        True,
    ),
    (
        'six slim packs in a row',
        [pack([200 + 90 * i, 800, 290 + 90 * i, 1400], 'not sure') for i in range(6)],
        False,
    ),
    (
        'three flat packs in a stack',
        [
            pack(
                [400, 1000 + 90 * i, 1000, 1090 + 90 * i],
                at=[[620, 1020 + 90 * i, 800, 1070 + 90 * i]],
            )
            for i in range(3)
        ],
        False,
    ),
    (
        'three flat packs in a stack, no dates seen',
        [pack([400, 1000 + 90 * i, 1000, 1090 + 90 * i], 'no date') for i in range(3)],
        False,
    ),
    (
        'a full shelf, marks only',
        [
            pack([100 * i, 900 + 300 * j, 100 * i + 96, 1190 + 300 * j])
            for i in range(14)
            for j in range(2)
        ],
        False,
    ),
]
# what each state must look like: the mark, what staff do, and the line under it. The mark is as
# important as the colour, because some people cannot tell red from green
MEANS = {
    'fine': ('tick', 'Leave it', '31 Mar 2022'),
    'out': ('cross', 'Take it off', '31 Mar 2022'),
    'no date': ('question', 'Check it', 'No date seen'),
    'not sure': ('question', 'Check it', 'Date unclear'),
}
MARKS, real_badge = [], D.badge


def noted(d, kind, cx, cy, r, colour, ink):
    """Remember which mark was drawn where, and draw it."""
    MARKS.append((kind, cx / D.SMOOTH, cy / D.SMOOTH, r / D.SMOOTH, colour))
    real_badge(d, kind, cx, cy, r, colour, ink)


D.badge = noted
wrong = 0
for name, packs, roomy in CASES:
    blank = Image.new('RGB', (W, H), (250, 250, 250))
    MARKS.clear()
    a = np.asarray(draw(blank, packs)).astype(int)
    said = []
    if len(MARKS) != len(packs):
        said.append(f'{len(MARKS)} marks for {len(packs)} packs')
    for p, (kind, cx, cy, r, colour) in zip(packs, MARKS):
        x0, y0, x1, y1 = p['box']
        if (kind, colour) != (MEANS[p['state']][0], LOOK[p['state']][0]):
            said.append(f"a {kind} on a pack that is {p['state']}")
        # a label is 2.5 times as high as the round mark in it is wide from its middle
        if not (cy - 1.25 * r >= 0 and cy + 1.25 * r <= H and cx - r >= 0 and cx + r <= W):
            said.append('a label is cut off by the edge of the photo')
        if not (x0 - 60 < cx < x1 and y0 - 90 < cy < y1):
            said.append('a mark is not at its own pack')
    for p in packs:
        colour = np.array(LOOK[p['state']][0])
        here = lambda b: (abs(a[max(0, b[1]):b[3], max(0, b[0]):b[2]] - colour).sum(-1) < 40)
        x0, y0, x1, y1 = p['box']
        inner = here([x0 + 12, y0 + 12, x1 - 12, y1 - 12]).sum()
        above = here([x0, y0 - 110, x1, y0 - 12]).sum()
        if any(abs(a[t:b, l:r] - 250).max() > 0 for l, t, r, b in p['at']):
            said.append('a date is covered')
        if inner + above < 60:
            said.append('a pack has no mark')
        if inner > .5 * (x1 - x0) * (y1 - y0):
            said.append('a label hides its own pack')
        if roomy and max(inner, above) < 4000:
            said.append('a pack has no words')
        if len(packs) > 12 and max(inner, above) > 4000:
            said.append('words on a full shelf')
    if said:
        wrong += 1
        print(f'WRONG  {name}: {", ".join(sorted(set(said)))}')


def check(name, got, want):
    global wrong
    if got != want:
        wrong += 1
        print(f'WRONG  {name}: {got}, but it should be {want}')


def light(colour):
    """How bright a colour looks, from 0 to 1 (the usual formula, from the WCAG rules)."""
    parts = [v / 255 / 12.92 if v < 11 else ((v / 255 + .055) / 1.055) ** 2.4 for v in colour]
    return .2126 * parts[0] + .7152 * parts[1] + .0722 * parts[2]


# ---- each state has its own colour, mark and words, and the words can be read on the colour
for state, (mark, todo, second) in MEANS.items():
    (red, green, blue), ink, kind, _ = LOOK[state]
    check(f'{state}: its mark', kind, mark)
    check(f'{state}: its words', D.words(pack([0, 0, 9, 9], state)), (todo, second))
    seen = (
        'green'
        if green > 1.5 * max(red, blue)
        else 'red'
        if red > 4 * max(green, blue)
        else 'orange'
        if red > 1.4 * green > 4 * blue
        else 'something else'
    )
    check(f'{state}: its colour', seen, {'fine': 'green', 'out': 'red'}.get(state, 'orange'))
    a, b = sorted((light(LOOK[state][0]), light(ink)))
    check(f'{state}: words that can be read', (b + .05) / (a + .05) >= 4.5, True)

# ---- the three marks themselves: where a tick, a cross and a question mark have ink
INK = {
    'tick': '-.12,.36 .3,-.3 -.3,.3',
    'cross': '0,0 -.3,-.3 .3,-.3 -.3,.3 .3,.3',
    'question': '0,0 0,-.5 -.3,-.3 .3,-.3 0,.46',
}
NONE = {
    'tick': '0,0 -.3,-.3 .3,.3 0,-.5 .45,0',
    'cross': '0,-.4 0,.4 -.4,0 .4,0',
    'question': '-.3,.3 .3,.3 -.45,0 .45,0 -.12,.3',
}
for kind in INK:
    im = Image.new('RGB', (420, 420), 'white')
    real_badge(ImageDraw.Draw(im), kind, 210, 210, 200, (0, 0, 0), (255, 255, 255))
    for places, want in ((INK, 255), (NONE, 0)):
        for place in places[kind].split():
            x, y = map(float, place.split(','))
            got = im.getpixel((round(210 + 200 * x), round(210 + 200 * y)))[0]
            check(f'the {kind} at {place}', got, want)

# ---- two boxes touch only if they share some room both ways
for name, other, want in (
    ('itself', [10, 10, 20, 20], True),
    ('to the right', [20, 10, 30, 20], False),
    ('to the left', [0, 10, 10, 20], False),
    ('above', [10, 0, 20, 10], False),
    ('below', [10, 20, 20, 30], False),
    ('a corner', [19, 19, 30, 30], True),
):
    check(f'touching: {name}', D.touch([10, 10, 20, 20], other), want)

# ---- a pack that comes without a place for its date
check(
    'no place for the date',
    draw(
        Image.new('RGB', (W, H), 'white'),
        [{'box': [500, 900, 1000, 1500], 'state': 'no date', 'date': None}],
    ).size,
    (W, H),
)

# ---- a date that fills the whole pack: there is no free place, but the pack still gets its mark
MARKS.clear()
full = [pack([400 + 30 * i, 900, 430 + 30 * i, 960], at=[[380, 880, 700, 980]]) for i in range(5)]
draw(Image.new('RGB', (W, H), 'white'), full)
check('no free place: every pack has a mark', len(MARKS), 5)

# ---- the cards with the reasons
d, f = ImageDraw.Draw(Image.new('RGB', (10, 10))), D.font(27)
why = 'The date on the pack is 31 March 2022, and two looks agree on it. That day has passed.'
lines = D.wrap(d, why, f, 400)
check('no word is lost', ' '.join(lines), why)
check('every line fits', max(d.textlength(s, font=f) for s in lines) <= 400, True)
check(
    'and none is broken off early',
    all(
        d.textlength(f'{s} {after.split()[0]}', font=f) > 400 for s, after in zip(lines, lines[1:])
    ),
    True,
)
check('one word that is too long', D.wrap(d, 'Moschusochsenkäse', f, 40), ['Moschusochsenkäse'])
shelf = Image.new('RGB', (W, H), (90, 90, 200))
shelf.paste((250, 250, 90), (600, 1010, 850, 1060))  # the "date"
for many, size in ((1, (2304, 572)), (3, (2304, 572)), (4, (2304, 1108))):
    states = ['out', 'fine', 'no date', 'not sure'][:many]
    page = D.reasons(
        shelf,
        [
            {**pack([400, 1000, 1000, 1400], s, [[600, 1010, 850, 1060]] if i else []), 'why': why}
            for i, s in enumerate(states)
        ],
    )
    check(f'{many} cards: the size of the page', page.size, size)
    for i, s in enumerate(states):
        x, y = 36 + (i % 3) * 756, 36 + (i // 3) * 536
        check(f'card {i + 1} of {many}: its colour', page.getpixel((x + 360, y + 316)), LOOK[s][0])
        card = np.asarray(page.crop((x, y + 30, x + 720, y + 280))).astype(int)
        date = (abs(card - (250, 250, 90)).max(-1) < 12).sum()
        # with a date, the card zooms in on it
        check(f'card {i + 1} of {many}: zoomed in', date > 9000, bool(i))

print(f'{len(CASES)} pictures, {wrong} wrong' if wrong else f'{len(CASES)} pictures, all right')
sys.exit(bool(wrong))
