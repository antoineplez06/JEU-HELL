# -*- coding: utf-8 -*-
"""
CAMÉRA : 3e et 1re personne, murs, secousses, ce qui est caché près de la caméra.
Sorti de nuit_en_ville.py en version 17. « G » est le module principal : G.joueur, G.PERSOS, G.JS...
"""
import sys
import os
import math
from types import SimpleNamespace
import random
from ursina import *
from panda3d.core import Filename, AntialiasAttrib, loadPrcFileData, TransparencyAttrib
import reglages as RG
import perf
import rendu as RD
import formes as F
import physique as Ph
import persos as PS
import decor as D
import ivresse as IVM
import boissons as BO
import numpy as np

G = sys.modules['__main__']


def secousse(k):
    if G.CFG['tremblements']:
        G.game['shake'] = max(G.game['shake'], k)


def _degagement_cam(o, back, d, marge=.32):
    """recule la caméra vers le perso tant que le plan proche de l'objectif frôle un mur (vue en biais) :
    sinon on voit à travers les bâtiments."""
    if d <= .45:
        return d
    e = marge + .05
    ex = (o.x, o.x + back.x * d)
    ey = (o.y, o.y + back.y * d)
    ez = (o.z, o.z + back.z * d)
    bx0, bx1 = min(ex) - e, max(ex) + e
    by0, by1 = min(ey) - e, max(ey) + e
    bz0, bz1 = min(ez) - e, max(ez) + e
    proches = []
    for b in G.CAM_BOXES:
        if b[6] == 'club' and G.JS['in_club'] or b[6] == 'pak' and G.JS['in_pak']:
            continue
        if b[3] < bx0 or b[0] > bx1 or b[4] < by0 or b[1] > by1 or b[5] < bz0 or b[2] > bz1:
            continue
        proches.append(b)
    if not proches:
        return d
    while d > .45:
        px, py, pz = o.x + back.x * d, o.y + back.y * d, o.z + back.z * d
        ok = True
        for b in proches:
            dx = max(b[0] - px, 0.0, px - b[3])
            dy = max(b[1] - py, 0.0, py - b[4])
            dz = max(b[2] - pz, 0.0, pz - b[5])
            if dx * dx + dy * dy + dz * dz < marge * marge:
                ok = False
                break
        if ok:
            return d
        d -= .12
    return .45


def _rayon_cam(o, back, dist):
    hit = dist
    for b in G.CAM_BOXES:
        if b[6] == 'club' and G.JS['in_club']:
            continue
        if b[6] == 'pak' and G.JS['in_pak']:
            continue
        t = G.ray_box(o, back, b)
        if t is not None and t < hit:
            hit = t
    return hit


def camera_fp(dt):
    """vue a la premiere personne : la camera est dans la tete du perso (la tete est cachee)."""
    cs = G.cam_state
    if not G.VUE['tete_cachee']:
        G.VUE['tete_cachee'] = True
        G.joueur.rig.tete.hide()
        camera.clip_plane_near = .05
    cs['pitch'] = min(max(cs['pitch'], -70), 75)
    pt = G.MONDE.X[G.joueur.corps.o + Ph.TETE]
    a = math.radians(cs['yaw'])
    tgt = Vec3(float(pt[0]) + math.sin(a) * .1, float(pt[1]) + .06, float(pt[2]) + math.cos(a) * .1)
    G.cam_pivot.position = lerp(G.cam_pivot.position, tgt, min(1, dt * 22))
    roll, dfov, dyaw = G.soiree.camera_ivre(G.game['t'])
    G.cam_pivot.rotation = (cs['pitch'], cs['yaw'] + dyaw, 0)
    sh = G.game['shake']
    camera.position = (random.uniform(-1, 1) * sh * .08, random.uniform(-1, 1) * sh * .08, 0) if sh > 0 else (0, 0, 0)
    G.game['shake'] = max(0.0, sh - dt * 2.5)
    camera.rotation_z = roll * 1.2
    camera.fov = G.CFG['fov'] + dfov
    # le corps regarde la ou on regarde
    if G.joueur.etat == 'ok' and not G.JS['sitting'] and G.objets.ETAT['monte'] is None and not G.JS['danse']:
        G.joueur.yaw = G.lerp_angle(G.joueur.yaw, cs['yaw'], min(1, dt * 14))
    RD.set_cam(camera.world_position)


def basculer_vue():
    G.CFG['premiere_personne'] = not G.CFG.get('premiere_personne', False)
    RG.sauver(G.CFG)
    G.UI.notif('Vue à la première personne' if G.CFG['premiere_personne'] else 'Vue à la troisième personne',
             color.hex('#7fd0ff'), 2)


def cacher_pres_camera():
    """tout ce qui passe a moins d'une petite distance de la camera disparait (sinon il traverse l'ecran)."""
    cp = camera.world_position
    cx, cy, cz = cp[0], cp[1], cp[2]

    def regle(cle, np_, x, y, z, r):
        d = math.sqrt((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2)
        cache = d < r
        if G._CACHES.get(cle, False) != cache:
            G._CACHES[cle] = cache
            if cache:
                np_.hide()
            else:
                np_.show()
    for o in G.objets.OBJS:
        regle(id(o), o.root, o.x, o.y + o.h * .5, o.z, o.r + o.h * .5 + .45)
    for v in G.objets.VELOS:
        if v is G.objets.ETAT['monte']:
            continue
        regle(id(v), v.root, v.x, v.y + .4, v.z, 1.1)
    for p in G.PERSOS:
        if p is G.joueur or not p.actif:
            continue
        np_ = getattr(p.rig, 'np', None)
        if np_ is not None and p.rig.visible:
            regle(id(p), np_, p.x, p.y + .8 * p.taille, p.z, .95 * p.taille)


DLG = dict(k=0.0, cote=None, avec=None, pos=None, vise=None)


def _tete(p):
    try:
        h = float(G.MONDE.X[p.corps.o + Ph.TETE][1])
    except Exception:
        h = 1.55 * getattr(p, 'taille', 1.0)
    return Vec3(p.x, h, p.z)


def camera_dialogue(dt):
    """V29 : pendant un dialogue, la caméra filme la conversation comme au cinéma : plan « par-dessus l'épaule »
    (celui qui parle prend les deux tiers de l'image, celui qui écoute est de dos au premier plan), et
    champ / contrechamp quand c'est notre perso qui parle. Elle reste toujours du même côté de la ligne qui relie
    les deux (règle des 180°) pour qu'ils ne semblent jamais échanger leurs places. Le visage est placé en haut de
    l'image, au-dessus de la fenêtre de dialogue. Renvoie vrai si elle s'en est occupée."""
    cs = G.cam_state
    p = G.dialogues.ETAT.get('avec')
    actif = G.UI.ouvert and getattr(G.UI, 'page', '') == 'dialogue' and p is not None and p.actif \
        and p.etat != 'ko' and G.joueur.etat == 'ok'
    if not actif:
        if DLG['k'] > 0.0 and DLG['pos'] is not None:
            # retour en douceur à la caméra de jeu, tournée comme le plan de dialogue (pas de saut)
            DLG['k'] = 0.0
            f = DLG['vise'] - DLG['pos']
            cs['yaw'] = math.degrees(math.atan2(f.x, f.z))
            cs['pitch'] = max(-10.0, min(35.0, math.degrees(math.atan2(-f.y, math.hypot(f.x, f.z))) + 8.0))
            camera.z = -1.2
        DLG.update(cote=None, avec=None)
        return False
    j = G.joueur
    if G.CFG.get('premiere_personne'):
        t = _tete(p)
        o = G.cam_pivot.world_position
        f = t - o
        cs['yaw'] = G.lerp_angle(cs['yaw'], math.degrees(math.atan2(f.x, f.z)), min(1, dt * 5))
        cs['pitch'] += (math.degrees(math.atan2(-f.y, math.hypot(f.x, f.z))) - cs['pitch']) * min(1, dt * 5)
        return False                               # la caméra 1re personne fait le reste
    a, b = _tete(j), _tete(p)
    d = Vec3(b.x - a.x, 0, b.z - a.z)
    L = max(.3, d.length())
    d = d / L
    droite = Vec3(d.z, 0, -d.x)                    # repère gauche de Ursina
    if DLG['avec'] is not p or DLG['cote'] is None:
        # côté de la ligne d'action : celui où est déjà la caméra (le moins de mouvement possible)
        o = G.cam_pivot.world_position + G.cam_pivot.back * -camera.z
        DLG['cote'] = 1.0 if (o - a).dot(droite) >= 0 else -1.0
        DLG['avec'] = p
        if DLG['pos'] is None or DLG['k'] <= 0.0:
            DLG['pos'] = Vec3(camera.world_position)
            DLG['vise'] = Vec3(camera.world_position + camera.forward * 3.0)
    sd = DLG['cote']
    joueur_parle = any(l.p is j and l.etat == 'parle' for l in G.parole.LIGNES)
    if joueur_parle:                               # contrechamp : par-dessus l'épaule du PNJ, on voit notre perso
        base, cible = b, a
        recul = -d
    else:
        base, cible = a, b
        recul = d
    pos = base - recul * (.95 + .15 * min(L, 3.0)) + droite * (sd * .52) + Vec3(0, .1, 0)
    vise = cible + Vec3(0, -.2, 0)
    # un mur entre la tête filmée et la caméra : on se rapproche
    f = pos - cible
    dist = f.length()
    if dist > .3:
        lib = _rayon_cam(cible, f / dist, dist)
        if lib < dist - .05:
            pos = cible + f / dist * max(.6, lib - .15)
    DLG['k'] = min(1.0, DLG['k'] + dt * 3.0)
    a_ = min(1.0, dt * 6.0)
    DLG['pos'] = DLG['pos'] + (pos - DLG['pos']) * a_
    DLG['vise'] = DLG['vise'] + (vise - DLG['vise']) * a_
    P_, V_ = DLG['pos'], DLG['vise']
    G.cam_pivot.position = P_
    dx, dy, dz = V_.x - P_.x, V_.y - P_.y, V_.z - P_.z
    G.cam_pivot.rotation = (math.degrees(math.atan2(-dy, math.hypot(dx, dz))), math.degrees(math.atan2(dx, dz)), 0)
    camera.position = (0, 0, 0)
    camera.rotation = (0, 0, 0)
    camera.fov = camera.fov + (46.0 - camera.fov) * min(1.0, dt * 4.0)
    RD.set_cam(camera.world_position)
    return True


def maj_camera(dt):
    cs = G.cam_state
    if G.CAM_TEST[0] is not None:
        pos, vise = G.CAM_TEST[0][:2]
        if len(G.CAM_TEST[0]) > 2:
            camera.fov = G.CAM_TEST[0][2]
        G.cam_pivot.position = Vec3(*pos)
        dx, dy, dz = vise[0] - pos[0], vise[1] - pos[1], vise[2] - pos[2]
        G.cam_pivot.rotation = (math.degrees(math.atan2(-dy, math.hypot(dx, dz))), math.degrees(math.atan2(dx, dz)), 0)
        camera.position = (0, 0, 0)
        camera.rotation = (0, 0, 0)
        return
    if G.appart.actif():
        G.appart.camera_appart(dt)
        return
    if G.roulage.actif():
        G.roulage.camera_roulage(dt)
        return
    if G.trace_coke.actif():
        G.trace_coke.camera_trace(dt)
        return
    if G.cle_coke.actif():
        G.cle_coke.camera_cle(dt)
        return
    if G.taz_jeu.actif():
        G.taz_jeu.camera_taz(dt)
        return
    if G.delires.camera(dt):
        return
    if G.game['started'] and camera_dialogue(dt):
        return
    if not G.game['started']:
        cs['orbit'] += dt * 6
        G.cam_pivot.position = lerp(G.cam_pivot.position, Vec3(1.0, 3.0, 2.0), min(1, dt * 2))
        G.cam_pivot.rotation = (16, cs['orbit'] + 160, 0)
        camera.z = lerp(camera.z, -34, min(1, dt * 2))
        camera.x = camera.y = 0
        camera.rotation_z = 0
        RD.set_cam(camera.world_position)
        return
    if mouse.locked and not G.UI.ouvert:
        mv = mouse.velocity
        sens = G.CFG['sensibilite']
        inv = -1 if G.CFG['inverser_y'] else 1
        cs['yaw'] += mv[0] * 200 * sens
        cs['pitch'] -= mv[1] * 150 * sens * inv
        moved = abs(mv[0]) + abs(mv[1])
        if moved > 1e-4:
            cs['idle'] = 0.0
            G.JS['cam_moved'] += moved * 200
    cs['idle'] += dt
    if G.CFG.get('premiere_personne'):
        camera_fp(dt)
        return
    if G.VUE['tete_cachee']:
        G.VUE['tete_cachee'] = False
        G.joueur.rig.tete.show()
        camera.clip_plane_near = .2
    if G.CFG['camera_auto'] and cs['idle'] > 1.4 and G.joueur.vit > 1.5 and G.joueur.etat == 'ok' and not G.JS['sitting']:
        cs['yaw'] = G.lerp_angle(cs['yaw'], G.joueur.yaw, dt * .9)
    # on peut lever / baisser la camera partout (meme dans la boite)
    cs['pitch'] = min(max(cs['pitch'], -35), 80)
    indoor = G.JS['in_club'] or G.JS['in_pak'] or G.JS.get('in_pharma')
    target_dist = min(cs['dist'], 9.0 if indoor else 18.0)
    # camera « par-dessus l'epaule » pendant une action avec les mains : on voit bien ce que fait le perso
    act = G.joueur.etat == 'ok' and G.joueur.geste in ('boire', 'culsec', 'fume', 'payer', 'attrape', 'telephone', 'lance')
    cs['epaule'] = cs.get('epaule', 0.0) + ((1.0 if act else 0.0) - cs.get('epaule', 0.0)) * min(1, dt * 3.5)
    target_dist *= 1 - .3 * cs['epaule']
    if G.joueur.etat == 'ko':
        pel = G.joueur.corps.point(Ph.BASSIN)
        tgt = Vec3(float(pel[0]), float(pel[1]) + .6, float(pel[2]))
    else:
        tgt = Vec3(G.joueur.x, 1.15 + G.joueur.y * .5, G.joueur.z)
    if cs['epaule'] > .01:
        tgt = tgt + G.cam_pivot.right * (.62 * cs['epaule']) + Vec3(0, .15 * cs['epaule'], 0)
    G.cam_pivot.position = lerp(G.cam_pivot.position, tgt, min(1, dt * 10))
    roll, dfov, dyaw = G.soiree.camera_ivre(G.game['t'])
    G.cam_pivot.rotation = (cs['pitch'], cs['yaw'] + dyaw, 0)
    o = G.cam_pivot.world_position
    back = -G.cam_pivot.forward
    right = G.cam_pivot.right
    up = G.cam_pivot.up
    hit = target_dist
    for off in (Vec3(0, 0, 0), right * .35, right * -.35, up * .3):
        hit = min(hit, _rayon_cam(o + off, back, target_dist))
    if back.y < -1e-4:
        hit = min(hit, (o.y - .35) / -back.y)
    if indoor and back.y > 1e-4:
        ceil = D.plafond_club(G.joueur.x, G.joueur.z) if G.JS['in_club'] else 5.0
        hit = min(hit, max(.5, (ceil - .45 - o.y) / back.y))
    want = -_degagement_cam(o, back, max(.45, hit - .4))
    camera.z = lerp(camera.z, want, min(1, dt * 10)) if want < camera.z else want
    sh = G.game['shake']
    if sh > 0:
        camera.x = random.uniform(-1, 1) * sh * .25
        camera.y = random.uniform(-1, 1) * sh * .25
        G.game['shake'] = max(0.0, sh - dt * 2.5)
    else:
        camera.x = camera.y = 0
    camera.rotation_z = roll
    camera.fov = camera.fov + (G.CFG['fov'] + dfov - camera.fov) * min(1.0, dt * 6.0)    # V29 : sans à-coup
    RD.set_cam(camera.world_position)
