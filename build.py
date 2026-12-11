"""Generates index.html and zurich/index.html. Run: python3 build.py"""
import datetime as d

WEEKDAYS = {
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    "de": ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"],
}


MONTHS = {
    "en": ["January", "February", "March", "April", "May", "June", "July",
           "August", "September", "October", "November", "December"],
    "de": ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli",
           "August", "September", "Oktober", "November", "Dezember"],
}


def fmt_date(dt):
    return t(f"{dt.day} {MONTHS['en'][dt.month - 1]} {dt.year}",
             f"{dt.day}. {MONTHS['de'][dt.month - 1]} {dt.year}")


def t(en, de):
    """Text in both languages; JS shows one. Without JS, English is shown."""
    return f'<span data-l="en">{en}</span><span data-l="de" hidden>{de}</span>'


def page(title_en, title_de, top_left, body):
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title data-en="{title_en}" data-de="{title_de}">{title_en}</title>
</head>
<body>
<table width="100%">
  <tr>
    <td>{top_left}</td>
    <td align="right"><select id="lang" aria-label="Language"><option value="en">English</option><option value="de">Deutsch</option></select></td>
  </tr>
</table>

{body}
'''


def end(prefix):
    return f'''<script src="{prefix}lang.js"></script>
</body>
</html>
'''


# ---- Zurich ----
CUSTOM_COLOR = "#ddeeff"  # row tint for customary (not by law) holidays


def easter(y):
    return {2026: d.date(2026, 4, 5), 2027: d.date(2027, 3, 28)}[y]


# (English, German, by law?, date function)
ZURICH = [
    ("New Year's Day", "Neujahrstag", True, lambda y: d.date(y, 1, 1)),
    ("Berchtold's Day", "Berchtoldstag", False, lambda y: d.date(y, 1, 2)),
    ("Good Friday", "Karfreitag", True, lambda y: easter(y) - d.timedelta(2)),
    ("Easter Monday", "Ostermontag", True, lambda y: easter(y) + d.timedelta(1)),
    ("Sechseläuten (afternoon)", "Sechseläuten (Nachmittag)", False,
     lambda y: {2026: d.date(2026, 4, 20), 2027: d.date(2027, 4, 19)}[y]),
    ("Labour Day", "Tag der Arbeit", True, lambda y: d.date(y, 5, 1)),
    ("Ascension Day", "Auffahrt", True, lambda y: easter(y) + d.timedelta(39)),
    ("Whit Monday", "Pfingstmontag", True, lambda y: easter(y) + d.timedelta(50)),
    ("Swiss National Day", "Bundesfeiertag", True, lambda y: d.date(y, 8, 1)),
    ("Knabenschiessen (afternoon)", "Knabenschiessen (Nachmittag)", False,
     lambda y: {2026: d.date(2026, 9, 14), 2027: d.date(2027, 9, 13)}[y]),
    ("Christmas Day", "Weihnachtstag", True, lambda y: d.date(y, 12, 25)),
    ("St. Stephen's Day", "Stephanstag", True, lambda y: d.date(y, 12, 26)),
]


def year_table(y):
    rows = []
    for en, de, law, f in ZURICH:
        dt = f(y)
        wd = t(WEEKDAYS["en"][dt.weekday()], WEEKDAYS["de"][dt.weekday()])
        attr = "" if law else f' data-customary bgcolor="{CUSTOM_COLOR}"'
        rows.append(f"    <tr{attr}><td>{fmt_date(dt)}</td><td>{wd}</td><td>{t(en, de)}</td></tr>")
    rows = "\n".join(rows)
    return f'''<h2 id="y{y}">{y}</h2>
<table cellpadding="8" cellspacing="0" frame="void" rules="groups">
  <thead>
    <tr><th align="left">{t("Date", "Datum")}</th><th align="left">{t("Weekday", "Wochentag")}</th><th align="left">{t("Holiday", "Feiertag")}</th></tr>
  </thead>
  <tbody>
{rows}
  </tbody>
</table>'''


zurich = page("Holidays in Zurich", "Feiertage in Zürich",
              f'<a href="../">&larr; {t("All cities", "Alle Städte")}</a>', f'''<h1>{t("Holidays in Zurich", "Feiertage in Zürich")}</h1>
<table cellpadding="4" cellspacing="0"><tr bgcolor="{CUSTOM_COLOR}"><td><label><input type="checkbox" id="customary"> {t("Show customary holidays", "Übliche Feiertage anzeigen")}</label></td></tr></table>

{year_table(2026)}

{year_table(2027)}

<hr>
<p><small>{t("Source:", "Quelle:")} <a href="https://www.zh.ch/de/wirtschaft-arbeit/arbeitsbedingungen/arbeitsssicherheit-gesundheitsschutz/arbeits-ruhezeiten/feiertage.html">{t("Canton of Zurich", "Kanton Zürich")}</a></small></p>

<script>
var box = document.getElementById("customary");
function update() {{
  var rows = document.querySelectorAll("tr[data-customary]");
  for (var i = 0; i < rows.length; i++) rows[i].hidden = !box.checked;
}}
box.addEventListener("change", update);
update();
</script>
''') + end("../")

index = page("City Holidays", "Feiertage nach Stadt", "", f'''<h1>{t("City Holidays", "Feiertage nach Stadt")}</h1>
<ul>
  <li><a href="zurich/">{t("Zurich, Switzerland", "Zürich, Schweiz")}</a></li>
</ul>
''') + end("")

open("zurich/index.html", "w").write(zurich)
open("index.html", "w").write(index)
