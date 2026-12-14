# -*- coding: utf-8 -*-
"""
LE PROGRAMME DU VELOURS (V20) : chaque nuit a son ambiance, et des choses se débloquent au fil des soirées.
- Jeudi : soirée étudiante (boissons moins chères, videur détendu, que des étudiants).
- Vendredi : le vendredi classique... ou, un vendredi sur deux une fois débloquée, la nuit hard techno
  (musique hard techno, piste rouge et blanche, teufeurs partout).
- Samedi : la grosse soirée (boîte blindée, prix gonflés, videur intraitable).
- Ce qui se débloque : la nuit hard techno, des fringues dans l'appart (sweat du Velours, t-shirt hard techno,
  la veste trouvée sur un banc). Annoncé sur l'écran du lendemain.
La foule de la rue reste la même d'une nuit à l'autre (c'est ton quartier) ; celle de la boîte change.
"""
import json
import os
import random

ICI = os.path.dirname(os.path.abspath(__file__))
G = None

TYPES = {
    'etudiante': dict(cle='etudiante', nom='Soirée étudiante', jour='jeudi',
                      pitch="Jeudi étudiant : boissons à -40 %, videur détendu, partiels oubliés.",
                      prix=.6, humeur=1, danseurs=12,
                      archs=['etudiant', 'etudiant', 'etudiant', 'hipster', 'teufeur', 'skateur'],
                      piste=None, musique=None,
                      dj="Bienvenue à la SOIRÉE ÉTUDIANTE ! Les partiels ? Connais pas !"),
    'classique': dict(cle='classique', nom='Vendredi au Velours', jour='vendredi',
                      pitch="Le vendredi classique du Velours.", prix=1.0, humeur=0, danseurs=12,
                      archs=['influenceur', 'teufeur', 'etudiant', 'cadre', 'hipster', 'vieux_beau'],
                      piste=None, musique=None, dj="Bonsoir le Velours ! C'est VENDREDI !"),
    'grosse': dict(cle='grosse', nom='Samedi : grosse soirée', jour='samedi',
                   pitch="Samedi : boîte blindée, prix gonflés, videur intraitable.", prix=1.3, humeur=-1,
                   danseurs=16, archs=['influenceur', 'cadre', 'vieux_beau', 'influenceur', 'hipster', 'teufeur'],
                   piste=None, musique=None, dj="SAMEDI SOIIIIR ! Le Velours est BLINDÉ !"),
    'techno': dict(cle='techno', nom='Nuit hard techno', jour='vendredi',
                   pitch="Vendredi hard techno : 150 BPM jusqu'à la fermeture, piste rouge, teufeurs partout.",
                   prix=1.0, humeur=0, danseurs=14,
                   archs=['teufeur', 'teufeur', 'teufeur', 'teufeur', 'punk', 'gothique', 'etudiant'],
                   piste=['#ff2a2a', '#ffffff', '#ff5a1f', '#ff2a6a'], musique='techno',
                   dj="HARD TECHNO ! 150 BPM ! LES MAINS EN L'AIR !"),
}
SEMAINE = ['etudiante', 'classique', 'grosse']
FILE = {   # V24 : ce qu'on entend dans la file selon la soirée
    'etudiante': ["J'ai un partiel à 8 h. Je suis là quand même. C'est ça, le courage.",
                  "La pinte à 3 €, c'est le seul cours où je suis assidu.", "Tu crois qu'ils prennent la carte étudiante ?",
                  "Mon prof de stats est dans la file. Je me cache derrière toi."],
    'classique': ["Vendredi, enfin. J'ai travaillé 40 heures pour vivre ces 4 heures.", "On rentre à 2 h. Promis. Bon, 3 h.",
                  "Il paraît que le DJ ce soir, c'est le cousin du barman."],
    'grosse': ["Samedi, c'est blindé. Une heure de queue pour un mojito à 12 €. Le rêve.",
               "Le videur a refusé un mec en mocassins. Je tremble pour mes chaussures.",
               "Elle a 200 000 abonnés, elle. Elle passera avant nous, tu vas voir."],
    'techno': ["150 BPM minimum, sinon je dors debout.", "J'ai des bouchons d'oreille. Je les mettrai jamais.",
               "La dernière fois, le kick m'a remis le dos en place. Mieux qu'un kiné."],
}

# (clé, ce qui est débloqué, condition lisible)
DEBLOCAGES = [
    ('techno', "La nuit hard techno au Velours (un vendredi sur deux)", "après 3 soirées"),
    ('veste_aube', "Fringue : la veste trouvée sur un banc", "se réveiller sur un banc"),
    ('tshirt_techno', "Fringue : le t-shirt « Hard Techno Only »", "finir une nuit hard techno"),
    ('sweat_velours', "Fringue : le sweat « Le Velours »", "après 5 soirées"),
]
ETAT = dict(stats={}, n=1, soir=TYPES['classique'], debloques=set(), test=False, dj_dit=False)


def lire_sauvegarde():
    """lu tout au début (avant que le monde soit créé) : le nombre de soirées, les déblocages, la mémoire."""
    try:
        with open(os.path.join(ICI, 'sauvegarde.json'), encoding='utf-8') as f:
            return (json.load(f).get('stats') or {})
    except Exception:
        return {}


def type_de_la_nuit(n, debloques):
    k = SEMAINE[(n - 1) % 3]
    semaine = (n - 1) // 3
    if k == 'classique' and 'techno' in debloques and semaine % 2 == 1:
        k = 'techno'
    return TYPES[k]


def preparer(test=False):
    ETAT['test'] = test
    st = {} if test else lire_sauvegarde()
    ETAT['stats'] = st
    ETAT['debloques'] = set(st.get('debloques') or [])
    ETAT['n'] = int(st.get('soirees', 0) or 0) + 1
    ETAT['soir'] = TYPES['classique'] if test else type_de_la_nuit(ETAT['n'], ETAT['debloques'])
    if test and os.environ.get('NEV_SOIR') in TYPES:          # tests : on peut forcer le type de nuit
        ETAT['soir'] = TYPES[os.environ['NEV_SOIR']]
    return ETAT['soir']


def soir():
    return ETAT['soir']


def rng_soir():
    """tirage propre à la nuit (la boîte change d'une nuit à l'autre, la rue reste la même)."""
    return random.Random(1000 + ETAT['n'] * 31 + sum(map(ord, ETAT['soir']['cle'])))


def couleurs_piste(defaut):
    p = ETAT['soir'].get('piste')
    if not p:
        return defaut
    from ursina import color
    return [color.hex(c) for c in p]


def prix(x):
    if not x:
        return x
    return max(1.0, round(x * ETAT['soir']['prix'] * 2) / 2.0)


def debloque(cle):
    return cle in ETAT['debloques']


def init(g):
    global G
    G = g
    if not ETAT['test']:
        try:
            ETAT['debloques'] |= set(G.sauvegarde.STATS.get('debloques') or [])
        except Exception:
            pass
    try:
        G.dialogues.ETAT['videur']['humeur'] += ETAT['soir']['humeur']
    except Exception:
        pass
    try:                                                    # V24 : la file d'attente parle de la soirée du jour
        G.QUEUE_LINES.extend(FILE.get(ETAT['soir']['cle'], []))
    except Exception:
        pass


def maj(dt):
    """le DJ annonce la soirée la première fois que tu entres dans la boîte."""
    if not ETAT['dj_dit'] and G.JS.get('in_club') and G.game.get('started'):
        ETAT['dj_dit'] = True
        try:
            G.dj.dire(ETAT['soir']['dj'], 4.0, '#ff4fd8')
        except Exception:
            pass


def nouveaux_deblocages(b):
    """à la fin de la nuit : ce qui vient de se débloquer (gardé dans la sauvegarde)."""
    n = b.get('n', 1)
    gagnes = []
    conds = {
        'techno': n >= 3,
        'veste_aube': b.get('cause') == 'aube',
        'tshirt_techno': ETAT['soir']['cle'] == 'techno',
        'sweat_velours': n >= 5,
    }
    for cle, label, _ in DEBLOCAGES:
        if conds.get(cle) and cle not in ETAT['debloques']:
            ETAT['debloques'].add(cle)
            gagnes.append((cle, label))
    try:
        G.sauvegarde.STATS['debloques'] = sorted(ETAT['debloques'])
    except Exception:
        pass
    return gagnes


def a_venir():
    """les déblocages pas encore obtenus (pour l'écran du lendemain)."""
    return [(label, cond) for cle, label, cond in DEBLOCAGES if cle not in ETAT['debloques']]
