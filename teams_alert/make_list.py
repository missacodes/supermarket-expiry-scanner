"""Make the Excel list of shelf checks that the Teams alert reads. Times are kept as plain text,
because dates and times from Excel are easy to misread.
python3 teams_alert/make_list.py
"""

from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo

CHECKS = [
    ('Milk', '07:00', 'yes'),
    ('Yoghurt', '07:00', ''),
    ('Cooked meat', '07:00', 'yes'),
    ('Ready meals', '14:00', ''),
    ('Pizza', '14:00', ''),
    ('Milk', '18:00', ''),
]
HELP = [
    'How to use this list',
    'Each row is one shelf to check today.',
    'Type yes in the yellow Done column when a shelf has been photographed and every red pack is '
    'off it.',
    'Leave Done empty if it has not been checked. The alert then tells the manager.',
    'Each morning, clear the Done column.',
    'Write times like 07:00. They are kept as text on purpose.',
    'This is a made-up example.',
]
wb = Workbook()
s = wb.active
s.title = 'Shelf checks'
s.sheet_view.showGridLines = False
plain, bold = Font(name='Arial', size=12), Font(name='Arial', size=12, bold=True)
for r, row in enumerate([('Shelf', 'Due', 'Done'), *CHECKS], 1):
    s.row_dimensions[r].height = 22
    for c, v in enumerate(row, 1):
        x = s.cell(r, c, v or None)
        x.font = plain if r > 1 else Font(name='Arial', size=12, bold=True, color='FFFFFF')
        x.number_format = '@'
        x.alignment = Alignment(vertical='center', horizontal='left' if c == 1 else 'center')
        if r > 1 and c == 3:
            x.fill = PatternFill('solid', fgColor='FFF2CC')
t = Table(displayName='ShelfChecks', ref=f'A1:C{len(CHECKS) + 1}')
t.tableStyleInfo = TableStyleInfo(name='TableStyleMedium2', showRowStripes=False)
s.add_table(t)
v = DataValidation(
    type='list',
    formula1='"yes"',
    allow_blank=True,
    showErrorMessage=True,
    errorTitle='Done',
    error='Type yes, or leave it empty.',
)
s.add_data_validation(v)
v.add(f'C2:C{len(CHECKS) + 1}')
for c, w in zip('ABC', (24, 12, 12)):
    s.column_dimensions[c].width = w
n = wb.create_sheet('How to use')
n.sheet_view.showGridLines = False
n.column_dimensions['A'].width = 110
for r, h in enumerate(HELP, 1):
    x = n.cell(r, 1, h)
    x.font = bold if r == 1 else plain
    n.row_dimensions[r].height = 22
s.freeze_panes = 'A2'
wb.properties.creator = 'Supermarket Expiry Scanner'
wb.save(Path(__file__).resolve().parent / 'shelf_checks.xlsx')
