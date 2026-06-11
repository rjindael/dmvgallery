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


def states_map():
    def build():
        return {
            s.code: {"code": s.code, "name": s.name, "slug": s.slug, "caption": s.caption, "style": s.style,
                     "count": s.plates_count}
            for s in State.query().order_by("name").get()
        }
    return cache.remember("stats:states_map", 3600, build)


def random_plates(n, stories=False, statuses=None):
    q = Plate.query()
    if stories:
        # the story subset is small enough that a real shuffle is cheap
        q = q.with_story().in_random_order().limit(n)
    else:
        q = q.random(n)
    if statuses:
        q = q.where_in("status", statuses)
    return q.get()
