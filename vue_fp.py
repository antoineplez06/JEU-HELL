# -*- coding: utf-8 -*-
"""
VUE_FP - les mains du joueur a la premiere personne (comme dans les jeux de tir : « viewmodel »).

En 1re personne, on voit ses deux avant-bras (manches du sweat + mains) et l'objet tenu, et chaque
action a son geste : boire (on leve la bouteille et on penche), cul sec (on penche a fond et ca
tremble), fumer, sniffer, frapper (direct du droit), pousser (deux mains), lancer (armer puis
lancer), payer, ramasser, calin, guidon sur les vehicules, danse...

Les mains sont dessinees « devant tout » (leur profondeur est ecrasee dans le shader) : elles ne
rentrent jamais dans les murs. Les bras du corps sont caches en 1re personne pour ne pas voir
4 mains. Cout : 2 petits dessins + l'objet tenu.
"""
import math
from ursina import Entity, Vec3, camera, scene
from panda3d.core import LMatrix4f

G = None


def _lerp(a, b, k):
    return a + (b - a) * k


ETAT = dict(actif=False, objet=None, t=0.0, bob=0.0, sway_x=0.0, sway_y=0.0, init=False)
# positions de repos (repere camera : x droite, y haut, z devant)
REPOS_D = Vec3(.24, -.30, .42)
REPOS_G = Vec3(-.27, -.36, .38)


def init(g):
    global G
    G = g


def _construire():
    import persos as PS
    import rendu as RD
    j = G.joueur
    L = j.L
    ETAT['root'] = Entity(parent=camera, shader=RD.VM)
    ETAT['md'] = Entity(parent=ETAT['root'])
    ETAT['mg'] = Entity(parent=ETAT['root'])
    PS.membre_mesh(L, 'avb').node('avb_d').reparent_to(ETAT['md'])
    mg = PS.membre_mesh(L, 'avb').node('avb_g')
    mg.reparent_to(ETAT['mg'])
    mg.set_sx(-1)
    mg.set_two_sided(True)
    # point de prise de l'objet : suit la main droite mais reste droit (une canette se tient debout)
    ETAT['prise'] = Entity(parent=ETAT['root'])
    ETAT['root'].enabled = False
    ETAT['L_avb'] = PS.L_AVB
    ETAT['pd'] = Vec3(REPOS_D)
    ETAT['pg'] = Vec3(REPOS_G)
    ETAT['td'] = Vec3(0, .55, .8)
    ETAT['tg'] = Vec3(0, .5, .8)
    ETAT['init'] = True


def actif():
    return ETAT['actif']


# ------------------------------------------------------------------ objet tenu
def attacher(o):
    """appele par magasin._equiper : en 1re personne, l'objet tenu va dans la main a l'ecran."""
    import rendu as RD
    if not ETAT['init']:
        return
    ancien = ETAT['objet']
    if ancien is not None and ancien is not o:
        try:
            ancien.ent.wrt_reparent_to(scene)
            ancien.ent.shader = RD.MONDE
        except Exception:
            pass
        ETAT['objet'] = None
    if o is None or not ETAT['actif']:
        return
    if ETAT['objet'] is not o:
        o.ent.reparent_to(ETAT['prise'])
        import boissons as BO
        h = BO.taille(o.p) if o.p is not None else .2
        sc = .62 if h < .5 else .45
        o.ent.position = (-.03, -h * .45 * sc, .035)
        o.ent.rotation = (0, 0, 0)
        o.ent.scale = sc
        o.ent.shader = RD.VM
        ETAT['objet'] = o
    G.joueur.rig.tenir(None)


def _bras_corps(visible):
    rig = G.joueur.rig
    for node, a, b in rig.limbs[:4]:
        if node is not None:
            if visible:
                node.show()
            else:
                node.hide()


def _entrer():
    if not ETAT['init']:
        _construire()
    ETAT['actif'] = True
    ETAT['root'].enabled = True
    _bras_corps(False)
    G.magasin._equiper()


def _sortir():
    ETAT['actif'] = False
    if ETAT['init']:
        ETAT['root'].enabled = False
    attacher(None)
    _bras_corps(True)
    G.magasin._equiper()


# ------------------------------------------------------------------ gestes
# chaque pose = (coude, direction de l'avant-bras) pour chaque main + inclinaison de l'objet tenu.
# repere camera : x droite, y haut, z devant. Les avant-bras font ~15 cm a l'ecran.
ECH = .55


def _n(v):
    l = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    return (v[0] / l, v[1] / l, v[2] / l) if l > 1e-9 else (0.0, 1.0, 0.0)


def _cible():
    """renvoie (coude_d, dir_d, coude_g, dir_g, inclinaison objet (degres), visible)."""
    j = G.joueur
    t = ETAT['t']
    o = G.magasin.tenu()
    cd, dd = (.30, -.27, .45), (-.3, .6, .75)
    cg, dg = (-.34, -.36, .42), (.3, .55, .78)
    incl = 0.0
    if o is None:
        cd, dd = (.32, -.32, .45), (-.25, .55, .8)
    if j.etat != 'ok' or G.soiree.ETAT.get('coma'):
        return cd, dd, cg, dg, 0.0, False
    v = G.objets.ETAT['monte']
    geste = j.geste
    k = j.gt
    if v is not None:
        sp = min(1.0, abs(v.speed) / 8.0)
        tr = math.sin(t * 9) * .006 * sp
        return (.26, -.32 + tr, .42), (-.12, .35, .95), (-.26, -.32 - tr, .42), (.12, .35, .95), 0.0, True
    sniff = o is not None and o.p is not None and o.p.special in ('coke', 'poppers', 'taz', 'lsd')
    if geste in ('boire', 'culsec'):
        u = min(1.0, k / .28)
        u = u * u * (3 - 2 * u)
        if sniff:
            cd2, dd2, inc = (.1, -.2, .4), (-.4, .85, .0), 10
        else:
            cd2, dd2, inc = (.12, -.21, .42), (-.45, .85, .0), (75 if geste == 'boire' else 98)
        cd = _lerp(Vec3(*cd), Vec3(*cd2), u)
        dd = _lerp(Vec3(*dd), Vec3(*dd2), u)
        incl = inc * u
        if geste == 'culsec':
            cd = cd + Vec3(math.sin(t * 23) * .005, math.sin(t * 17) * .005, 0)
            cg, dg = (-.28, -.27, .5), (.1 + .1 * math.sin(t * 9), .9, .3)       # l'autre bras qui encourage
    elif geste == 'fume':
        # la main monte jusqu'en bas de l'écran (la bouche est juste sous les yeux), la clope vers l'avant
        u = math.sin(min(1.0, k / .9) * math.pi)
        cd = _lerp(Vec3(*cd), Vec3(.06, -.215, .3), u)
        dd = _lerp(Vec3(*dd), Vec3(-.3, .9, .25), u)
        incl = 35 * u
    elif geste == 'briquet':
        cd, dd = (.17, -.27, .38), (-.25, .86, .45)
        incl = 0.0
    elif geste == 'coup':
        u = math.sin(min(1.0, k / .32) * math.pi)
        cd, dd = (.18, -.22, .45 + .25 * u), (-.12, .12 + .2 * (1 - u), 1)
        cg, dg = (-.25, -.27, .45), (.3, .6, .7)                             # garde
    elif geste == 'pousse':
        u = min(1.0, k / .12)
        cd, dd = (.2, -.27, .45 + .2 * u), (-.05, .1, 1)
        cg, dg = (-.2, -.27, .45 + .2 * u), (.05, .1, 1)
    elif geste == 'lance':
        u = min(1.0, k / .3)
        if u < .35:
            cd, dd = (.34, -.22, .35), (0, .9, -.25)
        else:
            w = (u - .35) / .65
            cd = _lerp(Vec3(.34, -.22, .35), Vec3(.15, -.2, .6), w)
            dd = _lerp(Vec3(0, .9, -.25), Vec3(-.1, .2, 1), w)
    elif geste == 'payer':
        u = math.sin(min(1.0, k / .5) * math.pi)
        cd, dd = (.18, -.25, .45 + .15 * u), (-.2, .25, 1)
    elif geste == 'attrape':
        u = math.sin(min(1.0, k / .45) * math.pi)
        cd = _lerp(Vec3(*cd), Vec3(.15, -.32, .55), u)
        dd = _lerp(Vec3(*dd), Vec3(-.1, -.35, 1), u)
    elif geste == 'calin':
        cd, dd = (.36, -.24, .5), (-.6, .15, .8)
        cg, dg = (-.36, -.24, .5), (.6, .15, .8)
    elif geste == 'telephone':
        cd, dd = (.2, -.2, .35), (-.3, .9, .1)
    elif G.JS.get('danse'):
        w = math.sin(t * 6)
        cd, dd = (.28, -.24, .5), (.15 * w, .9, .3)
        cg, dg = (-.28, -.24, .5), (-.15 * w, .9, .3 + .2 * math.sin(t * 8))
    elif G.soiree.ETAT.get('pisse_t', 0) > 0:
        return cd, dd, cg, dg, 0.0, False
    return cd, dd, cg, dg, incl, True


def _pose_main(e, coude, d, ech):
    """place l'avant-bras : base au coude, axe +y le long de d."""
    u = _n(d)
    f0 = (0.0, 0.0, 1.0)
    dt = f0[0] * u[0] + f0[1] * u[1] + f0[2] * u[2]
    f = _n((f0[0] - u[0] * dt, f0[1] - u[1] * dt, f0[2] - u[2] * dt))
    if abs(dt) > .98:
        f = (0.0, -1.0, 0.0)
    r = _n((u[1] * f[2] - u[2] * f[1], u[2] * f[0] - u[0] * f[2], u[0] * f[1] - u[1] * f[0]))
    f = (r[1] * u[2] - r[2] * u[1], r[2] * u[0] - r[0] * u[2], r[0] * u[1] - r[1] * u[0])
    e.set_mat(LMatrix4f(r[0] * ech, r[1] * ech, r[2] * ech, 0,
                        u[0] * ech, u[1] * ech, u[2] * ech, 0,
                        f[0] * ech, f[1] * ech, f[2] * ech, 0,
                        coude[0], coude[1], coude[2], 1))


def maj(dt):
    fp = bool(G.CFG.get('premiere_personne')) and G.game.get('started')
    if fp and not ETAT['actif']:
        _entrer()
    elif not fp and ETAT['actif']:
        _sortir()
    if not ETAT['actif']:
        return
    ETAT['t'] += dt
    j = G.joueur
    cd, dd, cg, dg, incl, vis = _cible()
    vit = getattr(j, 'vit', 0.0)
    ETAT['bob'] += dt * (4.0 + vit * 1.6)
    b = min(1.0, vit / 5.0)
    by = math.sin(ETAT['bob'] * 2) * .01 * b
    bx = math.cos(ETAT['bob']) * .008 * b
    try:
        mv = G.mouse.velocity
        ETAT['sway_x'] += (-mv[0] * 1.4 - ETAT['sway_x']) * min(1.0, dt * 8)
        ETAT['sway_y'] += (-mv[1] * 1.4 - ETAT['sway_y']) * min(1.0, dt * 8)
    except Exception:
        pass
    sw = Vec3(max(-.04, min(.04, ETAT['sway_x'])), max(-.04, min(.04, ETAT['sway_y'])), 0)
    a = min(1.0, dt * 16)
    ETAT['pd'] = _lerp(ETAT['pd'], Vec3(*cd) + Vec3(bx, by, 0) + sw, a)
    ETAT['pg'] = _lerp(ETAT['pg'], Vec3(*cg) + Vec3(-bx, by, 0) + sw * .8, a)
    ETAT['td'] = _lerp(ETAT['td'], Vec3(*_n(dd)), a)
    ETAT['tg'] = _lerp(ETAT['tg'], Vec3(*_n(dg)), a)
    ETAT['incl'] = ETAT.get('incl', 0.0) + (incl - ETAT.get('incl', 0.0)) * a
    _pose_main(ETAT['md'], ETAT['pd'], ETAT['td'], ECH)
    _pose_main(ETAT['mg'], ETAT['pg'], ETAT['tg'], ECH)
    L = (ETAT['L_avb'] + .02) * ECH
    u = _n(ETAT['td'])
    p = ETAT['pd']
    ETAT['prise'].position = (p[0] + u[0] * L, p[1] + u[1] * L, p[2] + u[2] * L)
    ETAT['prise'].rotation = (-ETAT['incl'], -12, 8 - ETAT['incl'] * .25)
    ETAT['root'].enabled = vis
