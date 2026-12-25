"""Did a finger stay on a cut-out? Where the cut line runs THROUGH skin, the colour is the same just
inside and just outside the line.
Finds those places on every pack and draws the photo round each one, with the cut line on it, on
sheets to look at by eye.
Brown card and orange print get drawn too, and are fine. Trim a real finger with a "fingers" outline
in traces.json (in photo dots; see the ruler on each picture).

    python practice_shelf/look_at_edges.py [PACKS]     the practice packs             ->
            work/show/edges_1.jpg, edges_2.jpg ...
    python practice_shelf/look_at_edges.py --final     the packs of the final test    ->
            work/show/edges_final_1.jpg ...
    add --round                                        the whole edge of every pack, rolled out
    flat, for a last look -> work/show/edges_round_1.jpg ...
"""

import json
import sys
from multiprocessing import Pool
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageOps
from cut_out import TRACES, cut_out
from make_shelf import photos, ROOT

# size of a picture; how alike the two sides are; the shortest run worth a look, in dots
HERE = Path(__file__).resolve().parent
CELL, SAME, LONG = 330, 16, 9


def skin(rgb):
    """Could this be skin? Wide on purpose: it is better to look at one pack too many."""
    p = np.uint8(np.clip(rgb, 0, 255)).reshape(-1, 1, 3)
    _, red, blue = cv2.cvtColor(p, cv2.COLOR_RGB2YCrCb).reshape(-1, 3).astype(int).T
    hue, strong, light = cv2.cvtColor(p, cv2.COLOR_RGB2HSV).reshape(-1, 3).astype(int).T
    return (red > 136) & (red < 176) & (blue > 92) & (blue < 129) & (light > 55) & (
        (hue < 20) | (hue > 166)
    ) & (strong > 28) & (strong < 185)


def places(name):
    """[(how long, name, picture)] for every place where the cut line runs through something the
    colour of skin.
    """
    cv2.setNumThreads(1)
    cut, M = cut_out(name, photos(name), ROOT / 'work/masks')
    photo = np.asarray(
        ImageOps.exif_transpose(Image.open(photos(name) / f'{name}.jpg')).convert('RGB')
    )
    h, w = photo.shape[:2]
    solid = cv2.warpPerspective(cut[..., 3], np.linalg.inv(M), (w, h)) > 127
    lines, _ = cv2.findContours(solid.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    line = max(lines, key=len).reshape(-1, 2).astype(np.float32)
    soft = cv2.GaussianBlur(photo, (0, 0), 1.2).astype(np.float32)
    lab = cv2.cvtColor(np.uint8(soft), cv2.COLOR_RGB2LAB).astype(np.float32)
    step = max(1, round(np.sqrt(solid.sum()) / 400))
    k = 6
    along = np.roll(line, -k, 0) - np.roll(line, k, 0)
    across = (
        np.stack([along[:, 1], -along[:, 0]], 1)
        / np.maximum(np.linalg.norm(along, axis=1, keepdims=True), 1e-3)
    )

    def at(im, far):
        p = line + across * far
        return cv2.remap(
            im,
            p[:, 0].reshape(-1, 1),
            p[:, 1].reshape(-1, 1),
            cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_REPLICATE,
        ).reshape(-1, 3)

    out = (
        1
        if cv2.remap(
            solid.astype(np.float32),
            *[(line + across * 4)[:, i].reshape(-1, 1) for i in (0, 1)],
            cv2.INTER_LINEAR,
        ).mean()
        < .5
        else -1
    )
    hit = np.zeros(len(line), bool)
    # not where the photo itself ends
    room = (line[:, 0] > 8) & (line[:, 1] > 8) & (line[:, 0] < w - 9) & (line[:, 1] < h - 9)
    for inside, outside in ((3, 4), (5, 5)):
        i, o = -out * inside * step, out * outside * step
        hit |= (
            room
            & skin(at(soft, i))
            & skin(at(soft, o))
            & (np.linalg.norm(at(lab, i) - at(lab, o), axis=1) < SAME)
        )
    hit = cv2.morphologyEx(
        np.tile(hit, 3).astype(np.uint8).reshape(-1, 1), cv2.MORPH_CLOSE, np.ones((13, 1), np.uint8)
    ).ravel()[len(line):2 * len(line)]
    many, which = cv2.connectedComponents(hit.reshape(-1, 1))
    which = which.ravel()
    found = []
    for r in range(1, many):
        p = line[which == r]
        if len(p) < LONG * step:
            continue
        (x0, y0), (x1, y1) = p.min(0), p.max(0)
        half = max(28 * step, .62 * max(x1 - x0, y1 - y0))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        X0, Y0, X1, Y1 = (
            int(max(0, cx - half)),
            int(max(0, cy - half)),
            int(min(w, cx + half)),
            int(min(h, cy + half)),
        )
        z = (CELL - 24) / max(X1 - X0, Y1 - Y0)
        im = Image.fromarray(
            photo[Y0:Y1, X0:X1]
        ).resize((max(1, round((X1 - X0) * z)), max(1, round((Y1 - Y0) * z))), Image.BICUBIC)
        d = ImageDraw.Draw(im)
        near = lambda q: [tuple(v) for v in (q - (X0, Y0) + .5) * z]
        for l in lines:
            d.line(near(l.reshape(-1, 2)), fill=(0, 255, 255))
        for a, b in zip(p[:-1], p[1:]):
            if abs(a - b).max() < 3:
                d.line(near(np.stack([a, b])), fill=(255, 0, 255), width=2)
        s = next(v for v in (10, 20, 50, 100, 200, 500) if (X1 - X0) / v <= 7)
        for v in range(-(-X0 // s) * s, X1, s):
            d.line(((v - X0) * z, 0, (v - X0) * z, 7), fill='yellow')
            d.text(
                ((v - X0) * z + 2, 5),
                str(v),
                fill='yellow',
                stroke_width=2,
                stroke_fill='black',
                font_size=12,
            )
        for v in range(-(-Y0 // s) * s, Y1, s):
            d.line((0, (v - Y0) * z, 7, (v - Y0) * z), fill='yellow')
            d.text(
                (9, (v - Y0) * z - 7),
                str(v),
                fill='yellow',
                stroke_width=2,
                stroke_fill='black',
                font_size=12,
            )
        found.append((len(p) / step, name, im))
    return sorted(found, key=lambda f: -f[0])[:4]


def rolled(name):
    """The whole edge of a pack, rolled out flat: above the line in the middle is what was cut away,
    below it is what stays.
    """
    cv2.setNumThreads(1)
    cut, M = cut_out(name, photos(name), ROOT / 'work/masks')
    photo = np.asarray(
        ImageOps.exif_transpose(Image.open(photos(name) / f'{name}.jpg')).convert('RGB')
    )
    h, w = photo.shape[:2]
    solid = (cv2.warpPerspective(cut[..., 3], np.linalg.inv(M), (w, h)) > 127).astype(np.uint8)
    lines, _ = cv2.findContours(solid, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    line = max(lines, key=len).reshape(-1, 2).astype(np.float32)
    go = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[line, line[:1]], axis=0), axis=1))]
    step = max(1, np.sqrt(solid.sum()) / 420) / 1.6
    at = np.arange(0, go[-1], step)
    loop = np.r_[line, line[:1]]
    p = np.stack([np.interp(at, go, loop[:, i]) for i in (0, 1)], 1)
    # a smooth line, so the strip does not shake
    bell = np.exp(-(np.arange(-15, 16) / 5) ** 2 / 2)
    p = np.stack(
        [
            np.convolve(np.r_[p[-15:, i], p[:, i], p[:15, i]], bell / bell.sum(), 'valid')
            for i in (0, 1)
        ],
        1,
    ).astype(np.float32)
    along = np.roll(p, -4, 0) - np.roll(p, 4, 0)
    across = (
        np.stack([along[:, 1], -along[:, 0]], 1)
        / np.maximum(np.linalg.norm(along, axis=1, keepdims=True), 1e-3)
    )
    probe = np.clip(np.round(p + across * 5).astype(int), 0, [w - 1, h - 1])
    # always point into the pack
    if solid[probe[:, 1], probe[:, 0]].mean() < .5:
        across = -across
    far = np.arange(-22, 23) * step
    X, Y = [(p[:, i][None] + across[:, i][None] * far[:, None]).astype(np.float32) for i in (0, 1)]
    strip = cv2.remap(
        photo, X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 0, 255)
    )
    return name, strip, p


def all_round(names, label):
    """Every edge of every pack, rolled out, one after the other. The numbers are places in the
    photo, so a finger can be found and trimmed.
    """
    wide, high, row, rows = 1890, 45, 61, 30
    sheet, x, y, n = Image.new('RGB', (wide, row * rows), 'white'), 0, 0, 0
    at = ROOT / 'work/show'
    with Pool(3) as pool:
        for name, strip, p in pool.imap(rolled, names):
            s = 0
            while s < strip.shape[1]:
                many = min(wide - x, strip.shape[1] - s)
                if many < 60 and x:
                    x, y = 0, y + 1
                    many = min(wide, strip.shape[1] - s)
                if y == rows:
                    n += 1
                    sheet.save(at / f'edges_{label}round_{n}.jpg', quality=90)
                    sheet, x, y = Image.new('RGB', (wide, row * rows), 'white'), 0, 0
                    many = min(wide, strip.shape[1] - s)
                d = ImageDraw.Draw(sheet)
                sheet.paste(Image.fromarray(strip[:, s:s + many]), (x, y * row + 14))
                for v in range(0, many, 14):
                    d.line(
                        (x + v, y * row + 14 + high // 2, x + v + 1, y * row + 14 + high // 2),
                        fill=(0, 255, 255),
                    )
                for v in range(-s % 150, many, 150):
                    d.text(
                        (x + v + 2, y * row + 1),
                        (name[5:] + ': ' if s + v == 0 else '') + '{:.0f},{:.0f}'.format(*p[s + v]),
                        fill='red' if s + v == 0 else 'black',
                        font_size=11,
                    )
                    d.line(
                        (x + v, y * row + 3, x + v, y * row + 14),
                        fill='red' if s + v == 0 else 'gray',
                    )
                s += many
                x += many
                if x >= wide - 1:
                    x, y = 0, y + 1
    if x or y:
        n += 1
        sheet.save(at / f'edges_{label}round_{n}.jpg', quality=90)
    print(len(names), 'packs, the whole edge of each, on', n, 'sheets in work/show')


if __name__ == '__main__':
    final = '--final' in sys.argv
    picked = [f'test_{v.zfill(5)}' for v in sys.argv[1:] if v.isdigit()]
    names = picked or sorted(json.load(open(HERE / 'traces_final.json')) if final else TRACES)
    if '--round' in sys.argv:
        all_round(names, 'final_' if final else '')
        sys.exit()
    with Pool(3) as pool:
        found = sorted(
            (f for some in pool.imap_unordered(places, names) for f in some), key=lambda f: -f[0]
        )
    at = ROOT / 'work/show'
    at.mkdir(parents=True, exist_ok=True)
    across, down = 6, 5
    for s in range(0, len(found), across * down):
        sheet = Image.new('RGB', (across * CELL, down * CELL), 'white')
        d = ImageDraw.Draw(sheet)
        for i, (long, name, im) in enumerate(found[s:s + across * down]):
            sheet.paste(im, (i % across * CELL, i // across * CELL))
            d.text(
                (i % across * CELL + 3, i // across * CELL + CELL - 22),
                f'{name[5:]}  ({long:.0f})',
                fill='red',
                font_size=17,
            )
        sheet.save(
            at / f"edges{'_final' if final else ''}_{s // (across * down) + 1}.jpg", quality=90
        )
    print(
        len(names),
        'packs,',
        len(found),
        'places to look at, on',
        -(-len(found) // (across * down)),
        'sheets in work/show',
    )
