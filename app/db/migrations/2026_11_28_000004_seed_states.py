def up(schema):
    from app.scrapers.ingest import seed_states
    seed_states()


def down(schema):
    pass
