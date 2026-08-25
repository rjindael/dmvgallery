def up(schema):
    # tile map moved to the usual npr-style layout
    from app.scrapers.ingest import seed_states
    from srv import cache
    seed_states()
    cache.forget_prefix("stats:")


def down(schema):
    pass
