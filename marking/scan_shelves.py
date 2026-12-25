"""Scan several practice shelves in one go. The tool gets only the photo and the pretend "today".

    python marking/scan_shelves.py shelf_01 mixed_b ...     (results go to work/scans)

Florence-2 finds the packs on the ordinary processor, so the graphics chip stays free. That is
slower. Azure reads the dates.
"""

import datetime as dt
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scanner'))
from PIL import Image
from draw import draw, reasons


def on_the_processor():
    """Florence-2, without the graphics chip."""
    import torch
    from florence import Florence
    torch.backends.mps.is_available = lambda: False
    return Florence()


def scan_all(names, out=ROOT / 'work/scans'):
    from move_closer import picture
    from read_azure import Azure
    from scan import scan
    f, azure = on_the_processor(), Azure()
    out.mkdir(parents=True, exist_ok=True)
    for name in names:
        photo = Image.open(ROOT / f'work/shelves/{name}.jpg').convert('RGB')
        start = time.time()
        closer, packs = scan(f, photo, dt.date(2021, 11, 1), azure=azure)
        took = round(time.time() - start, 1)
        if closer and not packs:
            picture(photo, closer).save(out / f'{name}_closer.jpg', quality=88)
            print(name, 'the tool said: move closer')
        draw(photo, packs).save(out / f'{name}_scanned.jpg', quality=88)
        reasons(photo, packs).save(out / f'{name}_reasons.jpg', quality=90)
        json.dump(
            {'today': '2021-11-01', 'seconds': took, 'closer': closer, 'packs': packs},
            open(out / f'{name}_scanned.json', 'w'),
            default=str,
            indent=1,
        )


if __name__ == '__main__':
    scan_all(sys.argv[1:])
