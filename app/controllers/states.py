from app import stats
from app.data.states import NO_RECORDS
from app.controllers.shared import card_page, cards, year_records
from app.models.plate import Plate
from app.models.source import Source
from app.models.state import State
from srv.http.errors import abort
from srv.view import render


class StateController:
    def index(self, request):
        return render("States/Index", {"states": stats.by_state()}, title="Map")

    def show(self, request, slug):
        state = State.where("slug", slug).first()
        if state is None:
            abort(404)
        row = next((s for s in stats.by_state() if s["code"] == state.code), {})
        sources = Source.where("state_code", state.code).order_by("year_from").get()
        return render("States/Show", {
            "state": {**state.to_dict(), **row},
            "missing": NO_RECORDS.get(state.code),
            "sources": [{**s.to_dict(), "years": s.years} for s in sources],
            "years": lambda: stats.by_year(state.code),
            "year_records": lambda: year_records(request, state.code),
            "reasons": lambda: stats.reasons(state.code, 8),
            "stories": lambda: cards(Plate.in_state(state.code).with_story().in_random_order().limit(6).get()),
            "plates": lambda: card_page(request.paginate(Plate.in_state(state.code).order_by("text").order_by("id"), per_page=24)),
        }, title=state.name, head={
            "description": f"{state.plates_count:,} personalized plate records released by {state.name}.",
        })
