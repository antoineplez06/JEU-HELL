# -*- coding: utf-8 -*-
"""
MAGASIN - objets, inventaire (6 places), porte-monnaie, le Pakpak (rayons, paiement,
spiritueux au comptoir), le gerant (cone de vision, soupcons) et le vol discret.
Branche sur le jeu par init(G) (G = le module principal).
"""
import math
import random
from ursina import Entity, Vec3, color, destroy, mouse, Text, scene
from panda3d.core import TransparencyAttrib
import boissons as BO
import formes as F

G = None
INV = []
MAX_INV = 10                    # la barre d'inventaire : 10 objets
ETAT = dict(sel=0, argent=20.0, banque=120.0, anims=[], ouvert=None, dab=0, dans_pak=False, vols=0, msg_cd=0.0)
OBJETS = []        # tous les objets du monde (au sol, en vol, portes)
PIECES = []
GS = dict(etat='caisse', t=6.0, regard=180.0, susp=0.0, voit=False, alerte_t=0.0, appel_t=0.0, cible=None,
          service=None, dit_cd=0.0, mark=None, cone=None, avert=0, avert_cd=0.0, banni=0.0, expulse_t=0.0,
          coup_t=0.0, vus=set())
VERRE_FORMES = ('bouteille33', 'bouteille75', 'champagne', 'bouteille70', 'bouteille_haute', 'mignonnette',
                'carree', 'plate', 'bourgogne', 'provence', 'apothicaire', 'bouteille33_trapue', 'bouteille25', 'boule')
rng = random.Random(5)


def init(g):
    global G
    G = g
    D = G.D.DATA
    # la pyramide promo (canettes non payees !)
    px, py, pz = D['pyramide']
    k = 0
    for niveau, n in enumerate((4, 3, 2, 1)):
        for i in range(n):
            for j in range(n):
                if niveau > 0 and (i + j) % 2:
                    continue
                x = px + (i - (n - 1) / 2) * .13
                z = pz + (j - (n - 1) / 2) * .13
                o = Objet(BO.PAR_KEY['blonde'], (x, py + niveau * .19, z), paye=False)
                o.pyramide = True
                k += 1
    Objet(None, (16.0, 0, 0.0), special='plot')
    for (x, z, v) in D['pieces']:
        PIECES.append(Piece(x, z, v))
    # cone de vision du gerant
    mb = F.MB()
    n = 18
    import numpy as np
    for i in range(n):
        a0 = math.radians(-55 + 110 * i / n)
        a1 = math.radians(-55 + 110 * (i + 1) / n)
        mb.add([(0, 0, 0), (math.sin(a1), 0, math.cos(a1)), (math.sin(a0), 0, math.cos(a0))], [(0, 1, 0)] * 3,
               '#ffffff', alpha=.16)
    cone = Entity(shader=G.RD.LUMINEUX)
    nd = mb.node('cone')
    nd.reparent_to(cone)
    nd.set_transparency(TransparencyAttrib.M_alpha)
    nd.set_depth_write(False)
    nd.set_bin('fixed', 6)
    GS['cone'] = cone
    GS['mark'] = Text(parent=scene, text='', billboard=True, origin=(0, 0), scale=26, color=color.hex('#ffd166'),
                      always_on_top=True)


# ---------------------------------------------------------------------------
#  OBJETS
# ---------------------------------------------------------------------------
def _court(nom):
    m = nom.replace('(', '').replace(')', '').split()
    s = ' '.join(m[:2])
    return s if len(s) <= 12 else m[0][:12]


class Objet:
    def __init__(self, produit, pos, paye=True, special=None):
        self.p = produit
        self.special = special
        self.paye = paye
        self.vole = False
        self.pyramide = False
        self.cl = produit.cl if produit else 0
        self.ent = Entity(position=pos, shader=G.RD.MONDE)
        mb = F.MB()
        if produit:
            BO.modele(produit, mb)
            self.nom = produit.nom
        elif special == 'plot':
            mb.rbox((0, .025, 0), (.5, .05, .5), .05, '#ff7a1a')
            mb.cone((0, .05, 0), .2, .62, '#ff7a1a', seg=14)
            for y, r_ in ((.2, .155), (.38, .1)):
                mb.cyl((0, y, 0), r_ + .004, .06, '#f6f2ea', seg=14, top=False, r2=r_ - .015)
            self.nom = 'le plot'
        self.node = mb.node('objet')
        self.node.reparent_to(self.ent)
        self.ombre = G.PS.ombre(self.ent, lot=True)
        self._ombre_vue = 0                            # « inconnu » : la 1re mise à jour place l'ombre
        self.ombre.set_scale(.35)
        self.etat = 'sol'
        self.vel = Vec3(0, 0, 0)
        self.spin = Vec3(0, 0, 0)
        OBJETS.append(self)

    @property
    def x(self):
        return self.ent.x

    @property
    def z(self):
        return self.ent.z

    @property
    def vide(self):
        return self.p is not None and not self.p.manger and self.p.cl > 0 and self.cl <= .05

    @property
    def buvable(self):
        return self.p is not None and not self.vide

    def nom_affiche(self):
        if self.p is None:
            return self.nom
        if self.vide:
            return self.p.nom + ' (vide)'
        return self.p.nom

    def info_hud(self):
        p = self.p
        if p is None:
            return dict(nom='Plot', c1='#ff7a1a', c2='#f6f2ea', fill=None, haut=True)
        tag = '' if self.paye else BO_euros(p.prix)
        if p.special == 'clope':
            tag = 'allumée' if getattr(self, 'allumee', False) else ''
        if G.briquet.est_briquet(self):
            tag = G.briquet.etiquette(self)
        if p.special in ('paquet', 'coke', 'poppers', 'feuilles', 'chewing', 'snus', 'benzo', 'ritaline'):
            tag = 'x%d' % round(self.cl)
        if p.special == 'taz':
            tag = 'x' + ('%.2f' % self.cl).rstrip('0').rstrip('.').replace('.', ',')
        if p.special == 'puff':
            tag = '%d taffes' % round(self.cl)
        if p.special in ('beuh', 'shit', 'tabac_rouler'):
            tag = '%d %%' % round(100 * self.cl / max(1, p.cl))
        if p.special == 'joint':
            tag = ('allumé · ' if getattr(self, 'allumee', False) else '') + 'x%d' % round(self.cl)
        if getattr(self, 'pret', None) is not None:
            tag = 'prêté'
        fill = None if (p.manger or p.special) else max(0.0, self.cl / p.cl)
        return dict(nom=_court(p.nom), c1=p.c1, c2=p.c2, fill=fill, tag=tag, prod=p,
                    haut=p.forme not in ('sachet', 'sachet_petit', 'triangle', 'brique'))

    def montrer(self, v):
        if v:
            self.ent.show()
        else:
            self.ent.hide()

    def detruire(self):
        if self in OBJETS:
            OBJETS.remove(self)
        if self in INV:
            INV.remove(self)
        if G.joueur.rig.prop is self.ent:
            G.joueur.rig.tenir(None)
        destroy(self.ent)

    def lancer(self, pos, vel):
        self.etat = 'vol'
        self.montrer(True)
        self.ent.position = pos
        self.vel = Vec3(vel)
        self.spin = Vec3(rng.uniform(-600, 600), rng.uniform(-300, 300), rng.uniform(-600, 600))

    def maj(self, dt):
        if self.etat in ('main', 'poche'):
            if self._ombre_vue is not None:
                self.ombre.hide()
                self._ombre_vue = None
            return
        pp, hh = self.ent.getPos(), self.ent.getHpr()
        cle = (pp[0], pp[1], pp[2], hh[0], hh[1], hh[2])
        if cle != self._ombre_vue:                     # V15 : l'ombre ne bouge que si l'objet a bougé
            if self._ombre_vue is None:
                self.ombre.show()
            self.ombre.set_pos(G.render, self.ent.x, .035, self.ent.z)
            self.ombre.set_hpr(G.render, 0, 0, 0)
            self._ombre_vue = cle
        if self.etat != 'vol':
            return
        self.vel.y -= 22 * dt
        p = self.ent.position + self.vel * dt
        r = .12
        impact = 0.0
        sol = G.objets.hauteur_plateforme(p.x, p.z)          # carré VIP surélevé
        if p.y < r + sol:
            p.y = r + sol
            impact = max(impact, -self.vel.y)
            if self.vel.y < -2:
                self.vel.y *= -.35
                self.vel.x *= .7
                self.vel.z *= .7
                self.spin *= .6
            else:
                self.vel.y = 0
                self.vel.x *= .86
                self.vel.z *= .86
        for s in G.SOLIDS:
            if not s[4] or p.y > s[5] + r:
                continue
            if s[0] - r < p.x < s[1] + r and s[2] - r < p.z < s[3] + r:
                pens = [(p.x - (s[0] - r), 0, -1), ((s[1] + r) - p.x, 0, 1), (p.z - (s[2] - r), 2, -1),
                        ((s[3] + r) - p.z, 2, 1), ((s[5] + r) - p.y, 1, 1)]
                m, ax, sg = min(pens)
                if ax == 0:
                    p.x += sg * m
                    impact = max(impact, abs(self.vel.x))
                    self.vel.x *= -.4
                elif ax == 2:
                    p.z += sg * m
                    impact = max(impact, abs(self.vel.z))
                    self.vel.z *= -.4
                else:
                    p.y += m
                    impact = max(impact, -self.vel.y)
                    self.vel.y = max(0, self.vel.y) * .3
                    self.vel.x *= .85
                    self.vel.z *= .85
        p.x = min(max(p.x, -70), 70)
        p.z = min(max(p.z, -34.6), 57.4)
        self.ent.position = p
        self.ent.rotation += self.spin * dt
        sp = self.vel.length()
        if impact > 6.5 and self.p and self.p.forme in VERRE_FORMES:
            self.casser()
            return
        if sp > 5:
            for q in G.PERSOS:
                if q is G.joueur or q.etat == 'ko':
                    continue
                if math.hypot(q.x - p.x, q.z - p.z) < q.radius + .25 and p.y < 1.8 * q.taille:
                    v = Vec3(self.vel.x, 0, self.vel.z) * .45 + Vec3(0, 2.5, 0)
                    if q.ko(1.9, (v.x, v.y, v.z), par_joueur=True):
                        q.dire(G.rng.choice(G.AIE_LINES), 1.8, '#ff9a9a')
                        G.compter_ko(q)
                    elif q.lourd > 1.5:
                        q.dire("Tu lances des trucs sur le videur ?", 2.5)
                    self.vel.x *= -.3
                    self.vel.z *= -.3
                    break
        if sp < .4 and p.y <= r + sol + .02:
            self.etat = 'sol'
            self.ent.rotation = (0, self.ent.rotation_y, 0)
            self.ent.y = sol if p.y < .3 + sol else p.y - r

    def casser(self):
        G.eclats(self.ent.position, self.p.c1)
        G.son_bulle(self.ent.position, 'CLING !', '#cfe6ff')
        pp = self.ent.position
        G.son.jouer('verre_casse', (pp[0], pp[1], pp[2]), 1.0)
        if dans_pak(self.ent.x, self.ent.z):
            attention(3.0, "Hé ! Tu vas me payer ça !")
        self.detruire()


def BO_euros(v):
    return ('%.2f' % v).replace('.', ',') + ' €'


# ---------------------------------------------------------------------------
#  INVENTAIRE
# ---------------------------------------------------------------------------
def tenu():
    if 0 <= ETAT['sel'] < len(INV):
        return INV[ETAT['sel']]
    return None


def _equiper():
    j = G.joueur
    t = tenu()
    for o in INV:
        if o is t:
            o.etat = 'main'
            o.montrer(True)
        else:
            o.etat = 'poche'
            o.montrer(False)
    fp = getattr(G, 'vue_fp', None)
    if fp is not None and fp.actif():
        fp.attacher(t)                      # 1re personne : l'objet va dans la main a l'ecran
    else:
        if fp is not None:
            fp.attacher(None)
        if t:
            if t.p is not None:
                dy_, r_ = BO.prise(t.p)                         # V15 : tenu au bon endroit, dans la main
                j.rig.tenir(t.ent, dy_, r_)
            else:
                j.rig.tenir(t.ent, .08, .03)
            t.ent.scale = .75 if t.special == 'plot' else 1.0
        else:
            j.rig.tenir(None)
    j.rig.prop_clope = bool(t is not None and t.p is not None and t.p.special in ('clope', 'joint'))
    j.rig.prop_puff = bool(t is not None and t.p is not None and t.p.special == 'puff')     # V30 : l'embout aux lèvres
    j.porte = False


def ajouter(o):
    if len(INV) >= MAX_INV:
        G.UI.notif('Tes poches sont pleines ! (%d objets max)' % MAX_INV, color.hex('#ffd166'))
        return False
    ancien = tenu()
    INV.append(o)
    ETAT['sel'] = len(INV) - 1
    if ancien and not ancien.paye:
        planquer(ancien)
    _equiper()
    return True


def selectionner(i, basculer=False):
    """i = -1 : les mains vides. Avec basculer (touches 1-0) : re-choisir l'objet qu'on tient = le ranger."""
    if i >= len(INV):
        return
    if i == ETAT['sel']:
        if i < 0 or not basculer:
            return
        i = -1
    ancien = tenu()
    ETAT['sel'] = i
    if ancien and not ancien.paye:
        planquer(ancien)
    _equiper()
    if i < 0 and ancien is not None:
        G.UI.notif('Mains vides', color.hex('#c8bfae'), 1.0)


def suivant(sens=1):
    """la molette passe d'un objet à l'autre... et par « mains vides »."""
    if not INV:
        return
    n = len(INV) + 1                          # + la case « mains vides »
    k = (ETAT['sel'] + 1 + sens) % n
    selectionner(k - 1)


def mains_vides():
    selectionner(-1) if ETAT['sel'] >= 0 else None


def planquer(o):
    """mettre un objet non paye dans la poche : louche si le gerant regarde."""
    if dans_pak(G.joueur.x, G.joueur.z) and GS['voit']:
        GS['susp'] = min(1.0, GS['susp'] + .55)
        gerant_dit("Hé, tu mets quoi dans ta poche, toi ?", 2.5)


def retirer(o):
    if o in INV:
        i = INV.index(o)
        INV.remove(o)
        if ETAT['sel'] >= len(INV):
            ETAT['sel'] = max(0, len(INV) - 1) if ETAT['sel'] >= 0 else -1
        elif i < ETAT['sel']:
            ETAT['sel'] -= 1
    _equiper()


def poser():
    o = tenu()
    if not o:
        return
    retirer(o)
    j = G.joueur
    a = math.radians(j.yaw)
    o.etat = 'sol'
    o.montrer(True)
    o.ent.scale = 1
    o.ent.position = Vec3(j.x + math.sin(a) * .7, 0, j.z + math.cos(a) * .7)
    o.ent.rotation = (0, j.yaw, 0)


def lancer():
    o = tenu()
    if not o:
        return False
    j = G.joueur
    retirer(o)
    a = math.radians(j.yaw)
    fwd = Vec3(math.sin(a), 0, math.cos(a))
    m = j.rig.main_d
    o.ent.scale = 1
    o.lancer(Vec3(m[0], m[1] + .1, m[2]) + fwd * .35, fwd * 12 + Vec3(0, 4.5, 0) + Vec3(j.vx, 0, j.vz) * .5)
    j.geste, j.gt, j.geste_dur = 'lance', 0.0, .3
    if dans_pak(j.x, j.z):
        attention(2.0, "Oh ! On lance pas les articles !")
    return True


def ramasser(o):
    if ajouter(o):
        o.etat = 'main'
        # V29 : par terre, on se baisse vraiment (genoux pliés, la main au sol) ; sur une étagère, on attrape
        bas = o.ent.y < .45
        G.joueur.geste, G.joueur.gt, G.joueur.geste_dur = ('ramasse', 0.0, 1.0) if bas else ('attrape', 0.0, .45)
        if o.pyramide and dans_pak(o.x, o.z) is False:
            pass


def a_briquet():
    """un briquet (ou un Clipper) qui a encore de l'essence."""
    return G.briquet.premier_utilisable() is not None


def remise():
    return .9 if G.dialogues.ETAT['gerant_humeur'] >= 2 else 1.0


def ouvrir_spiritueux():
    mouse.locked = False
    G.UI.catalogue('Spiritueux (servis par le gérant)', BO.par_cat(['spiritueux']), ETAT['argent'], 0.0,
                   acheter_au_comptoir, fermer_catalogue, 'Le gérant te sert et tu paies tout de suite.')


def ouvrir_tabac():
    mouse.locked = False
    G.UI.catalogue('Tabac (sous le comptoir)', BO.par_cat(['tabac']), ETAT['argent'], 0.0,
                   acheter_au_comptoir, fermer_catalogue, "Chut... c'est pas un tabac ici. Le gérant te le passe discrètement.")


def ouvrir_vitrine():
    """V15 : la vitrine à côté de la caisse : les snus (choisis ta puissance) et les puffs (choisis ton goût)."""
    mouse.locked = False
    G.UI.catalogue('La vitrine (snus et puffs)', BO.par_cat(['vitrine']), ETAT['argent'], 0.0,
                   acheter_au_comptoir, fermer_catalogue,
                   "Snus : du plus léger (4 mg) à l'extrême (50 mg). Puffs : plein de goûts. Le gérant te les passe.")


def du():
    return round(sum(o.p.prix for o in INV if o.p and not o.paye) * remise(), 2)


# ---------------------------------------------------------------------------
#  BOIRE / FUMER DANS LE MAGASIN : 2 avertissements, puis dehors
# ---------------------------------------------------------------------------
def boit_dans_pak(fume=False):
    g = G.gerant
    if g.etat != 'ok' or GS['etat'] in ('expulse', 'chasse', 'appel') or GS['avert_cd'] > 0:
        return
    j = G.joueur
    if not (GS['voit'] or math.hypot(j.x - g.x, j.z - g.z) < 5):
        return
    GS['avert'] += 1
    GS['avert_cd'] = 4.0
    GS['alerte_t'] = 3.0
    quoi = 'fume' if fume else 'boit'
    if GS['avert'] == 1:
        gerant_dit("Hé ! On %s pas dans le magasin !" % quoi, 3.0, '#ffd166')
    elif GS['avert'] == 2:
        gerant_dit("Deuxième fois ! La prochaine, je te sors moi-même !", 3.5, '#ffb04d')
        G.dialogues.ETAT['gerant_humeur'] -= 1
    else:
        expulser("Bon, ça suffit ! DEHORS !")


def expulser(phrase):
    g = G.gerant
    if g.etat != 'ok' or GS['etat'] in ('expulse', 'chasse'):
        return
    gerant_dit(phrase, 3.5, '#ff6b6b')
    GS['etat'] = 'expulse'
    GS['t'] = 12.0
    GS['avert'] = 0
    G.dialogues.ETAT['gerant_humeur'] -= 2


def _pousse_dehors():
    j = G.joueur
    g = G.gerant
    a = math.atan2(j.x - g.x, j.z - g.z)
    vx, vz = (12.0 - j.x), (25.5 - j.z)
    d = max(.1, math.hypot(vx, vz))
    g.geste, g.gt, g.geste_dur = 'pousse', 0.0, .4
    j.ko(1.6, (vx / d * 9, 4, vz / d * 9))
    GS['expulse_t'] = 1.0
    GS['banni'] = 150.0
    # il reprend ce qui n'est pas paye
    repris = [o for o in INV if o.p and not o.paye]
    for o in repris:
        retirer(o)
        o.detruire()
    if repris:
        gerant_dit("Et tu me rends ça ! Interdit de magasin pendant un moment !", 3.5, '#ff6b6b')
    G.combat.madness(80, 'Se faire virer du Pakpak')
    G.UI.gros('VIRÉ !', 'Interdit de Pakpak pendant 2 min 30. Si tu reviens, il cogne.', color.hex('#ff6b6b'), 3.5)


def vider_vole():
    for o in list(INV):
        if not o.paye or o.vole:
            o.detruire()
    _equiper()


# ---------------------------------------------------------------------------
#  ARGENT
# ---------------------------------------------------------------------------
def payer_argent(v):
    ETAT['argent'] = max(0.0, ETAT['argent'] - v)
    G.UI.popup_argent(-v)
    if v > 0:
        G.son.jouer('caisse', None, .55, var=.02)


def gagner(v):
    ETAT['argent'] += v
    G.UI.popup_argent(v)
    if v > 0:
        G.son.jouer('pieces', None, .6)


class Piece:
    def __init__(self, x, z, v):
        self.v = v
        self.ent = Entity(position=(x, .35, z), shader=G.RD.LUMINEUX)
        mb = F.MB()
        if v >= 5:
            mb.rbox((0, 0, 0), (.34, .18, .02), .02, '#8fd18f' if v == 5 else '#ff9aa8')
            mb.rbox((0, 0, .012), (.12, .12, .005), .02, '#ffffff')
        else:
            mb.cyl((0, -.012, 0), .1, .024, '#ffd166', M=F.rot_x(90), seg=16, bottom=True)
            mb.cyl((0, -.0125, 0), .065, .025, '#e0a82a', M=F.rot_x(90), seg=12)
        mb.node('piece').reparent_to(self.ent)
        self.t = rng.uniform(0, 6)
        self.pris = False

    def maj(self, dt):
        if self.pris:
            return
        self.t += dt
        self.ent.rotation_y += dt * 140
        self.ent.y = .35 + math.sin(self.t * 2.4) * .06
        j = G.joueur
        if j.etat != 'ko' and math.hypot(j.x - self.ent.x, j.z - self.ent.z) < .8:
            self.pris = True
            gagner(self.v)
            G.son_bulle(self.ent.position, '+%d €' % self.v, '#ffd166')
            self.ent.animate_scale(0, duration=.25)
            destroy(self.ent, delay=.3)


def dab():
    """le distributeur retire 20 € de ton compte en banque (120 € au départ, + les virements)."""
    if ETAT['banque'] < 20 - 1e-6:
        G.joueur.dire('Solde insuffisant... Il me reste %s sur le compte.' % BO_euros(ETAT['banque']), 2.5, '#ff9a9a')
        G.UI.notif('Compte : %s. Il faut au moins 20 € pour retirer.' % BO_euros(ETAT['banque']), color.hex('#ff9a9a'), 3)
        return
    ETAT['dab'] += 1
    ETAT['banque'] -= 20.0
    G.joueur.geste, G.joueur.gt, G.joueur.geste_dur = 'payer', 0.0, .6
    gagner(20.0)
    G.UI.notif('Retrait de 20 €  ·  il reste %s sur ton compte' % BO_euros(ETAT['banque']), color.hex('#7dffb0'))


def virement(montant, de):
    """de l'argent arrive sur ton compte (il faut aller le retirer au distributeur)."""
    ETAT['banque'] += montant
    G.son.jouer('pieces', None, .7, var=0)
    G.UI.notif('Virement reçu : %s de %s. Va le retirer au distributeur (compte : %s).' % (
        BO_euros(montant), de, BO_euros(ETAT['banque'])), color.hex('#7dffb0'), 5)


# ---------------------------------------------------------------------------
#  LE PAKPAK
# ---------------------------------------------------------------------------
def dans_pak(x, z):
    P = G.PAK
    return P[0] + .35 < x < P[1] - .35 and P[2] + .35 < z < P[3] - .35


def dans_zone(z, x, zz):
    return z[0] <= x <= z[1] and z[2] <= zz <= z[3]


def rayon_proche():
    j = G.joueur
    for r in G.D.DATA['RAYONS']:
        if dans_zone(r['zone'], j.x, j.z):
            return r
    return None


def ouvrir_rayon(r):
    j = G.joueur
    note = ''
    if r.get('derriere'):
        note = "Tu es derrière le comptoir... si le gérant te voit, ça va mal finir."
    ETAT['ouvert'] = r
    mouse.locked = False
    G.UI.catalogue(r['nom'], BO.par_cat(r['cats']), ETAT['argent'], du(), lambda p: prendre(p, r), fermer_catalogue,
                   note)


def fermer_catalogue():
    ETAT['ouvert'] = None
    if G.game['started'] and not G.game['paused']:
        mouse.locked = True


def prendre(p, r):
    """prendre un article dans le rayon : le catalogue reste ouvert (on peut en prendre plusieurs)."""
    if len(INV) + len(ETAT['anims']) >= MAX_INV:
        G.UI.notif('Tes poches sont pleines ! (%d objets max)' % MAX_INV, color.hex('#ffd166'))
        return
    j = G.joueur
    pt = r['pt']
    zone = r['zone']
    # point du rayon le plus proche du joueur
    if zone[1] - zone[0] > zone[3] - zone[2]:
        sx = min(max(j.x, zone[0] + .3), zone[1] - .3)
        start = Vec3(sx, pt[1], pt[2])
    else:
        sz = min(max(j.z, zone[2] + .3), zone[3] - .3)
        start = Vec3(pt[0], pt[1], sz)
    j.yaw = math.degrees(math.atan2(start.x - j.x, start.z - j.z))
    j.geste, j.gt, j.geste_dur = 'attrape', 0.0, .55
    o = Objet(p, start, paye=False)
    o.etat = 'anim'
    o.ent.scale = .2
    ETAT['anims'].append(dict(o=o, t=0.0, a=Vec3(start), dur=.5, rayon=r))
    if r.get('derriere') and GS['voit']:
        GS['susp'] = 1.0
    G.UI.notif('Pris : %s' % p.nom, color.hex('#ffd166'), 1.2)


def acheter_au_comptoir(p):
    if GS['banni'] > 0:
        gerant_dit("Je te sers rien du tout, toi. Dehors.", 2.5, '#ff6b6b')
        return
    if ETAT['argent'] < p.prix * remise():
        gerant_dit("Il te manque %s, mon grand." % BO_euros(p.prix * remise() - ETAT['argent']), 2.5)
        return
    if len(INV) + len(ETAT['anims']) >= MAX_INV:
        G.UI.notif('Tes poches sont pleines ! (%d objets max)' % MAX_INV, color.hex('#ffd166'))
        return
    if p.cat not in ('tabac', 'vitrine'):
        G.UI.fermer()
        fermer_catalogue()
    payer_argent(round(p.prix * remise(), 2))
    GS['etat'] = 'service'
    GS['t'] = 6.0
    GS['service'] = dict(p=p, phase='aller', t=0.0)
    if p.cat in ('tabac', 'vitrine'):
        a = Vec3(16.4, 1.1, 29.0) if p.cat == 'tabac' else Vec3(19.7, 1.1, 29.1)
        o = Objet(p, a, paye=True)
        o.etat = 'anim'
        ETAT['anims'].append(dict(o=o, t=0.0, a=a, dur=.45))
        GS['etat'], GS['t'] = 'caisse', 4.0
        GS['service'] = None
        if p.cat == 'tabac':
            gerant_dit("Tiens. Et t'as rien vu, hein.", 2.0)
            ouvrir_tabac()                                # le catalogue reste ouvert : autre chose ?
        else:
            gerant_dit(rng.choice(["Tiens. Vas-y doucement avec ça." if getattr(p, 'mg', 0) >= 24 else "Et voilà.",
                                   "Bonne vape." if p.special == 'puff' else "Sous la lèvre, hein. Pas dans le nez."]), 2.2)
            ouvrir_vitrine()
        return
    gerant_dit("Une %s ? Je te sors ça." % p.nom.split()[0].lower(), 2.0)


def payer():
    total = du()
    if total <= 0:
        return
    if ETAT['argent'] + 1e-6 < total:
        gerant_dit("Ça fait %s. Il te manque %s." % (BO_euros(total), BO_euros(total - ETAT['argent'])), 3.0)
        return
    payer_argent(total)
    for o in INV:
        if o.p and not o.paye:
            o.paye = True
    j = G.joueur
    j.geste, j.gt, j.geste_dur = 'payer', 0.0, .6
    G.gerant.geste, G.gerant.gt, G.gerant.geste_dur = 'payer', 0.0, .6
    gerant_dit("Merci ! Bonne soirée. Ka-tching !", 2.5)
    G.pieces_volantes(j, Vec3(15.9, 1.3, 29.2))
    if not G.DONE['achat']:
        G.complete('achat')


def interactions(j):
    """renvoie une liste de (distance, libelle, action) proposees par le magasin."""
    out = []
    t = tenu()
    for o in OBJETS:
        if o.etat != 'sol' or len(INV) >= MAX_INV:
            continue
        d = math.hypot(o.x - j.x, o.z - j.z)
        if d < 1.3:
            out.append((d, 'Prendre ' + (o.p.nom if o.p else o.nom), lambda o=o: ramasser(o)))
    dx, dz = G.D.DATA['dab']
    d = math.hypot(dx - j.x, dz - j.z)
    if d < 1.4:
        out.append((d, 'Retirer 20 € au distributeur (compte : %s)' % BO_euros(ETAT['banque']), dab))
    if dans_pak(j.x, j.z):
        r = rayon_proche()
        if r:
            out.append((.5, 'Choisir : ' + r['nom'], lambda r=r: ouvrir_rayon(r)))
        v = G.D.DATA.get('vitrine_zone')
        if v and dans_zone(v, j.x, j.z) and G.gerant.etat == 'ok' and GS['etat'] not in ('expulse', 'chasse'):
            out.append((.25, 'Regarder la vitrine (snus et puffs)', ouvrir_vitrine))
        c = G.D.DATA['comptoir']
        if dans_zone(c, j.x, j.z) and G.gerant.etat == 'ok' and GS['etat'] not in ('expulse', 'chasse'):
            if du() > 0:
                out.append((.2, 'Payer %s' % BO_euros(du()), payer))
            out.append((.3, 'Parler au gérant', G.dialogues.parler_gerant))
    return out


# ---------------------------------------------------------------------------
#  LE GERANT : vision et soupcons
# ---------------------------------------------------------------------------
def gerant_dit(text, dur=2.5, col='#ffffff'):
    G.gerant.dire(text, dur, col)


def attention(dur=3.0, phrase=None):
    """un bruit ou une betise : le gerant se retourne."""
    if not dans_pak(G.joueur.x, G.joueur.z) or GS['etat'] in ('appel', 'service'):
        return
    GS['etat'] = 'caisse'
    GS['t'] = max(GS['t'], dur)
    GS['alerte_t'] = dur
    if phrase and GS['dit_cd'] <= 0:
        gerant_dit(phrase, 2.5)
        GS['dit_cd'] = 4.0


def _segment_rect(ax, az, bx, bz, r):
    x0, x1, z0, z1 = r
    t0, t1 = 0.0, 1.0
    dx, dz = bx - ax, bz - az
    for p, q in ((-dx, ax - x0), (dx, x1 - ax), (-dz, az - z0), (dz, z1 - az)):
        if abs(p) < 1e-9:
            if q < 0:
                return False
        else:
            t = q / p
            if p < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return False
    return True


def gerant_voit(x, z):
    g = G.gerant
    if g.etat != 'ok':
        return False
    portee = {'telephone': 2.8, 'tv': 6.0, 'service': 4.0, 'rangement': 10.0}.get(GS['etat'], 14.0)
    dx, dz = x - g.x, z - g.z
    d = math.hypot(dx, dz)
    if d > portee:
        return False
    if d < 1.2:
        return True
    ang = math.degrees(math.atan2(dx, dz))
    diff = (ang - GS['regard'] + 180) % 360 - 180
    if abs(diff) > 55:
        return False
    for r in G.D.DATA['vue_bloque']:
        if _segment_rect(g.x, g.z, x, z, r):
            return False
    return True


DESTINATIONS = [(23.0, 17.2, 0), (27.5, 21.0, 90), (27.5, 31.0, 90), (20.8, 27.0, 180), (23.5, 27.2, 180)]


def maj_gerant(dt):
    g = G.gerant
    j = G.joueur
    GS['dit_cd'] -= dt
    GS['alerte_t'] = max(0.0, GS['alerte_t'] - dt)
    inside = dans_pak(j.x, j.z)
    ETAT['dans_pak'] = inside
    if g.etat != 'ok':
        GS['voit'] = False
        GS['cone'].enabled = False
        return
    GS['avert_cd'] = max(0.0, GS['avert_cd'] - dt)
    GS['banni'] = max(0.0, GS['banni'] - dt)
    if GS['expulse_t'] > 0:
        GS['expulse_t'] -= dt
        if GS['expulse_t'] <= 0 and inside:
            G.teleporter_joueur(12.2, 25.5)
    if GS['banni'] > 0 and inside and GS['etat'] not in ('chasse', 'expulse', 'appel') and j.etat == 'ok' \
            and GS['expulse_t'] <= 0:
        GS['etat'] = 'chasse'
        GS['t'] = 25.0
        gerant_dit("JE T'AVAIS DIT DE PLUS REVENIR !", 3.0, '#ff6b6b')
    e = GS['etat']
    GS['t'] -= dt
    hx, hz, hyaw = 17.0, 30.4, 180.0
    g.geste_force = None
    if e == 'expulse':
        d = math.hypot(j.x - g.x, j.z - g.z)
        if not inside or GS['t'] <= 0:
            GS['etat'], GS['t'] = 'caisse', 6.0
        elif d > 1.15:
            g.aller_vers(j.x, j.z, 4.6, dt, poursuite=True)
        elif j.etat == 'ok':
            _pousse_dehors()
            GS['etat'], GS['t'] = 'caisse', 6.0
        GS['regard'] = g.yaw
    elif e == 'chasse':
        d = math.hypot(j.x - g.x, j.z - g.z)
        GS['coup_t'] -= dt
        if not dans_pak(j.x, j.z) or GS['t'] <= 0:
            if dans_pak(g.x, g.z):
                gerant_dit("Et que je te revoie plus !", 2.5)
            GS['etat'], GS['t'] = 'caisse', 6.0
        else:
            if d > 1.0:
                g.aller_vers(j.x, j.z, 5.0, dt, poursuite=True)
            else:
                g.vit = 0
                g.yaw = math.degrees(math.atan2(j.x - g.x, j.z - g.z))
            if d < 1.4 and GS['coup_t'] <= 0:
                GS['coup_t'] = 1.1
                G.combat.frappe_pnj(g, 15)
        GS['regard'] = g.yaw
    elif e == 'caisse':
        g.home = (hx, hz, hyaw)
        if math.hypot(g.x - hx, g.z - hz) > .4:
            g.aller_vers(hx, hz, 1.8, dt)
            look = math.degrees(math.atan2(hx - g.x, hz - g.z))
        else:
            g.x, g.z = hx, hz
            g.vit = 0
            if inside and (GS['alerte_t'] > 0 or rng.random() < .995):
                look = math.degrees(math.atan2(j.x - g.x, j.z - g.z))
            else:
                look = 180 + math.sin(G.game['t'] * .5) * 55
        GS['regard'] = G.lerp_angle(GS['regard'], look, dt * 4)
        g.yaw = G.lerp_angle(g.yaw, GS['regard'], dt * 3)
        if GS['t'] <= 0 and GS['alerte_t'] <= 0:
            choix = ['telephone', 'tv', 'rangement', 'caisse'] if inside else ['telephone', 'tv', 'rangement']
            GS['etat'] = rng.choice(choix)
            GS['t'] = {'telephone': rng.uniform(5, 9), 'tv': rng.uniform(5, 9), 'rangement': rng.uniform(8, 13),
                       'caisse': rng.uniform(4, 8)}[GS['etat']]
            GS['cible'] = rng.choice(DESTINATIONS)
            if GS['etat'] == 'rangement' and GS['dit_cd'] <= 0 and inside:
                gerant_dit("Bon, je vais ranger un peu.", 2)
    elif e == 'telephone':
        g.x, g.z = hx, hz
        g.vit = 0
        g.geste_force = 'mobile'
        GS['regard'] = G.lerp_angle(GS['regard'], 160, dt * 2)
        g.yaw = G.lerp_angle(g.yaw, 160, dt * 2)
        if GS['t'] <= 0:
            GS['etat'], GS['t'] = 'caisse', rng.uniform(5, 10)
    elif e == 'tv':
        g.x, g.z = hx - .6, hz + .8
        g.vit = 0
        GS['regard'] = G.lerp_angle(GS['regard'], -90, dt * 3)
        g.yaw = G.lerp_angle(g.yaw, -90, dt * 3)
        if GS['t'] <= 0:
            GS['etat'], GS['t'] = 'caisse', rng.uniform(5, 10)
    elif e == 'rangement':
        tx, tz, tyaw = GS['cible']
        if g.retour_rang is None:
            g.retour_rang = False
        if math.hypot(tx - g.x, tz - g.z) > .3 and not g.retour_rang:
            g.aller_vers(tx, tz, 1.5, dt)
            GS['regard'] = g.yaw
        else:
            g.retour_rang = True
            g.vit = 0
            g.yaw = G.lerp_angle(g.yaw, tyaw, dt * 3)
            GS['regard'] = g.yaw
            if rng.random() < dt * .8:
                g.geste, g.gt, g.geste_dur = 'attrape', 0.0, .5
        if GS['t'] <= 0:
            g.retour_rang = None
            GS['etat'], GS['t'] = 'caisse', rng.uniform(6, 11)
    elif e == 'service':
        sv = GS['service']
        sv['t'] += dt
        if sv['phase'] == 'aller':
            if g.aller_vers(17.2, 34.1, 1.8, dt) or sv['t'] > 4:
                g.yaw = G.lerp_angle(g.yaw, 0, dt * 6)
                g.geste, g.gt, g.geste_dur = 'attrape', 0.0, .6
                sv['phase'], sv['t'] = 'prend', 0.0
            GS['regard'] = g.yaw
        elif sv['phase'] == 'prend':
            g.yaw = G.lerp_angle(g.yaw, 0, dt * 6)
            GS['regard'] = g.yaw
            if sv['t'] > .8:
                sv['phase'], sv['t'] = 'retour', 0.0
        else:
            arrive = g.aller_vers(hx, hz, 1.8, dt)
            GS['regard'] = g.yaw
            if arrive or sv['t'] > 4:
                p = sv['p']
                o = Objet(p, Vec3(17.0, 1.2, 29.4), paye=True)
                o.etat = 'anim'
                ETAT['anims'].append(dict(o=o, t=0.0, a=Vec3(17.0, 1.2, 29.4), dur=.45))
                gerant_dit("Et voilà !", 1.5)
                GS['service'] = None
                GS['etat'], GS['t'] = 'caisse', rng.uniform(5, 9)
    elif e == 'appel':
        g.vit = 0
        g.geste_force = 'telephone'
        look = math.degrees(math.atan2(j.x - g.x, j.z - g.z))
        g.yaw = G.lerp_angle(g.yaw, look, dt * 4)
        GS['regard'] = g.yaw
        GS['appel_t'] -= dt
        if GS['appel_t'] <= 0 and not G.police.P['actif']:
            G.police.appeler()
            GS['etat'], GS['t'] = 'caisse', 20.0
    # --- est-ce qu'il voit le joueur ?
    voit = inside and j.etat != 'ko' and gerant_voit(j.x, j.z)
    GS['voit'] = voit
    t = tenu()
    louche = 0.0
    if inside and voit:
        if dans_zone(G.D.DATA['zone_gerant'], j.x, j.z):
            louche = 1.6
            if GS['dit_cd'] <= 0:
                gerant_dit("Oh ! Sors de derrière mon comptoir !", 2.5, '#ffd166')
                GS['dit_cd'] = 4.0
        elif t and not t.paye and j.x < 16.4 and 23.0 < j.z < 28.0:
            louche = 2.0
    if louche > 0:
        GS['susp'] = min(1.0, GS['susp'] + louche * dt)
    else:
        GS['susp'] = max(0.0, GS['susp'] - .12 * dt)
    if GS['susp'] >= 1.0 and GS['etat'] != 'appel' and not G.police.P['actif']:
        attrape()
    # --- visuels : cone + point d'exclamation
    cone = GS['cone']
    cone.enabled = inside and e not in ('appel', 'expulse', 'chasse')
    if cone.enabled:
        portee = {'telephone': 2.8, 'tv': 6.0, 'service': 4.0, 'rangement': 10.0}.get(e, 14.0)
        cone.position = (g.x, .05, g.z)
        cone.rotation_y = GS['regard']
        cone.scale = (portee, 1, portee)
        s = GS['susp']
        c = (.4 + .6 * s, 1 - .6 * s, .4 - .3 * s) if not voit else (1.0, .75 - .5 * s, .3)
        cone.set_color_scale(c[0], c[1], c[2], 1)
    mk = GS['mark']
    if inside and (GS['susp'] > .25 or e == 'appel'):
        mk.text = '!' if GS['susp'] > .7 or e == 'appel' else '?'
        mk.color = color.hex('#ff6b6b') if mk.text == '!' else color.hex('#ffd166')
        mk.position = Vec3(g.x, 2.25, g.z)
        G.taille_bulle(mk, 26)
    else:
        mk.text = ''
    # --- HUD discretion
    if inside:
        if e == 'appel':
            txt, col = "Le gérant appelle la police !", color.hex('#ff6b6b')
        elif e in ('expulse', 'chasse'):
            txt, col = "Le gérant te fonce dessus !", color.hex('#ff6b6b')
        elif GS['avert'] > 0 and voit:
            txt, col = 'Le gérant te regarde  ·  avertissement %d/3' % GS['avert'], color.hex('#ffb04d')
        elif voit:
            txt, col = 'Le gérant te regarde', color.hex('#ffb04d')
        else:
            txt = {'telephone': 'Le gérant est sur son téléphone', 'tv': 'Le gérant regarde la télé',
                   'rangement': 'Le gérant range les rayons', 'service': 'Le gérant a le dos tourné'}.get(
                e, 'Le gérant ne te voit pas')
            col = color.hex('#7dffb0')
        if GS['susp'] > .02 and e not in ('appel', 'expulse', 'chasse'):
            import noms_jauges
            txt += '  ·  ' + noms_jauges.nom(noms_jauges.SOUPCONS, GS['susp'])
        G.UI.set_discret(txt, col, GS['susp'])
    else:
        G.UI.set_discret('', color.white, 0)


def attrape():
    GS['etat'] = 'appel'
    GS['appel_t'] = 1.8
    GS['susp'] = 1.0
    gerant_dit("AU VOLEUR ! J'appelle la police !", 3.5, '#ff6060')
    G.UI.gros('REPÉRÉ !', 'Le gérant appelle les flics... cours !', color.hex('#ff6b6b'), 3.0)
    G.secousse(.4)


def sortie_pak():
    """le joueur vient de sortir du magasin."""
    non_payes = [o for o in INV if o.p and not o.paye]
    if not non_payes:
        return
    t = tenu()
    vu = GS['voit'] or gerant_voit(G.joueur.x, G.joueur.z) or (G.gerant.etat == 'ok' and GS['etat'] == 'caisse'
                                                               and math.hypot(G.joueur.x - G.gerant.x,
                                                                              G.joueur.z - G.gerant.z) < 6)
    if vu and t in non_payes:
        attrape()
        return
    if vu:
        GS['susp'] = min(1.0, GS['susp'] + .6)
        if GS['susp'] >= 1.0:
            attrape()
            return
        gerant_dit("Hé ! T'as rien oublié de payer, toi ?", 3.0, '#ffd166')
        return
    total = sum(o.p.prix for o in non_payes)
    for o in non_payes:
        o.paye = True
        o.vole = True
    ETAT['vols'] += 1
    G.UI.notif('Vol réussi : %s de marchandise !' % BO_euros(total), color.hex('#ffd166'))
    G.complete('vol')


# ---------------------------------------------------------------------------
#  UNE FRAME
# ---------------------------------------------------------------------------
def maj(dt):
    for a in list(ETAT['anims']):
        a['t'] += dt
        o = a['o']
        k = min(1.0, a['t'] / a['dur'])
        m = G.joueur.rig.main_d
        b = Vec3(m[0], m[1], m[2])
        p = a['a'] + (b - a['a']) * k + Vec3(0, math.sin(k * math.pi) * .4, 0)
        o.ent.position = p
        o.ent.scale = .2 + .8 * min(1.0, k * 1.6) + math.sin(k * math.pi) * .25
        o.ent.rotation_y += dt * 720
        if k >= 1:
            ETAT['anims'].remove(a)
            o.ent.rotation = (0, 0, 0)
            if not ajouter(o):
                o.etat = 'sol'
                o.ent.scale = 1
                o.ent.position = Vec3(G.joueur.x, 0, G.joueur.z)
            else:
                G.son_bulle(p, 'Pop !', '#ffd166')
            r_ = a.get('rayon')
            if r_ is not None and ETAT['ouvert'] is r_ and G.UI.page == 'catalogue':
                ouvrir_rayon(r_)                          # le total « à payer » se met à jour, on continue
    for o in OBJETS:
        o.maj(dt)
    for pc in PIECES:
        pc.maj(dt)
    maj_gerant(dt)
    G.UI.set_argent(ETAT['argent'])
    G.UI.set_inventaire([o.info_hud() for o in INV], ETAT['sel'])


def pyramide_tombe(vx, vz):
    n = 0
    for o in OBJETS:
        if o.pyramide and o.etat == 'sol':
            o.pyramide = False
            o.lancer(o.ent.position + Vec3(0, .05, 0),
                     Vec3(vx * rng.uniform(.3, .9) + rng.uniform(-2, 2), rng.uniform(2, 5),
                          vz * rng.uniform(.3, .9) + rng.uniform(-2, 2)))
            n += 1
    if n:
        G.son_bulle(Vec3(*G.D.DATA['pyramide']) + Vec3(0, 1, 0), 'CRAAASH !', '#ffd166')
        attention(4.0, "MA PYRAMIDE ! T'es sérieux là ?!")
    return n
