# -*- coding: utf-8 -*-
"""
LIVRAISON (V14) : la fausse carte commandée sur Téléscam arrive pour de vrai. Le cousin du faussaire débarque en
mobylette, se gare au bord de la route au plus près de toi et attend (1 min 15). Tu dois aller le voir : il te
tend l'enveloppe. Si tu traînes trop, il repart... avec ton argent.
"""
import math
import random
from ursina import Entity, Vec3, color

G = None
rng = random.Random(4242)
ATTENTE = 75.0
Z_VOIE = 45.2                  # la voie qui roule vers +x
Z_ARRET = 43.15                # contre le trottoir
HORS = (88.0, 64.0)            # là où il attend qu'on le commande (hors carte)
ETAT = dict(etape='off', t=0.0, type=None, nom='', x_arret=0.0, enveloppe=None, remise_t=0.0, klaxon_t=0.0,
            appel=False, p=None, v=None)
REPLIQUES_ARRIVE = ["Eh ! Le client Téléscam ! C'est toi ?", "Psst ! Par ici ! J'ai un truc pour toi.",
                    "Yo ! Livraison spéciale, viens vite !"]
REPLIQUES_DONNE = ["Tiens. Tu m'as jamais vu.", "Voilà ta carte. Et t'as jamais entendu parler de moi.",
                   "Livré. Si on te demande, c'est un flyer."]
REPLIQUES_PART = ["Trop tard, frère. Pas remboursé.", "J'attends personne, moi. Salut.",
                  "T'étais où ? Bon. Je me casse. L'argent, c'est perdu."]


def init(g):
    global G
    G = g


def creer_livreur(Perso, look):
    """appelé au démarrage (avant la physique) : le livreur existe toujours, garé hors de la carte."""
    p = Perso(look(haut='#24242c', tenue='sweat', second='#3a3a46', coiffure='casquette', casquette_col='#1a1a20',
                   bas='#2a2a32', chaussures='#f4f2f8', acc=set()), HORS[0], HORS[1], -90, role='rider', taille=1.0)
    p.talk_lines = None
    p.nom_pnj = 'Le cousin (Téléscam)'
    p.circuit = 'livraison'
    ETAT['p'] = p
    return p


def creer_mobylette():
    """appelé par objets.init : sa mobylette (un modèle de plus, rien en physique)."""
    p = ETAT['p']
    if p is None:
        return
    v = G.objets.Velo(HORS[0], HORS[1], -90, '#2a2a36', False, 'mobylette')
    v.couche = False
    v.lean = 0.0
    v.pnj = p
    v.livreur = True
    p.velo = v
    ETAT['v'] = v
    _cacher(True)


def _cacher(on):
    p, v = ETAT['p'], ETAT['v']
    if p is None or v is None:
        return
    try:
        p.rig.cacher(on)
    except Exception:
        pass
    v.root.enabled = not on


def commander(type_, nom, delai):
    """Téléscam : la commande est passée, le livreur partira dans `delai` secondes."""
    ETAT.update(etape='attente_depart', t=delai, type=type_, nom=nom, appel=False)


def en_cours():
    return ETAT['etape'] != 'off'


def temps_restant():
    return ETAT['t'] if ETAT['etape'] in ('attente_depart', 'attend') else 0.0


def _placer():
    p, v = ETAT['p'], ETAT['v']
    a = math.radians(v.yaw)
    p.x, p.z, p.y = v.x, v.z, v.y
    p.yaw = v.yaw
    p.vit = v.speed
    p.vx, p.vz = math.sin(a) * v.speed, math.cos(a) * v.speed
    v.phase += .016 * (v.speed * 2.4 + 2)
    p.phase = v.phase
    for w in v.roues:
        w.rotation_x += v.speed * .016 / .3 * 57.3
    v.affiche()


def _depart():
    j = G.joueur
    v = ETAT['v']
    ETAT['x_arret'] = max(-62.0, min(62.0, j.x))
    v.x, v.z, v.y = ETAT['x_arret'] - 45.0, Z_VOIE, 0.0
    v.yaw = 90.0
    v.speed = 9.0
    v.couche = False
    v.lean = 0.0
    p = ETAT['p']
    p.x, p.z, p.yaw = v.x, v.z, v.yaw
    p.etat = 'ok'
    p.corps.placer((v.x, 0, v.z), v.yaw)           # le corps se téléporte avec la mob (pas de vol plané)
    _cacher(False)
    ETAT['etape'] = 'arrive'
    G.son.jouer('klaxon_moby', (v.x, 1, v.z), .7, var=0)
    G.UI.notif("Le livreur de Téléscam arrive en mobylette : va le voir au bord de la route !", color.hex('#7fd0ff'), 4)


def maj(dt):
    e = ETAT['etape']
    if e == 'off':
        return
    p, v = ETAT['p'], ETAT['v']
    if p is None or v is None:
        return
    j = G.joueur
    if e == 'attente_depart':
        ETAT['t'] -= dt
        if ETAT['t'] <= 0:
            _depart()
        return
    if e == 'arrive':
        dx = ETAT['x_arret'] - v.x
        cible_z = Z_ARRET if dx < 12 else Z_VOIE
        v.z += (cible_z - v.z) * min(1.0, dt * 1.6)
        v.speed = max(0.0, min(9.0, dx * .9))
        v.x += v.speed * dt
        v.yaw = 90.0 - (cible_z - v.z) * 12
        v.lean = -(cible_z - v.z) * 6
        if dx < .15:
            v.speed = 0.0
            v.yaw = 90.0
            v.lean = 4.0                                 # le pied posé, la mob un peu penchée
            v.pose_force = 'moby_arret'
            ETAT.update(etape='attend', t=ATTENTE, klaxon_t=4.0)
            p.dire(rng.choice(REPLIQUES_ARRIVE), 3.0)
            G.UI.notif("Il t'attend %d s au bord de la route. Dépêche !" % ATTENTE, color.hex('#7fd0ff'), 3.5)
        _placer()
        return
    if e == 'attend':
        if not G.minijeu():                      # V15 : il t'attend pendant que tu es dans un mini-jeu
            ETAT['t'] -= dt
        ETAT['klaxon_t'] -= dt
        d = math.hypot(j.x - p.x, j.z - p.z)
        if ETAT['klaxon_t'] <= 0:
            ETAT['klaxon_t'] = rng.uniform(9, 15)
            G.son.jouer('klaxon_moby', (p.x, 1, p.z), .6, var=0)
            if d < 25 and not p.bul:
                p.dire(rng.choice(["Allez, je vais pas y passer la nuit !", "Tic tac, tic tac...",
                                   "C'est toi ou pas ?!", "*klaxonne*"]), 2.2)
        if ETAT['t'] <= 15 and not ETAT['appel']:
            ETAT['appel'] = True
            G.UI.notif("Le livreur va repartir dans 15 s !", color.hex('#ff9a9a'), 3)
        if ETAT['t'] <= 0:
            p.dire(rng.choice(REPLIQUES_PART), 3.0)
            G.UI.notif("Le livreur est reparti... avec ton argent. La fausse carte est perdue.", color.hex('#ff9a9a'), 4.5)
            G.telephone.ETAT['msgs'].append((False, "T'es pas venu. Pas de remboursement, c'est la règle."))
            G.combat.madness(20, 'Rater son livreur')
            _repartir()
        _placer()
        return
    if e == 'remise':
        ETAT['remise_t'] += dt
        v.pose_force = 'moby_donne' if ETAT['remise_t'] < 1.0 else 'moby_arret'
        u = min(1.0, ETAT['remise_t'] / .7)
        env = ETAT['enveloppe']
        if env is not None:                              # l'enveloppe passe de sa main à la tienne
            a = Vec3(*p.rig.main_d)
            b = Vec3(*j.rig.main_d)
            pos = a + (b - a) * u + Vec3(0, math.sin(u * math.pi) * .12, 0)
            env.position = pos
            env.look_at(b)
        if ETAT['remise_t'] >= .75 and env is not None:
            env.enabled = False
            G.papiers.ajouter(ETAT['type'])
            G.UI.notif("Tu as ta fausse carte « %s ». Touche I pour la regarder." % ETAT['nom'], color.hex('#7fd0ff'), 4)
            G.son.jouer('ui_valide', None, .5, var=0)
            p.dire(rng.choice(REPLIQUES_DONNE), 2.6)
            G.telephone.ETAT['msgs'].append((False, "Livré. Tu m'as jamais vu."))
            G.combat.madness(30, 'Récupérer une fausse carte en pleine rue')
            ETAT['enveloppe'] = None
        if ETAT['remise_t'] >= 1.6:
            _repartir()
        _placer()
        return
    if e == 'repart':
        v.speed = min(11.0, v.speed + dt * 6)
        v.z += (Z_VOIE - v.z) * min(1.0, dt * 1.2)
        v.x += v.speed * dt
        v.yaw = 90.0 + (v.z - Z_VOIE) * 10
        v.lean = (v.z - Z_VOIE) * 5
        _placer()
        if v.x > ETAT['x_arret'] + 55 or v.x > 85:
            v.x, v.z = HORS
            _placer()
            p.corps.placer((v.x, 0, v.z), v.yaw)
            _cacher(True)
            ETAT['etape'] = 'off'


def _repartir():
    ETAT['etape'] = 'repart'
    ETAT['v'].pose_force = None
    G.son.jouer('klaxon_moby', (ETAT['p'].x, 1, ETAT['p'].z), .5, var=0)


def interactions(j):
    if ETAT['etape'] != 'attend':
        return []
    p = ETAT['p']
    d = math.hypot(j.x - p.x, j.z - p.z)
    if d < 2.3:
        return [(d - .5, "Récupérer l'enveloppe (%d s)" % max(0, ETAT['t']), recuperer)]
    return []


def recuperer():
    p = ETAT['p']
    j = G.joueur
    if ETAT['etape'] != 'attend':
        return
    ETAT['etape'] = 'remise'
    ETAT['remise_t'] = 0.0
    j.yaw = math.degrees(math.atan2(p.x - j.x, p.z - j.z))
    j.geste, j.gt, j.geste_dur = 'attrape', 0.0, .9
    env = ETAT.get('env_e')
    if env is None:
        import formes as F
        mb = F.MB()
        mb.box((0, 0, 0), (.16, .005, .11), '#e8dcc0')
        mb.box((0, .003, -.018), (.16, .0008, .07), '#d6c8a8')
        env = ETAT['env_e'] = Entity(shader=G.RD.MONDE)
        mb.node('enveloppe').reparent_to(env)
    env.enabled = True
    env.position = Vec3(*p.rig.main_d)
    ETAT['enveloppe'] = env


def objectif():
    """pour la flèche d'objectif : le livreur qui attend."""
    if ETAT['etape'] in ('arrive', 'attend'):
        p = ETAT['p']
        return ('Le livreur Téléscam · %d s' % max(0, ETAT['t']) if ETAT['etape'] == 'attend' else 'Le livreur arrive',
                p.x, p.z)
    return None
