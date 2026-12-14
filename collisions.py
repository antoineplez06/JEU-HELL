# -*- coding: utf-8 -*-
"""
COLLISIONS : murs, poteaux et gens (grille), obstacles, rayons.
Sorti de nuit_en_ville.py en version 17. « G » est le module principal : G.joueur, G.PERSOS, G.JS...
"""
import sys
import os
import math
from types import SimpleNamespace
import random
from ursina import *
from panda3d.core import Filename, AntialiasAttrib, loadPrcFileData, TransparencyAttrib
import reglages as RG
import perf
import rendu as RD
import formes as F
import physique as Ph
import persos as PS
import decor as D
import ivresse as IVM
import boissons as BO
import numpy as np

G = sys.modules['__main__']


def _grille_decor():
    cle = (len(G.SOLIDS), len(G.CIRCLES), id(G.SOLIDS), id(G.CIRCLES))
    if G._GR['cle'] == cle:
        return
    gs, gc = {}, {}
    for s in G.SOLIDS:
        for i in range(int(math.floor((s[0] - G._GR_M) / 4)), int(math.floor((s[1] + G._GR_M) / 4)) + 1):
            for k in range(int(math.floor((s[2] - G._GR_M) / 4)), int(math.floor((s[3] + G._GR_M) / 4)) + 1):
                gs.setdefault((i, k), []).append(s)
    for c in G.CIRCLES:
        m = c[2] + G._GR_M
        for i in range(int(math.floor((c[0] - m) / 4)), int(math.floor((c[0] + m) / 4)) + 1):
            for k in range(int(math.floor((c[1] - m) / 4)), int(math.floor((c[1] + m) / 4)) + 1):
                gc.setdefault((i, k), []).append(c)
    G._GR.update(cle=cle, s=gs, c=gc)


def _grille_gens():
    f = G.game.get('frame', 0)
    if G._GR['frame'] == f:
        return G._GR['p']
    gp = {}
    for p in G.PERSOS:
        if p.etat != 'ok' or not p.solide or p.role == 'danseur' or not p.actif:
            continue
        gp.setdefault((int(math.floor(p.x / 2)), int(math.floor(p.z / 2))), []).append(p)
    G._GR['p'], G._GR['frame'] = gp, f
    return gp


def resolve(x, z, r, ignore=None):
    if r > G._GR_M - .3:
        return _resolve_complet(x, z, r, ignore)
    _grille_decor()
    ck = (int(math.floor(x / 4)), int(math.floor(z / 4)))
    sols, circs = G._GR['s'].get(ck, ()), G._GR['c'].get(ck, ())
    gp = _grille_gens()
    pi, pk = int(math.floor(x / 2)), int(math.floor(z / 2))
    gens = [p for i in (pi - 1, pi, pi + 1) for k in (pk - 1, pk, pk + 1) for p in gp.get((i, k), ())]
    for _ in range(2):
        for s in sols:
            if not s[4]:
                continue
            cx = min(max(x, s[0]), s[1])
            cz = min(max(z, s[2]), s[3])
            dx, dz = x - cx, z - cz
            d2 = dx * dx + dz * dz
            if d2 < r * r:
                if d2 > 1e-10:
                    d = math.sqrt(d2)
                    x += dx / d * (r - d)
                    z += dz / d * (r - d)
                else:
                    pens = [(x - s[0] + r, -1, 0), (s[1] - x + r, 1, 0), (z - s[2] + r, 0, -1), (s[3] - z + r, 0, 1)]
                    p, sx, sz = min(pens)
                    x += sx * p
                    z += sz * p
        for (cx, cz, cr, _h) in circs:
            dx, dz = x - cx, z - cz
            rr = r + cr
            d2 = dx * dx + dz * dz
            if d2 < rr * rr:
                d = math.sqrt(d2) if d2 > 1e-10 else 1e-5
                if d2 <= 1e-10:
                    dx, dz = 1, 0
                x += dx / d * (rr - d)
                z += dz / d * (rr - d)
        for p in gens:
            if p is ignore:
                continue
            dx, dz = x - p.x, z - p.z
            rr = r + p.radius
            d2 = dx * dx + dz * dz
            if d2 < rr * rr and d2 > 1e-10:
                d = math.sqrt(d2)
                x += dx / d * (rr - d)
                z += dz / d * (rr - d)
    if abs(x) > 200.0:                       # V31 : les pièces loin de la ville (la pharmacie) : pas de bornes
        return x, z
    return min(max(x, -70), 70), min(max(z, -34.6), 57.4)


def _resolve_complet(x, z, r, ignore=None):
    for _ in range(2):
        for s in G.SOLIDS:
            if not s[4]:
                continue
            cx = min(max(x, s[0]), s[1])
            cz = min(max(z, s[2]), s[3])
            dx, dz = x - cx, z - cz
            d2 = dx * dx + dz * dz
            if d2 < r * r:
                if d2 > 1e-10:
                    d = math.sqrt(d2)
                    x += dx / d * (r - d)
                    z += dz / d * (r - d)
                else:
                    pens = [(x - s[0] + r, -1, 0), (s[1] - x + r, 1, 0), (z - s[2] + r, 0, -1), (s[3] - z + r, 0, 1)]
                    p, sx, sz = min(pens)
                    x += sx * p
                    z += sz * p
        for (cx, cz, cr, _h) in G.CIRCLES:
            dx, dz = x - cx, z - cz
            rr = r + cr
            d2 = dx * dx + dz * dz
            if d2 < rr * rr:
                d = math.sqrt(d2) if d2 > 1e-10 else 1e-5
                if d2 <= 1e-10:
                    dx, dz = 1, 0
                x += dx / d * (rr - d)
                z += dz / d * (rr - d)
        for p in G.PERSOS:
            if p is ignore or p.etat != 'ok' or not p.solide or p.role == 'danseur' or not p.actif:
                continue
            dx, dz = x - p.x, z - p.z
            rr = r + p.radius
            d2 = dx * dx + dz * dz
            if d2 < rr * rr and d2 > 1e-10:
                d = math.sqrt(d2)
                x += dx / d * (rr - d)
                z += dz / d * (rr - d)
    if abs(x) > 200.0:                       # V31 : les pièces loin de la ville (la pharmacie) : pas de bornes
        return x, z
    return min(max(x, -70), 70), min(max(z, -34.6), 57.4)


def obstacle_haut(x, z, r):
    """hauteur de l'obstacle qui touche le cercle (x, z, r), ou None."""
    best = None
    for s in G.SOLIDS:
        if not s[4]:
            continue
        cx = min(max(x, s[0]), s[1])
        cz = min(max(z, s[2]), s[3])
        if (x - cx) ** 2 + (z - cz) ** 2 < (r + .12) ** 2:
            best = s[5] if best is None else max(best, s[5])
    for (cx, cz, cr, h) in G.CIRCLES:
        if (x - cx) ** 2 + (z - cz) ** 2 < (r + cr + .12) ** 2:
            best = h if best is None else max(best, h)
    return best


def ray_box(o, d, b):
    tmin, tmax = -1e9, 1e9
    for i in range(3):
        lo, hi = b[i], b[i + 3]
        oi, di = o[i], d[i]
        if abs(di) < 1e-9:
            if oi < lo or oi > hi:
                return None
        else:
            t1, t2 = (lo - oi) / di, (hi - oi) / di
            if t1 > t2:
                t1, t2 = t2, t1
            tmin, tmax = max(tmin, t1), min(tmax, t2)
            if tmin > tmax:
                return None
    if tmax < 0 or tmin < 0:
        return None
    return tmin


def inside(rect, x, z, m=0.0):
    return rect[0] + m < x < rect[1] - m and rect[2] + m < z < rect[3] - m


# ---------------------------------------------------------------------------------------------------------------------
#  V29 : LES GENS NE SE TRAVERSENT PLUS
#  1) ÉVITEMENT ANTICIPÉ : comme les vrais piétons (Karamouzas, Skinner & Guy, 2014 : la « loi du temps avant
#     collision »), chacun regarde dans combien de secondes il va percuter quelqu'un, et se décale d'autant plus fort
#     que c'est proche (force en 1/τ²), longtemps à l'avance (jusqu'à 3 s). Plus de gens qui se rentrent dedans et
#     glissent l'un sur l'autre : ils s'écartent tôt, un peu, comme dans la rue.
#  2) SÉPARATION DOUCE : deux personnes qui se chevauchent quand même (file, groupe, poussée) se repoussent toutes
#     les deux de la moitié du chevauchement, en douceur (pas de saut) ; ceux qui ne doivent pas bouger (videur, DJ,
#     barman, gens assis) ne sont pas poussés.
#  3) (physique.py) un corps qui tombe ne passe plus à travers les gens debout.
# ---------------------------------------------------------------------------------------------------------------------
FIXES = ('videur', 'dj', 'barman', 'gerant', 'assis', 'scene', 'rider')


def _voisins(x, z):
    gp = _grille_gens()
    pi, pk = int(math.floor(x / 2)), int(math.floor(z / 2))
    for i in (pi - 1, pi, pi + 1):
        for k in (pk - 1, pk, pk + 1):
            for q in gp.get((i, k), ()):
                yield q


def evitement(p, vx, vz):
    """force d'évitement (fx, fz) pour p qui veut aller à la vitesse (vx, vz)."""
    fx = fz = 0.0
    for q in _voisins(p.x, p.z):
        if q is p:
            continue
        rx, rz = q.x - p.x, q.z - p.z
        c0 = rx * rx + rz * rz
        if c0 > 16.0:
            continue
        R = p.radius + q.radius + .12
        wx, wz = q.vx - vx, q.vz - vz            # vitesse de l'autre vue depuis p
        c = c0 - R * R
        if c < 0.0:                              # déjà l'un dans l'autre : on s'écarte tout de suite
            d = math.sqrt(c0) or 1e-3
            fx -= rx / d * 1.5
            fz -= rz / d * 1.5
            continue
        a = wx * wx + wz * wz
        b = rx * wx + rz * wz
        if a < 1e-6 or b >= 0.0:
            continue                             # on ne se rapproche pas
        disc = b * b - a * c
        if disc <= 0.0:
            continue                             # on va se croiser sans se toucher
        tau = (-b - math.sqrt(disc)) / a
        if tau <= 0.0 or tau > 3.0:
            continue
        cx, cz = -(rx + wx * tau), -(rz + wz * tau)     # où sera p par rapport à l'autre au moment du choc
        n = math.hypot(cx, cz)
        if n < 1e-4:                             # pile en face : on prend sa droite (comme en France)
            cx, cz, n = vz, -vx, math.hypot(vx, vz) or 1.0
        m = min(3.0, 1.0 / max(tau, .3) ** 2)
        fx += cx / n * m
        fz += cz / n * m
    if fx or fz:
        # on s'écarte surtout DE CÔTÉ (on freine à peine) ; face à face, chacun prend sa droite
        v = math.hypot(vx, vz)
        if v > 1e-4:
            ux, uz = vx / v, vz / v
            lo = fx * ux + fz * uz
            lx, lz = fx - lo * ux, fz - lo * uz
            nl, nf = math.hypot(lx, lz), math.hypot(fx, fz)
            if nl < .35 * nf:
                lx, lz = lx + uz * nf, lz - ux * nf          # la droite de celui qui marche
            fx, fz = lx + .3 * min(lo, 0.0) * ux, lz + .3 * min(lo, 0.0) * uz
    return fx, fz


_SEP = dict(acc=0.0)


def separer(dt):
    """chevauchements restants : chacun recule de la moitié, en douceur (au plus ~0,6 m/s). 15 fois par seconde,
    seulement autour du joueur (45 m) : ça ne se voit pas plus loin et ça ne coûte presque rien."""
    _SEP['acc'] += dt
    if _SEP['acc'] < 1 / 15.0:
        return
    dt = min(_SEP['acc'], .2)
    _SEP['acc'] = 0.0
    gp = _grille_gens()
    jx, jz = int(math.floor(G.joueur.x / 2)), int(math.floor(G.joueur.z / 2))
    k = min(1.0, dt * 8.0)
    lim = .6 * dt + .002
    vus = set()
    for (ci, ck), lst in gp.items():
        if abs(ci - jx) > 22 or abs(ck - jz) > 22:
            continue
        for p in lst:
            for i in (ci - 1, ci, ci + 1):
                for kk in (ck - 1, ck, ck + 1):
                    for q in gp.get((i, kk), ()):
                        if q is p or (id(q), id(p)) in vus:
                            continue
                        vus.add((id(p), id(q)))
                        dx, dz = q.x - p.x, q.z - p.z
                        rr = (p.radius + q.radius) * .92
                        d2 = dx * dx + dz * dz
                        if d2 >= rr * rr:
                            continue
                        wp = 0.0 if (p is G.joueur or p.role in FIXES or p.assis) else 1.0
                        wq = 0.0 if (q is G.joueur or q.role in FIXES or q.assis) else 1.0
                        if wp + wq <= 0.0:
                            continue
                        d = math.sqrt(d2)
                        if d < 1e-4:
                            dx, dz, d = 1.0, 0.0, 1.0
                        pen = min(lim, (rr - d) * k)
                        ux, uz = dx / d, dz / d
                        sp, sq = pen * wp / (wp + wq), pen * wq / (wp + wq)
                        if sp > 0:
                            p.x, p.z = resolve(p.x - ux * sp, p.z - uz * sp, p.radius, q)
                        if sq > 0:
                            q.x, q.z = resolve(q.x + ux * sq, q.z + uz * sq, q.radius, p)


def obstacles_gens():
    """les gens debout près de quelqu'un qui tombe deviennent des cylindres pour les corps mous (physique.py)."""
    M = G.MONDE
    mous = [p for p in G.PERSOS if p.actif and p.etat != 'ok']
    if not mous:
        M.ronds_gens = None
        return
    L = []
    for p in G.PERSOS:
        if p.etat == 'ok' and p.actif and not p.assis and p.solide and \
                any(abs(p.x - q.x) + abs(p.z - q.z) < 5.0 for q in mous):
            L.append((p.x, p.z, p.radius * .7, 1.7 * p.taille))
    M.ronds_gens = np.array(L, dtype=np.float64) if L else None
