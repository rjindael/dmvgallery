import re

from app.controllers.shared import cards
from app.models.plate import Plate, deleet, normalize
from srv.db import raw, select
from srv.view import render

VALID = re.compile(r"^[A-Za-z0-9 .\-*&@#$+]{1,8}$")


def check_text(text):
    text = (text or "").strip().upper()[:10]
    norm = normalize(text)
    if not norm:
        return None
    exact = Plate.where("normalized", norm).with_("state").order_by("state_code").limit(200).get()
    lookalike = (
        Plate.query()
        .where_raw("translate(normalized, '0134578', 'OIEASTB') = %s", deleet(text))
        .where("normalized", "!=", norm)
        .order_by("state_code")
        .limit(60)
        .get()
    )
    similar = []
    if len(norm) >= 3:
        similar = (
            Plate.query()
            .select("plates.*", raw("similarity(normalized, %s) AS score", norm))
            .where_raw("normalized %% %s", norm)
            .where("normalized", "!=", norm)
            .order_by_raw("score DESC")
            .limit(24)
            .get()
        )
    states = sorted({p.state_code for p in exact if p.status not in ("approved", "unknown")})
    approved = sorted({p.state_code for p in exact if p.status == "approved"})
    contains = select(
        "SELECT DISTINCT ON (normalized) id, text, state_code, status FROM plates "
        "WHERE length(normalized) BETWEEN 3 AND %s AND %s LIKE '%%' || normalized || '%%' "
        "AND normalized <> %s AND status IN ('banned', 'denied') ORDER BY normalized, id LIMIT 30",
        [len(norm) - 1, norm, norm],
    ) if len(norm) >= 4 else []
    if states:
        verdict = "denied"
    elif lookalike or contains:
        verdict = "risky"
    else:
        verdict = "clear"
    return {
        "text": text,
        "valid": bool(VALID.match(text)),
        "verdict": verdict,
        "rejected_in": states,
        "approved_in": approved,
        "exact": cards(exact),
        "lookalike": cards(lookalike),
        "contains": contains,
        "similar": cards(similar),
    }


class CheckController:
    def index(self, request):
        text = (request.input("q") or "")[:10]
        return render("Check", {
            "q": text,
            "state": (request.input("state") or "CA").upper()[:2],
            "result": check_text(text) if text else None,
        }, title="Plate Lookup", head={
            "description": "Check a personalized plate configuration against denied applications and do-not-issue lists from state motor vehicle agencies.",
        })
