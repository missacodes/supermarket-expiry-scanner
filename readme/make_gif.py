"""The moving picture at the top of the README: the phone app doing one shelf, from the photo to
"done".
    python readme/make_gif.py                    makes readme/how_it_works.gif from page/index.html
It is a recording of the real page. To change what happens in it, change story.json.
To keep the file small, each frame holds only the part of the picture that changed.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image, GifImagePlugin

# EMPTY = the colour number that means "leave this dot as it was"
HERE = Path(__file__).resolve().parent
WIDE, EMPTY = 600, 255
FLAT = [(13, 21, 38), (255, 255, 255)]  # the frame round the phone, and white
# a fine, fixed pattern that hides the steps between shades
GRID = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - .47


def colours(pictures):
    """The 255 colours that suit all the pictures best."""
    dots = np.concatenate([np.asarray(p.convert('RGB'))[::3, ::3].reshape(-1, 3) for p in pictures])
    side = int(len(dots) ** .5)
    best = Image.fromarray(
        dots[:side * side].reshape(side, side, 3)
    ).quantize(EMPTY - len(FLAT), Image.Quantize.MEDIANCUT, kmeans=2)
    return np.array(
        FLAT
        + [tuple(c) for c in np.array(best.getpalette()[:3 * (EMPTY - len(FLAT))]).reshape(-1, 3)]
    )


def nearest(palette):
    """For every colour (in steps of 4): the number of the nearest one in the palette, and how far
    off it is.
    """
    v = np.arange(2, 256, 4)
    every = np.stack(np.meshgrid(v, v, v, indexing='ij'), -1).reshape(-1, 3).astype(np.int32)
    which, off = [], []
    for part in np.array_split(every, 64):
        d = ((part[:, None] - palette[None]) ** 2).sum(-1)
        which.append(d.argmin(1))
        off.append(d.min(1))
    return (
        np.concatenate(which).astype(np.uint8).reshape(64, 64, 64),
        np.concatenate(off).reshape(64, 64, 64),
    )


def numbered(picture, table):
    """The picture as colour numbers. Shades that are not in the palette are mixed from two that
    are.
    """
    a = np.asarray(picture).astype(np.int32)
    rgb, clear = a[..., :3], a[..., 3] < 128
    which, off = table
    h, w = clear.shape
    look = lambda x: tuple(np.moveaxis(x >> 2, -1, 0))
    mixed = np.clip(
        rgb + (np.tile(GRID, (h // 4 + 1, w // 4 + 1))[:h, :w, None] * 9), 0, 255
    ).astype(np.int32)
    out = np.where(off[look(rgb)] <= 14, which[look(rgb)], which[look(mixed)])
    out[clear] = EMPTY
    return out


def gif(frames, file):
    """frames = (picture, milliseconds)"""
    pictures = [p for p, _ in frames]
    palette = colours(pictures[::4])
    table = nearest(palette)
    flat = [int(v) for c in palette for v in c] + [0] * 3 * (256 - len(palette))
    screen = None
    parts = []
    for p, ms in frames:
        new = numbered(p, table)
        box = (0, 0, p.width, p.height)
        part = new
        if screen is not None:
            moved = new != screen
            if not moved.any():
                parts[-1][2] += ms
                continue
            ys, xs = np.where(moved.any(1))[0], np.where(moved.any(0))[0]
            box = (xs[0], ys[0], xs[-1] + 1, ys[-1] + 1)
            part = np.where(moved, new, EMPTY)[box[1]:box[3], box[0]:box[2]]
        screen = new
        parts.append([part, box, ms])
    first = Image.fromarray(parts[0][0])
    first.putpalette(flat)
    with open(file, 'wb') as f:
        for b in GifImagePlugin.getheader(first, info={'loop': 0, 'version': b'89a'})[0]:
            f.write(b)
        for part, box, ms in parts:
            im = Image.fromarray(part)
            im.putpalette(flat)
            im.encoderinfo = {}
            for b in GifImagePlugin.getdata(
                im, (int(box[0]), int(box[1])), transparency=EMPTY, duration=ms, disposal=1
            ):
                f.write(b)
        f.write(b';')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as t:
        # give a folder to pack a recording that was made before
        folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(t)
        if len(sys.argv) < 2:
            subprocess.run(
                [
                    'swift',
                    HERE / 'record.swift',
                    HERE.parent / 'page/index.html',
                    HERE / 'story.json',
                    folder,
                ],
                check=True,
                timeout=110,
            )
        frames = []
        for name, ms in json.load(open(folder / 'frames.json')):
            p = Image.open(folder / name).convert('RGBA')
            frames.append((p.resize((WIDE, round(p.height * WIDE / p.width)), Image.LANCZOS), ms))
    gif(frames, HERE / 'how_it_works.gif')
    size = (HERE / 'how_it_works.gif').stat().st_size / 1e6
    print(
        f'readme/how_it_works.gif, {len(frames)} frames, {sum(m for _, m in frames) / 1000:.0f} '
        f'seconds, {size:.1f} MB'
    )
