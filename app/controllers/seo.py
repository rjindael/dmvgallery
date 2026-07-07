from xml.sax.saxutils import escape

from srv import cache
from srv.config import config
from srv.db import select
from srv.http.response import Response

LIMIT = 45000  # sitemaps cap out at 50k urls


def robots(request):
    base = config("app.url", "").rstrip("/")
    body = f"User-agent: *\nDisallow: /api/\nDisallow: /play\nSitemap: {base}/sitemap.xml\n"
    return Response(body, content_type="text/plain; charset=utf-8")


def sitemap(request):
    def build():
        base = config("app.url", "").rstrip("/")
        urls = [f"{base}{p}" for p in ("/", "/plates", "/states", "/stats", "/sources", "/check", "/wall", "/about")]
        urls += [f"{base}/states/{r['slug']}" for r in select(
            "SELECT slug FROM states s WHERE EXISTS (SELECT 1 FROM plates p WHERE p.state_code = s.code)"
        )]
        # the plates worth landing on from a search engine are the ones with a story
        urls += [f"{base}/plates/{r['id']}" for r in select(
            f"SELECT id FROM plates WHERE has_story ORDER BY id LIMIT {LIMIT}"
        )]
        items = "".join(f"<url><loc>{escape(u)}</loc></url>" for u in urls)
        return f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{items}</urlset>'
    body = cache.remember("stats:sitemap", 86400, build)
    return Response(body, content_type="application/xml; charset=utf-8", headers={"Cache-Control": "public, max-age=3600"})
