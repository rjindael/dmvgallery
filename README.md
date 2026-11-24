# DMV Gallery

American personalized license plate application viewer

The successor to [ca-dmv-bot](https://github.com/rjindael/ca-dmv-bot), scraping every public records release into a searchable site:

- Browse & search ~385k plates from 48 states plus DC, filtered by state, status, year, or what the applicant claimed it meant
- Plate pages with a 3D plate you can spin around, the applicant's explanation and the reviewer's notes (where the state kept them), lookalikes and the same plate in other states
- Public JSON API at `/api`

Built on [Circus](https://github.com/rjindael/circus), a new web framework (by me!) used for rapid prototyping websites like these 🎪

## Data

| State                                        | Years     | Plates |
| -------------------------------------------- | --------- | -----: |
| Alabama (individual cases)                   | 2020–2022 |      2 |
| Alaska                                       | 2016–2017 |    505 |
| Arizona                                      | 2014–2022 | 61,713 |
| Arkansas                                     | 2012      |  9,464 |
| California (with applicant & reviewer notes) | 2013–2017 | 40,636 |
| Colorado                                     | 2012–2023 | 30,191 |
| Connecticut                                  | 2021      |     77 |
| Delaware (individual cases)                  | 2021      |      1 |
| District of Columbia                         | 2012–2025 | 24,100 |
| Florida                                      | 2018–2022 |  1,389 |
| Georgia                                      | 2012      |  9,662 |
| Hawaii (individual cases)                    | 2006–2021 |      2 |
| Idaho                                        | 2025      |     52 |
| Illinois                                     | 2024      |    335 |
| Indiana                                      | 2022      |    722 |
| Iowa                                         | 2012      |  2,062 |
| Kansas                                       | 2012      |  1,112 |
| Kentucky                                     | 2024      |    225 |
| Louisiana                                    |           |  2,209 |
| Maine                                        | 2012      |  6,208 |
| Maryland                                     | 2014–2025 |  8,221 |
| Massachusetts                                | 2013–2022 | 35,667 |
| Michigan                                     | 2022–2025 | 46,527 |
| Minnesota                                    | 2016      |     39 |
| Missouri                                     | 2022–2023 |    963 |
| Montana                                      | 2014      |  4,139 |
| Nebraska                                     | 2023      |  7,931 |
| Nevada                                       | 2025      |    980 |
| New Hampshire                                | 2024      |    342 |
| New Jersey                                   | 2013      |  2,127 |
| New Mexico (individual cases)                | 2012–2016 |      3 |
| New York                                     | 2010–2022 | 12,059 |
| North Carolina                               | 2022      |  9,413 |
| North Dakota (individual cases)              | 2010–2012 |      7 |
| Ohio                                         | 2010–2024 |  3,721 |
| Oklahoma                                     | 2013      |    997 |
| Oregon                                       | 2013–2025 |    454 |
| Pennsylvania                                 | 2025      |  3,778 |
| Rhode Island                                 | 2020      |     28 |
| South Carolina (individual cases)            | 2018      |      8 |
| South Dakota                                 | 2023      |     46 |
| Tennessee                                    | 2025      |     20 |
| Texas                                        | 2012–2025 | 17,211 |
| Utah                                         | 2012      |    736 |
| Vermont                                      | 2012      | 22,102 |
| Virginia                                     | 2022      |  5,615 |
| Washington                                   | 2013–2025 |    112 |
| Wisconsin                                    | 2013–2022 | 10,721 |
| Wyoming (individual cases)                   | 2019      |     12 |

Most of it was pried loose by journalists, local newsrooms and [MuckRock](https://www.muckrock.com) users. Still missing: Mississippi and West Virginia, where nothing has ever been released or reported. Alabama, Delaware, Hawaii, New Mexico, South Carolina and Wyoming keep no list or won't release one, so those states only have individual cases from court records and news coverage, each checked against its source on every scrape. Minnesota, Tennessee, Idaho, South Dakota and Rhode Island only have partial lists. Drafted records requests for the gaps are in [`docs/records-requests`](docs/records-requests). Every source, with links to the original files, is listed on `/sources` and defined in [`app/scrapers/catalog.py`](app/scrapers/catalog.py).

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

With podman-compose, add `--force-recreate` when updating. It rebuilds the image but otherwise keeps the old containers running.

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

|                                                |                                    |
| ---------------------------------------------- | ---------------------------------- |
| `plates:sources`                               | list known sources                 |
| `plates:scrape [slugs…] [--force] [--queue]`   | download & import (all by default) |
| `plates:stats`                                 | quick totals                       |
| `queue:work --queue scrape,default --schedule` | run the worker + weekly re-scrape  |

Plus everything Circus ships with (`migrate`, `routes`, `shell`, ...).

### Tests

```sh
createdb dmvgallery_test
python circus.py test
```

## API

All `GET`, all JSON, CORS open.

- `/api/plates?q=&state=&status=&year=&story=1&sort=&page=&per_page=`
- `/api/plates/random?n=24&story=1`
- `/api/plates/{id}`
- `/api/check?q=L8RG8R`
- `/api/states`, `/api/stats`

## License

DMV Gallery is licensed under the [GNU Affero General Public License v3.0](https://github.com/rjindael/dmvgallery/blob/trunk/LICENSE.md). A copy of it has been included with DMV Gallery.

DMV Gallery uses the California license plate font and template from [ca-dmv-bot](https://github.com/rjindael/ca-dmv-bot), a project licensed under the MIT license. The font was made by Ethel ([@staralga](https://github.com/staralga)).

DMV Gallery uses the [License Plate](https://www.fontspace.com/license-plate-font-f3359) font by Dave Hansen, distributed as freeware, and the [Barlow Condensed](https://github.com/jpt/barlow), [Roboto](https://github.com/googlefonts/roboto-3-classic) and [IBM Plex Mono](https://github.com/IBM/plex) fonts, projects licensed under the SIL Open Font License (OFL).

The plate records are public records. Credit for obtaining them goes to the requesters listed on the [sources page](https://dmvgallery.rjindael.xyz/sources).
