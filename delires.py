# -*- coding: utf-8 -*-
"""
DÉLIRES (V14) : sous substances, ta tête te propose des conneries (touche N). Ce qui est proposé dépend de ce que
tu as pris ET de ce qu'il y a autour de toi (une poubelle, une voiture garée, un lampadaire, un banc, des pigeons,
la route, quelqu'un à côté...). 25 délires, chacun avec son animation, ses répliques et la réaction des gens.
"""
import math
import random
import numpy as np
from ursina import Entity, Vec3, color, held_keys

import poses_delires as PD

G = None
rng = random.Random(1717)
ETAT = dict(actif=None, u=0.0, cible=None, etape=0, compte=0, bulle_t=0.0, reac_t=0.0, cap=0.0, y=0.0,
            rot=None, couvercle=None, boite=None, fin_auto=None, x0=0.0, z0=0.0, sortie_ok=0.0, piece_t=0.0)
VOITURES = [(19.0, 6.0, 0.0), (27.0, 12.5, 180.0)]
FONTAINE = (23.0, -17.0)
SEUILS = dict(alcool=.3, joint=.3, coke=.25, taz=.22, lsd=.22, pop=.3, descente=.35)

# id : (libellé, substances (au moins une), lieu, pose, durée (None = jusqu'à ce que tu bouges), madness)
DEFS = {
    'poubelle': ("Te cacher dans la poubelle", ('alcool', 'joint', 'lsd', 'coke'), 'poubelle', 'poubelle', None, 25),
    'sous_voiture': ("Faire une sieste sous la voiture", ('alcool', 'descente', 'joint'), 'voiture', 'sous_voiture',
                     None, 30),
    'calin': ("Faire un câlin au lampadaire", ('taz', 'alcool'), 'lampadaire', 'calin', None, 15),
    'arbre': ("Faire un câlin à l'arbre", ('joint', 'taz', 'lsd'), 'arbre', 'arbre', None, 10),
    'roi': ("Monter sur le banc : « JE SUIS LE ROI DU MONDE ! »", ('coke', 'alcool'), 'banc', 'roi', 6.0, 30),
    'reflet': ("Parler à ton reflet dans la fontaine", ('lsd', 'joint'), 'fontaine', 'reflet', None, 15),
    'pigeons': ("Parler aux pigeons", ('joint', 'lsd', 'alcool'), 'pigeons', 'pigeons', None, 12),
    'applaudir': ("Applaudir les voitures qui passent", ('taz', 'alcool'), 'route', 'applaudir', 7.0, 12),
    'stop': ("Faire du stop (direction : n'importe où)", ('lsd', 'alcool'), 'route', 'stop', 9.0, 10),
    'vitrine': ("Faire des grimaces à la vitrine", ('coke', 'lsd', 'alcool'), 'vitrine', 'vitrine', 6.0, 8),
    'avion': ("Faire l'avion", ('taz', 'coke', 'alcool'), None, 'avion', 6.0, 15),
    'etoiles': ("T'allonger et compter les étoiles", ('joint', 'lsd'), None, 'etoiles', None, 10),
    'ange': ("Faire l'ange sur le bitume", ('alcool', 'taz'), None, 'ange', 7.0, 18),
    'pompes': ("Faire des pompes, là, maintenant", ('coke',), None, 'pompes', 8.0, 15),
    'salto': ("Tenter un salto arrière", ('coke', 'alcool'), None, 'salto', None, 25),
    'air_guitar': ("Solo d'air guitar", ('coke', 'alcool', 'taz'), None, 'air_guitar', 7.0, 15),
    'poule': ("La danse de la poule", ('alcool',), None, 'poule', 6.0, 20),
    'loup': ("Hurler à la lune", ('alcool', 'lsd'), None, 'loup', 4.0, 15),
    'mains': ("Fixer tes mains (elles sont fascinantes)", ('lsd', 'joint'), None, 'mains', 8.0, 5),
    'machoire': ("Mâchouiller dans le vide", ('taz',), None, 'machoire', 5.0, 5),
    'tourner': ("Tourner sur toi-même jusqu'à tomber", ('alcool', 'taz', 'lsd'), None, 'tourner', 5.0, 20),
    'statue': ("Faire la statue vivante (les gens donnent des pièces ?)", ('joint', 'lsd', 'taz'), None, 'statue',
               None, 10),
    'chanter': ("Chanter à tue-tête", ('alcool', 'taz'), None, 'chanter', 7.0, 15),
    'philo': ("Lui expliquer le sens de la vie", ('joint', 'lsd'), 'pnj', 'philo', 6.0, 12),
    'massage': ("Lui proposer un massage des épaules", ('taz',), 'pnj', 'massage', 6.0, 18),
}
ORDRE = ['poubelle', 'sous_voiture', 'calin', 'arbre', 'roi', 'reflet', 'pigeons', 'applaudir', 'stop', 'vitrine',
         'philo', 'massage', 'salto', 'avion', 'etoiles', 'ange', 'pompes', 'air_guitar', 'poule', 'loup', 'mains',
         'machoire', 'tourner', 'statue', 'chanter']
LIGNES = {
    'poubelle': ["Personne me verra ici.", "Je suis un ninja des ordures.", "Ça sent la banane... et le regret."],
    'sous_voiture': ["Juste cinq minutes...", "Elle est confortable cette route.", "Zzz..."],
    'calin': ["Toi au moins tu me juges pas...", "T'es tellement grand et fort.", "Je t'aime, lampadaire."],
    'arbre': ["Je sens tes vibrations, frère.", "On est pareils, toi et moi.", "Merci pour l'oxygène, sérieux."],
    'roi': ["JE SUIS LE ROI DU MONDE !", "VOUS ÊTES TOUS MES SUJETS !", "INCLINEZ-VOUS !"],
    'reflet': ["T'es qui, toi ?", "Arrête de m'imiter !", "Il est beau, le mec dans l'eau."],
    'pigeons': ["Toi, t'es le chef. Je le sens.", "Roucou... roucou ?", "Vous en pensez quoi de la société ?"],
    'applaudir': ["BRAVO LES VOITURES !", "Quelle conduite, magnifique !", "ALLEZ ALLEZ ALLEZ !"],
    'stop': ["Paris ? Marseille ? N'importe où !", "Je paie l'essence en câlins !", "Arrêtez-vous, j'suis gentil !"],
    'vitrine': ["T'es trop beau.", "Mon visage... il fond ?", "Bouh !"],
    'avion': ["VRRRRRRRRR !", "Tour de contrôle, j'arrive !", "Attachez vos ceintures !"],
    'etoiles': ["Elles sont trop belles...", "On est tout petits, en vrai."],
    'ange': ["Je suis un ange de bitume !", "Regardez, je vole... couché !"],
    'air_guitar': ["♪ NIIIIIN NIN NIN ♪", "♪ WOUAAAAAAAH ♪", "MERCI PARIS !"],
    'poule': ["COT COT CODEC !", "COT... COT... CODÉÉÉC !", "Je suis une poule. Respectez."],
    'loup': ["AWOUUUUUUUUH !", "AOUUUUUH... *tousse*"],
    'mains': ["Mes mains... elles respirent.", "J'ai combien de doigts, là ?", "C'est quoi des mains, en vrai ?"],
    'machoire': ["*crrr crrr*", "Ma mâchoire fait sa vie...", "J'arrête pas de mâcher, c'est normal ?"],
    'tourner': ["Wouhouuuu !", "Le monde tourne... ou c'est moi ?"],
    'statue': ["...", "(je suis une statue)"],
    'chanter': ["♪ JE VEUX ÊTRE UN HOMME HEUREUX ♪", "♪ ALLUMEZ LE FEUUU ♪", "♪ LA LA LAAAAA ♪"],
    'philo': ["En fait... on est tous des étoiles, tu vois ?", "Le temps, c'est juste une idée.",
              "Si un arbre tombe dans la forêt et que personne l'entend..."],
    'massage': ["Détends-toi, je gère.", "T'es tout noué, là.", "Je sens la tension, frère."],
}
REACS = {
    'poubelle': ["Y a quelqu'un dans la poubelle ?!", "Euh... ça va là-dedans ?", "La poubelle me regarde."],
    'sous_voiture': ["Il dort sous la bagnole, lui...", "C'est ta voiture au moins ?"],
    'calin': ["Il fait un câlin au lampadaire...", "Trop mignon.", "Je filme, attends."],
    'arbre': ["Un câlin à un arbre... ok.", "Il est perché, lui."],
    'roi': ["Descends de là !", "Vive le roi ! Hahaha !", "N'importe quoi..."],
    'pigeons': ["Il parle aux pigeons...", "Ils lui répondent ?!"],
    'applaudir': ["Pourquoi il applaudit les voitures ?", "Hahaha, il est fou."],
    'stop': ["Personne va s'arrêter, frère.", "Bonne chance..."],
    'avion': ["Attention, avion !", "Il se prend pour un Airbus..."],
    'ange': ["Il fait l'ange sur le trottoir...", "Lève-toi, c'est sale !"],
    'pompes': ["Il fait des pompes à 3 h du mat'...", "Allez, encore une !"],
    'air_guitar': ["Énorme solo !", "Hahaha, rockstar !"],
    'poule': ["C'est quoi ce délire ?", "COT COT ! Hahaha !"],
    'loup': ["Il se prend pour un loup...", "Chut, y a des gens qui dorment !"],
    'chanter': ["TA GUEULE !", "♪ La la laaa ♪", "Faux ! Tout faux !"],
    'tourner': ["Il va tomber...", "Et... il tombe."],
    'statue': ["Elle est réussie, la statue.", "Il bouge pas du tout, c'est fou."],
    'machoire': ["Il mâche quoi, là ?"],
    'mains': ["Il regarde ses mains depuis 5 minutes..."],
    'vitrine': ["Il fait des grimaces à la vitrine..."],
    'etoiles': ["Il compte les étoiles, couché par terre..."],
}


def init(g):
    global G
    G = g


def actif():
    return ETAT['actif'] is not None


_CACHE = dict(t=-9.0, n=0)


def nb_dispo():
    t = G.game['t']
    if t - _CACHE['t'] > .5 or t < _CACHE['t']:
        _CACHE['t'] = t
        try:
            _CACHE['n'] = len(disponibles())
        except Exception:
            _CACHE['n'] = 0
    return _CACHE['n']


def _k(f=None):
    f = f if f is not None else G.soiree.fx()
    k = G.demarche.intensites(f)
    k['alcool'] = max(k['alcool'], min(1.0, G.soiree.IV.bac / 1.5))
    return k


# ---------------------------------------------------------------------------------------------- les lieux
def _lieu(lieu, j):
    """la cible la plus proche pour ce lieu, ou None."""
    if lieu is None:
        return ()
    best, bd = None, 1e9
    if lieu == 'poubelle':
        for o in G.objets.OBJS:
            if o.kind == 'poubelle' and not o.tombe:
                d = math.hypot(o.x - j.x, o.z - j.z)
                if d < 1.6 and d < bd:
                    best, bd = o, d
    elif lieu == 'voiture':
        for v in VOITURES:
            d = math.hypot(v[0] - j.x, v[1] - j.z)
            if d < 3.4 and d < bd:
                best, bd = v, d
    elif lieu == 'lampadaire':
        for (x, z) in G.D.DATA.get('poteaux', []):
            d = math.hypot(x - j.x, z - j.z)
            if d < 1.6 and d < bd:
                best, bd = (x, z), d
    elif lieu == 'arbre':
        for (x, z, s) in G.D.DATA.get('arbres', []):
            d = math.hypot(x - j.x, z - j.z)
            if d < 2.0 and d < bd:
                best, bd = (x, z, s), d
    elif lieu == 'banc':
        for b in G.BANCS:
            if not b.in_park and abs(b.x) > 40:
                continue
            d = math.hypot(b.x - j.x, b.z - j.z)
            if d < 1.8 and d < bd and not (G.JS.get('in_club') or G.JS.get('in_pak')):
                best, bd = b, d
    elif lieu == 'fontaine':
        d = math.hypot(FONTAINE[0] - j.x, FONTAINE[1] - j.z)
        if d < 3.6:
            best = FONTAINE
    elif lieu == 'pigeons':
        for p in G.vie.PIGEONS:
            d = math.hypot(p.home.x - j.x, p.home.z - j.z)
            if d < 6.0 and d < bd:
                best, bd = p, d
    elif lieu == 'route':
        if abs(j.x) < 85 and (40.6 < j.z < 43.8 or 52.2 < j.z < 55.4):
            best = (j.x, 45.2 if j.z < 48 else 50.8)
    elif lieu == 'vitrine':
        for (nom, pos) in G.D.DATA.get('boutiques', []):
            d = math.hypot(pos[0] - j.x, pos[2] - j.z)
            if d < 2.6 and d < bd:
                best, bd = pos, d
    elif lieu == 'pnj':
        for p in G.NPCS:
            if p.etat != 'ok' or not p.actif or p.role in ('flic', 'videur', 'dj', 'danseur', 'rider', 'gerant',
                                                           'barman'):
                continue
            if G.combat.en_bagarre(p) or not getattr(p, 'ind', None):
                continue
            d = math.hypot(p.x - j.x, p.z - j.z)
            if d < 1.9 and d < bd:
                best, bd = p, d
    return best


def disponibles():
    j = G.joueur
    if j.etat != 'ok' or G.objets.ETAT['monte'] is not None or G.JS['sitting'] or G.soiree.ETAT['coma']:
        return []
    k = _k()
    out = []
    for did in ORDRE:
        nom, subs, lieu, pose, duree, mad = DEFS[did]
        if not any(k.get(s, 0.0) >= SEUILS[s] for s in subs):
            continue
        if G.police.P['actif'] and did != 'poubelle':
            continue
        c = _lieu(lieu, j)
        if lieu is not None and c is None:
            continue
        if did in ('avion', 'tourner', 'salto', 'ange', 'etoiles', 'pompes') and (G.JS.get('in_pak')):
            continue
        out.append((did, c))
    return out


# ---------------------------------------------------------------------------------------------- menu (touche N)
def menu():
    if actif():
        arreter()
        return
    if G.UI.ouvert:
        return
    dispo = disponibles()
    if not dispo:
        if G.police.P['actif']:
            G.UI.notif("Pas le moment de délirer : la police est là !", color.hex('#ff9a9a'), 2.5)
        else:
            G.UI.notif("Rien ne te passe par la tête. (Il faut avoir pris quelque chose : alcool, joint, coke, taz, "
                       "LSD, poppers...)", color.hex('#cfc8ff'), 3.5)
        return
    k = _k()
    actifs = [n for n, s in (('alcool', 'l\'alcool'), ('joint', 'le joint'), ('coke', 'la coke'), ('taz', 'le taz'),
                             ('lsd', 'le LSD'), ('pop', 'les poppers')) if k.get(n, 0) >= SEUILS[n]]
    noms = {'alcool': "l'alcool", 'joint': 'le joint', 'coke': 'la coke', 'taz': 'le taz', 'lsd': 'le LSD',
            'pop': 'les poppers'}
    txt = "Avec %s dans la tête, une idée géniale te vient..." % ' + '.join(noms[a] for a in actifs) if actifs \
        else "Une idée géniale te vient..."
    ch = []
    for did, c in dispo[:8]:
        ch.append((DEFS[did][0], lambda did=did, c=c: (G.UI.fermer(), lancer(did, c))))
    ch.append(("Non, je me reprends.", G.UI.fermer))
    G.UI.dialogue('Délire', txt, ch, '#c7a0ff')


# ---------------------------------------------------------------------------------------------- déroulé
def _tete():
    j = G.joueur
    return G.MONDE.X[j.corps.o + G.Ph.TETE]


def _dire(txt, d=2.2, col='#ffb3e0'):
    G.joueur.dire(txt, d, col)


def _reagir(did, rayon=10.0, n=2, geste=None):
    j = G.joueur
    lignes = REACS.get(did)
    if not lignes:
        return
    gens = [p for p in G.NPCS if p.etat == 'ok' and p.actif and p.role not in ('dj', 'rider')
            and math.hypot(p.x - j.x, p.z - j.z) < rayon and not p.bul]
    rng.shuffle(gens)
    for p in gens[:n]:
        p.dire(rng.choice(lignes), 2.4)
        if p.role in ('passant', 'groupe', 'idle', 'danseur', 'fumeur', 'file'):
            p.yaw = math.degrees(math.atan2(j.x - p.x, j.z - p.z))
        p.geste, p.gt, p.geste_dur = (geste or rng.choice(['rire', 'montre', 'selfie', 'hausse'])), 0.0, 2.2


def lancer(did, c=None):
    j = G.joueur
    nom, subs, lieu, pose, duree, mad = DEFS[did]
    if c is None and lieu is not None:
        c = _lieu(lieu, j)
        if c is None:
            return False
    ETAT.update(actif=did, u=0.0, cible=c, etape=0, compte=0, bulle_t=.2, reac_t=rng.uniform(1.2, 2.2), y=0.0,
                rot=None, fin_auto=duree, x0=j.x, z0=j.z, sortie_ok=.6, cap=j.yaw, piece_t=rng.uniform(5, 9))
    PD.U[0] = 0.0
    j.vx = j.vz = 0.0
    j.vit = 0.0
    G.JS['danse'] = False
    G.combat.madness(mad, 'Délire : ' + nom.split(' (')[0].split(' :')[0])
    f = DEBUTS.get(did)
    if f:
        f(c)
    return True


def arreter(raison=None):
    did = ETAT['actif']
    if did is None:
        return
    f = FINS.get(did)
    if f:
        f(ETAT['cible'])
    j = G.joueur
    if not j.rig.visible and not G.CFG.get('premiere_personne'):
        j.rig.cacher(False)
    ETAT['actif'] = None
    ETAT['rot'] = None
    j.y = G.objets.hauteur_sol(j.x, j.z) if hasattr(G.objets, 'hauteur_sol') else 0.0
    j.corps.placer((j.x, j.y, j.z), j.yaw) if j.etat == 'ok' else None


def pose_joueur():
    did = ETAT['actif']
    if did is None:
        return None
    p = DEFS[did][3]
    if did == 'salto':
        p = ('salto_prep', 'salto', 'tada', 'tada')[min(3, ETAT['etape'])]
    if did == 'roi' and ETAT['etape'] == 0:
        p = 'roi'
    return 'delire:' + p


def transformer(L):
    """rotation du corps entier (salto, toupie) autour du bassin."""
    r = ETAT['rot']
    if r is None:
        return L
    axe, ang = r
    a = math.radians(ang)
    c, s = math.cos(a), math.sin(a)
    piv = np.array([0.0, .9, 0.0])
    if axe == 'x':
        R = np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    else:
        R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return (L - piv) @ R.T + piv


def _touche_sortie():
    t = G.CFG['touches']
    for a in ('avancer', 'reculer', 'gauche', 'droite', 'sauter'):
        for k in t[a]:
            if k and held_keys[k]:
                return True
    return False


def maj_joueur(dt):
    """remplace _maj_joueur pendant un délire."""
    did = ETAT['actif']
    j = G.joueur
    if j.etat != 'ok':
        arreter()
        return
    ETAT['u'] += dt
    PD.U[0] = ETAT['u']
    ETAT['sortie_ok'] -= dt
    u = ETAT['u']
    j.vx = j.vz = 0.0
    j.vit = 0.0
    ETAT['bulle_t'] -= dt
    if ETAT['bulle_t'] <= 0 and did in LIGNES:
        ETAT['bulle_t'] = rng.uniform(3.0, 4.5)
        if did not in ('etoiles', 'pompes', 'statue', 'salto'):
            _dire(rng.choice(LIGNES[did]))
    ETAT['reac_t'] -= dt
    if ETAT['reac_t'] <= 0:
        ETAT['reac_t'] = rng.uniform(5, 8)
        _reagir(did)
    f = MAJS.get(did)
    if f:
        f(dt, ETAT['cible'])
    if ETAT['actif'] is None:
        return
    j.y = ETAT['y']
    if ETAT['fin_auto'] is not None and u >= ETAT['fin_auto']:
        arreter()
        return
    if ETAT['fin_auto'] is None and ETAT['sortie_ok'] <= 0 and _touche_sortie() and did not in ('salto',):
        arreter()


# ---------------------------------------------------------------------------------------------- caméra
def camera(dt):
    if ETAT['actif'] != 'etoiles':
        return False
    from ursina import camera as cam
    h = _tete()
    j = G.joueur
    u = ETAT['u']
    k = _k()
    lsd = k.get('lsd', 0.0)
    a = math.radians(j.yaw)
    if j.rig.visible:
        j.rig.cacher(True)                      # on ne voit que le ciel (pas ses propres genoux)
    pos = Vec3(float(h[0]), float(h[1]) + .1, float(h[2]))
    G.cam_pivot.position = pos
    tourne = u * (2 + 12 * lsd)
    G.cam_pivot.rotation = (-62 + math.sin(u * .3) * 4, j.yaw + math.sin(u * .17) * 10 + tourne, lsd * 12 * math.sin(u * .4))
    cam.position = (0, 0, 0)
    cam.rotation = (0, 0, 0)
    cam.fov = 84
    G.RD.set_cam(cam.world_position)
    return True


# ---------------------------------------------------------------------------------------------- chaque délire
def _face(x, z):
    j = G.joueur
    j.yaw = math.degrees(math.atan2(x - j.x, z - j.z))


def _placer(x, z, yaw=None, y=0.0):
    j = G.joueur
    j.x, j.z = x, z
    if yaw is not None:
        j.yaw = yaw
    ETAT['y'] = y
    j.y = y
    j.corps.placer((x, y, z), j.yaw)


# --- poubelle
def _poubelle_debut(o):
    j = G.joueur
    _placer(o.x, o.z, o.yaw)
    import formes as F
    c = o.mesh
    # on cache la vraie poubelle et on pose une version sans couvercle + le couvercle sur la tête
    o.root.enabled = False
    mb = F.MB()
    col = '#3f7f5a'
    mb.rbox((0, .465, 0), (.58, .87, .62), .06, col)
    mb.box((0, .905, 0), (.5, .01, .54), '#1e2a24')
    for (px, pz, sx, sz) in ((0, .3, .62, .05), (0, -.3, .62, .05), (.28, 0, .05, .62), (-.28, 0, .05, .62)):
        mb.rbox((px, .92, pz), (sx, .05, sz), .02, F.dark(col, .75))
    for s in (-1, 1):
        mb.cyl((s * .27, .09, -.3), .09, .06, '#1c1c28', M=F.rot_z(90), seg=10)
    mb.rbox((0, .55, .312), (.3, .2, .01), .01, '#f2f0e6')
    b = Entity(position=(o.x, 0, o.z), rotation_y=o.yaw, shader=G.RD.MONDE)
    mb.node('poubelle_ouverte').reparent_to(b)
    cv = F.MB()
    cv.rbox((0, 0, 0), (.62, .07, .68), .04, F.dark(col, .75))
    cv.rbox((0, -.03, -.34), (.5, .05, .05), .02, F.dark(col, .6))
    e = Entity(shader=G.RD.MONDE)
    cv.node('couvercle').reparent_to(e)
    ETAT['couvercle'] = (b, e, o)
    G.son_bulle(Vec3(o.x, 1.2, o.z), '*clonk*', '#cfe6ff')
    ETAT['police_t'] = 3.0


def _poubelle_maj(dt, o):
    b, e, _o = ETAT['couvercle']
    h = _tete()
    a = math.radians(o.yaw)
    lev = .12 + .04 * abs(math.sin(ETAT['u'] * .8))
    e.position = (float(h[0]) - math.sin(a) * .1, float(h[1]) + lev, float(h[2]) - math.cos(a) * .1)
    e.rotation = (-18 - 6 * math.sin(ETAT['u'] * .8), o.yaw, 0)
    if G.police.P['actif']:
        ETAT['police_t'] -= dt
        vu = any(f.actif and math.hypot(f.x - G.joueur.x, f.z - G.joueur.z) < 6 for f in G.police.FLICS)
        if ETAT['police_t'] <= 0 and not vu:
            G.police.fin()
            G.UI.notif("Les flics t'ont perdu de vue. Planqué dans une poubelle. La classe.", color.hex('#7fffb0'), 4)
            G.combat.madness(60, 'Semer la police dans une poubelle')


def _poubelle_fin(o):
    b, e, o = ETAT['couvercle']
    b.enabled = False
    e.enabled = False
    o.root.enabled = True
    ETAT['couvercle'] = None
    j = G.joueur
    a = math.radians(o.yaw)
    x, z = G.objets.statique(o.x + math.sin(a) * .9, o.z + math.cos(a) * .9, .3)
    _placer(x, z, o.yaw)
    G.son_bulle(Vec3(o.x, 1.2, o.z), '*CLONK*', '#cfe6ff')
    G.UI.notif("Tu sors de la poubelle. Tu sens un peu la banane pourrie.", color.hex('#cfc8ff'), 2.5)


# --- sous la voiture
def _boite_voiture(v, on):
    B = G.MONDE.boites
    if B is None:
        return
    for i in range(len(B)):
        if abs(B[i][0] - (v[0] - 1)) < .05 and abs(B[i][2] - (v[1] - 2.15)) < .05:
            B[i][4] = 1.5 if on else 0.0


def _voiture_debut(v):
    j = G.joueur
    s = 1.0 if j.x >= v[0] else -1.0
    _boite_voiture(v, False)
    _placer(v[0] + s * 1.05, v[1] + rng.uniform(-.4, .4), -90.0 * s, 0.0)
    ETAT['alarme'] = rng.random() < .25
    ETAT['dodo'] = 0.0


def _voiture_maj(dt, v):
    u = ETAT['u']
    if ETAT.get('alarme') and 1.0 < u < 1.0 + dt * 1.5:
        G.son_bulle(Vec3(v[0], 1.6, v[1]), 'WIOU WIOU WIOU !', '#ff9a9a')
        _reagir('sous_voiture', 14, 3, 'montre')
    if int(u / 2.5) != int((u - dt) / 2.5):
        G.son_bulle(Vec3(G.joueur.x, .6, G.joueur.z), rng.choice(['Zzz...', 'Zzzz...', '*ronfle*']), '#cfe6ff')
    ETAT['dodo'] += dt
    if ETAT['dodo'] > 12 and not ETAT.get('reveil'):
        ETAT['reveil'] = True
        iv = G.soiree.IV
        avant = iv.bac
        iv.bac = max(0.0, iv.bac - .25)
        G.UI.notif("Petite sieste sous la voiture : -%.2f g/L. (Ça va un peu mieux.)" % (avant - iv.bac),
                   color.hex('#7fffb0'), 3.5)


def _voiture_fin(v):
    _boite_voiture(v, True)
    j = G.joueur
    s = 1.0 if j.x >= v[0] else -1.0
    _placer(v[0] + s * 1.75, j.z, j.yaw + 180)
    ETAT['reveil'] = False


# --- câlins (lampadaire, arbre)
def _calin_debut(c):
    j = G.joueur
    x, z = c[0], c[1]
    d = .32 if ETAT['actif'] == 'calin' else .26 + .2 * c[2]
    dx, dz = j.x - x, j.z - z
    l = max(.01, math.hypot(dx, dz))
    _placer(x + dx / l * d, z + dz / l * d, math.degrees(math.atan2(-dx, -dz)))


# --- le roi sur le banc
def _roi_debut(b):
    f = b.fwd
    _placer(b.x - f[0] * .08, b.z - f[2] * .08, b.rot, .54)
    _dire("JE SUIS LE ROI DU MONDE !", 2.6, '#ffd166')


def _roi_fin(b):
    f = b.fwd
    _placer(b.x + f[0] * .85, b.z + f[2] * .85, b.rot, 0.0)
    _reagir('roi', 12, 3, rng.choice(['rire', 'montre']))


# --- fontaine
def _reflet_debut(c):
    j = G.joueur
    dx, dz = j.x - c[0], j.z - c[1]
    l = max(.01, math.hypot(dx, dz))
    _placer(c[0] + dx / l * 2.62, c[1] + dz / l * 2.62, math.degrees(math.atan2(-dx, -dz)))


# --- pigeons
def _pigeons_debut(p):
    _face(p.home.x, p.home.z)
    G.vie.CALME[0] = True
    G.vie.APPAT[0] = (G.joueur.x, G.joueur.z, G.joueur.yaw)


def _pigeons_maj(dt, p):
    if int(ETAT['u'] / 3.1) != int((ETAT['u'] - dt) / 3.1):
        q = rng.choice(G.vie.PIGEONS)
        if math.hypot(q.e.x - G.joueur.x, q.e.z - G.joueur.z) < 4:
            G.son_bulle(Vec3(q.e.x, .5, q.e.z), rng.choice(['Rrrou.', 'Rou rou ?', 'Rrrrou !']), '#d0d0e8')


def _pigeons_fin(p):
    G.vie.CALME[0] = False
    G.vie.APPAT[0] = None


# --- la route
def _route_debut(c):
    _face(G.joueur.x, c[1])


def _route_maj(dt, c):
    u = ETAT['u']
    if int(u / 2.0) != int((u - dt) / 2.0):
        j = G.joueur
        cars = sorted(G.CARS, key=lambda car: abs(car.cx - j.x) + abs(car.lane_z - j.z))
        if cars and abs(cars[0].cx - j.x) < 14 and rng.random() < .6:
            cars[0].klaxon()


# --- vitrine
def _vitrine_debut(pos):
    _face(pos[0], pos[2])


# --- l'avion
def _avion_debut(c):
    ETAT['cap'] = G.cam_state['yaw']
    G.joueur.yaw = ETAT['cap']


def _avion_maj(dt, c):
    j = G.joueur
    t = G.CFG['touches']
    tourne = 0.0
    for a, s in (('gauche', -1), ('droite', 1)):
        if any(k and held_keys[k] for k in t[a]):
            tourne += s
    ETAT['cap'] += tourne * 110 * dt
    a = math.radians(ETAT['cap'])
    v = 7.2 * min(1.0, ETAT['u'] * 2)
    nx, nz = G.objets.statique(j.x + math.sin(a) * v * dt, j.z + math.cos(a) * v * dt, j.radius)
    bloque = math.hypot(nx - j.x, nz - j.z) < v * dt * .3 and ETAT['u'] > .5
    j.x, j.z = nx, nz
    j.yaw = ETAT['cap']
    j.vit = v
    j.vx, j.vz = math.sin(a) * v, math.cos(a) * v
    if bloque:
        G.son_bulle(Vec3(j.x, 1.7, j.z), 'BONK !', '#ffd166')
        G.combat.degats(3, txt='Crash')
        arreter()


# --- étoiles
def _etoiles_debut(c):
    ETAT['compte'] = 0
    _placer(G.joueur.x, G.joueur.z, G.joueur.yaw)


def _etoiles_maj(dt, c):
    u = ETAT['u']
    if u > 1.5 and int(u / 1.3) != int((u - dt) / 1.3):
        ETAT['compte'] += rng.randint(1, 3) if ETAT['compte'] < 10 else rng.randint(20, 90)
        k = _k()
        if k.get('lsd', 0) > .3 and rng.random() < .3:
            _dire(rng.choice(["Elles dansent !", "Elle m'a fait un clin d'œil, celle-là.", "Ça fait un visage !"]),
                  2.0, '#b8f0ff')
        else:
            _dire('%d...' % ETAT['compte'], 1.2, '#cfe6ff')
    if u > 40:
        arreter()


# --- pompes
def _pompes_maj(dt, c):
    u = ETAT['u']
    per = 2 * math.pi / 3.4
    n = int((u + per * .25) / per)
    if n > ETAT['compte']:
        ETAT['compte'] = n
        _dire('%d !' % n if n % 4 else '%d ! PLUS VITE !' % n, 1.0, '#ffd166')


# --- salto
def _salto_debut(c):
    k = _k()
    ETAT['reussi'] = rng.random() < max(.12, min(.8, .25 + .5 * k['coke'] - .4 * k['alcool'] + .1 * k['taz']))
    ETAT['etape'] = 0
    _dire("Regardez-moi bien !", 1.6, '#ffd166')


def _salto_maj(dt, c):
    j = G.joueur
    u = ETAT['u']
    if ETAT['etape'] == 0 and u >= .38:
        ETAT['etape'] = 1
        ETAT['t_air'] = 0.0
    if ETAT['etape'] == 1:
        ETAT['t_air'] += dt
        ta = ETAT['t_air']
        ETAT['y'] = max(0.0, 5.4 * ta - 7.6 * ta * ta)
        fin_rot = 360.0 if ETAT['reussi'] else 250.0
        ETAT['rot'] = ('x', -fin_rot * min(1.0, ta / .7))
        if ta >= .71:
            ETAT['y'] = 0.0
            if ETAT['reussi']:
                ETAT['rot'] = None
                ETAT['etape'] = 2
                ETAT['t_fin'] = u
                G.UI.figure('SALTO ARRIÈRE !')
                _dire("TA-DAAAA !", 2.0, '#ffd166')
                _reagir('salto_ok', 12, 3, 'rire')
                for p in G.NPCS:
                    if p.etat == 'ok' and math.hypot(p.x - j.x, p.z - j.z) < 10 and not p.bul and rng.random() < .5:
                        p.dire(rng.choice(["WOW !", "Trop fort !", "Il l'a fait !"]), 2.0)
                G.combat.madness(40, 'Salto arrière réussi')
            else:
                ETAT['rot'] = None
                ETAT['actif'] = None
                a = math.radians(j.yaw)
                j.ko(2.6, (-math.sin(a) * 2.0, 1.0, -math.cos(a) * 2.0))
                G.combat.degats(5, txt='Salto raté')
                G.son_bulle(Vec3(j.x, 1.2, j.z), 'CRAC !', '#ff9a9a')
                for p in G.NPCS:
                    if p.etat == 'ok' and math.hypot(p.x - j.x, p.z - j.z) < 10 and not p.bul and rng.random() < .5:
                        p.dire(rng.choice(["AÏE !", "Il s'est éclaté...", "Ouch, ça a fait mal ça."]), 2.0)
                        p.geste, p.gt, p.geste_dur = 'sursaut', 0.0, 1.0
                G.combat.madness(25, 'Salto arrière raté')
                return
    if ETAT['etape'] == 2 and u - ETAT['t_fin'] > 1.2:
        arreter()


# --- toupie
def _tourner_maj(dt, c):
    u = ETAT['u']
    vit = 200 + 600 * min(1.0, u / 4.0)
    ETAT['spin'] = ETAT.get('spin', 0.0) + vit * dt
    ETAT['rot'] = ('y', ETAT['spin'])
    if u >= 4.8:
        j = G.joueur
        ETAT['rot'] = None
        ETAT['actif'] = None
        ETAT['spin'] = 0.0
        j.ko(1.8, (rng.uniform(-1, 1), .6, rng.uniform(-1, 1)))
        G.son_bulle(Vec3(j.x, 1.4, j.z), 'Wooooh...', '#cfe6ff')
        G.substances.S['pop_tete'] = max(G.substances.S['pop_tete'], 2.5)     # la tête qui tourne


# --- statue
def _statue_maj(dt, c):
    ETAT['piece_t'] -= dt
    if ETAT['piece_t'] <= 0:
        ETAT['piece_t'] = rng.uniform(6, 12)
        j = G.joueur
        gens = [p for p in G.NPCS if p.etat == 'ok' and p.actif and math.hypot(p.x - j.x, p.z - j.z) < 8
                and p.role not in ('flic', 'videur', 'dj', 'rider')]
        if gens and rng.random() < .55:
            p = rng.choice(gens)
            s = rng.choice([.5, .5, 1.0, 1.0, 2.0])
            G.magasin.ETAT['argent'] += s
            p.dire(rng.choice(["Joli !", "Elle est trop bien, cette statue.", "Tiens, pour toi."]), 2.0)
            p.geste, p.gt, p.geste_dur = 'payer', 0.0, 1.2
            G.son_bulle(Vec3(j.x, .3, j.z), '+%s €' % (('%.2f' % s).replace('.', ',')), '#ffd166')
            G.son.jouer('pieces', (j.x, .5, j.z), .6, var=0) if 'pieces' in getattr(G.son, 'SONS', {}) else None
    if ETAT['u'] > 90:
        arreter()


# --- PNJ : philo, massage
def _pnj_debut(p):
    j = G.joueur
    _face(p.x, p.z)
    p.yaw = math.degrees(math.atan2(j.x - p.x, j.z - p.z))
    p.fige = 8.0
    if ETAT['actif'] == 'massage':
        rel = p.ind.get('relation', 0)
        ok = rel >= 0 and rng.random() < .55 + .1 * rel
        ETAT['ok'] = ok
        if not ok:
            p.dire(rng.choice(["Me touche pas !", "T'es chelou, toi. Dégage.", "Non merci, vraiment."]), 2.4, '#ff9a9a')
            p.geste, p.gt, p.geste_dur = 'pousse', 0.0, .8
            p.ind['relation'] = rel - 1
            ETAT['fin_auto'] = .9
            return
        p.dire(rng.choice(["Euh... ok, vas-y.", "Oh oui, j'ai trop mal au dos.", "Bon... pourquoi pas."]), 2.2)
        # il se retourne, on se met derrière lui
        p.yaw = j.yaw
        a = math.radians(p.yaw)
        _placer(p.x - math.sin(a) * .55, p.z - math.cos(a) * .55, p.yaw)
    else:
        p.geste, p.gt, p.geste_dur = 'hausse', 0.0, 1.5


def _pnj_maj(dt, p):
    if p.etat != 'ok':
        arreter()
        return
    j = G.joueur
    if ETAT['actif'] == 'massage' and ETAT.get('ok'):
        p.vx = p.vz = 0.0
        if int(ETAT['u'] / 2.2) != int((ETAT['u'] - dt) / 2.2):
            p.dire(rng.choice(["Ohhh oui, là...", "Mmmh, t'es doué.", "Juste là, oui !"]), 1.8)
    elif ETAT['actif'] == 'philo':
        p.yaw = math.degrees(math.atan2(j.x - p.x, j.z - p.z))
        p.vx = p.vz = 0.0


def _pnj_fin(p):
    p.fige = 1.5
    ind = getattr(p, 'ind', {}) or {}
    if ETAT['actif'] == 'philo':
        ok = G.gens.a_trait(ind, 'Intello') or G.gens.a_trait(ind, 'Rêveur') or rng.random() < .35
        if ok:
            p.dire(rng.choice(["Wow... t'as raison en fait.", "Pas faux... pas faux du tout.", "Tu viens de changer ma vie."]),
                   2.6, '#7fffb0')
            ind['relation'] = ind.get('relation', 0) + 1
        else:
            p.dire(rng.choice(["T'es complètement perché, toi.", "J'ai rien compris.", "Va boire de l'eau, frère."]), 2.4)
    elif ETAT['actif'] == 'massage' and ETAT.get('ok'):
        p.dire(rng.choice(["Merci, j'en avais besoin !", "T'es trop gentil, toi.", "Je me sens neuf !"]), 2.4, '#7fffb0')
        ind['relation'] = ind.get('relation', 0) + 2


DEBUTS = dict(poubelle=_poubelle_debut, sous_voiture=_voiture_debut, calin=_calin_debut, arbre=_calin_debut,
              roi=_roi_debut, reflet=_reflet_debut, pigeons=_pigeons_debut, applaudir=_route_debut, stop=_route_debut,
              vitrine=_vitrine_debut, avion=_avion_debut, etoiles=_etoiles_debut, ange=_etoiles_debut,
              salto=_salto_debut, philo=_pnj_debut, massage=_pnj_debut)
MAJS = dict(poubelle=_poubelle_maj, sous_voiture=_voiture_maj, pigeons=_pigeons_maj, applaudir=_route_maj,
            stop=_route_maj, avion=_avion_maj, etoiles=_etoiles_maj, pompes=_pompes_maj, salto=_salto_maj,
            tourner=_tourner_maj, statue=_statue_maj, philo=_pnj_maj, massage=_pnj_maj)
FINS = dict(poubelle=_poubelle_fin, sous_voiture=_voiture_fin, roi=_roi_fin, pigeons=_pigeons_fin, philo=_pnj_fin,
            massage=_pnj_fin)
