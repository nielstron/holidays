"""One-off: turn OpenHolidays CH data into a draft data/holidays.json (rules + BFS scopes)."""
import json, csv, re, sys, unicodedata, collections
src, out = sys.argv[1], sys.argv[2]
sub = json.load(open(f"{src}/sub.json")); ph = json.load(open(f"{src}/ph.json"))
rows = list(csv.DictReader(open(f"{src}/agv.csv", encoding="utf-8-sig")))
cur = {(r["Level"], r["HistoricalCode"]): r for r in rows if not r["ValidTo"]}
def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"^(bezirk|district|distretto|verwaltungskreis|wahlkreis|region|regione|arrondissement administratif|amt|kreis)( de la| de l'| de| du| des| di| della| del)?\s+", "", s)
    return re.sub(r"[^a-z0-9]", "", s)
# BFS municipalities with canton and district
munis = {}
for r in rows:
    if r["Level"] == "3" and not r["ValidTo"] and not r["Radiation"]:
        if int(r["Parent"]) <= 26: d, ct = None, cur[("1", r["Parent"])]["ShortName"]
        else: d = cur[("2", r["Parent"])]; ct = cur[("1", d["Parent"])]["ShortName"]
        munis[int(r["BfsCode"])] = dict(name=r["Name"], ct=ct, dist=norm(d["Name"]) if d else None)
# OH code -> set of BFS
node = {}
def walk(x, ct):
    node[x["code"]] = x; [walk(c, ct) for c in x.get("children", [])]
for k in sub: walk(k, k["shortName"])
def expand(code):
    x = node[code]; ct = code.split("-")[1]; cat = x["category"][0]["text"].lower(); n = norm(x["name"][0]["text"])
    if cat in ("gemeinde", "commune", "comune", "vischnanca"):
        hit = [b for b, m in munis.items() if m["ct"] == ct and norm(m["name"]) == n]
        if not hit: hit = [b for b, m in munis.items() if m["ct"] == ct and norm(re.sub(r"\s*\(..\)$", "", m["name"])) == n]
        if len(hit) != 1: print("WARN muni", code, x["name"][0]["text"], hit, file=sys.stderr)
        return set(hit)
    hit = {b for b, m in munis.items() if m["ct"] == ct and m["dist"] == n}
    if not hit:  # fall back to OH children
        hit = set().union(*[expand(c["code"]) for c in x.get("children", [])]) if x.get("children") else set()
        print("WARN district via children", code, x["name"][0]["text"], len(hit), file=sys.stderr)
    return hit
RULES = {"Neujahrstag": "01-01", "Berchtoldstag": "01-02", "Dreikönigstag": "01-06", "Antoniustag": "01-17",
 "Meinradstag": "01-21", "Mariä Lichtmess": "02-02", "Agathatag": "02-05", "Jahrestag der Ausrufung der Republik": "03-01",
 "Josephstag": "03-19", "Heiliger Benedikt": "03-21", "Karfreitag": "easter-2", "Ostermontag": "easter+1",
 "Näfelser Fahrt": "naefelser_fahrt", "Sechseläuten": "sechselaeuten", "Heiliger Sigismund": "05-01", "Tag der Arbeit": "05-01",
 "Auffahrt": "easter+39", "Pfingstmontag": "easter+50", "Fronleichnam": "easter+60", "Fest der Unabhängigkeit": "06-23",
 "Peter und Paul": "06-29", "Bundesfeiertag": "08-01", "Mariä Himmelfahrt": "08-15", "Genfer Bettag": "jeune_genevois",
 "Engelweihe": "09-14", "Knabenschiessen": "knabenschiessen", "Bettagsmontag": "lundi_du_jeune",
 "Mauritiustag": "09-22", "Bruder-Klausen-Fest": "09-25", "Gallustag": "10-16", "Allerheiligen": "11-01",
 "Martinstag": "11-11", "Mariä Empfängnis": "12-08", "Weihnachten": "12-25", "Stephanstag": "12-26",
 "Wiederherstellung der Republik": "12-31", "Eidgenössischer Dank-, Buss- und Bettag": None}
cantons = sorted(k["shortName"] for k in sub)
data = {ct: {"name": {}, "sources": [], "holidays": {}} for ct in cantons}
for k in sub:
    data[k["shortName"]]["name"] = {n["language"].lower(): n["text"] for n in k["name"]}
for h in ph:
    if not h["startDate"].startswith("2027"): continue  # 2027 avoids the 2026 Lundi du Jeune date error
    names = {n["language"].lower(): n["text"] for n in h["name"]}
    rule = RULES[names["de"]]
    if rule is None: continue
    status = "law" if h["type"] == "Public" else "customary"
    subs = [s["code"] for s in h.get("subdivisions", [])]
    for ct in cantons:
        if h.get("nationwide") or f"CH-{ct}" in subs: scope = None
        else:
            loc = [c for c in subs if c.startswith(f"CH-{ct}-")]
            if not loc: continue
            scope = set().union(*[expand(c) for c in loc])
        key = (names["de"], status)
        e = data[ct]["holidays"].setdefault("|".join(key), {"name": names, "rule": rule, "status": status, "only": set() if scope is not None else None})
        if scope is None: e["only"] = None
        elif e["only"] is not None: e["only"] |= scope
for ct in cantons:
    hs = []
    for e in data[ct]["holidays"].values():
        if e["only"] is not None: e["only"] = {str(b): munis[b]["name"] for b in sorted(e["only"])}
        else: del e["only"]
        hs.append(e)
    data[ct]["holidays"] = hs
json.dump({"cantons": data}, open(out, "w"), ensure_ascii=False, indent=1)
print("written", out, sum(len(c["holidays"]) for c in data.values()), "canton-holiday entries")
