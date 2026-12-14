# -*- coding: utf-8 -*-
"""
CHEVEUX V15 (version de près) : de vraies MÈCHES, plus des pavés.
Chaque mèche est un petit tube aplati et effilé qui part du cuir chevelu, suit la forme du crâne dans le sens de la
coiffure (raie, épi, coiffé en arrière...), puis tombe avec la gravité si elle est longue. Racine un peu plus sombre,
pointe un peu plus claire : on voit les mèches se superposer. Repère : celui de la tête (avant ECH_TETE), r = 0,27.
Coiffures : court, meches (raie sur le côté, frange balayée), raie_milieu, gomina, longs, carre, queue, chignon,
boucles, afro, crete (+ chapeaux et chauve gérés dans details.py).
"""
import math
import random
import numpy as np
from formes import dark, mix, rgb

R0 = .27
CASQUE_C = np.array([0.0, .08, -.05])                      # la « calotte » de cheveux de tete_mesh (sous les mèches)
CASQUE_R = np.array([R0 * 1.055, R0 * .86, R0 * 1.04])
CRANE_R = np.array([.2511, .2673, .2565])
NUQUE_C = np.array([0.0, -.07, -.09])                     # le bas de l'arrière du crâne (jusqu'à la nuque)
NUQUE_R = np.array([.235, .15, .2])
NUQUE_STYLES = ('court', 'meches', 'raie_milieu', 'gomina', 'queue', 'chignon')
STYLES = ('court', 'meches', 'raie_milieu', 'gomina', 'longs', 'carre', 'queue', 'chignon', 'boucles', 'afro', 'crete')
NOEUD = np.array([0.0, .35, -.15])                          # le chignon
ATTACHE = np.array([0.0, .03, -.345])                       # l'élastique de la queue de cheval
AFRO_C, AFRO_R = np.array([0.0, .16, -.1]), np.array([.35, .3, .32])


def _n(v):
    v = np.asarray(v, float)
    return v / max(1e-9, float(np.linalg.norm(v)))


NPTS = 7


class Lot:
    """toutes les mèches d'une tête, construites d'un coup (numpy) : 6 fois plus rapide que mèche par mèche."""

    def __init__(self):
        self.P, self.r, self.c, self.pl, self.cen, self.R = [], [], [], [], [], []

    def ajoute(self, pts, r0, r1, col, col2, plat, cen, R):
        P = np.asarray(pts, float)
        if len(P) < 2:
            return
        seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
        s = np.concatenate([[0.0], np.cumsum(seg)])
        if s[-1] < 1e-6:
            return
        u = np.linspace(0, s[-1], NPTS)
        self.P.append(np.stack([np.interp(u, s, P[:, k]) for k in range(3)], 1))
        self.r.append((r0, r1))
        self.c.append((rgb(col), rgb(col2 if col2 is not None else col)))
        self.pl.append(plat)
        self.cen.append(cen)
        self.R.append(R)

    def vider(self, mb, cotes=6):              # V21 : 6 côtés (avant 4 : des mèches en lamelles de papier)
        if not self.P:
            return
        P = np.array(self.P)                                         # (S, n, 3)
        S, n = P.shape[:2]
        T = np.gradient(P, axis=1)
        T /= np.maximum(1e-9, np.linalg.norm(T, axis=2, keepdims=True))
        cen = np.array(self.cen, float)[:, None, :]
        R = np.array(self.R, float)[:, None, :]
        ns = (P - cen) / R ** 2
        Bv = ns - T * np.sum(ns * T, axis=2, keepdims=True)
        lb = np.linalg.norm(Bv, axis=2, keepdims=True)
        Bv = np.where(lb > 1e-6, Bv / np.maximum(lb, 1e-9), np.array([0.0, 0.0, -1.0]))
        Nv = np.cross(Bv, T)
        Nv /= np.maximum(1e-9, np.linalg.norm(Nv, axis=2, keepdims=True))
        r = np.array(self.r, float)
        u = np.linspace(0, 1, n)
        rr = r[:, :1] + (r[:, 1:] - r[:, :1]) * u[None, :] ** 3.5     # large, puis s'affine au bout
        pl = np.array(self.pl, float)[:, None, None, None]
        ang = np.linspace(0, 2 * math.pi, cotes, endpoint=False)
        ca = np.cos(ang)[None, None, :, None]
        sa = np.sin(ang)[None, None, :, None]
        Nq, Bq = Nv[:, :, None, :], Bv[:, :, None, :]
        ring = P[:, :, None, :] + rr[:, :, None, None] * (ca * Nq + pl * sa * Bq)
        nrm = ca * Nq * pl + sa * Bq
        c = np.array(self.c, float)                                  # (S, 2, 3)
        cu = c[:, :1, :] + (c[:, 1:, :] - c[:, :1, :]) * u[None, :, None]
        I, K = np.meshgrid(np.arange(n - 1), np.arange(cotes), indexing='ij')
        I, K = I.ravel(), K.ravel()
        K2 = (K + 1) % cotes
        ii = np.stack([I, I + 1, I + 1, I, I + 1, I], 1).ravel()
        kk = np.stack([K, K, K2, K, K2, K2], 1).ravel()
        V = ring[:, ii, kk].reshape(-1, 3)
        N = nrm[:, ii, kk].reshape(-1, 3)
        Cc = cu[:, ii].reshape(-1, 3)
        kc = np.arange(cotes)                                        # les pointes
        bout = P[:, -1] + T[:, -1] * (r[:, 1:] * 1.5)
        Vb = np.stack([ring[:, -1, kc], np.repeat(bout[:, None], cotes, 1), ring[:, -1, (kc + 1) % cotes]], 2)
        Nb = np.stack([nrm[:, -1, kc], np.repeat(T[:, -1][:, None], cotes, 1), nrm[:, -1, (kc + 1) % cotes]], 2)
        Cb = np.repeat(cu[:, -1][:, None], 3 * cotes, 1)
        mb.add(np.concatenate([V, Vb.reshape(-1, 3)]), np.concatenate([N, Nb.reshape(-1, 3)]),
               np.concatenate([Cc, Cb.reshape(-1, 3)]))
        self.__init__()


def tube(mb, pts, r0, r1, col, col2=None, plat=.55, cotes=4, cen=CASQUE_C, R=CASQUE_R):
    """une mèche : tube effilé (r0 à la racine, r1 au bout), aplati (plat), dégradé de couleur racine -> pointe."""
    if isinstance(mb, Lot):
        mb.ajoute(pts, r0, r1, col, col2, plat, cen, R)
        return
    P = np.asarray(pts, float)
    n = len(P)
    if n < 2:
        return
    T = np.gradient(P, axis=0)
    T /= np.maximum(1e-9, np.linalg.norm(T, axis=1, keepdims=True))
    # la mèche est un RUBAN couché sur la tête : son côté plat regarde vers l'extérieur (normale de la calotte)
    ns = (P - cen) / R ** 2
    Bv = ns - T * np.sum(ns * T, axis=1, keepdims=True)
    lb = np.linalg.norm(Bv, axis=1, keepdims=True)
    Bv = np.where(lb > 1e-6, Bv / np.maximum(lb, 1e-9), np.array([0.0, 0.0, -1.0]))
    Nv = np.cross(Bv, T)
    Nv /= np.maximum(1e-9, np.linalg.norm(Nv, axis=1, keepdims=True))
    u = np.linspace(0, 1, n)
    rr = r0 + (r1 - r0) * u ** 3.5              # la mèche reste large puis s'affine au bout (pas des « dents »)
    ang = np.linspace(0, 2 * math.pi, cotes, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    ring = P[:, None, :] + rr[:, None, None] * (ca[None, :, None] * Nv[:, None, :] + plat * sa[None, :, None] * Bv[:, None, :])
    nrm = ca[None, :, None] * Nv[:, None, :] * plat + sa[None, :, None] * Bv[:, None, :]
    c0 = np.array(rgb(col))
    c1 = np.array(rgb(col2 if col2 is not None else col))
    cu = c0[None, :] + (c1 - c0)[None, :] * u[:, None]
    I, K = np.meshgrid(np.arange(n - 1), np.arange(cotes), indexing='ij')
    I, K = I.ravel(), K.ravel()
    K2 = (K + 1) % cotes
    ii = np.stack([I, I + 1, I + 1, I, I + 1, I], 1).ravel()          # les quads du tube, en 2 triangles
    kk = np.stack([K, K, K2, K, K2, K2], 1).ravel()
    V = ring[ii, kk]
    N = nrm[ii, kk]
    Cc = cu[ii]
    kc = np.arange(cotes)                                              # la pointe (petit capuchon)
    bout = P[-1] + T[-1] * r1 * 1.5
    Vb = np.stack([ring[-1, kc], np.repeat(bout[None], cotes, 0), ring[-1, (kc + 1) % cotes]], 1).reshape(-1, 3)
    Nb = np.stack([nrm[-1, kc], np.repeat(T[-1][None], cotes, 0), nrm[-1, (kc + 1) % cotes]], 1).reshape(-1, 3)
    mb.add(np.concatenate([V, Vb]), np.concatenate([N, Nb]), np.concatenate([Cc, np.repeat(cu[-1][None], 3 * cotes, 0)]))


def _hors(q, colle):
    """repousse le point hors de la calotte (+ colle) et hors du crâne."""
    for cen, rad in ((CASQUE_C, CASQUE_R + colle), (np.zeros(3), CRANE_R + colle + .004)):
        rel = (q - cen) / rad
        s = float(np.linalg.norm(rel))
        if s < 1.0:
            q = cen + rel / max(s, 1e-6) * rad
    return q


def _plaque(q, colle, cen=CASQUE_C, R=CASQUE_R):
    """ramène le point SUR la calotte gonflée (la mèche épouse la tête au lieu de partir tout droit)."""
    rad = R + colle
    rel = (q - cen) / rad
    s = float(np.linalg.norm(rel))
    return cen + rel / max(s, 1e-6) * rad


def chemin(p0, d0, longueur, n=5, colle=.008, grav=0.0, boucle=0.0, ph=0.0, vers=None, y_libre=-1.0, nuque=False):
    """trajet d'une mèche depuis la racine p0 dans la direction d0 : elle épouse le crâne tant qu'elle est au-dessus
    de y_libre, puis tombe librement avec la gravité."""
    pts = [np.asarray(p0, float)]
    p = pts[0]
    d = _n(d0)
    pas = longueur / n
    for i in range(n):
        g = grav * min(1.0, (i + 1) / n * 1.6)
        if vers is not None:                                   # attirée vers un point (queue de cheval, chignon)
            d = _n(d * .5 + _n(vers - p) * .5)
        d = _n(d + np.array([0.0, -1.0, 0.0]) * g)
        q = p + d * pas
        if boucle > 0:                                         # boucles : la mèche tourne sur elle-même
            a = ph + i * 2.1
            q = q + np.array([math.cos(a), 0.0, math.sin(a)]) * boucle
        if q[1] > y_libre:
            q = _plaque(q, colle, NUQUE_C, NUQUE_R) if nuque else _plaque(q, colle)
        q = _hors(q, colle)
        d = _n(q - p)
        pts.append(q)
        p = q
    return pts


def _racines(nb, haut=-.45, rng=None):
    """points sur la calotte (Fibonacci), pas sur le front ni les oreilles."""
    out = []
    ga = math.pi * (3 - math.sqrt(5))
    for i in range(nb):
        yv = 1 - 2 * (i + .5) / nb
        rad = math.sqrt(max(0.0, 1 - yv * yv))
        th = ga * i + (rng.uniform(-.15, .15) if rng else 0)
        dvec = np.array([math.cos(th) * rad, yv, math.sin(th) * rad])
        p = CASQUE_C + dvec * CASQUE_R
        if yv < haut:
            continue
        if p[2] > .1 and p[1] < .16:                           # le front
            continue
        if abs(p[0]) > .21 and -.08 < p[1] < .06 and -.08 < p[2] < .1:   # les oreilles
            continue
        nrm = _n(dvec / CASQUE_R)
        out.append((p, nrm))
    return out


def _tangent(d, nrm):
    d = np.asarray(d, float)
    t = d - nrm * float(np.dot(d, nrm))
    if np.linalg.norm(t) < 1e-6:
        t = np.array([0.0, -1.0, -.3])
    return _n(t)


def _afro(mb, Hc, rb):
    """des centaines de petites bouclettes serrées sur le volume (plus des « boules »)."""
    tons = [Hc, dark(Hc, .88), mix(Hc, '#ffffff', .06), dark(Hc, .94)]
    ga = math.pi * (3 - math.sqrt(5))
    n = 440
    for i in range(n):
        yv = 1 - 2 * (i + .5) / n
        rad = math.sqrt(max(0.0, 1 - yv * yv))
        th = ga * i
        dvec = np.array([math.cos(th) * rad, yv, math.sin(th) * rad])
        p = AFRO_C + dvec * AFRO_R
        q = p * np.array([.935, 1, 1])
        if q[2] > .1 and q[1] < .2:                            # le visage
            continue
        if q[1] < -.12:
            continue
        if abs(q[0]) > .2 and -.1 < q[1] < .06 and -.08 < q[2] < .1:
            continue
        nrm = _n(dvec / AFRO_R)
        mb.ell(tuple(p + nrm * rb.uniform(-.004, .005)), rb.uniform(.015, .021), rb.choice(tons), seg=4, rings=3)


def _crete(mb, Hc, rb):
    """la crête : une rangée de mèches dressées du front à la nuque (les côtés sont rasés : tete_mesh)."""
    tons = [Hc, dark(Hc, .85), mix(Hc, '#ffffff', .15)]
    for k in range(70):
        a = math.radians(-100 + 136 * k / 69)                   # de la nuque (derrière) jusqu'au haut du front
        o = rb.uniform(-.022, .022)
        base = np.array([o, CRANE_R[1] * math.cos(a) * .98, CRANE_R[2] * math.sin(a) * .98 + .0])
        nrm = _n(np.array([o * 2, math.cos(a), math.sin(a)]))
        haut = .05 + .09 * math.sin(math.radians(180 * k / 69)) ** .7 + rb.uniform(-.01, .01)
        pts = [base + nrm * haut * t + np.array([0.0, .01, -.025]) * t * t for t in np.linspace(0, 1, 5)]
        col = rb.choice(tons)
        tube(mb, pts, .016, .004, dark(col, .9), mix(col, '#ffffff', .1), .5, cen=np.zeros(3), R=CRANE_R)


def hd(L, mb):
    """les mèches de la coiffure L['coiffure'] (si elle fait partie des STYLES)."""
    c = L['coiffure']
    Hc = L['cheveux']
    rb = random.Random(sum(ord(ch) for ch in (L.get('haut', '') + L.get('peau', '') + c + Hc)) * 7 + 3)
    if c == 'afro':
        _afro(mb, Hc, rb)
        return
    if c == 'crete':
        lot = Lot()
        _crete(lot, Hc, rb)
        lot.vider(mb)
        return
    mb_final, mb = mb, Lot()
    # V21 : façon animé : des mèches plus épaisses qui se touchent (des « paquets »), couleur plus uniforme
    # (avant : beaucoup de tons différents et des lamelles fines : ça faisait papier déchiqueté)
    tons = [Hc, dark(Hc, .93), mix(Hc, '#ffffff', .05), dark(Hc, .96)]
    pointe = mix(Hc, '#ffffff', .08)
    epais = 2.15 if c in ('longs', 'carre', 'boucles', 'queue') else 1.9

    def meche(pts, r0=.0115, r1=.0028, plat=.5, nuque=False):
        col = rb.choice(tons)
        if nuque:
            tube(mb, pts, r0 * epais, r1 * 1.8, dark(col, .94), mix(col, pointe, .25), plat * .8, cen=NUQUE_C,
                 R=NUQUE_R)
        else:
            tube(mb, pts, r0 * epais, r1 * 1.8, dark(col, .94), mix(col, pointe, .25), plat * .8)

    raie_x = {'meches': .07 * rb.choice((-1, 1)), 'raie_milieu': 0.0, 'longs': rb.choice((0.0, .07, -.07)),
              'carre': rb.choice((0.0, .06))}.get(c)
    couronne = CASQUE_C + np.array([0.0, CASQUE_R[1] * .92, -.06])
    nb = {'court': 170, 'gomina': 150, 'meches': 130, 'raie_milieu': 130, 'longs': 140, 'carre': 140, 'queue': 120,
          'chignon': 120, 'boucles': 110}.get(c, 110)
    for p, nrm in _racines(nb, -.5 if c in ('longs', 'carre', 'boucles') else -.42, rb):
        if c == 'gomina':                                       # plaqué en arrière, brillant
            d = _tangent((0, -.15, -1.0), nrm)
            meche(chemin(p, d, rb.uniform(.13, .2), 6, rb.uniform(.002, .006), .05), .0085, .003, .35)
        elif c == 'court':
            d = _tangent(p - couronne, nrm)
            meche(chemin(p, d, rb.uniform(.06, .095), 5, rb.uniform(.003, .009), .2), .0085, .0025)
        elif c in ('meches', 'raie_milieu', 'longs', 'carre'):
            s = 1.0 if p[0] >= raie_x else -1.0
            if abs(p[0] - raie_x) < .012 and p[1] > .2:
                continue                                        # la raie : on voit le cuir chevelu
            d = _tangent((s * 1.0, -.35, -.2 if p[2] < .05 else .15), nrm)
            if c == 'meches':
                ln, gv = rb.uniform(.07, .1), .3
            elif c == 'raie_milieu':
                ln, gv = rb.uniform(.09, .13), .45
            elif c == 'carre':
                ln, gv = max(.06, (p[1] + .2) * .9 + rb.uniform(.0, .04)), .75
            else:
                ln, gv = rb.uniform(.36, .46) - max(0.0, p[2]) * .4, .85
            yl = -1.0 if c in ('meches', 'raie_milieu') else (-.03 if c == 'longs' else -.08)
            meche(chemin(p, d, ln, 7 if ln > .2 else 5, rb.uniform(.004, .013), gv, y_libre=yl), .0125, .0025)
        elif c == 'queue':
            attache = ATTACHE
            d = _tangent(attache - p, nrm)
            meche(chemin(p, d, float(np.linalg.norm(attache - p)) * 1.15, 5, .004, .0, vers=attache), .011, .006, .45)
        elif c == 'chignon':
            noeud = NOEUD
            d = _tangent(noeud - p, nrm)
            meche(chemin(p, d, float(np.linalg.norm(noeud - p)) * 1.1, 5, .004, .0, vers=noeud), .011, .006, .45)
        elif c == 'boucles':
            d = _tangent((p[0] * 2, -.4, -.3), nrm)
            meche(chemin(p, d, rb.uniform(.1, .15), 7, rb.uniform(.01, .03), .35, boucle=.012, ph=rb.uniform(0, 6),
                         y_libre=-.05), .013, .005, .8)
    # les franges / rideaux devant
    if c in ('court', 'meches', 'carre', 'raie_milieu', 'longs', 'boucles'):
        nbf = {'court': 16, 'meches': 22, 'carre': 24, 'raie_milieu': 12, 'longs': 12, 'boucles': 12}[c]
        for k in range(nbf):
            u = k / (nbf - 1)
            x = -.15 + .3 * u
            if c in ('raie_milieu', 'longs'):                  # rideaux : seulement sur les tempes, jamais devant les yeux
                x = (1 if k % 2 else -1) * (.125 + .05 * (k // 2) / max(1, nbf // 2 - 1))
            p = np.array([x, .2 - .04 * (abs(x) / .15) ** 2, .0])
            p[2] = CRANE_R[2] * math.sqrt(max(0.0, 1 - (x / CRANE_R[0]) ** 2 - (p[1] / CRANE_R[1]) ** 2)) + .01
            if c == 'meches':                                   # balayée vers le côté opposé à la raie
                s = -1.0 if raie_x > 0 else 1.0
                d = (s * .9, -.6, .25)
                ln = .1 - .03 * u
            elif c in ('raie_milieu', 'longs'):                 # rideaux qui encadrent le visage
                s = 1.0 if x >= 0 else -1.0
                d = (s * .25, -1.0, .12)
                ln = .1 + .08 * abs(x) / .15 + (.16 if c == 'longs' else 0.0)
            elif c == 'carre':
                d = (x * .5, -1.0, .35)
                ln = .075
            else:
                d = (x * .8, -.9, .35)
                ln = .05 + rb.uniform(0, .015)
            meche(chemin(p + np.array([0.0, rb.uniform(-.01, .01), 0.0]), d, ln * rb.uniform(.85, 1.1), 5,
                         .012 + .004 * (k % 2), .5 if c != 'court' else .2,
                         boucle=.008 if c == 'boucles' else 0.0, ph=k, y_libre=.13), .011, .0035)
    if c in NUQUE_STYLES:                                       # la nuque : des mèches courtes jusqu'en bas du crâne
        attache = {'queue': ATTACHE, 'chignon': NOEUD}.get(c)
        for k in range(46):
            a = -2.3 + 4.6 * (k % 23) / 22
            yv = -.02 - .1 * (k // 23) - rb.uniform(0, .03)
            q0 = NUQUE_C + np.array([math.sin(a) * NUQUE_R[0], 0.0, -math.cos(a) * NUQUE_R[2]]) * .9
            q0[1] = yv
            q0 = _plaque(q0, .004, NUQUE_C, NUQUE_R)
            if q0[2] > -.12:
                continue
            nrm = _n((q0 - NUQUE_C) / NUQUE_R ** 2)
            if attache is not None:
                d = _tangent(attache - q0, nrm)
                pts = chemin(q0, d, .09, 4, .005, 0.0, nuque=True)
            else:
                d = _tangent((0, -1.0, 0.0) if c != 'gomina' else (0, -1.0, -.3), nrm)
                pts = chemin(q0, d, rb.uniform(.04, .065), 4, rb.uniform(.003, .008), .2, nuque=True)
            meche(pts, .0085, .0025, .5, nuque=True)
    if c in ('court', 'meches', 'raie_milieu', 'gomina'):       # pattes (favoris) devant les oreilles
        for s in (-1, 1):
            for k in range(3):
                p = np.array([s * .25, .085, .045 + .014 * k])
                p = _plaque(p, .006)
                meche(chemin(p, (0, -1.0, .05), .055 + .008 * k, 4, .006, .3), .008, .003)
    if c == 'queue':                                            # la queue de cheval + l'élastique
        attache = ATTACHE
        for k in range(26):
            a = k * 2.399
            o = np.array([math.cos(a) * .022, math.sin(a) * .022, 0.0]) * math.sqrt((k + 1) / 26)
            meche(chemin(attache + o, (0, -.25, -1.0), rb.uniform(.22, .32), 7, .0, .7, boucle=.004, ph=a,
                         y_libre=1.0), .012, .003, .7)
        _elastique(mb_final, attache, L.get('second', '#d9433b'))
    elif c == 'chignon':                                        # le chignon : des mèches enroulées en boule
        for k in range(26):
            a0 = k * .9
            hy = (k / 25 - .5) * .07
            rr = .065 * math.sqrt(max(.15, 1 - (hy / .05) ** 2))
            pts = [NOEUD + np.array([math.cos(a0 + t) * rr, hy + .008 * math.sin(t * 2), math.sin(a0 + t) * rr])
                   for t in np.linspace(0, 4.2, 8)]
            col = rb.choice(tons)
            tube(mb, pts, .02, .01, dark(col, .9), mix(col, pointe, .25), .5, cen=NOEUD, R=np.array([.07, .05, .07]))
    elif c == 'longs':                                          # les longueurs dans le dos
        for k in range(30):
            x = -.19 + .38 * k / 29
            p = _plaque(np.array([x, -.02, -.4]), .012)
            meche(chemin(p, (x * .3, -1.0, -.1), rb.uniform(.3, .42), 7, .012, .9, y_libre=-.06), .014, .003, .6)

    mb.vider(mb_final)


def _elastique(mb, pos, col):
    import formes as F
    mb.torus(tuple(pos), .022, .008, col, seg=10, sides=4, M=F.rot_x(80))
