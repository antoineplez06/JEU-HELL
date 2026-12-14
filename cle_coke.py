# -*- coding: utf-8 -*-
"""
LA CLÉ (V14) : la trace « vite fait », debout, un peu caché, quand on ne peut pas se poser (demande d'Enzo).
On plonge sa clé dans le pochon, on remonte jusqu'au nez sans renverser la poudre posée dans la fente, et on
sniffe au bon moment. Vue à la 1re personne, de près, avec tes deux mains (les mêmes que dans le roulage).

  1. Charger  : Espace maintenu, enfoncer la clé dans le pochon et la faire glisser : la poudre se dépose TOUT LE
                LONG de la fente (V15), pas seulement au bout. Le but : une fente pleine, sans que ça déborde.
  2. Remonter : la souris guide la clé jusqu'au nez (le rond en haut). Bouger trop vite ou de travers penche
                la clé : la poudre tombe. Bourré, la main tremble.
  3. Sniffer  : arrivé au nez, Espace MAINTENU : on aspire le long de la fente, de la pointe vers la tête, sans
                pencher la clé. Relâcher trop tôt : il en reste (on peut reprendre).
Un coup de clé est bien plus petit qu'une ligne (deux coups ≈ une demi-trace) et fait moins d'effet. Échap : ranger.
C'est un jeu satirique : les règles ci-dessous sont des règles de jeu.
"""
import math
import random
import numpy as np
from ursina import Entity, Vec3, Text, camera, color, mouse, destroy

G = None
rng = random.Random(2323)
O = Vec3(300.0, 0.0, -332.0)
OEIL = Vec3(0.0, 1.55, 0.0)
Z_MAINS = .3
POCHON = (-.09, 1.33)                  # l'ouverture du pochon (x, y)
NEZ = (0.0, 1.47)                      # là où il faut amener la clé (juste sous les yeux)
CHARGE_OK = (.1, .17)                  # V15 (liste d'Enzo) : un coup de clé = ~1/20 du sachet, peu d'effet
N_FENTE = 8                            # V15 : la fente découpée en 8 bouts (pointe -> tête)
X_FENTE = [.006 + k * .042 / (N_FENTE - 1) for k in range(N_FENTE)]
DOSE_SEG = .15 / N_FENTE               # fente pleine = .15 trace = 1/20 du gramme (3 traces)
EFFET = .6                             # V15 : la clé, ça fait pas grand-chose (moins qu'une trace)
ETAT = dict(actif=False, root=None, o=None, t=0.0, etape='charger', charge=0.0, pris=0.0, absorbe=0.0, renverse=0.0,
            coups=0, notes=[], qte=None, ui=None, note_ui=None, verdict_t=0.0, jauge_t=0.0, cle=(.07, 1.33), v=(0.0, 0.0),
            incl=0.0, chute=[], fin=None, temoins=0)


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


def _son(nom, vol=.6, rate=1.0):
    try:
        G.son.jouer(nom, (G.joueur.x, 1.4, G.joueur.z), vol, rate=rate)
    except Exception:
        pass


def _ent(mb, nom, lum=False, parent=None):
    import rendu as RD
    e = Entity(parent=parent or ETAT['root'], shader=RD.LUMINEUX if lum else RD.MONDE)
    mb.node(nom).reparent_to(e)
    return e


# ---------------------------------------------------------------------------------------------- modèles
def _m_cle():
    """une clé plate vue de près : la tête ronde, la lame, les dents, et la fente au bout (où on pose la poudre).
    Repère : la pointe en 0, la lame vers +x, la fente vers le haut (+y)."""
    import formes as F
    mb = F.MB()
    laiton, sombre = '#d6c27a', '#8a7a3a'
    mb.box((.026, 0, 0), (.052, .004, .013), laiton)                          # la lame
    mb.box((.026, .0021, .002), (.05, .0003, .0028), sombre)                  # la rainure
    mb.box((.004, .0022, 0), (.009, .0005, .009), sombre)                     # la fente au bout
    for k in range(5):                                                        # les dents
        mb.box((.012 + k * .0085, 0, -.0085), (.004, .0038, .0045 + .002 * (k % 2)), laiton)
    mb.cyl((.072, 0, 0), .017, .0045, laiton, M=F.rot_x(90), seg=18)          # la tête
    mb.cyl((.081, 0, 0), .0045, .006, '#2a2a32', M=F.rot_x(90), seg=10)       # le trou de l'anneau
    mb.torus((.088, 0, 0), .012, .0018, '#c9c6dc', M=F.rot_x(90), seg=14, sides=5)
    return mb


def _m_tas():
    import formes as F
    mb = F.MB()
    mb.ell((0, 0, 0), (1.0, .55, 1.0), '#fbfbfd', seg=8, rings=4)
    mb.ell((.35, .3, .2), (.45, .35, .45), '#ffffff', seg=6, rings=3)
    return mb


def _m_pochon():
    import formes as F
    mb = F.MB()
    mb.box((0, -.025, 0), (.04, .05, .006), '#e9eef6')                         # le sachet ouvert
    mb.box((0, .0, 0), (.042, .003, .007), '#d6262f')                          # le zip ouvert
    mb.rbox((0, -.03, 0), (.032, .034, .0065), .004, '#fbfbfd')               # la poudre dedans
    mb.box((0, .002, .004), (.04, .004, .001), '#dfe6f0')                      # le bord écarté
    return mb


def _m_grain():
    import formes as F
    mb = F.MB()
    mb.ell((0, 0, 0), 1.0, '#ffffff', seg=5, rings=3)
    return mb


def _construire():
    import roulage as RL
    import rendu as RD
    root = ETAT['root'] = Entity(position=O)
    import formes as F
    fond = F.MB()                                                             # un coin sombre (mur, porte...)
    fond.box((0, 1.4, .9), (2.4, 2.4, .05), '#3a2c3c')                       # le mur
    for k in range(6):
        fond.box((-1.0 + k * .4, 1.4, .87), (.012, 2.4, .01), '#2a2030')
    fond.box((.55, 1.25, .86), (.5, 1.9, .03), '#4a2a38')                      # une porte
    fond.cyl((.36, 1.2, .84), .018, .05, '#c9c6dc', M=F.rot_x(90), seg=10)
    fond.box((0, .3, .5), (2.4, .05, 1.2), '#1c181e')
    _ent(fond, 'fond_cle')
    ETAT['cle_e'] = _ent(_m_cle(), 'cle_coke')
    ETAT['tas_e'] = _ent(_m_tas(), 'tas_cle', parent=ETAT['cle_e'])
    ETAT['tas_e'].position = Vec3(.004, .003, 0)
    ETAT['tas_e'].enabled = False
    ETAT['segs'] = []
    for k, xk in enumerate(X_FENTE):                                          # la poudre dans la fente
        mbs = F.MB()
        mbs.box((0, 0, 0), (1.0, 1.0, 1.0), '#fbfbfd')
        mbs.ell((0, .5, 0), (.5, .5, .5), '#ffffff', seg=6, rings=3)
        es = _ent(mbs, 'fente_%d' % k, parent=ETAT['cle_e'])
        es.position = Vec3(xk, .0024, .002)
        es.enabled = False
        ETAT['segs'].append(es)
    ETAT['pochon_e'] = _ent(_m_pochon(), 'pochon_ouvert')
    g = _m_grain().node('grain_cle')
    ETAT['grains'] = []
    for _ in range(40):
        e = Entity(parent=root, shader=RD.MONDE)
        g.copy_to(e)
        e.enabled = False
        ETAT['grains'].append(e)
    ETAT['mains'] = {}
    try:
        Lk = G.joueur.L
    except Exception:
        import persos as PS
        Lk = PS.look(random.Random(1))
    for dr, pose in ((True, 'pince'), (False, 'prise')):
        m = _ent(RL._m_main_fp(Lk, pose, dr), 'cmain_%s_%d' % (pose, dr))
        ETAT['mains'][dr] = m
    lum = RD.lumieres_atelier()
    ETAT['lights'] = lum


# ---------------------------------------------------------------------------------------------- entrer / sortir
def entrer(o):
    if ETAT['root'] is None:
        _construire()
    ETAT.update(actif=True, o=o, t=0.0, etape='charger', charge=0.0, pris=0.0, absorbe=0.0, renverse=0.0, coups=0,
                notes=[], qte=None, fin=None, cle=(.07, 1.33), v=(0.0, 0.0), incl=0.0, chute=[],
                fente=np.zeros(N_FENTE), aspire=0.0, souffle=0.0)
    ETAT['root'].enabled = True
    for e in ETAT['grains']:
        e.enabled = False
    if ETAT['note_ui'] is not None:
        destroy(ETAT['note_ui'])
        ETAT['note_ui'] = None
    try:
        import rendu as RD
        if ETAT['lights']:
            RD.set_light(ETAT['lights'][0], (O.x - .4, O.y + 2.0, O.z + .1), (1.0, .85, .7), 2.6, 1.2)
            RD.set_light(ETAT['lights'][1], (O.x + .5, O.y + 1.2, O.z + .4), (.5, .6, 1.0), 2.0, .5)
    except Exception:
        pass
    j = G.joueur
    ETAT['temoins'] = G.trace_coke._temoins()
    mouse.locked = False
    mouse.visible = False
    j.geste, j.gt, j.geste_dur = 'roule', 0.0, 9999.0
    G.UI.hud(False)
    _ui(True)
    try:
        j.dire(rng.choice(["*sort la clé, discret*", "*se tourne contre le mur*", "Vite fait, bien fait."]), 1.6)
    except Exception:
        pass
    return True


def sortir():
    j = G.joueur
    o = ETAT['o']
    ETAT['actif'] = False
    G.papiers.rendre_cle_pretee()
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
    if ETAT['absorbe'] > .02:
        G.substances.appliquer_trace(ETAT['absorbe'] * EFFET, finesse_finale=.75)
        ETAT['temoins'] = int(ETAT['temoins'] * .5)          # plus rapide, plus discret qu'une ligne
        G.trace_coke.ETAT['temoins'] = ETAT['temoins']
        G.trace_coke._reperage()


# ---------------------------------------------------------------------------------------------- interface
def _ui(on):
    if ETAT['ui'] is None:
        ETAT['ui'] = Text("Espace maintenu, la clé enfoncée dans le pochon : la faire glisser pour remplir toute la fente\n"
                          "Remonter au nez sans pencher   ·   Au nez : Espace maintenu pour aspirer   ·   Échap : ranger",
                          parent=camera.ui, origin=(0, 0), position=(0, -.455), scale=.68, color=color.rgba(1, 1, 1, .62))
        jg = ETAT['jauge'] = Entity(parent=camera.ui, position=(.42, -.34))
        Entity(parent=jg, model='quad', scale=(.42, .032), color=color.rgba(0, 0, 0, .65))
        jg.zone = Entity(parent=jg, model='quad', scale=(.1, .032), color=color.rgba(.3, .9, .45, .55), z=-.01)
        jg.fill = Entity(parent=jg, model='quad', scale=(.0, .022), origin=(-.5, 0), x=-.21,
                         color=color.rgba(1, .85, .4, .95), z=-.02)
        jg.txt = Text('', parent=jg, origin=(0, -.5), y=.026, scale=.8, color=color.white)
        ETAT['verdict'] = Text('', parent=camera.ui, origin=(0, 0), position=(.42, -.27), scale=1.3, color=color.white)
        ETAT['etapes'] = Text('', parent=camera.ui, origin=(-.5, .5), position=(-.86, .44), scale=.8,
                              color=color.rgba(1, 1, 1, .8))
        ETAT['nez'] = Entity(parent=camera.ui, model='circle', scale=.07, color=color.rgba(1, 1, 1, .18), z=-.1)
        Text('NEZ', parent=ETAT['nez'], origin=(0, 0), scale=12, color=color.rgba(1, 1, 1, .7), z=-.01)
    for k in ('ui', 'jauge', 'verdict', 'etapes', 'nez'):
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
    ETAT['verdict_t'] = 1.5


def _ecran(x, y, z=Z_MAINS):
    from panda3d.core import Point3, Point2
    from ursina import window, scene
    p = camera.get_relative_point(scene, Point3(O.x + x, O.y + y, O.z + z))
    p2 = Point2()
    if not camera.lens.project(p, p2):
        return None
    return (p2.x * window.aspect_ratio * .5, p2.y * .5)


# ---------------------------------------------------------------------------------------------- caméra / souris
def camera_cle(dt):
    ETAT['t'] += dt
    G.cam_pivot.position = Vec3(O.x + OEIL.x, O.y + OEIL.y, O.z + OEIL.z)
    G.cam_pivot.rotation = (28, 0, 0)
    camera.position = (0, 0, 0)
    camera.rotation = (0, 0, 0)
    camera.fov = 68
    if camera.clip_plane_near != .02:
        ETAT.setdefault('near0', camera.clip_plane_near)
        camera.clip_plane_near = .02
    try:
        G.RD.set_cam(camera.world_position)
    except Exception:
        pass


def _souris():
    """la souris → la main (plan vertical devant toi, à 30 cm)."""
    from ursina import window
    if ETAT.get('souris_test') is not None:
        return ETAT['souris_test']
    return (mouse.x / (window.aspect_ratio * .5) * .17, 1.38 + mouse.y / .5 * .12)


# ---------------------------------------------------------------------------------------------- entrées
def entree(key):
    if not ETAT['actif']:
        return False
    if key == 'escape':
        if ETAT['note_ui'] is not None or ETAT['absorbe'] <= .02:
            sortir()
        else:
            _note()
        return True
    if ETAT['note_ui'] is not None:
        if key in ('left mouse down', 'enter', 'space'):
            sortir()
        return True
    if key == 'space' and ETAT['etape'] == 'sniffer':
        return True
    if key == 'space up' and ETAT['etape'] == 'charger' and ETAT['charge'] > 0:
        _fin_charge()
        return True
    return True


# ---------------------------------------------------------------------------------------------- boucle
def maj(dt):
    if not ETAT['actif']:
        return
    T = ETAT['t']
    sx, sy = _souris()
    b = _bac()
    k = (.002 + b * .006 + (.003 if G.substances.S.get('coke_t', 0) > 0 else 0)) * (1 - .3 * G.competences.rang('main_sure'))
    sx += (math.sin(T * 12.3) * .6 + math.sin(T * 6.1 + 1) * .4) * k
    sy += (math.sin(T * 10.7 + 2) * .6 + math.sin(T * 5.3) * .4) * k
    ox, oy = ETAT['cle']
    sx = max(-.17, min(.17, sx))
    sy = max(1.27, min(1.49, sy))
    if ETAT['note_ui'] is None and ETAT['fin'] is None:
        from ursina import held_keys
        hk = ETAT.get('touches_test') or {}
        esp = held_keys['space'] or hk.get('space', 0)
        vx, vy = (sx - ox) / max(dt, 1e-4), (sy - oy) / max(dt, 1e-4)
        ETAT['cle'] = (sx, sy)
        ETAT['v'] = (vx, vy)
        cible_incl = max(-60.0, min(60.0, vx * 55.0)) + math.sin(T * 7.0) * b * 8
        ETAT['incl'] += (cible_incl - ETAT['incl']) * min(1.0, dt * 9)
        e = ETAT['etape']
        if e == 'charger':
            _charger(dt, esp)
        elif e in ('remonter', 'sniffer'):
            _remonter(dt)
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


BORD_POCHON = POCHON[0] + .02             # le bord droit de l'ouverture du pochon


def _dans_pochon():
    x, y = ETAT['cle']
    return x < BORD_POCHON and x > POCHON[0] - .09 and abs(y - POCHON[1]) < .024


def _segs_dedans():
    """les bouts de fente qui sont dans la poudre (la clé enfoncée plus ou moins loin dans le pochon)."""
    x, y = ETAT['cle']
    if abs(y - POCHON[1]) > .024:
        return []
    c = math.cos(math.radians(18))
    return [k for k, xk in enumerate(X_FENTE) if x + xk * c < BORD_POCHON]


def _maj_charge():
    ETAT['charge'] = float(ETAT['fente'].sum()) * DOSE_SEG


def _charger(dt, esp):
    o = ETAT['o']
    dedans = _segs_dedans()
    if esp and dedans and o is not None and o.cl > 1e-3:
        vx = abs(ETAT['v'][0])
        vitesse = .9 + min(2.5, vx * 18)                      # faire glisser la clé remplit plus vite
        f = ETAT['fente']
        for k in dedans:
            add = dt * vitesse * (.7 + .3 * rng.random())
            add = min(add, o.cl / DOSE_SEG, 1.45 - f[k])
            if add > 0:
                f[k] += add
                o.cl -= add * DOSE_SEG
                ETAT['pris'] += add * DOSE_SEG
        _maj_charge()
        if rng.random() < dt * 4:
            _son('pieces', .12, rate=2.4)
        plein = float(np.minimum(f, 1.0).mean())
        _jauge('Fente remplie : %d %%  (enfonce et fais glisser la clé)' % (100 * plein), plein * 1.3,
               (.85 * 1.3, 1.3), 1.3)
    elif esp and not dedans:
        _jauge('Enfonce la clé dans le pochon (à gauche)', 0, (.85 * 1.3, 1.3), 1.3)
    elif o is not None and o.cl <= 1e-3 and ETAT['charge'] <= 0:
        _verdict("Le pochon est vide.", '#ffd166')


def _fin_charge():
    f = ETAT['fente']
    c = ETAT['charge']
    plein = float(np.minimum(f, 1.0).mean())
    if plein < .6:
        _verdict("Que le bout de la fente : petit coup.", '#ffd166')
    elif f.max() > 1.25:
        _verdict("Elle déborde...", '#ff7b6b')
    else:
        _verdict("Toute la fente est pleine.", '#7dffb0')
    ETAT['etape'] = 'remonter'
    ETAT['charge0'] = c


def _remonter(dt):
    """la poudre reste dans la fente tant que la clé ne penche pas trop (ou ne bouge pas trop vite)."""
    c = ETAT['charge']
    vx, vy = ETAT['v']
    vit = math.hypot(vx, vy)
    lim = 22.0 if c <= CHARGE_OK[1] else 12.0
    if c > 0 and (abs(ETAT['incl']) > lim or vit > .9):
        perte = min(c, dt * (.6 + .02 * max(0.0, abs(ETAT['incl']) - lim)))
        f = ETAT['fente']
        reste = perte / DOSE_SEG
        for k in np.argsort(-f):                              # ce qui dépasse tombe en premier
            if reste <= 0:
                break
            q = min(f[k], reste)
            f[k] -= q
            reste -= q
        _maj_charge()
        ETAT['renverse'] += perte
        if rng.random() < dt * 20:
            _chute()
        if ETAT['verdict_t'] <= .5:
            _verdict("Ça tombe ! Doucement !", '#ff7b6b')
    x, y = ETAT['cle']
    pres = math.hypot(x - NEZ[0], y - NEZ[1]) < .03
    if ETAT['etape'] == 'remonter' and pres and c > 0:
        ETAT['etape'] = 'sniffer'
        ETAT['qte'] = dict(pos=0.0)
        ETAT['aspire'] = 0.0
        ETAT['charge0'] = ETAT.get('charge0', c)
    if ETAT['etape'] == 'sniffer':
        if not pres:
            ETAT['etape'] = 'remonter'
            ETAT['qte'] = None
            return
        from ursina import held_keys
        hk = ETAT.get('touches_test') or {}
        esp = held_keys['space'] or hk.get('space', 0)
        f = ETAT['fente']
        if esp:                                               # on aspire le long de la fente, pointe -> tête
            ETAT['aspire'] = min(1.0, ETAT['aspire'] + dt / 1.1)
            stable = abs(ETAT['incl']) < 14
            n_ok = int(ETAT['aspire'] * N_FENTE + .001)
            for k in range(min(n_ok, N_FENTE)):
                if f[k] > 0:
                    pris = f[k] * DOSE_SEG * (1.0 if stable else .55)
                    ETAT['absorbe'] += pris
                    ETAT['renverse'] += f[k] * DOSE_SEG - pris
                    ETAT.setdefault('pris_coup', 0.0)
                    ETAT['pris_coup'] += pris
                    f[k] = 0.0
            _maj_charge()
            if rng.random() < dt * 6:
                _son('renifler', .4, rate=rng.uniform(.95, 1.15))
            if not stable and ETAT['verdict_t'] <= .4:
                _verdict("Tiens la clé droite !", '#ffd166')
        _jauge('Espace maintenu : aspirer le long de la fente', ETAT['aspire'] * 1.3, (1.25, 1.3), 1.3)
        if ETAT['aspire'] >= 1.0 or float(f.sum()) <= 1e-4:
            _sniff()
    elif c > 0:
        _jauge('Stabilité (ne penche pas la clé)', max(0.0, 1.3 - abs(ETAT['incl']) / lim * .65), (.65, 1.3), 1.3)


def _sniff():
    """fin d'un coup : ce qui reste dans la fente tombe."""
    if ETAT['qte'] is None:
        return
    reste = ETAT['charge']
    pris = ETAT.pop('pris_coup', 0.0)
    ETAT['renverse'] += reste
    ch0 = ETAT.pop('charge0', pris + reste)
    eff = pris / max(1e-6, pris + reste)
    ETAT['notes'].append(dict(charge=ch0, garde=pris + reste, eff=eff,
                              plein=float(min(1.0, ch0 / (N_FENTE * DOSE_SEG)))))
    ETAT['fente'][:] = 0.0
    ETAT['charge'] = 0.0
    ETAT['coups'] += 1
    ETAT['qte'] = None
    _son('renifler', .7, rate=rng.uniform(.95, 1.1))
    if eff >= 1.0:
        _verdict(rng.choice(["*SNIF* Propre.", "Tout est passé."]), '#7dffb0')
    else:
        _verdict("*snif*... une partie est à côté.", '#ffd166')
    G.combat.madness(20, 'Un coup de clé')
    if ETAT['coups'] >= 2 or (ETAT['o'] is not None and ETAT['o'].cl <= 1e-3):
        ETAT['fin'] = .9
    else:
        ETAT['etape'] = 'charger'


def _chute():
    for e in ETAT['grains']:
        if not e.enabled:
            x, y = ETAT['cle']
            e.enabled = True
            e.position = Vec3(x + rng.uniform(-.004, .004), y + .003, Z_MAINS)
            e.scale = rng.uniform(.0012, .002)
            e.vy = 0.0
            return


def _note():
    n = ETAT['notes']
    if not n:
        sortir()
        return
    s_ch = sum(6.0 * min(1.0, x.get('plein', 0.0) / .85) - (1.5 if x['charge'] > CHARGE_OK[1] else 0.0)
               for x in n) / len(n)
    gard = sum(x['garde'] for x in n) / max(1e-6, sum(x['charge'] for x in n))
    s_st = 7 * min(1.0, gard)
    s_sn = 7 * sum(x['eff'] for x in n) / len(n)
    note = round(s_ch + s_st + s_sn, 1)
    ETAT['note'] = note
    crit = [('Fente', round(max(0.0, s_ch), 1), 6, '%d coup%s, fente remplie à %d %%' % (
                len(n), 's' * (len(n) > 1), 100 * sum(x.get('plein', 0) for x in n) / len(n))),
            ('Stabilité', round(s_st, 1), 7, '%d %% gardé' % (100 * min(1.0, gard))),
            ('Sniff', round(s_sn, 1), 7, 'tout aspiré' if s_sn > 6.5 else 'une partie à côté')]
    p = ETAT['note_ui'] = Entity(parent=camera.ui, z=-.3)
    Entity(parent=p, model='quad', scale=(.66, .42), color=color.rgba(.05, .04, .09, .92))
    Entity(parent=p, model='quad', scale=(.67, .43), color=color.rgba(1, .82, .35, .9), z=.01)
    Text('Coup de clé : %s / 20' % ('%.1f' % note).replace('.', ','), parent=p, origin=(0, 0), y=.15, scale=1.5,
         color=color.hex('#ffd166'))
    for k, (nom, s, mx, det) in enumerate(crit):
        Text('%s   %s / %d   %s' % (nom, ('%.1f' % s).replace('.', ','), mx, det), parent=p, origin=(0, 0),
             y=.06 - k * .045, scale=.9, color=color.white)
    Text('Clic ou Échap pour ranger la clé', parent=p, origin=(0, 0), y=-.17, scale=.72, color=color.rgba(1, 1, 1, .6))


# ---------------------------------------------------------------------------------------------- visuels
def _visuels(dt):
    import trace_coke as TC
    x, y = ETAT['cle']
    e = ETAT['cle_e']
    e.position = Vec3(x, y, Z_MAINS)
    e.rotation = (-34, 18, ETAT['incl'])                   # la tête dans la main droite, la pointe vers la gauche,
                                                           # la fente tournée vers les yeux (on voit la poudre dedans)
    f = ETAT.get('fente')
    if f is not None:
        for k, es in enumerate(ETAT['segs']):
            v = float(f[k])
            es.enabled = v > .03
            if es.enabled:
                h = .0006 + .0011 * min(v, 1.0) + .0028 * max(0.0, v - 1.0)
                es.scale = (.0069, h, .0026 + .002 * max(0.0, v - 1.0))
    po = ETAT['pochon_e']
    po.position = Vec3(BORD_POCHON, POCHON[1], Z_MAINS - .012)     # V15 : couché, l'ouverture vers la clé,
    po.rotation = (-8, 0, 90)                                       # devant elle : la lame entre dedans
    # les mains : la gauche tient le pochon, la droite la clé (les avant-bras arrivent du bas)
    TC._orienter(ETAT['mains'][False], [POCHON[0] - .03, POCHON[1] - .022, Z_MAINS - .006], (-.35, -.75, -.55), .55)
    TC._orienter(ETAT['mains'][True], [x + .075, y - .006, Z_MAINS + .006], (.35, -.75, -.55), .55)
    # la poudre qui tombe
    for g in ETAT['grains']:
        if g.enabled:
            g.vy = getattr(g, 'vy', 0.0) - 9.8 * dt
            g.y += g.vy * dt
            if g.y < .32:
                g.enabled = False
    # le rond du nez (à l'écran)
    p = _ecran(NEZ[0], NEZ[1])
    if p is not None:
        ETAT['nez'].position = (p[0], p[1])
        proche = math.hypot(x - NEZ[0], y - NEZ[1]) < .03
        ETAT['nez'].color = color.rgba(.4, 1, .55, .35) if proche else color.rgba(1, 1, 1, .18)


def _textes():
    lst = [('charger', 'Remplir la fente (glisser la clé dans le pochon)'), ('remonter', 'Remonter au nez'),
           ('sniffer', 'Aspirer le long de la fente (Espace maintenu)')]
    out = []
    for k, n in lst:
        out.append(('>>  ' if ETAT['etape'] == k else '      ') + n)
    ETAT['etapes'].text = 'LA CLÉ  (%d / 2)\n' % ETAT['coups'] + '\n'.join(out)


# ---------------------------------------------------------------------------------------------- tests
def jouer_auto(bonne=True):
    ETAT['touches_test'] = {}

    def frames(n, dt=1 / 30.0):
        for _ in range(n):
            maj(dt)
    for coup in range(2):
        ETAT['souris_test'] = (POCHON[0] - .02, POCHON[1])
        frames(3)
        ETAT['touches_test'] = {'space': 1}
        n = 34 if bonne else 70
        for k in range(n):                                    # on enfonce et on fait glisser la clé
            u = (math.sin(k / n * math.pi * 3) + 1) / 2
            ETAT['souris_test'] = (POCHON[0] - .05 + .045 * u if bonne else POCHON[0] - .055, POCHON[1])
            frames(1)
        ETAT['touches_test'] = {}
        entree('space up')
        frames(2)
        n = 40 if bonne else 8
        for k in range(n + 1):
            u = k / n
            ETAT['souris_test'] = (POCHON[0] + (NEZ[0] - POCHON[0]) * u, POCHON[1] + (NEZ[1] - POCHON[1]) * u)
            frames(1)
        frames(2)
        ETAT['touches_test'] = {'space': 1}
        frames(40 if bonne else 14)
        ETAT['touches_test'] = {}
        frames(3)
        if ETAT['etape'] == 'sniffer':                        # relâché trop tôt : le reste tombe
            _sniff()
            ETAT['etape'] = 'charger' if ETAT['coups'] < 2 else ETAT['etape']
        frames(2)
    frames(40)
    return ETAT.get('note')
