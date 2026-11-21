# Circus

Lightweight Python MVC+ORM website template using Svelte & Postgres 🎪

Circus draws inspiration upon the existing [Laravel web framework](https://github.com/laravel/framework) (including the [Eloquent ORM](https://laravel.com/docs/12.x/eloquent)), but with several key distinctions:

- Implemented as a distinct Python web framework
- Built-in user auth & session handling (with bare minimum extensibility)
- No separation between the framework and the template; fork Circus to create your own website, as Circus itself is a template.
  - Create your app in `app/`
  - Actual WSGI framework is abstracted away in `srv/`
- **Heavily opinionated!**
  - Default view system is Svelte with Vite for frontend development
    - Tailwind included & encouraged
  - More granular migration system for extra details in tables, as DB engine is not agnostic (currently solely Postgres)
  - Emphasis on minimizing resource usage, with a relatively more lightweight testing environment than Sail while still utilizing Docker
  - Postgres does everything: sessions, cache, job queue and scheduler all live in the database. No redis.

The ultimate goal of Circus is to enable rapid prototyping of complex websites with the extensibility and ease-of-use provided by Laravel, while being more lightweight & simple on the whole.

## Usage

### Prerequisites

- Python v3.11+
- Bun v1.3+
- Docker (or Podman)

### Installation

```sh
git clone https://github.com/rjindael/circus mysite && cd mysite
cp .env.example .env
pip install -r requirements-dev.txt
bun install
python circus.py key:generate

docker compose up -d db          # or point DB_* at your own postgres
python circus.py migrate --seed

bun run dev                      # vite, with HMR
python circus.py serve           # http://localhost:8000
```

Or run everything in containers:

```sh
docker compose -f compose.yaml -f compose.dev.yaml up    # dev, with code mounted + vite
docker compose up -d --build                             # production: gunicorn + worker + postgres
```

### Layout

```
app/
  config/        plain python modules, read with config("app.name")
  controllers/   classes or functions that take a request
  db/
    migrations/  up(schema) / down(schema)
    seeders/
  jobs/          @job functions for the queue
  models/
  ui/
    pages/       svelte page components, rendered with render("Name")
    layouts/
  routes.py
  schedule.py
srv/             the framework
```

### Routes and controllers

```python
from srv.http.router import router

router.get("/", home, name="home")
router.get("/plates/{plate:int}", (PlateController, "show"), name="plates.show")
router.resource("posts", PostController)

with router.group(prefix="/admin", middleware=["auth"], name="admin."):
    router.get("/", (AdminController, "index"), name="index")
```

Handler arguments annotated with a model are looked up for you (and 404 when missing):

```python
class PlateController:
    def show(self, request, plate: Plate):
        return render("Plates/Show", {"plate": plate}, title=plate.text)
```

Handlers can return a `Response`, a string (html), a dict/list/model (json) or `None` (204).

### Views

`render("Plates/Show", props)` renders `app/ui/pages/Plates/Show.svelte`. The first request gets a full HTML page with the props embedded. After that the client navigates over fetch and only swaps the page component, similar to Inertia.

```svelte
<script>
    import { Link, useForm, router } from "circus"

    let { plate, comments } = $props()
    const form = useForm({ body: "" })
</script>

<Link href="/plates">Back</Link>
<form onsubmit={e => { e.preventDefault(); form.post(`/plates/${plate.id}/comments`) }}>
    <textarea bind:value={form.data.body}></textarea>
    {#if form.errors.body}<p>{form.errors.body}</p>{/if}
</form>
```

- Links prefetch on hover
- Props can be callables (only evaluated when sent) or `lazy(...)` (only sent when asked for with `router.reload({ only: ["stats"] })`)
- `share(fn)` merges props into every page
- Pages may `export const layout = ...` (or `false`) to swap out the default layout

### Models

```python
from srv.db import Model, BelongsTo, HasMany

class Plate(Model):
    fillable = ["text", "state_code", "status"]
    casts = {"meta": "json"}
    soft_deletes = True

    state = BelongsTo("State", foreign_key="state_code", owner_key="code")
    votes = HasMany("Vote")

    def scope_denied(cls, q):
        return q.where("status", "denied")

Plate.denied().with_("state").where_search("search", "cat").latest().paginate(page, 24)
Plate.create(text="L8R G8R", state_code="CA")
plate.votes                      # lazy loaded
Plate.with_count("votes").get()  # votes_count
```

The query builder is usable on its own too: `table("plates").where(...).upsert(...)`. It has keyset `chunk()`, `estimate()` (planner row counts, for huge tables), jsonb containment, full text search and `COPY` bulk loading.

### Pagination

```python
def index(request):
    plates = request.paginate(Plate.denied().latest(), per_page=24)   # reads ?page= and ?per_page=
    return render("Plates/Index", {"plates": plates})
```

`request.paginate` also takes a plain list. The paginator serializes with `data`, `total`, `from`, `to`, `last_page` and a `pages` window (`[1, None, 8, 9, 10, None, 20]`). On the Svelte side:

```svelte
<script>
    import { Pagination } from "circus"
    let { plates } = $props()
</script>

<Pagination paginator={plates} />
<!-- a second list on the same page: its own query param, and reload only that prop -->
<Pagination paginator={comments} param="comments_page" only={["comments"]} preserveScroll />
```

Pass an `item` snippet to render the links yourself.

### Migrations

```python
def up(schema):
    schema.create_enum("plate_status", ["approved", "denied", "unknown"])
    with schema.create("plates") as t:
        t.id()
        t.citext("text").index()
        t.enum("status", "plate_status").default("unknown")
        t.jsonb("meta").default({})
        t.tsvector("search").generated("to_tsvector('simple', text)").gin()
        t.timestamps()
        t.index(["state_code", "status"], where="status = 'denied'")


def down(schema):
    schema.drop("plates")
```

### Jobs and scheduling

```python
from srv.queue import job

@job(queue="scrape", retries=3, backoff=60)
def scrape_state(code): ...

scrape_state.dispatch("CA")
```

```python
# app/schedule.py
scheduler.cron("0 4 * * *").dispatch(scrape_state, "CA")
```

Workers (`queue:work`) claim jobs with `FOR UPDATE SKIP LOCKED` and wait on `LISTEN/NOTIFY`, so they're idle when there's nothing to do.

### CLI

`python circus.py <command>`, like artisan:

| command | |
| --- | --- |
| `serve` | dev server, reloads on change |
| `routes` | list routes |
| `shell` | repl with models loaded |
| `migrate`, `migrate:rollback`, `migrate:fresh`, `migrate:status` | migrations (`--pretend` prints SQL) |
| `db:seed`, `db:psql` | |
| `make:model -m -c`, `make:migration`, `make:controller -r`, `make:page`, `make:job`, `make:seeder` | generators |
| `queue:work`, `queue:failed`, `queue:retry` | jobs |
| `schedule:run`, `schedule:list` | scheduler |
| `key:generate`, `cache:clear`, `session:gc`, `test` | |

Your own commands go in `app/commands.py`:

```python
from srv.cli import arg, command, out

@command("plates:count", "how many plates we have")
@arg("--state")
def plates_count(args):
    out(Plate.where("state_code", args.state).count())
```

### Accounts and sign ups

`REGISTRATION` in `.env` decides who can make an account:

| Value | Who can sign up |
| --- | --- |
| `open` (default) | anyone |
| `invite` | only with an invite code, or a member's referral link (`/invite`, turn off with `REFERRALS=false`) |
| `closed` | nobody through the site |

```sh
python circus.py users:create "Your Name" you@example.com     # make an account, asks for a password
python circus.py users:invite --uses 1 --days 7 --note "for sam"
python circus.py users:invites                                # what's been made and used
```

Invite codes are redeemed in the same transaction as the account is created, so a code can't be used more times than it allows.

### Security defaults

- Models are mass-assignment safe by default: nothing goes through `fill()`/`create()` unless it's in `fillable` (or you loosen `guarded`).
- `where(column, value)` always means equality, so user input can never turn into an operator.
- CSRF is checked on every non-GET request outside `session.csrf_except`.
- `X-Forwarded-For/Proto/Host` are ignored unless the request comes from an address in `TRUSTED_PROXIES`: your proxy's address, cidr ranges, or `private` for a proxy or tunnel on the same machine. `*` isn't accepted.
- Request bodies over `MAX_BODY` (1MB by default) get a 413, and `_method` is only read from small urlencoded forms.
- Debug pages never show when `APP_ENV=production`, whatever `APP_DEBUG` says.
- Passwords are always hashed on save (scrypt, N=2^14 r=8 p=5) and stored hashes with other parameters are refused, so nobody can sign up with a hash of their own choosing.
- Logins are rate limited per account as well as per address, IPv6 by /64. The CSRF token is replaced on login.
- The client router only fetches same-origin urls, follows off-site redirects as real navigations, and shows error pages in a sandboxed frame.
- `back()` and validation redirects only follow same-site referers.

### Testing

```sh
createdb circus_test   # or let docker do it
python circus.py test
```

`srv.testing.TestClient` drives the app without a server, keeps cookies and CSRF tokens between requests and can read page props straight out of responses.

## License

Circus is licensed under the [GNU Affero General Public License v3.0](https://github.com/rjindael/circus/blob/trunk/LICENSE.md). A copy of it has been included with Circus.
