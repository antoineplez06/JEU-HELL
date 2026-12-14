# -*- coding: utf-8 -*-
"""
PHYSIQUE - personnages en "ragdoll actif" facon Totally Accurate Battle Simulator.

Chaque personnage est un squelette de 15 points relies par des contraintes de
distance (integration de Verlet, tout est vectorise avec numpy). Des "muscles"
tirent chaque point vers une pose cible animee : quand les muscles sont forts le
perso marche (en se dandinant), quand ils lachent (KO) il s'effondre comme une
poupee de chiffon, puis il se releve.
"""
import math
import numpy as np

# --- les 15 points du squelette
(BASSIN, TORSE, TETE, EPG, EPD, COUDEG, COUDED, MAING, MAIND,
 HANCHEG, HANCHED, GENOUG, GENOUD, PIEDG, PIEDD) = range(15)
NP = 15

# pose de repos d'origine (taille 1, le perso regarde vers +z, pieds au sol en y=0).
# Toutes les poses du jeu sont ecrites dans ce gabarit (petit perso a grosse tete), puis RECIBLEES
# automatiquement sur le vrai squelette (REPOS, proportions d'adulte) : meme angle pour chaque os,
# pieds au sol, mains a la bouche quand on boit, mains sur le guidon a velo...
REPOS_ANCIEN = [
    (0.0, .62, -.02),                   # bassin
    (0.0, 1.04, .03),                   # torse
    (0.0, 1.43, .02),                   # tete
    (-.27, 1.0, 0.0), (.27, 1.0, 0.0),  # epaules
    (-.31, .76, .01), (.31, .76, .01),  # coudes
    (-.32, .53, .04), (.32, .53, .04),  # mains
    (-.12, .58, 0.0), (.12, .58, 0.0),  # hanches
    (-.12, .33, .03), (.12, .33, .03),  # genoux
    (-.12, .08, 0.0), (.12, .08, 0.0),  # pieds
]
REPOS = [
    (0.0, .90, -.02),                   # bassin
    (0.0, 1.22, .02),                   # torse (poitrine)
    (0.0, 1.60, .02),                   # tete (centre)
    (-.2, 1.36, -.01), (.2, 1.36, -.01),  # epaules
    (-.24, 1.08, .0), (.24, 1.08, .0),  # coudes
    (-.26, .83, .04), (.26, .83, .04),  # mains
    (-.1, .86, 0.0), (.1, .86, 0.0),    # hanches
    (-.1, .47, .03), (.1, .47, .03),    # genoux
    (-.1, .08, 0.0), (.1, .08, 0.0),    # pieds
]
RAYON = [.15, .15, .17, .07, .07, .055, .055, .055, .055, .08, .08, .065, .065, .06, .06]
MASSE = [3.0, 3.0, 1.6, 1.0, 1.0, .6, .6, .4, .4, 1.0, 1.0, .7, .7, .6, .6]
MUSCLE = [.5, .42, .34, .4, .4, .3, .3, .3, .3, .45, .45, .3, .3, .55, .55]

# os dans l'ordre parent -> enfant (pour le reciblage des poses)
OS = [(BASSIN, TORSE), (TORSE, TETE), (TORSE, EPG), (TORSE, EPD), (EPG, COUDEG), (COUDEG, MAING),
      (EPD, COUDED), (COUDED, MAIND), (BASSIN, HANCHEG), (BASSIN, HANCHED), (HANCHEG, GENOUG),
      (GENOUG, PIEDG), (HANCHED, GENOUD), (GENOUD, PIEDD)]


def _rot_entre(a, b):
    """matrice de la plus petite rotation qui amene la direction a sur la direction b."""
    a = np.asarray(a, float) / np.linalg.norm(a)
    b = np.asarray(b, float) / np.linalg.norm(b)
    v = np.cross(a, b)
    c = float(np.dot(a, b))
    if np.linalg.norm(v) < 1e-9:
        return np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K * (1.0 / (1.0 + c))


_RA, _RN = np.array(REPOS_ANCIEN), np.array(REPOS)
OS_M = np.zeros((len(OS), 3, 3))
for _k, (_a, _b) in enumerate(OS):
    _va, _vn = _RA[_b] - _RA[_a], _RN[_b] - _RN[_a]
    OS_M[_k] = _rot_entre(_va, _vn) * (np.linalg.norm(_vn) / np.linalg.norm(_va))
OS_PAR = np.array([a for a, b in OS], dtype=np.int64)
OS_ENF = np.array([b for a, b in OS], dtype=np.int64)
DELTA_BASSIN = float(_RN[BASSIN][1] - _RA[BASSIN][1])
L_BRAS_N = float(np.linalg.norm(_RN[COUDEG] - _RN[EPG]))
L_AVB_N = float(np.linalg.norm(_RN[MAING] - _RN[COUDEG]))
L_CUISSE_N = float(np.linalg.norm(_RN[GENOUG] - _RN[HANCHEG]))
L_TIBIA_N = float(np.linalg.norm(_RN[PIEDG] - _RN[GENOUG]))
K_TETE = .72          # la main pres du visage reste a la meme place par rapport a la (nouvelle) tete
ASSIS = ('assis', 'velo', 'velo_cabre', 'velo_superman', 'moby', 'moby_arret', 'moby_donne')
GUIDON = ('velo', 'velo_cabre', 'moby', 'trott', 'moby_arret')
VISAGE = ('boire', 'culsec', 'fume', 'telephone', 'gratte', 'selfie', 'snus', 'renifle', 'mange', 'avale', 'langue',
          'reflechit', 'degout', 'frotte_nez')
VISAGE2 = ('crie', 'choc')          # V29 : les deux mains au visage
_ECH = DELTA_BASSIN    # (pour les tests)

_TRONC = [BASSIN, TORSE, EPG, EPD, HANCHEG, HANCHED]
LIENS = []          # (a, b, raideur, mini?, longueur fixe ou None)
for _i in range(len(_TRONC)):
    for _j in range(_i + 1, len(_TRONC)):
        LIENS.append((_TRONC[_i], _TRONC[_j], 1.0, False, None))
LIENS += [
    (TORSE, TETE, 1.0, False, None), (EPG, TETE, .35, False, None), (EPD, TETE, .35, False, None),
    (EPG, COUDEG, 1.0, False, None), (COUDEG, MAING, 1.0, False, None),
    (EPD, COUDED, 1.0, False, None), (COUDED, MAIND, 1.0, False, None),
    (HANCHEG, GENOUG, 1.0, False, None), (GENOUG, PIEDG, 1.0, False, None),
    (HANCHED, GENOUD, 1.0, False, None), (GENOUD, PIEDD, 1.0, False, None),
    # distances minimales : empechent le corps de se replier n'importe comment
    (EPG, MAING, 1.0, True, .2), (EPD, MAIND, 1.0, True, .2),
    (HANCHEG, PIEDG, 1.0, True, .3), (HANCHED, PIEDD, 1.0, True, .3),
    (PIEDG, PIEDD, 1.0, True, .12), (GENOUG, GENOUD, 1.0, True, .11),
    (MAING, TORSE, 1.0, True, .16), (MAIND, TORSE, 1.0, True, .16),
    (MAING, BASSIN, 1.0, True, .15), (MAIND, BASSIN, 1.0, True, .15),
    (TETE, BASSIN, 1.0, True, .56), (MAING, MAIND, 1.0, True, .08),
]


def _colorier(liens):
    """repartit les contraintes en lots sans point commun (resolution vectorisee)."""
    lots = []
    for k, (a, b, *_r) in enumerate(liens):
        for lot in lots:
            if a not in lot[0] and b not in lot[0]:
                lot[0].update((a, b))
                lot[1].append(k)
                break
        else:
            lots.append([{a, b}, [k]])
    return [lot[1] for lot in lots]


class Corps:
    """un personnage physique (la partie 'poupee de chiffon')."""

    def __init__(self, monde, k, taille, lourd):
        self.monde = monde
        self.k = k
        self.o = k * NP
        self.taille = taille
        self.lourd = lourd

    # vues numpy sur les points de ce corps
    @property
    def X(self):
        return self.monde.X[self.o:self.o + NP]

    def point(self, i):
        return self.monde.X[self.o + i]

    def vitesse(self, i=BASSIN):
        m = self.monde
        return (m.X[self.o + i] - m.Xp[self.o + i]) / m.dt_prev

    def placer(self, pos, yaw=0.0):
        """teleporte le corps debout a pos."""
        loc = np.array(REPOS) * self.taille
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        w = loc @ R.T + np.array([pos[0], 0, pos[2]])
        self.monde.X[self.o:self.o + NP] = w
        self.monde.Xp[self.o:self.o + NP] = w
        self.monde.T[self.o:self.o + NP] = w

    def impulsion(self, v, points=None):
        """ajoute une vitesse (m/s) a tout le corps ou a certains points."""
        m = self.monde
        v = np.asarray(v, dtype=np.float64) * m.dt_prev
        if points is None:
            m.Xp[self.o:self.o + NP] -= v
        else:
            for i in points:
                m.Xp[self.o + i] -= v

    @property
    def force(self):
        return self.monde.S[self.k]

    @force.setter
    def force(self, v):
        self.monde.S[self.k] = v


class Monde:
    def __init__(self):
        self.corps = []
        self.g = 24.0
        self.iters = 4
        self.dt_prev = 1 / 60
        self.boites = None      # (B, 5) : x0, x1, z0, z1, haut
        self.ronds = None       # (C, 4) : x, z, rayon, haut
        self.ronds_gens = None  # V29 : (N, 4) les gens debout, pour qu'un corps qui tombe ne les traverse pas
        self.bornes = (-70, 70, -34.6, 57.4)

    def ajouter(self, taille=1.0, lourd=1.0):
        c = Corps(self, len(self.corps), taille, lourd)
        self.corps.append(c)
        return c

    def finaliser(self):
        M = len(self.corps)
        N = M * NP
        self.N = N
        tailles = np.array([c.taille for c in self.corps])
        self.X = np.zeros((N, 3))
        self.Xp = np.zeros((N, 3))
        self.T = np.zeros((N, 3))
        self.S = np.ones(M)
        self.EX = np.zeros(N)       # V27 : muscles en plus, point par point (réflexe de protection en tombant)
        self.char = np.repeat(np.arange(M), NP)
        self.K = np.tile(np.array(MUSCLE), M)
        self.rad = np.tile(np.array(RAYON), M) * tailles[self.char]
        invm = 1.0 / (np.tile(np.array(MASSE), M) * np.array([c.lourd for c in self.corps])[self.char])
        self.invm = invm
        rep = np.array(REPOS)
        self.lots = []
        for lot in _colorier(LIENS):
            ci, cj, rest, raid, mini = [], [], [], [], []
            for k in lot:
                a, b, rd, mn, L = LIENS[k]
                base = L if L is not None else float(np.linalg.norm(rep[a] - rep[b]))
                for c in self.corps:
                    ci.append(c.o + a)
                    cj.append(c.o + b)
                    rest.append(base * c.taille)
                    raid.append(rd)
                    mini.append(mn)
            ci, cj = np.array(ci), np.array(cj)
            raid = np.array(raid)
            wi = invm[ci] / (invm[ci] + invm[cj]) * raid
            wj = invm[cj] / (invm[ci] + invm[cj]) * raid
            mini = np.array(mini)
            self.lots.append((ci, cj, np.array(rest), wi[:, None], wj[:, None], mini if mini.any() else None))
        # version a plat des contraintes (pour la version compilee numba)
        self.flat = None
        try:
            import physique_rapide as PR
            if PR.DISPO:
                self.flat = (np.concatenate([l[0] for l in self.lots]).astype(np.int64),
                             np.concatenate([l[1] for l in self.lots]).astype(np.int64),
                             np.concatenate([l[2] for l in self.lots]).astype(np.float64),
                             np.concatenate([l[3][:, 0] for l in self.lots]).astype(np.float64),
                             np.concatenate([l[4][:, 0] for l in self.lots]).astype(np.float64),
                             np.concatenate([(l[5] if l[5] is not None else np.zeros(len(l[0]), bool))
                                             for l in self.lots]).astype(np.bool_))
                PR.contraintes(self.X, *self.flat, self.iters, self.rad)      # compile une fois
                self._PR = PR
        except Exception as e:
            print('physique compilee indisponible (numba) :', e)
            self.flat = None
        for c in self.corps:
            c.placer((0, 0, 0))

    # ------------------------------------------------------------------
    def pas(self, dt):
        dt = min(max(dt, 1 / 400), 1 / 30)
        X, Xp = self.X, self.Xp
        r = dt / self.dt_prev
        S = self.S[self.char]
        amort = (0.997 - 0.13 * S) ** (dt * 60)
        v = (X - Xp) * (r * amort)[:, None]
        Xp[:] = X
        X += v
        X[:, 1] -= self.g * dt * (dt + self.dt_prev) * .5
        k = np.clip(self.K * S + self.EX, 0, .92)
        a = 1 - (1 - k) ** (dt * 60)
        X += (self.T - X) * a[:, None]
        if self.flat is not None:
            self._PR.contraintes(X, *self.flat, self.iters, self.rad)
        for _ in range(self.iters if self.flat is None else 0):
            for ci, cj, rest, wi, wj, mini in self.lots:
                d = X[cj] - X[ci]
                L = np.sqrt((d * d).sum(1))
                diff = (L - rest) / np.maximum(L, 1e-6)
                if mini is not None:
                    diff[mini] = np.minimum(diff[mini], 0.0)
                corr = d * diff[:, None]
                X[ci] += corr * wi
                X[cj] -= corr * wj
            low = X[:, 1] < self.rad
            X[low, 1] = self.rad[low]
        self._decor()
        self._sol(dt)
        x0, x1, z0, z1 = self.bornes
        loin = np.abs(X[:, 0]) > 200.0               # V31 : les pièces posées loin de la ville (la pharmacie) :
        if loin.any():                                # pas de bornes de la ville pour les corps qui y sont
            gx, gz = X[loin, 0], X[loin, 2]
            np.clip(X[:, 0], x0, x1, out=X[:, 0])
            np.clip(X[:, 2], z0, z1, out=X[:, 2])
            X[loin, 0], X[loin, 2] = gx, gz
        else:
            np.clip(X[:, 0], x0, x1, out=X[:, 0])
            np.clip(X[:, 2], z0, z1, out=X[:, 2])
        self.dt_prev = dt

    def _sol(self, dt):
        X, Xp = self.X, self.Xp
        low = X[:, 1] <= self.rad + 1e-4
        if not low.any():
            return
        idx = np.nonzero(low)[0]
        X[idx, 1] = self.rad[idx]
        Xp[idx, 1] = np.minimum(Xp[idx, 1], X[idx, 1])
        f = 1 - (1 - .22) ** (dt * 60)
        Xp[idx, 0] += (X[idx, 0] - Xp[idx, 0]) * f
        Xp[idx, 2] += (X[idx, 2] - Xp[idx, 2]) * f

    def libres(self):
        """indices des points des corps "mous" (KO ou en train de tomber)."""
        return np.nonzero((self.S < .97)[self.char])[0]

    def _decor(self):
        idx = self.libres()
        if len(idx) == 0:
            return
        for _ in range(3):
            self._entre_corps(idx)
        X, Xp = self.X, self.Xp
        r = self.rad[idx]
        if self.boites is not None and len(self.boites):
            B = self.boites
            P = X[idx]
            x, y, z = P[:, 0:1], P[:, 1:2], P[:, 2:3]
            rr = r[:, None]
            ins = (x > B[:, 0] - rr) & (x < B[:, 1] + rr) & (z > B[:, 2] - rr) & (z < B[:, 3] + rr) & (y < B[:, 4] + rr)
            if ins.any():
                pi, bi = np.nonzero(ins)
                xs, ys, zs, rs = x[pi, 0], y[pi, 0], z[pi, 0], r[pi]
                pen = np.stack([xs - (B[bi, 0] - rs), (B[bi, 1] + rs) - xs,
                                zs - (B[bi, 2] - rs), (B[bi, 3] + rs) - zs,
                                (B[bi, 4] + rs) - ys], 1)
                kk = np.argmin(pen, 1)
                m = pen[np.arange(len(pi)), kk]
                d = np.zeros((len(pi), 3))
                d[kk == 0, 0] = -m[kk == 0]
                d[kk == 1, 0] = m[kk == 1]
                d[kk == 2, 2] = -m[kk == 2]
                d[kk == 3, 2] = m[kk == 3]
                d[kk == 4, 1] = m[kk == 4]
                gi = idx[pi]
                np.add.at(X, gi, d)
                # rebond amorti : on supprime la vitesse qui rentre dans le mur
                ax = np.where(kk < 2, 0, np.where(kk < 4, 2, 1))
                Xp[gi, ax] = X[gi, ax] + (Xp[gi, ax] - X[gi, ax]) * -.25
        for C, mou in ((self.ronds, 1.0), (self.ronds_gens, 1.0)):
            if C is None or not len(C):
                continue
            P = X[idx]
            dx = P[:, 0:1] - C[:, 0]
            dz = P[:, 2:3] - C[:, 1]
            rr = r[:, None] + C[:, 2]
            d2 = dx * dx + dz * dz
            ins = (d2 < rr * rr) & (P[:, 1:2] < C[:, 3])
            if ins.any():
                pi, ci = np.nonzero(ins)
                dd = np.sqrt(np.maximum(d2[pi, ci], 1e-8))
                push = (rr[pi, ci] - dd) / dd * mou
                gi = idx[pi]
                np.add.at(X, (gi, 0), dx[pi, ci] * push)
                np.add.at(X, (gi, 2), dz[pi, ci] * push)
                if C is self.ronds_gens:
                    # V29 : contre quelqu'un debout, le corps glisse le long de lui (on enlève la vitesse qui rentre)
                    Xp[gi, 0] = X[gi, 0] + (Xp[gi, 0] - X[gi, 0]) * .3
                    Xp[gi, 2] = X[gi, 2] + (Xp[gi, 2] - X[gi, 2]) * .3

    def _entre_corps(self, idx):
        """V29 : deux corps mous (deux personnes par terre, l'une sur l'autre) ne se traversent plus : leurs points
        se repoussent (chacun la moitié), comme des sphères."""
        if len(idx) < 2 or len(idx) > 400:
            return
        ch = self.char[idx]
        if (ch == ch[0]).all():
            return
        X, Xp = self.X, self.Xp
        P = X[idx]
        r = self.rad[idx]
        D = P[:, None, :] - P[None, :, :]
        d2 = (D * D).sum(2)
        rr = (r[:, None] + r[None, :]) * .9
        m = (d2 < rr * rr) & (ch[:, None] != ch[None, :])
        if not m.any():
            return
        a, b = np.nonzero(np.triu(m, 1))
        d = np.sqrt(np.maximum(d2[a, b], 1e-8))
        c = ((rr[a, b] - d) / d * .5)[:, None] * D[a, b]
        np.add.at(X, idx[a], c)
        np.add.at(X, idx[b], -c)

    def chocs(self, acteurs, seuil=3.5):
        """points mous rapides qui percutent des persos debout -> [(acteur, vitesse)].
        acteurs : liste de (corps, x, z, rayon, hauteur)."""
        idx = self.libres()
        if len(idx) == 0 or not acteurs:
            return []
        V = (self.X[idx] - self.Xp[idx]) / self.dt_prev
        sp2 = (V * V).sum(1)
        fast = sp2 > seuil * seuil
        if not fast.any():
            return []
        idx, V, sp2 = idx[fast], V[fast], sp2[fast]
        P = self.X[idx]
        A = np.array([(a[1], a[2], a[3], a[4], a[0].k) for a in acteurs])
        dx = P[:, 0:1] - A[:, 0]
        dz = P[:, 2:3] - A[:, 1]
        hit = (dx * dx + dz * dz < (A[:, 2] + .12) ** 2) & (P[:, 1:2] < A[:, 3]) & \
              (self.char[idx][:, None] != A[:, 4])
        if not hit.any():
            return []
        out = []
        for j in np.nonzero(hit.any(0))[0]:
            rows = np.nonzero(hit[:, j])[0]
            best = rows[np.argmax(sp2[rows])]
            out.append((acteurs[j][0], V[best].copy()))
        return out


# ---------------------------------------------------------------------------
#  POSES (en coordonnees locales : le perso regarde vers +z)
# ---------------------------------------------------------------------------
LOCO = [False]          # V27 : True quand locomotion.py pilote les jambes (pas de rebond/balancement en double)


def _excite(P, t, e, g):
    """V15 : sous taz, debout, il ne tient pas en place : il sautille sur la pointe des pieds, roule des épaules,
    hoche la tête en rythme, se frotte les mains / serre les poings. e = 0..1 (d'après la dose)."""
    bpm = 2.1 + .5 * e                                     # en temps par seconde
    b = t * bpm * 2 * math.pi
    rebond = abs(math.sin(b)) * (.012 + .03 * e)
    for i in range(len(P)):
        if i not in (PIEDG, PIEDD):
            P[i][1] += rebond
    P[PIEDG][1] += rebond * .6 * max(0.0, math.sin(b))      # les talons décollent
    P[PIEDD][1] += rebond * .6 * max(0.0, -math.sin(b))
    sh = math.sin(b * .5 + g) * (.015 + .03 * e)            # roule des épaules
    P[EPG][1] += sh
    P[EPD][1] -= sh
    P[TORSE][0] += sh * .6
    P[TETE][2] += math.sin(b) * (.01 + .025 * e)            # hoche la tête
    P[TETE][0] += math.sin(t * 1.7 + g) * .025 * e          # regarde partout
    frot = math.sin(t * 11.0) * .018 * e                    # se frotte les mains devant lui
    P[COUDEG], P[COUDED] = [-.3, .82, .12], [.3, .82, .12]
    P[MAING] = [-.05 + frot, .96 + .5 * rebond, .3]
    P[MAIND] = [.05 - frot, .96 + .5 * rebond, .3]
    if math.sin(t * .37 + g) > .55:                         # par moments : les poings serrés qui pompent
        pomp = abs(math.sin(b)) * .08 * e
        P[MAING] = [-.2, 1.0 + pomp, .26]
        P[MAIND] = [.2, 1.0 + pomp, .26]
    return P


EXCITE = [0.0]       # V15 : intensité de l'agitation (taz) pour la pose 'excite' du joueur


def _e(x):
    """V29 : départ lent, arrivée lente (« slow in / slow out » des animateurs)."""
    x = 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)
    return x * x * (3 - 2 * x)


def _seg(t, a, b):
    """0 avant a, 1 après b, et entre les deux une transition douce."""
    return _e((t - a) / (b - a)) if b > a else float(t >= a)


def _mx(a, b, k):
    return [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k]


def _pose_brute(etat, t, phase=0.0, vit=0.0, course=0.0, porte=False, geste=None, gt=0.0, graine=0.0):
    """les 15 points cibles dans le gabarit d'origine (REPOS_ANCIEN)."""
    if etat == 'excite':
        P = _pose_brute('debout', t, phase, vit, course, porte, geste, gt, graine)
        if geste is None:
            P = _excite(P, t, EXCITE[0], graine)
        return P
    P = [list(p) for p in REPOS_ANCIEN]
    if etat == 'assis':
        P[BASSIN] = [0, .6, -.05]
        P[TORSE] = [0, 1.0, -.06]
        P[TETE] = [0, 1.39, -.03]
        P[EPG], P[EPD] = [-.27, .97, -.08], [.27, .97, -.08]
        P[HANCHEG], P[HANCHED] = [-.12, .57, 0], [.12, .57, 0]
        P[GENOUG], P[GENOUD] = [-.13, .58, .27], [.13, .58, .27]
        P[PIEDG], P[PIEDD] = [-.14, .08, .5], [.14, .08, .5]
        P[COUDEG], P[COUDED] = [-.3, .75, .05], [.3, .75, .05]
        P[MAING], P[MAIND] = [-.18, .66, .24], [.18, .66, .24]
        P[TETE][1] += math.sin(t * 1.3) * .01
    elif etat == 'vomi':
        P[BASSIN] = [0, .58, -.12]
        P[TORSE] = [0, .86, .22]
        P[TETE] = [0, .92, .5 + math.sin(t * 9) * .03]
        P[EPG], P[EPD] = [-.27, .86, .18], [.27, .86, .18]
        P[COUDEG], P[COUDED] = [-.3, .62, .24], [.3, .62, .24]
        P[MAING], P[MAIND] = [-.17, .42, .26], [.17, .42, .26]
        P[HANCHEG], P[HANCHED] = [-.13, .55, -.1], [.13, .55, -.1]
        P[GENOUG], P[GENOUD] = [-.15, .33, .08], [.15, .33, .08]
        P[PIEDG], P[PIEDD] = [-.17, .08, -.02], [.17, .08, -.02]
    elif etat in ('velo', 'velo_cabre', 'velo_superman'):
        lean = -.12 if etat == 'velo_cabre' else .08
        P[BASSIN] = [0, .8, -.18]
        P[TORSE] = [0, 1.18, -.08 + lean]
        P[TETE] = [0, 1.55, .02 + lean * 1.3]
        P[EPG], P[EPD] = [-.26, 1.14, -.08 + lean], [.26, 1.14, -.08 + lean]
        P[HANCHEG], P[HANCHED] = [-.12, .77, -.18], [.12, .77, -.18]
        if etat == 'velo_superman':
            P[COUDEG], P[COUDED] = [-.5, 1.2, -.05], [.5, 1.2, -.05]
            P[MAING], P[MAIND] = [-.75, 1.25, 0], [.75, 1.25, 0]
        else:
            P[COUDEG], P[COUDED] = [-.3, 1.02, .12], [.3, 1.02, .12]
            P[MAING], P[MAIND] = [-.24, 1.0, .36], [.24, 1.0, .36]
        for side, (kn, ft) in ((-1, (GENOUG, PIEDG)), (1, (GENOUD, PIEDD))):
            ph = phase + (0 if side < 0 else math.pi)
            fy, fz = .3 + math.sin(ph) * .14, .02 + math.cos(ph) * .14
            P[ft] = [side * .13, fy, fz]
            P[kn] = [side * .14, (fy + .77) / 2 + .1, (fz - .18) / 2 + .2]
    elif etat == 'trott':
        # debout sur la trottinette, mains sur le guidon, un pied devant l'autre
        sw = math.sin(t * 1.3) * .02
        P[BASSIN] = [0, .8, -.06]
        P[TORSE] = [sw, 1.17, .02]
        P[TETE] = [sw, 1.53, .08]
        P[EPG], P[EPD] = [-.25, 1.13, .02], [.25, 1.13, .02]
        P[COUDEG], P[COUDED] = [-.3, 1.0, .2], [.3, 1.0, .2]
        P[MAING], P[MAIND] = [-.24, .96, .42], [.24, .96, .42]
        P[HANCHEG], P[HANCHED] = [-.11, .77, -.04], [.11, .77, -.08]
        P[GENOUG], P[GENOUD] = [-.1, .42, .1], [.1, .42, -.14]
        P[PIEDG], P[PIEDD] = [-.05, .06, .14], [.05, .06, -.2]
    elif etat == 'moby':
        # assis sur la mobylette, pieds sur les cale-pieds, coudes ecartes facon caid
        P[BASSIN] = [0, .82, -.22]
        P[TORSE] = [0, 1.2, -.12]
        P[TETE] = [0, 1.56, -.04]
        P[EPG], P[EPD] = [-.26, 1.16, -.12], [.26, 1.16, -.12]
        P[COUDEG], P[COUDED] = [-.42, 1.06, .12], [.42, 1.06, .12]
        P[MAING], P[MAIND] = [-.3, 1.0, .42], [.3, 1.0, .42]
        P[HANCHEG], P[HANCHED] = [-.13, .79, -.22], [.13, .79, -.22]
        P[GENOUG], P[GENOUD] = [-.2, .68, .14], [.2, .68, .14]
        P[PIEDG], P[PIEDD] = [-.18, .3, .1], [.18, .3, .1]
    elif etat in ('moby_arret', 'moby_donne'):
        # V14 : le livreur arrete au bord du trottoir, pied gauche pose par terre ; 'donne' = bras droit tendu
        b = math.sin(t * 1.1) * .008
        P[BASSIN] = [0, .82, -.22]
        P[TORSE] = [0, 1.2 + b, -.12]
        P[TETE] = [0, 1.56 + b, -.04]
        P[EPG], P[EPD] = [-.26, 1.16 + b, -.12], [.26, 1.16 + b, -.12]
        P[COUDEG], P[MAING] = [-.42, 1.06, .12], [-.3, 1.0, .42]
        P[COUDED], P[MAIND] = [.42, 1.06, .12], [.3, 1.0, .42]
        P[HANCHEG], P[HANCHED] = [-.13, .79, -.22], [.13, .79, -.22]
        P[GENOUG], P[GENOUD] = [-.3, .48, .02], [.2, .68, .14]
        P[PIEDG], P[PIEDD] = [-.42, .03, -.04], [.18, .3, .1]
        if etat == 'moby_donne':
            P[TORSE][0] += .05
            P[TETE] = [.1, 1.55, -.02]
            P[EPD] = [.28, 1.17, -.1]
            P[COUDED], P[MAIND] = [.52, 1.12, -.02], [.78, 1.13, -.02]
    elif etat == 'skate':
        sw = math.sin(t * 1.6) * .04
        P[BASSIN] = [0, .76, 0]
        P[TORSE] = [sw, 1.12, .05]
        P[TETE] = [sw * 1.2, 1.48, .1]
        P[EPG], P[EPD] = [-.24, 1.08, .06], [.24, 1.08, .0]
        P[COUDEG], P[COUDED] = [-.46, .98, .14], [.44, .96, -.08]
        P[MAING], P[MAIND] = [-.64, .92 + sw, .2], [.62, .9 - sw, -.14]
        P[HANCHEG], P[HANCHED] = [-.1, .72, .06], [.1, .72, -.06]
        P[GENOUG], P[GENOUD] = [-.14, .4, .24], [.14, .4, -.14]
        P[PIEDG], P[PIEDD] = [-.07, .05, .2], [.07, .05, -.2]
    elif etat == 'pisse':
        P[BASSIN][2] += .05
        P[TORSE][2] -= .04
        P[TETE] = [0, 1.38, .08]
        P[COUDEG], P[COUDED] = [-.22, .78, .12], [.22, .78, .12]
        P[MAING], P[MAIND] = [-.07, .6, .2], [.07, .6, .2]
    elif etat == 'releve_4':
        # V27 : relevé, face contre terre : à quatre pattes (mains et genoux au sol)
        P[BASSIN] = [0, .42, -.16]
        P[TORSE] = [0, .5, .22]
        P[TETE] = [0, .6, .46]
        P[EPG], P[EPD] = [-.22, .52, .26], [.22, .52, .26]
        P[COUDEG], P[COUDED] = [-.24, .3, .3], [.24, .3, .3]
        P[MAING], P[MAIND] = [-.23, .08, .34], [.23, .08, .34]
        P[HANCHEG], P[HANCHED] = [-.12, .4, -.16], [.12, .4, -.16]
        P[GENOUG], P[GENOUD] = [-.13, .08, -.02], [.13, .08, -.02]
        P[PIEDG], P[PIEDD] = [-.13, .08, -.34], [.13, .08, -.34]
        P[TETE][1] += math.sin(t * 2.0) * .01
    elif etat == 'releve_dos':
        # V27 : relevé, sur le dos : on s'assoit d'abord, appuyé sur les mains derrière soi
        P[BASSIN] = [0, .2, -.02]
        P[TORSE] = [0, .55, -.1]
        P[TETE] = [0, .92, -.06]
        P[EPG], P[EPD] = [-.25, .5, -.1], [.25, .5, -.1]
        P[COUDEG], P[COUDED] = [-.3, .3, -.24], [.3, .3, -.24]
        P[MAING], P[MAIND] = [-.3, .08, -.32], [.3, .08, -.32]
        P[HANCHEG], P[HANCHED] = [-.12, .2, -.02], [.12, .2, -.02]
        P[GENOUG], P[GENOUD] = [-.13, .38, .28], [.13, .38, .28]
        P[PIEDG], P[PIEDD] = [-.13, .08, .52], [.13, .08, .52]
    elif etat == 'releve':
        P[BASSIN] = [0, .36, -.06]
        P[TORSE] = [0, .76, .14]
        P[TETE] = [0, 1.12, .24]
        P[EPG], P[EPD] = [-.27, .74, .12], [.27, .74, .12]
        P[HANCHEG], P[HANCHED] = [-.13, .34, -.02], [.13, .34, -.02]
        P[GENOUG], P[GENOUD] = [-.15, .42, .24], [.15, .42, .24]
        P[PIEDG], P[PIEDD] = [-.15, .08, .02], [.15, .08, .02]
        P[COUDEG], P[COUDED] = [-.34, .5, .2], [.34, .5, .2]
        P[MAING], P[MAIND] = [-.3, .3, .3], [.3, .3, .3]
    elif etat == 'air':
        P[GENOUG], P[GENOUD] = [-.13, .44, .14], [.13, .44, .14]
        P[PIEDG], P[PIEDD] = [-.13, .22, -.04], [.13, .22, -.04]
        P[COUDEG], P[COUDED] = [-.4, 1.12, 0], [.4, 1.12, 0]
        P[MAING], P[MAIND] = [-.46, 1.32, .02], [.46, 1.32, .02]
    elif etat.startswith('danse:'):
        P_ = pose_danse(etat[6:], t, graine, IVRE[0])
        if ENERGIE[0] > 1.001:
            P_ = _ampli_danse(P_, ENERGIE[0], t)
        return P_
    elif etat.startswith('delire:'):
        import poses_delires
        return poses_delires.pose(etat[7:], t, graine)
    elif etat == 'danse':
        b = abs(math.sin(t * 5 + graine)) * .08
        sw = math.sin(t * 2.5 + graine) * .06
        for i in range(NP):
            P[i][1] += b
            if i in (BASSIN, TORSE, HANCHEG, HANCHED):
                P[i][0] += sw
        P[TETE][0] += sw * .5 + math.sin(t * 5 + graine) * .03
        up = math.sin(t * 10 + graine)
        if int(graine * 7) % 2 == 0:
            P[MAING] = [-.4, 1.32 + up * .08, .05]
            P[COUDEG] = [-.38, 1.12, 0]
            P[MAIND] = [.38, 1.05 - up * .1, .18]
            P[COUDED] = [.36, .92, .06]
        else:
            P[MAING] = [-.35 + up * .05, 1.38, .1]
            P[MAIND] = [.35 - up * .05, 1.38, .1]
            P[COUDEG], P[COUDED] = [-.36, 1.15, .02], [.36, 1.15, .02]
        st = math.sin(t * 5 + graine)
        P[PIEDG][1] = .08 + max(0, st) * .1 + b
        P[PIEDD][1] = .08 + max(0, -st) * .1 + b
        P[PIEDG][1] -= b
        P[PIEDD][1] -= b
    else:
        # debout : repos / marche / course
        s = min(vit / 4.0, 1.7)
        if s > .05:
            amp = .26 * s
            for side, (hp, kn, ft) in ((-1, (HANCHEG, GENOUG, PIEDG)), (1, (HANCHED, GENOUD, PIEDD))):
                ph = phase + (0 if side < 0 else math.pi)
                sw = math.sin(ph)
                lift = max(0.0, math.cos(ph)) * (.11 + .06 * course) * min(1.0, s * 1.4)
                P[ft] = [side * .12, .08 + lift, sw * amp]
                P[kn] = [side * .12, .33 + lift * .6, sw * amp * .5 + .05 + lift * .5]
            bob = 0.0 if LOCO[0] else abs(math.cos(phase)) * .035 * s     # V27 : locomotion.py fait le rebond
            for i in (BASSIN, TORSE, TETE, EPG, EPD, HANCHEG, HANCHED, COUDEG, COUDED, MAING, MAIND):
                P[i][1] += bob - (0.0 if LOCO[0] else .02 * s)
            lean = .05 * s + .1 * course
            P[TORSE][2] += lean
            P[TETE][2] += lean * 1.3
            P[EPG][2] += lean * .8
            P[EPD][2] += lean * .8
            sway = 0.0 if LOCO[0] else math.sin(phase) * .025
            P[BASSIN][0] += sway
            P[TORSE][0] -= sway * .5
            rot = math.sin(phase) * .035 * min(1.0, s)
            P[EPG][2] += rot
            P[EPD][2] -= rot
            P[HANCHEG][2] -= rot * .6
            P[HANCHED][2] += rot * .6
            P[TETE][1] -= bob * .4
            if course > .3:
                # V27 : course réaliste : coudes pliés à angle droit, les bras pompent d'avant en arrière près du
                # corps (la main monte à hauteur de poitrine devant, le coude part loin derrière), opposés aux jambes.
                # Il reste un petit flottement (TABS) qui grandit avec la vitesse.
                fl = math.sin(phase * 2) * .015 * course
                for side, (el, hd) in ((-1, (COUDEG, MAING)), (1, (COUDED, MAIND))):
                    sw = math.sin(phase + (math.pi if side < 0 else 0))
                    th = (.8 if sw > 0 else .55) * sw * min(1.0, course)
                    ex, ey, ez = side * .3, 1.0 - .23 * math.cos(th), .23 * math.sin(th) - .02
                    phi = th + 1.45
                    P[el] = [ex, ey + fl, ez]
                    P[hd] = [side * .24, ey - .21 * math.cos(phi) + fl, ez + .21 * math.sin(phi)]
                P[TORSE][0] += math.sin(phase) * .012          # les épaules tournent un peu avec les bras
                P[TETE][2] -= .03                              # le regard reste devant (pas la tête en avant)
            else:
                for side, (el, hd) in ((-1, (COUDEG, MAING)), (1, (COUDED, MAIND))):
                    sw = math.sin(phase + (math.pi if side < 0 else 0))
                    # V21 : le bras qui part devant plie au coude (la main remonte), celui de derrière reste tendu ;
                    # les mains restent un peu devant le corps (avant : deux bâtons qui se balançaient)
                    P[el][2] += sw * .09 * s
                    P[el][0] += side * .012 * s
                    P[hd][2] += (sw * .2 + .03) * s
                    P[hd][1] += (max(0.0, sw) * .075 + abs(sw) * .02) * s
        else:
            br = math.sin(t * 1.6 + graine) * .007
            for i in (TORSE, TETE, EPG, EPD):
                P[i][1] += br
            P[EPG][1] += br * .6
            P[EPD][1] += br * .6
            # le poids passe d'une jambe sur l'autre (hanche qui sort, genou qui plie, epaules qui compensent)
            w = math.sin(t * .31 + graine * 3.7)
            w = max(-1.0, min(1.0, w * 1.6))
            P[BASSIN][0] += .03 * w
            P[HANCHEG][0] += .03 * w
            P[HANCHED][0] += .03 * w
            P[HANCHED][1] += .012 * w
            P[HANCHEG][1] -= .012 * w
            kn, ft = (GENOUG, PIEDG) if w > 0 else (GENOUD, PIEDD)
            P[kn][2] += .045 * abs(w)
            P[kn][1] -= .012 * abs(w)
            P[ft][2] -= .02 * abs(w)
            P[TORSE][0] -= .012 * w
            P[EPG][1] -= .01 * w
            P[EPD][1] += .01 * w
            # la tete regarde autour (lentement, jamais pareil)
            P[TETE][0] += math.sin(t * .23 + graine) * .035 + math.sin(t * .71 + graine * 2) * .01
            P[TETE][2] += math.sin(t * .17 + graine * 1.3) * .012
            P[MAING][2] += math.sin(t * .8 + graine) * .02
            P[MAIND][2] -= math.sin(t * .8 + graine) * .02
            P[COUDEG][2] -= .02
            P[COUDED][2] -= .02
            P[MAING][2] += .03
            P[MAIND][2] += .03
    # --- gestes des bras (par dessus la pose)
    if porte:
        P[COUDEG], P[COUDED] = [-.25, .86, .17], [.25, .86, .17]
        P[MAING], P[MAIND] = [-.1, .85, .34], [.1, .85, .34]
    if geste == 'pousse':
        k = min(1.0, gt / .12)
        P[COUDEG] = [-.25, .98, .2 + .1 * k]
        P[COUDED] = [.25, .98, .2 + .1 * k]
        P[MAING] = [-.15, 1.0, .3 + .25 * k]
        P[MAIND] = [.15, 1.0, .3 + .25 * k]
        P[TORSE][2] += .08 * k
        P[TETE][2] += .1 * k
    elif geste == 'lance':
        k = min(1.0, gt / .1)
        P[COUDED] = [.25, 1.15, .1 + .15 * k]
        P[MAIND] = [.2, 1.25, .2 + .35 * k]
    elif geste == 'sursaut':
        fl = math.sin(gt * 30) * .08
        P[COUDEG], P[COUDED] = [-.42, 1.15, 0], [.42, 1.15, 0]
        P[MAING], P[MAIND] = [-.5, 1.4 + fl, .02], [.5, 1.4 - fl, .02]
    elif geste == 'bras_croises':
        P[COUDEG], P[COUDED] = [-.3, .88, .12], [.3, .88, .12]
        P[MAING], P[MAIND] = [.12, .92, .22], [-.12, .95, .2]
    elif geste == 'parle':
        # on parle avec les mains : une main, l'autre ou les deux selon la personne ; la tete hoche
        a = math.sin(t * 6.3 + graine)
        b = math.sin(t * 2.7 + graine * 2)
        qui = int(graine * 10) % 3
        P[COUDED] = [.34, .86, .1]
        P[MAIND] = [.24 + .05 * b, .98 + .05 * a, .3 + .03 * b]
        if qui >= 1:
            P[COUDEG] = [-.34, .86, .1]
            P[MAING] = [-.24 - .05 * b, .96 - .04 * a, .28 - .02 * b]
        P[TETE][1] += .012 * math.sin(t * 4.1 + graine)
        P[TETE][0] += .02 * b
        P[TORSE][2] += .015
    elif geste == 'comptoir':
        P[COUDEG], P[COUDED] = [-.3, .82, .14], [.3, .82, .14]
        P[MAING], P[MAIND] = [-.2, .86, .32], [.2, .86, .32]
    elif geste == 'platines':
        bob = math.sin(t * 9) * .03
        P[COUDEG], P[COUDED] = [-.3, .9, .16], [.3, .9, .16]
        P[MAING] = [-.2, .98 + bob, .34]
        P[MAIND] = [.2, .98 + math.cos(t * 7) * .04, .34]
        P[TETE][1] += bob
        P[TETE][2] += .04 + bob
    elif geste == 'tient':
        P[COUDED] = [.3, .82, .14]
        P[MAIND] = [.24, .86, .3]
    elif geste in ('boire', 'culsec'):
        k = min(1.0, gt / .25)
        k = k * k * (3 - 2 * k)
        tilt = .1 if geste == 'boire' else .2
        # coude bien leve sur le cote : on voit la bouteille meme de dos
        P[COUDED] = [.3 + .1 * k, .82 + .34 * k, .2 - .04 * k]
        P[MAIND] = [.1 + .06 * k, .86 + .48 * k, .26 + .02 * k]
        g2 = max(0.0, min(1.0, (gt - .25) / .7))            # on penche la tete de plus en plus en buvant
        P[TETE][2] -= (tilt + .05 * g2) * k
        P[TETE][1] += (.01 + .006 * math.sin(gt * 9)) * k      # deglutition
        P[TORSE][2] -= tilt * .5 * k
        P[COUDEG] = [-.33, .78, .0]
        P[MAING] = [-.36, .6, .06]
        if geste == 'culsec':
            P[MAING] = [-.38, .9 + math.sin(t * 8) * .05, .1]
            P[COUDEG] = [-.36, .84, .02]
    elif geste == 'telephone':
        P[COUDED] = [.3, 1.0, .1]
        P[MAIND] = [.2, 1.32, .12]
        P[TETE][0] += .04
        P[TETE][2] -= .01
        P[COUDEG] = [-.4, .78, -.06]                          # l'autre main sur la hanche
        P[MAING] = [-.22, .6, -.03]
    elif geste == 'mobile':
        P[COUDEG], P[COUDED] = [-.32, .86, .1], [.32, .86, .1]
        P[MAING], P[MAIND] = [-.14, .96, .32], [.14, .96, .32]
        P[MAIND][1] += math.sin(t * 5 + graine) * .01            # le pouce qui scrolle
        P[TETE][2] += .06
        P[TETE][1] -= .04
    elif geste == 'boire_gros':
        # V15 : une bouteille énorme (6 L) : la main droite au goulot devant la bouche, la gauche porte le cul
        k = min(1.0, gt / .45)
        k = k * k * (3 - 2 * k)
        g2 = max(0.0, min(1.0, (gt - .45) / 1.2))
        # l'avant-bras droit remonte vers l'avant : la bouteille (tenue au milieu) penche, le goulot vers la bouche
        P[COUDED] = [.27 - .03 * k, .8 + .2 * k, .12 + .1 * k]
        P[MAIND] = [.12 - .08 * k, .7 + .5 * k + .04 * g2, .3 + .02 * k]
        P[COUDEG] = [-.3 + .08 * k, .8 + .14 * k, .1 + .12 * k]
        P[MAING] = [-.14 + .12 * k, .72 + .42 * k + .06 * g2, .3 + .14 * k]
        P[TETE][2] -= (.12 + .06 * g2) * k
        P[TETE][1] += (.012 + .007 * math.sin(gt * 8)) * k
        P[TORSE][2] -= .06 * k
    elif geste == 'dechirer':
        # V15 : paquet neuf : le pouce ouvre le couvercle, l'autre main arrache le papier argenté d'un coup sec
        k = min(1.0, gt / .3)
        k = k * k * (3 - 2 * k)
        arr = max(0.0, min(1.0, (gt - .6) / .25))
        P[COUDEG], P[COUDED] = [-.3, .84, .14], [.3, .86, .14]
        P[MAING] = [-.05, .98 * k + .86 * (1 - k), .3]
        P[MAIND] = [.02 + .16 * arr, (.99 + .1 * arr) * k + .86 * (1 - k), .3 - .04 * arr]
        P[TETE][2] += .05 * k
        P[TETE][1] -= .03 * k
    elif geste == 'sortir_clope':
        # V15 : sortir une clope : la gauche tient le paquet, tapote, la droite tire la clope du bout des doigts
        k = min(1.0, gt / .25)
        k = k * k * (3 - 2 * k)
        tap = abs(math.sin(gt * 18.0)) * .015 * (gt < .45)
        tire = max(0.0, min(1.0, (gt - .45) / .4))
        P[COUDEG], P[COUDED] = [-.3, .84, .14], [.3, .86, .14]
        P[MAING] = [-.04, .97 - tap, .3]
        P[MAIND] = [.0 + .06 * tire, .99 + .1 * tire, .31 - .02 * tire]
        P[TETE][2] += .05 * k
        P[TETE][1] -= .03 * k
    elif geste == 'laver':
        # V15 : se laver les mains : penché sur le lavabo, les mains qui frottent sous l'eau
        k = min(1.0, gt / .35)
        k = k * k * (3 - 2 * k)
        fr = math.sin(gt * 13.0) * .03 * k
        P[TORSE][2] += .08 * k
        P[TETE][2] += .1 * k
        P[TETE][1] -= .04 * k
        P[COUDEG], P[COUDED] = [-.28, .82, .16], [.28, .82, .16]
        P[MAING] = [-.05 + fr, .86 - .02 * k, .36]
        P[MAIND] = [.05 - fr, .86 + .02 * math.sin(gt * 13.0 + 1.0) * k, .36]
    elif geste == 'snus_boite':
        # V15 : la boîte de snus ouverte dans la main gauche, la droite pioche un sachet
        k = min(1.0, gt / .3)
        k = k * k * (3 - 2 * k)
        pi = abs(math.sin(gt * 9.0)) * .02
        P[COUDEG], P[COUDED] = [-.3, .82, .14], [.3, .84, .14]
        P[MAING] = [-.06, .9 + .04 * k, .3]
        P[MAIND] = [.03, .93 + .04 * k + pi, .31]
        P[TETE][2] += .05 * k
        P[TETE][1] -= .03 * k
    elif geste == 'snus':
        # V15 : l'index soulève la lèvre du haut, le pouce glisse le(s) sachet(s) sous la gencive
        k = min(1.0, gt / .35)
        k = k * k * (3 - 2 * k)
        g = max(0.0, min(1.0, (gt - .35) / .7))
        P[COUDED] = [.3 + .06 * k, .82 + .3 * k, .18]
        P[MAIND] = [.06 + .04 * k, .86 + .5 * k + .012 * math.sin(gt * 14) * g, .24 + .05 * k]
        P[COUDEG] = [-.3, .82, .12]
        P[MAING] = [-.08, .9, .28]
        P[TETE][2] -= .03 * k
        P[TETE][1] += .006 * k
    elif geste == 'table_d':
        # V15 : attraper / reposer quelque chose sur une table basse à droite (assis)
        k = min(1.0, gt / .4)
        k = k * k * (3 - 2 * k)
        P[COUDED] = [.36 + .06 * k, .8 - .04 * k, .12 + .2 * k]
        P[MAIND] = [.26 + .22 * k, .74 - .02 * k, .2 + .32 * k]
        P[TORSE][2] += .1 * k
        P[TORSE][0] += .04 * k
        P[TETE][2] += .1 * k
        P[TETE][0] += .05 * k
    elif geste == 'attrape':
        k = math.sin(min(1.0, gt / .45) * math.pi)
        P[COUDED] = [.28, .95 + .1 * k, .2 + .2 * k]
        P[MAIND] = [.18, 1.0 + .15 * k, .32 + .35 * k]
        P[TORSE][2] += .08 * k
    elif geste == 'payer':
        k = math.sin(min(1.0, gt / .5) * math.pi)
        P[COUDED] = [.27, .9, .22]
        P[MAIND] = [.12, .98, .34 + .22 * k]
    elif geste == 'menottes':
        P[COUDEG], P[COUDED] = [-.3, .82, -.12], [.3, .82, -.12]
        P[MAING], P[MAIND] = [-.06, .66, -.24], [.06, .66, -.24]
    elif geste == 'coup':
        k = math.sin(min(1.0, gt / .32) * math.pi)
        P[COUDED] = [.27, 1.04, .14 + .2 * k]
        P[MAIND] = [.16 - .06 * k, 1.12, .3 + .42 * k]
        P[COUDEG] = [-.3, .98, .15]
        P[MAING] = [-.2, 1.1, .3]
        P[TORSE][2] += .07 * k
        P[TORSE][0] -= .04 * k
    elif geste == 'calin':
        P[COUDEG], P[COUDED] = [-.4, 1.0, .25], [.4, 1.0, .25]
        P[MAING], P[MAIND] = [-.14, 1.02, .5], [.14, 1.02, .5]
        P[TORSE][2] += .06
    elif geste == 'fume':
        # la clope monte a la bouche, on tire (la poitrine se gonfle), elle redescend
        u = gt % 2.2
        k = min(1.0, u / .35) if u < 1.0 else max(0.0, 1.0 - (u - 1.0) / .4)
        k = k * k * (3 - 2 * k)
        P[COUDED] = [.36, .86 + .17 * k, .1 + .06 * k]
        P[MAIND] = [.22 - .05 * k, .8 + .47 * k, .22 + .08 * k]          # les doigts à côté de la bouche
        if .35 < u < 1.0:
            for i in (TORSE, EPG, EPD):
                P[i][1] += .012
        P[TETE][2] += .01 * k
    elif geste == 'briquet':
        # on lève le briquet devant soi pour regarder la flamme (le pouce sur la molette)
        w = math.sin(t * 2.3) * .01
        P[COUDED] = [.32, .9, .2]
        P[MAIND] = [.16, 1.04 + w, .44]
        P[TETE][2] += .04
        P[TETE][1] -= .03
    elif geste == 'roule':
        b = math.sin(t * 5) * .012
        P[COUDEG], P[COUDED] = [-.3, .8, .14], [.3, .8, .14]
        P[MAING], P[MAIND] = [-.08, .74 + b, .3], [.08, .74 - b, .3]
        P[TETE][2] += .07
        P[TETE][1] -= .05
        P[TORSE][2] += .04
    elif geste == 'poches':
        P[COUDEG], P[COUDED] = [-.35, .78, -.07], [.35, .78, -.07]
        P[MAING], P[MAIND] = [-.21, .6, .05], [.21, .6, .05]
    elif geste == 'gratte':
        P[COUDED] = [.36, 1.22, .08]
        P[MAIND] = [.08 + math.sin(t * 15) * .02, 1.6, -.02]
        P[TETE][0] -= .02
    elif geste == 'montre':
        P[COUDEG] = [-.32, .9, .14]
        P[MAING] = [-.05, .96, .3]
        P[TETE][2] += .05
        P[TETE][1] -= .03
    elif geste == 'selfie':
        P[COUDED] = [.32, 1.2, .25]
        P[MAIND] = [.24, 1.42, .52]
        P[COUDEG] = [-.3, 1.0, .1]
        P[MAING] = [-.14, 1.3, .16]                            # le V de la victoire pres du visage
        P[TETE][0] += .04
        P[TETE][2] += .02
    elif geste == 'hausse':
        for i in (EPG, EPD):
            P[i][1] += .05
        P[COUDEG], P[COUDED] = [-.36, .8, .05], [.36, .8, .05]
        P[MAING], P[MAIND] = [-.42, .86, .22], [.42, .86, .22]
        P[TETE][0] += .02
    elif geste == 'rire':
        b = abs(math.sin(t * 9))
        P[TORSE][2] -= .03 + .02 * b
        P[TETE][2] -= .06
        P[TETE][1] += .01 * b
        P[COUDEG] = [-.3, .8, .12]
        P[MAING] = [-.08, .74, .24]                            # main sur le ventre
    elif geste == 'danse_ivre':
        w = math.sin(t * 4)
        P[MAING] = [-.45 + .1 * w, 1.1 + .25 * math.sin(t * 6), .1]
        P[MAIND] = [.45 + .1 * w, 1.1 + .25 * math.sin(t * 6 + 2), .1]
        P[COUDEG], P[COUDED] = [-.4, 1.05, .05], [.4, 1.05, .05]
        P[TETE][0] += w * .08
        P[TORSE][0] += w * .05
    # ------------------------------------------------------------------------------------------------------
    # V29 : un geste à soi pour chaque action. Chaque geste suit les phases d'un vrai geste humain (McNeill,
    # Kendon) : PRÉPARATION (la main va se placer, parfois avec un petit élan dans l'autre sens = anticipation),
    # TEMPS FORT (le mouvement qui veut dire quelque chose), MAINTIEN, puis RETOUR au repos (pose() s'en charge
    # en douceur avec la durée du geste). Les transitions sont « lentes au départ, lentes à l'arrivée ».
    elif geste == 'crie':
        # mains en porte-voix : on inspire (épaules qui montent, buste en arrière) puis on crie en avançant
        k = _seg(gt, 0.0, .22)
        cr = _seg(gt, .2, .34) * (1.0 - .35 * _seg(gt, .7, 1.1))
        P[COUDEG], P[COUDED] = [-.26, .86 + .1 * k, .14 + .06 * k], [.26, .86 + .1 * k, .14 + .06 * k]
        P[MAING], P[MAIND] = [-.06, .9 + .36 * k, .2 + .1 * k], [.06, .9 + .36 * k, .2 + .1 * k]
        P[EPG][1] += .025 * k * (1 - cr)
        P[EPD][1] += .025 * k * (1 - cr)
        P[TORSE][2] += -.04 * k * (1 - cr) + .07 * cr
        P[TETE][2] += -.03 * k * (1 - cr) + .08 * cr
        P[TETE][1] += .02 * cr
    elif geste == 'crie_joie':
        # poing levé qui pompe (« WOUHOU ! »), tête en arrière
        k = _seg(gt, 0.0, .18)
        pump = abs(math.sin(gt * 9.0)) * _seg(gt, .2, .3)
        P[COUDED] = [.36, 1.12 + .12 * k, .06]
        P[MAIND] = [.3, 1.3 + .3 * k + .06 * pump, .08]
        P[COUDEG] = [-.36, .8, .06]
        P[MAING] = [-.3, .82 + .05 * pump, .18]
        P[TETE][2] -= .05 * k
        P[TORSE][2] -= .03 * k
        P[TETE][1] += .015 * pump
    elif geste == 'insulte':
        # la main recule (élan), puis le doigt pointe l'autre ; menton en avant, buste penché
        k = _seg(gt, .06, .26)
        a = _seg(gt, 0.0, .08) * (1.0 - k)
        beat = math.sin(gt * 7.0) * .025 * _seg(gt, .3, .4)
        P[COUDED] = [.32, .98 + .04 * k, .14 + .12 * k - .06 * a]
        P[MAIND] = [.2, 1.1 + .04 * k + beat, .3 + .3 * k - .12 * a]
        P[COUDEG] = [-.34, .78, 0.0]
        P[MAING] = [-.3, .62, .08]
        P[TORSE][2] += .07 * k
        P[TETE][2] += .09 * k
        P[TETE][1] += .015 * k
    elif geste == 'pique':
        # vol : la main part vite chercher en bas devant, puis file se cacher dans le dos ; on regarde autour
        r = _seg(gt, 0.0, .14)
        b = _seg(gt, .22, .42)
        P[COUDED] = _mx(_mx(P[COUDED], [.3, .86, .16], r), [.3, .82, -.12], b)
        P[MAIND] = _mx(_mx(P[MAIND], [.18, .84, .5], r), [.14, .66, -.26], b)
        P[TORSE][2] += .1 * r * (1.0 - b)
        P[TETE][2] += .06 * r * (1.0 - b)
        P[TETE][0] += .06 * b * math.sin(gt * 7.0)
    elif geste == 'tend':
        # donner : petit recul, le bras se tend paume vers le haut, on se penche un peu vers l'autre
        k = _seg(gt, .06, .34)
        a = _seg(gt, 0.0, .07) * (1.0 - _seg(gt, .07, .2))
        P[COUDED] = [.3, .86 + .08 * k, .14 + .16 * k - .04 * a]
        P[MAIND] = [.16, .9 + .1 * k, .3 + .32 * k - .06 * a]
        P[TORSE][2] += .05 * k
        P[TETE][2] += .04 * k
        P[TETE][1] -= .02 * k
    elif geste == 'renifle':
        # l'index bouche une narine, la tête plonge... et remonte d'un coup en reniflant (épaules qui sautent)
        k = _seg(gt, 0.0, .2)
        up = _seg(gt, .45, .58)
        sn = _seg(gt, .38, .46) * (1.0 - _seg(gt, .56, .9))
        P[COUDED] = [.26, .84 + .1 * k, .16 + .06 * k]          # coude bas devant (pas « en aile de poulet »)
        P[MAIND] = [.06, .9 + .42 * k, .26]
        P[TORSE][2] += .1 * k * (1.0 - up)
        P[TETE][2] += .1 * k * (1.0 - up) - .08 * up * (1.0 - _seg(gt, .8, 1.2))
        P[TETE][1] -= .04 * k * (1.0 - up)
        P[EPG][1] += .03 * sn
        P[EPD][1] += .03 * sn
    elif geste == 'frotte_nez':
        # V30 : après une trace, l'index frotte sous le nez de gauche à droite (et essuie la poudre), la tête recule
        k = _seg(gt, 0.0, .2) * (1.0 - _seg(gt, .75, .95))
        w = math.sin(gt * 26.0) * .025 * _seg(gt, .2, .3)
        P[COUDED] = [.27, .86 + .08 * k, .16 + .06 * k]
        P[MAIND] = [.03 + w, .9 + .38 * k, .27]
        P[TETE][2] -= .015 * k
        P[TETE][1] += .005 * k
    elif geste == 'mange':
        # croquer : la main monte à la bouche, redescend un peu ; la mâchoire mâche (la tête bouge à peine)
        k = _seg(gt, 0.0, .25) * (1.0 - .6 * _seg(gt, .55, .8))
        ch = math.sin(gt * 11.0) * .008 * _seg(gt, .3, .4)
        P[COUDED] = [.27, .84 + .1 * k, .16 + .06 * k]
        P[MAIND] = [.1, .9 + .38 * k, .26 + .02 * k]
        P[COUDEG] = [-.3, .84, .12]
        P[MAING] = [-.12, .9, .26]
        P[TETE][2] += .04 * k
        P[TETE][1] += ch
    elif geste == 'avale':
        # un cachet : la main à la bouche, puis la tête part en arrière pour avaler
        k = _seg(gt, 0.0, .2) * (1.0 - _seg(gt, .4, .6))
        b = _seg(gt, .35, .55) * (1.0 - _seg(gt, .9, 1.2))
        P[COUDED] = [.27, .84 + .1 * k, .16 + .06 * k]
        P[MAIND] = [.08, .88 + .42 * k, .27]
        P[TETE][2] -= .12 * b
        P[TETE][1] += .01 * b
        P[TORSE][2] -= .03 * b
    elif geste == 'langue':
        # un buvard sur la langue : la main reste devant la bouche, la tête s'avance un peu
        k = _seg(gt, 0.0, .25) * (1.0 - _seg(gt, .8, 1.0))
        P[COUDED] = [.27, .84 + .1 * k, .16 + .06 * k]
        P[MAIND] = [.07, .88 + .42 * k, .28]
        P[TETE][2] += .04 * k
    elif geste == 'drague':
        # main sur la hanche, l'autre ouverte qui accompagne la phrase ; tête penchée, hanche qui sort
        k = _seg(gt, 0.0, .3)
        P[COUDEG] = [-.42, .8, -.04]
        P[MAING] = [-.22, .62, -.02]
        P[COUDED] = [.32, .88 + .06 * k, .16]
        P[MAIND] = [.2, .98 + .08 * k + .02 * math.sin(gt * 3.0), .34]
        P[TORSE][2] += .05 * k
        P[TORSE][0] += .03 * k
        P[TETE][0] += .05 * k
        P[TETE][2] += .04 * k
        P[BASSIN][0] -= .03 * k
    elif geste == 'reflechit':
        # philosopher : main au menton, l'autre bras sous le coude ; puis l'index se lève (« et si... »)
        k = _seg(gt, 0.0, .35)
        idx = _seg(gt, .9, 1.1)
        P[COUDEG] = [-.3, .8, .14]
        P[MAING] = [.06, .84, .24]
        P[COUDED] = [.24, .86 + .1 * idx, .2]
        P[MAIND] = [.06 + .1 * idx, 1.26 + .1 * idx, .2 + .04 * idx]
        P[TETE][2] -= .03 * k
        P[TETE][1] += .01 * k
        P[TETE][0] += .03 * math.sin(gt * .8)
    elif geste == 'raconte':
        # raconter sa vie : les deux mains ouvertes qui dessinent l'histoire, en rythme
        a = math.sin(gt * 4.2 + graine)
        b = math.sin(gt * 2.3 + 1.0 + graine)
        P[COUDEG] = [-.38, .86 + .04 * a, .12]
        P[MAING] = [-.36 - .08 * b, .98 + .08 * a, .3]
        P[COUDED] = [.38, .86 - .04 * a, .12]
        P[MAIND] = [.36 + .08 * b, .98 - .06 * a, .3]
        P[TORSE][2] += .03
        P[TETE][1] += .015 * math.sin(gt * 5.0)
        P[TETE][0] += .03 * b
    elif geste == 'declame':
        # un poème : main sur le cœur, l'autre bras vers le ciel, le regard en l'air
        k = _seg(gt, 0.0, .4)
        sw = math.sin(gt * 1.5) * .02
        P[COUDEG] = [-.28, .86, .16]
        P[MAING] = [-.06, .96, .2]
        P[COUDED] = [.42, 1.1 + .1 * k, .12]
        P[MAIND] = [.52, 1.3 + .2 * k + sw, .2]
        P[TETE][2] -= .06 * k
        P[TORSE][2] -= .03 * k
        P[TORSE][0] += sw
    elif geste == 'pointe':
        # « regarde là-bas ! » : le bras se tend sur le côté, la tête suit
        k = _seg(gt, .05, .25)
        P[COUDED] = [.4, 1.02 + .06 * k, .06 + .06 * k]
        P[MAIND] = [.62, 1.14 + .06 * k, .22 + .08 * k]
        P[COUDEG] = [-.34, .8, .02]
        P[MAING] = [-.32, .62, .08]
        P[TETE][0] += .08 * k
        P[TORSE][0] += .02 * k
    elif geste == 'toque':
        # frapper à une porte : le poing se lève et cogne trois fois
        k = _seg(gt, 0.0, .2)
        kn = max(0.0, math.sin(gt * 16.0)) ** 2 * _seg(gt, .2, .25) * (1.0 - _seg(gt, .95, 1.05))
        P[COUDED] = [.3, 1.0 + .08 * k, .16 + .1 * k]
        P[MAIND] = [.12, 1.12 + .06 * k, .36 + .1 * k + .07 * kn]
        P[TETE][2] += .03 * k
    elif geste == 'poignee':
        # une poignée de porte : on tend la main, on attrape, on tourne
        k = _seg(gt, 0.0, .25)
        tr = _seg(gt, .3, .5)
        P[COUDED] = [.3, .84 + .04 * k, .14 + .14 * k]
        P[MAIND] = [.18 + .02 * tr, .82 + .04 * k - .02 * tr, .34 + .26 * k]
        P[TORSE][2] += .06 * k
        P[TETE][2] += .04 * k
    elif geste == 'ramasse':
        # ramasser par terre : on plie les genoux (le dos reste à peu près droit), la main va au sol, on remonte
        d = _seg(gt, 0.0, .35) * (1.0 - _seg(gt, .6, .95))
        for i in (BASSIN, HANCHEG, HANCHED):
            P[i][1] -= .24 * d
            P[i][2] -= .08 * d
        for i in (GENOUG, GENOUD):
            P[i][1] -= .08 * d
            P[i][2] += .16 * d
        for i, dy, dz in ((TORSE, .32, .2), (TETE, .38, .3), (EPG, .34, .2), (EPD, .34, .22)):
            P[i][1] -= dy * d
            P[i][2] += dz * d
        P[COUDED] = [.28, .76 - .5 * d, .1 + .26 * d]          # le bras droit descend jusqu'au sol
        P[MAIND] = [.22, .53 - .45 * d, .04 + .4 * d]
        P[COUDEG] = [-.31, .76 - .3 * d, .01 + .16 * d]
        P[MAING] = [-.3, .53 - .22 * d, .04 + .24 * d]
    elif geste == 'photo':
        # prendre une photo : le téléphone à deux mains devant soi, à bout de bras ; clic
        k = _seg(gt, 0.0, .3)
        clic = _seg(gt, .6, .65) * (1.0 - _seg(gt, .7, .8))
        P[COUDEG], P[COUDED] = [-.28, .86 + .04 * k, .22], [.28, .86 + .04 * k, .22]
        P[MAING] = [-.1, .98 + .16 * k, .42 + .06 * k]
        P[MAIND] = [.1, .98 + .16 * k - .01 * clic, .42 + .06 * k]
        P[TETE][2] += .02 * k
    elif geste == 'salut':
        # coucou : la main se lève à côté de la tête et fait des petits signes
        k = _seg(gt, 0.0, .25)
        w = math.sin(gt * 12.0) * .05 * _seg(gt, .25, .3)
        P[COUDED] = [.4, 1.1 + .06 * k, .06]
        P[MAIND] = [.38 + w, 1.36 + .08 * k, .12]
        P[TETE][0] += .02 * k
    elif geste == 'degout':
        # beurk : on recule, la main devant le nez, la tête se détourne
        k = _seg(gt, 0.0, .2)
        P[TORSE][2] -= .06 * k
        P[TETE][2] -= .08 * k
        P[TETE][0] -= .07 * k
        P[BASSIN][2] -= .03 * k
        P[COUDED] = [.26, .86 + .08 * k, .18]
        P[MAIND] = [.06, 1.1 + .2 * k, .26]
    elif geste == 'pointe_rire':
        # on montre du doigt en se tenant le ventre de rire
        b = abs(math.sin(gt * 9.0))
        k = _seg(gt, 0.0, .2)
        P[COUDED] = [.36, .9 + .1 * k, .12]
        P[MAIND] = [.32, .9 + .16 * k + .02 * b, .2 + .26 * k]
        P[COUDEG] = [-.3, .8, .12]
        P[MAING] = [-.08, .74, .24]
        P[TORSE][2] -= (.03 + .02 * b) * k
        P[TETE][2] -= .05 * k
        P[TETE][1] += .01 * b * k
    elif geste == 'choc':
        # choqué : les deux mains devant la bouche, petit recul
        k = _seg(gt, 0.0, .15)
        P[COUDEG], P[COUDED] = [-.26, .88 + .08 * k, .18], [.26, .88 + .08 * k, .18]
        P[MAING], P[MAIND] = [-.07, 1.18 + .1 * k, .28], [.07, 1.18 + .1 * k, .28]
        P[TORSE][2] -= .04 * k
        P[TETE][2] -= .04 * k
    elif geste == 'trinque':
        # santé ! le verre se lève devant soi, petit coup en avant, puis on boit (boire prend le relais)
        k = _seg(gt, 0.0, .25)
        tk = _seg(gt, .3, .38) * (1.0 - _seg(gt, .4, .55))
        P[COUDED] = [.34, .96 + .16 * k, .16 + .06 * k]
        P[MAIND] = [.2, 1.08 + .24 * k, .36 + .1 * k + .06 * tk]
        P[TETE][1] += .01 * k
    elif geste == 'applaudit':
        # on applaudit : les mains se rencontrent devant la poitrine, vite
        c = abs(math.sin(gt * 11.0))
        k = _seg(gt, 0.0, .2)
        P[COUDEG], P[COUDED] = [-.3, .86 + .06 * k, .16], [.3, .86 + .06 * k, .16]
        P[MAING] = [-.05 - .09 * c, .98 + .04 * k, .32]
        P[MAIND] = [.05 + .09 * c, .98 + .04 * k, .32]
    elif geste == 'planque':
        # planquer dans le caleçon : la main plonge devant le bassin, la tête regarde à gauche, à droite
        k = _seg(gt, 0.0, .25) * (1.0 - _seg(gt, .8, 1.0))
        P[COUDED] = [.3, .76, .1 + .06 * k]
        P[MAIND] = [.08, .6 - .06 * k, .16]
        P[TETE][0] += .09 * math.sin(gt * 6.0) * k
        P[TORSE][2] += .03 * k
    elif geste == 'fouille':
        # fouiller ses poches : poches de devant, puis de derrière
        a = _seg(gt, .5, .65)
        tp = math.sin(gt * 14.0) * .012
        P[COUDEG] = [-.36, .76, .02 - .14 * a]
        P[COUDED] = [.36, .76, .02 - .14 * a]
        P[MAING] = [-.22, .6 + tp, .1 - .24 * a]
        P[MAIND] = [.22, .6 - tp, .1 - .24 * a]
        P[TETE][2] += .07
        P[TETE][1] -= .04
    elif geste == 'mou':
        pass
    return P


# ---------------------------------------------------------------------------
#  DANSES (10 styles inspires de vraies danses). ivre : 0 -> 1, plus on est bourre,
#  plus la danse part n'importe comment (bras dans tous les sens, rythme en vrac, ca tangue).
# ---------------------------------------------------------------------------
DANSES = [
    ('tecktonik', 'Tecktonik'), ('shuffle', 'Shuffle'), ('jumpstyle', 'Jumpstyle'), ('hakken', 'Hakken'),
    ('disco', 'Disco'), ('robot', 'Robot'), ('pogo', 'Pogo'), ('macarena', 'Macarena'),
    ('canard', 'Danse des canards'), ('vogue', 'Voguing'),
]
NOMS_DANSES = dict(DANSES)
IVRE = [0.0]         # rempli par le jeu juste avant de calculer la pose de quelqu'un qui danse
ENERGIE = [1.0]      # V15 : sous taz (plateau), il danse plus ample et plus fort que tout le monde


_BRAS_D = (EPD, COUDED, MAIND)
_BRAS_G = (EPG, COUDEG, MAING)


def pose(etat, t, phase=0.0, vit=0.0, course=0.0, porte=False, geste=None, gt=0.0, graine=0.0, gd=None):
    """renvoie les 15 points cibles (taille 1), reciblees sur le vrai squelette (tableau numpy 15x3).
    geste se terminant par '_g' = le meme geste avec la main gauche. gd = duree du geste : le geste
    arrive et repart en douceur (pas de bras qui saute)."""
    miroir = geste is not None and geste.endswith('_g')
    g = geste[:-2] if miroir else geste
    P = _pose_brute(etat, t, phase, vit, course, porte, g, gt, graine)
    fade = 1.0
    if g is not None and gd:
        fade = max(0.0, min(1.0, gt / .22, max(0.0, (gd - gt) / .3)))      # (gt < 0 : le geste attend un peu)
        fade = fade * fade * (3 - 2 * fade)
    if g is not None and (miroir or fade < 1.0):
        B = _pose_brute(etat, t, phase, vit, course, porte, None, gt, graine)
        if miroir:
            for a, b in zip(_BRAS_D, _BRAS_G):
                pa, pb = P[a], P[b]
                P[b] = [-pa[0], pa[1], pa[2]]
                P[a] = [-pb[0], pb[1], pb[2]]
            P[TETE][0] = 2 * B[TETE][0] - P[TETE][0]
        if fade < 1.0:
            P = [[b[0] + (p[0] - b[0]) * fade, b[1] + (p[1] - b[1]) * fade, b[2] + (p[2] - b[2]) * fade]
                 for p, b in zip(P, B)]
    P = np.array(P, dtype=np.float64)
    mode = 1 if etat in ASSIS else 0
    guidon = etat in GUIDON
    vis = (g in VISAGE) and not guidon and fade > .25
    v2 = (g in VISAGE2) and not guidon and fade > .25
    return recibler(P, mode, guidon, (vis and not miroir) or v2, (vis and miroir) or v2)


def recibler(P, mode=0, guidon=False, visage_d=False, visage_g=False):
    out = np.empty_like(P)
    if _PR is not None:
        _PR.recibler(P, out, OS_M, OS_PAR, OS_ENF, DELTA_BASSIN, L_BRAS_N, L_AVB_N, L_CUISSE_N, L_TIBIA_N,
                     K_TETE, mode, guidon, visage_d, visage_g)
        return out
    return _recibler_py(P, mode, guidon, visage_d, visage_g)


def _ik(A, T, pole, l1, l2):
    d = T - A
    L = float(np.linalg.norm(d))
    L = min(max(L, abs(l1 - l2) + 1e-4), l1 + l2 - 1e-4)
    n = d / max(1e-9, float(np.linalg.norm(d)))
    a = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    h = math.sqrt(max(0.0, l1 * l1 - a * a))
    p = pole - A
    p = p - n * float(np.dot(p, n))
    pn = float(np.linalg.norm(p))
    p = p / pn if pn > 1e-9 else np.array([0.0, 0.0, 1.0])
    return A + n * a + p * h, A + n * L


def _recibler_py(P, mode, guidon, visage_d, visage_g):
    out = np.empty_like(P)
    out[BASSIN] = P[BASSIN]
    if mode == 0:
        out[BASSIN, 1] += DELTA_BASSIN
    for k in range(len(OS)):
        a, b = OS_PAR[k], OS_ENF[k]
        out[b] = out[a] + OS_M[k] @ (P[b] - P[a])
    if mode == 0:
        f_old = min(P[PIEDG, 1], P[PIEDD, 1])
        if f_old < .16:
            out[:, 1] += f_old - min(out[PIEDG, 1], out[PIEDD, 1])
    else:
        for h, g, f in ((HANCHEG, GENOUG, PIEDG), (HANCHED, GENOUD, PIEDD)):
            out[g], out[f] = _ik(out[h], P[f], out[g], L_CUISSE_N, L_TIBIA_N)
    for side, (e, c, m) in ((0, (EPG, COUDEG, MAING)), (1, (EPD, COUDED, MAIND))):
        if guidon:
            out[c], out[m] = _ik(out[e], P[m], out[c], L_BRAS_N, L_AVB_N)
        elif (visage_d and side == 1) or (visage_g and side == 0):
            T = out[TETE] + (P[m] - P[TETE]) * K_TETE
            out[c], out[m] = _ik(out[e], T, out[c], L_BRAS_N, L_AVB_N)
    return out


try:
    import physique_rapide as _PR_mod
    _PR = _PR_mod if _PR_mod.DISPO else None
except Exception:
    _PR = None


def _bras(P, side, main, coude):
    i_m, i_c = (MAING, COUDEG) if side < 0 else (MAIND, COUDED)
    P[i_m] = list(main)
    P[i_c] = list(coude)


def _ampli_danse(P, a, t):
    """amplifie les mouvements de danse (bras, tête, rebond) autour de la pose de repos : il se donne à fond."""
    R = REPOS_ANCIEN
    for i in (COUDEG, COUDED, MAING, MAIND, TETE):
        for c in range(3):
            P[i][c] = R[i][c] + (P[i][c] - R[i][c]) * a
    b = abs(math.sin(t * 2 * math.pi * 2.2)) * .05 * (a - 1) * 2
    for i in range(len(P)):
        P[i][1] += b if i not in (PIEDG, PIEDD) else 0.0
    P[TETE][1] += .02 * math.sin(t * 2 * math.pi * 4.4) * (a - 1)
    return P


def pose_danse(style, t, g=0.0, ivre=0.0):
    P = [list(p) for p in REPOS_ANCIEN]
    # rythme qui se decale quand on est bourre
    t2 = t + ivre * (math.sin(t * .7 + g) * .35 + math.sin(t * 1.9 + g * 2) * .15)
    bpm = {'hakken': 180, 'jumpstyle': 150, 'tecktonik': 132, 'shuffle': 128, 'pogo': 160, 'robot': 110,
           'macarena': 103, 'disco': 116, 'canard': 120, 'vogue': 124}.get(style, 125)
    b = t2 * bpm / 60.0 * math.pi * 2          # un tour par temps
    s1, c1 = math.sin(b), math.cos(b)
    s2 = math.sin(b / 2)
    up = 0.0                                    # rebond vertical de tout le corps
    if style == 'tecktonik':
        # bras qui tracent des cercles devant le visage, l'un apres l'autre
        for side, ph in ((-1, 0.0), (1, math.pi)):
            a = b / 2 + ph
            _bras(P, side, (side * (.14 + .2 * math.cos(a)), 1.25 + .2 * math.sin(a), .32),
                  (side * .36, 1.08 + .08 * math.sin(a), .16))
        up = abs(s1) * .04
        P[PIEDG][2] += .06 * s2
        P[PIEDD][2] -= .06 * s2
    elif style == 'shuffle':
        # pieds qui glissent en dedans / dehors, genoux qui montent (running man + T-step)
        k = s2
        P[PIEDG] = [-.12 - .1 * k, .08 + max(0, s1) * .12, .1 * c1]
        P[PIEDD] = [.12 + .1 * k, .08 + max(0, -s1) * .12, -.1 * c1]
        P[GENOUG] = [-.13 - .06 * k, .36 + max(0, s1) * .14, .12]
        P[GENOUD] = [.13 + .06 * k, .36 + max(0, -s1) * .14, .12]
        _bras(P, -1, (-.32, .78 + .1 * s1, .2), (-.33, .82, .05))
        _bras(P, 1, (.32, .78 - .1 * s1, .2), (.33, .82, .05))
        up = abs(s1) * .03
    elif style == 'jumpstyle':
        # coups de pied devant en alternance + gros sauts, bras qui pompent vers le bas
        k = math.sin(b / 2)
        up = max(0.0, s1) * .14
        P[PIEDG] = [-.12, .08 + max(0, k) * .3, max(0, k) * .45]
        P[PIEDD] = [.12, .08 + max(0, -k) * .3, max(0, -k) * .45]
        P[GENOUG] = [-.13, .36 + max(0, k) * .22, .1 + max(0, k) * .25]
        P[GENOUD] = [.13, .36 + max(0, -k) * .22, .1 + max(0, -k) * .25]
        _bras(P, -1, (-.24, .9 - .25 * abs(s1), .3), (-.33, .86, .1))
        _bras(P, 1, (.24, .9 - .25 * abs(s1), .3), (.33, .86, .1))
    elif style == 'hakken':
        # pieds qui martelent tres vite, poings qui frappent l'air
        P[PIEDG] = [-.12 + .05 * s1, .08 + max(0, s1) * .18, .12 * c1]
        P[PIEDD] = [.12 + .05 * s1, .08 + max(0, -s1) * .18, -.12 * c1]
        P[GENOUG][1] += max(0, s1) * .12
        P[GENOUD][1] += max(0, -s1) * .12
        _bras(P, -1, (-.2, 1.1 + .25 * max(0, s1), .3), (-.32, 1.0, .1))
        _bras(P, 1, (.2, 1.1 + .25 * max(0, -s1), .3), (.32, 1.0, .1))
        up = abs(c1) * .03
    elif style == 'disco':
        # le doigt vers le ciel, puis en bas de l'autre cote (Saturday Night Fever)
        k = 1 if math.sin(b / 4) > 0 else -1
        _bras(P, 1, (.42 if k > 0 else -.15, 1.65 if k > 0 else .5, .1), (.34, 1.25 if k > 0 else .78, .05))
        _bras(P, -1, (-.25, .7, .15), (-.33, .78, .05))
        P[BASSIN][0] += .06 * s1
        P[TORSE][0] -= .03 * s1
        up = abs(s1) * .02
    elif style == 'robot':
        # mouvements saccades : on ne change de position qu'a chaque temps
        step = int(b / math.pi) % 4
        poses = [((-.3, 1.0, .3), (-.3, 1.0, .05), (.3, .76, .02), (.3, .76, .02)),
                 ((-.3, 1.24, .02), (-.33, 1.0, .02), (.3, 1.0, .3), (.3, 1.0, .05)),
                 ((-.05, 1.0, .3), (-.3, 1.0, .1), (.05, 1.0, .3), (.3, 1.0, .1)),
                 ((-.3, .76, .02), (-.3, .76, .02), (.3, 1.24, .02), (.33, 1.0, .02))]
        mg, cg, md, cd = poses[step]
        _bras(P, -1, mg, cg)
        _bras(P, 1, md, cd)
        P[TETE][0] += (.05, -.05, 0, 0)[step]
    elif style == 'pogo':
        # sauts sur place, bras en l'air qui battent
        up = max(0.0, s1) * .2
        _bras(P, -1, (-.3 - .1 * c1, 1.6, .05), (-.36, 1.25, 0))
        _bras(P, 1, (.3 + .1 * c1, 1.6, .05), (.36, 1.25, 0))
        P[PIEDG][1] += max(0, s1) * .05
        P[PIEDD][1] += max(0, s1) * .05
    elif style == 'macarena':
        # sequence de 8 temps : bras devant, paumes, epaules, nuque, hanches...
        step = int(b / math.pi) % 8
        main = [((-.2, 1.0, .45), (.2, 1.0, .45)), ((-.2, 1.0, .45), (.2, 1.0, .45)),
                ((.2, 1.05, .1), (-.2, 1.05, .1)), ((-.12, 1.5, -.12), (.12, 1.5, -.12)),
                ((-.15, .66, .1), (.15, .66, .1)), ((-.15, .62, -.1), (.15, .62, -.1)),
                ((-.15, .62, -.1), (.15, .62, -.1)), ((-.3, .9, .2), (.3, .9, .2))][step]
        _bras(P, -1, main[0], (-.33, .98, .1))
        _bras(P, 1, main[1], (.33, .98, .1))
        P[BASSIN][0] += .05 * s1 if step >= 4 else 0
    elif style == 'canard':
        # mains en bec qui claquent, coudes qui battent, petite flexion
        bec = .04 * (1 + s1)
        _bras(P, -1, (-.15, 1.15, .22 + bec), (-.38 - .08 * abs(s1), 1.0, -.05))
        _bras(P, 1, (.15, 1.15, .22 + bec), (.38 + .08 * abs(s1), 1.0, -.05))
        k = (step := int(b / math.pi) % 8) >= 4
        up = -.08 if k else 0.0
        P[BASSIN][0] += .04 * s1 if k else 0
    elif style == 'vogue':
        # les mains encadrent le visage, poses nettes, hanches qui roulent
        step = int(b / math.pi) % 4
        f = [((-.12, 1.5, .2), (.12, 1.5, .2)), ((-.2, 1.3, .25), (.35, 1.62, .0)),
             ((-.35, 1.62, 0.0), (.2, 1.3, .25)), ((-.1, 1.36, .3), (.1, 1.56, .3))][step]
        _bras(P, -1, f[0], (-.3, 1.2, .1))
        _bras(P, 1, f[1], (.3, 1.2, .1))
        P[BASSIN][0] += .05 * s1
    # rebond commun
    for i in range(NP):
        P[i][1] += up
    if up > 0:
        for i in (PIEDG, PIEDD):
            P[i][1] = max(P[i][1], .08 + up * .8)
    # BOURRE : ca part dans tous les sens
    if ivre > .02:
        n = lambda a, b_: math.sin(t * a + g * b_) * .6 + math.sin(t * a * 2.3 + g * b_ * 1.7) * .4
        for i, (amp, fa) in ((MAING, (.22, 2.1)), (MAIND, (.22, 2.4)), (COUDEG, (.12, 1.7)), (COUDED, (.12, 1.9)),
                             (PIEDG, (.08, 1.3)), (PIEDD, (.08, 1.5)), (TETE, (.07, .9)), (TORSE, (.05, .7))):
            P[i][0] += n(fa, i + 1) * amp * ivre
            P[i][2] += n(fa * 1.13, i + 3) * amp * ivre
            if i in (MAING, MAIND):
                P[i][1] += n(fa * 1.4, i + 5) * amp * ivre
        lean = n(.5, 9) * .1 * ivre
        for i in (TORSE, TETE, EPG, EPD, COUDEG, COUDED, MAING, MAIND):
            P[i][0] += lean * (P[i][1] - .6)
        if ivre > .6 and math.sin(t * .37 + g) > .7:
            # moment de grace : les deux bras en l'air n'importe comment
            _bras(P, -1, (-.45 + .1 * s1, 1.55, .1 * c1), (-.4, 1.2, 0))
            _bras(P, 1, (.45 - .1 * s1, 1.5, -.1 * c1), (.4, 1.2, 0))
    return P
