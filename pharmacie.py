# -*- coding: utf-8 -*-
"""
PHARMACIE (V31, demandé par Enzo) : la filière des ordonnances.

  1. La CUILLÈRE : Baltazar, le SDF assis en tailleur sur la ligne du milieu de la route (les voitures le frôlent
     des deux côtés), mange sa boîte de raviolis avec. Manteau marron troué, pantalon bleu troué, cheveux blancs
     et grande barbe de vieux sage. On lui donne une pièce (1 €) : il la regarde, la tourne, la mord... et pendant
     ce temps on peut lui piquer sa cuillère. Sans pièce, il la tient trop bien.
  2. ZAUZEIL : blond, tout en noir (débardeur, pantalon, chaussures), adossé à un arbre dans un coin du parc.
     Il vend des ORDONNANCES (Ritaline ou benzos) contre UN TAZ chacune (du troc). Pas de taz sur toi : pas de papier.
  3. La PHARMACIE (rangée de boutiques au nord de la route) : on entre, Sylvie la pharmacienne prend l'ordonnance
     et donne ce qui est écrit dessus : 10 benzos, ou 3 boules de Ritaline.
  4. Les BENZOS : des cachets qu'on avale, mêmes effets que l'alcool (un cachet ~ un demi).
     La RITALINE : une boule blanche. Mini-jeu (trace_coke.py, mode 'ritaline') : la poser sur le téléphone,
     l'écraser à la cuillère, tracer à la carte, sniffer à la paille ou au billet. Effet : on court plus vite et on
     saute plus haut (substances.k_rita).
L'intérieur de la pharmacie est posé loin de la ville (comme l'appart) : on y entre par la porte, on y marche.
C'est un jeu satirique : les règles ci-dessous sont des règles de jeu.
"""
import math
import random
from ursina import Entity, Vec3, color

G = None
rng = random.Random(3131)

# ------------------------------------------------------------------ où sont les gens
SDF_PLACE = (-4.0, 48.0, 180.0)          # sur la ligne blanche du milieu (voies à z 45,2 et 50,8), face au sud
ARBRE_ZAUZEIL = (17.5, -26.0)            # le grand arbre du coin sud-ouest du parc (feuillage assez haut)
ZAUZEIL_PLACE = (17.5, -25.6, 0.0)       # devant le tronc, le dos contre lui, il regarde les allées
# l'intérieur de la pharmacie (loin de la ville) : 10 m x 7 m, porte au sud
PH_X0, PH_X1, PH_Z0, PH_Z1, PH_H = -305.0, -295.0, -305.0, -298.0, 3.2
PH_CX = (PH_X0 + PH_X1) / 2
COMPTOIR_Z = (-301.0, -300.42)           # le comptoir (juste devant la pharmacienne : elle s'appuie dessus)
PHARMA_PLACE = (PH_CX, -300.0, 180.0)
ENTREE_DEDANS = (PH_CX, PH_Z0 + 1.1, 0.0)

ETAT = dict(dedans=False, porte_rue=None, sdf=None, zauzeil=None, pharma=None, cuillere_volee=False,
            distrait=0.0, pieces=0, vols_rates=0, ordos_vendues=0, ordos_echangees=0, sdf_vu_vol=0.0)
SCENES = []


def init(g):
    global G
    G = g
    _produits()


# ------------------------------------------------------------------ les objets
def _produits():
    import boissons as BO
    if 'cuillere' in BO.PAR_KEY:
        return
    P = BO.Produit
    nv = [
        P('cuillere', 'Cuillère (volée à Baltazar)', 'divers', 1, 0.0, 0.0, 'cuillere', '#c9ccd6', '#8a8e9a', '#b9bcc6',
          "Tordue, un peu de sauce tomate séchée dessus. Parfaite pour écraser.", [], special='cuillere'),
        P('ordo_rita', 'Ordonnance : Ritaline', 'divers', 1, 0.0, 0.0, 'ordonnance', '#f2c230', '#3a4a8a', None,
          "Signée « Dr Zauzeil ». Le tampon est fait au stylo bille. À donner à la pharmacie.", [],
          special='ordonnance'),
        P('ordo_benzo', 'Ordonnance : benzos', 'divers', 1, 0.0, 0.0, 'ordonnance', '#5fb7e0', '#3a4a8a', None,
          "« Pour dormir. Et pour le reste. » Signée Dr Zauzeil. À donner à la pharmacie.", [],
          special='ordonnance'),
        P('benzo', 'Benzos (boîte)', 'divers', 10, 0.0, 0.0, 'boite_benzo', '#5fb7e0', '#2a6ad8', None,
          "Des petits cachets blancs. Un cachet, c'est comme un demi. Ne pas mélanger. (Tu vas mélanger.)", [],
          special='benzo'),
        P('ritaline', 'Ritaline (boules)', 'divers', 3, 0.0, 0.0, 'boule_rita', '#f6f6f2', '#d8d6cc', None,
          "Des boules blanches et crayeuses. À écraser à la cuillère, puis à tracer comme une trace.", [],
          special='ritaline'),
    ]
    for p in nv:
        BO.PRODUITS.append(p)
        BO.PAR_KEY[p.key] = p


def _objet(key, n=None):
    import boissons as BO
    o = G.magasin.Objet(BO.PAR_KEY[key], (G.joueur.x, 1.0, G.joueur.z), paye=True)
    if n is not None:
        o.cl = n
    return o


def donner_au_joueur(o):
    """dans la main (barre), sinon dans les poches, sinon par terre devant soi."""
    if G.magasin.ajouter(o):
        return 'main'
    inv = getattr(G, 'inventaire', None)
    if inv is not None and len(inv.POCHES) < inv.MAX_POCHES and inv.rentre_poches(o):
        o.montrer(False)
        inv.POCHES.append(o)
        G.UI.notif('« %s » : rangé dans tes poches (Y pour l\'inventaire).' % o.p.nom, color.hex('#9fe0d8'), 3.5)
        return 'poches'
    j = G.joueur
    o.etat = 'sol'
    o.montrer(True)
    o.ent.scale = 1
    o.ent.position = Vec3(j.x + math.sin(math.radians(j.yaw)) * .6, 0, j.z + math.cos(math.radians(j.yaw)) * .6)
    G.UI.notif('Plus de place sur toi : « %s » est posé par terre.' % o.p.nom, color.hex('#ffd166'), 3.5)
    return 'sol'


def _tous_objets():
    """tout ce que tu as sur toi : barre, poches, caleçon."""
    out = list(G.magasin.INV)
    inv = getattr(G, 'inventaire', None)
    if inv is not None:
        out += list(inv.POCHES)
    out += list(getattr(G.substances, 'CALECON', []))
    return out


def _enlever(o):
    """retire o de là où il est (barre, poches ou caleçon) et le détruit."""
    if o in G.magasin.INV:
        G.magasin.retirer(o)
    else:
        inv = getattr(G, 'inventaire', None)
        if inv is not None and o in inv.POCHES:
            inv.POCHES.remove(o)
        elif o in getattr(G.substances, 'CALECON', []):
            G.substances.CALECON.remove(o)
    o.detruire()


def a_cuillere():
    return any(o.p is not None and o.p.key == 'cuillere' for o in G.magasin.INV)


def taz_dispo():
    """le taz entier le plus accessible (barre, puis poches, puis caleçon)."""
    for o in _tous_objets():
        if o.p is not None and o.p.key == 'taz' and o.cl >= 1 - 1e-6:
            return o
    return None


# ------------------------------------------------------------------ modèles
def _ent(mb, nom, lum=False):
    e = Entity(shader=G.RD.LUMINEUX if lum else G.RD.MONDE)
    mb.node(nom).reparent_to(e)
    return e


def _m_conserve():
    import formes as F
    mb = F.MB()
    mb.cyl((0, 0, 0), .042, .1, '#b8bcc6', seg=14)
    mb.cyl((0, .018, 0), .0425, .064, '#d9433b', seg=14)                       # l'étiquette « raviolis »
    mb.cyl((0, .035, 0), .043, .03, '#f2c230', seg=14)
    for y in (.006, .094):
        mb.torus((0, y, 0), .042, .003, '#9a9eaa', seg=14, sides=4)
    mb.disc((0, .092, 0), .039, '#a0441e', 14)                                 # la sauce tomate
    mb.cyl((.03, .1, 0), .03, .004, '#c9ccd6', seg=10, M=F.rot_z(70))          # le couvercle relevé
    return _ent(mb, 'conserve')


def _m_cuillere_main():
    """la cuillère du SDF, repère dans la main : le manche en 0, le creux vers le haut (+y)."""
    import formes as F
    mb = F.MB()
    mb.cyl((0, -.03, 0), .004, .12, '#b9bcc6', seg=8, r2=.0035)
    mb.ell((0, .1, .004), (.017, .026, .006), '#c9ccd6', seg=12, rings=6)
    mb.ell((0, .1, .008), (.012, .018, .002), '#a0441e', seg=10, rings=4)
    return _ent(mb, 'cuillere_sdf')


def _m_carton_sdf():
    import formes as F
    mb = F.MB()
    mb.rbox((0, .012, 0), (1.0, .024, 1.25), .01, '#a8824e')
    mb.rbox((-.2, .028, .3), (.3, .008, .25), .004, '#8a6a42')
    mb.rbox((.48, .25, .55), (.02, .5, .02), .005, '#7a5a32', F.rot_x(-20))   # le petit carton écrit
    mb.rbox((.48, .45, .6), (.3, .2, .015), .006, '#c4a06a', F.rot_x(-20))
    for k in range(3):
        mb.box((.48, .5 - k * .05, .614), (.22 - k * .04, .012, .002), '#2a2018', F.rot_x(-20))
    mb.cyl((-.42, .0, .5), .05, .12, '#e8e2d0', seg=12, r2=.056)               # le gobelet à pièces
    for k in range(3):
        mb.cyl((-.42 + rng.uniform(-.02, .02), .03 + k * .008, .5 + rng.uniform(-.02, .02)), .012, .003, '#f2c94c',
               seg=8)
    for (x, z) in ((.38, -.4), (.44, -.3)):                                      # deux canettes vides
        mb.cyl((x, .033, z), .033, .12, '#3f7a4f', seg=10, M=F.rot_z(90))
    return _ent(mb, 'carton_sdf')


def _m_piece():
    import formes as F
    mb = F.MB()
    mb.cyl((0, 0, 0), .012, .003, '#e8c547', seg=12, M=F.rot_x(90))
    mb.cyl((0, 0, .0016), .008, .0004, '#c9c6dc', seg=10, M=F.rot_x(90))
    return _ent(mb, 'piece_sdf')


# ------------------------------------------------------------------ création des PNJ (avant MONDE.finaliser)
def _scene(sid, p, **kw):
    sc = dict(id=sid, m=[p], t=0.0, cd=rng.uniform(3, 8), mod=__import__(__name__), **kw)
    p.scene = sc
    p.scene_i = 0
    p.pose_act = None
    p.act_lab = ''
    SCENES.append(sc)
    return sc


def _nettoyer_acc(L, garder=()):
    L['acc'] = {a for a in L['acc'] if a in garder}
    for k in ('ecusson', 'logo', 'patch', 'tatouage', 'tatouages', 'montre', 'bijoux', 'piercing', 'ecouteurs'):
        if k in L and k not in garder:
            L[k] = False if isinstance(L[k], bool) else None


def creer(Perso):
    """appelé avec les autres PNJ (avant MONDE.finaliser) : Baltazar, Zauzeil, Sylvie ; et le décor de la pharmacie."""
    import gens
    # --- Baltazar, le SDF de la route
    ind = gens.generer(random.Random(4242), 'vieux_beau', prenom='Baltazar', sexe='M', morpho='mince',
                       look=dict(tenue='manteau', haut='#6b4a2e', second='#3a2a1c', manches='longues',
                                 bas='#2f4f8a', coupe='troue', coiffure='longs', cheveux='#eceae4',
                                 chaussures='#3a3028', peau='#e8c3a0', pompes='basket'))
    L = ind['L']
    _nettoyer_acc(L)
    L['acc'] = {'barbe_longue', 'moustache'}
    L['barbe_col'] = '#eceae4'
    L['moustache_col'] = '#eceae4'
    L['trous'] = True
    ind['fume'] = True
    ind['boisson'] = 'biere'
    ind['metier'] = 'Le sage de la ligne blanche'
    x, z, yaw = SDF_PLACE
    p = Perso(L, x, z, yaw, role='scene', taille=ind['taille'])
    p.ind = ind
    p.talk_lines = None
    p.nom_pnj = 'Baltazar'
    p.sdf = True
    p.choix_uniques = lambda p=p: choix_sdf(p)
    _scene('sdf', p)
    ETAT['sdf'] = p
    # --- Zauzeil, adossé à l'arbre du parc
    ind = gens.generer(random.Random(5151), 'teufeur', prenom='Zauzeil', sexe='M', morpho='mince',
                       look=dict(tenue='tshirt', manches='sans', haut='#141418', second='#141418', bas='#141418',
                                 chaussures='#141418', coiffure='raie_milieu', cheveux='#f2cf4a', coupe='droit',
                                 pompes='basket'))
    L = ind['L']
    _nettoyer_acc(L)
    ind['fume'] = True
    ind['metier'] = '« Docteur » des ordonnances'
    x, z, yaw = ZAUZEIL_PLACE
    p = Perso(L, x, z, yaw, role='scene', taille=ind['taille'])
    p.ind = ind
    p.talk_lines = None
    p.nom_pnj = 'Zauzeil'
    p.zauzeil = True
    p.choix_uniques = lambda p=p: choix_zauzeil(p)
    _scene('zauzeil', p)
    ETAT['zauzeil'] = p
    # --- Sylvie, la pharmacienne (blouse blanche, lunettes, chignon)
    ind = gens.generer(random.Random(6262), 'cadre', prenom='Sylvie', sexe='F', morpho='normal',
                       look=dict(tenue='manteau', haut='#f4f5f8', second='#dfe3ea', manches='longues', bas='#3a4a6a',
                                 coiffure='chignon', cheveux='#6b4a32', chaussures='#f2f0f5'))
    L = ind['L']
    _nettoyer_acc(L)
    L['acc'] = {'lunettes'}
    ind['fume'] = False
    ind['metier'] = 'Pharmacienne de garde'
    x, z, yaw = PHARMA_PLACE
    p = Perso(L, x, z, yaw, role='scene', taille=ind['taille'])
    p.ind = ind
    p.talk_lines = None
    p.nom_pnj = 'Sylvie (pharmacienne)'
    p.pharmacienne = True
    p.choix_uniques = lambda p=p: choix_pharma(p)
    _scene('pharma', p)
    ETAT['pharma'] = p
    construire_interieur()


def creer_objets():
    """après MONDE.finaliser : la boîte de conserve, la cuillère, le carton, la pièce."""
    for sc in SCENES:
        if sc['id'] == 'sdf':
            sc['conserve'] = _m_conserve()
            sc['cuillere'] = _m_cuillere_main()
            sc['carton'] = _m_carton_sdf()
            sc['piece'] = _m_piece()
            sc['piece'].enabled = False
            p = sc['m'][0]
            sc['carton'].position = (p.x, 0, p.z)
            sc['carton'].rotation_y = p.yaw


# ------------------------------------------------------------------ l'intérieur de la pharmacie
def construire_interieur():
    import formes as F
    import decor as D
    import rendu as RD
    W, Lm = F.MB(), F.MB()
    x0, x1, z0, z1, H = PH_X0, PH_X1, PH_Z0, PH_Z1, PH_H
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    # sol carrelé blanc et vert d'eau, murs, plafond
    nx, nz = int(x1 - x0) * 2, int(z1 - z0) * 2
    for i in range(nx):
        for k in range(nz):
            W.box((x0 + .25 + i * .5, -.01, z0 + .25 + k * .5), (.49, .02, .49), '#eef2f0' if (i + k) % 2 else '#cfe6dc')
    W.box((cx, H / 2, z1 + .1), (x1 - x0 + .4, H, .2), '#e9efec')
    W.box((x0 - .1, H / 2, cz), (.2, H, z1 - z0), '#e9efec')
    W.box((x1 + .1, H / 2, cz), (.2, H, z1 - z0), '#e9efec')
    for (a, b) in ((x0 - .2, cx - .8), (cx + .8, x1 + .2)):               # mur de la vitrine, avec la porte
        W.box(((a + b) / 2, .5, z0 - .1), (b - a, 1.0, .2), '#2f7f5a')
        Lm.box(((a + b) / 2, 1.75, z0 - .1), (b - a - .2, 1.5, .05), '#3b6e7e')  # la vitrine (la nuit dehors)
        W.box(((a + b) / 2, 2.85, z0 - .1), (b - a, .7, .2), '#2f7f5a')
    W.box((cx, 2.85, z0 - .1), (1.6, .7, .2), '#2f7f5a')
    W.box((cx, 1.1, z0 - .12), (1.6, 2.2, .05), '#1c2a2a')                 # la porte (vitrée, fermée derrière toi)
    Lm.box((cx, 1.2, z0 - .09), (1.3, 1.8, .02), '#4a7e8e')
    W.box((cx, H + .05, cz), (x1 - x0 + .4, .1, z1 - z0 + .4), '#f4f6f5')
    for k in range(3):                                                          # néons du plafond
        Lm.box((x0 + 2 + k * 3, H - .03, cz), (1.6, .04, .25), '#ffffff')
    for i in range(int(x1 - x0) * 2):                                            # plinthes vertes
        W.box((x0 + .25 + i * .5, .06, z1 - .01), (.5, .12, .02), '#2f7f5a')
    # le comptoir (bois clair, plateau blanc, croix verte devant)
    ca, cb = COMPTOIR_Z
    W.rbox((cx, .5, (ca + cb) / 2), (6.0, 1.0, cb - ca), .04, '#d9c7a4')
    W.box((cx, 1.02, (ca + cb) / 2), (6.1, .04, cb - ca + .08), '#f6f6f4')
    for s_ in (-1, 1):
        Lm.box((cx + s_ * 2.2, .55, ca - .01), (.14, .45, .02), '#2bff7a')
        Lm.box((cx + s_ * 2.2, .55, ca - .012), (.45, .14, .02), '#2bff7a')
    W.rbox((cx + 1.6, 1.12, (ca + cb) / 2), (.36, .16, .28), .03, '#2a2a36')   # la caisse
    Lm.box((cx + 1.6, 1.21, (ca + cb) / 2 - .1), (.26, .06, .01), '#7dffb0')
    W.rbox((cx - 1.5, 1.1, (ca + cb) / 2), (.3, .12, .2), .02, '#f4f2f8')      # le présentoir de pastilles
    for k in range(5):
        W.box((cx - 1.62 + k * .06, 1.2, (ca + cb) / 2), (.05, .06, .05), ('#ff8a8a', '#ffd166', '#7fc0ee')[k % 3])
    D.solid(cx - 3.0, cx + 3.0, ca, cb, 1.1)
    # les étagères derrière (mur nord) et sur les côtés : des boîtes de toutes les couleurs
    rr = random.Random(77)
    cols = ['#f4f6fa', '#f4f6fa', '#e8735a', '#5fb7e0', '#7fc98a', '#f2c230', '#d98ab0', '#9a8ad8']

    def etagere(xa, xb, z, prof, sens):
        W.box(((xa + xb) / 2, 1.25, z), (xb - xa, 2.5, prof), '#dfe7e3')
        for niv in range(5):
            y = .3 + niv * .45
            W.box(((xa + xb) / 2, y, z + sens * .02), (xb - xa - .05, .03, prof + .02), '#c9d3ce')
            x = xa + .08
            while x < xb - .12:
                bw = rr.uniform(.08, .16)
                bh = rr.uniform(.1, .3)
                W.box((x + bw / 2, y + .015 + bh / 2, z + sens * (prof / 2 + .04)), (bw, bh, .1), rr.choice(cols))
                x += bw + .015
    etagere(x0 + .3, x1 - .3, z1 - .3, .5, -1)
    D.solid(x0, x1, z1 - .6, z1, 2.5)
    for (xa, sens) in ((x0 + .3, 1), (x1 - .3, -1)):
        W.box((xa, 1.25, cz - .6), (.5, 2.5, 3.2), '#dfe7e3')
        for niv in range(5):
            y = .3 + niv * .45
            zz = cz - 2.1
            while zz < cz + .9:
                bw = rr.uniform(.08, .16)
                W.box((xa + sens * .3, y + .1, zz + bw / 2), (.1, rr.uniform(.1, .28), bw), rr.choice(cols))
                zz += bw + .015
        D.solid(xa - .3, xa + .3, cz - 2.2, cz + 1.0, 2.5)
    # la croix verte lumineuse au-dessus des étagères + l'affiche
    Lm.box((cx, 2.8, z1 - .04), (.18, .62, .04), '#2bff7a')
    Lm.box((cx, 2.8, z1 - .04), (.62, .18, .04), '#2bff7a')
    W.box((cx + 3.2, 2.85, z1 - .03), (1.2, .5, .02), '#f6f4ee')
    for k in range(3):
        W.box((cx + 3.2, 2.95 - k * .1, z1 - .045), (.9 - k * .2, .03, .01), '#2f7f5a')
    # la balance « pèse-personne » près de l'entrée, le tapis, la plante
    W.rbox((x0 + 1.0, .06, z0 + .8), (.5, .12, .5), .04, '#f4f2f8')
    W.rbox((x0 + 1.0, .7, z0 + .55), (.4, 1.2, .08), .04, '#e9ecef')
    Lm.box((x0 + 1.0, 1.15, z0 + .6), (.22, .08, .01), '#7dffb0')
    D.solid(x0 + .7, x0 + 1.3, z0 + .5, z0 + 1.05, .6)
    W.box((cx, .006, z0 + .6), (1.6, .012, .9), '#3a4a3a')
    W.cyl((x1 - .8, 0, z0 + .7), .22, .4, '#b86b4a', seg=12)
    W.ell((x1 - .8, .8, z0 + .7), (.4, .5, .4), '#3f8a5a', seg=12, rings=6)
    D.solid(x1 - 1.05, x1 - .55, z0 + .45, z0 + .95, .5)
    # murs (collisions + caméra)
    D.solid(x0 - .3, x0, z0 - .3, z1 + .3, H)
    D.solid(x1, x1 + .3, z0 - .3, z1 + .3, H)
    D.solid(x0 - .3, x1 + .3, z1, z1 + .3, H)
    D.solid(x0 - .3, x1 + .3, z0 - .3, z0, H)
    for b in ((x0 - .4, 0, z0 - .4, x0, H + .4, z1 + .4), (x1, 0, z0 - .4, x1 + .4, H + .4, z1 + .4),
              (x0 - .4, 0, z1, x1 + .4, H + .4, z1 + .4), (x0 - .4, 0, z0 - .4, x1 + .4, H + .4, z0),
              (x0 - .4, H, z0 - .4, x1 + .4, H + .4, z1 + .4)):
        D.CAM_BOXES.append(list(b) + [None])
    _ent(W, 'pharmacie_dedans')
    _ent(Lm, 'pharmacie_lum', lum=True)
    for k in range(2):
        RD.add_light((x0 + 3 + k * 4, H - .4, cz), (1.0, .97, .92), 7.5, 1.25)
    RD.add_light((cx, 2.4, z1 - .5), (.3, 1.0, .5), 3.0, .7)


def porte_rue():
    """devant la porte de la pharmacie, côté rue (calculé depuis le décor)."""
    if ETAT['porte_rue'] is None:
        a, b = G.D.DATA.get('pharmacie', (-10.0, -2.0))
        ETAT['porte_rue'] = ((a + b) / 2, 57.2)
    return ETAT['porte_rue']


def entrer():
    j = G.joueur
    if G.JS.get('sitting'):
        G.stand_up()
    ETAT['dedans'] = True
    G.JS['in_pharma'] = True
    x, z, yaw = ENTREE_DEDANS
    j.yaw = yaw
    G.teleporter_joueur(x, z)
    G.cam_state['yaw'] = yaw
    G.cam_pivot.position = Vec3(x, 1.15, z)
    G.son.jouer('porte', (x, 1.2, z), .6)
    ph = ETAT['pharma']
    if ph is not None and ph.etat == 'ok':
        ph.dire(rng.choice(["Bonsoir ! Pharmacie de garde. Vous avez une ordonnance ?",
                            "Bonsoir. Ordonnance ? Sinon j'ai du Doliprane et de la compassion.",
                            "Bonsoir... encore un qui sort du Velours. Je vous écoute."]), 3.2)
    G.combat.madness(5, 'Entrer dans une pharmacie à 3 h du matin')


def sortir():
    j = G.joueur
    ETAT['dedans'] = False
    G.JS['in_pharma'] = False
    x, z = porte_rue()
    j.yaw = 180.0
    G.teleporter_joueur(x, z - .3)
    G.cam_state['yaw'] = 180.0
    G.cam_pivot.position = Vec3(x, 1.15, z - .3)


def dans_pharmacie(x, z):
    return PH_X0 - 1 < x < PH_X1 + 1 and PH_Z0 - 1 < z < PH_Z1 + 1


# ------------------------------------------------------------------ cerveaux (appelés par activites.ia)
SDF_LIGNES = ["*gratte le fond de sa boîte de raviolis*", "Les voitures me connaissent. On se respecte.",
              "Une petite pièce ? Pour le dessert.", "J'étais quelqu'un, avant. J'avais un abonnement à la salle.",
              "Raviolis froids. Le goût de la liberté.", "*parle à sa cuillère*", "Hé, petit. T'aurais pas une pièce ?"]
SDF_SANS = ["*mange avec les doigts*", "On m'a volé ma cuillère. Le monde est foutu.",
            "Si tu vois ma cuillère, dis-lui que je l'aime."]
ZAUZEIL_LIGNES = ["Psst. T'as mal quelque part ? J'ai le papier qu'il te faut.",
                  "Ordonnances. Ritaline, benzos. Un taz le papier. Pas de billets, pas de questions.",
                  "Je suis pas médecin. Mais j'ai un tampon.", "*regarde à gauche, à droite*",
                  "Tu me cherches pas, je te cherche pas. Sauf si t'as un taz."]


def ia(p, sc, dt):
    j = G.joueur
    sid = sc['id']
    d = math.hypot(j.x - p.x, j.z - p.z)
    p.vit = 0.0
    p.vx = p.vz = 0.0
    if sid == 'sdf':
        x, z, yaw = SDF_PLACE
        if math.hypot(p.x - x, p.z - z) > .4:       # bousculé : il se réinstalle à sa place
            p.aller_vers(x, z, 1.0, dt)
            p.pose_act = None
            return
        p.yaw = G.lerp_angle(p.yaw, yaw, dt * 2)
        if ETAT['distrait'] > 0:
            ETAT['distrait'] -= dt
            p.pose_act = 'delire:sdf_piece'
            p.act_lab = 'Admire la pièce que tu lui as donnée'
            if ETAT['distrait'] <= 0:
                _fin_distraction(p)
        else:
            p.pose_act = 'delire:sdf_mange' if not ETAT['cuillere_volee'] else 'delire:sdf_doigts'
            p.act_lab = 'Mange des raviolis froids sur la ligne blanche' if not ETAT['cuillere_volee'] else \
                'Mange ses raviolis avec les doigts (on lui a volé sa cuillère)'
        if sc['cd'] <= 0 and d < 9:
            sc['cd'] = rng.uniform(10, 18)
            if not p.bul:
                p.dire(rng.choice(SDF_SANS if ETAT['cuillere_volee'] else SDF_LIGNES), 2.8)
    elif sid == 'zauzeil':
        x, z, yaw = ZAUZEIL_PLACE
        if math.hypot(p.x - x, p.z - z) > .4:
            p.aller_vers(x, z, 1.2, dt)
            p.pose_act = None
            return
        p.yaw = G.lerp_angle(p.yaw, yaw if d > 5 else math.degrees(math.atan2(j.x - p.x, j.z - p.z)), dt * 2)
        p.pose_act = 'delire:adosse'
        p.act_lab = "Adossé à un arbre, dans l'ombre"
        if sc['cd'] <= 0 and d < 7:
            sc['cd'] = rng.uniform(12, 22)
            if not p.bul:
                p.dire(rng.choice(ZAUZEIL_LIGNES), 2.8, '#cfcfd8')
    elif sid == 'pharma':
        x, z, yaw = PHARMA_PLACE
        if math.hypot(p.x - x, p.z - z) > .4:
            p.aller_vers(x, z, 1.0, dt)
            p.pose_act = None
            return
        p.yaw = G.lerp_angle(p.yaw, yaw if not ETAT['dedans'] else math.degrees(math.atan2(j.x - p.x, j.z - p.z)),
                             dt * 3)
        p.pose_act = 'delire:comptoir'
        p.act_lab = 'Pharmacienne de garde (elle a tout vu)'


def _fin_distraction(p):
    sc = p.scene
    sc['piece'].enabled = False
    if ETAT['cuillere_volee'] and not sc.get('vol_vu'):
        sc['vol_vu'] = True
        p.dire(rng.choice(["... Hé. Ma cuillère ?! ... MA CUILLÈRE !", "Où elle est, ma cuillère ?! C'était un cadeau !"]),
               3.0, '#ff9a9a')
        p.geste, p.gt, p.geste_dur = 'crie', 0.0, 2.0
    else:
        p.dire(rng.choice(["*range la pièce dans sa chaussette*", "Merci, petit. Que la route te garde."]), 2.4)


# ------------------------------------------------------------------ les objets qui suivent les mains
def maj(dt):
    j = G.joueur
    for sc in SCENES:
        p = sc['m'][0]
        if sc['id'] != 'sdf' or abs(p.x - j.x) + abs(p.z - j.z) > 45 or getattr(p, 'rig_cache', False):
            continue
        if 'conserve' not in sc:
            continue
        fx, fz = math.sin(math.radians(p.yaw)), math.cos(math.radians(p.yaw))
        mg, md = p.rig.mains, p.rig.main_d
        cs, cu, pc = sc['conserve'], sc['cuillere'], sc['piece']
        debout = p.pose_act is None or p.etat != 'ok'
        if ETAT['distrait'] > 0 and p.etat == 'ok':          # la boîte posée par terre, la cuillère dedans
            cs.position = (p.x + fx * .45 - fz * .25, 0, p.z + fz * .45 + fx * .25)
            cs.rotation = (0, 0, 0)
            cu.position = (cs.x, .08, cs.z)
            cu.rotation = (-25, p.yaw, 0)
            pc.enabled = True
            pc.position = (md[0], md[1] + .03, md[2])
            pc.rotation = (0, p.yaw + ETAT['distrait'] * 200, 0)
        elif debout:
            cs.position = (p.x + fx * .5, 0, p.z + fz * .5)
            cu.position = (cs.x, .08, cs.z)
        else:
            cs.position = (mg[0], mg[1] - .05, mg[2])
            cs.rotation = (0, p.yaw, 0)
            cu.position = (md[0], md[1] - .02, md[2])
            cu.rotation = (-20, p.yaw, 0)
        cu.enabled = not ETAT['cuillere_volee']
    if ETAT['dedans'] and not dans_pharmacie(j.x, j.z) and j.etat == 'ok':
        ETAT['dedans'] = False                                  # sorti autrement (arrêté, KO téléporté...)
        G.JS['in_pharma'] = False


# ------------------------------------------------------------------ interactions (touche E)
def interactions(j):
    out = []
    p = ETAT['sdf']
    if p is not None and p.etat == 'ok' and p.actif:
        d = math.hypot(j.x - p.x, j.z - p.z)
        if d < 2.3:
            if not ETAT['cuillere_volee']:
                if ETAT['distrait'] > 0:
                    out.append((d - .9, 'Voler la cuillère de Baltazar (il regarde sa pièce !)', voler_cuillere))
                else:
                    out.append((d - .5, 'Donner une pièce à Baltazar (1 €)', lambda: donner_piece(p)))
                    out.append((d - .1, 'Voler la cuillère de Baltazar', voler_cuillere))
            else:
                out.append((d - .2, 'Donner une pièce à Baltazar (1 €)', lambda: donner_piece(p)))
    x, z = porte_rue()
    d = math.hypot(j.x - x, j.z - z)
    if d < 1.8 and not ETAT['dedans']:
        out.append((d - .6, 'Entrer dans la pharmacie', entrer))
    if ETAT['dedans']:
        dx, dz = ENTREE_DEDANS[0], PH_Z0 + .4
        d = math.hypot(j.x - dx, j.z - dz)
        if d < 1.3:
            out.append((d - .4, 'Sortir de la pharmacie', sortir))
        dz2 = abs(j.z - (PH_Z0 + .8))
        if abs(j.x - (PH_X0 + 1.0)) < .8 and dz2 < .8:
            out.append((.5, 'Se peser sur la balance', _balance))
    return out


def _balance():
    j = G.joueur
    kg = 62 + 14 * G.joueur.taille + G.soiree.IV.total_g / 60.0
    G.UI.notif('La balance affiche %.1f kg. Dont %d g d\'alcool, à vue de nez.' % (kg, G.soiree.IV.total_g),
               color.hex('#7dffb0'), 4)
    j.dire(rng.choice(["Elle est fausse, cette balance.", "C'est les vêtements. Et la soirée.", "*retient sa respiration*"]),
           2.0)
    G.combat.madness(4, 'Se peser à la pharmacie en pleine nuit')


# ------------------------------------------------------------------ Baltazar : la pièce et la cuillère
def choix_sdf(p):
    ch = []
    if not ETAT['cuillere_volee'] and ETAT['distrait'] <= 0:
        ch.append(('Lui donner une pièce (1 €)', lambda: (G.dialogues.fermer(), donner_piece(p))))
    ch.append(("« C'est quoi, ton histoire ? »", lambda: histoire_sdf(p)))
    return ch


HISTOIRE_SDF = [
    "Mon histoire ? J'étais DJ au Velours. En 1998. On m'appelait « Baltazar le Magnifique ». J'avais une cape.",
    "Un soir j'ai passé le même morceau onze fois. Le patron a dit : « Baltazar, tu sors. » Je suis sorti. "
    "Je me suis assis là. C'était il y a vingt-six ans.",
    "Depuis, je suis la ligne blanche. Les voitures passent de chaque côté. Elles me connaissent. "
    "Tant que je bouge pas, personne bouge.",
    "Tout ce qu'il me reste, c'est ma cuillère. En argent. Enfin, en métal. Elle était au Velours aussi. "
    "Ne t'approche pas de ma cuillère.",
]


def histoire_sdf(p, k=0):
    d = G.dialogues
    if k < len(HISTOIRE_SDF) - 1:
        d.ouvrir(p, HISTOIRE_SDF[k], [('« Et après ? »', lambda: histoire_sdf(p, k + 1)), ('Partir', d.fermer)],
                 titre='Baltazar  ·  le sage de la ligne blanche', col='#c8b48a')
    else:
        d.ouvrir(p, HISTOIRE_SDF[k], [('« Respect, Baltazar. »', d.fermer)],
                 titre='Baltazar  ·  le sage de la ligne blanche', col='#c8b48a')
        if 'histoire' not in p.ind['deja']:
            d.relation(p, 1)
            p.ind['deja'].add('histoire')


def donner_piece(p):
    mg = G.magasin
    if mg.ETAT['argent'] + 1e-6 < 1.0:
        G.joueur.dire(rng.choice(["*fouille ses poches* ... Pas une pièce.", "J'ai rien, désolé..."]), 2.0)
        p.dire("T'inquiète, petit. Reviens quand t'es riche.", 2.4)
        return
    mg.payer_argent(1.0)
    ETAT['pieces'] += 1
    G.son_bulle(Vec3(p.x, 1.0, p.z), '-1 €', '#ffd166')
    G.son.jouer('pieces', (p.x, .8, p.z), .7)
    p.ind['relation'] = min(5, p.ind.get('relation', 0) + 1)
    if ETAT['cuillere_volee']:
        p.dire(rng.choice(["Merci... Avec ça je m'achète une cuillère. En plastique.",
                           "Une pièce. Ça remplace pas une cuillère, mais merci."]), 2.8, '#7fffb0')
        G.combat.madness(3, 'Donner une pièce')
        return
    ETAT['distrait'] = 9.0
    p.dire(rng.choice(["Oh ! Une VRAIE pièce ! *la tourne dans tous les sens*", "*la mord pour vérifier* ... Elle est vraie !",
                       "Un euro ! Attends, je regarde l'année... 2002 ! La première !"]), 3.2, '#ffd166')
    G.UI.notif("Baltazar est captivé par sa pièce... c'est le moment pour sa cuillère (E).", color.hex('#ffd166'), 3.5)
    G.combat.madness(5, 'Donner une pièce')


def voler_cuillere():
    p = ETAT['sdf']
    j = G.joueur
    if ETAT['cuillere_volee'] or p is None:
        return
    j.geste, j.gt, j.geste_dur = 'attrape', 0.0, .7
    if ETAT['distrait'] <= 0:
        ETAT['vols_rates'] += 1
        p.dire(rng.choice(["TOUCHE PAS À MA CUILLÈRE !", "Hé ! Pas la cuillère ! Tout sauf la cuillère !",
                           "*serre sa cuillère contre son cœur* Elle est à MOI."]), 2.8, '#ff9a9a')
        p.geste, p.gt, p.geste_dur = 'crie', 0.0, 1.6
        p.ind['relation'] = max(-5, p.ind.get('relation', 0) - 1)
        G.combat.madness(25, 'Essayer de voler la cuillère d\'un SDF')
        G.UI.notif("Il la tient trop bien. Il faut détourner son attention (une pièce ?).", color.hex('#ff9a9a'), 3.5)
        return
    o = _objet('cuillere')
    ou = donner_au_joueur(o)
    ETAT['cuillere_volee'] = True
    G.combat.madness(60, 'Voler la cuillère d\'un SDF')
    G.UI.banniere('NOUVEL OBJET', 'La cuillère', "Volée à Baltazar pendant qu'il admirait sa pièce. Pour écraser la "
                  "Ritaline (et la coke, sans clés)." + ('' if ou == 'main' else ' (Elle est dans tes poches.)'),
                  '#c9ccd6')
    j.dire(rng.choice(["*glisse la cuillère dans sa manche*", "Pardon, Baltazar. C'est pour la science.",
                       "*siffle l'air de rien*"]), 2.2)
    for q in G.NPCS:                          # quelqu'un a vu ?
        if q is not p and q.actif and q.etat == 'ok' and getattr(q, 'ind', None) and \
                math.hypot(q.x - j.x, q.z - j.z) < 6:
            q.dire(rng.choice(["Il vient de voler la cuillère du SDF ?!", "Non mais la honte...",
                               "T'as volé... une cuillère. À un SDF. Bravo."]), 2.6, '#ff9a9a')
            break


# ------------------------------------------------------------------ Zauzeil : les ordonnances contre un taz
def choix_zauzeil(p):
    return [("« T'aurais pas une ordonnance ? »", lambda: menu_ordonnance(p))]


TITRE_Z = 'Zauzeil  ·  « Dr Zauzeil »'


def menu_ordonnance(p):
    d = G.dialogues
    t = taz_dispo()
    if t is None:
        d.ouvrir(p, rng.choice(["Une ordonnance ? C'est un taz le papier. T'as pas de taz sur toi : pas de papier. "
                                "C'est du troc, pas de la charité.",
                                "Pas de taz, pas d'ordonnance. Reviens quand t'as de quoi échanger.",
                                "Mes ordonnances, ça se paie en taz. Un taz, un papier. T'en as zéro. Donc zéro papier."]),
                 [('« Ok... »', d.fermer)], titre=TITRE_Z, col='#cfcfd8')
        p.geste, p.gt, p.geste_dur = 'bras_croises', 0.0, 2.5
        return
    d.ouvrir(p, "T'as un taz ? Parfait. Un taz, une ordonnance. Tu veux quoi ? Ritaline pour courir, "
                "benzos pour planer. Je signe, tu files à la pharmacie d'en face.",
             [('Ordonnance de Ritaline (1 taz)', lambda: vendre_ordonnance(p, 'ordo_rita')),
              ('Ordonnance de benzos (1 taz)', lambda: vendre_ordonnance(p, 'ordo_benzo')),
              ('« Laisse tomber. »', d.fermer)], titre=TITRE_Z, col='#cfcfd8')


def vendre_ordonnance(p, key):
    d = G.dialogues
    t = taz_dispo()
    if t is None:
        d.dire_et_fermer(p, "Il est où, ton taz ? Tu me prends pour qui ?", 2.6)
        return
    t.cl -= 1
    if t.cl <= 1e-3:
        _enlever(t)
    o = _objet(key)
    ou = donner_au_joueur(o)
    ETAT['ordos_vendues'] += 1
    d.fermer()
    p.geste, p.gt, p.geste_dur = 'tend', 0.0, 1.2
    p.dire(rng.choice(["*griffonne au stylo bille* Voilà. Signé Docteur Zauzeil. Pharmacie d'en face.",
                       "Tiens. Le tampon est encore frais. Souffle dessus.",
                       "Et si on te demande, je suis ton médecin traitant."]), 3.0, '#cfcfd8')
    G.UI.notif('Tu as échangé 1 taz contre « %s »%s.' % (o.p.nom, '' if ou == 'main' else ' (dans tes poches)'),
               color.hex('#9fe0d8'), 3.5)
    G.combat.madness(30, 'Acheter une fausse ordonnance contre un taz')


# ------------------------------------------------------------------ Sylvie : l'ordonnance contre les médicaments
DONNE = {'ordo_rita': ('ritaline', 3, '3 boules de Ritaline'), 'ordo_benzo': ('benzo', 10, '10 benzos')}


def _ordonnances():
    return [o for o in _tous_objets() if o.p is not None and o.p.special == 'ordonnance']


def choix_pharma(p):
    ch = []
    for o in _ordonnances()[:3]:
        ch.append(('Donner l\'ordonnance (%s)' % o.p.nom.split(' : ')[-1], lambda o=o: echanger(p, o)))
    if not ch:
        ch.append(('« J\'ai pas d\'ordonnance... »', lambda: sans_ordonnance(p)))
    return ch


def sans_ordonnance(p):
    d = G.dialogues
    d.ouvrir(p, rng.choice(["Sans ordonnance ? Du Doliprane, des pastilles à la menthe et de l'eau. Et un conseil : "
                            "rentrez dormir.",
                            "Pas d'ordonnance, pas de médicaments. C'est la loi, jeune homme. Même à 3 h du matin."]),
             [('« Merci quand même. »', d.fermer)], titre='Sylvie  ·  Pharmacienne', col='#7dffb0')


def echanger(p, o):
    d = G.dialogues
    if o not in _tous_objets():
        d.fermer()
        return
    key, n, nom = DONNE[o.p.key]
    _enlever(o)
    nv = _objet(key, n)
    ou = donner_au_joueur(nv)
    ETAT['ordos_echangees'] += 1
    p.geste, p.gt, p.geste_dur = 'tend', 0.0, 1.4
    txt = {'ritaline': "Docteur... Zauzeil. Hm. Je connais pas. Le tampon est au stylo bille. ... Bon. "
                       "Trois boules de Ritaline. Pas plus d'une à la fois.",
           'benzo': "Dr Zauzeil, encore lui. Il en signe beaucoup, ce docteur. Dix comprimés. "
                    "Pas avec de l'alcool, hein. ... Vous sentez l'alcool."}[key]
    d.ouvrir(p, txt, [('« Merci madame. »', d.fermer)], titre='Sylvie  ·  Pharmacienne', col='#7dffb0')
    G.UI.notif('Pharmacie : %s%s.' % (nom, '' if ou == 'main' else ' (dans tes poches)'), color.hex('#7dffb0'), 3.5)
    G.combat.madness(20, 'Passer une fausse ordonnance en pharmacie')


# ------------------------------------------------------------------ prendre : benzos, ritaline
def utiliser(o):
    j = G.joueur
    sp = o.p.special
    if sp == 'benzo':
        avaler_benzo(o)
    elif sp == 'ritaline':
        ritaline(o)
    elif sp == 'ordonnance':
        j.dire(rng.choice(["« Dr Zauzeil »... Ça passe. Ça passe large.", "*lit l'ordonnance à l'envers*",
                           "Faut l'apporter à la pharmacie, en face de la boîte."]), 2.2)
    elif sp == 'cuillere':
        j.dire(rng.choice(["*se regarde dedans* ... Je suis à l'envers.", "Une cuillère. Pour écraser la Ritaline.",
                           "Elle sent les raviolis."]), 2.0)


def avaler_benzo(o):
    """un benzo : comme de l'alcool (un cachet ~ un demi de bière, ~10 g), ça monte en quelques dizaines de secondes."""
    j = G.joueur
    if j.etat != 'ok':
        return
    if G.soiree.ETAT.get('vomi_t', 0) > 0:
        return
    o.cl -= 1
    G.soiree.IV.ingerer(10.0, culsec=False, degre=12.0)
    j.geste, j.gt, j.geste_dur = 'mange', 0.0, 1.0
    j.dire(rng.choice(["*gobe un cachet*", "Un petit benzo. Pour la détente.", "*avale sans eau, grimace*"]), 1.6)
    G.UI.notif('Benzo avalé : effet d\'un demi de bière (l\'ivresse monte). Il en reste %d.' % max(0, round(o.cl)),
               color.hex('#5fb7e0'), 3)
    G.combat.madness(12, 'Avaler un benzo')
    if o.cl <= 1e-3:
        G.magasin.retirer(o)
        o.detruire()


def ritaline(o):
    """la boule de Ritaline : il faut la cuillère (volée au SDF) pour l'écraser, puis c'est une trace."""
    j = G.joueur
    S = G.substances.S
    if S.get('trace_cd', 0) > 0:
        return
    if not a_cuillere():
        j.dire(rng.choice(["Il me faut une cuillère pour écraser ça...", "Avec quoi je l'écrase, cette boule ?",
                           "Une cuillère. Le SDF de la route en a une..."]), 2.4, geste=('fouille', 1.2))
        G.UI.notif("Il faut une CUILLÈRE dans ta barre d'objets pour écraser la Ritaline (Baltazar, sur la route...).",
                   color.hex('#ffd166'), 4)
        return
    S['trace_cd'] = 1.5
    if not G.TEST_MODE or S.get('trace_jeu_test'):
        G.trace_coke.entrer(o, mode='ritaline')
        return
    o.cl -= 1
    if o.cl <= 1e-3:
        G.magasin.retirer(o)
        o.detruire()
    appliquer_ritaline(1.0)


DUREE_RITA = 150.0         # une boule : ~2 min 30 de turbo (montée 15 s, ça retombe sur la dernière minute)


def appliquer_ritaline(dose, finesse_finale=.8):
    j = G.joueur
    S = G.substances.S
    if dose <= 0:
        return
    j.geste, j.gt, j.geste_dur = 'renifle', .3, 1.0
    G.son.jouer('renifler', (j.x, 1.6, j.z), .8)
    j.dire(rng.choice(["*sniiif* ... Ça pique !", "*SNIF* Oh. OH. Je vais réviser toute la nuit.",
                       "Mes jambes... elles veulent courir."]), 2.0)
    k = min(1.5, dose)
    S['rita_prises'] = S.get('rita_prises', 0) + 1
    duree = DUREE_RITA * k
    S['rita_t'] = min(DUREE_RITA * 2.2, S['rita_t'] + duree) if S['rita_t'] > 0 else duree
    S['rita_dur'] = max(S.get('rita_dur', 0.0), S['rita_t'])
    if S['rita_t'] == duree:
        S['rita_dur'] = duree
    G.combat.madness(int(40 * max(.3, k)), 'Sniffer de la Ritaline écrasée à la cuillère')
    G.secousse(.3 * k)
    G.UI.notif('Ritaline : tu cours plus vite et tu sautes plus haut (%d s).' % S['rita_t'], color.hex('#f6f6f2'), 4)
    if finesse_finale < .55 and rng.random() < .5:
        j.dire(rng.choice(["Aïe, il restait des morceaux...", "J'ai un caillou de Ritaline dans le nez."]), 2.2)
    if S['rita_prises'] >= 4:
        G.UI.notif("Ton cœur bat comme une machine à coudre. Calme-toi sur la Ritaline.", color.hex('#ff9a8a'), 4)
