"""Turn what was read on a pack into one decision, with the reason in plain words.

  'out'       the date has passed            red, take it off the shelf
  'fine'      the date has not passed        green, leave it
  'no date'   no date could be seen          orange, check it by hand
  'not sure'  something was read, but it cannot be trusted     orange too, check it by hand

Each spot was looked at several times, in different ways. Florence-2 also says how sure it is of
every digit.
Two different readings of the same place mean the tool cannot read it. Two readings in different
places are two dates.
A date must have been read whole, on one line, at least twice. Pieces of dates, and numbers from two
lines run together, are no proof.
A date is trusted only if enough looks agree on it, and nothing else on the pack casts doubt.
"""

import re
from collections import defaultdict

from dates import day_made, day_missing, label_of, of_an_offer, read_dates

ENOUGH = .8  # how much support a date needs, added up over the looks that agree
# there is a sliver of room round every pack, this share of its longest side, in case the box is
# tight
ROOM = .015
CLEAR_WIN = .75  # the share it needs against other readings of the same place
NOTICE = .25  # anything weaker than this, added up over the looks, is ignored as junk
SMALLEST = 16  # writing less than this many dots tall can be misread, so it is never trusted
# print this tall can be read. When tested on milk, which has the smallest dates of all, every date
# from 18 dots up was read right (marking/how_near_milk.py)
CLEAR = 18
MANY = 5  # after this many looks at one spot, something only one of them saw is a slip
# two dates on one pack are printed together: in 21 packs, never more than 1.3 line heights apart.
# With a bigger gap than this, there may be two packs in one box
FAR = 3
# with less support than this, read the date again before believing it. When tested, 54 dates had
# more, and none was wrong. 14 had less, and one was
SURE = 2


# sure looks count for much more: when tested, looks it was 30% sure of were wrong about half the
# time
def support(p):
    return p * p


def nice(d):
    return f'{d.day} {d:%b %Y}'


def as_printed(found):
    d = found['ways'][0]
    return {'no year': f'{d.day} {d:%b}', 'month only': f'{d:%b %Y}'}.get(found['kind'], nice(d))


def in_full(found):
    """The ways to read this date, if its day, month and year are all there."""
    return [] if found['kind'] in ('no year', 'month only') else found['ways']


def tall(box):
    """How many dots tall is the writing in this box? Also if it runs up or down."""
    return min(box[2] - box[0], box[3] - box[1])


def same_place(a, b):
    """Do two boxes hold the same line of writing?"""
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return w > .3 * min(a[2] - a[0], b[2] - b[0]) and h > .5 * min(a[3] - a[1], b[3] - b[1])


def touching(a, b):
    """The same line, or the next one up or down with almost no gap. A look can catch the edge of
    the line beside it.
    """
    w, gap = min(a[2], b[2]) - max(a[0], b[0]), max(a[1], b[1]) - min(a[3], b[3])
    return w > .3 * min(a[2] - a[0], b[2] - b[0]) and gap < .3 * min(a[3] - a[1], b[3] - b[1])


def least_sure(sure, at, text):
    """A date is only as sure as its least sure digit or letter."""
    return min((p for p, ch in zip(sure[at:at + len(text)], text) if ch.isalnum()), default=0)


def gap(a, b):
    """How far apart are two lines of writing, counted in lines?"""
    return (
        max(0, a[0] - b[2], b[0] - a[2], a[1] - b[3], b[1] - a[3])
        / max(1, min(a[2] - a[0], a[3] - a[1], b[2] - b[0], b[3] - b[1]))
    )


def same_row(a, b):
    """Are these two boxes side by side on one line of writing? The writing may run across the pack,
    or up or down it. a is the longer piece.
    """
    k = 0 if a[3] - a[1] > 1.6 * (a[2] - a[0]) else 1
    return min(a[k + 2], b[k + 2]) - max(a[k], b[k]) >= .5 * min(a[k + 2] - a[k], b[k + 2] - b[k])


def whole(found, text, cut):
    """Is this date all there? cut = the sides where the edge of the look cut the line off: start,
    end, top, bottom.
    A date right at a cut proves nothing: when tested, only about half of those were read right.
    With words between the cut and the date, the date itself is whole.
    """
    if not set(cut.split()) <= {'start', 'end'}:
        return False
    before, after = text[:found['at']], text[found['at'] + len(found['text']):]
    return (
        ('start' not in cut or sum(ch.isalpha() for ch in before) > 1)
        and ('end' not in cut or len(after.strip()) > 1)
    )


def out_of_sight(line, size, beside=(), up=False):
    """On which sides may a part of this line be out of sight? If it stops right where the pack
    does, the rest may be round the edge. If it stops right where another pack's box begins, the
    rest may be behind that pack.
    size = the picture of this pack. beside = the boxes of the other packs, measured on that
    picture. up = the writing runs up or down the pack. The sides are 0 left, 1 top, 2 right, 3
    bottom.
    """
    tall, sides = min(line[2] - line[0], line[3] - line[1]), []
    for k in range(4):
        # ends: the line starts or stops at this side. If not, this side runs along the top or the
        # bottom of the letters
        ends, j = (k % 2 == 1) == up, k % 2
        # a box can be a little too big: in 388 packs, never by more than 2% at the left and right.
        # And there is a space before a hidden year. Along the bottom, where many packs have small
        # print, it is stricter
        loose, space = (.02, .4) if ends else (.01, .1)

        # how far this edge lies past the end of the line
        def past(edge):
            return edge - line[k] if k > 1 else line[k] - edge

        if past(size[j] if k > 1 else 0) < (ROOM + loose) * max(size) + space * tall:
            sides.append(k)
            continue
        for b in beside:
            # the share of the line that is level with that pack
            level = (
                (min(line[3 - j], b[3 - j]) - max(line[1 - j], b[1 - j]))
                / max(1, line[3 - j] - line[1 - j])
            )
            # its box may begin before the line stops: a bottle does not fill its box
            near = (
                -.7 * (line[j + 2] - line[j])
                < past(b[(k + 2) % 4])
                < loose * max(b[2] - b[0], b[3] - b[1]) + space * tall
            )
            if near and level > (.3 if ends else .1) and past(b[k]) > tall:
                sides.append(k)
                break
    return sides


def hides(found, text, brink):
    """A part of this line may be out of sight. Can that be a part of this date?
    Only if the date is not complete by itself: AUG 2021 may be 16 AUG 2021, and 16 AUG may be 16
    AUG 21. But 16/08/2021 is all there.
    If it runs right along the top or the bottom edge, half of every digit may be hidden, behind a
    price rail for example. Then an 8 can look like a 0.
    """
    if set(brink.split()) - {'start', 'end'}:
        return True
    before, after, date = text[:found['at']], text[found['at'] + len(found['text']):], found['text']
    first, last = re.match('[0-9]*', date)[0], re.search('[0-9]*$', date)[0]
    month_only, year_first = found['kind'] == 'month only', len(first) == 4
    more_before = len(first) == 1 or month_only and not year_first
    more_after = (
        len(last) == 1
        or last in ('19', '20') and not year_first
        or found['kind'] == 'no year'
        or month_only and year_first
    )
    return (
        'start' in brink and more_before and sum(ch.isalpha() for ch in before) < 2
        or 'end' in brink and more_after and len(after.strip()) < 2
    )


def cut_by(cut):
    """Where may a part of this line be missing? Three kinds of sides:
    cut off by the edge of this look: another look can show the rest;
    "!" cut off by the edge of the pack's own box: nothing can show the rest;
    "?" not cut off, but the line stops where the pack does, or where the pack beside it begins.
    """
    return [
        ' '.join(s.rstrip('!?') for s in cut.split() if s[len(s.rstrip('!?')):] == kind)
        for kind in ('', '!', '?')
    ]


def one_look(look, spot, today):
    """The dates and scraps in one look, each with how sure it is and where it is on the pack.
    The first part of a look is all its writing in one go. There the line breaks are lost: 22 DEC,
    with 28 L2 under it, reads as 22 DEC 28. The rest is the same writing, line by line, with
    places.
    So a date is proof only if it was read whole on one line. If not, it is marked "loose": it can
    cast doubt, but it is no proof. "sliced" if it may also be a piece of a line that was cut off.
    A date with a part that is out of sight for good, past the edge of the pack or its box, is a
    scrap: USE BY 16 AUG may have been USE BY 16 AUG 21, and nobody can tell. So is a date at the
    end of a line that Florence-2 did not finish.
    """
    dates, scraps, together, placed, sliced, rows = {}, [], set(), [], False, []
    for i, (text, sure, *where) in enumerate(look):
        (cut, edge, brink), where = (
            cut_by(where[1] if len(where) > 1 else ''), where[0] if where else None
        )
        one_line = i > 0 or where
        found, left = read_dates(text, today)
        rows.append((text, where))
        if cut:
            sliced |= bool(found) or sum(ch.isdigit() for ch in text) >= 4
            found, left = [f for f in found if whole(f, text, cut)], []
        pieces = [f for f in found if not whole(f, text, edge) or hides(f, text, brink)]
        if pieces:
            sliced = True
            left = [*left, *({**f, 'part': as_printed(f), 'ways': in_full(f)} for f in pieces)]
            found = [f for f in found if f not in pieces]
        here, end = set(), 0
        for f in found:
            k, p = tuple(f['ways']), least_sure(sure, f['at'], f['text'])
            d = dates.setdefault(
                k,
                {
                    'sure': 0,
                    'place': None,
                    'month': True,
                    'no year': True,
                    'made': False,
                    'offer': False,
                    'shown': False,
                    'proper': False,
                    'no day': False,
                    'loose': True,
                    'only a space': True,
                    'year': '',
                },
            )
            d['sure'] = max(d['sure'], support(p))
            d['place'] = d['place'] or where
            d['loose'] &= not one_line
            here.add(k)
            d['month'] &= f['kind'] == 'month only'
            d['no year'] &= f['kind'] == 'no year'
            d['only a space'] &= bool(re.fullmatch(r'[0-9]+\s+[0-9]+', f['text']))
            d['no day'] |= day_missing(f, text)
            d['offer'] |= of_an_offer(text, f['at'], end)
            label = label_of(text, f['at'], end)
            end = f['at'] + len(f['text'])
            if label:
                d[label] = True
            d['year'] = re.search(r'[0-9]*$', f['text'])[0]
        if len(here) == 1 and day_made(text, found[0]['at']):
            dates[next(iter(here))]['made'] = True
        # a faint one may be the same date again, misread
        clear = {
            tuple(f['ways'])
            for f in found
            if support(least_sure(sure, f['at'], f['text'])) >= NOTICE
        }
        # two dates in one piece of writing are two printed dates
        together |= {frozenset((a, b)) for a in clear for b in clear}
        if where:  # and so are dates on two separate lines
            together |= {
                frozenset((a, b))
                for a in clear
                for b, there in placed
                if not same_place(where, there)
            }
            placed += [(k, where) for k in clear]
        if one_line or len(look) == 1:
            scraps += [
                {
                    'sure': support(least_sure(sure, s['at'], s['text'])),
                    'place': where or spot,
                    'weak': s.get('weak', False),
                    'part': s.get('part'),
                    'ways': s.get('ways', []),
                }
                for s in left
            ]
    # 22 DEC 28, but 28 is on the next line: not the year. A year of four digits may well be on the
    # next line
    for (a, *_), d in list(dates.items()):
        if (
            d['loose']
            and len(d['year']) == 2
            and any(
                o['no year']
                and o['place']
                and (b.month, b.day) == (a.month, a.day)
                and not any(
                    text.lstrip()[:2] == d['year'] and (not where or same_row(o['place'], where))
                    for text, where in rows[1:]
                )
                for (b, *_), o in dates.items()
            )
        ):
            del dates[a,]
    for d in dates.values():
        d['sliced'] = sliced and d['loose']
        d['place'] = d['place'] or spot
    return dates, scraps, together


def weigh(spots, today):
    """Gather every reading from every look at every spot. Also gives the dates with no year that
    may be pieces of a fuller date in the same place.
    """
    readings, scraps, together = [], [], set()
    for i, spot in enumerate(spots):
        for j, look in enumerate(spot['looks']):
            dates, left, pairs = one_look(look, spot['box'], today)
            which = {'look': (i, j), 'looks': len(spot['looks'])}
            readings += [{'date': k, **d, **which} for k, d in dates.items()]
            scraps += [{**s, **which} for s in left]
            together |= pairs
    full = [r for r in readings if not r['month'] and not r['no year']]

    def part(r):
        """Is this only part of a fuller date printed in the same place? "MAR 2021" and "26 MAR" are
        both parts of "26 MAR 2021". So is "21 MAR", if the year came first.
        """
        near = [w['date'][0] for w in full if same_place(w['place'], r['place'])]
        beside = [w['date'][0] for w in full if touching(w['place'], r['place'])]
        if r['month']:
            return any((n.year, n.month) == (r['date'][0].year, r['date'][0].month) for n in near)
        return (
            r['no year']
            and any((n.month, n.day) == (x.month, x.day) for n in near for x in r['date'])
            or r['no year']
            and any((n.month, n.year % 100) == (x.month, x.day) for n in beside for x in r['date'])
        )

    pieces = [r for r in readings if part(r)]
    readings = [r for r in readings if not part(r)]
    dates, solid = (
        defaultdict(
            lambda: {
                'weight': 0,
                'looks': 0,
                'made': 0,
                'offer': 0,
                'shown': 0,
                'proper': 0,
                'no day': 0,
                'no year': True,
                'only a space': True,
            }
        ),
        [r for r in readings if not r['loose']],
    )
    for r in solid:
        d = dates[r['date']]
        d['weight'] += r['sure']
        d['looks'] += 1
        d['no year'] &= r['no year']
        d['only a space'] &= r['only a space']
    for r in readings:
        if r['date'] in dates:
            # what the words beside the date say about it
            for word in ('made', 'offer', 'shown', 'proper', 'no day'):
                dates[r['date']][word] += r[word]
    for k, d in dates.items():
        d['home'] = max((r for r in solid if r['date'] == k), key=lambda r: r['sure'])['place']
    return readings, scraps, together, dict(dates), pieces


def decide(spots, today, looks=2, enough=ENOUGH):
    """looks = how many looks must agree on a date. A reader that looks only once, such as Azure,
    needs a different pass mark.
    look_again in the answer: 'search' if nothing is settled, 'check' if there is a date but the
    support for it is weak.
    """
    readings, scraps, together, dates, pieces = weigh(spots, today)
    trusted = []
    for k, d in sorted(dates.items(), key=lambda x: -x[1]['weight']):
        against = sum(
            r['sure']
            for r in readings
            if not set(k) <= set(r['date'])  # 21.10.20 is no argument against 2021.10.20: it fits
            and frozenset((r['date'], k)) not in together
            and same_place(r['place'], d['home'])
        )
        if (
            d['weight'] >= enough
            and d['looks'] >= looks
            and d['weight'] / (d['weight'] + against) >= CLEAR_WIN
        ):
            trusted.append(k)
    homes = [dates[k]['home'] for k in trusted]

    def unexplained(things):
        """Things read in a place where no trusted date is. Weak ones are ignored, and so are slips:
        things that only one of many looks saw.
        """
        rest, out = [t for t in things if not any(same_place(t['place'], h) for h in homes)], []
        for t in rest:
            near = {}  # each look that saw something here, and how sure it was
            for o in rest:
                if same_place(o['place'], t['place']):
                    near[o['look']] = max(near.get(o['look'], 0), o['sure'])
            if sum(near.values()) >= NOTICE and (t['looks'] < MANY or len(near) > 1):
                out.append(t)
        return out

    other, bits = (
        unexplained([r for r in readings if r['date'] not in trusted and not r['sliced']]),
        # the full date again, if it is trusted already, is no doubt
        unexplained(
            [s for s in scraps if not s['weak'] and not any((d,) in trusted for d in s['ways'])]
        ),
    )

    def say(state, why, date=None, look_again=False, small=False):
        at = (
            [dates[k]['home'] for k in trusted]
            or homes
            or [max(x, key=lambda t: t['sure'])['place'] for x in (other, bits) if x][:1]
        )
        return {
            'state': state,
            'date': date,
            'why': why,
            'read': [[nice(x) for x in k] for k in trusted],
            'at': at,
            'look_again': look_again,
            'small': small,  # the print is too small, so a photo from closer by will help
        }

    if not trusted:
        if other or bits:
            # tiny print is the likely reason, and staff can do something about that
            if max(tall(t['place']) for t in other + bits) < CLEAR:
                return say(
                    'not sure',
                    'There may be a date, but it is too small to read. Move closer',
                    look_again='search',
                    small=True,
                )
        if other:
            return say(
                'not sure',
                'The different looks did not agree on the date'
                if looks > 1
                else 'A date was read, but not surely enough',
                look_again='search',
            )
        if bits:
            part = max((b for b in bits if b['part']), key=lambda b: b['sure'], default=None)
            return say(
                'not sure',
                f"Read {part['part']}, but a part of the date may be hidden"
                if part
                else 'Something looks like a date, but it could not be read',
                look_again='search',
            )
        if unexplained(scraps):
            return say(
                'not sure',
                'There may be a day and a month, but no year, so it is not clear that this is the '
                'date',
                look_again='search',
            )
        if sum(r['sure'] for r in pieces) >= enough:
            return say(
                'not sure',
                f'Read {pieces[0]["date"][0].day} {pieces[0]["date"][0]:%b}, but it is not clear '
                f'if a year is printed too',
                look_again='search',
            )
        return say(
            'no date',
            'Only part of a date could be seen'
            if any(r['sliced'] and r['sure'] >= NOTICE for r in readings)
            else 'No date could be seen',
            look_again='search',
        )
    # the end of a competition says nothing about the food
    offers = [k for k in trusted if dates[k]['offer']]
    trusted = [k for k in trusted if k not in offers]
    if not trusted:
        return say(
            'not sure',
            f'Only the last day of an offer could be read: {nice(offers[0][0])}',
            look_again='search',
        )
    for k in trusted:
        if len(k) > 1:
            return say('not sure', 'The date can be read two ways: ' + ' or '.join(map(nice, k)))
    if other or bits:
        return say(
            'not sure',
            f'Read {nice(max(trusted)[0])}, but there may be another date that could not be read',
            look_again='search',
        )
    for k in trusted:
        if dates[k]['no day']:
            return say(
                'not sure', f'Read {k[0]:%b %Y}, but the day could not be read', look_again='search'
            )
    if len(trusted) == 1 and dates[trusted[0]]['made']:
        return say(
            'not sure',
            f'Only the day it was made could be read: {nice(trusted[0][0])}',
            look_again='search',
        )
    d = max(k[0] for k in trusted)
    # there is always a later date with it
    if dates[(d,)]['shown'] and not dates[(d,)]['proper']:
        return say(
            'not sure', f'Only the DISPLAY UNTIL date could be read: {nice(d)}', look_again='search'
        )
    # it may be a piece of a longer date
    if dates[(d,)]['no year'] and not all(dates[k]['no year'] for k in trusted):
        return say(
            'not sure', f'Two dates were read, but the later one, {d.day} {d:%b}, has no year'
        )
    for k in trusted:
        if (k[0] < today) != (d < today) and gap(dates[k]['home'], dates[(d,)]['home']) > FAR:
            return say(
                'not sure',
                f'Read {nice(k[0])} and {nice(d)}, but far apart. They may belong to two packs',
            )
    if tall(dates[(d,)]['home']) < SMALLEST:
        return say(
            'not sure',
            f'Read {nice(d)}, but the print is too small to be sure. Move closer',
            small=True,
        )
    if d >= today and dates[(d,)]['only a space']:
        # 2021 05 may be May 2021. It may also be the year and the day, with the month under a light
        # or a price sign
        return say('not sure', f'Read {d:%b %Y}, but a part of the date may be hidden')
    two = (
        f' (the later of two dates: {" and ".join(nice(k[0]) for k in sorted(trusted))})'
        if len(trusted) > 1
        else ''
    )
    if not two and dates[trusted[0]]['no year']:
        two = ' (no year is printed, so this is the closest one)'
    check = 'check' if min(dates[k]['weight'] for k in trusted) < SURE else False
    return (
        say('out', f'{nice(d)} has passed{two}', d, check)
        if d < today
        else say('fine', f'{nice(d)} has not passed{two}', d, check)
    )
