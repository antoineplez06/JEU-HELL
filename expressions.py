# -*- coding: utf-8 -*-
"""
EXPRESSIONS DES VISAGES.
Chaque perso a une humeur (joie, rire, colère, cri, surprise, tristesse, dégoût, ivresse, blasé, séduit, méfiant,
KO...) qui pilote ses sourcils, ses paupières et sa bouche (os du visage, voir persos.visage_parts).
En plus : clignement des yeux, bouche qui bouge quand il parle, humeur lue dans ce qu'il dit
(« HAHAHA » = rire, « DÉGAGE ! » = cri, « ?! » = surprise...), visage selon le caractère au repos.
Tout est lissé (pas de saut d'une expression à l'autre). Coût : quelques microsecondes par perso visible.
"""
import math
import random

import numpy as np

G = None
rng = random.Random(77)

#            sourcils (-1 colère .. +1 triste), levée, sourire, paupières (-.4 grands ouverts .. 1 fermés), bouche
HUMEURS = {
    'neutre': (0.0, 0.0, .08, 0.0, 0.0),
    'joie': (.1, .25, .85, .12, .12),
    'rire': (.2, .4, 1.0, .5, .8),
    'colere': (-1.0, -.35, -.55, .05, .08),
    'cri': (-.85, -.15, -.4, -.15, .95),
    'surprise': (0.0, 1.0, 0.0, -.38, .7),
    'triste': (.95, .15, -.6, .28, 0.0),
    'degout': (-.5, -.15, -.75, .32, .3),
    'ivre': (.35, -.1, .5, .58, .22),
    'blase': (.25, -.2, -.08, .42, 0.0),
    'seduit': (.35, .3, .65, .25, .05),
    'mefiant': (-.45, -.25, -.15, .32, 0.0),
    'peur': (.8, .8, -.35, -.3, .45),
    'ko': (0.0, -.1, -.1, 1.0, .35),
    'concentre': (-.25, -.1, 0.0, .2, 0.0),
}
_H = {k: np.array(v, dtype=np.float64) for k, v in HUMEURS.items()}
_ACC = [0.0]
_A_CALC = []


def init(g):
    global G
    G = g


def humeur(p, nom, duree=2.5):
    """impose une humeur pendant un moment (événements, dialogues, réactions)."""
    p._hum_force, p._hum_t = nom, duree


def sur_dire(p, txt):
    """l'humeur suit ce que le perso dit."""
    t = txt.strip()
    lo = t.lower()
    lettres = [c for c in t if c.isalpha()]
    maj = len(lettres) > 6 and sum(c.isupper() for c in lettres) > .7 * len(lettres)
    if any(w in lo for w in ('haha', 'hihi', 'mdr', 'ptdr', 'lol')):
        humeur(p, 'rire', 2.2)
    elif '?!' in t or '!?' in t or lo.startswith(('quoi', 'hein', 'oh non', 'attends')):
        humeur(p, 'surprise', 1.8)
    elif any(w in lo for w in ('beurk', 'tu pues', 'odeur', 'dégueu', 'vomi', 'pue')):
        humeur(p, 'degout', 2.5)
    elif maj and '!' in t:
        humeur(p, 'cri', 1.8)
    elif any(w in lo for w in ('dégage', 'casse-toi', 'retire', 'répète', 'connard', 'bouffon', 'je vais te')):
        humeur(p, 'colere', 2.8)
    elif any(w in lo for w in ('merci', 'génial', 'trop bien', 'je t\'aime', 'bravo', 'super', 'magnifique', 'santé')):
        humeur(p, 'joie', 2.5)
    elif lo.startswith('...') or any(w in lo for w in ('pleure', 'triste', 'seul', 'snif', 'personne ne')):
        humeur(p, 'triste', 2.8)
    p._parle_t = min(4.0, .35 + len(t) * .055)


def _repos(p):
    """visage au repos selon le caractère."""
    h = getattr(p, '_hum_repos', None)
    if h is None:
        ind = getattr(p, 'ind', None)
        h = 'neutre'
        if ind is not None:
            tr = set(ind.get('traits', ()))
            arch = ind.get('arch', '')
            if tr & {'Râleur', 'Snob'}:
                h = 'blase'
            elif tr & {'Parano', 'Complotiste'}:
                h = 'mefiant'
            elif tr & {'Fêtard', 'Généreux'} or arch in ('teufeur', 'touriste'):
                h = 'joie'
            elif tr & {'Timide'}:
                h = 'triste' if rng.random() < .3 else 'neutre'
        if getattr(p, 'role', '') in ('videur', 'flic'):
            h = 'mefiant'
        p._hum_repos = h
    return h


def _cible(p, j):
    if p.etat != 'ok':
        return 'ko'
    f = getattr(p, '_hum_force', None)
    if f is not None and p._hum_t > 0:
        return f
    g = p.geste or getattr(p, 'geste_force', None)
    if g == 'sursaut':
        return 'surprise'
    if g in ('boire', 'culsec'):
        return 'concentre'
    try:
        if G.combat.en_bagarre(p) or getattr(p, 'poursuit', False):
            return 'colere'
    except Exception:
        pass
    pose = getattr(p, '_pose_vue', '')
    if pose == 'vomi':
        return 'degout'
    if pose.startswith('danse') or g == 'danse_ivre':
        return 'rire' if (int(p.graine * 10) % 3 == 0) else 'joie'
    if getattr(p, 'ivre', 0.0) > .6:
        return 'ivre'
    gr = getattr(p, 'groupe', None)
    if gr is not None:
        try:
            if G.gens.GROUPES[gr]['hostile'] and math.hypot(j.x - p.x, j.z - p.z) < 7:
                return 'mefiant'
        except Exception:
            pass
    ind = getattr(p, 'ind', None)
    if ind is not None and math.hypot(j.x - p.x, j.z - p.z) < 3.5:
        if ind.get('crush', 0) > 0:
            return 'seduit'
        if ind.get('relation', 0) <= -2:
            return 'mefiant'
        if ind.get('relation', 0) >= 3:
            return 'joie'
    return _repos(p)


def _cible_joueur(j):
    if j.etat != 'ok':
        return 'ko'
    f = getattr(j, '_hum_force', None)
    if f is not None and j._hum_t > 0:
        return f
    try:
        bac = G.soiree.IV.bac
    except Exception:
        bac = 0.0
    if bac > 1.6:
        return 'ivre'
    if G.JS.get('danse'):
        return 'joie'
    return 'neutre'


# ---------------------------------------------------------------------------------------------- le regard (V14)
_RX, _RY = 1 / math.radians(32), 1 / math.radians(24)


def _vers(p, cible):
    """angles du regard (de -1 à 1) pour regarder le point cible, ou None s'il est derrière.
    (en Python pur : bien plus rapide que numpy pour des vecteurs de 3)"""
    o = p.corps.o
    X = G.MONDE.X
    T, H = X[o + 1].tolist(), X[o + 2].tolist()          # torse, tête
    eg, ed = X[o + 3].tolist(), X[o + 4].tolist()         # épaules
    ux, uy, uz = H[0] - T[0], H[1] - T[1], H[2] - T[2]
    n = math.sqrt(ux * ux + uy * uy + uz * uz) or 1e-6
    ux, uy, uz = ux / n, uy / n, uz / n
    rx, ry, rz = ed[0] - eg[0], ed[1] - eg[1], ed[2] - eg[2]
    k = rx * ux + ry * uy + rz * uz
    rx, ry, rz = rx - ux * k, ry - uy * k, rz - uz * k
    n = math.sqrt(rx * rx + ry * ry + rz * rz) or 1e-6
    rx, ry, rz = rx / n, ry / n, rz / n
    fx, fy, fz = ry * uz - rz * uy, rz * ux - rx * uz, rx * uy - ry * ux
    e = .08 * p.taille
    dx, dy, dz = cible[0] - (H[0] + fx * e), cible[1] - (H[1] + fy * e), cible[2] - (H[2] + fz * e)
    df = dx * fx + dy * fy + dz * fz
    if df < .05:
        return None
    dr = dx * rx + dy * ry + dz * rz
    gx = math.atan2(dr, df) * _RX
    gy = math.atan2(dx * ux + dy * uy + dz * uz, math.hypot(df, dr)) * _RY
    return max(-1.0, min(1.0, gx)), max(-1.0, min(1.0, gy))


def _tete_de(q):
    return G.MONDE.X[q.corps.o + 2].tolist()


def _regard(p, j, dt, joueur=False):
    """où regarde le perso : dans les yeux (la caméra) quand il te parle, toi quand tu passes, celui qui parle
    dans son groupe, ses mains quand il roule ou boit... avec des petites saccades comme de vrais yeux."""
    from ursina import camera
    cam = camera.world_position
    cam = (cam[0], cam[1], cam[2])
    p._reg_t = getattr(p, '_reg_t', 0.0) - dt
    p._sacc_t = getattr(p, '_sacc_t', 0.0) - dt
    if p._sacc_t <= 0:
        p._sacc_t = rng.uniform(.35, 1.6)
        p._sacc = (rng.uniform(-.16, .16), rng.uniform(-.1, .1))
    sx, sy = getattr(p, '_sacc', (0.0, 0.0))
    if p.etat != 'ok':
        return 0.0, -.3
    if not joueur:                                     # au-delà de 12 m on ne voit pas où vont les yeux
        cp = G.cam_pivot.position
        if abs(p.x - cp[0]) + abs(p.z - cp[2]) > 14:
            return sx, sy
    cible = None
    try:
        dlg = G.UI.ouvert and getattr(G.UI, 'page', '') == 'dialogue' and G.dialogues.ETAT.get('avec') is not None
    except Exception:
        dlg = False
    if joueur:
        if dlg:
            q = G.dialogues.ETAT['avec']
            cible = _tete_de(q)
        else:
            for q in G.NPCS:                       # quelqu'un qui parle tout près : on le regarde
                if q.bul and q.actif and abs(q.x - p.x) + abs(q.z - p.z) < 5:
                    cible = _tete_de(q)
                    break
            if cible is None:
                fw = camera.forward
                H = _tete_de(p)
                cible = (H[0] + fw[0] * 8, H[1] + fw[1] * 8, H[2] + fw[2] * 8)
        g = _vers(p, cible)
        if g is None:
            return sx * .5, sy * .5
        return g[0] + sx * .4, g[1] + sy * .4
    if dlg and G.dialogues.ETAT.get('avec') is p:
        cible = cam                                # il te parle : il regarde la caméra (toi)
        sx, sy = sx * .25, sy * .25
    else:
        dj = math.hypot(j.x - p.x, j.z - p.z)
        ind = getattr(p, 'ind', None) or {}
        timide = 'Timide' in ind.get('traits', ())
        hostile = ind.get('relation', 0) <= -2 or getattr(p, 'poursuit', False)
        if p._reg_t <= 0:
            # on te regarde un moment, puis on détourne le regard (plus longtemps si hostile, moins si timide)
            if dj < 7 and not getattr(p, '_reg_toi', False) and rng.random() < (.35 if timide else .75):
                p._reg_toi = True
                p._reg_t = rng.uniform(.8, 1.6) if timide else rng.uniform(1.6, 4.0) * (1.8 if hostile else 1.0)
            else:
                p._reg_toi = False
                p._reg_t = rng.uniform(1.5, 4.5)
        if getattr(p, '_reg_toi', False) and dj < 8:
            cible = _tete_de(j)
            if dj < 3.5 and G.CFG.get('premiere_personne'):
                cible = cam
        else:
            gr = getattr(p, 'groupe', None)
            if gr is not None:
                try:
                    for q in G.gens.GROUPES[gr]['membres']:
                        if q is not p and q.bul:
                            cible = _tete_de(q)
                            break
                except Exception:
                    pass
            if cible is None and getattr(p, 'scene', None) is not None:
                for q in p.scene['m']:
                    if q is not p:
                        cible = _tete_de(q)
                        break
    if cible is None:
        if (p.geste or getattr(p, 'geste_force', None)) in ('mobile', 'roule', 'telephone'):
            return sx * .3, -.85
        if getattr(p, 'ivre', 0.0) > .6:
            return math.sin(p.t * .7 + p.graine) * .5, math.sin(p.t * .5) * .3 - .2
        return sx, sy
    g = _vers(p, cible)
    if g is None:
        return sx, sy
    return g[0] + sx * .3, g[1] + sy * .3


def _maj_perso(p, j, dt, joueur=False):
    rig = p.rig
    if not hasattr(rig, 'expr'):
        return
    if not hasattr(p, '_expr'):
        p._expr = np.zeros(7)
        if not hasattr(p, '_hum_t'):
            p._hum_t, p._hum_force = 0.0, None
        if not hasattr(p, '_cligne'):
            p._cligne = rng.uniform(1, 5)
    p._hum_t -= dt
    p._parle_t = max(0.0, getattr(p, '_parle_t', 0.0) - dt)
    nom = _cible_joueur(j) if joueur else _cible(p, j)
    tgt = np.zeros(7)
    tgt[:5] = _H.get(nom, _H['neutre'])
    if nom != 'ko':
        tgt[5], tgt[6] = _regard(p, j, dt, joueur)
    # petites variations personnelles (sourcils plus ou moins hauts, sourire en coin)
    gv = p.graine
    tgt[1] += (math.sin(gv * 7.3) * .12)
    tgt[2] += math.sin(gv * 3.1) * .08
    # bouche qui bouge quand on parle
    if p._parle_t > 0 and nom != 'ko':
        tt = p.t * 13.0 + gv
        tgt[4] = max(tgt[4], .18 + .42 * abs(math.sin(tt)) * (.6 + .4 * math.sin(tt * .37)))
    # clignement
    p._cligne -= dt
    if p._cligne <= 0:
        p._cligne = rng.uniform(2.2, 5.5) if rng.random() > .15 else .25      # parfois deux de suite
        p._blink = .16
    b = getattr(p, '_blink', 0.0)
    if b > 0:
        p._blink = b - dt
        k = 1.0 - abs(b - .08) / .08
        tgt[3] = max(tgt[3], k)
    e = p._expr
    a = min(1.0, dt * 12.0)
    e[:5] += (tgt[:5] - e[:5]) * a
    e[5:] += (tgt[5:] - e[5:]) * min(1.0, dt * 22.0)           # les yeux bougent vite (saccades)
    if tgt[3] > .5:
        e[6] += (-.25 - e[6]) * a                            # paupières mi-closes : le regard baisse
    if b > 0:                 # le clignement ne se lisse pas : c'est un vrai coup de paupiere
        e[3] = max(e[3], tgt[3])
    if np.abs(rig.expr - e).max() > .012:
        rig.expr[:] = e
        _A_CALC.append(rig)


def maj(dt):
    """30 fois par seconde : humeurs des persos visibles et proches de la caméra (et du joueur)."""
    _ACC[0] += dt
    if _ACC[0] < 1 / 30.0:
        return
    dt2, _ACC[0] = _ACC[0], 0.0
    j = G.joueur
    cx, cz = j.x, j.z
    try:
        cp = G.cam_pivot.position
        cx, cz = float(cp.x), float(cp.z)
    except Exception:
        pass
    del _A_CALC[:]
    for p in G.PERSOS:
        if p is j:
            _maj_perso(p, j, dt2, joueur=True)
            continue
        if not p.actif or getattr(p, 'rig_cache', False):
            continue
        if abs(p.x - cx) + abs(p.z - cz) > 18:          # trop loin pour voir un sourcil bouger
            continue
        _maj_perso(p, j, dt2)
    if _A_CALC:
        ML = G.PS.expr_locales(np.array([r.expr for r in _A_CALC]))
        for r, m in zip(_A_CALC, ML):
            r.poser_visage(m)
