"""Mark the date rules on every printed date in the practice half (reading the answers' own text, no
pictures).
"""

import sys
import json
import datetime as dt
import collections

sys.path[:0] = ['scanner', 'practice_shelf']
from dates import read_dates
from right_answer import to_date

A = json.load(open('work/practice/answers.json'))
T = dt.date(2021, 11, 1)
c = collections.Counter()
show = collections.defaultdict(list)
for n, v in A.items():
    a = next(x for x in v['ann'] if x['cls'] == 'exp')
    t = to_date(a)
    f, scrap = read_dates(a['transcription'], T)
    if t is None:
        k = (
            'no year printed: '
            + ('not sure (right)' if not f or len(f[0]['ways']) > 1 else 'used the closest year')
        )
    elif not f:
        k = 'not found'
    elif len(f) > 1:
        k = 'WRONG: split into two'
    elif len(f[0]['ways']) > 1:
        k = 'two ways, so not sure'
    else:
        k = 'right' if f[0]['ways'][0] == t else 'WRONG date'
    c[k] += 1
    show[k].append((n[5:10], a['transcription'], str(t), [str(w) for x in f for w in x['ways']]))
for k, n in c.most_common():
    print(n, k, '' if k == 'right' else show[k][:14])
