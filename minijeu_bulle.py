# -*- coding: utf-8 -*-
"""
BULLE DES MINI-JEUX (V15) : pendant un mini-jeu (roulage, trace, clé, taz), on est « dans sa bulle ».
- On ne voit plus la ville ni les bulles des gens : un fond flou aux couleurs de l'endroit où l'on est (lumières de la
  boîte, néons du Pakpak, lampadaires orangés de la rue, carrelage froid des toilettes...) entoure le plan de travail,
  avec des taches de lumière floues (bokeh) qui bougent doucement, comme si on regardait ses mains et que le décor
  restait derrière, flou.
- On entend toujours l'endroit (l'oreille reste sur le perso, pas sur la caméra du mini-jeu).
- Personne ne vient t'interrompre (demandes, coups, police, livreur qui s'impatiente...) : voir actif() dans le code.
"""
import math
import random
from ursina import Entity, camera
from panda3d.core import TransparencyAttrib

import formes as F

G = None
rng = random.Random(31)
ETAT = dict(actif=False, fond=None, theme=None, far0=None, t=0.0, bokeh=[])

THEMES = {
    # haut, horizon, bas, couleurs des taches de lumière
    'salle': ('#0c0614', '#3a1446', '#120818', ['#ff3fd0', '#3fd0ff', '#b46bff', '#ffd166', '#ff5f8f']),
    'fumoir': ('#120806', '#4a1a14', '#140806', ['#ff8a3a', '#ff5f3a', '#ffd19a']),
    'wc_h': ('#0e1216', '#3a4652', '#1a2028', ['#e8f4ff', '#bfe0ff', '#ffffff']),
    'wc_f': ('#120e14', '#4a3a4e', '#1e1820', ['#ffe0f0', '#ffd1e6', '#ffffff']),
    'pak': ('#0e1014', '#4a5a5e', '#22262a', ['#e8fff4', '#bfffe0', '#ffffff', '#ff5f5f']),
    'rue': ('#06070e', '#24233a', '#0e0d14', ['#ffb24a', '#ff9a2a', '#7fb0ff', '#ffd166', '#ff5f5f']),
    'parc': ('#05080a', '#16261e', '#0a100c', ['#ffb24a', '#9fe0a0', '#7fb0ff']),
    'appart': ('#0a0a10', '#2a2638', '#121018', ['#ffd9a0', '#9fb0ff']),
}


def init(g):
    global G
    G = g


def actif():
    """vrai pendant n'importe quel mini-jeu : le reste du monde ne peut pas t'interrompre."""
    try:
        return (G.roulage.actif() or G.trace_coke.actif() or G.cle_coke.actif()
                or (hasattr(G, 'taz_jeu') and G.taz_jeu.actif()))
    except Exception:
        return False


def _theme():
    j = G.joueur
    if G.JS.get('in_pak'):
        return 'pak'
    z = G.D.zone_club(j.x, j.z) if hasattr(G.D, 'zone_club') else None
    if z in THEMES:
        return z
    if G.JS.get('in_club'):
        return 'salle'
    if 14 < j.x < 32 and -35 < j.z < -3:
        return 'parc'
    return 'rue'


def _construire(theme):
    haut, hor, bas, cols = THEMES[theme]
    mb = F.MB()
    seg, rings = 28, 14
    R = 4.2
    ch, co, cb = F.rgb(haut)[:3], F.rgb(hor)[:3], F.rgb(bas)[:3]
    # demi-sphères retournées (on est dedans), dégradé haut / horizon / bas
    for i in range(rings):
        a0 = math.pi * i / rings - math.pi / 2
        a1 = math.pi * (i + 1) / rings - math.pi / 2
        for k in range(seg):
            b0 = 2 * math.pi * k / seg
            b1 = 2 * math.pi * (k + 1) / seg

            def P(a, b):
                return (math.cos(a) * math.cos(b) * R, math.sin(a) * R, math.cos(a) * math.sin(b) * R)

            def C(a):
                s = math.sin(a)
                if s >= 0:
                    t = min(1.0, s * 1.6)
                    return tuple(co[c] + (ch[c] - co[c]) * t for c in range(3))
                t = min(1.0, -s * 2.2)
                return tuple(co[c] + (cb[c] - co[c]) * t for c in range(3))
            p00, p01, p10, p11 = P(a0, b0), P(a0, b1), P(a1, b0), P(a1, b1)
            c0, c1 = C(a0), C(a1)
            import numpy as np
            V = np.array([p00, p10, p11, p00, p11, p01], float)
            N = -V / R
            col = np.array([c0, c1, c1, c0, c1, c0], float)
            mb.add(V, N, col)
    fond = Entity(shader=G.RD.LUMINEUX)
    mb.node('bulle_fond').reparent_to(fond)
    fond.set_two_sided(True)
    fond.set_depth_write(False)
    fond.set_bin('background', 0)
    bok = []
    for k in range(34):
        c = rng.choice(cols)
        m = F.MB()
        m.disc((0, 0, 0), 1.0, c, 18)
        for cc in m.C:
            cc[:, 3] = rng.uniform(.3, .62)
        e = Entity(parent=fond, shader=G.RD.LUMINEUX)
        m.node('bokeh').reparent_to(e)
        e.set_transparency(TransparencyAttrib.M_alpha)
        e.set_depth_write(False)
        e.set_bin('background', 1)
        e.set_two_sided(True)
        e.billboard = True
        az = rng.uniform(0, 2 * math.pi)
        el = rng.uniform(-.25, .55)
        r = rng.uniform(3.2, 3.9)
        e.base = (az, el, r, rng.uniform(.12, .38), rng.uniform(0, 6.28), rng.uniform(.05, .2))
        bok.append(e)
    return fond, bok


def _entrer():
    theme = _theme()
    if ETAT['fond'] is not None and ETAT['theme'] != theme:
        from ursina import destroy
        destroy(ETAT['fond'])
        ETAT['fond'] = None
    if ETAT['fond'] is None:
        ETAT['fond'], ETAT['bokeh'] = _construire(theme)
        ETAT['theme'] = theme
    ETAT['fond'].enabled = True
    ETAT['far0'] = camera.clip_plane_far
    camera.clip_plane_far = 6.5           # au-delà du fond on ne dessine rien (ni la ville, ni les bulles des gens)
    ETAT['actif'] = True


def _sortir():
    if ETAT['fond'] is not None:
        ETAT['fond'].enabled = False
    if ETAT['far0'] is not None:
        camera.clip_plane_far = ETAT['far0']
    ETAT['actif'] = False
    apres = ETAT.pop('apres', None)              # ce qui attendait la fin du mini-jeu (le videur...)
    if apres is not None:
        apres()


def maj(dt):
    a = actif()
    if a and not ETAT['actif']:
        _entrer()
    elif not a and ETAT['actif']:
        _sortir()
    if not ETAT['actif']:
        return
    ETAT['t'] += dt
    t = ETAT['t']
    f = ETAT['fond']
    cp = camera.world_position
    f.position = cp
    for e in ETAT['bokeh']:
        az, el, r, s, ph, v = e.base
        az2 = az + math.sin(t * v + ph) * .08
        el2 = el + math.sin(t * v * .7 + ph * 2) * .04
        e.position = (math.cos(el2) * math.cos(az2) * r, math.sin(el2) * r, math.cos(el2) * math.sin(az2) * r)
        e.scale = s * (1 + .25 * math.sin(t * (.6 + v) + ph))


def oreille():
    """position de l'oreille (le son) : sur le perso pendant un mini-jeu, sinon None (la caméra)."""
    if not ETAT['actif']:
        return None
    j = G.joueur
    a = math.radians(j.yaw)
    f = (math.sin(a), 0.0, math.cos(a))
    r = (math.cos(a), 0.0, -math.sin(a))
    return ((j.x, 1.5, j.z), r, f, (0.0, 1.0, 0.0))
