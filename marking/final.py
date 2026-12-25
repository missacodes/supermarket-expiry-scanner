"""The final test. It can only be done once, so this keeps it honest.

    python marking/final.py open              unlocks the other half of the photos, and writes down
            exactly which version of the tool is being tested
    python marking/final.py scan final_01 ... scans the final shelves, each one only once

It refuses to open the lock if the tool has changes that are not saved, and refuses to scan if the
tool has changed since the lock was opened.
"""

import datetime as dt
import hashlib
import json
import random
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
F = ROOT / 'work/final'
OUT = ROOT / 'work/scans/final'


def tool():
    """A fingerprint of the tool: it changes if one letter of the tool changes."""
    return hashlib.sha256(
        b''.join(f.name.encode() + f.read_bytes() for f in sorted((ROOT / 'scanner').glob('*.py')))
    ).hexdigest()[:16]


def git(*a):
    return subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def unlock():
    if (F / 'opened.json').exists():
        sys.exit(f"The lock was already opened: {(F / 'opened.json').read_text()}")
    if git('status', '--porcelain', 'scanner'):
        sys.exit('The tool has changes that are not saved. Save a version first.')
    names = json.load(open(ROOT / 'work/split.json'))['locked']
    every = json.load(open(ROOT / 'Products-Real/evaluation/annotations.json'))
    (F / 'photos').mkdir(parents=True, exist_ok=True)
    for n in names:
        shutil.copy2(ROOT / 'Products-Real/evaluation/images' / n, F / 'photos' / n)
    json.dump({n: every[n] for n in names}, open(F / 'answers.json', 'w'))
    order = random.Random(20270101).sample(names, len(names))
    said = {
        'when': f'{dt.datetime.now():%Y-%m-%d %H:%M}',
        'version': git('rev-parse', '--short', 'HEAD'),
        'tool': tool(),
        'photos': len(names),
    }
    json.dump(order, open(F / 'order.json', 'w'))
    json.dump(said, open(F / 'opened.json', 'w'))
    print(
        'Opened.',
        said,
        '\nTake the packs in the order of work/final/order.json, so nobody picks the easy ones.',
    )


def scan_once(names):
    if not (F / 'opened.json').exists():
        sys.exit('The lock is still closed.')
    if tool() != json.load(open(F / 'opened.json'))['tool']:
        sys.exit(
            'The tool has changed since the lock was opened. The final test is only fair with '
            'that version.'
        )
    again = [n for n in names if (OUT / f'{n}_scanned.json').exists()]
    if again:
        sys.exit(f'Already scanned, and only once is allowed: {" ".join(again)}')
    sys.path.insert(0, str(ROOT / 'marking'))
    from scan_shelves import scan_all
    scan_all(names, OUT)


if __name__ == '__main__':
    if sys.argv[1:] == ['open']:
        unlock()
    elif sys.argv[1:2] == ['scan'] and sys.argv[2:]:
        scan_once(sys.argv[2:])
    else:
        sys.exit(__doc__)
