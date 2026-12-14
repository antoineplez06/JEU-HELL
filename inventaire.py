# -*- coding: utf-8 -*-
"""
INVENTAIRE (V15, demandé par Enzo) - la touche R ouvre tout ce que tu portes, en trois parties :
  - la BARRE (10 places) : ce que tu as sous la main, le seul endroit d'où on peut UTILISER un objet ;
  - le CALEÇON (7 places) : invisible pour le videur et la police (jamais trouvé à la fouille), mais rien n'y
    est utilisable : il faut le ressortir dans la barre d'abord ;
  - les POCHES (20 places) : du simple stockage. Ce qui est interdit y est repéré et confisqué si le videur ou les
    flics te fouillent.
Clic sur un objet pour le prendre, puis clic sur une autre zone (ou sur un objet de cette zone) pour l'y mettre.
"""
import random
from ursina import color

G = None
rng = random.Random(15)
MAX_CALECON = 7
MAX_POCHES = 20
POCHES = []
ETAT = dict(sel=None)
TROP_GROS = ('bouteille_vip', 'enceinte', 'plot')


def init(g):
    global G
    G = g


def calecon():
    return G.substances.CALECON


def zone_liste(z):
    return {'barre': G.magasin.INV, 'calecon': calecon(), 'poches': POCHES}[z]


def capacite(z):
    return {'barre': G.magasin.MAX_INV, 'calecon': MAX_CALECON, 'poches': MAX_POCHES}[z]


def rentre_calecon(o):
    """dans le slip : les petits trucs (cachets, pochons, fioles, clopes, briquet, téléphone...). Pas une bouteille."""
    import boissons as BO
    if o.p is None or o.p.special in TROP_GROS:
        return False
    return BO.taille(o.p) <= .2


def rentre_poches(o):
    import boissons as BO
    return o.p is not None and o.p.special not in TROP_GROS and BO.taille(o.p) <= .36


# ---------------------------------------------------------------------------------------------- déplacer
def deplacer(o, src, dst):
    """renvoie un message d'erreur ou None."""
    mg = G.magasin
    if src == dst:
        return None
    if len(zone_liste(dst)) >= capacite(dst):
        return {'barre': 'Ta barre est pleine (10 objets).', 'calecon': 'Ton caleçon est plein. Il y a des limites.',
                'poches': 'Tes poches sont pleines (20 objets).'}[dst]
    if dst == 'calecon' and not rentre_calecon(o):
        return "Ça, dans ton caleçon ? Ça rentre pas. Heureusement."
    if dst == 'poches' and not rentre_poches(o):
        return "C'est trop gros pour tes poches."
    if src == 'barre':
        mg.retirer(o)
        if not o.paye:
            mg.planquer(o)
    else:
        zone_liste(src).remove(o)
    if dst == 'barre':
        o.montrer(True)
        if not mg.ajouter(o):
            o.montrer(False)
            zone_liste(src).append(o)
            return 'Ta barre est pleine (10 objets).'
    else:
        o.montrer(False)
        zone_liste(dst).append(o)
    j = G.joueur
    if dst == 'calecon':
        j.geste, j.gt, j.geste_dur = 'attrape', 0.0, .6
        G.combat.madness(10, 'Planquer un truc dans son caleçon')
        _temoin_slip()
    return None


def _temoin_slip():
    import math
    j = G.joueur
    for q in G.NPCS:
        if q.actif and q.etat == 'ok' and getattr(q, 'ind', None) and math.hypot(q.x - j.x, q.z - j.z) < 3:
            q.dire(rng.choice(["... Il vient de mettre quoi dans son slip, lui ?", "J'ai rien vu. J'ai RIEN vu.",
                               "Euh... ça va ?"]), 2.5)
            break


# ---------------------------------------------------------------------------------------------- fouilles
def interdits_poches():
    return [o for o in POCHES if G.substances.cachable(o) or (o.p is not None and not o.paye)]


def confisquer_poches():
    """fouille (videur ou police) : ce qui est interdit dans les poches part. Le caleçon, jamais."""
    pris = []
    for o in list(POCHES):
        if o.p is not None and (G.substances.cachable(o) or not o.paye or getattr(o, 'vole', False)):
            POCHES.remove(o)
            pris.append(o.p.nom)
            o.detruire()
    return pris


# ---------------------------------------------------------------------------------------------- l'écran
def ouvrir():
    ETAT['sel'] = None
    _afficher()


def _infos(z):
    return [o.info_hud() for o in zone_liste(z)]


def _afficher(msg=''):
    zones = [('barre', 'BARRE', "ce que tu as sous la main : le seul endroit où tu peux utiliser un objet"),
             ('calecon', 'CALEÇON', "invisible pour le videur et la police, mais inutilisable tant que c'est dedans"),
             ('poches', 'POCHES', "du stockage : ce qui est interdit est confisqué si on te fouille")]
    data = [(z, nom, desc, _infos(z), capacite(z)) for z, nom, desc in zones]
    G.UI.inventaire(data, ETAT['sel'], clic, msg)


def clic(z, i):
    """clic sur la case i de la zone z (i = None : clic sur la zone elle-même)."""
    sel = ETAT['sel']
    lst = zone_liste(z)
    if sel is None:
        if i is not None and i < len(lst):
            ETAT['sel'] = (z, i)
            G.son.jouer('ui_clic', None, .4, var=0)
        _afficher()
        return
    sz, si = sel
    if sz == z:
        ETAT['sel'] = None if (i == si or i is None or i >= len(lst)) else (z, i)
        _afficher()
        return
    src = zone_liste(sz)
    if si >= len(src):
        ETAT['sel'] = None
        _afficher()
        return
    o = src[si]
    err = deplacer(o, sz, z)
    ETAT['sel'] = None
    if err:
        G.son.jouer('ui_erreur', None, .5, var=0)
    else:
        G.son.jouer('ui_valide', None, .4, var=0)
    _afficher(err or '%s : %s' % ({'barre': 'Dans la barre', 'calecon': 'Dans le caleçon', 'poches': 'Dans les poches'}[z],
                                   o.nom_affiche() if hasattr(o, 'nom_affiche') else o.p.nom))
