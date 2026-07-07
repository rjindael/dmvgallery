# DMV Gallery

Every rejected vanity plate in America we could get our hands on 🚗

The big brother of [ca-dmv-bot](https://github.com/rjindael/ca-dmv-bot). Instead of posting California's rejected plate applications one at a time, DMV Gallery scrapes every public records release we know of, from every state that's handed one over, into one searchable site:

- **Browse & search** ~290k plates from 25 states by state, status, year, or what the applicant claimed it meant
- **Plate pages** with a 3D plate you can spin around, the applicant's explanation and the reviewer's notes (where the state kept them), lookalikes and the same plate in other states
- **You're the DMV**: read the application, approve or deny it, then find out what California actually did and how everyone else voted
- **Would my plate get rejected?** Checks your idea against every denied/banned list on file, including 0-for-O style lookalikes and banned words hiding inside it. Renders it in 3D in any state's style, and you can download the picture.
- **The Wall**: walk down an endless 3D hallway of plates
- **Stats**: per state, per year, what reviewers flag most, what gets rejected coast to coast
- **Public JSON API** at `/api`

Built on [Circus](https://github.com/rjindael/circus), with Postgres doing all the heavy lifting (search, trigram lookalikes, job queue, cache).

## Data

| State | What | Plates |
| --- | --- | --- |
| California | Review committee applications 2013, 2015–2017, with applicant meanings, reviewer comments & verdicts | ~40k |
| Arizona | Disapproved list (2022), prohibited list (2014) | ~62k |
| Massachusetts | Denied vanity plates 2013, 2018–2022 | ~36k |
| Michigan | Banned word file (2022) | ~19k |
| Wisconsin | Objectionable list, 2013/2021/2022 decisions, recalled plates | ~11k |
| New York | Rejected 2010–2014, the "Red Guide", special reservations, pulled plates 2017–2021 | ~10k |
| North Carolina, Texas, Virginia, Maryland, Montana, Louisiana, New Jersey, Florida, Connecticut, Oregon, Washington | denied/banned lists of various vintages | ~38k |
| Arkansas, DC, Georgia, Iowa, Kansas, Maine, Oklahoma, Vermont | 2012 banned lists from [Government Attic](https://www.governmentattic.org/docs/StateDMV-ForbidPlates.html), scanned and OCR'd | ~76k |

Most of it was pried loose by journalists and [MuckRock](https://www.muckrock.com) users. Every source, with links to the original files, is listed on `/sources` and defined in [`app/scrapers/catalog.py`](app/scrapers/catalog.py).

### Adding a source

Write a parser in `app/scrapers/catalog.py`:

```python
@source(
    slug="xx-2024",
    state="XX",
    title="Rejected plates, 2024",
    urls=["https://cdn.muckrock.com/foia_files/....xlsx"],
    format="xlsx",
    provenance="MuckRock request #123456",
    years=(2024, 2024),
)
def xx_2024(files):
    for name, data in files:
        yield from one_column(read_sheet(data, name), skip=1, status="denied", year=2024)
```

then `python circus.py plates:scrape xx-2024`. Imports are keyed by a fingerprint, so re-running is safe: unchanged plates keep their ids (and their votes and favorites), and nothing gets re-imported unless the file or the parser changed.

## Running it

### Docker

```sh
cp .env.example .env
python3 -c "import secrets,base64;print('APP_KEY=base64:'+base64.b64encode(secrets.token_bytes(32)).decode())" >> .env
docker compose up -d --build
```

That's postgres, the web server (gunicorn) and a worker. On first boot the worker notices it has never scraped and queues every source, so give it a few minutes and the site fills up. Watch it with `docker compose logs -f worker`.

### Locally

```sh
cp .env.example .env
pip install -r requirements-dev.txt
bun install
python circus.py key:generate
docker compose up -d db

python circus.py migrate
python circus.py plates:scrape        # downloads everything, ~1 minute
bun run dev & python circus.py serve
```

### Commands

| | |
| --- | --- |
| `plates:sources` | list known sources |
| `plates:scrape [slugs…] [--force] [--queue]` | download & import (all by default) |
| `plates:stats` | quick totals |
| `queue:work --queue scrape,default --schedule` | run the worker + weekly re-scrape |

Plus everything Circus ships with (`migrate`, `routes`, `shell`, ...).

### Tests

```sh
createdb dmvgallery_test
python circus.py test
```

## API

All `GET`, all JSON, CORS open. Be nice.

- `/api/plates?q=&state=&status=&year=&story=1&sort=&page=&per_page=`
- `/api/plates/random?n=24&story=1`
- `/api/plates/{id}`
- `/api/check?q=L8RG8R`
- `/api/states`, `/api/stats`

## License

AGPL-3.0, same as Circus. The plate data is public record; credit for obtaining it goes to the requesters listed on the sources page.
