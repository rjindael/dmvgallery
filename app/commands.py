import json

from srv.cli import arg, command, out


@command("plates:sources", "list the public records sources we know about")
def sources(args):
    from app.scrapers import CATALOG
    for s in CATALOG.values():
        out(f"{s.state}  {s.slug:<24} {s.title}")


@command("plates:scrape", "download and import plate data")
@arg("slugs", nargs="*", help="sources to scrape, defaults to all of them")
@arg("--force", action="store_true", help="re-download and re-import even if unchanged")
@arg("--queue", action="store_true", help="push onto the job queue instead of running here")
def scrape(args):
    from app.scrapers import CATALOG
    from app.scrapers.ingest import run, seed_states
    from srv.app import create_app
    create_app(routes=None)
    seed_states()
    slugs = args.slugs or list(CATALOG)
    if args.queue:
        from app.jobs.scrape import scrape_source
        for slug in slugs:
            scrape_source.dispatch(slug, force=args.force)
        out(f"queued {len(slugs)} sources", "green")
        return
    failed = 0
    for slug in slugs:
        try:
            result = run(slug, force=args.force)
            if result.get("skipped"):
                out(f"  {slug}: unchanged", "dim")
            else:
                out(f"  {slug}: {result['total']} plates ({result['changed']} changed, {result['removed']} removed)", "green")
        except Exception as e:
            failed += 1
            out(f"  {slug}: {type(e).__name__}: {e}", "red")
    if failed:
        raise SystemExit(1)


@command("plates:stats", "quick numbers")
def stats(args):
    from app.stats import overview
    from srv.app import create_app
    create_app(routes=None)
    out(json.dumps(overview(), indent=2, default=str))
