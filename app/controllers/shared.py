from app.data.states import AGENCIES
from app.models.plate import Plate
from app.models.state import State
from srv import cache

CARD_FIELDS = (
    "id", "text", "state_code", "status", "year", "customer_meaning", "reviewer_comments", "reason", "has_story",
)


def card(plate):
    """Small dict for grids. Story text gets trimmed, the full thing is on the plate page."""
    d = {k: plate.get(k) for k in CARD_FIELDS}
    for k in ("customer_meaning", "reviewer_comments"):
        if d[k] and len(d[k]) > 140:
            d[k] = d[k][:137].rstrip() + "…"
    return d


def cards(plates):
    return [card(p) for p in plates]


STATUSES_SHOWN = ("denied", "banned", "approved", "recalled")


def year_records(request, state=None):
    """The records behind one bar of the by-year chart: ?year=, ?ystatus=, paged with ?ypage=."""
    year = request.int("year", 0)
    if not year:
        return None
    status = request.input("ystatus") if request.input("ystatus") in STATUSES_SHOWN else ""
    q = Plate.query().where("year", year)
    if state:
        q = q.where("state_code", state)
    if status:
        q = q.where("status", status)
    page = request.paginate(q.order_by("state_code").order_by("text").order_by("id"), per_page=24, name="ypage")
    return {"year": year, "status": status, **card_page(page)}


def card_page(paginator):
    """A paginator with its plates trimmed down to cards."""
    return {**paginator.to_dict(), "data": cards(paginator.items)}


def states_map():
    def build():
        return {
            s.code: {"code": s.code, "name": s.name, "slug": s.slug, "caption": s.caption, "style": s.style,
                     "count": s.plates_count, "agency": AGENCIES.get(s.code)}
            for s in State.query().order_by("name").get()
        }
    return cache.remember("stats:states_map:v2", 3600, build)


def random_plates(n, stories=False, statuses=None, state=None):
    q = Plate.query()
    if statuses:
        q = q.where_in("status", statuses)
    if state:
        q = q.where("state_code", state)
    if stories or statuses or state:
        # filtered sets would starve the id sampler, and they're small enough to shuffle
        if stories:
            q = q.with_story()
        return q.in_random_order().limit(n).get()
    return q.random(n).get()
