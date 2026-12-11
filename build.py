"""Generates the static site: index, one page per canton and one per municipality.

Run: python3 build.py
Inputs:  data/holidays.json      holiday rules per canton (curated)
         data/plz.csv.zip        swisstopo postcode directory (municipalities, postcodes, localities)
         data/boundaries.json    simplified municipal boundaries (tools/boundaries.sh)
"""
import csv
import datetime as d
import html
import io
import json
import re
import shutil
import unicodedata
import zipfile
from pathlib import Path

ROOT = Path(__file__).parent
LANGS = ["en", "de", "fr", "it"]
TODAY = d.date.today()
YEARS = [TODAY.year, TODAY.year + 1]
TINT = "#ddeeff"  # row tint for customary (not by law) holidays

UI = {
    "site": {"en": "Holidays in Switzerland", "de": "Feiertage in der Schweiz", "fr": "Jours fériés en Suisse", "it": "Giorni festivi in Svizzera"},
    "switzerland": {"en": "Switzerland", "de": "Schweiz", "fr": "Suisse", "it": "Svizzera"},
    "holidays_in": {"en": "Holidays in {}", "de": "Feiertage in {}", "fr": "Jours fériés à {}", "it": "Giorni festivi a {}"},
    "canton_of": {"en": "Canton of {}", "de": "Kanton {}", "fr": "Canton de {}", "it": "Cantone {}"},
    "cantons": {"en": "Cantons", "de": "Kantone", "fr": "Cantons", "it": "Cantoni"},
    "municipalities": {"en": "Municipalities", "de": "Gemeinden", "fr": "Communes", "it": "Comuni"},
    "search": {"en": "Municipality, postcode or street", "de": "Gemeinde, PLZ oder Strasse", "fr": "Commune, NPA ou rue", "it": "Comune, NPA o via"},
    "customary": {"en": "Show customary holidays", "de": "Übliche Feiertage anzeigen", "fr": "Afficher les jours fériés usuels", "it": "Mostra i giorni festivi usuali"},
    "local": {"en": "Some municipalities have additional holidays.", "de": "Einige Gemeinden haben zusätzliche Feiertage.",
              "fr": "Certaines communes ont des jours fériés supplémentaires.", "it": "Alcuni comuni hanno giorni festivi supplementari."},
    "date": {"en": "Date", "de": "Datum", "fr": "Date", "it": "Data"},
    "weekday": {"en": "Weekday", "de": "Wochentag", "fr": "Jour", "it": "Giorno"},
    "holiday": {"en": "Holiday", "de": "Feiertag", "fr": "Jour férié", "it": "Festività"},
    "data": {"en": "Data:", "de": "Daten:", "fr": "Données :", "it": "Dati:"},
}


def t(texts, fmt=None):
    """Text in all languages; site.js shows one. Without JS, English is shown."""
    out = []
    for l in LANGS:
        s = texts[l] if fmt is None else texts[l].format(fmt[l] if isinstance(fmt, dict) else fmt)
        out.append(f'<span data-l="{l}"{"" if l == "en" else " hidden"}>{s}</span>')
    return "".join(out)


def attrs(name, texts):
    """Per-language attribute values, e.g. a placeholder, switched by site.js."""
    return " ".join(f'data-{name}-{l}="{html.escape(texts[l])}"' for l in LANGS) + f' {name}="{html.escape(texts["en"])}"'


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


# ---- date rules ----

def easter(y):
    a, b, c = y % 19, y // 100, y % 100
    dd, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - dd - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return d.date(y, month, day + 1)


def nth_weekday(y, month, weekday, n):
    first = d.date(y, month, 1)
    return first + d.timedelta((weekday - first.weekday()) % 7 + 7 * (n - 1))


def naefelser_fahrt(y):
    # First Thursday of April; if it falls in Holy Week, the Thursday after Easter.
    day = nth_weekday(y, 4, 3, 1)
    return easter(y) + d.timedelta(4) if easter(y) - d.timedelta(7) < day < easter(y) else day


def sechselaeuten(y):
    # Third Monday of April; moved one week if that is Easter Monday.
    day = nth_weekday(y, 4, 0, 3)
    return day + d.timedelta(7) if day == easter(y) + d.timedelta(1) else day


NAMED = {
    "naefelser_fahrt": naefelser_fahrt,
    "sechselaeuten": sechselaeuten,
    "knabenschiessen": lambda y: nth_weekday(y, 9, 6, 2) + d.timedelta(1),  # Monday after 2nd Sunday of September
    "jeune_genevois": lambda y: nth_weekday(y, 9, 6, 1) + d.timedelta(4),  # Thursday after 1st Sunday of September
    "lundi_du_jeune": lambda y: nth_weekday(y, 9, 6, 3) + d.timedelta(1),  # Monday after 3rd Sunday of September
}


def date_of(rule, y):
    if rule in NAMED:
        return NAMED[rule](y)
    m = re.fullmatch(r"easter([+-]\d+)", rule)
    if m:
        return easter(y) + d.timedelta(int(m.group(1)))
    mm, dd = map(int, rule.split("-"))
    return d.date(y, mm, dd)


# ---- data ----

def load():
    hol = json.load(open(ROOT / "data/holidays.json"))["cantons"]
    bounds = json.load(open(ROOT / "data/boundaries.json"))
    z = zipfile.ZipFile(ROOT / "data/plz.csv.zip")
    name = next(n for n in z.namelist() if n.endswith(".csv"))
    rows = list(csv.DictReader(io.TextIOWrapper(z.open(name), "utf-8-sig"), delimiter=";"))
    munis, places = {}, set()
    for r in rows:
        bfs, ct = r["BFS-Nr"], r["Kantonskürzel"]
        if ct not in hol or bfs not in bounds:
            continue
        munis[bfs] = {"name": r["Gemeindename"], "ct": ct}
        places.add((r["PLZ4"], r["Ortschaftsname"], bfs))
    for m in munis.values():
        m["url"] = f"{m['ct'].lower()}/{slug(m['name'])}/"
    return hol, munis, sorted(places)


def holidays_for(hol, ct, bfs=None):
    """Holidays of a canton; with bfs, including local ones, else only canton-wide ones."""
    out = []
    for h in hol[ct]["holidays"]:
        only = h.get("only")
        if only is not None and (bfs is None or bfs not in only):
            continue
        out.append(h)
    return out


# ---- html ----

def page(title, crumbs, body, prefix, scripts=()):
    title_attrs = " ".join(f'data-title-{l}="{html.escape(title[l])}"' for l in LANGS)
    js = "".join(f'<script src="{prefix}{s}"></script>\n' for s in ("site.js", *scripts))
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title {title_attrs}>{html.escape(title["en"])}</title>
</head>
<body>
<table width="100%">
  <tr>
    <td>{crumbs}</td>
    <td align="right"><select id="lang" aria-label="Language"><option value="en">English</option><option value="de">Deutsch</option><option value="fr">Français</option><option value="it">Italiano</option></select></td>
  </tr>
</table>

{body}

<hr>
<p><small>{t(UI["data"])} <a href="https://www.openholidaysapi.org/">OpenHolidays</a> (ODbL), <a href="https://www.swisstopo.admin.ch/">swisstopo</a>, <a href="https://github.com/nielstron/local-street-db">local-street-db</a> (OpenStreetMap, ODbL)</small></p>
{js}</body>
</html>
'''


def year_table(hs, y):
    rows = []
    for h in sorted(hs, key=lambda h: date_of(h["rule"], y)):
        dt = date_of(h["rule"], y)
        attr = "" if h["status"] == "law" else f' data-customary bgcolor="{TINT}"'
        rows.append(f'    <tr{attr}><td nowrap data-date="{dt}">{dt}</td><td nowrap data-weekday="{dt}">{dt:%A}</td><td>{t(h["name"])}</td></tr>')
    rows = "\n".join(rows)
    return f'''<h2>{y}</h2>
<table cellpadding="8" cellspacing="0" frame="void" rules="groups">
  <thead>
    <tr><th align="left">{t(UI["date"])}</th><th align="left">{t(UI["weekday"])}</th><th align="left">{t(UI["holiday"])}</th></tr>
  </thead>
  <tbody>
{rows}
  </tbody>
</table>'''


def side_by_side(blocks, gap=48):
    """Blocks float left (HTML align attribute): side by side when they fit, stacked otherwise."""
    cells = "".join(f'<table align="left" cellpadding="0" cellspacing="0"><tr><td valign="top">{b}</td><td width="{gap}"></td></tr></table>\n' for b in blocks)
    return cells + '<br clear="all">'


def columns(items, per_column=30):
    chunks = [items[i:i + per_column] for i in range(0, len(items), per_column)]
    return side_by_side(["<ul>\n" + "\n".join(c) + "\n</ul>" for c in chunks], gap=16)


def holiday_tables(hs):
    toggle = f'<table cellpadding="4" cellspacing="0"><tr bgcolor="{TINT}"><td><label><input type="checkbox" id="customary"> {t(UI["customary"])}</label></td></tr></table>\n\n'
    return toggle + "\n" + side_by_side([year_table(hs, y) for y in YEARS])


def main():
    hol, munis, places = load()
    for p in ROOT.iterdir():  # remove previously generated pages
        if p.is_dir() and (p.name.upper() in hol or p.name == "zurich"):
            shutil.rmtree(p)

    ch = UI["switzerland"]
    by_ct = {}
    for bfs, m in munis.items():
        by_ct.setdefault(m["ct"], []).append((bfs, m))

    for ct, c in hol.items():
        cname = c["name"]
        ct_title = {l: UI["canton_of"][l].format(cname[l]) for l in LANGS}
        members = sorted(by_ct.get(ct, []), key=lambda x: slug(x[1]["name"]))
        # municipality pages
        for bfs, m in members:
            hs = holidays_for(hol, ct, bfs)
            title = {l: UI["holidays_in"][l].format(m["name"]) for l in LANGS}
            crumbs = f'<a href="../../">{t(ch)}</a> &rsaquo; <a href="../">{t(cname)}</a>'
            body = f'<h1>{t(UI["holidays_in"], m["name"])}</h1>\n\n{holiday_tables(hs)}'
            out = ROOT / m["url"] / "index.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(page(title, crumbs, body, "../../"))
        # canton page
        hs = holidays_for(hol, ct)
        local = any("only" in h for h in c["holidays"])
        items = [f'  <li><a href="{slug(m["name"])}/">{html.escape(m["name"])}</a></li>' for _, m in members]
        body = (f'<h1>{t(UI["canton_of"], cname)}</h1>\n\n'
                + (f'<p>{t(UI["local"])}</p>\n\n' if local else "")
                + holiday_tables(hs)
                + f'\n\n<h2>{t(UI["municipalities"])}</h2>\n{columns(items)}')
        (ROOT / ct.lower()).mkdir(exist_ok=True)
        (ROOT / ct.lower() / "index.html").write_text(page(ct_title, f'<a href="../">{t(ch)}</a>', body, "../"))

    # home page
    cantons = sorted(hol, key=lambda ct: slug(hol[ct]["name"]["en"]))
    items = "\n".join(f'  <li><a href="{ct.lower()}/">{t(hol[ct]["name"])}</a></li>' for ct in cantons)
    body = f'''<h1>{t(UI["site"])}</h1>

<p><input type="search" id="q" size="40" autocomplete="off" {attrs("placeholder", UI["search"])}></p>
<ul id="results"></ul>

<h2>{t(UI["cantons"])}</h2>
<ul>
{items}
</ul>'''
    (ROOT / "index.html").write_text(page(UI["site"], "", body, "", ("vendor/pako.min.js", "vendor/street-lookup.js", "search.js")))

    # search index: municipalities and postcode localities
    index = {
        "m": {bfs: [m["name"], m["ct"], m["url"]] for bfs, m in munis.items()},
        "p": [[plz, name, bfs] for plz, name, bfs in places],
    }
    (ROOT / "search-index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")))

    # old URL of the first version
    (ROOT / "zurich").mkdir()
    (ROOT / "zurich/index.html").write_text('<!DOCTYPE html>\n<meta charset="utf-8">\n<meta http-equiv="refresh" content="0; url=../zh/zurich/">\n<a href="../zh/zurich/">zh/zurich/</a>\n')
    print(f"{len(munis)} municipality pages, {len(hol)} canton pages, years {YEARS}")


if __name__ == "__main__":
    main()
