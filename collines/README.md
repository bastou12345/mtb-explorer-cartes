# Petites collines, lieux-dits et départs de sentiers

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
