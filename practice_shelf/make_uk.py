"""Practice shelves with UK dates. The tool has never read a real UK pack, so this is a first check,
not proof.
Each pack's own date is hidden under a made-up label, printed the way UK shops do it: "USE BY 22
JAN" with no year, "DISPLAY UNTIL" above it, or 22/01/2022, with prices, weights, times and batch
codes close by. Some are printed in dots.
The plan is kept in uk.json, so the same shelves can be made again.
python practice_shelf/make_uk.py
"""

import datetime as dt
import json
import random
from pathlib import Path
from multiprocessing import Pool
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from make_shelf import make, ROOT, TODAY
from make_twenty import GAP, WIDE, width

HERE = Path(__file__).resolve().parent
FONTS = '/System/Library/Fonts/Supplemental/'
SOLID = [
    'Arial Bold.ttf',
    'Arial Narrow Bold.ttf',
    'DIN Condensed Bold.ttf',
    'Courier New Bold.ttf',
    'Arial.ttf',
]

# Letters made of dots, 5 across and 7 down, as many date printers make them. Each number is one
# column, the lowest bit is the top dot.
DOTS = {
    c: bytes.fromhex(h)
    for c, h in {
        '0': '3E4141413E',
        '1': '00427F4000',
        '2': '4261514946',
        '3': '2141454B31',
        '4': '1814127F10',
        '5': '2745454539',
        '6': '3C4A494930',
        '7': '0171090503',
        '8': '3649494936',
        '9': '064949291E',
        'A': '7E1111117E',
        'B': '7F49494936',
        'C': '3E41414122',
        'D': '7F4141221C',
        'E': '7F49494941',
        'F': '7F09090901',
        'G': '3E4149497A',
        'H': '7F0808087F',
        'I': '00417F4100',
        'J': '2040413F01',
        'K': '7F08142241',
        'L': '7F40404040',
        'M': '7F020C027F',
        'N': '7F0408107F',
        'O': '3E4141413E',
        'P': '7F09090906',
        'R': '7F09192946',
        'S': '4649494931',
        'T': '01017F0101',
        'U': '3F4040403F',
        'V': '1F2040201F',
        'W': '3F4038403F',
        'X': '6314081463',
        'Y': '0708700807',
        'Z': '6151494543',
        ':': '0036360000',
        '/': '2010080402',
        '.': '0060600000',
        '-': '0808080808',
    }.items()
}


def in_dots(text, tall, rng, k):
    """A line of writing made of dots, k times too big, as a grey picture: 255 is ink."""
    p = tall * k / 7
    im = Image.new('L', (int((6 * len(text) + 1) * p), int(8 * p)), 0)
    d = ImageDraw.Draw(im)
    r = p * rng.uniform(.40, .52)
    for i, c in enumerate(text.upper()):
        for x, column in enumerate(DOTS.get(c, b'')):
            for y in range(7):
                if column >> y & 1:
                    cx, cy = (
                        (6 * i + x + .8) * p + rng.gauss(0, .05 * p),
                        (y + .7) * p + rng.gauss(0, .05 * p),
                    )
                    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    return im


def in_print(text, tall, font, k):
    """A line of ordinary print, with capitals this many dots tall."""
    f = ImageFont.truetype(FONTS + font, 100)
    top, bottom = f.getbbox('H')[1::2]
    f = ImageFont.truetype(FONTS + font, max(8, round(100 * tall * k / (bottom - top))))
    x0, y0, x1, y1 = f.getbbox(text)
    im = Image.new('L', (x1 - x0 + 2, y1 + 2), 0)
    ImageDraw.Draw(im).text((-x0, 0), text, font=f, fill=255)
    return im.crop((0, max(0, y0 - 2), im.width, im.height))


def label(plan, rng, need, k=3):
    """The label as a picture with see-through corners, and where its date is on it. need = the
    smallest size that hides the old date.
    """
    tall, small = plan['tall'], max(14, round(plan['tall'] * .52))
    rows = []
    for kind, text in plan['lines']:
        ink = (
            in_dots(text, tall if kind == 'date' else small, rng, k)
            if plan['dots'] and kind in ('date', 'code')
            else in_print(
                text,
                {'date': tall, 'code': small}.get(kind, small),
                plan['font'] if kind == 'date' else 'Arial.ttf',
                k,
            )
        )
        rows.append((kind, ink))
    gap = int(.55 * small * k)
    pad = int(.9 * tall * k)
    w = max(max(i.width for _, i in rows) + 2 * pad, int(need[0] * k))
    h = max(sum(i.height + gap for _, i in rows) - gap + 2 * pad, int(need[1] * k))
    ink = Image.new('L', (w, h), 0)
    y = (h - sum(i.height + gap for _, i in rows) + gap) // 2
    where = []
    for kind, i in rows:
        x = pad if plan['left'] else (w - i.width) // 2
        ink.paste(i, (x, y))
        if kind == 'date':
            where.append([x, y, x + i.width, y + i.height])
        y += i.height + gap
    paper = np.array(plan['paper'], float)
    shape = Image.new('L', (w, h), 0)
    ImageDraw.Draw(shape).rounded_rectangle([0, 0, w - 1, h - 1], 5 * k, fill=255)
    a = np.asarray(ink, float)[..., None] / 255
    pic = np.dstack(
        [paper * (1 - a) + np.array(plan['ink'], float) * a, np.asarray(shape, float)]
    ).astype(np.uint8)
    turn = plan['turn']
    big = Image.fromarray(pic).rotate(turn, Image.BICUBIC, expand=True)
    W, H = big.size
    t = np.deg2rad(turn)
    spin = np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])
    boxes = []
    for x0, y0, x1, y1 in where:
        q = (
            (np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], float) - (w / 2, h / 2)) @ spin.T
            + (W / 2, H / 2)
        )
        boxes.append([*(q.min(0) / k), *(q.max(0) / k)])
    return big.resize((round(W / k), round(H / k)), Image.LANCZOS), boxes


def stick(rgba, old, plan, seed):
    """Put the label over the old date, inside the pack's own outline, in the same light as the
    pack. Returns the pack, and where the new date is.
    """
    rng = random.Random(seed)
    lab, boxes = label(plan, rng, (old[2] - old[0] + 30, old[3] - old[1] + 24))
    h, w = rgba.shape[:2]
    solid = cv2.erode((rgba[..., 3] > 250).astype(np.uint8), np.ones((9, 9)))
    solid = cv2.integral(solid)
    cx, cy = (old[0] + old[2]) / 2, (old[1] + old[3]) / 2
    best = None
    for y in range(0, h - lab.height, 6):
        for x in range(0, w - lab.width, 6):
            # it must hide the old date
            if x > old[0] or y > old[1] or x + lab.width < old[2] or y + lab.height < old[3]:
                continue
            inside = (
                (
                    solid[y + lab.height, x + lab.width]
                    - solid[y, x + lab.width]
                    - solid[y + lab.height, x]
                    + solid[y, x]
                )
                / (lab.width * lab.height)
            )
            score = (round(inside, 2), -abs(x + lab.width / 2 - cx) - abs(y + lab.height / 2 - cy))
            if best is None or score > best[0]:
                best = (score, x, y)
    if best is None or best[0][0] < .97:
        return None
    _, x, y = best
    under = rgba[y:y + lab.height, x:x + lab.width, :3].astype(float)
    light = cv2.GaussianBlur(under.max(2), (0, 0), .25 * min(lab.size))
    light = np.clip(light / max(1, np.percentile(light, 90)), .72, 1.05)[..., None]
    q = np.asarray(lab.filter(ImageFilter.GaussianBlur(plan['blur'])), float)
    a = q[..., 3:] / 255
    out = rgba.copy()
    out[y:y + lab.height, x:x + lab.width, :3] = np.clip(
        under * (1 - a) + q[..., :3] * light * a, 0, 255
    )
    return out, [[b[0] + x, b[1] + y, b[2] + x, b[3] + y] for b in boxes]


def one_label(rng):
    """Make up one label: what it says, how it is printed, and the use-by date it really has."""
    use = TODAY + dt.timedelta(days=rng.choice([-1, 0, 1] + [*range(-45, 46)]))
    d = lambda x, how: {
        '22 JAN': f'{x.day:02d} {x:%b}'.upper(),
        '22JAN': f'{x.day:02d}{x:%b}'.upper(),
        '22 JAN 22': f'{x:%d %b %y}'.upper(),
        '22/01/2022': f'{x:%d/%m/%Y}',
        '22 JAN 2022': f'{x:%d %b %Y}'.upper(),
        '22/01': f'{x:%d/%m}',
    }[how]
    how = rng.choices(
        ['22 JAN', '22JAN', '22 JAN 22', '22/01/2022', '22 JAN 2022', '22/01'],
        [56, 8, 10, 12, 8, 6],
    )[0]
    dots = rng.random() < .5
    words = rng.choice(['USE BY', 'USE BY', 'USE BY:', 'BEST BEFORE'])
    code = rng.choice([
        f'L{rng.randint(1000, 9999)} {rng.randint(0, 23):02d}:{rng.randint(0, 59):02d}',
        f'{rng.randint(0, 23):02d}:{rng.randint(0, 59):02d} '
        f'{rng.choice("ABCD")}{rng.randint(1, 9)}',
        f'{rng.choice("ABCDEFG")}{rng.randint(100, 999)}',
    ])
    lines = (
        [('date', f'{words} {d(use, how)}')]
        if rng.random() < .6 or how == '22/01'
        else [('text', words), ('date', d(use, how))]
    )
    if rng.random() < .3 and how != '22/01':
        lines.insert(
            0, ('date', f'DISPLAY UNTIL {d(use - dt.timedelta(days=rng.randint(1, 4)), how)}')
        )
    if rng.random() < .75:
        lines.append(('code', code))
    if rng.random() < .6:
        lines.append((
            'text',
            rng.choice([
                f'{rng.randint(200, 900)}g   '
                f'£{rng.randint(1, 9)}.{rng.choice(["00", "25", "50", "75"])}',
                f'0.{rng.randint(210, 980)} kg   £{rng.randint(4, 19)}.{rng.randint(10, 99)}/kg',
                '2.272 litres   4 pints',
                'Serves 2   20-25 mins',
                '4 x 125g',
            ]),
        ))
    if rng.random() < .5:
        lines.insert(
            0,
            (
                'text',
                rng.choice([
                    'KEEP REFRIGERATED',
                    'Keep below 5°C',
                    'Once opened, eat within 3 days',
                    'Suitable for home freezing',
                ]),
            ),
        )
    pale = rng.choice(
        [(247, 246, 242), (252, 252, 250), (238, 236, 228), (226, 233, 240), (250, 226, 120)]
    )
    dark = (30, 40, 110)
    return {
        'expiry': use.isoformat(),
        'lines': lines,
        'dots': dots,
        'tall': rng.randint(26, 46),
        'font': rng.choice(SOLID),
        'left': rng.random() < .5,
        'turn': round(rng.uniform(-4, 4), 1),
        'blur': round(rng.uniform(.5, 1.1), 2),
        **(
            {'paper': dark, 'ink': (246, 246, 240)}
            if rng.random() < .15
            else {'paper': pale, 'ink': rng.choice([(24, 24, 26), (24, 24, 26), (38, 44, 92)])}
        ),
    }


def fits(n, labels):
    """The first of these labels that fits on the pack, over its old date."""
    from cut_out import cut_out
    from make_shelf import answers, date_boxes, photos
    rgba, M = cut_out(n, photos(n), ROOT / 'work/masks')
    q = np.concatenate([
        cv2.perspectiveTransform(
            np.float32([[x, y] for x in b[::2] for y in b[1::2]]).reshape(-1, 1, 2), M
        ).reshape(-1, 2)
        for b in date_boxes(answers()[n + '.jpg'])
    ])
    return next((l for l in labels if stick(rgba, [*q.min(0), *q.max(0)], l, 0)), None)


def plan(widths, many=8):
    rng = random.Random(2212)
    packs = sorted(widths)
    rng.shuffle(packs)
    out = []
    while len(out) < many:
        for _ in range(4000):
            six = rng.sample(packs, 6)
            rows = [six[:3], six[3:]]
            if all(sum(widths[n] for n in r) + 4 * GAP <= WIDE for r in rows):
                break
        # a pack with no room for a label is never used
        labels = {n: fits(n, [one_label(rng) for _ in range(6)]) for n in six}
        packs = [p for p in packs if p not in six or labels[p]]
        if all(labels.values()):
            packs = [p for p in packs if p not in six]
            out.append({'name': f'uk_{len(out) + 1:02d}', 'rows': rows, 'labels': labels})
    return out


def one(a):
    i, p = a
    cv2.setNumThreads(1)

    def relabel(n, rgba, boxes):
        old = np.array(boxes)
        done = stick(
            rgba, [*old[:, :2].min(0), *old[:, 2:].max(0)], p['labels'][n], f"{p['name']}{n}"
        )
        if done is None:
            raise SystemExit(f"{p['name']}: no room for the label on {n}")
        return *done, p['labels'][n]['expiry']

    make(p['rows'], None, str(ROOT / 'work/shelves' / p['name']), seed=600 + i, relabel=relabel)
    return p['name']


if __name__ == '__main__':
    f = HERE / 'uk.json'
    with Pool(2) as pool:
        if not f.exists():
            names = sorted({
                n
                for g in ('twenty', 'fresh')
                for s in json.load(open(HERE / f'{g}.json'))
                for r in s['rows']
                for n in r
            })
            json.dump(plan(dict(zip(names, pool.map(width, names)))), open(f, 'w'), indent=1)
        print(*pool.imap_unordered(one, enumerate(json.load(open(f)), 1)))
