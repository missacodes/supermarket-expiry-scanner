"""Find the packs in a shelf photo: one box for each pack, and none on labels, lids, barcodes or
price labels.

Florence-2 is asked where the packs are in three ways: by kind of pack, by kind of chilled food, and
just as "products".
It is also asked where anything at all is, and where the price labels are.
It is asked about the whole photo, then about closer pieces that overlap, because it misses small
packs from afar. How close depends on how big the packs look.
Then the boxes are tidied up, using only their shapes, their places and how often each was seen.
Nothing here knows how a shelf was made.
Last, each box is checked for a second pack. two_in_one.py does that.
"""

import math
import re

from boxes import area, height, inside, middle, overlap, same, width
from two_in_one import apart, one_each

KINDS = 'bottles, cartons, boxes, bags, pots, tubs, jars, trays'
FOODS = (
    'packs of cheese, packs of meat, ready meals, bottles of milk, cartons of juice, pots of '
    'yoghurt'
)
PACKS = ('kinds', 'foods', 'products')  # the questions that ask for packs
QUESTIONS = {
    'kinds': ('<CAPTION_TO_PHRASE_GROUNDING>', KINDS),
    'foods': ('<CAPTION_TO_PHRASE_GROUNDING>', FOODS),
    'products': ('<CAPTION_TO_PHRASE_GROUNDING>', 'products'),
    'anything': ('<REGION_PROPOSAL>', ''),
    'price': ('<CAPTION_TO_PHRASE_GROUNDING>', 'price tags'),
}
BIG, SMALL = .5, .3  # how big the closer pieces are, as a share of the photo's shorter side
# packs at least this long, as a share of the same side, are close enough to find without the
# smaller pieces
CLOSE = .2


def pieces(w, h, share):
    """Square pieces of the photo. Each overlaps the next by half, so every pack is whole in at
    least one of them.
    """
    side = round(min(w, h) * share)

    def along(n):
        k = math.ceil((n - side) / (side / 2) - .05) + 1
        return [round(i * (n - side) / (k - 1)) for i in range(k)]

    return [(x, y, x + side, y + side) for y in along(h) for x in along(w)]


def look_at(florence, photo, places):
    """Everything seen in each place: (question, place, box in the photo's own dots). A box cut off
    by the edge of a piece is thrown away.
    A food that Florence-2 calls milk is in there twice, the second time as ('milk', place, box).
    """
    seen, out = florence.look([photo.crop(p) for p in places]), []
    for question, (task, words) in QUESTIONS.items():
        answers = florence.ask(
            seen,
            task,
            words,
            sizes=[(width(p), height(p)) for p in places],
            longest=600 if len(places) == 1 else 400,
        )
        for p, r in zip(places, answers):
            edge = .01 * width(p)
            boxes = r.get('bboxes', [])
            for b, name in zip(boxes, r.get('labels') or [''] * len(boxes)):
                cut = (
                    b[0] < edge and p[0] > 0,
                    b[1] < edge and p[1] > 0,
                    b[2] > width(p) - edge and p[2] < photo.width,
                    b[3] > height(p) - edge and p[3] < photo.height,
                )
                if not any(cut):
                    box = [round(v + p[k % 2]) for k, v in enumerate(b)]
                    out.append((question, p, box))
                    if question == 'foods' and 'milk' in name:
                        out.append(('milk', p, box))
    return out


def gather(found):
    """The same thing seen in several places becomes one box, with how many times each question
    found it.
    """
    things = []
    for question, place, b in sorted(found, key=lambda f: -area(f[2])):
        t = max(things, key=lambda t: same(t['box'], b), default=None)
        if t is None or same(t['box'], b) < .55:
            t = {'boxes': [], 'by': {q: set() for q in QUESTIONS}}
            things.append(t)
        t['boxes'].append(b)
        t['by'][question].add(place)
        t['box'] = [middle([o[k] for o in t['boxes']]) for k in range(4)]
    for t in things:
        n = {q: len(places) for q, places in t['by'].items()}
        t['pack'] = sum(n[q] for q in PACKS)
        t['anything'] = n['anything']
        t['price'] = n['price']
    return things


def whole_row(t, things):
    """Is this a loose box round packs that stand side by side? Then at least two packs stand level
    with each other in its lower part, apart.
    Each of them was seen by every question that asks for packs, and at least twice as often as the
    box round them all.
    The box can hang down past the shelf edge, so the packs need not stand right on its bottom edge.
    """
    b = t['box']
    packs = [
        o['box']
        for o in sorted(things, key=lambda o: -o['pack'])
        if o is not t
        and o['pack'] >= 2 * t['pack']
        and all(o['by'][q] for q in PACKS)
        and inside(o['box'], b) > .7
        and width(o['box']) < .75 * width(b)
        and height(o['box']) > .3 * height(b)
        and abs(o['box'][3] - b[3]) < .25 * height(b)
    ]
    for first in packs:
        row = []
        for c in packs:
            level, apart = (
                abs(c[3] - first[3]) < .08 * height(b),
                not any(
                    min(c[2], p[2]) - max(c[0], p[0]) > .25 * min(width(c), width(p)) for p in row
                ),
            )
            if level and apart:
                row.append(c)
        if len(row) >= 2 and sum(map(width, row)) > .35 * width(b):
            return True
    return False


def several_packs(t, things, big):
    """Is this a box round several packs? Then other packs fill it. One may stand in front of
    another, but it hides no more than half of it.
    big = the packs in this photo are big. Up close, the parts of a big pack can look like packs
    too: five wafers printed on a box, or a tub and its lid.
    So then a part only counts if it was seen in a piece that shows the whole of t, and at least as
    often as t.
    """
    b, parts = t['box'], []
    for o in sorted(things, key=lambda o: -area(o['box'])):
        c = o['box']
        if (
            o is t
            or inside(c, b) < .85
            or area(c) > .75 * area(b)
            or any(overlap(c, p) > .5 * min(area(c), area(p)) for p in parts)
        ):
            continue
        if (
            not big
            or o['pack'] >= t['pack']
            and any(inside(b, place) > .99 for q in PACKS for place in o['by'][q])
        ):
            parts.append(c)
    full = (
        (sum(map(area, parts)) - sum(overlap(c, p) for i, c in enumerate(parts) for p in parts[:i]))
        / area(b)
    )
    return (
        (len(parts) >= 2 and full > .6)
        or (len(parts) >= 4 and full > .25)
        or big and whole_row(t, things)
    )


def one_side_wrong(t, things):
    """Is this another thing's box, with one side drawn far too far out? That thing shares the other
    three sides, and in the pictures that show all of both, it was seen at least three times as
    often.
    A lid can share three sides with its pack too. But a picture that shows the whole pack shows
    both, about as often.
    """
    b = t['box']
    size = max(width(b), height(b))

    def times(o):
        return sum(inside(b, place) > .99 for q in PACKS for place in o['by'][q])

    return any(
        o is not t
        and times(o) >= 3 * times(t) > 0
        and inside(o['box'], b) > .9
        and area(o['box']) < .75 * area(b)
        and sum(abs(m - n) < .05 * size for m, n in zip(o['box'], b)) >= 3
        for o in things
    )


def alike(a, b, by):
    return 1 / by < width(a) / width(b) < by and 1 / by < height(a) / height(b) < by


def fits_in(t, packs):
    """Only the "anything" question saw this. It is a pack if it is about the size of a pack that is
    already sure, and:
    it was seen several times, or it stands beside or on top of that pack. Something just under a
    pack is more likely to be a price label.
    """
    b, close = t['box'], 1.5 if t['anything'] >= 2 else 1.25
    if any(overlap(b, p) > .25 * min(area(b), area(p)) for p in packs):
        return False
    for p in packs:
        if t['anything'] >= 3 and not t['price'] and alike(p, b, 1.35):
            return True
        beside = (
            abs(p[3] - b[3]) < .3 * height(b)
            and min(abs(p[0] - b[2]), abs(b[0] - p[2])) < 2.5 * width(b)
        )
        on_top = (
            abs(p[0] + p[2] - b[0] - b[2]) < .5 * width(b)
            and -.3 * height(b) < p[1] - b[3] < .25 * height(b)
        )
        if (beside or on_top) and alike(p, b, close):
            return True
    return False


def shelf_edge(b, packs):
    """Is this the front edge of a shelf, with its price labels? It is long and flat, and at least
    three packs stand on it, side by side.
    """
    row = []
    for p in sorted(packs, key=width):
        on_it = (
            min(p[2], b[2]) - max(p[0], b[0]) > .8 * width(p)
            and -.05 < (p[3] - b[1]) / height(p) < .12
        )
        beside = all(min(p[2], q[2]) - max(p[0], q[0]) < .3 * width(q) for q in row)
        if on_it and beside:
            row.append(p)
    return width(b) > 4 * height(b) and len(row) >= 3 and sum(map(width, row)) > .4 * width(b)


def tidy(found, w, h):
    """One box for each pack."""
    found = [
        f
        for f in found
        if f[0] in QUESTIONS
        and area(f[2]) < .35 * w * h
        and min(width(f[2]), height(f[2])) > .012 * max(w, h)
        # from one edge of the photo to the other: that is the shelf itself, or a strip of several
        # shelves
        and not (f[2][0] < .01 * w and f[2][2] > .99 * w)
        and not (f[2][1] < .01 * h and f[2][3] > .99 * h)
    ]
    # more often called a price label than a pack
    things = [t for t in gather(found) if t['price'] <= (t['pack'] or t['anything'] - 1)]
    seen = [t for t in things if t['pack'] or t['anything'] >= 2]
    outer = [
        t
        for t in seen
        if t['pack']
        and not any(
            area(o['box']) > area(t['box']) and inside(t['box'], o['box']) > .7
            for o in seen
            if o['pack']
        )
    ]
    big = (
        bool(outer)
        and middle([max(width(t['box']), height(t['box'])) for t in outer]) > .25 * min(w, h)
    )
    sure = [
        t
        for t in things
        if t['pack'] and not one_side_wrong(t, seen) and not several_packs(t, seen, big)
    ]
    usual = (
        middle([
            area(t['box'])
            for t in sure
            if not any(
                area(o['box']) > area(t['box']) and inside(t['box'], o['box']) > .7 for o in sure
            )
        ])
        if sure
        else 0
    )
    packs = []
    for t in sorted(sure, key=lambda t: -area(t['box'])):
        # far bigger than the rest: a whole row that could not be told apart
        if area(t['box']) > 5 * usual and not big:
            continue
        # not a part of a pack, like its label or lid
        if not any(inside(t['box'], p) > .7 for p in packs):
            packs.append(t['box'])
    maybe = sorted(
        (t for t in things if not t['pack']),
        key=lambda t: -min(t['anything'], 3) * area(t['box']) ** .5,
    )
    while True:
        t = next((t for t in maybe if fits_in(t, packs)), None)
        if t is None:
            return [b for b in packs if not shelf_edge(b, packs)]
        packs.append(t['box'])
        maybe.remove(t)


def price_labels(florence, photo, packs):
    """Which of these are price labels on the shelf edge? A label is small or flat, it hangs right
    under a pack, and the writing on it ends with a price.
    A small flat pack can lie under another pack too, so the shape and the place are no proof. The £
    must be there, because 12.20 could also be a date.
    """
    usual = middle([area(b) for b in packs]) if packs else 0
    maybe = [
        b
        for b in packs
        if (area(b) < usual / 2.5 or width(b) > 2.5 * height(b))
        and any(
            height(b) < .6 * height(p)
            and -.05 < (b[1] - p[3]) / height(p) < .12
            and min(b[2], p[2]) - max(b[0], p[0]) > .5 * min(width(b), width(p))
            for p in packs
        )
    ]
    if not maybe:
        return []
    said = florence.ask(florence.look([photo.crop(b) for b in maybe]), '<OCR>', longest=60)
    return [b for b, text in zip(maybe, said) if re.search(r'[£$€] ?\d+[.,]\d\d\W*$', text)]


def first_look(florence, photo):
    """The whole photo, then a few big pieces. It misses some packs, but it is quick, and enough to
    see how big the packs look.
    """
    w, h = photo.size
    return look_at(florence, photo, [(0, 0, w, h)]) + look_at(florence, photo, pieces(w, h, BIG))


def mostly_milk(found):
    """Is this a milk shelf? found = what the first look found. Asked about chilled foods,
    Florence-2 also says which food each box shows. In photos of only milk it said "milk" for 22 in
    100 boxes or more. On shelves without milk, it never did so for more than 15 in 100.
    """
    foods, milk = (sum(f[0] == name for f in found) for name in ('foods', 'milk'))
    return 5 * milk > foods


def look_closer(florence, photo, found):
    """found, and what closer pieces show if the packs look small.
    If the packs look big, closer pieces would only cut them up. When tested on 42 shelves, they
    added nothing and took three times as many looks.
    """
    w, h = photo.size
    seen = tidy(found, w, h)
    if seen and middle([max(width(b), height(b)) for b in seen]) >= CLOSE * min(w, h):
        return found
    return found + look_at(florence, photo, pieces(w, h, SMALL))


def find_packs(florence, photo, found):
    """The packs, in reading order. found = what the first look found.
    Each pack is {'box', 'things', 'two'}. box = [left, top, right, bottom], in the photo's own
    dots. things = the boxes of what stands in front of it and is no pack, such as a price card. two
    = there may be a second pack in the box.
    """
    seen = tidy(look_closer(florence, photo, found), *photo.size)
    labels = price_labels(florence, photo, seen)
    seen = [b for b in seen if b not in labels]
    packs = []  # (which group it is in, the pack)
    for g, group in enumerate(one_each(florence, photo, seen)):
        for p in group:
            twins = apart(photo, p['box']) if len(group) == 1 else [p['box']]
            packs += [(g, {**p, 'box': b, 'two': p['two'] and len(twins) == 1}) for b in twins]
    # a part that has its own box already. But a pack in front may well lie inside the box of the
    # pack behind it
    packs = [
        p
        for i, (g, p) in enumerate(packs)
        if not any(
            g != other
            and inside(p['box'], o['box']) > .7
            and (area(o['box']), -k) > (area(p['box']), -i)
            for k, (other, o) in enumerate(packs)
        )
    ]
    rows = []  # packs standing on the same shelf, top shelf first
    for p in sorted(packs, key=lambda p: p['box'][3]):
        b = p['box']
        if rows and b[3] - middle([o['box'][3] for o in rows[-1]]) < .4 * height(b):
            rows[-1].append(p)
        else:
            rows.append([p])
    return [p for row in rows for p in sorted(row, key=lambda p: p['box'][0])]
