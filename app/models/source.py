from srv.db import BelongsTo, HasMany, Model


class Source(Model):
    guarded = ("id",)

    state = BelongsTo("State", foreign_key="state_code", owner_key="code")
    plates = HasMany("Plate")

    @property
    def years(self):
        a, b = self.year_from, self.year_to
        if a and b and a != b:
            return f"{a}–{b}"
        return str(a or b or "")
