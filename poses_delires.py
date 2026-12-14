# -*- coding: utf-8 -*-
"""
POSES DES DÉLIRES (V14) : les 15 points du squelette dans le gabarit d'origine (REPOS_ANCIEN : bassin .62,
tête 1.43, pieds .08 ; x = côté droit, z = devant). physique.pose() les recible sur le vrai squelette.
U[0] = temps écoulé depuis le début du délire (mis à jour par delires.py).
"""
import math

(BASSIN, TORSE, TETE, EPG, EPD, COUDEG, COUDED, MAING, MAIND,
 HANCHEG, HANCHED, GENOUG, GENOUD, PIEDG, PIEDD) = range(15)
REPOS = [
    (0.0, .62, -.02), (0.0, 1.04, .03), (0.0, 1.43, .02), (-.27, 1.0, 0.0), (.27, 1.0, 0.0),
    (-.31, .76, .01), (.31, .76, .01), (-.32, .53, .04), (.32, .53, .04),
    (-.12, .58, 0.0), (.12, .58, 0.0), (-.12, .33, .03), (.12, .33, .03), (-.12, .08, 0.0), (.12, .08, 0.0),
]
U = [0.0]


def _sym(P, g, d, v):
    """met v cote droit et son miroir cote gauche."""
    P[d] = [v[0], v[1], v[2]]
    P[g] = [-v[0], v[1], v[2]]


def _couche_dos(P, b=0.0):
    """allongé sur le dos, la tête vers l'avant (+z)."""
    P[BASSIN] = [0, .13, 0]
    P[TORSE] = [0, .15 + b, .42]
    P[TETE] = [0, .17, .8]
    _sym(P, EPG, EPD, (.26, .14 + b, .38))
    _sym(P, COUDEG, COUDED, (.42, .1, .2))
    _sym(P, MAING, MAIND, (.44, .1, -.02))
    _sym(P, HANCHEG, HANCHED, (.12, .13, -.04))
    _sym(P, GENOUG, GENOUD, (.14, .13, -.3))
    _sym(P, PIEDG, PIEDD, (.16, .1, -.56))


def _jambes_course(P, ph, amp=1.0):
    for side, (h, g, f) in ((-1, (HANCHEG, GENOUG, PIEDG)), (1, (HANCHED, GENOUD, PIEDD))):
        p = ph + (0 if side < 0 else math.pi)
        s, c = math.sin(p), math.cos(p)
        P[g] = [side * .13, .36 + max(0.0, s) * .14 * amp, .05 + s * .22 * amp]
        P[f] = [side * .12, .09 + max(0.0, -c) * .16 * amp, s * .3 * amp - .05]


def pose(nom, t, graine=0.0):
    P = [list(p) for p in REPOS]
    u = U[0]
    if nom == 'poubelle':
        # accroupi au fond de la poubelle, les yeux au ras du bord, les doigts sur le rebord
        P[BASSIN] = [0, .3, -.06]
        P[TORSE] = [0, .63, 0]
        P[TETE] = [math.sin(t * .8) * .04, 1.03, .05]
        _sym(P, EPG, EPD, (.24, .62, 0))
        _sym(P, COUDEG, COUDED, (.27, .68, .15))
        _sym(P, MAING, MAIND, (.16, .89, .25))
        _sym(P, HANCHEG, HANCHED, (.12, .28, -.05))
        _sym(P, GENOUG, GENOUD, (.15, .52, .17))
        _sym(P, PIEDG, PIEDD, (.13, .08, -.02))
    elif nom in ('etoiles', 'sous_voiture', 'ange'):
        b = math.sin(t * 1.4) * .012
        _couche_dos(P, b)
        if nom == 'etoiles':
            # les mains derrière la tête, une jambe repliée
            _sym(P, COUDEG, COUDED, (.36, .15, .74))
            _sym(P, MAING, MAIND, (.1, .2, .86))
            P[GENOUD] = [.15, .36, -.2]
            P[PIEDD] = [.16, .1, -.4]
            # il compte les étoiles avec un doigt de temps en temps
            k = max(0.0, math.sin(u * .9))
            if k > .6:
                P[MAIND] = [.2, .55, .62]
                P[COUDED] = [.32, .3, .52]
        elif nom == 'sous_voiture':
            _sym(P, MAING, MAIND, (.1, .22, .4))
            _sym(P, COUDEG, COUDED, (.3, .14, .36))
            P[TETE][0] = .05
            P[GENOUG] = [-.15, .34, -.22]
            P[PIEDG] = [-.16, .1, -.42]
        else:
            # l'ange : bras et jambes qui balaient le sol
            a = .5 + .5 * math.sin(u * 3.2)
            _sym(P, MAING, MAIND, (.4 + .3 * a, .11, .15 + .6 * a))
            _sym(P, COUDEG, COUDED, (.36 + .12 * a, .11, .25 + .3 * a))
            _sym(P, PIEDG, PIEDD, (.16 + .26 * a, .1, -.54 + .06 * a))
            _sym(P, GENOUG, GENOUD, (.14 + .13 * a, .13, -.29 + .03 * a))
    elif nom in ('calin', 'arbre'):
        # le câlin : la joue contre le poteau, les bras autour, on se balance doucement
        sw = math.sin(t * .9) * .02
        r = .3 if nom == 'calin' else .48
        P[TORSE] = [sw, 1.04, .08]
        P[TETE] = [.08 + sw, 1.41, .13]
        _sym(P, EPG, EPD, (.26, 1.0, .06))
        _sym(P, COUDEG, COUDED, (.3 if nom == 'calin' else .38, 1.0, r * .62))
        P[MAING] = [.07 if nom == 'calin' else -.02, 1.04, r + .08]
        P[MAIND] = [-.07 if nom == 'calin' else .02, .98, r + .1]
        P[GENOUD][2] += .04
    elif nom in ('roi', 'tada'):
        pompe = abs(math.sin(t * 4.2)) * .07 if nom == 'roi' else 0.0
        P[TORSE] = [0, 1.05, .0]
        P[TETE] = [0, 1.46, -.01]
        _sym(P, COUDEG, COUDED, (.4, 1.37 + pompe * .5, .02))
        _sym(P, MAING, MAIND, (.4, 1.74 + pompe, .06))
        _sym(P, PIEDG, PIEDD, (.19, .08, 0))
        _sym(P, GENOUG, GENOUD, (.16, .33, .03))
    elif nom == 'avion':
        ph = u * 10.0
        _jambes_course(P, ph, 1.0)
        tilt = math.sin(u * 1.3) * .22
        b = abs(math.sin(ph)) * .04
        for i in range(15):
            P[i][1] += b
        P[TORSE][2] += .1
        P[TETE][2] += .14
        P[COUDEG] = [-.62, 1.02 + tilt * .6 + b, -.02]
        P[COUDED] = [.62, 1.02 - tilt * .6 + b, -.02]
        P[MAING] = [-.95, 1.02 + tilt + b, -.03]
        P[MAIND] = [.95, 1.02 - tilt + b, -.03]
    elif nom == 'pompes':
        h = .5 + .5 * math.sin(u * 3.4)
        P[BASSIN] = [0, .2 + .14 * h, 0]
        P[TORSE] = [0, .24 + .2 * h, .42]
        P[TETE] = [0, .3 + .2 * h, .78]
        _sym(P, EPG, EPD, (.22, .23 + .2 * h, .4))
        _sym(P, COUDEG, COUDED, (.38, .14 + .1 * h, .34))
        _sym(P, MAING, MAIND, (.27, .03, .44))
        _sym(P, HANCHEG, HANCHED, (.1, .2 + .14 * h, -.04))
        _sym(P, GENOUG, GENOUD, (.1, .14 + .08 * h, -.3))
        _sym(P, PIEDG, PIEDD, (.1, .06, -.58))
    elif nom == 'salto_prep':
        P[BASSIN] = [0, .45, -.1]
        P[TORSE] = [0, .84, .1]
        P[TETE] = [0, 1.2, .2]
        _sym(P, EPG, EPD, (.25, .82, .08))
        _sym(P, COUDEG, COUDED, (.3, .62, -.15))
        _sym(P, MAING, MAIND, (.28, .5, -.32))
        _sym(P, GENOUG, GENOUD, (.13, .36, .2))
    elif nom == 'salto':
        # groupé, les mains sur les tibias
        P[BASSIN] = [0, .62, -.02]
        P[TORSE] = [0, .98, .14]
        P[TETE] = [0, 1.3, .3]
        _sym(P, EPG, EPD, (.25, .96, .12))
        _sym(P, GENOUG, GENOUD, (.13, .86, .3))
        _sym(P, PIEDG, PIEDD, (.13, .58, .12))
        _sym(P, COUDEG, COUDED, (.3, .82, .3))
        _sym(P, MAING, MAIND, (.16, .76, .36))
    elif nom == 'air_guitar':
        ban = math.sin(u * 9.0)
        for i in range(15):
            if i not in (PIEDG, PIEDD):
                P[i][1] -= abs(ban) * .015
        _sym(P, PIEDG, PIEDD, (.22, .08, .0))
        _sym(P, GENOUG, GENOUD, (.19, .33, .07))
        P[TORSE][2] += .03
        P[TETE] = [0, 1.41 - abs(ban) * .03, .04 + ban * .07]
        P[MAING] = [-.52, 1.0, .26]
        P[COUDEG] = [-.38, .9, .13]
        gr = math.sin(u * 17.0)
        P[MAIND] = [.08, .72 + gr * .06, .2]
        P[COUDED] = [.31, .83, .04]
        if int(u / 2.2) % 3 == 2:                 # le moulin à vent
            a = u * 9.0
            P[MAIND] = [.3 + math.sin(a) * .05, 1.0 + math.cos(a) * .55, .1 + math.sin(a) * .5]
            P[COUDED] = [.3, 1.0 + math.cos(a) * .27, .05 + math.sin(a) * .25]
    elif nom == 'poule':
        fl = math.sin(u * 14.0)
        pk = max(0.0, math.sin(u * 5.0))
        _sym(P, MAING, MAIND, (.12, .95, .08))
        _sym(P, COUDEG, COUDED, (.42 + .1 * fl, .88 + .08 * fl, -.02))
        P[TETE] = [0, 1.41 - pk * .03, .02 + pk * .12]
        P[TORSE][2] += .05
        st = math.sin(u * 5.0)
        P[PIEDG][2] += st * .1
        P[PIEDD][2] -= st * .1
        P[PIEDG][1] += max(0.0, st) * .06
        P[PIEDD][1] += max(0.0, -st) * .06
        _sym(P, GENOUG, GENOUD, (.15, .35, .08))
    elif nom == 'loup':
        P[TORSE] = [0, 1.05, -.02]
        P[TETE] = [0, 1.44, -.1]
        _sym(P, MAING, MAIND, (.04, 1.38, .13))
        _sym(P, COUDEG, COUDED, (.24, 1.18, .12))
    elif nom == 'mains':
        a = math.sin(u * 1.3)
        P[TETE] = [0, 1.41, .07]
        P[MAING] = [-.1 + a * .05, 1.14 + math.sin(u * 2.1) * .03, .36]
        P[MAIND] = [.1 + a * .05, 1.16 - math.sin(u * 2.1) * .03, .37]
        _sym(P, COUDEG, COUDED, (.25, .95, .16))
    elif nom == 'machoire':
        bt = math.sin(t * 8.4)
        for i in range(15):
            if i not in (PIEDG, PIEDD):
                P[i][1] += abs(bt) * .02
        P[TETE][1] += math.sin(t * 7.0) * .012
        P[TETE][2] += .02
        _sym(P, MAING, MAIND, (.2, .66, -.02))
        _sym(P, COUDEG, COUDED, (.3, .8, -.06))
    elif nom == 'tourner':
        _sym(P, MAING, MAIND, (.72, 1.08, 0))
        _sym(P, COUDEG, COUDED, (.48, 1.04, 0))
        P[TETE] = [0, 1.45, -.03]
    elif nom == 'statue':
        P[MAIND] = [.16, 1.95, .05]
        P[COUDED] = [.3, 1.56, .04]
        P[MAING] = [-.07, 1.0, .2]
        P[COUDEG] = [-.3, .84, .08]
        P[TETE] = [0, 1.44, .0]
        P[PIEDD][2] += .14
        P[GENOUD][2] += .08
    elif nom == 'chanter':
        sw = math.sin(u * 1.6) * .04
        P[TORSE][0] += sw
        P[TETE] = [sw * 1.2, 1.44, -.02]
        P[MAIND] = [.03, 1.35, .14]
        P[COUDED] = [.22, 1.12, .16]
        P[MAING] = [-.6, 1.25 + math.sin(u * 1.4) * .08, .2]
        P[COUDEG] = [-.42, 1.08, .1]
    elif nom == 'philo':
        g = math.sin(u * 3.0)
        P[MAIND] = [.25, 1.28 + g * .1, .3]
        P[COUDED] = [.33, 1.0, .16]
        P[MAING] = [-.3, .95 - g * .05, .25]
        P[COUDEG] = [-.36, .8, .1]
        P[TETE][1] += math.sin(u * 2.2) * .015
    elif nom == 'massage':
        m = math.sin(u * 6.0) * .025
        _sym(P, MAING, MAIND, (.2, 1.06 + m, .44))
        _sym(P, COUDEG, COUDED, (.3, .98, .22))
        P[TORSE][2] += .03
        P[TETE] = [0, 1.42, .06]
    elif nom == 'pigeons':
        P[BASSIN] = [0, .36, -.08]
        P[TORSE] = [0, .74, .06]
        P[TETE] = [0, 1.08, .16 + math.sin(u * 1.1) * .02]
        _sym(P, EPG, EPD, (.25, .72, .05))
        _sym(P, HANCHEG, HANCHED, (.12, .34, -.08))
        P[GENOUG] = [-.15, .08, .05]
        P[PIEDG] = [-.15, .08, -.28]
        P[GENOUD] = [.15, .42, .18]
        P[PIEDD] = [.15, .08, .16]
        P[MAIND] = [.12, .4 + math.sin(u * 2.3) * .03, .44]
        P[COUDED] = [.26, .58, .25]
        P[MAING] = [-.18, .48, .14]
        P[COUDEG] = [-.32, .6, .02]
    elif nom == 'applaudir':
        c = abs(math.sin(u * 9.0))
        hop = abs(math.sin(u * 4.5)) * .03
        for i in range(15):
            P[i][1] += hop
        _sym(P, MAING, MAIND, (.04 + .09 * c, 1.06, .3))
        _sym(P, COUDEG, COUDED, (.28, .88, .14))
    elif nom == 'stop':
        sw = math.sin(u * 1.2) * .03
        P[BASSIN][0] += sw
        P[MAIND] = [.64, 1.0, .18]
        P[COUDED] = [.46, .96, .07]
        P[MAING] = [-.28, .72, -.06]
        P[COUDEG] = [-.42, .86, -.06]
        P[TETE][0] += .04
    elif nom == 'reflet':
        P[BASSIN] = [0, .62, -.04]
        P[TORSE] = [0, .92, .3]
        P[TETE] = [math.sin(u * .7) * .03, 1.06, .62]
        _sym(P, EPG, EPD, (.24, .92, .26))
        _sym(P, COUDEG, COUDED, (.3, .7, .42))
        _sym(P, MAING, MAIND, (.22, .5, .55))
        _sym(P, PIEDG, PIEDD, (.14, .08, -.1))
    # ---- poses des PNJ (activites.py) : elles n'utilisent que t (le temps propre du perso)
    elif nom == 'balayer':
        sw = math.sin(t * 2.2 + graine)
        P[TORSE][2] += .1
        P[TETE] = [0, 1.39, .14]
        P[MAIND] = [.1 + sw * .06, .78, .3 + sw * .1]
        P[COUDED] = [.3, .8, .12]
        P[MAING] = [-.02 + sw * .04, 1.06, .22 + sw * .05]
        P[COUDEG] = [-.28, .94, .12]
        P[GENOUG][2] += .05
        P[PIEDG][2] += .12
    elif nom == 'guitare':
        g = math.sin(t * 13.0 + graine)
        P[MAING] = [-.4, .86, .3]
        P[COUDEG] = [-.36, .74, .1]
        P[MAIND] = [.06, .78 + g * .035, .24]
        P[COUDED] = [.3, .86, .05]
        P[TETE] = [math.sin(t * 2.0) * .03, 1.41 - abs(math.sin(t * 4.0)) * .02, .05]
        P[PIEDD][2] += math.sin(t * 4.0) > .6 and .03 or 0.0
    elif nom == 'jongler':
        for side, (m, c) in ((-1, (MAING, COUDEG)), (1, (MAIND, COUDED))):
            ph = t * 6.0 + (0 if side < 0 else math.pi)
            P[m] = [side * (.15 + .04 * math.cos(ph)), .95 + .09 * math.sin(ph), .3]
            P[c] = [side * .3, .8, .12]
        P[TETE] = [0, 1.43, .02]
    elif nom == 'photo':
        P[MAING] = [-.07, 1.2, .3]
        P[MAIND] = [.07, 1.2, .3]
        _sym(P, COUDEG, COUDED, (.27, 1.0, .16))
        P[TETE] = [0, 1.42, .0]
        P[PIEDD][2] -= .1
    elif nom == 'lacets':
        P[BASSIN] = [0, .36, -.1]
        P[TORSE] = [0, .72, .1]
        P[TETE] = [0, 1.04, .22]
        _sym(P, EPG, EPD, (.24, .7, .08))
        _sym(P, HANCHEG, HANCHED, (.12, .34, -.1))
        P[GENOUG] = [-.15, .08, .02]
        P[PIEDG] = [-.15, .08, -.3]
        P[GENOUD] = [.15, .44, .22]
        P[PIEDD] = [.15, .08, .2]
        a = math.sin(t * 7.0) * .02
        P[MAING] = [.08 + a, .14, .3]
        P[MAIND] = [.2 - a, .15, .3]
        P[COUDEG] = [-.12, .4, .24]
        P[COUDED] = [.3, .4, .22]
    elif nom == 'taxi':
        w = math.sin(t * 7.0)
        P[MAIND] = [.38 + w * .06, 1.72, .12]
        P[COUDED] = [.4, 1.36, .06]
        P[MAING] = [-.12, .96, .3]
        P[COUDEG] = [-.32, .86, .1]
        P[TETE] = [.03, 1.43, .03]
    elif nom == 'mendier':
        P[BASSIN] = [0, .16, -.05]
        P[TORSE] = [0, .56, .0]
        P[TETE] = [math.sin(t * .4) * .03, .94, .04]
        _sym(P, EPG, EPD, (.25, .53, -.01))
        _sym(P, HANCHEG, HANCHED, (.12, .15, -.04))
        _sym(P, GENOUG, GENOUD, (.27, .2, .2))
        P[PIEDG] = [.1, .08, .33]
        P[PIEDD] = [-.1, .08, .3]
        P[MAIND] = [.08, .32, .38]
        P[COUDED] = [.26, .3, .18]
        P[MAING] = [-.2, .22, .2]
        P[COUDEG] = [-.32, .34, .06]
    elif nom in ('sdf_mange', 'sdf_piece', 'sdf_doigts'):
        # V31 : le SDF de la route, assis en tailleur sur la ligne du milieu, sa boîte de conserve à la main
        P[BASSIN] = [0, .16, -.05]
        P[TORSE] = [0, .55, .03]
        _sym(P, EPG, EPD, (.25, .52, .01))
        _sym(P, HANCHEG, HANCHED, (.12, .15, -.04))
        _sym(P, GENOUG, GENOUD, (.3, .17, .2))
        P[PIEDG] = [.12, .07, .3]
        P[PIEDD] = [-.12, .07, .27]
        if nom == 'sdf_piece':                       # il regarde la pièce de près, la tourne, la mord
            k = math.sin(t * 2.3)
            P[TETE] = [.0, .9, .1 + .02 * k]
            P[MAIND] = [.03 + .02 * k, .82, .3]
            P[MAING] = [-.05, .8, .29]
            P[COUDED] = [.24, .52, .2]
            P[COUDEG] = [-.25, .5, .18]
        else:                                        # la boîte dans la main gauche, la cuillère fait l'aller-retour
            u = (t * .45 + graine) % 1.0
            k = .5 - .5 * math.cos(2 * math.pi * min(1.0, u / .7)) if u < .7 else 0.0
            P[TETE] = [0, .9 + .03 * k, .1 - .02 * k]
            P[MAING] = [-.06, .4, .3]
            P[COUDEG] = [-.27, .34, .14]
            P[MAIND] = [.03 + .02 * (1 - k), .42 + .44 * k, .32 - .1 * k]
            P[COUDED] = [.26, .36 + .14 * k, .16]
    elif nom == 'adosse':
        # V31 : adossé à un tronc (Zauzeil), un pied contre l'arbre, les bras croisés, il surveille les allées
        r_ = math.sin(t * .35 + graine)
        P[BASSIN] = [0, .6, -.07]
        P[TORSE] = [0, 1.01, -.1]
        P[TETE] = [.06 * r_, 1.39, -.06]
        _sym(P, EPG, EPD, (.27, .98, -.09))
        _sym(P, HANCHEG, HANCHED, (.12, .57, -.07))
        P[GENOUG] = [-.13, .33, .05]
        P[PIEDG] = [-.15, .08, .08]
        P[GENOUD] = [.14, .44, .1]
        P[PIEDD] = [.12, .3, -.15]
        P[COUDEG] = [-.27, .82, .12]
        P[COUDED] = [.27, .8, .12]
        P[MAING] = [.14, .9, .16]
        P[MAIND] = [-.14, .88, .18]
    elif nom == 'comptoir':
        # V31 : la pharmacienne derrière son comptoir, les mains posées dessus
        b = math.sin(t * 1.1 + graine) * .01
        P[TORSE][2] += .04
        P[TETE] = [0, 1.43 + b, .06]
        P[MAING] = [-.2, .96, .34]
        P[MAIND] = [.2, .96, .34]
        P[COUDEG] = [-.3, .82, .16]
        P[COUDED] = [.3, .82, .16]
    elif nom == 'tapoter':
        k = abs(math.sin(t * 5.0))
        P[MAIND] = [.1, .98 - k * .04, .4]
        P[COUDED] = [.3, .9, .2]
        P[MAING] = [-.3, .62, .05]
        P[TORSE][2] += .06
        P[TETE] = [0, 1.4, .1]
    elif nom == 'vendre':
        b = math.sin(t * 2.0) * .02
        P[MAIND] = [.16, 1.02 + b, .4]
        P[COUDED] = [.3, .88, .2]
        P[MAING] = [-.2, .9, .18]
        P[COUDEG] = [-.34, .8, .05]
    elif nom == 'vitrine':
        w = math.sin(u * 5.0)
        P[TETE] = [w * .03, 1.42, .08]
        _sym(P, MAING, MAIND, (.1 + w * .02, 1.38, .13))
        _sym(P, COUDEG, COUDED, (.3, 1.15, .12))
    return P
