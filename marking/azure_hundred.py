"""Let Azure read the same 100 photos that Florence-2 read. Then judge both with the same date
rules, and mark them the same way.
Needs the .env file. Uses 100 of the 500 free pictures a month. If it stops half way, run it again:
it goes on where it was.
python marking/azure_hundred.py
"""

import json
import statistics
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scanner'))
from read_azure import Azure, as_spots

azure, reads, took = Azure(), {}, []
photos = json.load(open(ROOT / 'marking/hundred.json'))['photos']
for i, n in enumerate(photos, 1):
    r = azure.read(ImageOps.exif_transpose(Image.open(ROOT / 'work/practice/photos' / n)))
    reads[n] = as_spots(r)
    took.append(r['seconds'])
    print(f'{i:3} {n[5:10]}  {r["seconds"]:5.1f} s  {len(r["lines"])} lines', flush=True)
json.dump(reads, open(ROOT / 'work/reads_hundred_azure.json', 'w'), ensure_ascii=False)
print(
    f'\nAzure: {statistics.median(took):.1f} seconds a photo (middle value), {min(took):.1f} to '
    f'{max(took):.1f}\n',
    flush=True,
)
subprocess.run(
    [
        sys.executable,
        str(ROOT / 'marking/mark_hundred.py'),
        '--one-look',
        str(ROOT / 'work/reads_hundred_azure.json'),
    ],
    cwd=ROOT,
)
