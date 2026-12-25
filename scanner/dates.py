"""The rules for dates, in one place.

- Year first (2021.09.30) or day first (30/09/2021, the UK way). A month in letters is always clear.
- If a date can be read two ways (21.03.25 is March 2021 or March 2025), the tool is not sure.
- A date more than 3 years ago or 5 years ahead is a misread: food is not sold with a date that far
  away.
- Only a month and a year: use the last day of that month. But a use-by date always has a day, so
  USE BY AUG 2022 is not all of it.
- Two dates on a pack: use the later one. If only one of the two can be read, the tool is not sure.
- No year printed, such as 28 DEC, or 01.30 18:04 with the time: use the year that puts it closest
  to today.
- DISPLAY UNTIL is for the shop. There is always a use-by or best-before date with it, so on its own
  it is not enough.
- A number beside a date may be a weight, a count or a code, not its year. If it could be either,
  the tool is not sure.
- A pack is fine on its date. It is out of date the day after.
"""

import calendar
import datetime as dt
import re

MONTHS = {m.upper(): i for i, m in enumerate(calendar.month_abbr) if m}
MONTHS.update({m.upper(): i for i, m in enumerate(calendar.month_name) if m})
MONTHS['SEPT'] = 9
MON = '(' + '|'.join(sorted(MONTHS, key=len, reverse=True)) + ')'
# a line break can get lost: BEST BY, then MAR 01/22, is read as BEST BYMAR 01/22
NEW_WORD = r'(?:(?<![A-Z])|(?<=\sBY)|(?<=BEFORE))'
SEP = r'\s*[.,/\-·]?\s*'  # the gap between two parts of a date; it may be empty
YEARS_BACK, YEARS_AHEAD = 3, 5
# Words for the day it was made. PACKED ON is one, but PACKED IN A PROTECTIVE ATMOSPHERE is not. The
# T of PACK DATE is often misread. PD or FD only counts right before a date: "2PD1" is a printer's
# code
MADE = re.compile(
    r'(?<![A-Z])(?:PROD?|PRD|PRODUCTION|MF[GD]|MANU?F|MANUFACTUR(?:E|ING)|PKD|'
    r'PACK(?:ING)?\s?D[A-Z]{1,2}E|'
    r'(?:PACKED|PRODUCED|MANUFACTURED)(?!\s(?:IN|AT|BY|FOR|FROM|UNDER|WITH)(?![A-Z]))|'
    r'(?:MADE|BAKED|FROZEN|BOTTLED|ROASTED)\s?(?:ON|:))(?![A-Z])|제조|'
    r'(?<![A-Z0-9])[PF]D(?=\W{0,3}[0-9]{2})',
    re.I,
)
# the last two are Portuguese and Turkish
WORDS = (
    r'USE\s?BY|BEST\s?(?:BEFORE|BY)|(?<![A-Z])BBE?(?![A-Z])|(?<![A-Z])EX[PD]|VALIDADE|S\.\s?K\.\s?T'
)
USE_BY = re.compile(WORDS + r'|DISPLAY\s?UNTIL', re.I)
PROPER = re.compile(WORDS + '|BEFORE', re.I)
# UNTIL, even with its first letters cut off. But LENTIL is food
SHOWN = re.compile(r'(?<!E)NTIL|(?<![A-Z])TIL(?![A-Z])', re.I)
OFFER = re.compile(
    r"PROMO|(?<![A-Z])OFFERS?(?![A-Z])|(?<![A-Z])WIN(?![A-Z])|PRIZE|COMPETITION|"
    r"(?<![A-Z])CLOS(?:ES|ING)(?![A-Z])|(?<![A-Z])ENDS(?![A-Z])|(?<![A-Z])VALID(?![A-Z])|VOUCHER|"
    r"COUPON|REDEEM|T&C|COPYRIGHT|©",
    re.I,
)


def _last(rx, words):
    return max((m.end() for m in rx.finditer(words)), default=-1)


def of_an_offer(text, at, start=0):
    """Is the date at this place the end of an offer or a competition? Only the words between it and
    the date before it count, and the last ones win.
    """
    return _last(OFFER, text[start:at]) > _last(USE_BY, text[start:at])


def label_of(text, at, start=0):
    """'shown' if DISPLAY UNTIL belongs to the date at this place, 'proper' if USE BY or the like
    does. Only the words between it and the date before it count, and the last ones win.
    """
    shown, proper = _last(SHOWN, text[start:at]), _last(PROPER, text[start:at])
    return 'shown' if shown > proper else 'proper' if proper > 0 else ''


def day_made(text, at):
    """Is the date at this place the day the food was made? The last words before it win: PROD. DATE
    BEST BEFORE 08.09.2021 is a best-before date. The word may also come after the date.
    """
    return bool(MADE.search(text)) and _last(MADE, text[:at]) >= _last(USE_BY, text[:at])


NEEDS_DAY = re.compile(r'(?:USE\s?BY|BEST\s?BEFORE)(?:\s?DATE)?\W{0,3}$', re.I)


def day_missing(found, text):
    """USE BY AUG 2022: a part must be out of sight. By UK law a use-by date always has a day, and
    BEST BEFORE may only leave it out if it says BEST BEFORE END (Regulation 1169/2011, Annex X).
    """
    return found['kind'] == 'month only' and bool(NEEDS_DAY.search(text[:found['at']]))


def _date(y, m, d):
    try:
        return dt.date(y, m, d)
    except ValueError:
        return None


def month_end(y, m):
    return dt.date(y, m, calendar.monthrange(y, m)[1]) if 1 <= m <= 12 else None


SHORT = [m.upper() for m in calendar.month_abbr[1:]]
WORD_BY_DATE = re.compile(
    r'(?<![A-Z0-9])([A-Z0-9]{3})(?=\s*[.,/\-]?\s*[0-3]?[0-9]\s*[.,/\-]?\s*20[12][0-9])|'
    r'(?<=[0-9])(\s*[.,/\-]?\s*)([A-Z][A-Z0-9]{2}|[A-Z0-9]{2}[A-Z])(?=\s*[.,/\-]?\s*20[12][0-9])',
    re.I,
)
LABELS = {'EXP', 'EXD', 'BBE', 'BBD', 'END', 'PRD', 'PRO', 'MFG', 'MFD', 'USE', 'LOT'}

ALIKE = dict(zip('OQDIL|ZASGTB', '000111245678'))  # letters that digits are misread as
# a zero and the letter O look the same
ZERO = [
    (re.compile(r'(?<![0-9])([0-3]?[0-9]\s*[.,/\-]?\s*)(?:0CT|OC7)(?![A-Z])', re.I), 'OCT'),
    (re.compile(r'(?<![0-9])([0-3]?[0-9]\s*[.,/\-]?\s*)N0V(?![A-Z])', re.I), 'NOV'),
]


def _digits(word):
    """The digits this may really be, if some were misread as letters: Z1 may be 21, and I6 may be
    16. None if there is no such letter in it, or if it can't be a number.
    """
    d = ''.join(ALIKE.get(c, c) for c in word.upper())
    return d if d.isdigit() and not word.isdigit() else None


def mend_months(text):
    """Put right a month with one letter misread, such as NOW for NOV, or 0CT for OCT. If it could
    be two months (JUL or JUN), leave it alone.
    """
    # 100CT may be a count of 100
    for rx, month in ZERO:
        text = rx.sub(
            lambda m: m.group(0) if re.match(
                '[123]0$', m[1]
            ) and not LABEL.search(text[:m.start()]) else m[1] + month, text
        )
    # 1O DEC
    text = re.sub(
        r'(?<![A-Z0-9])([0-3])O(?=\s*[.,/\-]?\s*' + MON + ')', r'\g<1>0', text, flags=re.I
    )

    def mend(m):
        word = m.group(1) or m.group(3)
        w = word.upper()
        close = [x for x in SHORT if sum(a != b for a, b in zip(w, x)) == 1]
        # MAR is one letter away from MAY, but it is a month already
        if w in SHORT or len(close) != 1:
            return m.group(0)
        return m.group(0).replace(word, close[0])

    return WORD_BY_DATE.sub(mend, text)


# right before a date
LABEL = re.compile(
    r'(?:(?:USE|BEST)\s?BY|BEFORE|NTIL|(?<![A-Z])BBE?|'
    r'(?<![A-Z])EXP(?:IRY)?|S\.\s?K\.\s?T)(?:\s?(?:END|DATE))?\s?[:.]?\s*$',
    re.I,
)
UNIT = r'(?:G|KG|ML|CL|L|LITRES?|PINTS?|PTS?|OZ|LB|SLICES?|PACK|%)(?![A-Z0-9])'
# 24 SLICES, 30g, 24 x 330ml: a weight or a count, so not the year of the date above it
COUNT = (
    r'(?:(?:KGS?|MG|ML|CL|LITRES?|LTRS?|PINTS?|PTS?|OZ|LBS?|SLICES?|PACKS?|PK|PIECES?|PCS?|DAYS?|'
    r'HOURS?|HRS?|MIN(?:UTE)?S?|SERVINGS?|PORTIONS?|EGGS?|(?:TEA\s?)?BAGS?|SACHETS?|CANS?|TINS?|'
    r'BOTTLES?|ROLLS?|TABLETS?|CAPSULES?|KCAL|KJ|CALORIES|PENCE)(?![A-Z])'
    r'|%|X\s?[0-9]|[GLP](?!\s?[0-9A-Z])|(?-i:(?:k?g|m?l|cl|p)(?![a-z])))'
)


def _patterns():
    B, E = r'(?<![0-9])', r'(?![0-9])'
    EY = E + r'(?!\s?' + COUNT + ')'
    Y4 = r'(20[0-9]{2})'
    D2 = r'([0-9]{2})'
    D1 = r'([0-9]{1,2})'
    # "18:00" and "23 .59" are times, and "20/2" is a broken 2022
    GAP = r'(\s*[.,/\-·]\s*|\s+)'
    NOT_TIME = r'(?!\s?[:.]\s?[0-9])(?![/,\-·][0-9])'
    return [  # (name, what it looks like, how to read it -> every reading that makes sense)
        (
            'year first',
            B + Y4 + SEP + D2 + SEP + D2 + E + r'(?!\s?:\s?[0-5][0-9](?![0-9]))',
            lambda g: [_date(int(g[0]), int(g[1]), int(g[2]))],
        ),
        (
            'year first',
            B + Y4 + r'\s*[.,/\-·]\s*' + D2 + r'\s*:\s*' + D2 + E,
            lambda g: [_date(int(g[0]), int(g[1]), int(g[2]))],
        ),  # a dot misread as a colon
        (
            'year first',
            B + Y4 + r'\s*:\s*' + D2 + r'\s*[.,/\-·]\s*' + D2 + E,
            lambda g: [_date(int(g[0]), int(g[1]), int(g[2]))],
        ),
        (
            'day first',
            B + D2 + SEP + D2 + SEP + Y4 + E,
            lambda g: [_date(int(g[2]), int(g[1]), int(g[0]))],
        ),
        (
            'month name',
            B + D1 + SEP + MON + SEP + Y4 + E,
            lambda g: [_date(int(g[2]), MONTHS[g[1].upper()], int(g[0]))],
        ),
        (
            'month name',
            NEW_WORD + MON + SEP + D1 + SEP + Y4 + E,
            lambda g: [_date(int(g[2]), MONTHS[g[0].upper()], int(g[1]))],
        ),
        (
            'month name',
            B + Y4 + SEP + MON + SEP + D1 + E,
            lambda g: [_date(int(g[0]), MONTHS[g[1].upper()], int(g[2]))],
        ),
        (
            'month only',
            NEW_WORD + MON + SEP + Y4 + E,
            lambda g: [month_end(int(g[1]), MONTHS[g[0].upper()])],
        ),
        (
            'month name',
            B + D1 + SEP + MON + SEP + D2 + EY + NOT_TIME,
            lambda g: [_date(2000 + int(g[2]), MONTHS[g[1].upper()], int(g[0]))],
        ),
        (
            'month name',
            r'(?<![0-9])(?<![0-9][\s.,/\-])' + NEW_WORD + MON + SEP + D1 + GAP + D2 + EY + NOT_TIME,
            lambda g: [_date(2000 + int(g[3]), MONTHS[g[0].upper()], int(g[1]))],
        ),
        (
            'two digits',
            B + r'(?<![0-9][.,:])' + D2 + GAP + D2 + GAP + D2 + EY + NOT_TIME,
            lambda g: [
                _date(2000 + int(g[4]), int(g[2]), int(g[0])),
                _date(2000 + int(g[0]), int(g[2]), int(g[4])),
            ] if g[1].strip() == g[3].strip() else [],
        ),
        ('month only', B + D2 + GAP + Y4 + E, lambda g: [month_end(int(g[2]), int(g[0]))]),
        (
            'month only',
            B + Y4 + GAP + D2 + r'(?!\s*[.,/\-·:]?\s*[0-9])',
            lambda g: [month_end(int(g[0]), int(g[2]))],
        ),
    ]


PATTERNS = [(n, re.compile(p, re.I), f) for n, p, f in _patterns()]
# Dates with no year. What follows must not be a year that could not be read, but it may be a time.
NO_YEAR_AFTER = r"(?:(?=\s*[0-9]{1,2}\s?:\s?[0-9]{2})|(?!\s*[.,/\-·:']?\s*[0-9]))"
NOT_MAY = r'(?!\s*(?:CONTAIN|BE\b|ALSO|CAUSE|VARY|NOT\b|HAVE|STILL))'  # "SERVES 2 MAY CONTAIN NUTS"
DAY_MONTH = re.compile(r'(?<![0-9])([0-9]{1,2})' + SEP + MON + NOT_MAY, re.I)


# the signs that belong between the parts of a date
USUAL = ".,/-·:'"
# Anything that may stand there by mistake: a space, another sign, or a letter that is not Latin,
# because a slash can be read as one. A # is not in it: it covers a date that was read already
ODD = '[^A-Za-z0-9#]'


def _a_year(digits, lo, hi):
    """Could these digits be a year, or a piece of one? There may be a digit too many in front."""
    return (
        digits[:2] == '20'
        or any(len(d) == 2 and lo.year <= 2000 + int(d) <= hi.year for d in (digits, digits[1:]))
    )


def _hidden(text, lo, hi, days=False):
    """Does this start with a year whose digits were misread as letters, such as Z1 or ZO21? days:
    or with such a day?
    """
    word = re.match(r"\s?[.,/\-·:']?\s?([0-9A-Z|]+)", text, re.I)
    word = word[1] if word else ''
    d, four = _digits(word), _digits(word[:4])
    return bool(
        d and (_a_year(d, lo, hi) or days and 0 < int(d) < 32)
        or four and four[:2] == '20'
        # Z1345: the year 21, then a code
        or word[:1] in 'Zz' and word[1:].isdigit() and _a_year('2' + word[1], lo, hi)
    )


PRICE = re.compile(r'\s*[£€$]\s?[0-9]{1,3}[.,][0-9]{2}(?![0-9])')
A_LETTER_BETWEEN = re.compile(
    # a time may be stuck to the year: 202112.25
    rf'{ODD}*[A-Za-z]{{1,2}}{ODD}*(20[0-9]{{2}})(?![0-9](?![0-9][.:][0-9]))|'
    rf'(?:[A-Za-z]{{1,2}}{ODD}*|{ODD}+[A-Za-z]{ODD}+|{ODD}+[a-z]{{1,2}})([0-9]{{2}})'
    # but 16 JAN A 21:30 shows a time
    r'(?![0-9](?![0-9][.:][0-9])|\s?:\s?[0-9])'
)


def _no_year_here(rest, lo, hi):
    """What is printed right after a day and a month? True if it is clear that it is no year, nor a
    piece of one.
    """
    if PRICE.match(rest):
        return True
    signs = re.match(ODD + '*', rest)[0]
    odd = re.sub(r'\s', '', signs)
    # 16 JAN’21 or 16 JAN--21: a sign that was misread, or one too many
    if len(odd) > 1 or odd not in USUAL:
        rest = (' ' if odd.strip(USUAL) else odd[0]) + rest[len(signs):]
    # 16 JAN X 2021, 16 JANX21, 16 JAN X 21 and 16 JAN x21. But A21 is a code
    if y := A_LETTER_BETWEEN.match(rest):
        if lo.year <= int(y[1] or '20' + y[2]) <= hi.year:
            return False
    sep, n, gap, after = re.match(r"\s*([.,/\-·:']?)\s*([0-9]*)(\s*)(.*)", rest, re.S).groups()
    # nothing, or a letter
    if not n:
        return not _hidden(rest, lo, hi)
    # 2.021 may be a broken 2021
    if sep or n == '2' and re.match(r'[.,]\s?0', after):
        return False
    # it starts like a year
    like = _a_year(n[:2], lo, hi)
    if len(n) < 3:
        # 10:15
        if re.match(r':\s?[0-9]{2}', after):
            return True
        # 10.15. But 21.30 may be the year 21, and 20.21 may be a broken 2021
        if int(n) < 24 and re.match(r'[.][0-5][0-9](?![0-9.])', after):
            return not like
    # 1.5L
    if len(n) == 1 and re.match(r'[.,][0-9]+\s?' + UNIT, after, re.I):
        return True
    if after[:1] == '%':
        return len(n) < 3 or n == '100'
    # 5°C
    if after[:1] == '°':
        return len(n) < 3 and not like
    # a phone number
    if n[0] == '0' and len(n) > 3 and not _a_year(n[1:3], lo, hi):
        return True
    # a long code. But 72021 may be 2021, with a digit too many
    if len(n) > 4:
        return (
            not like and not any(lo.year <= int(n[i:i + 4]) <= hi.year for i in range(len(n) - 3))
        )
    # 250g. But 202G may be a misread 2021
    if len(n) == 3 and re.match(r'(?:G|ML)(?![A-Z0-9])', after, re.I):
        return n[:2] != '20' or n == '200' and bool(gap)
    # 2 PINTS, 12 EGGS, 4x125g. But 2L may be a misread 21
    if re.match(COUNT, after, re.I):
        return (
            not like
            and bool(gap or len(n) == 3 or len(n) == 2 and after[0] not in 'lL' or after[0] in 'xX')
        )
    return False


def _year_before(before, lo, hi):
    """Does a year stand right before this day and month? 2021 16 JAN, or 2021x16 JAN."""
    y = re.search(rf'(?<![0-9])(20[0-9]{{2}}){ODD}*(?:[A-Za-z]{{1,2}}{ODD}*)?$', before)
    return bool(y and lo.year <= int(y[1]) <= hi.year)


MONTH_NUMBER = re.compile(
    r'(?<![0-9])(?<![0-9][\s.,/\-·])(?<![A-Z])'
    + MON
    + SEP
    + r'([0-9]{1,2})(?![0-9])'
    + NO_YEAR_AFTER,
    re.I,
)
# 28/12, only beside "use by" or alone on its line. A code such as F1 may come between
TWO_NUMBERS = re.compile(
    r'(?:(?:USE\s?BY|BEST\s?BEFORE|\bBBE?|\bEXP(?:IRY)?|'
    r'DISPLAY\s?UNTIL)[^0-9]{0,12}(?:(?<![A-Z0-9])[A-Z][0-9]\s)?([0-9]{2})\s?[./\-]\s?([0-9]{2})|'
    r'^[^\w#]*([0-9]{2})\s?[/\-]\s?([0-9]{2})(?=[^\w#]*$))'
    r'(?![0-9]|\s?[.,/\-:]\s?[0-9]|\s?(?:%|G\b|ML\b|KG\b|L\b|KCAL))',
    re.I,
)
# 04.10, alone on its line: perhaps a day and a month. It could also be a price, so it only changes
# the reason, never the colour
MAYBE = re.compile(r'^[\s.,(]*([0-3][0-9])\s?\.\s?([0-3][0-9])(?=[\s.,)]*$)')

# 16/08/ or 16 AUG, right before a year: the year is theirs
TIED = re.compile(
    rf'{MON}(?:{ODD}*[0-9]{{1,3}})?{ODD}*(?:[A-Z]{ODD}*)?$|[0-9]{ODD}*[^A-Z0-9#\s]{ODD}*$|'
    r'[0-9]\s[0-9]{1,3}\s$',
    re.I,
)
# 01.30 18:04, a day and a time
STAMP = re.compile(
    r'(?<![0-9A-Z.,/\-·])(?<![0-9A-Z.,/\-·]\s)([0-9]{2})\s?[./\-]\s?([0-9]{2})'
    r'(?=[\s.]{1,3}(?:[01][0-9]|2[0-3])\s?:\s?[0-5][0-9](?![0-9]))',
    re.I,
)


def closest(month, day, today):
    """The year that puts this day closest to today."""
    c = [d for y in (today.year - 1, today.year, today.year + 1) if (d := _date(y, month, day))]
    best = min((abs((d - today).days) for d in c), default=0)
    return [d for d in c if abs((d - today).days) == best <= 183]


# the words before a date, without the label: BEST BEFOREI6 JAN lost a space
def _near(before):
    return before[max(_last(PROPER, before), _last(SHOWN, before), 0):]


def _lost_ten(m, left):
    """I6 JAN may be 16 JAN: was the first digit of the day misread as a letter?"""
    return bool(
        re.match(r'[0-9](?![0-9])', m.group(0))
        and re.search(r'(?<![0-9A-Z|])[ILZ|]$', _near(left[:m.start()]), re.I)
    )


def _day_beside(before, after, m):
    """A month and a year were read. Does something stand where the day should be, or does a full
    stop or a slash lead to it? XX/08/2021, 9gw AUG 2021, 2021.08.I6 or 2021.08. Then there is a
    day, but it could not be read.
    """
    if m[:2] == '20':
        # 2021 01[1612.25: a day, and a time stuck to it
        # the last line: 2021 01[16 and 2021 01x16. But B12 is a code, and 10:15 is a time
        day = (
            r'\s?[.,/\-·:]|\s[0-9A-Z|]{1,2}(?![0-9A-Z|])|'
            rf'{ODD}*[A-Z]?{ODD}*[0-3][0-9](?=[0-2][0-9][.:][0-5][0-9])|'
            rf'(?:[A-Z]|{ODD}+(?-i:[a-zIOX])?){ODD}*[0-9]{{1,2}}'
            rf'(?![0-9]|\s?[:.,]\s?[0-9]|\s?{COUNT})'
        )
        return bool(re.match(day, after, re.I))
    # 16+01.2021, 16 x01.2021, 16x 01.2021 and MAR'06.2021. But 50g and 2L are no days
    if re.search(
        rf'(?<![0-9])[0-9]{{1,2}}(?:{ODD}*[^A-Z0-9#\s]{ODD}*|{ODD}*[A-Z])$|'
        rf'(?<![0-9.,])(?:[0-9]{{1,2}}[A-FH-KM-Z]|[0-9]{{2}}L){ODD}*$|'
        rf'{MON}{ODD}*[A-Z]?{ODD}*$',
        before,
        re.I,
    ):
        return True
    # /08/2021 and 10:08 2021
    if re.search(r'(?:^|[\s:])[.,/\-·:]$|[0-9]\s?:\s?$', before):
        return True
    # EXP.08/2021 and EXP - 08/2021
    if LABEL.search(re.sub(r'\s?[/\-]\s?$', '', before)):
        return False
    if m[0].isdigit() and re.search(r'[.,/\-·]', m):
        day = r'[.,/\-·:]$|(?<![0-9A-Z.])[0-9A-Z|]{1,2}\s?[.,/\-·]?\s$'
    # 08 2021 and AUG 2021: a day would stand right before it
    else:
        day = r'[^\s:(]\s?$'
    return bool(re.search(day, _near(before), re.I))


def _no_year(left, today, lo, hi):
    """Every way to read a date that shows no year. Yields (match, ways)."""

    def by_month(m, y):
        return [d for d in [month_end(2000 + y, m)] if d and lo <= d <= hi]

    for m in DAY_MONTH.finditer(left):
        # 3 DECAF. But USE BY 07 DECD256 lost a line break
        if re.match('[A-Z]', left[m.end():], re.I) and not LABEL.search(left[:m.start()]):
            continue
        # None: a year may be printed, but it can't be read
        yield (
            m,
            closest(MONTHS[m[2].upper()], int(m[1]), today)
            if _no_year_here(left[m.end():], lo, hi)
            and not _year_before(left[:m.start()], lo, hi)
            and not _lost_ten(m, left)
            else None,
        )
    for m in MONTH_NUMBER.finditer(left):  # DEC 22: the 22nd, or 2022?
        month = MONTHS[m[1].upper()]
        yield (
            m,
            None
            if _hidden(left[m.start(2):], lo, hi, True)
            or not _no_year_here(left[m.end():], lo, hi)
            # 16?JAN 21, 16x JAN 21 and 2021?JAN 16
            or re.search(f'[0-9]{ODD}*(?:[A-Za-z]{{1,2}}{ODD}*)?$', left[:m.start()])
            and not LABEL.search(left[:m.start()])
            else closest(month, int(m[2]), today) + by_month(month, int(m[2])),
        )
    # 07/21: 21 July, or July 2021? 04/08: 4 August, or 8 April?
    for m in TWO_NUMBERS.finditer(left):
        x, y = (int(v) for v in m.groups() if v)
        rest = left[m.end():]
        code = re.match(r'\s[A-Z][A-Z0-9]', rest) and not A_LETTER_BETWEEN.match(rest)
        yield (
            m,
            None
            if _hidden(left[m.start(m.lastindex):], lo, hi, True)
            or re.match(r'\s?[.,/\-:]', rest) and _hidden(rest, lo, hi, True)
            # USE BY MAR'09.26
            or re.search(rf'(?<![A-Z]){MON}[A-Z]?(?![A-Z])', m.group(0), re.I)
            # USE BY 16.01 21 lost a dot, and in USE BY 21.01x16 the day is last
            or not code and not _no_year_here(rest, lo, hi)
            or re.match(r'(?:[A-Za-z]{1,2}|\s[a-z])[0-9]{2}(?![0-9])', rest)
            else closest(y, x, today) + closest(x, y, today) + by_month(x, y),
        )
    for m in STAMP.finditer(left):  # 01.30 is 30 January. 03.11 could be 3 November or 11 March
        x, y = int(m[1]), int(m[2])
        beside = re.search(f'(?:[0-9]|{MON}){ODD}*$', left[:m.start()], re.I)
        yield m, None if beside else closest(y, x, today) + closest(x, y, today)


M = r'\s*[.,/\-]\s*'
NOCHAIN = r'(?<![0-9])(?<![0-9][.,/\-])'
PARTIAL = [
    re.compile(NOCHAIN + p + r'(?![0-9]|[.,/\-][0-9])')
    for p in (
        r'20[12][0-9]' + M + r'[0-9]{1,2}(' + M + r'[0-9]{1,2})?',
        r'[0-3][0-9]' + M + r'[0-9]{2}' + M + r'(20[0-9]{0,2}|[0-9]{2})',
        r'20[0-9]' + M + r'[01][0-9]' + M + r'[0-3][0-9]',
        r'[0-3][0-9][\s.,/\-]{1,3}[01][0-9][\s.,/\-]{1,3}20[.,/\-][0-9]',
        r'[0-3][0-9]\s?(?=[0-9]{0,2}[A-Z])[A-Z0-9]{3}\s?20[12][0-9]',
    )
]
# a digit too many
PARTIAL += [
    re.compile(NOCHAIN + p + r'(?=[0-9])')
    for p in (
        r'20[12][0-9]' + M + r'[0-9]{2}' + M + r'[0-9]{2}',
        r'[0-3][0-9]' + M + r'[0-9]{2}' + M + r'20[0-9]{2}',
    )
]
_D = r'[0-9]{2}'
_S = r'\s*[./\-,:]\s*'
# What comes right after a date must clearly be a time or another date. If not, there may be a digit
# too many: 2022/06/04 has been misread as 2022/06/104, which is not the 10th.
NEXT = (
    r'(?=(?:[01][0-9]|2[0-3])\s*[:.]\s*[0-5][0-9](?![0-9])|20[12][0-9]\s*[./\-]|'
    r'[0-3][0-9]\s*[./\-]\s*[01][0-9]\s*[./\-]|[0-3]?[0-9]\s*[./\-]?\s*'
    + MON
    + ')'
)
STUCK = [
    re.compile(p, re.I)
    for p in (  # where two lines were read as one: "10.08.202010.02.2022", "2021.07.1102:36"
        _D + _S + _D + _S + r'20[12][0-9]' + NEXT,
        r'[0-9]{1,2}\s*[./\-]?\s*' + MON + r'\s*[./\-]?\s*20[12][0-9]' + NEXT,
        r'(?<=[0-9])(?=20[12][0-9]' + _S + _D + _S + _D + r'(?![0-9]))',
        r'20[0-9]{2}' + _S + _D + _S + _D + NEXT,
        # but 16.08.2021.12.25 may be 16.08.2021, and then a time
        _D + _S + _D + _S + '(?!202[0-9])' + _D + '(?=' + _D + _S + _D + _S + _D + r'(?![0-9]))',
    )
]


def _unstick(text):
    """Split writing that was read as one line back into its lines. Yields (where it starts, the
    piece).
    """
    for rx in STUCK:
        if m := rx.search(text):
            yield from _unstick(text[:m.end()])
            yield from ((m.end() + at, t) for at, t in _unstick(text[m.end():]))
            return
    yield 0, text


# 16’01, 2021?JAN or JAN 16, right before a year or a date: they may belong together. Not 10:15
_J = rf'(?:{ODD}+(?:[A-Za-z]{{1,2}}{ODD}*)?|[A-Za-z]{{1,2}}{ODD}*)'
_DAY = r'(?<![0-9£€$])(?:20)?[0-3]?[0-9]'
TWO_BEFORE = re.compile(
    rf'{_DAY}(?!\s?:\s?[0-5][0-9]){_J}[01]?[0-9](?!\s?(?!%){UNIT}){_J}?$|{_DAY}{_J}?{MON}{_J}?$|'
    rf'{MON}{_J}?[0-3]?[0-9]{_J}?$',
    re.I,
)
# the same for 2021 12.25, where only the second gap has a sign: 1601 and 16:01 too
MIXED = re.compile(r'20[0-9]{2}\s*[0-9]{2}\s*[^0-9\s]\s*[0-9]{2}')
TWO_BEFORE_MIXED = re.compile(rf'{_DAY}{_J}?[01]?[0-9]{_J}?$', re.I)

# 0412 2021 and 10.062021: a code or a time, then a year. 09 2021 may be the end of a time, 11:09
NO_DATE = re.compile(r'[0-9]{4}[^0-9]+[0-9]{4}|[0-9]{2}[^0-9]+[0-9]{6}|[0-9]{2}\s+[0-9]{4}')


def _ends_here(text, found, lo, hi):
    """The date that ends right where this text ends: where it starts, and the ways to read it.
    found = the dates that were read already. It may not begin in the middle of one of them.
    """
    for _, rx, how in PATTERNS:
        for m in rx.finditer(text):
            ways = {d for d in how(m.groups()) if d and lo <= d <= hi}
            if (
                ways
                and m.end() == len(text)
                and not NO_DATE.fullmatch(m.group(0))
                and not any(f['at'] < m.start() < f['at'] + len(f['text']) for f in found)
            ):
                return m.start(), ways
    return None, set()


def read_dates(text, today):
    """Find every date in a piece of text. Each comes back as {'kind', 'ways', 'text', 'at'}; two
    ways means it is unclear.
    Also gives the scraps: bits that look like a date but could not be read, as {'text', 'at'}. A
    weak scrap may be something else, such as a price.
    """
    lo, hi = (
        dt.date(today.year - YEARS_BACK, today.month, 1),
        dt.date(today.year + YEARS_AHEAD, today.month, 28),
    )
    # a # covers what was read already, so there may be none in the text itself
    found, scraps, text = [], [], mend_months(text.replace('#', '*'))
    for start, left in _unstick(text):
        for name, rx, how in PATTERNS:
            at = 0
            while (m := rx.search(left, at)):
                ways = sorted({d for d in how(m.groups()) if d and lo <= d <= hi})
                before = left[:m.start()]
                # the end of a longer date, not a month on its own
                if name == 'month only' and re.search(r'[0-9]\s?[.,/\-·]\s?$', before):
                    ways = []
                    scraps.append({'text': m.group(0), 'at': start + m.start()})
                # 116641 10/2022: a batch number, then a month
                code = re.search(r'[0-9]{5}\s$', before)
                if (
                    # 2021.08.16, but not 20.08.21
                    not (name != 'day first' and re.match('20[0-9]{2}', m.group(0)))
                    and not code
                    and re.search(
                        r'[0-9]\s?$' if name == 'month only' else r'[0-9][.,/\-:]$', before
                    )
                ):
                    # 306 AUG 2021: there was a day, but it could not be read. 10:15 AUG 2021: is 15
                    # the day, or the minutes?
                    ways = []
                    # 10-11-12-13 is no date at all
                    if name != 'two digits':
                        scraps.append({'text': m.group(0), 'at': start + m.start()})
                # 12 2021.08: the year belongs to the month after it
                if (
                    re.search(r'\s20[0-9]{2}$', m.group(0))
                    and re.match(r'[./\-][0-9]{2}(?![0-9])', left[m.end():])
                ):
                    ways = []
                # 16/08/2022 12.25: a date, then a time or a price
                if re.match(r'20[0-9]{2}\s*[0-9]', m.group(0)) and TIED.search(before):
                    ways = []
                word = re.search(r'(?<![A-Z])([A-Z]{2,3})\s?$', before, re.I)
                if (
                    name == 'month only'
                    and word
                    and word.group(1).upper() not in LABELS | {'BB', 'BY', 'ED'}
                ):
                    # probably a month that could not be read, then a day
                    ways = []
                    scraps.append({'text': m.group(0), 'at': start + m.start()})
                if (
                    name == 'month only' and _day_beside(before, left[m.end():], m.group(0))
                    or _lost_ten(m, left)
                    or re.search('[A-Z][^0-9]*[0-9]{5,6}$', m.group(0), re.I)
                    and re.search(r'(?<![0-9])[0-3]?[0-9]\s*[.,/\-]?\s*$', before)
                    or (last := re.search(r'(?<![0-9])[0-9]{2}$', m.group(0)))
                    and (
                        _hidden(left[m.start() + last.start():], lo, hi)
                        # 2021 1OCT 24 and OCT1 24 2021
                        or name == 'month name' and _year_before(before, lo, hi)
                        or name in ('month name', 'two digits')
                        and re.match(f'{ODD}*20[0-9]{{2}}(?![0-9])', left[m.end():])
                    )
                ):
                    # a day or a year is there, but it could not be read: 30/11/20Z6
                    ways = []
                    scraps.append({'text': m.group(0), 'at': start + m.start()})
                if not ways:
                    at = m.start() + 1
                    continue
                first, end = m.start(), m.end()
                # 16 AUG 2021.12.25: is this the date 2021.12.25, or 16 AUG 2021 and then a time or
                # a price? It can be read two ways
                year = 2 if name == 'two digits' else 4
                begins, others = _ends_here(text[:start + first + year], found, lo, hi)
                if others:
                    first, ways = begins - start, sorted({*ways, *others})
                # 21 10 20.12.25 is 21 10 20, too long ago to be right, and then a time. And
                # 16’01 2021 12.25 is 16’01 2021, and then a time
                elif (
                    name in ('two digits', 'year first')
                    and TWO_BEFORE.search(before)
                    or name == 'two digits'
                    and re.search(r'(?<![0-9:])[0-9]{1,2}\s?[./\-]\s$', before)
                    or name == 'year first'
                    and MIXED.fullmatch(m.group(0))
                    and TWO_BEFORE_MIXED.search(before)
                ):
                    scraps.append({'text': m.group(0), 'at': start + m.start()})
                    at = m.start() + 1
                    continue
                found.append({
                    'kind': name,
                    'ways': ways,
                    'text': text[start + first:start + end],
                    'at': start + first,
                })
                left = left[:max(0, first)] + '#' * (end - max(0, first)) + left[end:]
                at = m.end()
        for m, ways in list(_no_year(left, today, lo, hi)):
            # already read as something else
            if '#' in left[m.start():m.end()]:
                continue
            # 21 OCT 20.12.25 may be 21 OCT 20, and then a time
            if re.match(r'\s?#', left[m.end():]) and re.match(
                r'\s?[0-9]{2}\s?[.,/\-]', text[start + m.end():]
            ):
                ways = None
            if ways is None:
                scraps.append({'text': m.group(0), 'at': start + m.start()})
            if ways:
                found.append({
                    'kind': 'no year',
                    'ways': sorted(set(ways)),
                    'text': m.group(0),
                    'at': start + m.start(),
                })
            left = left[:m.start()] + '#' * len(m.group(0)) + left[m.end():]
        for m in MAYBE.finditer(left):
            if (
                {int(m[1]), int(m[2])} & set(range(1, 13))
                and 1 <= min(int(m[1]), int(m[2]))
                and max(int(m[1]), int(m[2])) <= 31
            ):
                scraps.append({'text': m.group(0), 'at': start + m.start(), 'weak': True})
        for p in PARTIAL:
            for m in p.finditer(left):
                scraps.append({'text': m.group(0), 'at': start + m.start()})
    return sorted(found, key=lambda f: f['at']), scraps
