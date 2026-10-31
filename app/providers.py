"""Props every page gets."""
from app.controllers.auth import registration
from app.controllers.shared import states_map
from srv.config import config
from srv.view import share


@share
def common(request):
    mode = registration()
    return {
        "stateMap": states_map,
        # members get an invite link in the header when sign ups are invite only
        "canInvite": bool(request.user) and mode == "invite" and bool(config("auth.referrals", True)),
    }
