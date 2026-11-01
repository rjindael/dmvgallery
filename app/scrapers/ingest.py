"""
Download a source, parse it and sync its plates into the database.

Re-running is safe: rows are keyed by a fingerprint, so unchanged plates keep
their ids (and their guesses/favorites), changed ones get updated and rows the
source no longer has are dropped.
"""
import hashlib
import inspect
import json
import logging
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from app.models.plate import normalize
from app.scrapers.catalog import CATALOG
from srv import cache
from srv.config import ROOT
from srv.db import copy_rows, execute, scalar, select_one, transaction

log = logging.getLogger("dmvgallery.scrape")

RAW = ROOT / "storage" / "raw"
USER_AGENT = "Mozilla/5.0 (compatible; dmvgallery/1.0; public records archive)"
COLUMNS = [
    "state_code", "source_id", "text", "normalized", "status", "customer_meaning", "reviewer_comments",
    "reason_code", "reason", "year", "requested_on", "extra", "fingerprint",
]
STATUSES = {"approved", "denied", "banned", "recalled", "unknown"}


def _cache_path(url):
    name = re.sub(r"[^\w.-]", "_", url.rsplit("/", 1)[-1])[-80:]
    return RAW / f"{hashlib.sha1(url.encode()).hexdigest()[:10]}-{name}"


def fetch(url, force=False, retries=3):
    path = _cache_path(url)
    if path.exists() and not force:
        return url, path.read_bytes()
    RAW.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            path.write_bytes(data)
            return url, data
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt == retries - 1:
                raise
            log.warning("fetch %s failed (%s), retrying", url, e)
            time.sleep(2 ** attempt)


def clean(row, src):
    text = re.sub(r"\s+", " ", str(row.get("text") or "")).strip().upper()
    if not text or len(text) > 12 or not re.search(r"[A-Z0-9]", text):
        return None
    normalized = normalize(text)
    status = row.get("status") or "unknown"
    if status not in STATUSES:
        status = "unknown"

    def opt(key):
        value = row.get(key)
        if value is None:
            return None
        value = re.sub(r"\s+", " ", str(value)).strip()
        # some workbooks wrap whole cells in quotes
        while len(value) > 1 and value[0] in "\"'" and value[-1] in "\"'" or value.startswith('""'):
            value = value[1:-1].strip() if value[-1] in "\"'" else value[2:].strip()
        return value or None

    requested_on = row.get("requested_on")
    year = row.get("year") or (requested_on.year if requested_on else None) or (
        src.years[0] if src.years[0] == src.years[1] else None
    )
    meaning, comments = opt("customer_meaning"), opt("reviewer_comments")
    # identity is what the applicant asked for and when, not the dmv's verdict or notes,
    # so a corrected status/comment updates the plate in place (keeping its id, votes
    # and favorites) instead of replacing it
    extra = row.get("extra") or {}
    key = "|".join(str(x) for x in (src.slug, text, meaning, requested_on, year, extra.get("workbook")))
    return {
        "state_code": src.state,
        "text": text,
        "normalized": normalized,
        "status": status,
        "customer_meaning": meaning,
        "reviewer_comments": comments,
        "reason_code": opt("reason_code"),
        # reasons copied out of statute lists end in "; or" / "; and"
        "reason": (re.sub(r"\s*[;,]\s*(or|and)?\s*$", "", opt("reason") or "", flags=re.I) or None),
        "year": year,
        "requested_on": requested_on,
        "extra": json.dumps(extra),
        "fingerprint": hashlib.sha1(key.encode()).hexdigest(),
    }


def ensure_source(src):
    row = select_one(
        "INSERT INTO sources (slug, state_code, title, description, url, page_url, provenance, format, year_from, year_to) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) "
        "ON CONFLICT (slug) DO UPDATE SET title = EXCLUDED.title, description = EXCLUDED.description, "
        "url = EXCLUDED.url, page_url = EXCLUDED.page_url, provenance = EXCLUDED.provenance, "
        "format = EXCLUDED.format, year_from = EXCLUDED.year_from, year_to = EXCLUDED.year_to, updated_at = now() "
        "RETURNING id, checksum",
        [
            src.slug, src.state, src.title, src.description,
            src.urls[0] if isinstance(src.urls, list) and len(src.urls) == 1 else (src.page_url or ""),
            src.page_url, src.provenance, src.format, src.years[0], src.years[1],
        ],
    )
    return row["id"], row["checksum"]


def sync(src, source_id, rows):
    with transaction():
        execute(
            "CREATE TEMP TABLE incoming (state_code char(2), source_id bigint, text text, normalized text, "
            "status plate_status, customer_meaning text, reviewer_comments text, reason_code text, reason text, "
            "year smallint, requested_on date, extra jsonb, fingerprint text) ON COMMIT DROP"
        )
        copy_rows("incoming", COLUMNS, ([source_id if c == "source_id" else r[c] for c in COLUMNS] for r in rows))
        cols = ", ".join(f'"{c}"' for c in COLUMNS)
        updates = ", ".join(f'"{c}" = EXCLUDED."{c}"' for c in COLUMNS if c not in ("fingerprint",))
        inserted = execute(
            f"INSERT INTO plates ({cols}) "
            f"SELECT DISTINCT ON (fingerprint) {cols} FROM incoming "
            # deterministic pick when a release lists the same application twice
            "ORDER BY fingerprint, status, reviewer_comments NULLS LAST, reason NULLS LAST, extra::text "
            f"ON CONFLICT (fingerprint) DO UPDATE SET {updates}, updated_at = now() "
            "WHERE (plates.status, plates.reviewer_comments, plates.reason, plates.reason_code, plates.extra) "
            "IS DISTINCT FROM (EXCLUDED.status, EXCLUDED.reviewer_comments, EXCLUDED.reason, "
            "EXCLUDED.reason_code, EXCLUDED.extra)"
        )
        removed = execute(
            "DELETE FROM plates p WHERE p.source_id = %s AND NOT EXISTS "
            "(SELECT 1 FROM incoming i WHERE i.fingerprint = p.fingerprint)",
            [source_id],
        )
        total = scalar("SELECT count(*) FROM plates WHERE source_id = %s", [source_id])
    return inserted, removed, total


def refresh_counts():
    execute(
        "UPDATE states SET plates_count = (SELECT count(*) FROM plates WHERE plates.state_code = states.code), "
        "updated_at = now()"
    )
    execute("ANALYZE plates")
    cache.forget_prefix("stats:")


def run(slug, force=False, workers=8):
    src = CATALOG[slug]
    source_id, old_checksum = ensure_source(src)
    started = time.perf_counter()
    try:
        urls = src.resolve_urls()
        with ThreadPoolExecutor(max_workers=workers) as pool:
            files = list(pool.map(lambda u: fetch(u, force=force), urls))
        # parser or cleanup changes should re-import even when the files didn't change
        digest = hashlib.sha256(inspect.getsource(sys.modules[src.parse.__module__]).encode())
        digest.update(inspect.getsource(sys.modules[__name__]).encode())
        for url, data in files:
            digest.update(url.encode())
            digest.update(data)
        checksum = digest.hexdigest()
        if checksum == old_checksum and not force:
            log.info("%s unchanged, skipping", slug)
            execute("UPDATE sources SET fetched_at = now(), last_error = NULL WHERE id = %s", [source_id])
            return {"slug": slug, "skipped": True}

        rows = [r for r in (clean(r, src) for r in src.parse(files)) if r]
        if not rows:
            raise RuntimeError("parser returned no rows")
        changed, removed, total = sync(src, source_id, rows)
        execute(
            "UPDATE sources SET checksum = %s, rows_count = %s, fetched_at = %s, last_error = NULL, updated_at = now() "
            "WHERE id = %s",
            [checksum, total, datetime.now(timezone.utc), source_id],
        )
        refresh_counts()
        took = time.perf_counter() - started
        log.info("%s: %s plates (%s new/changed, %s removed) in %.1fs", slug, total, changed, removed, took)
        return {"slug": slug, "total": total, "changed": changed, "removed": removed, "seconds": round(took, 1)}
    except Exception as e:
        execute("UPDATE sources SET last_error = %s WHERE id = %s", [f"{type(e).__name__}: {e}"[:2000], source_id])
        raise


def seed_states():
    from app.data.states import rows
    from srv.db import table
    data = list(rows())
    table("states").upsert(data, conflict="code", update=["name", "slug", "caption", "style", "tile_x", "tile_y"])
    return len(data)

