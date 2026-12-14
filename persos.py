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
import visage as VS

PEAUX = ['#f3cfae', '#e8b993', '#c98e62', '#9a6440', '#6b4329']
VETEMENTS = ['#e8735a', '#3fa7a0', '#e0b045', '#8e5a9b', '#6fa8dc', '#efe3c8', '#4f7a4f', '#e48aa8',
             '#34406b', '#c94f5f', '#5fb7a0', '#f2a65a']
BAS = ['#34406b', '#2f3550', '#5a4a6a', '#4a3a30', '#2a2a36', '#6b7590', '#3f5a4a']
CHEVEUX = ['#2a2230', '#4a3024', '#7a4f30', '#d9b36a', '#b8463a', '#e8e4dc', '#3b2a4a']
CHAUSSURES = ['#f2f0f5', '#2a2a36', '#8a5a3a', '#d9433b', '#3f6fae']
COIFFURES = ['court', 'court', 'chignon', 'afro', 'queue', 'chauve', 'meches', 'crete', 'bonnet', 'casquette']
TENUES = ['tshirt', 'tshirt', 'sweat', 'manteau', 'gilet', 'robe', 'polo']


# pixel-font 3x5 pour les petites inscriptions brodées (patch « MARL ISLAND »)
_PIX = {'M': ('101', '111', '101', '101', '101'), 'A': ('010', '101', '111', '101', '101'),
        'R': ('110', '101', '110', '101', '101'), 'L': ('100', '100', '100', '100', '111'),
        'I': ('111', '010', '010', '010', '111'), 'S': ('011', '100', '010', '001', '110'),
        'N': ('101', '111', '111', '111', '101'), 'D': ('110', '101', '101', '101', '110'), ' ': ('000',) * 5,
        # V28 : les chiffres (numéros des maillots de foot)
        '0': ('111', '101', '101', '101', '111'), '1': ('010', '110', '010', '010', '111'),
        '2': ('111', '001', '111', '100', '111'), '3': ('111', '001', '011', '001', '111'),
        '4': ('101', '101', '111', '001', '001'), '5': ('111', '100', '111', '001', '111'),
        '6': ('111', '100', '111', '101', '111'), '7': ('111', '001', '010', '010', '010'),
        '8': ('111', '101', '111', '101', '111'), '9': ('111', '101', '111', '001', '111')}


def texte_pixels(mb, txt, x0, y0, px, col, plan, sens_y=-1.0, ep=None):
    """brode txt en petits pavés. plan(u, v) -> (x, y, z) sur la surface ; px = taille d'un pixel.
    sens_y : sens des lignes du glyphe (-1 : vers le bas en y ; +1 sur un membre, où +y descend vers le coude)."""
    u = 0.0
    for ch in txt:
        g = _PIX.get(ch, _PIX[' '])
        for ly, row in enumerate(g):
            for lx, b in enumerate(row):
                if b == '1':
                    mb.box(plan(x0 + (u + lx) * px, y0 + sens_y * ly * px), (px * .95, px * .95, ep or px * .95), col)
        u += 4


def _patch_marl(mb, y, rx):
    """badge façon boussole sur la manche GAUCHE : écusson noir, boussole jaune et verte, « MARL ISLAND » brodé."""
    # sur le bras, +y descend vers le coude : le haut du badge est en y petit
    s_ = -1
    M = F.rot_z(-s_ * 90)
    mb.rbox((s_ * rx, y, 0), (.004, .07, .056), .004, '#16161c')                       # le fond noir
    mb.rbox((s_ * (rx + .0012), y - .031, 0), (.002, .005, .058), .002, '#e8e2c8')      # les deux boutons
    for sz in (-1, 1):
        mb.disc((s_ * (rx + .0024), y - .031, sz * .02), .0035, '#c9c6b0', 8, M=M)
    mb.disc((s_ * (rx + .0028), y - .006, 0), .019, '#2f8a4a', 14, M=M)                 # boussole : rond vert
    mb.disc((s_ * (rx + .0034), y - .006, 0), .013, '#f2c230', 12, M=M)                 # et jaune
    for k in range(4):                                                                   # rose des vents
        a = k * math.pi / 2
        mb.box((s_ * (rx + .0042), y - .006 + math.sin(a) * .008, math.cos(a) * .008), (.0012, .005, .005),
               '#16161c')
    mb.box((s_ * (rx + .0044), y - .006, 0), (.0012, .004, .004), '#2f8a4a')
    mb.rbox((s_ * (rx + .0026), y + .022, 0), (.002, .013, .052), .002, '#f2c230')      # bandeau du texte
    texte_pixels(mb, 'MARL', .0, y + .0165, .0011, '#16161c',
                 lambda u, v: (s_ * (rx + .0042), v, -.0215 + u), sens_y=1.0)
    texte_pixels(mb, 'ISLAND', .0, y + .0165, .0011, '#16161c',
                 lambda u, v: (s_ * (rx + .0042), v, -.0015 + u), sens_y=1.0)


def look(rng, **kw):
    L = dict(peau=rng.choice(PEAUX), haut=rng.choice(VETEMENTS), bas=rng.choice(BAS),
             cheveux=rng.choice(CHEVEUX), chaussures=rng.choice(CHAUSSURES), coiffure=rng.choice(COIFFURES),
             tenue=rng.choice(TENUES), acc=set(), large=1.0, manches=rng.choice(['longues', 'longues', 'courtes']),
             second=rng.choice(VETEMENTS), nez=rng.random() < .6, coupe='droit', pompes='basket')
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
NB_OS = VS.NB_OS   # V30 : 51 (V15 : 28 : pupilles, mains ; V30 : le visage articulé, voir visage.py)
OS_MAIN_PRISE = {True: 20, False: 21}       # droite, gauche
OS_MAIN_OUVERTE = {True: 22, False: 23}
# V28 : le tissu qui vit. 3 « os » de plus, chacun un pendule amorti accroché au torse : le bas des manteaux,
# robes et tabliers (pan), ce qui pend au cou (cordons de sweat, bout d'écharpe, pendentif, appareil photo),
# et le sac (sacoche, tote bag, sac à dos). Recette des jeux (veste d'Alan Wake : Verlet sur le bas de la veste,
# « jiggle bones » de CryEngine, ressorts amortis ζ ≈ 0.4-0.6) : on ne simule pas le tissu, on le fait suivre.
# Le bas (manteau, jupe) est coupé en deux pans, devant et derrière : chacun ne part que VERS L'EXTÉRIEUR (un
# tube fermé qui pivote d'un bloc rentrerait dans le corps), poussé par la jambe de son côté.
OS_PAN, OS_PAN_AR, OS_PEND, OS_SAC = 24, 25, 26, 27
MOB_CLES = ('pan_av', 'pan_ar', 'pend', 'sac')
_PIV = {}       # pivots (dans les coordonnees de la tete deja mise a l'echelle)


# V15 : yeux façon animé moderne. Femmes : grands yeux, iris haut, cils épais avec l'« aile » au coin extérieur.
# Hommes : yeux plus étroits, regard plus dur, trait de cils fin. (centre de l'iris toujours en y = .018 : pivots)
OEIL = {'F': dict(blanc=(.05, .034, .02), cy=.021, iris=(.024, .029), reflet=.0068, cil=.0058, aile=True, bord=.0445),
        'M': dict(blanc=(.046, .027, .02), cy=.02, iris=(.0205, .023), reflet=.0052, cil=.0040, aile=False, bord=.0395)}
PAUP_PIVOT = (.02, .232)          # axe (y, z) autour duquel pivotent les paupières
PAUP_MAX = 104.0                  # degrés pour fermer complètement


def _paupiere(mb, s, O, P, F_):
    """une paupière = un morceau de coque autour de l'oeil, ouverte (rangée en haut, sous la peau) ; elle pivote
    autour de l'axe de l'oeil pour cligner : plus de « paupière gonflée » au-dessus de l'oeil."""
    bx, by, bz = O['blanc']
    cx, cy, cz = s * .085, PAUP_PIVOT[0], PAUP_PIVOT[1]
    ax, ay, az = bx + .004, by + .006, .0265
    phe = math.asin(min(.98, (O['bord'] - cy) / ay))                    # le bord coupe le haut de l'iris (animé)
    ph = np.linspace(phe, phe + math.radians(120), 9)
    t = np.linspace(-1, 1, 15)
    Tg, Pg = np.meshgrid(t, ph, indexing='ij')
    q = np.sqrt(np.maximum(0, 1 - Tg ** 2))
    Vg = np.stack([cx + ax * Tg, cy + ay * q * np.sin(Pg), cz + az * q * np.cos(Pg)], -1)
    Ng = np.stack([(Vg[..., 0] - cx) / ax ** 2, (Vg[..., 1] - cy) / ay ** 2, (Vg[..., 2] - cz) / az ** 2], -1)
    a, b, c, d = Vg[:-1, :-1], Vg[1:, :-1], Vg[1:, 1:], Vg[:-1, 1:]
    na, nb, nc, nd = Ng[:-1, :-1], Ng[1:, :-1], Ng[1:, 1:], Ng[:-1, 1:]
    mb.add(np.stack([a, b, c, a, c, d], 2).reshape(-1, 3), np.stack([na, nb, nc, na, nc, nd], 2).reshape(-1, 3),
           mix(P, dark(P, .85), .3))
    # le trait de cils, collé au bord (il pivote avec la paupière)
    tt = np.linspace(-.97, .97, 11)
    qq = np.sqrt(1 - tt ** 2)
    pts = [(cx + ax * 1.02 * u, cy + ay * 1.03 * w * math.sin(phe), cz + (az + .0015) * w * math.cos(phe)) for u, w in zip(tt, qq)]
    cil = '#16101a'
    import cheveux as CHV
    if s < 0:
        pts = pts[::-1]                                                    # du coin intérieur vers l'extérieur
    CHV.tube(mb, pts, O['cil'] * .55, O['cil'] * 1.25, cil, cil, .55, cotes=6, cen=np.array([cx, cy, cz]),
             R=np.array([ax, ay, az]))                                     # trait lisse, épais au coin extérieur
    pts = pts[::-1] if s < 0 else pts
    phc = phe + .5                                                         # le pli de la paupière (double paupière)
    pli = [(cx + ax * .9 * u, cy + (ay + .0008) * w * math.sin(phc), cz + (az + .0008) * w * math.cos(phc))
           for u, w in zip(tt[2:-1] * .92, qq[2:-1])]
    CHV.tube(mb, pli if s > 0 else pli[::-1], .0011, .0016 if F_ else .0011, dark(P, .72), dark(P, .78), .5,
             cotes=4, cen=np.array([cx, cy, cz]), R=np.array([ax, ay, az]))
    if O['aile']:                                                          # l'aile au coin extérieur (cils)
        o = pts[-1] if s > 0 else pts[0]
        mb.capsule(o, (o[0] + s * .016, o[1] + .009, o[2] - .006), O['cil'] * .9, cil, seg=5, rings=2)
        mb.capsule(o, (o[0] + s * .012, o[1] + .002, o[2] - .004), O['cil'] * .7, cil, seg=5, rings=2)


def visage_parts(L, r=.27, hd=True):
    """V30 : les morceaux mobiles du visage (voir visage.py)."""
    return VS.parties(L, hd)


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


NB_EXPR = VS.NB_EXPR       # V30 : les unités d'action (FACS), voir visage.py


def expr_locales(E):
    return VS.expr_locales(E)


def mloc_neutre():
    return VS.neutre()


def _interp(y, xs, ys):
    return np.interp(y, xs, ys)


# remodelage du torse : le torse est dessine dans l'ancien gabarit (gros haricot), puis on le
# remodele en silhouette d'adulte : epaules carrees, taille marquee, bassin, torse moins epais.
_TY = ((-.3, -.16, 0.0, .38, .62), (-.27, -.14, 0.0, .46, .56))          # hauteur ancienne -> nouvelle
_TX = ((-.3, -.05, .08, .16, .3, .4, .5, .62), (.7, .7, .66, .64, .72, .78, .74, .62))   # largeur selon la hauteur
_TZ = .6


_ARR_N = 2.4          # V21 : arrondi du torse (section en super-ellipse) : 2 = ovale, plus grand = plus carré
_ARR_MIN = .34        # épaisseur gardée sur les côtés (proportion de l'avant)


_SIL = {   # V21 : silhouettes (largeur selon la hauteur, en plus de _TX) : épaules, taille, hanches
    'F': ((-.3, -.05, .08, .16, .3, .4, .5, .62), (1.07, 1.06, .95, .93, .96, .92, .9, .9)),
    'M': ((-.3, -.05, .08, .16, .3, .4, .5, .62), (1.0, 1.0, 1.0, 1.0, 1.0, 1.02, 1.04, 1.04)),
}


def _remodeler_torse(mb, lw=1.0, sexe='M'):
    """V21 : en plus du remodelage en silhouette d'adulte, le torse est ARRONDI : l'avant et le dos s'incurvent
    vers les côtés (section en super-ellipse) au lieu d'être plats comme une boîte. Tout ce qui est posé sur le torse
    (poches, cordons, boutons, bretelles, détails de près) suit la même courbe, donc reste collé."""
    yo, yn = np.array(_TY[0]), np.array(_TY[1])
    dy = np.gradient(yn) / np.gradient(yo)
    for v, n in zip(mb.V, mb.N):
        y = v[:, 1].copy()
        sil = _SIL.get(sexe, _SIL['M'])
        sx = _interp(y, _TX[0], _TX[1]) * _interp(y, sil[0], sil[1])
        sy = _interp(y, yo, dy)
        v[:, 0] *= sx
        v[:, 1] = _interp(y, yo, yn)
        v[:, 2] *= _TZ
        n[:, 0] /= sx
        n[:, 1] /= sy
        n[:, 2] /= _TZ
        n /= np.maximum(1e-6, np.linalg.norm(n, axis=1))[:, None]
        # arrondi : z multiplié par k(x) = mince sur les côtés, plein au milieu
        hx = .275 * lw * sx
        zone = np.clip((y + .2) / .06, 0, 1) * np.clip((.64 - y) / .06, 0, 1)        # seulement sur le torse
        r = np.clip(np.abs(v[:, 0]) / hx, 0, .985)
        f = (1 - r ** _ARR_N) ** (1 / _ARR_N)
        dfdr = -(r ** (_ARR_N - 1)) * (1 - r ** _ARR_N) ** (1 / _ARR_N - 1)
        k = 1 - zone * (1 - (_ARR_MIN + (1 - _ARR_MIN) * f))
        kx = zone * (1 - _ARR_MIN) * dfdr * np.sign(v[:, 0]) / hx
        z = v[:, 2].copy()
        v[:, 2] = z * k
        nx = n[:, 0] - (z * kx / k) * n[:, 2]
        nz = n[:, 2] / k
        n[:, 0] = nx
        n[:, 2] = nz
        # épaules tombantes : le haut des côtés descend (avant : épaules carrées, en angle droit)
        yf = v[:, 1].copy()
        rr = np.clip(np.abs(v[:, 0]) / hx, 0, 1.2)
        s_ = np.clip((yf - _EP_Y0) / (_EP_Y1 - _EP_Y0), 0, 1)
        sm = s_ * s_ * (3 - 2 * s_)
        dsm = 6 * s_ * (1 - s_) / (_EP_Y1 - _EP_Y0) * ((yf > _EP_Y0) & (yf < _EP_Y1))
        g = _EP_DROP * rr ** 2 * sm
        gx = _EP_DROP * 2 * rr * np.sign(v[:, 0]) / hx * sm * (rr < 1.2)
        gy = _EP_DROP * rr ** 2 * dsm
        v[:, 1] = yf - g
        den = np.maximum(1 - gy, .2)
        n[:, 0] = n[:, 0] + gx / den * n[:, 1]
        n[:, 1] = n[:, 1] / den
        if sexe == 'F':                                    # un peu de poitrine (discrète, style animé)
            for s2 in (-1, 1):
                d2 = ((v[:, 0] - s2 * .075 * lw) / .07) ** 2 + ((v[:, 1] - .37) / .075) ** 2
                bump = .016 * np.exp(-d2) * (v[:, 2] > 0)
                bx = bump * (-2 * (v[:, 0] - s2 * .075 * lw) / .07 ** 2)
                by = bump * (-2 * (v[:, 1] - .37) / .075 ** 2)
                v[:, 2] += bump
                n[:, 0] -= bx * n[:, 2]
                n[:, 1] -= by * n[:, 2]
        # bas du bassin : il rentre doucement vers les cuisses (avant : une marche, comme un bloc posé sur les jambes)
        tb = np.clip((-.02 - yf) / .14, 0, 1)
        sb = 1 - .2 * tb * tb * (3 - 2 * tb)
        v[:, 0] *= sb
        n[:, 0] /= sb
        n /= np.maximum(1e-6, np.linalg.norm(n, axis=1))[:, None]
    return mb


_EP_Y0, _EP_Y1, _EP_DROP = .40, .58, .05     # V21 : épaules tombantes (de quelle hauteur à quelle hauteur, de combien)


def lisser_normales(mb, lw=1.0, w=.42):
    """V28 : « custom normals » façon cel-shading (on mélange les normales du torse avec celles d'un cylindre
    elliptique) : les coins des boîtes, poches et rabats prennent un ombrage rond et propre ; la silhouette ne
    change pas, le nombre de polygones non plus (zéro coût en jeu : c'est fait une fois, à la construction)."""
    A, B = .19 * lw, .12
    for n, v in zip(mb.N, mb.V):
        g = np.stack([v[:, 0] / A ** 2, np.zeros(len(v)), v[:, 2] / B ** 2], 1)
        g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6)
        k = w * (1 - np.abs(n[:, 1])) * (np.abs(v[:, 1] - .2) < .45)
        g[:, 1] = n[:, 1]
        n[:] = n * (1 - k[:, None]) + g * k[:, None]
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
    return mb


def mob_vide():
    return {k: MB() for k in MOB_CLES}


def torse_mesh(L, mob=None):
    """mob (V28) : dict {'pan', 'pend', 'sac'} de MB où l'on range les morceaux qui se balancent (ils suivent leur
    propre os). Sans mob, tout reste collé au torse (calculs de surface, anciens appels)."""
    import details
    loc = mob_vide() if mob is not None else None
    mb = _torse_brut(L, loc)
    details.banane_base(L, mb)               # V14 : sac banane, posé sur le torse avant le remodelage
    lw, sx = L.get('large', 1.0), L.get('sexe', 'M')
    _remodeler_torse(mb, lw, sx)
    lisser_normales(mb, lw)
    if loc is not None:
        for k in MOB_CLES:
            if loc[k].V:
                _remodeler_torse(loc[k], lw, sx)
                lisser_normales(loc[k], lw)
                mob[k].merge(loc[k])
    P = L['peau']
    # cou + creux de la nuque, posés après le remodelage (dimensions réelles)
    mb.cyl((0, .47, -.005), .052, .14, P, seg=12, r2=.047)
    mb.ell((0, .5, -.035), (.055, .03, .04), dark(P, .9), seg=8, rings=4)
    return mb


def sac_mobile(L):
    """V28 : le sac qui se balance (un seul : sacoche, sinon tote bag, sinon sac à dos)."""
    a = L['acc']
    if 'sac' in a and 'sac_dos' not in a:
        return 'sac'
    if 'tote' in a:
        return 'tote'
    if 'sac_dos' in a:
        return 'sac_dos'
    return None


def haut_couvre_ceinture(t):
    """le haut descend par-dessus la ceinture (sweat, pull, t-shirt...) : on ne la voit pas."""
    return t not in ('robe', 'robe_soiree', 'manteau', 'uniforme', 'tablier')


def _jupe(mb, y0, y1, hx0, hx1, hz0, hz1, col, n_exp=3.0, seg=28, rings=7, doublure=None, ourlet=True):
    """V28 : un pan de tissu en tube (bas de manteau, jupe, robe) : section en super-ellipse qui s'évase vers le bas,
    doublure sombre à l'intérieur (on la voit quand ça se soulève) et ourlet."""
    ys = np.linspace(y0, y1, rings)
    e = ((ys - y0) / (y1 - y0)) ** 1.35
    hx = hx0 + (hx1 - hx0) * e
    hz = hz0 + (hz1 - hz0) * e
    a = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    ca, sa = np.cos(a), np.sin(a)
    cx = np.sign(ca) * np.abs(ca) ** (2 / n_exp)
    cz = np.sign(sa) * np.abs(sa) ** (2 / n_exp)

    def tube(hx, hz, ys, c, dedans=False):
        V = np.stack([hx[:, None] * cx[None, :], np.repeat(ys[:, None], seg, 1), hz[:, None] * cz[None, :]], 2)
        dz = np.gradient(V, axis=0)
        da = np.roll(V, -1, axis=1) - np.roll(V, 1, axis=1)
        N = np.cross(da, dz)
        rad = V.copy()
        rad[:, :, 1] = 0
        sgn = np.sign(np.sum(N * rad, axis=2, keepdims=True))
        N = N * np.where(sgn == 0, 1, sgn) * (-1 if dedans else 1)
        n = len(ys)
        i0 = np.arange(n - 1)[:, None]
        k0 = np.arange(seg)[None, :]
        k1 = (k0 + 1) % seg
        idx = [(i0, k0), (i0 + 1, k0), (i0 + 1, k1), (i0, k0), (i0 + 1, k1), (i0, k1)]
        mb.add(np.stack([V[ii, kk] for ii, kk in idx], 2).reshape(-1, 3),
               np.stack([N[ii, kk] for ii, kk in idx], 2).reshape(-1, 3), c)
    tube(hx, hz, ys, col)
    tube(hx - .012, hz - .012, ys, doublure or dark(col, .45), dedans=True)
    if ourlet:                                       # l'ourlet : un petit bourrelet tout autour du bas
        yb = np.array([y1 + .028, y1 + .004, y1 - .006])
        tube(np.array([hx[-1] + .004, hx[-1] + .009, hx[-1] + .002]),
             np.array([hz[-1] + .004, hz[-1] + .009, hz[-1] + .002]), yb, dark(col, .82))
    return mb


def _couper_pans(src, av, ar, avant_seul=False):
    """range chaque triangle du bas dans le pan de devant (z >= 0) ou de derrière, selon son centre."""
    for v, n, c in zip(src.V, src.N, src.C):
        T = v.reshape(-1, 3, 3)
        dev = T[:, :, 2].mean(1) >= -1e-6
        if avant_seul:
            dev[:] = True
        for m_, sel in ((av, dev), (ar, ~dev)):
            if sel.any():
                idx = np.repeat(sel, 3)
                m_.V.append(v[idx])
                m_.N.append(n[idx])
                m_.C.append(c[idx])


def _trou(mb, c, rx, ry, n, col, M=None):
    """un trou dans le tissu : le noir de la doublure, un bord effiloché plus clair, quelques fils qui pendent.
    n = normale de la surface (le trou est posé à plat dessus)."""
    nx, _, nz = n
    cote = abs(nx) > .5                                  # sur le flanc (normale en x) ou devant / derrière (en z)

    def surf(u, v, sortie):                              # u : horizontal le long de la surface, v : vertical
        if cote:
            return (c[0] + nx * sortie, c[1] + v, c[2] + u)
        return (c[0] + u, c[1] + v, c[2] + nz * sortie)
    mb.ell(surf(0, 0, .001), (.004, ry, rx) if cote else (rx, ry, .004), '#120c08', seg=10, rings=4, M=M)
    bord = mix(col, '#c8b48a', .35)
    for k in range(7):                                   # le bord effiloché
        a = k * 2 * math.pi / 7
        mb.ell(surf(math.cos(a) * rx * 1.05, math.sin(a) * ry * 1.05, .002), (.008, .006, .008), bord,
               seg=5, rings=3, M=M)
    for k in range(2):                                   # deux fils qui pendent du bas du trou
        u = (-.3 + .6 * k) * rx
        mb.capsule(surf(u, -ry, .003), surf(u + .004, -ry - .035, .004), .0022, bord, seg=4, rings=2)


def _trous_manteau(mb, pan, H):
    """V31 : des trous partout sur le manteau, et deux pièces rapiécées d'une autre couleur."""
    for (x, y, z) in ((.13, .27, .226), (-.16, .48, .222), (.04, .56, .22), (-.06, .2, .227)):
        _trou(mb, (x, y, z), .03, .026, (0, 0, 1), H)
    for (x, y, z) in ((.1, .42, -.224), (-.14, .24, -.226), (.02, .58, -.22)):
        _trou(mb, (x, y, z), .034, .028, (0, 0, -1), H)
    for s_ in (-1, 1):
        _trou(mb, (s_ * .286, .34, .02), .028, .03, (s_, 0, 0), H)
    for (x, y, z) in ((.15, -.08, .262), (-.1, -.22, .27), (-.17, .06, .252)):
        _trou(pan, (x, y, z), .032, .03, (0, 0, 1), H)
    for (x, y, z) in ((.08, -.15, -.266), (-.13, .02, -.255)):
        _trou(pan, (x, y, z), .03, .028, (0, 0, -1), H)
    mb.rbox((-.12, .35, .229), (.08, .07, .006), .01, mix(H, '#6a6a5a', .6))        # pièces rapiécées
    pan.rbox((.06, -.25, -.27), (.09, .08, .006), .01, mix(H, '#3a4a6a', .55))
    for k in range(4):
        mb.box((-.155 + k * .023, .35, .233), (.003, .075, .003), '#d8c8a0')          # les gros points de couture


def _torse_brut(L, mob=None):
    """origine = point 'bassin', haut = +y, avant = +z. mob (V28) : où ranger les morceaux qui se balancent."""
    mb = MB()
    pan_tmp = MB()

    def _m(k):
        if k == 'pan':
            return pan_tmp
        return mob[k] if mob is not None else mb
    lw = L['large']
    H, B, S = L['haut'], L['bas'], L['second']
    t = L['tenue']
    couvre = haut_couvre_ceinture(t)
    if t in ('robe', 'robe_soiree'):              # V28 : la jupe se balance (deux pans). Pas de jupon dessous :
        if t == 'robe':                           # ce qui est caché finit toujours par traverser (et coûte).
            _jupe(_m('pan'), .17, -.27, .25 * lw, .35 * lw, .19, .3, H, n_exp=2.4)
        else:                                     # la jupe part sous la ceinture : la ceinture cache la jointure
            _jupe(_m('pan'), .1, -.36, .246 * lw, .39 * lw, .19, .33, H, n_exp=2.3, rings=8)
    else:
        mb.rbox((0, 0.0, 0), (.5 * lw, .32, .38), .13, B, m=2)
        if not couvre:                                       # la ceinture ne se voit que si le haut est rentré / court
            mb.rbox((0, .1, 0), (.52 * lw, .05, .39), .02, dark(B, .7))
            mb.rbox((0, .1, .196), (.065, .042, .012), .008, '#c9c6dc')
            mb.rbox((0, .1, .2), (.035, .018, .01), .004, dark(B, .55))
        for s_ in (-1, 1):                                   # coutures des poches
            mb.capsule((s_ * .13, .065, .19), (s_ * .19, -.02, .175), .008, dark(B, .78), seg=4, rings=2)
    if t == 'manteau':                               # V28 : le haut tient au torse, le bas (pan) se balance
        mb.rbox((0, .345, 0), (.57 * lw, .5, .44), .2, H, m=2)
        pan = _m('pan')
        _jupe(pan, .2, -.31, .283 * lw, .305 * lw, .218, .242, H, n_exp=3.4)
        for k in range(3):
            mb.ell((0, .42 - k * .14, .222), .022, S, seg=6, rings=4)
        for s in (-1, 1):
            mb.rbox((s * .09, .45, .2), (.12, .2, .04), .02, dark(H, .85), F.rot_z(-s * 18))
            pan.rbox((s * .17, .12, .238), (.13, .016, .01), .005, dark(H, .7))        # rabats de poches
        mb.rbox((0, .37, .218), (.012, .38, .01), .004, dark(H, .7))
        pan.rbox((0, -.05, .246), (.012, .5, .01), .004, dark(H, .7))                  # la fente du devant
        pan.rbox((0, -.1, -.246), (.01, .4, .008), .003, dark(H, .75))                 # la fente du dos
        if L.get('trous'):                           # V31 : manteau tout troué (le SDF de la route)
            _trous_manteau(mb, pan, H)
    elif t == 'costume':
        mb.rbox((0, .3, 0), (.56 * lw, .54, .42), .18, H, m=2)
        mb.rbox((0, .42, .2), (.13, .24, .03), .02, '#f4f2f8')
        mb.rbox((0, .39, .216), (.05, .22, .01), .01, L.get('cravate', '#8e2f4d'))
        for s in (-1, 1):
            mb.rbox((s * .1, .43, .205), (.08, .22, .02), .01, dark(H, .7), F.rot_z(-s * 15))
    else:
        mb.rbox((0, .3, 0), (.54 * lw, .52, .41), .18, H if t != 'gilet' else S, m=2)
    if couvre and t not in ('costume',):
        # V15 : le bas du haut tombe droit sur le pantalon (avant, ses coins arrondis laissaient voir la ceinture)
        mb.rbox((0, .16, 0), (.536 * lw, .28, .406), .04, H if t != 'gilet' else S, m=2)
    elif t == 'costume':
        mb.rbox((0, .17, 0), (.556 * lw, .28, .416), .04, H, m=2)
    if t == 'tshirt':
        mb.torus((0, .54, .0), .12, .028, dark(H, .85), seg=14, sides=4)
        if L.get('logo', True):
            mb.disc((0, .34, .207), .07, S, 14, M=F.rot_x(90))
    elif t == 'rayures':
        for y in (.14, .26, .38, .5):
            mb.rbox((0, y, 0), (.552 * lw, .045, .422), .02, S)
    elif t == 'pull':                                    # V15 : pull col rond (sans capuche), bord-côte au col et en bas
        mb.torus((0, .535, .0), .118, .024, dark(H, .84), seg=16, sides=5)
        mb.rbox((0, .05, 0), (.552 * lw, .06, .422), .03, dark(H, .9))
    elif t == 'sweat':
        mb.ell((0, .5, -.17), (.24, .13, .13), dark(H, .9), seg=12, rings=6)
        mb.rbox((0, .14, .2), (.3, .13, .03), .03, dark(H, .88))
        for s in (-1, 1):                            # V28 : les cordons pendent et se balancent
            _m('pend').capsule((s * .05, .5, .2), (s * .056, .36, .216), .012, '#f4f2f8', seg=5, rings=3)
    elif t == 'doudoune':                            # V28 : doudoune matelassée : des boudins, col montant, zip
        for k in range(5):
            mb.rbox((0, .08 + k * .112, 0), (.6 * lw, .13, .47), .06, H, m=2)
        mb.cyl((0, .5, -.005), .148, .1, dark(H, .92), seg=16, r2=.134)
        mb.torus((0, .6, -.005), .136, .016, dark(H, .78), seg=16, sides=4)
        mb.rbox((0, .33, .238), (.014, .5, .012), .004, '#2a2a33')
        mb.rbox((0, .55, .245), (.022, .05, .016), .006, '#c9c6dc')
    elif t == 'bomber':                              # V28 : bomber : bord-côte en bas et au col, doublure orange
        mb.rbox((0, .31, 0), (.568 * lw, .5, .432), .19, H, m=2)
        mb.rbox((0, .075, 0), (.55 * lw, .075, .418), .03, dark(H, .62))
        mb.torus((0, .545, -.005), .128, .028, dark(H, .6), seg=16, sides=5)
        for s_ in (-1, 1):
            mb.rbox((s_ * .022, .49, .212), (.018, .07, .012), .005, '#ff8a2a', F.rot_z(s_ * 25))
            mb.rbox((s_ * .16, .21, .214), (.026, .12, .012), .006, dark(H, .7), F.rot_z(s_ * 22))
        mb.rbox((0, .31, .222), (.012, .42, .01), .004, '#b8b6c6')
        mb.rbox((0, .5, .228), (.018, .04, .012), .005, '#d0cee0')
    elif t == 'veste_jean':                          # V28 : veste en jean ouverte sur un t-shirt, surpiqûres cuivre
        cu = '#d9963f'
        mb.rbox((0, .3, .195), (.15, .5, .04), .03, S)
        mb.rbox((0, .1, 0), (.556 * lw, .07, .424), .025, dark(H, .88))
        for s_ in (-1, 1):
            mb.rbox((s_ * .1, .53, .14), (.13, .05, .13), .02, dark(H, .9), F.rot_z(-s_ * 22))     # le col
            mb.rbox((s_ * .14, .4, .214), (.11, .06, .014), .008, dark(H, .85))                    # rabats
            mb.ell((s_ * .14, .384, .224), .008, cu, seg=5, rings=3)
            mb.rbox((s_ * .15, .452, .212), (.17, .007, .006), .002, cu)                           # empiècement
            mb.rbox((s_ * .079, .3, .214), (.006, .44, .006), .002, cu)                            # bord
            for k in range(3):
                mb.ell((s_ * .088, .31 - k * .1, .222), .008, cu, seg=5, rings=3)
            mb.ell((s_ * .2, .1, .216), .008, cu, seg=5, rings=3)
    elif t == 'maillot':                             # V28 : maillot de foot : col en V, bandes, sponsor, numéro
        for s_ in (-1, 1):
            mb.capsule((s_ * .08, .545, .09), (0, .44, .208), .014, S, seg=5, rings=3)
            mb.rbox((s_ * .263 * lw, .3, 0), (.016, .44, .16), .006, S)
        mb.rbox((0, .33, .207), (.24, .056, .01), .01, '#f4f2f8')
        mb.rbox((0, .33, .213), (.17, .018, .004), .002, dark(H, .7))
        num = str(L.get('numero', 10))                # le numéro, en grand dans le dos (et petit sur le cœur)
        px = .034
        w = (len(num) * 4 - 1) * px
        texte_pixels(mb, num, -w / 2 + px / 2, .41, px, S, lambda u, v: (u, v, -.207), ep=.012)
        px = .011                                  # (x local = côté gauche du perso : vu de face, on retourne)
        texte_pixels(mb, num, -.07 - (len(num) * 4 - 1) * px, .47, px, S, lambda u, v: (-u, v, .208), ep=.006)
    elif t == 'gilet':
        mb.rbox((0, .31, 0), (.556 * lw, .5, .422), .18, H, m=2)
        mb.rbox((0, .33, .205), (.11, .46, .03), .02, S)
        for k in range(3):
            mb.ell((.07, .42 - k * .1, .216), .015, dark(H, .6), seg=5, rings=3)
    elif t == 'tablier':                             # V28 : le bas du tablier se balance
        mb.rbox((0, .345, .2), (.4, .34, .03), .03, S)
        _m('pan').rbox((0, .03, .2), (.4, .33, .03), .03, S)
        _m('pan').rbox((0, .08, .218), (.2, .1, .01), .01, dark(S, .8))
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
        rr = _r.Random(sum(ord(c) * (i + 1) for i, c in enumerate(str(H))) % 1000)   # V18 : même motif à chaque lancement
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
        mb.rbox((0, .115, 0), (.53 * lw, .07, .415), .025, S)
        mb.torus((0, .5, 0), .14, .02, S, seg=14, sides=4)
    if L.get('ventre'):
        mb.ell((0, .15, .1), (.27 * lw, .25, .24), H, seg=14, rings=8)
    if 'chaine' in L['acc']:
        mb.torus((0, .5, .05), .15, .015, '#f2c94c', M=F.rot_x(20), seg=16, sides=4)
        _m('pend').ell((0, .36, .215), .03, '#f2c94c', seg=6, rings=4)
    sac_m = sac_mobile(L)
    if 'tote' in L['acc']:
        c = L.get('tote_col', '#efe3c8')
        m_ = _m('sac') if sac_m == 'tote' else mb
        m_.capsule((.2, .55, .06), (.24, .1, .12), .015, dark(c, .85), seg=5, rings=3)
        m_.rbox((.28, -.02, .08), (.06, .3, .26), .03, c)
    if 'sac_dos' in L['acc']:
        import details as _DT
        c = L.get('sac_col', '#3f6fae')
        Sf = _DT.Surface(mb)                       # V21 : les bretelles suivent la vraie surface du haut (avant :
        for s_ in (-1, 1):                         # enfoncées dedans, on n'en voyait que des bouts verts)
            pts = [(s_ * (.12 + .03 * k / 4), .55 - .11 * k, 0.0) for k in range(5)]
            pts = [(x, y, Sf.avant(x, y) + .012) for x, y, _ in pts]
            pts.insert(0, (s_ * .11, .6, Sf.avant(s_ * .11, .55) - .03))
            pts.append((s_ * .16, .06, Sf.avant(s_ * .16, .1) - .04))
            _DT.tube(mb, pts, [.016] * len(pts), dark(c, .75), seg=6, sub=2)
        m_ = _m('sac') if sac_m == 'sac_dos' else mb
        m_.rbox((0, .28, -.27), (.36, .42, .16), .07, c, m=2)
        m_.rbox((0, .2, -.35), (.24, .16, .04), .03, dark(c, .8))
    if 'appareil' in L['acc']:
        _m('pend').rbox((0, .25, .25), (.16, .1, .07), .02, '#22222c')
        _m('pend').cyl((0, .25, .28), .035, .05, '#4a4a5a', M=F.rot_x(90), seg=10)
        mb.capsule((-.12, .5, .15), (.12, .5, .15), .01, '#22222c', seg=4, rings=2)
    if 'noeud' in L['acc']:
        for s in (-1, 1):
            mb.ell((s * .05, .5, .21), (.05, .03, .02), '#1a1a22', seg=8, rings=4)
        mb.ell((0, .5, .215), .02, '#1a1a22', seg=6, rings=3)
    if 'echarpe' in L['acc']:                      # V28 : les deux bouts pendent (et se balancent), avec franges
        c = L.get('echarpe_col', S)
        mb.torus((0, .55, .0), .16, .065, c, seg=16, sides=6)
        p_ = _m('pend')
        p_.rbox((.09, .4, .21), (.1, .26, .04), .03, c, F.rot_z(8))
        p_.rbox((-.045, .435, .228), (.09, .2, .035), .028, dark(c, .9), F.rot_z(-5))
        for k in range(4):
            p_.box((.085 + k * .022, .262, .212), (.007, .03, .007), dark(c, .8))
    if 'sac' in L['acc'] and 'sac_dos' not in L['acc']:      # V21 : pas de sacoche ET de sac à dos (ça se croisait)
        import details as _DT
        c = L.get('sac_col', '#8a5a3a')
        Sf = _DT.Surface(mb)                       # V21 : la bandoulière suit la surface (devant et dans le dos)
        av = [(-.2 + .44 * k / 5, .54 - .5 * k / 5) for k in range(6)]
        _DT.tube(mb, [(x, y, Sf.avant(x, y) + .011) for x, y in av], [.017] * 6, dark(c, .8), seg=6, sub=2)
        _DT.tube(mb, [(x, y, Sf.arriere(x, y) - .011) for x, y in av], [.017] * 6, dark(c, .8), seg=6, sub=2)
        m_ = _m('sac') if sac_m == 'sac' else mb
        m_.rbox((.3, .0, 0), (.08, .17, .21), .04, c)
        m_.rbox((.343, .03, 0), (.012, .06, .14), .01, dark(c, .78))                  # V28 : rabat
    if 'badge' in L['acc']:
        mb.rbox((-.13, .42, .212), (.1, .05, .01), .01, '#f4f2f8')
    if pan_tmp.V:                                    # V28 : le bas se range en deux pans (devant / derrière)
        if mob is None:
            mb.merge(pan_tmp)
        else:
            _couper_pans(pan_tmp, mob['pan_av'], mob['pan_ar'], avant_seul=(t == 'tablier'))
    return mb


IRIS = ['#5a3a22', '#6b4a2a', '#3d2a1a', '#4f7a9a', '#5f8a5a', '#7a6a3a', '#3a5a7a']


def _graine(L):
    # V18 : graine stable (hash() de Python change à chaque lancement : les visages changeaient d'une partie à l'autre)
    return L.get('graine_visage', (sum(ord(c) * (i + 1) for i, c in enumerate(str(L.get('haut', '')))) % 97) / 97.0)


def _sortie(D, c, R):
    """distance (depuis l'origine, le long de D) où le rayon SORT de l'ellipsoïde (c, R) ; 0 s'il ne le touche pas."""
    c = np.asarray(c, float)
    R = np.asarray(R, float)
    a = np.sum((D / R) ** 2, -1)
    b = -2 * np.sum(D * c / R ** 2, -1)
    cc = np.sum((c / R) ** 2) - 1
    disc = b * b - 4 * a * cc
    t = (-b + np.sqrt(np.maximum(disc, 0))) / (2 * a)
    return np.where(disc > 0, np.maximum(t, 0), 0.0)


def _smax(a, b, k):
    return (a + b + np.sqrt((a - b) ** 2 + k * k)) * .5


_CRANE = {}


def crane_lisse(r=.27, seg=36, rings=26, sexe='M'):
    """V15 : le crâne, la mâchoire et le menton en UNE seule surface lisse (union douce des trois ellipsoïdes) :
    plus de « couture » ni de plaques plus claires sur le bas du visage."""
    cle = (r, seg, rings, sexe)
    if cle not in _CRANE:
        th = np.linspace(0, math.pi, rings + 1)
        ph = np.linspace(0, 2 * math.pi, seg + 1)
        T, Pp = np.meshgrid(th, ph, indexing='ij')
        D = np.stack([np.sin(T) * np.cos(Pp), np.cos(T), np.sin(T) * np.sin(Pp)], -1)
        t = VS._t_crane(D, sexe, r)          # crâne, mâchoire, menton, pommettes (V30b : visage.py)
        V = D * t[..., None]
        V[..., 0] *= VS._s_f(V[..., 1], sexe)          # le bas du visage s'affine (V30b : hommes aussi)
        dT = np.gradient(V, axis=0)
        dP = np.gradient(V, axis=1)
        dP[:, 0] = dP[:, -1] = (V[:, 1] - V[:, -2]) * .5           # la couture du méridien
        N = np.cross(dP, dT)
        ln = np.linalg.norm(N, axis=-1, keepdims=True)
        N = np.where(ln > 1e-9, N / np.maximum(ln, 1e-12), D)
        N = np.where(np.sum(N * D, -1, keepdims=True) < 0, -N, N)
        N[0], N[-1] = D[0], D[-1]                                   # les pôles
        def tri(A):
            a, b, c, d = A[:-1, :-1], A[1:, :-1], A[1:, 1:], A[:-1, 1:]
            return np.stack([a, b, c, a, c, d], 2).reshape(-1, 3)
        _CRANE[cle] = (tri(V), tri(N))
    return _CRANE[cle]


def tete_mesh(L, r=.27, hd=False):
    """tete : crane un peu ovale, machoire, oreilles, yeux (blanc, iris, pupille, reflet), nez fin, joues.
    Les parties qui BOUGENT (sourcils, paupieres, bouche) sont a part : visage_parts()."""
    mb = MB()
    P, Hc = L['peau'], L['cheveux']
    g = _graine(L)
    sx = L.get('sexe', 'M')
    F_ = sx == 'F'
    if hd:                      # V30 : le crâne détaillé (bouche ouverte dans la peau) et ses poids (peau qui suit)
        V, N, W_crane = VS.crane_hd(sx, r, VS.variante_nez(L))     # V30b : le nez et les pommettes dans la peau
    else:
        V, N = crane_lisse(r, 26, 18, sx)                                             # crâne + mâchoire + menton
        cle_w = ('bas', r, sx)
        if cle_w not in _CRANE:
            _CRANE[cle_w] = VS.poids_peau(V, sx)
        W_crane = _CRANE[cle_w]
    if L['coiffure'] == 'crete':                    # côtés rasés : la repousse assombrit le cuir chevelu, en douceur
        z = V[:, 2]
        lisiere = -.15 + .17 * np.clip((z + .2) / .15, 0, 1) + .14 * np.clip((z - .05) / .12, 0, 1)
        m = np.clip((V[:, 1] - lisiere) / .04, 0, 1)
        cp = np.array(F.rgb(P))
        cs = np.array(F.rgb(mix(dark(P, .7), L['cheveux'], .15)))
        col = cp[None, :] + (cs - cp)[None, :] * (.55 * m)[:, None]
    else:
        col = np.tile(np.array(F.rgb(P)), (len(V), 1))
    # V30b : les joues roses PEINTES sur la peau (dégradé doux, comme les couleurs de sommets des jeux en cel
    # shading) au lieu de deux pastilles collées ; la pointe du nez un peu plus rouge, l'ombre sous le nez
    x_, y_, z_ = V[:, 0], V[:, 1], V[:, 2]
    devant = np.clip((z_ - .1) / .08, 0, 1)
    rose = np.array(F.rgb('#ff6f86'))
    k_j = (.34 if F_ else .15) * np.exp(-((np.abs(x_) - .118) / .043) ** 2 - ((y_ + .057) / .026) ** 2) * devant
    col = col + (rose[None, :] - col) * k_j[:, None]
    if hd:
        nz = np.array(F.rgb('#e07a6a'))
        k_n = (.14 + .1 * g) * np.exp(-(x_ / .016) ** 2 - ((y_ + .03) / .014) ** 2) * (z_ > .25)
        col = col + (nz[None, :] - col) * k_n[:, None]
        k_o = .16 * np.exp(-(x_ / .028) ** 2 - ((y_ + .047) / .007) ** 2) * devant         # l'ombre sous le nez
        col = col * (1 - k_o[:, None])
    mb.add(V.copy(), N.copy(), col)
    mb.Wc = [W_crane]
    if hd:
        mb.orient_grille = [(0, len(V))]
    for s in (-1, 1):
        mb.ell((s * r * .91, -.005, -.01), (.032, .062, .045), P, seg=10, rings=6)  # oreilles
        mb.ell((s * r * .935, -.005, .0), (.012, .036, .026), dark(P, .82), seg=6, rings=4)
    F_ = L.get('sexe', 'M') == 'F'
    O = OEIL['F' if F_ else 'M']
    if 'lunettes_soleil' not in L['acc']:
        bx, by, bz = O['blanc']
        cy = O['cy']
        for s in (-1, 1):
            ex = s * .085
            mb.ell((ex, cy, .232), (bx, by, bz), '#f6f3ec', seg=16, rings=9)               # blanc de l'oeil
            mb.ell((s * (.085 - bx * .9), cy - .004, .241), (.007, .008, .006), '#e8a0a0', seg=6, rings=4)  # caroncule
            yb = cy - by + .002                                                              # paupière du bas
            if not hd:                       # V30 : de près, la vraie paupière du bas (visage.py) la remplace
                mb.capsule((s * (.085 - bx * .85), yb + .006, .246), (ex, yb, .251), .0028, dark(P, .8), seg=5, rings=2)
                mb.capsule((ex, yb, .251), (s * (.085 + bx * .9), yb + .008, .242), .0028, dark(P, .8), seg=5, rings=2)
            if F_ and not hd:                                                                           # cils du bas (coin ext.)
                mb.capsule((s * (.085 + bx * .35), yb - .001, .2515), (s * (.085 + bx * .92), yb + .007, .243), .0022,
                           '#2a1a24', seg=4, rings=2)
        # (iris, pupille et reflets : visage_parts(), ils bougent avec le regard)
    n_peau = len(mb.V)
    # (V30b : de près, le nez est sculpté dans la peau, et les narines sont dans visage.py ; de loin, le petit nez)
    tn = (.0105 + .003 * g) if F_ else (.0125 + .004 * g)
    cn = mix(P, '#e07a6a', .16 + .1 * g)
    if not hd:
        if not F_:
            mb.ell((0, -.006, .248), (.0095, .027, .014), P, seg=10, rings=7)                       # l'arête
        mb.ell((0, -.03, .262 + tn * .45), (tn, tn * .8, tn * .9), cn, seg=12, rings=8)          # la pointe
        for s in (-1, 1):
            mb.ell((s * .0105, -.04, .259 + tn * .3), (.0045, .0028, .003), dark(P, .5), seg=6, rings=3)   # narines
    # (V30 : les lèvres sont de vraies lèvres articulées, dans visage.py)
    VS.taguer(mb, n_peau, 'peau', sx)                               # le nez se plisse, les narines s'ouvrent
    c = L['coiffure']
    n_cheveux = len(mb.V)
    import cheveux as CHV
    if hd and c == 'afro':
        mb.ell(tuple(CHV.AFRO_C), tuple(CHV.AFRO_R - .006), dark(Hc, .9), seg=16, rings=10)
    elif hd and c == 'crete':                         # côtés rasés : la repousse est peinte sur le crâne (plus haut)
        pass
    elif hd and c in CHV.STYLES:                       # V15 : de près, les mèches (details) posées sur une calotte
        mb.ell(tuple(CHV.CASQUE_C), tuple(CHV.CASQUE_R - .007), dark(Hc, .78), seg=18, rings=12)
        if c in CHV.NUQUE_STYLES:
            mb.ell(tuple(CHV.NUQUE_C), tuple(CHV.NUQUE_R - .006), dark(Hc, .78), seg=14, rings=8)
        if c == 'longs':                             # l'épaisseur des longueurs, derrière les mèches
            mb.ell((0, -.13, -.175), (.21, .25, .085), dark(Hc, .7), seg=12, rings=8)
        elif c == 'queue':
            mb.ell(tuple(CHV.ATTACHE), .03, dark(Hc, .7), seg=8, rings=6)
        elif c == 'chignon':
            mb.ell(tuple(CHV.NOEUD), (.055, .045, .055), dark(Hc, .72), seg=10, rings=6)
        elif c == 'carre':
            mb.ell((0, -.04, -.08), (.255, .17, .22), dark(Hc, .7), seg=12, rings=8)
    elif c in ('longs', 'carre', 'boucles'):         # V15 : cheveux longs, carré, boucles (de loin : les volumes)
        mb.ell((0, .08, -.05), (r * 1.07, r * .88, r * 1.06), Hc, seg=16, rings=10)
        mb.ell((0, .19, .14), (.17, .07, .1), Hc, seg=10, rings=6)
        if c == 'longs':
            mb.ell((0, -.16, -.13), (.25, .3, .14), Hc, seg=12, rings=8)
            for s in (-1, 1):
                mb.ell((s * .2, -.12, .02), (.07, .24, .13), Hc, seg=10, rings=6)
        elif c == 'carre':
            mb.ell((0, -.05, -.06), (.29, .2, .27), Hc, seg=14, rings=8)
        else:
            mb.ell((0, .02, -.06), (.32, .26, .3), Hc, seg=14, rings=8)
    elif c in ('court', 'meches', 'chignon', 'queue'):
        mb.ell((0, .08, -.05), (r * 1.055, r * .86, r * 1.04), Hc, seg=16, rings=10)
        mb.ell((0, -.07, -.09), (.235, .15, .2), Hc, seg=12, rings=6)                 # la nuque
        mb.ell((0, .2, .14), (.17, .065, .095), Hc, seg=10, rings=6)
        if c == 'meches':
            for s in (-1, 1):
                mb.ell((s * .2, -.05, -.03), (.1, .2, .2), Hc, seg=10, rings=6)
        elif c == 'chignon':
            mb.ell((0, .33, -.13), (.085, .07, .085), Hc, seg=10, rings=6)
        elif c == 'queue':
            mb.ell((0, -.02, -.31), (.075, .17, .075), Hc, seg=8, rings=6)
            mb.torus((0, .12, -.285), .045, .015, L['second'], seg=8, sides=4, M=F.rot_x(70))
    elif c == 'raie_milieu':                    # V15 : raie au milieu, deux rideaux qui encadrent le front
        mb.ell((0, .08, -.05), (r * 1.06, r * .88, r * 1.05), Hc, seg=16, rings=10)
        for s in (-1, 1):
            mb.ell((s * .085, .17, .16), (.105, .085, .085), Hc, seg=10, rings=6, M=F.rot_z(s * 28))
            mb.ell((s * .2, .03, .1), (.06, .15, .1), Hc, seg=10, rings=6)
        mb.box((0, .258, .02), (.008, .004, .26), mix(P, Hc, .35))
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
        mb.ell((0, .05, -.07), (r * 1.0, r * .62, r * 1.0), dark(Hc, .9), seg=14, rings=8)   # cheveux sous le bonnet
        mb.ell((0, .19, -.02), (.29, .24, .29), bc, seg=16, rings=10)
        mb.torus((0, .17, -.015), .272, .05, dark(bc, .82), seg=18, sides=6)
        mb.ell((0, .45, -.04), .085, L.get('pompon', '#f4f2f8'), seg=10, rings=6)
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
        # V29 : de vraies lunettes de soleil (deux verres galbés, un pont, une monture, des branches jusqu'aux
        # oreilles) au lieu d'une barre noire qui flottait devant les yeux comme un bandeau de censure
        mon = '#1a1a22'
        for s_ in (-1, 1):
            mb.ell((s_ * .084, .02, .247), (.06, .041, .013), '#0e0e16', M=F.rot_y(s_ * 12), seg=16, rings=7)
            mb.ell((s_ * .1, .036, .258), (.016, .007, .003), '#5c5c80', M=F.rot_z(s_ * 25), seg=8, rings=3)   # reflet
            mb.capsule((s_ * .03, .058, .256), (s_ * .145, .05, .238), .0065, mon, seg=6, rings=2)          # monture
            # la branche longe la tempe (le crâne fait .19 de large à z .15, .24 à z .07) jusqu'au-dessus de l'oreille
            br = [np.array(q_) for q_ in ((s_ * .147, .045, .232), (s_ * .196, .04, .15), (s_ * .238, .034, .07),
                                           (s_ * .252, .028, -.01))]
            br = [q_ * (1 + float(VS.relief_en(q_, sx)) / float(np.linalg.norm(q_))) for q_ in br]   # V30b : tempes
            for qa, qb in zip(br[:-1], br[1:]):
                mb.capsule(tuple(qa), tuple(qb), .0055, mon, seg=6, rings=2)                     # branches
        mb.capsule((-.028, .034, .259), (.028, .034, .259), .006, mon, seg=6, rings=2)                    # pont
    if 'moustache' in a:
        # V29 : une moustache en deux moitiés qui retombent un peu sur les côtés (avant : une ellipse plate)
        # V30 : elle suit la lèvre du haut (elle remonte quand il sourit, avance quand il fait « ou »)
        n0 = len(mb.V)
        mc = L.get('moustache_col', Hc)
        for s_ in (-1, 1):
            mb.ell((s_ * .026, -.079, .256), (.03, .0105, .012), mc, M=F.rot_z(-s_ * 16), seg=10, rings=5)
        mb.ell((0, -.074, .259), (.012, .0085, .01), mc, seg=8, rings=4)
        VS.taguer(mb, n0, 'moustache', sx)
    if 'barbe' in a:
        n0 = len(mb.V)                                    # V30 : la barbe suit la mâchoire (peau)
        mb.ell((0, -.15, .1), (.19, .12, .16), Hc, seg=12, rings=6)
        mb.ell((0, -.084, .247), (.06, .016, .02), Hc, seg=10, rings=5)
        VS.taguer(mb, n0, 'peau', sx)
    if 'barbe_longue' in a:
        # V31 : la grande barbe de vieux sage (le SDF de la route) : elle part des joues et descend sur la poitrine
        n0 = len(mb.V)
        bc = L.get('barbe_col', Hc)
        mb.ell((0, -.14, .11), (.2, .14, .17), bc, seg=12, rings=6)
        for k, (y, z, rx, ry, rz) in enumerate(((-.27, .2, .17, .13, .11), (-.39, .25, .145, .12, .09),
                                                (-.5, .28, .115, .11, .075), (-.6, .29, .08, .09, .06),
                                                (-.68, .285, .045, .07, .045))):
            mb.ell((.012 * (k % 2), y, z), (rx, ry, rz), mix(bc, '#d8d4cc', .12 * (k % 2)), seg=10, rings=5)
        for s_ in (-1, 1):                                # les mèches qui pendent sur les côtés de la bouche
            mb.capsule((s_ * .04, -.08, .25), (s_ * .07, -.3, .25), .022, bc, seg=6, rings=3)
            mb.ell((s_ * .03, -.078, .258), (.04, .013, .014), bc, M=F.rot_z(-s_ * 20), seg=8, rings=4)
        VS.taguer(mb, n0, 'peau', sx)
    if 'barbe3' in a:
        # barbe de 4 jours : ombre bleutee sur le bas du visage
        n0 = len(mb.V)
        for k in range(14):
            ang = -1.1 + 2.2 * k / 13
            mb.ell((math.sin(ang) * r * .82, -.11 + abs(ang) * .03, math.cos(ang) * r * .82), (.035, .03, .012),
                   mix(L['peau'], '#3a3a48', .45), seg=5, rings=3)
        VS.taguer(mb, n0, 'peau', sx)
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
    # (V30 : le rouge à lèvres colore les vraies lèvres, visage.couleur_levres)
    if 'oreillette' in a:
        mb.ell((.27, .0, .0), .03, '#22222c', seg=6, rings=4)
        mb.capsule((.27, -.02, 0), (.2, -.3, -.05), .008, '#22222c', seg=4, rings=2)
    while len(mb.Wc) < len(mb.V):
        mb.Wc.append(None)
    if ECH_TETE != 1.0:
        for v in mb.V:
            v *= ECH_TETE
            v[:, 1] += .005
    mb.sexe_tete = sx                              # V30b : la forme de la tête (visage.gabarit) dépend du sexe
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


# ---------------------------------------------------------------------------------------- V21 : membres et chaussures
# Les membres suivent un profil (cuisse épaisse en haut, genou, mollet, cheville fine...) au lieu de cônes droits,
# avec des plis là où le tissu se tasse (coude, poignet, genou, bas du pantalon). Les détails de près (details.py)
# utilisent le même rayon (rayon_membre), donc les coutures restent collées.
_PROF = {
    'cuisse': [(0, .088), (.12, .087), (.35, .081), (.6, .073), (.82, .065), (.95, .062), (1, .061)],
    'tibia': [(0, .061), (.12, .063), (.3, .066), (.45, .063), (.7, .054), (.88, .05), (.95, .051), (1, .051)],
    'tibia_peau': [(0, .055), (.12, .058), (.3, .062), (.5, .055), (.75, .043), (.9, .036), (1, .037)],
    'cuisse_peau': [(0, .08), (.3, .077), (.6, .069), (.85, .061), (1, .058)],
    'bras': [(0, .053), (.25, .052), (.6, .048), (.85, .046), (1, .045)],
    'bras_court': [(0, .058), (1, .054)],
    'bras_peau': [(0, .046), (.3, .045), (.6, .043), (.85, .04), (1, .039)],
    'avb': [(0, .045), (.15, .046), (.5, .041), (.85, .036), (1, .035)],
    'avb_peau': [(0, .041), (.15, .042), (.5, .037), (.85, .031), (1, .03)],
}
_PLIS = {   # (de, à, amplitude, nombre de plis) en proportion de la longueur
    'cuisse': [(.78, .97, .0022, 3)], 'tibia': [(.8, 1.0, .0032, 4)],
    'bras': [(.74, .98, .0024, 3)], 'avb': [(.02, .16, .0018, 2), (.78, .92, .0026, 3)],
}


LONGUES_T = ('manteau', 'sweat', 'costume', 'pull', 'cuir', 'cardigan', 'jogging', 'carreaux',
             'doudoune', 'bomber', 'veste_jean')                 # V28 : + doudoune, bomber, veste en jean


def manches_longues(L):
    t = L['tenue']
    return (L['manches'] == 'longues' and t != 'maillot') or t in LONGUES_T


def _profil(L, kind):
    t = L['tenue']
    longues = manches_longues(L)
    if kind in ('bras', 'avb') and not longues:
        return kind + '_peau', False
    if kind == 'tibia' and (t in ('robe', 'robe_soiree') or L.get('coupe') == 'short'):
        return 'tibia_peau', False
    if kind == 'cuisse' and t in ('robe', 'robe_soiree'):
        return 'cuisse', False
    return kind, True


def rayon_membre(L, kind, y, cle=None):
    """rayon du membre à la hauteur y (repère du membre) : le même pour le modèle et pour les détails de près."""
    ln = {'bras': L_BRAS, 'avb': L_AVB, 'cuisse': L_CUISSE, 'tibia': L_TIBIA}[kind]
    k, tissu = (cle, True) if cle else _profil(L, kind)
    pr = _PROF[k]
    ep = L.get('membres', 1.0) if (tissu or k != 'tibia_peau') else 1.0
    t = np.clip(np.asarray(y, dtype=np.float64) / ln, 0, 1)
    r = np.interp(t, [p[0] for p in pr], [p[1] for p in pr]) * ep
    if tissu and k in _PLIS:
        for t0, t1, amp, nb in _PLIS[k]:
            u = np.clip((t - t0) / (t1 - t0), 0, 1)
            r = r + amp * np.abs(np.sin(u * math.pi * nb)) * np.sin(u * math.pi)
    if kind == 'cuisse' and L['tenue'] in ('robe', 'robe_soiree'):  # V28 : la cuisse rentre sous la jupe
        r = r * (.8 + .2 * np.clip(t / .7, 0, 1))
    if tissu and not k.endswith('_peau') and k != 'bras_court':     # V28 : coupes des manches et des pantalons
        tn = L['tenue']
        if kind in ('bras', 'avb'):
            if tn == 'doudoune':                                    # manches matelassées : des boudins
                r = r * 1.19 + .008 * np.abs(np.sin(t * math.pi * 3.0))
            elif tn == 'bomber':
                r = r * 1.09
        elif tn not in ('robe', 'robe_soiree'):
            cp = L.get('coupe', 'droit')
            if cp == 'slim':
                r = r * (.95 if kind == 'cuisse' else (1 - .15 * t))
            elif cp in ('large', 'cargo'):
                r = r * (1.06 if kind == 'cuisse' else 1.12 + .05 * t)
            elif cp == 'jogging' and kind == 'tibia':               # resserré sur la cheville (élastique)
                r = r * (1.07 - .2 * np.clip((t - .82) / .1, 0, 1))
    return r


def _lathe(mb, y0, y1, rf, col, seg=14, n=18, zoff=None):
    """membre lisse : anneaux autour de l'axe y, rayon rf(y) ; bouts en demi-sphère (pour les articulations)."""
    ys = np.linspace(y0, y1, n)
    rs = np.array([float(rf(y)) for y in ys])
    zo = np.zeros(n) if zoff is None else np.array([float(zoff(y)) for y in ys])
    dr = np.gradient(rs, ys)
    a = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    ca, sa = np.cos(a), np.sin(a)
    V = np.stack([rs[:, None] * ca[None, :], np.repeat(ys[:, None], seg, 1), rs[:, None] * sa[None, :] + zo[:, None]], 2)
    N = np.stack([ca[None, :].repeat(n, 0), -dr[:, None].repeat(seg, 1), sa[None, :].repeat(n, 0)], 2)
    i0 = np.arange(n - 1)[:, None]
    k0 = np.arange(seg)[None, :]
    k1 = (k0 + 1) % seg
    idx = [(i0, k0), (i0 + 1, k0), (i0 + 1, k1), (i0, k0), (i0 + 1, k1), (i0, k1)]
    vs = np.stack([V[ii, kk] for ii, kk in idx], 2).reshape(-1, 3)
    ns = np.stack([N[ii, kk] for ii, kk in idx], 2).reshape(-1, 3)
    mb.add(vs, ns, col)
    mb.ell((0, y0, zo[0]), rs[0], col, seg=seg, rings=6)
    mb.ell((0, y1, zo[-1]), rs[-1], col, seg=seg, rings=6)
    return mb


# la chaussure : sections (z, demi-largeur, haut) du talon au bout ; T = cheville, y vers le bas
_SH = [(.088, .03, -.026), (.072, .045, -.034), (.04, .051, -.036), (0.0, .052, -.029), (-.05, .054, -.013),
       (-.1, .054, -.001), (-.145, .051, .007), (-.178, .043, .015), (-.198, .03, .024), (-.206, .012, .033)]
_SH_BAS = .045            # dessus de la semelle (par rapport à T)
_SH_N = 2.6


def chaussure_haut(z, x=0.0):
    """hauteur (y, par rapport à la cheville) du dessus de la chaussure en (x, z) : pour poser lacets, œillets..."""
    zs = [p[0] for p in _SH][::-1]
    hw = float(np.interp(z, zs, [p[1] for p in _SH][::-1]))
    top = float(np.interp(z, zs, [p[2] for p in _SH][::-1]))
    hh = (_SH_BAS - top) / 2
    u = min(abs(x) / max(hw, 1e-6), .999)
    return _SH_BAS - hh - hh * (1 - u ** _SH_N) ** (1 / _SH_N)


def _loft_chaussure(mb, T, col, elarg=0.0, y_haut=None, y_bas=None, n_exp=_SH_N, seg=20, allonge=0.0, baisse=0.0,
                    pointe=0.0):
    zs = np.array([p[0] for p in _SH])
    zs = zs + np.sign(zs) * allonge
    hw = np.array([p[1] for p in _SH]) + elarg
    if pointe:                                   # V28 : bout pointu (chaussures de ville)
        hw = hw * (1 - pointe * np.clip((-zs - .1) / .12, 0, 1))
    tops = (np.array([p[2] for p in _SH]) + baisse) if y_haut is None else np.full(len(_SH), y_haut)
    bot = _SH_BAS if y_bas is None else y_bas
    a = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    ca, sa = np.cos(a), np.sin(a)
    cx = np.sign(ca) * np.abs(ca) ** (2 / n_exp)
    sy = np.sign(sa) * np.abs(sa) ** (2 / n_exp)
    V = np.zeros((len(zs), seg, 3))
    for i in range(len(zs)):
        hh = (bot - tops[i]) / 2
        cy = T + bot - hh
        V[i, :, 0] = hw[i] * cx
        V[i, :, 1] = cy - hh * sy
        V[i, :, 2] = zs[i]
    # normales : produit vectoriel des directions le long de l'anneau et le long du pied
    dz = np.gradient(V, axis=0)
    da = np.roll(V, -1, axis=1) - np.roll(V, 1, axis=1)
    N = np.cross(da, dz)
    cen = V.mean(axis=1, keepdims=True)
    sgn = np.sign(np.sum(N * (V - cen), axis=2, keepdims=True))
    N = N * np.where(sgn == 0, 1, sgn)
    n = len(zs)
    i0 = np.arange(n - 1)[:, None]
    k0 = np.arange(seg)[None, :]
    k1 = (k0 + 1) % seg
    idx = [(i0, k0), (i0 + 1, k0), (i0 + 1, k1), (i0, k0), (i0 + 1, k1), (i0, k1)]
    mb.add(np.stack([V[ii, kk] for ii, kk in idx], 2).reshape(-1, 3),
           np.stack([N[ii, kk] for ii, kk in idx], 2).reshape(-1, 3), col)
    for i, sens in ((0, 1.0), (n - 1, -1.0)):                       # talon et bout fermés
        c = V[i].mean(axis=0)
        c[2] += sens * .004
        for k in range(seg):
            k2 = (k + 1) % seg
            tri = (V[i, k], c, V[i, k2]) if sens > 0 else (V[i, k], V[i, k2], c)
            mb.add(np.array(tri), np.array([[0, 0, sens]] * 3), col)
    return mb


def _tige(mb, L, T, h, col, marge=.008, n=6):
    """V28 : la tige d'une chaussure montante (rangers, bottines) : un manchon autour du bas de la jambe."""
    _lathe(mb, T - h, T - .006, lambda y: float(rayon_membre(L, 'tibia', min(y, L_TIBIA))) + marge, col, seg=14, n=n)
    return float(rayon_membre(L, 'tibia', T - h)) + marge


def chaussure(mb, L, T):
    """V21 : basket modelée d'un seul tenant (avant : un empilement de boîtes).
    V28 : d'autres formes (L['pompes']) : claquettes-chaussettes, rangers, mocassins, chaussures de ville, bottines."""
    typ = L.get('pompes', 'basket')
    sh = L['chaussures']
    if typ == 'claquette':
        ch = L.get('chaussettes', '#efedf2')
        _loft_chaussure(mb, T, dark(sh, .8), elarg=.01, y_haut=_SH_BAS + .004, y_bas=.077, n_exp=4.0, allonge=.014)
        _loft_chaussure(mb, T, ch, elarg=-.004)
        _lathe(mb, T - .09, T - .01, lambda y: float(rayon_membre(L, 'tibia', y, 'tibia_peau')) + .005, ch, seg=12, n=4)
        mb.rbox((0, T + .016, -.075), (.124, .066, .088), .016, sh)                       # la bride
        for k in (-1, 1):
            mb.rbox((0, T - .014, -.075 + k * .022), (.07, .006, .012), .003, '#f4f2f8')   # bandes de la bride
        return mb
    if typ == 'rangers':
        _loft_chaussure(mb, T, '#17171c', elarg=.01, y_haut=_SH_BAS - .004, y_bas=.086, n_exp=4.0, allonge=.012)
        _loft_chaussure(mb, T, sh, elarg=.006, allonge=.004)
        rt = _tige(mb, L, T, .17, sh, .01)
        mb.torus((0, T - .17, 0), rt + .002, .008, dark(sh, .65), seg=14, sides=4)
        mb.ell((0, T + .016, -.168), (.05, .036, .05), dark(sh, .88), seg=10, rings=5)     # bout renforcé
        for k in range(6):                                                                 # laçage
            y = T - .155 + k * .026
            mb.rbox((0, y, -(float(rayon_membre(L, 'tibia', min(y, L_TIBIA))) + .011)), (.04, .006, .008), .002,
                    '#2a2a33')
        for k in range(7):                                                                 # crans de la semelle
            mb.box((0, T + .086, -.2 + k * .045), (.1, .006, .014), '#0d0d10')
        return mb
    if typ == 'mocassin':
        _loft_chaussure(mb, T, dark(sh, .5), elarg=.004, y_haut=_SH_BAS - .003, y_bas=.062, n_exp=4.0, allonge=.006)
        _loft_chaussure(mb, T, sh, baisse=.02, allonge=.004)
        mb.ell((0, T - .006, .03), (.036, .006, .05), dark(sh, .3), seg=12, rings=4)       # l'ouverture
        z = -.06
        mb.rbox((0, T + chaussure_haut(z) + .017, z), (.1, .008, .022), .003, dark(sh, .7))  # la barrette
        mb.torus((0, T + chaussure_haut(-.14) + .018, -.145), .03, .003, dark(sh, .62), seg=14, sides=3)
        return mb
    if typ == 'ville':
        _loft_chaussure(mb, T, '#17121a', elarg=.003, y_haut=_SH_BAS - .003, y_bas=.064, n_exp=5.0, allonge=.022,
                        pointe=.35)
        mb.rbox((0, T + .07, .075), (.07, .022, .05), .006, '#17121a')                      # talon
        _loft_chaussure(mb, T, sh, allonge=.018, n_exp=2.3, baisse=.004, pointe=.38)
        mb.ell((0, T - .03, .046), (.034, .005, .028), dark(sh, .35), seg=10, rings=4)
        for k in range(2):
            z = -.035 - k * .03
            mb.rbox((0, T + chaussure_haut(z) + .002, z), (.04, .004, .007), .002, dark(sh, .55))
        mb.ell((.012, T + chaussure_haut(-.15) + .003, -.155), (.012, .003, .022), F.mix(sh, '#ffffff', .4),
               seg=8, rings=3)                                                                # le reflet du cirage
        return mb
    if typ == 'bottine':
        _loft_chaussure(mb, T, '#2a2224', elarg=.006, y_haut=_SH_BAS - .004, y_bas=.074, n_exp=4.0, allonge=.006)
        _loft_chaussure(mb, T, sh)
        rt = _tige(mb, L, T, .1, sh, .007, n=5)
        for s_ in (-1, 1):
            mb.rbox((s_ * (rt + .001), T - .05, 0), (.006, .085, .036), .006, dark(sh, .45))  # l'élastique
        mb.rbox((0, T - .118, rt + .003), (.022, .036, .006), .004, dark(sh, .7))            # la tirette
        return mb
    clair = F.rgb(sh)[0] + F.rgb(sh)[1] + F.rgb(sh)[2] > 2.2
    semelle = '#c9c6dc' if clair else ('#efeef2' if L.get('baskets', True) else dark(sh, .5))
    _loft_chaussure(mb, T, semelle, elarg=.006, y_haut=_SH_BAS - .004, y_bas=.071, n_exp=4.0, allonge=.006)
    _loft_chaussure(mb, T, sh)
    mb.ell((0, T - .034, .046), (.036, .006, .03), dark(sh, .45), seg=12, rings=4)               # ouverture
    mb.ell((0, T + .006, .074), (.036, .03, .018), dark(sh, .86), seg=10, rings=5)               # contrefort
    lac = '#f4f2f8' if not clair else '#8a8798'
    for k in range(3):                                                                           # lacets
        z = -.035 - k * .038
        mb.rbox((0, T + chaussure_haut(z) - .002, z), (.054, .006, .009), .003, lac)
    return mb


def _galbe(mb, y0, y1, r0, r1, col, seg=12):
    """segment de membre galbe (tronc de cone + bouts arrondis)."""
    mb.cyl((0, y0, 0), r0, y1 - y0, col, seg=seg, top=False, bottom=False, r2=r1)
    mb.ell((0, y0, 0), r0, col, seg=seg, rings=6)
    mb.ell((0, y1, 0), r1, col, seg=seg, rings=6)


def membre_mesh(L, kind, main=None, avec_main=True):
    """main = 'g' / 'd' : avant-bras de la version de près, avec la vraie main détaillée (details.py).
    V15 : avec_main=False : l'avant-bras seul (les mains, ouverte et qui tient, sont sur leurs propres os)."""
    mb = MB()
    P = L['peau']
    manche = L['haut'] if L['tenue'] != 'gilet' else L['second']
    if L['tenue'] == 'costume' or L['tenue'] == 'manteau':
        manche = L['haut']
    longues = manches_longues(L)
    robe = L['tenue'] in ('robe', 'robe_soiree')
    jambe = L['bas'] if not robe else L.get('collant', P)
    ep = L.get('membres', 1.0)
    coupe = L.get('coupe', 'droit') if not robe else 'robe'
    if kind == 'bras':
        if longues:                                   # V21 : manches un peu moins gonflées (silhouette plus fine)
            _lathe(mb, 0, L_BRAS, lambda y: rayon_membre(L, 'bras', y), manche)
            mb.ell((0, .02, 0), (.053 * ep, .052, .053 * ep), manche, seg=10, rings=6)       # epaule (V21 : fondue)
            if L.get('patch') == 'marl_island':       # V15 : le badge boussole de Marl, manche gauche seulement
                _patch_marl(mb, L_BRAS * .3, (.052 - .008 * .3) * ep + .003)
            elif L.get('ecusson'):                     # écusson de manche : patch noir, badge rond orange et blanc
                y = L_BRAS * .3
                rx = (.052 - .008 * .3) * ep + .003
                for s_ in (-1, 1):
                    M = F.rot_z(-s_ * 90)
                    mb.rbox((s_ * rx, y, 0), (.004, .062, .05), .004, '#1b1b22')
                    mb.disc((s_ * (rx + .0025), y + .004, 0), .017, '#ff7a1a', 12, M=M)
                    mb.disc((s_ * (rx + .0032), y + .004, 0), .011, '#f4f2f8', 10, M=M)
                    mb.rbox((s_ * (rx + .0028), y - .022, 0), (.002, .006, .036), .001, '#ff7a1a')
            if L.get('trous'):                         # V31 : manches trouées (au coude et devant)
                for (y, sz) in ((L_BRAS * .55, 1), (L_BRAS * .82, -1)):
                    rr = float(rayon_membre(L, 'bras', y)) + .001
                    _trou(mb, (0, y, sz * rr), .02, .016, (0, 0, sz), manche)
        elif L.get('manches') == 'sans':               # V31 : débardeur, les bras nus jusqu'à l'épaule
            _lathe(mb, 0, L_BRAS, lambda y: rayon_membre(L, 'bras', y, 'bras_peau'), P, n=12)
            mb.ell((0, .02, 0), (.054 * ep, .052, .054 * ep), P, seg=10, rings=6)
        else:
            _lathe(mb, 0, L_BRAS * .45, lambda y: rayon_membre(L, 'bras', y, 'bras_court'), manche, n=6)
            mb.ell((0, .02, 0), (.06 * ep, .056, .059 * ep), manche, seg=10, rings=6)
            mb.torus((0, L_BRAS * .45, 0), .055 * ep, .012, dark(manche, .85), seg=10, sides=4)
            _lathe(mb, L_BRAS * .42, L_BRAS, lambda y: rayon_membre(L, 'bras', y, 'bras_peau'), P, n=10)
    elif kind == 'avb':
        if longues:
            _lathe(mb, 0, L_AVB, lambda y: rayon_membre(L, 'avb', y), manche)
            mb.torus((0, L_AVB * .92, 0), float(rayon_membre(L, 'avb', L_AVB * .92)) + .001, .0105, dark(manche, .85),
                     seg=12, sides=4)
        else:
            _lathe(mb, 0, L_AVB, lambda y: rayon_membre(L, 'avb', y), P)
        if main is not None and avec_main:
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
        import details as _DT                     # V21 : la bande suit le profil du membre
        _DT.tube(mb, [(float(rayon_membre(L, kind, ln * t_)) + .002, ln * t_, 0) for t_ in (.05, .3, .6, .9)],
                 [.009] * 4, L['second'], seg=6, sub=2)
    if kind == 'cuisse':
        if coupe == 'short':                                   # V28 : short : le tissu s'arrête au-dessus du genou
            ys = L_CUISSE * .6
            _lathe(mb, 0, ys, lambda y: rayon_membre(L, 'cuisse', y) * 1.05, jambe, n=10)
            mb.torus((0, ys, 0), float(rayon_membre(L, 'cuisse', ys)) * 1.05 + .002, .009, dark(jambe, .82), seg=14,
                     sides=4)
            _lathe(mb, ys - .03, L_CUISSE, lambda y: rayon_membre(L, 'cuisse', y, 'cuisse_peau') * ep, P, n=8)
        else:
            _lathe(mb, 0, L_CUISSE, lambda y: rayon_membre(L, 'cuisse', y), jambe)
        if not robe:                                           # (sous une robe : la hanche reste cachée)
            mb.ell((0, .02, 0), (.088 * ep, .07, .086 * ep), jambe, seg=10, rings=6)
        if coupe == 'cargo':                                   # V28 : poches cargo sur les côtés des cuisses
            y = L_CUISSE * .55
            rr = float(rayon_membre(L, 'cuisse', y))
            for s_ in (-1, 1):
                mb.rbox((s_ * (rr + .006), y, 0), (.022, .13, .11), .012, dark(jambe, .92))
                mb.rbox((s_ * (rr + .017), y - .055, 0), (.012, .036, .116), .008, dark(jambe, .8))
        elif coupe == 'troue':                                 # V28 : genoux déchirés (la peau, les fils)
            y = L_CUISSE * .93
            rr = float(rayon_membre(L, 'cuisse', y))
            mb.ell((0, y, -rr + .003), (.042, .028, .01), P, seg=10, rings=4)
            for k in range(3):
                mb.capsule((-.036, y - .018 + k * .018, -rr - .007), (.036, y - .02 + k * .018, -rr - .007), .0032,
                           '#efeae0', seg=4, rings=2)
    elif kind == 'tibia':
        peau = robe or coupe == 'short'
        _lathe(mb, 0, L_TIBIA, lambda y: rayon_membre(L, 'tibia', y), jambe if not coupe == 'short' else P,
               zoff=(lambda y: .006 * math.sin(min(1.0, y / (L_TIBIA * .6)) * math.pi)) if peau else None)
        if coupe == 'short' and L.get('pompes', 'basket') not in ('claquette', 'rangers', 'bottine'):
            ch = L.get('chaussettes', '#efedf2')                 # chaussettes basses
            _lathe(mb, L_TIBIA - .07, L_TIBIA - .004,
                   lambda y: float(rayon_membre(L, 'tibia', y)) + .004, ch, seg=12, n=4)
        if coupe == 'jogging':
            yb = L_TIBIA - .045
            mb.torus((0, yb, 0), float(rayon_membre(L, 'tibia', yb)) + .002, .012, dark(jambe, .72), seg=14, sides=4)
        elif not peau:
            mb.torus((0, L_TIBIA - .035, 0), float(rayon_membre(L, 'tibia', L_TIBIA - .035)) + .002, .011,
                     dark(jambe, .82), seg=14, sides=4)                                                     # revers
        chaussure(mb, L, L_TIBIA)
    return mb


# ---------------------------------------------------------------------------
#  V28 : LE TISSU QUI VIT — 3 pendules amortis par perso (bas du manteau / jupe, ce qui pend au cou, le sac)
#  Chaque morceau tourne autour de son point d'accroche (pivot) : il traîne derrière quand on accélère, part en
#  avant quand on freine, pend droit quand on se penche (gravité), et le bas du manteau est poussé par la cuisse
#  qui avance (en marchant, assis). θ'' = K(cible-θ) - Cθ' - a/Lp   (a : accélération du pivot, dans le repère du
#  corps). Sous-amorti (ζ ≈ 0.35-0.6) : ça oscille un peu puis se calme, comme un vrai tissu.
# ---------------------------------------------------------------------------
#   K (raideur), C (amortissement), Lp (bras de levier m), wg (gravité),
#   lo / hi : débattement avant (+) / arrière (-) ; zlo / zhi : de côté (+ = vers la droite) — en radians.
#   Chaque morceau ne peut partir que VERS L'EXTÉRIEUR du corps (anti-clipping, comme le « max distance = 0 »
#   peint derrière les mollets dans Unreal) : les cordons ne rentrent pas dans le torse, le sac pas dans la cuisse.
#   jambes (poussée de la cuisse), vent (traînée), sens (+1 pan de devant, -1 pan de derrière)
_TIS = {'rien': (60.0, 9.0, .4, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0),
        'manteau_av': (52.0, 5.2, .42, .85, -.03, .5, -.08, .08, .75, .022, 1),
        'manteau_ar': (52.0, 5.2, .42, .85, -.5, .03, -.08, .08, .75, .022, -1),
        'tablier_av': (46.0, 4.4, .3, .9, -.03, .55, -.12, .12, .55, .03, 1),
        'robe_av': (40.0, 4.0, .45, .9, -.02, .32, -.05, .05, .55, .016, 1),
        'robe_ar': (40.0, 4.0, .45, .9, -.32, .02, -.05, .05, .55, .016, -1),
        'pend': (20.0, 2.4, .14, 1.0, -.04, .9, -.6, .6, 0.0, .03, 0),
        'sac': (24.0, 3.0, .2, .95, -.6, .6, -.06, .7, 0.0, .008, 0),
        'tote': (22.0, 2.8, .3, .95, -.35, .35, -.04, .4, 0.0, .006, 0),
        'sac_dos': (150.0, 15.0, .28, .25, -.2, .03, -.15, .15, 0.0, 0.0, 0)}


def infos_mobiles(L):
    """pivots (3, 3) dans le repère du torse (déjà remodelé) et paramètres (3, 6) des 3 morceaux mobiles."""
    t = L['tenue']
    a = L['acc']
    k_pan = t if t in ('manteau', 'tablier') else ('robe' if t in ('robe', 'robe_soiree') else None)
    p_pan = {'tablier': (0.0, .2, .21), 'robe_soiree': (0.0, .11, 0.0)}.get(t, (0.0, .19, 0.0))
    k_pend = 'pend' if (t == 'sweat' or a & {'echarpe', 'chaine', 'appareil'}) else 'rien'
    sm = sac_mobile(L)
    p_sac = {'sac': (.3, .085, 0.0), 'tote': (.2, .55, .06), 'sac_dos': (0.0, .5, -.26)}.get(sm, (0.0, 0.0, 0.0))
    mb = MB()
    for p in (p_pan, p_pan, (0.0, .52, .2), p_sac):
        mb.add(np.array([p, p, p], float), np.array([[0, 0, 1.0]] * 3), '#000000')
    _remodeler_torse(mb, L.get('large', 1.0), L.get('sexe', 'M'))
    piv = np.array([v[0] for v in mb.V], float)
    av = _TIS.get('%s_av' % k_pan, _TIS['rien']) if k_pan else _TIS['rien']
    ar = _TIS.get('%s_ar' % k_pan, _TIS['rien']) if k_pan else _TIS['rien']
    par = np.array([av, ar, _TIS[k_pend], _TIS[sm or 'rien']], float)
    return piv, par


class Tissu:
    __slots__ = ('piv', 'par', 'th', 'om', 'pp', 'pv', 'af', 't', 'actif')

    def __init__(self, L):
        self.piv, self.par = infos_mobiles(L)
        nb = len(MOB_CLES)
        self.actif = bool((self.par[:, 5] - self.par[:, 4] + self.par[:, 7] - self.par[:, 6] > 0).any())
        self.th = np.zeros((nb, 2))
        self.om = np.zeros((nb, 2))
        self.pp = np.zeros((nb, 3))
        self.pv = np.zeros((nb, 3))
        self.af = np.zeros((nb, 3))
        self.t = None


HORLOGE = [None]          # V28 : temps imposé (tests) ; None = l'horloge du PC


def tissus_pas(tis, M0, Pp):
    """tis : n Tissu ; M0 (n, 4, 4) : matrices du torse (lignes r*s, u*s, f*s, bassin) ; Pp (n, 15, 3).
    Fait avancer les pendules et renvoie (n, 4, 4, 4) : les matrices des os 24 à 27."""
    import time as _tm
    now = HORLOGE[0] if HORLOGE[0] is not None else _tm.perf_counter()
    n = len(tis)
    piv = np.stack([t.piv for t in tis])
    par = np.stack([t.par for t in tis])
    th = np.stack([t.th for t in tis])
    om = np.stack([t.om for t in tis])
    pp = np.stack([t.pp for t in tis])
    pv = np.stack([t.pv for t in tis])
    af = np.stack([t.af for t in tis])
    neuf = np.array([t.t is None for t in tis])
    dt = np.clip(np.array([now - (t.t if t.t is not None else now - 1 / 60) for t in tis]), .004, .05)
    R3 = M0[:, :3, :3]
    sc = np.linalg.norm(R3[:, 0], axis=1)
    Rn = R3 / sc[:, None, None]
    anc = np.einsum('nbi,nij->nbj', piv, R3) + M0[:, None, 3, :3]
    if neuf.any():
        pp[neuf] = anc[neuf]
        pv[neuf] = 0.0
        af[neuf] = 0.0
    v = (anc - pp) / dt[:, None, None]
    a = (v - pv) / dt[:, None, None]
    an = np.linalg.norm(a, axis=2, keepdims=True)
    a = a * np.minimum(1.0, 30.0 / np.maximum(an, 1e-6))
    af = af + (a - af) * np.clip(dt * 18.0, 0, 1)[:, None, None]
    r, f = Rn[:, 0], Rn[:, 2]
    a_f = np.einsum('nbi,ni->nb', af, f)
    a_r = np.einsum('nbi,ni->nb', af, r)
    thg_x = np.arcsin(np.clip(-f[:, 1], -1, 1))
    thg_z = np.arcsin(np.clip(-r[:, 1], -1, 1))
    kf = []
    for hi, ki in ((Ph.HANCHEG, Ph.GENOUG), (Ph.HANCHED, Ph.GENOUD)):
        d = Pp[:, ki] - Pp[:, hi]
        kf.append(np.einsum('ni,ni->n', d, f) / np.maximum(np.linalg.norm(d, axis=1), 1e-6))
    j_av = np.maximum(np.maximum(kf[0], kf[1]), 0)      # la cuisse qui avance pousse le pan de devant,
    j_ar = np.minimum(np.minimum(kf[0], kf[1]), 0)      # celle qui recule pousse le pan de derrière
    K, C, Lp, wg, lo, hi, zlo, zhi, wl, cd, sens = (par[..., i] for i in range(11))
    jam = np.where(sens > 0, j_av[:, None], np.where(sens < 0, j_ar[:, None], 0.0))
    v_f = np.einsum('nbi,ni->nb', v, f)                  # l'air qui passe : en courant, les pans partent en arrière
    v_r = np.einsum('nbi,ni->nb', v, r)
    tx = np.clip(wg * thg_x[:, None] + wl * jam - cd * v_f * np.abs(v_f), lo, hi)
    tz = np.clip(wg * thg_z[:, None] - cd * v_r * np.abs(v_r), zlo, zhi)
    if neuf.any():
        th[neuf, :, 0] = tx[neuf]
        th[neuf, :, 1] = tz[neuf]
        om[neuf] = 0.0
    ns = int(math.ceil(float(dt.max()) * 90))
    h = (dt / ns)[:, None]
    for _ in range(ns):
        om[..., 0] += (K * (tx - th[..., 0]) - C * om[..., 0] - a_f / Lp) * h
        om[..., 1] += (K * (tz - th[..., 1]) - C * om[..., 1] - a_r / Lp) * h
        th += om * h[..., None]
        bas = np.stack([lo, zlo], -1)
        haut = np.stack([hi, zhi], -1)
        hors = (th < bas) | (th > haut)
        if hors.any():
            th = np.clip(th, bas, haut)
            om = np.where(hors, -.2 * om, om)
    for k, t in enumerate(tis):
        t.th, t.om, t.pp, t.pv, t.af, t.t = th[k], om[k], anc[k], v[k], af[k], now
    bx, gz = -th[..., 0], th[..., 1]
    cb, sb, cg, sg = np.cos(bx), np.sin(bx), np.cos(gz), np.sin(gz)
    nb = th.shape[1]
    Rc = np.zeros((n, nb, 3, 3))
    Rc[..., 0, 0], Rc[..., 0, 1], Rc[..., 0, 2] = cg, -sg * cb, sg * sb
    Rc[..., 1, 0], Rc[..., 1, 1], Rc[..., 1, 2] = sg, cg * cb, -cg * sb
    Rc[..., 2, 1], Rc[..., 2, 2] = sb, cb
    Lr = np.zeros((n, nb, 4, 4))
    RT = np.swapaxes(Rc, -1, -2)
    Lr[..., :3, :3] = RT
    Lr[..., 3, :3] = piv - np.einsum('nbi,nbij->nbj', piv, RT)
    Lr[..., 3, 3] = 1.0
    return np.einsum('nbij,njk->nbik', Lr, M0)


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


def ombre(parent, lot=False):
    global _OMBRE
    if lot and OMBRES_OBJ is not None:                 # V16 : dans le lot commun (un seul dessin)
        pr = OMBRES_OBJ.nouvelle(parent)
        if pr is not None:
            return pr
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


def _bouche_de(M):
    """M : matrice de la tête (convention ligne, avec l'échelle) -> (position de la bouche, direction devant)."""
    pb = VS.point_bouche() + np.array([0.0, 0.0, .004])
    pos = pb @ M[:3, :3] + M[3, :3]
    f = M[2, :3]
    f = f / max(1e-6, float(np.linalg.norm(f)))
    return (float(pos[0]), float(pos[1]), float(pos[2])), (float(f[0]), float(f[1]), float(f[2]))


def prop_goulot(node, main, tet, rh, uh, s, long_b, phi=95.0):
    """V15 : une bouteille qu'on boit au goulot : le goulot sur les lèvres, la bouteille penchée de phi degrés
    (par rapport à la tête : 0 = droite, 90 = à l'horizontale devant, > 90 = le cul en l'air)."""
    fh = _cross(rh, uh)
    by, bz = _BOUCHE_DEC()
    by, bz = -.0706 + by, .162 + bz                  # V30b : la bouche est un peu plus bas (proportions du visage)
    M = (tet[0] + uh[0] * by * s + fh[0] * bz * s, tet[1] + uh[1] * by * s + fh[1] * bz * s,
         tet[2] + uh[2] * by * s + fh[2] * bz * s)
    c, sn = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    up = _n((uh[0] * c - fh[0] * sn, uh[1] * c - fh[1] * sn, uh[2] * c - fh[2] * sn))
    rl = _ortho(rh, up)
    fw = _cross(rl, up)
    base = (M[0] - up[0] * long_b, M[1] - up[1] * long_b, M[2] - up[2] * long_b)
    _mat(node, rl, up, fw, base, 1.0)


_BD = []


def _BOUCHE_DEC():
    if not _BD:
        _BD.append(VS.decale_bouche())
    return _BD[0]


def clope_bouche(node, main, tet, rh, uh, s, cote, axe='z', fil=.034):
    """la clope (ou le joint) qui arrive à la bouche : le filtre se pose sur les lèvres, la clope ressort vers
    l'avant et vers le côté de la main. Plus la main est près de la bouche, plus on « colle » à cette pose.
    axe : l'axe du modèle qui va du filtre vers le bout ; fil : distance origine du modèle → filtre."""
    fh = _cross(rh, uh)
    # V30 : entre les lèvres (visage.py : la bouche est à YS, les lèvres devant à .155 de la tête)
    by, bz = _BOUCHE_DEC()
    by, bz = -.0706 + by, .1447 + bz                 # V30b : la bouche est un peu plus bas (proportions du visage)
    M = (tet[0] + uh[0] * by * s + fh[0] * bz * s, tet[1] + uh[1] * by * s + fh[1] * bz * s,
         tet[2] + uh[2] * by * s + fh[2] * bz * s)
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
    elif axe == '-y':                         # V30 : la puff (l'embout est en haut du modèle)
        y_, z_ = (-d[0], -d[1], -d[2]), b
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


def _poser_objet(node, coude, main, r, dy, s, avance=.045, lat=0.0):
    """lat (V15) : décalage côté paume (repère de l'avant-bras) pour que l'objet soit DANS la main, pas dedans."""
    d = (main[0] - coude[0], main[1] - coude[1], main[2] - coude[2])
    ul = _n(d)
    rl = _ortho(r, ul)
    fl = _cross(rl, ul)
    up = (-fl[0], -fl[1], -fl[2])
    fw = _cross(rl, up)
    k = dy * s
    a = avance * s
    la = lat * s
    pp = (main[0] + ul[0] * a + rl[0] * la - up[0] * k, main[1] + ul[1] * a + rl[1] * la - up[1] * k,
          main[2] + ul[2] * a + rl[2] * la - up[2] * k)
    _mat(node, rl, up, fw, pp, 1.0)


def _lat_prise(droite, r):
    """V15 : où passe l'axe de l'objet tenu (côté paume, contre les doigts qui s'enroulent)."""
    return (-1.0 if droite else 1.0) * (.012 + max(.004, r))


_ZERO_M = LMatrix4f(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1)


def _os_mains(B, tient_d, tient_g):
    """V15 : la main qui tient (doigts enroulés) ou la main ouverte, selon qu'on porte quelque chose."""
    for droite, avb, tient in ((True, 5, tient_d), (False, 4, tient_g)):
        m = B[avb]
        z = LMatrix4f(_ZERO_M)
        z.set_row(3, m.get_row(3))
        B[OS_MAIN_PRISE[droite]] = m if tient else z
        B[OS_MAIN_OUVERTE[droite]] = z if tient else m


LIMBS = ((Ph.EPG, Ph.COUDEG, 'bras'), (Ph.EPD, Ph.COUDED, 'bras'),
         (Ph.COUDEG, Ph.MAING, 'avb'), (Ph.COUDED, Ph.MAIND, 'avb'),
         (Ph.HANCHEG, Ph.GENOUG, 'cuisse'), (Ph.HANCHED, Ph.GENOUD, 'cuisse'),
         (Ph.GENOUG, Ph.PIEDG, 'tibia'), (Ph.GENOUD, Ph.PIEDD, 'tibia'))


class Rig:
    def __init__(self, root, L, taille, ombres_root):
        import details
        self.s = taille
        mob = mob_vide()                                 # V28 : les morceaux qui se balancent
        mt = torse_mesh(L, mob)
        mt.merge(details.torse(L, mob))
        self.torse = mt.node('torse')
        self.torse.reparent_to(root)
        self.tis = Tissu(L)
        self.mob_np = []
        for j, k in enumerate(MOB_CLES):
            if mob[k].V:
                nd = mob[k].node('mob_' + k)
                nd.reparent_to(root)
                self.mob_np.append((j, nd))
        # V30 : la tête du joueur est un maillage « skinné » (comme les PNJ) : la peau du visage se déforme
        self.tete = NodePath('tete')
        self.tete.reparent_to(root)
        self.expr = np.zeros(NB_EXPR)
        self.mloc = mloc_neutre()
        parts_t = [(tete_mesh(L, hd=True), 1), (details.tete(L), 1)] + [(mb, 1) for mb in VS.parties(L, hd=True)]
        self.tete_skin = node_depuis_donnees(donnees_skin(parts_t), 'tete_skin')
        self.tete_skin.reparent_to(self.tete)
        import rendu as RD_
        self.tete_skin.set_shader(_panda_shader(RD_.MONDE_SKIN))
        self.Bt = PTA_LMatrix4f.empty_array(NB_OS)
        for i in range(NB_OS):
            self.Bt[i] = LMatrix4f.ident_mat()
        self.tete_skin.set_shader_input('bones', self.Bt)
        self.Btv = np.asarray(memoryview(self.Bt))
        self.Btv[VS.OS_VISAGE] = self.mloc
        self.tete_skin.node().set_final(True)
        self.visage = []
        self._expr_vu = None
        tpl = {}
        self.limbs = []
        for i, (a, b, kind) in enumerate(LIMBS):
            cle = kind if kind != 'avb' else ('avb_g' if i == 2 else 'avb_d')      # V14 : vraies mains, de près
            if cle not in tpl:
                mbm = membre_mesh(L, kind, main=None if kind != 'avb' else cle[-1], avec_main=False)
                mbm.merge(details.membre(L, kind, L_BRAS, L_AVB, L_CUISSE, L_TIBIA))
                if kind == 'avb':
                    mbm.merge(details.avant_bras_acc(L, L_AVB, cle == 'avb_d'))
                tpl[cle] = mbm.node(cle)
                tpl[cle].reparent_to(root)
                node = tpl[cle]
                if kind == 'avb':                          # V15 : main ouverte, ou main qui tient (doigts enroulés)
                    dr = cle == 'avb_d'
                    ouv = details.main(L, L_AVB, dr).node('main_ouverte')
                    ouv.reparent_to(node)
                    pri = details.main_prise(L, L_AVB, dr).node('main_prise')
                    pri.reparent_to(node)
                    pri.hide()
                    self.mains_np = getattr(self, 'mains_np', {})
                    self.mains_np[dr] = (ouv, pri, [False])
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

    def bouche_monde(self):
        """V30 : où est la bouche dans le monde, et vers où elle regarde (pour la fumée soufflée)."""
        m = self.tete.get_mat()
        M = np.array([[m.get_cell(i, j) for j in range(4)] for i in range(4)])
        return _bouche_de(M)

    def tenir_g(self, node, dy=.0, r=.012):
        """objet dans la main GAUCHE (clope, telephone...) ; None pour lacher. r = son rayon là où on le tient."""
        if self.prop_g is not None and self.prop_g is not node:
            self.prop_g.hide()
        self.prop_g = node
        self.prop_g_dy = dy
        self.prop_g_r = r
        if node is not None:
            node.show()

    def tenir(self, node, dy=.07, r=.02):
        """node (NodePath) suit la main droite ; None pour lacher. r (V15) = rayon de l'objet là où on le tient."""
        self.prop = node
        self.prop_dy = dy
        self.prop_r = r

    def noeuds(self):
        """V28 : tous les noeuds du perso (pour l'effacer)."""
        return [self.torse, self.tete, self.ombre] + [l[0] for l in self.limbs] + [nd for _, nd in self.mob_np]

    def detruire(self):
        for n in self.noeuds():
            if n is not None:
                n.remove_node()

    def cacher(self, v):
        self.visible = not v
        for n in [self.torse, self.tete, self.ombre] + [l[0] for l in self.limbs] + [nd for _, nd in self.mob_np] + ([self.prop] if self.prop else []) + ([self.prop_g] if self.prop_g else []):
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
        if self.mob_np and self.tis.actif:                 # V28 : le tissu suit, avec du retard
            M0 = np.array([[[r[0] * s, r[1] * s, r[2] * s, 0], [u[0] * s, u[1] * s, u[2] * s, 0],
                            [f[0] * s, f[1] * s, f[2] * s, 0], [pel[0], pel[1], pel[2], 1]]])
            B = tissus_pas([self.tis], M0, np.asarray(P, float)[None])
            for j, nd in self.mob_np:
                nd.set_mat(LMatrix4f(*B[0, j].ravel().tolist()))
        uh = _n((tet[0] - che[0], tet[1] - che[1], tet[2] - che[2]))
        uh = _n((uh[0] + u[0] * .6, uh[1] + u[1] * .6, uh[2] + u[2] * .6))
        rh = _ortho(r, uh)
        _mat(self.tete, rh, uh, _cross(rh, uh), tet, s)
        if self.mloc is not self._expr_vu:
            self._expr_vu = Ml = self.mloc
            self.Btv[VS.OS_VISAGE] = Ml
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
        for dr, tient in ((True, self.prop is not None), (False, self.prop_g is not None)):
            mn = getattr(self, 'mains_np', {}).get(dr)
            if mn is not None and mn[2][0] != tient:          # V15 : la main se referme sur l'objet
                mn[2][0] = tient
                (mn[1].show(), mn[0].hide()) if tient else (mn[1].hide(), mn[0].show())
        if self.prop is not None:
            A = P[Ph.COUDED]
            d = (md[0] - A[0], md[1] - A[1], md[2] - A[2])
            ul = _n(d)
            rl = _ortho(r, ul)
            fl = _cross(rl, ul)
            up = (-fl[0], -fl[1], -fl[2])
            fw = _cross(rl, up)
            k = self.prop_dy * s
            a_ = .058 * s
            la = _lat_prise(True, getattr(self, 'prop_r', .02)) * s
            pp = (md[0] + ul[0] * a_ + rl[0] * la - up[0] * k, md[1] + ul[1] * a_ + rl[1] * la - up[1] * k,
                  md[2] + ul[2] * a_ + rl[2] * la - up[2] * k)
            _mat(self.prop, rl, up, fw, pp, 1.0)
            if getattr(self, 'prop_clope', False):
                clope_bouche(self.prop, md, tet, rh, uh, s, 1.0, 'y', .006)
            elif getattr(self, 'prop_puff', False):
                clope_bouche(self.prop, md, tet, rh, uh, s, 1.0, '-y', .157)
        if self.prop_g is not None:
            _poser_objet(self.prop_g, P[Ph.COUDEG], mg, r, self.prop_g_dy, s, .058,
                         _lat_prise(False, getattr(self, 'prop_g_r', .012)))
            if getattr(self, 'prop_g_clope', False):
                clope_bouche(self.prop_g, mg, tet, rh, uh, s, -1.0, 'z', .04)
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
        a.add_column(InternalName.make('fpk'), 2, Geom.NT_float32, Geom.C_other)     # V30 : os du visage (emballés)
        _FMT_SKIN = GeomVertexFormat.register_format(GeomVertexFormat(a))
    return _FMT_SKIN


def node_skin(parts, name='perso'):
    """parts : liste de (MB, indice_os). Retourne un NodePath avec une colonne 'bone' par sommet."""
    return node_depuis_donnees(donnees_skin(parts), name)


def donnees_skin(parts):
    """les sommets d'un perso en un seul tableau (n, 13) : position, normale, couleur, os, os du visage (V30 : 3 os
    et 3 poids emballés dans 2 flottants, voir visage.emballer) (V18 : gardé en cache)."""
    Vs, Ns, Cs, Bs = [], [], [], []
    glob = []                                     # V30b : morceaux dont l'orientation est donnée par leur grille
    for mb, b in parts:
        if not mb.V:
            continue
        V, N, C = mb.arrays()
        if getattr(mb, 'orient_grille', None) is not None:
            n0 = sum(len(x) for x in Vs)
            for (i0, i1) in mb.orient_grille:
                glob.append((n0 + i0, n0 + i1))
        Vs.append(V)
        Ns.append(N)
        Cs.append(C)
        W = VS.emballer(VS.W_de(mb))
        Bf = np.zeros((len(V), 3), np.float32)
        Bf[:, 0] = float(b)
        if W is not None:
            Bf[:, 1:] = W
        Bs.append(Bf)
    V, N, C, B = (np.concatenate(x) for x in (Vs, Ns, Cs, Bs))
    tt = B[:, 0] == 1                             # V30b : la vraie forme de la tête (côtés resserrés), voir visage
    if tt.any():
        sxt = next((getattr(mb, 'sexe_tete') for mb, _b in parts if getattr(mb, 'sexe_tete', None)), 'M')
        V[tt], N[tt] = VS.gabarit(V[tt], N[tt], ECH_TETE, .005, sxt)
    n = len(V)
    T = V.reshape(-1, 3, 3)
    fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    nn = N.reshape(-1, 3, 3).sum(1)
    bad = (fn * nn).sum(1) < 0
    for i0, i1 in glob:                           # tout le morceau d'un coup (les triangles très étirés des flancs
        t0, t1 = i0 // 3, i1 // 3                 # du nez ne votent plus chacun pour leur sens)
        if t1 > t0:
            bad[t0:t1] = bad[t0:t1].mean() > .5
    if F.FLIP:
        bad = ~bad
    if bad.any():
        idx = np.arange(n).reshape(-1, 3)
        idx[bad] = idx[bad][:, [0, 2, 1]]
        idx = idx.reshape(-1)
        V, N, C, B = V[idx], N[idx], C[idx], B[idx]
    return np.ascontiguousarray(np.concatenate([V, N, C, B], 1).astype(np.float32))


def _dedoubler(data):
    """V30b (optimisation) : les triangles arrivent en « soupe » (3 sommets à eux chacun) : on fusionne les sommets
    identiques et on dessine avec des indices. ~5 fois moins de sommets à transformer et à garder en mémoire."""
    d = data + np.float32(0.0)                                  # -0.0 -> 0.0
    D64 = d.astype(np.float64)
    r = np.random.RandomState(12345)
    cle = D64 @ r.rand(d.shape[1]) + 1j * (D64 @ r.rand(d.shape[1]))
    _, premier, inverse = np.unique(cle, return_index=True, return_inverse=True)
    return np.ascontiguousarray(d[premier]), inverse.astype(np.uint32).ravel()


def node_depuis_donnees(data, name='perso'):
    data = np.ascontiguousarray(data, np.float32)
    uniq, idx = _dedoubler(data)
    n = len(uniq)
    vdata = GeomVertexData(name, _fmt_skin(), Geom.UH_static)
    vdata.unclean_set_num_rows(n)
    mv = memoryview(vdata.modify_array(0)).cast('B')
    mv[:] = uniq.tobytes()
    prim = GeomTriangles(Geom.UH_static)
    prim.set_index_type(Geom.NT_uint32)
    ia = prim.modify_vertices()
    ia.unclean_set_num_rows(len(idx))
    memoryview(ia).cast('B')[:] = idx.tobytes()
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


class OmbreProxy:
    """V16 : l'ombre d'un objet (canette, plot, article du Pakpak...) dessinée dans un lot commun : un seul dessin
    pour toutes au lieu d'un par objet. Imite ce que le jeu utilisait des ombres-nœuds (set_pos, set_scale, show...)."""

    def __init__(self, lot, parent, i):
        self.lot, self.parent, self.i = lot, parent, i
        self.k, self.vis, self.fixe, self.vu = 1.0, True, None, None

    def set_scale(self, *a):
        self.k = float(a[0]) if a else 1.0
        self.vu = None

    def set_pos(self, *a):
        if a and not isinstance(a[0], (int, float)):
            a = a[1:]
            self.fixe = (float(a[0]), float(a[2])) if len(a) >= 3 else None
        self.vu = None

    def set_hpr(self, *a):
        pass

    def show(self):
        if not self.vis:
            self.vis, self.vu = True, None

    def hide(self):
        if self.vis:
            self.vis = False
            self.lot.poser(self.i, 0, -999, 0, 0)
            self.vu = None

    def is_hidden(self):
        return not self.vis

    def remove_node(self):
        if self.i is not None:
            self.lot.rendre(self)
            self.i = None

    removeNode = remove_node

    def maj(self, render):
        if not self.vis or self.i is None:
            return
        p = self.parent
        try:
            if p.is_empty():                          # objet détruit : on rend la place
                self.remove_node()
                return
            if p.is_hidden() or p.is_stashed():
                if self.vu != 'cache':
                    self.lot.poser(self.i, 0, -999, 0, 0)
                    self.vu = 'cache'
                return
            if self.fixe is not None:
                x, z = self.fixe
            else:
                q = p.get_pos(render)
                x, z = q[0], q[2]
            k = self.k * p.get_sx(render) if self.fixe is None else self.k
        except Exception:
            return
        cle = (round(x, 3), round(z, 3), round(k, 3))
        if cle != self.vu:
            self.vu = cle
            self.lot.poser(self.i, x, z, k)


class OmbresObjets(OmbresBatch):
    """les ombres des objets (même principe que celles des persos)."""

    def __init__(self, parent, shader):
        super().__init__(parent, shader)
        self.proxies = []
        self.n = 0

    def nouvelle(self, parent):
        i = self.prendre()
        if i is None:
            return None
        pr = OmbreProxy(self, parent, i)
        self.proxies.append(pr)
        return pr

    def rendre(self, pr):
        self.poser(pr.i, 0, -999, 0, 0)
        self.libres.append(pr.i)
        if pr in self.proxies:
            self.proxies.remove(pr)

    def maj(self, render, cam):
        """près de la caméra à chaque image, plus loin une image sur 6 (les objets loin bougent rarement)."""
        self.n += 1
        cx, cz = cam[0], cam[2]
        for k, pr in enumerate(list(self.proxies)):
            if pr.parent.is_empty():                     # objet détruit
                pr.remove_node()
                continue
            if pr.fixe is None and (self.n + k) % 6:
                try:
                    q = pr.parent.get_pos(render)
                    if abs(q[0] - cx) + abs(q[2] - cz) > 30:
                        continue
                except Exception:
                    continue
            pr.maj(render)


OMBRES = None      # cree par le jeu (nuit_en_ville) si le shader est disponible
OMBRES_OBJ = None  # V16 : ombres des objets, un seul dessin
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
        self.expr = np.zeros(NB_EXPR)
        self.mloc = mloc_neutre()
        self.limbs = [(None, a, b) for a, b, kind in LIMBS]
        self.mob_np = []
        import cache_modeles as CM                   # V18 : le modèle déjà construit est relu sur le disque
        k = CM.cle(L)
        donnees = CM.charger(k)
        if donnees is not None and (len(donnees) != 2 or np.asarray(donnees[0]).shape[1] != 13):
            donnees = None                                        # vieux cache (avant le visage articulé V30)
        if donnees is None or len(donnees) != 2:
            mob = mob_vide()                                      # V28 : morceaux mobiles sur les os 24, 25, 26
            tm = torse_mesh(L, mob)
            parts = [(tm, 0), (tete_mesh(L), 1)]
            for mb in VS.parties(L, hd=False):                    # V30 : le visage articulé (de loin)
                parts.append((mb, 1))
            for j, k_ in enumerate(MOB_CLES):
                if mob[k_].V:
                    parts.append((mob[k_], OS_PAN + j))
            tpl = {}
            for i, (a, b, kind) in enumerate(LIMBS):
                if kind not in tpl:
                    tpl[kind] = membre_mesh(L, kind)
                parts.append((tpl[kind], 2 + i))
            # V14 : deux niveaux de détail. De loin le modèle simple, de près (LOD_DIST) les vraies mains, les
            # coutures, les lacets... (details.py). Les deux partagent les mêmes os : on montre l'un ou l'autre.
            haut = [pp for pp in parts if not (2 + 2 <= pp[1] <= 2 + 3) and pp[1] != 1]
            mobd = mob_vide()
            haut += [(mb_, 1) for mb_ in VS.parties(L, hd=True)]   # V30 : de près, le visage complet
            haut += [(tete_mesh(L, hd=True), 1), (details.torse(L, mobd), 0), (details.tete(L), 1),
                     (details.avant_bras_acc(L, L_AVB, False), 2 + 2), (details.avant_bras_acc(L, L_AVB, True), 2 + 3),
                     (details.tatouage(L, L_BRAS, True), 2 + 1)]
            dl = {}
            for i, (a, b, kind) in enumerate(LIMBS):
                if kind == 'avb':
                    dr = i != 2
                    haut.append((membre_mesh(L, 'avb', main='d' if dr else 'g', avec_main=False), 2 + i))
                    haut.append((details.main(L, L_AVB, dr), OS_MAIN_OUVERTE[dr]))        # V15 : main ouverte...
                    haut.append((details.main_prise(L, L_AVB, dr), OS_MAIN_PRISE[dr]))    # ...ou qui tient un objet
                if kind not in dl:
                    dl[kind] = details.membre(L, kind, L_BRAS, L_AVB, L_CUISSE, L_TIBIA)
                if dl[kind].V:
                    haut.append((dl[kind], 2 + i))
            for j, k_ in enumerate(MOB_CLES):
                if mobd[k_].V:
                    haut.append((mobd[k_], OS_PAN + j))
            donnees = [donnees_skin(parts), donnees_skin(haut)]
            CM.sauver(k, donnees)
        self.np = NodePath('perso')
        self.np.reparent_to(root)
        self.np_bas = node_depuis_donnees(donnees[0])
        self.np_bas.reparent_to(self.np)
        self.np_haut = node_depuis_donnees(donnees[1], 'perso_hd')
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
        self.Bv = np.asarray(memoryview(self.B))          # (NB_OS, 4, 4) : ecrit directement par maj_lot
        self.Bv[VS.OS_VISAGE] = self.mloc
        self.tis = Tissu(L)
        self.prop_r = .02
        self.prop_g_r = .02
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
        self.Bv[VS.OS_VISAGE] = mloc

    def bouche_monde(self):
        return _bouche_de(np.asarray(self.Bv[1], float))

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
        _os_mains(B, self.prop is not None, self.prop_g is not None)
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
            a_ = .058 * s
            la = _lat_prise(True, getattr(self, 'prop_r', .02)) * s
            pp = (md[0] + ul[0] * a_ + rl[0] * la - up[0] * k, md[1] + ul[1] * a_ + rl[1] * la - up[1] * k,
                  md[2] + ul[2] * a_ + rl[2] * la - up[2] * k)
            _mat(self.prop, rl, up, fw, pp, 1.0)
            if getattr(self, 'prop_goulot', 0.0):
                prop_goulot(self.prop, md, tet, rh, uh, s, self.prop_goulot, getattr(self, 'prop_goulot_phi', 95.0))
        if self.prop_g is not None:
            _poser_objet(self.prop_g, P[Ph.COUDEG], mg, r, self.prop_g_dy, s, .058,
                         _lat_prise(False, getattr(self, 'prop_g_r', .012)))
            if getattr(self, 'prop_g_clope', False):
                clope_bouche(self.prop_g, mg, tet, rh, uh, s, -1.0, 'z', .04)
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


_Z44 = np.zeros((4, 4), np.float32)
_Z44[3, 3] = 1.0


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
    ti = [k for k, rg in enumerate(rigs) if rg.tis.actif]      # V28 : le tissu qui vit
    if ti:
        Bm = tissus_pas([rigs[k].tis for k in ti], M[ti, 0], Pp[ti]).astype(np.float32)
        for q, k in enumerate(ti):
            rigs[k].Bv[OS_PAN:OS_PAN + len(MOB_CLES)] = Bm[q]
    for k, rg in enumerate(rigs):
        rg.Bv[:10] = M[k]
        Bv = rg.Bv                                       # V15 : main ouverte / main qui tient
        td, tg = rg.prop is not None, rg.prop_g is not None
        z5 = _Z44.copy()
        z5[3] = M[k][5][3]
        z4 = _Z44.copy()
        z4[3] = M[k][4][3]
        Bv[20] = M[k][5] if td else z5
        Bv[22] = z5 if td else M[k][5]
        Bv[21] = M[k][4] if tg else z4
        Bv[23] = z4 if tg else M[k][4]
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
            a_ = .058 * rg.s
            la = _lat_prise(True, getattr(rg, 'prop_r', .02)) * rg.s
            pp = (mdk[0] + ulk[0] * a_ + rlk[0] * la - upk[0] * kp, mdk[1] + ulk[1] * a_ + rlk[1] * la - upk[1] * kp,
                  mdk[2] + ulk[2] * a_ + rlk[2] * la - upk[2] * kp)
            _mat(rg.prop, rlk, upk, fwk, pp, 1.0)
            if getattr(rg, 'prop_goulot', 0.0):
                prop_goulot(rg.prop, mdk, Pk[Ph.TETE].tolist(), rh[k].tolist(), uh[k].tolist(), rg.s, rg.prop_goulot,
                            getattr(rg, 'prop_goulot_phi', 95.0))
        if rg.prop_g is not None:
            Pk = Pp[k]
            mgk = Pk[Ph.MAING].tolist()
            _poser_objet(rg.prop_g, Pk[Ph.COUDEG].tolist(), mgk, rg.right, rg.prop_g_dy, rg.s, .058,
                         _lat_prise(False, getattr(rg, 'prop_g_r', .012)))
            if getattr(rg, 'prop_g_clope', False):              # la clope arrive à la bouche
                clope_bouche(rg.prop_g, mgk, Pk[Ph.TETE].tolist(), rh[k].tolist(), uh[k].tolist(), rg.s, -1.0, 'z', .04)
        if rg.o_i is not None:
            if rg.visible:
                od[rg.o_i] = (p[0], p[2], kkL[k], 1.0)
        elif rg.ombre is not None:
            rg.ombre.set_pos(p[0], .035, p[2])
            rg.ombre.set_scale(kkL[k])
