"""Read the writing on a picture with Azure Document Intelligence (the Read model), over the
internet.

The address and the key live in a private file called .env, which is never put on GitHub:
    AZURE_ENDPOINT=https://something.cognitiveservices.azure.com/
    AZURE_KEY=...
The free plan allows 500 pictures a month, 4 MB each, and one call a second. This keeps to that by
itself:
it waits between calls, keeps count, stops before 500, and never sends the same picture twice.
Azure keeps each picture for 24 hours, then deletes it. No date, place or camera details are sent,
only the picture.
"""

import base64
import datetime as dt
import hashlib
import http.client
import io
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

from decide import out_of_sight, support

ROOT = Path(__file__).resolve().parents[1]
MOST_BYTES, MOST_SIDE, MOST_A_MONTH, WAIT = 4_000_000, 10_000, 480, 1.1
TRIES, PAUSE = 6, 1  # after a dropped connection it waits 1 second, then 2, 4, 8 and 16
VERSION = '2024-11-30'
# Azure looks once, so there are no other looks to agree with it. Trust it from 80% sure, the
# example in its own guide
SURE_ENOUGH = .8
ONE_LOOK = {'looks': 1, 'enough': support(SURE_ENOUGH)}  # for decide()


def settings(file=ROOT / '.env'):
    if not file.exists():
        raise SystemExit('There is no .env file yet. It should hold AZURE_ENDPOINT and AZURE_KEY.')
    # a line behind a # keeps the # in its name, so it never counts
    s = dict(l.split('=', 1) for l in file.read_text().splitlines() if '=' in l)
    s = {k.strip(): v.strip().strip('"\'') for k, v in s.items()}
    if not s.get('AZURE_ENDPOINT') or not s.get('AZURE_KEY'):
        raise SystemExit('Fill in AZURE_ENDPOINT and AZURE_KEY in the .env file first.')
    return s['AZURE_ENDPOINT'].rstrip('/'), s['AZURE_KEY']


def as_jpeg(picture):
    """The picture alone, small enough for the free plan."""
    picture = picture.convert('RGB')
    picture.thumbnail((MOST_SIDE, MOST_SIDE))  # only ever makes it smaller
    while True:
        for quality in (95, 90, 85):
            f = io.BytesIO()
            picture.save(f, 'JPEG', quality=quality)
            if f.tell() <= MOST_BYTES:
                return f.getvalue()
        # still too big: shrink it a little, and try again
        picture = picture.resize((picture.width * 4 // 5, picture.height * 4 // 5))


class Azure:
    def __init__(self, folder=ROOT / 'work/azure', where=None):
        self.address, self.key = where or settings()
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.last = 0

    def _count(self, add=0):
        f, month = self.folder / 'used.json', f'{dt.date.today():%Y-%m}'
        used = json.loads(f.read_text()) if f.exists() else {}
        used[month] = used.get(month, 0) + add
        if add:
            f.write_text(json.dumps(used))
        return used[month]

    def _call(self, url, body=None):
        for left in reversed(range(TRIES)):
            time.sleep(max(0, self.last + WAIT - time.time()))
            self.last = time.time()
            r = urllib.request.Request(
                url,
                data=body,
                headers={'Ocp-Apim-Subscription-Key': self.key, 'Content-Type': 'application/json'},
            )
            pause = PAUSE * 2 ** (TRIES - 1 - left)
            try:
                with urllib.request.urlopen(r, timeout=60) as a:
                    return dict(a.headers), a.read()
            except urllib.error.HTTPError as e:
                if not left or e.code != 429 and e.code < 500:
                    raise SystemExit(
                        f'Azure said no ({e.code}): {e.read()[:300].decode(errors="replace")}'
                    )
                # too fast: wait as long as it asks
                if e.code == 429:
                    time.sleep(float(e.headers.get('Retry-After') or 5))
                    continue
            except (OSError, http.client.HTTPException) as e:
                if not left:
                    raise SystemExit(f'No connection to Azure. Is this computer online? ({e})')
            # something went wrong on the way. The picture may have arrived, so it counts as sent
            if body:
                self._count(1)
            time.sleep(pause)

    def read(self, picture):
        """Everything Azure read on one picture: {'seconds', 'size', 'lines': [(text, how sure of
        each letter, box)]}.
        """
        data = as_jpeg(picture)
        keep = self.folder / f'{hashlib.sha1(data).hexdigest()}.json'
        if not keep.exists():
            if self._count() >= MOST_A_MONTH:
                raise SystemExit(
                    f'{MOST_A_MONTH} pictures sent this month. Stopping, to stay on the free plan.'
                )
            start = time.time()
            self._count(1)
            head, _ = self._call(
                f'{self.address}/documentintelligence/documentModels/prebuilt-read:analyze?api-version={VERSION}',
                json.dumps({'base64Source': base64.b64encode(data).decode()}).encode(),
            )
            there = next(v for k, v in head.items() if k.lower() == 'operation-location')
            if not there.startswith(self.address + '/'):
                raise SystemExit(
                    'Azure answered with a different address. Stopping, so the key is not sent '
                    'there.'
                )
            while (a := json.loads(self._call(there)[1]))['status'] in ('notStarted', 'running'):
                pass
            if a['status'] != 'succeeded':
                raise SystemExit(f'Azure could not read this picture: {a.get("error")}')
            keep.write_text(
                json.dumps(
                    {
                        'seconds': round(time.time() - start, 2),
                        'bytes': len(data),
                        'answer': a['analyzeResult'],
                    },
                    ensure_ascii=False,
                )
            )
        kept = json.loads(keep.read_text())
        page = kept['answer']['pages'][0]
        return {
            'seconds': kept['seconds'],
            'size': (page['width'], page['height']),
            'lines': lines(page),
        }


def lines(page):
    """Each line of writing, with how sure Azure is of every letter, and a box round it."""
    words, out = page.get('words', []), []
    for l in page.get('lines', []):
        text, sure = l['content'], [1.] * len(l['content'])
        for s in l['spans']:
            for w in words:
                at = w['span']['offset'] - s['offset']
                if 0 <= at < s['length']:
                    for i in range(at, min(len(text), at + w['span']['length'])):
                        sure[i] = w['confidence']
        x, y = l['polygon'][::2], l['polygon'][1::2]
        out.append((text, sure, [min(x), min(y), max(x), max(y)]))
    return out


def cut_off(box, w, h, beside=()):
    """Which sides of this line does the edge of the picture cut off? "!" and "?" mean the same as
    in read_pack.py. For writing that runs up or down there is no telling which end is the start, so
    nothing in it counts as whole.
    """
    x0, y0, x1, y1 = box
    near = max(2, .1 * min(x1 - x0, y1 - y0))
    sideways, cut = y1 - y0 > 1.6 * (x1 - x0), []
    hidden = out_of_sight(box, (w, h), beside, sideways)
    for k, (side, gap) in enumerate(
        (('start', x0), ('top', y0), ('end', w - x1), ('bottom', h - y1))
    ):
        if gap < near:
            cut.append('top!' if sideways else side + '!')
        elif k in hidden:
            cut += [side + '?'] if not sideways else ['start?', 'end?'] if k % 2 else ['top?']
    return ' '.join(cut)


def on_the_pack(read, wide, picture, cut, whole=False):
    """The lines read on this pack: those with their middle on it. cut = where the pack is on the
    picture that was read, and wide = how wide that picture was before it was sent.
    whole = the whole shelf was read at once. Then the edge of a pack cuts nothing off, but a line
    that stops there may still go on out of sight.
    """
    # k: the picture may have been shrunk to fit the free plan
    k = wide / read['size'][0]
    a, b, c, d = cut
    lines = []
    for text, sure, line in read['lines']:
        x0, y0, x1, y1 = (v * k for v in line)
        if not (a <= (x0 + x1) / 2 <= c and b <= (y0 + y1) / 2 <= d):
            continue
        place = [x0 - a, y0 - b, x1 - a, y1 - b]
        edges = cut_off(place, c - a, d - b, picture.info['beside'])
        lines.append((text, sure, place, edges.replace('!', '?') if whole else edges))
    return [{'box': [0, 0, c - a, d - b], 'looks': [lines]}] if lines else []


def read_shelf(azure, photo, cuts):
    """What Azure reads on each pack, from one picture of the whole shelf. cuts = the pictures of the
    packs and where they are, from close_ups().
    """
    read = azure.read(photo)
    return [on_the_pack(read, photo.width, picture, cut, whole=True) for picture, cut in cuts]


def as_spots(read, beside=()):
    """The same shape that read_pack.py gives, so the same date rules can judge it. Azure looks
    once, at everything. beside = the boxes of the other packs, measured on this picture.
    """
    w, h = read['size']
    return (
        [{
            'box': [0, 0, w, h],
            'looks': [
                [(text, sure, box, cut_off(box, w, h, beside)) for text, sure, box in read['lines']]
            ],
        }]
        if read['lines']
        else []
    )
