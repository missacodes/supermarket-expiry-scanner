"""Does the tool choose the right colour from what it read? Made-up readings only.
python tests/test_decide.py
"""

import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scanner'))
from decide import decide, out_of_sight, same_place, same_row, touching

TODAY = dt.date(2022, 4, 5)


def line(text, top, tall=30, sure=.99):
    return text, [sure] * len(text), [100, top, 100 + tall * 6, top + tall]


def pack(*lines, looks=3):
    return (
        [{
            'box': [90, 90, 400, 300],
            'looks': [
                [(' '.join(l[0] for l in lines), sum((l[1] + [.99] for l in lines), [])), *lines]
                for _ in range(looks)
            ],
        }]
        if lines
        else []
    )


def glued(*lines, looks=3, cut='', together=None):
    """The same lines, but read in one go the line breaks are lost. cut = the sides where the first
    line is cut off, by the edge of the look, or with a "!" by the edge of the pack's own box. "?" =
    it ends right where the pack ends. together = what was read in one go, if it is not just the
    lines.
    """
    whole = together or ''.join(l[0] for l in lines)
    return [{
        'box': [90, 90, 400, 300],
        'looks': [
            [(whole, [.99] * len(whole)), (*lines[0], cut), *lines[1:]] for _ in range(looks)
        ],
    }]


def beside(a, b, right, down=0):
    """Two dates on one pack, the second one this far to the right and down."""
    return [{
        'box': [90, 90, 1400, 900],
        'looks': [[
            (f'{a} {b}', [.99] * (len(a) + len(b) + 1)),
            (a, [.99] * len(a), [100, 100, 280, 130]),
            (b, [.99] * len(b), [100 + right, 100 + down, 280 + right, 130 + down]),
        ]]
        * 3,
    }]


def said(*dates):
    """One look at one spot: its writing in one go, then the same as one line. Each date comes with
    how sure it was.
    """
    text, sure = ' '.join(d for d, _ in dates), sum(([p] * len(d) + [.99] for d, p in dates), [])
    return [(text, sure), (text, sure, [100, 100, 380, 130])]


def spot(*looks, box=(90, 90, 400, 300)):
    """One place on the pack, and every look at it. A look = its writing in one go, then its lines:
    (text, how sure, top or place, cut).
    """
    out = []
    for one_go, *lines in looks:
        look = [(one_go, [min([l[1] for l in lines], default=.99)] * len(one_go))]
        for text, sure, place, *cut in lines:
            if isinstance(place, int):
                place = [100, place, 280, place + 30]
            look.append((text, [sure] * len(text), place, *cut))
        out.append(look)
    return {'box': list(box), 'looks': out}


FRESH = ('16/08/2022', ('16/08/2022', .99, 100))  # one look that reads a date still to come
LOWER = (90, 600, 400, 800)  # another place on the same pack, further down


cases = [
    ('a date still to come', pack(line('16/08/2022', 100)), 'fine', '2022-08-16'),
    ('a date that has passed', pack(line('16/03/2022', 100)), 'out', '2022-03-16'),
    ('the day itself is still fine', pack(line('05/04/2022', 100)), 'fine', '2022-04-05'),
    (
        'made and runs out: use the later one',
        pack(line('16/08/2022', 100), line('PD 16.08.2021', 150)),
        'fine',
        '2022-08-16',
    ),
    ('only the day it was made', pack(line('PD 16.08.2021', 150)), 'not sure', None),
    ('the same, printed as FD', pack(line('0111/FD 16.01.2021', 150)), 'not sure', None),
    (
        'a printer code, 2PD1, is not a made date',
        pack(line('EXP 16.08.2022', 100), line('2PD1 10:23', 150)),
        'fine',
        '2022-08-16',
    ),
    (
        'a cheese label, PDO, is not a made date',
        pack(line('PDO 16.08.2022', 150)),
        'fine',
        '2022-08-16',
    ),
    ('the writing is too small to trust', pack(line('16.01.2021', 100, tall=11)), 'not sure', None),
    ('too small, even if it looks fine', pack(line('16.01.2023', 100, tall=11)), 'not sure', None),
    ('just big enough to trust', pack(line('16.01.2023', 100, tall=16)), 'fine', '2023-01-16'),
    ('it can be read two ways', pack(line('21.03.25', 100)), 'not sure', None),
    ('only one look saw it', pack(line('16/08/2022', 100), looks=1), 'not sure', None),
    (
        'Florence-2 was not sure of the digits',
        pack(line('16/08/2022', 100, sure=.3)),
        'not sure',
        None,
    ),
    ('a day and month, but no year or words', pack(line('04.10', 100)), 'not sure', None),
    (
        'a price beside a real date',
        pack(line('16/08/2022', 100), line('12.25', 250)),
        'fine',
        '2022-08-16',
    ),
    ('nothing to read', pack(), 'no date', None),
    (
        'PROD. DATE, then BEST BEFORE and the date',
        pack(line('PROD. DATE BEST BEFORE 08.09.2021', 100)),
        'out',
        '2021-09-08',
    ),
    (
        'BEST BEFORE and the date, then PROD. DATE',
        pack(line('BEST BEFORE 08.09.2021 PROD. DATE', 100)),
        'out',
        '2021-09-08',
    ),
    (
        'MFG and the date, then EXP and nothing',
        pack(line('MFG 08.09.2021 EXP', 100)),
        'not sure',
        None,
    ),
    (
        'EXP and nothing, then MFG and the date',
        pack(line('EXP. DATE MFG. DATE 08.09.2021', 100)),
        'not sure',
        None,
    ),
    (
        'a made word after the date, as in Korean',
        pack(line('2021.09.08 제조', 100)),
        'not sure',
        None,
    ),
    (
        '21 JUN right under 2021 JUN 12 is its year, cut short',
        [{
            'box': [90, 90, 400, 200],
            'looks': [
                [line('2021 JUN 12', 100)],
                [line('2021 JUN 12', 100)],
                [line('CU21 JUN 13:44', 128)],
                [line('CU21 JUN 13:44', 128)],
            ],
        }],
        'out',
        '2021-06-12',
    ),
    (
        'JUN 22 beside 12 JUN 22 is its end',
        [{
            'box': [90, 90, 400, 200],
            'looks': [
                [line('12 JUN 22', 100)],
                [line('12 JUN 22', 100)],
                [line('JUN 22', 100)],
                [line('JUN 22', 100)],
            ],
        }],
        'fine',
        '2022-06-12',
    ),
    (
        '28 JUN far below 2021 JUN 12 is another date',
        [{
            'box': [90, 90, 400, 600],
            'looks': [
                [line('2021 JUN 12', 100)],
                [line('2021 JUN 12', 100)],
                [line('28 JUN', 500)],
                [line('28 JUN', 500)],
            ],
        }],
        'not sure',
        None,
    ),
    (
        '21 JUN far below 2021 JUN 12: not sure',
        [{
            'box': [90, 90, 400, 600],
            'looks': [
                [line('2021 JUN 12', 100)],
                [line('2021 JUN 12', 100)],
                [line('21 JUN', 500)],
                [line('21 JUN', 500)],
            ],
        }],
        'not sure',
        None,
    ),
    (
        'the earlier date has no year, the later one does',
        pack(line('PACKED 12 JUN', 100), line('USE BY 16/08/2022', 200)),
        'fine',
        '2022-08-16',
    ),
    (
        'neither date has a year',
        pack(line('DISPLAY UNTIL 12 JUN', 100), line('USE BY 14 JUN', 200)),
        'fine',
        '2022-06-14',
    ),
    (
        'a competition that ends after the use-by date',
        pack(line('USE BY 16/03/2022', 100), line('WIN! PROMOTION CLOSES 31/12/2022', 200)),
        'out',
        '2022-03-16',
    ),
    (
        'the same, all in one run of writing',
        pack(line('OFFER ENDS 31/12/2022 USE BY 16/03/2022', 100)),
        'out',
        '2022-03-16',
    ),
    (
        'the use-by date first, then the offer',
        pack(line('USE BY 16/03/2022 OFFER ENDS 31/12/2022', 100)),
        'out',
        '2022-03-16',
    ),
    (
        'only the end of a competition can be read',
        pack(line('CLOSING DATE 31/12/2022', 100)),
        'not sure',
        None,
    ),
    ('a voucher', pack(line('VOUCHER VALID UNTIL 31.12.2022', 100)), 'not sure', None),
    (
        'BEST BEFORE END is not the end of an offer',
        pack(line('BEST BEFORE END 16/08/2022', 100)),
        'fine',
        '2022-08-16',
    ),
    (
        'validade is Portuguese for use by',
        pack(line('VALIDADE: 16/08/2022', 100)),
        'fine',
        '2022-08-16',
    ),
    (
        'win a prize, then the use-by date',
        pack(line('WIN A PRIZE! USE BY 16/08/2022', 100)),
        'fine',
        '2022-08-16',
    ),
    (
        'an offer that only some looks read',
        [{
            'box': [90, 90, 400, 300],
            'looks': [
                [line('31/12/2022', 200)],
                [line('ENDS 31/12/2022', 200)],
                [line('31/12/2022', 200)],
                [line('16/03/2022', 100)],
                [line('16/03/2022', 100)],
                [line('16/03/2022', 100)],
            ],
        }],
        'out',
        '2022-03-16',
    ),
    (
        'one line read twice, once with a slip',
        [{
            'box': [90, 90, 400, 300],
            'looks': [
                said(('16/02/2022', .8)),
                said(('16/02/2022', .4), ('16/08/2022', .85)),
                said(('16/08/2022', .85)),
            ],
        }],
        'not sure',
        None,
    ),
    (
        'DISPLAY UNTIL, and its date alone',
        pack(line('DISPLAY UNTIL 12 JUN', 100)),
        'not sure',
        None,
    ),
    ('the same, already past', pack(line('DISPLAY UNTIL 02 APR', 100)), 'not sure', None),
    ('its first letters under a light', pack(line('TIL 02 APR', 100)), 'not sure', None),
    # these would be green if the year were lost: 16 June 2022 is the closest one
    ('a curly apostrophe before the year', pack(line('16 JUN’21', 100)), 'not sure', None),
    ('a lost dot before the year', pack(line('USE BY 16.06 21', 100)), 'not sure', None),
    ('a smudge before the year', pack(line('16 JUN ㅣ2021', 100)), 'not sure', None),
    (
        'one look read DISPLAY UNTIL, the others only the date',
        [{
            'box': [90, 90, 400, 300],
            'looks': [
                pack(line('DISPLAY UNTIL 12 JUN', 100), looks=1)[0]['looks'][0],
                *pack(line('12 JUN', 100))[0]['looks'],
            ],
        }],
        'not sure',
        None,
    ),
    ('its first letters cut off', pack(line('NTIL 12 JUN', 100)), 'not sure', None),
    (
        'DISPLAY UNTIL and USE BY on one line',
        pack(line('DISPLAY UNTIL 12 JUN USE BY 14 JUN', 100)),
        'fine',
        '2022-06-14',
    ),
    (
        'a voucher that says until',
        pack(line('USE BY 14 JUN', 100), line('OFFER VALID UNTIL 31/12/2022', 200)),
        'fine',
        '2022-06-14',
    ),
    (
        'herbs: USE BY 02 APR, and 25g under it',
        glued(line('USE BY 02 APR', 100), line('25g', 150)),
        'out',
        '2022-04-02',
    ),
    (
        '26 on the next line is not its year',
        glued(line('USE BY 02 APR', 100), line('26', 150)),
        'out',
        '2022-04-02',
    ),
    (
        '26 beside it, on the same line, may be',
        glued(line('USE BY 02 APR', 100), ('26', [.99] * 2, [330, 102, 360, 131])),
        'not sure',
        None,
    ),
    (
        'a price under it, seen by one look only',
        [{
            'box': [90, 90, 400, 300],
            'looks': [
                [
                    ('USE BY 02 APR25', [.99] * 15),
                    line('USE BY 02 APR', 100),
                    ('25', [.99] * 2, [250, 150, 280, 180], 'start'),
                ],
                *[[('USE BY 02 APR', [.99] * 13), line('USE BY 02 APR', 100)]] * 4,
            ],
        }],
        'out',
        '2022-04-02',
    ),
    (
        'sideways, with 26 on the next line',
        [{
            'box': [90, 90, 300, 400],
            'looks': [[
                ('USE BY 02 APR26', [.99] * 15),
                ('USE BY 02 APR', [.99] * 13, [200, 100, 230, 300]),
                ('26', [.99] * 2, [150, 260, 180, 300]),
            ]]
            * 3,
        }],
        'out',
        '2022-04-02',
    ),
    (
        'sideways, with 26 on the same line',
        [{
            'box': [90, 90, 300, 400],
            'looks': [[
                ('USE BY 02 APR26', [.99] * 15),
                ('USE BY 02 APR', [.99] * 13, [200, 100, 230, 300]),
                ('26', [.99] * 2, [200, 320, 230, 360]),
            ]]
            * 3,
        }],
        'not sure',
        None,
    ),
    (
        '28 is too far away to be its year',
        glued(line('USE BY 02 APR', 100), line('28', 150)),
        'out',
        '2022-04-02',
    ),
    (
        'DISPLAY UNTIL and USE BY, the same day',
        pack(line('DISPLAY UNTIL 12 JUN', 100), line('USE BY 12 JUN', 200)),
        'fine',
        '2022-06-12',
    ),
    (
        'DISPLAY UNTIL can not be the later one',
        pack(line('DISPLAY UNTIL 12 JUN', 100), line('USE BY 10 JUN', 200)),
        'not sure',
        None,
    ),
    (
        'columns: both words first, then both dates',
        pack(line('DISPLAY UNTIL USE BY 12 JUN 14 JUN', 100)),
        'fine',
        '2022-06-14',
    ),
    (
        'nor is 26 L2 on the next line',
        glued(line('USE BY 02 APR', 100), line('26 L2', 150)),
        'out',
        '2022-04-02',
    ),
    (
        'the year alone on the next line',
        glued(line('USE BY 02 APR', 100), line('2023', 150)),
        'not sure',
        None,
    ),
    (
        'a date read in one go, but on no line',
        glued(
            line('USE BY O2 AP', 100),
            line('KEEP COOL', 150),
            together='USE BY 02 APR 2023KEEP COOL',
        ),
        'not sure',
        None,
    ),
    (
        'cut off at the start, but not the date',
        glued(line('FORE 16/08/2022', 100), cut='start'),
        'fine',
        '2022-08-16',
    ),
    (
        'cut off at the start, right at the date',
        glued(line('6/08/2022', 100), cut='start'),
        'no date',
        None,
    ),
    (
        'cut off at the start, right at a short date',
        glued(line('2 JUN', 100), cut='start'),
        'no date',
        None,
    ),
    (
        'cut off at the end, right at the date',
        glued(line('USE BY 16/08/20', 100), cut='end'),
        'no date',
        None,
    ),
    (
        'cut off at the end, after the date',
        glued(line('16/08/2022 L1234', 100), cut='end'),
        'fine',
        '2022-08-16',
    ),
    ('the top is cut off', glued(line('USE BY 16/08/2022', 100), cut='top'), 'no date', None),
    (
        'its year is cut off by the edge of the box',
        glued(line('USE BY 16 AUG', 100), cut='end!'),
        'not sure',
        None,
    ),
    (
        'its first digit is cut off by the box',
        glued(line('6 AUG 2022', 100), cut='start!'),
        'not sure',
        None,
    ),
    (
        'its top is cut off by the box',
        glued(line('USE BY 16/08/2022', 100), cut='top!'),
        'not sure',
        None,
    ),
    (
        'the box cuts off a word, not the date',
        glued(line('FORE 16/08/2022', 100), cut='start!'),
        'fine',
        '2022-08-16',
    ),
    (
        'a whole date, and a piece of one at the edge of the box',
        glued(line('16 MAR', 100), line('12/09/2022', 200), cut='end!'),
        'not sure',
        None,
    ),
    (
        'one look too close to the edge, four that show it whole',
        pack(line('16/08/2022', 100), looks=4) + glued(line('16/08/20', 100), looks=1, cut='end!'),
        'fine',
        '2022-08-16',
    ),
    ('a use-by date always has a day', pack(line('USE BY AUG 2022', 100)), 'not sure', None),
    (
        'the same, with the words on the line above',
        glued(line('USE BY', 100), line('AUG 2022', 150)),
        'not sure',
        None,
    ),
    ('and in numbers', pack(line('BEST BEFORE: 08/2022', 100)), 'not sure', None),
    (
        'best before END may leave the day out',
        pack(line('BEST BEFORE END AUG 2022', 100)),
        'fine',
        '2022-08-31',
    ),
    (
        'the same, with the words on the line above',
        glued(line('BEST BEFORE END:', 100), line('08/2022', 150)),
        'fine',
        '2022-08-31',
    ),
    ('a month and no words at all', pack(line('08/2022', 100)), 'fine', '2022-08-31'),
    (
        'some looks missed the day, others read it',
        pack(line('USE BY 16 AUG 2022', 100)) + pack(line('USE BY AUG 2022', 100), looks=1),
        'fine',
        '2022-08-16',
    ),
    (
        'its day may be round the edge of the pack',
        glued(line('AUG 2022', 100), cut='start?'),
        'not sure',
        None,
    ),
    (
        'there are words before it, so no day is out of sight',
        glued(line('BEST BEFORE END AUG 2022', 100), cut='start?'),
        'fine',
        '2022-08-31',
    ),
    (
        'its year may be round the edge',
        glued(line('USE BY 16 AUG', 100), cut='end?'),
        'not sure',
        None,
    ),
    (
        'its first digit may be round the edge',
        glued(line('6 AUG 2022', 100), cut='start?'),
        'not sure',
        None,
    ),
    ('only half of its year in sight', glued(line('16 AUG 20', 100), cut='end?'), 'not sure', None),
    (
        'a complete date that fills the whole width',
        glued(line('16/08/2022', 100), cut='start? end?'),
        'fine',
        '2022-08-16',
    ),
    (
        'the same, with the year first',
        glued(line('2022.08.16', 100), cut='start? end?'),
        'fine',
        '2022-08-16',
    ),
    (
        'it runs right along the bottom edge, where a price rail may hide half of it',
        glued(line('USE BY 16/08/2022', 100), cut='bottom?'),
        'not sure',
        None,
    ),
    (
        'two lines on a slope, with places that overlap',
        [{
            'box': [90, 90, 700, 200],
            'looks': [[
                ('DISPLAY UNTIL 12 JUNBEST BEFORE 14 JUN', [.99] * 39),
                ('DISPLAY UNTIL 12 JUN', [.99] * 20, [100, 100, 600, 160]),
                ('BEST BEFORE 14 JUN', [.99] * 18, [100, 125, 600, 185]),
            ]]
            * 3,
        }],
        'fine',
        '2022-06-14',
    ),
    (
        'one box round two packs: one is out of date',
        beside('16/03/2022', '16/08/2022', 700),
        'not sure',
        None,
    ),
    (
        'one box round two packs, one above the other',
        beside('16/08/2022', '16/03/2022', 0, 500),
        'not sure',
        None,
    ),
    (
        'one box round two packs, both out of date',
        beside('16/02/2022', '16/03/2022', 700),
        'out',
        '2022-03-16',
    ),
    (
        'one box round two packs, both fine',
        beside('16/07/2022', '16/08/2022', 700),
        'fine',
        '2022-08-16',
    ),
    (
        'made and use-by side by side on one line',
        beside('16/03/2022', '16/08/2022', 200),
        'fine',
        '2022-08-16',
    ),
    (
        'made, and use-by on the line under it',
        beside('16/03/2022', '16/08/2022', 0, 45),
        'fine',
        '2022-08-16',
    ),
    (
        'a use-by date, and another date far away',
        beside('USE BY 16/03/2022', '31/12/2022', 0, 600),
        'not sure',
        None,
    ),
    (
        'two dates, both read clearly in one go',
        [{'box': [90, 90, 400, 300], 'looks': [said(('16/02/2022', .9), ('16/08/2022', .9))] * 3}],
        'fine',
        '2022-08-16',
    ),
    (
        'read in one go only, and on no line at all',
        [spot(*[('16/08/2022',)] * 3)],
        'not sure',
        None,
    ),
    (
        'one line read twice in the same look, with a slip',
        [spot(*[('USE BY', ('16/03/2022', .99, 100), ('16/08/2022', .99, 104))] * 3)],
        'not sure',
        None,
    ),
    (
        'one go caught only the first of two lines',
        [spot(*[('16/08/2021', ('16/08/2021', .99, 100), ('16/08/2022', .99, 160))] * 3)],
        'fine',
        '2022-08-16',
    ),
    (
        'something unread further down, and no line that shows where',
        [spot(*[FRESH] * 3), spot(*[('30/11/20Z6',)] * 3, box=LOWER)],
        'not sure',
        None,
    ),
    (
        'one go read quite another day, and with a year',
        [spot(*[('USE BY 16 MAR 22', ('USE BY 14 JUN', .99, 100))] * 3)],
        'not sure',
        None,
    ),
    (
        'one go and line by line do not agree on the year',
        [spot(*[('USE BY 02 APR 21', ('USE BY 02 APR 23', .99, 100))] * 3)],
        'not sure',
        None,
    ),
    (
        'the date is inside a line that was not finished, and 26 may be its year',
        [spot(*[('USE BY 02 APR26 L97', ('USE BY 02 APR L97 AB', .99, None, 'end!'))] * 3)],
        'not sure',
        None,
    ),
    (
        'the line with 26 was not finished, so nobody knows where it is',
        [
            spot(
                *[(
                    'USE BY 02 APR26 L2 AB',
                    ('USE BY 02 APR', .99, 100),
                    ('26 L2 AB', .99, None, 'end!'),
                )]
                * 3
            )
        ],
        'not sure',
        None,
    ),
    (
        'a second date that one look read, beside a line that was cut off',
        [
            spot(*[FRESH] * 3),
            spot(
                ('31/03/2022 12345', ('31/03/2022', .99, 610), ('12345', .99, 700, 'end')),
                box=LOWER,
            ),
        ],
        'not sure',
        None,
    ),
    (
        'a second date that only one of two looks read',
        [spot(*[FRESH] * 3), spot(('31/03/2022', ('31/03/2022', .99, 610)), ('',), box=LOWER)],
        'not sure',
        None,
    ),
    (
        'a month only, far below a full date: two dates',
        [
            spot(*[('26 AUG 2022', ('26 AUG 2022', .99, 100))] * 3),
            spot(*[('AUG 2022', ('AUG 2022', .99, 610))] * 3, box=LOWER),
        ],
        'fine',
        '2022-08-31',
    ),
    (
        'only a space between the year and the month: this may be the 5th of a hidden month',
        [spot(*[('2022 05', ('2022 05', .99, 100))] * 3)],
        'not sure',
        None,
    ),
    (
        'the same with the year last',
        [spot(*[('05 2022', ('05 2022', .99, 100))] * 3)],
        'not sure',
        None,
    ),
    (
        'the same, but that month is over',
        [spot(*[('03 2022', ('03 2022', .99, 100))] * 3)],
        'out',
        '2022-03-31',
    ),
    (
        'one look saw the full stop, so nothing is hidden there',
        [spot(*[('2022 05', ('2022 05', .99, 100))] * 2, ('2022.05', ('2022.05', .99, 100)))],
        'fine',
        '2022-05-31',
    ),
    (
        'a month in letters and a year: the space is normal',
        [spot(*[('MAY 2022', ('MAY 2022', .99, 100))] * 3)],
        'fine',
        '2022-05-31',
    ),
    (
        'some looks missed the year, others read it',
        [
            spot(
                *[('26 DEC 2022', ('26 DEC 2022', .99, 100))] * 2,
                *[('26 DEC', ('26 DEC', .99, 100))] * 2,
            )
        ],
        'fine',
        '2022-12-26',
    ),
    (
        'a very faint something further down is junk',
        [spot(*[FRESH] * 3), spot(('30/11/20Z6', ('30/11/20Z6', .4, 610)), box=LOWER)],
        'fine',
        '2022-08-16',
    ),
    (
        'a little less faint, and it counts',
        [spot(*[FRESH] * 3), spot(('30/11/20Z6', ('30/11/20Z6', .55, 610)), box=LOWER)],
        'not sure',
        None,
    ),
    (
        'one of five looks saw something: a slip',
        [
            spot(*[FRESH] * 3),
            spot(('30/11/20Z6', ('30/11/20Z6', .99, 610)), *[('',)] * 4, box=LOWER),
        ],
        'fine',
        '2022-08-16',
    ),
    (
        'one of four looks saw it: too few to call it a slip',
        [
            spot(*[FRESH] * 3),
            spot(('30/11/20Z6', ('30/11/20Z6', .99, 610)), *[('',)] * 3, box=LOWER),
        ],
        'not sure',
        None,
    ),
    (
        'two of six looks saw it',
        [
            spot(*[FRESH] * 3),
            spot(*[('30/11/20Z6', ('30/11/20Z6', .99, 610))] * 2, *[('',)] * 4, box=LOWER),
        ],
        'not sure',
        None,
    ),
    (
        'the later of two dates has no year, so it may be a piece',
        pack(line('PACKED 16/03/2022', 100), line('USE BY 14 JUN', 200)),
        'not sure',
        None,
    ),
    (
        'the same date again, on a line that was not finished',
        [spot(*[FRESH] * 3), spot(('16/08/2022', ('16/08/2022', .99, None, 'end!')), box=LOWER)],
        'fine',
        '2022-08-16',
    ),
    (
        'another date, on a line that was not finished',
        [spot(*[FRESH] * 3), spot(('16/03/2022', ('16/03/2022', .99, None, 'end!')), box=LOWER)],
        'not sure',
        None,
    ),
    (
        'a day and month again, but its year may be hidden',
        [
            spot(*[('16 AUG 2022', ('16 AUG 2022', .99, 100))] * 3),
            spot(('16 AUG', ('16 AUG', .99, 610, 'end?')), box=LOWER),
        ],
        'not sure',
        None,
    ),
    (
        'year first: the day may be hidden',
        glued(line('2022.08', 100), cut='end?'),
        'not sure',
        None,
    ),
    (
        'year first: nothing can be missing before the year',
        glued(line('2022.08', 100), cut='start?'),
        'fine',
        '2022-08-31',
    ),
    (
        'year first, and the day is the 20th: complete',
        glued(line('2022.08.20', 100), cut='end?'),
        'fine',
        '2022-08-20',
    ),
    (
        'year first, and the day may have one more digit',
        glued(line('2022 AUG 1', 100), cut='end?'),
        'not sure',
        None,
    ),
    (
        'a code after the date, so no year is hidden',
        glued(line('USE BY 16 AUG L97', 100), cut='end?'),
        'fine',
        '2022-08-16',
    ),
    (
        'the dots are faint, but every digit is clear',
        [
            {'box': [90, 90, 400, 300], 'looks': [[(t, s), (t, s, [100, 100, 280, 130])]] * 3,}
            for t, s in [('16.08.2022', [.99, .99, .1, .99, .99, .1, .99, .99, .99, .99])]
        ],
        'fine',
        '2022-08-16',
    ),
    (
        'two looks, just sure enough',
        pack(line('16/08/2022', 100, sure=.65), looks=2),
        'fine',
        '2022-08-16',
    ),
    (
        'two looks, just not sure enough',
        pack(line('16/08/2022', 100, sure=.6), looks=2),
        'not sure',
        None,
    ),
    (
        'an old and a new date, two and a half lines apart: one pack',
        beside('16/03/2022', '16/08/2022', 0, 105),
        'fine',
        '2022-08-16',
    ),
    (
        'an old and a new date, four lines apart: maybe two packs',
        beside('16/03/2022', '16/08/2022', 0, 150),
        'not sure',
        None,
    ),
    (
        'the year is all there, so nothing is hidden after it',
        glued(line('BEST BEFORE END AUG 2022', 100), cut='end?'),
        'fine',
        '2022-08-31',
    ),
    (
        'a date read in one go only, beside a short number that was cut off',
        [
            spot(*[FRESH] * 3),
            spot(*[('USE BY 16 MAR 22 12', ('12', .99, 700, 'end'))] * 2, box=LOWER),
        ],
        'not sure',
        None,
    ),
    (
        'the same, beside a long number: the date may be a piece of that line',
        [
            spot(*[FRESH] * 3),
            spot(*[('USE BY 16 MAR 22 1234', ('1234', .99, 700, 'end'))] * 2, box=LOWER),
        ],
        'fine',
        '2022-08-16',
    ),
    (
        'two lines close together: some looks show that they are two',
        [
            spot(
                *[
                    (
                        '',
                        ('16/08/2021', .99, [100, 100, 280, 130]),
                        ('16/08/2022', .99, [100, down, 280, down + 30]),
                    )
                    for down in (112, 112, 118, 118)
                ]
            )
        ],
        'fine',
        '2022-08-16',
    ),
    (
        'only the one go shows a scrap, and its lines do not',
        [spot(*[FRESH] * 3), spot(*[('30/11/20Z6', ('NET 500', .99, 610))] * 3, box=LOWER)],
        'fine',
        '2022-08-16',
    ),
    (
        'one line has the year, another line does not',
        pack(line('02 APR 23', 100), line('USE BY 02 APR', 150)),
        'fine',
        '2023-04-02',
    ),
    (
        'faint things in two places do not add up',
        [
            spot(*[FRESH] * 3),
            spot(('', ('30/11/20Z6', .45, 610)), ('', ('30/12/20Z6', .45, 700)), box=LOWER),
        ],
        'fine',
        '2022-08-16',
    ),
    (
        'two looks read one date, a third look read another',
        [spot(*[FRESH] * 2, ('16/03/2022', ('16/03/2022', .99, 100)))],
        'not sure',
        None,
    ),
    (
        'some looks missed the first two digits of the year: 22.10.20 fits 2022.10.20',
        [
            spot(
                *[('2022.10.20', ('2022.10.20', .99, 100))] * 2,
                *[('22.10.20', ('22.10.20', .99, 100))] * 2,
            )
        ],
        'fine',
        '2022-10-20',
    ),
    (
        'the same date again, somewhere else on the pack',
        [spot(*[FRESH] * 3), spot(('16/08/2022', ('16/08/2022', .99, 610)), box=LOWER)],
        'fine',
        '2022-08-16',
    ),
]
# A reader that looks only once, like Azure. Every line comes with its place, also the first
once = [
    ('sure enough', [('USE BY 16/08/2022', .85), ('L1234', .99)], 'fine', '2022-08-16'),
    ('not sure enough', [('USE BY 16/08/2022', .75), ('L1234', .99)], 'not sure', None),
    ('the date is not on the first line', [('MILK', .99), ('16/03/2022', .9)], 'out', '2022-03-16'),
]
# When should the tool look again before it decides?   (what was read, how to look again)
again = [
    ('a date that every look read clearly', pack(line('16/08/2022', 100)), False),
    ('the same date, but none was very sure', pack(line('16/08/2022', 100, sure=.7)), 'check'),
    ('two clear dates', pack(line('16/08/2022', 100), line('PD 16.08.2021', 150)), False),
    (
        'two dates, one of them not very sure',
        pack(line('16/08/2022', 100), line('PD 16.08.2021', 150, sure=.7)),
        'check',
    ),
    ('it can be read two ways, so do not bother', pack(line('21.03.25', 100)), False),
    ('only the day it was made', pack(line('PD 16.08.2021', 150)), 'search'),
    ('nothing to read', pack(), 'search'),
]
wrong = [
    f"{name}: look again should be {want}, not {decide(spots, TODAY)['look_again']}"
    for name, spots, want in again
    if decide(spots, TODAY)['look_again'] != want
]
# Where is the writing that decided it?   (what was read, its place)
where = [
    (
        'the use-by date, not the offer',
        pack(line('USE BY 16/03/2022', 100), line('OFFER ENDS 31/12/2022', 200)),
        [[100, 100, 280, 130]],
    ),
    (
        'only an offer',
        pack(line('MILK', 100), line('OFFER ENDS 31/12/2022', 200)),
        [[100, 200, 280, 230]],
    ),
    (
        'the surest of two things nobody can read',
        pack(line('30/11/20Z6', 100, sure=.6), line('30/12/20Z6', 200)),
        [[100, 200, 280, 230]],
    ),
    ('nothing', pack(line('MILK', 100)), []),
    (
        'the line with a place, not the unfinished one that has none',
        [spot(*[('', ('16/08/2022', .99, 100), ('16/08/2022 L97 AB', .99, None, 'end!'))] * 3)],
        [[100, 100, 280, 130]],
    ),
]
for name, spots, want in where:
    if decide(spots, TODAY)['at'] != want:
        wrong.append(f"the place, {name}: {decide(spots, TODAY)['at']}, not {want}")
# What staff are told when a part may be hidden   (what was read, the reason)
SMALL = 'There may be a date, but it is too small to read. Move closer'
reasons = [
    (
        'the year may be hidden',
        glued(line('USE BY 17 FEB', 100), cut='end?'),
        'Read 17 Feb, but a part of the date may be hidden',
    ),
    (
        'the day may be hidden',
        glued(line('AUG 2022', 100), cut='start?'),
        'Read Aug 2022, but a part of the date may be hidden',
    ),
    (
        'half of every digit may be hidden',
        glued(line('USE BY 16/08/2022', 100), cut='bottom?'),
        'Read 16 Aug 2022, but a part of the date may be hidden',
    ),
    (
        'a date that could not be read at all',
        pack(line('30/11/20Z6', 100)),
        'Something looks like a date, but it could not be read',
    ),
    (
        'two readings of one date',
        [spot(*[('', ('16/03/2022', .99, 100)), ('', ('16/08/2022', .99, 100))] * 2)],
        'The different looks did not agree on the date',
    ),
    (
        'a year that may belong to it, or not',
        [spot(*[('26 DEC 2022', ('26 DEC', .99, 100), ('12345', .99, 160, 'end'))] * 3,)],
        'Read 26 Dec, but it is not clear if a year is printed too',
    ),
    (
        'a piece of a date',
        glued(line('USE BY 16/08/20', 100), cut='end'),
        'Only part of a date could be seen',
    ),
    ('words, but no date', pack(line('KEEP COOL', 100)), 'No date could be seen'),
    ('one of five looks saw a date: a slip', [spot(FRESH, *[('',)] * 4)], 'No date could be seen'),
    (
        'a very faint piece of a date',
        [spot(*[('USE BY 16/08/20', ('USE BY 16/08/20', .3, 100, 'end'))] * 2)],
        'No date could be seen',
    ),
    (
        'two dates, and neither has a year',
        pack(line('DISPLAY UNTIL 12 JUN', 100), line('USE BY 14 JUN', 200)),
        '14 Jun 2022 has not passed (the later of two dates: 12 Jun 2022 and 14 Jun 2022)',
    ),
    ('a date', pack(line('16/08/2022', 100)), '16 Aug 2022 has not passed'),
    (
        'two dates',
        pack(line('16/08/2022', 100), line('PD 16.08.2021', 150)),
        '16 Aug 2022 has not passed (the later of two dates: 16 Aug 2021 and 16 Aug 2022)',
    ),
    (
        'no year',
        pack(line('USE BY 02 APR', 100)),
        '2 Apr 2022 has passed (no year is printed, so this is the closest one)',
    ),
    (
        'the later one has no year',
        pack(line('PACKED 16/03/2022', 100), line('USE BY 14 JUN', 200)),
        'Two dates were read, but the later one, 14 Jun, has no year',
    ),
    # tiny print: there is something staff can do about it
    ('nearly a date, in tiny print', pack(line('30/11/20Z6', 100, tall=12)), SMALL),
    ('print that is just too small', pack(line('30/11/20Z6', 100, tall=17)), SMALL),
    (
        'print that is just big enough',
        pack(line('30/11/20Z6', 100, tall=18)),
        'Something looks like a date, but it could not be read',
    ),
    (
        'tiny print that runs up the pack',
        [spot(*[('', ('30/11/20Z6', .99, [100, 100, 112, 190]))] * 3)],
        SMALL,
    ),
    (
        'two readings of one date, in tiny print',
        [spot(*[('', (d, .99, [100, 100, 190, 112])) for d in ('16/03/2022', '16/08/2022')] * 2)],
        SMALL,
    ),
    (
        'tiny print, but the doubt is about bigger print too',
        pack(line('30/11/20Z6', 100, tall=12), line('30/11/20Z6', 200)),
        'Something looks like a date, but it could not be read',
    ),
    (
        'a date in tiny print',
        pack(line('16/08/2022', 100, tall=12)),
        'Read 16 Aug 2022, but the print is too small to be sure. Move closer',
    ),
    (
        'a date in good print, and tiny doubtful print beside it',
        pack(line('16/08/2022', 100), line('30/11/20Z6', 200, tall=12)),
        'Read 16 Aug 2022, but there may be another date that could not be read',
    ),
]
# Which lines stop so close to an edge, or to the pack next door, that a part may be hidden there?
# The pack is 1000 by 1500 dots, the line is 300 long and 40 tall. 0 left, 1 top, 2 right, 3 bottom
hidden = [
    ('in the middle', [300, 700, 600, 740], (), []),
    ('close to the right side', [634, 700, 934, 740], (), [2]),
    ('not that close', [625, 700, 925, 740], (), []),
    ('close to the left side', [60, 700, 360, 740], (), [0]),
    ('close to the bottom', [300, 1420, 600, 1460], (), [3]),
    ('a little higher', [300, 1417, 600, 1457], (), []),
    ('a pack begins right after it', [300, 700, 600, 740], [[636, 300, 1100, 1400]], [2]),
    ('a pack begins further on', [300, 700, 600, 740], [[640, 300, 1100, 1400]], []),
    ('a pack ends right before it', [300, 700, 600, 740], [[-200, 300, 285, 1400]], [0]),
    ('a box that begins before the line stops', [300, 700, 600, 740], [[450, 300, 900, 1400]], [2]),
    ('a box that covers nearly all of it', [300, 700, 600, 740], [[330, 300, 900, 1400]], []),
    ('a thin thing that ends there too', [300, 700, 600, 740], [[590, 300, 630, 1400]], []),
    ('a pack beside a third of its height', [300, 700, 600, 740], [[615, 727, 1100, 1400]], [2]),
    ('a pack beside less than that', [300, 700, 600, 740], [[615, 729, 1100, 1400]], []),
    ('a short pack in front, right under it', [300, 700, 600, 740], [[200, 745, 700, 1400]], [3]),
    ('a short pack in front, lower down', [300, 700, 600, 740], [[200, 760, 700, 1400]], []),
    ('a pack under a little of it', [300, 700, 600, 740], [[564, 745, 1100, 1400]], [3]),
    ('a pack under only the tip of it', [300, 700, 600, 740], [[576, 745, 1100, 1400]], []),
]
# Boxes round writing: do they hold the same line, touch, or stand side by side?
LINE = [100, 100, 300, 130]
shapes = [
    (same_place, 'the same line, a little lower', LINE, [100, 110, 300, 140], True),
    (same_place, 'half a line lower', LINE, [100, 118, 300, 148], False),
    (same_place, 'only its last part', LINE, [230, 100, 430, 130], True),
    (same_place, 'only its tip', LINE, [250, 100, 450, 130], False),
    (touching, 'the next line, almost no gap', LINE, [100, 137, 300, 167], True),
    (touching, 'the next line, with a gap', LINE, [100, 142, 300, 172], False),
    (touching, 'the next line, under its last part', LINE, [230, 132, 430, 162], True),
    (touching, 'the next line, but only its tip', LINE, [250, 132, 450, 162], False),
    (same_row, 'further on, on the same line', LINE, [320, 102, 360, 131], True),
    (same_row, 'further on, a little lower', LINE, [320, 112, 360, 142], True),
    (same_row, 'further on, on the next line', LINE, [320, 120, 360, 150], False),
    (same_row, 'writing that runs up the pack', [100, 100, 130, 154], [100, 160, 130, 190], True),
    (same_row, 'a short word across the pack', [100, 100, 130, 142], [100, 160, 130, 190], False),
]
for name, spots, want in reasons:
    got = decide(spots, TODAY)
    if got['why'] != want:
        wrong.append(f"{name}: the reason was {got['why']!r}")
    if got['small'] != ('Move closer' in want):
        wrong.append(f"{name}: is the print too small? It said {got['small']}")
for name, spots, state, date in cases:
    got = decide(spots, TODAY)
    if (got['state'], str(got['date']) if got['date'] else None) != (state, date):
        wrong.append(f"{name}: got {got['state']} {got['date']} ({got['why']})")
for name, lines, state, date in once:
    look = [
        (t, [p] * len(t), [100, 100 + 50 * i, 280, 130 + 50 * i]) for i, (t, p) in enumerate(lines)
    ]
    got = decide([{'box': [0, 0, 400, 300], 'looks': [look]}], TODAY, looks=1, enough=.8 ** 2)
    if (got['state'], str(got['date']) if got['date'] else None) != (state, date):
        wrong.append(f"one look, {name}: got {got['state']} {got['date']} ({got['why']})")
if (
    decide(pack(line('16/08/2022', 100, sure=.6)), TODAY, looks=1, enough=1.2)['why']
    != ('A date was read, but not surely enough')
):
    wrong.append('one look: the reason should be that it was not sure enough')
for name, place, packs, want in hidden:
    if out_of_sight(place, (1000, 1500), packs) != want:
        wrong.append(f'hidden? {name}: {out_of_sight(place, (1000, 1500), packs)}, not {want}')
for how, name, one, other, want in shapes:
    if how(one, other) != want:
        wrong.append(f'{how.__name__}, {name}: should be {want}')
many = 1 + sum(map(len, (cases, again, where, reasons, once, hidden, shapes)))
print('WRONG:\n  ' + '\n  '.join(wrong) if wrong else f'{many} colour cases, all right')
sys.exit(bool(wrong))
