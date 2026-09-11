import re

from srv.db import BelongsTo, Model, raw

STATUSES = ("approved", "denied", "banned", "recalled", "unknown")

# california's special characters, as the dmv writes them
SYMBOLS = {"#": "hand", "$": "heart", "+": "plus", "&": "star"}

LEET = str.maketrans({"0": "O", "1": "I", "3": "E", "4": "A", "5": "S", "7": "T", "8": "B", "@": "A"})


def normalize(text):
    return re.sub(r"[^A-Z0-9]", "", (text or "").upper())


def deleet(text):
    """Collapse common letter swaps so B00BS and BOOBS look alike."""
    return normalize(text).translate(LEET)


class Plate(Model):
    guarded = ("id",)
    hidden = ("search", "fingerprint", "extra")
    casts = {"extra": "json"}
    per_page = 48

    state = BelongsTo("State", foreign_key="state_code", owner_key="code")
    source = BelongsTo("Source")

    def scope_status(cls, q, status):
        return q.where("status", status) if status in STATUSES else q

    def scope_in_state(cls, q, code):
        return q.where("plates.state_code", code.upper()) if code else q

    def scope_with_story(cls, q):
        return q.where_raw("has_story")

    def scope_search(cls, q, term):
        term = (term or "").strip()
        if not term:
            return q
        compact = normalize(term)
        # exact-ish plate matches first, then full text over meanings/comments
        # plate text is indexed 'simple', meanings/comments 'english' (stemmed), so ask both
        return q.where(
            lambda w: w.where_raw(
                "search @@ (websearch_to_tsquery('simple', %s) || websearch_to_tsquery('english', %s))", term, term
            ).or_where("normalized", compact)
            .or_where_raw("normalized LIKE %s", f"%{compact}%" if len(compact) >= 3 else compact)
        )

    def scope_random(cls, q, n=1):
        # sample ids across the whole range; stays on the primary key index
        # instead of sorting the table by random()
        return q.where_raw(
            "plates.id IN (SELECT floor(random() * (b.hi - b.lo + 1) + b.lo)::bigint "
            "FROM (SELECT min(id) AS lo, max(id) AS hi FROM plates) b, generate_series(1, %s))",
            # ids have gaps from re-imports, so ask for plenty
            max(int(n) * 8, 16),
        ).limit(n)

    @property
    def denial_rate(self):
        if not self.guesses_count:
            return None
        return round(self.guesses_denied / self.guesses_count, 3)

    def similar(self, limit=12):
        return (
            Plate.query()
            .select("plates.*", raw("similarity(normalized, %s) AS score", self.normalized))
            .where("id", "!=", self.id)
            .where_raw("normalized %% %s", self.normalized)
            .order_by_raw("score DESC")
            .limit(limit)
            .get()
        )

    def elsewhere(self):
        """Other records with the same letters, as a query so callers can paginate it."""
        return Plate.query().where("normalized", self.normalized).where("id", "!=", self.id).with_("state").order_by("state_code").order_by("id")
