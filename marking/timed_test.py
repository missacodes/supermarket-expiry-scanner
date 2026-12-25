"""The timed test: a person checks 5 shelves by eye and 5 others with the boxes on, on this Mac. The
clock runs only while a shelf is on screen.
The page never gets the right answers. They stay here, and mark the result at the end.

    python marking/timed_test.py                                a rehearsal, on practice shelves
    python marking/timed_test.py --real --scans FOLDER NAMES    the real one: 10 shelves the person
            has not seen
Then open http://127.0.0.1:8140 . Results are saved in work/timed.
"""

import argparse
import datetime as dt
import json
import random
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scanner'))
from draw import draw

OUT, SHELVES = ROOT / 'work/timed', ROOT / 'work/shelves'


def truth(name, today):
    """What each pack really is. Only used at the end, to mark."""
    return [
        'covered'
        if t['dates_covered']
        else 'out'
        if dt.date.fromisoformat(t['expiry']) < today
        else 'fine'
        for t in json.load(open(SHELVES / f'{name}.answers.json'))
    ]


def share_out(names, today, seed):
    """Two fair halves: put shelves with the same number of out-of-date packs in pairs, and toss a
    coin for each pair. Then take turns, so nobody gets faster at only one of the two.
    """
    r = random.Random(seed)
    names = sorted(r.sample(names, len(names)), key=lambda n: truth(n, today).count('out'))
    eye, helped = [], []
    for a, b in zip(names[::2], names[1::2]):
        a, b = r.sample([a, b], 2)
        eye.append(a)
        helped.append(b)
    r.shuffle(eye)
    r.shuffle(helped)
    first = r.random() < .5
    return [
        x
        for a, b in zip(eye, helped)
        for x in (((a, False), (b, True)) if first else ((b, True), (a, False)))
    ]


def prepare(rounds, scans, today):
    """The pictures, under names that give nothing away: the shelf, with or without boxes, and a
    large picture of each pack. The first two shelves are only for practice, so their scans are the
    saved ones.
    """
    pics = OUT / 'pics'
    pics.mkdir(parents=True, exist_ok=True)
    plan = []
    [f.unlink() for f in pics.glob('*.jpg')]
    for i, (name, helped) in enumerate(rounds):
        photo = Image.open(SHELVES / f'{name}.jpg').convert('RGB')
        packs = [{'box': t['box']} for t in json.load(open(SHELVES / f'{name}.answers.json'))]
        folder = scans if i > 1 else ROOT / 'work/scans/v8'
        said = json.load(open(folder / f'{name}_scanned.json'))['packs']
        said = [
            {**p, 'date': dt.date.fromisoformat(p['date']) if p['date'] else None} for p in said
        ]
        page = draw(photo, said) if helped else photo.copy()
        page.thumbnail((1500, 1500))
        page.save(pics / f'r{i}.jpg', quality=88)
        for j, p in enumerate(packs):
            x0, y0, x1, y1 = p['box']
            room = .02 * (y1 - y0)
            c = photo.crop([round(v) for v in (x0 - room, y0 - room, x1 + room, y1 + room)])
            c.thumbnail((1600, 1600))
            c.save(pics / f'r{i}_{j}.jpg', quality=90)
            p['at'] = [
                x0 / photo.width,
                y0 / photo.height,
                (x1 - x0) / photo.width,
                (y1 - y0) / photo.height,
            ]
            del p['box']
            if helped:  # what the tool said about this pack, if it put a box on it
                near = [
                    q
                    for q in said
                    if q['box'][0] < (x0 + x1) / 2 < q['box'][2]
                    and q['box'][1] < (y0 + y1) / 2 < q['box'][3]
                ]
                if near:
                    p['said'], p['why'] = (
                        {'out': 'red', 'fine': 'green'}.get(near[0]['state'], 'orange'),
                        near[0]['why'],
                    )
        plan.append({
            'pic': f'pics/r{i}.jpg',
            'helped': helped,
            'shape': photo.width / photo.height,
            'packs': packs,
        })
    return plan


def mark(rounds, answers, today):
    """answers = one for each shelf: {'seconds', 'picks': ['off', 'leave', 'no date' or None for
    each pack]}.
    """
    total = {
        h: {
            'shelves': 0,
            'packs': 0,
            'seconds': 0,
            'out': 0,
            'missed': 0,
            'fine': 0,
            'wasted': 0,
            'covered': 0,
            'covered left': 0,
        }
        for h in (False, True)
    }
    each = []
    for (name, helped), a in zip(rounds, answers):
        t = total[helped]
        t['shelves'] += 1
        t['seconds'] += a['seconds']
        slips = []
        for i, (real, pick) in enumerate(zip(truth(name, today), a['picks'])):
            t['packs'] += 1
            t[real] += 1
            if real == 'out' and pick != 'off':
                t['missed'] += 1
                slips.append(f'pack {i + 1} is out of date, and was left on the shelf')
            if real == 'fine' and pick == 'off':
                t['wasted'] += 1
                slips.append(f'pack {i + 1} is fine, and was taken off')
            if real == 'covered' and pick in ('leave', None):
                t['covered left'] += 1
                slips.append(f'pack {i + 1} shows no date, and was left')
        each.append({'shelf': name, 'helped': helped, **a, 'slips': slips})
    return {'by eye': total[False], 'with the boxes on': total[True], 'each': each}


def main():
    a = argparse.ArgumentParser()
    a.add_argument('names', nargs='*')
    a.add_argument('--real', action='store_true')
    a.add_argument('--scans', type=Path, default=ROOT / 'work/scans/v8')
    a.add_argument('--today', type=dt.date.fromisoformat, default=dt.date(2021, 11, 1))
    a.add_argument('--port', type=int, default=8140)
    a.add_argument('--seed', type=int, default=7)
    a = a.parse_args()
    every = a.names or [f'p4_{i:02}' for i in range(1, 21)]
    r = random.Random(a.seed)
    if a.real and len(every) != 10:
        sys.exit('The real test needs exactly 10 shelves.')
    rounds = share_out(every if a.real else r.sample(every, 10), a.today, a.seed)
    warm = [n for n in (f'p4_{i:02}' for i in range(1, 21)) if n not in dict(rounds)][:2]
    rounds = [(warm[0], False), (warm[1], True)] + rounds  # two to try first, which do not count
    plan = {
        'today': f'{a.today.day} {a.today:%B %Y}',
        'real': a.real,
        'rounds': prepare(rounds, a.scans, a.today)
        if a.real
        else prepare(rounds, ROOT / 'work/scans/v8', a.today),
    }

    class Page(BaseHTTPRequestHandler):
        def log_message(self, *x):
            pass

        def say(self, body, kind='application/json'):
            self.send_response(200)
            self.send_header('Content-Type', kind)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == '/':
                return self.say(
                    (Path(__file__).with_name('timed_test.html')).read_bytes(),
                    'text/html; charset=utf-8',
                )
            if self.path == '/plan':
                return self.say(json.dumps(plan).encode())
            f = OUT / 'pics' / Path(self.path).name
            if self.path.startswith('/pics/') and f.suffix == '.jpg' and f.exists():
                return self.say(f.read_bytes(), 'image/jpeg')
            self.send_error(404)

        def do_POST(self):
            answers = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            result = {
                'when': f'{dt.datetime.now():%Y-%m-%d %H:%M}',
                'real': a.real,
                **mark(rounds[2:], answers, a.today),
            }
            f = OUT / f"{'real' if a.real else 'rehearsal'}_{time.strftime('%Y%m%d_%H%M%S')}.json"
            f.write_text(json.dumps(result, indent=1))
            self.say(json.dumps(result).encode())

    print(f'Open http://127.0.0.1:{a.port}', flush=True)
    ThreadingHTTPServer(('127.0.0.1', a.port), Page).serve_forever()


if __name__ == '__main__':
    main()
