# -*- coding: utf-8 -*-
"""
DÉMARCHE (V14) : la façon de bouger change avec ce qu'on a pris, d'après les effets réels.
Toujours jouable : on garde la main, c'est juste plus dur (et « Contrôles assistés » divise tout par deux).

  Alcool    : on tourne en retard et on dépasse (virages larges), écarts de côté de temps en temps.
  Cannabis  : temps de réaction allongé (les touches répondent en retard), on « bloque » parfois sur un détail.
  Cocaïne   : réponse instantanée mais nerveuse : on survire, micro-corrections, impossible de rester immobile.
  Taz (MDMA): mouvements fluides et glissés (on freine mal), on est attiré par la musique.
  LSD       : les directions tournent lentement (devant n'est plus tout à fait devant), la vitesse ondule.
  Poppers   : bouffée de chaleur : gros roulis de côté, jambes en coton, on trébuche si on court.
  Descente  : tout est lourd et lent.
"""
import math
import random

G = None
rng = random.Random(9)
ETAT = dict(buf=[], d=[0.0, 0.0], dv=[0.0, 0.0], bloque_t=0.0, bloque_cd=45.0, ecart_cd=3.0, fidget_t=0.0,
            fidget_cd=.8, fidget=(0.0, 0.0), dernier=None)


def init(g):
    global G
    G = g


def intensites(f):
    S = G.substances
    tete = min(1.0, S.S['pop_tete'] / 4.0) if S.S['pop_tete'] > 0 else 0.0
    return dict(alcool=min(1.0, f.get('derive', 0.0)), joint=S.k_joint(), coke=S.k_coke(), taz=S.k_taz(),
                lsd=S.k_lsd(), pop=max(S.k_pop() * .4, tete), descente=S.k_descente_coke())


def resume(f):
    """pour les tests et le HUD de debug : ce qui pilote la démarche en ce moment."""
    k = intensites(f)
    return {a: round(b, 2) for a, b in k.items() if b > .01}


def _ressort(wx, wz, w, zeta, dt):
    """direction filtrée par un ressort amorti : en retard (w petit) ou qui dépasse (zeta petit)."""
    d, dv = ETAT['d'], ETAT['dv']
    n = max(1, int(dt / .008) + 1)
    h = dt / n
    for _ in range(n):
        for i, cible in ((0, wx), (1, wz)):
            a = w * w * (cible - d[i]) - 2 * zeta * w * dv[i]
            dv[i] += a * h
            d[i] += dv[i] * h
    return d[0], d[1]


def appliquer(j, wx, wz, wl, run, dt, active, f):
    """renvoie (wx, wz, wl, mult_vitesse, mult_reactivite). Modifie f['trebuche'] au besoin."""
    if not active or j.etat != 'ok' or G.objets.ETAT['monte'] is not None:
        ETAT['buf'].clear()
        ETAT['d'][:] = [wx, wz]
        ETAT['dv'][:] = [0.0, 0.0]
        return wx, wz, wl, 1.0, 1.0
    k = intensites(f)
    assist = .65 if G.CFG.get('controles_assistes') else 1.0
    for a in k:
        k[a] *= assist
    t = G.game['t']
    vm, km = 1.0, 1.0
    # --- CANNABIS : les touches répondent en retard (jusqu'à ~0,3 s)
    delai = .3 * k['joint'] + .08 * k['descente']
    buf = ETAT['buf']
    buf.append((t, wx, wz, wl))
    if delai > .02:
        while len(buf) > 1 and buf[1][0] <= t - delai:
            buf.pop(0)
        _t0, wx, wz, wl = buf[0]
    else:
        del buf[:-1]
    if k['joint'] > .55:
        ETAT['bloque_cd'] -= dt
        if ETAT['bloque_t'] > 0:
            ETAT['bloque_t'] -= dt
            wx, wz, wl = 0.0, 0.0, 0.0
        elif ETAT['bloque_cd'] <= 0 and wl > 0 and not run:
            ETAT['bloque_cd'] = rng.uniform(40, 80)
            ETAT['bloque_t'] = rng.uniform(.8, 1.4)
            G.joueur.dire(rng.choice(["Attends... t'as vu ce truc ?", "...", "Wow. Les briques.", "J'étais où, là ?",
                               "Il est trop beau ce lampadaire."]), 2.0, '#b8f0a0')
    km *= 1 - .35 * k['joint'] - .3 * k['descente']
    # --- LSD : le repère des touches tourne lentement
    if k['lsd'] > .01 and wl > 0:
        ang = (math.sin(t * .07) * 30 + math.sin(t * .19 + 1) * 12) * k['lsd']
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        wx, wz = wx * c - wz * s, wx * s + wz * c
        vm *= 1 + .16 * k['lsd'] * math.sin(t * 1.7)
    # --- RESSORT DE DIRECTION : alcool (retard), coke (dépasse), taz (glisse)
    lag = k['alcool'] * .9 + k['taz'] * .45 + k['coke'] * .6
    if lag > .02:
        w = 22 - 26 * k['alcool'] - 9 * k['taz'] + 6 * k['coke']
        zeta = max(.3, .95 - .5 * k['alcool'] - .85 * k['coke'] - .15 * k['taz'])
        sx, sz = _ressort(wx, wz, max(4.5, w), zeta, dt)
        m = min(1.0, lag * 2.2)
        wx, wz = wx + (sx - wx) * m, wz + (sz - wz) * m
        wl = max(wl, math.hypot(wx, wz) if wl > 0 else 0.0)
    else:
        ETAT['d'][:] = [wx, wz]
        ETAT['dv'][:] = [0.0, 0.0]
    # --- COCAÏNE : micro-corrections, réponse sèche, on ne tient pas en place
    if k['coke'] > .01:
        if wl > 0:
            a = (math.sin(t * 7.3) * .07 + math.sin(t * 12.9 + 2) * .05) * k['coke']
            c, s = math.cos(a), math.sin(a)
            wx, wz = wx * c - wz * s, wx * s + wz * c
        km *= 1 + 1.1 * k['coke']
        if wl == 0 and k['coke'] > .3:
            ETAT['fidget_cd'] -= dt
            if ETAT['fidget_t'] > 0:
                ETAT['fidget_t'] -= dt
                wx, wz = ETAT['fidget']
                wl = 1.0
                vm *= .22
            elif ETAT['fidget_cd'] <= 0:
                ETAT['fidget_cd'] = rng.uniform(.5, 1.3) / k['coke']
                ETAT['fidget_t'] = rng.uniform(.12, .22)
                a = rng.uniform(0, 2 * math.pi)
                ETAT['fidget'] = (math.sin(a), math.cos(a))
    # --- TAZ : on glisse (freinage mou) et la musique attire
    if k['taz'] > .01:
        if wl == 0:
            km *= 1 - .7 * k['taz']
        cible = None
        if G.JS.get('in_club'):
            cible = G.club.PISTE_C
        else:
            best = 22.0
            for gr in G.gens.GROUPES:
                if gr.get('enceinte') and gr.get('son'):
                    d = math.hypot(gr['c'][0] - j.x, gr['c'][1] - j.z)
                    if d < best:
                        best, cible = d, gr['c']
        if cible is not None:
            dx, dz = cible[0] - j.x, cible[1] - j.z
            d = math.hypot(dx, dz)
            if d > 2.0:
                p = .28 * k['taz'] * min(1.0, (d - 2.0) / 4.0)
                wx += dx / d * p
                wz += dz / d * p
                wl = max(wl, p)
    # --- POPPERS : roulis de côté et jambes en coton
    if k['pop'] > .01:
        yaw = math.radians(G.cam_state['yaw'])
        rx, rz = math.cos(yaw), -math.sin(yaw)
        r = math.sin(t * 2.3) * .55 * k['pop']
        wx += rx * r * (1.0 if wl > 0 else .5)
        wz += rz * r * (1.0 if wl > 0 else .5)
        wl = max(wl, abs(r) * .5)
        vm *= 1 - .35 * k['pop'] * (.5 + .5 * math.sin(t * 3.1))
        if run:
            f['trebuche'] = min(1.0, f.get('trebuche', 0.0) + .6 * k['pop'])
    # --- ALCOOL : écarts de côté
    if k['alcool'] > .35 and wl > 0:
        ETAT['ecart_cd'] -= dt
        if ETAT['ecart_cd'] <= 0:
            ETAT['ecart_cd'] = rng.uniform(2.0, 5.0) / (.5 + k['alcool'])
            yaw = math.radians(G.cam_state['yaw'])
            rx, rz = math.cos(yaw), -math.sin(yaw)
            sgn = rng.choice((-1, 1))
            imp = 1.6 * k['alcool']
            j.vx += rx * sgn * imp
            j.vz += rz * sgn * imp
    return wx, wz, wl, vm, max(.25, km)
