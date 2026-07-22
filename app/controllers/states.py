from app import stats
from app.data.states import NO_RECORDS
from app.controllers.shared import cards
from app.models.plate import Plate
from app.models.source import Source
from app.models.state import State
from srv.http.errors import abort
from srv.view import render


class StateController:
    def index(self, request):
        return render("States/Index", {"states": stats.by_state()}, title="States")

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
            "reasons": lambda: stats.reasons(state.code, 8),
            "stories": lambda: cards(Plate.in_state(state.code).with_story().in_random_order().limit(6).get()),
            # random() samples ids across the whole table, which starves small states;
            # a shuffle over one state's rows is cheap enough
            "plates": lambda: cards(Plate.in_state(state.code).in_random_order().limit(24).get()),
        }, title=state.name, head={
            "description": f"{state.plates_count:,} personalized plates from {state.name} public records.",
        })
