"""Tell staff to move closer, when the packs in the photo look too small for their dates to be read.

The tool cannot see a date that is too small. But it can see how big the packs look, and mostly that
is enough to know. Milk needs a closer photo than other food, because it prints its date smaller.
If some print was still too small once the packs were read, staff are told that too.
"""

from PIL import Image, ImageDraw

from decide import CLEAR, tall
from draw import SMOOTH, font
from find_packs import height, middle, width

NEAR = 800  # a typical pack must look at least this many dots long (tested in marking/how_near.py)
# ask for more than that, so the next photo is safely close enough. About two shelves then fill it
AIM = 1100
# the same for a milk shelf (tested in marking/how_near_milk.py). Two rows of bottles then just fit
NEAR_MILK, AIM_MILK = 1175, 1400
BLUE, NIGHT, WHITE, SOFT = (28, 126, 232), (16, 20, 27), (255, 255, 255), (200, 208, 217)


def times_closer(packs, milk=False):
    """How many times closer to stand. 0 means the photo is close enough. milk = it is a milk shelf.
    """
    near, aim = (NEAR_MILK, AIM_MILK) if milk else (NEAR, AIM)
    long = middle([max(width(b), height(b)) for b in packs]) if packs else 0
    return aim / long if 0 < long < near else 0


def times_for_the_print(packs):
    """The same question, once the packs were read. How many times closer must staff stand to read
    the dates that were too small? 0 if there were none.
    """
    small = [max(map(tall, p['at'])) for p in packs if p.get('small') and p['at']]
    return 1.25 * CLEAR / middle(small) if small else 0


def in_words(times):
    n = round(times)
    if times < 1.6:
        return 'a little closer'
    return {
        2: 'about twice as close', 3: 'about three times as close', 4: 'about four times as close'
    }.get(n, 'much closer')


def picture(photo, times):
    """The photo with a frame on it, and a message underneath. Standing that much closer, the frame
    fills the next photo.
    """
    # one thousandth of the width, at double size
    w, h = photo.size
    u = w / 1000 * SMOOTH
    x, y = w * (1 - 1 / times) / 2, h * (1 - 1 / times) / 2
    frame = [round(v) for v in (x, y, w - x, h - y)]
    page = Image.new('RGB', (w, h + round(.27 * w)), NIGHT)
    # dark outside the frame, clear inside it
    page.paste(Image.blend(photo, Image.new('RGB', photo.size, NIGHT), .58), (0, 0))
    page.paste(photo.crop(frame), frame[:2])
    layer = Image.new('RGBA', (page.width * SMOOTH, page.height * SMOOTH), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    def line(points, wide, colour):
        d.line(points, fill=colour, width=round(wide), joint='curve')
        for px, py in (points[0], points[-1]):
            d.ellipse((px - wide / 2, py - wide / 2, px + wide / 2, py + wide / 2), fill=colour)

    a, b, c, e = [v * SMOOTH for v in frame]
    arm = .16 * min(c - a, e - b)
    for colour, wide in ((BLUE, 17 * u), (WHITE, 9 * u)):  # the four corners of the frame
        for px, py, sx, sy in ((a, b, 1, 1), (c, b, -1, 1), (a, e, 1, -1), (c, e, -1, -1)):
            line([(px + sx * arm, py), (px, py), (px, py + sy * arm)], wide, colour)

    # an arrow going towards a shelf
    top, r = h * SMOOTH, 74 * u
    cx, cy = 122 * u, top + 135 * u
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=BLUE)
    line([(cx - 42 * u, cy), (cx + 8 * u, cy)], 11 * u, WHITE)
    line([(cx - 12 * u, cy - 21 * u), (cx + 9 * u, cy), (cx - 12 * u, cy + 21 * u)], 11 * u, WHITE)
    line([(cx + 35 * u, cy - 36 * u), (cx + 35 * u, cy + 36 * u)], 11 * u, WHITE)
    d.text((232 * u, top + 68 * u), 'Move closer', fill=WHITE, font=font(62 * u), anchor='lm')
    d.text(
        (232 * u, top + 138 * u),
        'The dates are too small to read from here.',
        fill=SOFT,
        font=font(32 * u),
        anchor='lm',
    )
    d.text(
        (232 * u, top + 186 * u),
        f'Stand {in_words(times)},',
        fill=SOFT,
        font=font(32 * u),
        anchor='lm',
    )
    d.text(
        (232 * u, top + 226 * u),
        'so this frame fills your photo.',
        fill=SOFT,
        font=font(32 * u),
        anchor='lm',
    )
    return Image.alpha_composite(
        page.convert('RGBA'), layer.resize(page.size, Image.LANCZOS)
    ).convert('RGB')
