"""Zoom in on each pack, piece by piece, to find and read its date.

1. Look at the whole pack, then at closer pieces. Ask where the dates are, and where there are
   numbers.
2. Glance at each of those spots. If nothing there looks like a date, move on.
3. Where something does, look a few more times, zoomed in differently.
4. If a pack is still not settled, ask for all the writing on it, even the small print, and do 2 and
   3 for the new places.
5. If that does not settle it either, do the opposite of zooming in: show each spot small and soft.
   Dates printed in dots are easier to read that way.
6. If there is still nothing like a date, search the pack once more from closer by.
7. The last try is for dates printed over a picture: keep only the print, and wipe out what is
   behind it.
8. If there is a date but the support for it is weak, read that line again before believing it.
Whether to trust what was read is decided in decide.py.
"""

import math
import re
import cv2
import numpy as np
from PIL import Image, ImageChops, ImageFilter

from dates import MON
from decide import decide, out_of_sight, same_place

QUESTIONS = [
    ('<OPEN_VOCABULARY_DETECTION>', 'date'),
    ('<CAPTION_TO_PHRASE_GROUNDING>', 'expiry date stamped on the package'),
]
STRIP = (768, 192)  # the shape Florence-2 reads best and quickest
TOGETHER = 12  # packs read at once; more would use too much memory
MOST_LINES = 3  # lines of numbers to read closely at one spot
# not barcodes, times or calories
LIKE_A_DATE = re.compile(
    r'20[12][0-9]|(?<![0-9])[0-9]{1,2}\s?[./,\-]\s?[0-9]{1,2}(?![0-9%])|[0-9]\s?'
    + MON
    + '|'
    + MON
    + r'\s?[0-9]|BEST BEFORE|USE BY|EXPIR|DISPLAY UNTIL|\bEXP\b|\bBBE?\b',
    re.I,
)


def width(b):
    return b[2] - b[0]


def height(b):
    return b[3] - b[1]


def area(b):
    return width(b) * height(b)


def digits(text):
    return len(re.findall('[0-9]', text))


def pieces(w, h, closer=False):
    """The whole pack, then square pieces that overlap, so writing is never squashed out of shape.
    closer = smaller pieces, without the whole pack. None at all if the pack is so small that they
    would show nothing new.
    """
    s = min(w, h) * (1 if max(w, h) > 1.7 * min(w, h) else .75)
    if closer:
        s, first = max(.5 * min(w, h), 400), s
    if closer and s > .8 * first:
        return []

    def along(n):
        k = max(1, math.ceil((n - .2 * s) / (.8 * s) - .05))
        return [int(i * (n - s) / (k - 1)) if k > 1 else int((n - s) / 2) for i in range(k)]

    return (
        ([] if closer else [(0, 0, w, h)])
        + [(x, y, int(x + s), int(y + s)) for y in along(h) for x in along(w)]
    )


# ---------- 1. where might the dates be? ----------


def _same_spot(a, b):
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return min(w, h) > 0 and w * h > .45 * min(area(a), area(b))


def _group(boxes):
    """Put boxes round the same place together."""
    groups = []
    for b in sorted(boxes, key=area):
        for g in groups:
            if any(_same_spot(b, c) for c in g):
                g.append(b)
                break
        else:
            groups.append([b])
    return groups


def _writing(florence, seen, places, packs, longest, few=4):
    """For each pack: boxes round the lines of writing with numbers in them. longest = how much
    Florence-2 may list before it has to stop. few = fewer numbers than this are only kept if they
    look like a date.
    """
    boxes = [[] for _ in packs]
    for (i, p), r in zip(
        places,
        florence.ask(
            seen,
            '<OCR_WITH_REGION>',
            sizes=[(width(p), height(p)) for _, p in places],
            longest=longest,
        ),
    ):
        for q, text in zip(r['quad_boxes'], r['labels']):
            if digits(text) >= few or LIKE_A_DATE.search(text):
                boxes[i].append([
                    min(q[::2]) + p[0], min(q[1::2]) + p[1], max(q[::2]) + p[0], max(q[1::2]) + p[1]
                ])
    return boxes


def _could_be(b, pack):
    """Could a date fit in this box? Not a speck, and not most of the pack. A long, thin box is a
    line of writing, so on a small pack it may be bigger.
    """
    line = max(width(b), height(b)) > 4 * min(width(b), height(b))
    return (
        area(b) < (.3 if line else .12) * pack.width * pack.height
        and max(width(b), height(b)) > 20
        and min(width(b), height(b)) > 5
    )


def find_spots(florence, packs, closer=False):
    """For each pack: boxes round every place that may hold a date, in groups, one group for each
    place. Also what was looked at, to ask more about later.
    """
    places = [(i, p) for i, pack in enumerate(packs) for p in pieces(*pack.size, closer)]
    seen = florence.look([packs[i].crop(p) for i, p in places])
    sizes = [(width(p), height(p)) for _, p in places]
    boxes = [[] for _ in packs]
    for task, words in QUESTIONS:
        for (i, p), r in zip(places, florence.ask(seen, task, words, sizes=sizes, longest=48)):
            boxes[i] += [[b[0] + p[0], b[1] + p[1], b[2] + p[0], b[3] + p[1]] for b in r['bboxes']]
    # from closer by, only the short questions: when tested, they found the missed date, and listing
    # the writing did not
    if not closer:
        for mine, more in zip(boxes, _writing(florence, seen, places, packs, 160)):
            mine += more
    return (
        [_group([b for b in mine if _could_be(b, pack)]) for mine, pack in zip(boxes, packs)],
        (seen, places),
    )


def small_print(florence, packs, wanted, looked, spots):
    """All the writing on the packs in wanted. Returns groups of boxes for the places that were not
    looked at yet.
    """
    seen, places = looked
    keep = [k for k, (i, _) in enumerate(places) if i in wanted]
    boxes = (
        _writing(florence, seen[keep], [places[k] for k in keep], packs, 600, few=6)
        if keep
        else [[] for _ in packs]
    )
    return [
        _group([
            b
            for b in mine
            if _could_be(b, pack)
            and not any(
                _framed(b, c) for s in old for c in (_middle(s['group']), max(s['group'], key=area))
            )
        ])
        for mine, pack, old in zip(boxes, packs, spots)
    ]


def _not_seen(groups, old):
    """Only the places that were not looked at yet."""
    return [
        g
        for g in groups
        if not any(
            _framed(_middle(g), c)
            for s in old
            for c in (_middle(s['group']), max(s['group'], key=area))
        )
    ]


def _framed(b, c):
    """Did a look at c already show the line b, and not much else?"""
    w, h = min(b[2], c[2]) - max(b[0], c[0]), min(b[3], c[3]) - max(b[1], c[1])
    return (
        w > .9 * width(b)
        and h > .8 * height(b)
        and min(width(c), height(c)) < 2.5 * min(width(b), height(b))
    )


# ---------- 2 and 3. zoom in ----------


def _cut_out(pack, box, room, turn=0, at_least=0):
    """Cut out one spot with some room round it, and turn it the right way up.
    Also returns a way to turn a place in this piece back into a place on the pack. That tells, too,
    where the edge of the piece cut off the writing there: at the start of the line, the end, the
    top or the bottom.
    With a "!" if the pack's own box ends there too. There is a little room round every pack, so
    writing that touches the edge was cut off by the box, or belongs to the pack beside it.
    With a "?" if the line is whole, but stops right where the pack does, or where the box of the
    pack beside it begins. A part of it may be out of sight.
    """
    x0, y0, x1, y1 = box
    h = min(y1 - y0, x1 - x0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    w2 = max((x1 - x0) / 2 + room * h, at_least * h / 2)
    h2 = (y1 - y0) / 2 + (room if turn else min(room, .6)) * h
    left, top = max(0, int(cx - w2)), max(0, int(cy - h2))
    c = pack.crop(
        (left, top, min(pack.width, int(cx + w2)), min(pack.height, int(cy + h2)))
    ).convert('RGB')
    # rest = how far the pack goes on past this piece
    cw, ch = c.size
    rest = (left, top, pack.width - left - cw, pack.height - top - ch)

    def back(u0, v0, u1, v1, grain):  # grain = the smallest step Florence-2 can measure here
        tall = v1 - v0
        if turn == 90:
            u0, v0, u1, v1 = cw - v1, u0, cw - v0, u1
        if turn == 270:
            u0, v0, u1, v1 = v0, ch - u1, v1, ch - u0
        # the left, top, right and bottom of the pack, for someone reading this line
        sides = {
            0: ('start', 'top', 'end', 'bottom'),
            90: ('bottom', 'start', 'top', 'end'),
            270: ('top', 'end', 'bottom', 'start'),
        }[turn]
        place = [
            round(v)
            for v in (
                min(max(u0, 0), cw) + left,
                min(max(v0, 0), ch) + top,
                min(max(u1, 0), cw) + left,
                min(max(v1, 0), ch) + top,
            )
        ]
        touches = [gap < max(.1 * tall, grain) for gap in (u0, v0, cw - u1, ch - v1)]
        cut = [
            side if more else side + '!'
            for side, at_edge, more in zip(sides, touches, rest)
            if at_edge
        ]
        cut += [
            sides[k] + '?'
            for k in out_of_sight(place, pack.size, pack.info.get('beside', ()), turn != 0)
            if not touches[k]
        ]
        return place, 'top bottom' if tall < 1 else ' '.join(cut)

    return c.rotate(turn, expand=True) if turn else c, back


def _strip(pack, box, room, turn=0, at_least=0):
    """One spot, zoomed in, on a plain background, in the shape Florence-2 reads best. Returns the
    picture, how it was turned, and the way back to the pack.
    """
    c, back = _cut_out(pack, box, room, turn, at_least)
    W = max(c.width, int(c.height * STRIP[0] / STRIP[1]))
    H = max(c.height, int(W * STRIP[1] / STRIP[0]))
    page = Image.new('RGB', (W, H), c.resize((1, 1)).getpixel((0, 0)))
    dx, dy = (W - c.width) // 2, (H - c.height) // 2
    page.paste(c, (dx, dy))
    return (
        page,
        turn,
        lambda b: back(b[0] * W - dx, b[1] * H - dy, b[2] * W - dx, b[3] * H - dy, .01 * H),
    )


def _ink(c, tall):
    """Keep only the print, black on white. Each dot is judged against the paper right around it, so
    a leaf, a shadow or a shiny edge behind the date fades away.
    It works for dark print on light paper, and for light print on dark paper. tall = how tall the
    writing is: a stroke is much thinner than that, a picture is not.
    """
    r, g, b = c.split()
    k = max(3, int(.35 * tall)) | 1
    around = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    most, best = 0, None
    # the lightest of the three colours hides coloured pictures best
    for way, a in (
        (cv2.MORPH_BLACKHAT, ImageChops.lighter(ImageChops.lighter(r, g), b)),
        (cv2.MORPH_TOPHAT, ImageChops.darker(ImageChops.darker(r, g), b)),
    ):
        stroke = cv2.morphologyEx(
            cv2.GaussianBlur(np.asarray(a), (0, 0), max(.5, .02 * tall)), way, around
        ).astype(np.float32)
        strong = np.percentile(stroke, 98.5)
        if strong > most + 12:
            most, best = strong, stroke
    # None: too faint to tell the print from the paper
    return (
        Image.fromarray(
            np.clip(255 - best / (.6 * most) * 255, 0, 255).astype(np.uint8)
        ).convert('RGB')
        if most > 18
        else None
    )


def _small(pack, box, tall, wide, how='', room=.5, turn=0, lines=1, at_least=0):
    """The same spot, shown small: each line only this many dots tall. Many dates are printed in
    separate dots. Zoomed right in, Florence-2 sees dots;
    shown smaller, softer and wider, they join up into numbers. how = 'grey' to take out the
    colours, or 'ink' to take out everything but the print.
    """
    c, back = _cut_out(pack, box, room, turn, at_least)
    only = None
    # the lightest of the three colours hides coloured pictures best
    if how == 'grey':
        r, g, b = c.split()
        c = Image.merge('RGB', [ImageChops.lighter(ImageChops.lighter(r, g), b)] * 3)
    if how == 'ink':
        only = _ink(c, min(width(box), height(box)) / lines)
        c = only or c
    k = min(
        tall * lines / max(1, min(width(box), height(box))),
        STRIP[0] / c.width / wide,
        STRIP[1] / c.height,
    )
    c = c.resize(
        (max(1, round(c.width * k * wide)), max(1, round(c.height * k))), Image.LANCZOS
    ).filter(ImageFilter.GaussianBlur(.06 * tall))
    page = Image.new('RGB', STRIP, (255, 255, 255) if only else c.resize((1, 1)).getpixel((0, 0)))
    dx, dy = (STRIP[0] - c.width) // 2, (STRIP[1] - c.height) // 2
    page.paste(c, (dx, dy))
    kx = k * wide
    return page, turn, lambda b: back(
        (b[0] * STRIP[0] - dx) / kx,
        (b[1] * STRIP[1] - dy) / k,
        (b[2] * STRIP[0] - dx) / kx,
        (b[3] * STRIP[1] - dy) / k,
        .01 * STRIP[1] / k,
    )


def _middle(group):
    s = sorted(group, key=area)
    return s[len(s) // 2]


def _glances(pack, group):
    """Two quick looks, enough to see whether there are numbers here."""
    b, big = _middle(group), max(group, key=area)
    # taller than wide: sideways writing
    if height(b) > 1.6 * width(b):
        return [_strip(pack, big, .5, 90), _strip(pack, big, .5, 270)]
    # the second is wide, in case the box cut off part of the date
    return [_strip(pack, big, .4), _strip(pack, b, 1.5, at_least=11)]


def _more(pack, group):
    """A few more looks at a spot that seems to hold a date."""
    b, big = _middle(group), max(group, key=area)
    if height(b) > 1.6 * width(b):
        return [_strip(pack, b, r, t) for r in (.8, 1.5) for t in (90, 270)]
    return [_strip(pack, b, .6), _strip(pack, b, 1.5), _strip(pack, big, 1)]


def _lines(found, group):
    """The lines of numbers at one spot. The same line, seen in several looks, counts once."""
    big, lines = max(group, key=area), []

    def share(a, b, k):
        return (
            (min(a[k + 2], b[k + 2]) - max(a[k], b[k]))
            / max(1, min(a[k + 2] - a[k], b[k + 2] - b[k]))
        )

    for text, box, turn in sorted(found, key=lambda f: -digits(f[0])):
        # a line somewhere else
        if share(box, big, 0) < .3 or share(box, big, 1) < .3:
            continue
        for l in lines:  # two dates side by side are two lines, not one
            if (
                l['turn'] == turn
                and share(l['boxes'][0], box, 0) > .4
                and share(l['boxes'][0], box, 1) > .4
            ):
                l['boxes'].append(box)
                break
        else:
            # the reading with the most digits comes first
            lines.append({'turn': turn, 'boxes': [box], 'text': text})
    return lines[:MOST_LINES]


def _second_chance(pack, group):
    """Nothing is settled yet. Show the spot small and soft: the whole of it, wider in case the box
    cut the date short, and perhaps two lines, each alone.
    """
    b = _middle(group)
    w, h = width(b), height(b)
    if h > 1.6 * w:
        return [_small(pack, b, 44, 1.5, turn=t) for t in (90, 270)]
    if w >= 3.5 * h:
        return [_small(pack, b, 44, 1.5), _small(pack, b, 60, 2, 'grey')]
    halves = [(b[0], b[1], b[2], b[1] + .55 * h), (b[0], b[3] - .55 * h, b[2], b[3])]
    return (
        [_small(pack, b, 60, 2, 'grey', lines=2.5), _small(pack, b, 44, 1.5, 'grey', at_least=11)]
        + [_small(pack, half, 44, 1.5, room=.25) for half in halves]
    )


def _small_lines(pack, spot):
    """Numbers were seen here. Show each line of them small and soft, alone, in slightly different
    sizes. Each line is only done once.
    If all that was read is a lone year, or less, look wider: the rest of the date may be printed
    over a picture.
    """
    out = []
    for l in _lines(spot['numbers'], spot['group']):
        b = l['boxes'][0]
        if any(
            _same_spot(b, d) and width(b) < 1.2 * width(d) and height(b) < 1.2 * height(d)
            for d in spot['done']
        ):
            continue
        spot['done'].append(b)
        wider = 0 if digits(l['text']) > 4 or re.search(MON, l['text'], re.I) else 11
        out += [
            _small(pack, b, tall, wide, how, turn=l['turn'], at_least=wider)
            for tall, wide, how in (
                (44, 1.5, 'grey'), (44, 2, ''), (60, 1.5, ''), (60, 2, 'grey'), (36, 2, 'grey'),
                (52, 1.5, 'grey'),
            )
        ]
    return out


def _only_the_print(pack, spot, sizes):
    """The lines of numbers at this spot, or the whole spot if none were seen, with only the print
    left.
    On ordinary packs this reads a little worse than the other looks, so it comes last.
    """
    b = _middle(spot['group'])
    lines = (
        [(l['boxes'][0], l['turn']) for l in _lines(spot['numbers'], spot['group'])]
        or [(b, 90 if height(b) > 1.6 * width(b) else 0)]
    )
    return [
        _small(pack, b, tall, wide, 'ink', turn=turn) for b, turn in lines for tall, wide in sizes
    ]


def _where_it_is(spots, today):
    """The spot that shows the date the tool believes in now."""
    at = decide(spots, today)['at']
    return [
        s for s in spots if any(same_place(where, a) for _, where, _ in s['numbers'] for a in at)
    ][:1]


def read_packs(florence, packs, today):
    """Everything read on each pack: a list of spots, each with its box and what every look at it
    said. packs = a picture of each. Its info['beside'] says where the other packs are, because they
    may hide a part of a date.
    A look is a list of (text, how sure of each letter, where, which sides were cut off): first all
    the writing in one go, then line by line.
    Many packs are read together, because that is much quicker than one at a time.
    """
    if len(packs) > TOGETHER:
        return (
            read_packs(florence, packs[:TOGETHER], today)
            + read_packs(florence, packs[TOGETHER:], today)
        )

    def as_spots(groups):
        return [
            {
                'group': g,
                'box': [round(v) for v in _middle(g)],
                'looks': [],
                'numbers': [],
                'done': [],
            }
            for g in groups
        ]

    def look(jobs):  # jobs = (spot, strip)
        if not jobs:
            return
        seen = florence.look([strip[0] for _, strip in jobs], *STRIP)
        said = florence.read(seen)
        # only worth reading line by line if there are numbers
        dated = [
            j
            for j, lines in enumerate(said)
            if any(digits(l[0]) >= 4 or LIKE_A_DATE.search(l[0]) for l in lines)
        ]
        for j, lines in zip(
            dated, florence.read(seen[dated], by_line=True, shape=STRIP) if dated else []
        ):
            _, turn, back = jobs[j][1]
            # a line without a place was not finished: Florence-2 stopped, so its end is missing
            lines = [
                (text, sure, *(back(where) if where else (None, 'end!')))
                for text, sure, where in lines
            ]
            jobs[j][0]['numbers'] += [
                (text, where, turn)
                for text, _, where, _ in lines
                if where and LIKE_A_DATE.search(text) and min(width(where), height(where)) > 4
            ]
            said[j] = said[j] + lines
        for (s, _), lines in zip(jobs, said):
            s['looks'].append(lines)

    def promising(mine):
        def any_line(s, test):
            return any(test(l[0]) for lines in s['looks'] for l in lines)

        return (
            [s for s in mine if any_line(s, LIKE_A_DATE.search)]
            or [s for s in mine if any_line(s, lambda text: digits(text) >= 4)]
        )

    def glance(todo):  # todo = (pack, spots)
        look([
            (s, strip) for pack, mine in todo for s in mine for strip in _glances(pack, s['group'])
        ])
        look([
            (s, strip)
            for pack, mine in todo
            for s in promising(mine)
            for strip in _more(pack, s['group'])
        ])

    def small_and_soft(todo):
        look([
            (s, strip)
            for i, s in todo
            for strip in (
                _small_lines(packs[i], s) if s['numbers'] else _second_chance(packs[i], s['group'])
            )
        ])

    def unsettled(how='search'):
        return [i for i, mine in enumerate(spots) if decide(mine, today)['look_again'] == how]

    groups, looked = find_spots(florence, packs)
    spots = [as_spots(g) for g in groups]
    glance([*zip(packs, spots)])
    more = [as_spots(g) for g in small_print(florence, packs, unsettled(), looked, spots)]
    for mine, new in zip(spots, more):
        mine += new
    glance([*zip(packs, more)])
    small_and_soft([(i, s) for i in unsettled() for s in spots[i]])
    # still nothing like a date: search these from closer by
    blank = [
        i
        for i, mine in enumerate(spots)
        if decide(mine, today)['state'] == 'no date' and pieces(*packs[i].size, closer=True)
    ]
    if blank:
        closer = [
            as_spots(_not_seen(g, spots[i]))
            for i, g in zip(blank, find_spots(florence, [packs[i] for i in blank], closer=True)[0])
        ]
        for i, new in zip(blank, closer):
            spots[i] += new
        glance([(packs[i], new) for i, new in zip(blank, closer)])
        still = unsettled()
        small_and_soft([(i, s) for i, new in zip(blank, closer) if i in still for s in new])
    # lines that only showed up in the last step
    look([(s, strip) for i in unsettled() for s in spots[i] for strip in _small_lines(packs[i], s)])
    last = [(packs[i], s, len(s['looks'])) for i in unsettled() for s in spots[i]]
    look([(s, strip) for pack, s, _ in last for strip in _only_the_print(pack, s, ((34, 1.5),))])
    # worth a closer look only if that showed a date
    look([
        (s, strip)
        for pack, s, n in last
        if any(LIKE_A_DATE.search(l[0]) for lines in s['looks'][n:] for l in lines)
        for strip in _only_the_print(pack, s, ((44, 1.5), (44, 1.25)))
    ])
    # a second opinion on dates with weak support
    look([
        (s, strip)
        for i in unsettled('check')
        for s in _where_it_is(spots[i], today)
        for strip in _small_lines(packs[i], s)
    ])
    return [[{'box': s['box'], 'looks': s['looks']} for s in mine] for mine in spots]
