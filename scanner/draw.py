"""Draw the answer on the shelf photo: a coloured box round each pack, with a tick, a cross or a
question mark.

The mark and the words say the same thing as the colour, because some people cannot tell red from
green.
"""

from PIL import Image, ImageDraw, ImageFont

WHITE, DARK = (255, 255, 255), (38, 26, 8)
LOOK = {  # state: (colour, writing, mark, what staff do)
    'fine': ((22, 135, 72), WHITE, 'tick', 'Leave it'),
    'out': ((205, 32, 44), WHITE, 'cross', 'Take it off'),
    'no date': ((255, 152, 20), DARK, 'question', 'Check it'),
    # orange too: if the tool is not sure, staff check it by hand
    'not sure': ((255, 152, 20), DARK, 'question', 'Check it'),
}
FONT = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'
CROWDED = 12  # more packs than this: marks only, because words would cover the other packs
SMOOTH = 2  # drawn at double size, then shrunk, for smooth edges


def font(size):
    return ImageFont.truetype(FONT, round(size))


def touch(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def badge(d, kind, cx, cy, r, colour, ink):
    """A round badge with the mark inside it."""
    d.ellipse(
        (cx - r, cy - r, cx + r, cy + r), fill=colour, outline=ink, width=max(2, round(r * .11))
    )
    t = max(3, round(r * .25))
    if kind == 'tick':
        d.line(
            [
                (cx - .45 * r, cy + .02 * r),
                (cx - .12 * r, cy + .36 * r),
                (cx + .48 * r, cy - .34 * r),
            ],
            fill=ink,
            width=t,
            joint='curve',
        )
    if kind == 'cross':
        for s in (1, -1):
            d.line(
                [(cx - .36 * r, cy - s * .36 * r), (cx + .36 * r, cy + s * .36 * r)],
                fill=ink,
                width=t,
            )
    if kind == 'question':
        d.text((cx, cy), '?', fill=ink, font=font(r * 1.5), anchor='mm')


def words(p):
    second = (
        f"{p['date'].day} {p['date']:%b %Y}"
        if p.get('date')
        else {'no date': 'No date seen', 'not sure': 'Date unclear'}[p['state']]
    )
    return LOOK[p['state']][3], second


def draw(photo, packs):
    """packs = [{'box', 'state', 'date', ...}]. Returns a new picture; the photo itself is not
    changed.
    """
    layer = Image.new('RGBA', (photo.width * SMOOTH, photo.height * SMOOTH), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    u = max(layer.size) / 1000  # one thousandth of the picture, so it looks right at any size
    crowded = len(packs) > CROWDED
    # thinner boxes and smaller marks on a full shelf
    room, line, corner, most = (.5, 1.7, 3, 10) if crowded else (3, 2.6, 6, 15)
    boxes = [[v * SMOOTH + s * room * u for v, s in zip(p['box'], (-1, -1, 1, 1))] for p in packs]
    for p, b in zip(packs, boxes):
        d.rounded_rectangle(
            b, radius=corner * u, outline=LOOK[p['state']][0], width=round(line * u)
        )
    taken = []
    for p, b in zip(packs, boxes):  # labels last, so no box crosses them
        colour, ink, kind, _ = LOOK[p['state']]
        first, second = words(p)
        others, dates = (
            [o for o in boxes if o is not b] + taken,
            [[v * SMOOTH for v in a] for a in p.get('at') or []],
        )
        # smaller if the packs stand close together, and inside the box if another pack stands on
        # top
        for where, size in () if crowded else [
            (w, s) for w in ('above', 'inside', 'low') for s in (1, .85, .72)
        ]:
            tall = 36 * u * size
            wide = (
                max(
                    d.textlength(first, font=font(13 * u * size)),
                    d.textlength(second, font=font(11.5 * u * size)),
                )
                + tall * 1.45
            )
            left = min(max((b[0] + b[2] - wide) / 2, 4 * u), layer.width - wide - 4 * u)
            top = {
                'above': b[1] - tall - 4 * u if b[1] - tall > 8 * u else b[1] + 6 * u,
                'inside': b[1] + 10 * u,
                'low': b[3] - tall - 10 * u,
            }[where]
            spot = (left, top, left + wide, top + tall)
            # never over the date itself
            if (
                not any(touch(spot, o) for o in others)
                and not (
                    where != 'above'
                    and (tall > .4 * (b[3] - b[1]) or any(touch(spot, a) for a in dates))
                )
            ):
                break
        else:  # still no room: just the mark
            r = min(most * u, .3 * (b[2] - b[0]), .4 * (b[3] - b[1]))
            high, edge = b[1] + r + (2 if crowded else 4) * u, r + 4 * u
            free = [
                (x, y)
                for y in (high, b[3] - edge)
                for x in ((b[0] + b[2]) / 2, b[0] + edge, b[2] - edge)
                if not any(touch((x - r, y - r, x + r, y + r), a) for a in dates)
            ]
            cx, cy = free[0] if free else ((b[0] + b[2]) / 2, high)  # beside the date, not on it
            badge(d, kind, cx, cy, r, colour, ink)
            taken.append((cx - r, cy - r, cx + r, cy + r))
            continue
        d.rounded_rectangle(spot, radius=tall / 2, fill=colour)
        badge(d, kind, left + tall / 2, top + tall / 2, tall * .40, colour, ink)
        d.text(
            (left + tall * 1.03, top + tall * .30),
            first,
            fill=ink,
            font=font(13 * u * size),
            anchor='lm',
        )
        d.text(
            (left + tall * 1.03, top + tall * .71),
            second,
            fill=ink,
            font=font(11.5 * u * size),
            anchor='lm',
        )
        taken.append(spot)
    return Image.alpha_composite(
        photo.convert('RGBA'), layer.resize(photo.size, Image.LANCZOS)
    ).convert('RGB')


def wrap(d, text, f, wide):
    lines = ['']
    for w in text.split():
        if lines[-1] and d.textlength(f'{lines[-1]} {w}', font=f) > wide:
            lines.append(w)
        else:
            lines[-1] = f'{lines[-1]} {w}'.strip()
    return lines


def reasons(photo, packs, across=3):
    """One card for each pack: what the tool zoomed in on, and why it chose that colour."""
    W, H, G = 720, 500, 36
    down = max(1, -(-len(packs) // across))
    page = Image.new('RGB', (G + across * (W + G), G + down * (H + G)), (240, 241, 243))
    d = ImageDraw.Draw(page)
    for i, p in enumerate(packs):
        colour, ink, kind, todo = LOOK[p['state']]
        x, y = G + (i % across) * (W + G), G + (i // across) * (H + G)
        d.rounded_rectangle((x, y, x + W, y + H), radius=22, fill='white', outline=colour, width=6)
        b = p['box']
        frames = [(b, (x + 28, y + 30, W - 56, 250))]  # nothing read: just the pack
        if p.get('at'):  # otherwise zoom in on the writing, beside the pack
            at = p['at']
            at = [
                min(q[0] for q in at),
                min(q[1] for q in at),
                max(q[2] for q in at),
                max(q[3] for q in at),
            ]
            fw, fh = 460, 250
            h = max(at[3] - at[1], (at[2] - at[0]) / 4)
            zw = max(at[2] - at[0] + 2.4 * h, (at[3] - at[1] + 1.8 * h) * fw / fh)
            zh = zw * fh / fw
            cx, cy = (at[0] + at[2]) / 2, (at[1] + at[3]) / 2
            frames = [
                (b, (x + 28, y + 30, 160, fh)),
                (
                    (cx - zw / 2, cy - zh / 2, cx + zw / 2, cy + zh / 2),
                    (x + 216, y + 30, fw + 16, fh),
                ),
            ]
        for spot, (sx, sy, sw, sh) in frames:
            c = photo.crop([round(v) for v in spot])
            k = min(sw / c.width, sh / c.height)
            c = c.resize((max(1, round(c.width * k)), max(1, round(c.height * k))), Image.LANCZOS)
            page.paste(c, (round(sx + (sw - c.width) / 2), round(sy + (sh - c.height) / 2)))
        d.rounded_rectangle((x + 28, y + 310, x + W - 28, y + 380), radius=35, fill=colour)
        badge(d, kind, x + 64, y + 345, 25, colour, ink)
        d.text((x + 104, y + 345), todo, fill=ink, font=font(34), anchor='lm')
        for j, line in enumerate(wrap(d, p['why'] + '.', font(27), W - 70)[:4]):
            d.text((x + 34, y + 400 + j * 36), line, fill=(30, 33, 40), font=font(27))
    return page
