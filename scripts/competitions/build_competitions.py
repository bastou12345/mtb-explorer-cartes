#!/usr/bin/env python3
"""Calendrier des compétitions OFFICIELLES (onglet Team de l'appli MTB Explorer, demande de seb 11/12/2026).

Une seule liste, filtrable par discipline et par niveau : régional, France, Europe, monde.
- Régional / France (et les épreuves internationales organisées en France, ex. coupe d'Europe BMX) : repris du
  calendrier fédéral FFC déjà relu chaque lundi (calendrier/events.json, source « FFC ») : aucune double lecture,
  aucun doublon avec l'onglet Calendrier (même identifiant « ffc-… »).
- Europe / monde hors calendrier FFC : liste tenue à la main, sourcée (scripts/competitions/internationales.json).
- Lien avec les grands événements (grands-evenements/evenements.json) : champ grandId, pour ne pas afficher deux fois
  le même événement (même jour et même département = même événement).
Aucune donnée inventée : un événement sans date officielle garde datesConfirmees=false et son mois annoncé.

Usage : python3 scripts/competitions/build_competitions.py [--today AAAA-MM-JJ]
"""
import json, os, re, sys, datetime, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = lambda *a: os.path.join(ROOT, *a)

NIVEAUX = [
    {"id": "region", "label": "Régional", "labelEn": "Regional"},
    {"id": "france", "label": "France", "labelEn": "France"},
    {"id": "europe", "label": "Europe", "labelEn": "Europe"},
    {"id": "monde", "label": "Monde", "labelEn": "World"},
]
DISCIPLINES = [
    {"id": "bmx", "label": "BMX Race"}, {"id": "freestyle", "label": "BMX Freestyle"},
    {"id": "pumptrack", "label": "Pumptrack"}, {"id": "descente", "label": "Descente"},
    {"id": "enduro", "label": "Enduro"}, {"id": "xc", "label": "Cross-country"}, {"id": "vttae", "label": "VTTAE"},
]


def norm(s):
    s = unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode().upper()
    return re.sub(r"\s+", " ", s)


def niveau_ffc(e):
    t = norm(e.get("title"))
    if re.search(r"\bEUROPE\b|\bUEC\b|EUROPEEN", t):
        return "europe"
    if re.search(r"\bDU MONDE\b|WORLD CUP|WORLD CHAMP", t):
        return "monde"
    lvl = norm(e.get("level"))
    if lvl in ("NATIONAL", "INTERNATIONAL"):
        return "france"
    return "region"


def type_of(title):
    t = norm(title)
    if "CHAMPIONNAT" in t:
        return "championnat"
    if re.search(r"\bCOUPE\b|\bCHALLENGE\b|\bTROPHEE\b|\bCUP\b", t):
        return "coupe"
    return "course"


def from_ffc(e):
    t = e.get("title") or ""
    disc = [e.get("cat")] if e.get("cat") else []
    if re.search(r"VTTAE|\bVAE\b|E-?BIKE|E-?MTB|E-?ENDURO", norm(t)):
        disc.append("vttae")
    out = {
        "id": e["id"], "nom": t.strip(), "niveau": niveau_ffc(e), "type": type_of(t), "disciplines": disc,
        "debut": e.get("start") or "", "fin": e.get("end") or e.get("start") or "", "datesConfirmees": True,
        "lieu": e.get("deptName") or "", "pays": "France", "region": e.get("region") or "", "dep": e.get("dept") or "",
        "site": e.get("url") or "", "inscription": e.get("register") or e.get("url") or "", "source": "FFC",
        "origine": "ffc",
    }
    if norm(e.get("level")) == "INTERNATIONAL":
        out["uci"] = True  # épreuve inscrite au calendrier international (classe UCI) mais courue en France
    if e.get("organizer"):
        out["organisateur"] = e["organizer"]
    if e.get("lat") is not None and e.get("lng") is not None:
        out["lat"], out["lon"] = e["lat"], e["lng"]
    return out


def start_of(c):
    return c.get("debut") or ((c.get("mois") or "") + "-01")


def end_of(c):
    if c.get("fin"):
        return c["fin"]
    if c.get("debut"):
        return c["debut"]
    y, m = map(int, c["mois"].split("-"))
    nxt = datetime.date(y + (m == 12), m % 12 + 1, 1)
    return (nxt - datetime.timedelta(days=1)).isoformat()


def main():
    today = datetime.date.today().isoformat()
    if "--today" in sys.argv:
        today = sys.argv[sys.argv.index("--today") + 1]
    cal = json.load(open(P("calendrier", "events.json"), encoding="utf-8"))
    intl = json.load(open(P("scripts", "competitions", "internationales.json"), encoding="utf-8"))
    try:
        grands = json.load(open(P("grands-evenements", "evenements.json"), encoding="utf-8"))["evenements"]
    except Exception:
        grands = []

    comps = []
    for c in intl["competitions"]:
        c = dict(c, origine="liste")
        if not c.get("mois"):
            c["mois"] = start_of(c)[:7]
        comps.append(c)
    # même jour + même département qu'une épreuve de la liste = même épreuve (la liste a déjà son lien officiel)
    seen = {(c.get("debut"), c.get("dep")) for c in comps if c.get("debut") and c.get("dep")}
    for e in cal.get("events", []):
        if e.get("source") != "FFC":
            continue
        c = from_ffc(e)
        if not c["debut"] or (c["debut"], c["dep"]) in seen:
            continue
        c["mois"] = c["debut"][:7]
        comps.append(c)
    for c in comps:
        if c.get("grandId"):
            continue
        for g in grands:
            if g.get("debut") and g.get("debut") == c.get("debut") and g.get("dep") and g.get("dep") == c.get("dep"):
                c["grandId"] = g["id"]
                break
    comps = [c for c in comps if end_of(c) >= today]
    order = {n["id"]: i for i, n in enumerate(NIVEAUX)}
    comps.sort(key=lambda c: (start_of(c), -order.get(c["niveau"], 0), c["nom"]))
    out = {
        "maj": today,
        "note": "Compétitions officielles (FFC, UCI, UEC). Régional/France : calendrier FFC relu chaque lundi. "
                "Europe/monde : scripts/competitions/internationales.json (sourcé). Généré par "
                "scripts/competitions/build_competitions.py, ne pas modifier à la main.",
        "niveaux": NIVEAUX, "disciplines": DISCIPLINES, "competitions": comps,
    }
    os.makedirs(P("competitions"), exist_ok=True)
    with open(P("competitions", "officielles.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    from collections import Counter
    print(len(comps), "compétitions", dict(Counter(c["niveau"] for c in comps)))


if __name__ == "__main__":
    main()
