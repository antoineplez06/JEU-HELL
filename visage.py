# -*- coding: utf-8 -*-
"""
V30 : LE VISAGE ARTICULÉ.
Avant : le visage était une coque rigide avec des morceaux collés dessus (une ellipse sombre qui s'étirait pour
« ouvrir la bouche »). Maintenant la peau se déforme comme dans les jeux (rig à os + pondérations, recette des
rigs de visage « bones » : mâchoire, lèvres haut / bas, coins, joues, narines, sourcils intérieur / extérieur,
paupières haut / bas) :
  - la MÂCHOIRE tourne autour de l'articulation (devant l'oreille) et emmène le menton, la lèvre du bas, les dents
    du bas, la langue ; elle peut aussi partir de côté (grincer), en avant (« gurning »), serrer (le masséter gonfle) ;
  - de vraies LÈVRES (arc de Cupidon, lèvre du bas plus pleine, intérieur humide qui se voit quand elles s'écartent)
    qui s'arrondissent (o, ou), s'étirent (i), se pincent (m, b, p), passent sous les dents (f, v)... ;
  - des DENTS (haut fixées au crâne, bas sur la mâchoire), une LANGUE, la bouche (cavité sombre) ;
  - joues qui se gonflent / se creusent (taffe), narines qui s'ouvrent / se pincent (reniflement), nez qui se plisse,
    plis du visage qui apparaissent (front, entre les sourcils, nez, sillons nez-bouche), paupières du bas (sourire
    des yeux, plisser), et des détails d'état : poudre sous la narine, yeux injectés, cernes, chewing-gum, snus.
Les « unités d'action » (FACS, Ekman) sont les canaux d'expression ci-dessous : expressions.py et levres.py les
remplissent, expr_locales() en fait les matrices des os (calculées pour tous les persos d'un coup, numpy).
Le shader (rendu.py) mélange jusqu'à 3 os par sommet du visage (le reste suit la tête).
Repère : celui de la tête avant ECH_TETE (x vers la gauche du perso = côté « G » quand x < 0, y en haut, z devant).
"""
import math

import numpy as np

import formes as F
from formes import MB, dark, mix

# ------------------------------------------------------------------------------------------------ les os
NB_OS = 51
SIG, SID, PAG, PAD, COG, COD, IRG, IRD, PUG, PUD = range(10, 20)
(SEG, SED, PBG, PBD, MAC, LVH, LVB, LAN, JOG, JOD, MSG, MSD, NEZ, PLF, PLG, PLN, PNG, PND, POU, GUM, VEI, CER,
 SNU) = range(28, 51)
OS_VISAGE = list(range(10, 20)) + list(range(28, 51))          # tous les os du visage (relatifs à la tête)
_IDX = {o: i for i, o in enumerate(OS_VISAGE)}
NBV = len(OS_VISAGE)

# ------------------------------------------------------------------------------------------------ les canaux (FACS)
(C_SINT_G, C_SINT_D,      # AU1 sourcil intérieur levé (+) / AU4 baissé (-)
 C_SEXT_G, C_SEXT_D,      # AU2 sourcil extérieur levé (+) / baissé (-)
 C_FRONCE,                # AU4 sourcils rapprochés (froncer) 0..1
 C_PAUP_G, C_PAUP_D,      # paupière du haut : -1 écarquillé (AU5) .. 0 .. 1 fermé (AU43)
 C_PAUPB_G, C_PAUPB_D,    # AU7 paupière du bas qui monte 0..1
 C_JOUE_G, C_JOUE_D,      # AU6 joue qui monte (sourire des yeux) 0..1
 C_GONFLE_G, C_GONFLE_D,  # AU34 joue gonflée (+) / creusée (-, on tire sur la clope)
 C_REGX, C_REGY,          # regard
 C_PUPILLE,               # dilatation 0..1 (taz, coke, noir)
 C_NEZ,                   # AU9 nez plissé 0..1
 C_NARINES,               # AU38 narines ouvertes (+) / AU39 pincées (-)
 C_LEVRE_SUP,             # AU10 lèvre du haut relevée (dents du haut visibles) 0..1
 C_COIN_G, C_COIN_D,      # coin de la bouche : + AU12 (sourire) / - AU15 (moue)
 C_ETIRE,                 # AU20 lèvres étirées (+) / AU18 resserrées (-)
 C_AVANCE,                # lèvres projetées en avant (o, ou, ch) 0..1
 C_ENTONNOIR,             # AU22 lèvres en entonnoir (retroussées) 0..1
 C_SERRE,                 # AU8/AU24 lèvres l'une contre l'autre, pincées (m, b, p) 0..1
 C_RENTRE,                # AU28 lèvres rentrées (+) / sorties (-)
 C_LEVRE_INF,             # AU16 lèvre du bas baissée (+, dents du bas) / AU17 menton qui pousse (-, moue)
 C_ECARTE,                # AU25 lèvres entrouvertes, mâchoire fermée (dents serrées visibles) 0..1
 C_MACHOIRE,              # AU26/27 mâchoire ouverte 0..1
 C_MACH_X,                # AU30 mâchoire de côté -1..1
 C_MACH_AV,               # AU29 mâchoire en avant -1..1
 C_SERRE_DENTS,           # AU31 dents serrées (le masséter gonfle) 0..1
 C_LANGUE,                # AU19 langue sortie 0..1
 C_LANGUE_HAUT,           # pointe de la langue en haut (l, t, d, n) 0..1
 C_LANGUE_X,              # langue de côté (elle pousse la joue, le chewing-gum)
 C_BOUCHE_X,              # bouche qui part de côté (rictus) -1..1
 C_SNUS,                  # sachets sous la lèvre (0..4)
 C_MORD,                  # lèvre du bas sous les dents du haut (f, v, se mordre la lèvre) 0..1
 C_GUM,                   # le chewing-gum (0 caché .. 1)
 C_GUM_X,                 # où il est dans la bouche (-1 .. 1)
 C_POUDRE,                # poudre sous la narine 0..1
 C_VEINES,                # yeux injectés 0..1
 C_CERNES,                # cernes 0..1
 C_MASSETER,              # gonflement du masséter en plus (mastication) 0..1
 ) = range(44)
NB_EXPR = 44
EXPR_NOMS = ['sint_g', 'sint_d', 'sext_g', 'sext_d', 'fronce', 'paup_g', 'paup_d', 'paupb_g', 'paupb_d', 'joue_g',
             'joue_d', 'gonfle_g', 'gonfle_d', 'regx', 'regy', 'pupille', 'nez', 'narines', 'levre_sup', 'coin_g',
             'coin_d', 'etire', 'avance', 'entonnoir', 'serre', 'rentre', 'levre_inf', 'ecarte', 'machoire', 'mach_x',
             'mach_av', 'serre_dents', 'langue', 'langue_haut', 'langue_x', 'bouche_x', 'snus', 'mord', 'gum', 'gum_x',
             'poudre', 'veines', 'cernes', 'masseter']
CANAL = {n: i for i, n in enumerate(EXPR_NOMS)}

# ------------------------------------------------------------------------------------------------ le visage (repère tête)
YS = -.112          # la ligne où les lèvres se touchent (stomion)
HW = .054           # demi-largeur de la bouche
P_MAC = np.array([0.0, -.04, -.004])          # l'articulation de la mâchoire (axe x, devant les oreilles)
P_LVH = np.array([0.0, YS + .019, .246])
P_LVB = np.array([0.0, YS - .021, .242])
P_LAN = np.array([0.0, YS - .013, .17])
P_JO = (np.array([-.105, -.074, .212]), np.array([.105, -.074, .212]))
P_MS = (np.array([-.188, -.12, .07]), np.array([.188, -.12, .07]))
P_NEZ = np.array([0.0, -.037, .258])
P_SNU = np.array([-.03, YS + .021, .244])
DY_HAUT = .005      # (historique) les morceaux du haut du visage sont posés .005 plus haut, après l'échelle


def _ech():
    import persos as PS
    return PS.ECH_TETE


def sst(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------------------------------------ la surface du crâne
def _rot_x(deg):
    a = math.radians(deg)
    c, s_ = math.cos(a), math.sin(a)
    return np.array([[1.0, 0, 0], [0, c, -s_], [0, s_, c]])


def nez_formes(sexe, var):
    """V30b : le nez sculpté dans la peau (arête, boule de la pointe, deux ailes, columelle), d'après l'anatomie
    (pointe = la plus en avant, ailes = « deux petites boules sur les côtés », base du nez à peu près aussi large
    que l'écart entre les yeux chez l'adulte ; nez féminin plus fin, pointe plus retroussée, narines plus petites).
    3 nez par sexe (droit, long, retroussé). Liste de (centre, rayons, rotation, douceur du raccord)."""
    F_ = sexe == 'F'
    if F_:
        tip = [(.0, -.0285, .2622, .0108, .0102, .011, -6.0), (.0, -.032, .2628, .0115, .0108, .0118, -2.0),
               (.0, -.0265, .2612, .0102, .0098, .0104, -12.0)][var % 3]
        ar = (.0068, .0062, .03)
        aile_x, aile_r = .0152, (.0088, .0076, .0094)
    else:
        tip = [(.0, -.03, .2654, .0128, .0118, .0128, 0.0), (.0, -.0345, .2668, .0138, .0126, .0136, 4.0),
               (.0, -.0275, .2638, .0122, .0112, .0122, -9.0)][var % 3]
        ar = (.0088, .0076, .034)
        aile_x, aile_r = .0172, (.0104, .0086, .0104)
    x, y, z, rx, ry, rz, inc = tip
    out = []
    # l'arête : un fuseau incliné de la racine (entre les yeux) jusqu'au-dessus de la pointe
    yr, zr = .03, .2552
    yb, zb = y + .008, z + rz - ar[1] * 1.1
    L_ = math.hypot(yr - yb, zr - zb)
    ang = math.degrees(math.atan2(zb - zr, yr - yb))                    # inclinaison vers l'avant en descendant
    out.append(((0.0, (yr + yb) / 2, (zr + zb) / 2 - ar[1] * .15), (ar[0], L_ / 2 + .004, ar[1]), _rot_x(-ang), .009))
    out.append(((x, y, z), (rx, ry, rz), _rot_x(inc), .0068))                  # la boule de la pointe
    for s in (-1, 1):                                                      # les ailes
        out.append(((s * aile_x, y - .0075, z - .0118), aile_r, None, .0066))
    out.append(((0.0, y - .0125, z - .0085), (.0048 if F_ else .0056, .0058, .0098), None, .0075))   # columelle
    return out


def variante_nez(L):
    import persos as PS
    return int(PS._graine(L) * 7) % 3


def _narines(L, nez):
    """les narines : deux ouvertures sombres sous la pointe, entre la columelle et les ailes (elles s'ouvrent quand
    on renifle, se pincent quand on bouche)."""
    sexe = L.get('sexe', 'M')
    fo = nez_formes(sexe, nez)
    (tx, ty, tz), tr, _, _ = fo[1]
    ax = fo[2][0][0]
    mb = MB()
    for s in (-1, 1):
        x = s * abs(ax) * .56
        y = ty - tr[1] * .98
        z = float(peau_z(x, y + .0012, sexe, nez)) - .0048
        M = F.rot_y(-s * 18) @ F.rot_x(-28)
        r_ = (.0032, .0014, .006) if sexe == 'F' else (.0037, .0016, .0068)
        mb.ell((x, y, z), r_, '#2a1418', M=M, seg=10, rings=4)
    mb.Wc = [poids_cst(len(v), (NEZ, 1.0)) for v in mb.V]
    return mb


def _sortie_doux(D, c, Rr):
    """comme persos._sortie (où le rayon parti du centre de la tête SORT de l'ellipsoïde), mais CONTINU : quand le
    rayon passe à côté, la distance retombe doucement au lieu de sauter à 0 (sinon la peau fait une marche au bord
    du nez vu depuis le centre de la tête : facettes sombres)."""
    c = np.asarray(c, float)
    Rr = np.asarray(Rr, float)
    a = np.sum((D / Rr) ** 2, -1)
    b = -2 * np.sum(D * c / Rr ** 2, -1)
    cc = np.sum((c / Rr) ** 2) - 1
    disc = b * b - 4 * a * cc
    t_out = (-b + np.sqrt(np.maximum(disc, 0))) / (2 * a)
    t_et = -b / (2 * a)
    m = np.sqrt(np.maximum(cc - b * b / (4 * a) + 1, 0))
    return np.where(disc >= 0, t_out, t_et - (m - 1) * float(Rr.min()) * 3.0)


def _sortie_r(D, c, Rr, M):
    if M is None:
        return _sortie_doux(D, c, Rr)
    return _sortie_doux(D @ M, np.asarray(c, float) @ M, Rr)


def _reliefs(sexe):
    """V30b : la vraie forme de la tête (plus une boule) : tempes creusées devant les oreilles, creux sous la
    pommette (la courbe en S de la joue vue de profil), angle de la mâchoire (carré chez l'homme), front qui fuit
    un peu, arcade sourcilière, bouche un peu en avant (le « museau »), arrière du crâne.
    Liste de (centre, étendue, amplitude) ; la peau est poussée ou creusée le long du rayon."""
    H = sexe != 'F'
    out = []
    for s in (-1, 1):
        out += [((s * .2, .075, .115), (.058, .075, .085), -.026 if H else -.019),
                ((s * .25, .13, -.04), (.05, .09, .13), -.012 if H else -.01),
                ((s * .148, -.1, .142), (.046, .036, .052), -.0095 if H else -.005),
                ((s * .18, -.168, .035), (.036, .034, .05), .012 if H else .0045),
                ((s * .072, .09, .245), (.05, .011, .03), .0035 if H else .0015)]
    out += [((0.0, .2, .19), (.13, .05, .07), -.007 if H else -.005),
            ((0.0, -.088, .24), (.055, .03, .03), .003),
            ((0.0, .04, -.24), (.13, .1, .06), .01)]
    return out


def relief_en(P, sexe):
    """déplacement (le long du rayon) de la forme de la tête au point P (n, 3)."""
    P = np.asarray(P, float)
    d = np.zeros(P.shape[:-1])
    for c, e, a in _reliefs(sexe):
        d += a * np.exp(-np.sum(((P - np.asarray(c)) / np.asarray(e)) ** 2, -1))
    return d


def _t_crane(D, sexe, r=.27, nez=None):
    import persos as PS
    t = PS._sortie(D, (0, 0, 0), (r * .93, r * .99, r * .95))
    w = np.clip((D[..., 2] - .72) / .16, 0, 1) * np.clip(1 - np.abs(D[..., 0]) / .38, 0, 1)
    so = _sortie_doux
    if sexe == 'F':
        t = PS._smax(t, so(D, (0, -.125, .075), (.158, .125, .162)), .03 - .025 * w)
        t = PS._smax(t, so(D, (0, -.2, .168), (.042, .036, .044)), .02 - .014 * w)
    else:
        t = PS._smax(t, so(D, (0, -.13, .07), (.19, .132, .172)), .03 - .025 * w)
        t = PS._smax(t, so(D, (0, -.205, .162), (.072, .042, .05)), .022 - .015 * w)
    # V30b : les pommettes (os zygomatique + graisse de la joue) : la joue a du volume sous l'oeil, plus haute et
    # plus marquée chez les hommes, plus ronde et plus basse chez les femmes
    for s in (-1, 1):
        if sexe == 'F':
            t = PS._smax(t, so(D, (s * .112, -.052, .128), (.078, .056, .106)), .03)
        else:
            t = PS._smax(t, so(D, (s * .12, -.036, .13), (.074, .046, .104)), .024)
    t = t + relief_en(D * t[..., None], sexe)
    if nez is not None:
        for c, Rr, M, k in nez_formes(sexe, nez):
            t = PS._smax(t, _sortie_r(D, c, np.asarray(Rr, float), M), k)
    return t


# V30b : la VRAIE forme de la tête (méthode Loomis : une boule dont on a « coupé les côtés », un plan de face net
# devant, et la mâchoire comme un bloc qui se resserre vers le menton). La boule d'avant faisait aussi large que
# profond (indice céphalique ~93 : tête ronde) ; une tête réelle fait ~80 % de sa longueur en largeur. On resserre
# donc les côtés et l'arrière du crâne, sans toucher au plan du visage (yeux, nez, bouche restent où ils sont) :
# x' = x * s(z). Appliqué à TOUT ce qui suit la tête (peau, oreilles, cheveux, chapeaux, lunettes) pour que rien ne
# flotte ni ne s'enfonce, au moment où le perso est construit (aucun coût pendant le jeu).
GAB_Z1, GAB_Z0, GAB_A, GAB_PLAT = .26, -.1, .1, .045


def _rp(t):
    """rampe douce 0 -> 1 (smoothstep) : les zones de déformation se raccordent sans cassure."""
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def _gab_s(z):
    t = np.clip((GAB_Z1 - z) / (GAB_Z1 - GAB_Z0), 0, 1)
    S = t * t * (3 - 2 * t)
    dS = np.where((t > 0) & (t < 1), 6 * t * (1 - t), 0.0) * (-1.0 / (GAB_Z1 - GAB_Z0))
    return 1 - GAB_A * S, -GAB_A * dS


# le contour du bas du visage vu de face (demi-largeur visée, repère de construction) : les côtés descendent presque
# droits jusqu'à l'angle de la mâchoire (gonion), puis la ligne de la mâchoire file en biais vers le menton.
# Homme : angle marqué et menton carré ; femme : angle doux, visage en V et menton fin. (Mâchoire ≈ 80 % de la
# largeur des pommettes chez l'homme, ~75 % chez la femme : mesures anthropométriques bigonial / bizygomatique.)
CONTOUR = {'M': [(-.06, None), (-.178, .161), (-.254, .066), (-.272, .035), (-.285, .0)],
           'F': [(-.06, None), (-.16, .16), (-.256, .056), (-.272, .026), (-.284, .0)]}
COIN = {'M': .011, 'F': .014}         # rayon (flou) des angles du contour
COIN_MENTON = {'M': .18, 'F': .27}    # vu de 3/4 : la mâchoire est un coin (étroite devant, large au gonion)
_F2 = {}


def _lisser(v, sig):
    n = max(1, int(3 * sig))
    ker = np.exp(-.5 * (np.arange(-n, n + 1) / sig) ** 2)
    return np.convolve(np.pad(v, n, mode='edge'), ker / ker.sum(), 'valid')


def _largeur_brute(sexe):
    """demi-largeur de la tête vue de face, à chaque hauteur, avant la correction du contour (calculée une fois)."""
    th = np.linspace(1.2, np.pi, 240)
    ph = np.linspace(-.9, .9, 220)                    # le côté droit suffit (symétrie), autour du flanc
    T, P_ = np.meshgrid(th, ph, indexing='ij')
    D = np.stack([np.sin(T) * np.cos(P_), np.cos(T), np.sin(T) * np.sin(P_)], -1).reshape(-1, 3)
    P = D * _t_crane(D, sexe, .27)[:, None]
    P[:, 0] *= _s_f(P[:, 1], sexe)
    P = _traits(P)
    P[:, 0] *= _k_forme(P, sexe, contour=False)
    ys = np.arange(-.3, .0001, .0025)
    i = np.clip(np.round((P[:, 1] + .3) / .0025).astype(int), 0, len(ys) - 1)
    W = np.zeros(len(ys))
    np.maximum.at(W, i, np.abs(P[:, 0]))
    W = np.maximum.accumulate(W)                      # (la largeur ne fait que croître en remontant vers les tempes)
    return ys, _lisser(W, 2.0)


def _table_contour(sexe):
    t = _F2.get(sexe)
    if t is not None:
        return t
    ys, W = _largeur_brute(sexe)
    pts = CONTOUR[sexe]
    y0 = pts[0][0]
    py = [y0] + [p[0] for p in pts[1:]]
    pw = [float(np.interp(y0, ys, W))] + [p[1] for p in pts[1:]]
    T = np.interp(ys, py[::-1], pw[::-1])
    T = _lisser(T, COIN[sexe] / .0025)                # angles adoucis
    f = np.where(ys < y0, T / np.maximum(W, 1e-3), 1.0)
    f = np.clip(f, .45, 1.2)
    f = np.where(W < .02, f[np.argmax(W >= .02)], f)          # tout en bas : on garde le dernier rapport sûr
    r = np.clip((ys - (y0 - .03)) / .03, 0, 1)                # raccord doux avec le haut (pas de cassure à y0)
    f = _lisser(f * (1 - r) + r, 1.5)
    _F2[sexe] = (ys, f, W)
    return _F2[sexe]


def _k_forme(P, sexe, contour=True):
    """facteur de largeur (x' = x * k) en chaque point du repère de construction de la tête."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    s, _ = _gab_s(z)
    # flancs plus plats : le haut du côté (pariétal, tempes) rentre un peu plus que le milieu
    w = GAB_PLAT * _rp((np.abs(x) - .16) / .1) ** 2 * _rp((.17 - z) / .1) * \
        np.exp(-((y - .06) / .17) ** 2)
    k = s * (1 - w)
    if not contour:
        return k
    ys, f, W = _table_contour(sexe)
    # ce qui sort nettement du crâne (longueurs de cheveux, col, écouteurs) ne suit pas le contour du visage
    g = np.clip(1 - (np.abs(x) * k - np.interp(y, ys, W, left=W[0], right=W[-1]) - .006) / .03, 0, 1)
    # la mâchoire en coin : plus étroite vers le menton (devant) que vers le gonion (derrière)
    a = np.clip((-y - .06) / .09, 0, 1)
    a = a * a * (3 - 2 * a)
    b = _rp((z - .04) / .2)
    k2 = (1 - COIN_MENTON.get(sexe, .2) * a * b) * np.interp(y, ys, f, left=f[0], right=1.0)
    return k * (1 + g * (k2 - 1))


# vu de profil : le dessous de la mâchoire est une ligne qui remonte du menton vers l'angle (gonion), sous l'oreille ;
# la boule du crâne ne doit plus descendre jusqu'au menton derrière. Et un vrai menton : il avance sous la lèvre du bas
# avec le petit creux entre les deux (sillon mentonnier).
MENTON = {'M': (.012, -.215, .066), 'F': (.006, -.222, .05)}      # avancée, hauteur, demi-largeur
SILLON = {'M': .0055, 'F': .004}


# V30b : les PROPORTIONS des traits (sinon on dirait des extraterrestres : grands yeux serrés, pas de nez, bouche
# minuscule au milieu d'un grand visage vide). Repères des dessinateurs et des mesures réelles : un écart d'un oeil
# entre les deux yeux, la tête large d'environ 5 yeux ; le nez aussi large que l'écart entre les yeux et qui avance
# vraiment ; la bouche presque aussi large que l'écart entre les pupilles. On remodèle comme avec une cage (lattice) :
# chaque trait entier (avec tout ce qui le compose : paupières, cils, dents, langue, narines...) bouge d'un bloc,
# seule la peau autour s'étire. Les pivots des os du visage suivent (decor_point).
YEUX_K, YEUX_DX = .92, .004               # yeux un peu plus petits et plus écartés
NEZ_C, NEZ_K = np.array([0.0, -.046, .238]), np.array([1.2, 1.0, 1.32])   # nez plus large et qui avance
BOUCHE_K = .19                             # bouche plus large (demi-largeur .054 -> .064)
BAS_DY = .019                              # le milieu du visage s'allonge : nez plus long, bouche plus bas
# (les tiers du visage : front / sourcils -> bas du nez / bas du nez -> menton ; avant, nez et bouche étaient
# tassés sous les yeux au-dessus d'un grand menton vide)


def _cloche(u, a, b):
    """1 pour |u| <= a, 0 pour |u| >= b, raccord doux entre les deux."""
    t = np.clip((np.abs(u) - a) / (b - a), 0, 1)
    return 1 - t * t * (3 - 2 * t)


def _traits(P):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    Q = P.copy()
    devant = _rp((z - .155) / .035)
    # yeux : chaque oeil (avec paupières, cils, iris) d'un bloc : réduit autour de son centre et écarté
    for s_ in (-1, 1):
        cx = s_ * .085
        w = _cloche(x - cx, .057, .084) * _cloche(y - .026, .044, .07) * devant
        w = w[:, None]
        c = np.array([cx, .02, .232])
        A = c + YEUX_K * (P - c) + np.array([s_ * YEUX_DX, 0.0, 0.0])
        Q = Q + w * (A - P)
    # nez : grossi autour de sa base (sur le plan du visage)
    w = (_cloche(x, .03, .058) * _cloche(y + .012, .046, .072) * _rp((z - .2) / .03))[:, None]
    A = NEZ_C + NEZ_K * (P - NEZ_C)
    Q = Q + w * (A - P)
    # bouche : élargie (lèvres, dents, langue, coins, plis : tout ensemble)
    w = _cloche(x, .062, .118) * _cloche(y + .117, .048, .075) * _rp((z - .14) / .04)
    Q[:, 0] = Q[:, 0] + BOUCHE_K * w * x
    # milieu du visage plus long : la bouche (avec dents, langue...) descend d'un bloc, le nez et la lèvre du haut
    # s'allongent, la peau du menton se resserre un peu en dessous (raccords doux, sans pli)
    def lisse(t):
        t = np.clip(t, 0, 1)
        return t * t * (3 - 2 * t)
    desc = 1 - lisse((-.14 - y) / .17)                         # jusqu'au bas du menton
    dc = lisse((0.0 - y) / .09) * desc                       # colonne du nez
    dl = lisse((-.03 - y) / .065) * desc                     # joues, coins de la bouche
    wc = _cloche(x, .03, .055)
    D = (wc * dc + (1 - wc) * dl) * _cloche(x, .09, .24) * _rp((z - .1) / .08)
    Q[:, 1] = Q[:, 1] - BAS_DY * D
    return Q


def decor_point(p_final):
    """où va un point du visage (repère final de la tête, après ECH_TETE) une fois les traits remodelés."""
    k = _ech()
    p = (np.asarray(p_final, float) - np.array([0.0, DY_HAUT, 0.0])) / k
    q = _traits(p.reshape(1, 3))[0]
    return q * k + np.array([0.0, DY_HAUT, 0.0])


def _forme(P, sexe):
    P = _traits(P)
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    x2 = x * _k_forme(P, sexe)
    # dessous de la mâchoire : tout ce qui pend sous la ligne menton -> gonion remonte (adouci, sans cassure)
    u = .17 - z
    yj = -.274 + .5 * (u + np.sqrt(u * u + .012 ** 2)) * (.079 / .17)      # (sans cassure au menton)
    d = yj - y
    ds = .5 * (d + np.sqrt(d * d + .014 ** 2)) - .007
    m = _rp((z + .1) / .08) * _rp((.2 - z) / .06)
    y2 = y + .5 * np.maximum(ds, 0) * m
    # menton et sillon mentonnier (seulement la peau de devant, pas les dents ni la langue)
    av, ym, lx = MENTON.get(sexe, MENTON['M'])
    devant = _rp((z - .19) / .03)
    gx = np.exp(-(x / lx) ** 2)
    z2 = z + devant * gx * (av * np.exp(-((y - ym) / .028) ** 2)
                            - SILLON.get(sexe, .005) * np.exp(-((y + .163) / .011) ** 2))
    return np.stack([x2, y2, z2], 1)


def gabarit(V, N, ech=1.0, dy=0.0, sexe='M'):
    """V30b : la vraie forme de la tête, appliquée à tout ce qui suit la tête (peau, oreilles, yeux, bouche,
    cheveux, chapeaux, lunettes : tout bouge ensemble, rien ne flotte) : côtés et arrière resserrés (Loomis), flancs
    plus plats, contour du bas du visage (mâchoire, angle, menton), mâchoire en coin vue de 3/4, dessous de la
    mâchoire et menton vus de profil.
    V, N : sommets et normales dans le repère de la tête ; ech, dy : la mise à l'échelle déjà appliquée (ECH_TETE)
    pour retrouver le repère de construction. Les normales suivent (transposée inverse de la jacobienne)."""
    V = np.asarray(V, np.float64)
    N = np.asarray(N, np.float64)
    # (optimisation : les triangles partagent leurs sommets, on ne calcule chaque position qu'une fois)
    cle = V @ np.array([1.0, 1e3, 1e6]) + 1j * (V @ np.array([7.31, -2.17e3, 3.3e5]))
    _, prem, inv = np.unique(cle, return_index=True, return_inverse=True)
    inv = inv.ravel()
    P = V[prem].copy()
    P[:, 1] -= dy
    P /= ech
    Q = _forme(P, sexe)
    e = 4e-4
    J = np.empty((len(P), 3, 3))
    for j in range(3):
        d = np.zeros(3)
        d[j] = e
        J[:, :, j] = (_forme(P + d, sexe) - _forme(P - d, sexe)) / (2 * e)
    det = np.linalg.det(J)
    J[~(det > .05)] = np.eye(3)
    Ji = np.linalg.inv(J)[inv]
    Q = Q[inv]
    N2 = np.einsum('nji,nj->ni', Ji, N)                         # n' = J^-T n
    N2 /= np.maximum(np.linalg.norm(N2, axis=1, keepdims=True), 1e-9)
    V2 = Q * ech
    V2[:, 1] += dy
    return V2.astype(np.float32), N2.astype(np.float32)


AFFINE = {'F': .34, 'M': .27}      # V30b : le bas du visage s'affine (ovale, mâchoire moins large que le crâne)


def _s_f(y, sexe):
    """largeur relative de la tête selon la hauteur : pleine jusqu'aux pommettes, puis la mâchoire et le menton se
    resserrent (visage en ovale / en V chez les femmes, plus carré chez les hommes avec l'angle de la mâchoire)."""
    return 1 - AFFINE.get(sexe, .27) * np.clip((-np.asarray(y, float) - .035) / .21, 0, 1) ** 1.25


_PZ = {}


def peau_z(x, y, sexe='M', nez=None):
    """z de la peau du visage en (x, y) (devant), par dichotomie sur la surface lisse du crâne (mémorisé : les
    mêmes points reviennent pour chaque perso)."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    cle = (x.shape, y.shape, x.tobytes(), y.tobytes(), sexe, nez)
    r = _PZ.get(cle)
    if r is not None:
        return r.copy()
    r = _peau_z(x, y, sexe, nez)
    if len(_PZ) > 600:
        _PZ.clear()
    _PZ[cle] = r
    return r.copy()


def _peau_z(x, y, sexe, nez=None):
    xs = x / _s_f(y, sexe)
    lo = np.full(np.broadcast(xs, y).shape, .02)
    hi = np.full(lo.shape, .37)
    xs = np.broadcast_to(xs, lo.shape)
    y = np.broadcast_to(y, lo.shape)
    for _ in range(28):
        m = (lo + hi) * .5
        p = np.stack([xs, y, m], -1)
        n = np.sqrt(np.sum(p * p, -1))
        dedans = n < _t_crane(p / n[..., None], sexe, nez=nez)
        lo = np.where(dedans, m, lo)
        hi = np.where(dedans, hi, m)
    return (lo + hi) * .5


def peau_n(x, y, sexe='M', e=.002, nez=None):
    """normale de la peau en (x, y)."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    dzx = (peau_z(x + e, y, sexe, nez) - peau_z(x - e, y, sexe, nez)) / (2 * e)
    dzy = (peau_z(x, y + e, sexe, nez) - peau_z(x, y - e, sexe, nez)) / (2 * e)
    n = np.stack([-dzx, -dzy, np.ones_like(dzx)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def sur_peau(pts, sexe, off=0.0, nez=None):
    """pose des points (x, y, ·) sur la peau, décalés de off le long de la normale."""
    P = np.asarray(pts, float).copy()
    z = peau_z(P[:, 0], P[:, 1], sexe, nez)
    n = peau_n(P[:, 0], P[:, 1], sexe, nez=nez)
    P[:, 2] = z
    return P + n * off, n


# ------------------------------------------------------------------------------------------------ le crâne détaillé
_CRANE = {}


def _repartition(n, lo, hi, bosses):
    """n+1 valeurs de lo à hi, plus serrées autour des bosses (centre, largeur, force)."""
    xs = np.linspace(lo, hi, 2001)
    d = np.ones_like(xs)
    for c, l, k in bosses:
        for dc in (0.0, 2 * math.pi, -2 * math.pi):
            d += k * np.exp(-((xs - c - dc) / l) ** 2)
    cum = np.concatenate([[0.0], np.cumsum((d[1:] + d[:-1]) * .5 * np.diff(xs))])
    cum /= cum[-1]
    return np.interp(np.linspace(0, 1, n + 1), cum, xs)


def _f_crane(P, sexe, r, nez):
    P = np.asarray(P, float)
    Q = P.copy()
    Q[..., 0] = P[..., 0] / _s_f(P[..., 1], sexe)
    n = np.sqrt(np.sum(Q * Q, -1))
    return n - _t_crane(Q / np.maximum(n, 1e-9)[..., None], sexe, r, nez=nez)


def _normale_crane(V, sexe, r, nez, e=.0026):
    g = np.zeros(V.shape)
    for k in range(3):
        d = np.zeros(3)
        d[k] = e
        g[..., k] = _f_crane(V + d, sexe, r, nez) - _f_crane(V - d, sexe, r, nez)
    ln = np.linalg.norm(g, axis=-1, keepdims=True)
    D = V / np.maximum(np.linalg.norm(V, axis=-1, keepdims=True), 1e-9)
    return np.where(ln > 1e-12, g / np.maximum(ln, 1e-12), D)


def trou_bouche(x, y):
    """vrai si (x, y) est dans l'ouverture de la bouche découpée dans la peau (cachée par les lèvres au repos)."""
    u = np.clip(np.abs(x) / (HW * .965), 0, 1.5)
    h_up = .0062 * np.sqrt(np.clip(1 - u ** 2, 0, 1))
    h_lo = .0072 * np.sqrt(np.clip(1 - u ** 2, 0, 1))
    return (u < 1) & (y < YS + h_up) & (y > YS - h_lo)


def crane_hd(sexe, r=.27, nez=0):
    """V30 : le crâne de près, avec beaucoup plus de détail autour de la bouche et du nez (la peau doit se plier
    proprement quand la mâchoire et les lèvres bougent). La peau est FENDUE le long de la ligne des lèvres (une rangée
    de la grille passe exactement par la bouche) : au repos elle est fermée, et elle s'ouvre quand la lèvre du haut et
    celle du bas s'écartent (« lip zipper » des rigs de visage) : on voit alors les dents, la langue, le fond."""
    cle = (sexe, r, nez)
    if cle in _CRANE:
        return _CRANE[cle]
    rings, seg = 70, 84
    th = _repartition(rings, 0.0, math.pi, [(math.radians(114), math.radians(15), 8.0),
                                             (math.radians(84), math.radians(14), 2.4),
                                             (math.radians(93), math.radians(9), 11.0),
                                             (math.radians(99), math.radians(3.5), 12.0),
                                             (math.radians(146), math.radians(17), 2.2)])   # V30b : la mâchoire
    ph = _repartition(seg, 0.0, 2 * math.pi, [(math.pi / 2, math.radians(24), 5.5),
                                               (math.pi / 2, math.radians(7), 13.0)])
    zb = float(peau_z(0.0, YS, sexe))
    th_s = math.acos(YS / math.hypot(YS, zb))
    i_s = int(np.argmin(np.abs(th - th_s)))
    th[i_s] = th_s                                                          # la rangée de la fente
    T, Pp = np.meshgrid(th, ph, indexing='ij')
    D = np.stack([np.sin(T) * np.cos(Pp), np.cos(T), np.sin(T) * np.sin(Pp)], -1)
    t = _t_crane(D, sexe, r, nez=nez)
    V = D * t[..., None]
    V[..., 0] *= _s_f(V[..., 1], sexe)
    # normales : le gradient de la surface implicite (|p| - t(p/|p|)) : toujours vers l'extérieur, même sur les
    # flancs raides du nez (les normales de la grille s'y retournaient : taches sombres)
    N = _normale_crane(V, sexe, r, nez)
    if nez is not None:
        # normales « simplifiées » sur le nez (méthode des visages d'animé en cel shading : l'ombrage suit un visage
        # plus simple, le nez se lit par sa forme et sa couleur, sans ombres en dents de scie dessous)
        Nb = _normale_crane(V, sexe, r, None)
        x_, y_ = V[..., 0], V[..., 1]
        w = (.5 * np.exp(-(x_ / .032) ** 2 - ((y_ + .012) / .042) ** 2)
             + .35 * np.exp(-(x_ / .03) ** 2 - ((y_ + .043) / .01) ** 2)) * (V[..., 2] > .2)
        w = np.clip(w, 0, .82)[..., None]
        N = N * (1 - w) + Nb * w
        N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)
    # position « pour les poids » : les sommets de la fente prennent la lèvre du quad auquel ils appartiennent
    nr, ns_ = V.shape[0], V.shape[1]
    I = np.arange(nr)[:, None] * np.ones((1, ns_), int)
    fente = (I == i_s) & (np.abs(V[..., 0]) < HW * .93) & (V[..., 2] > .12)
    Vh = V.copy()
    Vb = V.copy()
    Vh[..., 1] = np.where(fente, V[..., 1] + .003, V[..., 1])
    Vb[..., 1] = np.where(fente, V[..., 1] - .003, V[..., 1])
    def quads(A):
        return A[:-1, :-1], A[1:, :-1], A[1:, 1:], A[:-1, 1:]
    a, b, c, d = quads(V)
    na, nb, nc, nd = quads(N)
    # quad (i, j) : rangées i (haut) et i+1 (bas). Les sommets de la rangée i_s sont en bas des quads i_s - 1
    # (lèvre du haut) et en haut des quads i_s (lèvre du bas).
    qi = np.arange(nr - 1)[:, None] * np.ones((1, ns_ - 1), int)
    def choix(k_haut):
        """pour les sommets du haut des quads (rangée i) ou du bas (rangée i+1) : quelle copie pour les poids."""
        return None
    ah, bh, ch_, dh = quads(Vh)
    ab, bb, cb, db = quads(Vb)
    sel_b = (qi == i_s)[..., None]                    # quads sous la fente : leurs sommets de la fente -> lèvre du bas
    sel_h = (qi == i_s - 1)[..., None]                # quads au-dessus : sommets de la fente (rangée i+1) -> lèvre du haut
    wa = np.where(sel_b, ab, a)                       # a, d : rangée i (haut du quad)
    wd = np.where(sel_b, db, d)
    wb = np.where(sel_h, bh, b)                       # b, c : rangée i+1 (bas du quad)
    wc = np.where(sel_h, ch_, c)
    tv = np.stack([a, b, c, a, c, d], 2).reshape(-1, 3)
    tn = np.stack([na, nb, nc, na, nc, nd], 2).reshape(-1, 3)
    tw = np.stack([wa, wb, wc, wa, wc, wd], 2).reshape(-1, 3)
    _CRANE[cle] = (tv, tn, poids_peau(tw, sexe))
    return _CRANE[cle]


# ------------------------------------------------------------------------------------------------ pondérations de la peau
_CAND = [MAC, LVH, LVB, COG, COD, JOG, JOD, MSG, MSD, NEZ, SIG, SID, SEG, SED, SNU]


def _top3(R):
    """R (n, len(_CAND)) influences brutes -> (n, 6) : 3 os, 3 poids (somme <= 1, le reste suit la tête)."""
    n = len(R)
    o = np.argsort(-R, axis=1)[:, :3]
    w = np.take_along_axis(R, o, 1)
    s = w.sum(1, keepdims=True)
    w = np.where(s > 1.0, w / np.maximum(s, 1e-9), w)
    ids = np.array(_CAND)[o]
    ids = np.where(w > 1e-3, ids, 0)
    w = np.where(w > 1e-3, w, 0.0)
    out = np.zeros((n, 6))
    out[:, :3] = ids
    out[:, 3:] = w
    return out


def poids_peau(V, sexe='M'):
    """« peinture des poids » de la peau du visage, par zones lisses (chaque zone suit son os)."""
    V = np.asarray(V, float)
    x, y, z = V[:, 0], V[:, 1], V[:, 2]
    ax = np.abs(x)
    devant = sst(.03, .14, z)
    R = np.zeros((len(V), len(_CAND)))
    # la mâchoire : tout ce qui est sous la ligne bouche -> joue -> articulation
    ligne = YS - .005 + np.where(ax > .05, (ax - .05) * .26, 0.0)
    ligne = np.minimum(ligne, -.035)
    wj = sst(-.012, .018, ligne - y) * sst(-.06, .04, z)
    # sous la fente des lèvres, tout suit la mâchoire (la peau est coupée là : pas de transition)
    bouche = (1 - sst(HW * .72, HW + .022, ax)) * devant
    wj = np.maximum(wj, bouche * sst(YS + .0005, YS - .0035, y))
    # lèvre du bas (peau sous la lèvre) : elle suit la lèvre (qui suit déjà la mâchoire)
    el = np.sqrt((x / .064) ** 2 + ((y - (YS - .015)) / .021) ** 2)
    wlb = (1 - sst(.65, 1.5, el)) * (y < YS + .002) * devant
    # lèvre du haut
    eu = np.sqrt((x / .062) ** 2 + ((y - (YS + .017)) / .023) ** 2)
    wlh = (1 - sst(.7, 1.6, eu)) * sst(YS - .004, YS + .0015, y) * devant
    # coins de la bouche : une tache autour du coin, et le long des lèvres une part qui grandit doucement vers le coin
    # (la bouche ouverte reste arrondie, pas un trapèze)
    dc = np.sqrt(((ax - HW) / .031) ** 2 + ((y - YS) / .027) ** 2)
    wc = (1 - sst(.32, 1.25, dc)) * devant
    part = np.clip(ax / HW, 0, 1) ** 1.8 * (1 - sst(.012, .034, np.abs(y - YS))) * (ax < HW * 1.2) * devant
    wc = np.maximum(wc, part)
    wlh = wlh * (1 - .9 * wc)
    wlb = wlb * (1 - .9 * wc)
    wj = wj * (1 - .55 * wc)
    w_mac = wj * (1 - wlb)
    w_lvb = wj * wlb
    # joues
    dj = np.sqrt(((ax - .105) / .052) ** 2 + ((y + .072) / .046) ** 2)
    wjo = (1 - sst(.22, 1.15, dj)) * sst(.06, .16, z) * .95
    # masséters (devant l'oreille, au-dessus de l'angle de la mâchoire)
    dm = np.sqrt(((ax - .188) / .042) ** 2 + ((y + .12) / .05) ** 2 + ((z - .07) / .065) ** 2)
    wm = 1 - sst(.3, 1.1, dm)
    # nez (ailes, narines, pointe)
    dn = np.sqrt((x / .033) ** 2 + ((y + .037) / .023) ** 2)
    wn = (1 - sst(.45, 1.15, dn)) * sst(.2, .24, z)
    # sourcils (et le front juste au-dessus)
    wb = (1 - sst(.012, .062, np.abs(y - .112))) * (1 - sst(.15, .195, ax)) * devant * .85
    tb = np.clip((ax - .05) / .075, 0, 1)
    # snus (au-dessus de la lèvre du haut, côté gauche)
    ds = np.sqrt(((x - P_SNU[0]) / .023) ** 2 + ((y - P_SNU[1]) / .017) ** 2)
    wsn = (1 - sst(.3, 1.15, ds)) * devant * (x < .005)
    wlh = wlh * (1 - .75 * wsn)
    g = x < 0
    R[:, 0] = w_mac
    R[:, 1] = wlh
    R[:, 2] = w_lvb
    R[:, 3] = np.where(g, wc, 0)
    R[:, 4] = np.where(g, 0, wc)
    R[:, 5] = np.where(g, wjo, 0)
    R[:, 6] = np.where(g, 0, wjo)
    R[:, 7] = np.where(g, wm, 0)
    R[:, 8] = np.where(g, 0, wm)
    R[:, 9] = wn
    R[:, 10] = np.where(g, wb * (1 - tb), 0)
    R[:, 11] = np.where(g, 0, wb * (1 - tb))
    R[:, 12] = np.where(g, wb * tb, 0)
    R[:, 13] = np.where(g, 0, wb * tb)
    R[:, 14] = wsn
    return _top3(R)


def poids_cst(n, *paires):
    """poids constants : poids_cst(n, (os, w), ...)."""
    out = np.zeros((n, 6))
    for i, (o, w) in enumerate(paires[:3]):
        out[:, i] = o
        out[:, 3 + i] = w
    return out


def poids_vers(V, fn):
    return fn(np.asarray(V, float))


def W_de(mb):
    """les poids du visage de tous les sommets d'un MB (zéro = suit la tête / son os)."""
    n = mb.count()
    Wc = getattr(mb, 'Wc', None)
    if Wc is None:
        return None
    out = np.zeros((n, 6))
    i = 0
    for v, w in zip(mb.V, Wc):
        m = len(v)
        if w is not None:
            out[i:i + m] = w
        i += m
    return out


def emballer(W):
    """(n, 6) -> (n, 2) flottants : 3 indices d'os (6 bits) et 3 poids (8 bits) rangés exactement dans 24 bits."""
    if W is None:
        return None
    i = np.clip(np.round(W[:, :3]), 0, 63).astype(np.int64)
    q = np.clip(np.round(W[:, 3:] * 255.0), 0, 255).astype(np.int64)
    q = np.where(i == 0, 0, q)
    a = i[:, 0] + 64 * i[:, 1] + 4096 * i[:, 2]
    b = q[:, 0] + 256 * q[:, 1] + 65536 * q[:, 2]
    return np.stack([a, b], 1).astype(np.float32)


def taguer(mb, debut, tag, sexe='M', fin=None):
    """pose les poids des morceaux debut..fin d'un MB selon leur nature : 'peau' (chaque sommet suit la peau),
    'tache' (le morceau entier suit la peau là où est son centre : rougeur des joues, grain de beauté...),
    'moustache' (suit la lèvre du haut), autre : rigide (suit la tête)."""
    if not hasattr(mb, 'Wc'):
        mb.Wc = []
    while len(mb.Wc) < debut:
        mb.Wc.append(None)
    for k in range(debut, len(mb.V) if fin is None else fin):
        v = mb.V[k]
        if tag == 'peau':
            vp = np.asarray(v, float).copy()                 # devant : on lit les poids sur la peau juste dessous
            av = vp[:, 2] > .12
            if av.any():
                vp[av, 2] = peau_z(vp[av, 0], vp[av, 1], sexe)
            w = poids_peau(vp, sexe)
        elif tag == 'tache':
            w = np.repeat(poids_peau(v.mean(0, keepdims=True), sexe), len(v), 0)
        elif tag == 'moustache':
            w = poids_peau(v + np.array([0.0, -.019, 0.0]), sexe)
        else:
            w = None
        if k < len(mb.Wc):
            mb.Wc[k] = w
        else:
            mb.Wc.append(w)


# ------------------------------------------------------------------------------------------------ morceaux du visage
def _grille(Vg, col, mb, Cg=None):
    """une surface en grille (nu, ns, 3) -> triangles avec normales lissées."""
    dU = np.gradient(Vg, axis=0)
    dS = np.gradient(Vg, axis=1)
    N = np.cross(dU, dS)
    N /= np.maximum(1e-12, np.linalg.norm(N, axis=-1, keepdims=True))
    a, b, c, d = Vg[:-1, :-1], Vg[1:, :-1], Vg[1:, 1:], Vg[:-1, 1:]
    na, nb, nc, nd = N[:-1, :-1], N[1:, :-1], N[1:, 1:], N[:-1, 1:]
    tv = np.stack([a, b, c, a, c, d], 2).reshape(-1, 3)
    tn = np.stack([na, nb, nc, na, nc, nd], 2).reshape(-1, 3)
    if Cg is not None:
        ca, cb, cc, cd = Cg[:-1, :-1], Cg[1:, :-1], Cg[1:, 1:], Cg[:-1, 1:]
        tc = np.stack([ca, cb, cc, ca, cc, cd], 2).reshape(-1, 3)
        mb.add(tv, tn, tc)
    else:
        mb.add(tv, tn, col)
    return N


def _idx_grille(nu, ns):
    I, J = np.meshgrid(np.arange(nu), np.arange(ns), indexing='ij')
    a, b, c, d = (I[:-1, :-1], J[:-1, :-1]), (I[1:, :-1], J[1:, :-1]), (I[1:, 1:], J[1:, 1:]), (I[:-1, 1:], J[:-1, 1:])
    ii = np.stack([a[0], b[0], c[0], a[0], c[0], d[0]], 2).reshape(-1)
    jj = np.stack([a[1], b[1], c[1], a[1], c[1], d[1]], 2).reshape(-1)
    return ii, jj


def couleur_levres(L):
    P = L['peau']
    F_ = L.get('sexe', 'M') == 'F'
    if 'rouge' in L['acc']:
        return L.get('rouge_col', '#a8183a')
    return mix(P, '#c4485e', .56) if F_ else mix(P, '#a8484e', .44)


def _levres(L, hd):
    """les deux lèvres : surfaces en grille (largeur x profil), le bord du haut posé sur la peau, l'intérieur qui
    rentre dans la bouche (on le voit quand elles s'écartent)."""
    sexe = L.get('sexe', 'M')
    F_ = sexe == 'F'
    col = couleur_levres(L)
    H_UP, H_LO = (.0108, .0138) if F_ else (.0088, .0112)
    B_UP, B_LO = (.0048, .0066) if F_ else (.0036, .0052)
    nu = 33 if hd else 13
    ns, ni = (10, 5) if hd else (5, 2)
    u = np.sin(np.linspace(-math.pi / 2, math.pi / 2, nu))                 # plus serré vers les coins
    au = np.abs(u)
    x = u * HW
    out = []
    s = np.linspace(0, 1, ns)
    prof = np.sin(math.pi / 2 * np.sqrt(s)) ** 1.2 * (1 - .4 * s ** 2)      # bombé maxi vers le premier tiers
    for haut in (True, False):
        if haut:
            forme = (1 - au ** 2.4) ** .55 * (1 + .22 * np.exp(-((au - .25) / .13) ** 2) - .14 * np.exp(-(u / .08) ** 2))
            yb = YS + H_UP * np.clip(forme, 0, None)
            B = B_UP
            c_out = dark(col, .8)
        else:
            forme = (1 - au ** 2.1) ** .5
            yb = YS - H_LO * np.clip(forme, 0, None)
            B = B_LO
            c_out = col
        Y = yb[:, None] + (YS - yb)[:, None] * s[None, :] ** 1.15
        X = np.repeat(x[:, None], ns, 1)
        Z = peau_z(X, Y, sexe)
        bomb = B * np.clip(forme, 0, None)[:, None] ** .7 * prof[None, :]
        Z = Z + bomb
        # l'intérieur humide : il part de la ligne de contact et rentre vers les dents
        zi0 = Z[:, -1]
        Xi, Yi, Zi = [], [], []
        for j in range(1, ni + 1):
            f = j / ni
            Xi.append(x * (1 - .04 * f))
            Yi.append(np.full(nu, YS + (-.0012 if haut else .0012) * f * (1 - f) * 4 - (.0006 if haut else -.0006) * f))
            Zi.append(zi0 - .0135 * f ** .8)
        X = np.concatenate([X, np.stack(Xi, 1)], 1)
        Y = np.concatenate([Y, np.stack(Yi, 1)], 1)
        Z = np.concatenate([Z, np.stack(Zi, 1)], 1)
        Vg = np.stack([X, Y, Z], -1)
        nt = ns + ni
        # couleurs : un peu plus sombre au bord, reflet sur la lèvre du bas, intérieur rouge humide
        c0 = np.array(F.rgb(c_out))
        c1 = np.array(F.rgb(mix(col, '#ffffff', .12 if not haut else .04)))
        c2 = np.array(F.rgb(mix(col, '#7a1a26', .55)))
        sc = np.concatenate([s, 1 + np.arange(1, ni + 1) / ni])
        t1 = np.clip(sc, 0, 1)
        k_ref = np.exp(-((sc - .42) / .18) ** 2) if not haut else np.zeros_like(sc)
        C = c0[None, :] * (1 - t1[:, None]) + c1[None, :] * t1[:, None]
        C = C + (np.array(F.rgb('#ffffff')) - C) * (k_ref[:, None] * .1)
        C = np.where((sc > 1)[:, None], c2[None, :] * np.ones((nt, 1)) * (1 - .35 * (sc[:, None] - 1)), C)
        Cg = np.repeat(C[None], nu, 0)
        ombre = 1 - .18 * sst(.6, 1.0, au)[:, None]                         # les coins plus sombres
        Cg = Cg * ombre[..., None]
        mb = MB()
        Ng = _grille(Vg, col, mb, Cg)
        if np.mean(Ng[:, :ns // 2, 2]) < 0:
            mb.N[-1] = -mb.N[-1]
        # poids : le milieu suit la lèvre, les bouts suivent les coins (et un peu de snus en haut à gauche)
        ii, jj = _idx_grille(nu, nt)
        wc = np.clip(au, 0, 1) ** 1.8
        lb = LVH if haut else LVB
        co = np.where(u < 0, COG, COD)
        W = np.zeros((len(ii), 6))
        W[:, 0] = lb
        W[:, 1] = co[ii]
        W[:, 3] = 1 - wc[ii]
        W[:, 4] = wc[ii]
        if haut:
            ws = .5 * np.exp(-((u + .55) / .26) ** 2)
            W[:, 2] = SNU
            W[:, 5] = ws[ii] * (jj < ns)
            tot = W[:, 3:].sum(1, keepdims=True)
            W[:, 3:] /= np.maximum(tot, 1.0)
        mb.Wc = [W]
        out.append(mb)
    return out


def _arche(s, R, z0):
    return R * np.sin(s / R), z0 - R * (1 - np.cos(s / R))


def _dents(L, z0):
    """dents du haut (fixées au crâne) et du bas (sur la mâchoire) : une arche de dents arrondies, des sillons entre
    chaque dent (incisives plus larges), les gencives au-dessus et en dessous."""
    out = []
    bords = [0.0, .0085, .0158, .0222, .0284, .035, .0415]
    ss = []
    for b in bords[1:]:
        ss += [b - .0011, b, b + .0011]
    ss = np.array(sorted(set([0.0] + ss + [.0045, .012, .019, .025, .0318, .038])))
    ss = np.concatenate([-ss[::-1], ss[1:]])
    R = .046
    X, Zc = _arche(ss, R, z0)
    rainure = np.ones_like(ss)
    for b in bords[1:]:
        rainure -= .3 * np.exp(-((np.abs(ss) - b) / .0008) ** 2)
    rainure *= 1 - .22 * sst(.025, .042, np.abs(ss))                        # le fond est dans l'ombre
    tang = np.stack([np.cos(ss / R), np.zeros_like(ss), -np.sin(ss / R)], 1)
    nor = np.stack([np.sin(ss / R), np.zeros_like(ss), np.cos(ss / R)], 1)  # vers l'avant de l'arche
    ang = np.linspace(0, 2 * math.pi, 10)
    for haut in (True, False):
        y0, y1 = (YS - .0015, YS + .0125) if haut else (YS - .0125, YS - .0004)
        dz = 0.0 if haut else -.0017
        ep = .0052
        cy, hy = (y0 + y1) / 2, (y1 - y0) / 2
        ca, sa = np.cos(ang), np.sin(ang)
        # section : rectangle très arrondi (superellipse), un peu plus fin au bord qui coupe
        e = 2 / 5.0
        sx = np.sign(ca) * np.abs(ca) ** e
        sy = np.sign(sa) * np.abs(sa) ** e
        bord = (sy < 0) if haut else (sy > 0)
        epf = np.where(bord, ep * (1 - .45 * np.abs(sy)), ep)
        Vg = (np.stack([X, np.zeros_like(X), Zc + dz], 1)[:, None, :]
              + nor[:, None, :] * (sx * epf * .5)[None, :, None]
              + np.array([0.0, 1.0, 0.0])[None, None, :] * (cy + sy * hy)[None, :, None])
        Vg[:, :, 2] -= ep * .5 * (1 - 0)                                    # le devant de la dent sur z0
        base = np.array(F.rgb('#f6f2e8' if haut else '#eae4d8'))
        Cg = base[None, None, :] * rainure[:, None, None] * np.ones((1, len(ang), 1))
        Cg = Cg * (1 - .12 * ((sy[None, :, None] > .5) if haut else (sy[None, :, None] < -.5)))   # vers la gencive
        mb = MB()
        _grille(Vg, '#ffffff', mb, Cg)
        # bouts : fermer l'arche
        # gencive
        gy0, gy1 = (y1 - .0015, y1 + .0045) if haut else (y0 - .0045, y0 + .0015)
        Vgg = (np.stack([X, np.zeros_like(X), Zc + dz - .0022], 1)[:, None, :]
               + nor[:, None, :] * (np.cos(ang) * ep * .62)[None, :, None]
               + np.array([0.0, 1.0, 0.0])[None, None, :] * ((gy0 + gy1) / 2 + np.sin(ang) * (gy1 - gy0) / 2)[None, :, None])
        _grille(Vgg, '#d46c78', mb)
        n = mb.count()
        mb.Wc = [None, None] if haut else [poids_cst(len(mb.V[0]), (MAC, 1.0)), poids_cst(len(mb.V[1]), (MAC, 1.0))]
        out.append(mb)
    return out


def _cavite(L, z0):
    """la bouche : une demi-coque sombre derrière les dents (rouge foncé au bord, noir au fond), plaquée à
    l'intérieur de la peau ; le bas suit la mâchoire."""
    sexe = L.get('sexe', 'M')
    c = np.array([0.0, YS - .005, z0 + .0015])
    Rr = np.array([.052, .036, .074])
    th = np.linspace(0, math.pi, 15)
    ph = np.linspace(math.pi, 2 * math.pi, 15)                               # la moitié de derrière
    T, Pp = np.meshgrid(th, ph, indexing='ij')
    D = np.stack([np.sin(T) * np.cos(Pp), np.cos(T), np.sin(T) * np.sin(Pp)], -1)
    V = c + D * Rr
    zp = peau_z(V[..., 0], V[..., 1], sexe) - .0045 - .009 * np.clip(np.abs(V[..., 0]) / .05, 0, 1) ** 2
    V[..., 2] = np.minimum(V[..., 2], zp)
    prof = np.clip((c[2] - V[..., 2]) / Rr[2], 0, 1)
    c0, c1 = np.array(F.rgb('#8a3038')), np.array(F.rgb('#240a0e'))
    Cg = c0 * (1 - prof[..., None] ** .6) + c1 * prof[..., None] ** .6
    mb = MB()
    N = _grille(V, '#300a10', mb, Cg)
    # normales vers l'intérieur (on la voit de dedans)
    nn = mb.N[-1]
    cen = np.asarray(mb.V[-1]) - c
    mb.N[-1] = np.where(np.sum(nn * cen, 1, keepdims=True) > 0, -nn, nn)
    v = mb.V[-1]
    wj = sst(.012, -.02, v[:, 1] - c[1]) * (1 - .45 * np.clip(np.abs(v[:, 0]) / .05, 0, 1) ** 2)
    mb.Wc = [np.stack([np.full(len(v), MAC), np.zeros(len(v)), np.zeros(len(v)), wj, np.zeros(len(v)),
                       np.zeros(len(v))], 1)]
    return mb


def _langue(L, z0):
    mb = MB()
    c = (0.0, YS - .0115, z0 - .041)
    mb.ell(c, (.027, .0105, .036), '#c4545e', seg=14, rings=8)
    v = mb.V[-1]
    dessus = v[:, 1] > c[1]
    col = np.where(dessus[:, None], np.array(F.rgb('#d06a72')), np.array(F.rgb('#a8404c')))
    sillon = dessus & (np.abs(v[:, 0]) < .0025)
    col[sillon] *= .82
    mb.C[-1][:, :3] = col
    mb.Wc = [poids_cst(len(v), (LAN, 1.0))]
    return mb


def _gum(L, z0):
    mb = MB()
    mb.ell((0.0, YS - .0045, z0 - .016), (.0085, .0062, .0078), '#f2d8e0', seg=10, rings=6)
    mb.ell((.003, YS - .0025, z0 - .012), (.003, .002, .0025), '#fff4f8', seg=6, rings=3)
    mb.Wc = [poids_cst(len(v), (GUM, 1.0)) for v in mb.V]
    return mb


_PLIS = {}


def _ligne_peau(mb, pts, r, col, sexe, prof=-.0042, nez=None):
    """un pli : un petit tube posé SOUS la peau (caché) ; son os le sort quand l'expression le creuse."""
    import cheveux as CHV
    P, n = sur_peau(np.asarray(pts, float), sexe, prof, nez)
    CHV.tube(mb, [tuple(p) for p in P], r, r * .55, col, col, .7, cotes=5, cen=np.array([0.0, 0.0, 0.0]),
             R=np.array([.25, .27, .26]))
    return n.mean(0)


def _plis(L, nez=None):
    """les plis qui apparaissent avec l'expression : front (surprise), entre les sourcils (colère), sur le nez
    (dégoût, reniflement), sillons nez-bouche (sourire, rictus)."""
    sexe = L.get('sexe', 'M')
    P = L['peau']
    pli = dark(P, .7)
    out = {}
    mb = MB()
    for yy in (.148, .172, .196):
        xs = np.linspace(-.105, .105, 9)
        _ligne_peau(mb, [(x, yy + .006 * math.cos(x * 9), 0) for x in xs], .0017, pli, sexe)
    v = np.concatenate(mb.V)
    mb.Wc = [None] * len(mb.V)
    out[PLF] = (mb, [(SIG, SID, SEG, SED)])
    mb2 = MB()
    for s in (-1, 1):
        _ligne_peau(mb2, [(s * .009, .118, 0), (s * .0115, .104, 0), (s * .0125, .09, 0)], .0016, pli, sexe)
    out[PLG] = (mb2, None)
    mb3 = MB()
    for s in (-1, 1):
        for k in range(2):
            y0 = .0 - k * .011
            xs = np.linspace(.0075, .0215, 7)
            _ligne_peau(mb3, [(s * x, y0 + .002 - .01 * ((x - .0075) / .014) ** 1.5, 0) for x in xs], .0012,
                        pli, sexe, prof=-.0058, nez=nez)
    out[PLN] = (mb3, None)
    for s, os_ in ((-1, PNG), (1, PND)):
        mb4 = MB()
        _ligne_peau(mb4, [(s * .031, -.044, 0), (s * .043, -.068, 0), (s * .056, -.09, 0), (s * .066, -.112, 0),
                          (s * .07, -.128, 0)], .0019, pli, sexe, prof=-.0046, nez=nez)
        out[os_] = (mb4, None)
    return out


def _poudre(L, nez=None):
    """la poudre sous la narine (et sur le bord de la narine) après une trace."""
    sexe = L.get('sexe', 'M')
    mb = MB()
    rng = np.random.RandomState(3)
    pts = [(-.0105, -.0475), (-.0085, -.0495), (-.013, -.05), (-.0065, -.047), (-.011, -.0525), (-.0145, -.046),
           (-.0095, -.0445), (-.0075, -.0525)]
    pts += [(-.0105 + rng.uniform(-.008, .008), -.05 + rng.uniform(-.01, .004)) for _ in range(10)]
    rs = [.0026, .002, .0017, .0018, .0014, .0015, .0021, .0013] + list(rng.uniform(.0008, .0016, 10))
    P_, n = sur_peau(np.array([(x, y, 0) for x, y in pts]), sexe, .0004, nez)
    for p, r_ in zip(P_, rs):
        mb.ell(tuple(p), (r_ * 1.3, r_, r_ * .7), '#f8f8fc', seg=6, rings=3)
    mb.Wc = [poids_cst(len(v), (POU, 1.0)) for v in mb.V]
    return mb


def _veines(L):
    """yeux injectés : des petits vaisseaux rouges sur le blanc des yeux (coins), cachés dans l'oeil au repos."""
    import persos as PS
    F_ = L.get('sexe', 'M') == 'F'
    O = PS.OEIL['F' if F_ else 'M']
    bx, by, bz = O['blanc']
    cy = O['cy']
    mb = MB()
    rng = np.random.RandomState(7)
    for s in (-1, 1):
        cen = np.array([s * .085, cy, .232])
        for k in range(7):
            cote = 1 if k % 2 else -1                                          # coin extérieur / intérieur
            a0 = rng.uniform(-.5, .5)
            pts = []
            for j in range(5):
                f = j / 4.0
                ux = s * cote * (.97 - .45 * f)
                uy = math.sin(a0 + .8 * f * (1 if k % 3 else -1)) * .45 * (1 - .4 * f)
                uz2 = max(0.0, 1 - ux * ux - uy * uy)
                d = np.array([ux * bx, uy * by, math.sqrt(uz2) * bz])
                pts.append(cen + d * 1.012)
            for a, b in zip(pts[:-1], pts[1:]):
                mb.capsule(tuple(a), tuple(b), .00085, '#d02a34', seg=4, rings=1)
    mb.Wc = [poids_cst(len(v), (VEI, 1.0)) for v in mb.V]
    return mb


def _cernes(L):
    sexe = L.get('sexe', 'M')
    import persos as PS
    F_ = sexe == 'F'
    O = PS.OEIL['F' if F_ else 'M']
    bx, by, bz = O['blanc']
    cy = O['cy']
    mb = MB()
    P = L['peau']
    col = mix(dark(P, .74), '#6a4a7a', .22)
    import cheveux as CHV
    for s in (-1, 1):
        xs = np.linspace(-.95, .95, 11)
        pts = [(s * .085 + s * u * bx * .95, cy - by - .0072 - .0052 * (1 - u * u) + .0018 * u, 0) for u in xs]
        Pp, n = sur_peau(np.array(pts, float), sexe, .0008)
        CHV.tube(mb, [tuple(p) for p in Pp], .0042, .0016, col, mix(col, P, .5), .22, cotes=6,
                 cen=np.array([0.0, 0.0, 0.0]), R=np.array([.25, .27, .26]))
    mb.Wc = [poids_cst(len(v), (CER, 1.0)) for v in mb.V]
    return mb


def _paupiere_bas(mb, s, O, P, F_):
    """V30 : la paupière du bas (une coque sous l'oeil) : elle monte quand on sourit des yeux ou qu'on plisse."""
    import persos as PS
    bx, by, bz = O['blanc']
    cx, cy, cz = s * .085, PS.PAUP_PIVOT[0], PS.PAUP_PIVOT[1]
    ax, ay, az = bx + .0035, by + .0055, .026
    bord_y = O['cy'] - by + .0035 - cy
    phe = math.asin(max(-.98, bord_y / ay))
    ph = np.linspace(phe, phe - math.radians(75), 8)
    t = np.linspace(-1, 1, 15)
    Tg, Pg = np.meshgrid(t, ph, indexing='ij')
    q = np.sqrt(np.maximum(0, 1 - Tg ** 2))
    Vg = np.stack([cx + ax * Tg, cy + ay * q * np.sin(Pg), cz + az * q * np.cos(Pg)], -1)
    Cg = np.ones(Vg.shape) * np.array(F.rgb(mix(P, dark(P, .9), .3)))
    Cg[:, 0] = np.array(F.rgb(dark(P, .8)))
    _grille(Vg, P, mb, Cg)
    if np.mean(mb.N[-1][:, 2]) < 0:
        mb.N[-1] = -mb.N[-1]
    if F_:
        import cheveux as CHV
        tt = np.linspace(.3, .97, 6)
        pts = [(cx + s * ax * 1.01 * u, cy + ay * 1.02 * math.sqrt(1 - u * u) * math.sin(phe),
                cz + (az + .0012) * math.sqrt(1 - u * u) * math.cos(phe)) for u in tt]
        CHV.tube(mb, pts, .0012, .0019, '#2a1a24', '#2a1a24', .55, cotes=5, cen=np.array([cx, cy, cz]),
                 R=np.array([ax, ay, az]))


def parties(L, hd=True):
    """tous les morceaux mobiles du visage (MB avec .Wc) : sourcils, paupières, yeux, lèvres, dents, langue,
    bouche, plis, détails d'état. Coordonnées finales (après ECH_TETE)."""
    import persos as PS
    P, Hc = L['peau'], L['cheveux']
    k = PS.ECH_TETE
    sexe = L.get('sexe', 'M')
    F_ = sexe == 'F'
    O = PS.OEIL['F' if F_ else 'M']
    lun = 'lunettes_soleil' in L['acc']
    haut, bas = [], []
    sour = dark(Hc, .8) if Hc not in ('#e8e4dc',) else '#9a958c'
    # --- sourcils (le bout intérieur suit l'os intérieur, le bout extérieur l'os extérieur)
    for s, (oi, oe) in ((-1, (SIG, SEG)), (1, (SID, SED))):
        mb = MB()
        if F_:
            pts = [(s * .04, .111, .249), (s * .07, .127, .247), (s * .104, .129, .24), (s * .138, .114, .222)]
            e, ep = .0052 + .0012 * PS._graine(L), (1.1, .95, .6)
        else:
            pts = [(s * .034, .099, .25), (s * .066, .108, .249), (s * .102, .111, .243), (s * .136, .101, .226)]
            e, ep = .0088 + .0022 * PS._graine(L), (1.15, 1.05, .78)
        for (a, b), ee in zip(zip(pts[:-1], pts[1:]), ep):
            mb.capsule(a, b, e * ee, sour, seg=6, rings=3)
        mb.Wc = []
        for v in mb.V:
            t = np.clip((np.abs(v[:, 0]) - .04) / .09, 0, 1)
            mb.Wc.append(np.stack([np.full(len(v), oi), np.full(len(v), oe), np.zeros(len(v)), 1 - t, t,
                                   np.zeros(len(v))], 1))
        haut.append(mb)
    # --- paupières du haut (une par oeil : clins d'oeil, plisser d'un côté) et du bas
    if not lun:
        for s, op, ob in ((-1, PAG, PBG), (1, PAD, PBD)):
            mb = MB()
            PS._paupiere(mb, s, O, P, F_)
            mb.Wc = [poids_cst(len(v), (op, 1.0)) for v in mb.V]
            haut.append(mb)
            if hd:
                mb = MB()
                _paupiere_bas(mb, s, O, P, F_)
                mb.Wc = [poids_cst(len(v), (ob, 1.0)) for v in mb.V]
                haut.append(mb)
    # --- iris et pupilles (bougent avec le regard)
    iris = L.get('yeux', PS.IRIS[int(PS._graine(L) * 97) % len(PS.IRIS)])
    if not lun:
        for s, oi, op in ((-1, IRG, PUG), (1, IRD, PUD)):
            mb = MB()
            ex = s * .085 - s * .002
            ix, iy = O['iris']
            mb.ell((ex, .018, .247), (ix, iy, .008), iris, seg=16, rings=8)
            mb.ell((ex, .018 + iy * .42, .2522), (ix * .92, iy * .5, .0042), dark(iris, .5), seg=12, rings=5)
            mb.ell((ex, .018 - iy * .35, .2512), (ix * .7, iy * .45, .0042), mix(iris, '#ffffff', .3), seg=12, rings=5)
            mb.torus((ex, .018, .2515), 1.0, .0022 / ix, dark(iris, .45), M=np.diag([ix, iy, ix]) @ F.rot_x(90),
                     seg=18, sides=4)
            hl = O['reflet']
            mb.ell((ex - s * ix * .38, .018 + iy * .42, .2562), (hl, hl * 1.15, .0025), '#ffffff', seg=8, rings=4)
            mb.ell((ex + s * ix * .4, .018 - iy * .45, .2556), hl * .45, '#ffffff', seg=6, rings=3)
            mb.Wc = [poids_cst(len(v), (oi, 1.0)) for v in mb.V]
            haut.append(mb)
            mb = MB()
            mb.ell((ex, .018, .2522), (ix * .44, iy * .45, .0042), '#0e0c10', seg=12, rings=5)
            mb.Wc = [poids_cst(len(v), (op, 1.0)) for v in mb.V]
            haut.append(mb)
    # --- la bouche
    z0 = float(peau_z(0.0, YS, sexe)) - .0068
    bas += _levres(L, hd)
    if hd:
        bas += _dents(L, z0)
        bas.append(_cavite(L, z0))
        bas.append(_langue(L, z0))
        bas.append(_gum(L, z0))
        vn = variante_nez(L)
        bas.append(_narines(L, vn))
        for os_, (mb, _) in _plis(L, vn).items():
            nn = len(mb.V)
            if os_ == PLF:
                mb.Wc = [np.stack([np.full(len(v), PLF), np.where(v[:, 0] < 0, SIG, SID), np.where(v[:, 0] < 0, SEG, SED),
                                   np.full(len(v), .7), .15 * np.ones(len(v)), .15 * np.ones(len(v))], 1) for v in mb.V]
            elif os_ in (PNG, PND):
                s_ = -1 if os_ == PNG else 1
                mb.Wc = [np.stack([np.full(len(v), os_), np.full(len(v), JOG if s_ < 0 else JOD),
                                   np.full(len(v), COG if s_ < 0 else COD), np.full(len(v), .66),
                                   .26 * np.ones(len(v)), .08 * np.ones(len(v))], 1) for v in mb.V]
            elif os_ == PLN:
                mb.Wc = [np.stack([np.full(len(v), PLN), np.full(len(v), NEZ), np.zeros(len(v)), np.full(len(v), .6),
                                   .4 * np.ones(len(v)), np.zeros(len(v))], 1) for v in mb.V]
            else:
                mb.Wc = [np.stack([np.full(len(v), PLG), np.where(v[:, 0] < 0, SIG, SID), np.zeros(len(v)),
                                   np.full(len(v), .75), .25 * np.ones(len(v)), np.zeros(len(v))], 1) for v in mb.V]
            bas.append(mb)
        bas.append(_poudre(L, vn))
        if not lun:
            bas.append(_veines(L))
            bas.append(_cernes(L))
    else:
        mb = MB()                                                            # de loin : l'intérieur sombre
        mb.ell((0, YS, float(peau_z(0.0, YS, sexe)) - .004), (HW * .85, .007, .006), '#2a0c10', seg=10, rings=4)
        v = mb.V[-1]
        hautv = v[:, 1] > YS
        W = np.zeros((len(v), 6))
        W[:, 0] = np.where(hautv, LVH, LVB)
        W[:, 3] = 1.0
        mb.Wc = [W]
        bas.insert(0, mb)
    for mb in haut:
        for v in mb.V:
            v *= k
            v[:, 1] += DY_HAUT
    for mb in bas:
        for v in mb.V:
            v *= k
    return haut + bas


# ------------------------------------------------------------------------------------------------ les matrices des os
def _rx(a):
    c, s = np.cos(a), np.sin(a)
    n = len(a)
    M = np.zeros((n, 3, 3))
    M[:, 0, 0] = 1
    M[:, 1, 1], M[:, 1, 2], M[:, 2, 1], M[:, 2, 2] = c, -s, s, c
    return M


def _ry(a):
    c, s = np.cos(a), np.sin(a)
    n = len(a)
    M = np.zeros((n, 3, 3))
    M[:, 1, 1] = 1
    M[:, 0, 0], M[:, 0, 2], M[:, 2, 0], M[:, 2, 2] = c, s, -s, c
    return M


def _diag(sx, sy, sz):
    n = len(sx)
    M = np.zeros((n, 3, 3))
    M[:, 0, 0], M[:, 1, 1], M[:, 2, 2] = sx, sy, sz
    return M


def _aff(L, p, d):
    """matrice (n, 4, 4) en convention ligne (v * M) : v' = p + L (v - p) + d."""
    n = len(L)
    M = np.zeros((n, 4, 4))
    Lt = np.transpose(L, (0, 2, 1))
    M[:, :3, :3] = Lt
    p = np.broadcast_to(p, (n, 3))
    M[:, 3, :3] = p - np.einsum('ni,nij->nj', p, Lt) + d
    M[:, 3, 3] = 1.0
    return M


def _tr(d):
    n = len(d)
    M = np.tile(np.eye(4), (n, 1, 1))
    M[:, 3, :3] = d
    return M


def _app(M, p):
    """applique M (n,4,4) au point p (3,) -> (n, 3)."""
    return p @ M[:, :3, :3] + M[:, 3, :3]


def _pos(v, haut=False):
    k = _ech()
    return np.asarray(v, float) * k + (np.array([0.0, DY_HAUT, 0.0]) if haut else 0.0)


_ZD = [None]


def _z_dents():
    if _ZD[0] is None:
        _ZD[0] = float(peau_z(0.0, YS)) - .0068
    return _ZD[0]


_PC_PUP = []
_PN_DEC = []
_DP = {}


def _dp(v, haut=False):
    """_pos(v) une fois les traits remodelés (pivots des os de la bouche, des joues...)."""
    cle = (tuple(np.round(np.asarray(v, float), 7)), haut)
    r = _DP.get(cle)
    if r is None:
        r = _DP[cle] = decor_point(_pos(v, haut))
    return r


def _pivots_decores():
    if not _PC_PUP:
        for s_ in (-1, 1):
            _PC_PUP.append(decor_point(_pos([s_ * .085 - s_ * .002, .018, .2522], True)))
        _PN_DEC.append(decor_point(_pos(P_NEZ)))


def expr_locales(E):
    """E (n, NB_EXPR) -> (n, NBV, 4, 4) : les matrices locales (relatives à la tête) des os du visage, dans l'ordre
    de OS_VISAGE. Tout en numpy, pour tous les persos visibles d'un coup."""
    import persos as PS
    E = np.asarray(E, float)
    if E.shape[1] < NB_EXPR:
        E = np.concatenate([E, np.zeros((len(E), NB_EXPR - E.shape[1]))], 1)
    n = len(E)
    k = _ech()
    _pivots_decores()
    out = np.tile(np.eye(4), (n, NBV, 1, 1))
    I3 = np.tile(np.eye(3), (n, 1, 1))
    c = lambda i: E[:, i]
    pos = lambda v: np.clip(v, 0, None)
    neg = lambda v: np.clip(-v, 0, None)
    z0 = np.zeros(n)

    def put(o, M):
        out[:, _IDX[o]] = M

    def dvec(dx, dy, dz):
        return np.stack([np.broadcast_to(dx, (n,)), np.broadcast_to(dy, (n,)), np.broadcast_to(dz, (n,))], 1) * k

    # ---- sourcils
    fr = np.clip(c(C_FRONCE), 0, 1)
    for s, oi, oe, ci, ce in ((-1, SIG, SEG, C_SINT_G, C_SEXT_G), (1, SID, SED, C_SINT_D, C_SEXT_D)):
        si, se = np.clip(c(ci), -1, 1.3), np.clip(c(ce), -1, 1.3)
        put(oi, _tr(dvec(-s * .0085 * fr, .0145 * pos(si) - .0125 * neg(si) - .0075 * fr, .0025 * fr)))
        put(oe, _tr(dvec(-s * .002 * fr, .0125 * pos(se) - .0065 * neg(se) - .0024 * fr, z0)))
    # ---- paupières du haut et du bas (pivotent sur l'axe de l'oeil)
    pp = _pos([0.0, PS.PAUP_PIVOT[0], PS.PAUP_PIVOT[1]], True)
    for op, ob, cp, cb, cj in ((PAG, PBG, C_PAUP_G, C_PAUPB_G, C_JOUE_G), (PAD, PBD, C_PAUP_D, C_PAUPB_D, C_JOUE_D)):
        th = np.radians(np.clip(c(cp), -.45, 1.05) * PS.PAUP_MAX)
        put(op, _aff(_rx(th), pp, 0.0))
        tb = np.radians(np.clip(c(cb), 0, 1.2) * 27.0 + np.clip(c(cj), 0, 1.2) * 11.0)
        put(ob, _aff(_rx(-tb), pp, 0.0))
    # ---- yeux : le regard glisse sur le blanc de l'oeil, la pupille se dilate
    gx, gy = np.clip(c(C_REGX), -1, 1) * .0165, np.clip(c(C_REGY), -1, 1) * .0095
    dz = -(.02 - .02 * np.sqrt(np.clip(1 - (gx / .044) ** 2 - (gy / .031) ** 2, 0, 1)))
    dg = np.stack([gx, gy, dz], 1) * k * YEUX_K                  # (V30b : l'oeil est un peu plus petit)
    dil = 1.0 + .78 * np.clip(c(C_PUPILLE), 0, 1)
    for s, oi, op in ((-1, IRG, PUG), (1, IRD, PUD)):
        put(oi, _tr(dg))
        pc = _PC_PUP[0 if s < 0 else 1]
        put(op, _aff(_diag(dil, dil, dil), pc, dg + np.stack([z0, z0, .0011 * (dil - 1)], 1) * k))
    # ---- mâchoire
    mo = np.clip(c(C_MACHOIRE), 0, 1.15)
    aj = np.radians(21.0 * mo)
    mx = np.clip(c(C_MACH_X), -1.2, 1.2)
    mav = np.clip(c(C_MACH_AV), -1, 1.2)
    Lj = np.einsum('nij,njk->nik', _ry(np.radians(4.0 * mx)), _rx(aj))
    pm = _pos(P_MAC)
    Mj = _aff(Lj, pm, dvec(.011 * mx, -.0015 * pos(mav), .005 * mo + .012 * mav))
    put(MAC, Mj)
    # ---- lèvres
    ety = np.clip(c(C_ETIRE), -1.2, 1.2)
    av = np.clip(c(C_AVANCE), 0, 1.2)
    en = np.clip(c(C_ENTONNOIR), 0, 1.2)
    se = np.clip(c(C_SERRE), 0, 1.2)
    re_ = np.clip(c(C_RENTRE), -1, 1.2)
    lsup = np.clip(c(C_LEVRE_SUP), 0, 1.2)
    linf = np.clip(c(C_LEVRE_INF), -1, 1.2)
    ec = np.clip(c(C_ECARTE), 0, 1.2)
    mord = np.clip(c(C_MORD), 0, 1.2)
    bx = np.clip(c(C_BOUCHE_X), -1, 1)
    sxl = 1 + .16 * pos(ety) - .2 * neg(ety) - .13 * av - .06 * en
    gap = np.radians(21.0 * mo) * .255                                       # de combien la mâchoire a écarté les lèvres
    # lèvre du haut
    a_up = np.radians(-18.0 * en - 9.0 * lsup + 28.0 * pos(re_) - 14.0 * neg(re_))
    L_up = np.einsum('nij,njk->nik', _diag(sxl, 1 - .26 * se + .1 * en, np.ones(n)), _rx(a_up))
    Mu = _aff(L_up, _dp(P_LVH), dvec(.01 * bx, .0098 * lsup + .0045 * ec - .0022 * se - .3 * gap * se + .0016 * mord
                                        - .0026 * pos(re_),
                                        .0075 * av + .003 * lsup - .003 * pos(re_) + .0022 * en))
    put(LVH, Mu)
    # lèvre du bas (puis la mâchoire)
    a_lo = np.radians(18.0 * en + 12.0 * pos(linf) - 28.0 * pos(re_) + 14.0 * neg(re_) - 26.0 * mord)
    L_lo = np.einsum('nij,njk->nik', _diag(sxl, 1 - .26 * se + .1 * en, np.ones(n)), _rx(a_lo))
    dyl = (-.0098 * pos(linf) + .0062 * neg(linf) - .0052 * ec + .72 * gap * se + mord * (gap * .9 + .0058)
           + .0026 * pos(re_) + .0012 * se)
    dzl = .0075 * av + .0042 * neg(linf) - .003 * pos(re_) - .0072 * mord + .0022 * en
    Ml = _aff(L_lo, _dp(P_LVB), dvec(.01 * bx, dyl, dzl))
    put(LVB, np.einsum('nij,njk->nik', Ml, Mj))
    # coins
    for s, oc, cc in ((-1, COG, C_COIN_G), (1, COD, C_COIN_D)):
        co = np.clip(c(cc), -1.2, 1.3)
        pc = np.array([s * HW, YS, .238])
        dx = s * (.0062 * pos(co) + .0022 * neg(co) + .0125 * pos(ety) - .0148 * neg(ety) - .0062 * av - .0065 * en
                  - .0015 * se) + .01 * bx
        dy = .0105 * pos(co) - .0088 * neg(co)
        dzc = -.006 * pos(co) - .0052 * pos(ety) + .0062 * neg(ety) + .0072 * av + .0042 * en
        suit = (_app(Mj, _dp(pc)) - _dp(pc)) * (.46 - .1 * se[:, None])
        put(oc, _tr(dvec(dx, dy, dzc) + suit))
    # langue (puis la mâchoire) et chewing-gum
    la = np.clip(c(C_LANGUE), 0, 1.2)
    lh = np.clip(c(C_LANGUE_HAUT), 0, 1.2)
    lx = np.clip(c(C_LANGUE_X), -1, 1)
    L_la = np.einsum('nij,njk->nik', _ry(np.radians(12.0 * lx)),
                     np.einsum('nij,njk->nik', _rx(np.radians(-26.0 * lh)), _diag(1 + .12 * la, 1 - .25 * la, np.ones(n))))
    Mla = _aff(L_la, _dp(P_LAN), dvec(.016 * lx, .011 * la + .002 * lh, .044 * la))
    put(LAN, np.einsum('nij,njk->nik', Mla, Mj))
    g = np.clip(c(C_GUM), 0, 1)
    gxx = np.clip(c(C_GUM_X), -1, 1)
    pg = _dp([0.0, YS - .0045, _z_dents() - .016])
    Mg = _aff(_diag(g, g, g), pg, dvec(.024 * gxx, .0015 * np.abs(gxx) * 0, -.006 * np.abs(gxx) + .004 * (1 - np.abs(gxx))))
    put(GUM, np.einsum('nij,njk->nik', Mg, Mj))
    # joues, masséters
    for s, oj, om, cj, cg in ((-1, JOG, MSG, C_JOUE_G, C_GONFLE_G), (1, JOD, MSD, C_JOUE_D, C_GONFLE_D)):
        jo = np.clip(c(cj), 0, 1.2)
        gf = np.clip(c(cg), -1.2, 1.2)
        sc = 1 + .16 * pos(gf)
        put(oj, _aff(_diag(sc, sc, sc), _dp(P_JO[0 if s < 0 else 1]),
                     dvec(s * (.0125 * pos(gf) - .0125 * neg(gf)) + s * .0018 * jo, .0088 * jo - .002 * pos(gf),
                          .0032 * jo + .0068 * pos(gf) - .0075 * neg(gf))))
        sd = np.clip(c(C_SERRE_DENTS) + c(C_MASSETER), 0, 1.6)
        put(om, _tr(dvec(s * .0068 * sd, z0, .0022 * sd)))
    # nez
    nz = np.clip(c(C_NEZ), 0, 1.2)
    na = np.clip(c(C_NARINES), -1, 1.2)
    sxn = (1 + .07 * nz) * (1 + .24 * pos(na) - .17 * neg(na))
    syn = 1 + .06 * pos(na) - .03 * neg(na)
    Mn = _aff(_diag(sxn, syn, np.ones(n)), _PN_DEC[0], dvec(z0, .0055 * nz + .0018 * lsup, -.001 * nz) * NEZ_K)
    put(NEZ, Mn)
    # plis (sortent de sous la peau selon l'expression)
    si_m = (np.clip(c(C_SINT_G), 0, 1) + np.clip(c(C_SINT_D), 0, 1)) * .5
    se_m = (np.clip(c(C_SEXT_G), 0, 1) + np.clip(c(C_SEXT_D), 0, 1)) * .5
    sib = (np.clip(-c(C_SINT_G), 0, 1) + np.clip(-c(C_SINT_D), 0, 1)) * .5
    sort = lambda kk, nd: _tr(np.asarray(nd)[None, :] * (np.clip(kk, 0, 1) * .0064)[:, None] * k)
    put(PLF, sort(1.25 * (si_m + se_m) * .5 + .3 * si_m, [0, .08, 1]))
    put(PLG, sort(1.15 * fr + .35 * sib, [0, 0, 1]))
    put(PLN, sort(1.2 * nz + .25 * pos(na), [0, .2, 1]))
    for s, o, cc, cj in ((-1, PNG, C_COIN_G, C_JOUE_G), (1, PND, C_COIN_D, C_JOUE_D)):
        kk = .62 * pos(c(cc)) + .45 * np.clip(c(cj), 0, 1) + .8 * lsup + .35 * nz
        put(o, sort(kk, [s * .45, .1, .89]))
    # détails d'état : poudre (suit le nez), veines, cernes, snus
    po = np.clip(c(C_POUDRE), 0, 1)
    put(POU, np.einsum('nij,njk->nik', _tr(dvec(z0, z0, -.006 * (1 - po))), Mn))
    put(VEI, _tr(dvec(z0, z0, -.0055 * (1 - np.clip(c(C_VEINES), 0, 1)))))
    ce_ = np.clip(c(C_CERNES), 0, 1)
    put(CER, _tr(dvec(z0, .003 * (1 - ce_), -.0085 * (1 - ce_))))
    sn = np.sqrt(np.clip(c(C_SNUS), 0, 4)) / math.sqrt(2.0)
    scn = 1 + .3 * sn
    put(SNU, _aff(_diag(scn, scn, scn), _dp(P_SNU), dvec(-.0032 * sn, -.001 * sn, .0085 * sn)))
    return out


_NEUTRE = [None]


def neutre():
    if _NEUTRE[0] is None:
        _NEUTRE[0] = expr_locales(np.zeros((1, NB_EXPR)))[0]
    return _NEUTRE[0]


def point_bouche(E=None):
    """le milieu de la bouche (entre les lèvres), dans le repère de la tête (après ECH_TETE)."""
    return decor_point(np.array([0.0, YS, _z_dents() + .0098]) * _ech())      # (V30b : la bouche a bougé)


def decale_bouche():
    """V30b : de combien la bouche a bougé (y, z) dans le repère final de la tête (clope, goulot...)."""
    p = np.array([0.0, YS, _z_dents() + .0098]) * _ech()
    q = decor_point(p)
    return float(q[1] - p[1]), float(q[2] - p[2])
