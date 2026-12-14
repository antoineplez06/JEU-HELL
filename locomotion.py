# -*- coding: utf-8 -*-
"""
LOCOMOTION (V27) - la vraie marche et la vraie course.

Avant : les jambes suivaient une sinusoïde collée au perso, les pieds glissaient sur le sol et la cadence ne
dépendait presque pas de la vitesse. Maintenant, comme dans la vraie vie :
  - chaque pied se POSE au sol et y reste (appui) pendant que le corps passe par-dessus, puis se lève et va se poser
    plus loin (phase d'envol), là où le corps sera au moment où il touche le sol ;
  - la longueur et la cadence des pas suivent la vitesse (marche lente ~1,6 pas/s, marche rapide ~2,4 pas/s,
    course ~3 pas/s avec un temps de vol où aucun pied ne touche le sol) ;
  - le bassin monte et descend (le plus haut au milieu de l'appui en marchant, le plus bas en courant), se déporte
    au-dessus du pied d'appui, le genou est calculé (cinématique inverse) pour que la jambe ait sa vraie longueur ;
  - on se penche en avant quand on accélère, en arrière quand on freine, vers l'intérieur dans les virages ;
  - à l'arrêt, les pieds restent plantés ; si le corps tourne ou est poussé, on fait un petit pas pour se replacer ;
  - en retombant d'un saut, les genoux amortissent ;
  - bourré, les pieds se posent de travers, la base s'élargit, et parfois un pied croise l'autre.
Le côté « poupée de chiffon » (TABS) reste : ce ne sont que des cibles pour les muscles, la physique fait le reste.
"""
import math
import physique as Ph

G = None
LIFT_MARCHE, LIFT_COURSE = .09, .24


def init(g):
    global G
    G = g


def longueur_pas(v):
    """longueur d'UN pas (m) selon la vitesse (m/s), pour un perso de taille 1."""
    if v < 2.4:
        return .3 + .27 * v                       # 1 m/s : 0,57 ; 1,4 m/s : 0,68 ; 2,4 m/s : 0,95
    return min(2.0, .95 + .25 * (v - 2.4))        # 4 m/s : 1,35 ; 6,4 m/s : 1,95 (~3,3 pas/s)


def _lisse(x):
    return x * x * (3 - 2 * x)


def _etat(p):
    s = getattr(p, 'loco', None)
    if s is None:
        s = dict(ph=0.0, appui=[True, True], anc=[None, None], dep=[None, None], sv=[0.0, 0.0], v0=0.0,
                 acc=0.0, w=0.0, yaw0=None, atterr=0.0, air=False, pas_libre=-1, ecart=[0.0, 0.0], croise=0.0,
                 evt=0)
        p.loco = s
    return s


def reset(p, W=None):
    """quand le perso sort d'un état spécial (KO, vélo, danse, saut...) : les pieds repartent de là où ils sont."""
    s = _etat(p)
    s['appui'] = [True, True]
    s['dep'] = [None, None]
    if W is not None:
        s['anc'] = [[float(W[Ph.PIEDG][0]), float(W[Ph.PIEDG][2])], [float(W[Ph.PIEDD][0]), float(W[Ph.PIEDD][2])]]
    else:
        s['anc'] = [None, None]


def _ik(hx, hy, hz, fx, fy, fz, px, py, pz, l1, l2):
    """genou à partir de la hanche (h), du pied (f) et d'un point vers lequel le genou plie (p)."""
    dx, dy, dz = fx - hx, fy - hy, fz - hz
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    Lc = min(max(L, abs(l1 - l2) + 1e-4), l1 + l2 - 1e-4)
    if L < 1e-6:
        return hx, hy - l1, hz, fx, fy, fz
    nx, ny, nz = dx / L, dy / L, dz / L
    a = (l1 * l1 - l2 * l2 + Lc * Lc) / (2 * Lc)
    h = math.sqrt(max(0.0, l1 * l1 - a * a))
    qx, qy, qz = px - hx, py - hy, pz - hz
    d = qx * nx + qy * ny + qz * nz
    qx, qy, qz = qx - nx * d, qy - ny * d, qz - nz * d
    qn = math.sqrt(qx * qx + qy * qy + qz * qz)
    if qn < 1e-9:
        qx, qy, qz, qn = 0.0, 0.0, 1.0, 1.0
    kx, ky, kz = hx + nx * a + qx / qn * h, hy + ny * a + qy / qn * h, hz + nz * a + qz / qn * h
    # pied ramené à portée (sinon la physique étire la jambe)
    return kx, ky, kz, hx + nx * Lc, hy + ny * Lc, hz + nz * Lc


def appliquer(p, W, dt, debout=True, etat=None):
    """W : les 15 cibles en coordonnées monde (tableau numpy), calculées depuis la pose. On remplace les jambes
    (pieds plantés + genoux) et on ajoute la dynamique du tronc. Renvoie W modifié."""
    s = _etat(p)
    if not debout:
        s['air'] = True
        if etat == 'air':
            s['saut'] = True
        reset(p, W)
        return W
    ta = p.taille
    a = math.radians(p.yaw)
    fx, fz = math.sin(a), math.cos(a)               # devant
    rx, rz = math.cos(a), -math.sin(a)              # vers la droite (x local +)
    pv = getattr(p, 'pousse', None)
    vx = p.vx + (pv[0] if pv else 0.0)
    vz = p.vz + (pv[1] if pv else 0.0)
    v = math.hypot(vx, vz)
    vt = v / max(.5, ta)                            # vitesse ramenée à un perso de taille 1
    gy = p.y + .08 * ta                             # hauteur des pieds posés
    # --- dynamique : accélération (penché devant / derrière), vitesse de rotation (penché dans le virage)
    if dt > 1e-5:
        acc = (v - s['v0']) / dt
        s['acc'] += (max(-12.0, min(12.0, acc)) - s['acc']) * min(1.0, dt * 6)
        if s['yaw0'] is not None:
            dyaw = (p.yaw - s['yaw0'] + 180.0) % 360.0 - 180.0
            s['w'] += (math.radians(dyaw) / dt - s['w']) * min(1.0, dt * 5)
    s['v0'] = v
    s['yaw0'] = p.yaw
    # --- bourré : base plus large, pieds posés de travers
    bal = 0.0
    if p is G.joueur:
        try:
            bal = G.soiree.fx().get('balance', 0.0)
        except Exception:
            bal = 0.0
    else:
        bal = min(1.0, getattr(p, 'ivre_marche', 0.0))
    hw = (.1 + .03 * bal) * ta                      # demi-écart des pieds
    # --- au retour au sol (saut, chute...) : on repart de là où sont les pieds
    if s['air'] or s['anc'][0] is None:
        s['air'] = False
        if s['anc'][0] is None:
            reset(p, W)
        if s.get('saut'):
            s['atterr'] = .28                   # on retombe d'un saut : les genoux amortissent
            s['saut'] = False
    calmer(p, dt)
    for i in (0, 1):
        an = s['anc'][i]
        if an is None or (an[0] - p.x) ** 2 + (an[1] - p.z) ** 2 > (2.2 * ta) ** 2:
            reset(p, W)
            break
    # --- bousculé : on essaie de rester sur ses deux jambes (pas de rattrapage, comme Euphoria dans GTA)
    if pv and math.hypot(pv[0], pv[1]) > .3 * ta:
        return _rattrapage(p, s, W, dt, pv, ta, fx, fz, rx, rz, gy, hw, bal)
    s['ratt'] = None
    # coeff course (0 = marche, 1 = course)
    c = _lisse(max(0.0, min(1.0, (vt - 2.6) / 1.4)))
    duty = .62 - .26 * c
    L = longueur_pas(vt) * ta
    if v > .12 * ta:
        cyc = v / (2 * L)
        s['ph'] = (s['ph'] + dt * cyc) % 1.0
        dirx, dirz = vx / v, vz / v
    else:
        cyc = 0.0
        dirx, dirz = fx, fz
    ph = s['ph']
    # V28 : tourner sur place sans croiser les jambes. Recherche (Kinemation « MaxAllowedOffsetAngle » ~45°, outils
    # de turn-in-place procéduraux) : les pieds restent plantés pendant que le corps pivote ; dès que la torsion
    # dépasse ~40°, le pied resté DERRIÈRE (celui du côté où l'on tourne) part le premier et ouvre la position,
    # puis l'autre suit. Avant, on attendait que le pied soit loin de sa place : le corps avait déjà trop tourné.
    tord = None
    if cyc == 0 and all(s['appui']) and s['anc'][0] is not None and s['anc'][1] is not None:
        (xl, zl), (xr, zr) = s['anc'][0], s['anc'][1]
        tw = math.atan2((xr - xl) * fx + (zr - zl) * fz, (xr - xl) * rx + (zr - zl) * rz)
        if abs(tw) > math.radians(40):
            fl = (xl - p.x) * fx + (zl - p.z) * fz
            fr = (xr - p.x) * fx + (zr - p.z) * fz
            tord = 0 if fl < fr else 1
    pieds = []
    for i, (hp, kn, ft) in enumerate(((Ph.HANCHEG, Ph.GENOUG, Ph.PIEDG), (Ph.HANCHED, Ph.GENOUD, Ph.PIEDD))):
        side = -1.0 if i == 0 else 1.0
        latx, latz = rx * side * hw, rz * side * hw
        if cyc > 0:
            u = (ph + .5 * i) % 1.0
            appui = u < duty
            if appui and not s['appui'][i]:                      # le pied touche le sol
                s['appui'][i] = True
                s['anc'][i] = list(s['dest'][i]) if s.get('dest') and s['dest'][i] else s['anc'][i]
                s['evt'] += 1
                if p is G.joueur:
                    s['pas_evt'] = True
            elif not appui and s['appui'][i]:                    # le pied se lève
                s['appui'][i] = False
                s['dep'][i] = list(s['anc'][i])
            if appui:
                x, z, y = s['anc'][i][0], s['anc'][i][1], gy
            else:
                sv = (u - duty) / (1 - duty)
                tl = (1 - u) / cyc
                # là où le corps sera quand le pied touchera le sol, un peu devant (duty * L)
                ax = p.x + vx * tl + dirx * duty * L + latx
                az = p.z + vz * tl + dirz * duty * L + latz
                if bal > .05:
                    ax += (math.sin(p.t * 2.3 + i * 2.1 + p.graine) * .09 + s['ecart'][i]) * bal * ta * rx
                    az += (math.sin(p.t * 2.3 + i * 2.1 + p.graine) * .09 + s['ecart'][i]) * bal * ta * rz
                s.setdefault('dest', [None, None])
                s['dest'][i] = [ax, az]
                d0 = s['dep'][i] or s['anc'][i]
                # en course, le talon remonte d'abord derrière (vers les fesses) puis le genou part devant
                sv2 = sv ** (1.0 + .6 * c)
                k = _lisse(sv2)
                x = d0[0] + (ax - d0[0]) * k
                z = d0[1] + (az - d0[1]) * k
                lift = (LIFT_MARCHE + (LIFT_COURSE - LIFT_MARCHE) * c) * ta * min(1.0, .4 + vt * .4)
                y = gy + math.sin(math.pi * sv ** (1.0 - .35 * c)) * lift
        else:
            # à l'arrêt : pieds plantés ; un petit pas si le pied est trop loin de sa place (corps tourné ou poussé)
            nx_, nz_ = p.x + latx * 1.15, p.z + latz * 1.15
            if not s['appui'][i]:
                s['sv'][i] = min(1.0, s['sv'][i] + dt / .22)
                d0 = s['dep'][i] or s['anc'][i]
                k = _lisse(s['sv'][i])
                x = d0[0] + (nx_ - d0[0]) * k
                z = d0[1] + (nz_ - d0[1]) * k
                y = gy + math.sin(math.pi * s['sv'][i]) * .07 * ta
                if s['sv'][i] >= 1.0:
                    s['appui'][i] = True
                    s['anc'][i] = [nx_, nz_]
                    if p is G.joueur:
                        s['pas_evt'] = True
            else:
                x, z, y = s['anc'][i][0], s['anc'][i][1], gy
                err = math.hypot(x - nx_, z - nz_)
                # pied passé de l'autre côté (on a tourné sur place) : jambes croisées, il faut le replacer
                croise = side * ((x - p.x) * rx + (z - p.z) * rz) < .035 * ta
                if croise:
                    err += .3 * ta
                autre = s['appui'][1 - i]
                if tord == i and s['pas_libre'] != i:              # torsion : ce pied-là part d'abord
                    s['appui'][i] = False
                    s['dep'][i] = [x, z]
                    s['sv'][i] = 0.0
                    s['pas_libre'] = i
                elif tord is None and err > .14 * ta and autre and s['pas_libre'] != i:
                    # le pied le plus mal placé part (un seul à la fois)
                    e2 = s['anc'][1 - i]
                    err2 = math.hypot(e2[0] - (p.x - latx * 1.15), e2[1] - (p.z - latz * 1.15))
                    if side * -1 * ((e2[0] - p.x) * rx + (e2[1] - p.z) * rz) < .035 * ta:
                        err2 += .3 * ta
                    if err >= err2:
                        s['appui'][i] = False
                        s['dep'][i] = [x, z]
                        s['sv'][i] = 0.0
                        s['pas_libre'] = i
        pieds.append((hp, kn, ft, x, y, z))
    if cyc > 0:
        s['pas_libre'] = -1
        s['sv'] = [0.0, 0.0]
    elif all(s['appui']):
        s['pas_libre'] = -1
    # --- tronc : rebond du bassin, déport sur le pied d'appui, penché (accélération, virage, course)
    haut = (Ph.BASSIN, Ph.TORSE, Ph.TETE, Ph.EPG, Ph.EPD, Ph.COUDEG, Ph.COUDED, Ph.MAING, Ph.MAIND,
            Ph.HANCHEG, Ph.HANCHED)
    dy = 0.0
    lat = 0.0
    if cyc > 0:
        cw = math.cos(4 * math.pi * (ph - duty * .5))
        amp_m = (.012 + .012 * min(1.0, vt / 2.0)) * ta
        dy = (amp_m * cw) * (1 - c) + (-.035 * ta * cw) * c - .025 * ta * c
        lat = -.028 * ta * math.cos(2 * math.pi * (ph - duty * .5)) * (1 - .7 * c) * min(1.0, vt * 1.2)
    if s['atterr'] > 0:
        k = s['atterr'] / .28
        dy -= .11 * ta * math.sin(math.pi * k) if k < 1 else 0.0
        s['atterr'] = max(0.0, s['atterr'] - dt)
    # penché : en avant en accélérant / en courant, en arrière en freinant ; vers l'intérieur des virages
    pitch = max(-.1, min(.14, s['acc'] * .012)) + .04 * c
    roll = max(-.16, min(.16, -s['w'] * v * .02))
    by = float(W[Ph.BASSIN][1])
    for i in haut:
        h = float(W[i][1]) - by
        W[i][0] += rx * lat + (fx * pitch + rx * roll) * max(0.0, h)
        W[i][2] += rz * lat + (fz * pitch + rz * roll) * max(0.0, h)
        W[i][1] += dy
    # --- jambes : pied posé + genou (cinématique inverse, genou vers l'avant)
    l1 = Ph.L_CUISSE_N * ta
    l2 = Ph.L_TIBIA_N * ta
    for hp, kn, ft, x, y, z in pieds:
        hx, hy, hz = float(W[hp][0]), float(W[hp][1]), float(W[hp][2])
        px, py, pz = hx + fx * .6 + (x - hx) * .3, hy - .25 * ta, hz + fz * .6 + (z - hz) * .3
        kx, ky, kz, fx2, fy2, fz2 = _ik(hx, hy, hz, x, y, z, px, py, pz, l1, l2)
        W[kn][0], W[kn][1], W[kn][2] = kx, ky, kz
        W[ft][0], W[ft][1], W[ft][2] = fx2, fy2, fz2
    return W


def ecart_bourre(p):
    """de temps en temps, bourré, un pied se pose en travers (il croise l'autre) : appelé par la démarche."""
    s = _etat(p)
    i = 0 if G.rng.random() < .5 else 1
    s['ecart'][i] = (1 if i == 0 else -1) * G.rng.uniform(.6, 1.4)
    return i


def calmer(p, dt):
    s = _etat(p)
    for i in (0, 1):
        s['ecart'][i] *= max(0.0, 1 - dt * 1.5)


# ------------------------------------------------------------------------------------------------------------
#  ÉQUILIBRE (V27) : bousculé, on essaie de rester debout.
#  Modèle du pendule inversé : le « point de capture » est l'endroit du sol où poser le pied pour s'arrêter net :
#      xi = position + vitesse / w,   avec w = racine(g / hauteur du centre de gravité).
#  Tant que ce point sort de la base (les deux pieds), on fait un pas rapide pour le recouvrir ; chaque pas absorbe
#  une partie de l'élan. Les bras partent en moulinet sur les côtés (ils aident à se rattraper), le haut du corps
#  part dans le sens de la poussée, et si quelqu'un est tout près on tend la main vers lui pour se rattraper.
#  Trop d'élan (ou trop bourré) : on n'y arrive pas et on tombe (Perso.maj décide).
# ------------------------------------------------------------------------------------------------------------
W0 = math.sqrt(9.81 / .95)


def _rattrapage(p, s, W, dt, pv, ta, fx, fz, rx, rz, gy, hw, bal):
    r = s.get('ratt')
    pvn = math.hypot(pv[0], pv[1])
    ux, uz = pv[0] / pvn, pv[1] / pvn
    if r is None:
        # premier pas : le pied qui est « derrière » par rapport à la poussée part en premier
        d = []
        for i in (0, 1):
            an = s['anc'][i] or [p.x, p.z]
            d.append((an[0] - p.x) * ux + (an[1] - p.z) * uz)
        i0 = 0 if d[0] < d[1] else 1
        r = s['ratt'] = dict(pied=i0, sv=0.0, dep=list(s['anc'][i0] or [p.x, p.z]), pas=0, t=0.0, appui=None)
        s['appui'][i0] = False
    r['t'] += dt
    duree = .2 + .05 * bal
    i = r['pied']
    r['sv'] = min(1.0, r['sv'] + dt / duree)
    # où poser le pied : le point de capture (un peu au-delà), décalé du côté de ce pied
    side = -1.0 if i == 0 else 1.0
    cx = p.x + pv[0] / W0 * 1.15 + rx * side * hw * .8
    cz = p.z + pv[1] / W0 * 1.15 + rz * side * hw * .8
    if bal > .05:
        cx += math.sin(r['t'] * 7 + i) * .12 * bal * ta
        cz += math.cos(r['t'] * 6 + i) * .12 * bal * ta
    k = _lisse(r['sv'])
    d0 = r['dep']
    fxp, fzp = d0[0] + (cx - d0[0]) * k, d0[1] + (cz - d0[1]) * k
    fyp = gy + math.sin(math.pi * r['sv']) * .09 * ta
    if r['sv'] >= 1.0:
        # le pied touche : il absorbe une partie de l'élan, l'autre pied part
        s['anc'][i] = [cx, cz]
        s['appui'][i] = True
        r['pas'] += 1
        p.pas_rattrapage = r['pas']
        absorbe = .5 + .25 * bal
        pv[0] *= absorbe
        pv[1] *= absorbe
        j = 1 - i
        r['pied'] = j
        r['sv'] = 0.0
        r['dep'] = list(s['anc'][j] or [p.x, p.z])
        s['appui'][j] = False
        if p is G.joueur:
            s['pas_evt'] = True
    # haut du corps : part dans le sens de la poussée ; bras en moulinet
    kk = min(1.0, pvn / (1.2 * ta))
    by = float(W[Ph.BASSIN][1])
    for idx in (Ph.TORSE, Ph.TETE, Ph.EPG, Ph.EPD, Ph.COUDEG, Ph.COUDED, Ph.MAING, Ph.MAIND):
        h = max(0.0, float(W[idx][1]) - by)
        W[idx][0] += ux * .16 * kk * h
        W[idx][2] += uz * .16 * kk * h
    W[Ph.TETE][1] -= .03 * kk * ta
    appui_sur = _quelquun_pres(p, ux, uz)
    for side, (ep, co, ma) in ((-1, (Ph.EPG, Ph.COUDEG, Ph.MAING)), (1, (Ph.EPD, Ph.COUDED, Ph.MAIND))):
        ex, ey, ez = float(W[ep][0]), float(W[ep][1]), float(W[ep][2])
        if appui_sur is not None and side == 1:
            tx, ty, tz = appui_sur                       # on tend la main vers l'épaule de quelqu'un
        else:
            th = r['t'] * 13.0 + (0.0 if side < 0 else math.pi)
            lx, lz = rx * side, rz * side
            tx = ex + lx * .42 * ta + (-ux * math.cos(th)) * .2 * ta
            ty = ey + .12 * ta + math.sin(th) * .2 * ta
            tz = ez + lz * .42 * ta + (-uz * math.cos(th)) * .2 * ta
        tx = ex + (tx - ex) * kk + (float(W[ma][0]) - ex) * (1 - kk)
        ty = ey + (ty - ey) * kk + (float(W[ma][1]) - ey) * (1 - kk)
        tz = ez + (tz - ez) * kk + (float(W[ma][2]) - ez) * (1 - kk)
        W[ma][0], W[ma][1], W[ma][2] = tx, ty, tz
        W[co][0], W[co][1], W[co][2] = (ex + tx) * .5 + rx * side * .06 * ta, (ey + ty) * .5 + .03 * ta, \
            (ez + tz) * .5 + rz * side * .06 * ta
    # jambes
    l1 = Ph.L_CUISSE_N * ta
    l2 = Ph.L_TIBIA_N * ta
    for ii, (hp, kn, ft) in enumerate(((Ph.HANCHEG, Ph.GENOUG, Ph.PIEDG), (Ph.HANCHED, Ph.GENOUD, Ph.PIEDD))):
        if ii == i and r['sv'] > 0:
            x, y, z = fxp, fyp, fzp
        else:
            an = s['anc'][ii] or [p.x, p.z]
            x, y, z = an[0], gy, an[1]
        hx, hy, hz = float(W[hp][0]), float(W[hp][1]) - .04 * kk * ta, float(W[hp][2])
        W[hp][1] = hy
        px, py, pz = hx + fx * .6, hy - .25 * ta, hz + fz * .6
        kx, ky, kz, a1, a2, a3 = _ik(hx, hy, hz, x, y, z, px, py, pz, l1, l2)
        W[kn][0], W[kn][1], W[kn][2] = kx, ky, kz
        W[ft][0], W[ft][1], W[ft][2] = a1, a2, a3
    W[Ph.BASSIN][1] -= .04 * kk * ta
    return W


def _quelquun_pres(p, ux, uz):
    """quelqu'un de debout tout près, du côté où l'on part : on se rattrape à son épaule."""
    best, bd = None, 1.1 * p.taille
    for q in G.PERSOS:
        if q is p or q.etat != 'ok':
            continue
        dx, dz = q.x - p.x, q.z - p.z
        if abs(dx) > bd or abs(dz) > bd:
            continue
        d = math.hypot(dx, dz)
        if d < bd and (dx * ux + dz * uz) > -.2 * d:
            best, bd = q, d
    if best is None:
        return None
    pt = G.MONDE.X[best.corps.o + Ph.EPD]
    return float(pt[0]), float(pt[1]), float(pt[2])
