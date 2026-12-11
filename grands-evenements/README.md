# Grands événements (France et Europe)

`evenements.json` est lu par l'appli (affiche d'accueil, Calendrier, liste « Grands événements », coupes d'événement).
Le modifier ici suffit : pas de mise à jour de l'appli.

- **importance** : 5 mythique (Megavalanche, Roc d'Azur, Coupe du monde, Eurobike…), 4 grand international/national,
  3 réputé, 2 régional, 1 local (station, club). Affiche d'accueil = 4 et 5 seulement, une par jour au plus.
- **type** : course, rando, festival, salon, jam, championnat, station (événement de station ou de club).
- **pays** (ISO), **region** (région française, sinon le pays en français), **lat/lon**, **site** officiel, **source** = page
  qui donne les dates. Dates vides = pas encore annoncées : **mois** probable + **derniere** (édition précédente).
- **affiche:false** / **coupe:false** : épreuves détaillées d'un même rendez-vous (ex. chaque discipline des Mondiaux).

## Mettre à jour

1. Ajouter ou compléter un fichier dans `sources/` (format : `sources/CONSIGNES.md`). Chaque entrée vient d'une page lue,
   avec son lien : rien d'inventé.
2. `python3 scripts/grands-evenements/fusionner.py` : fusionne, dédoublonne (même pays, noms proches, lieu à moins de
   40 km, mois à ±1, même discipline), trie par importance puis date. Corrections à la main : `retouches.json`.
   Événement à ne plus reprendre : `exclus.json`.
3. Chaque mois, `python3 scripts/grands-evenements/verifier.py` écrit `a-verifier.md` : dates 2027 peut-être annoncées sur
   les sites officiels, liens morts, éditions passées à renouveler. Une tâche planifiée mensuelle relit ce rapport,
   cherche les nouvelles dates et les nouveaux événements, puis propose une PR.
4. Copie livrée dans l'appli : `node scripts/mythiques/sync.mjs` (dépôt roue.caree.mtb) à la prochaine mise à jour.
