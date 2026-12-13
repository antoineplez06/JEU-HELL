# -*- coding: utf-8 -*-
"""
PERSOS - apparence des personnages ("petits haricots" : gros corps rond, tete
ronde, yeux en points, membres en boudins) et leur rig qui suit le squelette
physique.
"""
import math
import random
import numpy as np
from panda3d.core import LMatrix4f, TransparencyAttrib
import formes as F
from formes import MB, dark, mix
import physique as Ph

PEAUX = ['#f3cfae', '#e8b993', '#c98e62', '#9a6440', '#6b4329']
VETEMENTS = ['#e8735a', '#3fa7a0', '#e0b045', '#8e5a9b', '#6fa8dc', '#efe3c8', '#4f7a4f', '#e48aa8',
             '#34406b', '#c94f5f', '#5fb7a0', '#f2a65a']
BAS = ['#34406b', '#2f3550', '#5a4a6a', '#4a3a30', '#2a2a36', '#6b7590', '#3f5a4a']
CHEVEUX = ['#2a2230', '#4a3024', '#7a4f30', '#d9b36a', '#b8463a', '#e8e4dc', '#3b2a4a']
CHAUSSURES = ['#f2f0f5', '#2a2a36', '#8a5a3a', '#d9433b', '#3f6fae']
COIFFURES = ['court', 'court', 'chignon', 'afro', 'queue', 'chauve', 'meches', 'crete', 'bonnet', 'casquette']
TENUES = ['tshirt', 'tshirt', 'sweat', 'manteau', 'gilet', 'robe', 'polo']


def look(rng, **kw):
    L = dict(peau=rng.choice(PEAUX), haut=rng.choice(VETEMENTS), bas=rng.choice(BAS),
             cheveux=rng.choice(CHEVEUX), chaussures=rng.choice(CHAUSSURES), coiffure=rng.choice(COIFFURES),
             tenue=rng.choice(TENUES), acc=set(), large=1.0, manches=rng.choice(['longues', 'longues', 'courtes']),
             second=rng.choice(VETEMENTS), nez=rng.random() < .6)
    if rng.random() < .22:
        L['acc'].add('lunettes')
    if rng.random() < .22:
        L['acc'].add('echarpe')
    if rng.random() < .2:
        L['acc'].add('sac')
    if L['cheveux'] == '#e8e4dc' and rng.random() < .5:
        L['acc'].add('moustache')
    if 'acc' in kw:
        L['acc'] |= set(kw.pop('acc'))
    L.update(kw)
    return L


# ---------------------------------------------------------------------------
#  meshes
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
#  VISAGE QUI BOUGE : 6 morceaux animes par des "os" du visage (expressions)
#  os 10 / 11 : sourcils gauche / droit (montent, s'inclinent : colere, tristesse, surprise)
#  os 12 : paupieres (clignement, yeux mi-clos de l'ivresse, yeux ecarquilles)
#  os 13 / 14 : coins de la bouche gauche / droit (sourire, moue)
#  os 15 : bouche ouverte (parler, rire, crier, surprise)
# ---------------------------------------------------------------------------
NB_OS = 18
_PIV = {}       # pivots (dans les coordonnees de la tete deja mise a l'echelle)


def visage_parts(L, r=.27):
    P, Hc = L['peau'], L['cheveux']
    k = ECH_TETE
    sour = dark(Hc, .8) if Hc not in ('#e8e4dc',) else '#9a958c'
    parts = []
    for s in (-1, 1):                                                       # sourcils
        mb = MB()
        pts = [(s * .038, .104, .247), (s * .085, .118, .244), (s * .13, .106, .228)]
        e = .0115 + .003 * _graine(L)
        for a, b in zip(pts[:-1], pts[1:]):
            mb.capsule(a, b, e, sour, seg=6, rings=3)
        parts.append(mb)
    mb = MB()                                                               # paupieres + cils
    if 'lunettes_soleil' not in L['acc']:
        for s in (-1, 1):
            mb.ell((s * .085, .068, .236), (.05, .031, .024), P, seg=12, rings=7)
            mb.capsule((s * .043, .04, .254), (s * .085, .036, .259), .0045, '#1a1418', seg=5, rings=2)
            mb.capsule((s * .085, .036, .259), (s * .127, .043, .25), .0045, '#1a1418', seg=5, rings=2)
    parts.append(mb)
    levre = dark(P, .42)
    for s in (-1, 1):                                                       # coins de la bouche
        mb = MB()
        mb.capsule((0, -.108, .245), (s * .025, -.108, .244), .0058, levre, seg=6, rings=3)
        mb.capsule((s * .025, -.108, .244), (s * .044, -.104, .237), .0052, levre, seg=6, rings=3)
        parts.append(mb)
    mb = MB()                                                               # bouche ouverte
    mb.ell((0, -.12, .234), (.036, .026, .012), '#3a1418', seg=12, rings=6)
    mb.rbox((0, -.103, .24), (.042, .008, .008), .003, '#f4f0e8')
    mb.ell((0, -.13, .236), (.02, .008, .008), '#c25a62', seg=8, rings=4)
    parts.append(mb)
    # V14 : les yeux (iris, anneau, pupille, deux reflets) bougent avec le regard (os 16 et 17)
    iris = L.get('yeux', IRIS[int(_graine(L) * 97) % len(IRIS)])
    for s in (-1, 1):
        mb = MB()
        if 'lunettes_soleil' not in L['acc']:
            ex = s * .085 - s * .002
            mb.ell((ex, .018, .247), (.021, .023, .008), iris, seg=14, rings=7)                       # iris
            mb.torus((ex, .018, .2515), .0205, .0022, dark(iris, .55), M=F.rot_x(90), seg=16, sides=4)  # anneau
            mb.ell((ex, .018, .2508), (.0145, .016, .0045), mix(iris, '#ffffff', .22), seg=12, rings=5)
            mb.ell((ex, .018, .252), (.0095, .0105, .005), '#0e0c10', seg=10, rings=5)              # pupille
            mb.ell((ex - s * .006 + .002, .027, .2556), .0042, '#ffffff', seg=6, rings=3)          # reflets
            mb.ell((ex + s * .007, .01, .2552), .0021, '#ffffff', seg=5, rings=3)
        parts.append(mb)
    for mb in parts:
        for v in mb.V:
            v *= k
            v[:, 1] += .005
    return parts


def _pivots():
    if not _PIV:
        k = ECH_TETE
        _PIV['sg'] = np.array([-.085, .112, .24]) * k + [0, .005, 0]
        _PIV['sd'] = np.array([.085, .112, .24]) * k + [0, .005, 0]
        _PIV['b'] = np.array([0, -.108, .244]) * k + [0, .005, 0]
    return _PIV


def _T(t):
    M = np.eye(4)
    M[3, :3] = t
    return M


NB_EXPR = 7        # 5 pour l'humeur + regard (gauche/droite, haut/bas)


def expr_locales(E):
    """E : (n, 5) = sourcils (-1 colere .. +1 triste), levee des sourcils, sourire (-1 .. 1),
    paupieres (-.4 ecarquille .. 1 ferme), bouche ouverte (0 .. 1).  ->  (n, 6, 4, 4) matrices locales."""
    pv = _pivots()
    k = ECH_TETE
    n = len(E)
    out = np.tile(np.eye(4), (n, 8, 1, 1))
    ang, lev, sm, pau, ouv = E[:, 0], E[:, 1], E[:, 2], E[:, 3], E[:, 4]
    for j, (cle, s) in enumerate((('sg', -1), ('sd', 1))):
        th = np.radians(-s * ang * 27.0)
        c, sn = np.cos(th), np.sin(th)
        R = np.tile(np.eye(4), (n, 1, 1))
        R[:, 0, 0], R[:, 0, 1], R[:, 1, 0], R[:, 1, 1] = c, sn, -sn, c
        p = pv[cle]
        M = _T(-p) @ R @ _T(p + np.array([0, 0, 0]))
        M[:, 3, 1] += lev * .034 * k
        out[:, j] = M
    out[:, 2, 3, 1] = -pau * .047 * k
    for j, s in ((3, -1), (4, 1)):
        th = np.radians(s * sm * 30.0)
        c, sn = np.cos(th), np.sin(th)
        R = np.tile(np.eye(4), (n, 1, 1))
        R[:, 0, 0], R[:, 0, 1], R[:, 1, 0], R[:, 1, 1] = c * (1 + .12 * sm), sn, -sn, c
        p = pv['b']
        out[:, j] = _T(-p) @ R @ _T(p)
    S = np.tile(np.eye(4), (n, 1, 1))
    S[:, 1, 1] = .04 + .96 * np.clip(ouv, 0, 1)
    S[:, 0, 0] = 1 + .15 * np.clip(ouv, 0, 1) - .1 * np.clip(-sm, 0, 1)
    p = pv['b'] + np.array([0, -.008 * k, 0])
    out[:, 5] = _T(-p) @ S @ _T(p)
    if E.shape[1] >= 7:                                  # V14 : le regard (les iris glissent sur le blanc de l'oeil)
        gx, gy = np.clip(E[:, 5], -1, 1) * .0165, np.clip(E[:, 6], -1, 1) * .0095
        dz = -(.02 - .02 * np.sqrt(np.clip(1 - (gx / .044) ** 2 - (gy / .031) ** 2, 0, 1)))
        for j in (6, 7):
            out[:, j, 3, 0] = gx * k
            out[:, j, 3, 1] = gy * k
            out[:, j, 3, 2] = dz * k
    return out


_MLOC_NEUTRE = [None]


def mloc_neutre():
    if _MLOC_NEUTRE[0] is None:
        _MLOC_NEUTRE[0] = expr_locales(np.zeros((1, NB_EXPR)))[0]
    return _MLOC_NEUTRE[0]


def _interp(y, xs, ys):
    return np.interp(y, xs, ys)


# remodelage du torse : le torse est dessine dans l'ancien gabarit (gros haricot), puis on le
# remodele en silhouette d'adulte : epaules carrees, taille marquee, bassin, torse moins epais.
_TY = ((-.3, -.16, 0.0, .38, .62), (-.27, -.14, 0.0, .46, .56))          # hauteur ancienne -> nouvelle
_TX = ((-.3, -.05, .08, .16, .3, .4, .5, .62), (.7, .7, .66, .64, .72, .78, .74, .62))   # largeur selon la hauteur
_TZ = .6


def _remodeler_torse(mb):
    yo, yn = np.array(_TY[0]), np.array(_TY[1])
    dy = np.gradient(yn) / np.gradient(yo)
    for v, n in zip(mb.V, mb.N):
        y = v[:, 1].copy()
        sx = _interp(y, _TX[0], _TX[1])
        sy = _interp(y, yo, dy)
        v[:, 0] *= sx
        v[:, 1] = _interp(y, yo, yn)
        v[:, 2] *= _TZ
        n[:, 0] /= sx
        n[:, 1] /= sy
        n[:, 2] /= _TZ
        n /= np.maximum(1e-6, np.linalg.norm(n, axis=1))[:, None]
    return mb


def torse_mesh(L):
    import details
    mb = _torse_brut(L)
    details.banane_base(L, mb)               # V14 : sac banane, posé sur le torse avant le remodelage
    _remodeler_torse(mb)
    P = L['peau']
    # cou + creux de la nuque, posés après le remodelage (dimensions réelles)
    mb.cyl((0, .47, -.005), .052, .14, P, seg=12, r2=.047)
    mb.ell((0, .5, -.035), (.055, .03, .04), dark(P, .9), seg=8, rings=4)
    return mb


def _torse_brut(L):
    """origine = point 'bassin', haut = +y, avant = +z."""
    mb = MB()
    lw = L['large']
    H, B, S = L['haut'], L['bas'], L['second']
    t = L['tenue']
    if t == 'robe':
        mb.cyl((0, -.24, 0), .33 * lw, .42, H, seg=16, r2=.22 * lw, bottom=True)
    else:
        mb.rbox((0, 0.0, 0), (.5 * lw, .32, .38), .13, B, m=2)
        mb.rbox((0, .1, 0), (.52 * lw, .05, .39), .02, dark(B, .7))
        mb.rbox((0, .1, .196), (.065, .042, .012), .008, '#c9c6dc')
        mb.rbox((0, .1, .2), (.035, .018, .01), .004, dark(B, .55))
        for s_ in (-1, 1):                                   # coutures des poches
            mb.capsule((s_ * .13, .065, .19), (s_ * .19, -.02, .175), .008, dark(B, .78), seg=4, rings=2)
    if t == 'manteau':
        mb.rbox((0, .17, 0), (.57 * lw, .82, .44), .2, H, m=2)
        for k in range(3):
            mb.ell((0, .42 - k * .14, .222), .022, S, seg=6, rings=4)
        for s in (-1, 1):
            mb.rbox((s * .09, .45, .2), (.12, .2, .04), .02, dark(H, .85), F.rot_z(-s * 18))
        mb.rbox((0, .25, .218), (.012, .62, .01), .004, dark(H, .7))
    elif t == 'costume':
        mb.rbox((0, .3, 0), (.56 * lw, .54, .42), .18, H, m=2)
        mb.rbox((0, .42, .2), (.13, .24, .03), .02, '#f4f2f8')
        mb.rbox((0, .39, .216), (.05, .22, .01), .01, L.get('cravate', '#8e2f4d'))
        for s in (-1, 1):
            mb.rbox((s * .1, .43, .205), (.08, .22, .02), .01, dark(H, .7), F.rot_z(-s * 15))
    else:
        mb.rbox((0, .3, 0), (.54 * lw, .52, .41), .18, H if t != 'gilet' else S, m=2)
    if t == 'tshirt':
        mb.torus((0, .54, .0), .12, .028, dark(H, .85), seg=14, sides=4)
        if L.get('logo', True):
            mb.disc((0, .34, .207), .07, S, 14, M=F.rot_x(90))
    elif t == 'rayures':
        for y in (.14, .26, .38, .5):
            mb.rbox((0, y, 0), (.552 * lw, .045, .422), .02, S)
    elif t == 'sweat':
        mb.ell((0, .5, -.17), (.24, .13, .13), dark(H, .9), seg=12, rings=6)
        mb.rbox((0, .14, .2), (.3, .13, .03), .03, dark(H, .88))
        for s in (-1, 1):
            mb.capsule((s * .05, .5, .2), (s * .055, .37, .215), .012, '#f4f2f8', seg=5, rings=3)
    elif t == 'gilet':
        mb.rbox((0, .31, 0), (.556 * lw, .5, .422), .18, H, m=2)
        mb.rbox((0, .33, .205), (.11, .46, .03), .02, S)
        for k in range(3):
            mb.ell((.07, .42 - k * .1, .216), .015, dark(H, .6), seg=5, rings=3)
    elif t == 'tablier':
        mb.rbox((0, .2, .2), (.4, .62, .03), .03, S)
        mb.rbox((0, .1, .218), (.2, .1, .01), .01, dark(S, .8))
    elif t == 'uniforme':
        mb.rbox((0, .1, 0), (.53 * lw, .06, .4), .02, '#1a1a22')
        mb.rbox((.08, .1, .2), (.06, .05, .02), .01, '#c9c6dc')
        mb.ell((-.12, .4, .21), (.035, .045, .012), '#e0b44c', seg=8, rings=4)
        for s_ in (-1, 1):
            mb.rbox((s_ * .2, .52, 0), (.12, .03, .14), .01, dark(H, .7))
        mb.rbox((0, .26, .207), (.3, .06, .01), .01, '#f4f2f8')
        mb.rbox((0, .26, -.207), (.3, .06, .01), .01, '#f4f2f8')
    elif t == 'polo':
        for s in (-1, 1):
            mb.rbox((s * .07, .53, .14), (.1, .04, .1), .015, dark(H, .85), F.rot_z(-s * 25))
        mb.ell((0, .44, .21), .014, '#f4f2f8', seg=5, rings=3)
    elif t == 'carreaux':
        for k in range(5):
            mb.rbox((-.2 + k * .1, .3, .2), (.025, .46, .02), .008, S)
        for k in range(4):
            mb.rbox((0, .1 + k * .12, .2), (.46, .022, .022), .008, S)
        mb.torus((0, .54, .0), .12, .03, dark(H, .8), seg=14, sides=4)
    elif t == 'jogging':
        mb.rbox((0, .48, .17), (.08, .1, .1), .03, dark(H, .85))
        for s_ in (-1, 1):
            mb.rbox((s_ * .265 * lw, .3, 0), (.02, .5, .1), .01, S)
            mb.rbox((s_ * .245 * lw, 0, 0), (.02, .3, .08), .01, S)
        mb.rbox((0, .34, .207), (.012, .4, .01), .004, '#c9c6dc')
    elif t == 'cuir':
        mb.rbox((0, .3, .19), (.16, .5, .04), .03, S)
        for s_ in (-1, 1):
            mb.rbox((s_ * .1, .46, .205), (.09, .18, .02), .01, dark(H, .75), F.rot_z(-s_ * 20))
            mb.rbox((s_ * .2, .2, .2), (.08, .06, .02), .01, dark(H, .7))
        mb.rbox((.075, .3, .214), (.008, .46, .008), .003, '#c9c6dc')
    elif t == 'hawai':
        import random as _r
        rr = _r.Random(hash(H) % 1000)
        for _ in range(9):
            mb.disc((rr.uniform(-.2, .2), rr.uniform(.08, .5), .208), rr.uniform(.025, .045), S, 8, M=F.rot_x(90))
        for s_ in (-1, 1):
            mb.rbox((s_ * .07, .52, .15), (.1, .04, .12), .015, dark(H, .85), F.rot_z(-s_ * 25))
    elif t == 'cardigan':
        mb.rbox((0, .17, 0), (.56 * lw, .7, .43), .19, H, m=2)
        mb.rbox((0, .33, .2), (.1, .44, .03), .02, S)
        for k in range(4):
            mb.ell((.06, .45 - k * .1, .216), .014, dark(H, .6), seg=5, rings=3)
    elif t == 'robe_soiree':
        mb.cyl((0, -.3, 0), .36 * lw, .5, H, seg=18, r2=.2 * lw, bottom=True)
        mb.rbox((0, .1, 0), (.5 * lw, .06, .39), .02, S)
        mb.torus((0, .5, 0), .14, .02, S, seg=14, sides=4)
    if L.get('ventre'):
        mb.ell((0, .15, .1), (.27 * lw, .25, .24), H, seg=14, rings=8)
    if 'chaine' in L['acc']:
        mb.torus((0, .5, .05), .15, .015, '#f2c94c', M=F.rot_x(20), seg=16, sides=4)
        mb.ell((0, .36, .21), .03, '#f2c94c', seg=6, rings=4)
    if 'tote' in L['acc']:
        c = L.get('tote_col', '#efe3c8')
        mb.capsule((.2, .55, .06), (.24, .1, .12), .015, dark(c, .85), seg=5, rings=3)
        mb.rbox((.28, -.02, .08), (.06, .3, .26), .03, c)
    if 'sac_dos' in L['acc']:
        c = L.get('sac_col', '#3f6fae')
        mb.rbox((0, .28, -.27), (.36, .42, .16), .07, c, m=2)
        mb.rbox((0, .2, -.35), (.24, .16, .04), .03, dark(c, .8))
        for s_ in (-1, 1):
            mb.capsule((s_ * .13, .52, .18), (s_ * .15, .1, .2), .018, dark(c, .75), seg=5, rings=3)
    if 'appareil' in L['acc']:
        mb.rbox((0, .25, .25), (.16, .1, .07), .02, '#22222c')
        mb.cyl((0, .25, .28), .035, .05, '#4a4a5a', M=F.rot_x(90), seg=10)
        mb.capsule((-.12, .5, .15), (.12, .5, .15), .01, '#22222c', seg=4, rings=2)
    if 'noeud' in L['acc']:
        for s in (-1, 1):
            mb.ell((s * .05, .5, .21), (.05, .03, .02), '#1a1a22', seg=8, rings=4)
        mb.ell((0, .5, .215), .02, '#1a1a22', seg=6, rings=3)
    if 'echarpe' in L['acc']:
        c = L.get('echarpe_col', S)
        mb.torus((0, .55, .0), .16, .065, c, seg=16, sides=6)
        mb.rbox((.09, .4, .21), (.1, .26, .04), .03, c, F.rot_z(8))
    if 'sac' in L['acc']:
        c = L.get('sac_col', '#8a5a3a')
        mb.capsule((-.22, .54, .1), (.24, .04, .18), .018, dark(c, .8), seg=5, rings=3)
        mb.capsule((-.22, .54, -.1), (.24, .04, -.18), .018, dark(c, .8), seg=5, rings=3)
        mb.rbox((.3, .0, 0), (.08, .17, .21), .04, c)
    if 'badge' in L['acc']:
        mb.rbox((-.13, .42, .212), (.1, .05, .01), .01, '#f4f2f8')
    return mb


IRIS = ['#5a3a22', '#6b4a2a', '#3d2a1a', '#4f7a9a', '#5f8a5a', '#7a6a3a', '#3a5a7a']


def _graine(L):
    return L.get('graine_visage', (hash(str(L.get('haut', ''))) % 97) / 97.0)


def tete_mesh(L, r=.27):
    """tete : crane un peu ovale, machoire, oreilles, yeux (blanc, iris, pupille, reflet), nez fin, joues.
    Les parties qui BOUGENT (sourcils, paupieres, bouche) sont a part : visage_parts()."""
    mb = MB()
    P, Hc = L['peau'], L['cheveux']
    g = _graine(L)
    mb.ell((0, 0, 0), (r * .93, r * .99, r * .95), P, seg=24, rings=16)
    mb.ell((0, -.13, .07), (.178, .13, .17), P, seg=18, rings=10)                  # machoire
    mb.ell((0, -.205, .165), (.058, .04, .05), P, seg=10, rings=6)                 # menton
    for s in (-1, 1):
        mb.ell((s * r * .91, -.005, -.01), (.032, .062, .045), P, seg=10, rings=6)  # oreilles
        mb.ell((s * r * .935, -.005, .0), (.012, .036, .026), dark(P, .82), seg=6, rings=4)
    if 'lunettes_soleil' not in L['acc']:
        for s in (-1, 1):
            ex = s * .085
            mb.ell((ex, .02, .232), (.044, .031, .02), '#f6f3ec', seg=14, rings=8)         # blanc de l'oeil
            mb.ell((s * .043, .016, .241), (.007, .008, .006), '#e8a0a0', seg=6, rings=4)  # caroncule (coin de l'oeil)
            mb.rbox((ex, -.011, .244), (.05, .005, .01), .0025, dark(P, .82))              # paupiere du bas
            mb.capsule((s * .05, -.017, .247), (s * .118, -.012, .238), .0028, dark(P, .9), seg=4, rings=2)  # cernes
        # (iris, pupille et reflets : visage_parts(), ils bougent avec le regard)
    for s in (-1, 1):
        mb.ell((s * .128, -.062, .205), (.04, .02, .02), mix(P, '#ff8a96', .22), seg=8, rings=4)   # joues
    if L.get('nez', True):
        tn = .024 + .012 * g
        cn = mix(P, '#d8705e', .12 + .12 * g)
        mb.capsule((0, .045, .248), (0, -.022, .272), .0135, mix(P, dark(P, .9), .5), seg=8, rings=4)
        mb.ell((0, -.032, .27), (tn, tn * .85, tn * .95), cn, seg=12, rings=8)
        for s in (-1, 1):
            mb.ell((s * .017, -.034, .262), (.012, .011, .011), cn, seg=8, rings=4)          # ailes du nez
            mb.ell((s * .011, -.047, .266), (.0055, .004, .004), dark(P, .45), seg=6, rings=3)
    mb.ell((0, -.123, .236), (.03, .0095, .009), mix(P, '#b85a5a', .3), seg=10, rings=5)   # levre du bas
    for s in (-1, 1):                                                                       # levre du haut (arc)
        mb.ell((s * .013, -.099, .245), (.019, .0062, .0072), mix(P, '#b85a5a', .22), seg=8, rings=4)
    mb.rbox((0, -.075, .25), (.012, .02, .006), .003, dark(P, .9))                         # philtrum
    c = L['coiffure']
    n_cheveux = len(mb.V)
    if c in ('court', 'meches', 'chignon', 'queue'):
        mb.ell((0, .08, -.05), (r * 1.055, r * .86, r * 1.04), Hc, seg=16, rings=10)
        mb.ell((0, .2, .14), (.17, .065, .095), Hc, seg=10, rings=6)
        if c == 'meches':
            for s in (-1, 1):
                mb.ell((s * .2, -.05, -.03), (.1, .2, .2), Hc, seg=10, rings=6)
        elif c == 'chignon':
            mb.ell((0, .3, -.09), .11, Hc, seg=10, rings=6)
        elif c == 'queue':
            mb.ell((0, -.02, -.31), (.075, .17, .075), Hc, seg=8, rings=6)
            mb.torus((0, .12, -.285), .045, .015, L['second'], seg=8, sides=4, M=F.rot_x(70))
    elif c == 'afro':
        mb.ell((0, .16, -.1), (.36, .31, .33), Hc, seg=16, rings=10)
    elif c == 'crete':
        mb.ell((0, .06, -.04), (r * 1.02, r * .8, r * 1.02), dark(P, .82), seg=14, rings=8)
        for k in range(5):
            a = math.radians(-50 + k * 32)
            mb.ell((0, .25 * math.cos(a) + .02, .25 * math.sin(a) - .02), (.04, .09, .06), Hc, seg=6, rings=4,
                   M=F.rot_x(math.degrees(a)))
    elif c == 'bonnet':
        bc = L.get('bonnet_col', L['second'])
        mb.ell((0, .14, -.02), (.29, .24, .29), bc, seg=16, rings=10)
        mb.torus((0, .12, -.015), .272, .05, dark(bc, .82), seg=18, sides=6)
        mb.ell((0, .4, -.04), .085, L.get('pompon', '#f4f2f8'), seg=10, rings=6)
    elif c == 'casquette':
        cc = L.get('casquette_col', L['second'])
        mb.ell((0, .11, -.01), (.285, .2, .285), cc, seg=16, rings=8)
        mb.rbox((0, .1, .28), (.27, .03, .2), .02, dark(cc, .85), F.rot_x(-8))
        mb.ell((0, .3, -.01), .025, dark(cc, .7), seg=6, rings=3)
    elif c == 'casquette_inv':
        cc = L.get('casquette_col', L['second'])
        mb.ell((0, .11, -.01), (.285, .2, .285), cc, seg=16, rings=8)
        mb.rbox((0, .08, -.29), (.27, .03, .2), .02, dark(cc, .85), F.rot_x(8))
    elif c == 'gapette':
        mb.ell((0, .13, -.01), (.3, .13, .3), L.get('casquette_col', '#6b5a48'), seg=16, rings=8)
        mb.rbox((0, .12, .25), (.27, .03, .14), .02, dark(L.get('casquette_col', '#6b5a48'), .85))
    elif c == 'kepi':
        kc = L.get('casquette_col', '#1f2a4a')
        mb.ell((0, .06, -.04), (r * 1.03, r * .78, r * 1.03), Hc, seg=14, rings=8)
        mb.cyl((0, .1, -.01), .265, .17, kc, seg=18, r2=.285)
        mb.cyl((0, .17, -.01), .287, .03, '#e0b44c', seg=18, top=False)
        mb.rbox((0, .11, .27), (.26, .025, .14), .02, '#111118', F.rot_x(-12))
        mb.ell((0, .2, .27), (.04, .05, .015), '#e0b44c', seg=8, rings=4)
    elif c == 'gomina':
        mb.ell((0, .1, -.05), (r * 1.05, r * .82, r * 1.04), Hc, seg=16, rings=10)
        mb.ell((0, .22, .1), (.2, .07, .14), Hc, seg=10, rings=6, M=F.rot_x(-15))
    for v in mb.V[n_cheveux:]:                       # le crane est plus etroit que dans l'ancien gabarit
        v[:, 0] *= .935
    # accessoires
    a = L['acc']
    if 'lunettes' in a:
        for s in (-1, 1):
            mb.torus((s * .085, .02, r * .97), .052, .011, '#1d1a26', seg=12, sides=4, M=F.rot_x(90))
        mb.box((0, .025, r * .99), (.06, .012, .012), '#1d1a26')
    if 'lunettes_soleil' in a:
        mb.rbox((0, .03, r * .93), (.32, .08, .06), .03, '#121218')
        mb.rbox((-.07, .05, r * .96), (.06, .015, .01), .005, '#4a4a66')
    if 'moustache' in a:
        mb.ell((0, -.088, .245), (.06, .018, .02), L.get('moustache_col', Hc), seg=10, rings=5)
    if 'barbe' in a:
        mb.ell((0, -.15, .1), (.19, .12, .16), Hc, seg=12, rings=6)
        mb.ell((0, -.088, .245), (.06, .018, .02), Hc, seg=10, rings=5)
    if 'barbe3' in a:
        # barbe de 4 jours : ombre bleutee sur le bas du visage
        for k in range(14):
            ang = -1.1 + 2.2 * k / 13
            mb.ell((math.sin(ang) * r * .82, -.11 + abs(ang) * .03, math.cos(ang) * r * .82), (.035, .03, .012),
                   mix(L['peau'], '#3a3a48', .45), seg=5, rings=3)
    if 'casque' in a:
        cc = L.get('casque_col', '#22222c')
        for k in range(6):
            a0 = math.pi * k / 6
            a1 = math.pi * (k + 1) / 6
            p0 = (math.cos(a0) * .3, math.sin(a0) * .3 + .02, -.02)
            p1 = (math.cos(a1) * .3, math.sin(a1) * .3 + .02, -.02)
            mb.capsule(p0, p1, .028, cc, seg=6, rings=3)
        for s in (-1, 1):
            mb.ell((s * .29, .0, -.01), (.07, .11, .11), cc, seg=10, rings=6)
            mb.ell((s * .35, .0, -.01), (.02, .07, .07), L.get('casque_led', '#5fe9ff'), seg=8, rings=4)
    if 'bandana' in a:
        mb.torus((0, .14, -.01), .27, .045, L.get('bandana_col', '#d9433b'), seg=18, sides=6)
        mb.ell((0, .12, -.29), (.05, .08, .03), L.get('bandana_col', '#d9433b'), seg=6, rings=4)
    if 'chapeau' in a:
        cc = L.get('chapeau_col', '#efe3c8')
        mb.cyl((0, .14, -.01), .38, .025, cc, seg=20, bottom=True)
        mb.cyl((0, .16, -.01), .22, .14, cc, seg=16, r2=.2)
        mb.cyl((0, .17, -.01), .222, .035, '#d9433b', seg=16, top=False)
    if 'casque_velo' in a:
        cc = L.get('casque_col', '#5fb7a0')
        mb.ell((0, .14, -.02), (.3, .2, .32), cc, seg=16, rings=8)
        for k in range(3):
            mb.rbox((-.1 + k * .1, .3, -.02), (.04, .03, .36), .01, dark(cc, .7))
    if 'rouge' in a:
        mb.ell((0, -.105, r * .93), (.05, .018, .02), L.get('rouge_col', '#a8183a'), seg=8, rings=4)
    if 'oreillette' in a:
        mb.ell((.27, .0, .0), .03, '#22222c', seg=6, rings=4)
        mb.capsule((.27, -.02, 0), (.2, -.3, -.05), .008, '#22222c', seg=4, rings=2)
    if ECH_TETE != 1.0:
        for v in mb.V:
            v *= ECH_TETE
            v[:, 1] += .005
    return mb


ECH_TETE = .63


LONG = {}


def _len(a, b):
    pa, pb = np.array(Ph.REPOS[a]), np.array(Ph.REPOS[b])
    return float(np.linalg.norm(pa - pb))


L_BRAS = _len(Ph.EPG, Ph.COUDEG)
L_AVB = _len(Ph.COUDEG, Ph.MAING)
L_CUISSE = _len(Ph.HANCHEG, Ph.GENOUG)
L_TIBIA = _len(Ph.GENOUG, Ph.PIEDG)


def _galbe(mb, y0, y1, r0, r1, col, seg=12):
    """segment de membre galbe (tronc de cone + bouts arrondis)."""
    mb.cyl((0, y0, 0), r0, y1 - y0, col, seg=seg, top=False, bottom=False, r2=r1)
    mb.ell((0, y0, 0), r0, col, seg=seg, rings=6)
    mb.ell((0, y1, 0), r1, col, seg=seg, rings=6)


def membre_mesh(L, kind, main=None):
    """main = 'g' / 'd' : avant-bras de la version de près, avec la vraie main détaillée (details.py)."""
    mb = MB()
    P = L['peau']
    manche = L['haut'] if L['tenue'] != 'gilet' else L['second']
    if L['tenue'] == 'costume' or L['tenue'] == 'manteau':
        manche = L['haut']
    longues = L['manches'] == 'longues' or L['tenue'] in ('manteau', 'sweat', 'costume')
    jambe = L['bas'] if L['tenue'] not in ('robe', 'robe_soiree') else L.get('collant', P)
    ep = L.get('membres', 1.0)
    if L['tenue'] in ('cuir', 'cardigan', 'jogging', 'carreaux'):
        longues = True
    if kind == 'bras':
        if longues:
            _galbe(mb, 0, L_BRAS, .056 * ep, .046 * ep, manche)
            mb.ell((0, .01, 0), (.064 * ep, .062, .062 * ep), manche, seg=10, rings=6)       # epaule
            if L.get('ecusson'):                       # écusson de manche : patch noir, badge rond orange et blanc
                y = L_BRAS * .3
                rx = (.056 - .01 * .3) * ep + .003
                for s_ in (-1, 1):
                    M = F.rot_z(-s_ * 90)
                    mb.rbox((s_ * rx, y, 0), (.004, .062, .05), .004, '#1b1b22')
                    mb.disc((s_ * (rx + .0025), y + .004, 0), .017, '#ff7a1a', 12, M=M)
                    mb.disc((s_ * (rx + .0032), y + .004, 0), .011, '#f4f2f8', 10, M=M)
                    mb.rbox((s_ * (rx + .0028), y - .022, 0), (.002, .006, .036), .001, '#ff7a1a')
        else:
            _galbe(mb, 0, L_BRAS * .45, .06 * ep, .055 * ep, manche)
            mb.ell((0, .01, 0), (.066 * ep, .064, .064 * ep), manche, seg=10, rings=6)
            mb.torus((0, L_BRAS * .45, 0), .055 * ep, .012, dark(manche, .85), seg=10, sides=4)
            _galbe(mb, L_BRAS * .42, L_BRAS, .043, .039, P)
    elif kind == 'avb':
        if longues:
            _galbe(mb, 0, L_AVB, .046 * ep, .036 * ep, manche)
            mb.torus((0, L_AVB * .92, 0), .037, .011, dark(manche, .85), seg=10, sides=4)
        else:
            _galbe(mb, 0, L_AVB, .04, .03, P)
        if main is not None:
            import details
            mb.merge(details.main(L, L_AVB, main == 'd'))
    if kind == 'avb' and main is None:
        mb.ell((0, L_AVB + .004, 0), (.032, .026, .036), P, seg=8, rings=5)           # poignet
        mb.ell((0, L_AVB + .045, 0), (.03, .05, .048), P, seg=12, rings=7)            # paume
        mb.ell((0, L_AVB + .093, .003), (.027, .036, .044), P, seg=10, rings=6)       # doigts serres
        mb.capsule((0, L_AVB + .03, -.034), (.004, L_AVB + .068, -.054), .014, P, seg=6, rings=3)   # pouce
        for sx in (-1, 1):                                                              # separations des doigts
            for zz in (-.016, .002, .02):
                mb.capsule((sx * .026, L_AVB + .08, zz), (sx * .022, L_AVB + .116, zz), .003, dark(P, .8),
                           seg=4, rings=2)
    if L['tenue'] == 'jogging' and kind in ('bras', 'avb', 'cuisse', 'tibia'):
        ln = {'bras': L_BRAS, 'avb': L_AVB, 'cuisse': L_CUISSE, 'tibia': L_TIBIA}[kind]
        rr = (.054 if kind == 'bras' else .044 if kind == 'avb' else .078 if kind == 'cuisse' else .062) * ep
        mb.capsule((rr * .9, ln * .05, 0), (rr * .82, ln * .9, 0), .009, L['second'], seg=5, rings=3)
    if kind == 'cuisse':
        _galbe(mb, 0, L_CUISSE, .085 * ep, .062 * ep, jambe)
        mb.ell((0, .02, 0), (.088 * ep, .07, .086 * ep), jambe, seg=10, rings=6)
    elif kind == 'tibia':
        _galbe(mb, 0, L_TIBIA * .38, .062 * ep, .066 * ep, jambe)                       # mollet
        _galbe(mb, L_TIBIA * .38, L_TIBIA, .066 * ep, .046 * ep, jambe)
        if L['tenue'] not in ('robe', 'robe_soiree'):
            mb.torus((0, L_TIBIA - .04, 0), .052 * ep, .014, dark(jambe, .82), seg=12, sides=4)   # revers
        sh = L['chaussures']
        clair = F.rgb(sh)[0] + F.rgb(sh)[1] + F.rgb(sh)[2] > 2.2
        semelle = '#c9c6dc' if clair else ('#efeef2' if L.get('baskets', True) else dark(sh, .5))
        T = L_TIBIA
        mb.rbox((0, T + .056, -.06), (.112, .028, .29), .012, semelle)                 # semelle
        mb.rbox((0, T + .016, -.03), (.1, .085, .22), .04, sh, m=2)                   # tige
        mb.ell((0, T + .03, -.15), (.052, .04, .07), sh, seg=12, rings=6)             # bout rond
        mb.rbox((0, T + .012, .065), (.104, .075, .055), .025, dark(sh, .84))         # contrefort
        mb.rbox((0, T - .022, -.06), (.05, .022, .11), .01, dark(sh, .9) if clair else mix(sh, '#ffffff', .2))
        lac = '#f4f2f8' if not clair else '#8a8798'
        for k in range(3):                                                             # lacets
            mb.rbox((0, T - .03 + k * .011, -.035 - k * .038), (.058, .008, .01), .003, lac)
    return mb


# ---------------------------------------------------------------------------
#  le rig
# ---------------------------------------------------------------------------
def _ombre_mesh():
    mb = MB()
    for r, a in ((.6, .07), (.5, .07), (.41, .08), (.32, .08), (.22, .08)):
        b = MB()
        b.disc((0, 0, 0), r, '#000000', 20)
        for v, n, c in zip(b.V, b.N, b.C):
            c[:, 3] = a
            mb.V.append(v)
            mb.N.append(n)
            mb.C.append(c)
    return mb


_OMBRE = None


def ombre(parent):
    global _OMBRE
    if _OMBRE is None:
        _OMBRE = _ombre_mesh().node('ombre')
    o = _OMBRE.copy_to(parent)
    o.set_transparency(TransparencyAttrib.M_alpha)
    o.set_depth_write(False)
    o.set_bin('fixed', 5)
    return o


def _n(v):
    l = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if l < 1e-9:
        return (0.0, 1.0, 0.0)
    return (v[0] / l, v[1] / l, v[2] / l)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _ortho(r, u):
    d = r[0] * u[0] + r[1] * u[1] + r[2] * u[2]
    v = (r[0] - u[0] * d, r[1] - u[1] * d, r[2] - u[2] * d)
    l = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if l < 1e-6:
        return _n(_cross(u, (0, 0, 1.0)))
    return (v[0] / l, v[1] / l, v[2] / l)


def _mat(np_, r, u, f, p, s):
    np_.set_mat(LMatrix4f(r[0] * s, r[1] * s, r[2] * s, 0,
                          u[0] * s, u[1] * s, u[2] * s, 0,
                          f[0] * s, f[1] * s, f[2] * s, 0,
                          p[0], p[1], p[2], 1))


DEBUG_CLOPE = {}


def clope_bouche(node, main, tet, rh, uh, s, cote, axe='z', fil=.034):
    """la clope (ou le joint) qui arrive à la bouche : le filtre se pose sur les lèvres, la clope ressort vers
    l'avant et vers le côté de la main. Plus la main est près de la bouche, plus on « colle » à cette pose.
    axe : l'axe du modèle qui va du filtre vers le bout ; fil : distance origine du modèle → filtre."""
    fh = _cross(rh, uh)
    M = (tet[0] + uh[0] * -.063 * s + fh[0] * .162 * s, tet[1] + uh[1] * -.063 * s + fh[1] * .162 * s,
         tet[2] + uh[2] * -.063 * s + fh[2] * .162 * s)
    dx, dy, dz = main[0] - M[0], main[1] - M[1], main[2] - M[2]
    dist = math.sqrt(dx * dx + dy * dy + dz * dz)
    k = (.25 * s - dist) / (.08 * s)
    DEBUG_CLOPE[axe] = (round(dist, 3), round(s, 2), round(k, 2))
    if k <= 0:
        return
    k = min(1.0, k)
    k = k * k * (3 - 2 * k)
    d = _n((fh[0] * .8 + rh[0] * .42 * cote - uh[0] * .3, fh[1] * .8 + rh[1] * .42 * cote - uh[1] * .3,
            fh[2] * .8 + rh[2] * .42 * cote - uh[2] * .3))
    b = _ortho(uh, d)
    if axe == 'y':
        y_, z_ = d, b
    else:
        z_, y_ = d, b
    x_ = _cross(y_, z_)
    O = (M[0] + d[0] * fil, M[1] + d[1] * fil, M[2] + d[2] * fil)
    if k < .999:
        m = node.get_mat()
        cx, cy, cz, cp = m.get_row3(0), m.get_row3(1), m.get_row3(2), m.get_row3(3)
        lx = lambda a, b_: (a[0] + (b_[0] - a[0]) * k, a[1] + (b_[1] - a[1]) * k, a[2] + (b_[2] - a[2]) * k)
        prim = lx((cy[0], cy[1], cy[2]), y_) if axe == 'y' else lx((cz[0], cz[1], cz[2]), z_)
        sec = lx((cz[0], cz[1], cz[2]), z_) if axe == 'y' else lx((cy[0], cy[1], cy[2]), y_)
        prim = _n(prim)
        sec = _ortho(sec, prim)
        if axe == 'y':
            y_, z_ = prim, sec
        else:
            z_, y_ = prim, sec
        x_ = _cross(y_, z_)
        O = lx((cp[0], cp[1], cp[2]), O)
    _mat(node, x_, y_, z_, O, 1.0)


def _poser_objet(node, coude, main, r, dy, s, avance=.045):
    d = (main[0] - coude[0], main[1] - coude[1], main[2] - coude[2])
    ul = _n(d)
    rl = _ortho(r, ul)
    fl = _cross(rl, ul)
    up = (-fl[0], -fl[1], -fl[2])
    fw = _cross(rl, up)
    k = dy * s
    a = avance * s
    pp = (main[0] + ul[0] * a - up[0] * k, main[1] + ul[1] * a - up[1] * k, main[2] + ul[2] * a - up[2] * k)
    _mat(node, rl, up, fw, pp, 1.0)


LIMBS = ((Ph.EPG, Ph.COUDEG, 'bras'), (Ph.EPD, Ph.COUDED, 'bras'),
         (Ph.COUDEG, Ph.MAING, 'avb'), (Ph.COUDED, Ph.MAIND, 'avb'),
         (Ph.HANCHEG, Ph.GENOUG, 'cuisse'), (Ph.HANCHED, Ph.GENOUD, 'cuisse'),
         (Ph.GENOUG, Ph.PIEDG, 'tibia'), (Ph.GENOUD, Ph.PIEDD, 'tibia'))


class Rig:
    def __init__(self, root, L, taille, ombres_root):
        import details
        self.s = taille
        mt = torse_mesh(L)
        mt.merge(details.torse(L))
        self.torse = mt.node('torse')
        self.torse.reparent_to(root)
        mh = tete_mesh(L)
        mh.merge(details.tete(L))
        self.tete = mh.node('tete')
        self.tete.reparent_to(root)
        self.expr = np.zeros(NB_EXPR)
        self.mloc = mloc_neutre()
        self.visage = []
        for i, mb in enumerate(visage_parts(L)):
            if mb.V:
                nd = mb.node('visage%d' % i)
                nd.reparent_to(self.tete)
                self.visage.append((i, nd))
        self._expr_vu = None
        tpl = {}
        self.limbs = []
        for i, (a, b, kind) in enumerate(LIMBS):
            cle = kind if kind != 'avb' else ('avb_g' if i == 2 else 'avb_d')      # V14 : vraies mains, de près
            if cle not in tpl:
                mbm = membre_mesh(L, kind, main=None if kind != 'avb' else cle[-1])
                mbm.merge(details.membre(L, kind, L_BRAS, L_AVB, L_CUISSE, L_TIBIA))
                if kind == 'avb':
                    mbm.merge(details.avant_bras_acc(L, L_AVB, cle == 'avb_d'))
                tpl[cle] = mbm.node(cle)
                tpl[cle].reparent_to(root)
                node = tpl[cle]
            else:
                node = tpl[cle].copy_to(root)
            self.limbs.append((node, a, b))
        self.ombre = ombre(ombres_root)
        self.ombre.set_scale(taille)
        self.right = (1.0, 0.0, 0.0)
        self.up = (0.0, 1.0, 0.0)
        self.fwd = (0.0, 0.0, 1.0)
        self.mains = (0.0, 0.0, 0.0)
        self.main_d = (0.0, 0.0, 0.0)
        self.visible = True
        self.prop = None
        self.prop_dy = .07
        self.prop_g = None
        self.prop_g_dy = .0

    def poser_visage(self, mloc):
        self.mloc = mloc

    def tenir_g(self, node, dy=.0):
        """objet dans la main GAUCHE (clope, telephone...) ; None pour lacher."""
        if self.prop_g is not None and self.prop_g is not node:
            self.prop_g.hide()
        self.prop_g = node
        self.prop_g_dy = dy
        if node is not None:
            node.show()

    def tenir(self, node, dy=.07):
        """node (NodePath) suit la main droite ; None pour lacher."""
        self.prop = node
        self.prop_dy = dy

    def cacher(self, v):
        self.visible = not v
        for n in [self.torse, self.tete, self.ombre] + [l[0] for l in self.limbs] + ([self.prop] if self.prop else []) + ([self.prop_g] if self.prop_g else []):
            if v:
                n.hide()
            else:
                n.show()

    def maj(self, P):
        s = self.s
        pel, che, tet = P[Ph.BASSIN], P[Ph.TORSE], P[Ph.TETE]
        eg, ed = P[Ph.EPG], P[Ph.EPD]
        u = _n((che[0] - pel[0], che[1] - pel[1], che[2] - pel[2]))
        r = _ortho((ed[0] - eg[0], ed[1] - eg[1], ed[2] - eg[2]), u)
        f = _cross(r, u)
        self.right, self.up, self.fwd = r, u, f
        _mat(self.torse, r, u, f, pel, s)
        uh = _n((tet[0] - che[0], tet[1] - che[1], tet[2] - che[2]))
        uh = _n((uh[0] + u[0] * .6, uh[1] + u[1] * .6, uh[2] + u[2] * .6))
        rh = _ortho(r, uh)
        _mat(self.tete, rh, uh, _cross(rh, uh), tet, s)
        if self.mloc is not self._expr_vu:
            self._expr_vu = Ml = self.mloc
            for i, nd in self.visage:
                nd.set_mat(LMatrix4f(*Ml[i].astype(np.float32).ravel().tolist()))
        for node, a, b in self.limbs:
            A, B = P[a], P[b]
            d = (B[0] - A[0], B[1] - A[1], B[2] - A[2])
            ln = math.sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2])
            if ln < 1e-6:
                continue
            ul = (d[0] / ln, d[1] / ln, d[2] / ln)
            rl = _ortho(r, ul)
            fl = _cross(rl, ul)
            _mat(node, rl, ul, fl, A, s)
        mg, md = P[Ph.MAING], P[Ph.MAIND]
        self.mains = ((mg[0] + md[0]) / 2, (mg[1] + md[1]) / 2, (mg[2] + md[2]) / 2)
        self.main_d = md
        if self.prop is not None:
            A = P[Ph.COUDED]
            d = (md[0] - A[0], md[1] - A[1], md[2] - A[2])
            ul = _n(d)
            rl = _ortho(r, ul)
            fl = _cross(rl, ul)
            up = (-fl[0], -fl[1], -fl[2])
            fw = _cross(rl, up)
            k = self.prop_dy * s
            pp = (md[0] + ul[0] * .03 * s - up[0] * k, md[1] + ul[1] * .03 * s - up[1] * k,
                  md[2] + ul[2] * .03 * s - up[2] * k)
            _mat(self.prop, rl, up, fw, pp, 1.0)
            if getattr(self, 'prop_clope', False):
                clope_bouche(self.prop, md, tet, rh, uh, s, 1.0, 'y', .006)
        if self.prop_g is not None:
            _poser_objet(self.prop_g, P[Ph.COUDEG], mg, r, self.prop_g_dy, s)
            if getattr(self, 'prop_g_clope', False):
                clope_bouche(self.prop_g, mg, tet, rh, uh, s, -1.0, 'z', .034)
        h = max(0.0, pel[1] - .9 * s)
        k = s / (1 + h * .6)
        self.ombre.set_pos(pel[0], .035, pel[2])
        self.ombre.set_scale(k)


# ---------------------------------------------------------------------------
#  RIG OPTIMISE : tout le perso en UN seul dessin (anime par le shader MONDE_SKIN)
# ---------------------------------------------------------------------------
from panda3d.core import (GeomVertexFormat, GeomVertexArrayFormat, GeomVertexData, Geom, GeomTriangles, GeomNode,
                          InternalName, NodePath, PTA_LMatrix4f, PTA_LVecBase4f, LVecBase4f, BoundingSphere,
                          OmniBoundingVolume, Point3)

_FMT_SKIN = None


def _panda_shader(sh):
    if hasattr(sh, 'compile'):
        if not sh.compiled:
            sh.compile()
        return sh._shader
    return sh


def _fmt_skin():
    global _FMT_SKIN
    if _FMT_SKIN is None:
        a = GeomVertexArrayFormat()
        a.add_column(InternalName.get_vertex(), 3, Geom.NT_float32, Geom.C_point)
        a.add_column(InternalName.get_normal(), 3, Geom.NT_float32, Geom.C_normal)
        a.add_column(InternalName.get_color(), 4, Geom.NT_float32, Geom.C_color)
        a.add_column(InternalName.make('bone'), 1, Geom.NT_float32, Geom.C_other)
        _FMT_SKIN = GeomVertexFormat.register_format(GeomVertexFormat(a))
    return _FMT_SKIN


def node_skin(parts, name='perso'):
    """parts : liste de (MB, indice_os). Retourne un NodePath avec une colonne 'bone' par sommet."""
    Vs, Ns, Cs, Bs = [], [], [], []
    for mb, b in parts:
        if not mb.V:
            continue
        V, N, C = mb.arrays()
        Vs.append(V)
        Ns.append(N)
        Cs.append(C)
        Bs.append(np.full((len(V), 1), float(b), np.float32))
    V, N, C, B = (np.concatenate(x) for x in (Vs, Ns, Cs, Bs))
    n = len(V)
    T = V.reshape(-1, 3, 3)
    fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    nn = N.reshape(-1, 3, 3).sum(1)
    bad = (fn * nn).sum(1) < 0
    if F.FLIP:
        bad = ~bad
    if bad.any():
        idx = np.arange(n).reshape(-1, 3)
        idx[bad] = idx[bad][:, [0, 2, 1]]
        idx = idx.reshape(-1)
        V, N, C, B = V[idx], N[idx], C[idx], B[idx]
    data = np.ascontiguousarray(np.concatenate([V, N, C, B], 1).astype(np.float32))
    vdata = GeomVertexData(name, _fmt_skin(), Geom.UH_static)
    vdata.unclean_set_num_rows(n)
    mv = memoryview(vdata.modify_array(0)).cast('B')
    mv[:] = data.tobytes()
    prim = GeomTriangles(Geom.UH_static)
    prim.set_index_type(Geom.NT_uint32)
    prim.add_consecutive_vertices(0, n)
    prim.close_primitive()
    geom = Geom(vdata)
    geom.add_primitive(prim)
    gn = GeomNode(name)
    gn.add_geom(geom)
    return NodePath(gn)


class OmbresBatch:
    """toutes les ombres des persos : un seul dessin, une case (x, z, taille, opacite) par perso."""
    N = 128

    def __init__(self, parent, shader):
        mb = _ombre_mesh()
        parts = []
        for i in range(self.N):
            parts.append((mb, i))
        self.np = node_skin(parts, 'ombres')
        self.np.reparent_to(parent)
        self.np.set_transparency(TransparencyAttrib.M_alpha)
        self.np.set_depth_write(False)
        self.np.set_bin('fixed', 5)
        self.np.node().set_bounds(OmniBoundingVolume())
        self.np.node().set_final(True)
        self.np.set_shader(_panda_shader(shader))
        self.data = PTA_LVecBase4f.empty_array(self.N)
        for i in range(self.N):
            self.data[i] = LVecBase4f(0, -999, 0, 0)
        self.np.set_shader_input('ombres', self.data)
        self.libres = list(range(self.N))

    def prendre(self):
        return self.libres.pop(0) if self.libres else None

    def poser(self, i, x, z, k, a=1.0):
        self.data[i] = LVecBase4f(x, z, k, a)


OMBRES = None      # cree par le jeu (nuit_en_ville) si le shader est disponible
LOD_DIST = 12.0    # V14 : en dessous, les persos passent en version détaillée (details.py)
CAM_POS = [0.0, 0.0, 0.0]


class SkinRig(Rig):
    """meme comportement que Rig, mais 1 seul dessin par perso (et l'ombre dans le lot commun)."""

    def __init__(self, root, L, taille, ombres_root, shader):
        import details
        self.s = taille
        if not L.get('_acc14'):                       # V14 : petits accessoires tirés au sort (diversité)
            details.accessoires(L)
            L['_acc14'] = True
        tm = torse_mesh(L)
        parts = [(tm, 0), (tete_mesh(L), 1)]
        for i, mb in enumerate(visage_parts(L)):
            parts.append((mb, 10 + i))
        self.expr = np.zeros(NB_EXPR)
        self.mloc = mloc_neutre()
        tpl = {}
        for i, (a, b, kind) in enumerate(LIMBS):
            if kind not in tpl:
                tpl[kind] = membre_mesh(L, kind)
            parts.append((tpl[kind], 2 + i))
        self.limbs = [(None, a, b) for a, b, kind in LIMBS]
        # V14 : deux niveaux de détail. De loin le modèle simple, de près (LOD_DIST) les vraies mains, les
        # coutures, les lacets... (details.py). Les deux partagent les mêmes os : on montre l'un ou l'autre.
        haut = [pp for pp in parts if not (2 + 2 <= pp[1] <= 2 + 3)]
        haut += [(details.torse(L), 0), (details.tete(L), 1),
                 (details.avant_bras_acc(L, L_AVB, False), 2 + 2), (details.avant_bras_acc(L, L_AVB, True), 2 + 3),
                 (details.tatouage(L, L_BRAS, True), 2 + 1)]
        dl = {}
        for i, (a, b, kind) in enumerate(LIMBS):
            if kind == 'avb':
                haut.append((membre_mesh(L, 'avb', main='g' if i == 2 else 'd'), 2 + i))
            if kind not in dl:
                dl[kind] = details.membre(L, kind, L_BRAS, L_AVB, L_CUISSE, L_TIBIA)
            if dl[kind].V:
                haut.append((dl[kind], 2 + i))
        self.np = NodePath('perso')
        self.np.reparent_to(root)
        self.np_bas = node_skin(parts)
        self.np_bas.reparent_to(self.np)
        self.np_haut = node_skin(haut, 'perso_hd')
        self.np_haut.reparent_to(self.np)
        self.np_haut.hide()
        self.hd = False
        self._gn_h = self.np_haut.node()
        self._gn_h.set_final(True)
        self.np.set_shader(_panda_shader(shader))
        self.B = PTA_LMatrix4f.empty_array(NB_OS)
        for i in range(NB_OS):
            self.B[i] = LMatrix4f.ident_mat()
        self.np.set_shader_input('bones', self.B)
        self.Bv = np.asarray(memoryview(self.B))          # (16, 4, 4) : ecrit directement par maj_lot
        self.Bv[10:18] = self.mloc
        self._bpos = None
        self._gn = self.np_bas.node()
        self._gn.set_final(True)
        self.torse = NodePath('torse')       # compatibilite (seul le joueur s'en sert)
        self.tete = NodePath('tete')
        self.o_i = OMBRES.prendre() if OMBRES is not None else None
        self.ombre = None if self.o_i is not None else ombre(ombres_root)
        if self.ombre is not None:
            self.ombre.set_scale(taille)
        self.right = (1.0, 0.0, 0.0)
        self.up = (0.0, 1.0, 0.0)
        self.fwd = (0.0, 0.0, 1.0)
        self.mains = (0.0, 0.0, 0.0)
        self.main_d = (0.0, 0.0, 0.0)
        self.visible = True
        self.prop = None
        self.prop_dy = .07
        self.prop_g = None
        self.prop_g_dy = .0

    def poser_visage(self, mloc):
        """expression du visage : matrices locales (relatives a la tete, composees dans le shader)."""
        self.mloc = mloc
        self.Bv[10:18] = mloc

    def cacher(self, v):
        self.visible = not v
        for n in [self.np] + ([self.ombre] if self.ombre is not None else []) + ([self.prop] if self.prop else []) + ([self.prop_g] if self.prop_g else []):
            if v:
                n.hide()
            else:
                n.show()
        if v and self.o_i is not None:
            OMBRES.poser(self.o_i, 0, -999, 0, 0)

    def maj(self, P):
        s = self.s
        B = self.B
        pel, che, tet = P[Ph.BASSIN], P[Ph.TORSE], P[Ph.TETE]
        eg, ed = P[Ph.EPG], P[Ph.EPD]
        u = _n((che[0] - pel[0], che[1] - pel[1], che[2] - pel[2]))
        r = _ortho((ed[0] - eg[0], ed[1] - eg[1], ed[2] - eg[2]), u)
        f = _cross(r, u)
        self.right, self.up, self.fwd = r, u, f
        B[0] = _m(r, u, f, pel, s)
        uh = _n((tet[0] - che[0], tet[1] - che[1], tet[2] - che[2]))
        uh = _n((uh[0] + u[0] * .6, uh[1] + u[1] * .6, uh[2] + u[2] * .6))
        rh = _ortho(r, uh)
        B[1] = _m(rh, uh, _cross(rh, uh), tet, s)
        for i, (_n_, a, b) in enumerate(self.limbs):
            A, Bp = P[a], P[b]
            d = (Bp[0] - A[0], Bp[1] - A[1], Bp[2] - A[2])
            ln = math.sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2])
            if ln < 1e-6:
                continue
            ul = (d[0] / ln, d[1] / ln, d[2] / ln)
            rl = _ortho(r, ul)
            B[2 + i] = _m(rl, ul, _cross(rl, ul), A, s)
        self._gn.set_bounds(BoundingSphere(Point3(pel[0], pel[1], pel[2]), 1.3 * s))
        self._gn_h.set_bounds(BoundingSphere(Point3(pel[0], pel[1], pel[2]), 1.3 * s))
        mg, md = P[Ph.MAING], P[Ph.MAIND]
        self.mains = ((mg[0] + md[0]) / 2, (mg[1] + md[1]) / 2, (mg[2] + md[2]) / 2)
        self.main_d = md
        if self.prop is not None:
            A = P[Ph.COUDED]
            d = (md[0] - A[0], md[1] - A[1], md[2] - A[2])
            ul = _n(d)
            rl = _ortho(r, ul)
            fl = _cross(rl, ul)
            up = (-fl[0], -fl[1], -fl[2])
            fw = _cross(rl, up)
            k = self.prop_dy * s
            pp = (md[0] + ul[0] * .03 * s - up[0] * k, md[1] + ul[1] * .03 * s - up[1] * k,
                  md[2] + ul[2] * .03 * s - up[2] * k)
            _mat(self.prop, rl, up, fw, pp, 1.0)
        if self.prop_g is not None:
            _poser_objet(self.prop_g, P[Ph.COUDEG], mg, r, self.prop_g_dy, s)
            if getattr(self, 'prop_g_clope', False):
                clope_bouche(self.prop_g, mg, tet, rh, uh, s, -1.0, 'z', .034)
        h = max(0.0, pel[1] - .9 * s)
        k = s / (1 + h * .6)
        if self.o_i is not None:
            if self.visible:
                OMBRES.poser(self.o_i, pel[0], pel[2], k)
        else:
            self.ombre.set_pos(pel[0], .035, pel[2])
            self.ombre.set_scale(k)


def _m(r, u, f, p, s):
    return LMatrix4f(r[0] * s, r[1] * s, r[2] * s, 0,
                     u[0] * s, u[1] * s, u[2] * s, 0,
                     f[0] * s, f[1] * s, f[2] * s, 0,
                     p[0], p[1], p[2], 1)



# ---------------------------------------------------------------------------
#  TOUS LES SQUELETTES D'UN COUP (numpy) : bien plus rapide que perso par perso
# ---------------------------------------------------------------------------
_IDX15 = np.arange(15)
_LA = np.array([a for a, b, k in LIMBS])
_LB = np.array([b for a, b, k in LIMBS])


def _nrm(v):
    l = np.sqrt((v * v).sum(-1))[..., None]
    return v / np.maximum(l, 1e-9)


def _orth(a, b):
    d = (a * b).sum(-1)[..., None]
    v = a - b * d
    l = np.sqrt((v * v).sum(-1))[..., None]
    bad = l[..., 0] < 1e-6
    out = v / np.maximum(l, 1e-9)
    if bad.any():
        z = np.zeros_like(b)
        z[..., 2] = 1.0
        out[bad] = _nrm(np.cross(b[bad], z[bad]))
    return out


def maj_lot(rigs, offsets, X):
    """rigs : liste de SkinRig ; offsets : indice du 1er point de chaque perso dans X."""
    if not rigs:
        return
    o = np.asarray(offsets)
    Pp = X[o[:, None] + _IDX15[None, :]]                 # (M, 15, 3)
    s = np.array([r.s for r in rigs])[:, None]
    pel, che, tet, eg, ed = (Pp[:, Ph.BASSIN], Pp[:, Ph.TORSE], Pp[:, Ph.TETE], Pp[:, Ph.EPG], Pp[:, Ph.EPD])
    u = _nrm(che - pel)
    r = _orth(ed - eg, u)
    f = np.cross(r, u)
    M = np.zeros((len(rigs), 10, 4, 4), np.float32)
    M[:, :, 3, 3] = 1.0
    M[:, 0, 0, :3], M[:, 0, 1, :3], M[:, 0, 2, :3], M[:, 0, 3, :3] = r * s, u * s, f * s, pel
    uh = _nrm(_nrm(tet - che) + u * .6)
    rh = _orth(r, uh)
    M[:, 1, 0, :3], M[:, 1, 1, :3], M[:, 1, 2, :3], M[:, 1, 3, :3] = rh * s, uh * s, np.cross(rh, uh) * s, tet
    A = Pp[:, _LA]                                       # (M, 8, 3)
    ul = _nrm(Pp[:, _LB] - A)
    rr = np.repeat(r[:, None, :], 8, axis=1)
    rl = _orth(rr, ul)
    fl = np.cross(rl, ul)
    s3 = s[:, None, :]
    M[:, 2:10, 0, :3], M[:, 2:10, 1, :3], M[:, 2:10, 2, :3], M[:, 2:10, 3, :3] = rl * s3, ul * s3, fl * s3, A
    # ombres : (x, z, taille, opacite)
    h = np.maximum(0.0, pel[:, 1] - .9 * s[:, 0])
    kk = s[:, 0] / (1 + h * .6)
    od = None
    if OMBRES is not None:
        od = np.asarray(memoryview(OMBRES.data))
    mg, md = Pp[:, Ph.MAING], Pp[:, Ph.MAIND]
    # en listes python : bien plus rapide que d'indexer numpy element par element
    rL, uL, fL, mdL = r.tolist(), u.tolist(), f.tolist(), md.tolist()
    maL, pelL, kkL = ((mg + md) * .5).tolist(), pel.tolist(), kk.tolist()
    cx, cy, cz = CAM_POS
    lod_in, lod_out = (LOD_DIST - .8) ** 2, (LOD_DIST + .8) ** 2
    for k, rg in enumerate(rigs):
        rg.Bv[:10] = M[k]
        rg.right, rg.up, rg.fwd = rL[k], uL[k], fL[k]
        mdk = mdL[k]
        rg.main_d = mdk
        rg.mains = maL[k]
        p = pelL[k]
        bp = rg._bpos
        if bp is None or abs(bp[0] - p[0]) + abs(bp[1] - p[1]) + abs(bp[2] - p[2]) > .25:
            rg._bpos = (p[0], p[1], p[2])
            bs = BoundingSphere(Point3(p[0], p[1], p[2]), 1.6 * rg.s + .3)
            rg._gn.set_bounds(bs)
            rg._gn_h.set_bounds(bs)
        # niveau de détail : la version détaillée seulement de près (avec un peu d'hystérésis)
        dx, dy, dz = p[0] - cx, p[1] - cy, p[2] - cz
        d2 = dx * dx + dy * dy + dz * dz
        if rg.hd:
            if d2 > lod_out:
                rg.hd = False
                rg.np_haut.hide()
                rg.np_bas.show()
        elif d2 < lod_in:
            rg.hd = True
            rg.np_bas.hide()
            rg.np_haut.show()
        if rg.prop is not None:
            Pk = Pp[k]
            Ak = Pk[Ph.COUDED]
            ulk = _n((mdk[0] - Ak[0], mdk[1] - Ak[1], mdk[2] - Ak[2]))
            rlk = _ortho(rg.right, ulk)
            flk = _cross(rlk, ulk)
            upk = (-flk[0], -flk[1], -flk[2])
            fwk = _cross(rlk, upk)
            kp = rg.prop_dy * rg.s
            pp = (mdk[0] + ulk[0] * .03 * rg.s - upk[0] * kp, mdk[1] + ulk[1] * .03 * rg.s - upk[1] * kp,
                  mdk[2] + ulk[2] * .03 * rg.s - upk[2] * kp)
            _mat(rg.prop, rlk, upk, fwk, pp, 1.0)
        if rg.prop_g is not None:
            Pk = Pp[k]
            mgk = Pk[Ph.MAING].tolist()
            _poser_objet(rg.prop_g, Pk[Ph.COUDEG].tolist(), mgk, rg.right, rg.prop_g_dy, rg.s)
            if getattr(rg, 'prop_g_clope', False):              # la clope arrive à la bouche
                clope_bouche(rg.prop_g, mgk, Pk[Ph.TETE].tolist(), rh[k].tolist(), uh[k].tolist(), rg.s, -1.0, 'z', .034)
        if rg.o_i is not None:
            if rg.visible:
                od[rg.o_i] = (p[0], p[2], kkL[k], 1.0)
        elif rg.ombre is not None:
            rg.ombre.set_pos(p[0], .035, p[2])
            rg.ombre.set_scale(kkL[k])
