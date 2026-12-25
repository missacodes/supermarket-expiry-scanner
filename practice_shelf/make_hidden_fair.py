"""New shelves for a fair test of half-hidden dates. The tool was finished before they were made.
There are two sets. The first (fair_01 to fair_08) showed that the tool was not ready: 3 of its 32
hidden dates came out green. The second (second_01 to second_12) is for the tool after that was put
right. It has other packs.

Every hidden date has passed, so none of these packs may come out green. Today is 20 October 2021 on
these shelves.
A part of the date is hidden in one of four ways:
    day     the pack in front covers the day, so "16 OCT 2021" looks like the end of October
    year    the pack in front covers the year, so "16 MAR 21" looks like next March
    low     a short pack in front covers the lower half of the date
    card    a price card in front covers the lower half of the date

The plans are kept in hidden_fair.json and hidden_second.json, so the same shelves can be made
again.
python practice_shelf/make_hidden_fair.py fair second
"""

import datetime as dt
import json
import random
import sys
from multiprocessing import Pool

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from make_hidden_test import BOARDS, H, HERE, OUT, TODAY, W, pack, soft
from make_shelf import FOOD, answers, bay, expiry
from make_uk import FONTS, SOLID, stick

# how many shelves, where the random numbers start, and the plans whose packs may not be used again
SETS = {'fair': (8, 2112, ['hidden']), 'second': (12, 2412, ['hidden', 'hidden_fair'])}
WAYS = ['day', 'year', 'low', 'card']
# packs with a name or an email address on them (193 was found on second_03: don't show that shelf)
PRIVATE = {'086', '169', '193', '495', '506', '537', '539', '580', '622', '647'}
WRITTEN = {
    'day': ['%d %b %Y', '%d/%m/%Y', '%d %b %y', '%d.%m.%y'],
    'year': ['%d %b %y', '%d %b %Y', '%d/%m/%y', '%d/%m/%Y', '%d.%m.%Y'],
    'low': ['%d %b %y', '%d %b %Y', '%d/%m/%y', '%d/%m/%Y', '%d.%m.%Y', '%d %b'],
}
WRITTEN['card'] = WRITTEN['low']


# ---------- the label ----------


def make_label(rng, way):
    """A label with one date that has passed. Returns it with the place, in letters, where the
    hidden part ends or begins.
    """
    if way == 'day':
        # without its day, October looks fine until the 31st
        use = dt.date(2021, 10, rng.randint(10, 19))
    elif way == 'year':
        # without its year, it looks like next spring
        use = dt.date(2021, rng.randint(1, 3), rng.randint(10, 28))
    else:
        use = TODAY - dt.timedelta(days=rng.randint(1, 600))
    how = rng.choice(WRITTEN[way])
    if how == '%d %b':
        use = TODAY - dt.timedelta(days=rng.randint(1, 60))
    date, words = f'{use:{how}}'.upper(), rng.choice(['USE BY', 'USE BY', 'BEST BEFORE'])
    in_one_line = rng.random() < .4
    lines = [('date', f'{words} {date}')] if in_one_line else [('text', words), ('date', date)]
    before = len(words) + 1 if in_one_line else 0  # letters in front of the date
    end_of_month = max(date.rfind(c, 0, len(date) - 1) for c in ' /.')
    cut = {
        'day': before + rng.uniform(1.4, 2.9),
        'year': before + end_of_month + rng.uniform(-.1, len(date) - end_of_month - .5),
    }.get(way)
    paper, ink = rng.choice([
        ((247, 246, 242), (24, 24, 26)),
        ((252, 252, 250), (38, 44, 92)),
        ((250, 226, 120), (24, 24, 26)),
        ((30, 40, 110), (246, 246, 240)),
    ])
    label = {
        'expiry': use.isoformat(),
        'lines': lines,
        'dots': rng.random() < .4,
        'tall': rng.randint(30, 46),
        'font': rng.choice(SOLID),
        'left': True,
        'turn': 0,
        'blur': .7,
        'paper': paper,
        'ink': ink,
    }
    return label, cut


def share(label, letters):
    """How far along the date line does this many letters reach? 0 = where it begins, 1 = where it
    ends.
    """
    text = label['lines'][-1][1]
    if label['dots']:
        return letters / len(text)
    font, whole = ImageFont.truetype(FONTS + label['font'], 100), int(letters)
    return (
        (font.getlength(text[:whole]) + (letters - whole) * font.getlength(text[whole:whole + 1]))
        / font.getlength(text)
    )


# ---------- the outline of each pack ----------


def outline(name):
    """The size of a cut-out pack, and where its left, right and top edges are."""
    solid = pack(name)[0][..., 3] > 128
    height, width = solid.shape
    return (
        name,
        {
            'high': height,
            'wide': width,
            'left': solid.argmax(1),
            'right': width - 1 - solid[:, ::-1].argmax(1),
            'top': solid.argmax(0),
        },
    )


def straight(edge, start, end):
    """The place of an edge between start and end. None if it is not straight there."""
    part = edge[max(0, int(start)):int(end)]
    return None if start < 0 or end > len(edge) or np.ptp(part) > 14 else float(np.median(part))


# ---------- the plan ----------


def stand_in_front(rng, way, label, cut, behind, date, front):
    """Where must the front pack stand to hide this part of the date? Returns (steps to the right,
    steps to the front), or None if it cannot.
    """
    x0, y0, x1, y1 = date
    if way in ('day', 'year'):
        down = 22
        # from the back pack's rows to the front pack's rows
        lift = front['high'] - behind['high'] - down
        side = straight(front['right' if way == 'day' else 'left'], y0 + lift - 60, y1 + lift + 60)
        if side is None:
            return None
        x = round(x0 + share(label, cut) * (x1 - x0) - side)
        seen = behind['wide'] - (x + front['wide']) if way == 'day' else x
        return (x, down) if seen > .45 * behind['wide'] else None
    x = round((x0 + x1) / 2 - front['wide'] / 2)  # a short pack, right in front of the date
    top = straight(front['top'], x0 - x - 20, x1 - x + 20)
    if top is None:
        return None
    down = round(front['high'] - top - (behind['high'] - y0 - rng.uniform(.35, .6) * (y1 - y0)))
    return (x, down) if 12 <= down <= 70 and y0 > .3 * behind['high'] else None


def group(rng, way, names, outlines, room):
    """One pack with a half-hidden date, and what stands in front of it. The packs are tried in a
    random order.
    """
    for behind in names:
        rgba, old = pack(behind)
        if rgba.shape[0] > 1900 or rgba.shape[1] > room:
            continue
        label, cut = make_label(rng, way)
        done = stick(rgba, old, label, f'{behind}{way}')
        # no room for the label
        if done is None:
            continue
        date, back = done[1][-1], outlines[behind]
        x0, y0, x1, y1 = date
        if back['high'] - y1 < 90:
            continue
        found = {'behind': behind, 'hide': way, 'label': label}
        if way == 'card':
            # a price card is not taller than this
            if back['high'] - y1 > 520:
                continue
            left, right = x0 - rng.randint(20, 140), x1 + rng.randint(20, 140)
            top = y0 + rng.uniform(.35, .6) * (y1 - y0)
            if right - left < room:
                return {**found, 'front': None, 'card': [round(v) for v in (left, top, right)]}
            continue
        for front in names:
            if front == behind or outlines[front]['high'] > 1900:
                continue
            at = stand_in_front(rng, way, label, cut, back, date, outlines[front])
            if at is None:
                continue
            wide = max(back['wide'], at[0] + outlines[front]['wide']) - min(0, at[0])
            if wide <= room:
                return {**found, 'front': front, 'x': at[0], 'down': at[1]}
    raise SystemExit(f'no pack left for: {way}')


def make_plan(which):
    """Pick the packs at random, from the practice half only, and none that an earlier plan used."""
    many, start, earlier = SETS[which]
    rng = random.Random(start)
    used = {
        q[k]
        for plan in earlier
        for s in json.load(open(HERE / f'{plan}.json'))
        for r in s['rows']
        for q in r
        for k in ('behind', 'front')
    }
    names = sorted(
        {
            n
            for g in ('twenty', 'fresh')
            for s in json.load(open(HERE / f'{g}.json'))
            for r in s['rows']
            for n in r
        }
        - used
    )
    names = [n for n in names if n[-3:] not in PRIVATE]
    rng.shuffle(names)
    with Pool(3) as pool:
        outlines = dict(pool.imap_unordered(outline, names))
    ways = WAYS * many
    rng.shuffle(ways)
    shelves = []
    for i in range(many):
        rows = []
        for r in range(2):
            row = []
            for k in range(2):
                found = group(rng, ways.pop(), names, outlines, W / 2 - 160)
                names = [n for n in names if n not in (found['behind'], found['front'])]
                row.append(found)
            rows.append(row)
        shelves.append({'name': f'{which}_{i + 1:02d}', 'rows': rows})
    return shelves


# ---------- the picture ----------


def price_card(rng, wide, high):
    """A made-up price card. Its numbers are not dates."""
    k = 2
    yellow = rng.random() < .5
    im = Image.new('RGBA', (wide * k, high * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle(
        [0, 0, wide * k - 1, high * k + 40],
        14 * k,
        fill=(255, 221, 0, 255) if yellow else (250, 250, 248, 255),
    )
    font = lambda size, bold=True: ImageFont.truetype(
        FONTS + ('Arial Bold.ttf' if bold else 'Arial.ttf'), int(size * k)
    )
    price, food = f'£{rng.randint(1, 6)}.{rng.choice(["00", "25", "50", "75"])}', rng.choice(FOOD)
    size = min(.42 * high, .3 * wide)
    d.text(
        (wide * k / 2, high * k * .46), price, font=font(size), fill=(20, 20, 20, 255), anchor='mm'
    )
    if high > 150:
        d.text(
            (wide * k / 2, high * k * .8),
            food,
            font=font(min(34, .16 * high)),
            fill=(20, 20, 20, 255),
            anchor='mm',
        )
    return np.asarray(im.resize((wide, high), Image.LANCZOS))


def put(pic, rgba, x, y, board):
    """Stand something on the shelf, with a soft shadow behind it. Returns where it covers the
    picture, and its box. Nothing goes below the front edge of the board.
    """
    floor, front_edge, end = board
    high, wide = rgba.shape[:2]
    high = min(high, end - y)
    cover = np.zeros((H, W), np.float32)
    cover[y:y + high, x:x + wide] = rgba[:high, :, 3].astype(np.float32) / 255
    shade = soft(np.roll(cover, (12, 20), (0, 1)), 22) * .30
    shade[floor - 150:] *= .55
    shade[front_edge:] = 0
    pic *= (1 - shade)[..., None]
    a = cover[y:y + high, x:x + wide, None]
    pic[y:y + high, x:x + wide] = (pic[y:y + high, x:x + wide] * (1 - a) + rgba[:high, :, :3] * a)
    return cover > .5, [x, y, x + wide, y + high]


def still_seen(behind, front, high, wide):
    """The box round what can still be seen of a pack, with another in front of it."""
    in_sight = behind & ~front
    cols, rows = (
        np.where(in_sight.sum(0) > .03 * high)[0], np.where(in_sight.sum(1) > .03 * wide)[0]
    )
    return [int(v) for v in (cols[0], rows[0], cols[-1] + 1, rows[-1] + 1)]


def draw_shelf(job):
    """Draw one shelf from the plan, and keep its right answers in a file beside it."""
    start, plan = job
    cv2.setNumThreads(1)
    rng, every = np.random.default_rng(start), answers()
    pic, truth = bay(W, H, BOARDS, rng), []
    for shelf, (row, board) in enumerate(zip(plan['rows'], BOARDS), 1):
        floor, front_edge, _ = board
        for k, q in enumerate(row):
            rgba, old = pack(q['behind'])
            rgba, _ = stick(rgba, old, q['label'], f"{q['behind']}{q['hide']}")
            high, wide = rgba.shape[:2]
            if q['front']:
                other = pack(q['front'])[0]
                ox, oy = q['x'], high + q['down'] - other.shape[0]
            else:
                left, top, right = q['card']
                other = price_card(
                    random.Random(f"{plan['name']}{k}{shelf}"),
                    right - left,
                    high + (front_edge - floor) + 14 - top,
                )
                ox, oy = left, top
            start = int(
                W * (k + .5) / 2 - (max(wide, ox + other.shape[1]) - min(0, ox)) / 2 - min(0, ox)
            )
            back = put(pic, rgba, start, floor - high, board)
            front = put(pic, other, start + ox, floor - high + oy, board)
            truth.append({
                'pack': q['behind'],
                'shelf': shelf,
                'expiry': q['label']['expiry'],
                'dates_covered': True,
                'hidden': q['hide'],
                'printed': q['label']['lines'][-1][1],
                'box': still_seen(back[0], front[0], high, wide),
            })
            if q['front']:
                truth.append({
                    'pack': q['front'],
                    'shelf': shelf,
                    'expiry': expiry(every[q['front'] + '.jpg'], TODAY).isoformat(),
                    'dates_covered': False,
                    'hidden': None,
                    'box': front[1],
                })
    pic += rng.normal(0, 1.3, (H, W, 1))  # a little camera grain
    Image.fromarray(
        np.clip(pic, 0, 255).astype(np.uint8)
    ).save(OUT / f"{plan['name']}.jpg", quality=93, subsampling=0)
    json.dump(truth, open(OUT / f"{plan['name']}.answers.json", 'w'), indent=1)
    return plan['name']


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    for which in sys.argv[1:]:
        where = HERE / f'hidden_{which}.json'
        if not where.exists():
            json.dump(make_plan(which), open(where, 'w'), indent=1)
        start = {'fair': 901, 'second': 1201}[which]
        with Pool(3) as pool:
            print(*pool.imap_unordered(draw_shelf, enumerate(json.load(open(where)), start)))
