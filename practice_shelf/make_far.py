"""A made-up photo of a big shelf, taken from too far away. The middle of it is a practice shelf
that already exists.
So we can check the whole idea: from far away the tool should say "Move closer", and from close up
it should read the dates.

    python practice_shelf/make_far.py upright_01 far_01
"""

import random
import sys
import tempfile
from PIL import Image, ImageFilter
from make_shelf import ROOT, make

PACKS = ['test_00007', 'test_00075', 'test_00664', 'test_00308', 'test_00291', 'test_00526']
PHONE, BLUR = (3024, 4032), .8  # an ordinary phone photo, held upright, and as soft as one


def make_far(middle, name, across=3, down=3, seed=5):
    order = random.Random(seed)
    w, h = PHONE[0] // across, PHONE[1] // down
    far = Image.new('RGB', (w * across, h * down))
    with tempfile.TemporaryDirectory() as t:
        for i in range(across * down):
            if i == across * down // 2:
                part = Image.open(ROOT / f'work/shelves/{middle}.jpg')
            else:
                p = order.sample(PACKS, 6)
                make([p[:3], p[3:]], None, f'{t}/part', seed=seed + i)
                part = Image.open(f'{t}/part.jpg')
            far.paste(
                part.convert('RGB').resize((w, h), Image.LANCZOS), (i % across * w, i // across * h)
            )
            print('part', i + 1, 'of', across * down, flush=True)
    far.filter(
        ImageFilter.GaussianBlur(BLUR)
    ).save(ROOT / f'work/shelves/{name}.jpg', quality=93, subsampling=0)


if __name__ == '__main__':
    make_far(*sys.argv[1:3])
