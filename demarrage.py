# -*- coding: utf-8 -*-
"""
DÉMARRAGE (V17) : l'ordre dans lequel les modules du jeu sont mis en route, écrit à UN seul endroit.
Chaque ligne : (module, ce qui doit être prêt avant lui). L'ordre est vérifié au lancement : un module lancé
deux fois, ou avant ce dont il a besoin, arrête le jeu tout de suite avec un message clair (en version 15, deux
bugs venaient de cet ordre : les effets d'écran coupés, et l'inventaire lancé deux fois).
"""
ORDRE = [
    ('papiers', ()),
    ('telephone', ()),
    ('cannabis', ()),
    ('magasin', ()),
    ('corps', ()),
    ('taz', ('corps',)),
    ('taz_jeu', ('taz',)),
    ('inventaire', ('magasin',)),
    ('nicotine', ()),
    ('toilettes', ()),
    ('soiree', ('corps', 'taz', 'nicotine')),      # le shader d'écran lit le taz, le corps et la nicotine dès le départ
    ('police', ()),
    ('vie', ()),
    ('gens', ()),
    ('dialogues', ()),
    ('combat', ()),
    ('objets', ()),
    ('boite', ()),
    ('competences', ()),
    ('sauvegarde', ('competences',)),               # la sauvegarde remet les niveaux et les rangs des compétences
    ('substances', ()),
    ('voix', ()),
    ('son', ()),
    ('parole', ('voix', 'son')),                    # V29 : tour de parole, distance, texte calé sur la voix
    ('expressions', ()),
    ('roulage', ()),
    ('trace_coke', ()),
    ('cle_coke', ()),
    ('briquet', ()),
    ('vue_fp', ()),
    ('apparence', ()),
    ('appart', ('apparence',)),
    ('club', ('boite',)),
    ('scenarios', ('dialogues',)),
    ('nuit', ('sauvegarde', 'son', 'appart')),     # V19 : l'heure, les moments de la nuit, la fin de soirée
    ('programme', ('sauvegarde', 'dialogues')),     # V20 : type de nuit (humeur du videur), déblocages
    ('memoire', ('programme', 'club', 'nuit')),     # V20 : les gens se souviennent de toi
]
FAITS = []


def lancer(G):
    for nom, avant in ORDRE:
        if nom in FAITS:
            raise RuntimeError('demarrage : « %s » est lancé deux fois' % nom)
        for a in avant:
            if a not in FAITS:
                raise RuntimeError('demarrage : « %s » a besoin de « %s », qui n\'est pas encore prêt' % (nom, a))
        mod = getattr(G, nom)
        if nom == 'voix':
            mod.init(G, G.ICI)
        else:
            mod.init(G)
        FAITS.append(nom)
    G.club.creer_bouteilles()
    G.toilettes.creer()                             # les portes des cabines (ouvrir, fermer, verrouiller)
