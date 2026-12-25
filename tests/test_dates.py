"""Every rule about dates, checked on text as it is really printed on packs."""

import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scanner'))
from dates import day_made, read_dates

TODAY = dt.date(2021, 11, 1)
# printed text, the dates in it (two dates in one bracket = can be read two ways), is there an
# unreadable scrap?
CASES = [
    ('2021.08.14', ['2021-08-14'], False),
    ('2021. 06. 06', ['2021-06-06'], False),
    ('20210814', ['2021-08-14'], False),
    ('30-09-2021 D40D2', ['2021-09-30'], False),
    ('EXP 28-01-2022 L0197 PRD 15-07-2020 08:46', ['2022-01-28', '2020-07-15'], False),
    ('2020.11.12제조 2021.11.11까지 A', ['2020-11-12', '2021-11-11'], False),
    ('PROD 10.12.2020 EXD 16.10.2021 20:15L11H345/2', ['2020-12-10', '2021-10-16'], False),
    ('29/SEP/2022 PL 0000582504 - 273 22:07', ['2022-09-29'], False),
    ('09 OCT 21', ['2021-10-09'], False),
    ('USE BY MAY 24 21 N C 1 M7 163 10:44', ['2021-05-24'], False),
    ('AUG292020 ZZ082926A 10:48', ['2020-08-29'], False),
    ('JUN 2023', ['2023-06-30'], False),
    ('05.2023 D9482', ['2023-05-31'], False),
    ('07/2022', ['2022-07-31'], False),
    ('10 2021 13:42', ['2021-10-31'], False),  # month only: last day
    ('21.03.25', [('2021-03-25', '2025-03-21')], False),
    ('20-04-21', [('2020-04-21', '2021-04-20')], False),
    ('21.01.22', [('2021-01-22', '2022-01-21')], False),  # two ways
    ('21.02.28', ['2021-02-28'], False),
    ('02.10.21', ['2021-10-02'], False),
    ('21.09.21', ['2021-09-21'], False),
    ('L22420 16:34 11/08/23', ['2023-08-11'], False),
    ('2021.03.10:48', [], True),
    ('4 903024 731645', [], False),
    ('商品番号:223181', [], False),
    ('080-023-5181', [], False),
    ('2,000kcal 10 g 3 %', [], False),
    ('0 70177 03452 8', [], False),
    ('58-7 031-766-2080', [], False),
    ('30-02-2021', [], True),
    ('2020.1 12R 2021.1 11.1', [], True),
    ('29/5B/2/42 PL', [], False),
    ('2021.13.01', [], True),
    ('10.08.202010.02.2022', ['2020-08-10', '2022-02-10'], False),
    ('10.01.2010. 01.21', ['2020-01-10', '2021-01-10'], False),
    ('2021.07.1102:36', ['2021-07-11'], False),
    ('2020/06/012023/06/01', ['2020-06-01', '2023-06-01'], False),  # two lines read as one
    ('24 OCT 201924 APR 2021', ['2019-10-24', '2021-04-24'], False),
    ('24 APR 202143019 08:58', [], True),
    ('2020.12.28/16:35 2021.12:27(3)', ['2020-12-28', '2021-12-27'], False),
    ('10 2021 12:27', ['2021-10-31'], False),
    ('4-4-5-6-7-8-9-10-11-12-13', [], False),
    ('888-9-16-00-00', [], False),
    ('3/4/15', [], False),
    ('202.09.14', [], True),
    ('2023/16/26', [], True),
    ('$7.18 - 8.95', [], False),
    ('12 10 20/2', [], True),
    ('12 10 20', ['2020-10-12'], False),
    ('12 10 21', ['2021-10-12'], False),
    ('30/06/21 - 14:53', ['2021-06-30'], False),  # a broken year
    ('EXP NOW 05 2022', ['2022-11-05'], False),
    ('EXP NOU 05 2022', ['2022-11-05'], False),
    ('29 0CT 2021', ['2021-10-29'], False),
    ('12 JUX 2021', [], True),
    ('XQW 05 2022', [], True),
    ('EXP 05 2022', ['2022-05-31'], False),
    ('BBE 05/2022', ['2022-05-31'], False),  # a month misread
    ('2021.03.122021.03:18221031100201', ['2021-03-12'], True),
    ('LOT A 21 NOV 2022', ['2022-11-21'], False),
    ('NET 300 2021.05.06', ['2021-05-06'], False),
]

NO_YEAR = [  # today is 1 November 2021
    ('01.30 18:04', ['2022-01-30'], False),
    ('01.30. 18:04', ['2022-01-30'], False),
    ('30.01 18:04', ['2022-01-30'], False),
    ('03.11 18:00', [('2021-11-03', '2022-03-11')], False),
    ('31.12.21 18:04', ['2021-12-31'], False),
    ('1.03.15 10:48', [], False),
    ('20Z1. 03.15 10:48', [], False),
    ('30.45 18:04', [], False),
    ('XMAR 01/22 08:55', [], False),
    ('BEST IF USED BYMAR 01/22 08:55', ['2022-03-01'], False),
    ('BEST BEFOREMAR 01/22 08:55', ['2022-03-01'], False),
    ('RUBYMAR 01/22', [], False),
    ('12.30 kg 18:04', [], False),
    ('01.30', [], 'maybe'),
    ('28 DEC', ['2021-12-28'], False),
    ('USE BY 28 DEC', ['2021-12-28'], False),
    ('28DEC', ['2021-12-28'], False),
    ('28-DEC L2', ['2021-12-28'], False),
    ('USE BY 28 DEC 14:32', ['2021-12-28'], False),
    ('30 OCT', ['2021-10-30'], False),
    ('10 FEB', ['2022-02-10'], False),
    ('15 MAY', ['2021-05-15'], False),
    ('2 NOV', ['2021-11-02'], False),
    ('05 JANUARY', ['2022-01-05'], False),
    ('DEC 28', ['2021-12-28'], False),
    ('DEC 22', [('2021-12-22', '2022-12-31')], False),
    ('28/12', ['2021-12-28'], False),
    ('USE BY 28.12', ['2021-12-28'], False),
    ('04/08', [('2021-08-04', '2022-04-08')], False),
    ('BBE 07/21', [('2021-07-21', '2021-07-31')], False),
    ('28 DEC 2021', ['2021-12-28'], False),
    ('28 DEC 21', ['2021-12-28'], False),
    ('SERVES 2 MAY CONTAIN NUTS', [], False),
    ('12.25', [], 'maybe'),
    ('3 DECAF', [], False),
    ('10 MARINATED', [], False),
    ('USE BY 12.25 g', [], False),
    ('22:07', [], False),
    ('29 FEB', [], False),
    ('31 SEP', [], False),
    ('28 DEC 163', [], True),
]
CASES += NO_YEAR
# a factory code between the words and the date, and a day and month with nothing beside them to say
# so
CASES += [
    ('Expiry Date F1 01.25 G1B', [('2022-01-25', '2025-01-31')], False),
    ('EXP F2 28.12', ['2021-12-28'], False),
    ('BEST BEFORE 500 28.12', [], False),
    ('04.10', [], 'maybe'),
    ('04. 10', [], 'maybe'),
    ('01.25', [], 'maybe'),
    ('25.12', [], 'maybe'),
    ('04.10 L2', [], False),
    ('45.12', [], False),
    ('00.10', [], False),
    ('4.10', [], False),
    ('13.45', [], False),
    ('£04.10', [], False),
    ('04.10%', [], False),
]
# a time or a price after the date: the year belongs to the date before it, not to the number after
# it
CASES += [
    ('16/08/2022 12.25', ['2022-08-16'], False),
    ('16/08/2022 12 25', ['2022-08-16'], False),
    ('16 08 2022 12.25', ['2022-08-16'], False),
    ('16. 08. 2022 12.25', ['2022-08-16'], False),
    ('USE BY 16 AUG 2022 10.15', ['2022-08-16'], False),
    ('16AUG2022 10.15', ['2022-08-16'], False),
    ('AUG 16 2022 10.15', ['2022-08-16'], False),
    ('AUG 2022 10.15', ['2022-08-31'], False),
    ('08/2022 10.15', ['2022-08-31'], False),
    ('16/08/2022 28/12', ['2022-08-16'], False),
    ('EXP 2022 12.25', ['2022-12-25'], False),
    ('2022. 12.25', ['2022-12-25'], False),
    ('2020.11.12 2021.11.11', ['2020-11-12', '2021-11-11'], False),
    ('LOT 7 2022 12.25', ['2022-12-25'], False),
]

# a day and a month in letters, with no year: is the number after them part of a year, or something
# else?
CASES += [
    ('USE BY 16 AUG 12.25', ['2021-08-16'], False),
    ('16AUG 1.25', ['2021-08-16'], False),
    ('16 AUG 500g', ['2021-08-16'], False),
    ('16 AUG 2 PINTS', ['2021-08-16'], False),
    ('16 AUG 568ml', ['2021-08-16'], False),
    ('16 AUG 4%', ['2021-08-16'], False),
    ('16 AUG L2 0800 123456', ['2021-08-16'], False),
    ('16 AUG 1.13L', ['2021-08-16'], False),
    ('16 JAN 2O21', [], True),
    ('16 JAN 202', [], True),
    ('16 JAN 202L', [], True),
    ('16 JAN 2L', [], True),
    ('16 JAN 20.21', [], True),
    ('16 JAN 202G', [], True),
    ("16 JAN '2", [], True),
    ('16 AUG 12', [], True),
    ('16 AUG 3', [], True),
    ('16 AUG 12 25', [], True),
    ('AUG 12 25', ['2025-08-12'], False),
    ('LOT 16 AUG 12 2025', ['2025-08-12'], False),
    ('16 JAN.2 21', [], True),
    ('16 AUG/500', [], True),
]


CASES += [
    ('12 2021.08', ['2021-08-31'], False),
    ('0412 2021.08', ['2021-08-31'], False),
    ('£1.25 09 10 21', ['2021-10-09'], False),
    ('5 AUG 2022/16/08', [], True),
]

# Florence-2 sometimes adds a digit. A date is only cut off from the digits after it if they are
# clearly a time or another date
CASES += [
    ('2022/06/104', [], True),
    ('WIL-2022/06/104', [], True),
    ('2022/06/1043C423', [], True),
    ('2022/06/1042022 /06/042G4233', [], True),
    ('2022.07.278', [], True),
    ('2022.02.0411', [], True),
    ('04/06/20221', [], True),
    ('16 AUG 20221', [], True),
    ('2022.03.1511:53', ['2022-03-15'], False),
    ('2021.07.2412.14', ['2021-07-24'], 'maybe'),
    ('2020. 10.082021.10.07', ['2020-10-08', '2021-10-07'], False),
    ('2022.06.10411:53', [], True),
    ('15.09.202112:30', ['2021-09-15'], False),
    ('24 APR 202112:30', ['2021-04-24'], False),
    ('306 AUG 2021', [], True),
    ('006 08 2021', [], True),
    ('36 AUG 2021', [], True),
    ('7 08/2021', [], True),
    ('10:15 08/2021', [], True),
    ('10:15 AUG 2021', [], True),
    ('10:45 AUG 2021', [], True),
    ('10:15 16 AUG 2021', ['2021-08-16'], False),
    ('500g AUG 2021', [], True),
    ('116641 10/2022', ['2022-10-31'], False),
    ('641 10/2022', [], True),
    ('L 2008626 MAR 2021', [], True),
    ('116641 10 2022', [], True),
    ('2021.10.122021', [], True),
    ('2021.10.12 2021', ['2021-10-12'], False),
    ('4.16/08/2021', [], True),
]

# the line under the date, with the line break lost: a weight, a count or a code is not the year
CASES += [
    ('USE BY 10 DEC25g', [], True),
    ('USE BY 10 DEC 25g', [], True),
    ('10 DEC 24 SLICES', [], True),
    ('10 DEC24 SLICES', [], True),
    ('10 DEC 25 PACK', [], True),
    ('10 DEC 24 x 330ml', [], True),
    ('10 DEC25gKEEP REFRIGERATED', [], True),
    ('10 DEC26 TEA BAGS', [], True),
    ('10 DEC 21 DAYS', [], True),
    ('10 DEC 25p', [], True),
    ('10 DEC 12 SLICES', ['2021-12-10'], False),
    ('USE BY 10 DEC4 x 125g', ['2021-12-10'], False),
    ('10 DEC 4 x 125g', ['2021-12-10'], False),
    ('10 DEC 6 PACK', ['2021-12-10'], False),
    ('10 DEC 80 TEA BAGS', ['2021-12-10'], False),
    ('10 DEC 25% FAT', ['2021-12-10'], False),
    ('10 DEC100% BEEF', ['2021-12-10'], False),
    ('10 DEC250g', ['2021-12-10'], False),
    ('10 DEC 75g', ['2021-12-10'], False),
    ('10 DEC 25 L1234', ['2025-12-10'], False),
    ('10 DEC 25 G171', ['2025-12-10'], False),
    ('10 DEC 25 A', ['2025-12-10'], False),
    ('10 DEC 25', ['2025-12-10'], False),
    ('10 DEC 25 L 1234', ['2025-12-10'], False),
    ('10 DEC 25 L', [], True),
    ('DEC 10 25g', [], False),
    ('28 12 25 g', [], False),
    ('16 JAN 2130 g', [], True),
    ('16 JAN 216 PACK', [], True),
    ('16 JAN 212 PINTS', [], True),
    ('16 JAN 2112345', [], True),
    ('16 JAN 21100% BEEF', [], True),
    ('16 JAN 21.30', [], True),
    ('16 JAN 21:30', ['2022-01-16'], False),
    ('16 JAN 1500 g', ['2022-01-16'], False),
    ('16 JAN 5012345', ['2022-01-16'], False),
    ('30gJAN 04 2022', [], True),
]
CASES += [  # the letters under the date, with the line break lost: only beside words such as USE BY
    ('USE BY: 07 DECD256', ['2021-12-07'], False),
    ('DISPLAY UNTIL 04 DECBEST BEFORE 08 DECG171', ['2021-12-04', '2021-12-08'], False),
    ('BB 04 MARCHKEEP COOL', ['2022-03-04'], False),
    ('3 DECAF', [], False),
    ('SERVES 4 MARINATED', [], False),
    ('USE BY 07 DECZ1', [], True),
    ('USE BY 07 DECZO21', [], True),
]
CASES += [  # a stray sign or letter beside the year: if it is lost, the closest year is taken
    ('16 JAN’21', [], True),
    ('16 JAN – 2021', [], True),
    ('16 JAN ㅣ21', [], True),
    ('16 JAN x 2021', [], True),
    ('16 JAN #2021', [], True),
    ('USE BY 16 JANx21', [], True),
    ('2021 16 JAN', [], True),
    ('JAN 1? 2021', [], True),
    ('16x JAN 21', [], True),
    ('USE BY 16.01 21', [], True),
    ('USE BY 21.01x16', [], True),
    ('USE BY MAR’09.21', [], True),
    # the day, not the year
    ('16+01.2021', [], True),
    ('16x 01.2021', [], True),
    ('2021 01[16', [], True),
    ('MAR’06.2021', [], True),
    # 20 is a day here
    ('10:20 AUG 2021', [], True),
    # and these have no year, or no day
    ('16 JAN £12.25', ['2022-01-16'], False),
    ('16 JAN (10:15)', ['2022-01-16'], False),
    ('16 JAN • 500g', ['2022-01-16'], False),
    ('16 JAN A 21:30', ['2022-01-16'], False),
    ('16 JAN <5°C', ['2022-01-16'], False),
    ('2021.08 – 2 PINTS', ['2021-08-31'], False),
    ('#5 16 JAN', ['2022-01-16'], False),
    ('50g 01.2021', ['2021-01-31'], False),
    ('08/2021 B12 12.25', ['2021-08-31'], False),
    ('2021.08 £1.25', ['2021-08-31'], False),
]
CASES += [  # digits misread as letters, and letters misread as digits
    ('USE BY 260CT', ['2021-10-26'], False),
    ('USE BY 260CT19:08 D3', ['2021-10-26'], False),
    ('26 0CT', ['2021-10-26'], False),
    ('26 N0V', ['2021-11-26'], False),
    ('100CT', [], False),
    ('USE BY 100CT', ['2021-10-10'], False),
    ('1O DEC', ['2021-12-10'], False),
    ('O8 DEC', ['2021-12-08'], False),
    ('16 JAN Z1', [], True),
    ('16 JAN ZI', [], True),
    ('16 JAN ZO21', [], True),
    ('16 JAN O21', [], True),
    ("16 JAN 'Z1", [], True),
    ('16 JAN Z110:15', [], True),
    ('16 JAN L2', ['2022-01-16'], False),
    ('16 JAN B12', ['2022-01-16'], False),
    ('16 JAN GB 2045', ['2022-01-16'], False),
    ('16 JAN SALT', ['2022-01-16'], False),
    ('I6 DEC', [], True),
    ('Z6 DEC 2021', [], True),
    ('I6 DEC 21', [], True),
    ('L2 28 DEC', ['2021-12-28'], False),
    ('1G AUG 2021', [], True),
    ('ZZ AUG 2021', [], True),
    ('1G/08/2021', [], True),
    ('2021.08.I6', [], True),
    ('2021.08. L2', [], True),
    ('EXP.05.2023', ['2023-05-31'], False),
    ('BB AUG 2021', ['2021-08-31'], False),
    ('LOT AUG 2021', [], True),
    ('JAN 1G 2022', [], True),
    ('JAN 2O22', [], True),
    ('DEC 28L2', ['2021-12-28'], False),
    ('DEC 2S', [], True),
    ('USE BY 16/01/Z1', [], True),
    ('USE BY 28/1Z', [], False),
    ('USE BY 28/12L2', ['2021-12-28'], False),
    ('BEST BEFOREZO21.01.I6', [], True),
    ('USE BY 02/20Z2', [], True),
    ('BEST BEFORE1G AUG 2021', [], True),
    ('BEST BEFOREI6 DEC', [], True),
    ('BEST BEFORE6 DEC', ['2021-12-06'], False),
    ('30/11/20Z1', [], True),
    ('(17) S.K.T. 10.2020', ['2020-10-31'], False),
    ('L 10.2021', [], True),
    ('I/08/2021', [], True),
    ('I AUG 2021', [], True),
    ('06 AUG 72021', [], True),
    ('16 JAN 72021', [], True),
    ('16 JAN 72345', ['2022-01-16'], False),
    # a time or a price stuck to the date, with a dot where the space should be. It could also be a
    # date with the year first, so it can be read two ways
    ('16 AUG 2021.12.25', [('2021-08-16', '2021-12-25')], False),
    ('16 AUG 2021. 12.25', [('2021-08-16', '2021-12-25')], False),
    ('16 AUG 2021.12:25', [('2021-08-16', '2021-12-25')], False),
    ('AUG 16 2021.12.25', [('2021-08-16', '2021-12-25')], False),
    ('16.08.2021.12.25', [('2021-08-16', '2021-12-25')], False),
    ('16-08-2021-12-25', [('2021-08-16', '2021-12-25')], False),
    ('16/08/2021/11/04', [('2021-08-16', '2021-11-04')], False),
    ('16082021.12.25', [('2021-08-16', '2021-12-25')], False),
    ('20/10/2021.12:25', [('2021-10-20', '2021-12-25')], False),
    ('AUG 2021.12.25', [('2021-08-31', '2021-12-25')], False),
    ('08/2021.12.25', [('2021-08-31', '2021-12-25')], False),
    ('16 AUG 21/11/04', [('2021-08-16', '2021-11-04')], False),
    ('16 AUG 21.12.26', [('2021-08-16', '2021-12-26')], False),
    ('16 08 21.10.05', [('2021-08-16', '2021-10-05')], False),
    ('16 08 2021.12', [('2021-08-16', '2021-12-31')], True),
    ('AUG 16 2021.12', [('2021-08-16', '2021-12-31')], True),
    ('10 11 2022. 03. 30', [('2022-03-30', '2022-11-10')], False),
    ('19052021,02,25', [('2021-02-25', '2021-05-19')], False),  # 19:05, or 19 May?
    # but these are a time or a code, then a date
    ('11:09 2021.05.24', ['2021-05-24'], False),
    ('10.062021.10.07', ['2021-10-07'], 'maybe'),
    ('21.03.052021. 03.05', ['2021-03-05', '2021-03-05'], False),
    # and these are two dates
    ('2020.10.11 2021.10.11', ['2020-10-11', '2021-10-11'], False),
    ('2020.10.11/2021.10.11', ['2020-10-11', '2021-10-11'], False),
    ('16 AUG 2020 - 2021.12.25', ['2020-08-16', '2021-12-25'], False),
    # the oldest and the latest date that food can have
    ('31/10/2018', [], True),
    ('01/11/2018', ['2018-11-01'], False),
    ('28/11/2026', ['2026-11-28'], False),
    ('29/11/2026', [], True),
    # no such month
    ('13 2021', [], False),
    ('00.2021', [], False),
    ('2021.13', [], True),
    ('2021.00', [], True),
    # times and prices, not days
    ('25.30', [], False),
    ('10.35', [], False),
    ('15.18', [], False),
    ('39.10', [], False),
    ('16 SEPT 2021', ['2021-09-16'], False),
    ('AUG-SEP 2021', [], True),
    ('DEC 28 Z1', [], True),  # Z1 is 21, misread
    ('USE BY 01.30 18:04', ['2022-01-30'], False),
    ('20210816 L2', ['2021-08-16'], False),
    ('NO 7. 16/08/2021', ['2021-08-16'], False),
    ('USE BY 28/12.', ['2021-12-28'], False),
    ('USE BY 28/12 - KEEP COOL', ['2021-12-28'], False),
    ('036 08 2021 12.25', [], True),
    ('06 208 2021 12.25', [], False),
    ('AUG 106, 2021 12.25', [], False),
    ('06AUG72021 L2', [], True),
    ('AUG 72021', ['2021-08-07'], False),
    ('12 AUG 16 2021', ['2021-08-16'], False),
    ('LOT 7 AUG 16, 2021', ['2021-08-16'], False),
    ('16.08.21L2', ['2021-08-16'], False),
    ('16/08/21KEEP COOL', ['2021-08-16'], False),
]

# a month and a year, but there is a day that could not be read. Seen on real packs: 16:03.2021,
# 1C-07-2020 and 9gw OCT 2021
CASES += [
    ('16:03.2021', [], True),
    ('Pon 1C-07-2020 0.12', [], True),
    ('9gw OCT 2021', [], True),
    ('Higho OCT 2021', [], True),
    ('Higho OCT-2021', [], True),
    ('36.08.2021.12', [], True),
    ('XX AUG 2021', [], True),
    ('USE BY 6X AUG 2021', [], True),
    ('XX/08/2021', [], True),
    ('XX 08 2021', [], True),
    ('XX. 08. 2021', [], True),
    ('9G/08/2021', [], True),
    ('6/08/2021', [], True),
    ('/08/2021', [], True),
    ('.08.2021', [], True),
    ('EXP:/08/2021', [], True),
    ('10:08 2021', [], True),
    ('BEST BEFORE XX/08/2021', [], True),
    ('BEST BEFORE1G 08 2021', [], True),
    ('2021.08.X6', [], True),
    ('2021/08/XX', [], True),
    ('2021 08 X6', [], True),
    ('2021. 08.', [], True),
    ('2021-08-', [], True),
    # nothing is missing here
    ('BEST BEFORE END AUG 2021', ['2021-08-31'], False),
    ('BEST BEFORE END: AUG 2021', ['2021-08-31'], False),
    ('BBE AUG 2021', ['2021-08-31'], False),
    ('(AUG 2021)', ['2021-08-31'], False),
    ('BEST BY 08/2021', ['2021-08-31'], False),
    ('EXP/08/2021', ['2021-08-31'], False),
    ('EXP - 08/2021', ['2021-08-31'], False),
    ('S.K.T. 08 2021', ['2021-08-31'], False),
    ('S.K.T: 08.2021', ['2021-08-31'], False),
    ('ORIGIN 08/2021', ['2021-08-31'], False),
    ('PRD 08/2021', ['2021-08-31'], False),
    ('XQW 05/2022', [], True),  # but this may be a month that could not be read, then a day
    ('EXP: 2021 08', ['2021-08-31'], False),
    ('2021.08 KEEP COOL', ['2021-08-31'], False),
]
# what comes after a day and a month: a time, a weight, a count or a code, or could it be the year?
CASES += [
    ('16 AUG 23 .59', [], True),
    ('16 AUG 10 .15', ['2021-08-16'], False),
    ('16 AUG 15.30', ['2021-08-16'], False),
    ('16 AUG 30.15', [], True),
    ('16 AUG 45.15', [], True),
    ('16 AUG 021.15', [], True),
    ('16 AUG 123:45', [], True),
    ('16 AUG 2.0L', [], True),
    ('16 AUG 1.05L', ['2021-08-16'], False),
    ('16 AUG 1.5L', ['2021-08-16'], False),
    ('16 AUG 2,5KG', ['2021-08-16'], False),
    ('16 AUG 21.5KG', [], True),
    ('16 AUG/500g', [], True),
    ('16 AUG 0800 123456', ['2021-08-16'], False),
    ('16 AUG 021', [], True),
    ('16 AUG 1234', [], True),
    ('16 AUG 200%', [], True),
    ('16 AUG 200 g', ['2021-08-16'], False),
    ('16 AUG 200g', [], True),
    ('16 AUG 202 g', [], True),
    ('16 AUG 568ml', ['2021-08-16'], False),
    ('16 AUG 4x125g', ['2021-08-16'], False),
    ('16 AUG 12EGGS', ['2021-08-16'], False),
    ('16 AUG 2EGGS', [], True),
    ('16 AUG 2G', [], True),
    ('16 AUG 15L', [], True),
    ('16 AUG 125PIECES', ['2021-08-16'], False),
    ('16 AUG 1250PIECES', [], True),
    ('16 JAN Z1345', [], True),
    ('16 JAN Z9345', ['2022-01-16'], False),
    ('16 JAN ZO21KEEP', [], True),
    ('DEC 3O', [], True),
    ('DEC 4S', ['2021-12-04'], False),
]
CASES += [
    ('05 NOW 2022', ['2022-11-05'], False),
    ('24 MAY 2022', ['2022-05-24'], False),  # MAY and MAR, JUN and JUL: one letter apart
    ('24 JUN 2022', ['2022-06-24'], False),
    ('16.08/21', [], True),  # two kinds of gap
    ('16/08 21', [], False),
    ('L16 JAN', ['2022-01-16'], False),
    ('NOV 28 DEC', ['2021-12-28'], False),
    ('2020.10.11.2021.10.11', ['2020-10-11', '2021-10-11'], False),
    ('33.08.2021.12.25', [('2021-08-31', '2021-12-25')], False),
    # a stray sign in the date, and then a time
    ('16’08 2021 12.25', [], True),
    ('16:08 2021 12.25', [], True),
    ('16 AUG’21 12 25', [], True),
    ('2021’AUG 16 12 25', [], True),
    ('21’08 16 12 25', [], True),
    ('16 AUG£202112.25', [], True),
    ('DEC/28A 202012.25', [], True),
    ('2021/08`1612.25', [], True),
    ('2021/08 x1612.25', [], True),
    ('AUG 16x2112.25', [], True),
    ('16/08% 21 12 25', [], True),
    ('AUG;06/26 10:15', [], True),
    ('1/20122021', [], True),
    # a time, a weight or a price first, and then the date
    ('10:15 2021.12.25', ['2021-12-25'], False),
    ('1.13L 16/08/21', ['2021-08-16'], False),
    ('£1.10 2021.12.25', ['2021-12-25'], False),
    ('16 AUG £21.50', ['2021-08-16'], False),
    ('2045 16 AUG', ['2021-08-16'], False),  # 20:45
    ('12 BB DEC 22', [('2021-12-22', '2022-12-31')], False),
    # is that a year, or a piece of one?
    ('16 AUG.,21', [], True),
    ('16 AUG--10:15', [], True),
    ('16 AUG 09', [], True),
    ('16 AUG 011', [], True),
    ('06 MAR 02021', [], True),
    ('16 AUG – 18°C', [], True),
    ('USE BY 28.12 O2020', [], True),
    ('EXP:12/20|', [], True),
    ('2021 1 NOV-20', [], True),
    ('1 NOV 20.. 2021', [], True),
]
# on another day, the same writing can mean something else
OTHER_DAYS = [
    (dt.date(2026, 12, 24), '16 JAN 202L', [], True),  # 20 is still the start of a year
    (dt.date(2026, 12, 24), '16 JAN 20.26', [], True),
    (dt.date(2026, 12, 24), '16 JAN 3L', [], True),  # 31, misread
    (dt.date(2026, 12, 24), '16 JAN', ['2027-01-16'], False),
    (dt.date(2026, 12, 24), '16 AUG 180°C', [], True),
    # 2020 is too long ago to be right, but 2025 is no better
    (dt.date(2026, 12, 24), '21 10 20.12.25', [], True),
    (dt.date(2026, 12, 24), '2020. 10. 21.12.25', [], True),
    (dt.date(2026, 12, 24), '21 OCT 20.12.25', [], True),
    (dt.date(2026, 12, 24), 'OCT 21 20.12.25', [], True),
    (dt.date(2020, 6, 1), '29 FEB', ['2020-02-29'], False),
    (dt.date(2020, 10, 1), '29 FEB', [], False),  # more than half a year ago
]


def test_dates():
    wrong = []
    for today, text, want, scrap in [(TODAY, *c) for c in CASES] + OTHER_DAYS:
        got, left = read_dates(text, today)
        got = [tuple(map(str, f['ways'])) if len(f['ways']) > 1 else str(f['ways'][0]) for f in got]
        unsure = 'maybe' if left and all(s.get('weak') for s in left) else bool(left)
        if got != want or unsure != scrap:
            wrong.append((text, 'wanted', want, scrap, 'got', got, left))
    assert not wrong, '\n'.join(map(str, wrong))


# is it the day the food was made? # = the date
MADE = (
    'PACKED #|PACKED ON #|PACKED: #|PACK DATE #|PACK DAYE #|PACKING DATE #|PKD #|PRODUCED #|PROD. '
    '#|'
    'PRODUCTION DATE #|DATE OF PRODUCTION #|MFG #|MFD. #|MANUF. DATE #|MANUFACTURED ON #|'
    'DATE OF MANUFACTURE #|MANUFACTURING DATE #|MADE ON #|MADE: #|BAKED ON #|FROZEN ON #|'
    'BOTTLED ON #|ROASTED ON #|# 제조|제조일 #|PD #|FD:#|BEST BEFORE 08/2022 PACKED #|# PRODUCED'
).split('|')
NOT_MADE = (
    '#|USE BY #|EXP #|BBE #|PACKED IN A PROTECTIVE ATMOSPHERE #|# PACKED IN THE UK|MADE IN KOREA #|'
    'PRODUCED IN THE UK #|PRODUCED BY A FARM #|PACKED FOR A SHOP #|MANUFACTURED UNDER LICENCE #|'
    'HOMEMADE #|FRESHLY BAKED #|KEEP FROZEN #|DO NOT REFREEZE ONCE FROZEN. #|BAKED ONION #|'
    'MULTIPACK #|4 PACK #|PACK DESIGN #|2PD1 #|PROTEIN #|PACKED ON THE FARM USE BY #|'
    'PROD. DATE BEST BEFORE #'
).split('|')


def test_day_made():
    for words, want in [(w, True) for w in MADE] + [(w, False) for w in NOT_MADE]:
        text = words.replace('#', '16.08.2021')
        assert day_made(text, words.index('#')) == want, text


if __name__ == '__main__':
    test_dates()
    test_day_made()
    many = len(CASES) + len(OTHER_DAYS) + len(MADE) + len(NOT_MADE)
    print(many, 'date cases, all right')
