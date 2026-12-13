# -*- coding: utf-8 -*-
"""
ROULAGE (v2) : le mini-jeu pour rouler ses joints et ses clopes, de A à Z, tout à la main.

On n'achète plus de joints tout faits : de la beuh ou du shit chez le dealer, des feuilles (avec leurs cartons),
du tabac à rouler et un grinder au Pakpak. Pour rouler il faut se poser (assis) tant qu'on n'a pas l'habitude.

Vue de près sur tes genoux, le plateau à rouler devant toi. La souris EST ta main droite :
- survoler un objet l'éclaire, affiche son nom et les touches possibles (jamais la recette) ;
- clic : prendre / poser. Poser SUR quelque chose = mettre dedans (la beuh dans le grinder, le tonc au bout...) ;
- glisser (clic maintenu) : déplacer n'importe quel objet, même déjà posé, la feuille comprise ;
- R maintenu : tourner / rouler (grinder, roulé, remonter, tortiller le bout) avec une jauge et sa zone verte ;
- Espace maintenu : l'action de base (pincer du tabac, effriter, casser la clope, plier le carton, mélanger, tasser, coller) ;
- clic droit : ouvrir / fermer, retourner la feuille, le feu du briquet (maintenu) ;
- T : la transition (au bon moment !) ; L : lécher la colle ; molette : la forme du tonc ; Échap : ranger.
AUCUNE étape n'est imposée : ordre libre, pas de tuto, on apprend en se plantant ou en demandant aux gens.
À la fin le joint est noté sur 20, critère par critère : mieux il est roulé, plus il tape quand on le fume.
"""
import math
import random

import numpy as np
from ursina import Entity, Text, Vec3, camera, color, destroy, mouse

import boissons as BO

G = None
rng = random.Random(4242)
O = Vec3(300.0, 0.0, -300.0)            # le plan de travail, loin de la ville (comme l'appart)
P = BO.Produit

# ---------------------------------------------------------------------------------------------- produits
BEUH = P('beuh', 'Beuh (1 g)', 'illicite', 10, 0.0, 10.0, 'pochon', '#6aa040', '#f4f2f8', '#3f6a22',
         "Un gramme d'herbe dans un pochon. Ça se roule, ça ne se fume pas tel quel.", [], special='beuh')
SHIT = P('shit', 'Shit (barrette)', 'illicite', 10, 0.0, 10.0, 'buvard', '#5a3a1e', '#3a2412', '#2a1a0c',
         "Une barrette marron qui sent le coffre de voiture. Ça s'effrite.", [], special='shit')
FEUILLES = P('feuilles', 'Feuilles slim + cartons', 'tabac', 32, 0.0, 1.5, 'boite_ciga', '#efe9dc', '#2f2f36',
             '#c9c6dc', "32 feuilles longues, et des cartons à déchirer pour faire le filtre.", [], special='feuilles')
GRINDER = P('grinder', 'Grinder', 'tabac', 1, 0.0, 4.0, 'gobelet', '#9a9aa6', '#5a5a66', '#c9c6dc',
            "Un petit moulin à herbe en métal. Les dents à l'intérieur, la poussière en bas.", [], special='grinder')
JOINT_M = P('joint_maison', 'Joint roulé main', 'illicite', 5, 0.0, 0.0, 'joint', '#f3efe4', '#c9b98a', '#7a6a4a',
            "Roulé par toi. Ça se voit, ou pas.", [], special='joint')
CLOPE_R = P('clope_roulee', 'Clope roulée', 'divers', 1, 0.0, 0.0, 'clope_neuve', '#f4efe0', '#c9a26a', '#4a4a4a',
            "Roulée main. Il faut du feu.", [], special='clope')
CLOPE_R.aura = .55
CLIPPER = P('clipper', 'Clipper', 'tabac', 1, 0.0, 2.5, 'briquet', '#2f7fd6', '#d0d2dc', '#1d1d24',
            "Le briquet des rouleurs. Un peu plus cher qu'un Bik, mais sa tige sert à tasser les joints.", [],
            special='briquet')
NOUVEAUX = [BEUH, SHIT, FEUILLES, GRINDER, JOINT_M, CLOPE_R, CLIPPER]
for _p in NOUVEAUX:
    if _p.key not in BO.PAR_KEY:
        BO.PRODUITS.append(_p)
        BO.PAR_KEY[_p.key] = _p
JOINT_M.puissance = 1
# le tabac à rouler du Pakpak sert maintenant au roulage (25 « pincées »)
if 'puebla' in BO.PAR_KEY:
    BO.PAR_KEY['puebla'].special = 'tabac_rouler'
    BO.PAR_KEY['puebla'].desc = "Tabac à rouler. Pour les joints, ou des clopes roulées. Il faut des feuilles."


# ---------------------------------------------------------------------------------------------- état
ETAT = dict(actif=False, root=None, t=0.0, lights=None, ui=None, skill_xp=0.0, roules=0, conseils=set(),
            assis=True, label=None, jauge=None, note_ui=None, verdict_t=0.0)
F = None                      # la feuille en cours
MAIN = dict(x=0.0, z=0.0, hx=0.0, hz=0.0, hy=.03, tient=None, survol=None, act=None, press=None, drag=None,
            dox=0.0, doz=0.0, feu=False)
OBJ = {}                      # objets du plan : nom -> dict(e, x, z, hx, hz, h, present, nom_aff)
GR = dict(ouvert=False, contenu=0.0, finesse=0.0, angle=0.0)
QTE = dict(actif=False, pos=0.0, sens=1.0, zone=(.45, .62))
LONG, LARG = .17, .068        # feuille slim (un peu plus grande que nature : on la voit bien)
FX0, FZ0 = 0.0, -.012         # repère du maillage de la feuille (ses enfants : tas, tonc, capuchon)
FX, FZ = FX0, FZ0             # là où la feuille est posée en ce moment (on peut la déplacer)
FY0 = .0058                   # le dessus du plateau : la feuille est posée là
YJ = FY0 + .0102              # l'axe du joint roulé (rayon du tube)
BORNES = (-.29, .29, -.175, .165)                  # là où on peut poser les objets (genoux + plateau)
BORNES_F = (-.17 + LONG / 2 + .004, .17 - LONG / 2 - .004, -.119 + LARG / 2 + .003, .109 - LARG / 2 - .003)
FORMES_TONC = ['spirale', 'w', 'm', 'accordeon', 's']
NOMS_TONC = dict(spirale='Spirale', w='W', m='M', accordeon='Accordéon', s='S')
# hitbox (demi-largeur x, demi-profondeur z) et hauteur de chaque objet ; noms affichés au survol
BOITES = dict(carnet=(.04, .025, .016, 'Feuilles à rouler'), carton=(.032, .014, .008, 'Cartons (pour faire le tonc)'),
              tabac=(.058, .04, .03, 'Tabac à rouler'), paquet=(.03, .046, .026, 'Paquet de clopes'),
              beuh=(.028, .033, .022, 'Beuh (pochon)'), shit=(.02, .012, .012, 'Shit (barrette)'),
              grinder=(.032, .032, .038, 'Grinder'),
              briquet=(.016, .036, .018, 'Briquet'), tonc_pose=(.018, .018, .016, 'Tonc (filtre en carton)'))
HOME = dict(carnet=(-.222, .118), carton=(-.222, .054), tabac=(.226, .114), paquet=(.222, .03), beuh=(-.1, .074),
            shit=(.1, .078), grinder=(.214, -.052), briquet=(-.218, -.02), tonc_pose=(.0, .078))
PHYSIQUES = ('grinder', 'briquet', 'shit', 'tonc_pose')     # ceux qu'on prend vraiment dans la main
EPAISSEUR_MAIN = .009                                      # les doigts survolent les choses à ~1 cm
CAM = (0.0, .55, -.352)                                    # la caméra (tes yeux), au-dessus de tes genoux
BOUCHE = (0.0, .282, -.236)                                  # bas de l'écran : la langue arrive d'en dessous
LANGUE_DIR = np.array((0.0, .53, .848))                    # la langue pointe vers le haut de l'écran                                # le joint, levé devant ta bouche pour lécher


def init(g):
    global G
    G = g


def actif():
    return ETAT['actif']


def niveau():
    """0 = jamais roulé ... 5 = rouleur de compétition."""
    return min(5, int(ETAT['skill_xp'] // 30))


def peut_rouler_debout():
    return niveau() >= 3


def _inv(key=None, special=None):
    for o in G.magasin.INV:
        if o.p is None:
            continue
        if (key and o.p.key == key) or (special and o.p.special == special):
            return o
    return None


def a_de_quoi_rouler():
    return _inv('feuilles') is not None and (
        _inv('beuh') or _inv('shit') or _inv(special='tabac_rouler') or _inv(special='paquet') or _inv('cigarette'))


def _nouvelle_feuille():
    return dict(posee=False, colle_haut=True, tabac=0.0, beuh=0.0, shit=0.0, finesse=0.0, mix=0.0, tonc=None,
                forme=0.0, roule_ok=None, transition=None, essais=0, remonte=0.0, mouille=None, colle=None,
                bout=None, tasse=0, dechiree=False, renverse=0.0, fini=False, phase='plat', c_anim=None,
                bouche=False, lisse_t=0.0, capuchon=0.0)


def _rang(i):
    try:
        return G.competences.rang(i)
    except Exception:
        return 0


def _bac():
    try:
        return G.soiree.IV.bac
    except Exception:
        return 0.0


def _dire_soi(txt, dur=1.5):
    try:
        G.joueur.dire(txt, dur)
    except Exception:
        pass


def _son(nom, vol=.6, rate=1.0):
    try:
        G.son.jouer(nom, None, vol, var=.1, rate=rate)
    except Exception:
        pass


# ---------------------------------------------------------------------------------------------- 3D : modèles réalistes
def _mb():
    import formes as F_
    return F_.MB()


def _ent(mb, nom, lum=False, parent=None):
    import rendu as RD
    e = Entity(parent=parent or ETAT['root'], shader=RD.LUMINEUX if lum else RD.MONDE)
    mb.node(nom).reparent_to(e)
    return e


def _m_plateau(W):
    """le plateau à rouler en métal sur tes genoux en jean, le banc dessous."""
    W.rbox((0, -.03, .0), (.66, .06, .44), .03, '#2f4a6e')                     # cuisses en jean
    for sx in (-1, 1):
        W.capsule((sx * .16, -.004, -.21), (sx * .16, -.004, .21), .0035, '#c99a4a', seg=4, rings=2)
    W.box((0, -.1, .0), (1.4, .06, .7), '#6a4a32')
    W.box((0, -.6, .0), (3.0, .02, 3.0), '#3a3a40')
    W.rbox((0, .002, -.005), (.35, .004, .23), .012, '#3a3f4c')                 # le plateau en métal laqué
    W.rbox((0, .0045, -.005), (.33, .001, .21), .01, '#2b2f3a')
    for (x, z, sx, sz) in ((0, .109, .35, .008), (0, -.119, .35, .008), (.171, -.005, .008, .23), (-.171, -.005, .008, .23)):
        W.rbox((x, .008, z), (sx, .012, sz), .003, '#585e6e')                  # rebords
    # le logo imprimé dans un coin : une feuille à 7 folioles, discrète
    for k in range(7):
        a = math.radians(-75 + k * 25)
        ln = .022 - abs(k - 3) * .004
        W.capsule((.135, .0052, -.088), (.135 + math.sin(a) * ln, .0052, -.088 + math.cos(a) * ln), .0024, '#3f6a4a',
                  seg=4, rings=2)


def _m_carnet():
    mb = _mb()
    mb.rbox((0, .006, 0), (.074, .012, .044), .003, '#1d1d22')                 # couverture noire
    for k in range(6):                                                          # feuilles qui dépassent
        mb.rbox((0, .0126 + k * .0002, .019 - k * .0015), (.07, .0004, .006), .0002, '#f4f1e8')
    mb.rbox((-.012, .0128, -.006), (.03, .0004, .012), .0003, '#e6e2d6')         # logo blanc
    mb.rbox((-.012, .0131, -.006), (.022, .0003, .004), .0002, '#1d1d22')
    mb.rbox((.022, .0128, -.008), (.018, .0004, .006), .0002, '#c9a227')        # « SLIM » doré
    return mb


def _m_carton():
    mb = _mb()
    for k in range(3):
        mb.rbox((0, .0018 + k * .0016, 0), (.06, .0014, .019), .0004, '#d8c9a8' if k % 2 else '#cdbb96')
    for k in range(7):                                                          # pointillés de découpe
        mb.rbox((-.024 + k * .008, .0062, 0), (.002, .0003, .018), .0001, '#a8946a')
    return mb


def _m_blague():
    mb = _mb()
    mb.rbox((0, .012, 0), (.112, .022, .078), .014, '#3f5a3a')                 # blague souple
    mb.rbox((0, .023, -.012), (.104, .006, .052), .008, '#4d6a46')             # rabat
    mb.rbox((0, .0265, -.012), (.06, .0006, .022), .0004, '#e8e0c8')           # étiquette
    mb.rbox((0, .0268, -.012), (.04, .0004, .006), .0002, '#8a2a2a')
    for k in range(9):                                                          # tabac qui dépasse
        mb.ell((-.035 + k * .009, .021, .027), (.007, .004, .006), '#8a5a2a' if k % 2 else '#6a4220', seg=6, rings=3)
    return mb


def _m_paquet():
    import formes as F_
    mb = _mb()
    mb.rbox((0, .011, 0), (.056, .022, .088), .003, '#4a412a')                 # paquet neutre
    mb.rbox((0, .0225, .016), (.052, .002, .05), .002, '#5a5038')
    mb.rbox((0, .023, -.03), (.05, .0006, .02), .0004, '#e2ddcf')              # avertissement
    for k in range(5):                                                          # filtres visibles (couvercle ouvert)
        mb.cyl((-.02 + k * .01, .018, .04), .0045, .01, '#e8a04a', seg=8)
        mb.disc((-.02 + k * .01, .0281, .04), .0045, '#f0c890', 8)
    mb.rbox((0, .03, .046), (.054, .02, .002), .002, '#4a412a', M=F_.rot_x(-25))  # couvercle relevé
    return mb


def _m_pochon():
    mb = _mb()
    mb.rbox((0, .007, 0), (.052, .014, .064), .006, '#eef2f8')                 # sachet transparent (blanchâtre)
    mb.rbox((0, .0145, .029), (.054, .004, .004), .002, '#d6262f')             # zip
    rr = random.Random(5)
    for k in range(5):                                                          # têtes vertes avec poils orange
        x, z = -.016 + k * .008, -.012 + (k % 2) * .014
        mb.ell((x, .011, z), (.009, .007, .011), '#5f9a3a', seg=8, rings=5)
        mb.ell((x + .003, .015, z + .002), .003, '#7ab84a', seg=5, rings=3)
        for _ in range(3):
            mb.ell((x + rr.uniform(-.006, .006), .016, z + rr.uniform(-.006, .006)), .0014, '#e08a2a', seg=4, rings=2)
    return mb


def _m_shit():
    mb = _mb()
    mb.rbox((0, .005, 0), (.036, .01, .017), .003, '#5a3a1e')                  # barrette
    mb.rbox((.003, .0103, .001), (.02, .0005, .008), .0003, '#6e4a28')         # tampon
    mb.rbox((-.009, .0055, 0), (.022, .0115, .0185), .003, '#e8eef4')          # cellophane à moitié enlevé
    return mb


def _m_grinder_bas():
    import formes as F_
    mb = _mb()
    mb.cyl((0, 0, 0), .03, .022, '#9a9aa8', seg=24)
    for k in range(24):                                                         # moletage
        a = 2 * math.pi * k / 24
        mb.box((math.cos(a) * .0302, .011, math.sin(a) * .0302), (.002, .018, .002), '#7a7a88')
    mb.disc((0, .0222, 0), .027, '#6a6a76', 20)
    for k in range(10):                                                         # dents
        a = 2 * math.pi * k / 10
        mb.cone((math.cos(a) * .016, .022, math.sin(a) * .016), .003, .006, '#c9c6dc', seg=4)
    return mb


def _m_grinder_haut():
    mb = _mb()
    mb.cyl((0, 0, 0), .0305, .013, '#b4b4c2', seg=24)
    for k in range(24):
        a = 2 * math.pi * k / 24
        mb.box((math.cos(a) * .0307, .0065, math.sin(a) * .0307), (.002, .01, .002), '#8e8e9c')
    mb.disc((0, .0132, 0), .02, '#c9c6dc', 18)
    mb.disc((0, .0134, 0), .009, '#3fa77a', 14)                                 # logo feuille
    return mb


def _m_briquet():
    mb = _mb()
    mb.rbox((0, .0075, .004), (.024, .015, .056), .006, '#d9433b')              # corps type Bic
    mb.rbox((0, .0075, -.027), (.022, .014, .012), .002, '#c9c6dc')             # capot métal
    mb.cyl((0, .0075, -.031), .0045, .007, '#4a4a56', M=_rot('z', 90), seg=10)  # molette
    mb.rbox((0, .0155, -.022), (.012, .002, .007), .001, '#2a2a33')             # levier
    return mb


def _m_clipper():
    """le Clipper : corps arrondi, capot métal, et la tige de la pierre qui sert à tasser."""
    mb = _mb()
    mb.rbox((0, .0078, .004), (.025, .0156, .056), .0095, '#2f7fd6')
    mb.rbox((0, .0078, .004), (.0255, .006, .05), .002, '#4a94e6')
    mb.rbox((0, .0078, -.027), (.023, .0148, .012), .004, '#d0d2dc')
    mb.cyl((0, .0078, -.031), .0047, .007, '#3a3a46', M=_rot('z', 90), seg=10)
    mb.cyl((0, .0078, -.036), .0026, .005, '#9a9aa6', M=_rot('x', 90), seg=8)          # la tige (le tasseur)
    mb.rbox((0, .0165, -.021), (.011, .002, .007), .001, '#1d1d24')
    return mb


LF = .2                       # longueur de l'avant-bras des mains vues de près (le coude est en 0)
CONTACT = (LF + .118, -.024)  # le point de la main qui touche les choses (bout des doigts / pince), repère local (y, z)


def _m_main_fp(L, pose, droite):
    """une vraie main vue de près : avant-bras (manche), paume, 4 doigts en 3 phalanges, pouce.
    Repère : coude en 0, avant-bras vers +y, paume tournée vers -z (vers le bas), pouce du côté +x (main droite)."""
    import formes as F_
    mb = _mb()
    P = L['peau']
    Pd = F_.dark(P, .86)
    manche = L['haut'] if L.get('tenue') != 'gilet' else L.get('second', L['haut'])
    longues = L.get('manches') == 'longues' or L.get('tenue') in ('manteau', 'sweat', 'costume', 'cuir', 'cardigan',
                                                                  'jogging', 'carreaux')
    sx = 1.0 if droite else -1.0
    # avant-bras
    mb.cyl((0, 0, 0), .036, LF, P, seg=12, top=False, r2=.026)
    if longues:                                      # manche retroussée
        mb.cyl((0, 0, 0), .045, LF * .5, manche, seg=12, top=False, r2=.042)
        mb.torus((0, LF * .5, 0), .041, .009, F_.dark(manche, .82), seg=12, sides=5)
    mb.ell((0, LF + .004, 0), (.03, .022, .02), P, seg=10, rings=6)                       # poignet
    # paume (plate, un peu bombée sur le dessus)
    mb.rbox((sx * .002, LF + .048, 0), (.08, .086, .026), .012, P)
    mb.ell((sx * .002, LF + .05, .006), (.036, .04, .012), P, seg=10, rings=5)
    mb.ell((sx * .03, LF + .03, -.008), (.016, .026, .012), P, seg=8, rings=5)            # éminence du pouce
    # doigts : index côté pouce
    courbes = dict(ouverte=((14, 14, 10),) * 4,
                   pince=((38, 48, 30), (62, 72, 50), (78, 84, 58), (84, 86, 60)),
                   prise=((58, 72, 48), (62, 74, 50), (66, 76, 52), (70, 78, 54)),
                   pointe=((6, 6, 4), (70, 80, 56), (78, 84, 58), (84, 86, 60)))[pose]
    longs = (1.0, 1.08, 1.0, .8)
    xs = (.028, .0095, -.0095, -.027)
    bout_index = None
    for k in range(4):
        x = sx * xs[k]
        y, z = LF + .09, .0
        a = 0.0
        r = .0088 - k * .0006 if k < 3 else .0074
        pts = [(y, z)]
        for j, ln in enumerate((.043, .027, .022)):
            a += math.radians(courbes[k][j])
            y += math.cos(a) * ln * longs[k]
            z -= math.sin(a) * ln * longs[k]
            pts.append((y, z))
        for (y0, z0), (y1, z1) in zip(pts[:-1], pts[1:]):
            mb.capsule((x, y0, z0), (x, y1, z1), r, P, seg=8, rings=3)
        mb.ell((x, pts[1][0], pts[1][1] + .002), (r * 1.05, r * .9, r * .9), Pd, seg=6, rings=3)  # jointure
        mb.ell((x, pts[-1][0] - .003, pts[-1][1] + r * .55), (r * .75, .006, r * .3), F_.mix(P, '#ffffff', .35),
               seg=6, rings=3)                                                                      # ongle
        if k == 0:
            bout_index = (x, pts[-1][0], pts[-1][1])
    # pouce
    b0 = (sx * .036, LF + .022, -.01)
    if pose == 'pince':
        tip = (bout_index[0] - sx * .004, bout_index[1] - .002, bout_index[2] - .004)
        mid = (sx * .05, (b0[1] + tip[1]) / 2, (b0[2] + tip[2]) / 2 - .006)
    elif pose == 'prise':
        tip = (sx * .012, LF + .1, -.04)
        mid = (sx * .046, LF + .06, -.03)
    else:
        tip = (sx * .06, LF + .085, -.02)
        mid = (sx * .052, LF + .052, -.016)
    mb.capsule(b0, mid, .0115, P, seg=8, rings=3)
    mb.capsule(mid, tip, .0098, P, seg=8, rings=3)
    mb.ell(mid, .0112, Pd, seg=6, rings=3)
    return mb


def _m_braise():
    mb = _mb()
    mb.ell((0, 0, 0), (.0045, .0058, .0058), '#ff6a1a', seg=10, rings=5)
    mb.ell((-.0012, 0, 0), (.003, .004, .004), '#ffd04a', seg=8, rings=4)
    return mb


def _m_repere():
    """le petit cercle lumineux qui montre où on peut poser (les bouts de la feuille)."""
    mb = _mb()
    mb.torus((0, 0, 0), .014, .0012, '#9fffc8', seg=20, sides=4)
    return mb


def _m_moulu(fin):
    """ce qu'il y a dans le grinder ouvert : des têtes entières, ou de la beuh bien moulue."""
    mb = _mb()
    r = random.Random(11 if fin else 12)
    if fin:
        for k in range(120):
            a, d = r.uniform(0, 6.283), .024 * math.sqrt(r.random())
            mb.box((math.cos(a) * d, .0225 + r.random() * .003, math.sin(a) * d), (.0024, .0016, .002),
                   '#6aa040' if k % 3 else '#4f8030')
    else:
        for k in range(5):
            a = k * 1.3
            mb.ell((math.cos(a) * .011, .027, math.sin(a) * .011), (.008, .006, .009), '#5f9a3a', seg=7, rings=4)
            mb.ell((math.cos(a) * .011 + .002, .032, math.sin(a) * .011), .0014, '#e08a2a', seg=4, rings=2)
    return mb


def _rot(axe, d):
    import formes as F_
    return {'x': F_.rot_x, 'y': F_.rot_y, 'z': F_.rot_z}[axe](d)


def _m_flamme():
    mb = _mb()
    mb.ell((0, .013, 0), (.0055, .015, .0055), '#ffb03a', seg=8, rings=5)
    mb.ell((0, .009, 0), (.003, .008, .003), '#fff2b0', seg=6, rings=4)
    mb.ell((0, .006, 0), (.002, .003, .002), '#6ab0ff', seg=6, rings=3)
    return mb


def _m_tonc(forme):
    """le filtre en carton roulé, vu de bout : on reconnaît la forme (spirale, W, M...)."""
    mb = _mb()
    r = .0078
    c, cd = '#dccdaa', '#8a765a'
    mb.cyl((0, 0, -.011), r, .022, c, M=_rot('x', 90), seg=16, top=False)
    mb.disc((0, 0, .0112), r, '#e8dcc0', 16, M=_rot('x', 90))
    if forme == 'spirale':
        for a in range(3):
            mb.torus((0, 0, .0114), r * (.25 + a * .25), .0007, cd, M=_rot('x', 90), seg=14, sides=3)
    else:
        pts = {'w': [(-.6, .4), (-.3, -.4), (0, .3), (.3, -.4), (.6, .4)], 'm': [(-.6, -.4), (-.3, .4), (0, -.2), (.3, .4), (.6, -.4)],
               's': [(-.5, .3), (0, .1), (0, -.1), (.5, -.3)],
               'accordeon': [(-.65, .35), (-.45, -.35), (-.2, .35), (0, -.35), (.2, .35), (.45, -.35), (.65, .35)]}[forme]
        for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
            mb.capsule((x0 * r, y0 * r, .0114), (x1 * r, y1 * r, .0114), .0007, cd, seg=4, rings=2)
        mb.torus((0, 0, .0114), r * .92, .0007, cd, M=_rot('x', 90), seg=14, sides=3)
    return mb


def _m_capuchon():
    mb = _mb()
    mb.cone((0, 0, 0), .009, .016, '#f2efe6', M=_rot('z', -90), seg=12)
    for k in range(3):
        mb.capsule((.003 + k * .004, .004 - k * .001, 0), (.004 + k * .004, -.004 + k * .001, 0), .0006, '#d8d2c0', seg=4, rings=2)
    return mb


def _m_langue():
    """la langue : longue, plate, la pointe vers +z (vers le joint), le sillon au milieu."""
    mb = _mb()
    mb.ell((0, 0, -.012), (.017, .006, .03), '#c9606c', seg=12, rings=6)
    mb.ell((0, .001, .012), (.013, .0045, .016), '#d9707a', seg=10, rings=5)
    mb.ell((0, .0042, -.004), (.0018, .0012, .026), '#b04f5c', seg=6, rings=3)
    mb.ell((-.006, .003, -.002), (.004, .002, .012), '#e88a92', seg=6, rings=3)
    return mb


# ---------------------------------------------------------------------------------------------- la feuille
class _Feuille:
    """la feuille à rouler : une grille qui se courbe (plat -> gouttière -> tube)."""
    NX, NY = 22, 10

    def __init__(self, parent):
        from panda3d.core import (GeomVertexFormat, GeomVertexArrayFormat, GeomVertexData, GeomTriangles, Geom,
                                  GeomNode, InternalName)
        import rendu as RD
        af = GeomVertexArrayFormat()                    # tout en float32 : on écrit le maillage d'un coup (numpy)
        af.add_column(InternalName.get_vertex(), 3, Geom.NT_float32, Geom.C_point)
        af.add_column(InternalName.get_normal(), 3, Geom.NT_float32, Geom.C_normal)
        af.add_column(InternalName.get_color(), 4, Geom.NT_float32, Geom.C_color)
        fmt = GeomVertexFormat.register_format(GeomVertexFormat(af))
        self.vdata = GeomVertexData('feuille', fmt, Geom.UH_dynamic)
        n = self.NX * self.NY * 2
        self.vdata.set_num_rows(n)
        tri = GeomTriangles(Geom.UH_static)
        for face in range(2):
            base = face * self.NX * self.NY
            for i in range(self.NX - 1):
                for j in range(self.NY - 1):
                    a = base + i * self.NY + j
                    b, c_, d = a + self.NY, a + 1, a + self.NY + 1
                    if face == 0:
                        tri.add_vertices(a, b, d)
                        tri.add_vertices(a, d, c_)
                    else:
                        tri.add_vertices(a, d, b)
                        tri.add_vertices(a, c_, d)
        g = Geom(self.vdata)
        g.add_primitive(tri)
        gn = GeomNode('feuille')
        gn.add_geom(g)
        self.e = Entity(parent=parent, shader=RD.MONDE)
        self.np = self.e.attach_new_node(gn)
        self.np.set_two_sided(True)
        self.u = np.linspace(-LONG / 2, LONG / 2, self.NX)
        self.v = np.linspace(0, LARG, self.NY)
        self.e.enabled = False
        self.ecrire(0.0, True)

    def ecrire(self, c, colle_haut, mouille=None):
        """c : 0 (plate) .. 1 (tube fermé). La colle est la bande du bord du haut (v = LARG)."""
        U, V = np.meshgrid(self.u, self.v, indexing='ij')
        R = .0095
        th_max = c * (2 * math.pi * 1.06)
        if th_max < 1e-3:
            X, Y, Z = U, np.zeros_like(U), V - LARG / 2
            NX_, NY_, NZ_ = 0 * U, np.ones_like(U), 0 * U
        else:
            Rc = max(R, LARG / th_max)
            th = (V / LARG) * th_max
            X = U
            Z = Rc * np.sin(th) - LARG / 2 * (1 - c)
            Y = Rc * (1 - np.cos(th))
            NX_, NY_, NZ_ = 0 * U, np.cos(th), -np.sin(th)
        # couleur : papier blanc cassé, bande de colle plus mate, un peu de transparence visuelle (gris)
        col = np.zeros(U.shape + (4,))
        col[..., :3] = (.95, .93, .88)
        bande = V > LARG * .86
        col[bande, :3] = (.86, .83, .74) if colle_haut else (.92, .9, .85)
        if mouille is not None:                        # la colle léchée : plus sombre, brillante ; trop = détrempée
            for i in range(self.NX):
                m = mouille[i]
                if m <= .05:
                    continue
                k = min(1.0, m)
                tgt = np.array((.7, .66, .55)) if m <= 1.8 else np.array((.62, .62, .6))
                col[i, bande[i], :3] = col[i, bande[i], :3] * (1 - k) + tgt * k
        col[..., 3] = 1.0
        if c > .5:
            # un vrai joint : un cône (étroit côté tonc, large côté bout), avec de petits plis de papier
            k = (c - .5) / .5
            bt = -1
            try:
                if F is not None and F.get('tonc') is not None:
                    bt = F['tonc']['bout']
            except Exception:
                pass
            sn = (U / (LONG / 2)) * (-bt)                     # +1 au bout ouvert, -1 côté tonc
            tap = 1 + k * (.15 * sn - .06 + .022 * np.sin(U * 140.0 + V * 30.0))
            Rc2 = max(R, LARG / max(1e-3, th_max))
            yc, zc = Rc2, -LARG / 2 * (1 - c)
            Y = yc + (Y - yc) * tap
            Z = zc + (Z - zc) * tap
            Y = Y + (tap - 1) * yc                            # posé sur le plateau, pas enfoncé dedans
        N = np.stack((NX_, NY_, NZ_), -1)
        Pp = np.stack((X + FX0, Y + FY0 + .0004, Z + FZ0), -1)
        blocs = []
        for sgn in (1.0, -1.0):                         # face du dessus (intérieur du tube) / dessous (extérieur)
            blocs.append(np.concatenate((Pp + N * (.00022 * sgn), N * sgn, col), -1).reshape(-1, 10))
        data = np.ascontiguousarray(np.concatenate(blocs), dtype=np.float32)
        self.vdata.modify_array(0).modify_handle().copy_data_from(data.tobytes())



# ---------------------------------------------------------------------------------------------- construction
def _construire():
    import rendu as RD
    root = ETAT['root'] = Entity(position=O)
    W = _mb()
    _m_plateau(W)
    e = Entity(parent=root, shader=RD.MONDE)
    W.node('plan_roulage').reparent_to(e)
    mods = dict(carnet=_m_carnet(), carton=_m_carton(), tabac=_m_blague(), paquet=_m_paquet(), beuh=_m_pochon(),
                shit=_m_shit(), grinder=_m_grinder_bas(), briquet=_m_briquet(), tonc_pose=_m_tonc('w'))
    for nom, mb in mods.items():
        hx, hz, h, aff = BOITES[nom]
        OBJ[nom] = dict(e=_ent(mb, nom), x=0.0, z=0.0, hx=hx, hz=hz, h=h, present=False, nom_aff=aff, y=0.0)
    ETAT['grinder_haut'] = _ent(_m_grinder_haut(), 'grinder_haut')
    ETAT['moulu'] = [_ent(_m_moulu(False), 'tetes', parent=OBJ['grinder']['e']),
                     _ent(_m_moulu(True), 'moulu', parent=OBJ['grinder']['e'])]
    for e_ in ETAT['moulu']:
        e_.enabled = False
    ETAT['clipper_e'] = _ent(_m_clipper(), 'clipper')
    ETAT['clipper_e'].enabled = False
    ETAT['bic_e'] = OBJ['briquet']['e']
    ETAT['briquet_g'] = _ent(_m_briquet(), 'briquet_g')
    ETAT['briquet_g'].enabled = False
    ETAT['braise'] = _ent(_m_braise(), 'braise', lum=True)
    ETAT['braise'].enabled = False
    ETAT['reperes'] = [_ent(_m_repere(), 'repere%d' % k, lum=True) for k in range(2)]
    for e_ in ETAT['reperes']:
        e_.enabled = False
    ETAT['mains'] = {}
    try:
        Lk = G.joueur.L
    except Exception:
        import persos as PS
        Lk = PS.look(random.Random(1))
    for dr in (True, False):
        for pose in ('ouverte', 'pince', 'prise', 'pointe'):
            e_ = _ent(_m_main_fp(Lk, pose, dr), 'main_%s_%d' % (pose, dr))
            e_.enabled = False
            ETAT['mains'][(dr, pose)] = e_
    ETAT['flamme'] = _ent(_m_flamme(), 'flamme', lum=True)
    ETAT['flamme'].enabled = False
    ETAT['langue'] = _ent(_m_langue(), 'langue')
    ETAT['langue'].enabled = False
    ETAT['feuille'] = _Feuille(root)
    ETAT['capuchon'] = _ent(_m_capuchon(), 'capuchon', parent=ETAT['feuille'].e)
    ETAT['capuchon'].enabled = False
    ETAT['miettes'] = []
    ETAT['tas_e'] = []
    if ETAT['lights'] is None:
        try:
            ETAT['lights'] = RD.lumieres_atelier()          # partagées avec le mini-jeu de la trace
        except Exception:
            ETAT['lights'] = []
    _lumieres()


def _lumieres():
    import rendu as RD
    try:
        if ETAT['lights']:
            RD.set_light(ETAT['lights'][0], (O.x - .3, O.y + .9, O.z + .5), (1.0, .88, .7), 2.8, 1.4)
            RD.set_light(ETAT['lights'][1], (O.x + .5, O.y + .5, O.z - .2), (.55, .65, .9), 2.0, .55)
    except Exception:
        pass


def _poser(nom, x, z):
    o = OBJ[nom]
    o['x'], o['z'] = x, z
    o['e'].position = Vec3(x, o['y'], z)
    if nom == 'grinder':
        _maj_grinder_haut()


# ---------------------------------------------------------------------------------------------- entrer / sortir
def entrer():
    """« Rouler » : on se penche sur ses genoux. Refuse debout tant qu'on n'a pas l'habitude."""
    global F
    j = G.joueur
    assis = bool(G.JS.get('sitting')) or getattr(j, 'assis', False)
    if not assis and not peut_rouler_debout():
        j.dire(rng.choice(["Faut que je me pose pour rouler, là je vais tout faire tomber.",
                           "Debout ? Avec mes mains ? Non. Un banc, vite.",
                           "Je roule assis, moi. Comme les grands. Enfin, comme les débutants."]), 2.6)
        return False
    if ETAT['root'] is None:
        _construire()
    _lumieres()
    ETAT['root'].enabled = True
    ETAT['actif'] = True
    ETAT['assis'] = assis
    global FX, FZ
    FX, FZ = FX0, FZ0
    F = _nouvelle_feuille()
    # Bic ou Clipper ? (le Clipper sert aussi à tasser)
    clip = any(o.p is not None and o.p.key == 'clipper' for o in G.magasin.INV)
    ETAT['clipper'] = clip
    ETAT['bic_e'].enabled = ETAT['clipper_e'].enabled = False
    OBJ['briquet']['e'] = ETAT['clipper_e'] if clip else ETAT['bic_e']
    OBJ['briquet']['nom_aff'] = 'Clipper (briquet + tige pour tasser)' if clip else 'Briquet'
    pres = dict(carnet=_inv('feuilles') is not None, carton=_inv('feuilles') is not None,
                tabac=_inv(special='tabac_rouler') is not None,
                paquet=(_inv(special='paquet') is not None or _inv('cigarette') is not None),
                beuh=_inv('beuh') is not None, shit=_inv('shit') is not None, grinder=_inv('grinder') is not None,
                briquet=G.magasin.a_briquet(), tonc_pose=False)
    for nom, o in OBJ.items():
        o['present'] = pres[nom]
        o['e'].enabled = o['present']
        o['y'] = 0.0
        _poser(nom, *HOME[nom])
    GR.update(ouvert=False, contenu=0.0, finesse=0.0, angle=0.0, anim=0.0, bump=0.0)
    MAIN.update(tient=None, survol=None, act=None, press=None, drag=None, feu=False)
    for k in ('fin', 'dip', 'verse', 'vert'):
        ETAT[k] = None
    ETAT.update(pouces_t=0.0, presse_t=0.0, allume=0.0, flip_a=0.0, verser_t=0.0, chauffe_shit=0.0, tonc_table={},
                tonc_glisse=0.0)
    ETAT['braise'].enabled = False
    ETAT['flamme'].enabled = False
    ETAT['briquet_g'].enabled = False
    ETAT['feuille'].e.position = Vec3(0, 0, 0)
    ETAT['feuille'].e.rotation = Vec3(0, 0, 0)
    if ETAT['note_ui'] is not None:
        destroy(ETAT['note_ui'])
        ETAT['note_ui'] = None
    QTE['actif'] = False
    ETAT['feuille'].e.enabled = False
    ETAT['capuchon'].enabled = False
    ETAT['md_l'] = ETAT['mg_l'] = None
    ETAT['vert_u'] = 0.0
    QTE['actif'] = False
    _vider_tas()
    _maj_tonc_visuel()
    _maj_grinder_haut()
    mouse.locked = False
    mouse.visible = False
    j.geste, j.gt, j.geste_dur = 'roule', 0.0, 9999.0
    G.UI.hud(False)
    _ui(True)
    return True


def sortir(range_tout=True):
    """Échap : on range. Ce qui n'est pas fini part à la poubelle (une partie revient dans les sachets)."""
    j = G.joueur
    t = MAIN.get('tient')
    b_ = _inv('beuh')
    if b_ is not None:                                 # rien ne se perd : la tête en main, la beuh du grinder
        b_.cl += GR.get('contenu', 0.0) + (t['q'] if t is not None and t['quoi'] in ('tete', 'tete_v') else 0.0)
    GR['contenu'] = 0.0
    if t is not None and t['quoi'] == 'clope' and t.get('reste', 0) > 1.9:
        pq = _inv(special='paquet')
        if pq is not None:
            pq.cl += 1
    MAIN['tient'] = None
    MAIN['drag'] = MAIN['press'] = None
    if F is not None and range_tout and not F.get('fini'):
        if F['posee'] and (F['tabac'] + F['beuh'] + F['shit']) > 0:
            _dire_soi(rng.choice(["*range tout en vrac*", "Bon. On verra plus tard.", "*souffle sur les miettes*"]), 1.8)
            _rendre(.6)
    ETAT['actif'] = False
    if ETAT['root'] is not None:
        ETAT['root'].enabled = False
    mouse.visible = True
    if not G.TEST_MODE:
        mouse.locked = True
    if 'near0' in ETAT:
        camera.clip_plane_near = ETAT.pop('near0')
    if j.geste == 'roule':
        j.geste, j.geste_dur = None, 0.0
    G.UI.hud(True)
    _ui(False)


def _rendre(k):
    for key, champ in (('beuh', 'beuh'), ('shit', 'shit')):
        o = _inv(key)
        if o is not None and F[champ] > 0:
            o.cl = min(o.p.cl, o.cl + F[champ] * k)
    t = _inv(special='tabac_rouler')
    if t is not None and F['tabac'] > 0:
        t.cl = min(t.p.cl, t.cl + F['tabac'] * k)


# ---------------------------------------------------------------------------------------------- interface (nom, touches, jauge)
def _ui(on):
    from ursina import Entity as E_
    if ETAT['ui'] is None:
        ETAT['ui'] = Text("Clic : prendre / poser (sur un objet = mettre dedans)   ·   Glisser : déplacer   ·   "
                          "Clic droit : ouvrir / retourner / feu\nR maintenu : tourner / rouler   ·   Espace maintenu : faire"
                          "   ·   T : transition   ·   L : lécher   ·   Échap : ranger", parent=camera.ui, origin=(0, 0),
                          position=(0, -.455), scale=.68, color=color.rgba(1, 1, 1, .62))
        b_ = ETAT['bulle'] = E_(parent=camera.ui, z=-.2)
        b_.fond = E_(parent=b_, model='quad', color=color.rgba(.06, .06, .09, .86), z=.01)
        b_.bord = E_(parent=b_, model='quad', color=color.rgba(1, .82, .35, .95), z=.005)
        b_.pointe = E_(parent=b_, model='circle', color=color.rgba(.06, .06, .09, .86), rotation_z=180, scale=.022, z=.01)
        ETAT['label'] = Text('', parent=b_, origin=(0, 0), scale=1.05, color=color.white)
        ETAT['hint'] = Text('', parent=b_, origin=(0, .5), scale=.74, color=color.rgba(1, .93, .7, 1))
        j = ETAT['jauge'] = E_(parent=camera.ui, position=(0, -.36))
        E_(parent=j, model='quad', scale=(.42, .032), color=color.rgba(0, 0, 0, .65))
        j.zone = E_(parent=j, model='quad', scale=(.1, .032), color=color.rgba(.3, .9, .45, .55), z=-.01)
        j.fill = E_(parent=j, model='quad', scale=(.0, .022), origin=(-.5, 0), x=-.21, color=color.rgba(1, .85, .4, .95), z=-.02)
        j.txt = Text('', parent=j, origin=(0, -.5), y=.026, scale=.8, color=color.white)
        ETAT['verdict'] = Text('', parent=camera.ui, origin=(0, 0), position=(0, -.29), scale=1.3, color=color.white)
    for k in ('ui', 'bulle', 'jauge', 'verdict'):
        ETAT[k].enabled = on
    if not on and ETAT['note_ui'] is not None:
        ETAT['note_ui'].enabled = False


def _zone(zone):
    """la compétence « Doigts d'or » élargit les zones vertes (10 % par rang)."""
    r = _rang('doigts_or')
    if not r:
        return zone
    a, b = zone
    m = (b - a) * .05 * r
    return (a - m, b + m)


def _jauge(titre, v, zone, vmax=1.3):
    """une jauge visible pendant l'action : on relâche quand le curseur est dans la zone verte."""
    if not titre.startswith('Transition'):
        zone = _zone(zone)
    j = ETAT['jauge']
    j.enabled = True
    haut = F is not None and F.get('bouche')           # joint à la bouche (en bas de l'écran) : la jauge passe en haut
    j.y = .3 if haut else -.36
    ETAT['verdict'].y = .37 if haut else -.29
    a, b = zone
    j.zone.scale_x = .42 * (b - a) / vmax
    j.zone.x = -.21 + .42 * (a + b) / 2 / vmax
    j.fill.scale_x = .42 * max(0.0, min(v, vmax)) / vmax
    j.fill.color = color.rgba(.4, 1, .55, .95) if a <= v <= b else (color.rgba(1, .85, .4, .95) if v < a else color.rgba(1, .4, .35, .95))
    j.txt.text = titre
    ETAT['jauge_t'] = .25


def _verdict(txt, col='#ffffff'):
    ETAT['verdict'].text = txt
    ETAT['verdict'].color = color.hex(col)
    ETAT['verdict_t'] = 1.6


def _juger(v, zone, noms=("Pas assez", "Parfait !", "Trop")):
    a, b = _zone(zone)
    if v < a:
        _verdict(noms[0], '#ffd166')
        return 1.0 - (a - v) / max(a, 1e-6)
    if v > b:
        _verdict(noms[2], '#ff7b6b')
        return max(0.0, 1.0 - (v - b) / max(.3, b))
    _verdict(noms[1], '#7dffb0')
    return 1.0


# ---------------------------------------------------------------------------------------------- caméra / souris
def camera_roulage(dt):
    ETAT['t'] += dt
    bouche = F is not None and F.get('bouche')
    cr = 58
    G.cam_pivot.position = Vec3(O.x, O.y + CAM[1], O.z + CAM[2])
    G.cam_pivot.rotation = (cr, 0, 0)
    camera.position = (0, 0, 0)
    camera.rotation = (0, 0, 0)
    camera.fov = 56
    if camera.clip_plane_near != .02:
        ETAT.setdefault('near0', camera.clip_plane_near)
        camera.clip_plane_near = .02
    try:
        G.RD.set_cam(camera.world_position)
    except Exception:
        pass


def _souris_plan(h=0.0):
    from panda3d.core import Point2, Point3
    from ursina import window, scene
    lens = camera.lens
    nx = mouse.x / (window.aspect_ratio * .5)
    ny = mouse.y / .5
    pn, pf = Point3(), Point3()
    if not lens.extrude(Point2(nx, ny), pn, pf):
        return None
    a = scene.get_relative_point(camera, pn)
    b = scene.get_relative_point(camera, pf)
    dy = b.y - a.y
    if abs(dy) < 1e-6:
        return None
    k = (O.y + h - a.y) / dy
    return (a.x + (b.x - a.x) * k - O.x, a.z + (b.z - a.z) * k - O.z)


def _ecran(x, y, z):
    """position à l'écran (repère camera.ui) d'un point du plan."""
    from panda3d.core import Point3, Point2
    from ursina import window, scene
    p = camera.get_relative_point(scene, Point3(O.x + x, O.y + y, O.z + z))
    p2 = Point2()
    if not camera.lens.project(p, p2):
        return None
    return (p2.x * window.aspect_ratio * .5, p2.y * .5)


# ---------------------------------------------------------------------------------------------- survol (hitbox généreuses)
def _cibles():
    """tout ce qu'on peut viser : objets posés, la feuille, ses deux bouts."""
    out = []
    t = MAIN['tient']
    for nom, o in OBJ.items():
        if not o['present'] or not o['e'].enabled or (t is not None and t.get('obj') == nom):
            continue
        out.append((nom, o['x'], o['z'], o['hx'], o['hz']))
    if F['posee'] and not F['dechiree'] and not F['bouche'] and ETAT.get('fin') is None:
        out.append(('feuille', FX, FZ, LONG / 2, LARG / 2 + .004))
        if F['colle'] is not None:
            out.append(('bout', FX + _bout_libre() * LONG / 2, FZ, .022, .022))
        elif F['tonc'] is None and F['transition'] is None and t is not None and t['quoi'] == 'tonc':
            out.append(('bout_g', FX - LONG / 2, FZ, .026, .03))
            out.append(('bout_d', FX + LONG / 2, FZ, .026, .03))
    return out


def _survol(x, z):
    """l'objet visé : celui dont la hitbox (agrandie) contient la main ; s'il y en a plusieurs, le plus proche.
    Les bouts de la feuille passent avant la feuille (petites cibles)."""
    best, bd = None, 9.0
    marge = .022
    for nom, cx, cz, hx, hz in _cibles():
        dx = max(0.0, abs(x - cx) - hx)
        dz = max(0.0, abs(z - cz) - hz)
        d = math.hypot(dx, dz)
        if d <= marge:
            prio = d + (0.0 if nom.startswith('bout') else .004) + math.hypot(x - cx, z - cz) * .02
            if prio < bd:
                best, bd = nom, prio
    return best


def _bout_libre():
    """le bout sans tonc (où on allume, où on fait le capuchon)."""
    return -F['tonc']['bout'] if F['tonc'] is not None else 1



# ---------------------------------------------------------------------------------------------- boucle
def maj(dt):
    if not ETAT['actif']:
        return
    pt = ETAT.get('souris_test') or _souris_plan(.03)   # (tests : souris simulée)
    if pt is None:
        return
    b = _bac()
    k = b * .004 + (0.0 if ETAT['assis'] else .0022) + max(0, 2 - niveau()) * .0004
    t = ETAT['t']
    x = pt[0] + (math.sin(t * 13.1) * .6 + math.sin(t * 7.3 + 1) * .4) * k
    z = pt[1] + (math.sin(t * 11.7 + 2) * .6 + math.sin(t * 5.9) * .4) * k
    MAIN['x'], MAIN['z'] = max(-.3, min(.3, x)), max(-.2, min(.2, z))
    if ETAT.get('fin') is None and ETAT['note_ui'] is None:
        occupe = F['bouche'] or MAIN['drag'] is not None or ETAT.get('verse') is not None
        MAIN['survol'] = None if occupe else _survol(MAIN['x'], MAIN['z'])
        _glisser(dt)
        from ursina import held_keys
        hk = ETAT.get('touches_test') or {}
        if MAIN['drag'] is None and ETAT.get('verse') is None:
            _actions(dt, held_keys['r'] or hk.get('r', 0), held_keys['space'] or hk.get('space', 0))
        _verse(dt)
        if QTE['actif']:
            # plus dur : le curseur va vite et change de vitesse (on ne peut pas juste compter)
            QTE['pos'] += QTE['sens'] * dt * (1.12 + .3 * b) * (1 + .38 * math.sin(ETAT['t'] * 3.1 + QTE.get('ph', 0)))
            if QTE['pos'] > 1 or QTE['pos'] < 0:
                QTE['sens'] *= -1
                QTE['pos'] = max(0.0, min(1.0, QTE['pos']))
            a, bz = QTE['zone']
            _jauge('Transition : T quand le curseur est dans le vert', QTE['pos'] * 1.3, (a * 1.3, bz * 1.3))
        if F['bouche']:
            _lecher(dt)
    else:
        MAIN['survol'] = None
    _visuels(dt)
    _textes()
    ETAT['verdict_t'] -= dt
    if ETAT['verdict_t'] <= 0 and ETAT['verdict'].text:
        ETAT['verdict'].text = ''
    ETAT['jauge_t'] = ETAT.get('jauge_t', 0) - dt
    if ETAT['jauge_t'] <= 0:
        ETAT['jauge'].enabled = False


# ---------------------------------------------------------------------------------------------- déplacer les objets
def _glissable(s):
    if s in OBJ:
        return s
    if s in ('feuille', 'bout') and F['posee'] and not F['bouche']:
        return 'feuille'
    return None


def _glisser(dt):
    """clic maintenu + on bouge = on déplace l'objet lui-même (même déjà posé). Lissé, borné, jamais incontrôlable."""
    global FX, FZ
    pr = MAIN['press']
    if pr is not None and MAIN['drag'] is None and MAIN['tient'] is None:
        if math.hypot(MAIN['x'] - pr['x'], MAIN['z'] - pr['z']) > .009:
            nom = _glissable(pr['s'])
            if nom:
                cx, cz = (FX, FZ) if nom == 'feuille' else (OBJ[nom]['x'], OBJ[nom]['z'])
                MAIN.update(drag=nom, dox=cx - pr['x'], doz=cz - pr['z'])
                _son('ui_clic', .15, 1.8)
            MAIN['press'] = None
    nom = MAIN['drag']
    if nom is None:
        return
    tx, tz = MAIN['x'] + MAIN['dox'], MAIN['z'] + MAIN['doz']
    k = min(1.0, dt * 20.0)
    if nom == 'feuille':
        b = BORNES_F
        FX += (max(b[0], min(b[1], tx)) - FX) * k
        FZ += (max(b[2], min(b[3], tz)) - FZ) * k
    else:
        o = OBJ[nom]
        b = BORNES
        o['x'] += (max(b[0] + o['hx'], min(b[1] - o['hx'], tx)) - o['x']) * k
        o['z'] += (max(b[2] + o['hz'], min(b[3] - o['hz'], tz)) - o['z']) * k


def _rects(sauf):
    out = []
    for nom, o in OBJ.items():
        if nom == sauf or not o['present'] or not o['e'].enabled:
            continue
        t = MAIN['tient']
        if t is not None and t.get('obj') == nom:
            continue
        out.append((nom, o['x'], o['z'], o['hx'], o['hz']))
    return out


def _resoudre(nom, x, z, hx, hz, bornes=BORNES):
    """on ne pose jamais un objet DANS un autre : il glisse juste à côté (doucement, sans s'envoler)."""
    autres = _rects(nom)
    if nom != 'feuille' and F is not None and F['posee'] and not F['bouche']:
        autres.append(('feuille', FX, FZ, LONG / 2, LARG / 2))
    for _ in range(8):
        bouge = False
        for _n, cx, cz, ax, az in autres:
            ox = hx + ax + .004 - abs(x - cx)
            oz = hz + az + .004 - abs(z - cz)
            if ox > 0 and oz > 0:
                if ox < oz:
                    x += ox if x >= cx else -ox
                else:
                    z += oz if z >= cz else -oz
                bouge = True
        x = max(bornes[0] + (hx if bornes is BORNES else 0), min(bornes[1] - (hx if bornes is BORNES else 0), x))
        z = max(bornes[2] + (hz if bornes is BORNES else 0), min(bornes[3] - (hz if bornes is BORNES else 0), z))
        if not bouge:
            break
    return x, z


def _pousser_autour_feuille():
    """la feuille posée pousse doucement ce qui traîne dessous."""
    for nom, o in OBJ.items():
        if not o['present'] or not o['e'].enabled:
            continue
        if abs(o['x'] - FX) < LONG / 2 + o['hx'] and abs(o['z'] - FZ) < LARG / 2 + o['hz']:
            o['x'], o['z'] = _resoudre(nom, o['x'], o['z'], o['hx'], o['hz'])


def _lacher_glisse():
    nom = MAIN['drag']
    MAIN['drag'] = None
    if nom is None:
        return
    if nom == 'feuille':
        _pousser_autour_feuille()
    else:
        o = OBJ[nom]
        o['x'], o['z'] = _resoudre(nom, o['x'], o['z'], o['hx'], o['hz'])
    _son('ui_clic', .2, 1.2)


def _poser_libre(nom, x, z):
    """poser un objet tenu là où on clique (à côté si la place est prise)."""
    o = OBJ[nom]
    x, z = _resoudre(nom, x, z, o['hx'], o['hz'])
    o['x'], o['z'] = x, z
    _son('ui_clic', .22, 1.1)


# ---------------------------------------------------------------------------------------------- touches maintenues
def _outil_tasser(t):
    """ce qui sert à tasser à la verticale : le Clipper (sa tige) ou une clope (le filtre)."""
    if t is None:
        return None
    if t['quoi'] == 'briquet' and ETAT.get('clipper'):
        return 'clipper'
    if t['quoi'] == 'clope':
        return 'clope'
    return None


def _actions(dt, r_, sp):
    """R = tourner / rouler, Espace = faire. Tout s'applique à ce qu'on vise ou à ce qu'on tient."""
    s = MAIN['survol']
    t = MAIN['tient']
    act = None
    tot = F['tabac'] + F['beuh'] + F['shit']
    if r_ and (t is None or (s == 'bout' and t['quoi'] in ('briquet', 'clope'))):
        if s == 'grinder' and GR['contenu'] > 0 and not GR['ouvert']:
            act = 'grinder'
            GR['finesse'] += dt * (.24 + .02 * niveau())
            GR['angle'] += dt * 400
            if int(ETAT['t'] * 7) != int((ETAT['t'] - dt) * 7):
                _son('pas_d', .22, 2.6)
            _jauge('Grinder : finesse', GR['finesse'], (.6, .95))
        elif s == 'grinder' and GR['ouvert'] and GR['contenu'] > 0:
            _avertir("Il est ouvert : clic droit pour le fermer avant de tourner")
        elif s == 'feuille' and F['transition'] is None and F['colle'] is None and tot > 0:
            act = 'rouler'
            F['forme'] += dt * (.32 + .04 * niveau())
            if F['forme'] > 1.15 and rng.random() < dt * .8:
                _deborder(.06)
            _jauge('Rouler : forme du boudin', F['forme'], (.75, 1.0))
        elif s == 'feuille' and F['transition'] is True and F['colle'] is None and not F['bouche']:
            act = 'remonter'
            F['remonte'] += dt * (.4 + .05 * niveau())
            _jauge("Remonter jusqu'à la colle", F['remonte'], (.9, 1.1))
        elif s == 'bout' and F['bout'] != 'capuchon' and F['colle'] is not None:
            act = 'capuchon'
            F['capuchon'] += dt * .7
            _jauge('Tortiller le bout (capuchon)', F['capuchon'], (.8, 1.2))
    elif sp:
        outil = _outil_tasser(t)
        if outil and s == 'bout' and F['colle'] is not None and F['bout'] != 'capuchon':
            act = 'tasser_v'
            F['tasse'] = min(3.2, F['tasse'] + dt * (1.0 + .05 * niveau()))
            F['outil_tasse'] = outil
            if int(ETAT['t'] * 6) != int((ETAT['t'] - dt) * 6):
                _son('ui_clic', .18, .7)
            _jauge('Tasser (à la verticale)', F['tasse'], (1.4, 2.4), 3.2)
        elif t is not None and t['quoi'] == 'pincee' and s == 'tabac':
            act = 'pincer'
            o = _inv(special='tabac_rouler')
            if o is not None:
                t['q'] = min(o.cl, t['q'] + dt * 1.2)
            _jauge('Pincée de tabac', t['q'], (.8, 2.2), 3.5)
        elif t is not None and t['quoi'] == 'clope' and s == 'feuille' and F['transition'] is None:
            act = 'casser'
            k = min(t['reste'], dt * 1.1)
            t['reste'] -= k
            F['tabac'] += k
            if k > 0 and rng.random() < .5:
                _miettes(MAIN['hx'], MAIN['hz'], '#8a5a2a', 2)
            _jauge('Clope cassée : tabac', 2.0 - t['reste'], (1.9, 2.1), 2.2)
            if t['reste'] <= .01:
                MAIN['tient'] = None
                _dire_soi("*il ne reste que le filtre*", 1.2)
        elif t is not None and t['quoi'] == 'shit' and s == 'feuille' and F['transition'] is None:
            act = 'effriter'
            o = _inv('shit')
            if o is not None:
                vit = .25 + 1.1 * min(1.0, t.get('chauffe', 0.0))
                k = min(o.cl, dt * vit)
                o.cl -= k
                F['shit'] += k
                if k > 0 and rng.random() < .6:
                    _miettes(MAIN['hx'], MAIN['hz'], '#4a2f18', 2)
            _jauge('Shit effrité', F['shit'], (.8, 2.0), 3.5)
            if t.get('chauffe', 0.0) < .2:
                _avertir("C'est dur comme du béton, ce truc...", soi=True)
        elif t is not None and t['quoi'] == 'carton':
            act = 'plier'
            t['p'] += dt * (.55 + .05 * niveau())
            _jauge('Tonc %s : plier puis rouler' % NOMS_TONC[t['forme']], t['p'], (.6, .9))
        elif t is None and s == 'feuille' and F['transition'] is None and F['forme'] < .3 and tot > 0:
            act = 'melanger'
            F['mix'] += dt * .55
            _jauge('Mélanger', F['mix'], (.7, 1.05))
        elif t is None and s == 'bout' and F['colle'] is not None and F['bout'] != 'capuchon':
            act = 'tapoter'
            F['tasse'] = max(F['tasse'], min(1.2, F['tasse'] + dt * .6))
            _jauge('Tapoter le bout (pour tasser vraiment : un Clipper ou une clope)', F['tasse'], (1.4, 2.4), 3.2)
        elif t is None and F['bouche'] and F['mouille'] is not None:
            act = 'coller'
    prev = MAIN['act']
    if prev and prev != act:
        _fin_action(prev, t)
    MAIN['act'] = act
    if act == 'coller':
        _coller()


def _avertir(txt, soi=False):
    """un message, pas plus d'une fois toutes les 2 secondes."""
    if ETAT['t'] - ETAT.get('avert_t', -9) < 2.0:
        return
    ETAT['avert_t'] = ETAT['t']
    if soi:
        _dire_soi(txt, 1.4)
    else:
        _verdict(txt, '#ffd166')


def _fin_action(a, t):
    if a == 'grinder':
        _juger(GR['finesse'], (.6, .95), ("Encore gros", "Bien moulu !", "De la poudre..."))
    elif a == 'rouler':
        F['roule_ok'] = _juger(F['forme'], (.75, 1.0), ("Pas assez roulé", "Belle forme !", "Trop serré, ça déborde"))
        _maj_tas(True)
    elif a == 'remonter':
        F['serre_ok'] = _juger(F['remonte'], (.9, 1.1), ("Pas jusqu'au bout", "Nickel !", "Trop serré"))
    elif a == 'capuchon':
        if F['capuchon'] >= .8:
            F['bout'] = 'capuchon'
            _juger(F['capuchon'], (.8, 1.2), ("", "Joli capuchon !", "Arraché un peu..."))
    elif a == 'tasser_v':
        _juger(F['tasse'], (1.4, 2.4), ("Encore un peu", "Bien tassé !", "Trop tassé, ça tirera plus"))
    elif a == 'plier' and t is not None:
        q = _juger(t['p'], (.6, .9), ("Tonc tout mou", "Beau tonc !", "Trop serré, ça tirera pas"))
        t.update(quoi='tonc', q=q, serre=t['p'], obj=None)
        _son('ui_clic', .3)
    elif a == 'melanger':
        _juger(F['mix'], (.7, 1.05), ("Encore un peu", "Bien mélangé !", "C'est bon, là"))
        _maj_tas(True)


def _deborder(perte):
    for k in ('tabac', 'beuh', 'shit'):
        F[k] *= 1 - perte
    F['renverse'] += perte
    _miettes(FX + rng.uniform(-.05, .05), FZ, '#8a6a3a', 8)
    if rng.random() < .5:
        _dire_soi(rng.choice(["Oups, ça déborde...", "*en fait tomber sur son jean*"]), 1.2)


def _verse(dt):
    """verser petit à petit (la pincée, le grinder renversé) : la main passe le long de la feuille."""
    v = ETAT.get('verse')
    if v is None:
        return
    v['t'] += dt
    u = min(1.0, v['t'] / v['dur'])
    k = v['q'] * u - v['fait']
    v['fait'] += k
    if v['champ'] == 'beuh':
        _ajout_beuh(k, v['finesse'])
    else:
        F[v['champ']] += k
    if rng.random() < .8:
        _miettes(MAIN['hx'], MAIN['hz'] + .006, v['col'], 2)
    if u >= 1.0:
        ETAT['verse'] = None
        if v.get('fin'):
            v['fin']()
        _maj_tas(True)


# ---------------------------------------------------------------------------------------------- clics et touches
def entree(key):
    if not ETAT['actif']:
        return False
    if ETAT['note_ui'] is not None:
        if key in ('left mouse down', 'escape', 'space', 'enter'):
            destroy(ETAT['note_ui'])
            ETAT['note_ui'] = None
            sortir(range_tout=False)
        return True
    if ETAT.get('fin') is not None or ETAT.get('verse') is not None:
        return True
    x, z = MAIN['x'], MAIN['z']
    if key == 'escape':
        if MAIN['drag'] is not None:
            _lacher_glisse()
        if F['posee'] and F['colle'] is not None:
            _finir(False)
        else:
            sortir()
    elif key == 'left mouse down':
        if F['bouche']:
            return True
        if MAIN['tient'] is not None:
            _poser_sur(MAIN['survol'], x, z)
        elif MAIN['survol'] is not None:
            MAIN['press'] = dict(s=MAIN['survol'], x=x, z=z)
    elif key == 'left mouse up':
        if MAIN['drag'] is not None:
            _lacher_glisse()
        elif MAIN['press'] is not None:
            s = MAIN['press']['s']
            MAIN['press'] = None
            _prendre(s)
    elif key == 'right mouse down':
        _clic_droit(x, z)
    elif key == 'right mouse up':
        _feu_off()
    elif key == 't':
        _touche_t()
    elif key == 'l':
        _touche_l()
    elif key in ('scroll up', 'scroll down'):
        t = MAIN['tient']
        if t is not None and t['quoi'] == 'carton' and t['p'] < .05:
            i = FORMES_TONC.index(t['forme'])
            t['forme'] = FORMES_TONC[(i + (1 if key == 'scroll up' else -1)) % len(FORMES_TONC)]
            _son('ui_clic', .15, 1.5)
    return True


def _feu_off():
    if MAIN['feu']:
        MAIN['feu'] = False
        ETAT['flamme'].enabled = False
        ETAT['briquet_g'].enabled = False
        o = OBJ['briquet']
        if o['present'] and not (MAIN['tient'] and MAIN['tient'].get('obj') == 'briquet'):
            o['e'].enabled = True
        ETAT['brule'] = 0.0


def _dip(nom):
    """petit geste de la main qui va chercher dans l'objet (pincer, tirer une feuille...)."""
    if nom in OBJ:
        o = OBJ[nom]
        ETAT['dip'] = dict(x=o['x'], z=o['z'], h=o['h'] + o['y'], t=0.0, dur=.3)


def _prendre(s):
    if s is None:
        return
    if s == 'carnet':
        f = _inv('feuilles')
        if F['posee']:
            _verdict("Une feuille à la fois", '#ffd166')
        elif f is not None and f.cl >= 1:
            MAIN['tient'] = dict(quoi='feuille', colle_haut=True, obj=None)
            ETAT['flip_a'] = 0.0
            _dip(s)
            _son('ui_clic', .15, 1.7)
    elif s == 'carton':
        MAIN['tient'] = dict(quoi='carton', forme='w', p=0.0, obj=None)
        _dip(s)
        _son('ui_clic', .15, 1.4)
    elif s == 'tabac':
        o = _inv(special='tabac_rouler')
        if o is not None and o.cl > .05:
            MAIN['tient'] = dict(quoi='pincee', q=min(o.cl, .5), obj=None)
            _dip(s)
    elif s == 'paquet':
        o = _inv(special='paquet') or _inv('cigarette')
        if o is None:
            return
        if o.p.special == 'paquet':
            if o.cl < 1:
                return
            o.cl -= 1
        else:
            G.magasin.retirer(o)
            o.detruire()
            if _inv(special='paquet') is None and _inv('cigarette') is None:
                OBJ['paquet']['present'] = False
                OBJ['paquet']['e'].enabled = False
        MAIN['tient'] = dict(quoi='clope', reste=2.0, obj=None)
        _dip(s)
    elif s == 'beuh':
        o = _inv('beuh')
        if o is not None and o.cl > .05:
            q = min(1.0, o.cl)
            o.cl -= q
            MAIN['tient'] = dict(quoi='tete', q=q, obj=None)
            _dip(s)
    elif s in PHYSIQUES:
        d = dict(quoi=s if s != 'tonc_pose' else 'tonc', obj=s)
        if s == 'shit':
            d['chauffe'] = ETAT.get('chauffe_shit', 0.0)
        if s == 'tonc_pose':
            d.update(ETAT.get('tonc_table', {}))
            d['obj'] = 'tonc_pose'
        MAIN['tient'] = d
        _son('ui_clic', .25)
    elif s == 'feuille' and F['colle'] is not None:
        _verdict("Le briquet : clic droit maintenu sur le bout pour l'allumer. Ou Échap pour le garder.", '#c9d6ff')


def _combinable(q, s):
    """poser ce qu'on tient SUR s fait-il quelque chose ? (l'objet visé s'éclaire en vert)"""
    return ((q == 'tete' and s in ('grinder', 'feuille')) or (q in ('pincee', 'clope', 'shit') and s == 'feuille')
            or (q == 'grinder' and s == 'feuille') or (q == 'tonc' and s in ('bout_g', 'bout_d'))
            or (q == 'briquet' and s == 'bout') or (q == 'feuille' and s is None and not F['posee'])
            or (q == 'clope' and s == 'bout' and F['colle'] is not None))


def _poser_sur(s, x, z):
    """poser ce qu'on tient : SUR un objet = combiner ; ailleurs = le poser là (ou le ranger)."""
    global FX, FZ
    t = MAIN['tient']
    q = t['quoi']
    if q == 'feuille':
        if F['posee']:
            return
        if s not in (None, 'feuille'):
            _verdict("Pose-la sur le plateau, pas sur %s" % _nom_cible(s).lower(), '#ffd166')
            return
        f = _inv('feuilles')
        if f is None or f.cl < 1:
            MAIN['tient'] = None
            return
        f.cl -= 1
        F.update(_nouvelle_feuille())
        F['posee'] = True
        F['colle_haut'] = t['colle_haut']
        b = BORNES_F
        FX, FZ = max(b[0], min(b[1], x)), max(b[2], min(b[3], z))
        fe = ETAT['feuille'].e
        fe.enabled = True
        fe.rotation = Vec3(0, 0, 0)
        fe.position = Vec3(FX - FX0, .035, FZ - FZ0)        # elle descend doucement de la main au plateau
        ETAT['_fk'] = None
        _maj_feuille()
        _pousser_autour_feuille()
        _son('ui_clic', .2, 1.6)
        if f.cl < 1:
            G.magasin.retirer(f)
            f.detruire()
            OBJ['carnet']['present'] = OBJ['carton']['present'] = False
            OBJ['carnet']['e'].enabled = OBJ['carton']['e'].enabled = False
        MAIN['tient'] = None
        return
    if q == 'pincee':
        o = _inv(special='tabac_rouler')
        if s == 'tabac':
            MAIN['tient'] = None                         # on la remet dans la blague
            _dip('tabac')
            return
        if o is not None:
            o.cl -= t['q']
            if s == 'feuille' and F['transition'] is None:
                ETAT['verse'] = dict(champ='tabac', q=t['q'], fait=0.0, t=0.0, dur=.55, col='#8a5a2a', finesse=0)
            else:
                _dire_soi("*le tabac tombe à côté*", 1.2)
                _miettes(MAIN['hx'], MAIN['hz'], '#8a5a2a', int(t['q'] * 14) + 2)
            if o.cl <= .05:
                G.magasin.retirer(o)
                o.detruire()
                OBJ['tabac']['present'] = False
                OBJ['tabac']['e'].enabled = False
        MAIN['tient'] = None if ETAT.get('verse') is None else dict(quoi='pincee_v', q=t['q'], obj=None)
        if ETAT.get('verse') is not None:
            ETAT['verse']['fin'] = _vider_main
        return
    if q == 'tete':
        o = _inv('beuh')
        if s == 'grinder':
            GR['contenu'] += t['q']
            GR['finesse'] *= .5
            GR['ouvert'] = False
            GR['bump'] = .55                              # le couvercle s'ouvre, la tête tombe dedans, il se referme
            _miettes(OBJ['grinder']['x'], OBJ['grinder']['z'], '#5f9a3a', 4)
            _verdict("Dans le grinder. R (maintenu) pour tourner", '#c9d6ff')
            _son('ui_clic', .3, .8)
            MAIN['tient'] = None
        elif s == 'feuille' and F['transition'] is None:
            ETAT['verse'] = dict(champ='beuh', q=t['q'], fait=0.0, t=0.0, dur=.35, col='#5f9a3a', finesse=0.0,
                                 fin=_vider_main)
            MAIN['tient'] = dict(quoi='tete_v', q=t['q'], obj=None)
            _dire_soi("*pose la tête entière dans la feuille*", 1.4)
        else:
            if o is not None:
                o.cl += t['q']
            _dip('beuh')
            MAIN['tient'] = None
        _maj_tas(True)
        return
    if q == 'clope':
        if s == 'feuille':
            _verdict("Maintiens Espace au-dessus de la feuille pour la casser", '#c9d6ff')
            return
        if s == 'bout' and F['colle'] is not None:
            _verdict("Maintiens Espace sur le bout pour tasser avec le filtre", '#c9d6ff')
            return
        o = _inv(special='paquet')
        if o is not None and t['reste'] > 1.9:
            o.cl += 1
            _dip('paquet')
        elif t['reste'] <= 1.9:
            _dire_soi("*jette ce qui reste de la clope*", 1.2)
        MAIN['tient'] = None
        return
    if q == 'carton':
        _dip('carton')
        MAIN['tient'] = None
        return
    if q == 'tonc':
        if s in ('bout_g', 'bout_d'):
            if F['tonc'] is not None:
                _verdict("Il y a déjà un tonc", '#ffd166')
                return
            F['tonc'] = dict(forme=t['forme'], q=t.get('q', .5), serre=t.get('serre', .7), bout=-1 if s == 'bout_g' else 1)
            ETAT['tonc_glisse'] = 1.0
            _maj_tonc_visuel()
            _son('ui_clic', .3)
            if t.get('obj') == 'tonc_pose':
                OBJ['tonc_pose']['present'] = False
                OBJ['tonc_pose']['e'].enabled = False
            MAIN['tient'] = None
        elif s is None or s == 'tonc_pose':
            ETAT['tonc_table'] = dict(forme=t['forme'], q=t.get('q', .5), serre=t.get('serre', .7))
            o = OBJ['tonc_pose']
            if t.get('obj') != 'tonc_pose':
                destroy(o['e'])
                o['e'] = _ent(_m_tonc(t['forme']), 'tonc_pose')
                o['e'].rotation = Vec3(90, 0, 0)
                o['e'].position = Vec3(MAIN['hx'], .03, MAIN['hz'])
            o['present'] = True
            o['e'].enabled = True
            o['y'] = .008
            _poser_libre('tonc_pose', x, z)
            MAIN['tient'] = None
        return
    if q == 'grinder':
        if s == 'feuille' and F['transition'] is None:
            if not GR['ouvert']:
                _verdict("Il est fermé : clic droit pour l'ouvrir", '#ffd166')
                return
            if GR['contenu'] <= 0:
                _verdict("Le grinder est vide", '#ffd166')
                return
            fin = .2 + .8 * min(1.0, GR['finesse']) - max(0.0, GR['finesse'] - 1.0) * .4
            ETAT['verse'] = dict(champ='beuh', q=GR['contenu'], fait=0.0, t=0.0, dur=.9, col='#6aa040', finesse=fin)
            GR.update(contenu=0.0, finesse=0.0)
            _son('ui_clic', .3, .7)
            return                                       # on garde le grinder en main (il est vide)
        if s is None or s == 'grinder':
            _poser_libre('grinder', x, z)
            MAIN['tient'] = None
        return
    if q in ('briquet', 'shit'):
        if q == 'shit':
            ETAT['chauffe_shit'] = t.get('chauffe', 0.0)
            _feu_off()
        if s == 'bout' and q == 'briquet':
            _verdict("Clic droit maintenu pour allumer" + (" · Espace pour tasser avec la tige" if ETAT.get('clipper') else ""),
                     '#c9d6ff')
            return
        if s is None or s == q:
            _poser_libre(q, x, z)
            MAIN['tient'] = None
        return


def _vider_main():
    if MAIN['tient'] is not None and MAIN['tient']['quoi'] in ('pincee_v', 'tete_v'):
        MAIN['tient'] = None


def _clic_droit(x, z):
    s = MAIN['survol']
    t = MAIN['tient']
    if t is not None and t['quoi'] == 'feuille':
        t['colle_haut'] = not t['colle_haut']
        _son('ui_clic', .15, 2.0)
        return
    if t is not None and t['quoi'] == 'briquet':
        MAIN['feu'] = True
        ETAT['flamme'].enabled = True
        _son('briquet', .6)
        return
    if t is not None and t['quoi'] == 'shit':
        if OBJ['briquet']['present']:
            MAIN['feu'] = True
            ETAT['flamme'].enabled = True
            _son('briquet', .6)
        else:
            _verdict("Il faudrait un briquet", '#ffd166')
        return
    if (t is not None and t['quoi'] == 'grinder') or (t is None and s == 'grinder'):
        GR['ouvert'] = not GR['ouvert']
        _son('ui_clic', .3, 1.3)


def _touche_t():
    if QTE['actif']:
        QTE['actif'] = False
        _transition(QTE['zone'][0] <= QTE['pos'] <= QTE['zone'][1])
        return
    if MAIN['survol'] == 'feuille' and F['transition'] is None and F['colle'] is None and F['posee']:
        if F['forme'] < .6:
            _verdict("Roule-le d'abord (R)", '#ffd166')
            return
        nv = niveau()
        w = .068 + .018 * nv + .04 * (F['roule_ok'] or .3) - _bac() * .02 - (0 if ETAT['assis'] else .03)
        w *= 1 + .1 * _rang('doigts_or')
        w = max(.035, w)
        c = rng.uniform(.25, .75)
        QTE.update(actif=True, pos=0.0, sens=1.0, zone=(c - w / 2, c + w / 2), ph=rng.uniform(0, 6.28))


def _transition(ok):
    """les pouces rentrent le bord de la feuille sous le boudin : LE moment difficile."""
    F['essais'] += 1
    c0 = _courbure()
    if ok:
        F['transition'] = True
        F['c_anim'] = (c0, .62, 0.0)
        ETAT['pouces_t'] = .45
        _verdict("Transition réussie !", '#7dffb0')
        _son('ui_valide', .4)
        _vider_tas()
    else:
        F['forme'] = max(0.0, F['forme'] - .35)
        F['c_anim'] = (c0, _courbure(), 0.0)                # la feuille se rouvre sous tes yeux
        _verdict(rng.choice(["La feuille se déroule...", "Raté, tout s'ouvre", "Transition ratée"]), '#ff7b6b')
        if rng.random() < .35:
            _deborder(.12)
        if F['essais'] >= 5 and rng.random() < .5:
            F['dechiree'] = True
            _verdict("La feuille se déchire !", '#ff7b6b')
            _rendre(.3)
            _tout_perdu()


def _touche_l():
    if F['posee'] and F['transition'] is True and F['colle'] is None and F['remonte'] >= .85 and not F['bouche']:
        F['bouche'] = True
        F['mouille'] = [0.0] * _Feuille.NX
        ETAT['jx'] = 0.0
        _verdict("Lèche toute la colle : souris de gauche à droite. Espace pour coller.", '#c9d6ff')
    elif F['posee'] and F['transition'] is True and F['remonte'] < .85:
        _verdict("Remonte d'abord jusqu'à la colle (R)", '#ffd166')


def _lecher(dt):
    """le joint est à la bouche : tes mains le font glisser sur la langue (souris gauche/droite)."""
    m = F['mouille']
    jx0 = ETAT.get('jx', 0.0)
    jx = max(-LONG * .5, min(LONG * .5, -MAIN['x'] * .8))
    ETAT['jx'] = jx0 + (jx - jx0) * min(1.0, dt * 16)
    u = -ETAT['jx']                                      # l'endroit de la feuille sous la langue
    i = int(max(0, min(_Feuille.NX - 1, round((u + LONG / 2) / LONG * (_Feuille.NX - 1)))))
    vx = abs(ETAT['jx'] - jx0) / max(dt, 1e-4)
    if vx > .015:
        for j in range(max(0, i - 1), min(_Feuille.NX, i + 2)):
            m[j] = min(2.4, m[j] + dt * (9.0 if j == i else 4.5) * min(1.5, .4 + vx * 2))
    else:
        m[i] = min(2.4, m[i] + dt * 1.1)                 # rester au même endroit : ça trempe
    ok = sum(1 for v in m if .5 <= v <= 1.8) / len(m)
    _jauge('Colle mouillée (Espace = coller)', ok, (.85, 1.0), 1.0)
    ETAT['_fk'] = None


def _coller():
    """Espace : on presse la feuille sur la colle avec les doigts, le joint se ferme."""
    m = F['mouille']
    bien = sum(1 for v in m if .5 <= v <= 1.8) / len(m)
    trempe = sum(1 for v in m if v > 1.8) / len(m)
    q = max(0.0, min(1.0, bien - trempe * .8 + .04 * niveau()))
    if not F['colle_haut']:
        q = 0.0
    F['colle'] = q
    F['bouche'] = False
    F['c_anim'] = (_courbure(), 1.0, 0.0)
    ETAT['presse_t'] = .7
    _son('bisou', .35)
    if q <= 0:
        _verdict("Ça colle pas !? (la colle était de l'autre côté...)", '#ff7b6b')
    elif q < .4:
        _verdict("Mal collé : baveux d'un côté, sec de l'autre", '#ffd166')
    else:
        _verdict("Collé !", '#7dffb0')


def _ajout_beuh(k, finesse):
    tot = F['beuh'] + k
    F['finesse'] = (F['finesse'] * F['beuh'] + finesse * k) / max(1e-6, tot)
    F['beuh'] = tot


def _tout_perdu():
    ETAT['feuille'].e.enabled = False
    F.update(posee=False, tabac=0.0, beuh=0.0, shit=0.0, tonc=None, forme=0.0, transition=None, remonte=0.0,
             colle=None, mouille=None, bouche=False)
    _vider_tas()
    _maj_tonc_visuel()
    ETAT['skill_xp'] += 2


def _feu(dt):
    """briquet allumé : chauffe le shit, allume le joint... ou crame la feuille."""
    t = MAIN['tient']
    if t is None:
        return
    if t['quoi'] == 'shit':
        t['chauffe'] = t.get('chauffe', 0.0) + dt * .55
        _jauge('Chauffer le shit', t['chauffe'], (.45, .85))
        if t['chauffe'] > 1.1:
            o = _inv('shit')
            if o is not None:
                o.cl = max(0.0, o.cl - dt * .6)
            _avertir("Ça crame !")
        return
    if t['quoi'] != 'briquet':
        return
    if F['posee'] and F['colle'] is not None and MAIN['survol'] == 'bout':
        ETAT['allume'] = ETAT.get('allume', 0.0) + dt / 1.4
        _jauge('Allumer', ETAT['allume'], (.99, 1.0), 1.0)
        if ETAT['allume'] >= 1.0:
            _finir(True)
    elif MAIN['survol'] == 'feuille' and F['colle'] is None and not F['dechiree']:
        ETAT['brule'] = ETAT.get('brule', 0.0) + dt
        _avertir("Attention, la flamme est sur la feuille !")
        if ETAT['brule'] > .6:
            F['dechiree'] = True
            _verdict("AÏE ! La feuille a pris feu !", '#ff7b6b')
            _rendre(.0)
            _tout_perdu()
            _feu_off()
    else:
        ETAT['allume'] = max(0.0, ETAT.get('allume', 0.0) - dt)



# ---------------------------------------------------------------------------------------------- textes au survol
NOMS_TENU = dict(feuille='Feuille', pincee='Pincée de tabac', pincee_v='Pincée de tabac', clope='Clope',
                 tete='Tête de beuh', tete_v='Tête de beuh', grinder='Grinder', briquet='Briquet', shit='Shit',
                 carton='Carton', tonc='Tonc')


def _indices():
    """ce qu'on peut faire, là, tout de suite (les touches, pas la recette)."""
    s, t = MAIN['survol'], MAIN['tient']
    out = []
    if F['bouche']:
        return ["Souris gauche / droite : lécher toute la colle", "Espace : coller"]
    if MAIN['drag'] is not None:
        return ["Relâche pour poser"]
    if t is None:
        if s in OBJ:
            out.append('Clic : prendre   ·   Glisser : déplacer')
        if s == 'grinder':
            out.append('Clic droit : ' + ('fermer' if GR['ouvert'] else 'ouvrir'))
            if GR['contenu'] > 0 and not GR['ouvert']:
                out.append('R (maintenu) : tourner')
        if s == 'feuille':
            tot = F['tabac'] + F['beuh'] + F['shit']
            out.append('Glisser : déplacer')
            if F['transition'] is None and F['colle'] is None and tot > 0:
                if F['forme'] < .3:
                    out.append('Espace (maintenu) : mélanger')
                out.append('R (maintenu) : rouler')
                if F['forme'] >= .6:
                    out.append('T : transition')
            elif F['transition'] is True and F['colle'] is None:
                out.append("R (maintenu) : remonter")
                if F['remonte'] >= .85:
                    out.append('L : lécher la colle')
        if s == 'bout':
            if F['bout'] != 'capuchon':
                out += ['R (maintenu) : tortiller (capuchon)', 'Espace : tapoter']
            out.append('Glisser : déplacer')
        return out
    q = t['quoi']
    if q == 'feuille':
        out += ['Clic sur le plateau : poser', 'Clic droit : retourner']
    elif q == 'pincee':
        out += ['Espace (maintenu) sur la blague : en prendre plus', 'Clic sur la feuille : déposer']
    elif q == 'clope':
        out += ['Espace (maintenu) sur la feuille : la casser']
        if F['colle'] is not None and F['bout'] != 'capuchon':
            out.append('Espace (maintenu) sur le bout : tasser à la verticale')
    elif q == 'tete':
        out += ['Clic sur le grinder : la mettre dedans', 'Clic sur la feuille : la poser telle quelle']
    elif q == 'grinder':
        out += ['Clic droit : ' + ('fermer' if GR['ouvert'] else 'ouvrir'), 'Clic sur la feuille : verser',
                'Clic ailleurs : poser']
    elif q == 'shit':
        out += ['Clic droit (maintenu) : chauffer', 'Espace (maintenu) sur la feuille : effriter', 'Clic : poser']
    elif q == 'carton':
        out += ['Molette : forme (%s)' % NOMS_TONC[t['forme']], 'Espace (maintenu) : plier puis rouler']
    elif q == 'tonc':
        out += ['Clic sur un bout de la feuille : le poser', 'Clic ailleurs : le laisser là']
    elif q == 'briquet':
        out += ['Clic droit (maintenu) : feu (sur le bout du joint)']
        if ETAT.get('clipper') and F['colle'] is not None and F['bout'] != 'capuchon':
            out.append('Espace (maintenu) sur le bout : tasser à la verticale')
        out.append('Clic : poser')
    return out


def _textes():
    s, t = MAIN['survol'], MAIN['tient']
    lab, hint = ETAT['label'], ETAT['hint']
    if ETAT.get('fin') is not None or ETAT['note_ui'] is not None:
        ETAT['bulle'].enabled = False
        return
    nom = None
    pos = None
    if MAIN['drag'] is not None:
        nom = _nom_cible(MAIN['drag'])
        pos = _ecran(MAIN['hx'], .07, MAIN['hz'])
    elif t is not None:
        nom = NOMS_TENU.get(t['quoi'], '')
        if t['quoi'] == 'briquet' and ETAT.get('clipper'):
            nom = 'Clipper'
        if t['quoi'] == 'pincee':
            nom += ' (%.1f)' % t['q']
        if t['quoi'] == 'feuille':
            nom += ' (colle ' + ('en haut' if t['colle_haut'] else 'dessous') + ')'
        if s is not None:
            nom += '  ->  ' + _nom_cible(s)
        pos = _ecran(MAIN['hx'], .07, MAIN['hz'])
    elif s is not None:
        nom = _nom_cible(s)
        cx, cz = _centre(s)
        pos = _ecran(cx, .05, cz)
    elif F['bouche']:
        nom = 'Le joint, à la bouche'
        pos = (0, .2)
    _bulle(nom, '\n'.join(_indices()) if nom else '', pos)


def _bulle(nom, hints, pos):
    """la bulle au-dessus de l'objet : ce que c'est (en gros), et les touches possibles (en petit)."""
    b_ = ETAT['bulle']
    if not nom or not pos:
        b_.enabled = False
        return
    b_.enabled = True
    lab, hint = ETAT['label'], ETAT['hint']
    if lab.text != nom:
        lab.text = nom
    if hint.text != hints:
        hint.text = hints
    nl = hints.count('\n') + 1 if hints else 0
    w = max(lab.width, hint.width if hints else 0) + .03
    h = .036 + nl * .021
    from ursina import window
    ax = window.aspect_ratio * .5
    x = max(-ax + w / 2 + .01, min(ax - w / 2 - .01, pos[0]))
    y = max(-.38 + h, min(.47, pos[1] + .03 + h))
    b_.position = (x, y)
    b_.fond.scale = (w, h)
    b_.fond.y = -h / 2
    b_.bord.scale = (w, .004)
    b_.bord.y = 0
    lab.y = -.019
    hint.y = -.036
    b_.pointe.x = max(-w / 2 + .015, min(w / 2 - .015, pos[0] - x))
    b_.pointe.y = -h - .006
    b_.pointe.enabled = abs(pos[1] + .03 + h - y) < .02


def _nom_cible(s):
    if s in OBJ:
        n = OBJ[s]['nom_aff']
        if s == 'grinder':
            n += ' (%s%s)' % ('ouvert' if GR['ouvert'] else 'fermé', ', plein' if GR['contenu'] > 0 else '')
        return n
    if s == 'feuille':
        if F['colle'] is not None:
            return 'Ton joint'
        if F['transition']:
            return 'Le joint (pas encore collé)'
        if F['forme'] > .3:
            return 'Feuille en train d\'être roulée'
        return 'Feuille à rouler' + (' (colle en haut)' if F['colle_haut'] else ' (colle dessous)')
    if s == 'bout':
        return 'Le bout du joint' + (' (fermé)' if F['bout'] == 'capuchon' else '')
    return 'Bout de la feuille (pour le tonc)'


def _centre(s):
    if s in OBJ:
        return OBJ[s]['x'], OBJ[s]['z']
    if s == 'bout':
        return FX + _bout_libre() * LONG / 2, FZ
    if s == 'bout_g':
        return FX - LONG / 2, FZ
    if s == 'bout_d':
        return FX + LONG / 2, FZ
    return FX, FZ


# ---------------------------------------------------------------------------------------------- modèles tenus en main
_TENU = {}


def _modele_tenu(cle):
    e = _TENU.get(cle)
    if e is not None:
        return e
    mb = _mb()
    r = random.Random(3)
    if cle == 'feuille':
        mb.rbox((0, 0, 0), (LONG * .9, .0008, LARG * .9), .0004, '#f4f1e8')
        mb.rbox((0, .0006, LARG * .38), (LONG * .9, .0004, LARG * .1), .0002, '#d8d0b8')
    elif cle == 'pincee':
        for k in range(12):
            mb.ell((r.uniform(-.007, .007), r.uniform(-.003, .004), r.uniform(-.006, .006)), (.006, .0035, .005),
                   '#8a5a2a' if k % 2 else '#6a4220', seg=6, rings=3)
    elif cle == 'clope':
        mb.cyl((0, 0, -.026), .0046, .056, '#f6f4ee', M=_rot('x', 90), seg=10)
        mb.cyl((0, 0, -.046), .0048, .021, '#e09a4a', M=_rot('x', 90), seg=10)
    elif cle == 'tete':
        for k in range(7):
            mb.ell((r.uniform(-.006, .006), r.uniform(0, .007), r.uniform(-.006, .006)), .006, '#5f9a3a', seg=6, rings=4)
        for k in range(6):
            mb.ell((r.uniform(-.008, .008), r.uniform(.003, .01), r.uniform(-.008, .008)), .0013, '#e08a2a', seg=4, rings=2)
    elif cle.startswith('carton'):
        n = int(cle.split('_')[1])
        if n == 0:
            mb.rbox((0, 0, 0), (.058, .0012, .019), .0004, '#d8c9a8')
        else:
            w = .022 / (n + 1)
            for i in range(n + 1):
                mb.rbox((-.012 + i * w, 0, 0), (w * 1.1, .0013, .019), .0003, '#d8c9a8', M=_rot('z', 40 if i % 2 else -40))
            mb.rbox((.02, 0, 0), (.034 - n * .003, .0012, .019), .0004, '#cdbb96')
    elif cle.startswith('tonc_'):
        mb = _m_tonc(cle[5:])
    e = _ent(mb, 'tenu_' + cle)
    e.enabled = False
    _TENU[cle] = e
    return e


def _cle_tenu(t):
    q = t['quoi']
    if q == 'carton':
        return 'carton_%d' % min(5, int(t['p'] / .12))
    if q == 'tonc' and t.get('obj') != 'tonc_pose':
        return 'tonc_' + t['forme']
    if q in ('pincee', 'pincee_v'):
        return 'pincee'
    if q in ('tete', 'tete_v'):
        return 'tete'
    if q in ('feuille', 'clope'):
        return q
    return None


def _orienter(e, main, dirc, s):
    """place une main : le bout des doigts (CONTACT) sur 'main', l'avant-bras qui part dans la direction dirc."""
    from panda3d.core import LMatrix4f
    u = -np.array(dirc, float)
    u /= max(1e-6, np.linalg.norm(u))
    r = np.cross(u, (0.0, 1.0, 0.0))
    if np.linalg.norm(r) < 1e-4:
        r = np.array([1.0, 0, 0])
    r /= np.linalg.norm(r)
    f = np.cross(r, u)
    o = np.array(main, float) - u * CONTACT[0] * s - f * CONTACT[1] * s
    e.setMat(LMatrix4f(*(r * s), 0, *(u * s), 0, *(f * s), 0, *o, 1))


def _poser_main(droite, pose, p, dirc, s):
    for (dr, po), e in ETAT['mains'].items():
        if dr != droite:
            continue
        on = po == pose
        if e.enabled != on:
            e.enabled = on
        if on:
            _orienter(e, p, dirc, s)


def _poses():
    """la forme des mains selon ce qu'on fait / tient."""
    t, act = MAIN['tient'], MAIN['act']
    q = t['quoi'] if t is not None else None
    pd, pg = 'ouverte', 'ouverte'
    if q in ('pincee', 'pincee_v', 'feuille', 'clope', 'tonc', 'carton', 'tete', 'tete_v'):
        pd = 'pince'
    elif q in ('grinder', 'briquet', 'shit'):
        pd = 'prise'
    if MAIN['drag'] is not None:
        pd = 'pince' if MAIN['drag'] == 'feuille' else 'prise'
        if MAIN['drag'] == 'feuille':
            pg = 'pince'
    if act in ('rouler', 'remonter', 'capuchon', 'pincer') or ETAT.get('dip') is not None or ETAT.get('pouces_t', 0) > 0:
        pd = 'pince' if q is None or act in ('rouler', 'remonter') else pd
    if act in ('rouler', 'remonter', 'plier', 'casser', 'effriter') or ETAT.get('pouces_t', 0) > 0:
        pg = 'pince'
    if act == 'grinder':
        pd, pg = 'prise', 'prise'
    if act in ('tapoter', 'melanger') or ETAT.get('presse_t', 0) > 0:
        pd = 'pointe'
    if act == 'tasser_v' or (MAIN['feu'] and q == 'shit'):
        pg = 'prise'
    if F is not None and (F['bouche'] or ETAT.get('fin') is not None):
        pd = pg = 'pince'
    return pd, pg


def _hauteur_sous(x, z, sauf=None):
    """le dessus de ce qu'il y a sous ce point (la main et les objets portés passent toujours AU-DESSUS)."""
    h = .006                                            # le plateau
    for nom, o in OBJ.items():
        if nom == sauf or nom == MAIN['drag'] or not o['present'] or not o['e'].enabled:
            continue
        if abs(x - o['x']) < o['hx'] + .012 and abs(z - o['z']) < o['hz'] + .012:
            hh = o['h'] + o['y']
            if nom == 'grinder' and GR.get('anim', 0) < .5:
                hh += .013
            h = max(h, hh)
    if F is not None and F['posee'] and not F['bouche'] and sauf != 'feuille' \
            and abs(x - FX) < LONG / 2 + .015 and abs(z - FZ) < LARG / 2 + .015:
        c = _courbure()
        tas = min(.012, (F['tabac'] + F['beuh'] + F['shit']) * .0025)
        h = max(h, FY0 + .001 + tas * (1 - c) + c * .0204)
    return h


def _monde(e, p):
    """position (repère du plan) d'un point local d'une entité."""
    from panda3d.core import Point3
    q = ETAT['root'].get_relative_point(e, Point3(*p))
    return np.array((q.x, q.y, q.z))


# ---------------------------------------------------------------------------------------------- les animations
def _visuels(dt):
    t = MAIN['tient']
    act = MAIN['act']
    T = ETAT['t']
    s = .72
    fin = ETAT.get('fin')
    k = min(1.0, dt * 22.0)
    MAIN['hx'] += (MAIN['x'] - MAIN['hx']) * k
    MAIN['hz'] += (MAIN['z'] - MAIN['hz']) * k
    hx, hz = MAIN['hx'], MAIN['hz']
    sauf = t.get('obj') if t else None
    base = _hauteur_sous(hx, hz, sauf)
    porte = t is not None and t.get('obj') in PHYSIQUES
    if porte:                                          # l'objet tenu passe AU-DESSUS de tout ce qu'il survole
        md = [hx, base + OBJ[t['obj']]['h'] * .62 + .012, hz]
    else:
        md = [hx, base + (.02 if t is not None else EPAISSEUR_MAIN), hz]
    mg = [-.15, .02, -.1]
    dd = np.array([.42, .16, -.89])                     # les avant-bras arrivent du bas, un peu sur les côtés
    dg = np.array([-.42, .16, -.89])
    lib = _bout_libre() if F['posee'] else 1
    bout_w = (FX + lib * (LONG / 2 + .002), YJ, FZ)
    if MAIN['feu'] and t is not None and t['quoi'] == 'briquet' and MAIN['survol'] == 'bout' and fin is None:
        h_ = OBJ['briquet']['h']                         # la flamme vient lécher le bout du joint
        md = [bout_w[0] + lib * .004, bout_w[1] - .03 + h_ * .62, bout_w[2] - .03]
    # --- la main va chercher (pincer, tirer une feuille, une clope...)
    dip = ETAT.get('dip')
    if dip is not None:
        dip['t'] += dt
        u = dip['t'] / dip['dur']
        if u >= 1:
            ETAT['dip'] = None
        else:
            w = math.sin(math.pi * u)
            md = [md[0] + (dip['x'] - md[0]) * w, md[1] + (dip['h'] + EPAISSEUR_MAIN * .7 - md[1]) * w,
                  md[2] + (dip['z'] - md[2]) * w]
    # --- déplacer un objet : la main le tient par le dessus
    if MAIN['drag'] is not None:
        if MAIN['drag'] == 'feuille':
            md = [FX + LONG * .3, .02 + _courbure() * .02, FZ - .01]
            mg = [FX - LONG * .3, .02 + _courbure() * .02, FZ - .01]
        else:
            o = OBJ[MAIN['drag']]
            md = [o['x'], o['e'].y + o['h'] + EPAISSEUR_MAIN * .6, o['z'] - .004]
    # --- les gestes de chaque action
    if act == 'grinder':                               # une main tient le bas, l'autre tourne le haut
        gx, gz = OBJ['grinder']['x'], OBJ['grinder']['z']
        a = math.radians(GR['angle'])
        md = [gx + math.cos(a) * .016, .058, gz + math.sin(a) * .016 + .004]
        mg = [gx - .036, .03, gz - .006]
    elif act in ('rouler', 'remonter'):                # les deux mains pincent la feuille et la font rouler
        osc = math.sin(T * 9.0)
        zz = FZ + osc * .007
        md = [FX + LONG / 2 - .022, .03 + abs(osc) * .004, zz]
        mg = [FX - LONG / 2 + .022, .03 + abs(osc) * .004, zz]
    elif act == 'melanger':                            # petits cercles dans le tas
        md = [FX + math.cos(T * 9) * .03, .026, FZ + math.sin(T * 9) * .012]
        if int(T * 6) != int((T - dt) * 6):
            ETAT['_tas_k'] = None
    elif act == 'pincer':                              # les doigts plongent dans la blague
        o = OBJ['tabac']
        md = [o['x'] + math.sin(T * 5) * .012, o['h'] + EPAISSEUR_MAIN * .5 + abs(math.sin(T * 7)) * .014, o['z']]
    elif act in ('effriter', 'casser'):                # on frotte / tortille au-dessus de la feuille
        md = [hx + math.cos(T * 14) * .004, max(md[1], .045), hz + math.sin(T * 14) * .004]
        mg = [hx - .04, .05, hz - .01]
    elif act == 'plier':                               # deux mains plient le carton
        md = [hx + math.sin(T * 8) * .006, md[1] + .01, hz]
        mg = [hx - .035, md[1], hz]
    elif act == 'capuchon':                            # on tortille le bout entre deux doigts
        bx = FX + lib * (LONG / 2 + .006)
        md = [bx + math.cos(T * 12) * .004, .03, FZ + math.sin(T * 12) * .004]
        mg = [FX, .03, FZ]
    elif act == 'tapoter':                             # petits coups du doigt sur le bout
        bx = FX + lib * (LONG / 2 + .004)
        md = [bx, .028 + abs(math.sin(T * 16)) * .01, FZ]
        mg = [FX - lib * .03, .028, FZ]
    if MAIN['feu'] and t is not None and t['quoi'] == 'shit':   # main gauche : le briquet sous le shit
        mg = [hx - .006, md[1] - .045, hz + .01]
    if ETAT.get('pouces_t', 0) > 0:                    # la transition : les pouces rentrent le bord
        ETAT['pouces_t'] -= dt
        u = 1.0 - ETAT['pouces_t'] / .45
        zz = FZ + .012 - .02 * u
        md = [FX + LONG * .28, .024, zz]
        mg = [FX - LONG * .28, .024, zz]
    if ETAT.get('presse_t', 0) > 0:                    # coller : le doigt presse tout le long
        ETAT['presse_t'] -= dt
        u = 1.0 - ETAT['presse_t'] / .7
        md = [FX - LONG / 2 + LONG * u, .029, FZ - .004]
        mg = [FX - LONG / 2 - .01, .026, FZ]
    v = ETAT.get('verse')
    if v is not None:                                  # verser : la main passe le long de la feuille
        u = min(1.0, v['t'] / v['dur'])
        md = [FX + (-.36 + .72 * u) * LONG, .055 if t is not None and t.get('obj') == 'grinder' else .042, FZ + .004]
    if F['posee'] and F['transition'] is None and act is None and F['forme'] > .05 and t is None \
            and MAIN['survol'] == 'feuille' and MAIN['drag'] is None:
        mg = [FX - LONG / 2 + .02, _hauteur_sous(FX - LONG / 2 + .02, FZ) + EPAISSEUR_MAIN, FZ]
    # --- la feuille : posée, à la bouche, à la verticale (tasser), ou montrée à la fin
    fe = ETAT['feuille'].e
    vert = ETAT.get('vert_u', 0.0)
    cible_v = 1.0 if act == 'tasser_v' else 0.0
    vert += (cible_v - vert) * min(1.0, dt * 7)
    if abs(vert - cible_v) < .002:
        vert = cible_v
    ETAT['vert_u'] = vert
    haut_w = None
    if F['posee']:
        if fin is not None:
            fin['t'] += dt
            u = min(1.0, fin['t'] / .8)
            e_ = u * u * (3 - 2 * u)
            tgt = Vec3(-FX0, .11, -.07 - FZ0)
            fe.position = fe.position + (tgt - fe.position) * min(1, dt * 6)
            fe.rotation = Vec3(-20 * e_, math.sin(T * 1.3) * 12 * e_, 0)
            md = [.075, .1, -.075]
            mg = [-.075, .1, -.075]
            if fin.get('rate'):
                F['c_anim'] = None
                ETAT['_fk'] = None
                ETAT['feuille'].ecrire(max(0.0, 1 - u * 1.2), F['colle_haut'], F['mouille'])
                if int(T * 10) != int((T - dt) * 10):
                    _miettes(FX + rng.uniform(-.05, .05), FZ, '#8a6a3a', 3)
            if fin['t'] >= 1.0 and not fin.get('carte'):
                fin['carte'] = True
                if fin.get('rate'):
                    ETAT['fin'] = None
                    sortir(range_tout=False)
                    return
                _carte_note(fin['crit'], fin['note'], fin['o'])
        elif F['bouche']:
            jx = ETAT.get('jx', 0.0)
            u = min(1.0, ETAT.get('bouche_u', 0.0) + dt / .45)
            ETAT['bouche_u'] = u
            e_ = u * u * (3 - 2 * u)
            fe.rotation = Vec3(-150 * e_, 0, 0)                 # on le tourne : la bande de colle face à la langue
            pc = (FX0, YJ, FZ0)
            dep = np.array((FX, YJ, FZ))
            cible = dep + (np.array((jx + BOUCHE[0], BOUCHE[1], BOUCHE[2])) - dep) * e_
            fe.position = fe.position + Vec3(*(cible - _monde(fe, pc)))
            md = [cible[0] + LONG * .47, cible[1] - .006, cible[2] - .004]
            mg = [cible[0] - LONG * .47, cible[1] - .006, cible[2] - .004]
        elif vert > 0:
            # debout sur son tonc, le bout ouvert en haut : on garde le bas du joint sur le plateau
            b = F['tonc']['bout'] if F['tonc'] is not None else -lib
            p_bas = (FX0 + b * LONG / 2, YJ, FZ0)
            p_haut = (FX0 - b * LONG / 2, YJ, FZ0)
            for sg in (1, -1):
                fe.rotation = Vec3(0, 0, sg * 62 * vert)          # incliné (on voit bien le bout ouvert)
                if _monde(fe, p_haut)[1] >= _monde(fe, p_bas)[1] - 1e-5:
                    break
            cible = np.array((FX + b * LONG / 2 * (1 - vert * .25), YJ + vert * .004, FZ))
            fe.position = fe.position + Vec3(*(cible - _monde(fe, p_bas)))
            haut_w = _monde(fe, p_haut)
            mid = _monde(fe, (FX0, YJ, FZ0))
            mg = [mid[0] - .012, mid[1], mid[2] - .008]
        else:
            ETAT['bouche_u'] = 0.0
            tgt = Vec3(FX - FX0, 0, FZ - FZ0)
            fe.position = fe.position + (tgt - fe.position) * min(1, dt * 12)
            fe.rotation = fe.rotation * max(0.0, 1 - dt * 12)
    # --- tasser à la verticale : l'outil (tige du Clipper ou filtre de la clope) pousse dans le bout
    outil_e = None
    if act == 'tasser_v' and haut_w is not None:
        bob = abs(math.sin(T * 9)) * .014
        outil_pos = Vec3(haut_w[0], haut_w[1] + .004 + bob, haut_w[2])
        md = [outil_pos.x + .008, outil_pos.y + .026, outil_pos.z - .004]
        outil_e = outil_pos
        dd = np.array([.9, -.05, -.42])
    # --- jamais à travers les objets
    if fin is None and not F['bouche']:
        md[1] = max(md[1], _hauteur_sous(md[0], md[2], sauf) + EPAISSEUR_MAIN * .8)
        mg[1] = max(mg[1], _hauteur_sous(mg[0], mg[2]) + EPAISSEUR_MAIN * .8)
    ETAT['mdy'] = ETAT.get('mdy', md[1]) + (md[1] - ETAT.get('mdy', md[1])) * min(1.0, dt * 18)
    md[1] = max(ETAT['mdy'], md[1] - .004)
    for cle_m, cible in (('md_l', md), ('mg_l', mg)):  # mains lissées : jamais de saut
        p = ETAT.get(cle_m)
        if p is None:
            p = list(cible)
        kk = min(1.0, dt * (30 if cle_m == 'md_l' else 16))
        for i in range(3):
            p[i] += (cible[i] - p[i]) * kk
        ETAT[cle_m] = p
    md, mg = ETAT['md_l'], ETAT['mg_l']
    pd, pg = _poses()
    _poser_main(True, pd, md, dd, s)
    _poser_main(False, pg, mg, dg, s)
    # --- les objets posés glissent vers leur place (posés, poussés, déplacés), et s'éclairent au survol
    sv = MAIN['drag'] or MAIN['survol']
    for nom, o in OBJ.items():
        if not o['present'] or not o['e'].enabled:
            continue
        if t is not None and t.get('obj') == nom:
            continue
        lift = 0.0
        if MAIN['drag'] == nom:
            lift = max(.012, _hauteur_sous(o['x'], o['z'], nom) - .006 + .006)
        tgt = Vec3(o['x'], o['y'] + lift, o['z'])
        o['e'].position = o['e'].position + (tgt - o['e'].position) * min(1.0, dt * 20)
        if nom == 'grinder' and act == 'grinder':
            o['e'].x += math.sin(T * 40) * .0006
        if o['e'].rotation_z != 0 and nom == 'grinder':
            o['e'].rotation = Vec3(0, 0, 0)
    _surbrillance(sv, t)
    # --- objet tenu : petit modèle dans la main, ou l'objet lui-même qui suit la main
    cle = _cle_tenu(t) if t is not None else None
    for kk_, e in _TENU.items():
        if kk_ != cle and e.enabled:
            e.enabled = False
    if cle is not None:
        e = _modele_tenu(cle)
        e.enabled = True
        ey = max(md[1] - .004, _hauteur_sous(md[0], md[2]) + .004)
        e.position = Vec3(md[0], ey, md[2] + .002)
        e.rotation = Vec3(0, 0, 0)
        e.scale = 1.0
        if cle == 'pincee':
            q = t['q']
            if v is not None:
                q *= max(.15, 1 - v['t'] / v['dur'])
            e.scale = .5 + min(1.4, q / 1.6)
        elif cle == 'tete':
            q = t['q'] * (max(.1, 1 - v['t'] / v['dur']) if v is not None else 1)
            e.scale = .5 + q * .6
        elif cle == 'clope':
            if act == 'tasser_v' and outil_e is not None:
                e.position = outil_e + Vec3(0, .028, 0)
                e.rotation = Vec3(-90, 0, 0)
            else:
                e.rotation = Vec3(0, 20, (T * 600) % 360 if act == 'casser' else 0)
            e.scale = Vec3(1, 1, max(.4, t['reste'] / 2.0)) if act != 'tasser_v' else 1
        elif cle == 'feuille':
            a = 0.0 if t['colle_haut'] else 180.0
            ETAT['flip_a'] = ETAT.get('flip_a', 0.0) + (a - ETAT.get('flip_a', 0.0)) * min(1.0, dt * 14)
            e.rotation = Vec3(ETAT['flip_a'], 0, 0)
            e.y = max(e.y, md[1] - .006)
        elif cle.startswith('tonc_'):
            e.rotation = Vec3(90, 0, 0)
    if t is not None and t.get('obj') in PHYSIQUES:
        o = OBJ[t['obj']]
        o['e'].enabled = True
        tgt = Vec3(md[0], md[1] - o['h'] * .62, md[2] + .006)   # serré entre les doigts
        rot = Vec3(0, 0, 0)
        if t['obj'] == 'briquet':                      # le capot (la flamme) vers l'avant : on la voit
            tgt = Vec3(md[0], md[1] - o['h'] * .62, md[2] + .014)
            rot = Vec3(0, 180, 0)
        if t['obj'] == 'grinder' and v is not None:   # renversé au-dessus de la feuille, on tapote
            tgt = Vec3(md[0], .07, md[2] + .01)
            rot = Vec3(0, 0, 115 + math.sin(T * 30) * 6)
        if t['obj'] == 'briquet':
            if act == 'tasser_v' and outil_e is not None:   # la tige du Clipper pousse dans le bout
                tgt = outil_e + Vec3(0, .036, 0)
                rot = Vec3(-90, 0, 0)
        if t['obj'] == 'shit' and act == 'effriter':
            rot = Vec3(0, (T * 200) % 360, 0)
            ob = _inv('shit')
            if ob is not None:
                o['e'].scale = max(.35, (ob.cl / 10.0) ** (1 / 3.0))
        o['e'].position = o['e'].position + (tgt - o['e'].position) * min(1.0, dt * 25)
        o['e'].rotation = rot
    # --- le grinder : couvercle qui s'ouvre / se ferme, ce qu'il y a dedans
    _anim_grinder(dt, mg)
    # --- le feu
    fl = ETAT['flamme']
    if MAIN['feu'] and t is not None:
        fl.enabled = True
        if t['quoi'] == 'shit':
            bg = ETAT['briquet_g']
            bg.enabled = True
            OBJ['briquet']['e'].enabled = False
            bg.position = Vec3(mg[0], mg[1] - .012, mg[2] + .006)
            bg.rotation = Vec3(0, 180, 0)
            fl.position = bg.position + Vec3(0, .017, .031)
        else:
            fl.position = OBJ['briquet']['e'].position + Vec3(0, .017, .031)
        fl.scale = 1.35 + math.sin(T * 30) * .15
        _feu(dt)
    # --- la braise au bout (allumage)
    br = ETAT['braise']
    al = ETAT.get('allume', 0.0)
    br.enabled = F['posee'] and al > .05
    if br.enabled:
        if fin is not None:
            br.position = Vec3(*_monde(fe, (FX0 + lib * (LONG / 2 + .001), YJ, FZ0)))
        else:
            br.position = Vec3(*bout_w)
        br.scale = .4 + .6 * min(1.0, al) + (math.sin(T * 7) * .08 if al >= 1 else 0)
    # --- la langue
    ETAT['langue'].enabled = F['bouche'] and ETAT.get('bouche_u', 0) > .8
    if ETAT['langue'].enabled:                          # la langue sort du bas de l'écran et touche la colle
        lk = abs(math.sin(T * 11))
        p_ = np.array(BOUCHE) - LANGUE_DIR * (.041 - lk * .004)
        ETAT['langue'].position = Vec3(*p_)
        ETAT['langue'].rotation = Vec3(-32 - lk * 5, 0, 0)
    # --- repères des endroits où poser (bouts de la feuille)
    rp = ETAT['reperes']
    montrer = []
    if F['posee'] and t is not None and fin is None:
        if t['quoi'] == 'tonc' and F['tonc'] is None and F['transition'] is None:
            montrer = [('bout_g', FX - LONG / 2 - .004), ('bout_d', FX + LONG / 2 + .004)]
        elif F['colle'] is not None and (t['quoi'] == 'briquet' or (t['quoi'] == 'clope' and F['bout'] != 'capuchon')):
            montrer = [('bout', bout_w[0] + lib * .006)]
    for i, e in enumerate(rp):
        if i < len(montrer) and act != 'tasser_v':
            nom, x_ = montrer[i]
            e.enabled = True
            e.position = Vec3(x_, .022 + math.sin(T * 4) * .002, FZ)
            e.rotation = Vec3(0, 0, 90)
            e.scale = 1.35 if MAIN['survol'] == nom else 1.0
        elif e.enabled:
            e.enabled = False
    # --- capuchon, tonc qui glisse dans la feuille
    if F['posee']:
        cap = ETAT['capuchon']
        cap.enabled = F['colle'] is not None and F['capuchon'] > .05
        if cap.enabled:
            cap.position = Vec3(FX0 + lib * (LONG / 2 + .002), YJ + .0012, FZ0)
            cap.rotation = Vec3(0, 0 if lib > 0 else 180, 0)
            cap.scale = Vec3(min(1.0, F['capuchon']), 1.08, 1.08)
        g_ = ETAT.get('tonc_glisse', 0.0)
        if g_ > 0 and ETAT.get('tonc_vis') is not None:
            ETAT['tonc_glisse'] = max(0.0, g_ - dt / .35)
            _place_tonc(ETAT['tonc_vis'], _courbure())
    _maj_feuille(dt)
    _anim_miettes(dt)
    ETAT['t_tas'] = ETAT.get('t_tas', 0.0) - dt
    if ETAT['t_tas'] <= 0:
        ETAT['t_tas'] = .1
        _maj_tas()


def _surbrillance(sv, t):
    """l'objet visé s'éclaire ; en vert si poser dessus ce qu'on tient fait quelque chose."""
    q = t['quoi'] if t is not None else None
    for nom, o in OBJ.items():
        if nom == sv:
            want = (1.12, 1.4, 1.12) if (q is not None and _combinable(q, nom)) else (1.32, 1.3, 1.2)
        else:
            want = (1, 1, 1)
        if o.get('_hl') != want:
            o['e'].setColorScale(*want, 1)
            o['_hl'] = want
    fe = ETAT['feuille'].e
    if sv in ('feuille', 'bout', 'bout_g', 'bout_d'):
        want = (1.0, 1.18, 1.0) if (q is not None and _combinable(q, sv)) else (1.12, 1.12, 1.06)
    else:
        want = (1, 1, 1)
    if ETAT.get('_hlf') != want:
        fe.setColorScale(*want, 1)
        ETAT['_hlf'] = want


def _anim_grinder(dt, mg):
    o = OBJ['grinder']
    h = ETAT.get('grinder_haut')
    if h is None:
        return
    h.enabled = o['present'] and o['e'].enabled
    GR['bump'] = max(0.0, GR.get('bump', 0.0) - dt)
    ouvert = GR['ouvert'] or GR['bump'] > .15
    GR['anim'] = GR.get('anim', 0.0) + ((1.0 if ouvert else 0.0) - GR.get('anim', 0.0)) * min(1.0, dt * 9)
    u = GR['anim']
    p = o['e'].position
    tenu = MAIN['tient'] is not None and MAIN['tient'].get('obj') == 'grinder'
    ferme = Vec3(p.x, p.y + .022, p.z)
    if tenu:
        ouv = Vec3(mg[0], mg[1] - .006, mg[2] + .012)          # le couvercle dans l'autre main
    else:
        ouv = Vec3(p.x - .062, .0, p.z + .008)                 # posé à côté
    pos = ferme + (ouv - ferme) * u
    pos.y += math.sin(math.pi * u) * .03
    h.position = pos
    if u < .5:
        r = o['e'].rotation
        h.rotation = Vec3(r.x, GR['angle'], r.z)
    else:
        h.rotation = Vec3(0, GR['angle'], 0)
    m0, m1 = ETAT['moulu']
    plein = GR['contenu'] > 0 and o['e'].enabled
    m0.enabled = plein and GR['finesse'] < .35
    m1.enabled = plein and GR['finesse'] >= .35
    if plein:
        sc = .6 + min(1.0, GR['contenu']) * .4
        m0.scale = m1.scale = sc


def _maj_grinder_haut(suivre=False):
    _anim_grinder(0.0, ETAT.get('mg_l') or [-.13, .03, -.11])


def _courbure():
    if not F['posee']:
        return 0.0
    if F['colle'] is not None:
        return 1.0
    if F['transition'] is True:
        return .62 + .36 * min(1.0, F['remonte'])
    c = .38 * min(1.1, F['forme'])
    if MAIN['act'] == 'rouler':
        c += math.sin(ETAT['t'] * 9.0) * .05
    return max(0.0, c)


def _maj_feuille(dt=0.0):
    if not F['posee'] or (ETAT.get('fin') or {}).get('rate'):
        return
    c = _courbure()
    ca = F.get('c_anim')
    if ca is not None:                                 # transitions animées (pouces, collage, feuille qui se rouvre)
        a, b, u = ca
        u = min(1.0, u + dt / .4)
        F['c_anim'] = (a, b, u) if u < 1 else None
        c = a + (b - a) * (u * u * (3 - 2 * u))
    m = F['mouille']
    key = (round(c, 3), F['colle_haut'], None if m is None else tuple(round(v, 1) for v in m))
    if ETAT.get('_fk') != key:
        ETAT['_fk'] = key
        ETAT['feuille'].ecrire(c, F['colle_haut'], m)
        if ETAT.get('tonc_vis') is not None:
            _place_tonc(ETAT['tonc_vis'], c)
        ETAT['c_vue'] = c


def _vider_tas():
    for e in ETAT.get('tas_e', []):
        destroy(e)
    ETAT['tas_e'] = []
    ETAT['_tas_k'] = None


def _maj_tas(force=False):
    if F is None or not F['posee']:
        if ETAT.get('tas_e'):
            _vider_tas()
        return
    c = ETAT.get('c_vue', _courbure())
    k = (round(F['tabac'], 1), round(F['beuh'], 1), round(F['shit'], 1), round(F['mix'], 1), round(c, 2),
         round(F['finesse'], 1))
    if not force and ETAT.get('_tas_k') == k:
        return
    _vider_tas()
    ETAT['_tas_k'] = k
    if F['transition'] is True or c > .5:
        return
    r = random.Random(7 if MAIN['act'] != 'melanger' else int(ETAT['t'] * 6))
    mb = _mb()
    comp = max(.18, 1.0 - c * 1.7)
    mixe = min(1.0, F['mix'])
    parts = (('tabac', ('#8a5a2a', '#6a4220'), -.035, .0042), ('beuh', ('#5f9a3a', '#4a7a2a'), .0, .0045),
             ('shit', ('#4a2f18', '#3a2412'), .03, .0033))
    for cle, cols, cx, taille in parts:
        q = F[cle]
        if q <= 0:
            continue
        n = min(260, int(q * 55) + 3)
        tl = taille * (1.6 - F['finesse'] * .8 if cle == 'beuh' else 1.0)
        for i in range(n):
            u = r.uniform(-LONG * .42, LONG * .42)
            u = u * mixe + (cx + r.gauss(0, .02)) * (1 - mixe)
            v = r.gauss(0, LARG * .13) * comp
            hy = .0015 + max(0.0, (1 - abs(v) / (LARG * .3))) * min(.008, q * .002) * r.random() + c * .007
            mb.box((FX0 + u, hy + FY0 + .0008, FZ0 + v), (tl, tl * .6, tl * .8), cols[i % 2])
    e = _ent(mb, 'tas', parent=ETAT['feuille'].e)
    ETAT['tas_e'].append(e)


def _place_tonc(e, c):
    tc = F['tonc']
    if tc is None:
        return
    b = tc['bout']
    g_ = ETAT.get('tonc_glisse', 0.0)
    kk = max(0.0, (c - .5) / .5)
    e.position = Vec3(FX0 + b * (LONG / 2 - .011 + .04 * g_), FY0 + .0079 + c * .0023 - kk * .0018, FZ0 - (1 - c) * .004)
    e.rotation = Vec3(0, 90 * b, 0)
    e.scale = 1 - .15 * kk


def _maj_tonc_visuel(c=None):
    e = ETAT.get('tonc_vis')
    if e is not None:
        destroy(e)
        ETAT['tonc_vis'] = None
    if F is None or not F['posee'] or F['tonc'] is None:
        return
    c = _courbure() if c is None else c
    e = _ent(_m_tonc(F['tonc']['forme']), 'tonc_vis', parent=ETAT['feuille'].e)
    ETAT['tonc_vis'] = e
    _place_tonc(e, c)


def _miettes(x, z, col, n):
    pool = ETAT['miettes']
    for _ in range(min(n, 16)):
        libre = next((m for m in pool if not m.enabled), None)
        if libre is None:
            if len(pool) >= 90:
                return
            mb = _mb()
            mb.box((0, 0, 0), (.003, .002, .0025), '#ffffff')
            libre = _ent(mb, 'miette')
            pool.append(libre)
        libre.enabled = True
        libre.setColorScale(color.hex(col))
        libre.position = Vec3(x + rng.uniform(-.008, .008), .045, z + rng.uniform(-.008, .008))
        libre.vy = 0.0
        libre.vie = 1.0


def _anim_miettes(dt):
    for m in ETAT['miettes']:
        if not m.enabled:
            continue
        m.vy -= dt * 2.6
        m.y = max(.008, m.y + m.vy * dt)
        m.vie -= dt
        if m.vie <= 0:
            m.enabled = False


# ---------------------------------------------------------------------------------------------- résultat et NOTE
def _notes():
    """la note du joint : chaque critère sur 1, puis /20."""
    tot = F['tabac'] + F['beuh'] + F['shit']
    crit = []
    crit.append(('Forme', F['roule_ok'] if F['roule_ok'] is not None else .3))
    crit.append(('Serrage', F['serre_ok'] if F.get('serre_ok') is not None else .4))
    crit.append(('Collage', F['colle'] or 0.0))
    tq = 0.0
    if F['tonc'] is not None:
        tq = F['tonc']['q']
    crit.append(('Tonc', tq))
    if F['beuh'] > .05:
        crit.append(('Grind', min(1.0, F['finesse'] / .8)))
    if F['beuh'] + F['shit'] > .05 and F['tabac'] > .05:
        crit.append(('Mélange', min(1.0, F['mix'] / .8)))
    crit.append(('Remplissage', max(0.0, 1.0 - abs(tot - 2.6) / 2.6)))
    ta = F['tasse']
    bien_tasse = 1.4 <= ta <= 2.4
    if F['bout'] == 'capuchon':
        bq = 1.0 if bien_tasse else (.75 if ta < 1.4 else .55)
    else:
        bq = .65 if bien_tasse else (.45 if ta >= 1.0 else .25)
    crit.append(('Bout', bq))
    if F['renverse'] > 0:
        crit.append(('Propreté', max(0.0, 1.0 - F['renverse'] * 2)))
    note = sum(v for _, v in crit) / len(crit)
    return crit, note


def _creer_objet(note):
    mg = G.magasin
    j = G.joueur
    dose = F['beuh'] + 1.2 * F['shit']
    total = dose + F['tabac']
    q = dict(reg=F['roule_ok'] if F['roule_ok'] is not None else .3,
             serre=F['serre_ok'] if F.get('serre_ok') is not None else .4,
             colle=F['colle'] or 0.0, tonc=F['tonc'], finesse=F['finesse'], mix=F['mix'], bout=F['bout'],
             tasse=F['tasse'], note=note)
    if total <= .05:
        _dire_soi("*roule une feuille vide. Bravo l'artiste*", 1.8)
        return None
    if dose > .05:
        o = mg.Objet(JOINT_M, (j.x, 1, j.z), paye=True)
        taffes = max(2, min(14, int(round(2 + total * 1.6))))
        if F['finesse'] < .3 and F['beuh'] > .3:
            taffes = max(2, int(taffes * .7))
        o.cl = taffes
        # mieux il est roulé, plus il tape : x0,6 pour un joint raté ... x1,4 pour un chef-d'oeuvre
        o.puissance = dose * 2.5 / taffes * (.6 + .8 * note)
        o.part_shit = 1.2 * F['shit'] / max(1e-6, dose)        # beuh / shit / les deux : des effets différents
        o.cl0 = taffes
        o.q = q
        o.pur = F['tabac'] < .05
    else:
        o = mg.Objet(CLOPE_R, (j.x, 1, j.z), paye=True)
        o.bouffees = max(2, min(9, int(round(2 + F['tabac'] * 2.2 * (.6 + .4 * q['serre'])))))
        o.prestige = .45 + niveau() * .08 + note * .3
        o.marque = 'roulée main'
        o.q = q
    o.note20 = round(note * 20, 1)
    return o


def _finir(allume):
    """fin : on lève le joint pour le regarder, la note s'affiche, puis il part dans ta poche (ou à la bouche, allumé)."""
    MAIN['act'] = None
    _feu_off()
    if (F['colle'] or 0.0) <= 0.0:
        _verdict("Il se déroule dès que tu le lâches... tout tombe.", '#ff7b6b')
        _dire_soi("Il s'ouvre ! Pourquoi il s'ouvre ?!", 2.0)
        _rendre(.4)
        ETAT['skill_xp'] += 3
        F['fini'] = True
        _vider_tas()
        ETAT['fin'] = dict(t=0.0, rate=True)
        return
    crit, note = _notes()
    o = _creer_objet(note)
    ETAT['skill_xp'] += 5 + note * 14
    ETAT['roules'] += 1
    F['fini'] = True
    if o is not None:
        if allume:
            o.allumee = True
            ETAT['allume'] = 1.0
            _son('briquet', .7)
        _faire_place()
        if not G.magasin.ajouter(o):
            _dire_soi("Plus de place dans mes poches...", 1.6)
        else:
            G.combat.madness(int(20 + note * 80), 'Rouler un joint' if o.p is JOINT_M else 'Rouler une clope')
            G.competences.gagner_xp('debrouille', 3)
            G.joueur.dire(_commentaire(o, note), 2.6)
    ETAT['fin'] = dict(t=0.0, crit=crit, note=note, o=o)


def _carte_note(crit, note, o):
    """la carte de notation (clic ou Espace pour continuer)."""
    from ursina import Entity as E_
    if ETAT['note_ui'] is not None:
        destroy(ETAT['note_ui'])
    p = ETAT['note_ui'] = E_(parent=camera.ui, z=-.5)
    h = .2 + .034 * len(crit) + .12
    E_(parent=p, model='quad', scale=(.64, h), color=color.rgba(.05, .05, .08, .9))
    y0 = h / 2 - .045
    n20 = round(note * 20, 1)
    titre = 'Joint roulé main' if (o is not None and o.p is JOINT_M) else 'Clope roulée'
    mention = ("Chef-d'œuvre" if note >= .9 else 'Très propre' if note >= .75 else 'Correct' if note >= .55
               else 'Bancal' if note >= .35 else 'Catastrophe')
    Text('%s : %s / 20' % (titre, ('%g' % n20).replace('.', ',')), parent=p, origin=(0, 0), y=y0, scale=1.4,
         color=color.hex('#7dffb0' if note >= .75 else '#ffd166' if note >= .5 else '#ff7b6b'))
    Text(mention, parent=p, origin=(0, 0), y=y0 - .045, scale=1.0, color=color.rgba(1, 1, 1, .8))
    for i, (nom, v) in enumerate(crit):
        y = y0 - .1 - i * .034
        Text(nom, parent=p, origin=(-.5, 0), x=-.28, y=y, scale=.8, color=color.white)
        E_(parent=p, model='quad', scale=(.26, .016), x=.1, y=y, color=color.rgba(1, 1, 1, .12))
        E_(parent=p, model='quad', origin=(-.5, 0), scale=(.26 * max(0.02, min(1.0, v)), .016), x=-.03, y=y,
           color=color.hex('#7dffb0' if v >= .75 else '#ffd166' if v >= .45 else '#ff7b6b'), z=-.01)
        Text('%d' % round(v * 20), parent=p, origin=(.5, 0), x=.29, y=y, scale=.7, color=color.rgba(1, 1, 1, .7))
    yb = y0 - .1 - len(crit) * .034 - .01
    if o is not None and o.p is JOINT_M:
        Text('Puissance : x%s  (mieux il est roulé, plus il tape)' % ('%.1f' % (.6 + .8 * note)).replace('.', ','),
             parent=p, origin=(0, 0), y=yb, scale=.75, color=color.hex('#c9d6ff'))
    Text('Clic ou Espace pour continuer', parent=p, origin=(0, 0), y=yb - .035, scale=.65, color=color.rgba(1, 1, 1, .5))
    ETAT['bulle'].enabled = False
    ETAT['jauge'].enabled = False


# ---------------------------------------------------------------------------------------------- pour les tests automatiques
def auto(etapes='tout', colle_haut=True, transition_ok=True, tasser=True):
    """joue le mini-jeu tout seul (sans souris) en appelant les vraies fonctions. Renvoie la note (ou None)."""
    def survol(nom):
        MAIN['survol'] = nom
        MAIN['x'], MAIN['z'] = _centre(nom) if nom else (.0, -.15)
        MAIN['hx'], MAIN['hz'] = MAIN['x'], MAIN['z']

    def pas(n=1, dt=1 / 20.0):
        for _ in range(n):
            ETAT['t'] += dt
            _verse(dt)
            _visuels(dt)

    def tenir(r_=False, sp=False, n=10, dt=1 / 20.0):
        for _ in range(n):
            ETAT['t'] += dt
            _actions(dt, r_, sp)
            _visuels(dt)
        _actions(dt, False, False)

    def finir_verse():
        while ETAT.get('verse') is not None:
            pas()

    survol('carnet'); _prendre('carnet')
    if MAIN['tient']:
        MAIN['tient']['colle_haut'] = colle_haut
    survol(None); _poser_sur(None, FX0, FZ0); pas(4)
    if etapes == 'feuille':
        return None
    if OBJ['tabac']['present']:
        survol('tabac'); _prendre('tabac'); tenir(sp=True, n=14); survol('feuille'); _poser_sur('feuille', FX, FZ)
        finir_verse()
    if OBJ['beuh']['present'] and OBJ['grinder']['present']:
        survol('beuh'); _prendre('beuh'); survol('grinder'); _poser_sur('grinder', 0, 0); pas(12)
        survol('grinder'); tenir(r_=True, n=66)
        survol('grinder'); _prendre('grinder'); _clic_droit(0, 0); pas(6)
        survol('feuille'); _poser_sur('feuille', FX, FZ); finir_verse()
        survol(None); _poser_sur(None, .2, -.12); pas(4)
    if OBJ['shit']['present']:
        survol('shit'); _prendre('shit')
        MAIN['tient']['chauffe'] = .7
        survol('feuille'); tenir(sp=True, n=12); survol(None); _poser_sur(None, .1, .1)
    survol('feuille'); tenir(sp=True, n=24)
    if etapes == 'tas':
        return None
    survol('carton'); _prendre('carton'); tenir(sp=True, n=29)
    survol('bout_g'); _poser_sur('bout_g', 0, 0); pas(8)
    if MAIN['tient'] is not None:
        survol(None); _poser_sur(None, 0, .1)
    if etapes == 'tonc':
        return None
    survol('feuille'); tenir(r_=True, n=int(.88 / ((.32 + .04 * niveau()) / 20)))
    if etapes == 'gouttiere':
        return None
    for essai in range(8):
        survol('feuille'); _touche_t()
        if QTE['actif']:
            QTE['pos'] = sum(QTE['zone']) / 2 if transition_ok else 0.0
            _touche_t()
        pas(9)
        if F['transition'] or not transition_ok or F['dechiree']:
            break
        F['forme'] = .9
    if etapes == 'transition' or not F['transition']:
        return None
    survol('feuille'); tenir(r_=True, n=int(1.0 / ((.4 + .05 * niveau()) / 20)))
    if etapes == 'roule':
        return None
    survol('feuille'); _touche_l()
    if F['bouche']:
        for passe in range(3):                        # on passe la langue d'un bout à l'autre
            for i in range(40):
                u = i / 39.0 if passe % 2 == 0 else 1 - i / 39.0
                MAIN['x'] = -.12 + .24 * u
                ETAT['t'] += .05
                _lecher(.05)
                _visuels(.05)
            if sum(1 for v in F['mouille'] if .5 <= v <= 1.8) / len(F['mouille']) >= .9:
                break
        if etapes == 'lecher':
            return None
        _actions(.05, False, True)
        _actions(.05, False, False)
        pas(16)
    if etapes == 'colle':
        return None
    if tasser and OBJ['briquet']['present'] and ETAT.get('clipper'):
        survol('briquet'); _prendre('briquet'); survol('bout'); tenir(sp=True, n=36)
        if etapes == 'tasser':
            return None
        survol(None); _poser_sur(None, -.22, -.12); pas(6)
    survol('bout'); tenir(r_=True, n=26)
    return _notes()[1]


def _faire_place():
    """poches pleines : on pose à côté de soi le grinder (ou les feuilles, le tabac...) pour garder le joint en main."""
    import math as _m
    mg = G.magasin
    if len(mg.INV) < mg.MAX_INV:
        return
    for key in ('grinder', 'feuilles', 'puebla', 'shit', 'beuh'):
        o = next((x for x in mg.INV if x.p is not None and x.p.key == key), None)
        if o is not None:
            mg.retirer(o)
            j = G.joueur
            a = _m.radians(j.yaw + 70)
            o.etat = 'sol'
            o.montrer(True)
            o.ent.scale = 1
            o.ent.position = Vec3(j.x + _m.sin(a) * .6, 0, j.z + _m.cos(a) * .6)
            _dire_soi("*pose %s à côté de lui*" % ('le grinder' if key == 'grinder' else 'ses affaires'), 1.4)
            return



def _commentaire(o, note):
    if o.p is CLOPE_R:
        return rng.choice(["Une petite roulée. Artisanale.", "*admire sa clope roulée*", "Pas mal pour une roulée."])
    if note > .8:
        return rng.choice(["Ça, c'est un joint de magazine.", "*regarde son joint comme un diamant*", "Parfait. Je suis un artiste."])
    if note > .5:
        return rng.choice(["Il est correct. Il tient.", "Bon, il est un peu bossu, mais il est à moi.", "Pas mal."])
    return rng.choice(["On dirait une carotte écrasée.", "Il tiendra... peut-être.", "C'est un joint. Techniquement."])


# ---------------------------------------------------------------------------------------------- conseils des gens
# qui sait rouler (probabilité selon l'archétype)
SAVENT = dict(teufeur=.92, punk=.88, skateur=.82, etudiant=.66, hipster=.6, gothique=.55, bobo=.45, vieux_beau=.4,
              influenceur=.3, touriste=.3, sportif=.25, cadre=.22, mamie=.15)
# les secrets du roulage (chacun révèle une vraie mécanique du mini-jeu)
CONSEILS = [
    ('colle', "La bande de colle, elle doit être vers le HAUT quand tu poses la feuille. Si elle est dessous, tu "
              "peux lécher toute la nuit, ça collera jamais. Clic droit pour la retourner avant de la poser."),
    ('chauffe', "Le shit, tu le prends et tu le chauffes un peu au briquet (clic droit maintenu). Après il s'effrite "
                "tout seul au-dessus de la feuille (Espace). Trop chauffer, ça crame et ça pue."),
    ('grinder', "Ta beuh, tu mets une tête dans le grinder, tu le fermes et tu tournes (R). Tu t'arrêtes quand c'est "
                "bien moulu, pas en poudre. Une tête entière dans la feuille, ça brûle n'importe comment."),
    ('ouvrir', "Le grinder, faut l'ouvrir (clic droit) pour verser ce que t'as moulu. Tu le prends, tu l'ouvres, "
               "tu le renverses au-dessus de la feuille."),
    ('melange', "Tu mélanges avec les doigts avant de rouler (Espace sur le tas). Sinon ta première taffe c'est que "
                "du tabac et la dernière, c'est l'espace."),
    ('tonc', "Le tonc, tu prends un carton, tu choisis ta forme (la molette), tu plies puis tu roules (Espace). "
             "Pas trop serré, sinon ça tire pas. Tu le poses à un bout de la feuille."),
    ('formes', "Un W, c'est le tonc des pros. Une spirale toute simple, c'est le tonc du débutant. Mais un tonc "
               "bien roulé, peu importe la forme, c'est ça qui compte."),
    ('rouler', "Rouler, c'est les deux mains, tout doux (R), et tu lâches quand le boudin a une belle forme. "
               "Trop longtemps, ça serre trop et tout déborde."),
    ('doucement', "Si tu forces en roulant, tout tombe sur ton jean et t'as l'air malin. Lâche au bon moment."),
    ('transition', "La transition, c'est le moment où les pouces rentrent le bord sous le tas. C'est une question de "
                   "timing : T au bon moment, pas avant, pas après. Mieux c'est roulé avant, plus c'est facile."),
    ('lecher', "Pour lécher, tu montes le joint à ta bouche (L) et tu passes TOUTE la colle, d'un bout à l'autre "
               "(la souris). Pas trop sur le même endroit, sinon c'est une piscine. Espace pour coller."),
    ('bout', "Le bout, tu le tortilles (R) pour faire un petit capuchon. Ou tu le tasses (Espace). Sinon tout "
             "tombe dans ta poche."),
    ('clope', "Pas de tabac ? Casse une clope ! Tu la prends dans le paquet et tu la tortilles au-dessus de la "
              "feuille (Espace)."),
    ('debout', "Rouler debout, c'est pour les vétérans. Au début, assieds-toi, sinon tes mains tremblent."),
    ('bourre', "Bourré, tes mains tremblent. Roule AVANT de boire, champion."),
    ('pur', "Sans tabac du tout, ça s'appelle un pur. Ça tape. Beaucoup. Fais attention."),
    ('note', "Un joint bien roulé, il tape plus fort. Un joint raté, t'en perds la moitié. Prends ton temps."),
]

MOQUERIES = ["Tu sais pas rouler ? À ton âge ? *rigole*", "Demande à ta mère. Non, attends, demande pas à ta mère.",
             "Rouler ? Je fume pas, moi, je fais du sport. Enfin, je regarde du sport.",
             "Mon petit, la dernière fois que j'ai roulé quelque chose, c'était une crêpe.",
             "C'est comme le vélo. Sauf que ça s'apprend pas en tombant. Enfin, si, un peu.",
             "*te regarde de haut* Moi je fais rouler les autres.", "T'as qu'à regarder un tuto. Ah, y en a pas ? Dommage."]
SAIT_PAS = ["Moi ? Je sais pas rouler. Je fais semblant depuis 2016.", "Je sais pas, j'achète des clopes toutes faites.",
            "Aucune idée. Mais je te soutiens moralement.", "Rouler ? Comme une pelle à tarte ? Non ?"]


def conseil(p):
    """réplique « Tu sais rouler ? » : un vrai conseil, une moquerie, ou rien du tout."""
    ind = p.ind
    r_ = random.Random(hash(ind.get('prenom', '')) + 7)
    sait = r_.random() < SAVENT.get(ind.get('arch', ''), .4)
    G.combat.madness(8, 'Demander comment rouler')
    if not sait:
        return rng.choice(SAIT_PAS), False
    if rng.random() < .3:
        return rng.choice(MOQUERIES), False
    connus = ETAT['conseils']
    restants = [c for c in CONSEILS if c[0] not in connus] or CONSEILS
    cle, txt = rng.choice(restants)
    connus.add(cle)
    ETAT['skill_xp'] += 1.5
    intro = rng.choice(["Écoute bien.", "Bon, je te dis un secret.", "Facile.", "*soupire* Regarde."])
    return intro + " " + txt, True
