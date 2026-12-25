"""Which questions find the place where the date is printed? Marked on random practice packs."""

import sys
import json
import re
import time
import random
import itertools

sys.path[:0] = ['scanner', 'practice_shelf']
from florence import Florence
from read_pack import pieces
from PIL import Image, ImageOps

start, stop = int(sys.argv[1]), int(sys.argv[2])
f = Florence()
A = json.load(open('work/practice/answers.json'))
N = sorted(A)
random.Random(7).shuffle(N)
N = N[start:stop]
Q = [
    ('<OPEN_VOCABULARY_DETECTION>', 'date'),
    ('<OPEN_VOCABULARY_DETECTION>', 'expiry date'),
    ('<CAPTION_TO_PHRASE_GROUNDING>', 'date numbers'),
    ('<CAPTION_TO_PHRASE_GROUNDING>', 'printed date'),
    ('<CAPTION_TO_PHRASE_GROUNDING>', 'expiry date stamped on the package'),
    ('<OCR_WITH_REGION>', ''),
]
hits = {q: set() for q in Q}
secs = {q: 0 for q in Q}
for i in range(0, len(N), 10):
    packs = [
        (
            n,
            ImageOps.exif_transpose(Image.open('work/practice/photos/' + n)).convert('RGB'),
            next(x for x in A[n]['ann'] if x['cls'] == 'exp')['bbox'],
        )
        for n in N[i:i + 10]
    ]
    P = [(k, p) for k, (n, im, _) in enumerate(packs) for p in pieces(*im.size)]
    seen = f.look([packs[k][1].crop(p) for k, p in P])
    sizes = [(p[2] - p[0], p[3] - p[1]) for _, p in P]
    for q in Q:
        t = time.time()
        R = f.ask(seen, *q, sizes=sizes, longest=256 if 'OCR' in q[0] else 48)
        secs[q] += time.time() - t
        for (k, p), r in zip(P, R):
            n, im, t = packs[k]
            boxes = (
                [
                    [min(b[::2]), min(b[1::2]), max(b[::2]), max(b[1::2])]
                    for b, l in zip(r['quad_boxes'], r['labels'])
                    if len(re.findall('[0-9]', l)) >= 4
                ]
                if 'OCR' in q[0]
                else r['bboxes']
            )
            for b in boxes:
                b = [b[0] + p[0], b[1] + p[1], b[2] + p[0], b[3] + p[1]]
                o = (
                    max(0, min(b[2], t[2]) - max(b[0], t[0]))
                    * max(0, min(b[3], t[3]) - max(b[1], t[1]))
                )
                if (
                    (b[2] - b[0]) * (b[3] - b[1]) < .12 * im.width * im.height
                    and o > .5 * (t[2] - t[0]) * (t[3] - t[1])
                ):
                    hits[q].add(n)
for q in Q:
    print(f"{' '.join(q)[:60]:60} finds {len(hits[q])} of {len(N)}, {secs[q]/len(N):.2f} s a pack")
for r in (2, 3, 4):
    best = sorted(
        itertools.combinations(Q, r),
        key=lambda c: (-len(set().union(*[hits[q] for q in c])), sum(secs[q] for q in c)),
    )[:2]
    for c in best:
        print(
            r,
            'together find',
            len(set().union(*[hits[q] for q in c])),
            '|',
            [' '.join(q)[-22:] for q in c],
            f"{sum(secs[q] for q in c)/len(N):.2f} s",
        )
print('all together', len(set().union(*hits.values())))
