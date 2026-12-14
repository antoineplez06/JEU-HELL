# -*- coding: utf-8 -*-
"""
VIE - ce qui anime la ville : feux tricolores (les voitures s'arretent au rouge),
pigeons qui s'envolent quand on approche, un chat, de la vapeur, des papillons de nuit.
"""
import math
import random
from ursina import Entity, Vec3, color, destroy, camera
from panda3d.core import TransparencyAttrib
import formes as F

G = None
rng = random.Random(21)
FEU = dict(t=0.0, phase='voitures')      # voitures (vert) -> orange -> pietons (rouge voitures)
CYCLE = (('voitures', 11.0), ('orange', 2.2), ('pietons', 7.0))
AMPOULES = []
PIGEONS = []
CALME = [False]          # V14 : délire « parler aux pigeons » : ils viennent picorer devant toi au lieu de s'envoler
APPAT = [None]
VAPEUR = []
PAPILLONS = []
CHAT = {}


def init(g):
    global G
    G = g
    D = G.D.DATA
    for (x, z, r) in D.get('feux', []):
        M = F.rot_y(r)
        import numpy as np
        o = np.array([x, 0, z])
        bulbes = []
        for k, c in enumerate(('#ff3a3a', '#ffb02a', '#3aff7a')):
            e = Entity(shader=G.RD.LUMINEUX)
            mb = F.MB()
            mb.disc((0, 0, 0), .14, c, 14, M=F.rot_x(90))
            mb.node('ampoule').reparent_to(e)
            p = o + M @ np.array([0, 3.58 - k * .37, .35])
            e.position = Vec3(*p)
            e.rotation_y = r
            bulbes.append(e)
        pie = []
        for k, c in enumerate(('#ff3a3a', '#3aff7a')):
            e = Entity(shader=G.RD.LUMINEUX)
            mb = F.MB()
            mb.rbox((0, 0, 0), (.16, .16, .02), .03, c)
            mb.node('pieton').reparent_to(e)
            p = o + M @ np.array([0, 2.33 - k * .25, -.24])
            e.position = Vec3(*p)
            e.rotation_y = r
            pie.append(e)
        AMPOULES.append((bulbes, pie))
    for (x, z) in D.get('pigeons', []):
        for _ in range(rng.randint(4, 7)):
            PIGEONS.append(Pigeon(x + rng.uniform(-1.5, 1.5), z + rng.uniform(-1.5, 1.5)))
    for (x, z) in D.get('vapeur', []):
        VAPEUR.append(dict(x=x, z=z, cd=0.0))
    lampes = D.get('lampes', [])
    for (lx, ly, lz) in lampes[::3]:
        for _ in range(3):
            e = Entity(model='sphere', scale=.04, color=color.hex('#fff2c8'), shader=G.RD.LUMINEUX)
            PAPILLONS.append(dict(e=e, c=Vec3(lx, ly, lz), a=rng.uniform(0, 6), r=rng.uniform(.25, .5),
                                  v=rng.uniform(2, 4), h=rng.uniform(-.2, .2)))
    cx, cy, cz = D['chat']
    CHAT['e'] = Entity(position=(cx, cy, cz), shader=G.RD.MONDE, rotation_y=200)
    mb = F.MB()
    mb.ell((0, .14, 0), (.13, .12, .22), '#3a3348', seg=12, rings=8)
    mb.ell((0, .3, .17), .1, '#3a3348', seg=12, rings=8)
    for s in (-1, 1):
        mb.cone((s * .055, .37, .17), .04, .08, '#3a3348', seg=6)
        mb.ell((s * .04, .31, .26), (.022, .028, .01), '#d8ff6a', seg=6, rings=4)
    mb.node('chat').reparent_to(CHAT['e'])
    q = Entity(parent=CHAT['e'], position=(0, .12, -.2), shader=G.RD.MONDE)
    mq = F.MB()
    mq.capsule((0, 0, 0), (0, .3, -.12), .025, '#3a3348', seg=6, rings=3)
    mq.node('queue').reparent_to(q)
    CHAT['queue'] = q
    CHAT['cd'] = 0.0


def feu_voitures():
    """True si les voitures doivent s'arreter."""
    return FEU['phase'] in ('orange', 'pietons')


def maj_feux(dt):
    FEU['t'] += dt
    for i, (ph, dur) in enumerate(CYCLE):
        if ph == FEU['phase'] and FEU['t'] >= dur:
            FEU['phase'] = CYCLE[(i + 1) % len(CYCLE)][0]
            FEU['t'] = 0.0
            break
    ph = FEU['phase']
    sig = (ph, ph == 'pietons' and FEU['t'] > 5.0 and int(FEU['t'] * 4) % 2)
    if sig == FEU.get('_vu'):                           # V15 : on ne repeint les feux que quand ils changent
        return
    FEU['_vu'] = sig
    for bulbes, pie in AMPOULES:
        etats = {'voitures': (0, 0, 1), 'orange': (0, 1, 0), 'pietons': (1, 0, 0)}[ph]
        for b, on in zip(bulbes, etats):
            b.set_color_scale(1.4, 1.4, 1.4, 1) if on else b.set_color_scale(.18, .18, .22, 1)
        rouge, vert = (0, 1) if ph == 'pietons' else (1, 0)
        clign = ph == 'pietons' and FEU['t'] > 5.0 and int(FEU['t'] * 4) % 2
        pie[0].set_color_scale(*((1.4, 1.4, 1.4, 1) if rouge else (.18, .18, .22, 1)))
        pie[1].set_color_scale(*((1.4, 1.4, 1.4, 1) if vert and not clign else (.18, .18, .22, 1)))


class Pigeon:
    def __init__(self, x, z):
        self.e = Entity(position=(x, 0, z), rotation_y=rng.uniform(0, 360), shader=G.RD.MONDE)
        mb = F.MB()
        gris = rng.choice(['#8a8aa8', '#7a7a96', '#9a98b0'])
        mb.ell((0, .1, 0), (.07, .065, .11), gris, seg=10, rings=6)
        mb.ell((0, .16, .08), .045, '#6a6a86', seg=8, rings=5)
        mb.ell((0, .14, .06), (.04, .02, .03), '#6fb08a', seg=8, rings=4)
        mb.cone((0, .16, .12), .012, .03, '#e0a040', M=F.rot_x(90), seg=5)
        mb.capsule((0, .08, -.1), (0, .1, -.16), .025, '#6a6a86', seg=6, rings=3)
        mb.node('pigeon').reparent_to(self.e)
        self.ailes = []
        for s in (-1, 1):
            a = Entity(parent=self.e, position=(s * .05, .12, 0), shader=G.RD.MONDE)
            ma = F.MB()
            ma.ell((s * .07, 0, -.01), (.07, .012, .07), gris, seg=8, rings=4)
            ma.node('aile').reparent_to(a)
            self.ailes.append((a, s))
        self.home = Vec3(x, 0, z)
        self.etat = 'sol'
        self.t = rng.uniform(0, 5)
        self.vel = Vec3(0, 0, 0)
        self.cd = 0.0

    def maj(self, dt):
        self.t += dt
        j = G.joueur
        d = math.hypot(j.x - self.e.x, j.z - self.e.z)
        if CALME[0] and APPAT[0] is not None and math.hypot(self.home.x - APPAT[0][0], self.home.z - APPAT[0][1]) < 9:
            ax, az, ayaw = APPAT[0]
            a = math.radians(ayaw)
            off = (id(self) % 97) / 97.0 * 6.283
            tx = ax + math.sin(a) * .95 + math.cos(off) * .5
            tz = az + math.cos(a) * .95 + math.sin(off) * .5
            dx, dz = tx - self.e.x, tz - self.e.z
            l = math.hypot(dx, dz)
            self.e.y = max(0.0, self.e.y - dt * 2.5)
            for a_, s in self.ailes:
                a_.rotation_z = s * 40 * math.sin(self.t * 22) if self.e.y > .02 else 0
            if l > .12:
                v = min(l, (3.0 if self.e.y > .02 else .7) * dt)
                self.e.x += dx / l * v
                self.e.z += dz / l * v
                self.e.rotation_y = math.degrees(math.atan2(dx, dz))
                self.e.rotation_x = 0
            else:
                self.e.rotation_y = math.degrees(math.atan2(ax - self.e.x, az - self.e.z))
                self.e.rotation_x = 30 * abs(math.sin(self.t * 7)) if int(self.t * 1.7) % 2 == 0 else 0
            self.etat = 'sol'
            self._au_sol = False
            return
        if self.etat == 'sol' and d > 25:
            return
        if self.etat == 'sol':
            if not getattr(self, '_au_sol', False):    # V16 : posé une fois (avant : à chaque image)
                self._au_sol = True
                self.e.y = 0
                for a, s in self.ailes:
                    a.rotation_z = 0
            if int(self.t * 2.3) % 3 == 0:
                self.e.rotation_x = 25 * abs(math.sin(self.t * 9))
                self._picore = True
            elif getattr(self, '_picore', True):
                self.e.rotation_x = 0
                self._picore = False
            if rng.random() < dt * .3:
                self.e.rotation_y += rng.uniform(-60, 60)
            if d < (3.2 if j.vit < 5 else 5.5):
                self.etat = 'vol'
                self._au_sol = False
                ax, az = self.e.x - j.x, self.e.z - j.z
                l = max(.1, math.hypot(ax, az))
                self.vel = Vec3(ax / l * rng.uniform(3, 5), rng.uniform(3, 4.5), az / l * rng.uniform(3, 5))
                self.e.rotation_y = math.degrees(math.atan2(self.vel.x, self.vel.z))
                self.e.rotation_x = 0
                self.cd = rng.uniform(5, 9)
        elif self.etat == 'vol':
            self.e.position += self.vel * dt
            self.vel.y = max(.6, self.vel.y - dt * .8)
            for a, s in self.ailes:
                a.rotation_z = s * 55 * math.sin(self.t * 28)
            self.cd -= dt
            if self.cd <= 0 or self.e.y > 14:
                self.etat = 'retour'
        else:
            cible = self.home + Vec3(rng.uniform(-.1, .1), 0, rng.uniform(-.1, .1))
            dv = cible + Vec3(0, .0, 0) - self.e.position
            l = dv.length()
            for a, s in self.ailes:
                a.rotation_z = s * 40 * math.sin(self.t * 22)
            if l < .3:
                self.etat = 'sol'
                self.e.y = 0
            else:
                if math.hypot(j.x - self.home.x, j.z - self.home.z) < 5:
                    self.vel = Vec3(0, .5, 0)
                    self.e.position += self.vel * dt
                    self.cd = 2
                    if self.e.y > 12:
                        self.e.y = 12
                    return
                self.e.position += dv / l * min(l, 4.0 * dt)
                self.e.rotation_y = math.degrees(math.atan2(dv.x, dv.z))


def maj(dt):
    maj_feux(dt)
    cp = camera.world_position
    FEU['_n'] = FEU.get('_n', 0) + 1
    for k, p in enumerate(PIGEONS):                    # V15 : les pigeons loin bougent 1 image sur 4
        ex, ez = p.e.x, p.e.z
        if abs(ex - cp[0]) + abs(ez - cp[2]) > 40:
            p._acc = getattr(p, '_acc', 0.0) + dt
            if (FEU['_n'] + k) & 3:
                continue
            d_, p._acc = min(.2, p._acc), 0.0
            p.maj(d_)
            continue
        p.maj(dt)
    for v in VAPEUR:
        v['cd'] -= dt
        if v['cd'] <= 0:
            v['cd'] = rng.uniform(.3, .55)
            # bouffees recyclees (creer/detruire des objets a chaque instant coute cher)
            pool = v.setdefault('libres', [])
            if pool:
                e = pool.pop()
                e.enabled = True
            else:
                e = Entity(model='sphere', color=color.rgba(.85, .85, 1, .22), shader=G.RD.LUMINEUX)
                e.set_transparency(TransparencyAttrib.M_alpha)
                e.set_depth_write(False)
                e.set_bin('fixed', 8)
            e.position = (v['x'] + rng.uniform(-.2, .2), .1, v['z'] + rng.uniform(-.2, .2))
            e.scale = rng.uniform(.25, .4)
            v.setdefault('p', []).append([e, 0.0])
        for p in list(v.get('p', [])):
            p[1] += dt
            e = p[0]
            e.y += dt * .9
            e.scale = e.scale_x + dt * .45
            e.x += math.sin(p[1] * 2 + e.z) * dt * .2
            al = max(0.0, (1 - p[1] / 3.0))
            # s'efface quand elle passe juste devant la camera (sinon gros voile blanc a l'ecran)
            dc = math.sqrt((e.x - cp[0]) ** 2 + (e.y - cp[1]) ** 2 + (e.z - cp[2]) ** 2) - e.scale_x * .5
            al *= max(0.0, min(1.0, (dc - .6) / 2.4))
            e.set_color_scale(1, 1, 1, al)
            if p[1] > 3.0:
                e.enabled = False
                v['p'].remove(p)
                v.setdefault('libres', []).append(e)
    jx, jz = G.joueur.x, G.joueur.z
    for m in PAPILLONS:
        c = m['c']
        if abs(c.x - jx) + abs(c.z - jz) > 32:      # trop loin pour qu'on les voie voleter
            continue
        m['a'] += dt * m['v']
        m['e'].position = Vec3(c.x + math.cos(m['a']) * m['r'], c.y + m['h'] + math.sin(m['a'] * 2.3) * .12,
                               c.z + math.sin(m['a'] * 1.3) * m['r'])
    ch = CHAT['e']
    t = G.game['t']
    CHAT['queue'].rotation_z = math.sin(t * 1.8) * 20
    CHAT['cd'] -= dt
    j = G.joueur
    if CHAT['cd'] <= 0 and math.hypot(j.x - ch.x, j.z - ch.z) < 3:
        CHAT['cd'] = 6
        G.son_bulle(ch.position + Vec3(0, .6, 0), rng.choice(['Miaou.', 'Mrrr ?', 'MIAOU !', '...']), '#ffffff')
