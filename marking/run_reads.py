"""Read a random set of practice packs and save everything the tool saw, so the rules can be
improved without reading again.
"""

import sys
import json
import random
import time
import datetime as dt
from pathlib import Path

sys.path[:0] = ['scanner']
import torch
from florence import Florence
from read_pack import read_packs
from PIL import Image, ImageOps

start, stop, out = int(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
N = sorted(json.load(open('work/practice/answers.json')))
random.Random(7).shuffle(N)
N = N[start:stop]
f = Florence()
R = {}
t = time.time()
for i in range(0, len(N), 12):
    R.update(
        zip(
            N[i:i + 12],
            read_packs(
                f,
                [
                    ImageOps.exif_transpose(Image.open('work/practice/photos/' + n)).convert('RGB')
                    for n in N[i:i + 12]
                ],
                dt.date(2021, 11, 1),
            ),
        )
    )
    json.dump(R, open(out, 'w'))
print(
    len(R), 'packs,', round((time.time() - t) / len(R), 2), 's each,', round(
        f.looks / len(R), 1
    ), 'looks each, memory', round(torch.mps.driver_allocated_memory() / 1e9, 1), 'GB'
)
