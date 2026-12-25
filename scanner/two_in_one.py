"""More than one pack in one box? Then a newer date can hide an older one, so each pack must get its
own box.

1. A close look. Florence-2 is asked about each box by itself. If it sees packs that share the box,
   side by side, stacked, or one in front of another, each gets its own. If it sees only one of
   them, or a whole shelf full of things, that is a warning: the box can never be green.
2. Twins. Two packs of one kind look so alike that Florence-2 can take them for one. But then the
   parts of the box look the same, and that can be measured without a model.
3. A warning. If a good part of the print is there twice, but one pack is partly hidden, there is no
   saying where to cut. Such a box is never shown green.
"""

import cv2
import numpy as np

from boxes import area, inside, same

# asked for price tags in a close-up of packs, Florence-2 points at the packs
ASK = ('food packages', 'bottles, cartons, boxes, bags, pots, tubs, jars, trays', 'price tags')
# so many of these questions must see several packs. When tested, that cut none of 336 boxes with
# one pack, and split 178 of 180 with two
AGREE = 2
ALIKE = .58  # how alike the parts must be: 1 = the same, 0 = nothing in common
# up to this many packs in a row. Something that repeats more often than that is a printed pattern,
# like a checked cloth
MOST = 6
# so many small details must agree before the box gets a warning. When tested, all 82 pairs of twins
# got it, and 4 of 601 single packs
DETAILS = 20
TWICE = .02  # and so much of the box must be there twice (see lay_over)
# packs are compared at about this many dots: enough to see the print, too few for a different date
# to matter
SEEN_AT = 120


def sharing(seen):
    """Do some of these things share the picture between them, side by side or stacked? Each starts
    about where the last one ended, and together they run from one side to the other.
    Returns the fewest that do, in order, or nothing. All numbers go from 0 to 1000 across the
    picture.
    """
    best = []
    # 0 = side by side: they stand level. 1 = stacked: each is at least half as wide as the picture
    for way in (0, 1):
        long, wide = (lambda b: b[way + 2] - b[way]), (lambda b: b[3 - way] - b[1 - way])
        things = [
            b
            for b in seen
            if long(b) > 100 and (wide(b) > 500 if way else wide(b) > 120 and b[3] > 850)
        ]
        rows = [[b] for b in things if b[way] < 80]
        while rows:
            longer = []
            for row in rows:
                end = row[-1][way + 2]
                if end < 920:
                    longer += [
                        row + [b]
                        for b in things
                        if b[way + 2] > end + 100
                        and -150 < end - b[way] < .25 * min(long(b), long(row[-1]))
                    ]
                elif len(row) > 1 and max(map(wide, row)) > 750 and not 0 < len(best) <= len(row):
                    best = row
            rows = longer[:500]
    return best


def in_front(answers):
    """What stands in front of this pack? It is nearer to the camera, so it reaches down to the
    bottom of the picture, but it covers only a part of it.
    Returns two lists. First packs: every question points at them. When tested, that never happened
    to a pack that stood alone, out of 692.
    Then other things, such as a price card. They reach past the bottom of the pack, to the very
    edge of the picture. They get no box, but they may hide a date.
    """
    seen = [
        (q, b)
        for q, found in enumerate(answers)
        for b in found
        if b[3] > 930 and 30_000 < area(b) < 800_000
    ]
    packs, things = [], []
    for _, b in seen:
        if any(same(b, o) > .8 for o in packs + things):
            continue
        if len({q for q, o in seen if same(b, o) > .8}) == len(answers):
            packs.append(b)
        elif b[3] > 990:
            things.append(b)
    return packs, things


def along_one_side(answers):
    """Parts that run along the whole of one side of the picture, from end to end, but fill only a
    part of it. Then something else must share the box. Two of the questions must agree.
    When tested, 5 of the 6 boxes with two packs that nothing else noticed had one, and 8 of 678
    single packs.
    """
    seen = [
        (q, b)
        for q, found in enumerate(answers)
        for b in found
        for x0, y0, x1, y1 in (b, (b[1], b[0], b[3], b[2]))  # upright, and lying down
        if y0 < 60 and y1 > 900 and 250 < x1 - x0 < 750 and (x0 < 60) != (x1 > 940)
    ]
    return [b for _, b in seen if len({q for q, o in seen if same(b, o) > .8}) >= AGREE]


def whole_shelf(answers):
    """Does one of the questions see four or more things in the box, each at least a twentieth of it
    and mostly clear of the others? Then the box may go round a whole shelf.
    When tested on real shelves, that found both boxes with four packs. It was wrong for 1 of 934
    single packs.
    """
    for found in answers:
        apart = []
        for b in sorted(found, key=area, reverse=True):
            clear = all(inside(b, o) < .5 for o in apart)
            if 50_000 <= area(b) < 600_000 and clear:
                apart.append(b)
        if len(apart) > 3:
            return True
    return False


def fill(parts):
    """Do these parts, together, reach all four sides of the picture?"""
    left, top, right, bottom = zip(*parts)
    return max(min(left), min(top)) < 60 and min(max(right), max(bottom)) > 930


def one_each(florence, photo, boxes):
    """A close look at each box by itself. If it holds several packs, each gets its own box, and
    those are looked at again.
    Returns a list of groups. Most hold one pack. A pack and the packs in front of it are one group.
    Each pack is {'box', 'things', 'two'}. things = what stands in front of it and is no pack. two =
    there may be a second pack in this box.
    """
    done, todo = [], [list(b) for b in boxes]
    for _ in range(3):
        new = []
        for k in range(0, len(todo), 4):
            some = todo[k:k + 4]
            around = []
            for x0, y0, x1, y1 in some:
                room = .015 * max(x1 - x0, y1 - y0)
                around.append((
                    max(0, round(x0 - room)),
                    max(0, round(y0 - room)),
                    min(photo.width, round(x1 + room)),
                    min(photo.height, round(y1 + room)),
                ))
            seen = florence.look([photo.crop(a) for a in around])
            answers = [
                florence.ask(
                    seen,
                    '<CAPTION_TO_PHRASE_GROUNDING>',
                    words,
                    sizes=[(1000, 1000)] * len(some),
                    longest=200,
                )
                for words in ASK
            ]
            for i, (box, (x0, y0, x1, y1)) in enumerate(zip(some, around)):
                def on_photo(b):
                    return [
                        round(x0 + b[0] / 1000 * (x1 - x0)),
                        round(y0 + b[1] / 1000 * (y1 - y0)),
                        round(x0 + b[2] / 1000 * (x1 - x0)),
                        round(y0 + b[3] / 1000 * (y1 - y0)),
                    ]

                found = [a[i].get('bboxes', []) for a in answers]
                rows = [r for r in map(sharing, found) if r]
                if len(rows) >= AGREE:
                    n = min(map(len, rows))
                    # the middle of what the questions say
                    new += [
                        on_photo([sorted(p[j] for p in parts)[len(parts) // 2] for j in range(4)])
                        for parts in zip(*(r for r in rows if len(r) == n))
                    ]
                    continue
                packs, things = in_front(found)
                # together they fill the box: then the pack behind is one of them
                full = packs and fill(packs)
                packs, things = [[on_photo(b) for b in some] for some in (packs, things)]
                front = [{'box': b, 'things': things, 'two': False} for b in packs]
                if full:
                    done.append(front)
                    continue
                # a part of another box is no news, unless this box was cut out of that one
                known = packs + things + [o for o in boxes if inside(box, o) < .7]
                two = (
                    whole_shelf(found)
                    or any(
                        all(inside(on_photo(b), o) < .7 for o in known)
                        for b in along_one_side(found)
                    )
                )
                done.append([{'box': box, 'things': things, 'two': two}, *front])
        todo = new
    return done + [[{'box': box, 'things': [], 'two': True}] for box in todo]


def pattern(a, soft=12):
    """The pattern of the print, without light and shade."""
    a = a.astype(np.float32)
    d = a - cv2.GaussianBlur(a, (0, 0), soft)
    return d / (np.sqrt(cv2.GaussianBlur(d * d, (0, 0), soft)) + 6)


def print_only(a):
    """The same, without stripes along the box. They look the same everywhere."""
    d = pattern(a, SEEN_AT / 12)
    return d - d.mean(0, keepdims=True)


def alike(a, n):
    """How alike are the n equal parts of this picture, from top to bottom? Two packs never stand in
    quite the same way, so each part is looked for around the place of the one before it and the one
    after it.
    """
    h, w = a.shape
    k = SEEN_AT / max(h / n, w)
    a = print_only(
        cv2.resize(a, (max(8, round(w * k)), max(8, round(h * k))), interpolation=cv2.INTER_AREA)
    )
    h, w = a.shape
    part = h / n
    room, side = max(1, round(.06 * part)), max(2, round(.08 * w))
    found = []
    for i in range(n):
        piece = a[round(i * part + 1.5 * room):round((i + 1) * part - 1.5 * room), side:w - side]
        for j in (i - 1, i + 1):
            if not 0 <= j < n:
                continue
            top = max(0, min(round(j * part - .5 * room), h - len(piece)))
            around = a[top:max(top + len(piece), round((j + 1) * part + .5 * room))]
            found.append(
                float(cv2.matchTemplate(around, piece, cv2.TM_CCOEFF_NORMED).max())
                if min(piece.shape) > 5 and piece.std() > .05
                else 0
            )
    return min(found) if n == 2 else sum(found) / len(found)


def repeats(crop):
    """How many times is the same thing in this picture, and is it stacked? Also how alike they are.
    (1, ...) if it is there once.
    """
    g = np.asarray(crop.convert('L'))
    best = (1, True, 0)
    for stacked, a in ((True, g), (False, g.T)):
        how = {n: alike(a, n) for n in range(2, 2 * MOST + 1)}
        often = [n for n in how if how[n] >= ALIKE]
        if often and max(often) <= MOST and how[max(often)] > best[2]:
            best = (max(often), stacked, how[max(often)])
    return best


def apart(photo, box):
    """The box itself, or one box for each pack if it holds the same one several times."""
    x0, y0, x1, y1 = [round(v) for v in box]
    if min(x1 - x0, y1 - y0) < 24:
        return [box]
    n, stacked, _ = repeats(photo.crop((x0, y0, x1, y1)))
    if n == 1:
        return [box]
    cut = lambda a, b, i: round(a + (b - a) * i / n)
    parts = [
        [x0, cut(y0, y1, i), x1, cut(y0, y1, i + 1)]
        if stacked
        else [cut(x0, x1, i), y0, cut(x0, x1, i + 1), y1]
        for i in range(n)
    ]
    return [b for p in parts for b in apart(photo, p)]


def lay_over(grey, move):
    """Lay the picture over itself, moved. How much of it is there twice? The share of the box that
    looks the same, times the share of the print over print that does.
    """
    h, w = grey.shape
    soft = lambda a: cv2.GaussianBlur(a, (0, 0), 9)
    moved = lambda a: cv2.warpAffine(a, move, (w, h))
    # without stripes along the move
    x, y = move @ (w / 2, h / 2, 1) - (w / 2, h / 2)
    a = pattern(grey)
    a -= a.mean(1 if abs(x) > abs(y) else 0, keepdims=True)
    b = moved(a)
    ink = np.sqrt(soft((grey - soft(grey)) ** 2))
    both = (moved(np.ones((h, w), np.float32)) > .99) & (ink > 7) & (moved(ink) > 7)
    match = both & (soft(a * b) / np.sqrt(soft(a * a) * soft(b * b) + 1e-6) > .5)
    return match.sum() / (h * w) * match.sum() / max(1, both.sum())


def there_twice(crop):
    """How much of the print in this box is there twice, at least a quarter of the box apart?
    Small details (SIFT) are matched with details elsewhere in the box. If enough agree on one move,
    the box is laid over itself with that move, to see how much really repeats.
    """
    grey = np.asarray(crop.convert('L'))
    k = 700 / max(grey.shape)
    grey = cv2.resize(
        grey,
        (max(16, round(grey.shape[1] * k)), max(16, round(grey.shape[0] * k))),
        interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC,
    )
    h, w = grey.shape
    points, what = cv2.SIFT_create(
        nfeatures=1500, contrastThreshold=.02
    ).detectAndCompute(grey, None)
    if len(points) < 8:
        return 0
    at, size, turn = (
        np.float32([p.pt for p in points]),
        np.float32([p.size for p in points]),
        np.float32([p.angle for p in points]),
    )
    length = (what ** 2).sum(1)
    unlike = np.sqrt(np.maximum(0, length[:, None] + length[None] - 2 * what @ what.T))
    move = at[None] - at[:, None]
    # too close by to be another pack
    unlike[(abs(move[..., 0]) < .25 * w) & (abs(move[..., 1]) < .25 * h)] = 999
    # turned, or far bigger
    unlike[
        (abs((turn[:, None] - turn[None] + 180) % 360 - 180) > 20)
        | (abs(np.log(size[:, None] / size[None])) > .45)
    ] = 999
    # the three most alike details for each
    a = np.repeat(np.arange(len(at)), 3)
    b = np.argsort(unlike, 1)[:, :3].ravel()
    good = unlike[a, b] < 230
    a, b = a[good], b[good]
    # count a pair once
    down = (move[a, b] * (1, 1.001)).sum(1) > 0
    pairs = np.unique(np.where(down, (a, b), (b, a)), axis=1)
    a, b = pairs
    step = move[a, b]
    slack = .035 * max(h, w)
    tried, found = [], [0]
    crowd = (
        (
            np.hypot(step[:, None, 0] - step[None, :, 0], step[:, None, 1] - step[None, :, 1])
            < 2 * slack
        ).sum(1)
        if len(step)
        else []
    )
    for i in np.argsort(-np.array(crowd)):  # the moves that most details agree on
        if len(tried) == 5 or crowd[i] < 4:
            break
        if any(np.hypot(*(step[i] - s)) < 2 * slack for s in tried):
            continue
        tried.append(step[i])
        near = np.hypot(*(step - step[i]).T) < 2 * slack
        m, agree = cv2.estimateAffinePartial2D(
            at[a[near]], at[b[near]], ransacReprojThreshold=.35 * slack, maxIters=300
        )
        if m is None:
            continue
        # details on the same spot count once
        spots = len(
            {tuple(p) for p in (at[a[near]][agree[:, 0] > 0] // (.02 * max(h, w))).astype(int)}
        )
        if spots >= DETAILS:
            found.append(float(lay_over(grey.astype(np.float32), m)))
    return max(found)


def may_be_two(crop):
    """May this box hold two packs, even if one is partly hidden, or another flavour?"""
    return there_twice(crop) >= TWICE
