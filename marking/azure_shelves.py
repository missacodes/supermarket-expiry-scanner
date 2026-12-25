"""Can Azure read a whole shelf from one picture, or does each pack need its own? One picture for
six packs costs a sixth as much.
The boxes come from the tool's own scan, never from the answers. After the reading, everything goes
through the same steps as in scan.py, and mark_shelf.py marks both ways.

    python marking/azure_shelves.py fresh_01 fresh_02 ...      (7 of the free pictures for each
            shelf)
    python marking/mark_shelf.py --scans work/scans/azure_whole fresh_01 fresh_02 ...
    python marking/mark_shelf.py --scans work/scans/azure_packs fresh_01 fresh_02 ...
"""

import datetime as dt
import json
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scanner'))
from read_azure import ONE_LOOK, Azure, on_the_pack
from scan import close_ups, judged, not_cut_off, not_the_neighbours


def both_ways(azure, photo, found, today):
    """The results from one picture of the whole shelf, and from one picture of each pack. Also how
    many seconds each took. found = the packs, from the tool's own scan.
    """
    cuts = close_ups(photo, found)
    shelf = azure.read(photo)
    one = [azure.read(picture) for picture, _ in cuts]
    ways = {
        'azure_whole': (
            [on_the_pack(shelf, photo.width, picture, cut, whole=True) for picture, cut in cuts],
            shelf['seconds'],
        ),
        'azure_packs': (
            [
                on_the_pack(r, picture.width, picture, (0, 0, *picture.size))
                for r, (picture, _) in zip(one, cuts)
            ],
            sum(r['seconds'] for r in one),
        ),
    }
    return {
        way: (
            not_cut_off(
                not_the_neighbours(
                    judged(found, cuts, spots, today, **ONE_LOOK)
                ),
                *photo.size,
            ),
            took,
        )
        for way, (spots, took) in ways.items()
    }


def main(names, azure):
    for name in names:
        s = json.load(open(ROOT / f'work/scans/v8/{name}_scanned.json'))
        today = dt.date.fromisoformat(s['today'])
        found = [
            {'box': p['box'], 'things': p.get('things', []), 'two': p.get('two', False)}
            for p in s['packs']
        ]
        ways = both_ways(
            azure, Image.open(ROOT / f'work/shelves/{name}.jpg').convert('RGB'), found, today
        )
        for way, (packs, took) in ways.items():
            to = ROOT / 'work/scans' / way
            to.mkdir(parents=True, exist_ok=True)
            (to / f'{name}_scanned.json').write_text(
                json.dumps(
                    {'today': s['today'], 'seconds': round(took, 1), 'closer': 0, 'packs': packs},
                    default=str,
                    indent=1,
                )
            )
        print(
            f'{name}: {ways["azure_whole"][1]:.1f} s for the whole shelf, '
            f'{ways["azure_packs"][1]:.1f} s for {len(found)} packs one by one',
            flush=True,
        )


if __name__ == '__main__':
    main(sys.argv[1:], Azure())
