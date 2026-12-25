"""Put the page together as one file, with the pictures inside it.
    python page/build.py                    makes page/index.html
    python page/build.py FILE               makes FILE instead, to look at it first
The design's own files are used as they are. What the phone shows comes from the tool's saved scans.
"""

import base64
import hashlib
import inspect
import json
import math
import re
import statistics
import subprocess
import sys
from io import BytesIO
from pathlib import Path
import numpy as np
from PIL import Image

HERE, ROOT = Path(__file__).resolve().parent, Path(__file__).resolve().parents[1]
DESIGN = ROOT / 'expiry-scanner-design-system/system'
sys.path.insert(0, str(ROOT / 'practice_shelf'))
STATES = {'fine': 'fine', 'out': 'remove', 'no date': 'check', 'not sure': 'check'}
PLAN = json.load(open(HERE / 'plan.json'))  # which shelves and numbers the page shows


def inside(im, wide=None, quality=80):
    """A picture written into the page itself, with no camera details."""
    im = Image.fromarray(np.asarray(im.convert('RGB')))
    if wide and im.width > wide:
        im = im.resize((wide, round(im.height * wide / im.width)), Image.LANCZOS)
    b = BytesIO()
    im.save(b, 'JPEG', quality=quality, optimize=True, progressive=True)
    return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()


def kept(file, make, also=''):
    """Pictures take a while to pack, so keep each one until the photo it came from changes. also =
    anything else that would change it.
    """
    file = ROOT / file
    at = ROOT / 'work/page'
    at.mkdir(parents=True, exist_ok=True)
    what = (
        file,
        file.stat().st_mtime_ns,
        PLAN['blur'].get(file.stem),
        [c.cell_contents for c in make.__closure__ or []],
        *(inspect.getsource(f) for f in (make, opened, inside)),
        also,
    )
    key = hashlib.sha1(repr(what).encode()).hexdigest()[:16]
    f = at / f'{key}.txt'
    if not f.exists():
        f.write_text(make())
    return f.read_text()


def opened(file):
    """A photo with any spot in plan.json's "blur" list made unreadable, such as an email address on
    a label.
    """
    im = Image.open(ROOT / file).convert('RGB')
    for b in PLAN['blur'].get(Path(file).stem, []):
        im.paste(
            im.crop(b).resize(
                (max(1, (b[2] - b[0]) // 40), max(1, (b[3] - b[1]) // 40)), Image.BOX
            ).resize((b[2] - b[0], b[3] - b[1]), Image.BICUBIC),
            b[:2],
        )
    return im


def shelf(i, name, scans, wide=2200, quality=78):
    file = f'work/shelves/{name}.jpg'
    im, d = Image.open(ROOT / file), json.load(open(ROOT / scans / f'{name}_scanned.json'))
    packs = []
    box = lambda b: dict(zip(('left', 'top', 'right', 'bottom'), (round(v) for v in b)))
    for p in sorted(d['packs'], key=lambda p: (p['box'][1] + p['box'][3] > im.height, p['box'][0])):
        q = {'state': STATES[p['state']], **box(p['box'])}
        if q['state'] != 'check':
            q['useBy'] = p['date']
        elif p['state'] == 'not sure':
            two = 'two ways' in p['why']  # the tool's own reason, if it helps the person who checks
            q['unclear'] = f"{p['why']}." if two else "The app isn't sure of this date."
        if p.get('at') and p['state'] != 'no date':
            a = np.array(p['at'])
            q['date'] = box([*a[:, :2].min(0), *a[:, 2:].max(0)])
        packs.append(q)
    return (
        {
            'name': f'Shelf {i}',
            'width': im.width,
            'height': im.height,
            'src': kept(file, lambda: inside(opened(file), wide, quality)),
            'packs': packs,
        },
        d['today'],
    )


def around():
    """What a phone sees above and below the photo: more of the same drawn wall, and the shade under
    the lower shelf. Then what it sees beside a photo that is narrower than the screen: the same two
    shelves, running on.
    """
    from make_shelf import bay
    rng = np.random.default_rng(3)
    H = 7100
    x = slice(None, None, 5)
    big = bay(3750, H, [(2130, 2260, 2400), (4630, 4760, 5000), (6800, 6950, H)], rng)
    grain = lambda a: inside(
        Image.fromarray(
            np.clip(a + rng.normal(0, 1.3, a.shape[:2] + (1,)), 0, 255).astype(np.uint8)
        ),
        None,
        82,
    )
    # the very edge of a shelf photo, pulled wide
    side = np.repeat(
        bay(
            3750, 5000, [(2130, 2260, 2400), (4630, 4760, 5000)], rng
        )[:, :40].mean(1, keepdims=True),
        8,
        1,
    )
    return (
        grain(np.repeat(big[:1, x], 220, 0)),
        grain(big[5000:7030:5, x]),
        inside(Image.fromarray(np.clip(side[::4], 0, 255).round().astype(np.uint8)), None, 95),
    )


def picture(file, wide, quality=78, crop=None):
    return kept(
        file, lambda: inside(opened(file).crop(crop) if crop else opened(file), wide, quality)
    )


def far(name):
    """The shelf photographed from too far away. The part that should fill the photo stays bright;
    the rest is dimmed like the part of a scan not reached yet.
    """
    im = Image.open(ROOT / f'work/shelves/{name}.jpg').convert('RGB')
    times = json.load(open(ROOT / f'work/scans/{name}_closer.json'))['closer']
    w, h = im.size
    x, y = w * (1 - 1 / times) / 2, h * (1 - 1 / times) / 2
    f = [round(v) for v in (x, y, w - x, h - y)]
    dim = Image.blend(im, Image.new('RGB', im.size, (13, 21, 38)), .5)
    dim.paste(im.crop(f), f[:2])
    return dim


def marks(names, scans):
    """The table and every pack's colour, from the same marking the project uses everywhere."""
    out = subprocess.run(
        [sys.executable, 'marking/mark_shelf.py', '--scans', scans, *names],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    table = {
        r: dict(
            zip(
                ('red', 'green', 'orange', 'no box'),
                map(
                    int,
                    next(
                        l for l in reversed(out) if l.startswith(r) and l.split()[-1].isdigit()
                    )[14:].split(),
                ),
            )
        )
        for r in ('out of date', 'fine', 'date covered')
    }
    each = [
        re.search(r'(\d{5}) true (\S+) +-> (no box|\w+)', l).groups() for l in out if ' true ' in l
    ]
    right = next(re.search(r'Right colour: (\d+) of (\d+)', l) for l in out if 'Right colour' in l)
    truth = [
        (n, t) for n in names for t in json.load(open(ROOT / f'work/shelves/{n}.answers.json'))
    ]
    assert [e[0] for e in each] == [t['pack'][5:] for _, t in truth]
    return table, [(n, t, e[2]) for (n, t), e in zip(truth, each)], int(right[1])


def wall(each, today):
    """Every pack that was really out of date, cut round its printed date, with the box the tool
    gave it. A miss would come first.
    """
    order = ['green', 'no box', 'orange', 'red']
    bits = []
    for n, t, colour in sorted(
        (e for e in each if not e[1]['dates_covered'] and e[1]['expiry'] < today),
        key=lambda e: order.index(e[2]),
    ):
        x0, y0, x1, y1 = t['box']
        d = np.array(t['date_boxes'])
        dx, dy, ex, ey = *d[:, :2].min(0), *d[:, 2:].max(0)
        side = min(x1 - x0, y1 - y0) * .98
        side = min(side, max(520, 1.25 * (ex - dx), 1.25 * (ey - dy)))
        at = lambda lo, hi, a, b: min(max((a + b) / 2 - side / 2, lo), hi - side)
        x, y = at(x0, x1, dx, ex), at(y0, y1, dy, ey)
        c = tuple(round(v) for v in (x, y, x + side, y + side))
        bits.append({
            'src': picture(f'work/shelves/{n}.jpg', 260, 74, c),
            'state': {'green': 'fine', 'red': 'remove', 'orange': 'check'}.get(colour),
        })
    return bits


def at_most(wrong, of):
    """How many in 100 could still go wrong in a bigger test? 95 times in 100 it is no worse than
    this.
    """
    low, high = wrong / of, 1
    for _ in range(50):
        p = (low + high) / 2
        chance = sum(math.comb(of, k) * p ** k * (1 - p) ** (of - k) for k in range(wrong + 1))
        low, high = (p, high) if chance > .05 else (low, p)
    return math.ceil(100 * high)


def timed(file, leave_out):
    """The timed test: seconds for one shelf by eye and with the boxes on. leave_out = shelves that
    are no fair measure, such as one the person stopped in the middle of.
    """
    each = json.load(open(ROOT / file))['each']
    missed = {
        h: sum('out of date' in slip for e in each if e['helped'] == h for slip in e['slips'])
        for h in (False, True)
    }
    took = {
        h: [e['seconds'] for e in each if e['helped'] == h and e['shelf'] not in leave_out]
        for h in (False, True)
    }
    eye, boxes = (statistics.mean(took[h]) for h in (False, True))
    assert boxes < eye / 2  # the page says so
    return {
        'eye': round(eye),
        'boxes': round(boxes),
        'eye_missed': missed[False],
        'box_missed': missed[True],
        'eye_shelves': len(took[False]),
        'box_shelves': len(took[True]),
    }


def scan_time(names, scans):
    """Seconds to scan one shelf, the middle one of all of them."""
    return round(
        statistics.median(
            json.load(open(ROOT / scans / f'{n}_scanned.json'))['seconds'] for n in names
        )
    )


def rows(table):
    said = {
        'out of date': 'Really out of date',
        'fine': 'Really fine',
        'date covered': 'Date covered up',
    }
    return ''.join(
        f'<tr><th scope="row">{said[r]}</th>'
        + ''.join(f'<td class="number" data-name="{c.capitalize()}">{n}</td>' for c, n in v.items())
        + '</tr>'
        for r, v in table.items()
    )


def build(to=HERE / 'index.html'):
    S = [shelf(i, s['name'], s['scans']) for i, s in enumerate(PLAN['shelves'], 1)]
    today = {t for _, t in S}
    assert len(today) == 1
    above, below, beside = kept(
        'practice_shelf/make_shelf.py', lambda: '\n'.join(around()), inspect.getsource(around)
    ).split('\n')
    icons = re.sub(r'<!--.*?-->\s*', '', (DESIGN / 'icons.svg').read_text())
    fill = {
        'TOKENS': (DESIGN / 'tokens.css').read_text(),
        'PARTS': (DESIGN / 'parts.css').read_text(),
        'PAGE_CSS': (HERE / 'page.css').read_text(),
        'ICONS': icons.replace('<svg ', '<svg style="display:none" ', 1),
        'PHOTO_JS': (DESIGN / 'photo.js').read_text().replace('export function', 'function'),
        'APP_JS': (HERE / 'app.js').read_text(),
        'SHELVES': json.dumps({
            'today': today.pop(),
            'above': above,
            'below': below,
            'beside': beside,
            'shelves': [s for s, _ in S],
        }),
        **{f'PICTURE_{k}': picture(**v) for k, v in PLAN['pictures'].items()},
        'PICTURE_ALERT': kept(
            'teams_alert/alert_in_teams.png',
            lambda: inside(opened('teams_alert/alert_in_teams.png'), quality=92),
        ),
        'PICTURE_FAR': kept(
            f"work/shelves/{PLAN['far']}.jpg", lambda: inside(far(PLAN['far']), 1500, 76)
        ),
    }
    T, each, right = marks(PLAN['tests']['shelves'], PLAN['tests']['scans'])
    fill['TABLE'] = rows(T)
    fill['WALL'] = json.dumps(wall(each, PLAN['today']))
    O = T['out of date']
    past = O['green'] + O['no box']
    # the page says so: whatever is not right came out orange
    assert len(each) - right == O['orange'] + T['fine']['orange']
    said = lambda n: 'none' if n == 0 else 'only 1' if n == 1 else str(n)
    know = {
        'out': sum(O.values()),
        'past': said(past),
        'Past': said(past).capitalize(),
        'atmost': at_most(past, sum(O.values())),
        'red': O['red'],
        'orange': O['orange'],
        'green': 'none' if O['green'] == 0 else O['green'],
        'shelves': len(PLAN['tests']['shelves']),
        'packs': sum(sum(v.values()) for v in T.values()),
        'right': right,
        'needed': -(-9 * len(each) // 10),
        'left': len(each) - right,
        **timed(**PLAN['timed']),
        'scan': scan_time(PLAN['tests']['shelves'], PLAN['tests']['scans']),
    }
    fill['TIMED'] = ''.join(
        f'<tr><th scope="row">{what}</th><td class="number whole" data-name="By eye">{eye}</td>'
        f'<td class="number whole" data-name="With the boxes">{boxes}</td></tr>'
        for what, eye, boxes in (
            ('Seconds for one shelf', know['eye'], know['boxes']),
            ('Out-of-date packs I missed', know['eye_missed'], know['box_missed']),
        )
    )
    fill.update({
        k: v.format(**know)
        if isinstance(v, str)
        else ''.join(
            f'<tr><th scope="row">{r[0]}</th><td class="number whole" '
            f'data-name="Florence-2">{r[1]}</td><td class="number whole" '
            f'data-name="Azure">{r[2]}</td></tr>'
            for r in v
        )
        for k, v in PLAN['words'].items()
    })
    for k in ('BEST', 'WORKS', 'WORKS_ON'):
        for words in ('out-of-date', 'none green'):  # never cut in two at the end of a line
            fill[k] = fill[k].replace(words, f'<span class="whole">{words}</span>')
    page = (HERE / 'template.html').read_text()
    page = re.sub(r'\{\{(\w+)\}\}', lambda m: fill[m[1]], page)
    to.write_text(page)
    size = len(page.encode()) / 2**20
    assert size < 15.5, 'too big'
    print(f'{to}, {size:.1f} MB')


if __name__ == '__main__':
    build(*map(Path, sys.argv[1:]))
