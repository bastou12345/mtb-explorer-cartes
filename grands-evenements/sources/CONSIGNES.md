# Consignes communes (recherche d'événements vélo pour l'appli MTB Explorer)

Date du jour : 11 décembre 2026. On cherche les éditions 2027 (ou la prochaine édition) d'événements vélo
(VTT, BMX, pumptrack, dirt/freestyle, gravel tout-terrain, salons/festivals du vélo) qui ont lieu EN EUROPE.

RÈGLE ABSOLUE : ne rien inventer. Chaque entrée doit venir d'une page que tu as réellement lue (WebFetch) ou
d'un résultat de recherche explicite (WebSearch). Si tu ne trouves pas de date officielle 2027, laisse debut/fin vides,
mets "datesConfirmees": false, mets dans "mois" le mois probable 2027 (= même mois que l'édition 2026) et dans
"derniere" les dates de l'édition 2026 (ou 2025 si 2026 introuvable) telles que données par la source.
Si un événement a disparu (dernière édition annulée/arrêtée), ne le mets pas (note-le dans "ecartes").

Format de sortie : écris un fichier JSON (Write) au chemin indiqué, forme :
{ "evenements": [ ... ], "ecartes": [ {"nom": "...", "raison": "..."} ] }
Chaque événement :
{
 "nom": "Megavalanche",                 // nom officiel court
 "pays": "FR",                          // code ISO 2 lettres
 "lieu": "Alpe d'Huez",                 // commune/station (+ pays en clair si hors France, ex. "Lenzerheide (Suisse)")
 "dep": "38",                           // département si France, sinon ""
 "region": "Auvergne-Rhône-Alpes",      // région administrative française si France, sinon nom du pays en français ("Suisse", "Italie"…)
 "lat": 45.117, "lon": 6.069,           // coordonnées approximatives du lieu (centre de la commune/station), 3 décimales
 "type": "course",                      // course | rando | festival | salon | jam | championnat | station
                                        //   station = événement organisé par une station ou un club local (fête du bike park, enduro du club…)
 "cat": "enduro",                       // discipline principale parmi : bmx, pumptrack, enduro, descente, freestyle, xc, rando, vtt
 "disciplines": ["enduro","descente"],  // une ou plusieurs parmi les mêmes + "salon" pour un salon
 "importance": 4,                       // 5 = mythique, renommée mondiale (Megavalanche, Roc d'Azur, Coupe du monde UCI, Mondiaux, Eurobike, Crankworx)
                                        // 4 = grand événement international ou national très connu (milliers de participants/visiteurs, circuit européen)
                                        // 3 = événement national ou régional réputé
                                        // 2 = événement régional
                                        // 1 = petit événement local (station, club)
 "debut": "2027-07-08", "fin": "2027-07-11", // dates 2027 officielles, sinon ""
 "datesConfirmees": true,
 "mois": "2027-07",
 "derniere": {"debut": "2026-07-10", "fin": "2026-07-12"},  // seulement si dates 2027 inconnues
 "site": "https://…",                   // site OFFICIEL de l'événement (ou de l'organisateur/station)
 "source": "https://…",                 // page précise qui donne les dates indiquées
 "accroche": "Départ du glacier, la course de légende",  // phrase française ≤ 60 caractères, factuelle
 "accrocheEn": "Start on the glacier, the legendary race"  // même en anglais
}
Qualité > quantité, mais vise large : de l'événement le plus mythique au plus local de ton périmètre.
Évite les événements purement route (sauf salons/festivals vélo généralistes très connus).
Termine par un court résumé (nombre d'entrées, combien avec dates 2027 confirmées, doutes).
