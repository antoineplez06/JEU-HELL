# -*- coding: utf-8 -*-
"""
POLICE - appelee par le gerant du Pakpak quand il te prend a voler.
Une voiture arrive (gyrophares), deux flics descendent et te courent apres.
S'ils te touchent : arrete (amende + objets voles confisques). Si tu les semes : ils repartent.
"""
import math
import random
from ursina import Entity, Vec3, color
import formes as F

G = None
P = dict(actif=False, phase=None, t=0.0, perdu=0.0, x=-90.0, stop=10.5, sequence=None, seq_t=0.0)
FLICS = []
rng = random.Random(9)
SPAWN_LOIN = (60.0, -30.0)


def creer_flics(g):
    """appele avant MONDE.finaliser() : cree les deux flics (caches)."""
    global G
    G = g
    for i in range(2):
        L = G.look(peau=rng.choice(G.PS.PEAUX), haut='#2a3a6a', bas='#1f2740', tenue='uniforme', coiffure='kepi',
                   casquette_col='#1f2a4a', chaussures='#141418', acc=set(), manches='longues', nez=True)
        f = G.Perso(L, SPAWN_LOIN[0] + i * 2, SPAWN_LOIN[1], 0, role='flic', taille=1.05)
        f.talk_lines = None
        FLICS.append(f)


def init(g):
    global G
    G = g
    car = Entity(shader=G.RD.MONDE)
    mb, lum = G.D.voiture_mesh('#f4f2f8')
    G.D.bande_voiture(mb, .6, .72, '#2f4fae')          # V22 : la bande suit la carrosserie
    mb.rbox((0, 1.52, -.25), (1.1, .1, .3), .03, '#2a2a36')
    mb.node('police').reparent_to(car)
    l = lum.node('phares')
    l.reparent_to(car)
    l.set_shader(G.RD.LUMINEUX._shader)
    gyro = []
    for sx, c in ((-.3, '#ff3a4a'), (.3, '#3a6aff')):
        e = Entity(parent=car, shader=G.RD.LUMINEUX, position=(sx, 1.6, -.25))
        g_ = F.MB()
        g_.rbox((0, 0, 0), (.5, .14, .26), .05, c)
        g_.node('gyro').reparent_to(e)
        gyro.append(e)
    o = G.PS.ombre(car)
    o.set_scale(2.0, 1, 4.2)
    car.enabled = False
    car.rotation_y = 90
    P['car'] = car
    P['gyro'] = gyro
    for f in FLICS:
        f.rig.cacher(True)
        f.actif = False


def appeler():
    P['actif'] = True
    P['phase'] = 'arrivee'
    P['t'] = 0.0
    P['perdu'] = 0.0
    P['x'] = -90.0
    car = P['car']
    car.enabled = True
    car.position = (P['x'], 0, 45.2)
    car.rotation_y = 90
    G.UI.notif('La police arrive !', color.hex('#ff6b6b'), 3)


def _cacher_flics():
    for i, f in enumerate(FLICS):
        f.actif = False
        f.rig.cacher(True)
        f.etat = 'ok'
        f.corps.force = 1.0
        f.x, f.z = SPAWN_LOIN[0] + i * 2, SPAWN_LOIN[1]
        f.corps.placer((f.x, 0, f.z), 0)
        f.vit = 0


def fin():
    P['actif'] = False
    P['phase'] = None
    P['car'].enabled = False
    _cacher_flics()
    G.UI.set_police('')


def lumieres(slots):
    """gyrophares : renvoie le nombre de slots de lumiere utilises."""
    if not P['actif'] or not P['car'].enabled:
        return 0
    t = G.game['t']
    on = int(t * 6) % 2
    c = P['car']
    G.RD.set_light(slots[0], (c.x, 2.0, c.z), (1, .15, .2) if on else (.15, .25, 1), 14, 2.2)
    P['gyro'][0].set_color_scale(1.6 if on else .35, 1, 1, 1)
    P['gyro'][1].set_color_scale(1, 1, 1.6 if not on else .35, 1)
    return 1


def maj(dt):
    if P['sequence']:
        _maj_sequence(dt)
        return
    if not P['actif']:
        return
    j = G.joueur
    car = P['car']
    P['t'] += dt
    ph = P['phase']
    cp = car.position
    G.son.boucle('sirene', 'sirene', (cp[0], 1.5, cp[2]), 1.0, ref=8.0, maxd=90.0)
    if ph == 'arrivee':
        P['x'] = min(P['stop'], P['x'] + dt * 22 * max(.25, min(1.0, (P['stop'] - P['x']) / 25)))
        car.position = (P['x'], 0, 45.2)
        G.UI.set_police('POLICE EN ROUTE !' if int(P['t'] * 3) % 2 else '')
        if P['x'] >= P['stop'] - .05:
            P['phase'] = 'poursuite'
            P['t'] = 0.0
            for i, f in enumerate(FLICS):
                f.actif = True
                f.rig.cacher(False)
                f.x, f.z = P['stop'] - 1 + i * 2, 43.4
                f.yaw = 180
                f.corps.placer((f.x, 0, f.z), 180)
                f.dire(rng.choice(["Police ! Pas un geste !", "Halte ! Arrête-toi !"]), 2.5, '#a0d8ff')
                if i == 0:
                    G.son.jouer('sifflet', (f.x, 1.6, f.z), 1.0, ref=8.0, maxd=60.0)
    elif ph == 'poursuite':
        dmin = 99.0
        for f in FLICS:
            if f.etat != 'ok':
                continue
            if f.retour:
                f.retour = False
            if j.etat != 'ko' or True:
                tx, tz = j.x, j.z
                if j.etat == 'ko':
                    pel = j.corps.point(G.Ph.BASSIN)
                    tx, tz = float(pel[0]), float(pel[2])
                d = math.hypot(tx - f.x, tz - f.z)
                dmin = min(dmin, d)
                f.course = 1.0
                if d > .9:
                    f.aller_vers(tx, tz, 5.7, dt, poursuite=True)        # V27 : un peu moins vite que toi en sprint
                if d < 1.15 and not G.minijeu():
                    arreter()
                    return
                if rng.random() < dt * .08:
                    f.dire(rng.choice(["Arrête-toi !", "On t'a vu !", "Tu vas pas loin comme ça !"]), 2.0,
                           '#a0d8ff')
        if dmin > 38:
            P['perdu'] += dt
        else:
            P['perdu'] = 0.0
        reste = max(0, int(10 - P['perdu']))
        G.UI.set_police('LA POLICE TE POURSUIT !' + ('  (tu les sèmes : %d s)' % reste if P['perdu'] > 0 else ''))
        if P['perdu'] > 10:
            G.UI.notif('Tu les as semés !', color.hex('#7dffb0'), 3)
            for f in FLICS:
                f.dire("On l'a perdu...", 2.0, '#a0d8ff')
            P['phase'] = 'depart'
            P['t'] = 0.0
            G.UI.set_police('')
            G.magasin.GS['susp'] = 0.0
    elif ph == 'depart':
        for f in FLICS:
            if f.etat == 'ok':
                f.course = 0.0
                if f.aller_vers(car.x, 43.4, 2.5, dt) or P['t'] > 12:
                    f.rig.cacher(True)
                    f.actif = False
        if all(not f.actif for f in FLICS) or P['t'] > 14:
            P['x'] += dt * 18
            car.position = (P['x'], 0, 45.2)
            if P['x'] > 95:
                fin()


def arreter():
    j = G.joueur
    P['sequence'] = 'arrestation'
    P['seq_t'] = 0.0
    P['phase'] = 'arrestation'
    G.UI.set_police('')
    for f in FLICS:
        f.dire("Ça suffit. Tu viens avec nous.", 3, '#a0d8ff')
        f.vit = 0
    if j.etat == 'ko':
        j.commencer_releve()
    G.JS['arrete'] = True
    j.geste, j.gt, j.geste_dur = 'menottes', 0.0, 99
    G.UI.gros('ARRÊTÉ !', '', color.hex('#ff6b6b'), 4.5)


def _maj_sequence(dt):
    P['seq_t'] += dt
    t = P['seq_t']
    j = G.joueur
    G.soiree.ETAT['noir'] = min(1.0, max(0.0, (t - 1.6) / 1.2)) if t < 4.6 else max(0.0, 1 - (t - 4.6) / 1.0)
    if 2.8 <= t < 2.8 + dt * 1.5 or (t >= 2.8 and not P.get('fait')):
        if not P.get('fait'):
            P['fait'] = True
            amende = min(35.0, G.magasin.ETAT['argent'])
            if amende > 0:
                G.magasin.payer_argent(amende)
            G.magasin.vider_vole()
            pris = G.inventaire.confisquer_poches()          # V15 : fouille au poste (le caleçon, jamais)
            for o in [x for x in G.magasin.INV if G.substances.cachable(x)]:
                G.magasin.retirer(o)
                pris.append(o.p.nom)
                o.detruire()
            G.soiree.IV.bac = max(0.0, G.soiree.IV.bac - 1.0)
            G.soiree.IV.estomac = 0.0
            sortie = G.nuit.arrestation()                     # V19 : 1 h 15 au poste
            G.UI.gros('ARRÊTÉ !', 'Tu ressors du poste à %s. Amende : %s. Ce que tu as volé est confisqué.' %
                      (sortie, ('%.2f' % amende).replace('.', ',') + ' €'), color.hex('#ff6b6b'), 4.5)
            G.au_depart()
            j.geste, j.geste_dur = None, 0.0
            P['car'].enabled = False
            _cacher_flics()
            G.magasin.GS['susp'] = 0.0
            G.magasin.GS['etat'] = 'caisse'
    if t > 5.8:
        P['sequence'] = None
        P['fait'] = False
        P['actif'] = False
        P['phase'] = None
        G.JS['arrete'] = False
        G.soiree.ETAT['noir'] = 0.0
