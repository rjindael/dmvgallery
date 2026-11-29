from datetime import date

import pytest

from app.models.plate import Plate, deleet, normalize
from app.scrapers.catalog import CATALOG, _ca_rows, _tx_pdf, one_column
from app.scrapers.ingest import clean, seed_states, sync
from app.scrapers.readers import as_date, read_csv
from srv.db import scalar, table
from app.controllers import game


@pytest.fixture(autouse=True)
def states(app):
    seed_states()


def add(source="ca-2015-2016", **plates):
    src = CATALOG[source]
    sid = table("sources").upsert(
        {"slug": src.slug, "state_code": src.state, "title": src.title, "url": "x", "format": src.format},
        conflict="slug", returning=["id"],
    )[0]["id"]
    rows = [clean(p, src) for p in plates.get("rows", [])]
    sync(src, sid, [r for r in rows if r])
    return sid


CA_CSV = (
    "﻿plate,review_reason_code,customer_meaning,reviewer_comments,status\n"
    "BATBOX1,1,BATMOBILE PLUS SHAPE OF VEHICLE,BOX,N\n"
    "GOT MUUD,7,MY SON IS A CEMENT MASON,MUD CAN HAVE DRUG CONNOTATIONS,Y\n"
    "NOPE,2 OR 3,,NO MICRO,Q\n"
).encode()


def test_ca_parser():
    rows = list(_ca_rows(read_csv(CA_CSV)))
    assert rows[0]["text"] == "BATBOX1" and rows[0]["status"] == "denied"
    assert rows[0]["reason"].startswith("Sexual")
    assert rows[1]["status"] == "approved"
    assert rows[2]["reviewer_comments"] is None  # "no micro" means not on record
    assert rows[2]["reason_code"] == "2"
    assert rows[2]["status"] == "unknown"


def test_tx_lines():
    pages = ["Declined Plates - Alpha\nPlate Selection Request Date\n%DVH0 3/7/2025\n&FKICE 10/13/2025\n"]
    from app.scrapers import catalog
    orig = catalog.read_pdf_text
    catalog.read_pdf_text = lambda data: pages
    try:
        rows = list(_tx_pdf(b"", date_first=False))
    finally:
        catalog.read_pdf_text = orig
    assert [r["text"] for r in rows] == ["%DVH0", "&FKICE"]
    assert rows[0]["requested_on"] == date(2025, 3, 7)


def test_one_column_and_dates():
    rows = list(one_column([["Header"], ["ABC"], [""], [None], ["XYZ"]], skip=1))
    assert [r["text"] for r in rows] == ["ABC", "XYZ"]
    assert as_date(41353.0) == date(2013, 3, 20)
    assert as_date("2013-08-29-12.23.24.043186") == date(2013, 8, 29)


def test_clean():
    src = CATALOG["ca-2017"]
    row = clean({"text": "  l8r  g8r ", "customer_meaning": '""LATER GATOR""', "status": "bogus"}, src)
    assert row["text"] == "L8R G8R" and row["normalized"] == "L8RG8R"
    assert row["customer_meaning"] == "LATER GATOR"
    assert row["status"] == "unknown"
    assert row["year"] == 2017
    assert clean({"text": "....."}, src) is None
    assert clean({"text": "WAYTOOLONGPLATE"}, src) is None


def test_normalize():
    assert normalize("b00-bs!") == "B00BS"
    assert deleet("B00BS") == "BOOBS"


def test_sync_is_idempotent():
    rows = [{"text": "ABC123", "status": "denied"}, {"text": "XYZ", "status": "approved", "customer_meaning": "hi"}]
    sid = add(rows=rows)
    first = Plate.where("source_id", sid).order_by("id").pluck("id")
    add(rows=rows)
    assert Plate.where("source_id", sid).order_by("id").pluck("id") == first
    add(rows=rows[:1])
    assert Plate.where("source_id", sid).count() == 1


def test_pages(client):
    add(rows=[
        {"text": "BATBOX1", "status": "denied", "customer_meaning": "BATMOBILE", "reviewer_comments": "BOX"},
        {"text": "GOTMUUD", "status": "approved", "customer_meaning": "CEMENT MASON"},
    ])
    plate = Plate.where("text", "BATBOX1").first()
    for url in ["/", "/plates", "/plates?q=bat", "/states", "/states/california", "/stats", "/sources", "/about", "/wall"]:
        r = client.get(url, circus=True)
        assert r.status == 200, url
        # pages must not shadow the shared style map (home/stats/states send their own `states`)
        assert isinstance(r.json()["props"]["stateMap"], dict), url
    r = client.get(f"/plates/{plate.id}", circus=True)
    assert r.json()["props"]["plate"]["text"] == "BATBOX1"
    assert "fingerprint" not in r.json()["props"]["plate"]
    assert client.get("/plates/999999").status == 404
    assert client.get("/states/narnia").status == 404


def test_search():
    add(rows=[{"text": "BATBOX1", "status": "denied", "customer_meaning": "BATMOBILE SHAPED CAR"}])
    assert Plate.query().search("batbox1").count() == 1
    assert Plate.query().search("batmobile").count() == 1
    assert Plate.query().search("bat").count() == 1


def test_check(client):
    add(rows=[{"text": "B00BS", "status": "denied"}, {"text": "FARTS", "status": "denied"}])
    r = client.get("/api/check?q=BOOBS").json()
    assert r["verdict"] == "risky" and r["lookalike"][0]["text"] == "B00BS"
    r = client.get("/api/check?q=B00BS").json()
    assert r["verdict"] == "denied" and r["rejected_in"] == ["CA"]
    r = client.get("/api/check?q=IFARTSZ").json()
    assert any(c["text"] == "FARTS" for c in r["contains"])
    assert client.get("/api/check?q=ZQXJV").json()["verdict"] == "clear"
    assert client.get("/api/check").status == 422


def test_game(client, monkeypatch):
    monkeypatch.setattr(game, "MIN_THINK", 0)
    add(rows=[{"text": "GOTMUUD", "status": "approved", "customer_meaning": "CEMENT MASON", "reviewer_comments": "DRUGS?"}])
    r = client.get("/play", circus=True).json()
    assert r["props"]["mode"] == "guess"
    shown = r["props"]["plate"]
    assert "status" not in shown and "reviewer_comments" not in shown
    pid = shown["id"]

    r = client.post(f"/play/{pid}", {"denied": "true"})
    assert r.status == 303 and r.location == f"/play?reveal={pid}"
    reveal = client.get(r.location, circus=True).json()["props"]
    assert reveal["mode"] == "reveal" and reveal["guess"]["correct"] is False
    assert reveal["plate"]["reviewer_comments"] == "DRUGS?"
    assert reveal["score"] == {"played": 1, "correct": 0, "streak": 0, "best": 0}

    # a second vote on the same plate doesn't count twice
    client.get("/play")
    client.post(f"/play/{pid}", {"denied": "false"})
    assert scalar("SELECT guesses_count FROM plates WHERE id = %s", [pid]) == 1
    assert client.get("/play", circus=True).json()["props"]["mode"] == "done"


def test_api(client):
    add(rows=[{"text": "ABC", "status": "denied"}, {"text": "DEF", "status": "banned"}])
    body = client.get("/api/plates?status=banned").json()
    assert body["total"] == 1 and body["data"][0]["text"] == "DEF"
    assert len(client.get("/api/plates/random?n=5").json()["data"]) >= 1
    assert "circus_session" not in client.cookies


def test_favorites(client):
    add(rows=[{"text": "ABC", "status": "denied"}])
    pid = Plate.first().id
    assert client.post(f"/plates/{pid}/favorite").status in (302, 419)
    client.get("/register")
    client.post("/register", {"name": "rj", "email": "a@b.co", "password": "longenough1", "password_confirmation": "longenough1"})
    client.get(f"/plates/{pid}")  # signing in hands out a fresh csrf token; pick it up like a browser would
    client.post(f"/plates/{pid}/favorite", headers={"Referer": f"/plates/{pid}"})
    assert Plate.find(pid).favorites_count == 1
    saved = client.get("/favorites", circus=True).json()["props"]["plates"]
    assert saved["total"] == 1 and len(saved["data"]) == 1
    client.post(f"/plates/{pid}/favorite")
    assert Plate.find(pid).favorites_count == 0


def test_seo(client):
    add(rows=[{"text": "ABC", "status": "denied", "customer_meaning": "hi"}])
    assert "Sitemap:" in client.get("/robots.txt").text
    xml = client.get("/sitemap.xml").text
    assert "/plates/" in xml and "/states/california" in xml


def test_ca_order_sheet_without_plate_header():
    rows = [
        ["", "", "", "ORDER #:", "031"],
        ["", "", "", "INTERNET ORDER DATE:", "2/5/2013"],
        ["RAMONA"],
        ["", "", "STATUS", "", ""],
        ["BLK GSUS", "UNSURE OF BLACK JESUS", "y", "NAME OF THE TRUCK", ""],
        ["CDC INM8", "CALIFORNIA DEPT OF CORRECTIONS INMATE", "n", "COMPACT DISC CREATOR", "QUICK WEB"],
    ]
    out = list(_ca_rows(rows, year=2013))
    assert [p["text"] for p in out] == ["BLK GSUS", "CDC INM8"]
    assert out[0]["status"] == "approved" and out[1]["status"] == "denied"
    assert out[0]["customer_meaning"] == "NAME OF THE TRUCK"
    assert out[0]["requested_on"] == date(2013, 2, 5)


def test_comment_header_in_data_is_not_a_header():
    rows = [
        ["PLATE", "REVIEW REASON CODE", "COMMENTS", "STATUS", "CUSTOMER'S MEANING"],
        ["VETPL8", "2", "VET PLATE", "Y", "VETERAN"],
        ["NOPE1", "1", "ODD", "N", "NO"],
    ]
    assert [p["text"] for p in _ca_rows(rows)] == ["VETPL8", "NOPE1"]


def test_not_on_record_only_when_alone():
    from app.scrapers.catalog import _ca_comment
    assert _ca_comment("NO MICRO") is None
    assert _ca_comment("WOODY IS SLANG FOR AN ERECTION. NO MICRO ON MEANING BUT STILL").startswith("WOODY")


def test_ny_pulled_suffix():
    from app.scrapers import catalog
    pages = ["Pulled Plate (Jan 2018-Dec 2018)\nVAGMAG~ORG\nFRIG-mot\nPLAIN\n"]
    orig_zip, orig_pdf = catalog.zip_member, catalog.read_pdf_text
    catalog.zip_member = lambda data, pattern: [("Binder1.pdf", b"")]
    catalog.read_pdf_text = lambda data: pages
    try:
        out = list(catalog.ny_pulled([("x.zip", b"")]))
    finally:
        catalog.zip_member, catalog.read_pdf_text = orig_zip, orig_pdf
    assert [(p["text"], p["year"]) for p in out] == [("VAGMAG", 2018), ("FRIG", 2018), ("PLAIN", 2018)]
    assert out[0]["extra"] == {"plate_type": "ORG"}


def test_status_change_updates_in_place():
    sid = add(rows=[{"text": "ABC", "status": "unknown", "customer_meaning": "hi"}])
    pid = Plate.where("source_id", sid).first().id
    add(rows=[{"text": "ABC", "status": "denied", "customer_meaning": "hi", "reviewer_comments": "no"}])
    p = Plate.find(pid)
    assert p.status == "denied" and p.reviewer_comments == "no"


def test_checker_ignores_unknown_status(client):
    add(rows=[{"text": "SEEABOVE", "status": "unknown"}])
    assert client.get("/api/check?q=SEEABOVE").json()["rejected_in"] == []


def test_game_only_takes_the_dealt_plate(client, monkeypatch):
    monkeypatch.setattr(game, "MIN_THINK", 0)
    add(rows=[{"text": f"P{i}", "status": "denied", "customer_meaning": "X"} for i in range(3)])
    dealt = client.get("/play", circus=True).json()["props"]["plate"]["id"]
    other = scalar("SELECT id FROM plates WHERE id <> %s LIMIT 1", [dealt])
    r = client.post(f"/play/{other}", {"denied": "true"})
    assert r.location == "/play" and scalar("SELECT count(*) FROM guesses") == 0
    # replaying the same post without being dealt again doesn't vote twice from a new session either
    client.post(f"/play/{dealt}", {"denied": "true"})
    assert scalar("SELECT count(*) FROM guesses") == 1
    client.cookies.clear()
    client.get("/play")
    client.post(f"/play/{dealt}", {"denied": "true"})
    assert scalar("SELECT guesses_count FROM plates WHERE id = %s", [dealt]) <= 1


def test_game_too_fast_isnt_counted(client, monkeypatch):
    monkeypatch.setattr(game, "MIN_THINK", 60)
    add(rows=[{"text": "GOTMUUD", "status": "approved", "customer_meaning": "MASON"}])
    pid = client.get("/play", circus=True).json()["props"]["plate"]["id"]
    client.post(f"/play/{pid}", {"denied": "true"})
    assert scalar("SELECT counted FROM guesses") is False
    assert scalar("SELECT guesses_count FROM plates WHERE id = %s", [pid]) == 0


def test_game_hides_crowd_before_guessing(client):
    add(rows=[{"text": "GOTMUUD", "status": "approved", "customer_meaning": "MASON"}])
    shown = client.get("/play", circus=True).json()["props"]["plate"]
    assert "guesses_count" not in shown and "guesses_denied" not in shown


def test_state_page_fills_up_for_small_states(client):
    add(rows=[{"text": f"P{i}", "status": "denied"} for i in range(30)])
    props = client.get("/states/california", circus=True).json()["props"]
    assert len(props["plates"]["data"]) == 24 and props["plates"]["total"] == 30
    second = client.get("/states/california?page=2", circus=True).json()["props"]["plates"]
    assert len(second["data"]) == 6 and second["page"] == 2


def _with_pages(pages, fn, files=(("x.pdf", b""),)):
    from app.scrapers import catalog
    orig = catalog.read_pdf_text
    catalog.read_pdf_text = lambda data: pages
    try:
        return list(fn(list(files)))
    finally:
        catalog.read_pdf_text = orig


def test_newer_pdf_layouts():
    from app.scrapers import catalog
    out = _with_pages(["Configuration Formatted Denial Reason Added Date\n"
                       "FU TINA Configuration is alarming, threatening, offending, or misleading. 12/23/2025\n"], catalog.or_2025)
    assert out[0]["text"] == "FU TINA" and out[0]["reason"].startswith("Is alarming")
    assert out[0]["requested_on"] == date(2025, 12, 23)

    out = _with_pages(["PLATE CONFIGURATION FINAL REVIEW\n0R3  GUN R R 7/14/2022\nW-KNIGHT A O Ok by us 1/12/2018\n"],
                      catalog.fl_2022)
    assert [(p["text"], p["status"]) for p in out] == [("0R3  GUN", "denied"), ("W-KNIGHT", "approved")]
    assert out[1]["reviewer_comments"] == "Ok by us"

    out = _with_pages(["Plate Denial Date\nKLLER 20241220\n"], catalog.il_2024)
    assert out[0]["requested_on"] == date(2024, 12, 20)

    out = _with_pages(["BIGBUD DRUG REFERENCE\nMEOW ALREADY ISSUED\nTWO WD SEX REFERENCE\n"], catalog.ut_2012)
    assert [p["text"] for p in out] == ["BIGBUD", "TWO WD"]


def test_longest_plate_run():
    from app.scrapers.catalog import longest_plate_run
    lines = ["Some Headline", "BDSM", "BEANER", "STFU", "TARBABY", "WYTRSH", "FNA", "DZNUTS", "OHSHEET", "More from CBS"]
    assert longest_plate_run(lines) == lines[1:9]
    assert longest_plate_run(["Intro", "ABC", "Outro"]) == []


def test_nevada_decisions():
    from app.scrapers.catalog import nv_2024
    tsv = "88CN888\tHome Means Nevada\tgang - neo nazi\tDENIED\nSS 85\tClassic\tgang\tApprove w/ restriction\nX\tY\tZ\tTIEBREAKER\n"
    out = list(nv_2024([("x", tsv.encode())]))
    assert [p["status"] for p in out] == ["denied", "approved", "unknown"]
    assert out[0]["reviewer_comments"] == "gang - neo nazi"


def test_missing_state_explains_why(client):
    props = client.get("/states/west-virginia", circus=True).json()["props"]
    assert "does not maintain a list" in props["missing"]


def test_cases_only_kept_when_the_source_names_them():
    from app.scrapers.catalog import CASES, _cases
    url = CASES["DE"][0][3]
    assert [p["text"] for p in _cases("DE")([(url, b"<p>the vanity plate 'FCANCER' was recalled</p>")])] == ["FCANCER"]
    assert list(_cases("DE")([(url, b"<p>nothing here</p>")])) == []


def test_tile_grid_has_every_state_once():
    from app.data.states import STATES
    from app.data.tiles import positions
    p = positions()
    assert set(p) == {s[0] for s in STATES}
    # a code nudged a space or two still lands in its cell
    assert positions("AK  ME\nHI")["ME"] == (1, 0)


def test_stats_approval_rate_switches_state(client):
    from srv import cache
    cache.forget_prefix("stats:")
    add(rows=[{"text": f"A{i}", "status": "approved" if i % 3 else "denied", "reason": "Sexual"} for i in range(12)])
    props = client.get("/stats", circus=True).json()["props"]
    assert props["approval_states"] == ["CA"]
    assert props["approval"]["state"] == "CA" and props["approval"]["rows"][0]["plates"] == 12
    # an unknown state falls back to one that has data
    assert client.get("/stats?approval=ZZ", circus=True).json()["props"]["approval"]["state"] == "CA"


def test_leaderboard_needs_ten_calls(client):
    from srv import cache
    from srv.db.connection import execute, scalar
    cache.forget_prefix("stats:")
    add(rows=[{"text": f"L{i}", "status": "denied", "meaning": "x"} for i in range(12)])
    uid = scalar("INSERT INTO users (name, email, password) VALUES ('Pat', 'pat@example.com', 'x') RETURNING id")
    ids = [r["id"] for r in table("plates").select("id").order_by("id").get()]
    for n, pid in enumerate(ids[:11]):
        execute("INSERT INTO guesses (plate_id, user_id, session_id, denied, correct) VALUES (%s, %s, 's', true, %s)", [pid, uid, n % 2 == 0])
    from app import stats
    board = stats.leaderboard()
    assert board[0]["name"] == "Pat" and board[0]["calls"] == 11 and board[0]["correct"] == 6


def test_gallery_grid_pages_and_3d_is_optional(client):
    add(rows=[{"text": f"G{i}", "status": "denied"} for i in range(45)])
    grid = client.get("/wall", circus=True).json()["props"]
    assert grid["view"] == "grid" and grid["grid"]["total"] == 45 and len(grid["grid"]["data"]) == 40
    page2 = client.get("/wall?page=2", circus=True).json()["props"]["grid"]["data"]
    assert len(page2) == 5 and not {p["id"] for p in page2} & {p["id"] for p in grid["grid"]["data"]}
    corridor = client.get("/wall?view=3d", circus=True).json()["props"]
    assert corridor["view"] == "3d" and len(corridor["plates"]) == 45 and "grid" not in corridor


def test_year_records_filter_by_status(client):
    from datetime import date
    add(rows=[{"text": f"Y{i}", "status": "denied" if i % 2 else "approved", "requested_on": date(2016, 5, 1)} for i in range(10)])
    props = client.get("/stats?year=2016", circus=True).json()["props"]
    assert props["year_records"]["year"] == 2016 and props["year_records"]["total"] == 10
    denied = client.get("/states/california?year=2016&ystatus=denied", circus=True).json()["props"]["year_records"]
    assert denied["status"] == "denied" and denied["total"] == 5
    assert client.get("/stats", circus=True).json()["props"]["year_records"] is None


def test_new_hampshire_reasons():
    from app.scrapers.catalog import CATALOG, _nh_reason
    assert CATALOG["nh-2024"].state == "NH"
    assert _nh_reason("Intimate body parts or genitals;, c. Words or terms of profanity or obscenity") == \
        "Intimate body parts or genitals; Words or terms of profanity or obscenity"
    assert _nh_reason("Other[difficult to distinguish ]") == "Other: difficult to distinguish"
