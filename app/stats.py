"""
Aggregates for the home page, state pages and /stats. All of it is cached;
the numbers only move when a scrape lands (which clears stats:*).
"""
from srv import cache
from srv.db import scalar, select

TTL = 6 * 3600

# things that come up over and over in rejected plates
PATTERNS = [
    "69", "420", "666", "FCK", "FUK", "FU", "WTF", "ASS", "AZZ", "BTCH", "SHT", "SEX", "DIK", "POOP",
    "FART", "DVL", "HELL", "GOD", "JESUS", "KKK", "NAZI", "HTLR", "COP", "PIG", "BOOB", "B00B", "HOE",
    "THC", "WEED", "BEER", "DRNK", "GUN", "KILL", "BLM", "MAGA", "TRUMP", "BIDEN", "OBAMA", "LOL", "OMG",
]


def overview():
    def compute():
        row = select(
            "SELECT count(*) AS plates, "
            "count(*) FILTER (WHERE status = 'denied') AS denied, "
            "count(*) FILTER (WHERE status = 'approved') AS approved, "
            "count(*) FILTER (WHERE status = 'banned') AS banned, "
            "count(*) FILTER (WHERE status = 'recalled') AS recalled, "
            "count(*) FILTER (WHERE has_story) AS stories, "
            "count(DISTINCT state_code) AS states, "
            "min(year) AS first_year, max(year) AS last_year "
            "FROM plates"
        )[0]
        row["sources"] = scalar("SELECT count(*) FROM sources WHERE rows_count > 0")
        row["guesses"] = scalar("SELECT count(*) FROM guesses")
        return row
    return cache.remember("stats:overview", TTL, compute)


def by_state():
    rows = cache.remember("stats:by_state", TTL, lambda: select(
        "SELECT s.code, s.name, s.slug, s.style, s.caption, "
        "count(p.id) AS plates, "
        "count(p.id) FILTER (WHERE p.status = 'denied') AS denied, "
        "count(p.id) FILTER (WHERE p.status = 'approved') AS approved, "
        "count(p.id) FILTER (WHERE p.status = 'banned') AS banned, "
        "count(p.id) FILTER (WHERE p.status = 'recalled') AS recalled, "
        "min(p.year) AS first_year, max(p.year) AS last_year "
        "FROM states s LEFT JOIN plates p ON p.state_code = s.code "
        "GROUP BY s.code ORDER BY s.name"
    ))
    # map positions come straight from app/data/tiles.py so moving a tile is just an edit
    from app.data.tiles import positions
    tiles = positions()
    return [{**r, "tile_x": tiles[r["code"]][0], "tile_y": tiles[r["code"]][1]} for r in rows]


def by_year(state=None):
    key = f"stats:by_year:{state or 'all'}"
    where = "WHERE year IS NOT NULL" + (" AND state_code = %s" if state else "")
    return cache.remember(key, TTL, lambda: select(
        "SELECT year, count(*) AS plates, "
        "count(*) FILTER (WHERE status = 'denied') AS denied, "
        "count(*) FILTER (WHERE status = 'approved') AS approved, "
        "count(*) FILTER (WHERE status = 'banned') AS banned, "
        "count(*) FILTER (WHERE status = 'recalled') AS recalled "
        f"FROM plates {where} GROUP BY year ORDER BY year",
        [state] if state else None,
    ))


def reasons(state=None, limit=12):
    key = f"stats:reasons:{state or 'all'}"
    where = "WHERE reason IS NOT NULL" + (" AND state_code = %s" if state else "")
    return cache.remember(key, TTL, lambda: select(
        f"SELECT reason, count(*) AS plates FROM plates {where} GROUP BY reason ORDER BY plates DESC LIMIT {int(limit)}",
        [state] if state else None,
    ))


def patterns():
    def compute():
        rows = select(
            "SELECT pat, count(p.id) AS plates, count(DISTINCT p.state_code) AS states "
            "FROM unnest(%s::text[]) AS pat JOIN plates p ON p.normalized LIKE '%%' || pat || '%%' "
            "AND p.status <> 'approved' GROUP BY pat ORDER BY plates DESC",
            [PATTERNS],
        )
        return rows
    return cache.remember("stats:patterns", TTL, compute)


def everywhere(limit=24):
    """Plates rejected in the most states at once."""
    return cache.remember("stats:everywhere", TTL, lambda: select(
        "SELECT normalized, min(text) AS text, count(DISTINCT state_code) AS states, "
        "array_agg(DISTINCT state_code ORDER BY state_code) AS codes, min(id) AS id "
        "FROM plates WHERE status <> 'approved' AND length(normalized) >= 3 "
        f"GROUP BY normalized HAVING count(DISTINCT state_code) > 2 ORDER BY states DESC, normalized LIMIT {int(limit)}"
    ))


def approval_states():
    """States whose records have both approvals and denials, so a rate means something."""
    return cache.remember("stats:approval_states", TTL, lambda: [r["state_code"] for r in select(
        "SELECT state_code FROM plates WHERE status IN ('approved', 'denied') GROUP BY state_code "
        "HAVING count(*) FILTER (WHERE status = 'approved') > 0 AND count(*) FILTER (WHERE status = 'denied') > 0 "
        "ORDER BY count(*) DESC"
    )])


def approval_rate(state="CA"):
    """For reviewed applications only: how often the state says yes, by the reason it looked twice."""
    return cache.remember(f"stats:approval_rate:{state}", TTL, lambda: select(
        "SELECT max(reason_code) AS reason_code, coalesce(max(reason), 'No reason given') AS reason, count(*) AS plates, "
        "round(avg((status = 'approved')::int) * 100, 1) AS approved_pct "
        "FROM plates WHERE state_code = %s AND status IN ('approved', 'denied') "
        "GROUP BY coalesce(reason_code::text, reason) HAVING count(*) >= 10 ORDER BY count(*) DESC LIMIT 12",
        [state],
    ))


def leaderboard(limit=10):
    """Signed in players with at least ten calls, by how many they got right."""
    return cache.remember("stats:leaderboard", 60, lambda: select(
        "SELECT u.name, count(*) AS calls, sum(g.correct::int) AS correct, "
        "round(avg(g.correct::int) * 100) AS accuracy "
        "FROM guesses g JOIN users u ON u.id = g.user_id WHERE g.counted "
        "GROUP BY u.id HAVING count(*) >= 10 ORDER BY correct DESC, accuracy DESC, u.id LIMIT %s",
        [limit],
    ))


def players():
    return cache.remember("stats:players", 300, lambda: select(
        "SELECT count(*) AS guesses, count(DISTINCT session_id) AS players, "
        "round(avg(correct::int) * 100, 1) AS accuracy FROM guesses WHERE counted"
    )[0])
