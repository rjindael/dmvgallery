"""
Turn downloaded files into lists of cells. Everything comes out as rows of
python values (str, int, float, datetime) so parsers don't care where the
data came from.
"""
import csv
import io
import re
import warnings
import zipfile
from datetime import datetime, timedelta


def decode(data):
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", "replace")


def read_csv(data):
    return list(csv.reader(io.StringIO(decode(data))))


def read_lines(data):
    return [[line.rstrip("\r")] for line in decode(data).split("\n")]


def read_xlsx(data, sheet=0):
    import openpyxl
    warnings.filterwarnings("ignore", module="openpyxl")
    wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    ws = wb.worksheets[sheet] if isinstance(sheet, int) else wb[sheet]
    rows = [list(r) for r in ws.iter_rows(values_only=True)]
    wb.close()
    return rows


def read_xls(data, sheet=0):
    import xlrd
    wb = xlrd.open_workbook(file_contents=data)
    ws = wb.sheet_by_index(sheet)
    out = []
    for i in range(ws.nrows):
        row = []
        for j, cell in enumerate(ws.row(i)):
            if cell.ctype == xlrd.XL_CELL_DATE:
                row.append(xlrd.xldate.xldate_as_datetime(cell.value, wb.datemode))
            else:
                row.append(cell.value)
        out.append(row)
    return out


def read_sheet(data, name="", sheet=0):
    """Sniff xlsx vs legacy xls from the bytes rather than trusting extensions."""
    if data[:2] == b"PK":
        return read_xlsx(data, sheet)
    return read_xls(data, sheet)


def read_pdf_text(data):
    import pypdf
    reader = pypdf.PdfReader(io.BytesIO(data))
    return [page.extract_text() or "" for page in reader.pages]


def zip_member(data, pattern):
    z = zipfile.ZipFile(io.BytesIO(data))
    names = [n for n in z.namelist() if not n.startswith("__MACOSX") and re.search(pattern, n)]
    return [(n, z.read(n)) for n in sorted(names)]


# cell helpers

def text(value):
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).strip()


def as_date(value):
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, (int, float)) and 20000 < value < 80000:
        # excel serial date
        return (datetime(1899, 12, 30) + timedelta(days=float(value))).date()
    s = text(value)
    for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%m/%d/%y", "%Y-%m-%d-%H.%M.%S.%f", "%Y%j"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def find_header(rows, *needles, limit=10):
    """Index of the first row containing every needle (case-insensitive)."""
    for i, row in enumerate(rows[:limit]):
        cells = [text(c).upper() for c in row]
        if all(any(n.upper() in c for c in cells) for n in needles):
            return i
    return None


def column(header, *needles):
    cells = [text(c).upper() for c in header]
    for n in needles:
        for i, c in enumerate(cells):
            if n.upper() in c:
                return i
    return None


def html_text(data):
    """Visible text of an html page, one line per block element."""
    from html.parser import HTMLParser

    class Text(HTMLParser):
        BLOCK = {"p", "div", "li", "br", "tr", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article"}

        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.out = []
            self.skip = 0

        def handle_starttag(self, tag, attrs):
            if tag in ("script", "style", "noscript"):
                self.skip += 1
            elif tag in self.BLOCK:
                self.out.append("\n")

        def handle_endtag(self, tag):
            if tag in ("script", "style", "noscript"):
                self.skip = max(0, self.skip - 1)
            elif tag in self.BLOCK:
                self.out.append("\n")

        def handle_data(self, d):
            if not self.skip:
                self.out.append(d)

    p = Text()
    p.feed(decode(data))
    return [re.sub(r"\s+", " ", line).strip() for line in "".join(p.out).split("\n") if line.strip()]
