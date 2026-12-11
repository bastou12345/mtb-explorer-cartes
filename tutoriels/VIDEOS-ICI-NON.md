# Vidéos : pas dans ce dossier

Le site GitHub Pages est limité à 1 Go : les fichiers .mp4 des tutoriels et du coach
ne sont plus publiés ici depuis le 11/12/2026 (l'archive faisait 2,8 Go, déploiements expirés).

Ils sont servis par jsDelivr depuis un commit figé du dépôt :
https://cdn.jsdelivr.net/gh/bastou12345/mtb-explorer-cartes@bc1c6d5b0c6a0127f855a4abe94ac68f062de81f/tutoriels/<fichier>.mp4

Ajouter ou remplacer une vidéo :
1. commit qui ajoute le .mp4 (< 20 Mo, limite jsDelivr) dans tutoriels/ ;
2. commit suivant qui le retire et met l'URL jsDelivr `@<sha du commit 1>` dans index.json ;
3. fusionner la PR en mode « merge » (pas squash ni rebase) pour garder le commit 1 dans l'historique.
Les affiches .jpg restent sur le site.
