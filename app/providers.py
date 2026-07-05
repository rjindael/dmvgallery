"""Props every page gets."""
from app.controllers.shared import states_map
from srv.view import share


@share
def common(request):
    return {"stateMap": states_map}
