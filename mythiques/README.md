# Sorties VTT mythiques (sorties.json)

Grandes Traversées VTT-FFC et grands tours officiels, par région et par saison, lus par l'appli MTB Explorer
(Calendrier › « Sorties mythiques du mois » et Itinéraire › « Prépare un itinéraire ») sans mise à jour de l'appli.

- Rien d'inventé : chiffres et ouvertures tirés des sources officielles citées (`site`, `sources`) : brochure FFC
  « Les Grandes Traversées VTT® » 2023, parcours-velo.ffc.fr (Geotrek FFC), départements et offices de tourisme.
- `ouvert` = mois praticables selon la source ; `ideal` = saison conseillée par MTB Explorer (dans `ouvert`).
- `feu: true` = massif méditerranéen à accès réglementé l'été ; `haute: true` = haute montagne (neige).
- Les parcours `ffc` (Geotrek FFC) ont distance, D+, trace GPX et « ATTENTION » de l'organisme relus à chaque génération.
- Régénérer : `python3 scripts/mythiques/build_sorties.py ../mtb-explorer-cartes` depuis l'appli, puis changer `maj`.
