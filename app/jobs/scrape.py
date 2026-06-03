from app.scrapers import CATALOG
from app.scrapers.ingest import run
from srv.queue import job


@job(queue="scrape", retries=2, backoff=300, timeout=3600)
def scrape_source(slug, force=False):
    return run(slug, force=force)


@job(queue="scrape", retries=0)
def scrape_all(force=False):
    for slug in CATALOG:
        scrape_source.dispatch(slug, force=force)
