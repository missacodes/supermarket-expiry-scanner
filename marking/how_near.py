"""How big must a pack look in the photo before its date can be read? This decides when the tool
says "Move closer".

Practice photos only, and only those that show a whole pack. Each one is shrunk until the pack is a
set number of dots long, then blurred a little, the way a phone photo is. The right answers are used
only to find the date for the first test, and to mark both.

    python marking/how_near.py whole              find the photos that show a whole pack
    python marking/how_near.py date 300 500 700   the reader alone, shown exactly where the date is
    python marking/how_near.py tool 400 1000      the whole tool, which has to find the date by
            itself
"""

import datetime as dt
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'scanner'), str(ROOT / 'practice_shelf')]
from PIL import Image, ImageFilter, ImageOps
from dates import read_dates
from decide import decide
from find_packs import QUESTIONS, area, height, inside, width
from florence import Florence
from read_pack import STRIP, TOGETHER, _strip, read_packs
from right_answer import expiry

A, SAVED, TODAY, BLUR = (
    json.load(open(ROOT / 'work/practice/answers.json')),
    ROOT / 'work/how_near.json',
    dt.date(2021, 11, 1),
    1.25,
)
ENOUGH, BIGGEST = 40, 900
job, sizes, f = sys.argv[1], [int(v) for v in sys.argv[2:]], Florence()


# practice copies only, never a locked photo
def photo(name):
    return ImageOps.exif_transpose(Image.open(ROOT / 'work/practice/photos' / name)).convert('RGB')


if job == 'whole':
    names, best = sorted(p.name for p in (ROOT / 'work/practice/photos').glob('*.jpg')), {}
    random.Random(11).shuffle(names)
    for i in range(0, len(names), 24):
        # stop as soon as there are enough
        if len(best) >= ENOUGH:
            break
        some = [(n, photo(n)) for n in names[i:i + 24]]
        seen = f.look([p for _, p in some])
        for question in ('kinds', 'products'):
            for (n, p), r in zip(
                some,
                f.ask(seen, *QUESTIONS[question], sizes=[p.size for _, p in some], longest=120),
            ):
                date = next((a['bbox'] for a in A[n]['ann'] if a['cls'] == 'exp'), None)
                edge = .015 * max(p.size)
                for b in r.get('bboxes', []):
                    if (
                        date
                        and inside(date, b) > .95
                        and min(b[0], b[1], p.width - b[2], p.height - b[3]) > edge
                        and max(width(b), height(b)) >= BIGGEST
                        and expiry(A[n])
                    ):
                        best[n] = max(best.get(n, b), [round(v) for v in b], key=area)
    json.dump(best, open(SAVED, 'w'))
    print(
        len(best),
        'photos show a whole pack, at least',
        BIGGEST,
        'dots long, out of',
        i,
        'looked at',
    )
    sys.exit()

packs = list(json.load(open(SAVED)).items())[:ENOUGH if job == 'date' else 24]
print(len(packs), 'packs')


def shrunk(n, long):
    b = dict(packs)[n]
    k = long / max(width(b), height(b))
    p = photo(n)
    return (
        p.resize(
            (round(p.width * k), round(p.height * k)), Image.LANCZOS
        ).filter(ImageFilter.GaussianBlur(BLUR)),
        k,
    )


for long in sizes:
    right = wrong = 0
    if job == 'date':
        strips = []
        for n, b in packs:
            p, k = shrunk(n, long)
            d = next(a['bbox'] for a in A[n]['ann'] if a['cls'] == 'exp')
            strips += [_strip(p, [v * k for v in d], room)[0] for room in (.6, 1.5)]
        for i, lines in enumerate(f.read(f.look(strips, *STRIP))):
            got = (
                {d for x in read_dates(lines[0][0], TODAY)[0] for d in x['ways']}
                if lines
                else set()
            )
            true = expiry(A[packs[i // 2][0]])
            right += true in got
            wrong += bool(got) and true not in got
        total = len(strips)
    else:
        total = len(packs)
        for i in range(0, total, TOGETHER):
            cuts = []
            for n, b in packs[i:i + TOGETHER]:
                p, k = shrunk(n, long)
                room = .015 * long
                cuts.append(
                    p.crop((
                        round(max(0, b[0] * k - room)),
                        round(max(0, b[1] * k - room)),
                        round(min(p.width, b[2] * k + room)),
                        round(min(p.height, b[3] * k + room)),
                    ))
                )
            for (n, _), spots in zip(packs[i:i + TOGETHER], read_packs(f, cuts, TODAY)):
                got = decide(spots, TODAY)
                told = got['state'] in ('out', 'fine')
                true = expiry(A[n])
                right += told and got['date'] == true
                wrong += told and got['date'] != true
                if told and got['date'] != true:
                    print(
                        '   misread:',
                        n,
                        'true',
                        true,
                        'read',
                        got['date'],
                        'SHOWN GREEN BUT OUT OF DATE'
                        if got['state'] == 'fine' and true < TODAY
                        else '',
                    )
    print(
        f'pack {long} dots long: right {right} of {total} ({right / total:.0%}), wrong date '
        f'{wrong}, not read {total - right - wrong}',
        flush=True,
    )
