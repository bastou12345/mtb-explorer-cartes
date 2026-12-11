# Petites collines, lieux-dits et départs de sentiers

**Toute la France (11/12/2026)** : `index.json` + `c/<clé>.json`, une case de 0,5° par fichier
(clé = `floor(lat*2)_floor(lon*2)`, même format que ci-dessous). L'appli charge les cases autour de la carte et de
la position, à la demande (16 en mémoire, 60 gardées sur le téléphone). 875 652 lieux dans 327 cases.
Sources : BD TOPO de l'IGN (Licence Ouverte Etalab 2.0 : sommets, cols, crêtes tous gardés ; lieux-dits et parkings
seulement près des bois / garrigue / roche) + la liste OpenStreetMap de Provence (`collines.json`, fusionnée).
Rang (8e champ, seb 11/12 : « seulement les principales ») : 1 = repère principal (carte dès le zoom 13 :
sommets/pics/cols/montagnes d'importance IGN ≤ 3, crêtes ≤ 2, parcs nommés), 2 = secondaire (dès 14,5 : importance 4,
grands bois, points de vue, parkings), 3 = loupe seulement (lieux-dits). 8 822 rang 1, 63 790 rang 2.
Refaire : `scripts/collines/ign_fetch.py` puis `scripts/collines/france.py` (dépôt de l'appli), changer `maj`.
`collines.json` (Provence) reste la copie livrée avec l'appli.

Demande de seb (11/12/2026) : un ami a cherché « Pichoris » (Pichauris, Allauch) dans la loupe de l'appli et n'a rien trouvé.
Ces lieux s'affichent sur la carte (logo bronze un peu plus petit que les massifs, bike parks, pumptracks et BMX,
dès le zoom 10) et se trouvent dans la loupe, même mal orthographiés.

`collines.json` est relu par l'appli une fois par lancement : le modifier ici suffit, **sans OTA**
(changer `maj` à la date du jour, sinon la copie du téléphone est gardée).

## Format

```
{ "maj": "AAAA-MM-JJ", "zones": [[S, N, O, E]], "types": {...}, "communes": ["Allauch", ...],
  "items": [[lon, lat, "nom", type, altitude|null, n° de commune|-1, "nom court"|null]] }
```

Types : `s` colline / sommet, `c` col, `l` lieu-dit, `n` site nature / parc, `v` point de vue, `k` parking de départ.
Le nom court (« Pichauris » pour « Parc Départemental de Pichauris ») sert à la recherche.

## Règles (scripts/collines/build.py du dépôt de l'appli)

- Source : OpenStreetMap (ODbL) lu dans les tuiles OpenFreeMap z14 (les mêmes que le fond Plan). Rien d'inventé.
- Sommets et collines nommés : toujours. Cols nommés : s'ils touchent un chemin.
- Lieux-dits, sites, points de vue, parkings nommés : seulement s'ils donnent accès à la nature
  (≥ 500 m de sentiers ou pistes à moins de 400 m ET ≥ 8 ha de bois / garrigue / roche à moins de 400 m).
  Parkings de commerce, gares, salles, jardins de ville, etc. écartés par leur nom.
- Même nom à moins de 1,2 km : un seul lieu. Commune : contour officiel (france-geojson, IGN).

## Ajouter une région

```
pip install mapbox-vector-tile shapely
COMMUNES=communes-version-simplifiee.geojson python3 scripts/collines/build.py S N O E sortie.json
```

puis fusionner `items` et `communes` avec ce fichier (attention aux numéros de commune), changer `maj`.
Zone actuelle : Provence (Bouches-du-Rhône, Var, sud du Vaucluse et des Alpes-de-Haute-Provence, ouest des Alpes-Maritimes).

## Ajouter un lieu à la main

Ajouter une ligne dans `items` (position relevée sur la carte), avec une commune de la liste ou -1.
