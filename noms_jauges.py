"""
Noms absurdes des paliers de TOUTES les jauges du HUD.

Chaque liste : (seuil, nom). Le nom affiché est celui du dernier seuil atteint.
Pour changer un nom ou ajouter un palier, il suffit de modifier ces listes.
(Les états d'ivresse sont dans ivresse.py -> ETATS, les états de nicotine dans
competences.py -> ETATS_NIC, les titres de madness dans combat.py -> TITRES.)
"""

# concentration (0 -> 1, le boost de la clope)
CONCENTRATION = [
    (0.00, 'Poisson rouge'),
    (0.15, 'Neurone allumé'),
    (0.40, 'Cerveau en 4K'),
    (0.70, 'Sherlock de PMU'),
]

# aura (0 -> 100, seulement quand on sait fumer)
AURA = [
    (0, 'Papier peint'),
    (10, 'Petit mystère'),
    (30, 'Regard de braise'),
    (55, 'James Dean de supérette'),
    (80, 'Rayonnement nucléaire'),
]

# tete qui tourne (0 -> 1)
TETE = [
    (0.00, 'Léger tangage'),
    (0.25, 'Toupie molle'),
    (0.50, 'Manège de fête foraine'),
    (0.75, 'Machine à laver en essorage'),
]

# detente alcool + clope (0 -> 1)
DETENTE = [
    (0.00, 'Épaules qui descendent'),
    (0.25, 'Chamallow tiède'),
    (0.50, 'Méduse en vacances'),
    (0.75, 'Flaque zen'),
]

# vessie (0 -> 1, on peut pisser a partir de 0,5)
VESSIE = [
    (0.00, 'Désert du Sahara'),
    (0.20, 'Ça clapote'),
    (0.50, 'Barrage sous pression'),
    (0.75, 'Alerte orange'),
    (0.90, 'Chutes du Niagara imminentes'),
]

# nausee (0 -> 1, affichee a partir de 0,12)
NAUSEE = [
    (0.00, 'Gargouillis suspects'),
    (0.35, 'Mal de mer sur le trottoir'),
    (0.60, 'Ça remonte'),
    (0.85, 'Point de non-retour'),
]

# points de vie (fraction 0 -> 1)
PV = [
    (0.00, "Plus qu'un souffle"),
    (0.12, 'Puzzle humain'),
    (0.30, 'Steak haché'),
    (0.50, 'Ça pique'),
    (0.75, 'Quelques bleus'),
    (0.97, "Intact (pour l'instant)"),
]

# argent (en euros)
ARGENT = [
    (0.0, 'Même pas un chewing-gum'),
    (0.01, 'Fond de poche'),
    (3.0, 'Budget canette'),
    (10.0, 'Classe moyenne du trottoir'),
    (25.0, 'Riche pour un mardi'),
    (60.0, 'Crésus du caniveau'),
    (150.0, 'Loup de Wall Street en sweat'),
]

# soupcons du gerant du Pakpak (0 -> 1)
SOUPCONS = [
    (0.00, 'Fantôme du rayon'),
    (0.25, 'Client un peu louche'),
    (0.50, 'Sourcil levé'),
    (0.75, 'Regard de faucon'),
    (0.95, 'Grillé comme une merguez'),
]

# forcer un antivol de velo (0 -> 1)
ANTIVOL = [
    (0.00, 'Cadenas têtu'),
    (0.35, 'Ça grince'),
    (0.70, 'Presque libre'),
]

# place dans la file de la boite (en fraction : 0 = tout devant, 1 = tout au fond)
FILE = [
    (0.00, 'Presque VIP'),
    (0.25, 'Ça sent la piste'),
    (0.50, 'Milieu de peloton'),
    (0.80, 'Au fond du trou'),
]

# cannabis (taffes, 0 -> 30)
CANNABIS = [
    (0, 'Petite fumette'),
    (4, 'Sourire niais'),
    (9, 'Yeux de lapin'),
    (14, 'Philosophe du canapé'),
    (20, 'Yeux rouges XXL'),
    (25, 'Paupières en plomb'),
    (29, 'Dodo imminent'),
]

# cocaine (traces dans la soiree, 0 -> 10)
COKE = [
    (0, 'Nez poudré'),
    (2.5, 'Turbo nasal'),
    (5, 'Requin de Wall Street'),
    (7, 'Cœur à 180 BPM'),
    (8.5, 'Zone rouge'),
]

# taz (tolerance)
TAZ = [
    (0, 'Câlin universel'),
    (.35, 'Mâchoire de pitbull'),
    (.7, 'Dauphin fatigué'),
    (1.0, 'Plus rien ne marche'),
]

# LSD (avancement du trip, 0 -> 1)
LSD = [
    (0, 'Ça monte...'),
    (.15, 'Les murs respirent'),
    (.35, 'Licornes en vue'),
    (.75, 'Redescente cosmique'),
]

# poppers (secondes restantes)
POPPERS = [
    (0, 'Ça retombe'),
    (5, 'Tête de tomate'),
    (11, 'Fusée humaine'),
]

# crise blanche (secondes restantes)
BLANC = [
    (0, 'Ça revient doucement'),
    (20, 'Blanc comme un cachet'),
    (45, 'Fantôme du trottoir'),
    (70, 'Mode linceul'),
]

# le monde tourne (alcool + joint, 0 -> 1)
TOURNIS = [
    (0, 'Léger roulis'),
    (.35, 'Manège de foire'),
    (.65, 'Tambour de machine à laver'),
]

# titres de niveau d'experience (index = niveau ; au-dela du dernier, on garde le dernier)
NIVEAUX = {
    'alcool': ['', 'Buveur de Champomy', 'Touriste du houblon', 'Habitué du comptoir', 'Foie en kevlar',
               'Éponge diplômée', 'Sommelier de caniveau', 'Légende du zinc'],
    'nicotine': ['', 'Tousseur amateur', 'Fumeur du dimanche', 'Pause-clope professionnel', 'Cheminée de quartier',
                 'Dragon de la rue', 'Sage enfumé', 'Légende du cendrier'],
    'cannabis': ['', 'Touche-à-tout du bédo', 'Fumeur de parc', 'Rouleur du dimanche', 'Chimiste du canapé',
                 'Sage de la fumette', 'Gourou du tonc', 'Légende du bang'],
    'debrouille': ['', 'Touriste égaré', 'Petit malin', 'Renard du trottoir', 'Ninja de supérette',
                   'Arsène Lupin du dimanche', 'Fantôme du quartier', 'Roi de la débrouille'],
    'coke': ['', 'Renifleur timide', 'Narine du samedi', 'Aspirateur de soirée', 'Tony du pauvre',
             'Turbo-narine', 'Pablo du quartier', 'Légende de la poudre'],
    'taz': ['', 'Câlineur débutant', 'Mâchouilleur', 'Ami de tout le monde', 'Pupilles XXL',
            'Machine à danser', 'Love-guru', 'Légende du dancefloor'],
    'lsd': ['', 'Touriste du buvard', 'Voyageur', 'Voit des sons', 'Ami des licornes', 'Philosophe cosmique',
            'Chaman du canapé', 'Légende interdimensionnelle'],
    'poppers': ['', 'Renifleur de flacon', 'Tête qui tourne', 'Rush hour', 'Fusée de poche', 'Pilote de chasse',
                'Moteur V8', 'Légende du flacon'],
}


def nom(table, v):
    """nom du palier atteint par la valeur v."""
    n = table[0][1]
    for seuil, nm in table:
        if v >= seuil - 1e-9:
            n = nm
    return n


def titre_niveau(cle, niv):
    L = NIVEAUX.get(cle, [''])
    return L[max(0, min(len(L) - 1, int(niv)))]
