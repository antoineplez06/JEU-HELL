# -*- coding: utf-8 -*-
"""
TRACE (V14) : le mini-jeu de la trace, sur l'écran du téléphone posé à plat (visuel d'Enzo).
Même niveau de soin que le mini-jeu de roulage : vue de près, tes deux mains, chaque geste à la souris avec
sa jauge et sa zone verte, une bulle qui dit ce qu'on survole, et une note sur 20 à la fin.

  1. Verser   : prendre le pochon, Espace maintenu au-dessus du téléphone (ce qui tombe à côté est perdu).
  2. Écraser  : prendre les clés (sans clés, pas de trace), Espace maintenu sur le tas : les cailloux cassent.
                Trop longtemps d'affilée : ça s'éparpille.
  3. Tracer   : prendre la carte, glisser (clic maintenu) : elle ramasse la poudre et la redépose derrière elle.
  4. Le billet: prendre le billet, R maintenu pour le rouler, relâcher dans le vert.
  5. Sniffer  : billet roulé en main, Espace maintenu le long de la ligne, à la bonne vitesse. Le souffle
                s'épuise ; relâcher en écartant le billet, sinon tu souffles dans la trace.
Clic droit (main vide) sur la poudre qui reste : sur les gencives. Échap : ranger.
C'est un jeu satirique : les règles ci-dessous sont des règles de jeu.
"""
import math
import random
import numpy as np
from ursina import Entity, Vec3, Text, camera, color, mouse, destroy

G = None
rng = random.Random(1717)
O = Vec3(300.0, 0.0, -318.0)                  # le plan de travail, loin de la ville (comme le roulage)
CAM = (0.0, .57, -.35)
TEL = (0.0, .016, .152, .074)                 # centre x, z, longueur (x), largeur (z) du téléphone
TEL_H = .0095                                 # hauteur de l'écran
ECRAN = (-.071, .071, .016 - .032, .016 + .032)
HOME = dict(pochon=(-.205, .092), cles=(.205, .095), carte=(.2, -.088), billet=(-.205, -.09))
TAILLE = dict(pochon=(.022, .028), cles=(.035, .03), carte=(.045, .029), billet=(.06, .03))
NOMS = dict(pochon='Le pochon', cles='Tes clés', carte='La carte', billet='Un billet de 10', tel='Ton téléphone',
            poudre='La poudre')
NMAX = 420
DOSE_NORMALE = (.8, 1.25)                     # une trace « normale » (1 = la trace du jeu d'avant)
LIGNE_OK = (.05, .085)                        # longueur d'une belle ligne (m)
GUIDE = (-.033, .033, .016)                   # V15 : le guide vert de la ligne (x0, x1, z) sur l'écran
SNAP = .016                                   # la poudre à moins de 1,6 cm du guide se range dessus
ETAT = dict(actif=False, root=None, o=None, t=0.0, ui=None, note_ui=None, etape='verser', verse=0.0, perdu=0.0,
            absorbe=0.0, souffle=0.0, souffle_cd=0.0, tape_t=0.0, tape_suite=0.0, roule=None, billet_q=None,
            atchoum=0, souffle_dedans=0, narine=0, verdict_t=0.0, jauge_t=0.0, lights=None, fin=None)
MAIN = dict(x=0.0, z=0.0, hx=0.0, hz=0.0, tient=None, survol=None, drag=False, px=0.0, pz=0.0)
OBJ = {}
P = dict(pos=np.zeros((NMAX, 2)), taille=np.zeros(NMAX), masse=np.zeros(NMAX), vivant=np.zeros(NMAX, bool),
         porte=np.zeros(NMAX, bool), sol=np.zeros(NMAX, bool), lock=np.zeros(NMAX), e=[])


def init(g):
    global G
    G = g


def actif():
    return ETAT['actif']


def _bac():
    try:
        return float(G.soiree.IV.bac)
    except Exception:
        return 0.0


def _dire(txt, dur=1.6):
    try:
        G.joueur.dire(txt, dur)
    except Exception:
        pass


def _son(nom, vol=.6, rate=1.0):
    try:
        G.son.jouer(nom, (G.joueur.x, 1.2, G.joueur.z), vol, rate=rate)
    except Exception:
        pass


# ---------------------------------------------------------------------------------------------- modèles
def _ent(mb, nom, lum=False, parent=None):
    import rendu as RD
    e = Entity(parent=parent or ETAT['root'], shader=RD.LUMINEUX if lum else RD.MONDE)
    mb.node(nom).reparent_to(e)
    return e


def _m_surface(wc):
    import formes as F
    mb = F.MB()
    if wc:                                    # le couvercle des toilettes (le grand classique)
        mb.rbox((0, -.03, .02), (.62, .06, .44), .12, '#ffffff')
        mb.rbox((0, -.064, .02), (.66, .02, .48), .1, '#d8d6e0')
        mb.cyl((0, -.03, .26), .035, .03, '#c9c6dc', M=F.rot_z(90), seg=10)
    else:                                     # une table en bois sombre, un peu vernie
        mb.box((0, -.02, 0), (.9, .04, .6), '#5a3a26')
        for k in range(9):
            mb.box((0, .0006, -.27 + k * .068), (.9, .0012, .004), '#4a2e1e')
        mb.box((0, -.0005, 0), (.9, .0002, .6), '#6a4630')
    return mb


def _m_tel():
    import formes as F
    mb = F.MB()
    x, z, L, W = TEL
    mb.rbox((x, TEL_H / 2, z), (L, TEL_H, W), .009, '#17171c')                   # coque
    mb.rbox((x, TEL_H - .0004, z), (L - .004, .001, W - .004), .007, '#050507')  # écran noir
    mb.rbox((x + L * .38, TEL_H + .0005, z + W * .3), (.016, .001, .006), .002, '#101014')  # haut-parleur / encoche
    mb.box((x + .02, TEL_H + .00005, z - .012), (.09, .0001, .002), '#24242c')   # un reflet
    mb.box((x - .03, TEL_H + .00005, z + .01), (.05, .0001, .0015), '#1c1c24')
    return mb


def _m_pochon():
    import formes as F
    mb = F.MB()
    mb.box((0, .003, 0), (.04, .006, .05), '#e9eef6')
    mb.rbox((0, .0045, .004), (.032, .007, .034), .003, '#fbfbfd')               # la poudre dedans
    mb.box((0, .006, -.023), (.041, .002, .004), '#d6262f')                      # zip rouge
    return mb


def _m_billet(roule):
    import formes as F
    mb = F.MB()
    if roule:                                 # le tube part du bout (en 0) vers le nez (vers -z, la caméra)
        mb.cyl((0, 0, 0), .0055, .07, '#9ac3a0', M=F.rot_x(-90), seg=12)
        mb.cyl((0, 0, -.0002), .0043, .0006, '#2a4a32', M=F.rot_x(-90), seg=12)
        mb.box((0, .0056, -.035), (.002, .0004, .066), '#5a8a62')
    else:
        mb.box((0, .0008, 0), (.12, .0016, .062), '#9ac3a0')
        mb.box((-.03, .0018, 0), (.04, .0004, .045), '#c9e2c6')
        for k in range(3):
            mb.box((.03, .0018, -.015 + k * .015), (.04, .0004, .004), '#5a8a62')
        mb.cyl((-.03, .0018, 0), .012, .0004, '#5a8a62', seg=14)
    return mb


def _m_grain(roche):
    import formes as F
    mb = F.MB()
    if roche:
        mb.ell((0, .0, 0), (1.0, .6, .85), '#f4f4f6', seg=6, rings=3)
        mb.ell((.3, .25, .2), (.5, .35, .45), '#ffffff', seg=5, rings=3)
    else:
        mb.ell((0, .0, 0), (1.0, .45, 1.0), '#f7f7fa', seg=5, rings=3)
    return mb


def _carte_tex():
    """ta vraie carte d'identité si tu l'as, sinon la carte de fidélité du Pakpak."""
    try:
        if G.papiers.PORTEFEUILLE:
            return G.papiers.texture(G.papiers.PORTEFEUILLE[0])
    except Exception:
        pass
    from PIL import Image, ImageDraw
    from ursina import Texture
    im = Image.new('RGBA', (320, 202), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 319, 201), 16, fill=(214, 38, 47, 255))
    d.rectangle((0, 120, 319, 150), fill=(255, 210, 58, 255))
    d.text((18, 20), 'PAKPAK', fill=(255, 255, 255, 255))
    d.text((18, 50), 'CARTE FIDELITE', fill=(255, 230, 200, 255))
    d.text((18, 165), 'N 000 042 - 1 point', fill=(255, 255, 255, 255))
    return Texture(im)


def _m_paille():
    import formes as F
    mb = F.MB()
    mb.cyl((0, 0, -.06), .0032, .12, '#f4f2f8', M=F.rot_x(90), seg=10)
    for k in range(6):
        mb.cyl((0, 0, -.058 + k * .02), .0034, .008, '#e8356a', M=F.rot_x(90), seg=10)
    return mb


def _m_boule():
    """V31 : une boule de Ritaline (blanche, un peu crayeuse), le repère au sol."""
    import formes as F
    mb = F.MB()
    mb.ell((0, .009, 0), (.011, .009, .011), '#f6f6f2', seg=12, rings=8)
    mb.ell((.003, .014, -.002), (.004, .003, .004), '#ffffff', seg=6, rings=3)
    mb.ell((-.004, .006, .004), (.003, .002, .003), '#d8d6cc', seg=6, rings=3)
    return mb


def _m_cuillere():
    """V31 : la cuillère du SDF vue de près. Le creux est en 0 (dos tourné vers le bas, c'est lui qui écrase) et le
    manche part vers la main (vers la caméra, à droite)."""
    import formes as F
    mb = F.MB()
    mb.ell((0, .004, 0), (.016, .004, .022), '#c9ccd6', seg=14, rings=6)
    mb.ell((0, .0072, 0), (.012, .0012, .017), '#8a8e9a', seg=12, rings=4)
    mb.ell((.002, .0078, .004), (.005, .0008, .006), '#7a5a3a', seg=8, rings=3)     # un reste de raviolis
    for k in range(10):
        u = k / 9
        mb.ell((.028 * u, .006 + .012 * u, -.022 - .085 * u), (.0035, .0018, .006), '#b9bcc6', seg=6, rings=3)
    return mb


def outil_nom():
    return {'cles': 'clés', 'cuillere': 'cuillère', 'carte': 'tranche de la carte'}.get(ETAT.get('outil', 'cles'), 'clés')


def _nom(k):
    if ETAT.get('mode') == 'ritaline':
        if k == 'pochon':
            return 'La boule de Ritaline'
        if k == 'poudre':
            return 'La Ritaline écrasée'
    if k == 'cles' and ETAT.get('outil') == 'cuillere':
        return 'La cuillère (volée)'
    return NOMS[k]


def _guide(on):
    """V15 : le guide de la ligne (deux crochets verts et des pointillés) sur l'écran."""
    if ETAT.get('guide') is None:
        import formes as F
        import rendu as RD
        mb = F.MB()
        gx0, gx1, gz = GUIDE
        y = TEL_H + .0007
        for x in (gx0, gx1):
            s = -1 if x < 0 else 1
            mb.box((x, y, gz), (.0012, .0004, .012), '#6dff9a')
            mb.box((x - s * .002, y, gz - .006), (.004, .0004, .0012), '#6dff9a')
            mb.box((x - s * .002, y, gz + .006), (.004, .0004, .0012), '#6dff9a')
        for k in range(11):
            x = gx0 + .004 + k * (gx1 - gx0 - .008) / 10
            mb.box((x, y, gz), (.0026, .0003, .0006), '#6dff9a')
        e = Entity(parent=ETAT['root'], shader=RD.LUMINEUX)
        mb.node('guide_ligne').reparent_to(e)
        ETAT['guide'] = e
    ETAT['guide'].enabled = on


def _construire():
    import formes as F
    import rendu as RD
    root = ETAT['root'] = Entity(position=O)
    ETAT['surf_bois'] = _ent(_m_surface(False), 'surface')
    ETAT['surf_wc'] = _ent(_m_surface(True), 'surface_wc')
    _ent(_m_tel(), 'tel')
    OBJ['pochon'] = dict(e=_ent(_m_pochon(), 'pochon'), h=.007)
    ec = G.papiers.modele_cles()                     # le trousseau (déjà une entité)
    ec.parent = root
    OBJ['cles'] = dict(e=ec, h=.006)
    ETAT['m_pochon'], ETAT['m_cles'] = OBJ['pochon']['e'], ec          # V31 : ritaline / sans clés
    ETAT['m_boule'] = _ent(_m_boule(), 'boule_rita')
    ETAT['m_cuillere'] = _ent(_m_cuillere(), 'cuillere_pres')
    ETAT['m_boule'].enabled = ETAT['m_cuillere'].enabled = False
    e = Entity(parent=root, model='quad', texture=_carte_tex(), rotation_x=90, scale=(.0856, .054), double_sided=True)
    OBJ['carte'] = dict(e=e, h=.001)
    OBJ['billet'] = dict(e=_ent(_m_billet(False), 'billet'), h=.002)
    ETAT['billet_roule'] = _ent(_m_billet(True), 'billet_roule')
    ETAT['billet_roule'].enabled = False
    g_fin, g_roche = _m_grain(False).node('grain'), _m_grain(True).node('roche')
    P['e'] = []
    for i in range(NMAX):
        e = Entity(parent=root, shader=RD.MONDE)
        (g_roche if i % 4 == 0 else g_fin).copy_to(e)
        e.enabled = False
        P['e'].append(e)
    # les mains (les mêmes que dans le mini-jeu de roulage)
    import roulage as RL
    ETAT['mains'] = {}
    try:
        Lk = G.joueur.L
    except Exception:
        import persos as PS
        Lk = PS.look(random.Random(1))
    for dr in (True, False):
        for pose in ('ouverte', 'pince', 'prise', 'pointe'):
            m = _ent(RL._m_main_fp(Lk, pose, dr), 'tmain_%s_%d' % (pose, dr))
            m.enabled = False
            ETAT['mains'][(dr, pose)] = m
    if ETAT['lights'] is None:
        ETAT['lights'] = RD.lumieres_atelier()


# ---------------------------------------------------------------------------------------------- poudre
def _vivants(sur_ecran=None):
    m = P['vivant'] & ~P['porte']
    if sur_ecran is not None:
        x, z = P['pos'][:, 0], P['pos'][:, 1]
        dedans = (x > ECRAN[0]) & (x < ECRAN[1]) & (z > ECRAN[2]) & (z < ECRAN[3])
        m = m & (dedans if sur_ecran else ~dedans)
    return m


def _ajouter(x, z, masse, roche=False):
    libres = np.nonzero(~P['vivant'])[0]
    if len(libres) == 0:
        return None
    i = int(libres[0]) if not roche else int(next((k for k in libres if k % 4 == 0), libres[0]))
    P['pos'][i] = (x, z)
    P['masse'][i] = masse
    P['taille'][i] = rng.uniform(.0042, .0062) if (roche or i % 4 == 0) else rng.uniform(.0016, .0024)
    P['vivant'][i] = True
    P['porte'][i] = False
    P['lock'][i] = 0.0
    dedans = ECRAN[0] < x < ECRAN[1] and ECRAN[2] < z < ECRAN[3]
    P['sol'][i] = not dedans
    return i


def _retirer(i):
    P['vivant'][i] = False
    P['porte'][i] = False
    P['e'][i].enabled = False


def masse_ecran():
    return float(P['masse'][_vivants(True)].sum())


def finesse():
    m = _vivants(True)
    tot = P['masse'][m].sum()
    if tot <= 1e-6:
        return 1.0
    roche = P['masse'][m & (P['taille'] > .0028)].sum()
    return float(1.0 - roche / tot)


def ligne():
    """(longueur, épaisseur, régularité) de la poudre sur l'écran."""
    m = _vivants(True)
    pts = P['pos'][m]
    w = P['masse'][m]
    if len(pts) < 4 or w.sum() <= 1e-6:
        return 0.0, 1.0, 0.0
    c = (pts * w[:, None]).sum(0) / w.sum()
    d = pts - c
    cov = (d * w[:, None]).T @ d / w.sum()
    val, vec = np.linalg.eigh(cov)
    ax = vec[:, 1]
    u = d @ ax
    v = d @ vec[:, 0]
    a, b = np.percentile(u, 4), np.percentile(u, 96)
    L = float(b - a)
    ep = float(np.percentile(np.abs(v), 75))
    nb = 8
    h, _ = np.histogram(u, bins=nb, range=(a, b), weights=w)
    reg = float(max(0.0, 1.0 - h.std() / max(1e-6, h.mean()))) if L > .01 else 0.0
    return L, ep, reg


# ---------------------------------------------------------------------------------------------- entrer / sortir
def entrer(o, mode='coke'):
    """clic droit avec la coke en main : on sort le téléphone et on le pose à plat.
    V31 : mode 'ritaline' : une boule à poser et à écraser à la cuillère (volée au SDF). Sans clés, la coke
    s'écrase avec la cuillère si on l'a, sinon avec la tranche de la carte."""
    if ETAT['root'] is None:
        _construire()
    j = G.joueur
    ETAT['mode'] = mode
    a_cuill = any(q.p is not None and q.p.key == 'cuillere' for q in G.magasin.INV)
    if mode == 'ritaline':
        ETAT['outil'] = 'cuillere'
    else:
        ETAT['outil'] = 'cles' if G.papiers.a_une_cle() else ('cuillere' if a_cuill else 'carte')
    for k_, (a_, b_) in (('pochon', ('m_boule', 'm_pochon')), ('cles', ('m_cuillere', 'm_cles'))):
        on = (mode == 'ritaline') if k_ == 'pochon' else (ETAT['outil'] == 'cuillere')
        ETAT[a_].enabled = False
        ETAT[b_].enabled = False
        OBJ[k_]['e'] = ETAT[a_] if on else ETAT[b_]
    ETAT['boule_posee'] = False
    ETAT.update(actif=True, o=o, t=0.0, etape='verser', verse=0.0, perdu=0.0, absorbe=0.0, souffle=0.0, souffle_cd=0.0,
                tape_t=0.0, tape_suite=0.0, roule=None, billet_q=None, atchoum=0, souffle_dedans=0, narine=0, fin=None,
                gencives=0.0, verse_sur=0.0)
    ETAT['root'].enabled = True
    wc = False
    try:
        wc = G.D.zone_club(j.x, j.z) in ('wc_h', 'wc_f')
    except Exception:
        pass
    ETAT['wc'] = wc
    ETAT['surf_bois'].enabled = not wc
    ETAT['surf_wc'].enabled = wc
    P['vivant'][:] = False
    P['porte'][:] = False
    for e in P['e']:
        e.enabled = False
    for k, (x, z) in HOME.items():
        OBJ[k]['x'], OBJ[k]['z'] = x, z
        OBJ[k]['e'].enabled = True
        OBJ[k]['e'].position = Vec3(x, OBJ[k]['h'], z)
        OBJ[k]['e'].rotation = (90, 0, 0) if k == 'carte' else (0, 0, 0)
    ETAT['billet_roule'].enabled = False
    if ETAT['outil'] == 'carte':                     # V31 : ni clés ni cuillère : la carte fait tout
        OBJ['cles']['e'].enabled = False
    MAIN.update(tient=None, survol=None, drag=False, x=0.0, z=0.0, hx=0.0, hz=-.05)
    # V15 : une paille dans les poches ? On sniffe avec (pas besoin de rouler le billet)
    pa = next((q for q in G.magasin.INV if q.p is not None and q.p.key == 'paille'), None)
    ETAT['paille'] = pa is not None
    if ETAT.get('paille_e') is None:
        import rendu as RD
        e = Entity(parent=ETAT['root'], shader=RD.MONDE)
        _m_paille().node('paille').reparent_to(e)
        ETAT['paille_e'] = e
    ETAT['paille_e'].enabled = ETAT['paille']
    if ETAT['paille']:
        ETAT['billet_q'] = 1.0
        OBJ['billet']['e'].enabled = False
        ETAT['paille_e'].position = Vec3(HOME['billet'][0], .0035, HOME['billet'][1])
        ETAT['paille_e'].rotation = (0, 90, 0)
    _guide(False)
    if ETAT['note_ui'] is not None:
        destroy(ETAT['note_ui'])
        ETAT['note_ui'] = None
    try:
        import rendu as RD
        if ETAT['lights']:
            RD.set_light(ETAT['lights'][0], (O.x - .3, O.y + .9, O.z + .5), (1.0, .9, .78), 2.8, 1.35)
            RD.set_light(ETAT['lights'][1], (O.x + .5, O.y + .6, O.z - .2), (.6, .7, 1.0), 2.0, .6)
    except Exception:
        pass
    mouse.locked = False
    mouse.visible = False
    j.geste, j.gt, j.geste_dur = 'roule', 0.0, 9999.0
    G.UI.hud(False)
    _ui(True)
    ETAT['temoins'] = _temoins()
    _dire(rng.choice(["*sort le téléphone et le pose à plat*", "Bon. Discret. Discret...", "*regarde à gauche, à droite*"]),
          1.8)
    if ETAT['outil'] == 'carte':
        _verdict("Pas de clés : tu écraseras avec la tranche de la carte.", '#ffd166')
    return True


def _temoins():
    """qui peut te voir faire (au moment où tu commences) : 0 dans une cabine des toilettes."""
    j = G.joueur
    try:
        z = G.D.zone_club(j.x, j.z)
    except Exception:
        z = None
    if z in ('wc_h', 'wc_f') and G.toilettes.cache():   # V15 : dans une cabine porte fermée, personne ne voit
        return 0
    n = 0
    for q in G.NPCS:
        if q.actif and q.etat == 'ok' and math.hypot(q.x - j.x, q.z - j.z) < 6.5:
            if z in ('wc_h', 'wc_f') and G.D.zone_club(q.x, q.z) != z:
                continue                                # derrière le mur des toilettes : il ne voit rien
            n += 1
    return n


def sortir(fini=False):
    j = G.joueur
    o = ETAT['o']
    G.papiers.rendre_cle_pretee()
    # ce qui reste dans le sachet y est déjà ; la poudre sur l'écran et sur la table est perdue
    reste = masse_ecran() + float(P['masse'][_vivants(False)].sum())
    if reste > .05 and not fini:
        _dire(rng.choice(["*souffle tout par terre en paniquant*", "*range le téléphone en vitesse*"]), 1.8)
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
    if o is not None and o.cl <= 1e-3 and o in G.magasin.INV:
        G.magasin.retirer(o)
        o.detruire()
    if ETAT['absorbe'] > .02 or ETAT.get('gencives', 0) > .01:
        dose = ETAT['absorbe'] + ETAT.get('gencives', 0) * .3
        if ETAT.get('mode') == 'ritaline':
            G.pharmacie.appliquer_ritaline(dose, finesse_finale=ETAT.get('fin_q', .7))
        else:
            G.substances.appliquer_trace(dose, finesse_finale=ETAT.get('fin_q', .7))
        _reperage()


def _reperage():
    """quelqu'un t'a vu ? Dans la boîte : dehors. Dans la rue : ça parle, et si un flic passe..."""
    n = ETAT.get('temoins', 0)
    if n <= 0:
        return
    p_vu = min(.85, .12 * n) * (1 - .25 * G.competences.rang('ni_vu'))
    if rng.random() > p_vu:
        return
    j = G.joueur
    q = min((q for q in G.NPCS if q.actif and q.etat == 'ok'), key=lambda q: math.hypot(q.x - j.x, q.z - j.z), default=None)
    if q is not None:
        q.dire(rng.choice(["Il vient de se faire une trace, là, devant tout le monde ?!", "Euh... t'es sérieux ?",
                           "La discrétion, tu connais ?"]), 2.6, '#ff9a9a')
    G.combat.madness(80, 'Se faire une trace devant tout le monde')
    if G.JS.get('in_club'):
        G.boite.ejecter("Une trace sur MA piste ?! Dehors. Et ne reviens pas ce soir.")
    else:
        for f in getattr(G.police, 'FLICS', []):
            if f.actif and math.hypot(f.x - j.x, f.z - j.z) < 16 and hasattr(G.police, 'appeler'):
                G.police.appeler(G, 'deal')
                break


# ---------------------------------------------------------------------------------------------- interface
def _ui(on):
    if ETAT['ui'] is None:
        ETAT['ui'] = Text("Clic : prendre / poser   ·   Espace maintenu : verser, écraser, sniffer   ·   Glisser : tracer avec la carte\n"
                          "R maintenu : rouler le billet   ·   Clic droit : sur les gencives   ·   Échap : ranger",
                          parent=camera.ui, origin=(0, 0), position=(0, -.455), scale=.68, color=color.rgba(1, 1, 1, .62))
        b_ = ETAT['bulle'] = Entity(parent=camera.ui, z=-.2)
        b_.fond = Entity(parent=b_, model='quad', color=color.rgba(.06, .06, .09, .86), z=.01)
        b_.bord = Entity(parent=b_, model='quad', color=color.rgba(1, .82, .35, .95), z=.005)
        ETAT['label'] = Text('', parent=b_, origin=(0, 0), scale=1.05, color=color.white)
        ETAT['hint'] = Text('', parent=b_, origin=(0, .5), scale=.74, color=color.rgba(1, .93, .7, 1))
        jg = ETAT['jauge'] = Entity(parent=camera.ui, position=(0, -.36))
        Entity(parent=jg, model='quad', scale=(.42, .032), color=color.rgba(0, 0, 0, .65))
        jg.zone = Entity(parent=jg, model='quad', scale=(.1, .032), color=color.rgba(.3, .9, .45, .55), z=-.01)
        jg.fill = Entity(parent=jg, model='quad', scale=(.0, .022), origin=(-.5, 0), x=-.21,
                         color=color.rgba(1, .85, .4, .95), z=-.02)
        jg.txt = Text('', parent=jg, origin=(0, -.5), y=.026, scale=.8, color=color.white)
        ETAT['verdict'] = Text('', parent=camera.ui, origin=(0, 0), position=(0, -.29), scale=1.3, color=color.white)
        ETAT['etapes'] = Text('', parent=camera.ui, origin=(-.5, .5), position=(-.86, .44), scale=.8,
                              color=color.rgba(1, 1, 1, .8))
    for k in ('ui', 'bulle', 'jauge', 'verdict', 'etapes'):
        ETAT[k].enabled = on
    if not on and ETAT['note_ui'] is not None:
        ETAT['note_ui'].enabled = False


def _jauge(titre, v, zone, vmax=1.3):
    jg = ETAT['jauge']
    jg.enabled = True
    a, b = zone
    jg.zone.scale_x = .42 * (b - a) / vmax
    jg.zone.x = -.21 + .42 * (a + b) / 2 / vmax
    jg.fill.scale_x = .42 * max(0.0, min(v, vmax)) / vmax
    jg.fill.color = color.rgba(.4, 1, .55, .95) if a <= v <= b else (
        color.rgba(1, .85, .4, .95) if v < a else color.rgba(1, .4, .35, .95))
    jg.txt.text = titre
    ETAT['jauge_t'] = .25


def _verdict(txt, col='#ffffff'):
    ETAT['verdict'].text = txt
    ETAT['verdict'].color = color.hex(col)
    ETAT['verdict_t'] = 1.6


def _ecran_ui(x, y, z):
    from panda3d.core import Point3, Point2
    from ursina import window, scene
    p = camera.get_relative_point(scene, Point3(O.x + x, O.y + y, O.z + z))
    p2 = Point2()
    if not camera.lens.project(p, p2):
        return None
    return (p2.x * window.aspect_ratio * .5, p2.y * .5)


def _bulle(nom, hints, pos):
    b_ = ETAT['bulle']
    if not nom or pos is None:
        b_.enabled = False
        return
    b_.enabled = True
    ETAT['label'].text = nom
    ETAT['hint'].text = hints
    w = max(ETAT['label'].width, ETAT['hint'].width) + .04
    h = .05 + (.03 * (hints.count('\n') + 1) if hints else 0)
    b_.position = (pos[0], pos[1] + .09)
    b_.fond.scale = (w, h)
    b_.bord.scale = (w + .006, h + .006)
    ETAT['label'].y = h / 2 - .025
    ETAT['hint'].y = h / 2 - .048


def _etapes():
    rita = ETAT.get('mode') == 'ritaline'
    lst = [('verser', 'Poser la boule sur le téléphone' if rita else 'Verser'), ('ecraser', 'Écraser (%s)' % outil_nom()),
           ('tracer', 'Tracer (carte, sur le guide vert)'),
           ('billet', 'Prendre la paille' if ETAT.get('paille') else 'Rouler le billet'), ('sniffer', 'Sniffer')]
    ordre = [k for k, _ in lst]
    cur = ordre.index(ETAT['etape']) if ETAT['etape'] in ordre else len(ordre)
    out = []
    for i, (k, n) in enumerate(lst):
        out.append(('[x] ' if i < cur else ('>>  ' if i == cur else '[  ] ')) + n)
    ETAT['etapes'].text = ('LA RITALINE' if rita else 'LA TRACE') + '\n' + '\n'.join(out)


# ---------------------------------------------------------------------------------------------- caméra / souris
def camera_trace(dt):
    ETAT['t'] += dt
    G.cam_pivot.position = Vec3(O.x, O.y + CAM[1], O.z + CAM[2])
    G.cam_pivot.rotation = (60, 0, 0)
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


def _survol(x, z):
    best, bd = None, 9.0
    for k, o in OBJ.items():
        visible = o['e'].enabled or (k == 'billet' and (ETAT['billet_roule'].enabled or
                                                         (ETAT.get('paille') and ETAT['paille_e'].enabled)))
        if not visible or MAIN['tient'] == k or (k == 'billet' and MAIN['tient'] == 'billet_r'):
            continue
        hx, hz = TAILLE[k]
        dx = max(0.0, abs(x - o['x']) - hx)
        dz = max(0.0, abs(z - o['z']) - hz)
        d = math.hypot(dx, dz)
        if d < .028 and d < bd:                        # V15 : des zones bien plus larges
            best, bd = k, d
    if best is None:
        m = _vivants()
        if m.any():
            dd = np.hypot(P['pos'][m, 0] - x, P['pos'][m, 1] - z)
            if dd.min() < .02:
                return 'poudre'
        if ECRAN[0] - .006 < x < ECRAN[1] + .006 and ECRAN[2] - .006 < z < ECRAN[3] + .006:
            return 'tel'
    return best


# ---------------------------------------------------------------------------------------------- entrées
def entree(key):
    if not ETAT['actif']:
        return False
    if key == 'escape':
        if ETAT['note_ui'] is not None:
            sortir(fini=True)
        elif ETAT['absorbe'] > .05:                   # déjà sniffé : d'abord la note
            _note()
        else:
            sortir()
        return True
    if ETAT['note_ui'] is not None:
        if key in ('left mouse down', 'enter', 'space'):
            sortir(fini=True)
        return True
    if key == 'left mouse down':
        _clic()
        return True
    if key == 'left mouse up':
        if MAIN['drag']:
            MAIN['drag'] = False
            _deposer_tout()
        return True
    if key == 'right mouse down':
        _gencives()
        return True
    if key == 'r up' and ETAT['roule'] is not None:
        _fin_roule()
        return True
    if key == 'space up' and MAIN['tient'] == 'billet_r':
        _fin_inspiration()
        return True
    return True


def _clic():
    s = MAIN['survol']
    t = MAIN['tient']
    if t is not None and s in (None, 'tel', 'poudre') and t != 'carte':
        if t == 'billet_r' and s in ('tel', 'poudre'):
            return
        _poser(t)
        return
    if t == 'carte':
        if s in ('tel', 'poudre'):
            MAIN['drag'] = True
            MAIN['px'], MAIN['pz'] = MAIN['x'], MAIN['z']
            return
        _poser('carte')
        return
    if s in OBJ:
        if t is not None:
            _poser(t)
        if s == 'cles' and ETAT.get('outil', 'cles') == 'cles' and not G.papiers.a_une_cle():
            _verdict("Tes clés ? Perdues.", '#ff7b6b')
            return
        if s == 'billet' and ETAT.get('paille'):
            MAIN['tient'] = 'billet_r'
            ETAT['billet_roule'].enabled = False
            ETAT['paille_e'].enabled = True
            _son('ui_clic', .4)
            return
        if s == 'billet' and ETAT['billet_q'] is not None:
            MAIN['tient'] = 'billet_r'
        else:
            MAIN['tient'] = s
        OBJ[s]['e'].enabled = s != 'billet' or ETAT['billet_q'] is None
        if MAIN['tient'] == 'billet_r':
            OBJ['billet']['e'].enabled = False
            ETAT['billet_roule'].enabled = True
        _son('ui_clic', .4)


def _poser(k):
    x, z = MAIN['x'], MAIN['z']
    if k == 'billet_r':
        ETAT['billet_roule'].enabled = True
        k2 = 'billet'
    else:
        k2 = k
    if ECRAN[0] - .01 < x < ECRAN[1] + .01 and ECRAN[2] - .01 < z < ECRAN[3] + .01:
        x, z = HOME[k2]                                # pas sur le téléphone : on le remet à sa place
    x = max(-.28, min(.28, x))
    z = max(-.17, min(.17, z))
    OBJ[k2]['x'], OBJ[k2]['z'] = x, z
    if k == 'billet_r' and ETAT.get('paille'):
        ETAT['billet_roule'].enabled = False
        ETAT['paille_e'].position = Vec3(x, .0035, z)
        ETAT['paille_e'].rotation = (0, 90, 0)
        OBJ['billet']['e'].enabled = False
    elif k == 'billet_r':
        ETAT['billet_roule'].position = Vec3(x, .0055, z + .035)
        ETAT['billet_roule'].rotation = (0, 0, 0)
        OBJ['billet']['e'].enabled = False
    else:
        OBJ[k2]['e'].enabled = True
        OBJ[k2]['e'].position = Vec3(x, OBJ[k2]['h'], z)
        OBJ[k2]['e'].rotation = (90, 0, 0) if k2 == 'carte' else (0, 0, 0)
    MAIN['tient'] = None


def _gencives():
    """main vide, clic droit sur la poudre qui reste : on la frotte sur les gencives (ça gèle)."""
    if MAIN['tient'] is not None:
        return
    m = _vivants()
    if not m.any():
        return
    dd = np.hypot(P['pos'][:, 0] - MAIN['x'], P['pos'][:, 1] - MAIN['z'])
    pris = np.nonzero(m & (dd < .015))[0]
    if len(pris) == 0:
        return
    q = float(P['masse'][pris].sum())
    for i in pris:
        _retirer(int(i))
    ETAT['gencives'] = ETAT.get('gencives', 0.0) + q
    _verdict(rng.choice(["Les gencives qui gèlent...", "*se frotte les dents*", "Ça pique la langue !"]), '#c9e6ff')
    G.combat.madness(15, 'Se frotter les gencives')


# ---------------------------------------------------------------------------------------------- boucle
def maj(dt):
    if not ETAT['actif']:
        return
    pt = ETAT.get('souris_test') or _souris_plan(.012)
    if pt is None:
        return
    b = _bac()
    t = ETAT['t']
    k = b * .004 + .0018 + (.002 if G.substances.S.get('coke_t', 0) > 0 else 0)   # les mains tremblent
    x = pt[0] + (math.sin(t * 13.1) * .6 + math.sin(t * 7.3 + 1) * .4) * k
    z = pt[1] + (math.sin(t * 11.7 + 2) * .6 + math.sin(t * 5.9) * .4) * k
    MAIN['x'], MAIN['z'] = max(-.3, min(.3, x)), max(-.2, min(.2, z))
    if ETAT['note_ui'] is None:
        MAIN['survol'] = None if MAIN['drag'] else _survol(MAIN['x'], MAIN['z'])
        from ursina import held_keys
        hk = ETAT.get('touches_test') or {}
        esp = held_keys['space'] or hk.get('space', 0)
        rr = held_keys['r'] or hk.get('r', 0)
        tn = MAIN['tient']
        if tn == 'pochon':
            _verser(dt, esp)
        elif tn == 'cles':
            _ecraser(dt, esp)
        elif tn == 'carte' and MAIN['drag']:
            _tracer(dt)
        elif tn == 'carte' and ETAT.get('outil') == 'carte' and ETAT['etape'] in ('verser', 'ecraser'):
            _ecraser(dt, esp)                        # V31 : sans clés, on tape avec la tranche de la carte
        elif tn == 'billet':
            _rouler(dt, rr)
        elif tn == 'billet_r':
            _sniffer(dt, esp)
        _etape_auto()
        _guide(ETAT['etape'] == 'tracer' or MAIN['tient'] == 'carte')
        dose_sur = max(.05, ETAT['verse'] - ETAT['perdu'])
        if ETAT['etape'] == 'sniffer' and ETAT['absorbe'] > .05 and ETAT['fin'] is None and \
                masse_ecran() < max(.02, .12 * dose_sur):
            ETAT['fin'] = .8
    if ETAT['fin'] is not None:
        ETAT['fin'] -= dt
        if ETAT['fin'] <= 0 and ETAT['note_ui'] is None:
            _note()
    _visuels(dt)
    _textes()
    ETAT['verdict_t'] -= dt
    if ETAT['verdict_t'] <= 0 and ETAT['verdict'].text:
        ETAT['verdict'].text = ''
    ETAT['jauge_t'] -= dt
    if ETAT['jauge_t'] <= 0:
        ETAT['jauge'].enabled = False


def _etape_auto():
    m = masse_ecran()
    if ETAT['etape'] == 'verser' and m > .3 and MAIN['tient'] != 'pochon':
        ETAT['etape'] = 'ecraser'
    elif ETAT['etape'] == 'ecraser' and finesse() > .82 and MAIN['tient'] != 'cles':
        ETAT['etape'] = 'tracer'
    elif ETAT['etape'] == 'tracer' and MAIN['tient'] != 'carte' and ligne()[0] > .035:
        ETAT['etape'] = 'billet'
    elif ETAT['etape'] == 'billet' and ETAT['billet_q'] is not None:
        ETAT['etape'] = 'sniffer'
    _etapes()


# ------------------------------------------------------------------ 1. verser
def _poser_boule(esp):
    """V31 : la boule de Ritaline : Espace au-dessus du téléphone, on la pose (puis on l'écrase à la cuillère)."""
    o = ETAT['o']
    if not esp or ETAT.get('boule_posee') or o is None:
        return
    x, z = MAIN['x'], MAIN['z'] + .012
    if not (ECRAN[0] + .006 < x < ECRAN[1] - .006 and ECRAN[2] + .004 < z < ECRAN[3] - .004):
        _verdict("Sur le téléphone, la boule !", '#ffd166')
        return
    ETAT['boule_posee'] = True
    o.cl -= 1
    ETAT['verse'] += 1.0
    n = 9
    for k in range(n):                              # la boule = une grappe de gros morceaux durs
        a = k * 2 * math.pi / n
        rr = .0035 if k else 0.0
        i = _ajouter(x + math.cos(a) * rr, z + math.sin(a) * rr, 1.0 / n, roche=True)
        if i is not None:
            P['taille'][i] = rng.uniform(.0068, .0092)
    OBJ['pochon']['e'].enabled = False
    MAIN['tient'] = None
    _son('ui_clic', .5, rate=.7)
    _verdict("Posée. Maintenant, écrase-la à la cuillère.", '#7dffb0')


def _verser(dt, esp):
    if ETAT.get('mode') == 'ritaline':
        _poser_boule(esp)
        return
    o = ETAT['o']
    if not esp or o is None:
        if ETAT.get('versait'):
            ETAT['versait'] = False
            _juger_dose()
        return
    if o.cl <= 1e-3:
        _verdict("Le pochon est vide.", '#ffd166')
        return
    ETAT['versait'] = True
    debit = .85 * dt * (1.0 + .4 * math.sin(ETAT['t'] * 9))
    debit = min(debit, o.cl)
    o.cl -= debit
    ETAT['verse'] += debit
    disp = .006 + _bac() * .006
    n = max(1, int(debit / .011 + rng.random()))
    for _ in range(n):
        x = MAIN['x'] + rng.gauss(0, disp)
        z = MAIN['z'] + .012 + rng.gauss(0, disp)
        roche = rng.random() < .28
        i = _ajouter(x, z, debit / n, roche)
        if i is not None and P['sol'][i]:
            ETAT['perdu'] += debit / n
    m = masse_ecran()
    _jauge('Dose sur l\'écran : %s' % _nom_dose(m), m, DOSE_NORMALE, 2.0)
    if rng.random() < dt * 3:
        _son('pieces', .15, rate=2.2)


def _nom_dose(m):
    if m < .5:
        return 'une miette'
    if m < DOSE_NORMALE[0]:
        return 'petite'
    if m <= DOSE_NORMALE[1]:
        return 'normale'
    if m < 1.7:
        return 'grosse'
    return 'énorme (danger)'


def _juger_dose():
    m = masse_ecran()
    if m < DOSE_NORMALE[0]:
        _verdict("Un peu léger.", '#ffd166')
    elif m <= DOSE_NORMALE[1]:
        _verdict("Bonne dose.", '#7dffb0')
    else:
        _verdict("Euh... c'est beaucoup, là.", '#ff7b6b')
    if ETAT['perdu'] > .15:
        _dire("*en a mis à côté*", 1.4)


# ------------------------------------------------------------------ 2. écraser (avec les clés)
def _ecraser(dt, esp):
    if not esp:
        ETAT['tape_suite'] = max(0.0, ETAT['tape_suite'] - dt * 2)
        return
    ETAT['tape_suite'] += dt
    ETAT['tape_t'] -= dt
    if ETAT['tape_t'] > 0:
        return
    ETAT['tape_t'] = .16
    _son('pieces', .25, rate=rng.uniform(1.6, 2.1))
    x, z = MAIN['x'], MAIN['z']
    m = _vivants()
    idx = np.nonzero(m)[0]
    if len(idx):
        d = np.hypot(P['pos'][idx, 0] - x, P['pos'][idx, 1] - z)
        for i in idx[d < .014]:
            i = int(i)
            if P['taille'][i] > .0028:                  # un caillou : il casse en morceaux
                P['taille'][i] *= rng.uniform(.5, .68)
                if P['taille'][i] <= .0028:
                    mm = P['masse'][i]
                    P['masse'][i] = mm / 3
                    for _ in range(2):
                        _ajouter(P['pos'][i, 0] + rng.gauss(0, .002), P['pos'][i, 1] + rng.gauss(0, .002), mm / 3)
            P['pos'][i] += (rng.gauss(0, .0012), rng.gauss(0, .0012))
    if ETAT['tape_suite'] > 2.2:                         # on tape comme un sourd : ça s'éparpille
        for i in np.nonzero(_vivants())[0]:
            P['pos'][int(i)] += (rng.gauss(0, .004), rng.gauss(0, .004))
        _verdict("Doucement ! Ça part partout !", '#ff7b6b')
        ETAT['tape_suite'] = 1.2
        _maj_sol()
    f = finesse()
    _jauge('Écraser les cailloux : %d %% de fin' % (100 * f), f * 1.3, (.85 * 1.3, 1.3), 1.3)


def _maj_sol():
    x, z = P['pos'][:, 0], P['pos'][:, 1]
    dedans = (x > ECRAN[0]) & (x < ECRAN[1]) & (z > ECRAN[2]) & (z < ECRAN[3])
    nouveau = P['vivant'] & ~P['sol'] & ~dedans & ~P['porte']
    if nouveau.any():
        ETAT['perdu'] += float(P['masse'][nouveau].sum())
    P['sol'] = P['vivant'] & ~dedans


# ------------------------------------------------------------------ 3. tracer (avec la carte)
def _tracer(dt):
    x, z = MAIN['x'], MAIN['z']
    px, pz = MAIN['px'], MAIN['pz']
    d = math.hypot(x - px, z - pz)
    T = ETAT['t']
    m = P['vivant'] & ~P['porte'] & (P['lock'] < T)
    idx = np.nonzero(m)[0]
    if len(idx):                                       # la carte ramasse ce qu'elle touche (large : 2,5 cm)
        dd = np.hypot(P['pos'][idx, 0] - x, P['pos'][idx, 1] - z)
        for i in idx[dd < .025]:
            P['porte'][int(i)] = True
    porte = np.nonzero(P['porte'])[0]
    if d > 1e-4 and len(porte):                        # ...et redépose derrière elle en avançant
        f = min(1.0, d / .02)
        n = max(1, int(round(len(porte) * f)))
        ep = .0007 * (1 + _bac() * .8)
        gx0, gx1, gz = GUIDE
        for k, i in enumerate(porte[:n]):
            i = int(i)
            s = rng.random()
            qx = px + (x - px) * s
            qz = pz + (z - pz) * s
            if abs(qz - gz) < SNAP + .01:              # près du guide : la poudre se range dessus (V15 : facile)
                qz = gz + (qz - gz) * .25 + rng.gauss(0, ep)
                qx = max(gx0 - .004, min(gx1 + .004, qx))
            else:
                qz += rng.gauss(0, ep)
            P['pos'][i] = (qx, qz)
            P['porte'][i] = False
            P['lock'][i] = T + .25
    for i in np.nonzero(P['porte'])[0]:                # ce qui est encore sur la carte suit la carte
        P['pos'][int(i)] = (x + rng.gauss(0, .002), z + rng.gauss(0, .002))
    MAIN['px'], MAIN['pz'] = x, z
    if rng.random() < dt * 8:
        _son('whoosh', .05, rate=2.5)
    L, ep_, reg = ligne()
    _jauge('Ligne : %.1f cm, %s' % (L * 100, 'bien droite' if ep_ < .0024 else 'trop large'), L * 100, (5.0, 8.5), 10.0)


def _qualite_ligne():
    L, ep, reg = ligne()
    if L <= .01:
        return
    ETAT['ligne_fin'] = (L, ep, reg)
    ok_l = 1.0 if LIGNE_OK[0] <= L <= LIGNE_OK[1] else max(0.0, 1 - abs(L - sum(LIGNE_OK) / 2) / .05)
    ok_e = max(0.0, min(1.0, 1 - (ep - .0016) / .003))
    ETAT['ligne_q'] = round(.4 * ok_l + .35 * ok_e + .25 * reg, 2)
    ETAT['ligne_txt'] = '%.1f cm, %s' % (L * 100, 'fine' if ep < .0024 else 'épaisse')


def _deposer_tout():
    porte = np.nonzero(P['porte'])[0]
    for i in porte:
        i = int(i)
        P['pos'][i] = (MAIN['x'] + rng.gauss(0, .002), MAIN['z'] + rng.gauss(0, .002))
        P['porte'][i] = False
    # V15 : on relâche la carte : ce qui est près du guide se range en une belle ligne régulière
    gx0, gx1, gz = GUIDE
    m = _vivants(True)
    idx = np.nonzero(m)[0]
    if len(idx):
        pos = P['pos'][idx]
        pres = (np.abs(pos[:, 1] - gz) < SNAP) & (pos[:, 0] > gx0 - .02) & (pos[:, 0] < gx1 + .02)
        sel = idx[pres]
        if len(sel) > 3:
            ordre = np.argsort(P['pos'][sel, 0])
            n = len(sel)
            ep = .0005 * (1 + _bac() * .6)
            for r_, k in enumerate(ordre):
                i = int(sel[k])
                u = (r_ + .5) / n
                ancien = P['pos'][i, 0]
                cible = gx0 + (gx1 - gx0) * u
                P['pos'][i] = (ancien + (cible - ancien) * .7, gz + rng.gauss(0, ep))
    _maj_sol()
    _qualite_ligne()
    L, ep, reg = ligne()
    if L > .03:
        if LIGNE_OK[0] <= L <= LIGNE_OK[1] and ep < .0024 and reg > .45:
            _verdict("Belle ligne.", '#7dffb0')
        elif ep >= .0024:
            _verdict("Elle bave un peu sur les côtés.", '#ffd166')
        else:
            _verdict("Pas très régulière.", '#ffd166')


# ------------------------------------------------------------------ 4. rouler le billet
def _rouler(dt, rr):
    if ETAT['billet_q'] is not None:
        return
    if rr:
        if ETAT['roule'] is None:
            ETAT['roule'] = 0.0
        ETAT['roule'] += dt * (.55 + .25 * math.sin(ETAT['t'] * 4.3))
        _jauge('Rouler le billet : relâche R dans le vert', ETAT['roule'], (.68, .92), 1.3)


def _fin_roule():
    v = ETAT['roule'] or 0.0
    ETAT['roule'] = None
    if v < .68:
        q = max(.2, v / .68)
        _verdict("Trop lâche : il fuit.", '#ffd166')
    elif v > .92:
        q = max(.2, 1 - (v - .92) / .4)
        _verdict("Trop serré : il ne tire rien.", '#ff7b6b')
    else:
        q = 1.0
        _verdict("Bien roulé.", '#7dffb0')
    ETAT['billet_q'] = q
    MAIN['tient'] = 'billet_r'
    OBJ['billet']['e'].enabled = False
    ETAT['billet_roule'].enabled = True


# ------------------------------------------------------------------ 5. sniffer
def _sniffer(dt, esp):
    ETAT['souffle_cd'] = max(0.0, ETAT['souffle_cd'] - dt)
    x, z = MAIN['x'], MAIN['z']
    if not esp or ETAT['souffle_cd'] > 0:
        ETAT['souffle'] = max(0.0, ETAT['souffle'] - dt * .9)
        MAIN['px'], MAIN['pz'] = x, z
        return
    q = ETAT['billet_q'] or .5
    ETAT['souffle'] += dt / (2.4 * (.8 + .2 * q))
    v = math.hypot(x - MAIN['px'], z - MAIN['pz']) / max(dt, 1e-4)
    MAIN['px'], MAIN['pz'] = x, z
    if ETAT['souffle'] >= 1.0:
        ETAT['souffle'] = 1.0
        ETAT['souffle_cd'] = 1.0
        _verdict("Plus de souffle !", '#ffd166')
        _fin_inspiration(force=True)
        return
    m = _vivants(True)
    idx = np.nonzero(m)[0]
    if len(idx):
        d = np.hypot(P['pos'][idx, 0] - x, P['pos'][idx, 1] - z)
        prise = .6 + .4 * q
        trop_vite = v > .16
        for i in idx[d < .011]:
            i = int(i)
            if trop_vite and rng.random() < .55:
                continue
            if rng.random() < prise * dt * 30:
                ETAT['absorbe'] += P['masse'][i]
                if P['taille'][i] > .0028:
                    ETAT['caillou_nez'] = ETAT.get('caillou_nez', 0) + 1
                _retirer(i)
        if ETAT.get('caillou_nez', 0) > 2 and rng.random() < dt * .8 * (1 - .25 * G.competences.rang('narine')):
            ETAT['caillou_nez'] = 0
            _atchoum()
        if trop_vite:
            _verdict("Trop vite, tu en laisses !", '#ffd166')
    if rng.random() < dt * 4:
        _son('renifler', .35, rate=rng.uniform(.9, 1.15))
    _jauge('Souffle (sniffe le long de la ligne)', ETAT['souffle'] * 1.3, (0.0, 1.0), 1.3)


def _fin_inspiration(force=False):
    """on relâche : on expire. Encore au-dessus de la poudre ? On souffle dedans."""
    x, z = MAIN['x'], MAIN['z']
    m = _vivants(True)
    idx = np.nonzero(m)[0]
    ETAT['narine'] = 1 - ETAT['narine']
    if len(idx) and not force:
        d = np.hypot(P['pos'][idx, 0] - x, P['pos'][idx, 1] - z)
        if d.min() < .008 and rng.random() < .6:
            ETAT['souffle_dedans'] += 1
            _souffler(x, z, .03)
            _verdict("NON ! Tu as soufflé dedans !", '#ff7b6b')
            G.combat.madness(30, 'Souffler dans sa trace')


def _souffler(x, z, force):
    for i in np.nonzero(_vivants())[0]:
        i = int(i)
        dx, dz = P['pos'][i, 0] - x, P['pos'][i, 1] - z
        d = max(.004, math.hypot(dx, dz))
        k = force * .012 / d * rng.uniform(.5, 1.5)
        P['pos'][i] += (dx / d * k, dz / d * k)
    _son('whoosh', .5)
    _maj_sol()


def _atchoum():
    ETAT['atchoum'] += 1
    _verdict("ATCHOUM !", '#ff7b6b')
    _souffler(MAIN['x'], MAIN['z'] - .02, .05)
    _dire("ATCHOUUUM !", 1.4)
    G.combat.madness(40, 'Éternuer dans sa trace')


# ---------------------------------------------------------------------------------------------- note
def _note():
    L, ep, reg = ligne() if ETAT.get('ligne_fin') is None else ETAT['ligne_fin']
    verse = max(1e-6, ETAT['verse'])
    crit = []
    dose_sur = verse - ETAT['perdu']
    s_dose = 4.0 if DOSE_NORMALE[0] <= dose_sur <= DOSE_NORMALE[1] else (2.5 if .5 <= dose_sur <= 1.6 else 1.0)
    crit.append(('Dose', s_dose, 4, _nom_dose(dose_sur)))
    f = ETAT.get('fin_q', ETAT.get('finesse_max', finesse()))
    s_fin = round(4 * max(0.0, min(1.0, (f - .4) / .55)), 1)
    crit.append(('Écrasé', s_fin, 4, '%d %% de fin' % (100 * f)))
    lq = ETAT.get('ligne_q', 0.0)
    crit.append(('Ligne', round(4 * lq, 1), 4, ETAT.get('ligne_txt', '')))
    bq = ETAT['billet_q'] or 0.0
    crit.append(('Billet', round(3 * bq, 1), 3, 'bien roulé' if bq >= .99 else ('moyen' if bq > .6 else 'raté')))
    sn = ETAT['absorbe'] / max(.05, dose_sur)
    s_sn = max(0.0, 5 * min(1.0, sn) - 1.2 * ETAT['atchoum'] - 1.0 * ETAT['souffle_dedans'])
    crit.append(('Sniff', round(s_sn, 1), 5, '%d %% pris%s' % (100 * min(1, sn), ', %d atchoum' % ETAT['atchoum']
                                                                 if ETAT['atchoum'] else '')))
    note = round(sum(c[1] for c in crit), 1)
    ETAT['note'] = note
    ETAT['fin_q'] = f
    _panneau(note, crit)


def _panneau(note, crit):
    p = ETAT['note_ui'] = Entity(parent=camera.ui, z=-.3)
    Entity(parent=p, model='quad', scale=(.72, .5), color=color.rgba(.05, .04, .09, .92))
    Entity(parent=p, model='quad', scale=(.73, .51), color=color.rgba(1, .82, .35, .9), z=.01)
    Text('Ta trace : %s / 20' % ('%.1f' % note).replace('.', ','), parent=p, origin=(0, 0), y=.2, scale=1.6,
         color=color.hex('#ffd166'))
    for k, (nom, s, mx, det) in enumerate(crit):
        Text('%s   %s / %d   %s' % (nom, ('%.1f' % s).replace('.', ','), mx, det), parent=p, origin=(0, 0),
             y=.11 - k * .045, scale=.9, color=color.white)
    Text('Clic ou Échap pour ranger le téléphone', parent=p, origin=(0, 0), y=-.21, scale=.72,
         color=color.rgba(1, 1, 1, .6))


# ---------------------------------------------------------------------------------------------- visuels
def _orienter(e, main, dirc, s):
    from panda3d.core import LMatrix4f
    import roulage as RL
    u = -np.array(dirc, float)
    u /= max(1e-6, np.linalg.norm(u))
    r = np.cross(u, (0.0, 1.0, 0.0))
    if np.linalg.norm(r) < 1e-4:
        r = np.array([1.0, 0, 0])
    r /= np.linalg.norm(r)
    f = np.cross(r, u)
    o = np.array(main, float) - u * RL.CONTACT[0] * s - f * RL.CONTACT[1] * s
    e.setMat(LMatrix4f(*(r * s), 0, *(u * s), 0, *(f * s), 0, *o, 1))


def _poser_main(droite, pose, p, dirc, s=.6):
    for (dr, po), e in ETAT['mains'].items():
        if dr != droite:
            continue
        on = po == pose
        if e.enabled != on:
            e.enabled = on
        if on:
            _orienter(e, p, dirc, s)


def _visuels(dt):
    k = min(1.0, dt * 22.0)
    MAIN['hx'] += (MAIN['x'] - MAIN['hx']) * k
    MAIN['hz'] += (MAIN['z'] - MAIN['hz']) * k
    hx, hz = MAIN['hx'], MAIN['hz']
    t = MAIN['tient']
    T = ETAT['t']
    sur_tel = ECRAN[0] - .01 < hx < ECRAN[1] + .01 and ECRAN[2] - .01 < hz < ECRAN[3] + .01
    y0 = TEL_H if sur_tel else 0.0
    from ursina import held_keys
    hk = ETAT.get('touches_test') or {}
    esp = held_keys['space'] or hk.get('space', 0)
    pose = 'ouverte'
    md = [hx, y0 + .012, hz]
    if t == 'pochon' and ETAT.get('mode') == 'ritaline':
        e = OBJ['pochon']['e']
        e.position = Vec3(hx, y0 + .02, hz)
        e.rotation = (0, T * 40, 0)
        pose = 'pince'
        md = [hx + .01, y0 + .032, hz - .02]
    elif t == 'pochon':
        e = OBJ['pochon']['e']
        incl = 55 if esp else 12
        e.position = Vec3(hx, y0 + .035, hz - .01)
        e.rotation = (-incl, 0, 8 * math.sin(T * 9) if esp else 0)
        pose = 'pince'
        md = [hx + .012, y0 + .04, hz - .03]
    elif t == 'cles' and ETAT.get('outil') == 'cuillere':
        e = OBJ['cles']['e']                         # V31 : on écrase avec le dos de la cuillère
        tap = (ETAT['tape_t'] / .16) if esp else 1.0
        e.position = Vec3(hx, y0 + .001 + .018 * tap, hz)
        e.rotation = (0, 0, 0)
        pose = 'prise'
        md = [hx + .03, y0 + .03 + .018 * tap, hz - .1]
    elif t == 'cles':
        e = OBJ['cles']['e']
        tap = (ETAT['tape_t'] / .16) if esp else 1.0
        e.position = Vec3(hx, y0 + .004 + .02 * tap, hz)
        e.rotation = (0, 30, 70)
        pose = 'prise'
        md = [hx + .01, y0 + .03 + .02 * tap, hz - .012]
    elif t == 'carte':
        e = OBJ['carte']['e']
        e.position = Vec3(hx, y0 + .02, hz - .012)
        e.rotation = (35 if MAIN['drag'] else 75, 0, 0)
        pose = 'pince'
        md = [hx, y0 + .045, hz - .03]
    elif t == 'billet':
        e = OBJ['billet']['e']
        r = ETAT['roule'] or 0.0
        e.position = Vec3(hx, y0 + .015 + r * .01, hz)
        e.rotation = (0, 0, r * 40)
        e.scale = (1.0, 1.0, max(.25, 1.0 - r * .7))
        pose = 'pince'
        md = [hx + .03, y0 + .03, hz]
    elif t == 'billet_r':
        e = ETAT['paille_e'] if ETAT.get('paille') else ETAT['billet_roule']
        e.position = Vec3(hx, y0 + .004, hz)
        e.rotation = (-38, 0, 0)
        pose = 'pince'
        md = [hx + .006, y0 + .04, hz - .04]
    else:
        OBJ['billet']['e'].scale = 1.0
        if MAIN['survol'] in OBJ:
            pose = 'pointe'
    _poser_main(True, pose, md, (.42, .16, -.89))
    _poser_main(False, 'prise', [ECRAN[0] - .004, TEL_H + .006, TEL[1] - .005], (-.5, .2, -.84))
    # la poudre
    vis = P['vivant']
    for i in np.nonzero(vis)[0]:
        i = int(i)
        e = P['e'][i]
        if not e.enabled:
            e.enabled = True
        x, z = P['pos'][i]
        sur = ECRAN[0] < x < ECRAN[1] and ECRAN[2] < z < ECRAN[3]
        yy = (TEL_H if sur else 0.0) + P['taille'][i] * .35
        if P['porte'][i]:
            yy += .004
        e.position = Vec3(float(x), yy, float(z))
        e.scale = float(P['taille'][i])


def _textes():
    s = MAIN['survol']
    t = MAIN['tient']
    hints = ''
    nom = None
    pos = None
    rita = ETAT.get('mode') == 'ritaline'
    if s in OBJ:
        nom = _nom(s)
        hints = {'pochon': ('Clic : la prendre\nEspace au-dessus du téléphone : la poser' if rita else
                            'Clic : le prendre\nEspace au-dessus du téléphone : verser'),
                 'cles': ('Clic : la prendre\nEspace sur le tas : écraser avec le dos' if ETAT.get('outil') == 'cuillere'
                          else 'Clic : les prendre\nEspace sur le tas : écraser les cailloux'),
                 'carte': 'Clic : la prendre\nPuis clic maintenu sur la poudre et glisser le long du guide vert',
                 'billet': ('Clic : prendre la paille' if ETAT.get('paille') else
                            ('Clic : le prendre\nR maintenu : le rouler' if ETAT['billet_q'] is None
                             else 'Clic : le prendre (roulé)'))}[s]
        if s == 'billet' and ETAT.get('paille'):
            nom = 'Ta paille'
        pos = _ecran_ui(OBJ[s]['x'], .02, OBJ[s]['z'])
    elif s == 'poudre':
        nom = _nom('poudre')
        hints = {None: 'Clic droit : sur les gencives', 'cles': 'Espace : écraser',
                 'carte': ('Espace : écraser avec la tranche  ·  ' if ETAT.get('outil') == 'carte' and
                           ETAT['etape'] in ('verser', 'ecraser') else '') +
                 'Clic maintenu : ramasser, puis glisser le long du guide vert. Relâcher : la ligne se range',
                 'billet_r': 'Espace maintenu : sniffer en suivant la ligne'}.get(t, '')
        pos = _ecran_ui(MAIN['x'], .02, MAIN['z'])
    elif s == 'tel' and t == 'pochon':
        nom, hints = NOMS['tel'], ('Espace : poser la boule' if rita else 'Espace maintenu : verser dessus')
        pos = _ecran_ui(MAIN['x'], .02, MAIN['z'])
    _bulle(nom, hints, pos)
    if t != 'cles' and ETAT['etape'] in ('tracer', 'billet', 'sniffer'):
        ETAT['finesse_max'] = max(ETAT.get('finesse_max', 0.0), finesse()) if masse_ecran() > .1 else \
            ETAT.get('finesse_max', finesse())


# ---------------------------------------------------------------------------------------------- tests
def jouer_auto(bonne=True, jusqua=None, depuis=None):
    """joue la trace tout seul (tests) en appelant les vraies fonctions. Renvoie la note.
    jusqua / depuis = 'tracer' : s'arrêter après la ligne / reprendre au billet."""
    ETAT['touches_test'] = {}

    def at(x, z):
        ETAT['souris_test'] = (x, z)
        MAIN['x'], MAIN['z'] = x, z

    def frames(n, dt=1 / 30.0):
        for _ in range(n):
            maj(dt)
    if depuis == 'tracer':
        return _jouer_fin(bonne, at, frames)
    at(*HOME['pochon'])
    MAIN['survol'] = 'pochon'
    _clic()
    at(0.0, .004)
    ETAT['touches_test'] = {'space': 1}
    frames(36 if bonne else 70)
    ETAT['touches_test'] = {}
    frames(2)
    at(*HOME['cles'])
    MAIN['survol'] = 'cles'
    _clic()
    for xx in np.linspace(-.02, .02, 5):
        at(float(xx), .016)
        ETAT['touches_test'] = {'space': 1}
        frames(14)
        ETAT['touches_test'] = {}
        frames(4)
    at(*HOME['carte'])
    MAIN['survol'] = 'carte'
    _clic()
    for passe in range(3):
        at(-.04, .016)
        MAIN['survol'] = 'tel'
        _clic()
        for xx in np.linspace(-.04, .035, 26):
            at(float(xx), .016 + (0 if bonne else rng.uniform(-.006, .006)))
            frames(1)
        MAIN['drag'] = False
        _deposer_tout()
    at(.0, -.12)
    MAIN['survol'] = None
    _clic()
    frames(2)
    if jusqua == 'tracer':
        at(.03, .07)
        return None
    return _jouer_fin(bonne, at, frames)


def _jouer_fin(bonne, at, frames):
    at(*HOME['billet'])
    MAIN['survol'] = 'billet'
    _clic()
    ETAT['touches_test'] = {'r': 1}
    frames(int(.8 / .55 * 30) if bonne else 70)
    ETAT['touches_test'] = {}
    _fin_roule()
    for passe in range(3):
        at(-.04, .016)
        ETAT['touches_test'] = {'space': 1}
        for xx in np.linspace(-.04, .04, 50):
            at(float(xx), .016)
            frames(1)
        ETAT['touches_test'] = {}
        at(.0, -.06)
        _fin_inspiration()
        frames(30)
    frames(40)
    if ETAT['note_ui'] is None and ETAT['absorbe'] > .05:
        entree('escape')
    return ETAT.get('note')
