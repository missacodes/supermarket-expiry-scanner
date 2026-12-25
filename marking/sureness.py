"""Is Florence-2 right more often when it says it is sure? Counts every single look at every pack.
"""

import sys
import collections

sys.path[:0] = ['marking', 'scanner', 'practice_shelf']
import mark_reads as M
import decide as D
from right_answer import to_date

R = M.load(sys.argv[1:])
B = collections.defaultdict(lambda: [0, 0])
for n, spots in R.items():
    ok = {to_date(x) for x in M.A[n]['ann'] if x['cls'] in ('exp', 'prod', 'date')} - {None}
    for s in spots:
        for look in s['looks']:
            for k, v in D.one_look(look, s['box'], M.T)[0].items():
                p = v['sure']**.5
                b = min(int(p * 10 + 1e-9), 9) / 10
                B[b][0] += any(d in ok for d in k)
                B[b][1] += 1
print(len(R), 'packs')
for b in sorted(B):
    print(
        f'sureness {b:.1f} to {b+.1:.1f}: {B[b][0]:3} of {B[b][1]:3} looks right '
        f'({B[b][0]/B[b][1]:.0%})'
    )
