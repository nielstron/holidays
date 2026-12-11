# Holidays in Switzerland

Static site (GitHub Pages) listing the public holidays of every Swiss canton and municipality, in English, German, French and Italian.
Search by municipality, postcode or street runs fully in the browser.

## Build

    python3 build.py

Generates `index.html`, one page per canton (`zh/`) and per municipality (`zh/zurich/`), and `search-index.json`. Years: current and next.

## Data

- `data/holidays.json`: holiday rules per canton (`rule`, `status` law/customary, optional `only` = BFS numbers). Drafted from the [OpenHolidays API](https://www.openholidaysapi.org/) (ODbL) with `tools/draft_from_openholidays.py`, then edited by hand.
- `data/plz.csv.zip`: swisstopo official postcode directory (municipalities, postcodes, localities).
- `data/boundaries.json`: municipal boundaries from swisstopo swissBOUNDARIES3D, simplified with `tools/boundaries.sh` (needs mapshaper).
- Street search: [local-street-db](https://github.com/nielstron/local-street-db) (OpenStreetMap, ODbL), vendored in `vendor/`.
