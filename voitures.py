# -*- coding: utf-8 -*-
"""
VOITURES : modèles, circulation, feux, chocs avec les gens.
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


def car_nodes(col):
    if col not in G._CAR_CACHE:
        mb, lum = D.voiture_mesh(col)
        G._CAR_CACHE[col] = (mb.node('voiture'), lum.node('phares'))
    return G._CAR_CACHE[col]


def build_car(parent, col):
    body, lights = car_nodes(col)
    b = body.copy_to(parent)
    b.set_shader(RD.MONDE._shader)
    l = lights.copy_to(parent)
    l.set_shader(RD.LUMINEUX._shader)


class Car(Entity):
    def __init__(self, lane, x):
        super().__init__(shader=RD.MONDE)
        self.dir = 1 if lane == 0 else -1
        self.lane_z = 45.2 if lane == 0 else 50.8
        build_car(self, random.choice(G.CAR_COLS))
        o = PS.ombre(self)
        o.set_scale(2.0, 1, 4.2)
        o.set_pos(0, .03, 0)
        cone = F.MB()
        cone.disc((0, 0, 0), 1.0, '#fff2c8', 20)
        for c_ in cone.C:
            c_[:, 3] = .07
        cn = cone.node('pinceau')
        cn.reparent_to(self)
        cn.set_scale(1.6, 1, 5.5)
        cn.set_pos(0, .05, 6.8)
        cn.set_transparency(TransparencyAttrib.M_alpha)
        cn.set_depth_write(False)
        cn.set_shader(RD.LUMINEUX._shader)
        self.max_speed = random.uniform(11, 18)
        self.speed = self.max_speed
        self.cx = x
        self.rotation_y = 90 if self.dir == 1 else -90
        self.position = (self.cx, 0, self.lane_z)
        self.honk_cd = 0
        self.bul = None
        self.btime = 0
        self.cambox = [x - 2.15, 0, self.lane_z - 1.0, x + 2.15, 1.55, self.lane_z + 1.0, None]
        G.CAM_BOXES.append(self.cambox)

    def respawn(self):
        self.max_speed = random.uniform(11, 19)
        self.speed = self.max_speed
        start = -90 * self.dir - random.uniform(0, 30) * self.dir
        for c in G.CARS:
            if c is not self and c.dir == self.dir and abs(c.cx - start) < 9:
                start -= 12 * self.dir
        self.cx = start

    def maj(self, dt):
        ahead, best = None, 1e9
        for c in G.CARS:
            if c is self or c.dir != self.dir:
                continue
            gap = (c.cx - self.cx) * self.dir
            if 0 < gap < best:
                best, ahead = gap, c
        lv = G.livraison.ETAT                     # V14 : le livreur en mob' roule sur la voie : on le suit
        if self.dir == 1 and lv['v'] is not None and lv['etape'] in ('arrive', 'attend', 'remise', 'repart') \
                and abs(lv['v'].z - self.lane_z) < 1.3:
            gap = lv['v'].x - self.cx
            if 0 < gap < best:
                best, ahead = gap, SimpleNamespace(cx=lv['v'].x, speed=lv['v'].speed)
        target = self.max_speed
        if ahead and best < 16:
            # on garde une vraie distance : arret complet a ~6,3 m (centre a centre)
            target = min(target, max(0.0, (best - 6.3) * 1.3) + ahead.speed * .5 * (best > 7))
        if ahead and best < 5.2:
            self.cx = ahead.cx - self.dir * 5.2
        # feu rouge : on s'arrete avant le passage pieton
        if G.vie.feu_voitures():
            avant = self.cx + self.dir * 2.2
            gap = (G.STOP[self.dir] - avant) * self.dir
            if -0.3 < gap < 28 and not (G.vie.FEU['phase'] == 'orange' and gap < 4):
                target = min(target, max(0.0, (gap - .3) * 1.1))
        if G.police.P['actif'] and G.police.P['car'].enabled and self.dir == 1:
            gap = (G.police.P['x'] - 2.6 - (self.cx + 2.2))
            if 0 < gap < 14:
                target = min(target, max(0.0, gap - 1.5))
        self.speed = lerp(self.speed, target, min(1, dt * (3 if target < self.speed else 1.5)))
        self.cx += self.dir * self.speed * dt
        if self.cx * self.dir > 90:
            self.respawn()
        self.position = (self.cx, 0, self.lane_z)
        self.cambox[0], self.cambox[3] = self.cx - 2.15, self.cx + 2.15
        self.honk_cd -= dt
        if G.joueur.etat == 'ok' and abs(G.joueur.z - self.lane_z) < 2.2:
            dx = (G.joueur.x - self.cx) * self.dir
            if 3 < dx < 20 and self.honk_cd <= 0 and self.speed > 3:
                self.honk_cd = 3
                self.klaxon()
        if self.bul:
            self.btime -= dt
            self.bul.position = self.world_position + Vec3(0, 2.6, 0)
            G.taille_bulle(self.bul, 12)
            if self.btime <= 0:
                destroy(self.bul)
                self.bul = None

    def klaxon(self):
        G.son.jouer('klaxon_voiture', (self.cx, 1.0, self.lane_z), 1.0, ref=8.0, maxd=60.0)
        if self.bul:
            destroy(self.bul)
        self.bul = G.bulle('TUUUT !', '#ffd166', 16)
        self.btime = 1.2


def chocs_voitures():
    for c in G.CARS:
        if c.speed < 2:
            continue
        for p in G.PERSOS:
            if p.car_cd > 0 or (p is G.joueur and p.invuln > 0 and p.etat == 'ok') or not p.actif:
                continue
            if p.z < 40.5:
                continue
            pel = p.corps.point(Ph.BASSIN)
            if abs(p.x - c.cx) < 2.3 and abs(p.z - c.lane_z) < 1.2 and pel[1] < 1.4:
                side = 1 if p.z > c.lane_z else -1
                v = (c.dir * c.speed * .85 + random.uniform(-1, 1), 6 + c.speed * .3,
                     side * random.uniform(1, 3))
                was_ok = p.etat == 'ok'
                if was_ok:
                    G.son.jouer('coup', (p.x, 1.0, p.z), 1.0, rate=.7)
                    G.son.jouer('klaxon_voiture', (c.cx, 1.0, c.lane_z), 1.0)
                p.ko(2.6, v)
                p.car_cd = .8
                c.klaxon()
                c.speed *= .6
                if p is G.joueur:
                    G.renverse_joueur()
                elif was_ok:
                    p.dire(G.rng.choice(G.AIE_LINES), 1.8, '#ff9a9a')
                    G.compter_ko(p)
