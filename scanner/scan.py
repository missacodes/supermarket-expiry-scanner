"""Scan one shelf photo.

    python scanner/scan.py SHELF.jpg --today 2021-11-01 --out pictures

Florence-2 finds the packs, on this computer. Azure reads the dates, in the cloud. With --reader
florence, Florence-2 reads the dates too, and no photo leaves this computer.
It is given a photo and today's date, and nothing else. It never opens a file of answers.
If the photo was taken from too far away to read the dates, it says "Move closer" and stops. Add
--anyway to scan it all the same.
"""

import argparse
import datetime as dt
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image, ImageOps

sys.path.insert(0, str(Path(__file__).parent))
from boxes import inside
from decide import ROOM, decide
from draw import LOOK, draw, reasons
from find_packs import find_packs, first_look, mostly_milk, tidy
from move_closer import in_words, picture, times_closer, times_for_the_print
from read_azure import ONE_LOOK, Azure, read_shelf
from read_pack import TOGETHER, read_packs
from two_in_one import may_be_two

# a box that ends this close to the edge of the photo, as a part of its width or height, is cut off
EDGE = .004


def next_to(pack, packs):
    """The boxes of the other packs that may hide a part of this one. If a pack lies inside the box
    of another, it stands in front of it. Then the one behind hides nothing.
    """
    return [p['box'] for p in packs if p is not pack and inside(pack['box'], p['box']) < .7]


def close_ups(photo, found):
    """A picture of each pack, with a sliver of room round it, and where it was cut out of the
    photo. found = the packs, from find_packs().
    Each picture knows where the packs next to it are, and other things that stand in front of it,
    such as a price card. They may hide a part of a date.
    """
    out = []
    for p in found:
        b = p['box']
        room = ROOM * max(b[2] - b[0], b[3] - b[1])
        cut = (
            max(0, round(b[0] - room)),
            max(0, round(b[1] - room)),
            min(photo.width, round(b[2] + room)),
            min(photo.height, round(b[3] + room)),
        )
        picture = photo.crop(cut)
        on_it = lambda o: [o[0] - cut[0], o[1] - cut[1], o[2] - cut[0], o[3] - cut[1]]
        picture.info['beside'] = [on_it(o) for o in next_to(p, found) + p['things']]
        out.append((picture, cut))
    return out


def judged(found, cuts, read, today, **how):
    """One result for each pack, from what was read on it. how = what decide() needs to know about
    the reader.
    """
    packs = []
    for pack, (picture, cut), spots in zip(found, cuts, read):
        p = decide(spots, today, **how)
        del p['look_again']
        if p['state'] == 'fine' and (pack['two'] or may_be_two(picture)):
            p.update(
                state='not sure',
                date=None,
                why=f"{p['why']}, but there may be two packs in this box",
            )
        # from the pack's dots to the photo's dots
        p['at'] = [[a[0] + cut[0], a[1] + cut[1], a[2] + cut[0], a[3] + cut[1]] for a in p['at']]
        if p['date'] and any(inside(a, t) > .5 for a in p['at'] for t in pack['things']):
            p.update(
                state='not sure',
                date=None,
                why='The date may be on something in front of this pack',
            )
        packs.append({**pack, **p})
    return packs


def not_the_neighbours(packs):
    """Packs that touch can have boxes that overlap. A date printed in the overlap may belong to the
    pack next to it, so it never decides a colour.
    """
    for p in packs:
        if p['date'] and any(inside(a, box) > .5 for a in p['at'] for box in next_to(p, packs)):
            p.update(state='not sure', date=None, why='The date may belong to the pack next to it')
    return packs


def not_cut_off(packs, width, height):
    """A pack at the edge of the photo goes on outside it, and there may be a second date on that
    part. A box there can also go round several packs, because Florence-2 cannot see where they end.
    So it is never shown green.
    """
    for p in packs:
        left, top, right, bottom = p['box']
        whole = (
            min(left, width - right) > EDGE * width and min(top, height - bottom) > EDGE * height
        )
        if p['state'] == 'fine' and not whole:
            p.update(
                state='not sure',
                date=None,
                why=f"{p['why']}, but only a part of this pack is in the photo",
            )
    return packs


def scan(florence, photo, today, watch=None, anyway=False, azure=None):
    """Returns two things. First, how many times closer staff should stand: 0 if the photo was taken
    from close enough.
    Then one result for each pack: its box, its state, the date, the reason, and where the date was
    read.
    From too far away there are no results, because the dates are too small to read. anyway=True
    tries all the same. If only some dates are too small, there are results, and a number too.
    watch, if given, is told the boxes and the packs read so far, so progress can be shown.
    azure, if given, reads the dates. Then Florence-2 only finds the packs.
    """
    found = first_look(florence, photo)
    closer = times_closer(tidy(found, *photo.size), mostly_milk(found))
    if closer and not anyway:
        return closer, []
    found, packs = find_packs(florence, photo, found), []
    boxes = [p['box'] for p in found]
    if watch:
        watch(boxes, packs)
    cuts = close_ups(photo, found)
    # Azure reads the whole shelf at once. Florence-2 looks at a few packs at a time
    together = len(found) if azure else TOGETHER
    for i in range(0, len(found), together or 1):
        some = cuts[i:i + together]
        if azure:
            read, how = read_shelf(azure, photo, some), ONE_LOOK
        else:
            read, how = read_packs(florence, [picture for picture, _ in some], today), {}
        packs += judged(found[i:i + together], some, read, today, **how)
        if watch:
            watch(boxes, packs)
    packs = not_cut_off(not_the_neighbours(packs), *photo.size)
    return closer or times_for_the_print(packs), packs


def readable(file, folder):
    """A photo this tool can open. iPhones save photos as HEIC, so the Mac first makes a JPEG of
    those, in this folder.
    """
    if file.suffix.lower() not in ('.heic', '.heif'):
        return file
    jpeg = Path(folder) / f'{file.stem}.jpg'
    subprocess.run(
        ['sips', *'-s format jpeg -s formatOptions 95'.split(), str(file), '--out', str(jpeg)],
        check=True,
        capture_output=True,
    )
    return jpeg


def main():
    # this loads PyTorch, which takes a while. The tests do not need it
    from florence import Florence
    a = argparse.ArgumentParser()
    a.add_argument('photo', type=Path)
    a.add_argument('--today', type=dt.date.fromisoformat, default=dt.date.today())
    a.add_argument('--out', type=Path, default=Path('pictures'))
    a.add_argument('--anyway', action='store_true')
    a.add_argument('--reader', choices=['azure', 'florence'], default='azure')
    a = a.parse_args()
    azure = Azure() if a.reader == 'azure' else None
    with tempfile.TemporaryDirectory() as t:
        photo = ImageOps.exif_transpose(Image.open(readable(a.photo, t))).convert('RGB')
    florence = Florence()
    start = time.time()
    closer, packs = scan(florence, photo, a.today, anyway=a.anyway, azure=azure)
    took = time.time() - start
    a.out.mkdir(exist_ok=True)
    if closer and not packs:
        picture(photo, closer).save(a.out / f'{a.photo.stem}_closer.jpg', quality=88)
        return print(
            f'Move closer. The dates are too small to read from here. Stand {in_words(closer)}. '
            f'({took:.0f} seconds)'
        )
    if not packs:
        return print(f'No packs found in this photo. ({took:.0f} seconds)')
    draw(photo, packs).save(a.out / f'{a.photo.stem}_scanned.jpg', quality=88)
    reasons(photo, packs).save(a.out / f'{a.photo.stem}_reasons.jpg', quality=90)
    (a.out / f'{a.photo.stem}_scanned.json').write_text(
        json.dumps(
            {'today': str(a.today), 'seconds': round(took, 1), 'closer': closer, 'packs': packs},
            default=str,
            indent=1,
        )
    )
    print(f'{len(packs)} packs in {took:.0f} seconds')
    for i, p in enumerate(packs, 1):
        print(f"{i}. {LOOK[p['state']][3]:12} {p['why']}")
    if closer:
        print(f'Some dates are too small to read from here. For those, stand {in_words(closer)}.')


if __name__ == '__main__':
    main()
