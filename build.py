"""Generates index.html and zurich/index.html. Run: python3 build.py"""
import datetime as d

WEEKDAYS = {
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    "de": ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"],
}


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
LAW = t("By law", "Gesetzlich")
CUSTOM = t("Customary", "Üblich")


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
        attr = "" if law else " data-customary"
        rows.append(f"    <tr{attr}><td>{dt}</td><td>{wd}</td><td>{t(en, de)}</td><td>{LAW if law else CUSTOM}</td></tr>")
    rows = "\n".join(rows)
    return f'''<h2 id="y{y}">{y}</h2>
<table border="1">
  <thead>
    <tr><th>{t("Date", "Datum")}</th><th>{t("Weekday", "Wochentag")}</th><th>{t("Holiday", "Feiertag")}</th><th>{t("Status", "Status")}</th></tr>
  </thead>
  <tbody>
{rows}
  </tbody>
</table>'''


zurich = page("Holidays in Zurich", "Feiertage in Zürich",
              f'<a href="../">&larr; {t("All cities", "Alle Städte")}</a>', f'''<h1>{t("Holidays in Zurich", "Feiertage in Zürich")}</h1>
<p>{t('The public holidays that apply in the city of Zurich, Switzerland. Holidays marked <em>By law</em> are the nine days the Canton of Zurich gives the same status as Sundays (Ruhetags- und Ladenöffnungsgesetz, LS 822.4, &sect; 1).',
      'Die Feiertage, die in der Stadt Zürich gelten. Als <em>Gesetzlich</em> markiert sind die neun Tage, die der Kanton Zürich den Sonntagen gleichstellt (Ruhetags- und Ladenöffnungsgesetz, LS 822.4, &sect; 1).')}</p>

<p><label><input type="checkbox" id="customary"> {t("Also show customary holidays (commonly given off, but not required by law)",
      "Auch übliche Feiertage anzeigen (oft arbeitsfrei, aber nicht gesetzlich vorgeschrieben)")}</label></p>

<p>{t("Jump to:", "Springe zu:")} <a href="#y2026">2026</a> | <a href="#y2027">2027</a></p>

{year_table(2026)}

{year_table(2027)}

<hr>
<p><small>{t("Source:", "Quelle:")} <a href="https://www.zh.ch/de/wirtschaft-arbeit/arbeitsbedingungen/arbeitsssicherheit-gesundheitsschutz/arbeits-ruhezeiten/feiertage.html">{t("Canton of Zurich, Feiertage", "Kanton Zürich, Feiertage")}</a>.
{t("Whether you get a customary holiday off depends on your employment contract.",
   "Ob ein üblicher Feiertag arbeitsfrei ist, hängt vom Arbeitsvertrag ab.")}</small></p>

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
<p>{t("Public holidays, city by city.", "Feiertage, Stadt für Stadt.")}</p>

<h2>{t("Cities", "Städte")}</h2>
<ul>
  <li><a href="zurich/">{t("Zurich, Switzerland", "Zürich, Schweiz")}</a></li>
</ul>
''') + end("")

open("zurich/index.html", "w").write(zurich)
open("index.html", "w").write(index)
