#!/usr/bin/env python3
"""Sorties VTT mythiques par région (demande de seb, 10/12/2026).

Liste tenue à la main à partir de sources officielles (FFC « Les Grandes Traversées VTT® », sites des
départements / offices de tourisme / France Vélo Tourisme / parcours-velo.ffc.fr). Rien d'inventé : un
champ inconnu reste absent. Pour les parcours publiés sur parcours-velo.ffc.fr (Geotrek FFC), la distance,
le D+, la trace GPX et les messages « ATTENTION » de l'organisme sont relus à chaque lancement.

« ouvert » = mois où l'itinéraire est praticable selon la source officielle ; « ideal » = saison conseillée
par MTB Explorer (dans la période ouverte : on évite neige, grosses chaleurs et risque incendie de l'été en
Méditerranée). Les avertissements chasse / incendie / neige sont ajoutés par l'appli selon le mois.

Usage : python3 scripts/mythiques/build_sorties.py [dépôt cartes, défaut ../mtb-explorer-cartes]
Écrit mythiques/sorties.json dans le dépôt cartes. Ensuite : node scripts/mythiques/sync.mjs (copie livrée).
"""
import json, re, sys, html, urllib.request, datetime, os

GEOTREK = "https://prod-geotrek-ffc-admin.makina-corpus.net/api/v2/trek/%d/?language=fr&fields=id,length_2d,ascent,gpx,description_teaser,max_elevation"
FFC_PAGE = "https://parcours-velo.ffc.fr/trek/%d"
BROCHURE = "https://vtt.tourisme-alpes-haute-provence.com/wp-content/uploads/2023/04/GTVTT_2023_V2.pdf"
ALL = list(range(1, 13))
PRINT_AUT = [3, 4, 5, 6, 9, 10, 11]  # Méditerranée : hors grosses chaleurs / risque incendie


def P(ville, lat, lon):
    return {"ville": ville, "lat": lat, "lon": lon}


SORTIES = [
    # ---- Bourgogne-Franche-Comté ----
    dict(id="gt-morvan", nom="Grande Traversée du Morvan", region="Bourgogne-Franche-Comté", massif="Morvan",
         type="traversee", km=248, dplus=4384, jours="7", disciplines=["vtt", "vttae"], niveau="sportif",
         points=[P("Avallon", 47.490, 3.908), P("Autun", 46.951, 4.299)],
         ouvert=ALL, ideal=[4, 5, 6, 7, 8, 9, 10],
         accroche="D'Avallon à Autun par les grands lacs du Morvan et le Haut-Folin, toit de la Bourgogne.",
         accrocheEn="From Avallon to Autun via the Morvan lakes and Haut-Folin, Burgundy's highest point.",
         ouverture="Ouvert toute l'année", ouvertureEn="Open all year",
         site="https://www.morvanvtt.fr", sources=[BROCHURE]),
    dict(id="gtj", nom="Grande Traversée du Jura (GTJ)", region="Bourgogne-Franche-Comté", massif="Jura",
         type="traversee", km=415, dplus=7900, jours="2 à 7", disciplines=["vtt", "vttae"], niveau="sportif",
         points=[P("Mandeure", 47.449, 6.808), P("Les Rousses", 46.485, 6.063), P("Culoz", 45.848, 5.784)],
         ouvert=[5, 6, 7, 8, 9, 10], ideal=[6, 7, 8, 9],
         accroche="La première des traversées VTT de France : gorges du Doubs, Mont d'Or, Hautes-Combes, Grand Colombier.",
         accrocheEn="France's first long-distance MTB traverse: Doubs gorges, Mont d'Or, Hautes-Combes, Grand Colombier.",
         ouverture="Du 1er mai au 15 octobre, sauf enneigement", ouvertureEn="1 May to 15 October, unless snow",
         note="Des portions « GTJ-light » contournent les secteurs difficiles.",
         noteEn="“GTJ-light” sections bypass the hardest parts.",
         site="https://www.gtj.asso.fr", sources=[BROCHURE, "https://www.francevelotourisme.com/itineraire/grande-traversee-du-jura-a-vtt"]),
    dict(id="ffc-342", ffc=342, nom="Grand Tour de Besançon", region="Bourgogne-Franche-Comté", massif="Doubs",
         type="boucle", jours="plusieurs", disciplines=["vtt"], niveau="sportif",
         points=[P("Besançon", 47.229, 6.042)], ouvert=ALL, ideal=[4, 5, 6, 7, 8, 9, 10],
         accroche="La plus longue boucle VTT-FFC de Franche-Comté autour de Besançon (circuit rouge).",
         accrocheEn="The longest FFC-marked MTB loop in Franche-Comté, around Besançon (red).",
         ouverture="Ouvert toute l'année", ouvertureEn="Open all year"),
    # ---- Nouvelle-Aquitaine ----
    dict(id="gt-creuse", nom="Grande Traversée VTT de la Creuse", region="Nouvelle-Aquitaine", massif="Creuse",
         type="boucle", km=264, dplus=4400, jours="3 à 10", disciplines=["vtt", "vttae"], niveau="accessible",
         points=[P("La Souterraine", 46.238, 1.487), P("Guéret", 46.171, 1.872), P("Aubusson", 45.956, 2.168)],
         ouvert=ALL, ideal=[4, 5, 6, 7, 8, 9, 10],
         accroche="Boucle depuis la gare de La Souterraine par les Monts de Guéret (264 km), ou grande boucle par Aubusson et Vassivière (421 km, 8 100 m D+).",
         accrocheEn="Loop from La Souterraine station via the Monts de Guéret (264 km), or the big loop via Aubusson and Vassivière (421 km).",
         ouverture="Ouvert toute l'année", ouvertureEn="Open all year",
         site="https://www.tourisme-creuse.com/r/leaflet/grande-traversee-vtt/", sources=[BROCHURE]),
    dict(id="gt-pays-basque", nom="Grande Traversée VTT du Pays basque", region="Nouvelle-Aquitaine", massif="Pays basque",
         type="traversee", km=220, dplus=8200, jours="6 à 8", disciplines=["vtt", "vttae"], niveau="tres-exigeant",
         points=[P("Saint-Palais", 43.329, -1.033), P("Saint-Jean-Pied-de-Port", 43.163, -1.237), P("Hendaye", 43.359, -1.774)],
         ouvert=ALL, ideal=[4, 5, 6, 9, 10],
         accroche="La montagne basque jusqu'à l'Atlantique : crêtes, panoramas et descentes d'enfer. Exigeante physiquement et techniquement.",
         accrocheEn="The Basque mountains down to the Atlantic: ridges, views and wild descents. Physically and technically demanding.",
         ouverture="Ouvert toute l'année, sauf enneigement", ouvertureEn="Open all year, unless snow",
         site="https://www.tourisme64.com", sources=[BROCHURE, "https://www.en-pays-basque.fr/en/sit/la-grande-traversee-vtt-du-pays-basque-sare-a-hendaye/"]),
    dict(id="gt-pyrenees-64", nom="Grande Traversée VTT des Pyrénées (Béarn – Pays basque)", region="Nouvelle-Aquitaine", massif="Pyrénées",
         type="traversee", km=342, jours="9", disciplines=["vtt"], niveau="tres-exigeant", haute=True,
         points=[P("Col d'Aubisque", 42.977, -0.339), P("Hendaye", 43.359, -1.774)],
         ouvert=[6, 7, 8, 9, 10], ideal=[6, 7, 8, 9],
         accroche="Du col d'Aubisque à l'océan à Hendaye, en 9 jours de haute montagne pyrénéenne.",
         accrocheEn="From the Col d'Aubisque to the ocean at Hendaye: 9 days of high Pyrenean mountains.",
         ouverture="Haute montagne : selon l'enneigement", ouvertureEn="High mountain: depends on snow",
         site="https://www.tourisme64.com/en/your-desires-in-the-64/nature/mountain-biking-in-bearn-pays-basque/the-grande-traversee-des-pyrenees-mountain-bike-race/",
         sources=["https://www.tourisme64.com/en/your-desires-in-the-64/nature/mountain-biking-in-bearn-pays-basque/the-grande-traversee-des-pyrenees-mountain-bike-race/"]),
    # ---- Auvergne-Rhône-Alpes / Massif central ----
    dict(id="gtmc", nom="Grande Traversée du Massif Central (GTMC)", region="Auvergne-Rhône-Alpes", regions=["Bourgogne-Franche-Comté", "Auvergne-Rhône-Alpes", "Occitanie"],
         massif="Massif central", type="traversee", km=1400, dplus=25000, jours="1 mois, ou séjours de 3 à 7", disciplines=["vtt", "vttae"], niveau="sportif",
         points=[P("Avallon", 47.490, 3.908), P("Clermont-Ferrand", 45.778, 3.087), P("Le Puy-en-Velay", 45.043, 3.885), P("Millau", 44.098, 3.078), P("Mont Aigoual", 44.121, 3.581), P("Agde", 43.311, 3.476)],
         ouvert=ALL, ideal=[5, 6, 7, 8, 9, 10],
         accroche="La plus longue Grande Traversée de France, du Morvan à la Méditerranée : volcans d'Auvergne, Aigoual, Navacelles, Causses, Salagou. Se fait par tronçons.",
         accrocheEn="France's longest MTB traverse, from the Morvan to the Mediterranean: Auvergne volcanoes, Aigoual, Causses, Salagou. Ride it in sections.",
         ouverture="Ouvert toute l'année, selon l'enneigement", ouvertureEn="Open all year, depending on snow",
         site="https://www.la-gtmc.com", sources=[BROCHURE, "https://www.francevelotourisme.com/itineraire/grande-traversee-du-massif-central-a-vtt"]),
    dict(id="gt-haute-loire", nom="Grande Traversée de la Haute-Loire à VTT", region="Auvergne-Rhône-Alpes", massif="Velay, Mézenc",
         type="traversee", km=620, dplus=13000, jours="10 à 14", disciplines=["vtt", "vttae"], niveau="sportif",
         points=[P("Aurec-sur-Loire", 45.370, 4.200), P("Brioude", 45.294, 3.384), P("Le Puy-en-Velay", 45.043, 3.885)],
         ouvert=[3, 4, 5, 6, 7, 8, 9, 10, 11], ideal=[5, 6, 7, 8, 9, 10],
         accroche="Plus de 600 km à travers 10 sites VTT-FFC, comme un Tour de France, avec hébergements « Respirando ».",
         accrocheEn="Over 600 km through 10 FFC MTB areas, like a Tour de France, with bike-friendly lodges.",
         ouverture="De mars à novembre, selon l'enneigement", ouvertureEn="March to November, depending on snow",
         site="https://www.myhauteloire.fr", sources=[BROCHURE]),
    dict(id="gt-rhone", nom="Grande Traversée du Rhône (GTR)", region="Auvergne-Rhône-Alpes", massif="Beaujolais, Monts du Lyonnais, Pilat",
         type="traversee", km=233, dplus=7000, jours="4 à 8", disciplines=["vtt", "vttae"], niveau="sportif",
         points=[P("Beaujeu", 46.154, 4.587), P("Condrieu", 45.463, 4.767)],
         ouvert=ALL, ideal=[3, 4, 5, 6, 9, 10, 11],
         accroche="Du Beaujolais à Condrieu : singles, vignobles et vergers, avec une version « light » plus douce.",
         accrocheEn="From Beaujolais to Condrieu: singletrack, vineyards and orchards, with a gentler “light” version.",
         ouverture="Ouvert toute l'année, de préférence de mars à novembre", ouvertureEn="Open all year, best March to November",
         site="https://www.rhone.fr", sources=[BROCHURE]),
    dict(id="ffc-858", ffc=858, nom="Grand Tour des Monts du Lyonnais", region="Auvergne-Rhône-Alpes", massif="Monts du Lyonnais",
         type="boucle", jours="plusieurs", disciplines=["vtt"], niveau="sportif",
         points=[P("Monts du Lyonnais", 45.672, 4.755)], ouvert=ALL, ideal=[3, 4, 5, 6, 9, 10, 11],
         accroche="La grande itinérance des Monts du Lyonnais, reliée à la Grande Traversée du Rhône.",
         accrocheEn="The big Monts du Lyonnais tour, linked to the Grande Traversée du Rhône.",
         ouverture="Ouvert toute l'année", ouvertureEn="Open all year"),
    dict(id="gt-ardeche", nom="Grande Traversée de l'Ardèche VTT", region="Auvergne-Rhône-Alpes", massif="Monts d'Ardèche",
         type="traversee", km=310, dplus=5569, jours="7", disciplines=["vtt", "vttae"], niveau="sportif",
         points=[P("Annonay", 45.240, 4.671), P("Les Vans", 44.405, 4.131), P("Vallon-Pont-d'Arc", 44.407, 4.394), P("Bourg-Saint-Andéol", 44.373, 4.644)],
         ouvert=[4, 5, 6, 7, 8, 9, 10], ideal=[4, 5, 6, 9, 10],
         accroche="D'Annonay à la vallée du Rhône par les Monts d'Ardèche (Géoparc UNESCO), Vallon-Pont-d'Arc et les gorges.",
         accrocheEn="From Annonay to the Rhône valley via the Monts d'Ardèche UNESCO Geopark, Vallon-Pont-d'Arc and the gorges.",
         ouverture="Du 1er avril au 30 octobre, selon l'enneigement", ouvertureEn="1 April to 30 October, depending on snow",
         site="https://www.francevelotourisme.com/itineraire/grande-traversee-de-l-ardeche-vtt", sources=[BROCHURE, "https://www.cevennes-ardeche.com/en/?p=7050"]),
    dict(id="gt-vercors", nom="Grandes Traversées du Vercors (dont les Chemins du Soleil)", region="Auvergne-Rhône-Alpes", massif="Vercors, Trièves, Diois",
         type="reseau", km=760, dplus=27900, jours="2 à 7", disciplines=["vtt", "vttae"], niveau="exigeant",
         points=[P("Grenoble", 45.188, 5.724), P("Villard-de-Lans", 45.071, 5.553), P("Die", 44.753, 5.370), P("Clelles", 44.828, 5.620)],
         ouvert=[4, 5, 6, 7, 8, 9, 10], ideal=[5, 6, 7, 8, 9, 10],
         accroche="Grand tour du Vercors (270 km), traversée du Trièves, du Diois (les Chemins du Soleil) et la variante des Hauts-Plateaux, cœur sauvage de la réserve.",
         accrocheEn="The Vercors grand tour (270 km), Trièves and Diois traverses (Chemins du Soleil) and the wild Hauts-Plateaux variant.",
         ouverture="Du 1er avril au 1er novembre, selon les parcours (piémont ou plateau)", ouvertureEn="1 April to 1 November, depending on route (foothills or plateau)",
         note="760 km au total avec les liaisons : choisis un des itinéraires.", noteEn="760 km in total with links: pick one route.",
         site="https://montourenvercors.com", sources=[BROCHURE]),
    dict(id="ffc-5598", ffc=5598, ffcVttae=5597, nom="Grand Tour des Écrins à VTT", region="Auvergne-Rhône-Alpes", regions=["Auvergne-Rhône-Alpes", "Provence-Alpes-Côte d'Azur"],
         massif="Écrins", type="boucle", jours="11 (VTT) / 16 (VTTAE)", disciplines=["vtt", "vttae"], niveau="tres-exigeant", haute=True,
         points=[P("Le Bourg-d'Oisans", 45.055, 6.030), P("La Grave", 45.045, 6.306), P("Embrun", 44.551, 6.484), P("Gap", 44.559, 6.079)],
         ouvert=[6, 7, 8, 9, 10], ideal=[7, 8, 9],
         accroche="Le tour du Parc national des Écrins : balcons face aux glaciers, Meije et Barre des Écrins, lac de Serre-Ponçon. Réservé aux initiés.",
         accrocheEn="Around the Écrins National Park: balconies facing the glaciers, La Meije, Serre-Ponçon lake. For experienced riders.",
         ouverture="De juin à octobre, selon l'enneigement", ouvertureEn="June to October, depending on snow",
         note="VTT interdit dans le cœur du Parc national : reste sur le tracé.", noteEn="Bikes are banned in the National Park core: stay on the route.",
         site="https://www.grand-tour-ecrins.fr", sources=[BROCHURE]),
    # ---- Provence-Alpes-Côte d'Azur ----
    dict(id="gtha", nom="Grande Traversée des Hautes-Alpes à VTT (Alps Epic Track)", region="Provence-Alpes-Côte d'Azur", massif="Hautes-Alpes",
         type="traversee", km=350, dplus=17000, jours="7 à 10", disciplines=["vtt", "vttae"], niveau="tres-exigeant", haute=True,
         points=[P("La Grave", 45.045, 6.306), P("Briançon", 44.898, 6.636), P("Gap", 44.559, 6.079), P("Laragne-Montéglin", 44.316, 5.822)],
         ouvert=[5, 6, 7, 8, 9, 10], ideal=[6, 7, 8, 9],
         accroche="La Grande Traversée la plus haute de France : des glaciers de La Grave à la lavande de Laragne, par les balcons de Serre-Ponçon.",
         accrocheEn="France's highest MTB traverse: from La Grave's glaciers to Laragne's lavender, via the Serre-Ponçon balconies.",
         ouverture="Du 1er mai au 15 octobre, selon l'enneigement", ouvertureEn="1 May to 15 October, depending on snow",
         site="https://www.hautes-alpes.net", sources=[BROCHURE]),
    dict(id="ffc-2535", ffc=2535, nom="Grand Tour VTT du Queyras", region="Provence-Alpes-Côte d'Azur", massif="Queyras",
         type="boucle", jours="plusieurs", disciplines=["vtt"], niveau="tres-exigeant", haute=True,
         points=[P("Queyras", 44.768, 6.814)], ouvert=[6, 7, 8, 9, 10], ideal=[7, 8, 9],
         accroche="Le tour du Queyras en altitude (point haut vers 2 700 m), l'un des plus gros D+ des circuits FFC.",
         accrocheEn="The high-altitude Queyras tour (up to about 2,700 m), one of the biggest climbs of any FFC route.",
         ouverture="Haute montagne : selon l'enneigement", ouvertureEn="High mountain: depends on snow"),
    dict(id="ffc-5665", ffc=5665, ffcVttae=5664, nom="Tour du lac de Serre-Ponçon à VTT", region="Provence-Alpes-Côte d'Azur", massif="Serre-Ponçon",
         type="boucle", jours="5 (VTT) / 4 (VTTAE)", disciplines=["vtt", "vttae"], niveau="exigeant",
         points=[P("Embrun", 44.550, 6.480), P("Savines-le-Lac", 44.526, 6.400)], ouvert=[4, 5, 6, 7, 8, 9, 10, 11], ideal=[5, 6, 9, 10],
         accroche="Près de 150 km de monotraces au plus près du lac, roulant à la montée et ludique à la descente.",
         accrocheEn="Nearly 150 km of singletrack hugging the lake: rolling climbs, playful descents.",
         ouverture="Selon l'enneigement en altitude", ouvertureEn="Depending on snow at altitude"),
    dict(id="gt-alpes-provence", nom="Grande Traversée VTT L'Alpes-Provence", region="Provence-Alpes-Côte d'Azur", massif="Ubaye, Haute-Provence",
         type="traversee", km=300, dplus=8500, jours="7", disciplines=["vtt", "vttae"], niveau="exigeant",
         points=[P("Col de Larche", 44.423, 6.893), P("Barcelonnette", 44.387, 6.652), P("Digne-les-Bains", 44.093, 6.236), P("Manosque", 43.833, 5.786)],
         ouvert=ALL, ideal=[6, 7, 8, 9, 10],
         accroche="Du col de Larche (Mercantour) à Manosque : alpages, Terres Noires et Haute-Provence, majoritairement en singletrack.",
         accrocheEn="From the Col de Larche (Mercantour) to Manosque: alpine pastures, Terres Noires and Haute-Provence, mostly singletrack.",
         ouverture="Ouvert toute l'année, selon l'enneigement (départ vers 2 000 m)", ouvertureEn="Open all year, depending on snow (starts around 2,000 m)",
         site="https://www.francevelotourisme.com/itineraire/grande-traversee-vtt-l-alpes-provence", sources=[BROCHURE]),
    dict(id="gt-transverdon", nom="Grande Traversée VTT TransVerdon", region="Provence-Alpes-Côte d'Azur", massif="Verdon",
         type="traversee", km=260, dplus=7850, jours="6", disciplines=["vtt", "vttae"], niveau="exigeant",
         points=[P("Col d'Allos", 44.297, 6.592), P("Castellane", 43.847, 6.513), P("Moustiers-Sainte-Marie", 43.846, 6.221), P("Gréoux-les-Bains", 43.758, 5.884)],
         ouvert=ALL, ideal=[6, 7, 9, 10],
         accroche="De la source du Verdon au col d'Allos (2 247 m) jusqu'aux lacs : gorges, Moustiers, plateaux. Version VTTAE : 225 km, 5 700 m D+.",
         accrocheEn="From the Verdon's source at the Col d'Allos (2,247 m) down to the lakes: gorges, Moustiers, plateaus. E-bike version 225 km.",
         ouverture="Ouvert toute l'année, selon l'enneigement", ouvertureEn="Open all year, depending on snow",
         site="https://www.francevelotourisme.com/itineraire/grande-traversee-vtt-transverdon", sources=[BROCHURE]),
    dict(id="gt-vaucluse", nom="Grande Traversée VTT de Vaucluse", region="Provence-Alpes-Côte d'Azur", massif="Ventoux, Dentelles, Luberon",
         type="traversee", km=500, dplus=12500, jours="2 à 10", disciplines=["vtt", "vttae"], niveau="exigeant",
         points=[P("Bollène", 44.281, 4.749), P("Vaison-la-Romaine", 44.241, 5.075), P("Fontaine-de-Vaucluse", 43.922, 5.128), P("Mérindol", 43.755, 5.204)],
         ouvert=ALL, ideal=PRINT_AUT, feu=True,
         accroche="Massif d'Uchaux, Mont Ventoux, Dentelles de Montmirail, Monts de Vaucluse et Luberon : physique et technique, pour riders aguerris.",
         accrocheEn="Uchaux, Mont Ventoux, Dentelles de Montmirail, Vaucluse hills and Luberon: physical and technical, for seasoned riders.",
         ouverture="Toute l'année, selon l'enneigement du Ventoux ; accès aux massifs réglementé en été", ouvertureEn="All year, depending on snow on the Ventoux; summer access to forests is regulated",
         site="https://www.provence-a-velo.fr", sources=[BROCHURE]),
    dict(id="ffc-560", ffc=560, nom="Tour du Petit Luberon", region="Provence-Alpes-Côte d'Azur", massif="Luberon",
         type="boucle", jours="1 à 2", disciplines=["vtt", "vttae"], niveau="tres-exigeant",
         points=[P("Petit Luberon", 43.840, 5.133)], ouvert=ALL, ideal=PRINT_AUT, feu=True,
         accroche="Le tour noir du Petit Luberon : dalles calcaires, combes rocailleuses et villages perchés.",
         accrocheEn="The black-graded Petit Luberon loop: limestone slabs, rocky gullies and hilltop villages.",
         ouverture="Toute l'année ; accès aux massifs réglementé en été", ouvertureEn="All year; summer access to forests is regulated"),
    # ---- Occitanie ----
    dict(id="ffc-7284", ffc=7284, ffcVttae=7492, nom="Grande Traversée VTT de l'Hérault (Passa Meridia)", region="Occitanie", massif="Haut-Languedoc, Larzac",
         type="traversee", jours="7 à 10", disciplines=["vtt", "vttae"], niveau="sportif",
         points=[P("Lunel", 43.689, 4.135), P("Saint-Guilhem-le-Désert", 43.733, 3.549), P("Lac du Salagou", 43.650, 3.383), P("La Salvetat-sur-Agout", 43.601, 2.703)],
         ouvert=ALL, ideal=[3, 4, 5, 10, 11], feu=True,
         accroche="De la Petite Camargue au Haut-Languedoc : Saint-Guilhem-le-Désert, Salagou, Caroux. Sans grosse difficulté technique, à faire hors été. Variante sud par le Minervois jusqu'à Carcassonne (471 km).",
         accrocheEn="From the Petite Camargue to the Haut-Languedoc: Saint-Guilhem, Salagou, Caroux. Not very technical; best outside summer.",
         ouverture="Ouvert toute l'année (éviter les mois les plus chauds)", ouvertureEn="Open all year (avoid the hottest months)",
         site="https://www.herault-tourisme.com/fr/activites/itinerance-slow-tourisme-herault/itinerance-en-vtt/", sources=[BROCHURE]),
    dict(id="gt-ariege", nom="Grande Traversée VTT Ariège Pyrénées", region="Occitanie", massif="Pyrénées ariégeoises",
         type="traversee", km=203, dplus=4165, jours="4 à 6", disciplines=["vtt"], niveau="exigeant",
         points=[P("Ax-les-Thermes", 42.720, 1.838), P("Montségur", 42.875, 1.832), P("Mirepoix", 43.088, 1.874), P("Saint-Lizier", 43.002, 1.137)],
         ouvert=[4, 5, 6, 7, 8, 9, 10, 11], ideal=[5, 6, 7, 8, 9, 10],
         accroche="Chemin des Bonshommes, château de Montségur, tour du lac de Montbel et grotte du Mas d'Azil : portages, singles et panoramas.",
         accrocheEn="Cathar trail, Montségur castle, Lake Montbel and the Mas d'Azil cave: hike-a-bike, singletrack and views.",
         ouverture="Avril/mai selon l'enneigement pour les 3 étapes de montagne ; toute l'année de Lavelanet à Saint-Lizier",
         ouvertureEn="April/May depending on snow for the 3 mountain stages; all year from Lavelanet to Saint-Lizier",
         site="https://www.ariegepyrenees.com/preparer/faire-du-velo/vtt/grande-traversee-vtt/", sources=[BROCHURE]),
    dict(id="ffc-3133", ffc=3133, nom="Grand Tour VTT « Traversée du Couserans Ouest »", region="Occitanie", massif="Couserans",
         type="traversee", jours="plusieurs", disciplines=["vtt"], niveau="exigeant",
         points=[P("Couserans", 42.981, 1.094)], ouvert=[4, 5, 6, 7, 8, 9, 10, 11], ideal=[5, 6, 7, 8, 9, 10],
         accroche="L'intégrale de la traversée du Couserans, dans les Pyrénées ariégeoises.",
         accrocheEn="The full Couserans traverse in the Ariège Pyrenees.",
         ouverture="Selon l'enneigement", ouvertureEn="Depending on snow"),
    # ---- Grand Est ----
    dict(id="tmv-vosges", nom="Traversée du Massif Vosgien à VTT (TMV®)", region="Grand Est", massif="Vosges",
         type="traversee", km=418, dplus=9370, jours="14 étapes", disciplines=["vtt"], niveau="sportif",
         points=[P("Wissembourg", 49.037, 7.946), P("Saverne", 48.741, 7.363), P("Châtenois", 48.272, 7.401), P("Thann", 47.807, 7.103)],
         ouvert=[4, 5, 6, 7, 8, 9, 10, 11], ideal=[5, 6, 7, 8, 9, 10],
         accroche="L'Alsace du nord au sud par les Vosges, de Wissembourg à Thann, balisée par la Ligue d'Alsace de cyclotourisme.",
         accrocheEn="Alsace north to south along the Vosges, Wissembourg to Thann, waymarked by the Alsace cycle-touring league.",
         ouverture="Hors neige sur les sommets", ouvertureEn="When the summits are free of snow",
         site="https://www.cyclinginalsace.com/mountain-biking/tmv-crossing-the-vosges-mountains-by-mountain-bike/",
         sources=["https://www.cyclinginalsace.com/mountain-biking/tmv-crossing-the-vosges-mountains-by-mountain-bike/"]),
    # ---- Bretagne / Normandie / Pays de la Loire / Centre / Île-de-France : les plus grands circuits VTT-FFC ----
    dict(id="ffc-2851", ffc=2851, nom="Tour de la baie du Mont-Saint-Michel", region="Bretagne", regions=["Bretagne", "Normandie"], massif="Baie du Mont-Saint-Michel",
         type="boucle", jours="1 à 2", disciplines=["vtt", "vttae"], niveau="sportif",
         points=[P("Baie du Mont-Saint-Michel", 48.534, -1.561)], ouvert=ALL, ideal=[3, 4, 5, 6, 7, 8, 9, 10],
         accroche="Le tour de la baie face au Mont-Saint-Michel, sur un circuit VTT-FFC balisé.",
         accrocheEn="Around the bay facing Mont-Saint-Michel on a marked FFC route.",
         ouverture="Ouvert toute l'année", ouvertureEn="Open all year"),
    dict(id="ffc-1047", ffc=1047, nom="Tour du Pays de Quimperlé", region="Bretagne", massif="Finistère sud",
         type="boucle", jours="1 à 3", disciplines=["vtt"], niveau="sportif",
         points=[P("Pays de Quimperlé", 47.970, -3.710)], ouvert=ALL, ideal=[3, 4, 5, 6, 7, 8, 9, 10],
         accroche="La plus longue boucle VTT-FFC de Bretagne (circuit noir), entre vallées et forêts du Finistère sud.",
         accrocheEn="Brittany's longest FFC MTB loop (black), through south Finistère valleys and forests.",
         ouverture="Ouvert toute l'année", ouvertureEn="Open all year"),
    dict(id="ffc-3937", ffc=3937, nom="Tour de la vallée de la Sée", region="Normandie", massif="Sud-Manche",
         type="boucle", jours="1 à 3", disciplines=["vtt"], niveau="sportif",
         points=[P("Vallée de la Sée", 48.697, -1.211)], ouvert=ALL, ideal=[3, 4, 5, 6, 7, 8, 9, 10],
         accroche="La plus longue boucle VTT-FFC de Normandie (circuit noir), dans le bocage du sud-Manche.",
         accrocheEn="Normandy's longest FFC MTB loop (black), through the south Manche countryside.",
         ouverture="Ouvert toute l'année", ouvertureEn="Open all year"),
    dict(id="ffc-3803", ffc=3803, nom="Tour des Alpes Mancelles", region="Pays de la Loire", massif="Alpes Mancelles",
         type="boucle", jours="1 à 2", disciplines=["vtt"], niveau="sportif",
         points=[P("Alpes Mancelles", 48.360, -0.078)], ouvert=ALL, ideal=[3, 4, 5, 6, 7, 8, 9, 10],
         accroche="Le relief étonnant des « Alpes Mancelles » sur la plus longue boucle VTT-FFC des Pays de la Loire.",
         accrocheEn="The surprising “Alpes Mancelles” hills on the longest FFC loop in Pays de la Loire.",
         ouverture="Ouvert toute l'année", ouvertureEn="Open all year"),
    dict(id="ffc-1564", ffc=1564, nom="Grand Tour du Ménétou Sancerrois", region="Centre-Val de Loire", massif="Sancerrois",
         type="boucle", jours="2 à 4", disciplines=["vtt"], niveau="sportif",
         points=[P("Sancerrois", 47.197, 2.399)], ouvert=ALL, ideal=[3, 4, 5, 6, 9, 10, 11],
         accroche="La plus longue boucle VTT-FFC du Centre-Val de Loire, à travers les vignobles du Sancerrois.",
         accrocheEn="The longest FFC loop in Centre-Val de Loire, through the Sancerre vineyards.",
         ouverture="Ouvert toute l'année", ouvertureEn="Open all year"),
    dict(id="ffc-3401", ffc=3401, nom="Grand Raid de Seine-et-Marne", region="Île-de-France", massif="Seine-et-Marne",
         type="boucle", jours="1 à 2", disciplines=["vtt"], niveau="sportif",
         points=[P("Seine-et-Marne", 48.789, 2.908)], ouvert=ALL, ideal=[3, 4, 5, 6, 7, 8, 9, 10],
         accroche="Le plus long circuit VTT-FFC d'Île-de-France, en Seine-et-Marne.",
         accrocheEn="The longest FFC MTB route in Île-de-France, in Seine-et-Marne.",
         ouverture="Ouvert toute l'année", ouvertureEn="Open all year"),
]

ALERT_RX = re.compile(r"ATTENTION\s*:?\s*(.*?)(?:<br\s*/?>\s*<br\s*/?>|$)", re.S | re.I)


def clean(s):
    s = re.sub(r"<br\s*/?>", "\n", s or "")
    s = re.sub(r"<[^>]+>", "", s)
    return html.unescape(s).strip()


def geotrek(i):
    with urllib.request.urlopen(GEOTREK % i, timeout=40) as r:
        return json.load(r)


def main():
    out_repo = sys.argv[1] if len(sys.argv) > 1 else "../mtb-explorer-cartes"
    today = datetime.date.today().isoformat()
    items = []
    for s in SORTIES:
        s = dict(s)
        if s.get("ffc"):
            try:
                d = geotrek(s["ffc"])
                s["km"] = round(d["length_2d"] / 1000)
                s["dplus"] = int(d["ascent"])
                if d.get("max_elevation"):
                    s["altMax"] = int(d["max_elevation"])
                s["gpx"] = d.get("gpx")
                m = ALERT_RX.search(d.get("description_teaser") or "")
                if m:
                    s["alerte"] = clean(m.group(1))[:600]
                    s["alerteMaj"] = today
            except Exception as e:  # source tombée : on garde ce qu'on a
                print("Geotrek", s["ffc"], "indisponible :", e, file=sys.stderr)
            s.setdefault("site", FFC_PAGE % s["ffc"])
            s.setdefault("sources", [FFC_PAGE % s["ffc"]])
            if s.get("ffcVttae"):
                s["siteVttae"] = FFC_PAGE % s["ffcVttae"]
        items.append(s)
    data = {"version": 1, "maj": today,
            "licence": "Sélection MTB Explorer. Chiffres et dates d'ouverture : sources officielles citées (FFC, départements, offices de tourisme).",
            "sorties": items}
    path = os.path.join(out_repo, "mythiques", "sorties.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(len(items), "sorties ->", path)


if __name__ == "__main__":
    main()
