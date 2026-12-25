"""Mark saved readings against the right answers. Only marks: nothing here goes back into the tool.
"""

import sys
import json
import datetime as dt
import collections

sys.path[:0] = ['scanner', 'practice_shelf']
import decide as D
from right_answer import to_date

A = json.load(open('work/practice/answers.json'))
T = dt.date(2021, 11, 1)


def mark(R):
    L = collections.defaultdict(list)
    for n, s in R.items():
        a = next(x for x in A[n]['ann'] if x['cls'] == 'exp')
        t = to_date(a)
        d = D.decide(s, T)
        k = (
            {'no date': 'no date found', 'not sure': 'not sure'}.get(d['state'])
            or ('right date' if d['date'] == t else 'WRONG DATE')
        )
        if k == 'WRONG DATE' and t and (t < T) != (d['date'] < T):
            k = 'WRONG DATE and wrong colour'
        if t and t < T and d['state'] == 'fine':
            k = 'WORST: out of date shown as fine'
        L[k].append((n, a['transcription'], t, d, s))
    return L


def load(files):
    R = {}
    for p in files:
        R.update(json.load(open(p)))
    return R


if __name__ == '__main__':
    L = mark(load(sys.argv[1:]))
    print(
        sum(map(len, L.values())),
        'packs:',
        {k: len(v) for k, v in sorted(L.items(), key=lambda x: -len(x[1]))},
    )
    for k in L:
        if k == 'right date':
            continue
        print('\n##', k)
        for n, tr, t, d, s in L[k]:
            _, scraps, _, dates, _ = D.weigh(s, T)
            print(
                '  ', n[5:10], 'printed', repr(tr), '|', d['why'], '|', {
                    '/'.join(map(str, k)): (round(v['weight'], 2), v['looks'])
                    for k, v in dates.items()
                }, 'scraps', round(sum(x['sure'] for x in scraps), 2)
            )
