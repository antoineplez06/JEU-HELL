# -*- coding: utf-8 -*-
"""
MINI-JEU DU TAZ (V15, à la 1re personne) : les cachets dans le creux de la main gauche.
  1. COUPER : maintenir le clic sur un cachet, ça casse en 2, 3 ou 4 selon la force (relâcher au bon moment ;
     la casse est approximative : les morceaux ne sont jamais pareils). Une fois cassé, on ne peut plus recoller.
  2. CHOISIR : clic court sur les morceaux (ou les cachets entiers) à prendre : on peut en prendre 1, 2 ou plus
     d'un coup. Au-delà de 3 taz actifs : risque de syndrome sérotoninergique (affiché en rouge).
  3. AVALER : Espace. Il faut une boisson dans l'inventaire (barre ou poches) pour faire passer, comme un Doliprane :
     les morceaux vont à la bouche, la boisson arrive, glou glou, on penche la tête. La montée vient ~1 h plus
     tard (≈ 1 min 15 de jeu).
Échap : ranger (les morceaux restent dans le pochon, cassés).
"""
import math
import random
import numpy as np
from ursina import Entity, Text, Vec3, camera, color, destroy, mouse

G = None
rng = random.Random(4242)
O = Vec3(300.0, 0.0, -346.0)
CAM_H = .32                                   # la caméra au-dessus de la paume, qui regarde vers le bas
TAILLE = .0125                                # un cachet (stylisé un peu plus grand pour bien le voir)
EP = .0045
ETAT = dict(actif=False, root=None, o=None, t=0.0, pieces=[], survol=None, appui=None, ui=None, anim=None,
            boisson=None, avale=0.0, souris_test=None, msg_t=0.0, main=None, ents=[], boisson_e=None, pitch=0.0)
COL_HAUT, COL_COTE, COL_GRAVURE = '#4f86f0', '#3a6cd0', '#26489c'


def init(g):
    global G
    G = g


def actif():
    return ETAT['actif']


# ---------------------------------------------------------------------------------------------- géométrie
def _diamant():
    """le contour d'un cachet entier : la forme du jeu (diamant triangulaire : plat en haut, épaules coupées,
    pointe en bas), exactement le même que dans le sachet (boissons._diamant). En haut de l'écran = +z."""
    import boissons as BO
    return [(x, y) for x, y in BO._diamant(TAILLE * 1.15)]


def _aire(pts):
    a = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        a += x0 * y1 - x1 * y0
    return abs(a) / 2


def _centre(pts):
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def _couper_demi_plan(pts, nx, ny, c):
    """garde la partie où nx*x + ny*y <= c (Sutherland-Hodgman)."""
    out = []
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        da, db = nx * a[0] + ny * a[1] - c, nx * b[0] + ny * b[1] - c
        if da <= 0:
            out.append(a)
        if (da <= 0) != (db <= 0):
            t = da / (da - db)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def casser(piece, n):
    """casse un morceau en n bouts (secteurs autour d'un point un peu décentré, angles approximatifs)."""
    pts = piece['pts']
    cx, cy = _centre(pts)
    try:
        net = 1 - .35 * G.competences.rang('decoupe')              # Découpe nette : plus régulier
    except Exception:
        net = 1.0
    cx += rng.uniform(-.18, .18) * TAILLE * net
    cy += rng.uniform(-.18, .18) * TAILLE * net
    a0 = rng.uniform(0, 2 * math.pi)
    angs = [a0 + 2 * math.pi * k / n + rng.uniform(-.32, .32) * (math.pi / n) * net for k in range(n)]
    angs.sort()
    a_tot = _aire(pts)
    out = []
    for k in range(n):
        a1, a2 = angs[k], angs[(k + 1) % n] + (2 * math.pi if k == n - 1 else 0)
        poly = [(x - cx, y - cy) for x, y in pts]
        # le secteur entre a1 et a2 = intersection de deux demi-plans (n >= 3) ; pour n = 2 : un seul demi-plan
        if n == 2:
            nx, ny = math.cos(a1 + math.pi / 2), math.sin(a1 + math.pi / 2)
            poly = _couper_demi_plan(poly, -nx if k == 0 else nx, -ny if k == 0 else ny, 0.0)
        else:
            poly = _couper_demi_plan(poly, math.sin(a1), -math.cos(a1), 0.0)
            poly = _couper_demi_plan(poly, -math.sin(a2), math.cos(a2), 0.0)
        if len(poly) < 3:
            continue
        poly = [(x + cx, y + cy) for x, y in poly]
        frac = piece['frac'] * _aire(poly) / max(1e-12, a_tot)
        if frac < .02:
            continue
        mid = (a1 + a2) / 2 if n > 2 else (a1 + (math.pi / 2 if k == 0 else -math.pi / 2))
        out.append(dict(pts=poly, frac=frac, x=piece['x'] + math.cos(mid) * TAILLE * .35,
                        z=piece['z'] + math.sin(mid) * TAILLE * .35, entier=False, choisi=False, e=None,
                        rot=piece['rot']))
    return out


def _mesh_piece(pc):
    import formes as F
    mb = F.MB()
    pts = pc['pts']
    cx, cy = _centre(pts)
    n = len(pts)
    haut = [(x, EP, y) for x, y in pts]
    bas = [(x, 0.0, y) for x, y in pts]
    ctr = (cx, EP + .0006, cy)
    V, N = [], []
    for i in range(n):                                       # dessus bombé (éventail depuis le centre), 2 sens
        a, b = haut[i], haut[(i + 1) % n]
        V += [ctr, b, a, ctr, a, b]
        N += [(0, 1, 0)] * 6
    mb.add(V, N, COL_HAUT)
    V, N = [], []
    for i in range(n):                                       # les côtés (la cassure est plus claire)
        a, b = haut[i], haut[(i + 1) % n]
        c, d = bas[i], bas[(i + 1) % n]
        ex, ez = b[0] - a[0], b[2] - a[2]
        nr = (ez, 0.0, -ex)
        V += [a, b, d, a, d, c, a, d, b, a, c, d]
        N += [nr] * 6 + [(-nr[0], 0, -nr[2])] * 6
    mb.add(V, N, COL_COTE if pc['entier'] else '#8fb0ff')
    if pc['entier']:                                          # la gravure : la tête de diable du jeu (boissons._diable)
        import boissons as BO
        tete, cornes, yeux, bouche = BO._diable(TAILLE * 1.15 * .95)
        for polys, hy, col in (([tete] + cornes, .0007, COL_GRAVURE), (yeux + [bouche], .0009, '#7aa6ff')):
            for poly in polys:
                cx2, cy2 = _centre(poly)
                V, N = [], []
                for i in range(len(poly)):
                    a, b = poly[i], poly[(i + 1) % len(poly)]
                    pa, pb, pc_ = (a[0], EP + hy, a[1]), (b[0], EP + hy, b[1]), (cx2, EP + hy, cy2)
                    V += [pc_, pb, pa, pc_, pa, pb]
                    N += [(0, 1, 0)] * 6
                mb.add(V, N, col)
    return mb


# ---------------------------------------------------------------------------------------------- construire
def _ent(mb, nom, parent=None):
    import rendu as RD
    e = Entity(parent=parent or ETAT['root'], shader=RD.MONDE)
    mb.node(nom).reparent_to(e)
    return e


def _construire():
    import formes as F
    import roulage as RL
    import rendu as RD
    root = ETAT['root'] = Entity(position=O)
    try:
        L = G.joueur.L
    except Exception:
        import persos as PS
        L = PS.look(random.Random(1))
    # la main gauche ouverte, paume vers le haut, les doigts vers l'avant
    m = _ent(RL._m_main_fp(L, 'ouverte', False), 'main_taz')
    from panda3d.core import LMatrix4f
    s = 1.0
    # repère du modèle : avant-bras +y, paume vers -z, pouce côté -x (main gauche) -> monde : doigts vers +z, paume
    # vers +y (on retourne la main), pouce vers +x (main gauche, paume en l'air)
    r = np.array([-1.0, 0, 0]) * s
    u = np.array([0, -.25, .97]) * s
    f = np.cross(r, u)
    f = f / np.linalg.norm(f) * s
    if f[1] < 0:
        f = -f
        r = -r
    off = -u * RL.LF * 1.05 - np.array([0, .028, 0])
    m.setMat(LMatrix4f(*r, 0, *u, 0, *f, 0, *off, 1))
    ETAT['main'] = m
    sol = F.MB()                                               # le sol de la boîte / la rue, flou en dessous
    sol.box((0, -.32, 0), (1.6, .02, 1.6), '#1a1620')
    _ent(sol, 'sol_taz')
    lum = RD.lumieres_atelier()
    ETAT['lights'] = lum


def _entite_piece(pc):
    if pc['e'] is not None:
        destroy(pc['e'])
    pc['e'] = _ent(_mesh_piece(pc), 'morceau_taz')
    pc['e'].rotation_y = pc['rot']


# ---------------------------------------------------------------------------------------------- entrer / sortir
def _trouver_boisson():
    mg = G.magasin
    t = mg.tenu()
    cands = ([t] if t is not None else []) + list(mg.INV) + list(G.inventaire.POCHES)
    for o in cands:
        if o is not None and o.p is not None and not o.p.special and not o.p.manger and o.cl > 1:
            return o
    return None


def entrer(o):
    if ETAT['root'] is None:
        _construire()
    if not hasattr(o, 'morceaux') or not o.morceaux:
        n = int(round(o.cl))
        o.morceaux = [1.0] * max(0, n)
    ETAT.update(actif=True, o=o, t=0.0, survol=None, appui=None, anim=None, avale=0.0, msg_t=0.0, pitch=0.0)
    ETAT['root'].enabled = True
    for pc in ETAT['pieces']:
        if pc['e'] is not None:
            destroy(pc['e'])
    ETAT['pieces'] = []
    # les morceaux en vrac dans la paume (les entiers d'abord)
    k = 0
    for frac in sorted(o.morceaux, reverse=True)[:14]:
        ang = k * 2.39996
        rr = .011 * math.sqrt(k + .3)
        pc = dict(pts=_diamant(), frac=frac, x=math.cos(ang) * rr, z=.01 + math.sin(ang) * rr * .8, entier=frac >= .999,
                  choisi=False, e=None, rot=rng.uniform(-40, 40))
        if not pc['entier']:                                   # un morceau déjà cassé : un bout de diamant
            pc['pts'] = casser(dict(pc), 2 if frac > .4 else 3)[0]['pts'] if frac < .999 else pc['pts']
        _entite_piece(pc)
        ETAT['pieces'].append(pc)
        k += 1
    ETAT['boisson'] = _trouver_boisson()
    try:
        import rendu as RD
        if ETAT['lights']:
            RD.set_light(ETAT['lights'][0], (O.x - .3, O.y + .8, O.z - .2), (1.0, .9, .8), 2.0, .62)
            RD.set_light(ETAT['lights'][1], (O.x + .4, O.y + .6, O.z + .3), (.6, .5, 1.0), 1.6, .3)
    except Exception:
        pass
    mouse.locked = False
    mouse.visible = True
    G.UI.hud(False)
    _ui(True)
    G.joueur.geste, G.joueur.gt, G.joueur.geste_dur = 'roule', 0.0, 9999.0
    if ETAT['boisson'] is None:
        _verdict("Pas de boisson sur toi : tu pourras couper, pas avaler.", '#ff9a4d')
    return True


def sortir():
    o = ETAT['o']
    ETAT['actif'] = False
    if ETAT['root'] is not None:
        ETAT['root'].enabled = False
    if ETAT['boisson_e'] is not None:
        destroy(ETAT['boisson_e'])
        ETAT['boisson_e'] = None
    if not G.TEST_MODE:
        mouse.locked = True
    if 'near0' in ETAT:
        camera.clip_plane_near = ETAT.pop('near0')
    j = G.joueur
    if j.geste == 'roule':
        j.geste, j.geste_dur = None, 0.0
    G.UI.hud(True)
    _ui(False)
    if o is not None:
        o.morceaux = [pc['frac'] for pc in ETAT['pieces']]
        o.cl = sum(o.morceaux)
        if o.cl <= 1e-3:
            if o in G.magasin.INV:
                G.magasin.retirer(o)
            o.detruire()
        else:
            try:
                G.substances.remodeler_taz(o)
            except Exception:
                pass


# ---------------------------------------------------------------------------------------------- caméra / souris
def camera_taz(dt):
    ETAT['t'] += dt
    p = ETAT['pitch']
    G.cam_pivot.position = Vec3(O.x, O.y + CAM_H, O.z - .1)
    G.cam_pivot.rotation = (72 - p, 0, 0)
    camera.position = (0, 0, 0)
    camera.rotation = (0, 0, 0)
    camera.fov = 48
    if camera.clip_plane_near != .02:
        ETAT.setdefault('near0', camera.clip_plane_near)
        camera.clip_plane_near = .02
    try:
        G.RD.set_cam(camera.world_position)
    except Exception:
        pass


def _souris():
    if ETAT['souris_test'] is not None:
        return ETAT['souris_test']
    try:
        import trace_coke as TC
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
        k = (O.y + EP - a.y) / dy
        return (a.x + (b.x - a.x) * k - O.x, a.z + (b.z - a.z) * k - O.z)
    except Exception:
        return None


def _survol(x, z):
    best, bd = None, TAILLE * 1.3
    for pc in ETAT['pieces']:
        cx, cy = _centre(pc['pts'])
        d = math.hypot(pc['x'] + cx - x, pc['z'] + cy - z)
        if d < bd:
            best, bd = pc, d
    return best


# ---------------------------------------------------------------------------------------------- entrées
def entree(key):
    if not ETAT['actif']:
        return False
    if ETAT['anim'] is not None:
        return True
    if key == 'escape':
        sortir()
        return True
    if key == 'left mouse down':
        pc = ETAT['survol']
        if pc is not None:
            ETAT['appui'] = dict(pc=pc, t=0.0)
        return True
    if key == 'left mouse up':
        relacher()
        return True
    if key == 'space':
        avaler()
        return True
    return True


def appuyer(pc):
    ETAT['appui'] = dict(pc=pc, t=0.0)


def relacher():
    a = ETAT['appui']
    ETAT['appui'] = None
    if a is None:
        return
    pc, t = a['pc'], a['t']
    if t < .2:                                                   # clic court : choisir / reposer
        pc['choisi'] = not pc['choisi']
        G.son.jouer('ui_clic', None, .35, var=0)
        return
    force = min(1.25, t / 1.5)
    if pc['frac'] < .2:
        _verdict("Trop petit pour le recouper.", '#ffd166')
        return
    if force < .2:
        _verdict("Appuie plus fort (maintiens plus longtemps).", '#ffd166')
        return
    n = 2 if force < .45 else (3 if force < .72 else 4)
    morceaux = casser(pc, n)
    if len(morceaux) < 2:
        return
    destroy(pc['e'])
    ETAT['pieces'].remove(pc)
    for m in morceaux:
        _entite_piece(m)
        ETAT['pieces'].append(m)
    G.son.jouer('pieces', (G.joueur.x, 1.2, G.joueur.z), .25, rate=2.6)
    _verdict({2: "Crac. En deux (à peu près).", 3: "Crac crac. En trois, plus ou moins.",
              4: "En quatre... ou presque."}[n], '#9fd0ff')
    try:
        G.competences.gagner_xp('taz', 3)
    except Exception:
        pass


def dose_choisie():
    return sum(pc['frac'] for pc in ETAT['pieces'] if pc['choisi'])


def avaler():
    d = dose_choisie()
    if d <= 0:
        _verdict("Choisis d'abord ce que tu prends (clic court).", '#ffd166')
        return
    if ETAT['boisson'] is None or ETAT['boisson'].cl <= 1:
        ETAT['boisson'] = _trouver_boisson()
    if ETAT['boisson'] is None:
        _verdict("Il te faut une boisson pour avaler. Comme un Doliprane.", '#ff7b6b')
        G.son.jouer('ui_erreur', None, .5, var=0)
        return
    ETAT['anim'] = dict(t=0.0, dose=d, faits=set())
    _boisson_entite()


def _boisson_entite():
    import boissons as BO
    import formes as F
    if ETAT['boisson_e'] is not None:
        destroy(ETAT['boisson_e'])
    mb = F.MB()
    BO.modele(ETAT['boisson'].p, mb, seg=12)
    e = _ent(mb, 'boisson_taz')
    e.enabled = False
    ETAT['boisson_e'] = e


def _maj_anim(dt):
    """l'animation à la 1re personne : les morceaux à la bouche, la boisson, glou glou, tête en arrière."""
    a = ETAT['anim']
    if not ETAT.get('anim_pause'):
        a['t'] += dt
    t = a['t']
    choisis = [pc for pc in ETAT['pieces'] if pc['choisi']]
    if t < .7:                                                   # la main monte vers la bouche
        u = t / .7
        ETAT['pitch'] = 30 * u * u
        for pc in choisis:
            if pc['e'] is not None:
                pc['e'].position = Vec3(pc['x'], .02 + .22 * u * u, pc['z'] - .12 * u)
                pc['e'].scale = 1 + 1.6 * u
    elif 'bouche' not in a['faits']:
        a['faits'].add('bouche')
        for pc in choisis:
            if pc['e'] is not None:
                pc['e'].enabled = False
        G.joueur.dire(rng.choice(["*sur la langue*", "Beurk, c'est amer.", "*grimace*"]), 1.2)
    if .8 <= t < 2.6:                                            # la boisson arrive devant la bouche, on boit
        e = ETAT['boisson_e']
        e.enabled = True
        u = min(1.0, (t - .8) / .55)
        u = u * u * (3 - 2 * u)
        g = max(0.0, min(1.0, (t - 1.35) / 1.1))                 # on penche la bouteille de plus en plus
        phi = -40 - 55 * u - 25 * g
        import boissons as BO
        h = BO.taille(ETAT['boisson'].p)
        ax = (0.0, math.cos(math.radians(phi)), math.sin(math.radians(phi)))
        bouche = (0.0, CAM_H - .085, .045)
        base = (bouche[0] + .025 * (1 - u) - ax[0] * h, bouche[1] - .18 * (1 - u) - ax[1] * h,
                bouche[2] + .05 * (1 - u) - ax[2] * h)
        e.position = Vec3(*base)
        e.rotation = (phi, 0, 8 * (1 - u))
        ETAT['pitch'] = 30 + 22 * u + 8 * g
        if t > 1.3 and 'glou1' not in a['faits']:
            a['faits'].add('glou1')
            G.son.jouer('gorgee', None, .8)
        if t > 1.9 and 'glou2' not in a['faits']:
            a['faits'].add('glou2')
            G.son.jouer('gorgee', None, .8, rate=1.1)
    if t >= 2.6:
        u = min(1.0, (t - 2.6) / .5)
        ETAT['pitch'] = 48 * (1 - u)
        e = ETAT['boisson_e']
        if e is not None:
            e.y -= dt * .6
    if t >= 3.1:
        _fin_avaler(a['dose'])
        ETAT['anim'] = None
        ETAT['pitch'] = 0.0
        if ETAT['boisson_e'] is not None:
            ETAT['boisson_e'].enabled = False


def _fin_avaler(d):
    b = ETAT['boisson']
    cl = min(b.cl, 5.0)
    b.cl -= cl
    try:
        G.soiree.IV.ingerer(b.p.grammes(cl), degre=b.p.degre)
        G.soiree.vessie_plus(cl)
    except Exception:
        pass
    G.corps.boire(cl, b.p.degre, b.p.key)
    for pc in [p for p in ETAT['pieces'] if p['choisi']]:
        if pc['e'] is not None:
            destroy(pc['e'])
        ETAT['pieces'].remove(pc)
    G.taz.avaler(d)
    ETAT['avale'] += d
    tot = G.taz.total_avale_actif()
    fr = G.taz._fr
    if tot > G.taz.SEUIL_SYNDROME:
        _verdict("%s taz dans le corps : au-delà de 3, risque de syndrome sérotoninergique." % fr(tot), '#ff5f52')
    else:
        _verdict("Avalé : %s taz. La montée arrive dans ~1 h (≈ 1 min)." % fr(d), '#7dffb0')


# ---------------------------------------------------------------------------------------------- interface
def _ui(on):
    if ETAT['ui'] is None:
        ETAT['ui'] = Text("Maintenir le clic sur un cachet : le casser (relâche dans 2, 3 ou 4)   ·   Clic court : choisir\n"
                          "Espace : avaler ce que tu as choisi (il faut une boisson)   ·   Échap : ranger",
                          parent=camera.ui, origin=(0, 0), position=(0, -.455), scale=.68, color=color.rgba(1, 1, 1, .62))
        jg = ETAT['jauge'] = Entity(parent=camera.ui, position=(.42, -.34))
        Entity(parent=jg, model='quad', scale=(.42, .032), color=color.rgba(0, 0, 0, .65))
        for k, (a, b, lab) in enumerate(((.2, .45, '2'), (.45, .72, '3'), (.72, 1.25, '4'))):
            z = Entity(parent=jg, model='quad', scale=(.42 * (b - a) / 1.25 - .003, .032),
                       x=-.21 + .42 * (a + b) / 2 / 1.25, color=color.rgba(.3 + .2 * k, .7, 1 - .2 * k, .35), z=-.01)
            Text(lab, parent=jg, origin=(0, 0), x=z.x, y=-.034, scale=.8, color=color.white)
        jg.fill = Entity(parent=jg, model='quad', scale=(.0, .022), origin=(-.5, 0), x=-.21,
                         color=color.rgba(1, .85, .4, .95), z=-.02)
        jg.txt = Text('Force (en combien de morceaux)', parent=jg, origin=(0, -.5), y=.026, scale=.8, color=color.white)
        ETAT['verdict'] = Text('', parent=camera.ui, origin=(0, 0), position=(0, .36), scale=1.2, color=color.white)
        ETAT['infos'] = Text('', parent=camera.ui, origin=(-.5, .5), position=(-.86, .44), scale=.8,
                             color=color.rgba(1, 1, 1, .85))
    for k in ('ui', 'jauge', 'verdict', 'infos'):
        ETAT[k].enabled = on


def _verdict(txt, col='#ffffff'):
    ETAT['verdict'].text = txt
    ETAT['verdict'].color = color.hex(col)
    ETAT['msg_t'] = 3.0


def _maj_ui():
    d = dose_choisie()
    tot = G.taz.total_avale_actif()
    b = ETAT['boisson']
    fr = G.taz._fr
    lignes = ['LE TAZ',
              'Dans le pochon : %s taz' % fr(sum(pc['frac'] for pc in ETAT['pieces'])),
              'Choisi : %s taz%s' % (fr(d), '   (+ %s déjà dans le corps)' % fr(tot) if tot > 0 else ''),
              ('Boisson : %s (%d cl)' % (b.p.nom, b.cl)) if b is not None else 'AUCUNE BOISSON : impossible d\'avaler']
    if d + tot > 3:
        lignes.append('>> PLUS DE 3 TAZ : RISQUE DE SYNDROME SÉROTONINERGIQUE')
    ETAT['infos'].text = '\n'.join(lignes)
    ETAT['infos'].color = color.hex('#ff8a7a') if d + tot > 3 else color.rgba(1, 1, 1, .85)
    a = ETAT['appui']
    jg = ETAT['jauge']
    jg.enabled = a is not None and a['t'] >= .2
    if jg.enabled:
        jg.fill.scale_x = .42 * min(1.25, a['t'] / 1.5) / 1.25


# ---------------------------------------------------------------------------------------------- boucle
def maj(dt):
    if not ETAT['actif']:
        return
    if ETAT['anim'] is not None:
        _maj_anim(dt)
        _maj_ui()
        return
    p = _souris()
    ETAT['survol'] = _survol(*p) if p is not None else None
    if ETAT['appui'] is not None:
        ETAT['appui']['t'] += dt
        pc = ETAT['appui']['pc']
        if pc['e'] is not None:                                 # le cachet s'écrase un peu sous le pouce
            k = min(1.0, ETAT['appui']['t'] / 1.5)
            pc['e'].scale = (1 + .04 * k, 1 - .3 * k, 1 + .04 * k)
    t = ETAT['t']
    for pc in ETAT['pieces']:
        e = pc['e']
        if e is None or not e.enabled:
            continue
        if ETAT['appui'] is None or ETAT['appui']['pc'] is not pc:
            e.scale = 1.0
        lev = .006 if pc['choisi'] else 0.0
        if pc is ETAT['survol'] and not pc['choisi']:
            lev = .0025
        e.position = Vec3(pc['x'], .0 + lev + .0008 * math.sin(t * 3 + pc['x'] * 300) * (pc['choisi']), pc['z'])
        e.set_color_scale((1.25, 1.25, 1.35, 1) if pc['choisi'] else ((1.12, 1.12, 1.12, 1) if pc is ETAT['survol']
                                                                     else (1, 1, 1, 1)))
    ETAT['msg_t'] -= dt
    if ETAT['msg_t'] <= 0:
        ETAT['verdict'].text = ''
    _maj_ui()


# ---------------------------------------------------------------------------------------------- tests
def jouer_auto(couper=2, prendre=1.5):
    """casse le 1er cachet en `couper`, choisit environ `prendre` taz et avale (tests)."""
    def frames(n, dt=1 / 30.0):
        for _ in range(n):
            maj(dt)
    entiers = [pc for pc in ETAT['pieces'] if pc['entier']]
    if couper and entiers:
        appuyer(entiers[0])
        ETAT['appui']['t'] = {2: .5, 3: .9, 4: 1.3}[couper]
        relacher()
    reste = prendre
    for pc in sorted(ETAT['pieces'], key=lambda q: -q['frac']):
        if reste <= 0.05:
            break
        if pc['frac'] <= reste + .2:
            pc['choisi'] = True
            reste -= pc['frac']
    frames(2)
    d = dose_choisie()
    avaler()
    for _ in range(140):
        if ETAT['anim'] is None:
            break
        frames(1)
    return d
