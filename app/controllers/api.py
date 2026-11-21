from app import stats
from app.controllers.check import check_text
from app.controllers.plates import filtered
from app.controllers.shared import cards, random_plates, states_map
from app.models.plate import Plate
from srv.http.errors import abort


def health(request):
    """For the container healthcheck and uptime monitors: up, and can reach the database."""
    from srv.db import scalar
    scalar("SELECT 1")
    return {"ok": True}


def plates(request):
    q, f = filtered(request)
    page = q.paginate(request.int("page", 1, min=1), request.int("per_page", 48, min=1, max=200))
    return {**page.to_dict(), "data": cards(page.items), "filters": f}


def random(request):
    n = request.int("n", 24, min=1, max=100)
    state = (request.input("state") or "").upper()[:2] or None
    return {"data": cards(random_plates(n, stories=request.input("story") in ("1", "true"), state=state))}


def plate(request, plate: Plate):
    plate.load("state", "source")
    return plate


def states(request):
    return {"data": stats.by_state(), "styles": states_map()}


def summary(request):
    return {
        "overview": stats.overview(),
        "years": stats.by_year(),
        "reasons": stats.reasons(),
        "patterns": stats.patterns(),
    }


def check(request):
    result = check_text(request.input("q") or "")
    if result is None:
        abort(422, "q is required")
    return result

