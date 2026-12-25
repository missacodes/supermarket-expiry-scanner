"""Small pictures of every practice photo, on numbered sheets, to pick packs from by eye.
python marking/sheets.py FOLDER
"""

import sys
from pathlib import Path
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / 'work/practice/photos'
O = Path(sys.argv[1])
O.mkdir(parents=True, exist_ok=True)
names = sorted(p.name for p in P.glob('*.jpg'))
C, R, TW, TH = 7, 4, 280, 370
F = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 26)


def sheet(i):
    S = Image.new('RGB', (C * TW, R * TH), '#222')
    for j, n in enumerate(names[i * C * R:(i + 1) * C * R]):
        im = ImageOps.exif_transpose(Image.open(P / n)).convert('RGB')
        im.thumbnail((TW - 6, TH - 6))
        x, y = j % C * TW, j // C * TH
        S.paste(im, (x + (TW - im.width) // 2, y + (TH - im.height) // 2))
        d = ImageDraw.Draw(S)
        t = n[5:10].lstrip('0')
        d.rectangle([x + 3, y + 3, x + 12 + 15 * len(t), y + 33], fill='yellow')
        d.text((x + 7, y + 4), t, font=F, fill='black')
    S.save(O / f'sheet_{i+1:02d}.jpg', quality=85)


if __name__ == '__main__':
    k = -(-len(names) // (C * R))
    Pool(6).map(sheet, range(k))
    print(k, 'sheets of', len(names), 'photos')
