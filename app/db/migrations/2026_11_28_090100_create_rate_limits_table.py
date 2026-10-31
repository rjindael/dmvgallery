def up(schema):
    # unlogged: losing counters in a crash is fine, and it skips the write-ahead log
    with schema.create("rate_limits", unlogged=True) as t:
        t.text("key").primary()
        t.timestamp("window_start")
        t.integer("hits")


def down(schema):
    schema.drop("rate_limits")
