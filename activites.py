# -*- coding: utf-8 -*-
"""
ACTIVITÉS DES PNJ (V14) : des petites scènes de rue qu'on comprend d'un coup d'œil, avec leurs objets et leurs
animations : le balayeur, le musicien de rue, le joggeur, le promeneur et son chien, la touriste qui photographie la
fontaine, le mec qui s'embrouille au téléphone, le couple qui se dispute, le pote qui vomit (et celui qui lui tient
la tête), la fille qui attend son VTC, le sans-abri qui fait la manche, le jongleur, le mec qui refait ses lacets,
le vendeur de roses... et Papi Lucien qui lit son journal.
Une étiquette discrète au-dessus de la tête dit ce que fait la personne que tu regardes (de près).
"""
import math
import random
from ursina import Entity, Vec3, color, Text, scene, camera, destroy

import formes as F

G = None
rng = random.Random(5150)
SCENES = []          # dict(id, membres, props, ...)
PAR_ID = {}
ET = dict(lab=None, cible=None, t=0.0)


def init(g):
    global G
    G = g


# ---------------------------------------------------------------------------------------------- modèles des objets
def _ent(mb, nom):
    e = Entity(shader=G.RD.MONDE)
    mb.node(nom).reparent_to(e)
    return e


def _m_balai():
    mb = F.MB()
    mb.cyl((0, 0, 0), .014, 1.35, '#c9a46a', seg=8)
    mb.rbox((0, -.02, 0), (.34, .05, .07), .015, '#2f7f5a')
    for k in range(9):
        mb.box((-.15 + k * .0375, -.085, 0), (.02, .09, .05), '#d9c36a')
    return _ent(mb, 'balai')


def _m_chariot():
    mb = F.MB()
    mb.rbox((0, .55, 0), (.55, .7, .55), .05, '#3f9f5a')
    mb.rbox((0, .92, 0), (.6, .05, .6), .03, '#2f7f4a')
    mb.cyl((0, .62, -.35), .015, .5, '#9a98a8', M=F.rot_z(90), seg=6)
    for s in (-1, 1):
        mb.cyl((s * .3, .12, .2), .12, .05, '#1c1c28', M=F.rot_z(90), seg=12)
    mb.rbox((0, .6, .28), (.3, .16, .01), .01, '#f4f2f8')
    return _ent(mb, 'chariot')


def _m_guitare():
    """déjà « tenue » : le manche part vers la gauche du musicien (-x), la table regarde devant (+z)."""
    mb = F.MB()
    mb.ell((0, 0, 0), (.25, .2, .045), '#b5733a', seg=16, rings=6)
    mb.ell((-.22, 0, 0), (.17, .15, .044), '#b5733a', seg=14, rings=6)
    mb.ell((-.12, 0, .043), (.055, .055, .004), '#2a1a10', seg=14, rings=3)
    mb.rbox((-.66, 0, .0), (.55, .05, .028), .008, '#4a2a18')
    mb.rbox((-.98, 0, 0), (.12, .07, .032), .01, '#3a2012')
    for k in range(6):
        mb.box((-.4, -.018 + k * .0072, .03), (.9, .0015, .002), '#e8e6f0')
    mb.rbox((.12, 0, .045), (.02, .09, .012), .004, '#2a1a10')
    return _ent(mb, 'guitare')


def _m_etui():
    mb = F.MB()
    mb.rbox((0, .04, 0), (.42, .08, 1.05), .05, '#1c1c24')
    mb.rbox((0, .06, 0), (.36, .02, .98), .03, '#8e2f4d')
    for k in range(7):
        mb.cyl((rng.uniform(-.13, .13), .075, rng.uniform(-.35, .35)), .012, .004, '#f2c94c', seg=10)
    return _ent(mb, 'etui')


def _m_chien(col):
    """un chien (corps, tête, oreilles, queue) + 4 pattes animées."""
    root = Entity()
    mb = F.MB()
    mb.ell((0, .36, 0), (.13, .13, .3), col, seg=14, rings=8)
    mb.ell((0, .42, .3), (.1, .1, .11), col, seg=12, rings=7)
    mb.ell((0, .38, .4), (.05, .045, .07), F.dark(col, .85), seg=10, rings=5)
    mb.ell((0, .4, .465), .02, '#1a1418', seg=8, rings=4)
    for s in (-1, 1):
        mb.ell((s * .07, .52, .27), (.03, .07, .02), F.dark(col, .7), seg=8, rings=4)
        mb.ell((s * .045, .45, .38), .013, '#1a1418', seg=6, rings=3)
    mb.torus((0, .38, .2), .085, .015, '#d9433b', M=F.rot_x(90), seg=12, sides=4)
    corps = _ent(mb, 'chien')
    corps.parent = root
    queue = F.MB()
    queue.capsule((0, 0, 0), (0, .12, -.16), .022, col, seg=6, rings=3)
    q = _ent(queue, 'queue')
    q.parent = root
    q.position = (0, .44, -.28)
    pattes = []
    for (x, z) in ((-.08, .2), (.08, .2), (-.08, -.2), (.08, -.2)):
        pm = F.MB()
        pm.capsule((0, 0, 0), (0, -.27, 0), .028, col, seg=6, rings=3)
        pm.ell((0, -.28, .015), (.03, .02, .04), F.dark(col, .8), seg=6, rings=3)
        e = _ent(pm, 'patte')
        e.parent = root
        e.position = (x, .3, z)
        pattes.append(e)
    root.pattes = pattes
    root.queue = q
    return root


def _m_laisse():
    mb = F.MB()
    mb.cyl((0, 0, 0), .006, 1.0, '#d9433b', M=F.rot_x(90), seg=5)
    return _ent(mb, 'laisse')


def _m_appareil():
    mb = F.MB()
    mb.rbox((0, 0, 0), (.14, .09, .06), .015, '#22222c')
    mb.cyl((0, 0, .03), .033, .06, '#3a3a46', M=F.rot_x(90), seg=12)
    mb.disc((0, 0, .061), .026, '#7fb0e6', 12, M=F.rot_x(90))
    mb.rbox((.045, .05, 0), (.03, .015, .03), .005, '#3a3a46')
    return _ent(mb, 'appareil')


def _m_flash():
    mb = F.MB()
    mb.disc((0, 0, 0), .5, '#ffffff', 16, M=F.rot_x(90))
    e = Entity(shader=G.RD.LUMINEUX)
    mb.node('flash').reparent_to(e)
    e.billboard = True
    e.enabled = False
    return e


def _m_balles():
    out = []
    for c in ('#ff5f8f', '#5fe9ff', '#ffd166'):
        mb = F.MB()
        mb.ell((0, 0, 0), .04, c, seg=10, rings=6)
        out.append(_ent(mb, 'balle'))
    return out


def _m_gobelet():
    mb = F.MB()
    mb.cyl((0, 0, 0), .04, .1, '#e8e2d0', seg=12, r2=.048)
    mb.cyl((0, .1, 0), .049, .01, '#c9c0a8', seg=12)
    for k in range(3):
        mb.cyl((rng.uniform(-.015, .015), .02 + k * .006, rng.uniform(-.015, .015)), .011, .003, '#f2c94c', seg=8)
    return _ent(mb, 'gobelet')


def _m_carton():
    mb = F.MB()
    mb.rbox((0, .01, 0), (.9, .02, 1.2), .01, '#b08a5a')
    mb.rbox((.3, .025, .2), (.25, .01, .18), .005, '#8a6a42')
    return _ent(mb, 'carton')


def _m_journal():
    mb = F.MB()
    for s in (-1, 1):
        mb.rbox((s * .1, 0, 0), (.2, .005, .28), .003, '#efece4', F.rot_z(s * 8))
        for k in range(6):
            mb.box((s * .1, .004, -.1 + k * .04), (.15, .001, .008), '#7a7884', F.rot_z(s * 8))
    return _ent(mb, 'journal')


def _m_roses():
    mb = F.MB()
    for k in range(7):
        a = k * 6.283 / 7
        x, z = math.cos(a) * .035, math.sin(a) * .035
        mb.capsule((0, -.25, 0), (x, .0, z), .005, '#3f7f3a', seg=4, rings=2)
        mb.ell((x, .02, z), (.025, .03, .025), '#d9233a', seg=8, rings=5)
    mb.cone((0, -.12, 0), .06, .18, '#e8e6f0', seg=10)
    return _ent(mb, 'roses')


def _m_flaque():
    mb = F.MB()
    mb.disc((0, .012, 0), .35, '#a8b45a', 18)
    mb.disc((.2, .013, .15), .15, '#b8c46a', 12)
    mb.disc((-.18, .013, -.1), .12, '#98a44a', 12)
    return _ent(mb, 'flaque')


def _m_telephone():
    mb = F.MB()
    mb.rbox((0, 0, 0), (.075, .15, .012), .012, '#16161c')
    return _ent(mb, 'tel')


# ---------------------------------------------------------------------------------------------- création
def _pnj(Perso, arch, x, z, yaw, prenom=None, look=None, **force):
    ind = G.gens.generer(rng, arch, **(dict(prenom=prenom) if prenom else {}), **(dict(look=look) if look else {}),
                         **force)
    p = Perso(ind['L'], x, z, yaw, role='scene', taille=ind['taille'])
    p.ind = ind
    p.talk_lines = None
    p.pose_act = None
    p.act_lab = ''
    return p


def creer(Perso):
    """appelé au démarrage, avant MONDE.finaliser() : les PNJ des scènes de rue."""
    def ajoute(sid, membres, **kw):
        sc = dict(id=sid, m=membres, t=0.0, etape=0, cd=rng.uniform(2, 6), **kw)
        for i, p in enumerate(membres):
            p.scene = sc
            p.scene_i = i
        SCENES.append(sc)
        PAR_ID[sid] = sc
        return sc

    p = _pnj(Perso, 'sportif', 11.0, -28.0, 0, 'Mourad', look=dict(tenue='uniforme', haut='#ff8a2a', bas='#2a3a5a',
                                                                    coiffure='casquette', casquette_col='#ff8a2a'))
    ajoute('balayeur', [p], chemin=[(11.0, -28.0), (11.0, 33.0)], i=1)
    p = _pnj(Perso, 'hipster', 10.7, 18.6, -90, 'Bastien')
    ajoute('musicien', [p])
    p = _pnj(Perso, 'sportif', 15.4, -4.6, 90, 'Sabrina', look=dict(tenue='jogging', haut='#3fd0ff', second='#f4f2f8',
                                                                    acc=['bandana']))
    ajoute('joggeur', [p], chemin=[(15.4, -4.6), (31.3, -4.6), (31.3, -31.5), (15.4, -31.5)], i=1)
    p = _pnj(Perso, 'mamie', -30.0, 41.7, 90, 'Huguette')
    ajoute('chien', [p], chemin=[(-38.0, 41.7), (38.0, 41.7)], i=1)
    p = _pnj(Perso, 'touriste', 23.0, -20.6, 0, 'Yuki')
    ajoute('touriste', [p], places=[(23.0, -20.6), (26.2, -18.6), (20.2, -14.6), (25.4, -14.2)], i=0)
    p = _pnj(Perso, 'cadre', -31.0, 54.8, 90, 'Thibault')
    ajoute('telephone', [p], chemin=[(-34.0, 54.8), (-28.0, 54.8)], i=1)
    a = _pnj(Perso, 'etudiant', 1.5, 37.2, 55, 'Inès')
    b = _pnj(Perso, 'teufeur', 2.6, 37.9, 235, 'Kevin')
    ajoute('dispute', [a, b])
    a = _pnj(Perso, 'teufeur', 17.0, 42.7, 0, 'Jordan')
    b = _pnj(Perso, 'etudiant', 16.3, 42.0, 45, 'Maxime')
    ajoute('vomi', [a, b])
    p = _pnj(Perso, 'influenceur', -16.0, 42.4, 0, 'Clara')
    ajoute('vtc', [p])
    p = _pnj(Perso, 'vieux_beau', -11.45, -9.0, 90, 'Gérard', look=dict(tenue='manteau', haut='#5a5a4a', bas='#3a3a32',
                                                                       coiffure='bonnet', acc=['moustache']))
    ajoute('manche', [p])
    p = _pnj(Perso, 'punk', 26.8, -13.8, -120, 'Lou')
    ajoute('jongleur', [p])
    p = _pnj(Perso, 'skateur', -6.0, -2.0, 90, 'Nathan')
    ajoute('lacets', [p], chemin=[(-6.0, -2.0), (7.0, -2.0)], i=1)
    p = _pnj(Perso, 'vieux_beau', -9.0, 31.0, 90, 'Raju', look=dict(tenue='manteau', haut='#3a3a46', bas='#2a2a32'))
    ajoute('roses', [p], home=(-9.0, 31.0))


def creer_objets():
    """après la création du monde : les objets des scènes."""
    for sc in SCENES:
        sid = sc['id']
        if sid == 'balayeur':
            sc['balai'] = _m_balai()
            sc['chariot'] = _m_chariot()
        elif sid == 'musicien':
            sc['guitare'] = _m_guitare()
            sc['etui'] = _m_etui()
            p = sc['m'][0]
            a = math.radians(p.yaw)
            sc['etui'].position = (p.x + math.sin(a) * .9, 0, p.z + math.cos(a) * .9)
            sc['etui'].rotation_y = p.yaw + 90
        elif sid == 'chien':
            sc['chien'] = _m_chien(rng.choice(['#c98a4a', '#efe3c8', '#3a3030']))
            sc['laisse'] = _m_laisse()
            sc['cx'], sc['cz'], sc['cyaw'] = sc['m'][0].x - 1.0, sc['m'][0].z, 90.0
        elif sid == 'touriste':
            sc['appareil'] = _m_appareil()
            sc['flash'] = _m_flash()
        elif sid == 'telephone':
            sc['tel'] = _m_telephone()
        elif sid == 'vomi':
            sc['flaque'] = _m_flaque()
            p = sc['m'][0]
            sc['flaque'].position = (p.x, 0, p.z + .75)
        elif sid == 'vtc':
            sc['tel'] = _m_telephone()
        elif sid == 'manche':
            sc['gobelet'] = _m_gobelet()
            sc['carton'] = _m_carton()
            p = sc['m'][0]
            sc['carton'].position = (p.x + .2, 0, p.z)
            sc['carton'].rotation_y = 90
        elif sid == 'jongleur':
            sc['balles'] = _m_balles()
        elif sid == 'roses':
            sc['roses'] = _m_roses()
    sc = dict(id='papi', m=[], t=0.0)
    sc['journal'] = _m_journal()
    PAR_ID['papi'] = sc


# ---------------------------------------------------------------------------------------------- cerveaux
def _suivre_chemin(p, sc, v, dt):
    ch = sc['chemin']
    tx, tz = ch[sc['i']]
    if p.aller_vers(tx, tz, v, dt):
        sc['i'] = (sc['i'] + 1) % len(ch)
        return True
    return False


def _dire(p, lignes, d=2.6, proba=1.0, rayon=18.0):
    j = G.joueur
    if not p.bul and rng.random() < proba and math.hypot(j.x - p.x, j.z - p.z) < rayon:
        p.dire(rng.choice(lignes), d)


def ia(p, dt):
    sc = getattr(p, 'scene', None)
    if sc is None:
        return
    sid = sc['id']
    j = G.joueur
    if p.scene_i == 0:
        sc['t'] += dt
        sc['cd'] -= dt
    if sc.get('mod') is not None:                  # V31 : les scènes d'un autre module (pharmacie.py)
        sc['mod'].ia(p, sc, dt)
        return
    if sid == 'balayeur':
        p.act_lab = 'Balaie le trottoir'
        if sc.get('pause', 0) > 0:
            sc['pause'] -= dt
            p.vit = 0.0
            p.pose_act = 'delire:balayer'
        else:
            p.pose_act = 'delire:balayer' if int(sc['t'] / 4) % 3 else None
            v = .45 if p.pose_act else 1.1
            if _suivre_chemin(p, sc, v, dt):
                sc['pause'] = rng.uniform(3, 6)
        if sc['cd'] <= 0:
            sc['cd'] = rng.uniform(14, 24)
            _dire(p, ["Encore des mégots...", "Les gens jettent tout par terre, franchement.",
                      "Pousse-toi, je balaie.", "Toutes les nuits la même chose."], proba=.6)
    elif sid == 'musicien':
        p.act_lab = 'Joue de la guitare pour quelques pièces'
        p.pose_act = 'delire:guitare'
        p.vit = 0.0
        if sc['cd'] <= 0:
            sc['cd'] = rng.uniform(9, 16)
            _dire(p, ["♪ Wonderwaaaall... ♪", "♪ La la la, la nuit est belle ♪", "Une petite pièce, l'ami ?",
                      "♪ Hey, hey, ho ♪"], proba=.8)
            G.son_bulle(Vec3(p.x, 1.9, p.z), '♪', '#ffd166')
    elif sid == 'joggeur':
        p.act_lab = 'Fait son jogging (à 3 h du mat\')'
        p.pose_act = None
        p.course = 1.0
        _suivre_chemin(p, sc, 4.2, dt)
        if sc['cd'] <= 0:
            sc['cd'] = rng.uniform(15, 28)
            _dire(p, ["*souffle* Encore... un tour...", "Pardon ! Je passe !", "5 km, ça va, ça va."], proba=.5,
                  rayon=10)
    elif sid == 'chien':
        p.act_lab = 'Promène son chien'
        if sc.get('arret', 0) > 0:
            sc['arret'] -= dt
            p.vit = 0.0
            p.vx = p.vz = 0.0
        elif _suivre_chemin(p, sc, .9, dt):
            sc['arret'] = rng.uniform(4, 8)
        if sc['cd'] <= 0:
            sc['cd'] = rng.uniform(10, 18)
            sc['arret'] = rng.uniform(3, 5)
            sc['renifle'] = 3.0
            _dire(p, ["Allez Pupuce, fais ta crotte.", "Pupuce ! Laisse ça !", "On rentre bientôt, ma chérie."],
                  proba=.6)
    elif sid == 'touriste':
        p.act_lab = 'Prend la fontaine en photo'
        pl = sc['places'][sc['i']]
        if math.hypot(pl[0] - p.x, pl[1] - p.z) > .3:
            p.pose_act = None
            p.aller_vers(pl[0], pl[1], 1.0, dt)
        else:
            p.vit = 0.0
            p.yaw = G.lerp_angle(p.yaw, math.degrees(math.atan2(23.0 - p.x, -17.0 - p.z)), dt * 3)
            p.pose_act = 'delire:photo'
            if sc['cd'] <= 0:
                sc['cd'] = rng.uniform(2.5, 4.5)
                sc['flash_t'] = .12
                sc['n'] = sc.get('n', 0) + 1
                if sc['n'] % 4 == 0:
                    sc['i'] = (sc['i'] + 1) % len(sc['places'])
                if math.hypot(j.x - p.x, j.z - p.z) < 6 and rng.random() < .3 and not p.bul and not G.minijeu():
                    p.dire(rng.choice(["Excuse me... euh... photo ? S'il vous plaît ?", "Sugoi... la fontaine !",
                                       "Vous pouvez me prendre en photo ?"]), 3.0)
                    sc['demande'] = 12.0
        sc['demande'] = max(0.0, sc.get('demande', 0.0) - dt)
    elif sid == 'telephone':
        p.act_lab = 'S\'embrouille au téléphone'
        p.geste_force = 'telephone_g'
        _suivre_chemin(p, sc, 1.3, dt)
        if sc['cd'] <= 0:
            sc['cd'] = rng.uniform(4, 8)
            _dire(p, ["MAIS T'ES SÉRIEUSE LÀ ?!", "Non. Non. NON. Écoute-moi.", "J'étais au bar, je te jure !",
                      "C'est pas ce que tu crois !", "Allô ? Allô ?! Elle a raccroché..."], 2.8, .9, 25)
    elif sid == 'dispute':
        a, b = sc['m']
        p.vit = 0.0
        autre = b if p is a else a
        p.act_lab = 'Un couple qui se dispute'
        p.yaw = G.lerp_angle(p.yaw, math.degrees(math.atan2(autre.x - p.x, autre.z - p.z)), dt * 3)
        if p.scene_i == 0 and sc['cd'] <= 0:
            sc['cd'] = rng.uniform(3, 5.5)
            parle = a if sc['etape'] % 2 == 0 else b
            ecoute = b if parle is a else a
            sc['etape'] += 1
            lignes = (["T'as encore regardé cette fille !", "Tu me saoules, Kevin !", "On rentre. MAINTENANT.",
                       "C'est toujours pareil avec toi !"] if parle is a else
                      ["Mais j'ai rien fait !", "Calme-toi, bébé...", "C'est toi qui as commencé !",
                       "Je regardais le DJ, je te jure !"])
            _dire(parle, lignes, 2.6, 1.0, 22)
            parle.geste, parle.gt, parle.geste_dur = rng.choice(['montre', 'parle', 'hausse']), 0.0, 2.0
            ecoute.geste, ecoute.gt, ecoute.geste_dur = rng.choice(['bras_croises', 'hausse', 'gratte']), 0.0, 2.0
    elif sid == 'vomi':
        a, b = sc['m']
        p.vit = 0.0
        if p is a:
            p.act_lab = 'Vomit dans le caniveau'
            p.pose_act = 'vomi'
            if sc['cd'] <= 0:
                sc['cd'] = rng.uniform(6, 11)
                _dire(a, ["BLEUAAARGH", "*bruits atroces*", "J'ai plus jamais bu... plus jamais..."], 2.2, .9)
                G.son_bulle(Vec3(a.x, .8, a.z + .5), 'BLEUARGH', '#a8c46a')
        else:
            p.act_lab = 'Tient la tête de son pote'
            p.pose_act = 'delire:tapoter'
            p.yaw = G.lerp_angle(p.yaw, math.degrees(math.atan2(a.x - p.x, a.z - p.z)), dt * 3)
            if sc['cd'] > 0 and int(sc['t'] * 10) % 97 == 0:
                _dire(b, ["Ça va aller, frérot...", "Respire, respire.", "Je t'avais dit pas la tequila..."], 2.4, .5)
    elif sid == 'vtc':
        p.vit = 0.0
        p.act_lab = 'Attend son VTC'
        voit = any(abs(c.cx - p.x) < 12 and c.dir == 1 and c.speed > 3 for c in G.CARS)
        if voit:
            p.pose_act = 'delire:taxi'
            p.geste_force = None
            if sc['cd'] <= 0:
                sc['cd'] = rng.uniform(6, 10)
                _dire(p, ["C'est vous, Mohamed ? Non ?", "HÉ ! ICI ! Ah non...", "Il est où mon chauffeur ?!"],
                      2.4, .8)
        else:
            p.pose_act = None
            p.geste_force = 'mobile'
    elif sid == 'manche':
        p.vit = 0.0
        p.act_lab = 'Fait la manche'
        p.pose_act = 'delire:mendier'
        if sc['cd'] <= 0 and math.hypot(j.x - p.x, j.z - p.z) < 6:
            sc['cd'] = rng.uniform(12, 20)
            _dire(p, ["Une petite pièce, s'il vous plaît ?", "Bonne soirée quand même, jeune homme.",
                      "Même un ticket resto, hein."], 2.6, .8)
    elif sid == 'jongleur':
        p.vit = 0.0
        p.act_lab = 'Jongle avec trois balles'
        p.pose_act = 'delire:jongler'
        if sc['cd'] <= 0:
            sc['cd'] = rng.uniform(8, 15)
            if rng.random() < .25:
                sc['chute'] = 1.6
                _dire(p, ["Oups.", "Raaah !", "Bon. On recommence."], 1.8)
    elif sid == 'lacets':
        p.act_lab = 'Refait ses lacets'
        if sc.get('lace', 0) > 0:
            sc['lace'] -= dt
            p.vit = 0.0
            p.vx = p.vz = 0.0
            p.pose_act = 'delire:lacets'
            if sc['lace'] <= 0 and rng.random() < .4:
                _dire(p, ["Mais pourquoi ils se défont tout le temps ?!", "Double nœud, cette fois."], 2.2, 1.0, 12)
        else:
            p.pose_act = None
            p.act_lab = 'Se promène'
            if _suivre_chemin(p, sc, 1.2, dt) or sc['cd'] <= 0:
                sc['cd'] = rng.uniform(10, 18)
                sc['lace'] = rng.uniform(4, 6)
    elif sid == 'roses':
        p.act_lab = 'Vend des roses'
        p.pose_act = 'delire:vendre'
        hx, hz = sc['home']
        d = math.hypot(j.x - p.x, j.z - p.z)
        sc['refus'] = max(0.0, sc.get('refus', 0.0) - dt)
        if d < 9 and sc['refus'] <= 0 and math.hypot(j.x - hx, j.z - hz) < 12 and not G.JS.get('in_club') \
                and not G.minijeu():
            if d > 1.4:
                p.aller_vers(j.x, j.z, 1.3, dt)
                p.pose_act = None if p.vit > .3 else 'delire:vendre'
            else:
                p.vit = 0.0
                p.yaw = G.lerp_angle(p.yaw, math.degrees(math.atan2(j.x - p.x, j.z - p.z)), dt * 4)
                if sc['cd'] <= 0:
                    sc['cd'] = rng.uniform(5, 8)
                    _dire(p, ["Une rose ? Pour la demoiselle ?", "Trois euros la rose, mon ami !",
                              "Une rose pour l'amour, chef ?"], 2.6)
        elif math.hypot(hx - p.x, hz - p.z) > .4:
            p.aller_vers(hx, hz, 1.1, dt)
            p.pose_act = None
        else:
            p.vit = 0.0


# ---------------------------------------------------------------------------------------------- objets (chaque image)
def _fwd(p):
    a = math.radians(p.yaw)
    return math.sin(a), math.cos(a)


def maj(dt):
    j = G.joueur
    for sc in SCENES:
        p = sc['m'][0]
        if abs(p.x - j.x) + abs(p.z - j.z) > 45 or getattr(p, 'rig_cache', False):
            continue                                       # loin ou hors de l'écran : les objets attendent
        sid = sc['id']
        fx, fz = _fwd(p)
        rx, rz = fz, -fx
        if sid == 'balayeur':
            sw = math.sin(p.t * 2.2 + p.graine) if p.pose_act else 0.0
            b = sc['balai']
            md = p.rig.main_d
            if p.pose_act:
                bx, bz = p.x + fx * (.62 + sw * .14) + rx * .08, p.z + fz * (.62 + sw * .14) + rz * .08
                b.position = (bx, .1, bz)
                b.look_at(Vec3(md[0], md[1], md[2]) + Vec3(0, .25, 0), axis=Vec3.up)
            else:
                b.position = (md[0], md[1] - .55, md[2])
                b.rotation = (8, p.yaw, 0)
            ch = sc['chariot']
            cx, cz = p.x - fx * 1.1 + rx * .3, p.z - fz * 1.1 + rz * .3
            ch.position = (cx, 0, cz)
            ch.rotation_y = p.yaw
        elif sid == 'musicien':
            g = sc['guitare']
            g.position = (p.x + fx * .22 + rx * .14, .98, p.z + fz * .22 + rz * .14)
            g.rotation = (0, p.yaw, 10)
        elif sid == 'chien':
            ch = sc['chien']
            md = p.rig.main_d
            # le chien suit au bout de la laisse, en reniflant
            tx, tz = p.x + fx * 1.2 + rx * .5, p.z + fz * 1.2 + rz * .5
            if sc.get('renifle', 0) > 0:
                sc['renifle'] -= dt
            dx, dz = tx - sc['cx'], tz - sc['cz']
            d = math.hypot(dx, dz)
            v = 0.0
            if d > .25:
                v = min(d * 1.8, 2.5)
                sc['cx'] += dx / d * v * dt
                sc['cz'] += dz / d * v * dt
                sc['cyaw'] = G.lerp_angle(sc['cyaw'], math.degrees(math.atan2(dx, dz)), dt * 6)
            dj = math.hypot(j.x - sc['cx'], j.z - sc['cz'])
            if dj < 2.5 and sc.get('aboie', 0) <= 0:
                sc['aboie'] = rng.uniform(4, 7)
                G.son_bulle(Vec3(sc['cx'], .9, sc['cz']), rng.choice(['WOUF !', 'Wouf wouf !', 'Grrr...']), '#ffd166')
                sc['cyaw'] = math.degrees(math.atan2(j.x - sc['cx'], j.z - sc['cz']))
            sc['aboie'] = sc.get('aboie', 0) - dt
            ch.position = (sc['cx'], 0, sc['cz'])
            ch.rotation_y = sc['cyaw']
            ph = p.t * (9 if v > .2 else 0)
            for k, e in enumerate(ch.pattes):
                e.rotation_x = math.sin(ph + (0 if k in (0, 3) else math.pi)) * 28 * min(1.0, v)
            ch.queue.rotation_y = math.sin(p.t * 12) * 30
            ch.rotation_x = 10 if sc.get('renifle', 0) > 0 else 0
            la = sc['laisse']
            a = Vec3(md[0], md[1], md[2])
            bb = Vec3(sc['cx'] + math.sin(math.radians(sc['cyaw'])) * .2, .4,
                      sc['cz'] + math.cos(math.radians(sc['cyaw'])) * .2)
            la.position = a
            la.look_at(bb)
            la.scale_z = max(.1, (bb - a).length())
        elif sid == 'touriste':
            ap = sc['appareil']
            ap.enabled = p.pose_act == 'delire:photo'
            mn = p.rig.mains
            ap.position = (mn[0] + fx * .03, mn[1] + .01, mn[2] + fz * .03)
            ap.rotation_y = p.yaw
            fl = sc['flash']
            if sc.get('flash_t', 0) > 0:
                sc['flash_t'] -= dt
                fl.enabled = True
                fl.position = (mn[0] + fx * .1, mn[1] + .03, mn[2] + fz * .1)
                fl.scale = .3 + (.12 - sc['flash_t']) * 6
            else:
                fl.enabled = False
        elif sid in ('telephone', 'vtc'):
            t = sc['tel']
            if sid == 'telephone':
                t.enabled = False            # gens.objet_main s'en charge
                if getattr(p, '_tel_ok', False) is False:
                    G.gens.objet_main(p, 'telephone')
                    p._tel_ok = True
            else:
                t.enabled = p.geste_force == 'mobile'
                mn = p.rig.mains
                t.position = (mn[0] + fx * .02, mn[1] + .02, mn[2] + fz * .02)
                t.rotation = (-50, p.yaw, 0)
        elif sid == 'manche':
            gb = sc['gobelet']
            md = p.rig.main_d
            gb.position = (md[0], md[1] - .04, md[2])
        elif sid == 'jongleur':
            mn = p.rig.mains
            ch = sc.get('chute', 0)
            if ch > 0:
                sc['chute'] = ch - dt
            for k, bl in enumerate(sc['balles']):
                if ch > 0:
                    ph = k * 2.1
                    bl.position = (p.x + fx * (.5 + k * .2) + rx * (k - 1) * .3, .04, p.z + fz * (.5 + k * .2) + rz * (k - 1) * .3)
                    continue
                u = (p.t * 2.0 + k / 3.0) % 1.0
                side = 1 if int(p.t * 2.0 + k / 3.0) % 2 else -1
                lx = side * (.16 - .32 * u)
                hy = .95 + 4 * .32 * u * (1 - u) + .05
                bl.position = (p.x + fx * .32 + rx * lx, hy, p.z + fz * .32 + rz * lx)
        elif sid == 'roses':
            r_ = sc['roses']
            md = p.rig.main_d
            r_.position = (md[0], md[1] + .12, md[2])
            r_.rotation = (-25, p.yaw, 0)
    # Papi Lucien et son journal
    sc = PAR_ID.get('papi')
    papi = G.papi if hasattr(G, 'papi') else None
    if sc is not None and papi is not None:
        papi.geste_force = 'mobile' if papi.etat == 'ok' and papi.assis else None
        papi.act_lab = 'Lit son journal (depuis 1974)'
        jn = sc['journal']
        jn.enabled = papi.geste_force == 'mobile'
        mn = papi.rig.mains
        fx, fz = _fwd(papi)
        jn.position = (mn[0] + fx * .03, mn[1] + .1, mn[2] + fz * .03)
        jn.rotation = (-62, papi.yaw, 0)
    etiquette(dt)


# ---------------------------------------------------------------------------------------------- interactions
def interactions(j):
    out = []
    for sc in SCENES:
        sid = sc['id']
        p = sc['m'][0]
        d = math.hypot(j.x - p.x, j.z - p.z)
        if d > 2.2 or p.etat != 'ok':
            continue
        if sid == 'musicien':
            out.append((d - .3, 'Donner 1 € au musicien', lambda sc=sc: _donner(sc, 1.0)))
        elif sid == 'manche':
            out.append((d - .3, 'Donner 1 € à Gérard', lambda sc=sc: _donner(sc, 1.0)))
        elif sid == 'touriste' and sc.get('demande', 0) > 0:
            out.append((d - .4, 'Prendre la touriste en photo', lambda sc=sc: _photo(sc)))
        elif sid == 'roses':
            out.append((d - .3, 'Acheter une rose (3 €)', lambda sc=sc: _rose(sc, True)))
            out.append((d - .2, 'Non merci (pas de rose)', lambda sc=sc: _rose(sc, False)))
    return out


def _donner(sc, s):
    mg = G.magasin
    p = sc['m'][0]
    if mg.ETAT['argent'] + 1e-6 < s:
        p.dire("T'inquiète, garde-les.", 2.0)
        return
    mg.payer_argent(s)
    p.ind['relation'] = p.ind.get('relation', 0) + 1
    G.son_bulle(Vec3(p.x, 1.2, p.z), '-1 €', '#ffd166')
    if sc['id'] == 'musicien':
        p.dire(rng.choice(["Merci l'ami ! Celle-là, elle est pour toi !", "Merci ! ♪ Une chanson pour toi ♪",
                           "T'es un vrai, toi."]), 2.8, '#7fffb0')
    else:
        p.dire(rng.choice(["Merci, que Dieu te garde.", "Merci jeune homme, t'es bien élevé.",
                           "Ah, ça fait plaisir. Bonne nuit à toi."]), 2.8, '#7fffb0')
    G.combat.madness(5, 'Donner une pièce')


def _photo(sc):
    p = sc['m'][0]
    sc['demande'] = 0.0
    p.dire(rng.choice(["Arigatō ! Merci beaucoup !", "Thank you ! Très jolie photo !", "Oh ! C'est parfait !"]), 2.6,
           '#7fffb0')
    p.ind['relation'] = p.ind.get('relation', 0) + 2
    p.geste, p.gt, p.geste_dur = 'rire', 0.0, 1.5
    G.son_bulle(Vec3(p.x, 1.6, p.z), '*clic*', '#ffffff')
    G.combat.madness(8, 'Photographe d\'un soir')


def _rose(sc, achat):
    p = sc['m'][0]
    mg = G.magasin
    if achat:
        if mg.ETAT['argent'] + 1e-6 < 3:
            p.dire("Pas d'argent, pas de rose, mon ami.", 2.2)
            return
        mg.payer_argent(3.0)
        p.dire(rng.choice(["Merci chef ! L'amour te le rendra !", "Bonne soirée, chef !"]), 2.4, '#7fffb0')
        G.UI.notif("Tu as acheté une rose. Elle ne sert à rien, mais elle est belle.", color.hex('#ff9ab0'), 3)
        G.combat.madness(6, 'Acheter une rose à 3 h du matin')
    else:
        p.dire(rng.choice(["Pas grave, chef.", "Tu reviendras !", "La prochaine fois, hein ?"]), 2.0)
    sc['refus'] = 60.0


# ---------------------------------------------------------------------------------------------- étiquette
LAB_GROUPE = {'boit': 'Boit un verre avec ses potes', 'fume': 'Fume une clope', 'danse': 'Danse sur la musique',
              'tel': 'Regarde son téléphone', 'rire': 'Rigole avec ses potes', 'parle': 'Discute avec ses potes'}


def activite_de(p):
    lab = getattr(p, 'act_lab', '')
    if lab and p.role == 'scene':
        return lab
    if p is getattr(G, 'papi', None):
        return getattr(p, 'act_lab', '') or 'Assis sur le banc'
    if getattr(p, 'marl', False):
        ph = G.club.MARL['phase']
        if G.club.MARL['debout_t'] > 0:
            return 'Trinque debout avec sa 6 L'
        return 'Boit au goulot de sa 6 L de Grey Gouse' if ph in ('prend', 'boit', 'pose') else \
            'Picole sa 6 L au carré VIP'
    r = p.role
    if p.etat != 'ok':
        return 'Est par terre' if p.etat == 'ko' else 'Se relève'
    if G.combat.en_bagarre(p):
        return 'Se bat !'
    if r == 'groupe':
        return LAB_GROUPE.get(getattr(p, 'act', ''), 'Traîne avec ses potes')
    if r == 'passant':
        if p.geste in ('mobile', 'telephone_g', 'selfie_g') or p.geste_force in ('mobile',):
            return 'Marche en regardant son téléphone'
        return 'Rentre chez lui' if p.vit > .3 else 'Fait une pause'
    return {'file': 'Fait la queue pour la boîte', 'danseur': 'Danse', 'videur': 'Filtre l\'entrée de la boîte',
            'dj': 'Mixe', 'barman': 'Sert des verres', 'flic': 'Patrouille', 'gerant': 'Tient la caisse',
            'assis': 'Assis sur le banc', 'idle': 'Attend quelqu\'un', 'rider': 'Fait du skate'}.get(r, '')


def etiquette(dt):
    """une seule étiquette : la personne la plus au centre de l'écran, à moins de 8 m."""
    ET['t'] -= dt
    if ET['t'] > 0 and ET['cible'] is not None:
        _poser_lab(ET['cible'])
        return
    ET['t'] = .25
    j = G.joueur
    cp = camera.world_position
    cf = camera.forward
    best, bs = None, .965
    if not G.UI.ouvert and G.game.get('started') and not G.CFG.get('cacher_etiquettes'):
        for p in G.NPCS:
            if not p.actif or not p.rig.visible or getattr(p, 'rig_cache', False):
                continue
            dx, dy, dz = p.x - cp[0], 1.4 - cp[1], p.z - cp[2]
            d = math.sqrt(dx * dx + dy * dy + dz * dz)
            if d > 9.0 or d < .8 or math.hypot(p.x - j.x, p.z - j.z) > 8.0:
                continue
            s = (dx * cf[0] + dy * cf[1] + dz * cf[2]) / d
            if s > bs:
                best, bs = p, s
    if best is not None and not activite_de(best):
        best = None
    ET['cible'] = best
    if best is None:
        if ET['lab'] is not None:
            ET['lab'].enabled = False
        return
    if ET['lab'] is None:
        ET['lab'] = Text(parent=scene, text='', billboard=True, origin=(0, 0), scale=6, color=color.hex('#d8d2ff'),
                         always_on_top=True)
    lab = ET['lab']
    txt = activite_de(best)
    if lab.text != txt:
        lab.text = txt
        try:
            if lab.background_entity is not None:
                destroy(lab.background_entity)
        except Exception:
            pass
        G.fond_bulle(lab, pad=(.035, .02), col=color.rgba(.12, .1, .2, .7))
    lab.enabled = True
    _poser_lab(best)


def _poser_lab(p):
    lab = ET['lab']
    if lab is None or not lab.enabled:
        return
    yb = 2.25 * p.taille + (.32 if p.bul else 0.0)
    lab.position = (p.x, yb, p.z)
    G.taille_bulle(lab, 6)
