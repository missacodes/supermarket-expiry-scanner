"""The hardest test: 19 milk dates on a real shop fridge, photographed from too far away. A person
can read them. Florence-2 read none. Can Azure?
Needs the .env file. Uses 2 of the 500 free pictures a month: the milk as it is in the photo, and a
sheet with the 19 dates cut out by hand and shown four times larger.

    python marking/azure_milk.py
"""

import datetime as dt
import json
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scanner'))
from dates import read_dates
from read_azure import Azure

NAME, TODAY = 'real_1_mands', dt.date(2023, 5, 5)  # the day the photo was taken
LARGER, TALL = 4, 52
# how far down each row of bottles the date is, counted from the top of the bottle
DOWN = {648: 425, 1222: 395, 1778: 345}


def bottles():
    """The packs whose date a person could read: their box and the date."""
    packs = json.load(open(ROOT / 'work/real/by_eye.json'))[NAME]
    return [(p['box'], p['date']) for p in packs if p.get('date') not in (None, 'blurry')]


def dates_in(lines, box):
    """Every date Azure read inside this box."""
    out = set()
    for text, _, (x0, y0, x1, y1) in lines:
        if box[0] <= (x0 + x1) / 2 <= box[2] and box[1] <= (y0 + y1) / 2 <= box[3]:
            out |= {str(way) for date in read_dates(text, TODAY)[0] for way in date['ways']}
    return out


def ask(azure, picture, places, name):
    """places = where each date is on the picture, and what it should say."""
    read = azure.read(picture)
    k = picture.width / read['size'][0]  # the picture may have been shrunk to fit the free plan
    lines = [(text, sure, [v * k for v in line]) for text, sure, line in read['lines']]
    got = [(dates_in(lines, box), true) for box, true in places]
    right = sum(d == {true} for d, true in got)
    none = sum(not d for d, _ in got)
    print(
        f'{name}: {right} of {len(got)} read right, {len(got) - right - none} wrong, '
        f'{none} not read, in {read["seconds"]} seconds'
    )
    for d, true in got:
        if d and d != {true}:
            print('   should be', true, 'read', sorted(d))
    return right


def main(azure):
    photo = Image.open(ROOT / f'work/real/{NAME}.jpg').convert('RGB')
    packs = bottles()
    left, top = min(b[0] for b, _ in packs) - 60, min(b[1] for b, _ in packs) - 60
    right, bottom = max(b[2] for b, _ in packs) + 60, max(b[3] for b, _ in packs) + 60
    there = [([b[0] - left, b[1] - top, b[2] - left, b[3] - top], date) for b, date in packs]
    ask(azure, photo.crop((left, top, right, bottom)), there, 'As it is in the photo')
    wide = LARGER * 140
    sheet, places = Image.new('RGB', (3 * wide, 7 * LARGER * (TALL + 10)), 'white'), []
    for i, (b, date) in enumerate(packs):
        x, y = b[0] + 10, b[1] + DOWN[b[1]]
        cut = photo.crop((x, y, x + 140, y + TALL)).resize((wide, LARGER * TALL), Image.LANCZOS)
        at = (i % 3 * wide, i // 3 * LARGER * (TALL + 10))
        sheet.paste(cut, at)
        places.append(([*at, at[0] + wide, at[1] + LARGER * TALL], date))
    ask(azure, sheet, places, 'Each date cut out, 4 times larger')
    return sheet


if __name__ == '__main__':
    main(Azure())
