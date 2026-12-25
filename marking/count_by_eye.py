"""The real shelves, counted by eye before the tool saw them. This is for marking only: the tool
never opens it.

A pack counts when at least half of the side facing the camera can be seen.
Left out: mirror reflections, packs hidden behind others or cut off by the photo, and loose piles.
A date counts only when the whole date is clear after zooming in. 'blurry' = print can be seen, but
the day can't be read for sure.
"""

import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]


def row(kind, y1, y2, xs, dates=None):
    return [[x1, y1, x2, y2, kind, (dates or {}).get(i)] for i, (x1, x2) in enumerate(xs)]


B = 'blurry'
MANDS = (
    row(
        'juice bottle',
        85,
        560,
        [(105, 300), (265, 460), (440, 615), (600, 795), (780, 955), (940, 1115), (1100, 1290)],
    )
    + [[97, 920, 400, 1085, 'ginger shots', None]]
    + row(
        'drink bottle',
        700,
        1100,
        [(387, 555), (527, 705), (690, 825), (803, 985), (967, 1135), (1118, 1285)],
    )
    + row('smoothie box', 1355, 1642, [(145, 375), (350, 595)])
    + row(
        'smoothie bottle',
        1253,
        1660,
        [(575, 730), (712, 860), (840, 990), (975, 1130), (1113, 1280)],
    )
    + row(
        'juice carton',
        1750,
        2160,
        [
            (185, 365), (330, 495), (475, 620), (605, 760), (740, 895), (880, 1045), (1020, 1185),
            (1155, 1310),
        ],
    )
    + row(
        'juice carton',
        2290,
        2740,
        [
            (125, 300), (270, 440), (415, 585), (560, 730), (710, 870), (850, 1020), (1005, 1165),
            (1155, 1325),
        ],
        {i: B for i in range(8)},
    )
    + row(
        'milk carton',
        105,
        477,
        [
            (1375, 1530), (1530, 1690), (1688, 1850), (1852, 2015), (2018, 2180), (2180, 2337),
            (2337, 2500),
        ],
    )
    + row(
        'milk 2 pints',
        648,
        1120,
        [
            (1335, 1495), (1490, 1650), (1648, 1808), (1805, 1965), (1962, 2125), (2188, 2345),
            (2348, 2512),
        ],
        {
            1: '2023-05-16',
            2: '2023-05-16',
            3: '2023-05-16',
            4: '2023-05-17',
            5: '2023-05-16',
            6: '2023-05-16',
        },
    )
    + row(
        'milk 2 pints',
        1222,
        1688,
        [
            (1397, 1563), (1557, 1712), (1708, 1860), (1860, 2015), (2012, 2165), (2163, 2320),
            (2318, 2472),
        ],
        {
            0: '2023-05-12',
            1: '2023-05-08',
            2: '2023-05-12',
            3: '2023-05-12',
            4: '2023-05-12',
            5: '2023-05-12',
            6: '2023-05-12',
        },
    )
    + row(
        'milk 2 pints',
        1778,
        2185,
        [
            (1298, 1462), (1460, 1613), (1610, 1757), (1757, 1897), (1897, 2038), (2038, 2180),
            (2180, 2323), (2325, 2472),
        ],
        {
            0: B,
            1: B,
            2: '2023-05-12',
            3: '2023-05-12',
            4: '2023-05-12',
            5: '2023-05-12',
            6: '2023-05-12',
            7: '2023-05-12',
        },
    )
    + row(
        'milk 2 pints',
        2305,
        2790,
        [
            (1322, 1475), (1478, 1630), (1627, 1780), (1780, 1935), (1935, 2090), (2092, 2245),
            (2247, 2405),
        ],
        {i: B for i in range(7)},
    )
    + [
        [2525, 90, 2935, 335, 'grated cheese', None],
        [3500, 20, 3895, 325, 'grated cheese', None],
        [2575, 570, 2860, 680, 'butter tub', None],
        [2565, 675, 2845, 735, 'butter tub', None],
    ]
    + row('butter', 505, 605, [(3095, 3300), (3300, 3508), (3508, 3720)])
    + row('butter', 605, 700, [(3080, 3290), (3290, 3500), (3500, 3710)])
    + [
        [2560, 895, 2855, 1015, 'butter tub', None],
        [2550, 1015, 2840, 1120, 'butter tub', None],
        [2815, 845, 3045, 920, 'soft cheese', None],
        [2845, 925, 3100, 1005, 'soft cheese', None],
        [2845, 1005, 3090, 1080, 'soft cheese', None],
        [3090, 990, 3290, 1125, 'cottage cheese', None],
        [3325, 930, 3745, 1135, 'mini cheeses', None],
        [3780, 965, 3955, 1185, 'cheese', None],
    ]
    + row('cream pot', 1258, 1398, [(2490, 2655), (2655, 2830), (2825, 2995), (3000, 3180)])
    + row('cream pot', 1375, 1502, [(2475, 2640), (2650, 2820), (2825, 2990), (3000, 3175)])
    + row('creme fraiche', 1342, 1505, [(3175, 3370), (3375, 3565)])
    + [
        [3515, 1275, 3805, 1415, 'clotted cream', None],
        [3560, 1415, 3790, 1510, 'clotted cream', None],
        [3780, 1400, 3960, 1515, 'cheese', None],
        [3770, 1510, 3940, 1595, 'cheese', None],
        [3710, 1585, 3945, 1675, 'cheese', None],
    ]
    + row(
        'milk 1 pint',
        1615,
        1895,
        [
            (2475, 2615), (2612, 2765), (2760, 2905), (2907, 3055), (3055, 3200), (3175, 3310),
            (3340, 3520), (3510, 3690),
        ],
        {2: B, 3: B, 4: B, 5: B, 6: B, 7: B},
    )
    + row(
        'milk 1 pint',
        2010,
        2215,
        [
            (2470, 2615), (2612, 2760), (2755, 2905), (2902, 3045), (3180, 3335), (3335, 3485),
            (3480, 3640),
        ],
        {1: B, 2: B, 3: B, 4: B, 5: B, 6: B},
    )
    + [
        [3640, 2060, 3850, 2385, 'feta', None],
        [3880, 1815, 4030, 1895, 'cheese', None],
        [3880, 1890, 4030, 1965, 'cheese', None],
        [3870, 1955, 4010, 2030, 'cheese', None],
    ]
    + row(
        'organic milk',
        2355,
        2850,
        [(2497, 2680), (2660, 2843), (2855, 3037), (3030, 3213), (3205, 3388)],
        {i: B for i in range(5)},
    )
    + row('flavoured milk', 2370, 2878, [(3385, 3558), (3545, 3735)], {0: B, 1: B})
)
TESCO = ([
    [0, 1440, 440, 1715, 'bacon', None],
    [1030, 1385, 1360, 1700, 'sausages', None],
    [1325, 1365, 1475, 1700, 'sausages', None],
    [10, 1965, 260, 2095, 'ready meal', None],
    [10, 2095, 225, 2195, 'ready meal', None],
    [10, 2195, 225, 2295, 'ready meal', None],
    [15, 2295, 215, 2365, 'ready meal', None],
    [290, 2005, 640, 2370, 'chicken style', None],
    [630, 2000, 950, 2350, 'chicken style', None],
    [950, 2015, 1320, 2330, 'mince', None],
    [1290, 2035, 1490, 2310, 'fish style', None],
    [145, 2615, 415, 2845, 'tofu', None],
    [415, 2615, 645, 2820, 'tofu', None],
    [245, 2840, 425, 2950, 'tofu', None],
    [425, 2820, 625, 2930, 'tofu', None],
    [640, 2595, 865, 2805, 'tofu', None],
    [855, 2590, 1085, 2790, 'tofu', None],
    [665, 2800, 875, 2970, 'tofu', None],
    [870, 2780, 1080, 2940, 'tofu', None],
    [1075, 2490, 1345, 2710, 'tofu', None],
    [1110, 2705, 1350, 2910, 'tofu', None],
    [1370, 2600, 1500, 2880, 'tofu', None],
    [190, 3160, 520, 3500, 'slices', B],
    [565, 3200, 870, 3490, 'slices', B],
    [850, 3060, 1200, 3430, 'escalopes', B],
    [1180, 3070, 1495, 3380, 'steaks', B],
    [135, 3790, 270, 4095, 'dal pot', None],
    [345, 3680, 700, 4055, 'ravioli', B],
    [855, 3620, 1215, 3830, 'cottage pie', None],
    [910, 3790, 1250, 3920, 'cottage pie', None],
    [1215, 3570, 1520, 3770, 'curry', None],
    [1270, 3760, 1520, 3855, 'curry', None],
    [180, 4300, 400, 4615, 'sausages', None],
    [400, 4275, 700, 4570, 'sausages', None],
    [700, 4265, 1005, 4490, 'bites', None],
    [940, 4110, 1235, 4425, 'eggs', None],
    [1225, 4085, 1505, 4355, 'sausage rolls', None],
    [1600, 1475, 1960, 1545, 'burgers', None],
    [1600, 1545, 1975, 1610, 'burgers', None],
    [1600, 1610, 1960, 1680, 'burgers', None],
    [1950, 1355, 2170, 1690, 'burger', None],
    [2160, 1395, 2340, 1690, 'pasta', None],
    [2370, 1455, 2610, 1800, 'pasta', None],
    [1780, 1950, 2000, 2240, 'pastrami style', None],
    [2320, 2005, 2560, 2290, 'pasta', None],
    [1660, 2570, 1950, 2840, 'tofu', None],
    [1945, 2570, 2130, 2800, 'tempeh', None],
    [2130, 2510, 2280, 2780, 'tempeh', None],
    [2265, 2535, 2370, 2690, 'sauce tub', None],
    [2310, 2710, 2485, 2835, 'sauce tub', None],
    [2795, 2530, 2912, 2660, 'sauce tub', None],
    [2795, 2665, 2912, 2795, 'sauce tub', None],
    [1750, 3010, 2010, 3300, 'falafel', None],
    [2000, 3005, 2300, 3260, 'falafel', None],
    [2260, 3060, 2490, 3260, 'gnocchi', None],
    [1660, 3600, 1870, 3790, 'pie', B],
    [2115, 3390, 2260, 3640, 'bacon style', None],
    [2310, 3530, 2580, 3870, 'lattice', None],
    [1625, 3970, 1760, 4240, 'bites', None],
    [1730, 3950, 1980, 4210, 'bites', None],
    [1830, 3810, 2020, 3920, 'pie', None],
    [1950, 3905, 2155, 4150, 'pie', None],
    [2080, 3860, 2300, 3940, 'pasty', None],
    [2100, 3900, 2370, 3995, 'pasty', None],
    [2190, 3930, 2430, 4030, 'pasty', None],
    [2200, 3990, 2400, 4080, 'pasty', None],
])
WELLCOME = (
    row('round cheese', 230, 550, [(90, 420), (400, 805), (795, 1110), (1105, 1415), (1415, 1715)])
    + row('round cheese', 3, 140, [(225, 515), (510, 765), (750, 1065), (1048, 1365), (1352, 1668)])
    + row(
        'round cheese', 125, 262, [(235, 500), (560, 785), (770, 1070), (1062, 1370), (1360, 1665)]
    )
    + [
        [1690, 165, 2035, 560, 'cheddar', None],
        [2065, 225, 2370, 575, 'blue cheese', None],
        [2375, 240, 2740, 390, 'blue cheese', None],
        [2375, 370, 2735, 475, 'blue cheese', None],
        [2370, 465, 2725, 555, 'blue cheese', None],
        [2735, 230, 3105, 380, 'blue cheese', None],
        [2760, 365, 3115, 475, 'blue cheese', None],
        [2755, 460, 3110, 555, 'blue cheese', None],
    ]
    + row('halloumi', 155, 555, [(3105, 3480), (3405, 3800), (3750, 4000)])
    + [
        [0, 1060, 260, 1310, 'mozzarella', None],
        [0, 920, 235, 1080, 'mozzarella', None],
        [60, 790, 270, 930, 'mozzarella', None],
        [220, 785, 600, 1300, 'gorgonzola', None],
        [565, 735, 860, 900, 'feta', None],
        [850, 690, 1160, 850, 'feta', None],
        [580, 900, 905, 1315, 'feta', None],
        [870, 900, 1200, 1320, 'feta', None],
        [1200, 735, 1555, 905, 'feta', None],
        [1175, 960, 1495, 1330, 'feta', None],
        [1500, 965, 1770, 1325, 'feta', '2022-08-16'],
        [1875, 980, 2230, 1320, 'feta', None],
        [2240, 980, 2570, 1345, 'feta', None],
        [2560, 970, 2950, 1360, 'paneer', None],
        [2910, 930, 3240, 1345, 'halloumi', None],
        [3220, 980, 3610, 1345, 'halloumi', None],
        [3560, 800, 3850, 1080, 'halloumi', B],
        [3560, 1060, 3860, 1335, 'halloumi', B],
    ]
    + [
        [0, 1500, 240, 1760, 'red leicester', None],
        [0, 1720, 200, 1950, 'red leicester', None],
        [145, 1690, 385, 1950, 'red leicester', None],
        [335, 1760, 550, 1960, 'stilton', None],
        [340, 1535, 560, 1690, 'stilton', None],
        [515, 1670, 800, 1970, 'round cheese', None],
        [770, 1660, 1060, 1970, 'round cheese', None],
        [1050, 1650, 1360, 1960, 'cheddar', None],
        [1130, 1480, 1400, 1640, 'cheddar', None],
        [1350, 1610, 1590, 1950, 'emmental', None],
        [1570, 1480, 1830, 1940, 'emmental', None],
        [1800, 1485, 2080, 1965, 'grana padano', None],
        [2080, 1480, 2345, 1985, 'grana padano', None],
        [2340, 1480, 2600, 1960, 'parmesan', None],
        [2600, 1480, 2860, 1970, 'grana padano', None],
        [2840, 1500, 3080, 1965, 'grana padano', None],
        [3090, 1490, 3395, 1970, 'emmental', None],
        [3340, 1510, 3780, 1980, 'comte', '2022-06-03'],
    ]
    + [
        [a, b, c, d, 'wax cheddar', None]
        for a, b, c, d in (
            (0, 2080, 170, 2230), (160, 2190, 400, 2365), (10, 2360, 280, 2600),
            (360, 2090, 520, 2215), (320, 2245, 590, 2490), (500, 2080, 730, 2230),
            (265, 2410, 510, 2595), (510, 2360, 775, 2590), (650, 2270, 870, 2430),
            (770, 2345, 1020, 2590), (870, 2190, 1100, 2380), (960, 2080, 1180, 2200),
            (985, 2365, 1245, 2590), (1090, 2245, 1310, 2430),
        )
    ]
    + [
        [a, b, c, d, 'cheddar', None]
        for a, b, c, d in (
            (1235, 2225, 1620, 2600), (1590, 2320, 1810, 2650), (1800, 2290, 2050, 2570),
            (2050, 2250, 2300, 2560), (2280, 2290, 2520, 2590), (2480, 2270, 2760, 2560),
            (1800, 2090, 2030, 2280), (2030, 2090, 2250, 2230), (2240, 2095, 2450, 2270),
            (2440, 2095, 2690, 2270), (2650, 2090, 2940, 2230), (2680, 2210, 2990, 2340),
            (2785, 2510, 3070, 2745), (3090, 2480, 3310, 2750), (3310, 2490, 3560, 2755),
            (3570, 2440, 3790, 2755), (3060, 2340, 3240, 2640), (3310, 2340, 3490, 2600),
            (3530, 2290, 3690, 2550), (2980, 2140, 3170, 2400), (3240, 2200, 3440, 2420),
            (3420, 2160, 3610, 2400),
        )
    ]
)
SHELVES = {'real_1_mands': MANDS, 'real_2_tesco': TESCO, 'real_3_wellcome': WELLCOME}


def picture(name, packs):
    """My marks: a numbered white box for each pack, and a blue one where a person can read the
    date.
    """
    im = Image.open(ROOT / f'work/real/{name}.jpg').convert('RGB')
    d = ImageDraw.Draw(im)
    k = max(im.size) / 4000
    F = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', round(34 * k))
    G = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', round(30 * k), index=1)
    for i, (x1, y1, x2, y2, _, date) in enumerate(packs, 1):
        clear = date not in (None, B)
        d.rectangle(
            (x1, y1, x2, y2),
            outline=(10, 110, 255) if clear else (255, 255, 255),
            width=round((10 if clear else 4) * k),
        )
        t = str(i)
        w = d.textlength(t, font=F)
        d.rectangle(
            (x1, y1, x1 + w + 12 * k, y1 + 38 * k),
            fill=(10, 110, 255) if clear else (255, 255, 255),
        )
        d.text((x1 + 6 * k, y1 + 2 * k), t, font=F, fill='white' if clear else 'black')
        if clear:
            t = f'{int(date[8:])}/{int(date[5:7])}/{date[2:4]}'
            w = d.textlength(t, font=G)
            d.rectangle((x1, y2 - 36 * k, x1 + w + 12 * k, y2), fill=(10, 110, 255))
            d.text((x1 + 6 * k, y2 - 33 * k), t, font=G, fill='white')
    return im


if __name__ == '__main__':
    out = {n: [{'box': p[:4], 'kind': p[4], 'date': p[5]} for p in L] for n, L in SHELVES.items()}
    json.dump(out, open(ROOT / 'work/real/by_eye.json', 'w'), indent=1)
    for n, L in SHELVES.items():
        picture(n, L).save(ROOT / f'work/show/{n}_by_eye.jpg', quality=88)
        print(
            n, len(L), 'packs |', sum(p[5] not in (None, B) for p in L), 'clear dates |', sum(
                p[5] == B for p in L
            ), 'blurry |', sum(p[5] is None for p in L), 'no date in view'
        )
