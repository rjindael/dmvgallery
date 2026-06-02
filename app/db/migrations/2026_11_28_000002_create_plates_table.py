def up(schema):
    schema.extension("pg_trgm")
    schema.create_enum("plate_status", ["approved", "denied", "banned", "recalled", "unknown"])

    with schema.create("plates") as t:
        t.id()
        t.char("state_code", 2).references("states", "code").cascade()
        t.foreign_id("source_id").cascade().index()
        t.text("text")
        t.text("normalized")
        t.enum("status", "plate_status").default("unknown")
        t.text("customer_meaning").nullable()
        t.text("reviewer_comments").nullable()
        t.text("reason_code").nullable()
        t.text("reason").nullable()
        t.small_integer("year").nullable()
        t.date("requested_on").nullable()
        t.jsonb("extra").default({})
        t.text("fingerprint").unique()
        t.integer("guesses_count").default(0)
        t.integer("guesses_denied").default(0)
        t.integer("favorites_count").default(0)
        t.boolean("has_story").generated("customer_meaning IS NOT NULL OR reviewer_comments IS NOT NULL")
        t.tsvector("search").generated(
            "setweight(to_tsvector('simple', coalesce(text, '')), 'A') || "
            "setweight(to_tsvector('english', coalesce(customer_meaning, '')), 'B') || "
            "setweight(to_tsvector('english', coalesce(reviewer_comments, '')), 'B') || "
            "setweight(to_tsvector('english', coalesce(reason, '')), 'C')"
        ).gin()
        t.timestamps()

        t.index(["state_code", "status"])
        t.index(["year"])
        t.index(["normalized"])
        t.index(["normalized"], using="gin", ops="gin_trgm_ops", name="plates_normalized_trgm")
        t.index(["id"], where="has_story", name="plates_story_index")


def down(schema):
    schema.drop("plates")
    schema.drop_enum("plate_status")
