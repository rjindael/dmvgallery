"""
Every public records release we know how to read.

Each source lists where the files live and a parser that yields plate dicts:
    text, status, customer_meaning, reviewer_comments, reason_code, reason,
    requested_on, year, extra

Status meanings:
    approved  reviewed by the dmv and allowed
    denied    an application that was turned down
    banned    on a do-not-issue / objectionable list (may never have been applied for)
    recalled  issued, then pulled back
"""
import json
import re
import urllib.request
from dataclasses import dataclass, field

from app.scrapers.readers import (
    as_date, column, read_csv, read_lines, read_pdf_text, read_sheet, text, zip_member,
)

MUCKROCK = "https://cdn.muckrock.com/foia_files"
GH = "https://raw.githubusercontent.com"


@dataclass
class Source:
    slug: str
    state: str
    title: str
    urls: list
    parse: object
    format: str
    provenance: str
    page_url: str = None
    description: str = ""
    years: tuple = (None, None)
    extra: dict = field(default_factory=dict)

    def resolve_urls(self):
        return self.urls() if callable(self.urls) else list(self.urls)


CATALOG = {}


def source(**kw):
    def wrap(fn):
        s = Source(parse=fn, **kw)
        CATALOG[s.slug] = s
        return fn
    return wrap


def one_column(rows, skip=0, status="banned", year=None, pattern=None):
    """Lists that are nothing but plate text, one per row."""
    for row in rows[skip:]:
        if not row:
            continue
        value = text(row[0])
        if not value or (pattern and not re.search(pattern, value)):
            continue
        yield {"text": value, "status": status, "year": year}


# california: the good stuff, with applicant meanings and reviewer notes

CA_STATUS = {"Y": "approved", "N": "denied"}

CA_REASONS = {
    "1": "Sexual connotation or intimate body parts",
    "2": "Profanity, obscenity or repulsive",
    "3": "Negative connotation to a group",
    "4": "Misrepresents law enforcement",
    "5": "Foreign or slang word with the above",
    "6": "Mirror reading has the above",
    "7": "Drugs, alcohol or illegal activity",
}

NOT_ON_RECORD = re.compile(r"no micro|reg 17|quickweb", re.I)


def _ca_comment(value):
    value = text(value)
    if not value:
        return None
    # "no micro", "reg 17" etc. mean the original wasn't kept; only drop the cell when
    # that's all it says, not when it's tacked onto a real note
    rest = NOT_ON_RECORD.sub("", value)
    if NOT_ON_RECORD.search(value) and len(re.sub(r"[^A-Za-z]", "", rest)) < 12:
        return None
    return value


def _exact_row(rows, label, limit=30):
    for i, row in enumerate(rows[:limit]):
        for j, cell in enumerate(row):
            if text(cell).strip(" *").upper() == label:
                return i, j
    return None, None


def _order_date(rows):
    for row in rows[:12]:
        for i, cell in enumerate(row[:-1]):
            if "ORDER DATE" in text(cell).upper():
                return as_date(row[i + 1])
    return None


def _ca_rows(rows, year=None):
    ordered = _order_date(rows)
    # match the header cell exactly; "VET PLATE" in a comment is not a header
    h, _ = _exact_row(rows, "PLATE")
    if h is not None:
        header = rows[h]
        c_plate = column(header, "PLATE")
        c_code = column(header, "REASON")
        c_meaning = column(header, "MEANING")
        c_comments = column(header, "COMMENT")
        c_status = column(header, "STATUS")
    else:
        # older order sheets only label the status column:
        # plate | reviewer comment | STATUS | applicant meaning
        h, c_status = _exact_row(rows, "STATUS")
        if h is None or c_status < 2:
            return
        c_plate, c_comments, c_meaning, c_code = c_status - 2, c_status - 1, c_status + 1, None
    for row in rows[h + 1:]:
        if c_plate is None or len(row) <= c_plate:
            continue
        plate = text(row[c_plate])
        if not plate or plate.upper() == "PLATE":
            continue
        status = CA_STATUS.get(text(row[c_status]).upper()[:1]) if c_status is not None and c_status < len(row) else None
        raw_code = text(row[c_code]) if c_code is not None and c_code < len(row) else ""
        # reviewers write things like "1 OR 2", "7D?" or "2,3"; keep the first real code
        m = re.search(r"[1-7]", raw_code)
        code = m.group(0) if m else None
        yield {
            "text": plate,
            "status": status or "unknown",
            "customer_meaning": _ca_comment(row[c_meaning]) if c_meaning is not None and c_meaning < len(row) else None,
            "reviewer_comments": _ca_comment(row[c_comments]) if c_comments is not None and c_comments < len(row) else None,
            "reason_code": code,
            "reason": CA_REASONS.get(code) if code else None,
            "extra": {"review_code": raw_code} if raw_code and raw_code != code else {},
            "requested_on": ordered,
            "year": year,
        }


@source(
    slug="ca-2015-2016",
    state="CA",
    title="Personalized plate applications flagged for review, 2015–2016",
    urls=[f"{GH}/21five/ca-license-plates/master/applications.csv"],
    format="csv",
    provenance="California Public Records Act request by Noah Veltman, compiled by 21five",
    page_url="https://github.com/veltman/ca-license-plates",
    description="Every application the DMV's review committee looked at, with what the applicant said it meant and what the reviewer thought.",
    years=(2015, 2016),
)
def ca_2015(files):
    for _, data in files:
        yield from _ca_rows(read_csv(data))


@source(
    slug="ca-2017",
    state="CA",
    title="Personalized plate applications flagged for review, 2017",
    urls=[f"{GH}/21five/ca-license-plates/master/applications2017.csv"],
    format="csv",
    provenance="California Public Records Act request by 21five",
    page_url="https://github.com/21five/ca-license-plates",
    description="January through mid-July 2017, same fields as the 2015–16 release.",
    years=(2017, 2017),
)
def ca_2017(files):
    for _, data in files:
        yield from _ca_rows(read_csv(data), year=2017)


def _ca_2013_urls():
    api = "https://api.github.com/repos/dannguyen/dmv-vanity-plate-rejections/git/trees/HEAD?recursive=1"
    req = urllib.request.Request(api, headers={"User-Agent": "dmvgallery", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        tree = json.load(r)["tree"]
    prefix = "data/muckrock/fetched/CA/"
    return [
        f"{GH}/dannguyen/dmv-vanity-plate-rejections/master/{t['path']}"
        for t in tree
        if t["path"].startswith(prefix) and t["path"].lower().endswith((".xls", ".xlsx"))
    ]


@source(
    slug="ca-2013",
    state="CA",
    title="Review committee workbooks, 2013",
    urls=_ca_2013_urls,
    format="xlsx",
    provenance="MuckRock request #11655 by Shawn Musgrave, mirrored by Dan Nguyen",
    page_url="https://github.com/dannguyen/dmv-vanity-plate-rejections",
    description="Hundreds of the review committee's own spreadsheets, one per batch of applications.",
    years=(2013, 2013),
)
def ca_2013(files):
    for name, data in files:
        try:
            rows = read_sheet(data, name)
        except Exception:
            continue
        for plate in _ca_rows(rows, year=2013):
            plate["extra"] = {**plate.get("extra", {}), "workbook": name.rsplit("/", 1)[-1]}
            yield plate


# new york

@source(
    slug="ny-2010-2014-rejected",
    state="NY",
    title="Rejected personalized plates, Oct 2010 – Sep 2014",
    urls=[f"{GH}/datanews/license-plates/master/rejected-plates.csv"],
    format="csv",
    provenance="Freedom of Information Law request by WNYC Data News",
    page_url="https://github.com/datanews/license-plates",
    years=(2010, 2014),
)
def ny_rejected(files):
    for _, data in files:
        for row in read_csv(data)[1:]:
            if len(row) >= 2 and row[1].strip():
                d = as_date(row[0])
                yield {"text": row[1], "status": "denied", "requested_on": d, "year": d.year if d else None}


@source(
    slug="ny-red-guide",
    state="NY",
    title="The \"Red Guide\" of banned combinations",
    urls=[f"{GH}/datanews/license-plates/master/red-guide.csv"],
    format="csv",
    provenance="Freedom of Information Law request by WNYC Data News",
    page_url="https://github.com/datanews/license-plates",
    description="The list New York's DMV checks applications against before a human ever looks.",
    years=(2014, 2014),
)
def ny_red_guide(files):
    for _, data in files:
        yield from one_column(read_csv(data), skip=1, year=2014)


@source(
    slug="ny-2014-special",
    state="NY",
    title="Rejected special reservation plates, 2014",
    urls=[f"{MUCKROCK}/Copy_of_FOIL_2014-4273_-_Copy_of_Rejected_special_reservation_plates_-_Response_Data.xlsx"],
    format="xlsx",
    provenance="MuckRock FOIL request 2014-4273",
    years=(2014, 2014),
)
def ny_special(files):
    for name, data in files:
        yield from one_column(read_sheet(data, name), skip=1, status="denied", year=2014)


PULLED_YEAR = re.compile(r"Pulled.*?(20\d\d)")


@source(
    slug="ny-2017-2021-pulled",
    state="NY",
    title="Pulled plates, 2017–2021",
    urls=[f"{MUCKROCK}/2022/02/21/2-9-22_MR118640.zip"],
    format="pdf",
    provenance="MuckRock request #118640 by Conor Skelding",
    page_url="https://www.muckrock.com/foi/new-york-16/vanity-plate-rejections-since-2016-nys-dmv-118640/",
    description="Plates the DMV pulled, year by year.",
    years=(2017, 2021),
)
def ny_pulled(files):
    for _, zipped in files:
        for _, pdf in zip_member(zipped, r"Binder1\.pdf$"):
            year = None
            for page in read_pdf_text(pdf):
                for line in page.splitlines():
                    line = line.strip()
                    m = PULLED_YEAR.search(line) if len(line) > 9 else None
                    if m:
                        year = int(m.group(1))
                        continue
                    # some lines carry the plate type, "VAGMAG~ORG" or "FRIG-mot"
                    kind = None
                    m = re.match(r"^(.*?)\s*[~-]\s*([A-Za-z]{3})$", line)
                    if m and len(m.group(1)) >= 2:
                        line, kind = m.group(1), m.group(2).upper()
                    if line and len(line) <= 8:
                        yield {"text": line, "status": "recalled", "year": year, "extra": {"plate_type": kind} if kind else {}}


# texas: denied lists as pdfs, one line per request

TX_LINE = re.compile(r"(\d{1,2}/\d{1,2}/\d{4})")
MONTHS = re.compile(r"(January|February|March|April|May|June|July|August|September|October|November|December) \d{4}$")


def _tx_pdf(data, date_first):
    for page in read_pdf_text(data):
        for line in page.splitlines():
            line = MONTHS.sub("", line.strip()).strip()
            if not TX_LINE.search(line) or line.lower().startswith(("request", "declined")):
                continue
            if date_first:
                m = re.match(r"(\d{1,2}/\d{1,2}/\d{4})\s+(.+)$", line)
                if not m:
                    continue
                d, plate = m.group(1), m.group(2)
            else:
                m = re.match(r"(.+?)\s+(\d{1,2}/\d{1,2}/\d{4})$", line)
                if not m:
                    continue
                plate, d = m.group(1), m.group(2)
            when = as_date(d)
            yield {"text": plate.strip(), "status": "denied", "requested_on": when, "year": when.year if when else None}


@source(
    slug="tx-2025",
    state="TX",
    title="Declined plate selections, 2025",
    urls=["https://static.fox4news.com/www.fox4news.com/content/uploads/2026/01/denied_plate_selections_cy2025.pdf"],
    format="pdf",
    provenance="Texas DMV records release, published by FOX 4 Dallas–Fort Worth",
    years=(2025, 2025),
)
def tx_2025(files):
    for _, data in files:
        yield from _tx_pdf(data, date_first=False)


@source(
    slug="tx-2021",
    state="TX",
    title="Declined plates by month, Jan–Sep 2021",
    urls=[f"{MUCKROCK}/2022/03/18/{m:02d}-2021.pdf" for m in range(1, 10)],
    format="pdf",
    provenance="MuckRock request #125675 by Adam Steinbaugh",
    years=(2021, 2021),
)
def tx_2021(files):
    for _, data in files:
        yield from _tx_pdf(data, date_first=True)


@source(
    slug="tx-fy2013",
    state="TX",
    title="Declined plates, fiscal year 2013",
    urls=[f"{MUCKROCK}/FY_13-DeclinedPlatesByMonthDate.pdf"],
    format="pdf",
    provenance="MuckRock request #11594",
    years=(2012, 2013),
)
def tx_2013(files):
    for _, data in files:
        yield from _tx_pdf(data, date_first=True)


# arizona

@source(
    slug="az-2022-disapproved",
    state="AZ",
    title="Master list of disapproved plates, 2022",
    urls=[f"{MUCKROCK}/2022/03/02/Disapproved_Plates.xlsx"],
    format="xlsx",
    provenance="MuckRock request #125600 by Adam Steinbaugh",
    years=(2022, 2022),
)
def az_2022(files):
    for name, data in files:
        yield from one_column(read_sheet(data, name), year=2022)


@source(
    slug="az-2014-prohibited",
    state="AZ",
    title="Prohibited plates, 2014",
    urls=[f"{MUCKROCK}/ADOT_MVD_Prohibited_Plates.txt"],
    format="txt",
    provenance="MuckRock request #12606",
    years=(2014, 2014),
)
def az_2014(files):
    for _, data in files:
        yield from one_column(read_lines(data), year=2014)


# massachusetts

@source(
    slug="ma-2018-2022",
    state="MA",
    title="Denied passenger vanity plates, 2018–2022",
    urls=[f"{MUCKROCK}/2022/03/31/Responsive_Records-_P000426.xlsx"],
    format="xlsx",
    provenance="MuckRock request #125646 by Adam Steinbaugh",
    years=(2018, 2022),
)
def ma_2018(files):
    for name, data in files:
        rows = read_sheet(data, name)
        for row in rows[1:]:
            if len(row) >= 3 and text(row[2]):
                year = text(row[0])
                yield {
                    "text": text(row[2]),
                    "status": "denied",
                    "year": int(year) if year.isdigit() else None,
                    "extra": {"plate_type": text(row[1])} if text(row[1]) else {},
                }


@source(
    slug="ma-2013",
    state="MA",
    title="Denied vanity plates, 2013",
    urls=[f"{MUCKROCK}/DENIED_VANITY_PLATES_for_joan.xls"],
    format="xls",
    provenance="MuckRock request #11581",
    years=(2013, 2013),
)
def ma_2013(files):
    for name, data in files:
        rows = read_sheet(data, name)
        for row in rows[1:]:
            if row and text(row[0]):
                d = as_date(row[2]) if len(row) > 2 else None
                yield {
                    "text": text(row[0]),
                    "status": "denied",
                    "requested_on": d,
                    "year": 2013,
                    "reason": (text(row[4]).capitalize() or None) if len(row) > 4 else None,
                }


# wisconsin

@source(
    slug="wi-objectionable",
    state="WI",
    title="Full objectionable plate list, 2022",
    urls=[f"{MUCKROCK}/2022/03/30/OBJPLATE.csv"],
    format="csv",
    provenance="MuckRock request #125679 by Adam Steinbaugh",
    years=(2022, 2022),
)
def wi_list(files):
    for _, data in files:
        yield from one_column(read_csv(data), year=2022)


def _wi_decisions(rows, year):
    for row in rows[1:]:
        if row and text(row[0]):
            d = as_date(row[2]) if len(row) > 2 else None
            yield {"text": text(row[0]), "status": "denied", "requested_on": d, "year": d.year if d else year}


@source(
    slug="wi-2021",
    state="WI",
    title="Plates found objectionable, 2021",
    urls=[f"{MUCKROCK}/2022/03/30/Objectionable_plates_1-1-2021_thru_12-31-2021.xlsx"],
    format="xlsx",
    provenance="MuckRock request #125679 by Adam Steinbaugh",
    years=(2021, 2021),
)
def wi_2021(files):
    for name, data in files:
        yield from _wi_decisions(read_sheet(data, name), 2021)


@source(
    slug="wi-2022",
    state="WI",
    title="Plates found objectionable, Jan–Mar 2022",
    urls=[f"{MUCKROCK}/2022/03/30/Objectionable_plates_1-1-2022_thru_3-7-2022.xlsx"],
    format="xlsx",
    provenance="MuckRock request #125679 by Adam Steinbaugh",
    years=(2022, 2022),
)
def wi_2022(files):
    for name, data in files:
        yield from _wi_decisions(read_sheet(data, name), 2022)


@source(
    slug="wi-2021-recalled",
    state="WI",
    title="Plates recalled after being issued, 2021",
    urls=[f"{MUCKROCK}/2022/03/30/Recall_plates_2021.xlsx"],
    format="xlsx",
    provenance="MuckRock request #125679 by Adam Steinbaugh",
    description="Issued, then cancelled once someone decided they were objectionable.",
    years=(2021, 2021),
)
def wi_recalled(files):
    for name, data in files:
        yield from one_column(read_sheet(data, name), skip=1, status="recalled", year=2021)


@source(
    slug="wi-2013",
    state="WI",
    title="Plates added to the objectionable list, 2013",
    urls=[f"{MUCKROCK}/2013_objectionable.xlsx"],
    format="xlsx",
    provenance="MuckRock request #11654",
    years=(2013, 2013),
)
def wi_2013(files):
    for name, data in files:
        for row in read_sheet(data, name):
            if row and text(row[0]):
                d = as_date(row[1]) if len(row) > 1 else None
                if d:
                    yield {"text": text(row[0]), "status": "denied", "requested_on": d, "year": d.year}


# the rest

@source(
    slug="or-2013",
    state="OR",
    title="Custom plates denied by panel, 2013",
    urls=[f"{MUCKROCK}/Denied_Custom_Plates_CY2013.xlsx"],
    format="xlsx",
    provenance="MuckRock request #11590",
    years=(2013, 2013),
)
def or_2013(files):
    for name, data in files:
        for row in read_sheet(data, name)[1:]:
            if row and text(row[0]):
                comment = text(row[3]).replace("PANEL DENIED - ", "")
                d = as_date(text(row[4])[:10]) if len(row) > 4 else None
                yield {
                    "text": text(row[0]),
                    "status": "denied",
                    "reason": comment.capitalize() or None,
                    "requested_on": d,
                    "year": 2013,
                }


@source(
    slug="la-2011-2014",
    state="LA",
    title="Rejected personalized plates, Sep 2011 – Sep 2014",
    urls=[f"{MUCKROCK}/PersonalizedPlates_Rejected.xlsx"],
    format="xlsx",
    provenance="MuckRock request #12347",
    years=(2011, 2014),
)
def la(files):
    for name, data in files:
        yield from one_column(read_sheet(data, name), skip=1, status="denied")


@source(
    slug="md-2014",
    state="MD",
    title="Objectionable vanity plate list, 2014",
    urls=[f"{MUCKROCK}/Objectionable_Plate_List.xls"],
    format="xls",
    provenance="MuckRock request #11795",
    years=(2014, 2014),
)
def md(files):
    for name, data in files:
        yield from one_column(read_sheet(data, name), skip=1, year=2014)


@source(
    slug="nc-2022",
    state="NC",
    title="Bad plate text list, as of Jan 1 2022",
    urls=[f"{MUCKROCK}/2022/03/30/Bad_Plate_Text_List_as_of_Jan_1_2022.xlsx"],
    format="xlsx",
    provenance="MuckRock request #125664 by Adam Steinbaugh",
    years=(2022, 2022),
)
def nc(files):
    for name, data in files:
        yield from one_column(read_sheet(data, name), skip=2, year=2022)


@source(
    slug="mt-2014",
    state="MT",
    title="Excluded plate text, May 2014",
    urls=[f"{MUCKROCK}/Excluded_Plate_Text_May_2014.xlsx"],
    format="xlsx",
    provenance="MuckRock request #11681",
    years=(2014, 2014),
)
def mt(files):
    for name, data in files:
        yield from one_column(read_sheet(data, name), year=2014)


@source(
    slug="wa-2013",
    state="WA",
    title="Plates added to the do-not-issue list, 2013",
    urls=[f"{MUCKROCK}/2013_plates_added_to_do_not_issue_list.xls"],
    format="xls",
    provenance="MuckRock request #11661",
    years=(2013, 2013),
)
def wa(files):
    for name, data in files:
        for row in read_sheet(data, name)[1:]:
            if len(row) > 1 and text(row[1]):
                d = as_date(text(row[0]))
                yield {
                    "text": text(row[1]),
                    "status": "banned",
                    "requested_on": d,
                    "year": 2013,
                    "reason": (text(row[6]).capitalize() or None) if len(row) > 6 else None,
                }


@source(
    slug="ct-2021",
    state="CT",
    title="Personalized text exclusion list, 2021",
    urls=[f"{MUCKROCK}/2022/04/25/Copy_of_Exclusion_list.122721media_request.xlsx"],
    format="xlsx",
    provenance="MuckRock request #125598 by Adam Steinbaugh",
    years=(2021, 2021),
)
def ct(files):
    for name, data in files:
        for row in read_sheet(data, name)[1:]:
            if len(row) > 1 and text(row[1]):
                yield {"text": text(row[1]), "status": "banned", "year": 2021}


@source(
    slug="va-2022",
    state="VA",
    title="Rejected personalized plates, 2022",
    urls=[f"{GH}/waldoj/rejected-plates/main/plates.txt"],
    format="txt",
    provenance="Virginia DMV records via VPM News, collected by Waldo Jaquith",
    page_url="https://www.vpm.org/news/2022-08-29/fartcar-the-license-plates-virginia-dmv-wont-let-you-have",
    years=(2022, 2022),
)
def va(files):
    for _, data in files:
        yield from one_column(read_lines(data), status="denied", year=2022)


@source(
    slug="fl-2021",
    state="FL",
    title="Personalized plates rejected on final review, 2021",
    urls=[f"{GH}/perfectly-preserved-pie/rejectedplates/main/States/2021-florida.csv"],
    format="csv",
    provenance="Florida HSMV records, collected in perfectly-preserved-pie/rejectedplates",
    page_url="https://github.com/perfectly-preserved-pie/rejectedplates",
    years=(2021, 2021),
)
def fl(files):
    for _, data in files:
        for row in read_csv(data)[1:]:
            if not row or not text(row[0]):
                continue
            d = as_date(row[9]) if len(row) > 9 else None
            yield {
                "text": text(row[0]),
                "status": "approved" if len(row) > 3 and row[3].strip() == "A" else "denied",
                "reviewer_comments": (text(row[8]) or None) if len(row) > 8 else None,
                "requested_on": d,
                "year": 2021,
            }


@source(
    slug="nj-2013",
    state="NJ",
    title="Objectionable plate strings, 2013",
    urls=[f"{GH}/perfectly-preserved-pie/rejectedplates/main/States/2013-NewJersey.csv"],
    format="csv",
    provenance="NJ Motor Vehicle Commission via MuckRock request #11649, collected in perfectly-preserved-pie/rejectedplates",
    years=(2013, 2013),
)
def nj(files):
    for _, data in files:
        yield from one_column(read_csv(data), skip=1, year=2013)


MI_LINE = re.compile(r"^(\S+)\s+(All|Special Cause:.*|.*Plates?.*)$")


@source(
    slug="mi-2022",
    state="MI",
    title="Banned word file, 2022",
    urls=[f"{MUCKROCK}/2022/03/31/BWF.03222022.pdf"],
    format="pdf",
    provenance="MuckRock request #125647 by Adam Steinbaugh",
    description="Michigan's banned word file. Some entries are only banned on certain specialty plates.",
    years=(2022, 2022),
)
def mi(files):
    for _, data in files:
        for page in read_pdf_text(data):
            for line in page.splitlines():
                m = MI_LINE.match(line.strip())
                if not m or m.group(1) == "Bad":
                    continue
                scope = m.group(2).strip()
                yield {
                    "text": m.group(1),
                    "status": "banned",
                    "year": 2022,
                    "reason": None if scope == "All" else f"Banned on {scope}",
                }


# 2012 "banned plates" requests collected by governmentattic.org. These were
# scanned paper, OCR'd by Dan Nguyen; only the states whose scans came out as
# clean lists are worth importing. Expect the odd misread character.

GA_BASE = f"{GH}/dannguyen/dmv-vanity-plate-rejections/master/data/governmentattic.org"
OCR_PLATE = re.compile(r"[A-Z0-9][A-Z0-9 &*.\-@!]{1,7}")
OCR_NOISE = {
    "STATE", "THE", "AND", "DEPARTMENT", "PLATE", "PLATES", "PAGE", "DATE", "LICENSE", "MOTOR", "VEHICLE",
    "DIVISION", "REASON", "REJECT", "DENIED", "NUMBER", "TOTAL", "AGENCY", "REQ", "YES", "COPY", "OBSCENE",
    "INVALID", "RECEIVED", "CONTINUED", "SPECIAL", "REVENUE", "OFFICE",
}


def ocr_rows(rows):
    """Only rows made up entirely of plate-shaped cells; prose and letterheads fall out."""
    for row in rows:
        cells = [text(c) for c in row if text(c)]
        if not cells or not all(OCR_PLATE.fullmatch(c) for c in cells):
            continue
        for c in cells:
            # two character cells are mostly column codes (state, plate type), not plates
            if len(c) >= 3 and c not in OCR_NOISE and re.search(r"[A-Z]", c):
                yield c


def _governmentattic(state, name, years=(2012, 2012)):
    slug = f"{state.lower()}-{years[0]}-ga"

    def parse(files):
        for fname, data in files:
            for plate in ocr_rows(read_sheet(data, fname)):
                yield {"text": plate, "status": "banned", "year": years[1], "extra": {"ocr": True}}

    CATALOG[slug] = Source(
        slug=slug,
        state=state,
        title=f"Banned plate list, {years[0]}" + (f"–{years[1]}" if years[1] != years[0] else ""),
        urls=[f"{GA_BASE}/ocr-xls/{name}.xlsx"],
        parse=parse,
        format="pdf",
        provenance="FOIA requests collected by Government Attic, OCR'd by Dan Nguyen",
        page_url="https://www.governmentattic.org/docs/StateDMV-ForbidPlates.html",
        description="Scanned pages run through OCR, so a few plates may have a misread character.",
        years=years,
    )


for _state, _name, _years in [
    ("AR", "AR-BannedPlates_2012", (2012, 2012)),
    ("DC", "DC-BannedPlates_2012", (2012, 2012)),
    ("GA", "GA-BannedPlates_2012", (2012, 2012)),
    ("IA", "IA-BannedPlates_2012", (2012, 2012)),
    ("KS", "KS-BannedPlates_2012", (2012, 2012)),
    ("ME", "ME-BannedPlates_2012", (2012, 2012)),
    ("OK", "OK-BannedPlates_2010-2013", (2010, 2013)),
    ("VT", "VT-BannedPlates_2012", (2012, 2012)),
]:
    _governmentattic(_state, _name, _years)
