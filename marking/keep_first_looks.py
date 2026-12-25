"""Keep what Florence-2 sees first on some shelves, as numbers only, for tests/test_first_looks.py.

    python marking/keep_first_looks.py real_1_mands real_2_tesco real_3_wellcome fresh_15 crowd_20

Do this again if a question in scanner/find_packs.py changes. Florence-2 is only asked what it was
never asked before.
These five were picked from 100 shelves. The box finder was broken on purpose in 315 small ways.
Every break that costs a pack its box on any of those shelves shows on one of these five, or in
tests/test_find_packs.py.
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scanner'))
from boxes import same
from find_packs import first_look, look_closer, tidy
from remember import Remembering


def right_boxes(photo):
    """Where the packs really are: drawn by the script that made the shelf, or by eye."""
    by_eye = json.load(open(ROOT / 'work/real/by_eye.json'))
    if photo.stem in by_eye:
        return [p['box'] for p in by_eye[photo.stem]]
    return [p['box'] for p in json.load(open(photo.with_suffix('.answers.json')))]


def keep(names, florence):
    out = {}
    for name in names:
        file = next((ROOT / 'work').glob(f'*/{name}.jpg'))
        photo = ImageOps.exif_transpose(Image.open(file)).convert('RGB')
        found, packs = look_closer(florence, photo, first_look(florence, photo)), right_boxes(file)
        seen = defaultdict(list)
        for question, part, box in found:
            seen[question, tuple(part)].append(box)
        boxes = tidy(found, *photo.size)
        out[name] = {
            'size': photo.size,
            'good': sum(any(same(b, p) >= .7 for b in boxes) for p in packs),
            'boxes': len(boxes),
            'packs': packs,
            'seen': [[question, part, b] for (question, part), b in seen.items()],
        }
        print(name, out[name]['good'], 'of', len(packs), 'packs have a good box')
    lines = [f'{json.dumps(n)}: {json.dumps(s, separators=(",", ":"))}' for n, s in out.items()]
    (ROOT / 'tests/first_looks.json').write_text('{\n' + ',\n'.join(lines) + '\n}\n')


if __name__ == '__main__':
    memory = Remembering(ROOT / 'work/scans/memory.pkl')
    keep(sys.argv[1:], memory)
    memory.save()
