# -*- coding: utf-8 -*-
"""
BRIQUET (V14) : le Bic et le Clipper, on joue avec. Clic droit maintenu = la flamme (on relâche, elle s'éteint).
Chaque briquet a sa jauge d'essence, qui baisse vraiment lentement (~25 min de flamme continue pour un Bic,
~40 min pour un Clipper) ; allumer une clope ou un joint en prend un tout petit peu. Vide : des étincelles, rien.
"""
import math
import random
from ursina import Entity, Vec3, color

G = None
rng = random.Random(77)
DUREE = {'briquet': 25 * 60.0, 'clipper': 40 * 60.0}     # secondes de flamme pour vider le réservoir
ALLUMAGE = 1.5                                            # secondes de flamme « coûtées » par allumage
_FLAMME = {}


def init(g):
    global G
    G = g


def est_briquet(o):
    return o is not None and o.p is not None and (o.p.key in DUREE or o.p.special == 'briquet')


def essence(o):
    if not hasattr(o, 'essence'):
        o.essence = rng.uniform(.82, 1.0)                 # pas toujours plein (acheté chez Pakpak...)
    return o.essence


def _duree(o):
    return DUREE.get(o.p.key, DUREE['briquet'])


def _flamme_node():
    if 'n' not in _FLAMME:
        import formes as F
        mb = F.MB()
        mb.ell((0, .019, 0), (.011, .025, .011), '#ffc14a', seg=8, rings=5)
        mb.ell((0, .013, 0), (.0062, .014, .0062), '#fff6d6', seg=6, rings=4)
        mb.ell((0, .003, 0), (.005, .0045, .005), '#5fa8ff', seg=6, rings=3)
        _FLAMME['n'] = mb.node('flamme_briquet')
    return _FLAMME['n']


def _haut(o):
    """le haut du briquet (là où sort la flamme), dans le repère de l'objet."""
    try:
        import boissons as BO
        return BO.hauteur_forme(o.p.forme) + .002
    except Exception:
        return .1


def flamme(o, on):
    """allume / éteint la flamme d'un briquet tenu."""
    e = getattr(o, 'flamme_e', None)
    if on:
        if essence(o) <= 0:
            G.son.jouer('briquet', (G.joueur.x, 1.4, G.joueur.z), .5, rate=1.6)
            G.joueur.dire(rng.choice(["*tchk tchk* ... plus d'essence.", "Il est vide, ce briquet.", "*étincelles*"]), 1.4)
            o.flamme_on = False
            return False
        if e is None:
            e = o.flamme_e = Entity(parent=o.ent, shader=G.RD.LUMINEUX)
            _flamme_node().copy_to(e)
        e.y = _haut(o)
        e.enabled = True
        o.flamme_on = True
        G.son.jouer('briquet', (G.joueur.x, 1.4, G.joueur.z), .6)
        j = G.joueur
        if j.geste is None or j.geste == 'briquet':
            j.geste, j.gt, j.geste_dur = 'briquet', 0.0, 9999.0
        return True
    if e is not None:
        e.enabled = False
    o.flamme_on = False
    j = G.joueur
    if j.geste == 'briquet':
        j.geste, j.geste_dur = None, 0.0
    return False


def consommer(o, secondes):
    o.essence = max(0.0, essence(o) - secondes / _duree(o))
    if o.essence <= 0 and getattr(o, 'flamme_on', False):
        flamme(o, False)
        G.UI.notif("Ton %s n'a plus d'essence." % ('Clipper' if o.p.key == 'clipper' else 'briquet'),
                   color.hex('#ffd166'), 3)


def premier_utilisable():
    """un briquet qui a encore de l'essence (dans l'inventaire), ou None."""
    for o in G.magasin.INV:
        if est_briquet(o) and essence(o) > 0:
            return o
    return None


def utiliser_pour_allumer():
    """allumer une clope / un joint : il faut un briquet avec de l'essence ; on en consomme un peu."""
    o = premier_utilisable()
    if o is None:
        return False
    consommer(o, ALLUMAGE)
    return True


def maj(dt):
    t = G.magasin.tenu()
    for o in G.magasin.INV:
        if getattr(o, 'flamme_on', False):
            if o is not t:                               # rangé dans la poche : on lâche le bouton
                flamme(o, False)
                continue
            consommer(o, dt)
            e = getattr(o, 'flamme_e', None)
            if e is not None:                            # la flamme vacille
                T = G.game['t']
                k = 1.0 + .18 * math.sin(T * 31) + .1 * math.sin(T * 17 + 1)
                e.setHpr(G.render, 0, 0, 6 * math.sin(T * 7))   # une flamme monte toujours vers le haut
                e.setScale(G.render, 1.0 - .08 * math.sin(T * 23), k, 1.0)


def etiquette(o):
    return '%d %%' % round(100 * essence(o))
