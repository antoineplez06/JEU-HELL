# -*- coding: utf-8 -*-
"""
OBJETS - tout ce qui traine dans la rue et reagit a la physique, plus les velos.

Objets : poubelles, plots, barrieres de chantier, caisses, cartons, chaises et tables de
terrasse, panneaux "menu", pots de fleurs, sacs poubelle, caddie, ballon, canettes et
bouteilles vides, palettes, trottinettes electriques... On les pousse en marchant, on les
renverse en courant, on trebuche dessus (les objets bas), on se cogne dans les lourds,
les voitures les envoient voler et un objet qui vole fait tomber les gens.

Velos : on monte dessus (Interagir), on pedale (Avancer), on freine (Reculer), on saute
(Sauter). En l'air : Gauche/Droite = 360, Reculer = backflip, Avancer = Superman.
Au sol, Reculer en roulant vite = wheelie. Les velos du range-velo sont cadenasses
(maintenir Interagir pour forcer l'antivol... si personne ne regarde). Bourre, c'est tres dur.
"""
import math
import random
import numpy as np
from ursina import Entity, Vec3, color, destroy
import formes as F

G = None
rng = random.Random(91)
OBJS = []
VELOS = []
RAMPES = []
ETAT = dict(monte=None, force=None, force_t=0.0, figure=None, msg_cd=0.0)

# kind : rayon, hauteur, masse, vitesse pour renverser, frottement, roule, rebond, nom
TYPES = {
    'poubelle': (.36, 1.0, 16, 3.8, 5.0, False, .2, 'la poubelle'),
    'plot': (.22, .62, 1.2, 1.4, 4.0, False, .3, 'le plot'),
    'barriere': (.5, 1.0, 7, 2.4, 6.0, False, .1, 'la barrière'),
    'caisse': (.3, .5, 6, 7.0, 6.0, False, .1, 'la caisse'),
    'carton': (.26, .36, 1.0, 2.2, 4.0, False, .25, 'le carton'),
    'chaise': (.28, .9, 3, 2.0, 5.0, False, .2, 'la chaise'),
    'table': (.38, .75, 7, 3.2, 6.0, False, .1, 'la table'),
    'panneau': (.3, 1.0, 3, 1.7, 5.0, False, .15, 'le panneau'),
    'pot': (.32, .85, 24, 8.0, 7.0, False, .05, 'le pot de fleurs'),
    'sac': (.3, .5, 3, 99.0, 5.5, False, .1, 'le sac poubelle'),
    'caddie': (.45, 1.0, 14, 7.0, .9, False, .2, 'le caddie'),
    'ballon': (.14, .28, .45, 99.0, .5, True, .65, 'le ballon'),
    'canette': (.05, .17, .05, .4, 1.5, True, .35, 'la canette'),
    'bouteille': (.06, .3, .35, .6, 1.8, True, .3, 'la bouteille'),
    'palette': (.55, .14, 12, 99.0, 7.0, False, .05, 'la palette'),
    'trottinette': (.4, 1.1, 12, 1.8, 4.0, False, .15, 'la trottinette'),
}


def _mesh(kind, r):
    mb = F.MB()
    if kind == 'poubelle':
        c = r.choice(['#3f7f5a', '#5a6a7a', '#7a6a3a', '#3f5f8f'])
        mb.rbox((0, .48, 0), (.58, .9, .62), .06, c)
        mb.rbox((0, .95, -.02), (.62, .08, .68), .04, F.dark(c, .75))
        mb.rbox((0, .92, -.36), (.5, .06, .06), .02, F.dark(c, .6))
        for s in (-1, 1):
            mb.cyl((s * .27, .09, -.3), .09, .06, '#1c1c28', M=F.rot_z(90), seg=10)
        mb.rbox((0, .55, .312), (.3, .2, .01), .01, '#f2f0e6')
    elif kind == 'plot':
        mb.rbox((0, .025, 0), (.44, .05, .44), .05, '#ff7a1a')
        mb.cone((0, .05, 0), .18, .57, '#ff7a1a', seg=12)
        for y, rr in ((.2, .14), (.37, .095)):
            mb.cyl((0, y, 0), rr + .004, .06, '#f6f2ea', seg=12, top=False, r2=rr - .014)
    elif kind == 'barriere':
        for s in (-1, 1):
            mb.rbox((s * .55, .06, 0), (.12, .12, .55), .03, '#2a2a36')
            mb.box((s * .55, .5, 0), (.06, .9, .06), '#c9c6dc')
        for k in range(6):
            mb.box((-.5 + k * .2 + .1, .78, 0), (.2, .22, .04), '#d9433b' if k % 2 else '#f6f2ea')
        mb.box((0, .3, 0), (1.1, .06, .04), '#c9c6dc')
    elif kind == 'caisse':
        c = '#b08a5a'
        mb.rbox((0, .25, 0), (.5, .5, .5), .02, c)
        for y in (.08, .42):
            mb.box((0, y, .252), (.5, .08, .01), F.dark(c, .75))
            mb.box((0, y, -.252), (.5, .08, .01), F.dark(c, .75))
        mb.box((0, .25, .254), (.07, .5, .01), F.dark(c, .7))
    elif kind == 'carton':
        c = '#c49a64'
        mb.rbox((0, .18, 0), (.46, .36, .38), .01, c)
        mb.box((0, .36, 0), (.47, .01, .06), '#d9c69a')
        mb.box((.1, .2, .191), (.12, .08, .005), '#2a2a36')
    elif kind == 'chaise':
        c = r.choice(['#3a3d5a', '#8e2f4d', '#2f6a5a'])
        mb.rbox((0, .46, 0), (.42, .04, .42), .02, '#c8a070')
        for sx in (-1, 1):
            for sz in (-1, 1):
                mb.box((sx * .18, .23, sz * .18), (.03, .46, .03), c)
        mb.box((-.18, .7, -.19), (.03, .5, .03), c)
        mb.box((.18, .7, -.19), (.03, .5, .03), c)
        mb.rbox((0, .82, -.19), (.4, .16, .03), .01, '#c8a070')
    elif kind == 'table':
        mb.cyl((0, .72, 0), .38, .04, '#d9d6ea', seg=16, bottom=True)
        mb.cyl((0, .05, 0), .05, .67, '#3a3d5a', seg=8)
        mb.cyl((0, 0, 0), .24, .05, '#3a3d5a', seg=12)
    elif kind == 'panneau':
        c = '#2a2a36'
        for s in (-1, 1):
            mb.rbox((0, .5, s * .14), (.55, .95, .03), .02, '#8a5a3a', F.rot_x(s * 10))
            mb.rbox((0, .55, s * .16), (.45, .7, .01), .01, c, F.rot_x(s * 10))
            for k in range(3):
                mb.box((0, .7 - k * .14, s * .172), (.3 - k * .04, .03, .005), '#f6f2ea', F.rot_x(s * 10))
    elif kind == 'pot':
        mb.cyl((0, 0, 0), .26, .45, '#b8623a', seg=14, r2=.32)
        mb.torus((0, .45, 0), .32, .04, '#a8522a', seg=14, sides=4)
        mb.disc((0, .43, 0), .3, '#4a3626', 14)
        mb.ell((0, .65, 0), (.32, .26, .32), '#3d7b52', seg=10, rings=6)
        mb.ell((.08, .78, -.05), (.18, .14, .18), '#4c9161', seg=8, rings=5)
        for k in range(4):
            mb.ell((math.cos(k) * .18, .8, math.sin(k) * .18), .05, r.choice(['#ff5f8f', '#ffd166', '#ffffff']),
                   seg=6, rings=4)
    elif kind == 'sac':
        c = r.choice(['#2a2c40', '#333650', '#3a3d5a'])
        rr = r.uniform(.24, .3)
        mb.ell((0, rr * .8, 0), (rr, rr * .85, rr * .95), c, seg=10, rings=6)
        mb.ell((0, rr * 1.62, 0), (.06, .08, .06), c, seg=6, rings=4)
    elif kind == 'caddie':
        m = '#c9c6dc'
        mb.box((0, .62, 0), (.55, .03, .85), m)
        for sx in (-1, 1):
            mb.box((sx * .27, .82, 0), (.02, .4, .85), m)
            for k in range(5):
                mb.box((sx * .275, .82, -.4 + k * .2), (.01, .4, .015), m)
        mb.box((0, .82, .42), (.55, .4, .02), m)
        mb.box((0, .82, -.42), (.55, .4, .02), m)
        mb.capsule((-.28, 1.05, -.48), (.28, 1.05, -.48), .025, '#d9433b', seg=6, rings=3)
        for sx in (-1, 1):
            for sz in (-1, 1):
                mb.box((sx * .24, .32, sz * .38), (.02, .6, .02), m)
                mb.cyl((sx * .24, .02, sz * .38), .05, .04, '#1c1c28', M=F.rot_z(90), seg=8)
    elif kind == 'ballon':
        mb.ell((0, .14, 0), .14, '#f6f2ea', seg=12, rings=8)
        for k in range(5):
            a = k * 2 * math.pi / 5
            mb.ell((math.cos(a) * .12, .14 + math.sin(a * 2) * .05, math.sin(a) * .12), .045, '#1c1c28', seg=6, rings=4)
    elif kind == 'canette':
        import boissons as BO
        BO.modele(BO.PAR_KEY[r.choice(['blonde', 'costaude', 'vody_lemon', 'cola', 'energie', 'heinikan50'])], mb, seg=8)
    elif kind == 'bouteille':
        import boissons as BO
        BO.modele(BO.PAR_KEY[r.choice(['heinikan', 'desperados', 'rhone', 'pastis', 'corona'])], mb, seg=8)
    elif kind == 'palette':
        c = '#b8955f'
        for k in range(5):
            mb.box((-.44 + k * .22, .125, 0), (.16, .025, 1.1), c)
        for sz in (-1, 0, 1):
            mb.box((0, .06, sz * .48), (1.1, .1, .12), F.dark(c, .85))
    elif kind == 'trottinette':
        c = r.choice(['#3fd07a', '#ff5f3a', '#3fa7ff'])
        mb.rbox((0, .12, 0), (.16, .05, .75), .02, '#2a2a36')
        for sz in (-.36, .36):
            mb.cyl((0, .1, sz), .1, .05, '#1c1c28', M=F.rot_z(90), seg=10)
        mb.capsule((0, .14, .36), (0, 1.0, .42), .025, c, seg=6, rings=3)
        mb.capsule((-.22, 1.0, .42), (.22, 1.0, .42), .02, '#2a2a36', seg=6, rings=3)
        mb.rbox((0, .6, .4), (.07, .25, .05), .02, c)
    return mb


class Objet:
    def __init__(self, kind, x, z, yaw=None):
        self.kind = kind
        r, h, m, tv, mu, roule, reb, nom = TYPES[kind]
        self.r, self.h, self.m, self.tv, self.mu, self.roule, self.reb, self.nom = r, h, m, tv, mu, roule, reb, nom
        self.x, self.z, self.y = x, z, 0.0
        self.vx = self.vz = self.vy = 0.0
        self.yaw = rng.uniform(0, 360) if yaw is None else yaw
        self.wyaw = 0.0
        self.tombe = False
        self.tilt = 0.0
        self.tilt_v = 0.0
        self.tdir = 0.0
        self.roul = 0.0
        self.actif = False
        self.cd = 0.0
        self.lanceur = None
        self.root = Entity(position=(x, 0, z), shader=G.RD.MONDE)
        self.axe = Entity(parent=self.root)
        self.bascule = Entity(parent=self.axe)
        self.mesh = Entity(parent=self.bascule)
        _mesh(kind, rng).node(kind).reparent_to(self.mesh)
        self.ombre = G.PS.ombre(self.root, lot=True)
        self.ombre.set_scale(r * 2.4)
        if kind in ('canette', 'bouteille', 'ballon') and rng.random() < .6 and kind != 'ballon':
            self.tombe, self.tilt = True, 90.0
            self.tdir = rng.uniform(0, 360)
        self.affiche()
        OBJS.append(self)

    def affiche(self):
        lift = self.r * math.sin(math.radians(self.tilt)) * (.6 if self.kind in ('canette', 'bouteille') else 1.0)
        self.root.position = (self.x, self.y + lift, self.z)
        self.axe.rotation_y = self.tdir
        self.bascule.rotation_x = self.tilt
        self.mesh.rotation_y = self.yaw - self.tdir
        if self.roule and self.tombe:
            self.mesh.rotation_y = 90
            self.bascule.rotation_z = self.roul

    def reveiller(self):
        self.actif = True

    def impulsion(self, vx, vz, vy=0.0, renverse_v=None, par=None):
        self.vx += vx
        self.vz += vz
        self.vy = max(self.vy, vy)
        self.wyaw += rng.uniform(-200, 200) * min(1.0, math.hypot(vx, vz) / 5)
        self.actif = True
        self.lanceur = par
        sp = renverse_v if renverse_v is not None else math.hypot(vx, vz)
        if not self.tombe and sp > self.tv:
            self.renverser(math.degrees(math.atan2(vx, vz)))

    def renverser(self, direction):
        if self.tombe:
            return
        self.tombe = True
        self.tdir = direction
        self.tilt_v = 120.0
        if self.kind == 'poubelle':
            for k in range(2):
                o = Objet('sac', self.x + rng.uniform(-.3, .3), self.z + rng.uniform(-.3, .3))
                a = math.radians(direction + rng.uniform(-40, 40))
                o.impulsion(math.sin(a) * 2.5, math.cos(a) * 2.5, 1.5)
            for k in range(3):
                o = Objet('canette', self.x, self.z)
                a = math.radians(direction + rng.uniform(-60, 60))
                o.impulsion(math.sin(a) * 3.5, math.cos(a) * 3.5, 2.0)
            G.son_bulle(Vec3(self.x, 1.1, self.z), 'BADABOUM !', '#ffd166')

    def maj(self, dt):
        if self.cd > 0:
            self.cd -= dt
        if self.tombe and self.tilt < 90:
            self.tilt_v += 900 * dt
            self.tilt = min(90.0, self.tilt + self.tilt_v * dt)
            if self.tilt >= 90:
                self.tilt_v = 0
        if not self.actif:
            if self.tombe and self.tilt < 90:
                self.affiche()
            return
        g = 18.0
        if self.y > 0 or self.vy > 0:
            self.vy -= g * dt
            self.y += self.vy * dt
            if self.y <= 0:
                self.y = 0.0
                if self.vy < -2.5:
                    self.vy = -self.vy * self.reb
                    if abs(self.vy) > 2 and self.kind in ('canette', 'bouteille'):
                        G.son_bulle(Vec3(self.x, .4, self.z), rng.choice(['Clong !', 'Tink !']), '#cfe6ff')
                else:
                    self.vy = 0.0
        sp = math.hypot(self.vx, self.vz)
        if sp > 1e-4 and self.y <= 0:
            mu = self.mu * (.25 if self.roule and self.tombe else 1.0)
            ns = max(0.0, sp - mu * dt * 3.0)
            self.vx *= ns / sp
            self.vz *= ns / sp
        nx, nz = self.x + self.vx * dt, self.z + self.vz * dt
        rx, rz = statique(nx, nz, self.r)
        if (rx, rz) != (nx, nz):
            # rebond sur un mur
            ddx, ddz = rx - nx, rz - nz
            d = math.hypot(ddx, ddz)
            if d > 1e-6:
                nnx, nnz = ddx / d, ddz / d
                vn = self.vx * nnx + self.vz * nnz
                if vn < 0:
                    self.vx -= (1 + self.reb) * vn * nnx
                    self.vz -= (1 + self.reb) * vn * nnz
                    if -vn > self.tv:
                        self.renverser(math.degrees(math.atan2(-nnx, -nnz)))
        if self.roule and self.tombe:
            self.roul += math.hypot(rx - self.x, rz - self.z) / max(self.r, .03) * 57.3
        self.x, self.z = rx, rz
        self.yaw += self.wyaw * dt
        self.wyaw *= math.exp(-dt * 3)
        self.affiche()
        if sp < .05 and self.y <= 0 and abs(self.vy) < .01 and (not self.tombe or self.tilt >= 90):
            self.vx = self.vz = 0.0
            self.actif = False
            self.lanceur = None


def statique(x, z, r, y=0.0):
    for _ in range(2):
        for s in G.SOLIDS:
            if not s[4] or s[5] < y - .05:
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
            if _h < y - .05:
                continue
            dx, dz = x - cx, z - cz
            rr = r + cr
            d2 = dx * dx + dz * dz
            if d2 < rr * rr:
                d = math.sqrt(d2) if d2 > 1e-10 else 1e-5
                if d2 <= 1e-10:
                    dx, dz = 1, 0
                x += dx / d * (rr - d)
                z += dz / d * (rr - d)
    return min(max(x, -70), 70), min(max(z, -34.6), 57.4)


# ---------------------------------------------------------------------------
#  PLACEMENT
# ---------------------------------------------------------------------------
PLACEMENTS = [
    # poubelles le long des trottoirs
    ('poubelle', 11.9, -12, 270), ('poubelle', 11.9, 34, 270), ('poubelle', -11.4, 9.0, 90),
    ('poubelle', 13.4, 15.2, 0), ('poubelle', -11.5, -31, 90), ('poubelle', 31.0, 38.6, 180),
    ('poubelle', -25.2, 6.8, 0), ('poubelle', -27.2, -31.8, 0), ('poubelle', -65.0, 10.0, 90),
    # chantier : une tranchee entouree de barrieres et de plots
    ('barriere', -5.5, -21.3, 0), ('barriere', -3.3, -21.3, 0), ('barriere', -5.5, -25.7, 0),
    ('barriere', -3.3, -25.7, 0), ('barriere', -6.75, -23.5, 90), ('barriere', -2.05, -23.5, 90),
    ('plot', -7.3, -21.0, None), ('plot', -1.5, -21.0, None), ('plot', -7.3, -26.0, None), ('plot', -1.5, -26.0, None),
    ('palette', -8.6, -24.5, 0), ('carton', -8.4, -22.6, None),
    # sacs poubelle devant les immeubles
    ('sac', 30.6, 4.4, None), ('sac', 31.1, 5.0, None), ('sac', 30.4, 5.3, None), ('sac', 31.2, 3.9, None),
    ('sac', -13.0, 6.8, None), ('sac', -12.7, 7.4, None), ('sac', 13.0, 36.6, None), ('sac', 13.4, 37.2, None),
    # livraison derriere le Pakpak (caisses, cartons, palette)
    ('caisse', 30.6, 15.0, 0), ('caisse', 30.6, 14.4, 10), ('caisse', 30.7, 14.7, 0), ('carton', 29.5, 15.3, None),
    ('carton', 29.9, 14.6, None), ('palette', 26.0, 15.0, 0),
    # terrasse devant la boite (les fumeurs)
    ('table', -7.4, 34.8, 0), ('chaise', -8.1, 34.3, 220), ('chaise', -6.7, 34.4, 140),
    # pots de fleurs de chaque cote des portes
    ('pot', -11.3, 23.4, 0), ('pot', -11.3, 30.6, 0), ('pot', 13.2, 22.6, 0), ('pot', 13.2, 28.4, 0),
    # caddie du Pakpak abandonne (les trottinettes en libre-service sont de vrais vehicules, voir init)
    ('caddie', 15.5, 14.0, 30),
    # parc : un ballon oublie
    ('ballon', 22.0, -9.0, None),
    # canettes et bouteilles vides qui trainent la ou les gens boivent
    ('canette', -4.0, 16.0, None), ('canette', -5.0, 12.2, None), ('canette', -6.4, 30.4, None),
    ('canette', 4.0, 37.5, None), ('canette', 6.2, 35.2, None), ('canette', -9.6, 12.0, None),
    ('bouteille', -6.0, 12.5, None), ('bouteille', 3.5, 35.5, None), ('bouteille', -9.5, 20.0, None),
    # skatepark : on y boit avant la boite
    ('canette', -32.0, -11.0, None), ('canette', -34.6, -14.2, None), ('canette', -31.0, -23.5, None),
    ('canette', -59.0, -2.0, None), ('canette', -61.0, -5.4, None), ('canette', -47.0, 6.0, None),
    ('bouteille', -33.0, -13.6, None), ('bouteille', -60.4, -1.2, None), ('bouteille', -30.0, -26.0, None),
    ('caddie', -63.0, -28.0, 160), ('plot', -44.0, -9.0, None), ('plot', -43.0, -9.6, None),
    ('carton', -64.0, 15.0, None), ('sac', -64.6, 16.0, None), ('sac', -63.9, 16.4, None),
    ('ballon', -40.0, 8.0, None),
]


def init(g):
    global G
    G = g
    for d in G.D.DATA.get('plateformes', []):
        Plateforme(d['rect'], d['h'], d.get('rampe'))
    for (k, x, z, yaw) in PLACEMENTS:
        Objet(k, x, z, yaw)
    for (x, z, yaw, col, verrou, kind) in ((12.4, -17.0, 270, '#e8735a', True, 'velo'),
                                           (12.4, -16.1, 270, '#3fa7a0', True, 'velo'),
                                           (12.4, -15.2, 270, '#f2c230', True, 'velo'),
                                           (7.6, 37.6, 200, '#7f9c84', False, 'cargo'),
                                           (24.5, -8.4, 120, '#8a8aa8', False, 'velo'),
                                           (-33.6, -15.0, 30, '#ff3f7f', False, 'bmx'),
                                           (-31.4, -9.8, 200, '#2a2a36', False, 'skate'),
                                           (-60.0, -6.0, 80, '#ffd166', False, 'skate'),
                                           (-58.8, -1.0, 300, '#3fd0ff', False, 'bmx'),
                                           # mobylettes attachees (chaine) : crochetage + demarrage a l'ancienne
                                           (11.2, 29.0, 10, '#5fb7a0', True, 'mobylette'),
                                           (-15.0, 56.6, 95, '#e8735a', True, 'mobylette'),
                                           # trottinettes electriques en libre-service (se louent 1 euro, ou se forcent)
                                           (11.6, 10.5, 15, '#7dd957', True, 'trottinette'),
                                           (11.3, 11.6, 25, '#7dd957', True, 'trottinette'),
                                           (-7.8, 39.6, 80, '#3fd0ff', True, 'trottinette'),
                                           (-19.5, 7.6, 200, '#7dd957', True, 'trottinette')):
        v = Velo(x, z, yaw, col, verrou, kind)
        if kind == 'trottinette':
            v.location = True
    Module('halfpipe', -50.0, -20.5, 90)
    Module('funbox', -44.0, 1.5, 0)
    Module('kicker', -35.5, -4.0, 270)
    Module('kicker', -57.5, 9.0, 90)
    Module('kicker', -40.0, 13.0, 180)
    Module('kicker', -30.5, 2.5, 270)
    for k, p in enumerate(G.gens.RIDERS):
        v = Velo(p.x, p.z, 0, ['#ff8a2a', '#3fd0ff', '#8fd14f'][k % 3], False, p.monture_kind)
        v.couche = False
        v.lean = 0.0
        v.pnj = p
        p.velo = v
        p.wi = k * 3
        p.hp_phase = k * 1.3
        p.trick_rate = 0.0
        p.trick = None
        v.affiche()
    G.livraison.creer_mobylette()
    for g_ in G.gens.GROUPES:
        for p in g_['membres']:
            if p.ind.get('velo_cargo'):
                for v in VELOS:
                    if v.cargo:
                        v.proprio = p
    # les skates et BMX poses au skatepark appartiennent aux gens d'a cote
    for v in VELOS:
        if v.kind in ('skate', 'bmx') and v.pnj is None and v.proprio is None:
            best, bd = None, 14.0
            for g_ in G.gens.GROUPES:
                for p in g_['membres']:
                    d = math.hypot(p.x - v.x, p.z - v.z)
                    if d < bd:
                        best, bd = p, d
            v.proprio = best


# ---------------------------------------------------------------------------
#  MODULES DU SKATEPARK : tremplins, funbox, half-pipe
# ---------------------------------------------------------------------------
class Module:
    """surface roulante definie par une hauteur h(v) le long de l'axe v (local), sur une largeur W."""

    def __init__(self, kind, x, z, yaw):
        self.kind = kind
        self.x, self.z, self.yaw = x, z, yaw
        a = math.radians(yaw)
        self.f = (math.sin(a), math.cos(a))
        self.d = (math.cos(a), -math.sin(a))
        if kind == 'kicker':
            self.W, self.L, self.H = 1.7, 2.3, .6
            self.v0, self.v1 = 0.0, self.L
        elif kind == 'funbox':
            self.W, self.H = 3.2, .6
            self.up, self.deck = 1.9, 2.8
            self.L = self.up * 2 + self.deck
            self.v0, self.v1 = 0.0, self.L
        else:       # halfpipe : deux courbes face a face + plateformes
            self.W, self.H, self.plat, self.fond = 5.0, 1.9, 1.6, 4.0
            self.L = self.fond + 2 * self.H
            self.v0, self.v1 = -self.plat, self.L + self.plat
        self.construire()
        RAMPES.append(self)

    def local(self, x, z):
        dx, dz = x - self.x, z - self.z
        return dx * self.d[0] + dz * self.d[1], dx * self.f[0] + dz * self.f[1]

    def h_v(self, v):
        if self.kind == 'kicker':
            if 0 <= v <= self.L:
                return self.H * v / self.L
            return None
        if self.kind == 'funbox':
            if v < 0 or v > self.L:
                return None
            if v < self.up:
                return self.H * v / self.up
            if v > self.up + self.deck:
                return self.H * (self.L - v) / self.up
            return self.H
        H = self.H
        if v < self.v0 or v > self.v1:
            return None
        if v <= 0 or v >= self.L:
            return H
        if v < H:
            return H - math.sqrt(max(0.0, H * H - (H - v) ** 2))
        if v > self.L - H:
            w = self.L - v
            return H - math.sqrt(max(0.0, H * H - (H - w) ** 2))
        return 0.0

    def hauteur(self, x, z):
        u, v = self.local(x, z)
        if abs(u) > self.W / 2:
            return None
        return self.h_v(v)

    def construire(self):
        mb = F.MB()
        bois, beton, metal = '#c49a64', '#7c7a90', '#b8b5cc'     # V26 : béton assorti au sol (plus de blanc cramé)
        W2 = self.W / 2
        if self.kind == 'kicker':
            ang = math.degrees(math.atan2(self.H, self.L))
            ln = math.hypot(self.L, self.H)
            mb.box((0, self.H / 2, self.L / 2), (self.W, .05, ln), bois, F.rot_x(-ang))
            for k in range(6):
                mb.box((0, self.H / 2 + .03, k * self.L / 6 + .2), (self.W + .02, .02, .05), '#a07a48', F.rot_x(-ang))
            for sx in (-1, 1):
                mb.add([(sx * W2, 0, 0), (sx * W2, 0, self.L), (sx * W2, self.H, self.L)], [(sx, 0, 0)] * 3, '#8a6a40')
            mb.box((0, self.H / 2, self.L - .02), (self.W, self.H, .04), '#8a6a40')
            mb.box((0, self.H, self.L - .03), (self.W, .03, .06), metal)
        elif self.kind == 'funbox':
            for sgn, v0 in ((1, 0.0), (-1, self.L)):
                ang = math.degrees(math.atan2(self.H, self.up))
                ln = math.hypot(self.up, self.H)
                M = F.rot_x(-ang) if sgn > 0 else F.rot_x(ang)
                mb.box((0, self.H / 2, v0 + sgn * self.up / 2), (self.W, .05, ln), beton, M)
            mb.box((0, self.H - .02, self.L / 2), (self.W, .05, self.deck), '#b6b3c8')
            for sx in (-1, 1):
                mb.box((sx * W2, self.H / 2 - .01, self.L / 2), (.06, self.H, self.deck + .02), '#8f8ca3')
                mb.add([(sx * W2, 0, 0), (sx * W2, 0, self.up), (sx * W2, self.H, self.up)], [(sx, 0, 0)] * 3, '#8f8ca3')
                mb.add([(sx * W2, 0, self.L), (sx * W2, 0, self.L - self.up), (sx * W2, self.H, self.L - self.up)],
                       [(sx, 0, 0)] * 3, '#8f8ca3')
            mb.capsule((0, self.H + .3, self.up + .3), (0, self.H + .3, self.L - self.up - .3), .03, metal, seg=6, rings=3)
            for v in (self.up + .3, self.L - self.up - .3):
                mb.box((0, self.H + .15, v), (.05, .3, .05), '#9a98ae')
            mb.box((W2 - .4, self.H + .01, self.L / 2), (.5, .01, .5), '#ff5fb7')
        else:
            n = 14
            H = self.H
            for side in (0, 1):
                prev = None
                for i in range(n + 1):
                    th = math.pi / 2 * i / n
                    vv = H - H * math.sin(th) if side == 0 else self.L - H + H * math.sin(th)
                    hh = H - H * math.cos(th)
                    if prev is not None:
                        pv, ph = prev
                        cv, ch = (pv + vv) / 2, (ph + hh) / 2
                        ln = math.hypot(vv - pv, hh - ph) + .01
                        ang = math.degrees(math.atan2(hh - ph, vv - pv))
                        mb.box((0, ch, cv), (self.W, .06, ln), '#b9b6cb' if i % 2 else '#aeabc2', F.rot_x(-ang))
                    prev = (vv, hh)
                vp = -self.plat / 2 if side == 0 else self.L + self.plat / 2
                mb.box((0, H - .03, vp), (self.W, .06, self.plat), '#9e9bb3')
                mb.box((0, H / 2, vp), (self.W, H, self.plat - .1), '#8a879e')
                mb.capsule((-W2, H + .02, 0 if side == 0 else self.L), (W2, H + .02, 0 if side == 0 else self.L),
                           .04, metal, seg=6, rings=3)
                for sx in (-1, 1):
                    mb.box((sx * W2, H + .5, vp), (.04, 1.0, self.plat), '#6a6a80')
                    mb.box((sx * W2, H + 1.0, vp), (.06, .05, self.plat), metal)
            mb.box((0, .02, self.L / 2), (self.W, .04, self.fond), '#b4b1c6')
            for sx in (-1, 1):
                pts = []
                for i in range(n + 1):
                    th = math.pi / 2 * i / n
                    pts.append((H - H * math.sin(th), H - H * math.cos(th)))
                for i in range(n):
                    (va, ha), (vb, hb) = pts[i], pts[i + 1]
                    mb.add([(sx * W2, 0, va), (sx * W2, ha, va), (sx * W2, hb, vb), (sx * W2, 0, va), (sx * W2, hb, vb),
                            (sx * W2, 0, vb)], [(sx, 0, 0)] * 6, '#8f8ca3')
                    va2, vb2 = self.L - va, self.L - vb
                    mb.add([(sx * W2, 0, va2), (sx * W2, ha, va2), (sx * W2, hb, vb2), (sx * W2, 0, va2),
                            (sx * W2, hb, vb2), (sx * W2, 0, vb2)], [(sx, 0, 0)] * 6, '#8f8ca3')
            tag_mb = F.MB()
        e = Entity(position=(self.x, 0, self.z), rotation_y=self.yaw, shader=G.RD.MONDE)
        mb.node(self.kind).reparent_to(e)



class Plateforme:
    """un sol surélevé (le carré VIP de la boîte) ou un escalier (rampe montante le long d'un axe)."""
    kind = 'plateforme'

    def __init__(self, rect, h, rampe=None):
        self.rect, self.H, self.rampe = rect, h, rampe
        RAMPES.append(self)
        PLATEFORMES.append(self)

    def hauteur(self, x, z):
        x0, x1, z0, z1 = self.rect
        if not (x0 <= x <= x1 and z0 <= z <= z1):
            return None
        if self.rampe == 'x-':                      # monte vers les x décroissants (en haut à x0)
            return self.H * (x1 - x) / (x1 - x0)
        if self.rampe == 'x+':
            return self.H * (x - x0) / (x1 - x0)
        if self.rampe == 'z-':
            return self.H * (z1 - z) / (z1 - z0)
        if self.rampe == 'z+':
            return self.H * (z - z0) / (z1 - z0)
        return self.H


PLATEFORMES = []


def hauteur_plateforme(x, z):
    """hauteur du sol surélevé sous (x, z), 0 ailleurs (pour les PNJ et les objets : rapide)."""
    h = 0.0
    for p in PLATEFORMES:
        hh = p.hauteur(x, z)
        if hh is not None and hh > h:
            h = hh
    return h


def hauteur_sol(x, z):
    h = 0.0
    for r in RAMPES:
        hh = r.hauteur(x, z)
        if hh is not None and hh > h:
            h = hh
    return h


def rampe_sous(x, z):
    for r in RAMPES:
        if r.hauteur(x, z) is not None:
            return r
    return None


# ---------------------------------------------------------------------------
#  VELOS
# ---------------------------------------------------------------------------
def _velo_mesh(col, kind):
    cadre, roue = F.MB(), F.MB()
    if kind == 'trottinette':
        # trottinette electrique en libre-service : plateau, potence, guidon, boitier/QR code
        cadre.rbox((0, .1, .02), (.17, .05, .78), .02, '#2a2a36')
        cadre.rbox((0, .128, .02), (.15, .008, .72), .004, '#3a3b4a')
        cadre.rbox((0, .1, -.4), (.14, .06, .1), .02, col)                  # garde-boue arriere
        cadre.capsule((0, .1, .38), (0, 1.0, .45), .022, col, seg=8, rings=3)  # potence
        cadre.capsule((-.24, 1.0, .45), (.24, 1.0, .45), .018, '#2a2a36', seg=6, rings=3)
        for sx in (-1, 1):
            cadre.capsule((sx * .2, 1.0, .45), (sx * .25, 1.0, .45), .026, '#1c1c28', seg=6, rings=3)
        cadre.rbox((0, .9, .47), (.11, .13, .05), .015, col)                 # boitier
        cadre.box((0, .9, .497), (.06, .06, .004), '#ffffff')               # QR code
        cadre.box((0, .9, .4995), (.03, .03, .002), '#1c1c28')
        cadre.box((0, .55, .43), (.08, .04, .04), '#ffd166')                 # phare
        rw = .1
        for zz in (-.36, .42):
            pass
        roue.cyl((0, 0, 0), rw, .045, '#1c1c28', M=F.rot_z(90), seg=14)
        roue.cyl((0, 0, 0), rw * .55, .05, '#b8b5cc', M=F.rot_z(90), seg=10)
        return cadre, roue
    if kind == 'mobylette':
        # mobylette facon "103" : cadre, reservoir, selle, carter, garde-boue, phare, porte-bagage
        cadre.capsule((0, .3, -.48), (0, .62, -.05), .04, col, seg=8, rings=3)
        cadre.capsule((0, .62, -.05), (0, .82, .4), .045, col, seg=8, rings=3)
        cadre.capsule((0, .3, .52), (0, .86, .44), .03, '#3a3b55', seg=8, rings=3)     # fourche
        cadre.ell((0, .74, .18), (.12, .1, .22), col, seg=12, rings=6)                  # reservoir
        cadre.rbox((0, .78, -.22), (.2, .07, .42), .03, '#2a2a36')                      # selle
        cadre.rbox((0, .38, .0), (.22, .2, .3), .04, '#8a8aa0')                         # moteur
        cadre.capsule((.12, .3, -.05), (.14, .26, -.62), .03, '#b8b5cc', seg=6, rings=3)  # pot
        cadre.capsule((-.3, .98, .42), (.3, .98, .42), .02, '#2a2a36', seg=6, rings=3)
        cadre.capsule((0, .86, .44), (0, .98, .42), .025, '#3a3b55', seg=6, rings=3)
        cadre.ell((0, .9, .5), (.08, .08, .05), '#fff2c8', seg=10, rings=5)              # phare
        for zz, rr in ((-.48, .32), (.52, .32)):
            cadre.rbox((0, rr, zz), (.12, .05, .5), .03, col, F.rot_x(0))                # garde-boue
        cadre.rbox((0, .62, -.6), (.3, .04, .3), .01, '#3a3b55')                         # porte-bagage
        rw = .25
        roue.torus((0, 0, 0), rw, .045, '#1c1c28', F.rot_z(90), seg=20, sides=6)
        roue.cyl((0, 0, 0), rw - .05, .05, '#9a98ae', M=F.rot_z(90), seg=14)
        return cadre, roue
    if kind == 'skate':
        cadre.rbox((0, .1, 0), (.24, .03, .62), .012, col)
        for sz in (-1, 1):
            cadre.rbox((0, .115, sz * .36), (.23, .025, .14), .01, col, F.rot_x(sz * 18))
            cadre.box((0, .07, sz * .22), (.18, .03, .05), '#b8b5cc')
        cadre.box((0, .118, 0), (.22, .006, .58), '#2a2a36')
        for sx in (-1, 1):
            for sz in (-1, 1):
                roue.cyl((sx * .1, .035, sz * .22), .035, .035, '#f6f2ea', M=F.rot_z(90), seg=10)
        return cadre, roue
    big = kind != 'bmx'
    rw = .3 if big else .24
    zb = .62 if kind == 'cargo' else (.5 if big else .4)
    zr = -.5 if big else -.4
    ys = .72 if big else .58
    pts = dict(ar=(0, rw, zr), pd=(0, rw - .02, -.02), se=(0, ys, -.2), dir=(0, ys + .06, zb - .12),
               av=(0, rw, zb + (.35 if kind == 'cargo' else 0)))
    ep = .024 if big else .03
    for a_, b_ in (('ar', 'pd'), ('pd', 'se'), ('se', 'ar'), ('se', 'dir'), ('pd', 'dir'), ('dir', 'av')):
        cadre.capsule(pts[a_], pts[b_], ep, col, seg=6, rings=3)
    cadre.rbox((0, ys + .04, -.22), (.12, .05, .24), .02, '#2a2a36')
    cadre.capsule((0, ys + .06, zb - .12), (0, ys + .24, zb - .16), .02, '#3a3b55', seg=6, rings=3)
    cadre.capsule((-.26, ys + .24, zb - .16), (.26, ys + .24, zb - .16), .02, '#2a2a36', seg=6, rings=3)
    cadre.cyl((0, rw - .02, -.02), .07, .03, '#9a98ae', M=F.rot_z(90), seg=10)
    if kind == 'bmx':
        for sx in (-1, 1):
            cadre.cyl((sx * .1, rw, zr), .015, .1, '#c9c6dc', M=F.rot_z(90), seg=6)
    if kind == 'cargo':
        cadre.rbox((0, .5, .55), (.6, .4, .55), .04, '#b08a5a')
        cadre.rbox((0, .5, .55), (.52, .36, .47), .03, '#8a6a40')
        cadre.box((0, .3, .55), (.62, .04, .58), '#3a3b55')
        cadre.ell((.1, .72, .55), (.18, .1, .14), '#4c9161', seg=8, rings=4)
    roue.torus((0, 0, 0), rw, .03 if big else .036, '#1c1c28', F.rot_z(90), seg=20, sides=5)
    roue.torus((0, 0, 0), rw - .03, .01, '#b8b5cc', F.rot_z(90), seg=16, sides=3)
    for k in range(6):
        a = k * math.pi / 6
        roue.box((0, 0, 0), (.006, (rw * 2 - .06) * abs(math.cos(a)) + .01, .006), '#b8b5cc', F.rot_x(math.degrees(a)))
    roue.cyl((-.03, 0, 0), .035, .06, '#9a98ae', M=F.rot_z(90), seg=8)
    return cadre, roue


class Velo:
    def __init__(self, x, z, yaw, col, verrou, kind='velo'):
        self.x, self.z, self.yaw = x, z, yaw
        self.kind = kind
        self.cargo = kind == 'cargo'
        self.skate = kind == 'skate'
        self.y = self.vy = 0.0
        self.speed = 0.0
        self.lean = 0.0
        self.pitch = 0.0
        self.spin = 0.0
        self.flip = 0.0
        self.kick = 0.0
        self.couche = False
        self.verrou = verrou
        self.proprio = None
        self.vole = False
        self.col = col
        self.wheelie_t = 0.0
        self.air_t = 0.0
        self.superman_t = 0.0
        self.slide = (0.0, 0.0)
        self.phase = 0.0
        self.vert = False
        self.pente = 0.0
        self.pnj = None
        self.root = Entity(position=(x, 0, z), rotation_y=yaw, shader=G.RD.MONDE)
        self.yawn = Entity(parent=self.root)
        self.leann = Entity(parent=self.yawn)
        self.trott = kind == 'trottinette'
        self.moby = kind == 'mobylette'
        self.location = False          # trottinette en libre-service : se loue (ou se force)
        zr = -.22 if self.skate else {'bmx': -.4, 'trottinette': -.36, 'mobylette': -.48}.get(kind, -.5)
        self.pivot = Entity(parent=self.leann, position=(0, 0, zr))
        self.kickn = Entity(parent=self.pivot, position=(0, .1, -zr))
        self.corps = Entity(parent=self.kickn, position=(0, -.1, 0))
        cadre, roue = _velo_mesh(col, kind)
        cadre.node('cadre').reparent_to(self.corps)
        self.roues = []
        if self.skate:
            w = Entity(parent=self.corps)
            roue.node('roues').reparent_to(w)
        else:
            rw = {'bmx': .24, 'trottinette': .1, 'mobylette': .25}.get(kind, .3)
            zf = {'bmx': .4, 'trottinette': .42, 'mobylette': .52}.get(kind, .5) + (.35 if self.cargo else 0)
            self.rw = rw
            for zz in (zr, zf):
                w = Entity(parent=self.corps, position=(0, rw, zz))
                roue.node('roue').reparent_to(w)
                self.roues.append(w)
        self.ombre = G.PS.ombre(self.root)
        self.ombre.set_scale(.4 if self.skate else .7, 1, .9 if self.skate else (1.3 if self.trott else 1.7))
        self.verrou_ent = None
        if verrou and kind != 'trottinette':
            mb = F.MB()
            if kind == 'mobylette':
                for k_ in range(7):
                    mb.torus((0, k_ * .05, 0), .035, .01, '#c9c6dc', F.rot_x(90 * (k_ % 2)), seg=8, sides=3)
                self.verrou_ent = Entity(parent=self.corps, position=(.08, .1, zr), rotation_z=0)
            else:
                mb.torus((0, 0, 0), .07, .015, '#ffd166', seg=10, sides=4)
                self.verrou_ent = Entity(parent=self.corps, position=(.05, .35, zr), rotation_z=90)
            mb.node('cadenas').reparent_to(self.verrou_ent)
        if self.couche:
            self.lean = 80
        if kind in ('bmx', 'skate') and not verrou and rng.random() < .5:
            self.couche = True
            self.lean = 85
        self.affiche()
        VELOS.append(self)

    @property
    def nom(self):
        return {'skate': 'le skate', 'bmx': 'le BMX', 'cargo': 'le vélo cargo', 'trottinette': 'la trottinette',
                'mobylette': 'la mobylette'}.get(self.kind, 'le vélo')

    def affiche(self):
        self.root.position = (self.x, self.y, self.z)
        self.root.rotation_y = self.yaw
        self.yawn.rotation_y = self.spin
        self.leann.rotation_z = self.lean
        self.pivot.rotation_x = -self.pitch - self.flip
        self.kickn.rotation_z = self.kick



def monture():
    return ETAT['monte']


def velo_proche(j):
    best, bd = None, 1.6
    for v in VELOS:
        if v is ETAT['monte'] or v.pnj is not None:
            continue
        d = math.hypot(v.x - j.x, v.z - j.z)
        if d < bd:
            best, bd = v, d
    return best, bd


def monter(v):
    j = G.joueur
    if v.verrou:
        return
    if j.etat != 'ok':
        return
    G.magasin.planquer(G.magasin.tenu()) if G.magasin.tenu() and not G.magasin.tenu().paye else None
    ETAT['monte'] = v
    v.couche = False
    v.lean = 0.0
    v.speed = 0.0
    j.yaw = v.yaw
    j.x, j.z = v.x, v.z
    if v.proprio is not None and not v.vole:
        v.vole = True
        p = v.proprio
        G.combat.madness(150, 'Voler ' + v.nom + ' de ' + p.ind['prenom'])
        if p.actif and p.etat == 'ok' and math.hypot(p.x - j.x, p.z - j.z) < 20:
            if v.cargo:
                p.dire("MON VÉLO CARGO !!! Au voleur ! Il y a mon compost dedans !", 3.5, '#ff6b6b')
            else:
                p.dire(rng.choice(["Hé ! C'est mon " + v.nom[3:] + " ça !", "REPOSE ÇA !", "Au voleur !!"]), 3, '#ff6b6b')
            p.ind['relation'] = -5
            G.dialogues.rep(-1)
            if p.groupe is not None:
                G.gens.GROUPES[p.groupe]['hostile'] = True
    if v.trott:
        G.UI.notif('En trottinette !  %s accélérer · %s freiner · %s petit saut' % (
            G.nt('avancer'), G.nt('reculer'), G.nt('sauter')), color.hex('#7fd0ff'), 4.5)
    elif v.moby:
        G.UI.notif('En mobylette !  %s gaz · %s freiner · %s klaxon · ça va vite, attention' % (
            G.nt('avancer'), G.nt('reculer'), G.nt('crier')), color.hex('#7fd0ff'), 4.5)
        G.son_bulle(Vec3(v.x, 1.1, v.z), 'VROUM VROUM !', '#ffd166')
    elif v.skate:
        G.UI.notif('En skate !  %s pousser · %s freiner/manual · %s ollie (en l\'air : 360, kickflip, grab)' % (
            G.nt('avancer'), G.nt('reculer'), G.nt('sauter')), color.hex('#7fd0ff'), 4.5)
    else:
        G.UI.notif('À vélo !  %s pédaler · %s freiner/wheelie · %s sauter (en l\'air : 360, backflip, Superman)' % (
            G.nt('avancer'), G.nt('reculer'), G.nt('sauter')), color.hex('#7fd0ff'), 4.5)


def descendre(eject=None):
    v = ETAT['monte']
    j = G.joueur
    if v is None:
        return
    ETAT['monte'] = None
    a = math.radians(v.yaw)
    if eject is None:
        j.x, j.z = G.resolve(v.x + math.cos(a) * .7, v.z - math.sin(a) * .7, j.radius, j)
        v.speed = 0.0
        v.pitch = v.flip = v.spin = v.kick = 0.0
        v.y = hauteur_sol(v.x, v.z)
        v.vert = False
    else:
        v.couche = True
        v.slide = (math.sin(a) * v.speed * .6, math.cos(a) * v.speed * .6)
        v.speed = 0.0
        v.lean = rng.choice((-1, 1)) * (85 if v.skate else 80)
        v.pitch = v.flip = v.kick = 0.0
        v.spin = 0.0
        v.vert = False
        v.y = hauteur_sol(v.x, v.z)
        j.y = 0.0
        j.ko(2.0, eject)
    j.y = 0.0
    v.affiche()


def crash(raison, k=1.0):
    v = ETAT['monte']
    if v is None:
        return
    a = math.radians(v.yaw)
    sp = max(3.0, v.speed)
    j = G.joueur
    j.dire(rng.choice(['WOUAAAAH !', 'NOOOON !', 'AÏE AÏE AÏE !', 'Le vélo m\'a trahi !']), 1.8, '#ffd166')
    descendre((math.sin(a) * sp * .9 * k, 4.0 + sp * .2, math.cos(a) * sp * .9 * k))
    G.secousse(.8)
    G.combat.madness(int(20 + sp * 4), raison)


def forcer_antivol(v):
    ETAT['force'] = v
    ETAT['force_t'] = 0.0


def _rang(i):
    return G.competences.rang(i)


def _manque(txt):
    def f():
        G.UI.notif(txt + '  [%s] arbre de compétences' % G.nt('competences'), color.hex('#ff8a3d'), 4.5)
        G.joueur.dire(rng.choice(["J'sais pas faire ça...", "Hmm. Faudrait que j'apprenne.", "Comment on fait déjà ?"]),
                      2.0, '#ffd166')
    return f


def louer(v):
    m = G.magasin.ETAT
    if m['argent'] < 1.0:
        G.UI.notif('Il faut 1 € pour débloquer la trottinette.', color.hex('#ff6b6b'), 3)
        return
    m['argent'] -= 1.0
    G.UI.popup_argent(-1.0)
    v.verrou = False
    v.location = False
    G.son_bulle(Vec3(v.x, 1.1, v.z), 'BIP BIP ! Bonne route !', '#7dffb0')
    monter(v)


def proprio_present(v):
    p = v.proprio
    return (p is not None and not v.vole and p.actif and p.etat == 'ok'
            and math.hypot(p.x - v.x, p.z - v.z) < 16)


def interactions(j):
    out = []
    if ETAT['monte'] is not None:
        out.append((0.0, 'Descendre ' + v_nom(ETAT['monte']), lambda: descendre()))
        return out
    v, d = velo_proche(j)
    if v is not None:
        if v.verrou:
            if v.location:
                out.append((d, 'Louer la trottinette (1 €)', lambda v=v: louer(v)))
                if _rang('crochetage') >= 1:
                    out.append((d + .05, 'Forcer le boîtier (maintenir)', lambda v=v: forcer_antivol(v)))
            elif v.moby:
                if _rang('crochetage') >= 1 and _rang('cablage') >= 1:
                    out.append((d, 'Voler la mobylette (maintenir)', lambda v=v: forcer_antivol(v)))
                else:
                    out.append((d, 'Mobylette attachée (compétences Débrouille requises)',
                                _manque("Pour voler une mobylette : Crochetage + Démarrage à l'ancienne.")))
            else:
                if _rang('crochetage') >= 1:
                    out.append((d, "Forcer l'antivol (maintenir)", lambda v=v: forcer_antivol(v)))
                else:
                    out.append((d, 'Vélo attaché (compétence Crochetage requise)',
                                _manque('Pour forcer un antivol : compétence Crochetage (arbre Débrouille).')))
        elif v.pnj is None:
            if proprio_present(v) and _rang('arrache') < 1:
                out.append((d, '%s est à %s (compétence Vol à l\'arraché requise)' % (v.nom.capitalize(),
                                                                                       v.proprio.ind['prenom']),
                            _manque("Pour piquer les affaires de quelqu'un sous son nez : Vol à l'arraché.")))
            else:
                out.append((d, ('Ramasser ' if v.couche and v.skate else ('Relever ' if v.couche else 'Monter sur ')) + v.nom,
                            lambda v=v: monter(v)))
    # piquer sa monture a quelqu'un qui roule
    for p in G.gens.RIDERS:
        if p.velo is None or p.etat != 'ok' or not p.actif:
            continue
        dp = math.hypot(p.x - j.x, p.z - j.z)
        if dp < 1.7 and abs(p.velo.y - j.y) < .8:
            if _rang('arrache') >= 1:
                out.append((dp, 'Piquer %s de %s' % (p.velo.nom, p.ind['prenom']), lambda p=p: arracher(p)))
            else:
                out.append((dp + .2, 'Piquer %s de %s (Vol à l\'arraché requis)' % (p.velo.nom, p.ind['prenom']),
                            _manque("Pour arracher un skate ou un vélo à quelqu'un : Vol à l'arraché.")))
    return out


def v_nom(v):
    return {'le skate': 'du skate', 'le BMX': 'du BMX', 'le vélo cargo': 'du vélo cargo', 'la trottinette': 'de la trottinette',
            'la mobylette': 'de la mobylette'}.get(v.nom, 'du vélo')


def arracher(p):
    v = p.velo
    j = G.joueur
    f = G.soiree.fx()
    chance = .5 + .25 * (_rang('arrache') - 1) - .3 * f['trebuche'] + (.25 if v.speed < 1.5 else 0)
    if rng.random() < chance:
        # il tombe, on file avec
        G.gens.RIDERS.remove(p)
        p.velo = None
        v.pnj = None
        v.proprio = p
        v.vole = True
        p.role = 'passant'
        p.path = [(-44, -8), (-36, 4), (-50, 10), (-58, -2)]
        p.path_i = 0
        a = math.radians(v.yaw)
        p.ko(2.2, (math.sin(a) * 2, 3.0, math.cos(a) * 2), par_joueur=True)
        p.dire(rng.choice(["HÉ ! MON SKATE !!", "Mais t'es malade ?!", "REVIENS ICI !"]), 3, '#ff6b6b')
        if getattr(p, 'ind', None):
            p.ind['relation'] = -5
        G.dialogues.rep(-1)
        v.y = hauteur_sol(v.x, v.z)
        v.speed = 0.0
        G.combat.madness(220, 'Vol à l\'arraché')
        monter(v)
        G.combat.bagarre(p) if hasattr(G.combat, 'bagarre') else None
    else:
        p.dire(rng.choice(["Tente même pas.", "Lâche mon guidon !", "Eh oh, ça va pas ?"]), 2.5, '#ff9a9a')
        a = math.radians(p.yaw)
        j.ko(1.4, (math.sin(a) * 3, 2.5, math.cos(a) * 3))
        G.combat.madness(40, 'Vol à l\'arraché raté')


def temoins_vol():
    n = []
    for q in G.NPCS:
        if not q.actif or q.etat != 'ok' or q.role in ('danseur', 'dj'):
            continue
        if math.hypot(q.x - G.joueur.x, q.z - G.joueur.z) < 10:
            n.append(q)
    return n


def maj_force(dt):
    v = ETAT['force']
    if v is None:
        return
    j = G.joueur
    if not G.tient('interagir') or math.hypot(v.x - j.x, v.z - j.z) > 1.8 or j.etat != 'ok':
        ETAT['force'] = None
        G.UI.set_progres('')
        return
    ETAT['force_t'] += dt * (1 - .35 * G.soiree.fx()['trebuche'])
    base = {'trottinette': 2.0, 'mobylette': 3.6}.get(v.kind, 2.4)
    duree = base * (1 - .25 * max(0, _rang('crochetage') - 1))
    k = min(1.0, ETAT['force_t'] / duree)
    if v.moby and k > .6 and rng.random() < dt * 4:
        G.son_bulle(Vec3(v.x, .7, v.z), rng.choice(['BZZT !', 'Tchik...', 'Brrrr...']), '#ffd166')
    j.geste, j.gt, j.geste_dur = 'attrape', 0.0, .3
    import noms_jauges
    quoi = {'trottinette': 'Forcer le boîtier', 'mobylette': 'Chaîne puis fils du contact'}.get(v.kind, "Forcer l'antivol")
    G.UI.set_progres("%s…  %d %%  ·  %s" % (quoi, int(k * 100), noms_jauges.nom(noms_jauges.ANTIVOL, k)), k)
    if k >= 1:
        ETAT['force'] = None
        G.UI.set_progres('')
        v.verrou = False
        if v.verrou_ent:
            v.verrou_ent.enabled = False
        v.location = False
        G.son_bulle(Vec3(v.x, .8, v.z), 'VROUM !' if v.moby else 'CLAC !', '#ffd166')
        G.combat.madness({'mobylette': 260, 'trottinette': 90}.get(v.kind, 150), 'Voler ' + v.nom)
        tem = temoins_vol()
        if tem and rng.random() < (.55 + .08 * len(tem)) * (1 - .15 * _rang('discret')):
            q = rng.choice(tem)
            q.dire(rng.choice(["AU VOLEUR ! Il pique un vélo !", "Hé ! C'est pas ton vélo !", "Je t'ai vu !!"]), 3,
                   '#ff6b6b')
            G.dialogues.rep(-1)
            if getattr(q, 'ind', None):
                q.ind['relation'] -= 2
        monter(v)


def maj_velos(dt):
    for v in VELOS:
        if v is ETAT['monte']:
            continue
        if v.couche and (abs(v.slide[0]) + abs(v.slide[1]) > .05):
            sx, sz = v.slide
            v.x, v.z = statique(v.x + sx * dt, v.z + sz * dt, .4)
            k = math.exp(-dt * 2.5)
            v.slide = (sx * k, sz * k)
            v.affiche()


# ---------------------------------------------------------------------------
#  CONDUITE (appelee par le jeu a la place de la marche)
# ---------------------------------------------------------------------------
def conduire(dt, mz, mx, run, saut, active):
    v = ETAT['monte']
    j = G.joueur
    f = G.soiree.fx()
    assist = .5 if G.CFG.get('controles_assistes') else 1.0
    t = G.game['t']
    sol = hauteur_sol(v.x, v.z)
    au_sol = (v.y <= sol + .02 and v.vy <= 0) and not v.vert
    a = math.radians(v.yaw)
    fx, fz = math.sin(a), math.cos(a)
    moteur = v.trott or v.moby
    if au_sol:
        if v.skate:
            vmax = 9.0 if run else 6.0
        elif v.trott:
            vmax = 7.2 if run else 6.2
        elif v.moby:
            vmax = 13.5 if run else 10.0
        else:
            vmax = 11.5 if run else 7.5
        vmax *= (1 - .3 * f['lent']) * (1.1 if _rang('roi') else 1.0)
        acc = 5.0 if v.trott else ((4.0 if run else 3.2) if v.moby else (4.0 if run else 3.0))
        if mz > 0 and v.speed < vmax:
            v.speed = min(vmax, v.speed + acc * dt)
            if not moteur:
                v.phase += dt * (abs(v.speed) * 2.4 + 2)
        elif mz < 0 and moteur:
            v.speed = max(-1.0, v.speed - 8.0 * dt)
        elif mz < 0:
            if v.speed > 3.5:
                v.wheelie_t += dt
                v.pitch = min(42.0 if not v.skate else 14.0, v.pitch + 70 * dt)
                v.speed = max(0.0, v.speed - .8 * dt)
            else:
                v.speed = max(-1.5, v.speed - 7.0 * dt)
        else:
            v.speed *= math.exp(-dt * .3)
        if mz >= 0 or v.speed <= 3.5:
            if v.wheelie_t > 1.2:
                nom = 'MANUAL' if v.skate else 'WHEELIE'
                G.combat.madness(int(25 * v.wheelie_t), '%s de %.1f s' % (nom.capitalize(), v.wheelie_t))
                G.UI.figure('%s  %.1f s' % (nom, v.wheelie_t))
            v.wheelie_t = 0.0
            v.pitch = max(0.0, v.pitch - 120 * dt)
        if v.pitch > 20 and rng.random() < dt * f['chute'] * 1.5 * assist:
            v.pitch += 30
        if v.pitch > 55:
            crash('Wheelie raté', -.4)
            return
        # pente : la gravite freine en montee, accelere en descente
        sol_av = hauteur_sol(v.x + fx * .25, v.z + fz * .25)
        pente = (sol_av - sol) / .25
        v.speed -= 9.0 * max(-2.5, min(2.5, pente)) * dt * .85
    # direction (on ne tourne pas dans une courbe raide)
    rate = (95 + 55 * min(1.0, abs(v.speed) / 4)) * (1 if abs(v.speed) > .3 else .4)
    if v.vert:
        rate = 0
    v.yaw += mx * rate * dt * (1 if v.speed >= 0 else -1)
    der = f['derive'] * assist
    wob = (math.sin(t * 1.9) * .6 + math.sin(t * 3.7 + 1) * .4) * der
    v.yaw += wob * 40 * dt * min(1.0, abs(v.speed) / 3)
    v.lean += ((mx * min(28.0, abs(v.speed) * 3.2) + wob * 18) - v.lean) * min(1.0, dt * 6)
    if au_sol and abs(v.speed) > 2.0 and rng.random() < dt * f['chute'] * .07 * assist * (1 - .12 * _rang('pilote')):
        crash('Chute ' + v_nom(v) + ' (bourré)')
        return
    a = math.radians(v.yaw)
    fx, fz = math.sin(a), math.cos(a)
    if saut and v.moby:
        pass                     # pas de saut en mobylette (le klaxon est sur la touche Crier)
    elif saut and au_sol:
        v.vy = 4.0 if v.skate else (2.6 if v.trott else 4.3)
        v.air_t = 0.0
        if v.skate:
            G.son_bulle(Vec3(v.x, v.y + .3, v.z), 'Tchak !', '#ffffff')
    # avance (pas d'avance horizontale pendant un "air" vertical dans le half-pipe)
    pas = 0.0 if v.vert else v.speed * dt
    nx, nz = v.x + fx * pas, v.z + fz * pas
    nsol = hauteur_sol(nx, nz)
    if au_sol and v.speed > 0:
        if nsol < sol - .08 and v.pente > .25 and v.speed > 2.5:
            # on quitte le haut d'un tremplin : envol
            v.vy = v.speed * min(1.0, v.pente) * .75
            G.son_bulle(Vec3(v.x, v.y + .6, v.z), 'HOP !', '#ffd166')
        if v.pente > 2.2 and v.y > 1.3:
            # haut de la courbe du half-pipe : air vertical
            v.vert = True
            v.vy = min(7.5, v.speed * .95)
            v.speed = 0.0
            v.air_t = 0.0
    if au_sol:
        v.pente = (nsol - sol) / max(1e-4, abs(pas)) if abs(pas) > 1e-4 else v.pente
    rx, rz = statique(nx, nz, .3 if v.skate else .42, max(v.y, nsol))
    if au_sol and nsol - sol > .3:
        rx, rz = v.x, v.z          # marche trop haute (arriere d'un tremplin, bord de plateforme) = mur
    bloque = math.hypot(rx - nx, rz - nz)
    if bloque > .02 and abs(v.speed) > 4.8:
        v.x, v.z = rx, rz
        crash('Foncer dans un mur ' + ('en ' + v.nom[3:] if v.nom.startswith('le ') else 'avec ' + v.nom))
        return
    if bloque > .02:
        v.speed *= .4
    v.x, v.z = rx, rz
    sol = hauteur_sol(v.x, v.z)
    # en l'air
    if v.y > sol + .02 or v.vy > 0 or v.vert:
        v.vy -= 15 * dt
        v.y += v.vy * dt
        v.air_t += dt
        if active and v.air_t > .08 and not v.moby:
            if mx != 0:
                v.spin += mx * (420 if v.trott else 620) * dt
            if v.trott:
                pass
            elif mz < 0:
                if v.skate:
                    v.kick += 900 * dt
                else:
                    v.flip -= 560 * dt
            if mz > 0 and not v.trott:
                v.superman_t += dt
        if v.y <= sol and v.vy <= 0:
            vy_imp = -v.vy
            v.y = sol
            v.vy = 0.0
            if v.vert:
                # on retombe dans la courbe : demi-tour automatique
                v.vert = False
                v.yaw += 180
                v.spin -= 180
                v.speed = max(3.0, vy_imp * .92)
            atterrir(v)
            if ETAT['monte'] is None:
                return
    else:
        v.y = sol
    for w in v.roues:
        w.rotation_x += v.speed * dt / getattr(v, 'rw', .3) * 57.3
    v.affiche()
    j.x, j.z = v.x, v.z
    j.y = v.y
    j.vy = 0.0
    j.yaw = v.yaw
    j.vx, j.vz = fx * v.speed, fz * v.speed
    j.vit = abs(v.speed)
    j.phase = v.phase
    for p in G.NPCS:
        if p.etat != 'ok' or not p.actif or abs(v.speed) < 3.0 or p.role == 'rider':
            continue
        if math.hypot(p.x - v.x, p.z - v.z) < p.radius + .45 and abs(p.y - v.y) < 1:
            if p.ko(2.0, (fx * v.speed * .8, 3.5, fz * v.speed * .8), par_joueur=True):
                p.dire(rng.choice(G.AIE_LINES), 1.8, '#ff9a9a')
                G.compter_ko(p)
                G.combat.madness(60 if v.moby else 40, 'Renverser quelqu\'un ' + ('en ' + v.nom[3:] if v.nom.startswith('le ') else 'avec ' + v.nom))
                G.dialogues.rep(-.5)
            elif p.lourd > 1.5:
                crash('Foncer dans le videur', -.5)
                return
            if abs(v.speed) > 6.5:
                crash('Accident')
                return
            v.speed *= .5


def atterrir(v):
    tours = v.spin / 360.0
    flips = -v.flip / 360.0
    kicks = v.kick / 360.0
    res_s = abs(v.spin - round(tours) * 360)
    res_f = abs(-v.flip - round(flips) * 360)
    res_k = abs(v.kick - round(kicks) * 360)
    f = G.soiree.fx()
    noms = []
    pts = 0
    n_t, n_f, n_k = abs(round(tours)), abs(round(flips)), abs(round(kicks))
    if n_t:
        noms.append({1: '360', 2: '720', 3: '1080'}.get(n_t, '%d tours' % n_t))
        pts += 90 * n_t
    if n_f:
        noms.append('BACKFLIP' if n_f == 1 else 'DOUBLE BACKFLIP')
        pts += 220 * n_f
    if n_k:
        noms.append('KICKFLIP' if n_k == 1 else ('DOUBLE KICKFLIP' if n_k == 2 else 'TRIPLE KICKFLIP'))
        pts += 110 * n_k
    if v.superman_t > .25:
        noms.append('GRAB' if v.skate else 'SUPERMAN')
        pts += 70
    if v.skate and not noms and v.air_t > .35:
        noms.append('OLLIE')
        pts += 20
    marge = 10 * _rang('equilibriste')
    rate = (res_s > 50 + marge or res_f > 45 + marge or res_k > 60 + marge
            or (pts > 20 and rng.random() < f['chute'] * .45 * (1 - .12 * _rang('pilote'))))
    v.spin = v.flip = v.kick = 0.0
    v.superman_t = 0.0
    v.air_t = 0.0
    if rate:
        crash('Figure ratée' + (' (' + ' + '.join(noms) + ')' if noms else ''))
        return
    if noms:
        bonus = 1.0 + G.soiree.IV.etat * .15
        G.combat.madness(int(pts * bonus), 'Figure : ' + ' + '.join(noms))
        G.UI.figure(' + '.join(noms) + ' !')
        if pts > 20:
            G.joueur.dire(rng.choice(['YEEEAH !', 'TROP FORT !', 'Je suis un dieu !', 'Wouhouuu !']), 1.6, '#7fd0ff')
            G.complete('figure')
        for p in G.NPCS:
            if getattr(p, 'ind', None) and p.ind['arch'] == 'influenceur' and math.hypot(p.x - v.x, p.z - v.z) < 12:
                p.dire("Je filme ! Refais-le ! C'est viral, ça !", 2.5, '#ff9ab8')
                G.combat.madness(int(pts * .5), 'Filmé par une influenceuse')
                break


def _Ry(d):
    a = math.radians(d)
    c, s_ = math.cos(a), math.sin(a)
    return np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]])


def _Rz(d):
    a = math.radians(d)
    c, s_ = math.cos(a), math.sin(a)
    return np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]])


def _Rx(d):
    a = math.radians(d)
    c, s_ = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s_], [0, s_, c]])


def pose_cycliste(P, v=None):
    """transforme une pose (repere du velo/skate) en positions monde (meme chaine que les Entity)."""
    v = v or ETAT['monte']
    L = np.array(P, dtype=np.float64)
    zr = -.22 if v.skate else {'bmx': -.4, 'trottinette': -.36, 'mobylette': -.48}.get(v.kind, -.5)
    piv = np.array([0, 0, zr])
    if v.skate:
        L[:, 1] += .11
    elif v.trott:
        L[:, 1] += .12
    elif v.kind == 'bmx':
        L[:, 1] -= .1
    Rp = _Rx(-v.pitch - v.flip)
    Ryl = _Ry(v.yaw + v.spin) @ _Rz(-v.lean)
    loc = piv + (L - piv) @ Rp.T
    return loc @ Ryl.T + np.array([v.x, v.y, v.z])


def etat_pose(v=None):
    v = v or ETAT['monte']
    if v is None:
        return None
    pf = getattr(v, 'pose_force', None)          # V14 : le livreur a l'arret / qui tend l'enveloppe
    if pf:
        return pf
    if v.skate:
        return 'skate'
    if v.trott:
        return 'trott'
    if v.moby:
        return 'moby'
    if v.superman_t > 0 and v.y > .05:
        return 'velo_superman'
    if v.pitch > 12:
        return 'velo_cabre'
    return 'velo'


# ---------------------------------------------------------------------------
#  CONTACTS AVEC LES OBJETS
# ---------------------------------------------------------------------------
def coup_de_pied(j, fx, fz):
    best, bd = None, 1.4
    for o in OBJS:
        dx, dz = o.x - j.x, o.z - j.z
        d = math.hypot(dx, dz)
        if d < bd + o.r and d > 1e-3 and (dx * fx + dz * fz) / d > .3:
            best, bd = o, d
    if best is None:
        return False
    k = 9.0 / max(1.0, best.m ** .45)
    best.impulsion(fx * k, fz * k, 1.5 + k * .3, renverse_v=k * 1.3, par=j)
    G.son_bulle(Vec3(best.x, .6, best.z), rng.choice(['BOUM !', 'PAF !', 'Shboing !']), '#ffd166')
    G.combat.madness(8, 'Shooter dans ' + best.nom)
    return True


def contacts(dt):
    j = G.joueur
    f = G.soiree.fx()
    v = ETAT['monte']
    acteurs = [(j, 70.0, j.vx, j.vz, True)]
    for p in G.NPCS:
        if p.actif and p.etat == 'ok' and p.vit > .3:
            acteurs.append((p, 70.0, p.vx, p.vz, False))
    for o in OBJS:
        for (p, pm, pvx, pvz, est_j) in acteurs:
            dx, dz = o.x - p.x, o.z - p.z
            rr = o.r + p.radius * .85
            if abs(dx) > rr or abs(dz) > rr:
                continue
            d2 = dx * dx + dz * dz
            if d2 >= rr * rr or d2 < 1e-8:
                continue
            if est_j and (j.etat != 'ok' or o.y > 1.4):
                continue
            d = math.sqrt(d2)
            nx, nz = dx / d, dz / d
            vrel = (pvx - o.vx) * nx + (pvz - o.vz) * nz
            sp = math.hypot(pvx, pvz)
            mo = o.m
            if vrel > 0:
                J = vrel * 1.2 * pm / (pm + mo)
                o.impulsion(nx * J, nz * J, min(2.5, J * .2) if mo < 3 else 0.0, renverse_v=vrel * pm / (pm + mo) * 1.5,
                            par=p)
            sep = rr - d
            if est_j and v is None:
                part = mo / (pm + mo)
                j.x, j.z = G.resolve(j.x - nx * sep * part, j.z - nz * sep * part, j.radius, j)
                o.x, o.z = statique(o.x + nx * sep * (1 - part), o.z + nz * sep * (1 - part), o.r)
            else:
                o.x, o.z = statique(o.x + nx * sep, o.z + nz * sep, o.r)
            o.actif = True
            if est_j and v is None and o.cd <= 0 and j.etat == 'ok':
                seuil = 6.6 - 2.2 * f['trebuche']
                bas = o.h < .7 or o.tombe
                if bas and sp > 4.2 - 1.5 * f['trebuche'] and o.kind not in ('canette', 'bouteille', 'ballon'):
                    o.cd = 1.0
                    j.ko(1.4, (j.vx * .9, 3.5, j.vz * .9))
                    j.corps.impulsion((j.vx * .6, 1, j.vz * .6), [G.Ph.TETE, G.Ph.TORSE])
                    j.dire(rng.choice(['WOUAAAH !', 'Qui a mis ça là ?!', 'Oups !']), 1.5, '#ffd166')
                    G.combat.madness(12, 'Trébucher sur ' + o.nom)
                    if G.magasin.ETAT['dans_pak']:
                        G.magasin.attention(2.5)
                    return
                if not bas and mo > 10 and sp > seuil:
                    o.cd = 1.0
                    j.ko(1.6, (-j.vx * .35, 2.2, -j.vz * .35))
                    j.dire('BONK !', 1.2, '#ffd166')
                    G.son_bulle(Vec3(o.x, 1.4, o.z), '* BONK *', '#ffffff')
                    G.secousse(.7)
                    return
                if o.kind in ('canette', 'bouteille') and sp > 2.5 and rng.random() < .5:
                    G.son_bulle(Vec3(o.x, .4, o.z), rng.choice(['Clang !', 'Tink !']), '#cfe6ff')
    # objets qui volent -> font tomber les gens
    for o in OBJS:
        if not o.actif:
            continue
        sp = math.hypot(o.vx, o.vz)
        if sp < 5.5 or o.m < .3:
            continue
        for p in G.PERSOS:
            if not p.actif or p.etat != 'ok' or p is o.lanceur or p.invuln > 0:
                continue
            if math.hypot(p.x - o.x, p.z - o.z) < p.radius + o.r and o.y < 1.6:
                if p.ko(1.6, (o.vx * .5, 2.5, o.vz * .5)):
                    G.son_bulle(Vec3(p.x, 1.6, p.z), 'BONK !', '#ffd166')
                    if p is not j:
                        p.dire(rng.choice(G.AIE_LINES), 1.6, '#ff9a9a')
                        G.compter_ko(p)
                        if o.lanceur is j:
                            G.combat.madness(30, 'Assommer quelqu\'un avec ' + o.nom)
                o.vx *= .4
                o.vz *= .4
    # objets entre eux (seulement ceux qui bougent)
    mob = [o for o in OBJS if o.actif]
    for o in mob:
        for q in OBJS:
            if q is o:
                continue
            dx, dz = q.x - o.x, q.z - o.z
            rr = o.r + q.r
            if abs(dx) > rr or abs(dz) > rr:
                continue
            d2 = dx * dx + dz * dz
            if d2 >= rr * rr or d2 < 1e-8:
                continue
            d = math.sqrt(d2)
            nx, nz = dx / d, dz / d
            vrel = (o.vx - q.vx) * nx + (o.vz - q.vz) * nz
            if vrel > 0:
                J = vrel * 1.1 * o.m / (o.m + q.m)
                q.impulsion(nx * J, nz * J, renverse_v=J * 1.2, par=o.lanceur)
                o.vx -= nx * J * q.m / max(o.m, .01) * .5
                o.vz -= nz * J * q.m / max(o.m, .01) * .5
            sep = (rr - d) * .5
            q.x, q.z = statique(q.x + nx * sep, q.z + nz * sep, q.r)
            o.x, o.z = statique(o.x - nx * sep, o.z - nz * sep, o.r)


def chocs_voitures():
    for c in G.CARS:
        if c.speed < 2:
            continue
        for o in OBJS:
            if o.z < 42 or o.z > 54:
                continue
            if abs(o.x - c.cx) < 2.3 + o.r and abs(o.z - c.lane_z) < 1.1 + o.r and o.y < 1.2:
                side = 1 if o.z > c.lane_z else -1
                o.impulsion(c.dir * c.speed * 1.05 + rng.uniform(-1, 1), side * rng.uniform(1, 3),
                            3 + c.speed * .25, renverse_v=99)
                if o.m > 5 and rng.random() < .5:
                    c.klaxon()
        for v in VELOS:
            if v is ETAT['monte'] or v.z < 42 or v.z > 54 or getattr(v, 'livreur', False):
                continue
            if abs(v.x - c.cx) < 2.6 and abs(v.z - c.lane_z) < 1.4:
                v.couche = True
                v.lean = 80
                v.slide = (c.dir * c.speed * .8, (1 if v.z > c.lane_z else -1) * 2.0)
                v.affiche()


CIRCUIT = [(-44.0, -2.0), (-44.0, 11.5), (-50.0, 13.5), (-62.0, 11.0), (-62.5, 9.0), (-47.0, 9.0), (-38.0, 6.5),
           (-32.0, 0.0), (-32.0, -4.0), (-42.0, -4.0), (-44.5, -3.0)]


def maj_riders(dt):
    for p in G.gens.RIDERS:
        v = p.velo
        if p.etat != 'ok' or not p.actif:
            if not v.couche:
                v.couche = True
                v.lean = 85
                v.spin = v.kick = 0.0
                v.y = hauteur_sol(v.x, v.z)
                v.affiche()
            continue
        if v.couche:
            v.couche = False
            v.lean = 0.0
            v.x, v.z = p.x, p.z
            v.speed = 0.0
            v.vy = 0.0
        if p.circuit == 'halfpipe':
            hp = next((m for m in RAMPES if m.kind == 'halfpipe'), None)
            if hp is None:
                continue
            p.hp_phase += dt * 1.15
            sn, cs = math.sin(p.hp_phase), math.cos(p.hp_phase)
            vv = hp.L / 2 + (hp.L / 2 - .04) * sn
            yy = hp.h_v(vv) or 0.0
            yy += max(0.0, (abs(sn) - .965) / .035) * 1.1
            v.x = hp.x + hp.f[0] * vv
            v.z = hp.z + hp.f[1] * vv
            want = hp.yaw if cs > 0 else hp.yaw + 180
            v.yaw = G.lerp_angle(v.yaw, want, dt * 5)
            v.y = yy
            v.speed = abs(cs) * 6
            v.lean = 0.0
            if abs(sn) > .985 and p.trick is None and rng.random() < .5:
                p.trick = 'kick'
            if abs(sn) < .9:
                p.trick = None
                v.kick = 0.0
            if p.trick == 'kick':
                v.kick += 900 * dt
        else:
            tx, tz = CIRCUIT[p.wi % len(CIRCUIT)]
            dx, dz = tx - v.x, tz - v.z
            d = math.hypot(dx, dz)
            if d < 1.3:
                p.wi += 1
            vmax = 5.5 if v.skate else 6.8
            v.speed += (vmax - v.speed) * min(1.0, dt * 1.5)
            want = math.degrees(math.atan2(dx, dz))
            v.yaw = G.lerp_angle(v.yaw, want, dt * 3.2)
            diff = (want - v.yaw + 180) % 360 - 180
            v.lean += (max(-22, min(22, diff * .4)) - v.lean) * min(1.0, dt * 5)
            a = math.radians(v.yaw)
            fx, fz = math.sin(a), math.cos(a)
            nx, nz = v.x + fx * v.speed * dt, v.z + fz * v.speed * dt
            sol = hauteur_sol(v.x, v.z)
            nsol = hauteur_sol(nx, nz)
            if v.y > sol + .02 or v.vy > 0:
                v.vy -= 15 * dt
                v.y += v.vy * dt
                if p.trick == 'spin':
                    v.spin += p.trick_rate * dt
                elif p.trick == 'kick':
                    v.kick += p.trick_rate * dt
                elif p.trick == 'flip':
                    v.flip -= p.trick_rate * dt
                if v.y <= nsol and v.vy <= 0:
                    v.y = nsol
                    v.vy = 0.0
                    v.spin = v.kick = v.flip = 0.0
                    p.trick = None
            else:
                if nsol < sol - .08 and v.pente > .25:
                    v.vy = v.speed * min(1.0, v.pente) * .75
                    T = max(.3, 2 * v.vy / 15)
                    p.trick = rng.choice(['spin', 'kick', None] if v.skate else ['spin', 'flip', None])
                    p.trick_rate = 360 / T
                    if rng.random() < .3 and not p.bul:
                        p.dire(rng.choice(['YEAAAH !', 'Trop propre !', 'Regarde ça !', 'Wouhou !']), 1.6)
                v.pente = (nsol - sol) / max(1e-4, v.speed * dt)
                v.y = nsol
            v.x, v.z = nx, nz
            v.phase += dt * (v.speed * 2.4 + 2)
            p.phase = v.phase
        for w in v.roues:
            w.rotation_x += v.speed * dt / .3 * 57.3
        v.affiche()
        a = math.radians(v.yaw)
        p.x, p.z, p.y = v.x, v.z, v.y
        p.yaw = v.yaw
        p.vit = v.speed
        p.vx, p.vz = math.sin(a) * v.speed, math.cos(a) * v.speed


def klaxonner():
    """touche Crier sur un vehicule : klaxon (mobylette) ou sonnette (velo, trottinette), ou un cri (skate)."""
    v = ETAT['monte']
    if v is None or ETAT.get('klaxon_t', 0) > 0:
        return
    ETAT['klaxon_t'] = .6
    if v.moby:
        G.son.jouer('klaxon_moby', (v.x, v.y + 1.0, v.z), 1.0)
        txt = rng.choice(['POUET POUET !', 'TUUUT !', 'POUÊÊÊT !'])
        rep = ["Oh ça va hein !", "T'as cru t'étais où ?", "Calme-toi Valentino Rossi."]
    elif v.skate:
        G.crier()
        return
    else:
        G.son.jouer('sonnette', (v.x, v.y + 1.0, v.z), 1.0)
        txt = rng.choice(['DRING DRING !', 'DRIIING !'])
        rep = ["On est pas sur une piste cyclable !", "Ouais ouais, on t'a vu.", "Il se croit au Tour de France."]
    G.son_bulle(Vec3(v.x, v.y + 1.2, v.z), txt, '#ffd166')
    for p in G.NPCS:
        if p.etat == 'ok' and p.actif and math.hypot(p.x - v.x, p.z - v.z) < 7 and getattr(p, 'ind', None) \
                and rng.random() < .3:
            p.dire(rng.choice(rep), 2.2)
            break


def _sons_monture():
    v = ETAT['monte']
    if v is None:
        return
    sp = abs(v.speed)
    pos = (v.x, v.y + .4, v.z)
    if v.moby:
        G.son.boucle('monture', 'boucle_moby', pos, .5 + .25 * min(1.0, sp / 10), rate=.75 + sp / 13.5 * .85)
    elif v.trott:
        if sp > .3:
            G.son.boucle('monture', 'boucle_trott', pos, .15 + .3 * min(1.0, sp / 6), rate=.6 + sp / 7.0 * .7)
    elif v.skate:
        if sp > .5 and v.y <= hauteur_sol(v.x, v.z) + .05:
            G.son.boucle('monture', 'boucle_skate', pos, .25 + .4 * min(1.0, sp / 7), rate=.7 + sp / 9.0 * .6)
    elif sp > 1.0:
        G.son.boucle('monture', 'boucle_velo', pos, .35, rate=.6 + sp / 11.0)


def maj(dt):
    ETAT['msg_cd'] -= dt
    ETAT['klaxon_t'] = max(0.0, ETAT.get('klaxon_t', 0.0) - dt)
    _sons_monture()
    maj_riders(dt)
    maj_force(dt)
    maj_velos(dt)
    jx, jz = G.joueur.x, G.joueur.z
    for o in OBJS:
        if o.actif or (o.tombe and o.tilt < 90):
            o.maj(dt)
    contacts(dt)
    chocs_voitures()
