"""Lock away a random half of the photos for the final test.
Look-alike products stay together, so the same product is never in both halves.
Practice photos are COPIED to work/practice. All later work reads only from there.
"""

import json
import random
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
E = ROOT / 'Products-Real/evaluation'
W = ROOT / 'work'
if (W / 'split.json').exists():
    sys.exit('Already locked. Not doing it again.')
A = json.load(open(E / 'annotations.json'))
names = sorted(A)
par = {n: n for n in names}


def f(x):
    while par[x] != x:
        par[x] = par[par[x]]
        x = par[x]
    return x


for n, a, b, ea, eb in json.load(open(W / 'twins.json')):
    if n >= 25 or (ea == eb and n >= 12):
        par[f(a)] = f(b)
G = {}
for n in names:
    G.setdefault(f(n), []).append(n)
groups = sorted(G.values())
random.Random(20261223).shuffle(groups)
locked = []
practice = []
goal = len(names) // 2 + 1
for g in groups:
    (locked if len(locked) + len(g) <= goal else practice).extend(g)
json.dump(
    {'seed': 20261223, 'locked': sorted(locked), 'practice': sorted(practice)},
    open(W / 'split.json', 'w'),
    indent=0,
)
P = W / 'practice'
(P / 'photos').mkdir(parents=True)
for n in practice:
    shutil.copy2(E / 'images' / n, P / 'photos' / n)
json.dump({n: A[n] for n in sorted(practice)}, open(P / 'answers.json', 'w'))
assert not set(locked) & set(practice) and len(locked) + len(practice) == len(names)
print(
    'locked',
    len(locked),
    '| practice',
    len(practice),
    '| overlap',
    len(set(locked) & set(practice)),
)
