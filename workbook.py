"""Read and write the Excel checklist, keeping the user's formatting."""

import zipfile
from copy import copy
from typing import NamedTuple

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.utils.exceptions import InvalidFileException

from playlist_export import HEADER, ExportError, Song, replace_file

SONG_COLUMNS = len(Song._fields)
MIN_WIDTH, MAX_WIDTH = 12, 60
WRAPPED = Alignment(wrap_text=True, vertical="center")


class Row(NamedTuple):
    values: tuple
    styles: tuple = ()

    @property
    def song(self):
        return Song(*(str(value) for value in self.values[:SONG_COLUMNS]))

    @property
    def user_values(self):
        return self.values[SONG_COLUMNS:]


def is_blank(value):
    return value is None or not str(value).strip()


def check_not_open(path):
    """Excel keeps a small ~$ file beside a workbook while it is open."""
    if (path.parent / f"~${path.name}").exists():
        raise ExportError(f"{path.name} is open in Excel. Close it and try again.")


def load(path):
    """Return (workbook, rows) from an existing checklist."""
    try:
        book = openpyxl.load_workbook(path)
    except (InvalidFileException, zipfile.BadZipFile, KeyError, ValueError) as error:
        raise ExportError(f"{path.name} could not be read, so it was left alone.") from error
    header, *body = book.worksheets[0].iter_rows()
    if tuple(cell.value for cell in header[:SONG_COLUMNS]) != HEADER[:SONG_COLUMNS]:
        raise ExportError(
            f"{path.name} does not start with the columns Artist, Song, Album, "
            "so it was left alone."
        )
    rows = [
        Row(tuple(c.value for c in cells), tuple(copy(c._style) for c in cells))
        for cells in body
        if not all(is_blank(c.value) for c in cells)
    ]
    # An album can be blank, but every song has an artist and a title.
    if any(is_blank(value) for row in rows for value in row.values[:2]):
        raise ExportError(f"{path.name} has an incomplete row, so it was left alone.")
    return book, [
        row._replace(values=(*row.values[:2], row.values[2] or "", *row.user_values))
        for row in rows
    ]


def new_book(rows):
    """Return a workbook laid out to be readable on screen and on paper."""
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "Songs"
    sheet.append(HEADER)
    for cell in sheet[1]:
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="D9E1F2")
    for index, title in enumerate(HEADER):
        longest = max(len(str(v or "")) for r in rows for v in (title, *r.values[index:index + 1]))
        width = min(max(longest + 3, MIN_WIDTH), MAX_WIDTH)
        sheet.column_dimensions[get_column_letter(index + 1)].width = width
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    sheet.print_title_rows = "1:1"
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.fitToHeight = 0
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    return book


def write_row(sheet, number, row):
    for index, value in enumerate(row.values):
        cell = sheet.cell(number, index + 1)
        cell.value = value
        if index < SONG_COLUMNS:
            cell.data_type = "s"  # a title such as "=1" is text, not a formula
        if index < len(row.styles):
            cell._style = copy(row.styles[index])
        else:
            cell.alignment = WRAPPED


def fill(sheet, rows):
    """Replace every row under the header, leaving the column widths alone."""
    sheet.delete_rows(2, sheet.max_row)
    # Row heights and hidden rows belong to positions, not songs, so reset them.
    for number in [n for n in sheet.row_dimensions if n > 1]:
        del sheet.row_dimensions[number]
    for number, row in enumerate(rows, start=2):
        write_row(sheet, number, row)
    last_row = len(rows) + 1
    if sheet.auto_filter.ref:
        sheet.auto_filter.filterColumn = []
        sheet.auto_filter.ref = resize(sheet.auto_filter.ref, last_row)
    for table in sheet.tables.values():
        table.ref = resize(table.ref, last_row)
        if table.autoFilter:
            table.autoFilter.filterColumn = []
            table.autoFilter.ref = table.ref


def resize(cell_range, last_row):
    """Return the range with a new last row: A1:D9 becomes A1:D20."""
    start, end = cell_range.split(":")
    return f"{start}:{end.rstrip('0123456789')}{last_row}"


def save(path, rows, book=None):
    book = book or new_book(rows)
    fill(book.worksheets[0], rows)
    replace_file(path, book.save)
