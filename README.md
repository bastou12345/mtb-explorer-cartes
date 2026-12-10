# Cartes « sentiers » de MTB Explorer

Fichiers PMTiles (un par région de France métropolitaine) lus par l'application MTB Explorer et son futur site, par requêtes HTTP Range.

- `regions.json` : liste des régions, emprise, taille, date.
- `sentiers-<région>.pmtiles` : chemins, sentiers, pistes DFCI/forestières, voies cyclables et de service, avec ou sans classification VTT.

## Licence

Données © les contributeurs d'OpenStreetMap — https://www.openstreetmap.org/copyright

Ces fichiers sont une base de données dérivée d'OpenStreetMap, diffusée sous **Open Database License (ODbL) 1.0** : https://opendatacommons.org/licenses/odbl/1-0/
Construits avec Planetiler (Apache 2.0) à partir des extraits Geofabrik. Aucune garantie d'exactitude ni de praticabilité des chemins.

Ce dépôt est republié en un seul instantané à chaque mise à jour des données (pas d'historique), pour rester sous les limites de GitHub Pages.

## Catalogue des vélos (`catalogue/`)

`catalogue/<marque>.json` : modèles VTT par marque, géométrie par taille et équipement d'origine par version de
montage, lus par le Garage de l'appli (`src/bikeCatalog.js`). `catalogue/index.json` : liste des marques et compteurs.
Sources : pages produit des fabricants (pièces, poids, prix, géométrie quand elle est publiée) et Bike Insights
(géométrie recopiée des tableaux des fabricants). Construit par `scripts/catalog/specs` du dépôt de l'appli.
À garder lors d'une republication des cartes.

## Site vitrine

`index.html` (accueil public de MTB Explorer), `site/` (style et images) et `mentions-legales/` forment le site
de présentation de l'appli. À garder lors d'une republication des cartes. Les captures de `site/img/` sont tirées
des tutoriels vidéo (écran du téléphone recadré).
