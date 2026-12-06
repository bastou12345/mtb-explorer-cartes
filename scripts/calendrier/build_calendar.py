#!/usr/bin/env python3
"""Calendrier des événements vélo (BMX, pump track, enduro, descente / bike park, XC, randos VTT).

Aucune donnée inventée : chaque événement vient d'une source publique et garde son lien.
Sources :
- FFC, calendrier fédéral officiel (competitions.ffc.fr) : BMX Race, BMX Freestyle, Pump Track,
  VTT Descente, VTT Enduro, VTT Cross-country, sur 12 mois, par tranches de 14 jours.
- Ikinoa Sport (sport.ikinoa.com/fr/agenda/vtt) : randos et courses VTT publiées par les organisateurs,
  avec leur affiche.
- Engage-sports (engage-sports.com), plateforme d'inscription : disciplines VTT et VTT-Enduro,
  avec l'affiche de la manifestation quand l'organisateur en a mis une.
- Vélo en France (veloenfrance.fr, FFVélo) : agenda des randonnées organisées par les clubs FFVélo,
  gardées seulement si elles ont un parcours VTT (parcours, tarifs, lien d'inscription, flyer du club).
- VTTrando.fr : randos, courses et enduros amateurs publiés par les clubs, avec leur affiche.
- Vetete.com : événements VTT référencés par leurs organisateurs (randos, chronos, enduro, descente), lus
  depuis le sitemap public, une fiche par seconde ; les fiches inchangées sont reprises du fichier précédent.

Si une source ne répond pas, ses événements déjà publiés sont gardés (le fichier n'est jamais vidé).
--full (passage mensuel) : relit toutes les fiches sans cache.

Affiche : seulement l'image fournie par la source, et seulement si l'adresse répond bien avec une image.
Sinon l'événement est gardé sans affiche (jamais d'image fabriquée).

Sortie : src/data/calendrier.json (embarqué dans l'appli) et dist-calendrier/events.json (copie à publier).
Usage : python3 scripts/calendrier/build_calendar.py [--days 365] [--full] [--debug] [--out calendrier/events.json]
"""
import datetime as dt
import html
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
HERE = Path(__file__).resolve().parent
OUT = ROOT / "src" / "data" / "calendrier.json"
DIST = ROOT / "dist-calendrier" / "events.json"
# --out <fichier> : écrit seulement ce fichier (utilisé par le dépôt des cartes, calendrier/events.json).
OUT_ONLY = Path(sys.argv[sys.argv.index("--out") + 1]).resolve() if "--out" in sys.argv else None
UA = {"User-Agent": "Mozilla/5.0 (compatible; MTB-Explorer-calendrier/1.0)", "Accept-Language": "fr-FR,fr;q=0.9"}
DEPTS = json.load(open(HERE / "departements.json", encoding="utf-8"))
DEBUG = "--debug" in sys.argv
FULL = "--full" in sys.argv  # passage mensuel : relit toutes les fiches, sans cache
DAYS = int(sys.argv[sys.argv.index("--days") + 1]) if "--days" in sys.argv else 365
TODAY = dt.date.today()

FFC = "https://competitions.ffc.fr"
# discipline FFC -> section de l'appli
FFC_DISC = {4: "bmx", 5: "freestyle", 15: "pumptrack", 7: "descente", 13: "enduro", 9: "xc"}
MONTHS = {m: i + 1 for i, m in enumerate(["janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet",
                                          "aout", "septembre", "octobre", "novembre", "decembre"])}
MONTHS.update({"janv": 1, "fevr": 2, "fev": 2, "avr": 4, "juil": 7, "sept": 9, "oct": 10, "nov": 11, "dec": 12})


def log(*a):
    print(*a, flush=True)


def norm(s):
    s = unicodedata.normalize("NFD", s or "")
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower().strip()


DEPT_BY_NAME = {norm(v[0]): k for k, v in DEPTS.items()}


def get(url, tries=3, binary=False, timeout=40):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                b = r.read()
                return (b, r.headers.get("content-type", "")) if binary else b.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (404, 410, 403):
                raise
            time.sleep(3 * (i + 1))
        except Exception:
            time.sleep(3 * (i + 1))
    raise RuntimeError("injoignable : " + url)


def text(s):
    s = re.sub(r"<script.*?</script>|<style.*?</style>", " ", s or "", flags=re.S)
    s = re.sub(r"<br\s*/?>", "\n", s)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"[ \t\r\f\v]+", " ", html.unescape(s)).strip()


_img_cache = {}


def image_ok(url):
    """L'adresse renvoie-t-elle vraiment une image (et pas une page ou un logo par défaut) ?"""
    if not url:
        return False
    if url in _img_cache:
        return _img_cache[url]
    ok = False
    try:
        b, ct = get(url, tries=2, binary=True, timeout=30)
        ok = ct.startswith("image/") and len(b) > 3000
    except Exception:
        ok = False
    _img_cache[url] = ok
    return ok


def dept_info(code):
    code = (code or "").upper()
    if code in ("2A", "2B", "20"):
        return code, DEPTS[code][0], "Corse"
    if code.isdigit() and len(code) == 1:
        code = "0" + code
    if code in DEPTS:
        return code, DEPTS[code][0], DEPTS[code][1]
    return None, None, None


def dept_from_postcode(cp):
    cp = (cp or "").strip()
    if not re.fullmatch(r"\d{5}", cp):
        return None
    if cp.startswith("97"):
        return cp[:3]
    if cp.startswith("20"):
        return "2A" if int(cp) < 20200 else "2B"
    return cp[:2]


def classify(title, default="vtt"):
    t = norm(title)
    if re.search(r"\bpump ?track|pumptrack", t):
        return "pumptrack"
    if re.search(r"freestyle|\bdirt\b|slopestyle", t):
        return "freestyle"
    if re.search(r"\bbmx\b", t):
        return "bmx"
    if re.search(r"enduro|randuro", t):
        return "enduro"
    if re.search(r"descente|\bdh\b|downhill|bike ?park|\bdual\b|\b4x\b|freeride", t):
        return "descente"
    if re.search(r"\bxc\b|cross[- ]country|\bxco\b|marathon|\bxcm\b", t):
        return "xc"
    if re.search(r"rando|balade|sortie", t):
        return "rando"
    return default


def parse_fr_dates(s):
    """« Le 6 mars 2027 », « Du 27 au 28 février 2027 », « 16/18 AVRIL 2027 », « 06/12/2026 »… -> (début, fin)."""
    s = norm(html.unescape(s))
    m = re.findall(r"(\d{1,2})/(\d{1,2})/(\d{4})", s)
    if m:
        ds = [dt.date(int(y), int(mo), int(d)) for d, mo, y in m]
        return ds[0], ds[-1]
    m = re.search(r"(\d{1,2})(?:er)?\s*([a-z]+)?\.?\s*(?:au|-|/|et)\s*(\d{1,2})(?:er)?\s+([a-z]+)\.?\s*(\d{4})?", s)
    mo2 = m and (MONTHS.get(m.group(4)) or MONTHS.get(m.group(4)[:4]))
    if mo2:
        mo1 = MONTHS.get(m.group(2) or "") or MONTHS.get((m.group(2) or "")[:4]) or mo2
        y = int(m.group(5)) if m.group(5) else guess_year(mo1)
        try:
            a, b = dt.date(y if mo1 <= mo2 else y - 1, mo1, int(m.group(1))), dt.date(y, mo2, int(m.group(3)))
            return a, b
        except ValueError:
            pass
    m = re.search(r"(\d{1,2})(?:er)?\s+([a-z]+)\.?\s*(\d{4})?", s)
    if m and (m.group(2) in MONTHS or m.group(2)[:4] in MONTHS):
        mo = MONTHS.get(m.group(2)) or MONTHS.get(m.group(2)[:4])
        y = int(m.group(3)) if m.group(3) else guess_year(mo)
        try:
            d = dt.date(y, mo, int(m.group(1)))
            return d, d
        except ValueError:
            pass
    return None, None


def guess_year(month):
    return TODAY.year if month >= TODAY.month - 1 else TODAY.year + 1


# ---------------------------------------------------------------- FFC
def ffc_events():
    found = {}
    for disc, cat in FFC_DISC.items():
        start = TODAY
        n = 0
        while start <= TODAY + dt.timedelta(days=DAYS):
            url = f"{FFC}/calendrier/calendrier.aspx?discipline={disc}&debut={start:%d/%m/%Y}&nbjours=14"
            try:
                page = get(url)
            except Exception as e:
                log("FFC erreur", url, e)
                start += dt.timedelta(days=14)
                continue
            coords = {}
            for m in re.finditer(r'class="map-marker" lat="([\d,.-]+)" lng="([\d,.-]+)" href="(/calendrier/competition/[^"]+)"', page):
                coords[m.group(3).rstrip("/")] = (float(m.group(1).replace(",", ".")), float(m.group(2).replace(",", ".")))
            for m in re.finditer(r'<div class="organisation[^"]*"><a class="organisation-titre[^"]*" href="([^"]+)">(.*?)</a>', page, re.S):
                href, block = m.group(1), m.group(2)
                g = lambda cls: text((re.search(r'class="%s">(.*?)</div>' % cls, block, re.S) or [None, ""])[1])
                cid = re.search(r"/competition/\d{4}/([^/]+)", href).group(1)
                if cid in found:
                    continue
                loc = re.search(r'organisation-titre-localisation">.*?</div>([^<]*)</div>', block, re.S)
                dname = html.unescape(loc.group(1)).strip() if loc else ""
                code = DEPT_BY_NAME.get(norm(dname))
                a, b = parse_fr_dates(g("organisation-titre-jours"))
                key = re.match(r"(/calendrier/competition/\d{4}/[^/]+)", href).group(1)
                found[cid] = {
                    "id": "ffc-" + cid, "source": "FFC", "cat": cat,
                    "discipline": g("organisation-titre-discipline"), "level": g("organisation-titre-calendrierType"),
                    "title": g("organisation-titre-libelle"), "start": a and a.isoformat(), "end": b and b.isoformat(),
                    "dept": code, "url": FFC + href, "coords": coords.get(key),
                }
                n += 1
            start += dt.timedelta(days=14)
            time.sleep(0.4)
        log(f"FFC discipline {disc} ({cat}) : {n} compétitions")
    out = []
    for i, ev in enumerate(found.values()):
        try:
            ffc_detail(ev, show=DEBUG and i < 6)
        except Exception as e:
            log("FFC détail erreur", ev["url"], e)
        out.append(ev)
        time.sleep(0.3)
    return out


def ffc_detail(ev, show=False):
    page = get(ev["url"])
    body = page.split('id="cpContent', 1)[-1]
    docs, poster = [], None
    for m in re.finditer(r'href="([^"]*(?:ciclefile|\.pdf|\.jpe?g|\.png)[^"]*)"[^>]*>(.*?)</a>', body, re.S | re.I):
        u = urllib.parse.urljoin(ev["url"], html.unescape(m.group(1)))
        label = text(m.group(2)) or "Document"
        if re.search(r"\.(jpe?g|png|webp)(\?|$)", u, re.I) and not poster and image_ok(u):
            poster = u
        elif u not in [d["url"] for d in docs]:
            docs.append({"label": label[:60], "url": u})
    for m in re.finditer(r'<img[^>]+src="([^"]+)"', body):
        u = urllib.parse.urljoin(ev["url"], html.unescape(m.group(1)))
        if "ciclefile" in u and not poster and image_ok(u):
            poster = u
    t = re.sub(r"\s+", " ", text(body))
    org = re.search(r"Organisateur\s+(.+?)\s+(?:Dur[ée]e|Code|R[ée]sultats|$)", t)
    if org:
        ev["organizer"] = org.group(1)[:80]
    ev["docs"] = docs[:6]
    if poster:
        ev["poster"] = poster
    # Les engagements FFC se font sur la page officielle de l'épreuve (espace licencié).
    ev["register"] = ev["url"]
    st = re.search(r"(Engagements? (?:ferm|ouvert|possible)\w*[^0-9]{0,40}\d{2}/\d{2}/\d{4}(?: \d{1,2}h\d{0,2})?)", t)
    if st:
        ev["regInfo"] = re.sub(r"\s+", " ", st.group(1)).strip()
    if show:
        log("---- FFC détail", ev["url"]); log(t[:1500]); log("docs", docs, "poster", poster, "regInfo", ev.get("regInfo"))


# ---------------------------------------------------------------- Ikinoa
IKI = "https://sport.ikinoa.com"


def ikinoa_events():
    out, seen = [], set()
    for agenda in ("vtt",):
        page = get(f"{IKI}/fr/agenda/{agenda}")
        cards = re.split(r'(?=<a[^>]+href="/fr/evt/)', page)
        for c in cards:
            m = re.match(r'<a[^>]+href="(/fr/evt/[^"#?]+)"', c)
            if not m or m.group(1) in seen:
                continue
            seen.add(m.group(1))
            try:
                out.append(ikinoa_detail(IKI + m.group(1), show=DEBUG and len(out) < 3))
            except Exception as e:
                log("Ikinoa erreur", m.group(1), e)
            time.sleep(0.5)
    # Affiches : vignettes de la page agenda, rattachées à leur événement par l'ordre d'apparition.
    thumbs = {}
    for m in re.finditer(r'href="(/fr/evt/[^"#?]+)".{0,1500}?<img[^>]+src="(/picture/\d+/poster_thumb_[^"]+)"', page, re.S):
        thumbs.setdefault(m.group(1), m.group(2))
    for ev in out:
        th = thumbs.get(ev["url"].replace(IKI, ""))
        if th:
            for cand in (th.replace("poster_thumb_", "poster_"), th.replace("poster_thumb_", ""), th):
                if image_ok(IKI + cand):
                    ev["poster"] = IKI + cand
                    break
    log(f"Ikinoa : {len(out)} événements, {sum(1 for e in out if e.get('poster'))} avec affiche")
    return [e for e in out if e]


def ikinoa_detail(url, show=False):
    page = get(url)
    t = text(page)
    og = re.search(r'<meta content="([^"]*)" property="og:title"', page) or re.search(r"<title>(.*?)</title>", page, re.S)
    title = re.sub(r"\s+", " ", html.unescape(og.group(1))).split(" - ")[0].strip()
    m = re.search(r"Calendrier \w+ (.+?) à ([^()]+?) \((\w{2,3})\)", t)
    a, b = parse_fr_dates(m.group(1)) if m else (None, None)
    city = m.group(2).strip().title() if m else None
    code = m.group(3) if m else None
    cp = re.search(r"Adresse de l'évènement .*?(\d{5})", t)
    if cp and not code:
        code = dept_from_postcode(cp.group(1))
    reg = None
    for rm in re.finditer(r'<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>', page, re.S):
        if re.search(r"site web|inscri", norm(text(rm.group(2)))) and "ikinoa" not in rm.group(1):
            reg = html.unescape(rm.group(1))
            break
    if not reg:
        lm = re.search(r"Lien web : (https?://\S+)", t)
        reg = lm.group(1) if lm else None
    if show:
        log("---- Ikinoa détail", url); log(t[:800]); log("reg", reg)
    return {"id": "iki-" + url.rstrip("/").rsplit("/", 1)[-1], "source": "Ikinoa Sport", "cat": classify(title, "rando"),
            "discipline": "VTT", "title": title, "start": a and a.isoformat(), "end": b and b.isoformat(),
            "dept": code, "city": city, "url": url, "register": reg or url}


# ---------------------------------------------------------------- Engage-sports
ENG = "https://www.engage-sports.com"


def engage_events():
    out, seen = [], set()
    for disc in ("vtt", "vtt-enduro"):
        for pg in range(1, 8):
            url = f"{ENG}/competition/rechercher?discipline={disc}&page={pg}"
            try:
                page = get(url)
            except Exception as e:
                log("Engage erreur", url, e)
                break
            items = re.findall(r'data-object-id="(\d+)">\s*<a href="(/[^"]+/)".*?asc-c-ManifItem-dates">([^<]*)<', page, re.S)
            new = [(i, h, d) for i, h, d in items if h not in seen]
            if not new:
                break
            for oid, href, when in new:
                seen.add(href)
                try:
                    ev = engage_detail(oid, ENG + href, when, show=DEBUG and len(out) < 3)
                    if ev:
                        out.append(ev)
                except Exception as e:
                    log("Engage détail erreur", href, e)
                time.sleep(0.5)
    log(f"Engage-sports : {len(out)} manifestations vélo, {sum(1 for e in out if e.get('poster'))} avec affiche")
    return out


def engage_detail(oid, url, when="", show=False):
    page = get(url)
    t = text(page)
    tm = re.search(r"<title>(.*?)</title>", page, re.S)
    full = re.sub(r"\s+", " ", html.unescape(tm.group(1))).replace("engage-sports.com -", "").strip() if tm else ""
    title, _, disc = full.rpartition(" - ")
    title = title or full
    if not re.search(r"vtt|velo|bmx|pump|enduro|cross country|gravel", norm(disc + " " + title)):
        return None
    if re.search(r"neige|ski", norm(disc)) and not re.search(r"vtt", norm(disc)):
        return None
    # Date de la carte de la liste (« 13 DÉCEMBRE », « 16/18 AVRIL 2027 ») : la page détail mélange
    # dates d'épreuve et période d'inscription.
    a, b = parse_fr_dates(when) if when.strip() else (None, None)
    if not a:
        a, b = parse_fr_dates(re.sub(r"\s+", " ", t)[:1500])
    loc = re.search(r"Lieu du rassemblement.*?([A-ZÉÈ][\w' -]+?)\s*\((\d{2,3}|[A-Z' -]+)\)", t)
    code = None
    cps = re.findall(r"\b(\d{5})\b", t)
    for cp in cps:
        d = dept_from_postcode(cp)
        if d in DEPTS:
            code = d
            break
    t1 = re.sub(r"\s+", " ", t)
    lm = re.search(r"\(([0-9]{2,3}|[2][AB]|[A-ZÉÈÔÎ' -]{3,})\)", t1[:3000])
    if lm:
        v = lm.group(1).strip()
        code = v if v[0].isdigit() else (DEPT_BY_NAME.get(norm(v)) or code)
    poster = None
    pm = re.search(r'href="(https://media\.engage-sports\.com/competition/[^"]+\.(?:png|jpe?g))"', page)
    if pm and image_ok(pm.group(1)):
        poster = pm.group(1)
    if show:
        log("---- Engage détail", url); log(t[:900]); log("poster", poster, "dept", code)
    return {"id": "eng-" + oid, "source": "Engage-sports", "cat": classify(title + " " + disc, "vtt"),
            "discipline": disc or "VTT", "title": title, "start": a and a.isoformat(), "end": b and b.isoformat(),
            "dept": code, "url": url, "register": url.rstrip("/") + "/inscription/", "poster": poster}


# ---------------------------------------------------------------- Vélo en France (FFVélo, clubs)
VEF = "https://veloenfrance.fr"


def _specific_url(u):
    """Lien d'inscription utilisable : pas la page d'accueil nue d'une plateforme ni une page de connexion."""
    u = (u or "").strip()
    if not re.match(r"https?://", u):
        return None
    pu = urllib.parse.urlparse(u)
    if re.search(r"connexion|login|auth\.", u, re.I):
        return None
    if pu.path.strip("/") == "" and re.search(r"helloasso|engage-sports|klikego|ikinoa|protiming|njuko", pu.netloc):
        return None
    return u


def veloenfrance_events():
    rows = json.loads(get(f"{VEF}/data-cache/agenda-randonnees/liste.json?v=2", timeout=90))
    out = []
    for r in rows:
        if not r.get("vtt") or "permanente" in norm(r.get("type")):
            continue
        title = re.sub(r"\s+", " ", (r.get("nom") or "").replace('"', " ")).strip(" -")
        if title.isupper():  # titres saisis tout en majuscules : « RANDO DES COTEAUX » -> « Rando des coteaux »
            title = title[0] + title[1:].lower()
        page = VEF + r["url"] if r.get("url") else None
        if not title or not page:
            continue
        dists = sorted({x["dist"] for x in r["vtt"] if x.get("dist")})
        infos = []
        if dists:
            infos.append("Parcours VTT : " + ", ".join(str(d) for d in dists) + " km")
        if r.get("gravelDistMax"):
            infos.append("gravel")
        if r.get("marcheDistMax"):
            infos.append("marche")
        prix = r.get("tarifAdulteNonLic")
        if prix is not None:
            infos.append("gratuit" if not prix else f"{prix:g} € non licencié")
        reg = _specific_url(r.get("inscriptionWeb")) or _specific_url(r.get("contactWeb")) or page
        poster, docs = None, []
        fl = (r.get("fichierFlyer") or "").strip().replace("http://ffcyclo.org/", "https://ffcyclo.org/")
        if fl.startswith("https://"):
            if re.search(r"\.(jpe?g|png|webp)$", fl, re.I) and image_ok(fl):
                poster = fl
            elif fl.lower().endswith(".pdf"):
                docs.append({"label": "Flyer (PDF)", "url": fl})
        club = re.sub(r"^\d+\s*-\s*", "", r.get("club") or "").strip().title()
        lat, lng = r.get("latitudeDepart"), r.get("longitudeDepart")
        try:
            coords = (float(lat), float(lng)) if lat and lng else None
        except ValueError:
            coords = None
        typ = r.get("type") or ""
        out.append({"id": "vef-" + r["url"].rstrip("/").rsplit("/", 1)[-1], "source": "Vélo en France (FFVélo)",
                    "cat": classify(title, "rando"), "discipline": "VTT", "level": "Club FFVélo · " + typ.split(" / ")[0],
                    "organizer": club, "title": title, "start": r["date"], "end": r["date"],
                    "dept": dept_from_postcode(r.get("cpAccueil")), "city": (r.get("communeAccueil") or r.get("commune") or "").title(),
                    "url": page, "register": reg, "regInfo": " • ".join(infos), "poster": poster, "docs": docs, "coords": coords})
    log(f"Vélo en France : {len(out)} randos de clubs avec parcours VTT, {sum(1 for e in out if e.get('poster'))} avec flyer")
    return out


# ---------------------------------------------------------------- VTTrando.fr (clubs)
VTR = "https://www.vttrando.fr"
VTR_DISC = {"enduro": "enduro", "descente": "descente", "four-cross": "descente", "dirt": "freestyle", "trial": "freestyle"}
VTR_SKIP = ("vttrando.fr", "gravelagenda", "calendrierdestrails", "randopedestre", "lankeleisi", "effiliation",
            "linksynergy", "google.", "outlook.", "facebook.com/sharer", "gmpg.org")


def vttrando_events():
    page = get(f"{VTR}/calendrier/")
    links = list(dict.fromkeys(re.findall(r'href="(https://www\.vttrando\.fr/evenement/[^"/]+/)"', page)))
    # département affiché dans la liste : « (29) Finistère »
    row_dept = {}
    for row in page.split("<tr>"):
        m = re.search(r'href="(https://www\.vttrando\.fr/evenement/[^"/]+/)".*?<strong>\((\d{2,3}|2[AB])\)', row, re.S)
        if m:
            row_dept[m.group(1)] = m.group(2)
    out = []
    for u in links:
        try:
            ev = vttrando_detail(u)
            if ev and not ev.get("dept"):
                ev["dept"] = row_dept.get(u) or commune_dept(ev.get("city"))
            if ev:
                out.append(ev)
        except Exception as e:
            log("VTTrando erreur", u, e)
        time.sleep(0.5)
    log(f"VTTrando : {len(out)} événements de clubs, {sum(1 for e in out if e.get('poster'))} avec affiche")
    return out


def commune_dept(name):
    """Département d'une commune française par son nom (geo.api.gouv.fr, service public sans clé)."""
    name = (name or "").strip()
    for q in dict.fromkeys([name, re.sub(r"\s+", "-", name), name.split(" ")[0] if "-" in name.split(" ")[0] else ""]):
        if not q:
            continue
        try:
            r = json.loads(get("https://geo.api.gouv.fr/communes?" + urllib.parse.urlencode(
                {"nom": q, "fields": "codeDepartement", "boost": "population", "limit": 1}), timeout=20))
            if r and r[0].get("_score", 0) >= 0.2:
                return r[0]["codeDepartement"]
        except Exception:
            pass
    return None


def vttrando_detail(url):
    page = get(url)
    ld = None
    for m in re.findall(r'application/ld\+json">(.*?)</script>', page, re.S):
        if "SportsEvent" in m:
            ld = json.loads(m)
            break
    if not ld:
        return None
    title = html.unescape(ld.get("name") or "").strip()
    a, b = (ld.get("startDate") or "")[:10], (ld.get("endDate") or ld.get("startDate") or "")[:10]
    addr = (ld.get("location") or {}).get("address") or {}
    if (addr.get("addressCountry") or "FR") != "FR":
        return None
    disc = re.findall(r"/discipline/([^/\"]+)/", page.split("Infos &amp; Disponibilit")[0][-30000:]) or \
        re.findall(r"/discipline/([^/\"]+)/", page)
    cat = classify(title, "rando")
    for d in disc:
        for k, v in VTR_DISC.items():
            if k in d and cat == "rando":
                cat = v
    org = ld.get("organizer") or {}
    reg = None
    ou = (org.get("url") or "").strip()
    if ou.startswith("http") and "vttrando" not in ou:
        reg = ou
    body = page.split("Infos &amp; Disponibilit", 1)[-1]
    body = body.split("SE LOGER DANS LES ENVIRONS", 1)[0]
    cands = [html.unescape(x).rstrip(".,);") for x in re.findall(r'https?://[^\s"<>\']+', body)]
    cands = [c for c in cands if not any(k in c for k in VTR_SKIP) and not re.search(r"\.(css|js|png|jpe?g|webp|svg)(\?|$)", c)]
    best = [c for c in cands if re.search(r"inscri|helloasso|engage-sports|klikego|njuko|protiming|ikinoa|chronometrage", c, re.I)]
    reg = _specific_url(best[0]) if best else (reg or (_specific_url(cands[0]) if cands else None))
    img = ld.get("image")
    img = img.get("url") if isinstance(img, dict) else img
    poster = img if img and "/uploads/" in img and image_ok(img) else None
    sub = re.search(r'eventlinktable"><strong><a href="%s">.*?<small>([^<]*)</small>' % re.escape(url), page, re.S)
    return {"id": "vtr-" + url.rstrip("/").rsplit("/", 1)[-1], "source": "VTTrando.fr", "cat": cat, "discipline": "VTT",
            "organizer": "" if "vttrando" in norm(org.get("name")) else html.unescape(org.get("name") or "").strip()[:80],
            "title": title, "start": a, "end": b,
            "dept": dept_from_postcode(addr.get("postalCode")), "city": (addr.get("addressLocality") or "").strip(),
            "url": url, "register": reg or url, "poster": poster}


# ---------------------------------------------------------------- Vetete.com (événements référencés par les organisateurs)
VTE = "https://vetete.com"
VTE_CAT = {"rando": "rando", "enduro": "enduro", "descente": "descente"}
VTE_SKIP = ("vetete.com", "facebook.com/sharer", "twitter.com", "wa.me", "t.me/", "uptimerobot", "sportsdenature", "cdn.jsdelivr")
VTE_DELAY = 1.0  # site amateur bénévole : une page par seconde au plus


def _slug_end_date(u):
    """Date de fin lue dans l'adresse (« …-le-dimanche-13-decembre-2026 », « …-et-dimanche-7-mars-2027 »)."""
    ds = re.findall(r"-(\d{1,2})(?:er)?-([a-z]+)-(\d{4})", u)
    for d, mo, y in reversed(ds):
        if mo in MONTHS:
            try:
                return dt.date(int(y), MONTHS[mo], int(d))
            except ValueError:
                pass
    return None


def _previous_events():
    """Fichier déjà publié : sert de cache (pages Vetete inchangées) et de secours si une source tombe."""
    for f in ([OUT_ONLY] if OUT_ONLY else [DIST, OUT]):
        try:
            return json.load(open(f, encoding="utf-8")).get("events", [])
        except Exception:
            continue
    return []


PREVIOUS = _previous_events()


def vetete_events():
    """Sitemap public (robots.txt l'annonce) -> fiches des événements à venir. Une fiche déjà lue et non modifiée
    depuis (même date « lastmod ») est reprise du fichier précédent sans être retéléchargée, sauf avec --full."""
    import gzip
    sm = gzip.decompress(get(VTE + "/sitemap.xml.gz", binary=True, timeout=60)[0]).decode("utf-8", "replace")
    entries = re.findall(r"<loc>(https://vetete\.com/[^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>", sm)
    horizon = TODAY + dt.timedelta(days=DAYS + 31)
    cache = {e["url"]: e for e in PREVIOUS if e.get("source") == "Vetete.com" and e.get("srcMod")}
    out, fetched = [], 0
    for url, mod in entries:
        end = _slug_end_date(url)
        if not end or end < TODAY or end > horizon:
            continue
        old = cache.get(url)
        if old and old.get("srcMod") == mod and not FULL:
            out.append({k: v for k, v in old.items() if k not in ("deptName", "region")})
            continue
        try:
            ev = vetete_detail(url, show=DEBUG and fetched < 3)
            if ev:
                ev["srcMod"] = mod
                out.append(ev)
        except Exception as e:
            log("Vetete erreur", url, e)
        fetched += 1
        time.sleep(VTE_DELAY)
    log(f"Vetete : {len(out)} événements ({fetched} fiches lues, {len(out) - sum(1 for e in out if e.get('_new'))} reprises du cache), "
        f"{sum(1 for e in out if e.get('poster'))} avec affiche")
    for e in out:
        e.pop("_new", None)
    return out


def vetete_detail(url, show=False):
    page = get(url)
    ld = None
    for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
        try:
            j = json.loads(m)
        except ValueError:
            continue
        if j.get("@type") == "Event":
            ld = j
            break
    if not ld:
        return None
    if "Cancelled" in (ld.get("eventStatus") or ""):
        return None  # annulé : pas au calendrier
    title = re.sub(r"\s+", " ", html.unescape(ld.get("name") or "")).strip()
    if title.isupper():
        title = title[0] + title[1:].lower()
    a, b = (ld.get("startDate") or "")[:10], (ld.get("endDate") or ld.get("startDate") or "")[:10]
    addr = (ld.get("location") or {}).get("address") or {}
    if (addr.get("addressCountry") or "FR") != "FR":
        return None
    typ = re.search(r"</svg>\s*\n([a-zé ]+)\n</div>\s*<div class='text-gray-400 text-sm uppercase'>", page)
    typ = norm(typ.group(1)) if typ else ""
    if typ in VTE_CAT:
        cat = VTE_CAT[typ]
    elif typ == "chrono":
        cat = classify(title, "xc")
    else:
        cat = classify(title, "vtt")
    code = None
    dm = re.search(r"<div class='text-sm text-gray-400'>\s*<span>[^<]*<svg.*?</svg>\s*([^<]+)</span>", page, re.S)
    if dm:
        code = DEPT_BY_NAME.get(norm(html.unescape(dm.group(1))))
    code = code or dept_from_postcode(addr.get("postalCode"))
    lat = re.search(r"data-map-lat='([\d.-]+)' data-map-lng='([\d.-]+)'", page)
    coords = (float(lat.group(1)), float(lat.group(2))) if lat else None
    reg, site = None, None
    for m in re.finditer(r'<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>', page, re.S):
        u = html.unescape(m.group(1))
        if any(k in u for k in VTE_SKIP):
            continue
        lab = norm(text(m.group(2)))
        if not reg and "inscri" in lab:
            reg = _specific_url(u)
        elif not site and "site web" in lab:
            site = _specific_url(u)
    dists = sorted({int(x) for x in re.findall(r"<div class='font-bold'>(\d{1,3})</div>\s*<div class='block'>km</div>", page)})
    prices = re.findall(r"<div>(\d+(?:,\d\d)?)€</div>", page)
    infos = []
    if dists:
        infos.append("Parcours : " + ", ".join(str(d) for d in dists) + " km")
    if prices:
        infos.append("dès " + min(prices, key=lambda x: float(x.replace(",", "."))).replace(",00", "") + " €")
    if "Postponed" in (ld.get("eventStatus") or "") or "Rescheduled" in (ld.get("eventStatus") or ""):
        infos.append("reporté")
    img = ld.get("image")
    img = img.get("url") if isinstance(img, dict) else img
    poster = img if img and "/rails/active_storage/" in img and image_ok(img) else None
    org = (ld.get("organizer") or {}).get("name") or ""
    ev = {"id": "vte-" + url.rstrip("/").rsplit("/", 1)[-1][:80], "source": "Vetete.com", "cat": cat,
          "discipline": "VTT", "level": typ.capitalize() if typ else None,
          "organizer": html.unescape(org).strip()[:80], "title": title, "start": a, "end": b,
          "dept": code, "city": html.unescape(addr.get("addressLocality") or "").strip(), "url": url,
          "register": reg or site or url, "regInfo": " • ".join(infos), "poster": poster, "coords": coords, "_new": True}
    if show:
        log("---- Vetete détail", url); log(json.dumps(ev, ensure_ascii=False)[:900])
    return ev


# ---------------------------------------------------------------- assemblage
# ---------------------------------------------------------------- Clubs de BMX (annuaire FFC)
CLUBS_URL = "https://bastou12345.github.io/mtb-explorer-cartes/clubs/bmx-clubs.json"


def load_clubs():
    """Clubs de BMX (scripts/clubs/build_clubs.py) : fichier local du dépôt, sinon celui publié sur GitHub Pages."""
    for f in (ROOT / "clubs" / "bmx-clubs.json", ROOT / "scripts" / "clubs" / "bmx_clubs.json"):
        if f.exists():
            return json.loads(f.read_text(encoding="utf-8")).get("clubs", [])
    try:
        return json.loads(get(CLUBS_URL)).get("clubs", [])
    except Exception as e:
        log("Clubs BMX indisponibles :", e)
        return []


def club_key(s):
    return re.sub(r"[^a-z0-9]", "", norm(s or ""))


def link_clubs(events):
    """Relie chaque événement BMX / freestyle / pumptrack à son club organisateur (même nom que dans l'annuaire FFC)."""
    clubs = load_clubs()
    by = {}
    for c in clubs:
        for k in (c.get("nomFFC"), c.get("nom")):
            if k:
                by[club_key(k)] = c
    n = 0
    for e in events:
        if e.get("cat") not in ("bmx", "freestyle", "pumptrack") or not e.get("organizer"):
            continue
        c = by.get(club_key(e["organizer"]))
        if c:
            e["club"] = {"name": c["nom"], "town": c.get("ville"), "url": c.get("site") or c["fiche"], "own": 1 if c.get("site") else 0}
            n += 1
    log(f"Clubs BMX : {len(clubs)} clubs connus, {n} événements reliés à leur club")


def finish(ev):
    code, dname, region = dept_info(ev.get("dept"))
    ev["dept"], ev["deptName"], ev["region"] = code, dname, region
    if ev.get("coords"):
        ev["lat"], ev["lng"] = ev.pop("coords")
    ev.pop("coords", None)
    return {k: v for k, v in ev.items() if v not in (None, "", [])}


SOURCES = (("FFC", "FFC", ffc_events), ("Ikinoa", "Ikinoa Sport", ikinoa_events),
           ("Engage", "Engage-sports", engage_events), ("Vélo en France", "Vélo en France (FFVélo)", veloenfrance_events),
           ("VTTrando", "VTTrando.fr", vttrando_events), ("Vetete", "Vetete.com", vetete_events))
# ordre de préférence en cas de doublon (à affiche égale) : officiel d'abord, puis les fiches les plus complètes
PRIO = {"FFC": 0, "Vélo en France (FFVélo)": 1, "VTTrando.fr": 2, "Vetete.com": 3, "Engage-sports": 4, "Ikinoa Sport": 5}
STOP = {"la", "le", "les", "de", "du", "des", "d", "l", "a", "au", "aux", "en", "et", "vtt", "rando", "randonnee", "edition",
        "eme", "e", "er", "ere", "the", "sur", "par"}


def title_words(t):
    t = re.sub(r"\d+\s*(?:e|eme|er|ere)\b", " ", norm(t))
    return {w for w in re.findall(r"[a-z0-9]+", t) if w not in STOP and not w.isdigit() and len(w) > 1}


# mots trop courants pour prouver à eux seuls qu'il s'agit du même événement
GENERIC = {"telethon", "noel", "hivernale", "randos", "randonnees", "raid", "course", "courses", "enduro", "randuro",
           "xc", "xco", "descente", "trail", "nocturne", "velo", "profit", "kids", "coupe", "championnat", "regional",
           "departemental", "france", "open", "challenge", "manche", "journee", "sortie", "balade", "ronde", "boucle",
           "boucles", "circuit", "circuits", "club", "cyclo", "vttae", "gravel", "marche", "familiale", "hiver", "printemps",
           "ete", "automne", "vtt", "pour", "tous"}


def same_event(x, y):
    """Même jour + même département + titres qui partagent des mots distinctifs (pas seulement « Téléthon »,
    « Noël »…). Même commune le même jour = même événement ; deux communes différentes = deux événements, sauf titres
    quasi identiques."""
    if x["start"] != y["start"]:
        return False
    if x.get("dept") and y.get("dept") and x["dept"] != y["dept"]:
        return False
    wx, wy = title_words(x["title"]) - GENERIC, title_words(y["title"]) - GENERIC
    common = wx & wy
    cx, cy = re.sub(r"[^a-z]", "", norm(x.get("city"))), re.sub(r"[^a-z]", "", norm(y.get("city")))
    if cx and cy and cx != cy:
        return bool(common) and len(common) / max(len(wx), len(wy)) >= 0.8
    if cx and cx == cy:
        return True  # même jour, même commune : le même rendez-vous
    if not common:
        return False
    return len(common) / min(len(wx), len(wy)) >= 0.6


def better(a, b):
    """True si a est préférable à b."""
    ra = (a["source"] != "FFC", not a.get("poster"), PRIO.get(a["source"], 9))
    rb = (b["source"] != "FFC", not b.get("poster"), PRIO.get(b["source"], 9))
    return ra < rb


def dedupe(events):
    kept = []
    by_day = {}
    for e in events:
        twin = next((k for k in by_day.get(e["start"], []) if same_event(k, e)), None)
        if twin is None:
            kept.append(e)
            by_day.setdefault(e["start"], []).append(e)
            continue
        win, lose = (e, twin) if better(e, twin) else (twin, e)
        for f in ("lat", "lng", "poster", "city", "organizer"):  # on complète avec ce que l'autre fiche apporte
            if not win.get(f) and lose.get(f):
                win[f] = lose[f]
        if win is e:
            kept[kept.index(twin)] = e
            lst = by_day[e["start"]]
            lst[lst.index(twin)] = e
    return kept


def main():
    events = []
    for name, label, fn in SOURCES:
        try:
            got = fn()
        except Exception as e:
            log(name, "source indisponible :", e)
            got = []
        if not got:
            # source muette cette fois : on garde ses événements déjà publiés plutôt que de les effacer
            old = [{k: v for k, v in x.items() if k not in ("deptName", "region")}
                   for x in PREVIOUS if x.get("source") == label]
            if old:
                log(f"{name} : rien reçu, {len(old)} événements du fichier précédent conservés")
                for x in old:
                    if "lat" in x and "lng" in x:
                        x["coords"] = (x.pop("lat"), x.pop("lng"))
                got = old
        events += got
    events = [finish(e) for e in events if e and e.get("start") and e.get("title")]
    link_clubs(events)
    # Hors FFC, un événement sans département français (ex. Suisse) n'est pas gardé.
    events = [e for e in events if e["source"] == "FFC" or e.get("dept")]
    horizon = (TODAY + dt.timedelta(days=DAYS + 31)).isoformat()
    events = [e for e in events if (e.get("end") or e["start"]) >= TODAY.isoformat() and e["start"] <= horizon]
    # doublons entre sources : même date, même département, titres proches -> la FFC (officielle), sinon celle qui
    # a une affiche ; la fiche gardée est complétée (coordonnées, affiche…) par l'autre.
    n0 = len(events)
    events = sorted(dedupe(events), key=lambda e: (e["start"], e["title"]))
    log(f"Doublons retirés : {n0 - len(events)}")
    data = {"updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
            "sources": ["FFC – competitions.ffc.fr", "Ikinoa Sport – sport.ikinoa.com", "Engage-sports – engage-sports.com",
                        "Vélo en France (FFVélo) – veloenfrance.fr", "VTTrando.fr – vttrando.fr",
                        "Vetete.com – vetete.com"],
            "events": events}
    cats = {}
    for e in events:
        cats[e["cat"]] = cats.get(e["cat"], 0) + 1
    log("Total", len(events), "événements", cats, "avec affiche :", sum(1 for e in events if e.get("poster")))
    if not events:
        log("Aucun événement trouvé : fichier précédent conservé")
        sys.exit(1)
    targets = [OUT_ONLY] if OUT_ONLY else [OUT, DIST]
    for f in targets:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
