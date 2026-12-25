"""Photos of single packs the tool had never seen: right dates and right colours, worst mistake
first. Only marks.
python marking/mark_hundred.py work/reads_hundred_[abc].json          Florence-2, which looks many
        times
python marking/mark_hundred.py --one-look work/reads_hundred_azure.json          Azure, which looks
        once
Put --photos marking/second_check.json first to mark another list of photos than the 100.
"""

import sys
import json
import datetime as dt
import collections

sys.path[:0] = ['scanner', 'practice_shelf']
import decide as D
from draw import LOOK
from right_answer import to_date, closest_year

files, which = sys.argv[1:], 'marking/hundred.json'
if files[:1] == ['--photos']:
    which, files = files[1], files[2:]
A = json.load(open('work/practice/answers.json'))
H = json.load(open(which))['photos']
T = dt.date(2021, 11, 1)
R = {}
ONCE = files[:1] == ['--one-look']
if ONCE:
    from read_azure import SURE_ENOUGH
    files, how = files[1:], {'looks': 1, 'enough': D.support(SURE_ENOUGH)}
else:
    how = {}
for f in files:
    R.update(json.load(open(f)))
C = collections.Counter()
date = collections.Counter()
COLOUR = {'out': 'red', 'fine': 'green'}
odd = []
assert set(COLOUR) <= set(LOOK), 'names must match the ones the tool draws with'
for n in H:
    a = next(x for x in A[n]['ann'] if x['cls'] == 'exp')
    t = to_date(a) or closest_year(a, T)
    d = D.decide(R[n], T, **how)
    c = COLOUR.get(d['state'], 'orange')
    really = 'out of date' if t < T else 'fine'
    C[really, c] += 1
    k = (
        'orange'
        if c == 'orange'
        else 'right date'
        if d['date'] == t
        else 'wrong date, right colour'
        if (c == 'red') == (t < T)
        else 'WRONG COLOUR'
    )
    date[k] += 1
    if k != 'right date':
        odd.append((n[5:10], a['transcription'], str(t), c, d['why']))
out = sum(v for (r, _), v in C.items() if r == 'out of date')
print(f"OUT OF DATE SHOWN GREEN: {C['out of date', 'green']} of {out}")
print(dict(date))
print(f"{'':14}{'red':>6}{'green':>7}{'orange':>8}")
for r in ('out of date', 'fine'):
    print(
        f"{r:14}" + ''.join(f'{C[r, c]:>{w}}' for c, w in (('red', 6), ('green', 7), ('orange', 8)))
    )
for o in odd:
    print('  ', *o, sep=' | ')
