#!/usr/bin/env python3
"""Contrôle mensuel de la liste des grands événements (relançable à la main ou par une tâche planifiée).

Pour chaque événement : lien officiel joignable ? Pour les dates non annoncées : la page officielle cite-t-elle
maintenant l'année de l'édition (ex. « 2027 ») avec une date ? Écrit grands-evenements/a-verifier.md.
Ne modifie JAMAIS evenements.json : un humain (ou une session Claude) relit puis ajoute un fichier dans sources/
ou une ligne dans retouches.json, et relance fusionner.py. Les éditions passées sont listées pour être renouvelées.
Usage : python3 scripts/grands-evenements/verifier.py [--sans-reseau]
"""
import json, re, sys, pathlib, datetime, urllib.request, time

ROOT = pathlib.Path(__file__).resolve().parents[2]
LISTE = ROOT / 'grands-evenements' / 'evenements.json'
RAPPORT = ROOT / 'grands-evenements' / 'a-verifier.md'
MOIS = r'(janv|févr|fevr|mars|avr|mai|juin|juil|août|aout|sept|oct|nov|déc|dec|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|gen|mag|giu|lug|ago|set|ott|dic|mär|okt|dez)'

def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (compatible; verif-evenements/1.0)'})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.status, r.read(600_000).decode('utf-8', 'ignore')

def main():
    net = '--sans-reseau' not in sys.argv
    today = datetime.date.today().isoformat()
    data = json.loads(LISTE.read_text())
    morts, dates, passes = [], [], []
    for e in data['evenements']:
        fin = e.get('fin') or (e.get('mois', '') + '-31')
        if fin < today: passes.append(e); continue
        if not net: continue
        for url in [e.get('site')] + ([e.get('source')] if e.get('source') != e.get('site') else []):
            if not url: continue
            try:
                st, html = fetch(url)
            except Exception as ex:
                morts.append((e, url, str(ex)[:80])); continue
            if not e.get('datesConfirmees'):
                an = str(e.get('edition') or e.get('mois', '')[:4])
                txt = re.sub(r'<[^>]+>', ' ', html)
                hits = re.findall(r'[^.\n]{0,60}\b\d{1,2}(?:er)?\s*(?:[-–au&]+\s*\d{1,2}\s*)?' + MOIS + r'[a-zéû.]*\s*' + an + r'[^.\n]{0,30}', txt, re.I)
                hits += re.findall(r'\b' + an + r'-\d{2}-\d{2}\b|\b\d{1,2}[./]\d{1,2}[./]' + an + r'\b', txt)
                if hits: dates.append((e, url, [h if isinstance(h, str) else ' '.join(h) for h in hits[:3]]))
            time.sleep(1)
    out = ['# Grands événements : à vérifier (' + today + ')', '',
           'Généré par scripts/grands-evenements/verifier.py. Rien n’est changé automatiquement : relire la page, puis',
           'compléter sources/ ou retouches.json et relancer fusionner.py.', '']
    out += ['## Dates peut-être annoncées (' + str(len(dates)) + ')', '']
    out += ['- **' + e['nom'] + '** (' + e['id'] + ') : ' + u + '  \n  « ' + ' » / « '.join(x.strip() for x in h) + ' »' for e, u, h in dates]
    out += ['', '## Liens qui ne répondent pas (' + str(len(morts)) + ')', '']
    out += ['- ' + e['nom'] + ' : ' + u + ' (' + err + ')' for e, u, err in morts]
    out += ['', '## Éditions passées à renouveler (' + str(len(passes)) + ')', '']
    out += ['- ' + e['nom'] + ' (' + (e.get('debut') or e.get('mois')) + ') : ' + (e.get('site') or '') for e in passes]
    RAPPORT.write_text('\n'.join(out) + '\n')
    print(f'{len(dates)} dates possibles, {len(morts)} liens morts, {len(passes)} éditions passées → {RAPPORT}')

if __name__ == '__main__':
    main()
