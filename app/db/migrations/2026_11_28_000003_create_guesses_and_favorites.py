def up(schema):
    with schema.create("guesses") as t:
        t.id()
        t.foreign_id("plate_id").cascade().index()
        t.foreign_id("user_id").nullable().null_on_delete()
        t.text("session_id").index()
        t.boolean("denied")
        t.boolean("correct")
        t.timestamp("created_at").default_raw("now()")
        t.unique(["plate_id", "session_id"])

    with schema.create("favorites") as t:
        t.foreign_id("user_id").cascade()
        t.foreign_id("plate_id").cascade().index()
        t.timestamp("created_at").default_raw("now()")
        t.primary(["user_id", "plate_id"])


def down(schema):
    schema.drop("favorites")
    schema.drop("guesses")
