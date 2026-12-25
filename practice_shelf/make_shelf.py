"""Stand cut-out packs on two plain shelves, three on each, in an upright picture like a phone
photo.
The shelves are made up; the packs are from real photos.
Saves the picture, and separately (in the private work folder) the right answers for marking.
"""

import datetime as dt
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from cut_out import cut_out
from right_answer import expiry, date_boxes

ROOT = Path(__file__).resolve().parents[1]
PR, LOCKED = ROOT / 'work/practice', ROOT / 'work/final'


# each photo is in one half only
def photos(name):
    return next(h / 'photos' for h in (PR, LOCKED) if (h / 'photos' / f'{name}.jpg').exists())


def answers():
    return {
        n: a
        for h in (PR, LOCKED)
        if (h / 'answers.json').exists()
        for n, a in json.load(open(h / 'answers.json')).items()
    }


TINT = np.array([1., .995, .985])


def bay(W, H, boards, rng):
    """An empty bay: a plain wall and one board for each shelf. boards = [(floor, front, bottom of
    the front edge)].
    """
    x = np.linspace(-1, 1, W)[None]
    yy = np.arange(H)[:, None]
    pic = np.zeros((H, W, 3))
    top = 0
    for floor, front, end in boards:
        back = floor - 150  # where the wall meets the board
        y = (yy - top) / (back - top)
        wall = 226 - 22 * np.clip(y, 0, 1) ** 2 - 14 * x ** 2
        # shade under the board above
        wall = wall * (
            1
            - (.30 if top else .06) * np.exp(-np.clip(yy - top, 0, None) / (260. if top else 500.))
        )
        t = np.clip((yy - back) / (front - back), 0, 1)
        board = 236 + 10 * t - 12 * x ** 2
        edge = 214 - 26 * np.clip((yy - front) / max(1, end - front), 0, 1) - 10 * x ** 2
        part = np.where(yy >= front, edge, np.where(yy >= back, board, wall))
        part = (
            part
            * (1 - .22 * np.exp(-np.abs(yy - back) / 26.))
            * (1 - .18 * np.exp(-np.abs(yy - front) / 5.))
        )
        here = ((yy >= top) & (yy < end))[..., 0]
        pic[here] = part[here][..., None] * TINT
        top = end
    return pic


def sticker(rgba, box, rng):
    """Cover a date with a blank yellow sticker."""
    x0, y0, x1, y1 = box
    px, py = 26, 20
    w, h = int(x1 - x0 + 2 * px), int(y1 - y0 + 2 * py)
    k = 3
    s = Image.new('RGBA', ((w + 40) * k, (h + 40) * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    d.rounded_rectangle(
        [20 * k, 20 * k, (20 + w) * k, (20 + h) * k], 7 * k, fill=(250, 211, 58, 255)
    )
    s = s.rotate(float(rng.uniform(-3, 3)), Image.BICUBIC).resize((w + 40, h + 40), Image.LANCZOS)
    sh = Image.new('RGBA', s.size, (0, 0, 0, 0))
    sh.putalpha(s.getchannel('A').filter(ImageFilter.GaussianBlur(4)).point(lambda v: int(v * .45)))
    im = Image.fromarray(rgba)
    a = im.getchannel('A')
    at = (int(x0 - px - 20), int(y0 - py - 20))
    layer = Image.new('RGBA', im.size, (0, 0, 0, 0))
    layer.paste(sh, (at[0] + 3, at[1] + 4))
    im.alpha_composite(layer)
    layer = Image.new('RGBA', im.size, (0, 0, 0, 0))
    layer.paste(s, at)
    im.alpha_composite(layer)
    im.putalpha(a)
    return np.asarray(im)


FOOD = [
    'Semi skimmed milk', 'Whole milk', 'Orange juice', 'Cooked ham', 'Houmous', 'Cheese pizza',
    'Chicken curry', 'Natural yoghurt', 'Coleslaw', 'Salted butter',
]


def price_label(rng, w=560, h=124):
    """A made-up price label, like the ones on the edge of a shop shelf. Its numbers are not dates.
    """
    from PIL import ImageFont
    f = lambda size, bold=False: ImageFont.truetype(
        f"/System/Library/Fonts/Supplemental/Arial{' Bold' if bold else ''}.ttf", size
    )
    k = 2
    s = Image.new('RGB', (w * k, h * k), (255, 221, 0) if rng.random() < .4 else (250, 250, 248))
    d = ImageDraw.Draw(s)
    price = f'£{rng.integers(1, 7)}.{rng.choice([25, 50, 75, 95, 10, 12])}'
    d.text((14 * k, 8 * k), str(rng.choice(FOOD)), font=f(30 * k, True), fill=(20, 20, 20))
    d.text(
        (14 * k, 46 * k),
        f'{rng.integers(2, 9) * 100}g   {rng.integers(10, 99)}.{rng.integers(1, 9)}p per 100g',
        font=f(20 * k),
        fill=(40, 40, 40),
    )
    d.text(
        (14 * k, 78 * k),
        f'{rng.integers(10000, 99999)} {rng.integers(100, 999)}',
        font=f(16 * k),
        fill=(60, 60, 60),
    )
    d.text((w * k - 14 * k, h * k / 2), price, font=f(76 * k, True), fill=(20, 20, 20), anchor='rm')
    return np.asarray(s.resize((w, h), Image.LANCZOS)).astype(np.float64)


TODAY = dt.date(2021, 11, 1)  # the pretend "today" of the practice shelves


def make(rows, covered, out, W=3750, H=5000, seed=1, crowded=False, relabel=None):
    """rows = the packs on each shelf, top shelf first. covered = the pack whose dates are hidden.
    crowded = the packs stand against each other, as in a shop, with price labels under them.
    relabel = a way to put another date on a pack.
    """
    rng = np.random.default_rng(seed)
    A = answers()
    each = H / len(rows)
    boards = [
        (
            int(each * (i + 1) - 370),
            int(each * (i + 1) - 240),
            int(each * (i + 1) - 100) if i + 1 < len(rows) else H,
        )
        for i in range(len(rows))
    ]
    pic = bay(W, H, boards, rng)
    truth = []
    for shelf, (names, (floor, front, _)) in enumerate(zip(rows, boards), 1):
        cuts, dates = [], {}
        for n in names:
            rgba, M = cut_out(n, photos(n), ROOT / 'work/masks')
            boxes = []
            for b in date_boxes(A[n + '.jpg']):
                q = cv2.perspectiveTransform(
                    np.float32(
                        [[b[0], b[1]], [b[2], b[1]], [b[2], b[3]], [b[0], b[3]]]
                    ).reshape(-1, 1, 2),
                    M,
                ).reshape(-1, 2)
                boxes.append([*q.min(0), *q.max(0)])
            if n == covered:
                bs = np.array(boxes)
                rgba = sticker(rgba, [*bs[:, :2].min(0), *bs[:, 2:].max(0)], rng)
            dates[n] = expiry(A[n + '.jpg'], TODAY).isoformat()
            if relabel:
                rgba, boxes, dates[n] = relabel(n, rgba, boxes)
            cuts.append((n, rgba, boxes))
        gap = (W - sum(c[1].shape[1] for c in cuts)) / (len(cuts) + 1)
        assert gap > 30, 'packs do not fit'
        assert max(c[1].shape[0] for c in cuts) < floor - (
            boards[shelf - 2][2] if shelf > 1 else 0
        ) - 60, 'a pack is too tall for its shelf'
        if crowded:
            gap = 8
            x = (W - sum(c[1].shape[1] for c in cuts) - 2 * gap) / 2
        else:
            x = gap
        for n, rgba, boxes in cuts:
            h, w = rgba.shape[:2]
            X, Y = int(x + rng.uniform(-.25, .25) * gap), floor - h + int(rng.integers(-6, 7))
            a = rgba[..., 3].astype(np.float32) / 255
            # soft shadow on the wall
            cast = np.zeros((H, W), np.float32)
            cast[Y:Y + h, X:X + w] = a
            wall_sh = cv2.GaussianBlur(np.roll(cast, (14, 26), (0, 1)), (0, 0), 26) * .30
            wall_sh[floor - 150:] *= .55
            wall_sh[front:] = 0
            foot = np.zeros((H, W), np.float32)
            xs = np.where(a[int(h * .97):].max(0) > .5)[0]
            l, r = X + xs.min(), X + xs.max()
            cv2.ellipse(
                foot, (int((l + r) / 2), Y + h - 4), (int((r - l) / 2 * 1.02), 17), 0, 0, 360, 1, -1
            )
            foot = cv2.GaussianBlur(foot, (0, 0), 9) * .62
            pic *= (1 - np.maximum(wall_sh, foot))[..., None]
            aa = a[..., None]
            pic[Y:Y + h, X:X + w] = pic[Y:Y + h, X:X + w] * (1 - aa) + rgba[..., :3] * aa
            truth.append({
                'pack': n,
                'shelf': shelf,
                'expiry': dates[n],
                'dates_covered': n == covered,
                'box': [X, Y, X + w, Y + h],
                'date_boxes': [
                    [round(float(v) + (X, Y)[i % 2]) for i, v in enumerate(b)] for b in boxes
                ],
            })
            if (
                crowded
                and (not truth[:-1] or truth[-2]['pack'] != n or truth[-2]['shelf'] != shelf)
            ):
                label = price_label(rng)
                lx = int(np.clip(X + w / 2 - label.shape[1] / 2, 0, W - label.shape[1]))
                pic[front + 8:front + 8 + label.shape[0], lx:lx + label.shape[1]] = label
            x += w + gap
    pic += rng.normal(0, 1.3, (H, W, 1))  # a little camera grain
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(
        np.clip(pic, 0, 255).astype(np.uint8)
    ).save(f'{out}.jpg', quality=93, subsampling=0)
    json.dump(truth, open(f'{out}.answers.json', 'w'), indent=1)
    return truth


if __name__ == '__main__':
    t = make(
        [['test_00007', 'test_00075', 'test_00664'], ['test_00308', 'test_00291', 'test_00526']],
        'test_00291',
        str(ROOT / 'work/shelves/upright_01'),
    )
    for r in t:
        print(r['pack'], r['box'])
