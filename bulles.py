# -*- coding: utf-8 -*-
"""
BULLES ET PETITS EFFETS : bulles de parole, onomatopées, éclats, pièces qui volent.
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


def bulle(text, col='#ffffff', scale=10):
    t = Text(parent=scene, text=text, billboard=True, origin=(0, 0), scale=scale, color=color.hex(col),
             always_on_top=True)
    fond_bulle(t)
    return t


def fond_bulle(t, pad=(.05, .03), rad=.018, col=None):
    """fond arrondi d'une bulle 3D, toujours DERRIERE le texte."""
    t.create_background(padding=pad, radius=rad, color=col or color.rgba(.09, .1, .11, .86))
    t.background_entity.set_bin('fixed', -5)
    t.background_entity.set_depth_test(False)
    t.background_entity.set_depth_write(False)


def taille_bulle(t, base):
    """garde les bulles lisibles : plus petites quand la camera est tout pres."""
    d = (t.world_position - camera.world_position).length()
    t.scale = base * min(1.0, max(.07, d / 13.0))       # V29 : tout près (caméra de dialogue), pas de bulle géante


def son_bulle(pos, text, col='#ffffff'):
    """petite bulle de bruitage qui monte et disparait (CLING, Pop, +2 EUR...)."""
    t = Text(parent=scene, text=text, billboard=True, origin=(0, 0), scale=10, color=color.hex(col),
             always_on_top=True, position=Vec3(pos[0], pos[1] + .3, pos[2]))
    G.BULLES_LIBRES.append([t, 1.2])


def eclats(pos, col):
    for _ in range(12):
        e = Entity(model='cube', scale=G.rng.uniform(.03, .07), color=color.hex(col), position=pos, shader=RD.MONDE,
                   rotation=(G.rng.uniform(0, 360), G.rng.uniform(0, 360), 0))
        G.PARTICULES.append([e, Vec3(G.rng.uniform(-3, 3), G.rng.uniform(1, 4), G.rng.uniform(-3, 3)), 1.2])


def pieces_volantes(j, cible):
    m = j.rig.main_d
    for k in range(5):
        e = Entity(model='sphere', scale=(.08, .02, .08), color=color.hex('#ffd166'), shader=RD.LUMINEUX,
                   position=Vec3(m[0], m[1], m[2]))
        G.PARTICULES.append([e, (cible - e.position) * 1.6 + Vec3(G.rng.uniform(-.4, .4), 2.5 + k * .3, 0), .7])


def maj_effets(dt):
    for b in list(G.BULLES_LIBRES):
        b[1] -= dt
        b[0].y += dt * .6
        taille_bulle(b[0], 10)
        if b[1] <= 0:
            destroy(b[0])
            G.BULLES_LIBRES.remove(b)
    for p in list(G.PARTICULES):
        p[1].y -= 14 * dt
        p[0].position += p[1] * dt
        p[2] -= dt
        if p[0].y < .04:
            p[0].y = .04
            p[1] *= .3
        if p[2] <= 0:
            destroy(p[0])
            G.PARTICULES.remove(p)
