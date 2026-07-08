from datetime import date

import pytest

from app.models.plate import Plate, deleet, normalize
from app.scrapers.catalog import CATALOG, _ca_rows, _tx_pdf, one_column
from app.scrapers.ingest import clean, seed_states, sync
from app.scrapers.readers import as_date, read_csv
from srv.db import scalar, table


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


def test_game(client):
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
    client.post(f"/plates/{pid}/favorite", headers={"Referer": f"/plates/{pid}"})
    assert Plate.find(pid).favorites_count == 1
    assert len(client.get("/favorites", circus=True).json()["props"]["plates"]) == 1
    client.post(f"/plates/{pid}/favorite")
    assert Plate.find(pid).favorites_count == 0


def test_seo(client):
    add(rows=[{"text": "ABC", "status": "denied", "customer_meaning": "hi"}])
    assert "Sitemap:" in client.get("/robots.txt").text
    xml = client.get("/sitemap.xml").text
    assert "/plates/" in xml and "/states/california" in xml
