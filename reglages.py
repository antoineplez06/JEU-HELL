# -*- coding: utf-8 -*-
"""
REGLAGES - parametres du joueur, sauvegardes dans reglages.json a cote du jeu.
"""
import json
import os
import copy

FICHIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reglages.json')

# actions -> [touche principale, touche secondaire]
ACTIONS = [
    ('avancer', 'Avancer'),
    ('reculer', 'Reculer'),
    ('gauche', 'Aller à gauche'),
    ('droite', 'Aller à droite'),
    ('sauter', 'Sauter (sur un vélo, un skate... : figure)'),
    ('courir', 'Courir'),
    ('interagir', 'Interagir : parler, prendre, acheter, monter, s\'asseoir'),
    ('frapper', 'Frapper'),
    ('boire', 'Utiliser ce que tu tiens : boire, fumer... (maintenir = cul sec)'),
    ('pousser', 'Pousser quelqu\'un'),
    ('lancer', 'Lancer ce que tu tiens'),
    ('objet_suivant', 'Objet suivant'),
    ('objet_precedent', 'Objet précédent'),
    ('crier', 'Crier (sur un véhicule : klaxon / sonnette)'),
    ('danser', 'Danser (encore = autre danse)'),
    ('pisser', 'Pisser'),
    ('cacher', 'Cacher dans le caleçon / ressortir'),
    ('tomber', 'Se laisser tomber (maintenir)'),
    ('afficher_hud', 'Tout afficher (maintenir)'),
    ('competences', 'Arbre de compétences'),
    ('telephone', 'Sortir / ranger le téléphone'),
    ('rouler', 'Rouler (assis sur un banc, avec le matos)'),
    ('delire', 'Délire (sous substances : des idées à la con selon l\'endroit)'),
    ('mains_vides', 'Ranger ce que tu tiens (mains vides)'),
    ('papiers', 'Regarder tes papiers (carte d\'identité)'),
    ('vue', 'Vue 1re / 3e personne'),
]

VERSION = 6        # v6 : touches simplifiees, une touche = une action (clic gauche = frapper, F = pousser, G = lancer)

DEFAUT = {
    'version': VERSION,
    'sensibilite': 1.0,
    'controles_assistes': True,
    'premiere_personne': False,
    'inverser_y': False,
    'fov': 72,
    'distance_camera': 7.0,
    'camera_auto': True,
    'tremblements': True,
    'courir_bascule': False,
    'plein_ecran': True,
    'afficher_fps': False,
    'aide_touches': True,
    'astuces': True,
    'indicateur': True,
    'taille_ui': 1.0,
    'effets_ivresse': 1.0,
    'fxaa': True,
    'voix': True,
    'volume_voix': .8,
    'volume_musique': .8,
    'volume_effets': .9,
    'volume_ambiance': .7,
    'limite_fps': 'illimite',
    'style_bd': True,
    'touches': {
        'avancer': ['z', 'up arrow'],
        'reculer': ['s', 'down arrow'],
        'gauche': ['q', 'left arrow'],
        'droite': ['d', 'right arrow'],
        'sauter': ['space', ''],
        'courir': ['left shift', ''],
        'interagir': ['e', ''],
        'frapper': ['left mouse', ''],
        'boire': ['right mouse', ''],
        'pousser': ['f', ''],
        'lancer': ['g', ''],
        'objet_suivant': ['scroll down', ''],
        'objet_precedent': ['scroll up', ''],
        'crier': ['r', ''],
        'danser': ['b', ''],
        'pisser': ['x', ''],
        'cacher': ['a', ''],
        'tomber': ['c', ''],
        'afficher_hud': ['tab', ''],
        'competences': ['k', ''],
        'telephone': ['t', ''],
        'rouler': ['j', ''],
        'delire': ['n', ''],
        'mains_vides': ['h', ''],
        'papiers': ['i', ''],
        'vue': ['v', 'f5'],
    },
}

NOMS_TOUCHES = {
    'left mouse': 'Clic gauche', 'right mouse': 'Clic droit', 'middle mouse': 'Clic molette',
    'space': 'Espace', 'left shift': 'Maj', 'right shift': 'Maj droite', 'shift': 'Maj',
    'left control': 'Ctrl', 'right control': 'Ctrl droit', 'control': 'Ctrl',
    'left alt': 'Alt', 'right alt': 'Alt Gr', 'alt': 'Alt', 'tab': 'Tab', 'enter': 'Entrée',
    'backspace': 'Retour', 'up arrow': 'Flèche haut', 'down arrow': 'Flèche bas',
    'left arrow': 'Flèche gauche', 'right arrow': 'Flèche droite', 'caps lock': 'Verr. Maj',
    'scroll up': 'Molette haut', 'scroll down': 'Molette bas',
    '': '-',
}


def nom_touche(k):
    if k in NOMS_TOUCHES:
        return NOMS_TOUCHES[k]
    return k.upper() if len(k) <= 2 else k.capitalize()


def charger():
    r = copy.deepcopy(DEFAUT)
    try:
        with open(FICHIER, 'r', encoding='utf-8') as f:
            data = json.load(f)
        ancienne = data.get('version', 0) < VERSION
        for k, v in data.items():
            if k == 'version':
                continue
            if k == 'touches':
                # ancien fichier : les touches ont change, on garde celles par defaut
                if isinstance(v, dict) and not ancienne:
                    for a, keys in v.items():
                        if a in r['touches'] and isinstance(keys, list) and len(keys) == 2:
                            r['touches'][a] = [str(keys[0]), str(keys[1])]
            elif k in r and type(v) is type(r[k]):
                r[k] = v
            elif k in r and isinstance(r[k], float) and isinstance(v, int):
                r[k] = float(v)
    except Exception:
        pass
    return r


def sauver(r):
    try:
        with open(FICHIER, 'w', encoding='utf-8') as f:
            json.dump(r, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print('Impossible de sauver les reglages :', e)


def reinitialiser_touches(r):
    r['touches'] = copy.deepcopy(DEFAUT['touches'])
