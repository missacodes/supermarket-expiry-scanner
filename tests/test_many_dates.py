"""Thousands of made-up labels: every common way to print a date, with all kinds of writing before
and after it.
No label may ever be read as a LATER date than the one printed: that could turn out-of-date food
green.
The right date should be found too, unless a bare number after it could be part of a year.
Then the slips a reader makes: a digit too many or one missing, the line under the date run together
with it, digits misread as letters, and stray signs between the day, the month and the year.
python tests/test_many_dates.py  (add --all for every mix, in about two minutes)
"""

import datetime as dt
import itertools
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scanner'))
from dates import ALIKE, day_missing, month_end, read_dates

WHEN = {
    dt.date(2021, 11, 1): [dt.date(2021, 8, 16), dt.date(2022, 1, 25), dt.date(2021, 10, 9)],
    dt.date(2026, 12, 24): [dt.date(2026, 12, 22), dt.date(2027, 1, 4), dt.date(2026, 11, 30)],
    # just after New Year, when most of the food was packed last year
    dt.date(2027, 1, 2): [dt.date(2026, 12, 30), dt.date(2027, 1, 5), dt.date(2026, 12, 9)],
}
STYLES = {  # how the date is printed
    '16/08/2021': '%d/%m/%Y',
    '16.08.2021': '%d.%m.%Y',
    '16-08-2021': '%d-%m-%Y',
    '16 08 2021': '%d %m %Y',
    '16. 08. 2021': '%d. %m. %Y',
    '16082021': '%d%m%Y',
    '16/08/21': '%d/%m/%y',
    '16.08.21': '%d.%m.%y',
    '16 08 21': '%d %m %y',
    '16 AUG': '%d %b',
    '16AUG': '%d%b',
    '16 AUGUST': '%d %B',
    '16 AUG 21': '%d %b %y',
    '16AUG21': '%d%b%y',
    '16 AUG 2021': '%d %b %Y',
    '16AUG2021': '%d%b%Y',
    '16-AUG-21': '%d-%b-%y',
    '16 AUGUST 2021': '%d %B %Y',
    'AUG 16 2021': '%b %d %Y',
    'AUG 16, 2021': '%b %d, %Y',
    '2021.08.16': '%Y.%m.%d',
    '2021. 08. 16': '%Y. %m. %d',
    '2021/08/16': '%Y/%m/%d',
    '2021-08-16': '%Y-%m-%d',
    '20210816': '%Y%m%d',
    '2021 08 16': '%Y %m %d',
    '08/2021': '%m/%Y',
    'AUG 2021': '%b %Y',
    '2021.08': '%Y.%m',
}
BEFORE = [
    '', 'USE BY ', 'USE BY: ', 'USE BY', 'BEST BEFORE ', 'BEST BEFORE END ', 'BBE ', 'BB ', 'EXP ',
    'EXP. ', 'EXP:', 'DISPLAY UNTIL ', 'BEST BEFORE SEE LID ', 'KEEP REFRIGERATED USE BY ',
    '10:15 ', 'L1234 10:15 ', '2 PINTS ', '500g ', '500 g ', 'LOT 7 ', 'L2 ', '1.13L ', '£1.25 ',
    '12 ', '4 PACK ', 'STORE BELOW 5°C USE BY ', 'EAT WITHIN 3 DAYS ', '0412 ', 'UK AB123 EC ',
]
AFTER = [
    '', ' 10:15', ' 10.15', ' 04:10', ' 22:07 L2', ' L1234', ' L1 2345', ' L21228', ' 500g',
    ' 500 g', ' 1.13L', ' 2 PINTS', ' 568ml', ' £1.25', ' £12.25', ' 12.25', ' 1.25', ' A1',
    ' B12 12.25', ' 3', ' 3 1', ' 12', ' 12 1', ' 09', ' UK AB123 EC', ' GB 2045',
    ' KEEP REFRIGERATED', ' 4%', ' 88% BEEF', ' 7 A', ' PLANT 0412', ' T3 11/4', ' 011',
    ' 0800 123456',
]


# after "16 AUG", these could be a broken year. So the tool is not sure
UNCLEAR = {' 3', ' 3 1', ' 12', ' 12 1', ' 09', ' 7 A', ' 011'}


def check(every):
    late, missed, n = {}, Counter(), 0
    for today, days in WHEN.items():
        for i, (
            (name, style), before, after
        ) in enumerate(itertools.product(STYLES.items(), BEFORE, AFTER)):
            for day in days if every else [days[i % 3]]:
                right = month_end(day.year, day.month) if '%d' not in style else day
                text = before + day.strftime(style).upper() + after
                n += 1
                ways = [
                    w
                    for f in read_dates(text, today)[0]
                    for w in ([] if right in f['ways'] else f['ways'])
                ]
                if any(w > right for w in ways):
                    late.setdefault((name, before, after), (text, [str(w) for w in ways]))
                elif (
                    not any(right in f['ways'] for f in read_dates(text, today)[0])
                    and not (after in UNCLEAR and '%y' not in style.lower())
                ):
                    missed[name, before if '%d' not in style else '', after] += 1
    return n, late, missed


def slips(every):
    """The same dates with one digit too many, or one missing, anywhere. The tool may give up on
    these, but it may not read a later date.
    """
    late, n = {}, 0
    for today, days in {
        dt.date(2021, 11, 1): [dt.date(2021, 8, 6), dt.date(2021, 10, 4), dt.date(2022, 1, 25)],
        dt.date(2026, 12, 24): [dt.date(2026, 11, 3), dt.date(2026, 12, 20)],
        dt.date(2027, 1, 2): [dt.date(2026, 11, 3), dt.date(2026, 12, 31)],
    }.items():
        for (name, style), day, before, after in itertools.product(
            STYLES.items(),
            days,
            ['', 'USE BY ', 'EXP:'],
            ['', '10:15', ' 10:15', 'L2', ' 12.25', ' 500g'] if every else ['', '10:15', 'L2'],
        ):
            right = month_end(day.year, day.month) if '%d' not in style else day
            s = day.strftime(style).upper()
            at = [i for i, c in enumerate(s) if c.isdigit()]
            for bad in {
                s[:i] + d + s[i:]
                for i in at + [at[-1] + 1]
                for d in ('0123456789' if every else '0123')
            } | {s[:i] + s[i + 1:] for i in at}:
                n += 1
                found = read_dates(before + bad + after, today)[0]
                if any(
                    right not in f['ways'] and max(f['ways']) > right and len(f['ways']) == 1
                    for f in found
                ):
                    late.setdefault(
                        (name, before, after),
                        (
                            before + bad + after,
                            [str(w) for f in found for w in f['ways']],
                            'printed',
                            str(right),
                        ),
                    )
    return n, late


# a time or a price right after the date, with a dot, a dash or a slash where the space should be
STUCK_ON = [
    gap + x
    for gap in ('.', '. ', '-', '/', ',', ' .', ' - ', ', ')
    for x in ('12.25', '10.05', '12:25', '10:05', '09.30', '12-25', '11/04', '12', '1.25')
]


def stuck_on(every):
    """16 AUG 2021.12.25 looks like 25 December. The tool may say it can be read two ways, but one
    of the two must be the date that is printed.
    """
    late, n = {}, 0
    for today, days in WHEN.items():
        for i, (
            (name, style), before, after
        ) in enumerate(itertools.product(STYLES.items(), ['', 'USE BY ', 'EXP '], STUCK_ON)):
            for day in days + [dt.date(2020, 10, 21)] if every else [days[i % 3]]:
                right = month_end(day.year, day.month) if '%d' not in style else day
                text = before + day.strftime(style).upper() + after
                n += 1
                worse = [
                    max(f['ways'])
                    for f in read_dates(text, today)[0]
                    if right not in f['ways'] and max(f['ways']) > right
                ]
                if worse:
                    late.setdefault((name, after), (text, str(worse[0]), 'printed', str(right)))
    return n, late


# A sign that does not belong in a date: a smudge, a slash that was misread, or a curly apostrophe.
# Three of them are letters: Korean, Arabic and Chinese
STRAY = [
    *'’‘`´"“”*_~=+([{<>•°\\|;!#&^–—−…。،¦%@$£€?ㅣ١年', "''", '--', '..', '.,', '//', '::', 'x', 'e'
]
PARTS = [
    ('%d', '%b', '%Y'), ('%d', '%b', '%y'), ('%b', '%d', '%Y'), ('%b', '%d', '%y'),
    ('%Y', '%b', '%d'), ('%d', '%m', '%Y'), ('%d', '%m', '%y'), ('%Y', '%m', '%d'),
]
A_TIME = ['', ' 12.25', ' 10:15', '12.25', ' 12 25']  # after the date


def stray(every):
    """16 JAN’21 is 2021. If the year is not seen as a year, the closest one is taken, and that may
    be a year too late. And 16’01 2021 12.25 is not 25 December.
    """
    late, n = {}, 0
    for today, days in WHEN.items():
        old = [today - dt.timedelta(290), today - dt.timedelta(8)]
        for i, (parts, sign, room, at, usual, before) in enumerate(
            itertools.product(
                PARTS, STRAY, ('%s', ' %s', '%s ', ' %s '), (0, 1), (' ', '.', '/'), ('', 'USE BY ')
            )
        ):
            for j, day in enumerate(old + days if every else [old[i // 2 % 2]]):
                gaps = [usual, usual]
                gaps[at] = room % sign
                a, b, c = (day.strftime(p).upper() for p in parts)
                text = before + a + gaps[0] + b + gaps[1] + c + A_TIME[(i // 2 + j) % 5]
                n += 1
                worse = [
                    max(f['ways'])
                    for f in read_dates(text, today)[0]
                    if day not in f['ways'] and max(f['ways']) > day and not day_missing(f, text)
                ]
                if worse:
                    late.setdefault((parts, sign), (text, str(worse[0]), 'printed', str(day)))
    return n, late


# The line under the date, when the line break between them is lost. Last: is it a bare number that
# could just as well be a year? Then the words can't tell, and decide.py looks at where the lines
# are.
BELOW = {
    **dict.fromkeys(
        [
            '25g', '30g', '24g e', '28g', '30 g', '25ml', '30ml', '25cl', '27 g', '24 SLICES',
            '30 PACK', '25 PIECES', '28 DAYS', '25 MINS', '24 TEA BAGS', '30 EGGS', '26 SERVINGS',
            '4 x 125g', '24 x 330ml', '2 x 30g', '6 PACK', '27% FAT', '30p OFF', '25p', '£25',
            'D256', 'L3485 03:59', '19:08 D3', 'G171', 'KEEP REFRIGERATED', 'BEST BEFORE',
            '0.685 kg', '£8.30/kg', '2 PINTS', '1L', '2L', 'SERVES 2', '20-25 mins', '25-30 MINS',
            '30 DAYS FROM DELIVERY', '3 OF YOUR 5 A DAY', '100% BEEF', '30.5g', '25,5 g', '29.99',
            '£27.50', '28 DAY AGED', 'SIRLOIN 28 DAY', 'x 30', '(30g)',
        ],
        False,
    ),
    **dict.fromkeys(['28', '30', '27 L2', '26 A'], True),
}
SHORT = [
    '%d %b', '%d%b', '%d %B', '%d %b %y', '%d%b%y', '%d %b %Y', '%d/%m/%Y', '%d.%m.%Y', '%d/%m/%y',
    '%d.%m.%y', '%d %m %y', '%d %m %Y', '%Y.%m.%d', '%Y/%m/%d', '%d-%b-%y', '%b %d %Y', '%b %d',
    '%m/%Y', '%b %Y', '%d/%m',
]
SOON = {
    dt.date(2021, 11, 1): [
        dt.date(2021, 8, 16), dt.date(2022, 1, 25), dt.date(2021, 10, 9), dt.date(2021, 1, 16)
    ],
    dt.date(
        2026, 12, 24
    ): [dt.date(2026, 12, 22), dt.date(2027, 1, 4), dt.date(2026, 11, 30), dt.date(2026, 2, 10)],
}


def _later(text, right, today):
    return [
        f['ways'][0]
        for f in read_dates(text, today)[0]
        if right not in f['ways']
        and len(f['ways']) == 1
        and f['ways'][0] > right
        # USE BY/08/2021: decide.py asks this too, and is not sure
        and not day_missing(f, text)
    ]


def _printed(every):
    for today, days in SOON.items():
        for style, day in itertools.product(SHORT, days if every else days[:2]):
            # with no year, only dates that are clearly closest
            if re.search('%[yY]', style) or abs((day - today).days) < 150:
                yield (
                    today,
                    style,
                    month_end(day.year, day.month) if '%d' not in style else day,
                    day.strftime(style).upper(),
                )


def run_together(every):
    late, n = {}, 0
    for today, style, right, printed in _printed(every):
        for (below, like_a_year), above, space in itertools.product(
            BELOW.items(),
            [
                '', 'USE BY ', 'USE BY', 'BEST BEFORE', 'BB ', 'DISPLAY UNTIL ', '30g', '25 g ',
                '24 PACK ', 'KEEP REFRIGERATEDUSE BY ',
            ]
            if every
            else ['', 'USE BY', '30g'],
            ['', ' '],
        ):
            if like_a_year and not re.search('%[yY]', style):
                continue
            n += 1
            bad = _later(above + printed + space + below, right, today)
            if bad:
                late.setdefault(
                    (style, below),
                    (above + printed + space + below, str(bad[0]), 'printed', str(right)),
                )
    return n, late


def misread(every):
    """Up to three digits misread as letters."""
    late, n, letters = (
        {}, 0, {d: [c for c, x in ALIKE.items() if x == d and c != '|'] for d in '0123456789'}
    )
    for today, style, right, printed in _printed(every):
        at = [i for i, c in enumerate(printed) if letters.get(c)]
        for k in (1, 2, 3) if every else (1, 2):
            for spots in itertools.combinations(at, k):
                for new, above, after in itertools.product(
                    itertools.product(*(letters[printed[i]][:1 if k > 1 else 9] for i in spots)),
                    ['', 'USE BY ', 'BEST BEFORE'],
                    ['', ' L2', ' 10:15'],
                ):
                    bad = list(printed)
                    for i, c in zip(spots, new):
                        bad[i] = c
                    n += 1
                    text = above + ''.join(bad) + after
                    worse = _later(text, right, today)
                    if worse:
                        late.setdefault(style, (text, str(worse[0]), 'printed', str(right)))
    return n, late


def no_day(every):
    """The day can't be read, or only one of its two digits. "XX AUG 2021" is not the whole month.
    """
    late, n = {}, 0
    for today, style, right, printed in _printed(every):
        if '%d' not in style:
            continue
        a, b = f'{right:%d}'
        at = (
            printed.rindex(a + b)
            if style == '%Y.%m.%d' or style == '%Y/%m/%d'
            else (printed.index(' ') + 1 if style.startswith('%b') else 0)
        )
        assert printed[at:at + 2] == a + b
        junk = [
            'XX', 'X', '?', '??', '#', 'HGN', 'Higho', 'K', 'U|', '*', *(
                x + b for x in 'X?#K'
            ), *(a + x for x in 'X?#K'),
        ]
        # in AUG 9G 2021, the day may well be the 9th
        junk += [] if style.startswith('%b') else ['9G', '9gw']
        # with nothing at all there, only the gap after it can tell: /08/2021
        junk += [''] if re.match('%d[./-]%[mb]', style) else []
        for junk, above, after in itertools.product(
            junk, ['', 'USE BY ', 'USE BY', 'EXP:', 'L2 ', 'BEST BEFORE '], ['', ' L2', ' 10:15'],
        ):
            n += 1
            text = above + printed[:at] + junk + printed[at + 2:] + after
            worse = _later(text, right, today)
            if worse:
                late.setdefault((style, junk), (text, str(worse[0]), 'printed', str(right)))
    return n, late


if __name__ == '__main__':
    n, late, missed = check('--all' in sys.argv)
    show = next((int(a) for a in sys.argv[1:] if a.isdigit()), 0)
    if show:
        print(
            *[f'   {k}: {v}' for k, v in list(late.items())[:show]],
            *[f'   missed {k}: {v}' for k, v in missed.most_common(show)],
            sep='\n',
        )
    print(
        f'{n} labels: {len(late)} read as a later date than the one printed, '
        f'{sum(missed.values())} not read'
    )
    m, slipped = slips('--all' in sys.argv)
    print(*[f'   {k}: {v}' for k, v in list(slipped.items())[:show or 5]], sep='\n')
    print(
        f'{m} labels with a digit too many or one missing: {len(slipped)} read as a later date '
        f'than the one printed'
    )
    bad = bool(late or slipped)
    for what, test in (
        ('with a time or a price stuck to the date', stuck_on),
        ('with the line under the date run together with it', run_together),
        ('with digits misread as letters', misread),
        ("with a day that can't be read", no_day),
        ('with a stray sign between two parts', stray),
    ):
        m, worse = test('--all' in sys.argv)
        bad |= bool(worse)
        print(
            *[f'   {k}: {v}' for k, v in list(worse.items())[:show or 5]],
            sep='\n' if worse else '',
            end='\n' if worse else '',
        )
        print(f'{m} labels {what}: {len(worse)} read as a later date than the one printed')
    sys.exit(bad)
