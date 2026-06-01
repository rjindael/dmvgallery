from srv.db import HasMany, Model


class State(Model):
    primary_key = "code"
    guarded = ()
    casts = {"style": "json"}

    plates = HasMany("Plate", foreign_key="state_code", local_key="code")
    sources = HasMany("Source", foreign_key="state_code", local_key="code")

    def scope_with_data(cls, q):
        return q.where("plates_count", ">", 0)
