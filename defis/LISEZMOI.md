# Photos des défis de la semaine

Fond du calendrier de l'appli : une image par défi de la semaine (`<id du défi>.jpg`, voir `WEEKLY` dans
`src/trophies.js` du dépôt de l'appli). Massifs français en relief bronze, rendus par `scripts/defis/relief.py`
(dépôt de l'appli) à partir des tuiles d'altitude libres terrarium (Mapzen / AWS Terrain Tiles). Aucune photo tierce.

## Calendrier sur 5 ans (10/12/2026)

- `calendrier.json` : défis de la semaine, défis BMX et coupes du mois jusqu'à fin 2031 (généré par
  `scripts/defis/calendrier.js` du dépôt de l'appli). L'appli le relit au démarrage : on peut y AJOUTER des semaines
  ou des mois, ou corriger ceux à venir, sans mise à jour de l'appli. Une semaine déjà commencée ne change jamais.
- `m-<massif>.jpg` : une photo par massif de semaine (264 massifs, jamais deux fois), `relief.py --calendrier`.
