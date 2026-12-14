# -*- coding: utf-8 -*-
"""
DÉTAILS DE PRÈS (V14) : la version « haute définition » des persos, montrée seulement à moins de LOD_DIST mètres
(persos.py) : vraies mains à 5 doigts (phalanges, jointures, ongles, tendons, bagues, vernis), avant-bras (veines,
os du poignet, montre, bracelets), tatouages, oreilles creusées (hélix, conque, lobe, tragus, boucles, écouteurs),
plis du visage, taches de rousseur, rides, piercing, CHEVEUX mèche par mèche (frange, nuque, boucles afro, chignon,
queue de cheval, crête, cheveux plaqués, mailles du bonnet, coutures de casquette), coutures, ourlets, passants,
poches arrière, braguette, fermeture éclair, colliers, sac banane, lacets avec œillets, languette, semelle crantée.

ANTI-CLIPPING : chaque détail du torse est posé sur la VRAIE surface du modèle (Surface : on cherche les sommets du
maillage autour du point) ; ceux des membres suivent le rayon exact du membre ; ceux de la tête suivent les
ellipsoïdes du crâne, des oreilles et de la coiffure. Rien ne flotte, rien ne s'enfonce, rien ne se superpose à plat.
Repères : membre = origine à l'articulation du haut, le membre descend vers +y ; torse = origine au bassin, +y en haut,
+z devant ; tête = avant la mise à l'échelle ECH_TETE (et x * .935 pour les cheveux, comme persos.tete_mesh).
"""
import math
import random
import numpy as np
import formes as F
from formes import MB, dark, mix

LONGUES = ('manteau', 'sweat', 'costume', 'cuir', 'cardigan', 'jogging', 'carreaux', 'pull',
           'doudoune', 'bomber', 'veste_jean')
TETE_R = np.array([.2511, .2673, .2565])           # le crâne (r * (.93, .99, .95))
OREILLE_X, OREILLE_R = .2457, (.032, .062, .045)


def _longues(L):
    return (L.get('manches') == 'longues' and L.get('tenue') != 'maillot') or L.get('tenue') in LONGUES


def _rng(L, sel=0):
    s = sum(ord(c) for c in (L.get('haut', '') + L.get('peau', '') + L.get('coiffure', '') + L.get('bas', '')))
    return random.Random(s * 7919 + int(L.get('large', 1) * 1000) + sel * 104729 + int(L.get('graine', 0)))


def _lum(c):
    r, g, b = F.rgb(c)[:3]
    return r + g + b


def _base(u, v):
    """matrice dont les colonnes sont (côté, normale, sens) : pour orienter une mèche."""
    u = np.asarray(u, float)
    v = np.asarray(v, float)
    u = u / max(1e-9, np.linalg.norm(u))
    v = v - u * float(np.dot(u, v))
    v = v / max(1e-9, np.linalg.norm(v))
    s = np.cross(u, v)
    return np.column_stack([s, u, v])


class Surface:
    """la surface réelle d'un maillage : pour poser les détails dessus (ni dans le vide, ni dedans)."""

    def __init__(self, mb):
        V = mb.arrays()[0] if mb.V else np.zeros((0, 3))
        self.V = np.asarray(V, float)

    def _sel(self, ax, a, bx, b, r):
        V = self.V
        m = (np.abs(V[:, ax] - a) < r) & (np.abs(V[:, bx] - b) < r)
        while not m.any() and r < .2:
            r *= 1.8
            m = (np.abs(V[:, ax] - a) < r) & (np.abs(V[:, bx] - b) < r)
        return V[m]

    def avant(self, x, y, r=.02):
        S = self._sel(0, x, 1, y, r)
        return float(S[:, 2].max()) if len(S) else .2

    def arriere(self, x, y, r=.02):
        S = self._sel(0, x, 1, y, r)
        return float(S[:, 2].min()) if len(S) else -.2

    def cote(self, y, z, s, r=.025):
        S = self._sel(1, y, 2, z, r)
        if not len(S):
            return s * .27
        return float(S[:, 0].max()) if s > 0 else float(S[:, 0].min())

    def dessus(self, x, z, r=.02):
        S = self._sel(0, x, 2, z, r)
        return float(S[:, 1].max()) if len(S) else .56


def _ligne(mb, pts, rr, col):
    for a, b in zip(pts[:-1], pts[1:]):
        mb.capsule(a, b, rr, col, seg=4, rings=2)


# ---------------------------------------------------------------------------------------------- mains et bras
def tube(mb, pts, rs, col, seg=8, sub=3):
    """V21 : un tube lisse et effilé le long d'une courbe (un doigt d'un seul tenant, bouts arrondis) : pas de
    jointures visibles, pas de traits d'encre entre les phalanges."""
    P = np.asarray(pts, dtype=np.float64)
    R = np.asarray(rs, dtype=np.float64)
    if len(P) > 2 and sub > 1:                                     # lissage (Catmull-Rom)
        Q, RR = [], []
        Pe = np.vstack([P[0] * 2 - P[1], P, P[-1] * 2 - P[-2]])
        for i in range(len(P) - 1):
            p0, p1, p2, p3 = Pe[i], Pe[i + 1], Pe[i + 2], Pe[i + 3]
            for s_ in range(sub):
                t = s_ / sub
                Q.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t +
                               (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
                RR.append(R[i] + (R[i + 1] - R[i]) * t)
        Q.append(P[-1])
        RR.append(R[-1])
        P, R = np.array(Q), np.array(RR)
    T = np.gradient(P, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    ref = np.array([1.0, 0, 0]) if abs(T[0][0]) < .9 else np.array([0, 0, 1.0])
    Nn = [np.cross(T[0], ref)]
    Nn[0] /= np.linalg.norm(Nn[0])
    for i in range(1, len(P)):                                     # repères qui suivent la courbe sans tourner
        n = Nn[-1] - T[i] * np.dot(Nn[-1], T[i])
        Nn.append(n / max(np.linalg.norm(n), 1e-9))
    Nn = np.array(Nn)
    B = np.cross(T, Nn)
    a = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    ca, sa = np.cos(a), np.sin(a)
    D = ca[None, :, None] * Nn[:, None, :] + sa[None, :, None] * B[:, None, :]       # (n, seg, 3)
    V = P[:, None, :] + R[:, None, None] * D
    vs, ns = [], []
    for i in range(len(P) - 1):
        for k in range(seg):
            k2 = (k + 1) % seg
            for (ii, kk) in ((i, k), (i + 1, k), (i + 1, k2), (i, k), (i + 1, k2), (i, k2)):
                vs.append(V[ii, kk])
                ns.append(D[ii, kk])
    for bout, sens in ((len(P) - 1, 1.0), (0, -1.0)):             # bouts arrondis (demi-sphères)
        c, r, t_, d_ = P[bout], R[bout], T[bout] * sens, D[bout]
        anneaux = [d_]
        for ph in (.55, 1.05, 1.4):
            anneaux.append(d_ * math.cos(ph) + t_ * math.sin(ph))
        pole = t_
        for j in range(len(anneaux)):
            a0 = anneaux[j]
            a1 = anneaux[j + 1] if j + 1 < len(anneaux) else None
            for k in range(seg):
                k2 = (k + 1) % seg
                if a1 is None:
                    tri = (a0[k], pole, a0[k2]) if sens > 0 else (a0[k], a0[k2], pole)
                else:
                    tri = ((a0[k], a1[k], a1[k2]), (a0[k], a1[k2], a0[k2]))
                    if sens < 0:
                        tri = ((a0[k], a1[k2], a1[k]), (a0[k], a0[k2], a1[k2]))
                    for tt in tri:
                        for dd in tt:
                            vs.append(c + r * dd)
                            ns.append(dd)
                    continue
                for dd in tri:
                    vs.append(c + r * dd)
                    ns.append(dd)
    mb.add(np.array(vs), np.array(ns), col)
    return mb


def _ongle(mb, L, P, pos, taille):
    """V21 : ongle discret (façon animé) ; bien visible seulement avec du vernis."""
    if 'vernis' in L['acc']:
        mb.ell(pos, taille, L.get('vernis_col', '#c2185b'), seg=6, rings=3)
    else:
        mb.ell(pos, (taille[0] * .8, taille[1] * .85, taille[2] * .85), mix(P, '#ffffff', .16), seg=6, rings=3)


def main(L, LA, droite):
    """main détaillée dans le repère de l'avant-bras (poignet en y = LA). La paume regarde le corps
    (vers -x pour la main droite, +x pour la gauche), le pouce est devant (-z).
    V21 : style animé : paume douce, doigts lisses et rapprochés, légèrement repliés, pas de tendons ni de
    jointures (avant : des « griffes de squelette »)."""
    mb = MB()
    P = L['peau']
    ps = -1.0 if droite else 1.0                 # côté paume
    mb.ell((0, LA + .008, 0), (.021, .02, .026), P, seg=10, rings=6)                        # poignet
    mb.ell((0, LA + .048, 0), (.0165, .046, .0375), P, seg=14, rings=8)                      # paume (douce)
    mb.ell((ps * .005, LA + .05, .002), (.013, .036, .03), P, seg=10, rings=5)               # creux de la paume
    mb.ell((ps * .007, LA + .03, -.021), (.0135, .023, .016), P, seg=8, rings=5)             # éminence du pouce
    longs = (.8, .86, .82, .68)
    zs = (-.0222, -.0074, .0074, .0218)
    courbe = ((14, 20, 14), (17, 24, 16), (20, 27, 17), (23, 30, 18))
    rb = _rng(L, 3 + int(droite))
    doigt_bague = rb.choice((1, 2, 3)) if 'bagues' in L['acc'] and rb.random() < .8 else -1
    for k in range(4):
        z = zs[k] * (1.0 - .04 * (k == 3))
        r = (.0112, .0114, .011, .0098)[k]
        x, y, a = 0.0, LA + .082, 0.0
        pts = [(x, y - .008, z)]
        pts.append((x, y, z))
        for ln in (.036, .023, .018):
            a += math.radians(courbe[k][len(pts) - 2])
            x += ps * math.sin(a) * ln * longs[k]
            y += math.cos(a) * ln * longs[k]
            pts.append((x, y, z))
        tube(mb, pts, [r * 1.04, r * 1.02, r, r * .94, r * .84], P, seg=8)
        tx, ty, _ = pts[-1]
        aa = math.radians(sum(courbe[k]))
        nx, ny = -ps * math.cos(aa), math.sin(aa)
        _ongle(mb, L, P, (tx + nx * r * .45 - ps * math.sin(aa) * .003, ty + ny * r * .45 - math.cos(aa) * .003, z),
               (r * .36, r * .62, r * .6))
        if k == doigt_bague:
            (x0, y0, _), (x1, y1, _) = pts[1], pts[2]
            cx, cy = x0 + (x1 - x0) * .5, y0 + (y1 - y0) * .5
            mb.torus((cx, cy, z), r + .0012, .0022, L.get('bague_col', '#f2c94c'), seg=10, sides=4)
    tube(mb, [(ps * .006, LA + .018, -.018), (ps * .012, LA + .036, -.03), (ps * .017, LA + .052, -.034),
              (ps * .022, LA + .064, -.031)], [.0132, .0128, .0118, .0104], P, seg=8)                  # pouce
    _ongle(mb, L, P, (ps * .016, LA + .064, -.036), (.0044, .0068, .0062))
    return mb


PRISE_R = .02          # V15 : rayon du « trou » de la main qui tient quelque chose
PRISE_Y = .058         # hauteur du centre de la prise au-dessus du poignet (repère de l'avant-bras)


def centre_prise(droite, r=PRISE_R):
    """(x, y - LA) du centre de l'objet tenu, dans le repère de l'avant-bras : contre la paume."""
    ps = -1.0 if droite else 1.0
    return ps * (.012 + r), PRISE_Y


def main_prise(L, LA, droite):
    """V15 : la main qui TIENT un objet : les doigts s'enroulent autour (axe de l'objet = axe z de l'avant-bras,
    côté paume), le pouce passe de l'autre côté. Même repère que main(). V21 : même style animé que main()."""
    mb = MB()
    P = L['peau']
    ps = -1.0 if droite else 1.0
    cx, cy0 = centre_prise(droite)
    cy = LA + cy0
    mb.ell((0, LA + .008, 0), (.021, .02, .026), P, seg=10, rings=6)                        # poignet
    mb.ell((-ps * .002, LA + .047, 0), (.0155, .046, .037), P, seg=14, rings=8)              # paume (dos de main)
    mb.ell((ps * .006, LA + .03, -.022), (.014, .025, .016), P, seg=8, rings=5)              # éminence du pouce
    zs = (-.0236, -.0079, .0079, .023)
    R = PRISE_R + .0098
    rb = _rng(L, 3 + int(droite))
    doigt_bague = rb.choice((1, 2, 3)) if 'bagues' in L['acc'] and rb.random() < .8 else -1
    for k in range(4):
        z = zs[k]
        r = (.0112, .0114, .011, .0098)[k]
        kx, ky = 0.0, LA + .082                                                               # jointure (articulation)
        a0 = math.atan2(ky - cy, kx - cx)
        lng = (.08 if k < 3 else .063) * (1.0 if k != 1 else 1.05)
        da = lng / R
        sens = -ps                                                                            # on s'enroule côté paume
        pts = [(kx, ky - .008, z), (kx, ky, z)]
        for j in range(1, 5):
            a = a0 + sens * da * j / 4
            pts.append((cx + math.cos(a) * R, cy + math.sin(a) * R, z))
        tube(mb, pts, [r * 1.04, r * 1.03, r * 1.01, r, r * .95, r * .86], P, seg=8)
        tx, ty, _ = pts[-1]
        _ongle(mb, L, P, (tx + (tx - cx) / R * r * .45, ty + (ty - cy) / R * r * .45, z), (r * .5, r * .5, r * .62))
        if k == doigt_bague:
            mb.torus((pts[2][0], pts[2][1], z), r + .0012, .0022, L.get('bague_col', '#f2c94c'), seg=10, sides=4)
    # le pouce : part du talon de la main, passe devant l'objet (côté -z) et appuie de l'autre côté
    b0 = (ps * .008, LA + .02, -.024)
    mid = (cx * .6, cy - .006, -.038)
    tip = (cx + ps * R * .25, cy + R * .45, -.036)
    tube(mb, [b0, ((b0[0] + mid[0]) / 2, (b0[1] + mid[1]) / 2, -.033), mid, tip], [.0128, .0124, .0114, .0098], P,
         seg=8)
    _ongle(mb, L, P, (tip[0], tip[1] + .004, tip[2] - .005), (.006, .0068, .0038))
    return mb


def _rayon_avb(L, y, LAV):
    import persos as PS
    return float(PS.rayon_membre(L, 'avb', y))           # V21 : le même profil que le modèle


def avant_bras_acc(L, LAV, droite):
    """poignet et avant-bras : montre (gauche), bracelets (droite), veines, os du poignet."""
    mb = MB()
    P = L['peau']
    a = L['acc']
    ps = -1.0 if droite else 1.0
    if not _longues(L):
        for (y0, y1, z) in ((.3, .85, -.008), (.45, .9, .012)):                                # veines
            r0, r1 = _rayon_avb(L, LAV * y0, LAV), _rayon_avb(L, LAV * y1, LAV)
            _ligne(mb, [(ps * r0 * .97, LAV * y0, z), (ps * r1 * .97, LAV * y1, z * 1.3)], .0026,
                   mix(P, '#6a7aa8', .16))
        rw = _rayon_avb(L, LAV * .97, LAV)
        mb.ell((-ps * rw * .62, LAV * .97, .02), .0072, P, seg=6, rings=3)                    # os du poignet
    if 'montre' in a and not droite:
        y = LAV * .91
        rr = _rayon_avb(L, y, LAV) + .0035
        mb.torus((0, y, 0), rr, .0045, L.get('montre_col', '#2a2a36'), seg=14, sides=4)
        mb.cyl((-ps * (rr + .001), y, 0), .016, .008, L.get('montre_metal', '#c9c6dc'), M=F.rot_z(90), seg=12)
        mb.cyl((-ps * (rr + .0085), y, 0), .012, .002, '#1a1a24', M=F.rot_z(90), seg=12)
    if 'bracelets' in a and droite:
        for k, c in enumerate(L.get('bracelets_cols', ['#f2c94c', '#d9433b'])):
            y = LAV * (.86 + k * .035)
            mb.torus((0, y, 0), _rayon_avb(L, y, LAV) + .0045, .0028 + .0012 * (k % 2), c, seg=12, sides=4)
    return mb


def tatouage(L, LB, droite):
    """tatouage sur l'extérieur du bras (manches courtes seulement) : un motif original à l'encre."""
    mb = MB()
    if 'tatouage' not in L['acc'] or _longues(L):
        return mb
    s = 1.0 if droite else -1.0
    rb = _rng(L, 11)
    motif = rb.choice(['etoile', 'vague', 'coeur', 'lignes'])
    y0 = LB * .3
    ep = L.get('membres', 1.0)
    rr = .06 * ep + (.055 * ep - .06 * ep) * (y0 / (LB * .45)) + .0006

    def pt(dy, dz):
        ang = dz / rr
        return (s * rr * math.cos(ang), y0 + dy, rr * math.sin(ang))
    encre = '#2a3048'
    if motif == 'etoile':
        pts = [pt(.026 * math.cos(k * math.pi * 4 / 5 + math.pi / 2), .026 * math.sin(k * math.pi * 4 / 5 + math.pi / 2))
               for k in range(6)]
        _ligne(mb, pts, .0022, encre)
    elif motif == 'vague':
        _ligne(mb, [pt(.007 * math.sin(k * .9), -.03 + k * .009) for k in range(8)], .0023, encre)
        _ligne(mb, [pt(.011 + .007 * math.sin(k * .9), -.026 + k * .009) for k in range(7)], .0018, '#3a6aa8')
    elif motif == 'coeur':
        pts = [pt(.014 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t)) / 16,
                  .014 * math.sin(t) ** 3) for t in np.linspace(0, 2 * math.pi, 14)]
        _ligne(mb, pts, .0022, '#a8243a')
    else:
        for k in range(3):
            _ligne(mb, [pt(-.018 + k * .016, -.026), pt(-.018 + k * .016, .026)], .0026, encre)
    return mb


# ---------------------------------------------------------------------------------------------- tête
def _sur_crane(x, y, dz=.0015):
    """z de la surface du crâne en (x, y) (devant)."""
    k = 1 - (x / TETE_R[0]) ** 2 - (y / TETE_R[1]) ** 2
    return float(TETE_R[2] * math.sqrt(max(0.0, k)) + dz)


def _hors_tete(q, marge=1.03):
    return float(np.sum((np.asarray(q) / TETE_R) ** 2)) > marge


def _pts_ellipsoide(cen, R, n):
    out = []
    ga = math.pi * (3 - math.sqrt(5))
    for i in range(n):
        yv = 1 - 2 * (i + .5) / n
        rad = math.sqrt(max(0.0, 1 - yv * yv))
        th = ga * i
        d = np.array([math.cos(th) * rad, yv, math.sin(th) * rad])
        p = np.array(cen, float) + d * np.array(R)
        nrm = d / np.array(R)
        out.append((p, nrm / np.linalg.norm(nrm)))
    return out


def _cheveux(L, mb):
    """les mèches, posées sur la coiffure de base (mêmes ellipsoïdes que tete_mesh)."""
    c = L['coiffure']
    import cheveux
    if c in cheveux.STYLES:                       # V15 : de vraies mèches (cheveux.py)
        cheveux.hd(L, mb)
        return
    Hc = L['cheveux']
    P = L['peau']
    rb = _rng(L, 5)
    tons = [Hc, dark(Hc, .8), mix(Hc, '#ffffff', .15), dark(Hc, .9)]
    r = .27

    def visible(p, visage=True):
        q = p * np.array([.935, 1, 1])
        if not _hors_tete(q, 1.02):
            return False
        if visage and q[2] > .12 and q[1] < .17:
            return False
        if abs(q[0]) > .19 and -.1 < q[1] < .08 and -.09 < q[2] < .08:       # les oreilles
            return False
        return True

    def meche(p, n, sens, w, th, ln, col):
        sens = np.asarray(sens, float)
        t = sens - n * float(np.dot(sens, n))
        if np.linalg.norm(t) < 1e-6:
            t = np.array([0.0, 0.0, -1.0])
        mb.ell(tuple(p + n * th * .25), (w, th, ln), col, M=_base(n, t), seg=6, rings=3)

    if c in ('court', 'meches', 'chignon', 'queue', 'gomina'):
        cen = (0, .08, -.05) if c != 'gomina' else (0, .1, -.05)
        R = (r * 1.055, r * .86, r * 1.04) if c != 'gomina' else (r * 1.05, r * .82, r * 1.04)
        couronne = np.array([0, cen[1] + R[1], cen[2] - .04])
        for p, n in _pts_ellipsoide(cen, R, 150 if c != 'gomina' else 120):
            if p[1] < cen[1] - R[1] * .55 or not visible(p):
                continue
            if c == 'gomina':
                meche(p, n, (0, -.25, -1.0), .012, .006, .05, rb.choice(tons[:3]))
            else:
                d = p - couronne
                if c == 'meches' and abs(p[0]) > .15:
                    d = np.array([0, -1.0, 0])
                meche(p, n, d, .021, .011, .046 if c == 'court' else .056, rb.choice(tons))
        fc = np.array([0, .2, .14]) if c != 'gomina' else np.array([0, .22, .1])
        fR = (.17, .065, .095)
        for k in range(9):                                                                  # la frange
            x = -.13 + k * .0325
            u = x / fR[0]
            zf = fR[2] * math.sqrt(max(0.0, 1 - u * u)) * .92
            p = fc + np.array([x, -.035, zf])
            n = np.array([u * .6, -.3, .75])
            n = n / np.linalg.norm(n)
            meche(p, n, (rb.uniform(-.2, .2), -1.0, .35) if c != 'gomina' else (0, .3, -1), .02, .01, .045,
                  rb.choice(tons))
        if c == 'meches':
            for s in (-1, 1):
                for k in range(6):
                    p = np.array([s * .29, -.06 - k * .025, -.09 + k * .03])
                    n = np.array([s * 1.0, 0, .1])
                    meche(p, n / np.linalg.norm(n), (0, -1, -.15), .022, .011, .07, rb.choice(tons))
        elif c == 'chignon':
            for k, (ang, rr) in enumerate(((20, .095), (-35, .1), (70, .085))):
                mb.torus((0, .3, -.09), rr, .016, tons[k % 3], M=F.rot_x(ang), seg=14, sides=5)
        elif c == 'queue':
            for k in range(10):
                a = k * 2 * math.pi / 10
                ox, oz = math.cos(a) * .056, math.sin(a) * .056
                _ligne(mb, [(ox * .6, .1, -.3 + oz * .6), (ox, -.02, -.31 + oz), (ox * .5, -.17, -.31 + oz * .5)],
                       .016, rb.choice(tons))
    elif c == 'raie_milieu':
        cen, R = (0, .08, -.05), (r * 1.06, r * .88, r * 1.05)
        for p, n in _pts_ellipsoide(cen, R, 170):                       # chaque mèche part de la raie, vers le côté
            if p[1] < cen[1] - R[1] * .5 or not visible(p, visage=False):
                continue
            if p[2] > .1 and p[1] < .12:
                continue
            s = 1.0 if p[0] >= 0 else -1.0
            if abs(p[0]) < .012 and p[1] > .2:
                continue                                                # la raie : on voit le cuir chevelu
            meche(p, n, (s * .9, -.55, -.25 if p[2] < .05 else .1), .02, .011, .058, rb.choice(tons))
        for s in (-1, 1):                                               # les deux rideaux sur le front
            for k in range(7):
                t = k / 6.0
                x = s * (.02 + .17 * t)
                y = .2 - .14 * t * t
                z = _sur_crane(x * .935, y, .02) if abs(x) < .2 else .12
                p = np.array([x, y, z])
                n = np.array([s * .35, .2, .9])
                meche(p, n / np.linalg.norm(n), (s * .8, -1.0, .15), .022, .011, .07 - .02 * t, rb.choice(tons))
        mb.box((0, .258, .02), (.006, .003, .24), mix(P, Hc, .3))
    elif c == 'afro':
        for p, n in _pts_ellipsoide((0, .16, -.1), (.36, .31, .33), 140):
            if visible(p):
                mb.ell(tuple(p + n * .012), rb.uniform(.026, .036), rb.choice(tons), seg=6, rings=4)
    elif c == 'crete':
        for k in range(5):
            a = math.radians(-50 + k * 32)
            base = np.array([0, .25 * math.cos(a) + .02, .25 * math.sin(a) - .02])
            up = np.array([0, math.cos(a), math.sin(a)])
            for s in (-1, 1):
                _ligne(mb, [tuple(base + up * .03 + np.array([s * .022, 0, 0])), tuple(base + up * .09)], .008,
                       rb.choice(tons))
        for p, n in _pts_ellipsoide((0, .06, -.04), (r * 1.02, r * .8, r * 1.02), 70):
            if p[1] > -.02 and visible(p) and abs(p[0]) > .05:
                mb.ell(tuple(p + n * .002), .006, dark(P, .7), seg=4, rings=2)                   # côtés rasés
    elif c in ('bonnet', 'casquette', 'casquette_inv', 'gapette', 'kepi', 'chauve'):
        if c == 'bonnet':
            bc = L.get('bonnet_col', L['second'])
            for k in range(28):                                                                  # mailles côtelées
                a = k * 2 * math.pi / 28
                pts = []
                for yy in (.22, .29, .36, .41):                      # V15 : le bonnet remonte (on voit les sourcils)
                    ry = (yy - .19) / .24
                    rad = math.sqrt(max(0.0, 1 - ry * ry))
                    pts.append((math.cos(a) * .292 * rad, yy, -.02 + math.sin(a) * .292 * rad))
                _ligne(mb, pts, .0065, dark(bc, .85))
            for k in range(24):
                a = k * 2 * math.pi / 24
                mb.box((math.cos(a) * .315, .17, -.015 + math.sin(a) * .315), (.012, .09, .012), dark(bc, .7),
                       M=F.rot_y(-math.degrees(a)))
        elif c in ('casquette', 'casquette_inv'):
            cc = L.get('casquette_col', L['second'])
            for k in range(6):                                                                   # coutures
                a = k * math.pi / 3
                pts = []
                for t in np.linspace(.05, 1.0, 5):
                    ang = t * math.pi / 2
                    pts.append((math.cos(a) * .287 * math.sin(ang), .11 + .201 * math.cos(ang),
                                -.01 + math.sin(a) * .287 * math.sin(ang)))
                _ligne(mb, pts, .004, dark(cc, .72))
            zb = -.287 if c == 'casquette' else .287
            mb.rbox((0, .1, zb), (.11, .05, .02), .008, dark(cc, .8))                            # réglage
            mb.box((0, .1, zb * 1.03), (.03, .02, .01), '#c9c6dc')
        if c != 'chauve':
            # (V30b : posées SUR le crâne, plus en l'air derrière les oreilles)
            for p, n in _pts_ellipsoide((0, .03, -.04), (r * .995, r * .84, r * .995), 120):
                if not (-.11 < p[1] < .06) or p[2] > .1 or not visible(p):
                    continue
                meche(p, n, (0, -1, -.2), .018, .009, .036, rb.choice(tons))                   # nuque, tempes
        else:
            mb.ell((0, .262, .01), (.07, .006, .055), mix(P, '#ffffff', .28), seg=8, rings=3)   # reflet du crâne


def tete(L, r=.27):
    """oreilles, plis du visage, taches, rides, bijoux, écouteurs, piercing et les CHEVEUX mèche par mèche.
    Même repère que tete_mesh avant ECH_TETE."""
    a = L['acc']
    P = L['peau']
    vis = MB()
    for s in (-1, 1):
        ox = OREILLE_X
        vis.ell((s * (ox + OREILLE_R[0] - .002), -.005, -.004), (.0045, .034, .022), dark(P, .7), seg=8, rings=5)
        pts = [(s * (ox + .018), math.sin(g) * OREILLE_R[1] * .93 - .005, -.01 - math.cos(g) * OREILLE_R[2] * .93)
               for g in np.linspace(math.radians(80), math.radians(300), 7)]
        _ligne(vis, pts, .0068, P)                                                                  # hélix
        vis.ell((s * (ox + .004), -.064, -.012), (.012, .014, .012), P, seg=6, rings=4)            # lobe
        vis.ell((s * (ox + OREILLE_R[0] - .004), -.006, .026), (.006, .009, .007), dark(P, .9), seg=5, rings=3)
        if 'boucles' in a:
            vis.torus((s * (ox + .004), -.086, -.012), .013, .0024, L.get('boucles_col', '#f2c94c'), M=F.rot_z(90),
                      seg=10, sides=4)
        if 'ecouteurs' in a:
            vis.ell((s * (ox + OREILLE_R[0] + .006), -.006, .016), .011, '#f4f2f8', seg=8, rings=5)
            _ligne(vis, [(s * (ox + OREILLE_R[0] + .008), -.012, .02), (s * (ox + OREILLE_R[0] + .009), -.04, .024)],
                   .0045, '#f4f2f8')
    pli = dark(P, .9)
    if _lum(L['cheveux']) > 2.3:                       # plis nez-bouche : seulement les âgés (visages d'animé nets)
        for s in (-1, 1):
            _ligne(vis, [(s * (.032 + .012 * t), -.045 - .055 * t, _sur_crane(s * (.032 + .012 * t), -.045 - .055 * t, .002))
                         for t in (0, .5, 1)], .0026, pli)
    rb = _rng(L, 9)
    if 'taches' in a:
        for _ in range(16):
            x = rb.choice((-1, 1)) * rb.uniform(.03, .12)
            y = rb.uniform(-.06, .0)
            vis.ell((x, y, _sur_crane(x, y, .001)), .0042, mix(P, '#8a4a2a', .35), seg=4, rings=2)
    if 'grain' in a:
        x, y = rb.choice((-1, 1)) * rb.uniform(.05, .1), rb.uniform(-.1, -.04)
        vis.ell((x, y, _sur_crane(x, y, .001)), .005, '#4a2a22', seg=5, rings=3)
    if _lum(L['cheveux']) > 2.3:                                                                  # rides
        for k in range(3):
            y = .135 + k * .022
            _ligne(vis, [(x, y, _sur_crane(x, y, .0015)) for x in (-.09, -.03, .03, .09)], .0022, dark(P, .88))
        for s in (-1, 1):
            for k in range(2):
                x0, y0, x1, y1 = s * .135, .03 - k * .02, s * .158, .04 - k * .028
                _ligne(vis, [(x0, y0, _sur_crane(x0, y0, .0015)), (x1, y1, _sur_crane(x1, y1, .0015))], .002,
                       dark(P, .86))
    if 'piercing' in a and L.get('nez', True):
        s = rb.choice((-1, 1))
        vis.torus((s * .02, -.046, .266), .008, .0016, '#d0d0dc', M=F.rot_z(90), seg=10, sides=4)
    import visage as VS                        # V30 : plis, taches, piercing... suivent la peau qui bouge
    VS.taguer(vis, 0, 'tache', L.get('sexe', 'M'))
    ch = MB()
    _cheveux(L, ch)
    for v in ch.V:
        v[:, 0] *= .935
    vis.merge(ch)
    for v in vis.V:
        v *= .63
        v[:, 1] += .005
    return vis


# ---------------------------------------------------------------------------------------------- torse
def torse(L, mob=None):
    """coutures, ourlets, passants, poches arrière, braguette, fermeture éclair, fils des boutons, colliers, banane.
    Construit sur le torse « brut » (avant remodelage), puis remodelé exactement comme lui : chaque détail reste
    collé à sa couture, son bouton, sa poche."""
    import persos as PS
    mb = MB()
    loc = PS.mob_vide() if mob is not None else None      # V28 : ce qui pend (cordons) suit son propre os
    base = PS._torse_brut(L)
    banane_base(L, base)
    S = Surface(base)
    lw = L['large']
    H, B, Sc = L['haut'], L['bas'], L['second']
    t = L['tenue']
    a = L['acc']
    haut = H if t != 'gilet' else Sc
    cH, cB = dark(haut, .76), dark(B, .72)
    robe = t in ('robe', 'robe_soiree')
    couvre = PS.haut_couvre_ceinture(t)
    if not robe and not couvre:
        for x in (-.13, .13):                                                                  # passants
            mb.rbox((x, .1, S.avant(x, .1) + .002), (.016, .046, .006), .003, dark(B, .8))
            mb.rbox((x, .1, S.arriere(x, .1) - .002), (.016, .046, .006), .003, dark(B, .8))
        for s in (-1, 1):
            mb.rbox((S.cote(.1, 0, s) + s * .002, .1, 0), (.006, .046, .016), .003, dark(B, .8))
    if not robe:
        for s in (-1, 1):
            x = s * .11                                                                        # poches arrière
            zb = S.arriere(x, -.04, .03)
            mb.rbox((x, -.04, zb - .002), (.1, .1, .005), .012, dark(B, .9))
            _ligne(mb, [(x - .045, -.0, zb - .005), (x + .045, -.0, zb - .005)], .0022, cB)
            _ligne(mb, [(x - .045, -.075, zb - .005), (x, -.09, zb - .005), (x + .045, -.075, zb - .005)], .0022, cB)
            _ligne(mb, [(S.cote(y, 0, s) + s * .0015, y, 0) for y in ((.0 if couvre else .08), -.04, -.08, -.15)], .0026, cB)
        _ligne(mb, [(x, y, S.avant(x, y) + .0015) for x, y in (((.026, .005), (.03, -.04), (.012, -.075)) if couvre else
                                                                ((.0, .03), (.026, .02), (.03, -.04), (.012, -.075)))],
               .0024, cB)                                                                       # braguette
    if not robe and t not in ('costume', 'manteau'):
        for s in (-1, 1):
            _ligne(mb, [(S.cote(y, 0, s) + s * .0015, y, 0) for y in (.12, .26, .4, .5)], .003, cH)
            _ligne(mb, [(x, S.dessus(x, -.01) + .0015, -.01) for x in (s * .1, s * .17, s * .24 * lw)], .003, cH)
        xs = np.linspace(-.22 * lw, .22 * lw, 7)
        yo = .026 if couvre else .085
        _ligne(mb, [(x, yo, S.avant(x, yo) + .0012) for x in xs], .0022, cH)                  # ourlet
        _ligne(mb, [(x, yo, S.arriere(x, yo) - .0012) for x in xs], .0022, cH)
    if t == 'pull':
        for k in range(13):                                                                    # bord-côte du bas
            x = -.24 * lw + k * .04 * lw
            mb.box((x, .05, S.avant(x, .05) + .0012), (.004, .055, .004), dark(H, .72))
        for k in range(16):                                                                    # côtes du col
            ang = k * 2 * math.pi / 16
            mb.box((math.sin(ang) * .132, .535, math.cos(ang) * .132), (.006, .03, .006), dark(H, .7),
                   M=F.rot_y(math.degrees(ang)))
    if t == 'sweat':
        for k in range(11):                                                                    # bord-côte
            x = -.22 * lw + k * .044 * lw
            mb.box((x, .045, S.avant(x, .045) + .001), (.004, .05, .004), dark(H, .74))
        for s in (-1, 1):
            x = s * .056
            (loc['pend'] if loc else mb).cyl((x, .34, S.avant(x, .35) + .004), .0062, .03, '#c9c6dc', seg=6)  # embouts
            _ligne(mb, [(s * .15, y, S.avant(s * .15, y) + .0012) for y in (.21, .15, .09)], .0026, dark(H, .7))
    if t in ('jogging', 'cuir'):
        x0 = 0.0 if t == 'jogging' else .075
        for k in range(24):                                                                    # dents du zip
            y = .11 + k * .016
            mb.box((x0 + (.004 if k % 2 else -.004), y, S.avant(x0, y, .012) + .0015), (.007, .008, .004), '#9a98a8')
        mb.rbox((x0, .5, S.avant(x0, .5, .012) + .004), (.014, .03, .004), .004, '#c9c6dc')    # tirette
    if t in ('polo', 'gilet', 'cardigan', 'manteau'):
        pos = {'polo': [(0, .44)], 'gilet': [(.07, .42 - k * .1) for k in range(3)],
               'cardigan': [(.06, .45 - k * .1) for k in range(4)], 'manteau': [(0, .42 - k * .14) for k in range(3)]}[t]
        for (x, y) in pos:
            z = S.avant(x, y, .01) + .0008
            for ang in (45, -45):
                mb.box((x, y, z), (.014, .0022, .002), '#2a2a33', F.rot_z(ang))                # fils des boutons
    if t == 'manteau':
        for s in (-1, 1):
            mb.rbox((s * .17, .16, S.avant(s * .17, .16) + .004), (.13, .015, .008), .005, dark(H, .7))
    if 'collier' in a:
        pts = []
        for k in range(15):
            ang = math.radians(-70 + k * 10)
            x, y = math.sin(ang) * .11, .53 - math.cos(ang) * .06
            pts.append((x, y, S.avant(x, y, .015) + .006))
        if L.get('collier_type', 'perles') == 'perles':
            for p in pts:
                mb.ell(p, .0085, '#f4efe4', seg=6, rings=4)
        else:
            _ligne(mb, pts, .003, '#f2c94c')
            p = pts[7]
            mb.ell((p[0], p[1] - .02, p[2] + .002), (.012, .016, .005), '#f2c94c', seg=6, rings=3)
    if 'banane' in a:
        c = L.get('banane_col', '#2a2a36')
        for k in range(7):
            x = -.08 + k * .027
            mb.box((x, .05, S.avant(x, .05, .03) + .0015), (.02, .006, .004), '#9a98a8')        # fermeture
        mb.rbox((.06, .02, S.avant(.06, .02, .03) + .002), (.035, .02, .004), .004, dark(c, .6))
    PS._remodeler_torse(mb, L.get("large", 1.0), L.get('sexe', 'M'))
    if loc is not None:
        for k in PS.MOB_CLES:
            if loc[k].V:
                PS._remodeler_torse(loc[k], L.get("large", 1.0), L.get('sexe', 'M'))
                mob[k].merge(loc[k])
    return mb


def banane_base(L, mb):
    """le sac banane (les deux niveaux de détail) : posé sur le torse de base, sangle autour de la taille."""
    if 'banane' not in L['acc']:
        return
    c = L.get('banane_col', '#2a2a36')
    S = Surface(mb)
    lw = L['large']
    zf = S.avant(0, .03, .03)
    mb.rbox((0, .03, zf + .036), (.26, .1, .075), .035, c)
    pts = []
    for ang in np.linspace(-math.pi * .5, math.pi * 1.5, 15):
        x = math.cos(ang) * .3 * lw
        if math.sin(ang) >= 0:
            z = S.avant(x, .07, .03) + .009
        else:
            z = S.arriere(x, .07, .03) - .009
        if abs(x) > .2 * lw:
            x = S.cote(.07, z * .6, 1 if x > 0 else -1) + (.009 if x > 0 else -.009)
        pts.append((x, .07, z))
    _ligne(mb, pts, .01, dark(c, .75))


# ---------------------------------------------------------------------------------------------- membres
def membre(L, kind, LB, LAV, LC, LT):
    """coutures et plis des manches et jambes (au rayon exact du membre), chaussures détaillées.
    V21 : le rayon vient de persos.rayon_membre (profil anatomique), la chaussure de persos.chaussure_haut."""
    import persos as PS
    mb = MB()
    t = L['tenue']
    P = L['peau']
    jambe = L['bas'] if t not in ('robe', 'robe_soiree') else L.get('collant', P)
    manche = L['haut'] if t != 'gilet' else L['second']
    if t in ('costume', 'manteau'):
        manche = L['haut']
    ep = L.get('membres', 1.0)
    longues = _longues(L)

    def R(k, y, cle=None):
        return float(PS.rayon_membre(L, k, y, cle))
    if kind == 'bras':
        if longues:
            mb.torus((0, .035, 0), R('bras', .035) + .0035, .0045, dark(manche, .76), seg=12, sides=3)  # couture d'épaule
            for k in range(3):                                                                   # plis du coude
                y = LB * (.8 + k * .07)
                rr = R('bras', y) + .001
                _ligne(mb, [(-.025, y, -rr * .96), (.0, y + .006, -rr), (.025, y, -rr * .96)], .0035,
                       dark(manche, .8))
            _ligne(mb, [(0, y_, R('bras', y_) + .001) for y_ in (.06, LB * .35, LB * .65, LB * .9)], .0028,
                   dark(manche, .78))
        else:
            y = LB * .45 - .014
            mb.torus((0, y, 0), R('bras', y, 'bras_court') + .0015, .0035, dark(manche, .66), seg=12, sides=3)
            y = LB * .9                                                                          # pli du coude
            rr = R('bras', y, 'bras_peau') + .0008
            _ligne(mb, [(-.018, y, -rr * .96), (0, y + .004, -rr), (.018, y, -rr * .96)], .0024, dark(P, .88))
    elif kind == 'avb':
        if longues:
            if t in ('sweat', 'jogging', 'manteau', 'cardigan', 'pull'):
                for k in range(3):                                                               # poignet côtelé
                    y = LAV * (.84 + k * .035)
                    mb.torus((0, y, 0), R('avb', y) + .002, .004, dark(manche, .78), seg=12, sides=3)
            _ligne(mb, [(0, y_, R('avb', y_) + .001) for y_ in (LAV * .1, LAV * .45, LAV * .8)], .0026,
                   dark(manche, .8))
    elif kind == 'cuisse' and t not in ('robe', 'robe_soiree'):
        short = L.get('coupe') == 'short'
        for s in (-1, 1):
            _ligne(mb, [(s * (R('cuisse', y) * (1.05 if short else 1) + .0008), y, 0)
                        for y in ((.05, LC * .3, LC * .56) if short else (.05, LC * .3, LC * .6, LC * .97))],
                   .003, dark(jambe, .76))
        if L.get('coupe') == 'pince':                                                            # V28 : le pli
            _ligne(mb, [(0, y, -(R('cuisse', y) + .0009)) for y in (.06, LC * .4, LC * .97)], .0026,
                   F.mix(jambe, '#ffffff', .18))
        for k in range(0 if short else 3):                                                       # plis du genou
            y = LC * (.8 + k * .06)
            rr = R('cuisse', y) + .001
            _ligne(mb, [(-.035, y, -rr * .94), (0, y + .01, -rr), (.035, y, -rr * .94)], .0034, dark(jambe, .84))
    elif kind == 'tibia':
        if t not in ('robe', 'robe_soiree') and L.get('coupe') != 'short':
            for s in (-1, 1):
                ys = (.03, LT * .3, LT * .6, LT * .88)
                _ligne(mb, [(s * (R('tibia', y) + .0008), y, 0) for y in ys], .003, dark(jambe, .76))
            if L.get('coupe') == 'pince':
                _ligne(mb, [(0, y, -(R('tibia', y) + .0009)) for y in (.03, LT * .5, LT * .9)], .0026,
                       F.mix(jambe, '#ffffff', .18))
        if L.get('pompes', 'basket') != 'basket':          # V28 : les autres chaussures ont leurs détails dans persos
            return mb
        sh = L['chaussures']
        clair = _lum(sh) > 2.2
        T = LT
        H = PS.chaussure_haut
        mb.rbox((0, T + H(-.02) - .006, -.02), (.044, .014, .06), .006, dark(sh, .9), F.rot_x(-14))   # languette
        for k in range(3):
            z = -.035 - k * .038
            for s in (-1, 1):
                mb.ell((s * .026, T + H(z, .026) - .0015, z), (.0055, .004, .0055),
                       '#2a2a33' if clair else '#d0cee0', seg=5, rings=3)                         # œillets
        mb.rbox((0, T + H(.084) + .004, .089), (.026, .03, .01), .005, dark(sh, .72))           # tirant du talon
        for s in (-1, 1):
            if 'bandes' in L['acc']:                                                             # bandes des baskets
                bc = L.get('bandes_col', '#d9433b')
                for k in range(2):
                    _ligne(mb, [(s * .0535, T + .028 - k * .012, -.06 + k * .006),
                                (s * .0535, T - .002 - k * .012, .02 + k * .006)], .0035, bc)
        sem = '#9a98aa' if clair else '#b8b6c6'
        for k in range(6):                                                                       # crans de semelle
            mb.box((0, T + .0715, -.19 + k * .045), (.09, .003, .012), sem)
    return mb


# ---------------------------------------------------------------------------------------------- accessoires tirés au sort
def accessoires(L, sexe='M', arch=''):
    """ajoute au look des petits accessoires (pour que deux PNJ ne se ressemblent jamais)."""
    rb = _rng(L, 21 + len(arch) * 3 + (7 if sexe == 'F' else 0))
    a = L['acc']
    f = sexe == 'F'
    tribu = arch in ('punk', 'teufeur', 'gothique')
    sport = arch in ('etudiant', 'sportif', 'skateur')

    def tire(nom, p):
        if rb.random() < p:
            a.add(nom)
    tire('montre', .32 if arch not in ('cadre', 'vieux_beau') else .8)
    tire('bracelets', .3 if f else .12)
    tire('bagues', .3 if (f or arch in ('vieux_beau', 'gothique')) else .14)
    tire('boucles', .6 if f else (.3 if tribu else .1))
    tire('piercing', .4 if tribu else .06)
    tire('ecouteurs', .3 if sport else .08)
    tire('banane', .25 if arch in ('teufeur', 'skateur') else .06)
    tire('collier', .32 if f else .07)
    tire('tatouage', .45 if tribu else .12)
    tire('taches', .15)
    tire('grain', .12)
    tire('vernis', .35 if f else (.15 if tribu else 0.0))
    if _lum(L['chaussures']) > 2.2 or rb.random() < .3:
        tire('bandes', .45)
    L['montre_col'] = rb.choice(['#2a2a36', '#6b4a2a', '#c9c6dc', '#3f6fae', '#f2f0f5'])
    L['montre_metal'] = rb.choice(['#c9c6dc', '#f2c94c', '#2a2a36'])
    L['bracelets_cols'] = rb.sample(['#f2c94c', '#d9433b', '#5fb7a0', '#f4f2f8', '#2a2a36', '#8e5a9b'],
                                    rb.choice((1, 2, 3)))
    L['bague_col'] = rb.choice(['#f2c94c', '#d0d0dc'])
    L['boucles_col'] = rb.choice(['#f2c94c', '#d0d0dc', '#f2c94c'])
    L['collier_type'] = rb.choice(['perles', 'chaine'])
    L['banane_col'] = rb.choice(['#2a2a36', '#d9433b', '#3f6fae', '#5fb7a0', '#e0b045'])
    L['bandes_col'] = rb.choice(['#d9433b', '#2a2a36', '#3f6fae', '#f2c94c', '#5fb7a0'])
    L['vernis_col'] = rb.choice(['#c2185b', '#2a2a36', '#d9433b', '#8e5a9b'])
    return L
