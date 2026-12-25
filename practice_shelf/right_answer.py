"""Turn one entry of the photo set's answers into plain dates. Used for making and marking only,
never by the scanner.
"""

import calendar
import datetime as dt

MONTH = {m.lower(): i for i, m in enumerate(calendar.month_abbr) if m}


def to_date(ann):
    p = {z['cls']: z['transcription'].strip() for z in ann.get('dmy_ann', [])}
    # no year on the pack: nobody can be sure
    if 'year' not in p or 'month' not in p:
        return None
    y = int(p['year'])
    y += 2000 if y < 100 else 0
    m = int(p['month']) if p['month'].isdigit() else MONTH[p['month'][:3].lower()]
    # month only: last day of that month
    d = int(p['day']) if 'day' in p else calendar.monthrange(y, m)[1]
    # one answer in the set has day and month swapped
    if m > 12 >= d:
        m, d = d, m
    return dt.date(y, m, d)


def closest_year(ann, today):
    """A date with no year, like "28 DEC": the year that puts it closest to today."""
    p = {z['cls']: z['transcription'].strip() for z in ann['dmy_ann']}
    m = int(p['month']) if p['month'].isdigit() else MONTH[p['month'][:3].lower()]
    return min(
        (dt.date(y, m, int(p['day'])) for y in (today.year - 1, today.year, today.year + 1)),
        key=lambda d: abs(d - today),
    )


def expiry(entry, today=None):
    a = next(a for a in entry['ann'] if a['cls'] == 'exp')
    return to_date(a) or (closest_year(a, today) if today else None)


def date_boxes(entry):
    return [a['bbox'] for a in entry['ann'] if a['cls'] in ('exp', 'date', 'prod')]
