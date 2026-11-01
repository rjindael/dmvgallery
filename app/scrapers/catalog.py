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
from datetime import datetime

from app.scrapers.readers import (
    as_date, column, decode, html_text, read_csv, read_lines, read_pdf_text, read_sheet, text, zip_member,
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


TXDMV_REPO = f"{GH}/spotlightishere/TxDMV-Denied-Plates/main/PDFs"
TX_REVISED = {"03-2021", "09-2021", "10-2021", "11-2021"}


def _tx_month(month, year):
    name = f"{month:02d}-{year}"
    return f"{TXDMV_REPO}/{name}{'.v2' if name in TX_REVISED else ''}.pdf"


@source(
    slug="tx-2021",
    state="TX",
    title="Declined plates by month, 2021",
    urls=[_tx_month(m, 2021) for m in range(1, 13)],
    format="pdf",
    provenance="Texas DMV public information release to spotlightishere (Jan–Sep also via MuckRock #125675)",
    page_url="https://github.com/spotlightishere/TxDMV-Denied-Plates",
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
                yield {"text": m.group(1), "status": "banned", "year": 2022, "reason": _mi_scope(m.group(2).strip())}


def _mi_scope(scope):
    """Most entries are banned everywhere. The rest only on one specialty plate,
    which michigan calls a "special cause" (the fundraiser plates)."""
    if scope == "All":
        return None
    if scope.startswith("Special Cause:"):
        return f"Not allowed on the {scope.split(':', 1)[1].strip()} specialty plate"
    return f"Not allowed on {scope[0].lower() + scope[1:]}"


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


# newer releases, mostly obtained by local news outlets and published alongside
# their stories. One plate per line unless noted.

def pdf_lines(files, headers=(), status="banned", year=None, max_len=8):
    skip = {h.upper() for h in headers}
    for _, data in files:
        for page in read_pdf_text(data):
            for line in page.splitlines():
                line = line.strip()
                if line and len(line) <= max_len and line.upper() not in skip:
                    yield {"text": line, "status": status, "year": year}


def pdf_regex(files, pattern, build):
    rx = re.compile(pattern)
    for _, data in files:
        for page in read_pdf_text(data):
            for line in page.splitlines():
                m = rx.match(line.strip())
                if m:
                    row = build(m)
                    if row:
                        yield row


def _dated(text_, when, status="denied", **extra):
    d = as_date(when)
    return {"text": text_, "status": status, "requested_on": d, "year": d.year if d else None, **extra}


GDRIVE = "https://drive.google.com/uc?export=download&id="


@source(
    slug="tx-2022",
    state="TX",
    title="Declined plates by month, 2022",
    urls=[_tx_month(m, 2022) for m in range(1, 13)],
    format="pdf",
    provenance="Texas DMV public information release to spotlightishere",
    page_url="https://github.com/spotlightishere/TxDMV-Denied-Plates",
    years=(2022, 2022),
)
def tx_2022(files):
    for _, data in files:
        yield from _tx_pdf(data, date_first=True)


@source(
    slug="co-2023-omit",
    state="CO",
    title="Offensive / omit list, 2023",
    urls=[f"{GDRIVE}1kn7AmM6HhR-ue5GwsruPh26EaFVGIOM7"],
    format="pdf",
    provenance="Colorado DMV, published by Denver7",
    page_url="https://www.denver7.com/news/trending/these-were-colorados-rejected-personalized-license-plates-for-2023",
    description="Every configuration Colorado's system refuses outright.",
    years=(2023, 2023),
)
def co_omit(files):
    yield from pdf_regex(files, r"^Offensive/Omit (.+)$", lambda m: {"text": m.group(1), "status": "banned", "year": 2023})


@source(
    slug="co-2023",
    state="CO",
    title="Rejected personalized plates, 2023",
    urls=[f"{GDRIVE}17XnRXzUDeZRC2LLzHQhqZ7quezAC1N4K"],
    format="pdf",
    provenance="Colorado DMV, published by Westword and Denver7",
    page_url="https://www.denver7.com/news/trending/these-were-colorados-rejected-personalized-license-plates-for-2023",
    years=(2023, 2023),
)
def co_2023(files):
    yield from pdf_lines(files, headers=("Restricted ID",), status="denied", year=2023)


@source(
    slug="co-2022",
    state="CO",
    title="Plates added to the offensive list, 2022",
    urls=[f"{GDRIVE}1ZTwCtBmNV6krj82GdBv19VA5sY1FPOG7"],
    format="pdf",
    provenance="Colorado DMV, published by The Colorado Sun",
    page_url="https://coloradosun.com/2023/01/09/offensive-license-plates/",
    years=(2022, 2022),
)
def co_2022(files):
    yield from pdf_regex(
        files, r"^Offensive/Omit (.+?) (\d{2}-\w{3}-\d{4}) \d\d:\d\d:\d\d$",
        lambda m: _dated(m.group(1), datetime.strptime(m.group(2), "%d-%b-%Y"), status="denied"),
    )


@source(
    slug="mi-2025",
    state="MI",
    title="Banned word file, January 2025",
    urls=["https://bridgemi.com/wp-content/uploads/2025/01/Bad-Word-File_01.10.2025-compressed.pdf"],
    format="pdf",
    provenance="Michigan Secretary of State via a Bridge Michigan FOIA request",
    page_url="https://bridgemi.com/michigan-politics/awwhell-no-see-which-license-plates-are-2damfun-michigan/",
    years=(2025, 2025),
)
def mi_2025(files):
    for row in mi(files):
        row["year"] = 2025
        yield row


@source(
    slug="pa-2025",
    state="PA",
    title="Rejected personalized plates, 2025",
    urls=["https://local21news.com/resources/pdf/af2c8364-c937-4778-89b4-88793924f790-plates11.pdf"],
    format="pdf",
    provenance="PennDOT, released to CBS 21",
    page_url="https://local21news.com/news/local/full-list-penndot-rejected-personalized-license-plates-in-2025-vulgar-sexual-innuendos-law-enforcement-rules-pennsylvania-department-transportation-pa",
    years=(2025, 2025),
)
def pa_2025(files):
    yield from pdf_lines(files, headers=("Decode",), status="denied", year=2025)


@source(
    slug="md-2025",
    state="MD",
    title="Rejected and restricted plates, 2025",
    urls=["https://wtop.com/wp-content/uploads/2026/03/MD-BANNED-PLATES-1.pdf"],
    format="pdf",
    provenance="Maryland MVA, published by WTOP",
    page_url="https://wtop.com/local/2026/03/from-oldaf-to-elonno-which-dc-area-custom-license-plates-were-rejected-in-2025",
    years=(2025, 2025),
)
def md_2025(files):
    yield from pdf_lines(files, headers=("Restricted Word",), status="denied", year=2025)


@source(
    slug="dc-2025",
    state="DC",
    title="Rejected plates, 2025",
    urls=["https://wtop.com/wp-content/uploads/2026/03/DC-Banned-Plates-1.pdf"],
    format="pdf",
    provenance="DC DMV, published by WTOP",
    page_url="https://wtop.com/local/2026/03/from-oldaf-to-elonno-which-dc-area-custom-license-plates-were-rejected-in-2025",
    years=(2025, 2025),
)
def dc_2025(files):
    yield from pdf_lines(files, headers=("Tag #",), status="denied", year=2025)


@source(
    slug="ny-2022-pulled",
    state="NY",
    title="Pulled plates, 2022",
    urls=["https://pix11.com/wp-content/uploads/sites/25/2023/01/Pulled-Plates-2022.pdf"],
    format="pdf",
    provenance="New York DMV, published by PIX11",
    years=(2022, 2022),
)
def ny_2022(files):
    for row in pdf_lines(files, status="recalled", year=2022):
        if not row["text"].lower().startswith("pulled"):
            yield row


@source(
    slug="in-2022",
    state="IN",
    title="Denied personalized plate messages, 2022",
    urls=["https://s3.documentcloud.org/documents/23557214/bmv_denied_-plp_-messages_-2022-002.pdf"],
    format="pdf",
    provenance="Indiana BMV, published by WCPO",
    years=(2022, 2022),
)
def in_2022(files):
    yield from pdf_lines(files, status="denied", year=2022)


def _oh(files):
    yield from pdf_regex(files, r"^(.+?) (\d{1,2}/\d{1,2}/\d{4})$", lambda m: _dated(m.group(1), m.group(2)))


for _slug, _url, _title, _by, _years in [
    ("oh-2021", "https://s3.documentcloud.org/documents/21173242/vanity-license-plates-denied-by-ohio-bmv-in-2021.pdf",
     "Denied special plates, 2021", "WCPO", (2021, 2022)),
    ("oh-2022", "https://ewscripps.brightspotcdn.com/c1/8d/39ca5d0c458ca002d6b50dcc7c88/2022-denied-special-plates.pdf",
     "Denied special plates, 2022", "News 5 Cleveland", (2022, 2022)),
    ("oh-2023", f"{GDRIVE}1S8MSe-Kz5AQ17wxjEPSfBqirREH7T8cq",
     "Denied special plates, Dec 2022 – Dec 2023", "FOX19", (2022, 2023)),
    ("oh-2024", "https://www.nbc4i.com/wp-content/uploads/sites/18/2025/01/Specialty-Plate-Denials-12.16.23-12.16.24.pdf",
     "Denied special plates, Dec 2023 – Dec 2024", "NBC4 Columbus", (2023, 2024)),
]:
    CATALOG[_slug] = Source(
        slug=_slug, state="OH", title=_title, urls=[_url], parse=_oh, format="pdf",
        provenance=f"Ohio BMV, published by {_by}", years=_years,
    )


@source(
    slug="il-2024",
    state="IL",
    title="Denied personalized plates, 2024",
    urls=["https://www.wcia.com/wp-content/uploads/sites/44/2025/01/Plate-Denial-List-2024.pdf"],
    format="pdf",
    provenance="Illinois Secretary of State via a WCIA FOIA request",
    years=(2024, 2024),
)
def il_2024(files):
    yield from pdf_regex(
        files, r"^(.+?) (20\d{6})$", lambda m: _dated(m.group(1), datetime.strptime(m.group(2), "%Y%m%d"))
    )


@source(
    slug="or-2025",
    state="OR",
    title="Denied custom plates, 2025",
    urls=["https://bloximages.chicago2.vip.townnews.com/centraloregondaily.com/content/tncms/assets/v3/editorial/7/3e/73ec735d-e152-4fde-9c41-d0f598431ed1/695465b984b37.pdf.pdf"],
    format="pdf",
    provenance="Oregon DMV, published by Central Oregon Daily",
    years=(2025, 2025),
)
def or_2025(files):
    def build(m):
        reason = m.group(2).removeprefix("Configuration ").rstrip(".")
        return _dated(m.group(1), m.group(3), reason=reason[:1].upper() + reason[1:])
    yield from pdf_regex(files, r"^(.+?) (Configuration .+?) (\d{1,2}/\d{1,2}/\d{4})$", build)


def _fl_review(files):
    def build(m):
        decision = m.group(2)
        status = {"R": "denied", "A": "approved"}.get(decision, "unknown")
        return _dated(m.group(1), m.group(5), status=status, reviewer_comments=m.group(4) or None)
    yield from pdf_regex(files, r"^(.+?)\s+(A/R|R|A)\s+([RUAO])\s*(.*?)\s*(\d{1,2}/\d{1,2}/\d{4})$", build)


@source(
    slug="fl-2022",
    state="FL",
    title="Personalized plate review, 2022",
    urls=["https://static.fox35orlando.com/www.fox35orlando.com/content/uploads/2023/01/Rejected-PLP-2022.pdf"],
    format="pdf",
    provenance="Florida HSMV, published by FOX 35 Orlando",
    years=(2022, 2022),
)
def fl_2022(files):
    yield from _fl_review(files)


@source(
    slug="fl-2018-2019",
    state="FL",
    title="Personalized plate review, Jan 2018 – Apr 2019",
    urls=["https://assets.documentcloud.org/documents/5796196/Jan2018-April2019.pdf"],
    format="pdf",
    provenance="Florida HSMV, published by the Tampa Bay Times",
    years=(2018, 2019),
)
def fl_2018(files):
    yield from _fl_review(files)


@source(
    slug="mo-2022",
    state="MO",
    title="Denied personalized plate applications, 2022",
    urls=["https://docs.google.com/spreadsheets/d/1XezAOmJgWrtKk5fVGvoxpYP9qXqajJVWxlL4OgxnzEs/export?format=csv"],
    format="csv",
    provenance="Missouri Department of Revenue via a Springfield News-Leader records request",
    years=(2022, 2022),
)
def mo_2022(files):
    for _, data in files:
        for row in read_csv(data)[1:]:
            if len(row) >= 2 and row[1].strip():
                yield _dated(row[1], row[0])


@source(
    slug="mo-2023",
    state="MO",
    title="Denied personalized plate applications, 2023",
    urls=["https://docs.google.com/spreadsheets/d/e/2PACX-1vS4qu7-Mq2-bkwuhc9BGVvZ8N5aFSafY7eKv1n5Cv0dWZjwsEBw8yI-eZKq6xTr95TLPR4rNAla3a3J/pub?output=csv"],
    format="csv",
    provenance="Missouri Department of Revenue via a Springfield News-Leader records request",
    years=(2023, 2023),
)
def mo_2023(files):
    for _, data in files:
        for row in read_csv(data)[1:]:
            if row and row[0].strip():
                yield {"text": row[0], "status": "denied", "year": 2023,
                       "extra": {"plate_type": row[1].strip().title()} if len(row) > 1 and row[1].strip() else {}}


@source(
    slug="nh-2024",
    state="NH",
    title="Denied vanity plates, 2024",
    urls=["https://docs.google.com/spreadsheets/d/1hiVZxIBVbCr3jmFJ8bSMoBCcic2aJEu6EErWTGpk__Y/export?format=csv"],
    format="csv",
    provenance="New Hampshire DMV via a Concord Monitor Sunshine Week request",
    page_url="https://www.concordmonitor.com/vanity-plates-license-sunshine-week-press-freedom-news-Concord-Monitor-59993257",
    years=(2024, 2024),
)
def _nh_reason(raw):
    """'a. Violence;, d. Gangs;' -> 'Violence; Gangs', and 'Other[difficult to distinguish]' -> 'Other: difficult to distinguish'."""
    parts = []
    for bit in re.split(r";\s*,?\s*(?=[a-z]\.\s|\(\d\)\s|$)", raw.strip()):
        bit = re.sub(r"^([a-z]\.|\(\d\))\s*", "", bit.strip()).strip(" ;,")
        bit = re.sub(r"^Other\s*\[\s*(.*?)\s*\.?\s*\]$", r"Other: \1", bit)
        if bit:
            parts.append(bit[0].upper() + bit[1:])
    return "; ".join(parts) or None


def nh_2024(files):
    for _, data in files:
        rows = read_csv(data)
        for row in rows[1:]:
            if len(row) >= 5 and row[2].strip():
                reason = _nh_reason(row[4])
                yield _dated(row[2], row[3], reason=reason or None,
                             extra={"town": row[1].strip().title()} if row[1].strip() else {})


# the remaining 2012 government attic scans that have actual lists in them

UT_REASONS = re.compile(
    r"^(.+?) (SEX REFERENCE|DRUG REFERENCE|RACE REFERENCE|GANG REFERENCE|ALCOHOL REFERENCE|\w+ REFERENCE|"
    r"PUBLIC WELFARE|DEROGATORY|ETHNIC|OBSCENE|SHOWS CONTEMPT|PROFANE|PUBLIC FORM)$"
)


@source(
    slug="ut-2012-ga",
    state="UT",
    title="Denied personalized plates, 2012",
    urls=[f"{GA_BASE}/ocr-pdf/UT-BannedPlates_2012.pdf"],
    format="pdf",
    provenance="FOIA requests collected by Government Attic, OCR'd by Dan Nguyen",
    page_url="https://www.governmentattic.org/docs/StateDMV-ForbidPlates.html",
    description="Scanned pages run through OCR, so a few plates may have a misread character.",
    years=(2012, 2012),
)
def ut_2012(files):
    for _, data in files:
        for page in read_pdf_text(data):
            for line in page.splitlines():
                m = UT_REASONS.match(line.strip())
                if m and len(m.group(1)) <= 8:
                    yield {"text": m.group(1), "status": "denied", "year": 2012,
                           "reason": m.group(2).capitalize(), "extra": {"ocr": True}}


@source(
    slug="co-2012-ga",
    state="CO",
    title="Offensive personalized plate list, November 2012",
    urls=[f"{GA_BASE}/ocr-pdf/CO-BannedPlates_2012.pdf"],
    format="pdf",
    provenance="FOIA requests collected by Government Attic, OCR'd by Dan Nguyen",
    page_url="https://www.governmentattic.org/docs/StateDMV-ForbidPlates.html",
    description="Scanned pages run through OCR, so a few plates may have a misread character.",
    years=(2012, 2012),
)
def co_2012(files):
    for _, data in files:
        for page in read_pdf_text(data):
            if "OFFENSIVE PERSONALIZED PLATE LIST" not in page:
                continue
            for line in page.splitlines():
                parts = line.split()
                if len(parts) == 2 and all(OCR_PLATE.fullmatch(p) for p in parts):
                    for p in parts:
                        if p not in OCR_NOISE and re.search(r"[A-Z]", p):
                            yield {"text": p, "status": "banned", "year": 2012, "extra": {"ocr": True}}


@source(
    slug="oh-2010-2012-ga",
    state="OH",
    title="Plates rejected as inappropriate, 2010–2011",
    urls=[f"{GA_BASE}/ocr-pdf/OH-BannedPlates_2012.pdf"],
    format="pdf",
    provenance="FOIA requests collected by Government Attic, OCR'd by Dan Nguyen",
    page_url="https://www.governmentattic.org/docs/StateDMV-ForbidPlates.html",
    years=(2010, 2012),
)
def oh_2012(files):
    yield from pdf_regex(
        files, r"^([A-Z0-9 ]{2,8}) (20[01]\d{5}) 1 \w+$",
        lambda m: _dated(m.group(1), datetime.strptime(m.group(2), "%Y%m%d"), extra={"ocr": True}),
    )


ND_SUBJECT = re.compile(
    r"^RE:\s*(?:Your License Plate|License Plate(?: Request)?|Personalized Plate)\s*-?\s*([A-Za-z0-9]{2,8})\s*$"
)
ND_DATE = re.compile(
    r"^(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),\s*(\d{4})"
)
# the scan mangled one letter of this plate; the letter itself is otherwise readable
ND_OCR_FIXES = {"DOOBARLI": "DOOBARU"}


@source(
    slug="nd-2010-2012-ga",
    state="ND",
    title="Recall and denial letters, 2010–2012",
    urls=[f"{GA_BASE}/ocr-pdf/ND-BannedPlates_2010-2012.pdf"],
    format="pdf",
    provenance="FOIA requests collected by Government Attic, OCR'd by Dan Nguyen",
    page_url="https://www.governmentattic.org/docs/StateDMV-ForbidPlates.html",
    description="North Dakota keeps no list, but released the letters it sent when recalling or refusing plates.",
    years=(2010, 2012),
)
def nd_letters(files):
    for _, data in files:
        when = None
        for page in read_pdf_text(data):
            for line in page.splitlines():
                line = line.strip()
                d = ND_DATE.match(line)
                if d:
                    when = datetime.strptime(" ".join(d.groups()), "%B %d %Y")
                    continue
                m = ND_SUBJECT.match(line)
                if not m or m.group(1).isdigit():
                    continue
                plate = ND_OCR_FIXES.get(m.group(1).upper(), m.group(1).upper())
                # PLAYBOY is the applicant's appeal of a refusal, the rest are recall notices
                status = "denied" if line.startswith("RE: Personalized Plate") else "recalled"
                yield _dated(plate, when, status=status, extra={"ocr": True})


# the hold-outs: states that only ever released lists to reporters or in court

PLATE_LINE = re.compile(r"[A-Z0-9][A-Z0-9 .\-*&@!]{0,7}")


def longest_plate_run(lines, min_run=8):
    """Articles that reproduce a list put it in one solid block of plate-shaped lines."""
    best, run = [], []
    for line in lines + [""]:
        if PLATE_LINE.fullmatch(line) and re.search(r"[A-Z]", line):
            run.append(line)
        else:
            if len(run) > len(best):
                best = run
            run = []
    return best if len(best) >= min_run else []


def _article(url, slug, state, title, provenance, years, status="denied"):
    def parse(files):
        for _, data in files:
            for plate in longest_plate_run(html_text(data)):
                yield {"text": plate, "status": status, "year": years[1]}

    CATALOG[slug] = Source(
        slug=slug, state=state, title=title, urls=[url], parse=parse, format="html",
        provenance=provenance, page_url=url, years=years,
    )


_article(
    "https://www.cbsnews.com/minnesota/news/license-plates-revoked/", "mn-2016-revoked", "MN",
    "Plates revoked after a review of every personalized plate, 2016",
    "Minnesota Department of Public Safety list obtained by WCCO", (2016, 2016), status="recalled",
)
_article(
    "https://www.yahoo.com/news/articles/no-butts-no-6-7-110243619.html", "tn-2025-sample", "TN",
    "Some of the 871 plates rejected in 2025",
    "Tennessee Department of Revenue records via The Tennessean (a sample; the full list wasn't published openly)",
    (2025, 2025),
)


NV_STATUS = (("DENI", "denied"), ("RECALL", "recalled"), ("APPROV", "approved"))


@source(
    slug="nv-2024-2025",
    state="NV",
    title="Review committee decisions, April 2024 – March 2025",
    urls=[f"https://datawrapper.dwcdn.net/{k}/dataset.csv" for k in
          ("NpWGx/1", "F6Ih1/1", "JNn2s/1", "nrO8b/1", "UZG4f/1", "1zHkB/3")],
    format="csv",
    provenance="Nevada DMV committee log obtained by KLAS 8 News Now",
    page_url="https://www.yahoo.com/news/not-personal-dmv-h8s-latest-000943696.html",
    description="Every plate the committee looked at, with the DMV's note on why it was flagged.",
    years=(2024, 2025),
)
def nv_2024(files):
    for _, data in files:
        for line in decode(data).splitlines():
            cells = [c.strip() for c in line.split("\t")]
            if len(cells) < 4 or not cells[0]:
                continue
            decision = cells[3].upper()
            # "Approve w/ restriction" still means the plate was issued; tiebreakers stay unknown
            status = next((st for prefix, st in NV_STATUS if decision.startswith(prefix)), "unknown")
            yield {
                "text": cells[0], "status": status, "year": 2025,
                "reviewer_comments": cells[2] or None,
                "extra": {"plate_type": cells[1], "decision": cells[3]} if cells[1] else {"decision": cells[3]},
            }


@source(
    slug="ne-2002-2019",
    state="NE",
    title="Denied plate messages, 2002–2019",
    urls=["https://gray-arc-content.s3.amazonaws.com/KOLNKGIN/Denied%20Nebraska%20License%20Plates.pdf"],
    format="pdf",
    provenance="Nebraska DMV, published by KOLN/KGIN and WOWT",
    page_url="https://www.wowt.com/content/news/DMV-rejects-thousands-of-vanity-license-plate-messages-from-IHATEIA-to-YASSS-564813302.html",
    years=(2002, 2019),
)
def ne_2019(files):
    for row in pdf_lines(files, headers=("MESSAGE",), status="denied"):
        yield row


@source(
    slug="ne-2023",
    state="NE",
    title="Rejected plate list, 2023",
    urls=["https://e.infogram.com/dbf1580f-a345-4892-bc0a-ae190971db23?src=embed"],
    format="html",
    provenance="Nebraska DMV, published by WOWT",
    page_url="https://www.wowt.com/2023/02/23/rejected-by-nebraska-dmv-how-specialized-license-plates-are-processed/",
    years=(2023, 2023),
)
def ne_2023(files):
    for _, data in files:
        m = re.search(r"window\.infographicData\s*=\s*(\{.*?\});\s*</script>", decode(data), re.S)
        if not m:
            continue

        def sheets(o):
            if isinstance(o, dict):
                if "chartData" in o and isinstance(o["chartData"], dict):
                    yield from o["chartData"].get("data", [])
                for v in o.values():
                    yield from sheets(v)
            elif isinstance(o, list):
                for v in o:
                    yield from sheets(v)

        for sheet in sheets(json.loads(m.group(1))):
            for row in sheet:
                for cell in row:
                    if isinstance(cell, str) and cell.strip():
                        yield {"text": cell, "status": "banned", "year": 2023}


@source(
    slug="ky-2024",
    state="KY",
    title="Denied personalized plates, 2024",
    urls=["https://docs.google.com/spreadsheets/d/17BKNufdKjBLedPeltFZmWZlLXRuG-NC2/export?format=csv"],
    format="csv",
    provenance="Kentucky Transportation Cabinet records released to the Lexington Herald-Leader",
    page_url="https://www.yahoo.com/news/articles/fafo-ky-license-plate-requests-100000895.html",
    years=(2024, 2024),
)
def ky_2024(files):
    for _, data in files:
        for row in read_csv(data)[1:]:
            # "Plate Mask" denials are format/availability conflicts, not content
            if len(row) >= 2 and row[0].strip() and "186.174" in row[1]:
                yield {"text": row[0], "status": "denied", "year": 2024, "reason": "Obscene or discriminatory (KRS 186.174)"}


def _ak_table(files, year):
    for _, data in files:
        for page in read_pdf_text(data):
            for line in page.splitlines():
                if "AAC" in line:
                    yield {"text": line.split()[0], "status": "denied", "year": year}


@source(
    slug="ak-2016",
    state="AK",
    title="Rejected personalized plates, 2016",
    urls=["https://s3.amazonaws.com/arc-wordpress-client-uploads/adn/wp-content/uploads/2017/08/09090335/2016-Rejected-Alaska-Personalized-License-Plates.pdf"],
    format="pdf",
    provenance="Alaska DMV, published by the Anchorage Daily News",
    page_url="https://adn.com/alaska-life/2017/08/09/here-are-all-the-personalized-license-plates-the-alaska-dmv-rejected-for-being-offensive",
    years=(2016, 2016),
)
def ak_2016(files):
    yield from _ak_table(files, 2016)


@source(
    slug="ak-2017",
    state="AK",
    title="Rejected personalized plates, Jan–Aug 2017",
    urls=["https://s3.amazonaws.com/arc-wordpress-client-uploads/adn/wp-content/uploads/2017/08/09090351/2017-Rejected-Alaska-Personalized-License-Plates.pdf"],
    format="pdf",
    provenance="Alaska DMV, published by the Anchorage Daily News",
    page_url="https://adn.com/alaska-life/2017/08/09/here-are-all-the-personalized-license-plates-the-alaska-dmv-rejected-for-being-offensive",
    years=(2017, 2017),
)
def ak_2017(files):
    yield from _ak_table(files, 2017)


@source(
    slug="ak-2018-2021",
    state="AK",
    title="Personalized plate denials, Oct 2018 – Jan 2021",
    urls=["https://mustreadalaska.com/wp-content/uploads/2021/01/Personalized-Plate-Denials-Oct-2018-Jan-2021.pdf"],
    format="pdf",
    provenance="Alaska Department of Administration, published by Must Read Alaska",
    years=(2018, 2021),
)
def ak_2021(files):
    yield from pdf_lines(files, status="denied")


SPOKESMAN = "https://www.spokesman.com/stories/2026/mar/08/inappropriate-obscene-and-vulgar-these-are-some-of/"


def _spokesman(state):
    def parse(files):
        for _, data in files:
            lines = html_text(data)
            try:
                split = next(i for i, l in enumerate(lines) if l.startswith("Partial list of those rejected in Spokane"))
            except StopIteration:
                return
            if state == "ID":
                # kootenai county, each with the applicant's explanation
                for line in lines[:split]:
                    m = re.match(r"^([A-Z0-9][A-Z0-9 ]{0,7}) [–-] (.+)$", line)
                    if m:
                        meaning = m.group(2).strip().strip("“”\"").strip()
                        yield {"text": m.group(1), "status": "denied", "year": 2025, "customer_meaning": meaning}
            else:
                for plate in longest_plate_run(lines[split + 1:]):
                    yield {"text": plate, "status": "denied", "year": 2025}
    return parse


for _state, _slug, _title in [
    ("ID", "id-2025-kootenai", "Some of Kootenai County's rejected plates, 2025"),
    ("WA", "wa-2025-spokane", "Some of Spokane County's rejected plates, 2025"),
]:
    CATALOG[_slug] = Source(
        slug=_slug, state=_state, title=_title, urls=[SPOKESMAN], parse=_spokesman(_state), format="html",
        provenance="Public records request by The Spokesman-Review (a partial list)", page_url=SPOKESMAN,
        years=(2025, 2025),
    )


ITD = "https://itd.idaho.gov/wp-content/uploads"
# each order is about one plate (Kooch covers two); the plate is pulled from the order's own text
ID_ORDERS = {
    f"{ITD}/2025/08/FOF-COL-Final_Order_License_Plate_Recall_Bochu_05-14-2025.pdf": (["LESBARU"], "recalled"),
    f"{ITD}/2025/08/FOF-COL-Final_Order-License_Plate_Recall_Hawley_05-16-2025.pdf": (["MAGA AF"], "recalled"),
    f"{ITD}/2025/08/FOF-COL-Final_Order_License-Plate_Recall_Veenstra_07-01-2025.pdf": (["MUFFLVR"], "denied"),
    f"{ITD}/2026/04/DMV_License_Plate_Recall_Kooch_11-4-2025.pdf": (["H00CHI", "K00CHI"], "recalled"),
    f"{ITD}/2026/06/DMV_License-Plate_Recall_Blough_05-06-2026.pdf": (["BUTSTFF"], "recalled"),
    f"{ITD}/2026/06/DMV_License-Plate_Recall_Gballs_05-18-2026.pdf": (["B4LLS"], "recalled"),
    f"{ITD}/2026/08/DMV_License-Plate_Recall_Cox_10-6-2025.pdf": (["7AZFK"], "recalled"),
}


@source(
    slug="id-recall-orders",
    state="ID",
    title="Plate recall hearing orders, 2025–2026",
    urls=list(ID_ORDERS),
    format="pdf",
    provenance="Idaho Transportation Department / Office of Administrative Hearings final orders",
    page_url="https://itd.idaho.gov/guide/rules-policy/",
    description="Owners who fought a recall in front of a hearing officer, and lost.",
    years=(2025, 2026),
)
def id_orders(files):
    for url, data in files:
        plates, status = ID_ORDERS.get(url, ([], "recalled"))
        body = " ".join(read_pdf_text(data))
        for plate in plates:
            if plate in body:
                yield {"text": plate, "status": status, "year": 2025}


SD_COMPLAINT = "https://news.justia.com/wp-content/uploads/2023/11/Hart-v.-Houdyshell-et-al-Complaint.pdf"
# plates the complaint names as denied by the department of revenue; each is checked against the filing
SD_PLATES = (
    "REZWEED REZNDN REZMADE REZZED RAM1REZ HELLBOY HELBOY RZNHELL RAZNHEL HELLHRS BEERUS HLDMYBR BYOB BEER4ME "
    "BEERMOM VETTKLR HIPIKLR OVERKIL URKLNME MAFIA 6IX9INE 698 69BUICK 69CADY HLZ WHTWDOW JRKFACE WINE CBDGRL "
    "PBS FRITOS MIMSI SIXFIVE SFX DRACO WURST HELMET BELUSHI MIYAGI1 CAUSTIC IH8UALL IH8U SATAN S8N SIX66 DEV1L"
).split()


@source(
    slug="sd-2018-2023",
    state="SD",
    title="Denials named in Hart v. Houdyshell, 2018–2023",
    urls=[SD_COMPLAINT],
    format="pdf",
    provenance="Complaint filed by the ACLU of South Dakota, citing 2,135 denials the department released",
    page_url=SD_COMPLAINT,
    years=(2018, 2023),
)
def sd_complaint(files):
    for _, data in files:
        body = " ".join(read_pdf_text(data))
        for plate in SD_PLATES:
            if re.search(rf"\b{re.escape(plate)}\b", body):
                yield {"text": plate, "status": "denied", "year": 2023}


RI_COMPLAINT = "https://www.riaclu.org/app/uploads/2020/07/200312_CarrollvCraddockComplaint.pdf"


@source(
    slug="ri-2020",
    state="RI",
    title="Prohibited and denied plates named in Carroll v. Craddock, 2020",
    urls=[RI_COMPLAINT],
    format="pdf",
    provenance="Complaint filed by the ACLU of Rhode Island, quoting the DMV's prohibited list",
    page_url=RI_COMPLAINT,
    years=(2020, 2020),
)
def ri_complaint(files):
    for _, data in files:
        body = re.sub(r"\s+", " ", " ".join(read_pdf_text(data)))
        lists = [
            (r"list of prohibited vanity plates.*?including: (.+?), among others", "banned"),
            (r"same list also purports to ban various common words such as (.+?), among others", "banned"),
            (r"specifically denied requests for other special courtesy plates.*?including: (.+?), among others", "denied"),
        ]
        for pattern, status in lists:
            m = re.search(pattern, body)
            if not m:
                continue
            for word in re.split(r",\s*|\s+and\s+", m.group(1)):
                word = re.sub(r"^and\s+", "", word.strip(" ."))
                if re.fullmatch(r"[A-Z0-9]{2,8}", word):
                    yield {"text": word, "status": status, "year": 2020}
        if "FKGAS" in body:
            yield {"text": "FKGAS", "status": "recalled", "year": 2020}


# states that keep no list (or won't release one) still turn up in the news and
# in court one plate at a time. Each case below is checked against its source
# document on every run, and dropped if the document no longer names it.
CASES = {
    "AL": [
        ("S8TAN", "denied", 2020, "https://ffrf.org/uploads/legal/AlabamaDepartmentofRevenueMotorVehicleDivisionAL.pdf"),
        ("LGBF JB", "recalled", 2022,
         "https://kutv.com/news/nation-world/alabama-mans-lets-go-brandon-license-plate-recalled-by-state-for-being-objectionable"),
    ],
    "DE": [
        ("FCANCER", "recalled", 2021, "https://www.ded.uscourts.gov/sites/ded/files/opinions/21-1133_0.pdf"),
    ],
    "HI": [
        ("FCKBLM", "recalled", 2021, "https://ag.hawaii.gov/wp-content/uploads/2023/06/Odquina-11-4-22-Order-Denying-MPI-TRO.pdf"),
        ("FAWKAH", "recalled", 2006, "https://archives.starbulletin.com/2006/08/06/news/kokualine.html"),
    ],
    "NM": [
        ("IB6UB9", "recalled", 2012, "https://www.governmentattic.org/7docs/NM-BannedPlates_2012.pdf"),
        ("1B6UB9", "recalled", 2012, "https://www.governmentattic.org/7docs/NM-BannedPlates_2012.pdf"),
        ("WETBACK", "recalled", 2016, "https://kvia.com/?p=166628"),
    ],
    "SC": [
        ("CATKLLR", "denied", 2018, "https://www.live5news.com/story/38074521/live-5-investigates-the-separation-of-church-and-plate/"),
        ("SYKOMOM", "denied", 2018, "https://www.live5news.com/story/38074521/live-5-investigates-the-separation-of-church-and-plate/"),
        ("PILLPWR", "denied", 2018, "https://www.live5news.com/story/38074521/live-5-investigates-the-separation-of-church-and-plate/"),
        ("CHRIST", "banned", 2018, "https://www.live5news.com/story/38074521/live-5-investigates-the-separation-of-church-and-plate/"),
        ("CHURCH", "banned", 2018, "https://www.live5news.com/story/38074521/live-5-investigates-the-separation-of-church-and-plate/"),
        ("JESUS", "banned", 2018, "https://www.live5news.com/story/38074521/live-5-investigates-the-separation-of-church-and-plate/"),
        ("JUDAH", "banned", 2018, "https://www.live5news.com/story/38074521/live-5-investigates-the-separation-of-church-and-plate/"),
        ("JEHOVAH", "banned", 2018, "https://www.live5news.com/story/38074521/live-5-investigates-the-separation-of-church-and-plate/"),
    ],
    "WY": [
        (word, "banned", 2019, "https://cowboystatedaily.com/2019/06/26/to-vet-wyoming-vanity-plates-wydot-consults-urban-dictionary/")
        for word in ("LAAME", "RCST", "PERV", "DRUGS", "FDUP", "UPUKE", "0HEL", "5H1T", "BUTTS", "CRAP", "DAMN")
    ] + [
        ("GTFO", "denied", 2019, "https://kowb1290.com/urban-dictionary-helps-wydot-filter-out-vanity-plates/"),
    ],
}

CASE_TITLES = {
    "AL": ("Plates the state refused or recalled, 2020–2022", "FFRF legal letter and news coverage"),
    "DE": ("FCANCER, recalled 2021", "U.S. District Court for the District of Delaware, Overington v. Fisher"),
    "HI": ("Recalled plates, 2006 & 2021", "Honolulu court order in Odquina v. City & County of Honolulu; Honolulu Star-Bulletin"),
    "NM": ("Plates revoked as obscene or derogatory, 2012 & 2016",
           "Appeal letter in MVD's 2012 records release (Government Attic); KVIA"),
    "SC": ("Denied plates and banned words named by SCDMV, 2018", "Live 5 News (WCSC) investigation"),
    "WY": ("Words on WYDOT's prohibited list, 2019", "Cowboy State Daily and KOWB, quoting WYDOT's list"),
}


def _source_text(url, data):
    if data[:5] == b"%PDF-":
        return " ".join(read_pdf_text(data))
    return " ".join(html_text(data))


def _cases(state):
    def parse(files):
        texts = {url: re.sub(r"\s+", " ", _source_text(url, data)).upper() for url, data in files}
        for plate, status, year, url in CASES[state]:
            if plate in texts.get(url, ""):
                yield {"text": plate, "status": status, "year": year, "extra": {"source_url": url}}
    return parse


for _state, _cases_list in CASES.items():
    _title, _prov = CASE_TITLES[_state]
    _urls = list(dict.fromkeys(c[3] for c in _cases_list))
    CATALOG[f"{_state.lower()}-cases"] = Source(
        slug=f"{_state.lower()}-cases", state=_state, title=_title, urls=_urls, parse=_cases(_state),
        format="pdf" if all(u.endswith(".pdf") for u in _urls) else "html",
        provenance=_prov, page_url=_urls[0],
        description="Individual cases on the record. The state hasn't released a full list.",
        years=(min(c[2] for c in _cases_list), max(c[2] for c in _cases_list)),
    )
