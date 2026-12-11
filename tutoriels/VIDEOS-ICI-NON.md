# Vidéos : pas dans ce dossier

Le site GitHub Pages est limité à 1 Go : les fichiers .mp4 des tutoriels et du coach
ne sont plus publiés ici depuis le 11/12/2026 (l'archive faisait 2,8 Go, déploiements expirés).

Ils sont servis par raw.githubusercontent.com depuis un commit figé de l'historique de main :
https://raw.githubusercontent.com/bastou12345/mtb-explorer-cartes/bc1c6d5b0c6a0127f855a4abe94ac68f062de81f/tutoriels/<fichier>.mp4
(jsDelivr essayé puis abandonné : limite de 50 Mo par dépôt, erreurs 403.)

Ajouter ou remplacer une vidéo :
1. commit A qui ajoute le .mp4 dans tutoriels/ (< 100 Mo) ;
2. commit B qui le retire et met l'URL raw `/<sha de A>/tutoriels/...mp4` dans index.json
   (le sha change à chaque version : pas besoin de `?v=`) ;
3. fusionner la PR en mode « merge » (JAMAIS squash ni rebase) pour garder A dans l'historique de main.
Les affiches .jpg restent sur le site.
