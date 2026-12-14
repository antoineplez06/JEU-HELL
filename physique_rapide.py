# -*- coding: utf-8 -*-
"""
Version compilee (numba) du coeur de la physique des persos : les contraintes de longueur
(os, articulations) resolues plusieurs fois par image. Environ 10 fois plus rapide que numpy.
Si numba n'est pas installe, la physique utilise la version numpy (memes resultats).
"""
import sys
import numpy as np

_CACHE = not getattr(sys, 'frozen', False)     # dans le .exe, pas de cache numba (il n'a pas les fichiers source)
try:
    from numba import njit
    DISPO = True
except Exception:          # numba absent : on garde numpy
    DISPO = False

if DISPO:
    @njit(cache=_CACHE, fastmath=True)
    def contraintes(X, CI, CJ, REST, WI, WJ, MINI, iters, rad):
        n = CI.shape[0]
        npt = X.shape[0]
        for _ in range(iters):
            for k in range(n):
                i = CI[k]
                j = CJ[k]
                dx = X[j, 0] - X[i, 0]
                dy = X[j, 1] - X[i, 1]
                dz = X[j, 2] - X[i, 2]
                L = (dx * dx + dy * dy + dz * dz) ** .5
                if L < 1e-6:
                    L = 1e-6
                diff = (L - REST[k]) / L
                if MINI[k] and diff > 0.0:
                    diff = 0.0
                cx, cy, cz = dx * diff, dy * diff, dz * diff
                wi, wj = WI[k], WJ[k]
                X[i, 0] += cx * wi
                X[i, 1] += cy * wi
                X[i, 2] += cz * wi
                X[j, 0] -= cx * wj
                X[j, 1] -= cy * wj
                X[j, 2] -= cz * wj
            for p in range(npt):
                if X[p, 1] < rad[p]:
                    X[p, 1] = rad[p]


if DISPO:
    @njit(cache=_CACHE, fastmath=True)
    def _ik_nb(out, ia, ic, im, T0, T1, T2, l1, l2):
        ax, ay, az = out[ia, 0], out[ia, 1], out[ia, 2]
        dx, dy, dz = T0 - ax, T1 - ay, T2 - az
        L0 = (dx * dx + dy * dy + dz * dz) ** .5
        if L0 < 1e-9:
            L0 = 1e-9
        nx, ny, nz = dx / L0, dy / L0, dz / L0
        L = L0
        lo = abs(l1 - l2) + 1e-4
        hi = l1 + l2 - 1e-4
        if L < lo:
            L = lo
        if L > hi:
            L = hi
        a = (l1 * l1 - l2 * l2 + L * L) / (2.0 * L)
        h2 = l1 * l1 - a * a
        h = h2 ** .5 if h2 > 0.0 else 0.0
        px, py, pz = out[ic, 0] - ax, out[ic, 1] - ay, out[ic, 2] - az
        dp = px * nx + py * ny + pz * nz
        px, py, pz = px - nx * dp, py - ny * dp, pz - nz * dp
        pn = (px * px + py * py + pz * pz) ** .5
        if pn > 1e-9:
            px, py, pz = px / pn, py / pn, pz / pn
        else:
            px, py, pz = 0.0, 0.0, 1.0
        out[ic, 0] = ax + nx * a + px * h
        out[ic, 1] = ay + ny * a + py * h
        out[ic, 2] = az + nz * a + pz * h
        out[im, 0] = ax + nx * L
        out[im, 1] = ay + ny * L
        out[im, 2] = az + nz * L

    @njit(cache=_CACHE, fastmath=True)
    def recibler(P, out, M, PAR, ENF, delta, lb, la, lc, lt, kt, mode, guidon, vis_d, vis_g):
        out[0, 0] = P[0, 0]
        out[0, 1] = P[0, 1] + (delta if mode == 0 else 0.0)
        out[0, 2] = P[0, 2]
        for k in range(PAR.shape[0]):
            a = PAR[k]
            b = ENF[k]
            vx = P[b, 0] - P[a, 0]
            vy = P[b, 1] - P[a, 1]
            vz = P[b, 2] - P[a, 2]
            for r in range(3):
                out[b, r] = out[a, r] + M[k, r, 0] * vx + M[k, r, 1] * vy + M[k, r, 2] * vz
        if mode == 0:
            f_old = min(P[13, 1], P[14, 1])
            if f_old < .16:
                sh = f_old - min(out[13, 1], out[14, 1])
                for i in range(15):
                    out[i, 1] += sh
        else:
            _ik_nb(out, 9, 11, 13, P[13, 0], P[13, 1], P[13, 2], lc, lt)
            _ik_nb(out, 10, 12, 14, P[14, 0], P[14, 1], P[14, 2], lc, lt)
        if guidon:
            _ik_nb(out, 3, 5, 7, P[7, 0], P[7, 1], P[7, 2], lb, la)
            _ik_nb(out, 4, 6, 8, P[8, 0], P[8, 1], P[8, 2], lb, la)
        else:
            if vis_d:
                _ik_nb(out, 4, 6, 8, out[2, 0] + (P[8, 0] - P[2, 0]) * kt, out[2, 1] + (P[8, 1] - P[2, 1]) * kt,
                       out[2, 2] + (P[8, 2] - P[2, 2]) * kt, lb, la)
            if vis_g:
                _ik_nb(out, 3, 5, 7, out[2, 0] + (P[7, 0] - P[2, 0]) * kt, out[2, 1] + (P[7, 1] - P[2, 1]) * kt,
                       out[2, 2] + (P[7, 2] - P[2, 2]) * kt, lb, la)
