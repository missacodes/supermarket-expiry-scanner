"""Check the Azure reader without the internet: a pretend Azure on this computer answers the way the
real one does.
python tests/test_azure.py
"""

import base64
import io
import json
import socket
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scanner'))
import read_azure as Z

WAIT, PAUSE = Z.WAIT, Z.PAUSE  # the pretend Azure below needs no waiting

PAGE = {
    'width': 300,
    'height': 200,
    'unit': 'pixel',
    'words': [
        {'content': 'EXP', 'confidence': .99, 'span': {'offset': 0, 'length': 3}},
        {'content': '30/09/2021', 'confidence': .71, 'span': {'offset': 4, 'length': 10}},
        {'content': 'Milk', 'confidence': .98, 'span': {'offset': 15, 'length': 4}},
    ],
    'lines': [
        {
            'content': 'EXP 30/09/2021',
            'polygon': [10, 20, 200, 22, 200, 44, 10, 42],
            'spans': [{'offset': 0, 'length': 14}],
        },
        {
            'content': 'Milk',
            'polygon': [10, 80, 60, 80, 60, 99, 10, 99],
            'spans': [{'offset': 15, 'length': 4}],
        },
    ],
}
seen = {'sent': 0, 'asked': 0, 'keys': set(), 'sizes': []}


class Pretend(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def say(self, code, body=b'', **head):
        self.send_response(code)
        [self.send_header(k.replace('_', '-'), v) for k, v in head.items()]
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def drop(self, when):
        # the line goes dead, without an answer
        seen[when] -= 1
        self.close_connection = True
        self.connection.shutdown(socket.SHUT_RDWR)

    def do_POST(self):
        seen['sent'] += 1
        # some days it misbehaves
        if seen.get('mood') == 'no':
            return self.say(401, b'wrong key')
        if seen.get('mood') == 'always too fast':
            return self.say(429, b'{}', Retry_After='0')
        if seen.get('mood') == 'elsewhere':
            return self.say(202, Operation_Location='http://127.0.0.1:9/result/1')
        if seen.get('drops', 0) > 0:
            return self.drop('drops')
        if seen.get('ill', 0) > 0:
            seen['ill'] -= 1
            return self.say(503, b'busy')
        seen['keys'].add(self.headers['Ocp-Apim-Subscription-Key'])
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        # too fast, try again
        if seen['sent'] == 1:
            return self.say(429, b'{}', Retry_After='0')
        im = Image.open(io.BytesIO(base64.b64decode(body['base64Source'])))
        seen['sizes'].append(im.size)
        seen['extra'] = dict(im.getexif())
        self.say(
            202,
            Operation_Location=(
                f'http://127.0.0.1:{self.server.server_port}/result/{seen["sent"]}?api-version={Z.VERSION}'
            ),
        )

    def do_GET(self):
        seen['asked'] += 1
        if seen.get('drops later', 0) > 0:
            return self.drop('drops later')
        if seen.get('mood') == 'failed':
            return self.say(200, b'{"status": "failed", "error": "too dark"}')
        self.say(
            200,
            json.dumps(
                {'status': 'running'}
                if seen['asked'] % 2
                else {'status': 'succeeded', 'analyzeResult': {'pages': [PAGE]}}
            ).encode(),
        )


server = HTTPServer(('127.0.0.1', 0), Pretend)
threading.Thread(target=server.serve_forever, daemon=True).start()
Z.WAIT, Z.PAUSE = .01, .001
good = bad = 0


def check(what, got, want):
    global good, bad
    if got == want:
        good += 1
    else:
        bad += 1
        print('WRONG', what, 'got', got, 'wanted', want)


with tempfile.TemporaryDirectory() as d:
    a = Z.Azure(d, (f'http://127.0.0.1:{server.server_port}', 'secret'))
    photo = Image.new('RGB', (300, 200), 'white')
    e = photo.getexif()
    e[0x010F] = 'Camera'
    r = a.read(photo)
    check('lines', [l[0] for l in r['lines']], ['EXP 30/09/2021', 'Milk'])
    check('box', r['lines'][0][2], [10, 20, 200, 44])
    check('how sure of the date', r['lines'][0][1][4:14], [.71] * 10)
    check('how sure of EXP', r['lines'][0][1][:3], [.99] * 3)
    check('asked again after "too fast"', seen['sent'], 2)
    check('waited until it was finished', seen['asked'], 2)
    check('no camera details sent', seen['extra'], {})
    a.read(photo)
    check('the same picture is never sent twice', seen['sent'], 2)
    check('one picture counted', a._count(), 1)
    spot = Z.as_spots(r)
    check(
        'one look, with every line',
        [len(spot), len(spot[0]['looks']), len(spot[0]['looks'][0])],
        [1, 1, 2],
    )
    check('a line in the middle is whole', Z.cut_off([40, 20, 200, 44], 300, 200), '')
    check('a line that runs off the right side', Z.cut_off([100, 20, 299, 44], 300, 200), 'end!')
    check('sideways, off the top', Z.cut_off([100, 0, 124, 90], 300, 200), 'top!')
    check(
        'a line that ends where the picture does', Z.cut_off([100, 20, 295, 44], 300, 200), 'end?'
    )
    check('right along the bottom', Z.cut_off([100, 168, 200, 194], 300, 200), 'bottom?')
    check(
        'sideways, ends where the picture does',
        Z.cut_off([100, 5, 124, 90], 300, 200),
        'start? end?',
    )
    check(
        'ends where the next pack begins',
        Z.cut_off([40, 60, 140, 84], 300, 200, [[150, 20, 290, 190]]),
        'end?',
    )
    check(
        'ends well before the next pack',
        Z.cut_off([40, 60, 120, 84], 300, 200, [[150, 20, 290, 190]]),
        '',
    )
    a._count(Z.MOST_A_MONTH)
    try:
        a.read(Image.new('RGB', (300, 200), 'black'))
        check('stops before the free pictures run out', 'went on', 'stopped')
    except SystemExit:
        check('stops before the free pictures run out', 'stopped', 'stopped')
    big = Image.effect_noise((5000, 4000), 90).convert('RGB')
    small = Z.as_jpeg(big)
    check('a big picture is made small enough', len(small) <= Z.MOST_BYTES, True)
    f = Path(d) / '.env'
    f.write_text('# private\nAZURE_ENDPOINT = "https://x.example/"\nAZURE_KEY=abc\n')
    check('.env is read', Z.settings(f), ('https://x.example', 'abc'))
    check(
        'a big picture is shrunk no more than it needs',
        Image.open(io.BytesIO(small)).width > 1500,
        True,
    )
    wide = Image.new('RGB', (Z.MOST_SIDE + 2000, 30), 'white')
    check(
        'a long picture is made short enough',
        Image.open(io.BytesIO(Z.as_jpeg(wide))).width,
        Z.MOST_SIDE,
    )

    def stops(what, does, word):
        try:
            does()
            check(what, 'went on', f'stopped: {word}')
        except SystemExit as e:
            check(what, word in str(e), True)

    stops('no .env file', lambda: Z.settings(Path(d) / 'nothing'), 'no .env file')
    for name, text in (
        ('no key', 'AZURE_ENDPOINT=https://x.example/\nAZURE_KEY=\n'),
        ('no address', 'AZURE_KEY=abc\n'),
        ('a key behind a # does not count', 'AZURE_ENDPOINT=https://x.example/\n#AZURE_KEY=abc\n'),
    ):
        f.write_text(text)
        stops(name, lambda: Z.settings(f), 'Fill in')
    f.write_text('just a note\nAZURE_ENDPOINT=https://x.example\nAZURE_KEY=a=b\n')
    check(
        'a line without = is skipped, and a key may hold one',
        Z.settings(f),
        ('https://x.example', 'a=b'),
    )
    b = Z.Azure(Path(d) / 'second', (f'http://127.0.0.1:{server.server_port}', 'secret'))
    for k, (mood, word, asks) in enumerate((
        ('no', '401', 1),  # a wrong key: it does not keep trying
        ('always too fast', '429', 6),  # it gives up after six goes
        ('elsewhere', 'different address', 1),  # and never sends the key to another address
        ('failed', 'could not read', 1),
    )):
        seen['mood'], seen['sent'] = mood, 10
        stops(mood, lambda: b.read(Image.new('RGB', (300, 200), (k, 0, 0))), word)
        check(f'{mood}: how often it was sent', seen['sent'] - 10, asks)
    seen['mood'] = None
    check('every picture that was sent is counted, also when it fails', b._count(), 4)
    check('looking at the count adds nothing', b._count(), 4)
    check('only the right key, and only here', seen['keys'], {'secret'})

    # ---- the connection drops, or Azure is ill for a moment: it tries again
    c = Z.Azure(Path(d) / 'third', (f'http://127.0.0.1:{server.server_port}', 'secret'))
    for k, (what, trouble, sent, counted) in enumerate((
        ('the line drops while it sends', {'drops': 1}, 2, 2),
        ('the line drops twice', {'drops': 2}, 3, 3),
        ('the line drops while it waits', {'drops later': 1}, 1, 1),
        ('Azure is ill for a moment', {'ill': 1}, 2, 2),
    )):
        before, _ = c._count(), seen.update(trouble, sent=10)
        r = c.read(Image.new('RGB', (300, 200), (0, k + 1, 0)))
        check(f'{what}: it still reads', [l[0] for l in r['lines']], ['EXP 30/09/2021', 'Milk'])
        check(f'{what}: how often it was sent', seen['sent'] - 10, sent)
        # nobody knows if the lost one arrived, so it is counted, to stay inside the free plan
        check(f'{what}: how many were counted', c._count() - before, counted)
    for k, (what, trouble, word) in enumerate((
        ('no connection at all', {'drops': 99}, 'No connection'), ('Azure stays ill', {'ill': 99}, '503')
    )):
        seen.update({'drops': 0, 'ill': 0, 'sent': 10}, **trouble)
        stops(what, lambda: c.read(Image.new('RGB', (300, 200), (0, 0, k + 1))), word)
        check(f'{what}: it gives up after six goes', seen['sent'] - 10, 6)
    seen.update({'drops': 0, 'ill': 0})
    nobody = Z.Azure(Path(d) / 'fourth', ('http://127.0.0.1:9', 'secret'))
    stops('nobody answers', lambda: nobody.read(photo), 'No connection')
# ---- it stays inside the free plan: 500 pictures a month, 4 MB each, one a second
check('a few pictures are kept back', 450 <= Z.MOST_A_MONTH < 500, True)
check('a little under 4 MB', 3_500_000 <= Z.MOST_BYTES <= 4_000_000, True)
check('no side over 10,000 dots', 8_000 <= Z.MOST_SIDE <= 10_000, True)
check('a little over a second between calls', 1 < WAIT <= 1.5, True)
check('sure enough from 80%', Z.SURE_ENOUGH, .8)
# ---- a picture that is too big is made smaller, but never squashed
most, Z.MOST_BYTES = Z.MOST_BYTES, 30_000
noise = Image.effect_noise((600, 300), 90)
small = Image.open(io.BytesIO(Z.as_jpeg(noise)))
check('it fits', len(Z.as_jpeg(noise)) <= 30_000, True)
check('it keeps its shape', abs(small.width / small.height - 2) < .02, True)
check('it is not made much smaller than it must be', small.width > 200, True)
Z.MOST_BYTES = most
wide = Image.open(io.BytesIO(Z.as_jpeg(Image.new('RGB', (12_000, 60)))))
check('a very wide picture is cut down to size', wide.size, (Z.MOST_SIDE, 50))
# ---- without an address it reads the private file
real, Z.settings = Z.settings, lambda: ('https://from.the.file', 'k')
with tempfile.TemporaryDirectory() as d:
    a = Z.Azure(d)
    check('address and key from the file', (a.address, a.key), ('https://from.the.file', 'k'))
Z.settings = real
# ---- "too fast": it waits as long as Azure asks, or 5 seconds if Azure does not say
for says, wait in (('7', 7), (None, 5)):
    waits, answers = [], [says, 'done']

    class Fine:
        headers = {}

        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass

        def read(self):
            return b'ok'

    def answer(r, timeout):
        says = answers.pop(0)
        if says == 'done':
            return Fine()
        head = {'Retry-After': says} if says else {}
        raise urllib.error.HTTPError(r.full_url, 429, 'too fast', head, io.BytesIO())

    before, asked = time.sleep, urllib.request.urlopen
    time.sleep, urllib.request.urlopen = waits.append, answer
    try:
        with tempfile.TemporaryDirectory() as d:
            Z.Azure(d, ('https://x.example', 'k'))._call('https://x.example/a')
    finally:
        time.sleep, urllib.request.urlopen = before, asked
    check(f'too fast, and Azure says {says}', wait in waits, True)
# ---- no connection: it waits longer each time, half a minute in all
waits, before, asked, Z.PAUSE = [], time.sleep, urllib.request.urlopen, PAUSE


def nobody_there(r, timeout):
    raise urllib.error.URLError('no internet')


time.sleep, urllib.request.urlopen = waits.append, nobody_there
try:
    with tempfile.TemporaryDirectory() as d:
        Z.Azure(d, ('https://x.example', 'k'))._call('https://x.example/a')
except SystemExit:
    pass
finally:
    time.sleep, urllib.request.urlopen = before, asked
check('no connection: how long it waits', [w for w in waits if w >= 1 and w == int(w)], [1, 2, 4, 8, 16])
# ---- which sides of a line the edge of the picture cuts off (300 x 200)
for what, box, want in (
    ('24 dots high, 2 from the edge', [100, 20, 298, 44], 'end!'),
    ('24 dots high, 3 from the edge', [100, 20, 297, 44], 'end?'),
    ('8 dots high, 1 from the edge', [100, 20, 299, 28], 'end!'),
    ('60 dots high, 5 from the edge', [100, 20, 295, 80], 'end!'),
    ('60 dots high, 7 from the edge', [100, 20, 293, 80], 'end?'),
    ('running down, just', [100, 100, 150, 199], 'top!'),
    ('nearly as wide as high', [100, 100, 170, 199], 'bottom!'),
    ('running down, right along the left side', [6, 60, 26, 160], 'top?'),
    ('running down, and it stops near the bottom', [100, 90, 120, 194], 'start? end?'),
):
    check(f'cut off: {what}', Z.cut_off(box, 300, 200), want)
check('nothing written, nothing to judge', Z.as_spots({'size': (300, 200), 'lines': []}), [])
print(f'{good} right, {bad} wrong')
sys.exit(bad > 0)
