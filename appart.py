# -*- coding: utf-8 -*-
"""
APPART - ta chambre d'appart étudiant (sens dessus dessous), là où commence la soirée.

On y choisit sa tenue (avec ce qu'on a...), douche ou pas, dents, déo, parfum, rasage, repassage,
pâtes, bière tiède, tirelire... puis « Sortir de l'appart » : on se retrouve devant la porte de
l'immeuble, à l'ouest de la rue. On peut rentrer chez soi par la même porte : les bouteilles de VIP
volées y sont exposées en trophées (trophees.json, gardé d'une partie à l'autre).

La chambre est un petit décor posé loin de la ville (pas de physique) : on la voit avec une caméra
fixe, le perso y est un « mannequin » qui respire et change de tenue en direct.
"""
import os
import json
import math
import random
from ursina import Entity, Vec3, camera, color, destroy, scene, mouse

G = None
ICI = os.path.dirname(os.path.abspath(__file__))
FICHIER_TROPHEES = os.path.join(ICI, 'trophees.json')
O = Vec3(300.0, 0.0, 300.0)           # coin de la chambre (loin de la ville)
PORTE_RUE = (-11.0, -13.2, 90.0)      # devant la porte de l'immeuble (x, z, orientation)
ETAT = dict(actif=False, onglet='fringues', root=None, ui=None, mannequin=None, t=0.0, premiere=True,
            trophees=[], lights=[], nuage_t=0.0)
rng = random.Random(9)


def init(g):
    global G
    G = g
    try:
        ETAT['trophees'] = json.load(open(FICHIER_TROPHEES, encoding='utf-8'))
    except Exception:
        ETAT['trophees'] = []


def actif():
    return ETAT['actif']


# ------------------------------------------------------------------ le décor de la chambre
def _construire():
    import formes as F
    import rendu as RD
    MB = F.MB
    W, L = MB(), MB()
    x0, z0 = O.x, O.z
    # sol en parquet (lames) + murs + plafond
    for k in range(14):
        W.box((x0 + .3 + k * .45, -.02, z0 + 2.5), (.44, .04, 5.0), F.mix('#8a5a3a', '#7a4f33', k % 2))
    W.box((x0 + 3.2, 1.4, z0 - .02), (6.4, 2.8, .04), '#c9b98f')            # mur du fond (papier peint jauni)
    for k in range(16):
        W.box((x0 + .2 + k * .4, 1.4, z0 + .005), (.05, 2.8, .01), '#bba97d')
    W.box((x0 - .02, 1.4, z0 + 2.5), (.04, 2.8, 5.0), '#bfae84')
    W.box((x0 + 6.42, 1.4, z0 + 2.5), (.04, 2.8, 5.0), '#bfae84')
    W.box((x0 + 3.2, 2.82, z0 + 2.5), (6.5, .04, 5.0), '#e6dcc4')
    W.box((x0 + 3.2, .08, z0 + .03), (6.4, .16, .04), '#f0e6d0')           # plinthe
    # fenetre sur la ville la nuit (decor lumineux)
    W.box((x0 + 4.9, 1.6, z0 + .02), (1.5, 1.3, .06), '#f0e6d0')
    L.box((x0 + 4.9, 1.6, z0 + .05), (1.3, 1.1, .02), '#13283a')
    for _ in range(26):
        L.box((x0 + 4.3 + rng.random() * 1.2, 1.1 + rng.random() * .9, z0 + .062), (.05, .07, .005),
              rng.choice(['#ffd27a', '#ffc35e', '#9fd0ff', '#ffe2a8']))
    L.ell((x0 + 5.35, 1.95, z0 + .062), .07, '#f6f0d6', seg=10, rings=6)
    W.box((x0 + 4.9, 1.6, z0 + .07), (.04, 1.1, .02), '#f0e6d0')
    # lit defait
    W.box((x0 + 1.2, .25, z0 + 1.1), (2.0, .5, 1.4), '#5a4a3a')
    W.rbox((x0 + 1.2, .56, z0 + 1.1), (1.95, .16, 1.35), .06, '#efe9dc')
    for _ in range(5):
        W.ell((x0 + .6 + rng.random() * 1.3, .66, z0 + .7 + rng.random() * .8), (.35, .1, .3), '#4f7f95', seg=10, rings=5)
    W.rbox((x0 + .45, .7, z0 + .7), (.5, .12, .35), .05, '#f4efe4')
    # bureau + ordi portable + chaise couverte de fringues
    W.box((x0 + 3.2, .74, z0 + .45), (1.4, .05, .7), '#9a7048')
    for sx in (-.65, .65):
        W.box((x0 + 3.2 + sx, .37, z0 + .45), (.05, .74, .65), '#7a5434')
    W.box((x0 + 3.15, .78, z0 + .5), (.5, .02, .34), '#2a2d33')
    W.box((x0 + 3.15, .95, z0 + .34), (.5, .32, .02), '#2a2d33')
    L.box((x0 + 3.15, .95, z0 + .355), (.45, .27, .005), '#5fb7ff')
    W.box((x0 + 3.2, .45, z0 + 1.2), (.5, .05, .5), '#3b4249')
    for k in range(4):
        W.ell((x0 + 3.2 + rng.uniform(-.2, .2), .52 + k * .07, z0 + 1.2 + rng.uniform(-.1, .1)), (.28, .06, .22),
              rng.choice(['#e8772e', '#2f3550', '#eeeae0', '#a8402f']), seg=8, rings=4)
    # cartons de pizza, canettes, linge par terre
    for k in range(4):
        W.box((x0 + 5.6, .03 + k * .055, z0 + 2.6), (.42, .05, .42), '#d9c29a')
    for _ in range(9):
        W.cyl((x0 + rng.uniform(.5, 6), 0, z0 + rng.uniform(1.8, 4.5)), .035, .12,
              rng.choice(['#3fa7a0', '#d9433b', '#ffd166', '#c9c6dc']), M=F.rot_z(90 if rng.random() < .6 else 0), seg=7)
    for _ in range(6):
        W.ell((x0 + rng.uniform(.6, 6), .03, z0 + rng.uniform(1.8, 4.6)), (.25, .04, .18),
              rng.choice(['#e8772e', '#2f3550', '#eeeae0', '#8e2f3a', '#3c4a6e']), seg=8, rings=3)
    # posters, miroir, etagere des trophees, frigo
    for (px, c1, c2) in ((x0 + .9, '#d9433b', '#1d1d22'), (x0 + 2.2, '#2fa3a0', '#ffd166')):
        W.box((px, 1.9, z0 + .015), (.7, .95, .01), c1)
        L.box((px, 1.95, z0 + .025), (.45, .45, .005), c2)
    W.box((x0 + .02, 1.3, z0 + 3.2), (.04, 1.5, .7), '#d9c7a3')
    L.box((x0 + .045, 1.3, z0 + 3.2), (.01, 1.35, .58), '#8fb3c4')
    W.box((x0 + 6.25, 1.55, z0 + 3.4), (.3, .04, 1.8), '#7a5434')
    W.box((x0 + 6.25, .95, z0 + 3.4), (.3, .04, 1.8), '#7a5434')
    W.box((x0 + 6.0, .42, z0 + 1.0), (.55, .84, .55), '#e8e4dc')
    W.box((x0 + 5.72, .55, z0 + 1.0), (.01, .3, .04), '#9a9aa6')
    # porte
    W.box((x0 + 6.4, 1.05, z0 + 4.4), (.06, 2.1, .9), '#8a5a3a')
    W.ell((x0 + 6.36, 1.0, z0 + 4.1), .035, '#d9b36a', seg=6, rings=4)
    _bazar(W, L, F, x0, z0)
    root = Entity()
    e1 = Entity(parent=root, shader=RD.MONDE)
    W.node('chambre').reparent_to(e1)
    e2 = Entity(parent=root, shader=RD.LUMINEUX)
    L.node('chambre_lum').reparent_to(e2)
    ETAT['root'] = root
    # lumieres de la chambre (lampe de bureau, ecran, lune)
    if not ETAT['lights']:
        try:
            ETAT['lights'] = [RD.add_light((x0 + 3.6, 1.6, z0 + .8), (1.0, .78, .5), 5.5, 1.1),
                              RD.add_light((x0 + 3.1, 1.0, z0 + .7), (.4, .7, 1.0), 2.5, .6),
                              RD.add_light((x0 + 4.9, 1.8, z0 + 1.0), (.5, .65, .9), 4.0, .5)]
        except Exception:
            ETAT['lights'] = []
    _trophees()


def _bazar(W, L, F, x0, z0):
    """tout le bazar d'une chambre d'étudiant : guirlande, ampoule nue, lampe de bureau, livres,
    tasses, canettes, étendoir à linge, poubelle qui déborde, guitare, plaque électrique, vaisselle..."""
    r = random.Random(21)
    # guirlande lumineuse le long du haut des murs (fil + petites ampoules)
    pts = [(x0 + .05, 2.55, z0 + 4.6), (x0 + .05, 2.62, z0 + .05), (x0 + 6.35, 2.55, z0 + .05)]
    for (a, b) in zip(pts[:-1], pts[1:]):
        n = 18
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            p0 = [a[i] + (b[i] - a[i]) * t0 for i in range(3)]
            p1 = [a[i] + (b[i] - a[i]) * t1 for i in range(3)]
            p0[1] -= math.sin(math.pi * ((k % 6) / 6.0)) * .1
            p1[1] -= math.sin(math.pi * (((k + 1) % 6) / 6.0 if (k + 1) % 6 else 1.0)) * .1
            W.capsule(tuple(p0), tuple(p1), .006, '#2a2a2a', seg=4, rings=2)
            L.ell(tuple(p1[:1] + [p1[1] - .035] + p1[2:]), (.022, .03, .022),
                  ['#ffd27a', '#ff9fd0', '#9fe0ff', '#c8ff9a'][k % 4], seg=6, rings=4)
    # ampoule nue au plafond
    W.cyl((x0 + 3.2, 2.42, z0 + 2.6), .006, .38, '#1a1a1a', seg=4)
    W.cyl((x0 + 3.2, 2.36, z0 + 2.6), .03, .07, '#d9d2c0', seg=8)
    L.ell((x0 + 3.2, 2.3, z0 + 2.6), (.05, .065, .05), '#fff1c8', seg=10, rings=6)
    # tete de lit + oreiller ecrase + chaussette perdue
    W.rbox((x0 + .22, .75, z0 + 1.1), (.08, .7, 1.45), .03, '#4a3a2c')
    W.ell((x0 + .55, .7, z0 + 1.35), (.22, .08, .2), '#e8e2d4', seg=10, rings=5)
    for k in range(3):
        W.box((x0 + .3 + k * .8, .1, z0 + 1.82), (.06, .2, .06), '#3a2c22')
    W.ell((x0 + 2.25, .62, z0 + 1.6), (.09, .03, .05), '#e8772e', seg=6, rings=3)
    W.capsule((x0 + 2.2, .62, z0 + 1.62), (x0 + 2.25, .3, z0 + 1.75), .025, '#e8772e', seg=5, rings=3)
    # lampe de bureau articulee + livres + tasse + canettes + post-it au mur
    W.cyl((x0 + 3.75, .765, z0 + .3), .08, .02, '#22252b', seg=10)
    W.capsule((x0 + 3.75, .78, z0 + .3), (x0 + 3.68, 1.15, z0 + .38), .012, '#22252b', seg=4, rings=2)
    W.capsule((x0 + 3.68, 1.15, z0 + .38), (x0 + 3.45, 1.22, z0 + .55), .012, '#22252b', seg=4, rings=2)
    W.cyl((x0 + 3.42, 1.1, z0 + .58), .08, .13, '#d9433b', seg=10, r2=.04)
    L.ell((x0 + 3.42, 1.1, z0 + .58), .03, '#fff1c8', seg=8, rings=4)
    for k in range(5):
        W.box((x0 + 2.65 + r.uniform(-.02, .02), .79 + k * .045, z0 + .3), (.32, .04, .23),
              r.choice(['#2f5fae', '#d9433b', '#3f7a4f', '#e8c547', '#6b4a7a']), M=F.rot_y(r.uniform(-12, 12)))
    W.cyl((x0 + 2.95, .765, z0 + .62), .045, .1, '#efe9dc', seg=10)
    W.torus((x0 + 3.0, .82, z0 + .62), .028, .008, '#efe9dc', seg=8, sides=4, M=F.rot_x(90))
    for k in range(3):
        W.cyl((x0 + 3.55 + k * .08, .765, z0 + .7 - k * .03), .028, .12, r.choice(['#3fa7a0', '#d9433b', '#c9c6dc']),
              seg=8)
    for k in range(7):
        W.box((x0 + 2.6 + (k % 4) * .17 + r.uniform(-.03, .03), 1.25 + (k // 4) * .16, z0 + .012), (.11, .11, .005),
              r.choice(['#ffe066', '#ff9fc4', '#9fe0ff', '#b8ff9a']), M=F.rot_z(r.uniform(-14, 14)))
    # poubelle qui deborde (papiers froisses)
    W.cyl((x0 + 2.4, 0, z0 + .4), .16, .38, '#5a6066', seg=12, r2=.18)
    for k in range(6):
        W.ell((x0 + 2.4 + r.uniform(-.12, .12) * (1 if k < 3 else 2.5), .03 + (.38 if k < 3 else 0) + r.uniform(0, .05),
               z0 + .45 + r.uniform(-.1, .1) + (0 if k < 3 else .3)), .055, '#efe9dc', seg=6, rings=4)
    # guitare (3 cordes, un autocollant) posee contre le mur de gauche
    M = F.rot_z(-10)
    W.ell((x0 + .2, .35, z0 + 2.4), (.06, .26, .2), '#a8682e', M=M, seg=12, rings=6)
    W.ell((x0 + .24, .58, z0 + 2.4), (.05, .19, .15), '#a8682e', M=M, seg=12, rings=6)
    W.box((x0 + .32, 1.0, z0 + 2.4), (.03, .62, .07), '#3a2a20', M=M)
    W.disc((x0 + .27, .5, z0 + 2.4), .045, '#1a1410', 10, M=F.rot_z(-100))
    W.box((x0 + .27, .38, z0 + 2.33), (.01, .08, .06), '#7dffb0', M=M)
    # etendoir a linge plein (au milieu de la chambre, evidemment)
    ex, ez = x0 + 1.35, z0 + 2.45
    for sx in (-.45, .45):
        W.capsule((ex + sx, 0, ez - .3), (ex + sx * .9, .95, ez + .3), .01, '#c9c6dc', seg=4, rings=2)
        W.capsule((ex + sx, 0, ez + .3), (ex + sx * .9, .95, ez - .3), .01, '#c9c6dc', seg=4, rings=2)
    for k in range(5):
        W.capsule((ex - .42, .92, ez - .24 + k * .12), (ex + .42, .92, ez - .24 + k * .12), .006, '#c9c6dc', seg=4, rings=2)
    for k, (c, w, h) in enumerate((('#e8772e', .3, .35), ('#f4f2f8', .14, .18), ('#2f3550', .36, .42), ('#d9433b', .12, .16),
                                   ('#3fa7a0', .28, .3))):
        W.box((ex - .25 + k * .13, .92 - h / 2, ez - .24 + k * .12), (w, h, .015), c)
    # coin cuisine sur le frigo : plaque electrique + casserole de pates + pile de vaisselle
    W.box((x0 + 6.0, .86, z0 + 1.0), (.4, .04, .4), '#2a2a30')
    L.disc((x0 + 6.0, .885, z0 + .9), .08, '#ff5a2a', 12)
    W.cyl((x0 + 6.0, .89, z0 + .9), .11, .12, '#9a9aa6', seg=12)
    W.disc((x0 + 6.0, 1.0, z0 + .9), .1, '#f2d27a', 12)
    W.capsule((x0 + 6.1, .96, z0 + .9), (x0 + 6.35, .97, z0 + .82), .012, '#22222a', seg=4, rings=2)
    for k in range(6):
        W.cyl((x0 + 6.05 + r.uniform(-.03, .03), .88 + k * .028, z0 + 1.12 + r.uniform(-.03, .03)), .1, .02,
              r.choice(['#efe9dc', '#d9e8ef', '#efe9dc']), seg=12)
    # tapis rond use sous tes pieds + cartons de pizza ouverts (une part oubliee)
    W.cyl((x0 + 2.4, .0, z0 + 3.0), .9, .012, '#6a3f5a', seg=24)
    W.torus((x0 + 2.4, .012, z0 + 3.0), .82, .02, '#8a5a78', seg=24, sides=4)
    for k in range(3):
        W.box((x0 + .75, .03 + k * .055, z0 + 4.2), (.42, .05, .42), '#d9c29a', M=F.rot_y(k * 9))
    W.box((x0 + .75, .33, z0 + 4.43), (.42, .02, .42), '#d9c29a', M=F.rot_x(-70))
    W.box((x0 + .72, .19, z0 + 4.15), (.14, .015, .18), '#f2c35a', M=F.rot_y(25))
    W.ell((x0 + .72, .2, z0 + 4.12), (.02, .006, .02), '#c0392b', seg=6, rings=3)
    # rideaux (un seul tient encore)
    W.box((x0 + 4.9, 2.32, z0 + .1), (1.9, .03, .03), '#5a5a62')
    for k in range(6):
        W.box((x0 + 4.08 + k * .07, 1.55, z0 + .12 + (k % 2) * .03), (.075, 1.5, .02), '#8e5a9b')
    W.ell((x0 + 5.9, .05, z0 + .35), (.35, .06, .2), '#8e5a9b', seg=10, rings=4)


def _trophees():
    import formes as F
    import rendu as RD
    old = ETAT.get('troph_e')
    if old is not None:
        destroy(old)
    mb = F.MB()
    x0, z0 = O.x, O.z
    for i, t in enumerate(ETAT['trophees'][:12]):
        litres = float(t.get('litres', 1.5))
        h = .25 + litres * .07
        r = .06 + litres * .012
        etage = 1.0 if i < 6 else 1.6
        z = z0 + 2.65 + (i % 6) * .28
        col = t.get('col', '#2e5b3a')
        mb.cyl((x0 + 6.25, etage - .03, z), r, h * .7, col, seg=10)
        mb.cyl((x0 + 6.25, etage - .03 + h * .7, z), r, h * .15, col, seg=10, r2=r * .35)
        mb.cyl((x0 + 6.25, etage - .03 + h * .85, z), r * .32, h * .15, '#d9b36a', seg=8)
        mb.box((x0 + 6.25 - r - .002, etage + h * .3, z), (.005, h * .25, r * 1.2), '#f2e6c8')
    e = Entity(shader=RD.MONDE)
    mb.node('trophees').reparent_to(e)
    ETAT['troph_e'] = e


def ajouter_trophee(nom, litres, col='#2e5b3a'):
    ETAT['trophees'].append(dict(nom=nom, litres=litres, col=col))
    try:
        json.dump(ETAT['trophees'], open(FICHIER_TROPHEES, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    except Exception:
        pass
    if ETAT['root'] is not None:
        _trophees()


# ------------------------------------------------------------------ le mannequin (toi)
def _mannequin():
    import persos as PS
    import apparence as AP
    m = ETAT.get('mannequin')
    if m is not None:
        for n in [m.torse, m.tete, m.ombre] + [l[0] for l in m.limbs]:
            n.remove_node()
    L = AP.look_joueur(G.JOUEUR_LOOK)
    if 'mann_root' not in ETAT:
        ETAT['mann_root'] = Entity(shader=G.RD.MONDE)
    ETAT['mannequin'] = PS.Rig(ETAT['mann_root'], L, .85, ETAT['mann_root'])
    ETAT['L'] = L


def _poser_mannequin(dt):
    m = ETAT['mannequin']
    if m is None:
        return
    import physique as Ph
    t = ETAT['t']
    P = Ph.pose('ok', t, 0.0, 0.0, 0.0, False, None, 0.0, 1.3)
    s = .85
    bx, bz = O.x + 2.4, O.z + 3.0
    cp = camera.world_position
    a = math.atan2(cp[0] - bx, cp[2] - bz) + math.sin(t * .4) * .25      # il se regarde, se tourne un peu
    ca, sa = math.cos(a), math.sin(a)
    Q = []
    for p in P:
        x, y, z = p[0] * s, p[1] * s, p[2] * s
        Q.append((bx + x * ca + z * sa, y, bz - x * sa + z * ca))
    m.maj(Q)


# ------------------------------------------------------------------ interface (panneau a gauche)
def _ui():
    import interface as IF
    import apparence as AP
    if ETAT['ui'] is not None:
        destroy(ETAT['ui'])
    a = G.window.aspect_ratio
    root = Entity(parent=camera.ui, position=(-a / 2 + .27, 0), z=-5)
    ETAT['ui'] = root
    W, H = .5, .9
    IF.carte(root, (0, 0), (W, H), IF.NUIT, IF.CREME, R=.025, alpha=.94)
    IF._txt(root, 'Chez toi', (0, .41), 1.5, IF.JAUNE, origin=(0, 0), font=IF.F_NEON)
    IF._txt(root, '22h47 · ton appart étudiant (9 m², 900 €/mois)', (0, .365), .62, IF.LILAS, origin=(0, 0))
    tabs = [('fringues', 'Fringues'), ('bain', 'Salle de bain'), ('prepa', 'Avant de sortir')]
    for i, (k, lab) in enumerate(tabs):
        IF._btn(root, lab, (-.165 + i * .165, .315), (.155, .042), lambda k=k: _onglet(k), tsize=.72,
                style='primaire' if ETAT['onglet'] == k else 'normal')
    y = .25
    if ETAT['onglet'] == 'fringues':
        for cle, nom, table in AP.CATEGORIES:
            _ligne_choix(root, y, nom, cle, table)
            y -= .088
    elif ETAT['onglet'] == 'bain':
        noms = {'douche': 'Douche', 'dents': 'Dents', 'deo': 'Déo', 'parfum': 'Parfum', 'rasage': 'Rasage',
                'repassage': 'Repassage'}
        for cle, opts in AP.SOINS.items():
            _ligne_soin(root, y, noms[cle], cle, opts)
            y -= .088
    else:
        for cle, lab in AP.PREPA.items():
            fait = cle in AP.ETAT['prepa']
            IF._btn(root, ('✓ ' if False else '') + lab + ('  (fait)' if fait else ''), (0, y), (.46, .05),
                    lambda c=cle: _prepa(c), tsize=.66, style='ok' if fait else 'normal')
            y -= .07
    s, o, f = AP.resume()
    IF.carte(root, (0, -.29), (.46, .13), IF.NUIT2, None, R=.016, alpha=.9)
    IF._txt(root, 'LOOK : ' + s, (-.215, -.25), .62, IF.CREME, origin=(-.5, 0))
    IF._txt(root, 'ODEUR : ' + o, (-.215, -.285), .62, IF.CREME, origin=(-.5, 0))
    IF._txt(root, 'FLOW : ' + f, (-.215, -.32), .62, IF.MENTHE, origin=(-.5, 0))
    IF._btn(root, "Sortir de l'appart", (0, -.4), (.42, .06), sortir, tsize=1.0, style='primaire')
    ETAT['msg'] = IF._txt(root, '', (0, -.205), .6, IF.JAUNE, origin=(0, 0))


def _ligne_choix(root, y, nom, cle, table):
    import interface as IF
    import apparence as AP
    cles = list(table.keys())
    i = cles.index(AP.ETAT[cle]) if AP.ETAT[cle] in cles else 0
    IF._txt(root, nom.upper(), (-.215, y + .022), .62, IF.LILAS, origin=(-.5, 0), font=IF.F_ETIQ)
    IF._btn(root, '«', (-.19, y - .012), (.04, .04), lambda: _changer(cle, cles, i - 1), tsize=.8)
    IF._btn(root, '»', (.19, y - .012), (.04, .04), lambda: _changer(cle, cles, i + 1), tsize=.8)
    IF._txt(root, table[cles[i]][0], (0, y - .012), .58, IF.CREME, origin=(0, 0))


def _ligne_soin(root, y, nom, cle, opts):
    import interface as IF
    import apparence as AP
    ks = [o[0] for o in opts]
    i = ks.index(AP.ETAT[cle]) if AP.ETAT[cle] in ks else 0
    IF._txt(root, nom.upper(), (-.215, y + .022), .62, IF.LILAS, origin=(-.5, 0), font=IF.F_ETIQ)
    IF._btn(root, '«', (-.19, y - .012), (.04, .04), lambda: _soin(cle, ks, i - 1), tsize=.8)
    IF._btn(root, '»', (.19, y - .012), (.04, .04), lambda: _soin(cle, ks, i + 1), tsize=.8)
    IF._txt(root, opts[i][1], (0, y - .012), .54, IF.CREME, origin=(0, 0))


def _onglet(k):
    ETAT['onglet'] = k
    _ui()


def _dire(txt):
    m = ETAT.get('msg')
    if m is not None:
        m.text = txt


def _changer(cle, cles, i):
    import apparence as AP
    AP.ETAT[cle] = cles[i % len(cles)]
    _mannequin()
    _ui()


def _soin(cle, ks, i):
    import apparence as AP
    v = ks[i % len(ks)]
    AP.ETAT[cle] = v
    phrases = {
        ('douche', 'froide'): "AAAAH c'est glacé ! ...Bon, t'es réveillé au moins. (+ flow)",
        ('douche', 'chaude'): "40 minutes. Ton coloc tambourine à la porte.",
        ('deo', 'axe'): "Toute la bombe. Les mouches tombent dans la chambre.",
        ('parfum', 'overdose'): "12 pschitts. Le chat du voisin a quitté l'immeuble.",
        ('parfum', 'coloc'): "Parfum de luxe du coloc. Il ne doit JAMAIS savoir.",
        ('dents', 'bain'): "Goût « glacier ». Tu respires du vent polaire.",
        ('rasage', 'oui'): "Deux coupures, un bout de PQ sur le menton. Classe.",
    }
    if cle == 'repassage' and v == 'oui':
        if rng.random() < .3:
            AP.ETAT['brulure'] = True
            _dire("Tu repasses avec une poêle... et tu crames un trou dans la chemise. Bravo.")
        else:
            AP.ETAT['brulure'] = False
            _dire("Chemise repassée à la poêle. Elle sent un peu l'omelette.")
    else:
        _dire(phrases.get((cle, v), ''))
    _mannequin()
    msg = ETAT['msg'].text if ETAT.get('msg') is not None else ''
    _ui()
    _dire(msg)


def _prepa(c):
    import apparence as AP
    if c in AP.ETAT['prepa']:
        _dire("Déjà fait.")
        return
    AP.ETAT['prepa'].add(c)
    txt = ''
    if c == 'pates':
        txt = "Pâtes au beurre englouties debout au-dessus de l'évier. Ton estomac est prêt."
        try:
            G.soiree.IV.estomac = getattr(G.soiree.IV, 'estomac', 0.0) + 40.0
        except Exception:
            pass
    elif c == 'apero':
        txt = "Bière tiède du frigo (elle date de la rentrée). Ça commence bien."
        try:
            G.soiree.IV.ingerer(12.0, culsec=False, degre=5.0)
        except Exception:
            pass
    elif c == 'tirelire':
        gain = rng.choice([4.2, 7.5, 11.8, 2.1])
        G.magasin.ETAT['argent'] += gain
        txt = "Tirelire cochon explosée : %.2f € en pièces de 10 centimes. Et un bouton." % gain
    elif c == 'clope_coloc':
        try:
            import boissons as BO
            o = G.magasin.Objet(BO.PAR_KEY['cigarette'], (0, 1, 0), paye=True)
            o.bouffees = 7
            G.magasin.ajouter(o)
            txt = "Une clope piquée dans le paquet du coloc. Il les compte, attention."
        except Exception:
            txt = "Le paquet du coloc est vide. Il les fume plus vite que toi."
    elif c == 'miroir':
        txt = "« T'es un tigre. T'es un TIGRE. » Le miroir n'est pas convaincu, mais toi si."
    _ui()
    _dire(txt)


# ------------------------------------------------------------------ entrer / sortir
def entrer(retour=False):
    G.son.jouer('porte', None, .7, var=0)
    if ETAT['root'] is None:
        _construire()
    ETAT['root'].enabled = True
    ETAT['actif'] = True
    ETAT['t'] = 0.0
    j = G.joueur
    j.rig.cacher(True)
    _mannequin()
    G.UI.hud(False)
    mouse.locked = False
    G.game['paused'] = False
    _ui()
    # une bouteille de VIP rapportee ? -> trophee
    if retour:
        for o in list(G.magasin.INV):
            if o.p is not None and getattr(o.p, 'special', None) == 'bouteille_vip':
                ajouter_trophee(o.p.nom, getattr(o.p, 'litres', 3.0), o.p.c1)
                G.magasin.retirer(o)
                o.detruire()
                G.combat.madness(600, 'Rapporter une bouteille de VIP en trophée')
                _dire("Nouveau trophée sur l'étagère ! Ta mère serait... non.")
    else:
        _dire("Bon. Il est tard, la soirée t'attend. Tu ressembles à rien.")


def sortir():
    import apparence as AP
    G.son.jouer('porte', None, .7, var=0)
    ETAT['actif'] = False
    if ETAT['ui'] is not None:
        destroy(ETAT['ui'])
        ETAT['ui'] = None
    if ETAT['root'] is not None:
        ETAT['root'].enabled = False
    j = G.joueur
    G.changer_look_joueur(AP.look_joueur(G.JOUEUR_LOOK))
    j.rig.cacher(False)
    x, z, yaw = PORTE_RUE
    j.x, j.z, j.yaw = x, z, yaw
    j.vx = j.vz = 0.0
    j.corps.placer((x, 0, z), yaw)
    G.cam_state['yaw'] = yaw
    if not G.game['started']:
        G.jouer()
    else:
        G.UI.hud(True)
        mouse.locked = True
    s, o, f = AP.resume()
    G.UI.notif('Look : %s · Odeur : %s · Flow : %s' % (s, o, f), color.hex('#ffd166'), 5)


def camera_appart(dt):
    """camera fixe dans la chambre (vue de la porte, un peu de haut)."""
    ETAT['t'] += dt
    G.cam_pivot.position = Vec3(O.x + 3.0, 1.55, O.z + 3.0)
    G.cam_pivot.rotation = (12, 215 + math.sin(ETAT['t'] * .15) * 4, 0)
    camera.position = (0, 0, -3.6)
    camera.rotation = (0, 0, 0)
    camera.fov = 70
    G.RD.set_cam(camera.world_position)
    _poser_mannequin(dt)


def pres_de_la_porte(j):
    return math.hypot(j.x - PORTE_RUE[0], j.z - PORTE_RUE[1]) < 1.6
