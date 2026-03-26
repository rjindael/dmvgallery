def up(schema):
    with schema.create("cache", unlogged=True) as t:
        t.text("key").primary()
        t.jsonb("value")
        t.timestamp("expires_at").nullable().index()


def down(schema):
    schema.drop("cache")
