def up(schema):
    with schema.table("guesses") as t:
        t.text("ip").nullable()
        t.boolean("counted").default(True)   # made at a human pace: counts for scores and the leaderboard
        t.boolean("crowd").default(True)     # went into the plate's crowd numbers
        t.index(["plate_id", "ip"])


def down(schema):
    with schema.table("guesses") as t:
        t.drop_column("crowd")
        t.drop_column("counted")
        t.drop_column("ip")
