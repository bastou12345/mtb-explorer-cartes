#!/usr/bin/env python3
"""Fusionne les recherches (grands-evenements/sources/*.json) dans grands-evenements/evenements.json.

- garde les fiches existantes (accroches relues) et ne fait que compléter : dates 2027 confirmées, importance, pays ;
- dédoublonne : même pays + noms proches (mots distinctifs communs) + mois à ±1, ou même id ;
- ajoute les champs : pays, importance (5 mythique … 1 local), type (course, rando, festival, salon, jam,
  championnat, station), affiche (false = jamais en affiche d'accueil), coupe (false = pas de coupe d'événement) ;
- trie par importance décroissante puis date.
Relançable sans risque : python3 scripts/grands-evenements/fusionner.py [--maj AAAA-MM-JJ]
"""
import json, re, sys, unicodedata, pathlib, datetime

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / 'grands-evenements' / 'evenements.json'
SRC = ROOT / 'grands-evenements' / 'sources'
RETOUCHES = ROOT / 'grands-evenements' / 'retouches.json'  # { id: {champ: valeur} } appliqué en dernier
EXCLUS = ROOT / 'grands-evenements' / 'exclus.json'   # { id ou nom normalisé: raison }

PAYS = {'FR': 'France', 'CH': 'Suisse', 'IT': 'Italie', 'AT': 'Autriche', 'DE': 'Allemagne', 'ES': 'Espagne',
        'PT': 'Portugal', 'GB': 'Royaume-Uni', 'BE': 'Belgique', 'NL': 'Pays-Bas', 'LU': 'Luxembourg', 'AD': 'Andorre',
        'CZ': 'Tchéquie', 'SK': 'Slovaquie', 'PL': 'Pologne', 'SE': 'Suède', 'NO': 'Norvège', 'RO': 'Roumanie',
        'SI': 'Slovénie', 'BA': 'Bosnie-Herzégovine', 'DK': 'Danemark', 'FI': 'Finlande', 'IE': 'Irlande', 'HR': 'Croatie'}
CATS = {'bmx', 'pumptrack', 'enduro', 'descente', 'freestyle', 'xc', 'rando', 'vtt'}
TYPES = {'course', 'rando', 'festival', 'salon', 'jam', 'championnat', 'station'}
STOP = set('''de du des la le les l d et en a au aux the of mtb vtt bike festival race coupe cup world uci
2026 2027 edition ete automne series serie international internationale europe france trophy trophee
championnat championnats monde mondiaux xperience qualif'''.split())

def norm(s):
    s = unicodedata.normalize('NFD', s or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()
def words(s): return {w for w in norm(s).split() if w not in STOP and len(w) > 2}
def slug(s): return re.sub(r'\s+', '-', norm(s))[:48].strip('-')
def month(e): return (e.get('debut') or '')[:7] if e.get('datesConfirmees') and e.get('debut') else (e.get('mois') or (e.get('debut') or '')[:7])
def mnum(m):
    try: y, mm = m.split('-'); return int(y) * 12 + int(mm)
    except Exception: return None
def host(u):
    m = re.match(r'https?://(?:www\.)?([^/]+)', u or ''); return m.group(1) if m else ''

def picto(e):
    if e.get('picto'): return e['picto']
    c, t = e.get('cat'), e.get('type')
    if t == 'salon': return 'bike'
    if t in ('festival', 'jam'): return 'flame'
    return {'descente': 'down', 'enduro': 'mountain', 'xc': 'peaks', 'rando': 'compass'}.get(c, 'bike')

def km(a, b):
    import math
    try:
        la1, lo1, la2, lo2 = map(math.radians, (a['lat'], a['lon'], b['lat'], b['lon']))
    except Exception:
        return 0
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))

ALIAS = {  # noms différents d'un même événement (sources qui ne s'accordent pas)
    'hero sudtirol dolomites': 'sellaronda hero',
}

def same(a, b):
    na, nb = ALIAS.get(norm(a['nom']), norm(a['nom'])), ALIAS.get(norm(b['nom']), norm(b['nom']))
    if na == nb and (a.get('pays') or 'FR') == (b.get('pays') or 'FR'): return True
    if a.get('id') and a.get('id') == b.get('id'): return True
    if (a.get('pays') or 'FR') != (b.get('pays') or 'FR'): return False
    wa, wb = words(a['nom']), words(b['nom'])
    if not wa or not wb: return False
    common = wa & wb
    if not common: return False
    # les mots distinctifs du nom le plus court doivent tous se retrouver dans l'autre
    if len(common) < min(len(wa), len(wb)): return False
    # un seul mot commun (souvent le lieu) : il faut en plus le même type d'événement
    if len(common) == 1 and wa != wb and a.get('type') != b.get('type'): return False
    # lieux éloignés = deux événements (ex. FISE Reims / FISE Saint-Raphaël)
    if km(a, b) > 40: return False
    # disciplines différentes au même endroit = deux épreuves (ex. Coupe de France DHI / XCO Puy-Saint-Vincent)
    ca, cb = a.get('cat'), b.get('cat')
    if ca != cb and 'vtt' not in (ca, cb) and not (set(a.get('disciplines') or []) & set(b.get('disciplines') or [])): return False
    ma, mb = mnum(month(a)), mnum(month(b))
    if ma and mb and abs(ma - mb) > 1: return False
    # lieux distincts pour un même nom générique (ex. FISE Tignes / FISE Méribel) : déjà séparés par les mots
    return True

def clean(e, origine):
    e = dict(e)
    e['pays'] = (e.get('pays') or 'FR').upper()
    if e['pays'] != 'FR': e['region'] = PAYS.get(e['pays'], e.get('region') or e['pays']); e['dep'] = ''
    if e.get('cat') not in CATS: e['cat'] = 'vtt'
    if e.get('type') not in TYPES: e['type'] = 'course'
    e['disciplines'] = [d for d in (e.get('disciplines') or [e['cat']]) if d in CATS | {'salon'}] or [e['cat']]
    e['importance'] = max(1, min(5, int(e.get('importance') or 2)))
    if not e.get('datesConfirmees') or not e.get('debut'):
        e['datesConfirmees'] = False; e['debut'] = ''; e['fin'] = ''
    else:
        e['fin'] = e.get('fin') or e['debut']; e['mois'] = e['debut'][:7]
    if not re.match(r'^\d{4}-\d{2}$', e.get('mois') or ''): return None
    e['edition'] = int(e['mois'][:4])
    e['id'] = e.get('id') or slug(re.sub(r'\b20\d\d\b', '', e['nom'])) + '-' + str(e['edition'])
    e['picto'] = picto(e)
    e['rayonKm'] = e.get('rayonKm') or (5 if e['type'] == 'salon' else 30 if e['cat'] == 'rando' else 15)
    e['site'] = e.get('site') or e.get('source')
    e['source'] = e.get('source') or e['site']
    if not e['site'] or e.get('lat') is None or e.get('lon') is None: return None
    e['lat'] = round(float(e['lat']), 3); e['lon'] = round(float(e['lon']), 3)
    e['credit'] = e.get('credit') or 'Visuel MTB Explorer · infos : ' + host(e['site'])
    e['accroche'] = (e.get('accroche') or '')[:80]; e['accrocheEn'] = (e.get('accrocheEn') or e['accroche'])[:80]
    e.setdefault('origine', origine)
    if e.get('derniere') and not (e['derniere'] or {}).get('debut'): e.pop('derniere')
    if e['datesConfirmees']: e.pop('derniere', None)
    return e

def merge_into(base, extra):
    """base = fiche gardée ; extra = doublon (complète sans écraser le texte relu)."""
    if extra.get('datesConfirmees') and not base.get('datesConfirmees'):
        for k in ('debut', 'fin', 'mois', 'edition'): base[k] = extra[k]
        base['datesConfirmees'] = True; base['source'] = extra['source']; base.pop('derniere', None)
    if not base.get('derniere') and extra.get('derniere') and not base.get('datesConfirmees'): base['derniere'] = extra['derniere']
    base['importance'] = max(base.get('importance') or 1, extra.get('importance') or 1)
    for k in ('accroche', 'accrocheEn', 'pays', 'dep'):
        if not base.get(k) and extra.get(k): base[k] = extra[k]
    base.setdefault('aussi', [])
    if extra.get('source') and extra['source'] != base.get('source') and extra['source'] not in base['aussi']:
        base['aussi'].append(extra['source'])
    if not base['aussi']: base.pop('aussi')

def main():
    maj = sys.argv[sys.argv.index('--maj') + 1] if '--maj' in sys.argv else datetime.date.today().isoformat()
    cur = json.loads(OUT.read_text())
    exclus = json.loads(EXCLUS.read_text()) if EXCLUS.exists() else {}
    keep = []
    for e in cur['evenements']:
        c = clean(e, e.get('origine') or 'liste')
        if c: keep.append(c)
    added, dups, refused = 0, 0, []
    for f in sorted(SRC.glob('*.json')):
        data = json.loads(f.read_text())
        for raw in data.get('evenements', []):
            c = clean(raw, f.stem)
            if not c: refused.append(raw.get('nom')); continue
            if c['id'] in exclus or norm(c['nom']) in exclus: continue
            hit = next((k for k in keep if same(k, c)), None)
            if hit: merge_into(hit, c); dups += 1
            else: keep.append(c); added += 1
    ret = json.loads(RETOUCHES.read_text()) if RETOUCHES.exists() else {}
    for e in keep:
        for k, v in (ret.get(e['id']) or {}).items():
            if v is None: e.pop(k, None)
            else: e[k] = v
    # ids uniques
    seen = {}
    for e in keep:
        if e['id'] in seen:
            e['id'] = e['id'][:-5] + '-' + slug(e.get('lieu', ''))[:12] + e['id'][-5:]
        seen[e['id']] = 1
    keep.sort(key=lambda e: (-e['importance'], e['debut'] or e['mois'] + '-99', e['nom']))
    cur['maj'] = maj
    cur['note'] = ('Grands événements et événements de stations/clubs, France et Europe. importance 5 = mythique … 1 = local. '
                   'Dates vides = pas encore annoncées (mois probable, « derniere » = édition précédente). '
                   'Ajouter : un fichier dans sources/ puis scripts/grands-evenements/fusionner.py ; source = page qui donne les dates.')
    cur['evenements'] = keep
    OUT.write_text(json.dumps(cur, ensure_ascii=False, indent=1) + '\n')
    print(f'{len(keep)} événements ({added} ajoutés, {dups} doublons fusionnés, {len(refused)} refusés : {refused})')

if __name__ == '__main__':
    main()
