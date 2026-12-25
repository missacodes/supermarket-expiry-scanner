"""Photos of a real shop shelf, kept apart from the practice shelves.

    python marking/shop_photos.py prepare FOLDER    copies the photos without place, time or camera
            details, as shop_1, shop_2 ... in work/shop
    python marking/shop_photos.py stills VIDEO      takes the sharpest picture out of every second
            of a video, without place, time or camera details, to work/shop/stills
    python marking/shop_photos.py number            numbers the packs counted by eye
            (work/shop/by_eye.json), and makes answers.csv to fill in
    python marking/shop_photos.py mark              marks the scans in work/scans against
            answers.csv

In answers.csv, "kind" is use by, best before, or none if no date can be read. "date" is the day
printed on the pack, like 28/12/2026. If the pack shows no year, write it without one, like 28 DEC.
The tool never opens answers.csv or by_eye.json.
"""

import collections
import csv
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageOps
from mark_real import match, shown

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scanner'))
from scan import readable

W = ROOT / 'work/shop'
ANSWERS = ROOT / 'answers.csv'
ROWS, COLS = ['out of date', 'fine', 'no date in view'], ['red', 'green', 'orange', 'no box']


def prepare(folder):
    W.mkdir(parents=True, exist_ok=True)
    days = {}
    for i, f in enumerate(
        sorted(
            p
            for p in Path(folder).iterdir()
            if p.suffix.lower() in ('.jpg', '.jpeg', '.png', '.heic', '.heif')
        ),
        1,
    ):
        with tempfile.TemporaryDirectory() as t:
            im = Image.open(readable(f, t))
            taken = im.getexif().get_ifd(0x8769).get(0x9003) or im.getexif().get(0x0132)
            im = ImageOps.exif_transpose(im).convert('RGB')
            # a new picture holds only the dots, nothing about where or who
            clean = Image.new('RGB', im.size)
            clean.paste(im)
            clean.save(W / f'shop_{i}.jpg', quality=95, subsampling=0)
        days[f'shop_{i}'] = str(taken)[:10].replace(':', '-') if taken else None
        left = Image.open(W / f'shop_{i}.jpg')
        assert not len(left.getexif()), 'some details are still in the photo'
        print(
            f'shop_{i}: {im.size[0]} by {im.size[1]}, taken on '
            f'{days[f"shop_{i}"] or "an unknown day"}, all other details removed'
        )
    json.dump(days, open(W / 'days.json', 'w'))


def stills(video):
    """The sharpest picture out of every second of a video, sharpest first in what it prints. A
    picture blurs when the phone moves, and a blurred date cannot be read.
    """
    film, best = cv2.VideoCapture(str(video)), {}
    while True:
        there, picture = film.read()
        if not there:
            break
        second = int(film.get(cv2.CAP_PROP_POS_MSEC) // 1000)
        grey = cv2.cvtColor(picture, cv2.COLOR_BGR2GRAY)
        # looked at from a little further away, so that grain does not count as sharp
        half = cv2.resize(grey, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
        sharp = cv2.Laplacian(half, cv2.CV_64F).var()
        if sharp > best.get(second, (-1, None))[0]:
            best[second] = sharp, picture
    if not best:
        sys.exit(f'I cannot open {video} as a video.')
    folder = W / 'stills'
    folder.mkdir(parents=True, exist_ok=True)
    for second, (sharp, picture) in sorted(best.items(), key=lambda b: -b[1][0]):
        f = folder / f'second_{second:03}.jpg'
        Image.fromarray(cv2.cvtColor(picture, cv2.COLOR_BGR2RGB)).save(f, quality=95, subsampling=0)
        print(f'{f.name}: {picture.shape[1]} by {picture.shape[0]}, sharpness {sharp:.0f}')
    return {second: sharp for second, (sharp, _) in best.items()}


def number():
    eye = json.load(open(W / 'by_eye.json'))
    rows = []
    if ANSWERS.exists() and any(r['kind'] or r['date'] for r in csv.DictReader(open(ANSWERS))):
        sys.exit('answers.csv is already being filled in. Not touching it.')
    for name, packs in eye.items():
        im = Image.open(W / f'{name}.jpg').convert('RGB')
        d = ImageDraw.Draw(im)
        k = max(im.size) / 1000
        f = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', round(19 * k))
        for i, (x0, y0, x1, y1) in enumerate(packs, 1):
            # in the corner, so it never hides a date
            d.rounded_rectangle((x0, y0, x1, y1), radius=5 * k, outline='white', width=round(3 * k))
            cx, cy, r = x0 + 8 * k, y0 + 8 * k, 16 * k
            d.ellipse(
                (cx - r, cy - r, cx + r, cy + r),
                fill=(20, 30, 45),
                outline='white',
                width=round(2 * k),
            )
            d.text((cx, cy), str(i), font=f, fill='white', anchor='mm')
            rows.append([name, i, '', ''])
        im.save(W / f'{name}_numbers.jpg', quality=90)
    with open(ANSWERS, 'w', newline='') as f:
        csv.writer(f).writerows([['photo', 'pack', 'kind', 'date'], *rows])
    print(len(rows), 'packs to fill in, in answers.csv')


def day(text, today):
    """28/12/2026 or 28/12/26 or 2026-12-28. Day first, the UK way. With no year, like 28 DEC, it is
    the year that puts it closest to today.
    """
    text = text.strip()
    for how in ('%d/%m/%Y', '%d/%m/%y', '%Y-%m-%d', '%d.%m.%Y', '%d %b %Y', '%d %B %Y'):
        try:
            return dt.datetime.strptime(text, how).date()
        except ValueError:
            pass
    for how in ('%d/%m', '%d.%m', '%d %b', '%d%b', '%d %B'):
        try:
            years = [
                dt.datetime.strptime(f'{text} {today.year + k}', f'{how} %Y').date()
                for k in (-1, 0, 1)
            ]
            return min(years, key=lambda d: abs(d - today))
        except ValueError:
            pass
    raise ValueError(f'"{text}" is not a date I can read. Write it like 28/12/2026.')


def answer(row, today):
    """The date on one row of answers.csv, or None if a person cannot read it. A row that was
    forgotten stops the marking, so it never counts as "no date in view".
    """
    kind = row['kind'].strip().lower().replace('-', ' ')
    text = row['date'].strip()
    if kind not in ('use by', 'best before', 'none') or (kind == 'none') == bool(text):
        sys.exit(
            f"answers.csv is not finished. Look at {row['photo']} pack {row['pack']}: the kind is "
            f'"{kind}" and the date is "{text}".'
        )
    return day(text, today) if text else None


def table():
    """How many packs of each sort got each colour, and a line about every pack that is not right.
    """
    eye, count, slips = json.load(open(W / 'by_eye.json')), collections.Counter(), []
    told = {(r['photo'], int(r['pack'])): r for r in csv.DictReader(open(ANSWERS))}
    for name, boxes in eye.items():
        s = json.load(open(ROOT / f'work/scans/{name}_scanned.json'))
        today = dt.date.fromisoformat(s['today'])
        pair = match([{'box': b} for b in boxes], s['packs'])
        for i in range(len(boxes)):
            when = answer(told[name, i + 1], today)
            row = 'no date in view' if not when else 'out of date' if when < today else 'fine'
            right = {'out of date': 'red', 'fine': 'green'}.get(row, 'orange')
            col, t = shown(boxes[i], right, s['packs'], pair.get(i))
            count[row, col] += 1
            if col != right:
                slips.append(
                    f"  {name} pack {i + 1}: {row}{f' ({when})' if when else ''}, shown "
                    f"{col}{': ' + t['why'] if t else ''}"
                )
    return count, slips


def mark():
    count, slips = table()
    print(
        'WORST MISTAKE, out of date shown green:',
        count['out of date', 'green'],
        'of',
        sum(count['out of date', c] for c in COLS),
    )
    print(f"{'':17}" + ''.join(f'{c:>8}' for c in COLS))
    for r in ROWS:
        print(f'{r:17}' + ''.join(f'{count[r, c]:>8}' for c in COLS))
    print(*slips, sep='\n')


if __name__ == '__main__':
    if sys.argv[1:2] == ['prepare'] and len(sys.argv) == 3:
        prepare(sys.argv[2])
    elif sys.argv[1:2] == ['stills'] and len(sys.argv) == 3:
        stills(sys.argv[2])
    elif sys.argv[1:] == ['number']:
        number()
    elif sys.argv[1:] == ['mark']:
        mark()
    else:
        sys.exit(__doc__)
