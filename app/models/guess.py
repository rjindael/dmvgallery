from srv.db import BelongsTo, Model


class Guess(Model):
    timestamps = False
    guarded = ("id",)

    plate = BelongsTo("Plate")
