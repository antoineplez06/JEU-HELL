# -*- coding: utf-8 -*-
"""
BOUCLE DE JEU : ce qui se passe à chaque image (joueur, zones, PNJ, physique...) et les touches.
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


def maj_joueur(dt):
    if G.appart.actif() or G.roulage.actif() or G.trace_coke.actif() or G.cle_coke.actif() or G.taz_jeu.actif():
        return
    if G.delires.actif():
        G.delires.maj_joueur(dt)
        maj_zones(G.joueur, dt)
        return
    _maj_joueur(dt)


def _maj_joueur(dt):
    j = G.joueur
    G.JS['shout_cd'] -= dt
    G.JS['trebuche_cd'] -= dt
    f = G.soiree.fx()
    if G.soiree.ETAT['coma']:
        j.vit = 0.0
        return
    j.reste_mou = (G.tient('tomber') and G.game['started'] and not G.UI.ouvert) or G.soiree.ETAT['coma']
    if j.etat == 'ok' and j.reste_mou and not G.JS['sitting']:
        j.ko(.3, None)
    if j.etat != 'ok':
        j.vit = 0.0
        return
    if G.JS['sitting']:
        j.vit = 0.0
        if any(G.tient(a) for a in ('avancer', 'reculer', 'gauche', 'droite')) or held_keys['up arrow'] or \
                held_keys['down arrow']:
            G.stand_up()
        return
    active = G.game['started'] and not G.UI.ouvert and not G.JS['arrete'] and G.soiree.ETAT['vomi_t'] <= 0 \
        and G.soiree.ETAT['dodo'] <= 0 and G.soiree.ETAT['pisse_t'] <= 0 and G.combat.PV['assomme'] <= 0
    mz = mx = 0
    if active:
        mz = (G.tient('avancer') or held_keys['up arrow']) - (G.tient('reculer') or held_keys['down arrow'])
        mx = (G.tient('droite') or held_keys['right arrow']) - (G.tient('gauche') or held_keys['left arrow'])
    if G.objets.ETAT['monte'] is not None:
        run = (G.JS['run_toggle'] if G.CFG['courir_bascule'] else G.tient('courir')) and active
        saut = G.JS['saut_velo'] and active
        G.JS['saut_velo'] = False
        G.objets.conduire(dt, mz, mx, run, saut, active)
        maj_zones(j, dt)
        return
    if G.JS['danse']:
        if mz or mx or not active:
            G.JS['danse'] = False
        else:
            G.JS['danse_t'] += dt
            j.vx = j.vz = 0.0
            j.vit = 0.0
            if G.JS['danse_t'] > 1.0:
                G.JS['danse_t'] = 0.0
                G.combat.madness(int((3 if G.soiree.IV.etat < 4 else 6) * (1 + (.15 * G.competences.rang('danseur') + .6)
                                                                         * (G.taz.phase() == 'plateau'))),
                               'Danser' + (' comme un fou' if G.soiree.IV.etat >= 5 or G.taz.phase() == 'plateau' else ''))
                if G.taz.phase() == 'plateau':
                    G.competences.gagner_xp('taz', 2)
                for p in G.NPCS:
                    ind = getattr(p, 'ind', None)
                    if ind and p.etat == 'ok' and G.dist_j(p) < 6 and (G.gens.a_trait(ind, 'Fêtard') or ind['arch'] in
                                                                    ('teufeur', 'touriste')) and G.rng.random() < .25:
                        p.geste, p.gt, p.geste_dur = 'danse_ivre', 0.0, 4.0
                        if not p.bul and not G.parole.parle(p):
                            p.dire(G.rng.choice(["Ouais, danse !", "Il est chaud lui !", "Allez, on danse !"]), 2)
                    elif ind and p.etat == 'ok' and G.dist_j(p) < 5 and G.gens.a_trait(ind, 'Snob') and G.rng.random() < .15:
                        p.dire(G.rng.choice(["La honte...", "Il se croit où ?"]), 2, geste=('hausse', 1.4))
            maj_zones(j, dt)
            return
    yaw = math.radians(G.cam_state['yaw'])
    fwd = (math.sin(yaw), math.cos(yaw))
    right = (math.cos(yaw), -math.sin(yaw))
    wx = fwd[0] * mz + right[0] * mx
    wz = fwd[1] * mz + right[1] * mx
    wl = math.hypot(wx, wz)
    if wl > 0:
        wx, wz = wx / wl, wz / wl
        G.JS['immobile'] = 0.0
    else:
        G.JS['immobile'] += dt
    # ivresse : la direction part toute seule, on derive meme sans toucher aux touches
    t = G.game['t']
    assist = .5 if G.CFG.get('controles_assistes') else 1.0
    der = f['derive'] * assist
    if der > 0 and wl > 0:
        ang = (math.sin(t * .41) * .6 + math.sin(t * 1.13 + 2) * .4) * der * math.radians(55)
        c, s = math.cos(ang), math.sin(ang)
        wx, wz = wx * c - wz * s, wx * s + wz * c
    errance = max(0.0, der - .55) * 1.6
    if errance > 0 and active:
        wx += math.sin(t * .31) * errance * .35
        wz += math.cos(t * .37 + 1) * errance * .35
    if G.CFG['courir_bascule']:
        run = G.JS['run_toggle']
    else:
        run = G.tient('courir') and active
    if run and wl > 0:
        G.JS['run_used'] = True
    if G.club.porte_bouteille() is not None:
        run = False                       # avec une bouteille de 6 L on ne court pas
    # V14 : la demarche depend de ce qu'on a pris (demarche.py)
    wx, wz, wl, dm_v, dm_k = G.demarche.appliquer(j, wx, wz, wl, run, dt, active, f)
    # V27 : vitesses réalistes : marche rapide 2,2 m/s, course 6,4 m/s (avant 4,4 et 9 : on « marchait » à la
    # vitesse d'un footing et on courait comme un sprinteur olympique)
    speed = (6.4 if run else 2.2) * (1 - .45 * f['lent']) * G.substances.mult_vitesse() * G.club.mult_vitesse() * dm_v
    k = 1 - math.exp(-dt * (11 * (1 - .65 * f['inertie']) * dm_k if j.y <= 0 else 4))
    pj = getattr(j, 'pousse', None)
    if pj is not None:                      # V27 : bousculé, on ne contrôle plus grand-chose le temps de se rattraper
        k *= 1 - .75 * min(1.0, math.hypot(pj[0], pj[1]) / 1.2)
    j.vx += (wx * speed - j.vx) * k
    j.vz += (wz * speed - j.vz) * k
    spd = math.hypot(j.vx, j.vz)
    seuil = 5.6 - 2.0 * f['trebuche']
    # bousculades : on rentre dans quelqu'un
    for p in G.NPCS:
        if p.etat != 'ok' or not p.actif or p.role == 'danseur' and not G.JS['in_club']:
            continue
        d = math.hypot(p.x - j.x, p.z - j.z)
        if d < j.radius + p.radius + .1 and spd > 2.2:
            vers = ((p.x - j.x) * j.vx + (p.z - j.z) * j.vz) / max(d * spd, 1e-4)
            if vers < .3:
                continue
            if spd > seuil:
                if p.ko(2.0, (j.vx * .85, 3.2, j.vz * .85), par_joueur=True):
                    p.dire(G.rng.choice(G.AIE_LINES), 1.8, '#ff9a9a')
                    G.compter_ko(p)
                elif p.lourd > 1.5:
                    p.dire("Tu me fonces dessus ?", 2)
                # V27 : toi, tu rebondis en arrière et tu essaies de rester debout (bourré : tu tombes)
                j.secouer((-j.vx * .9, 0, -j.vz * .9))
                j.vx *= .2
                j.vz *= .2
                j.dire(G.rng.choice(['AÏE !', 'OUPS !', 'Pardooon !']), 1.4, '#ffd166')
                G.secousse(.7)
                if p is G.gerant:
                    G.magasin.attention(4.0, "Mais il est complètement fou lui !")
                return
            elif p.bouscule_cd <= 0:
                p.bouscule_cd = 1.5
                p.secouer((j.vx * 1.2, 0, j.vz * 1.2))
                p.corps.impulsion((j.vx * .5, .5, j.vz * .5), [Ph.TORSE, Ph.TETE, Ph.EPG, Ph.EPD, Ph.BASSIN])
                if G.rng.random() < .6:
                    p.dire(G.rng.choice(G.BOUSCULE_LINES), 1.6)
                j.vx *= .5
                j.vz *= .5
    # la pyramide de canettes
    pyr = D.DATA['pyramide']
    if spd > 2.2 and math.hypot(j.x - pyr[0], j.z - pyr[2]) < 1.15:
        if G.magasin.pyramide_tombe(j.vx, j.vz) and spd > seuil:
            j.ko(1.2, (j.vx * .6, 2.5, j.vz * .6))
            return
    ox, oz = j.x, j.z
    wantx, wantz = j.x + j.vx * dt, j.z + j.vz * dt
    j.x, j.z = G.resolve(wantx, wantz, j.radius, j)
    h0 = G.objets.hauteur_sol(ox, oz)
    h1 = G.objets.hauteur_sol(j.x, j.z)
    dd = math.hypot(j.x - ox, j.z - oz)
    if dd > 1e-4 and (h1 - h0) / dd > 1.3 and h1 > j.y + .25:
        j.x, j.z = ox, oz
        j.vx *= .3
        j.vz *= .3
    moved = math.hypot(j.x - ox, j.z - oz)
    G.JS['moved'] += moved
    # on fonce dans un mur / un banc / un lampadaire
    if spd > seuil and moved < spd * dt * .35:
        h = G.obstacle_haut(wantx, wantz, j.radius)
        if h is not None:
            if h < .8:
                j.ko(1.6, (j.vx * .8, 4.2, j.vz * .8))
                j.dire(G.rng.choice(['WOUAAAH !', 'Oh nooon !']), 1.4, '#ffd166')
            else:
                j.ko(1.8, (-j.vx * .35, 2.2, -j.vz * .35))
                j.dire('BONK !', 1.2, '#ffd166')
                G.son_bulle(Vec3(wantx, 1.6, wantz), '* BONK *', '#ffffff')
                G.secousse(.8)
            if G.magasin.ETAT['dans_pak']:
                G.magasin.attention(3.0, "Doucement ! Tu vas tout casser !")
            return
    # trebucher quand on est bourre
    if spd > 1.5 and f['trebuche'] > 0 and G.JS['trebuche_cd'] <= 0 and G.rng.random() < dt * f['trebuche'] * .4 * assist:
        G.JS['trebuche_cd'] = 2.0
        if G.rng.random() < f['chute']:
            j.ko(1.4, (j.vx * .6, 2.0, j.vz * .6))
            j.dire(G.rng.choice(['Wouh...', 'Oups.', "Qui a mis le sol là ?"]), 1.6)
            # V29 : quelqu'un se moque (le doigt pointé, la main sur le ventre), les autres regardent
            if G.rng.random() < .5:
                G.parole.reaction_foule(j.x, j.z, 8.0, ['HAHAHA !', 'Mdr, il est tombé !', 'Ça va, champion ?'],
                                        '#ffffff', 'pointe_rire', n_voix=1, proba=.6, dur=1.8)
            if G.magasin.ETAT['dans_pak']:
                G.magasin.attention(2.5)
            return
        j.secouer((j.vz * .6, 0, -j.vx * .6))
        j.dire(G.rng.choice(['Oula.', 'Hop hop hop...', 'Ça va, ça va.']), 1.2)
    sol = G.objets.hauteur_sol(j.x, j.z)
    G.JS['coyote'] = .12 if j.y <= sol + .01 else G.JS['coyote'] - dt
    G.JS['jump_buf'] -= dt
    if G.JS['jump_buf'] > 0 and G.JS['coyote'] > 0:
        j.vy = 5.8 * math.sqrt(G.substances.mult_saut())         # V27 : ~75 cm (avant 1,2 m)
        G.JS['jump_buf'] = 0
        G.JS['coyote'] = 0
        G.JS['jump_used'] = True
        G.son.jouer('pas_boite' if G.JS['in_club'] else 'pas_rue', (j.x, sol, j.z), .5)
    j.vy -= 22 * dt
    j.y = max(sol, j.y + j.vy * dt)
    if j.y <= sol:
        if j.vy < -4.0:
            G.son.jouer('atterrissage', (j.x, sol, j.z), min(1.0, -j.vy / 9.0))
        j.vy = 0.0
        # bruits de pas : V27 : au moment exact où un pied touche le sol (locomotion.py)
        lo = getattr(j, 'loco', None)
        if lo is not None and lo.pop('pas_evt', False):
            G.son.jouer('pas_boite' if G.JS['in_club'] else 'pas_rue', (j.x, sol, j.z), .3 + .4 * min(1.0, j.vit / 6))
    j.vit = math.hypot(j.vx, j.vz)
    j.course += ((1.0 if run and j.vit > 3.6 else 0.0) - j.course) * min(1, dt * 6)
    if j.vit > .3 and not G.CFG.get('premiere_personne'):
        j.yaw = G.lerp_angle(j.yaw, math.degrees(math.atan2(j.vx, j.vz)), dt * 12 * (1 - .6 * f['inertie']))
    maj_zones(j, dt)


def maj_zones(j, dt):
    was_pak = G.JS['in_pak']
    was_club = G.JS['in_club']
    G.JS['in_pak'] = G.inside(G.PAK, j.x, j.z)
    if G.JS['in_pak'] != was_pak or D.dans_club(j.x, j.z) != was_club:
        G.son.jouer('porte', (j.x, 1.0, j.z), .8)
    if G.JS['in_pak']:
        G.complete('pakpak')
    if was_pak and not G.JS['in_pak']:
        G.magasin.sortie_pak()
    G.JS['in_club'] = D.dans_club(j.x, j.z)             # la salle + l'aile ouest (fumoir, toilettes)
    if G.JS['in_club']:
        G.complete('boite')
    if j.z > 54.5:
        if not G.JS['road_north']:
            G.UI.notif("De l'autre côté ! Maintenant reviens...", color.hex('#ffd34d'))
        G.JS['road_north'] = True
    if G.JS['road_north'] and j.z < 41.5:
        G.complete('route')
    G.JS['door_cd'] -= dt
    if not G.JS['allowed'] and math.hypot(j.x + 11.5, j.z - 27) < 2.0 and G.JS['door_cd'] <= 0 and not G.UI.ouvert:
        G.JS['door_cd'] = 4
        G.bouncer.dire(G.rng.choice(['Hop hop hop, pas si vite !', "Derrière, la file d'attente !",
                                 "T'es sur la liste ? Non."]), 3)
    if not G.JS['pote']:
        for p in G.NPCS:
            ind = getattr(p, 'ind', None)
            if ind and ind['relation'] >= 2:
                G.JS['pote'] = True
                G.complete('pote')
                break


def chocs_dominos():
    acteurs = [(p.corps, p.x, p.z, p.radius, 1.7 * p.taille) for p in G.PERSOS
               if p.etat == 'ok' and p.invuln <= 0 and not p.assis and p.actif]
    for corps, v in G.MONDE.chocs(acteurs):
        p = G.PERSOS[corps.k]
        vv = (v[0] * .55, max(2.0, v[1] * .4 + 2.0), v[2] * .55)
        if p.ko(1.9, vv):
            if p is G.joueur:
                G.UI.figure('OUPS !')
            else:
                p.dire(G.rng.choice(G.AIE_LINES), 1.6, '#ff9a9a')
                G.compter_ko(p)


_CURSEUR = dict(t=0.0)


def garde_curseur(dt):
    """V26 : la flèche de la souris doit se voir dès que la souris n'est pas capturée par la caméra (écran titre,
    menus, appart, Pakpak...). Sous Windows, le compteur d'affichage du curseur peut rester « caché » (deux
    masquages pour un seul affichage) : on le remet d'aplomb, et on redemande le curseur à la fenêtre au besoin."""
    _CURSEUR['t'] -= dt
    if _CURSEUR['t'] > 0 or G.TEST_MODE:
        return
    _CURSEUR['t'] = .4
    if mouse.locked or getattr(mouse, '_visible', True) is False:
        return
    try:
        if application.base.win.getProperties().getCursorHidden():
            mouse.visible = True
    except Exception:
        pass
    if sys.platform == 'win32':
        try:
            import ctypes
            sc = ctypes.windll.user32.ShowCursor
            c = sc(True)                    # renvoie le compteur après +1
            if c > 0:
                sc(False)                   # il était déjà visible : on remet comme avant
            else:
                n = 0
                while c < 0 and n < 20:     # caché plusieurs fois : on remonte jusqu'à 0 (visible)
                    c = sc(True)
                    n += 1
        except Exception:
            pass


def update():
    _t0 = time.perf_counter()
    _update()
    G._perf['n'] += 1
    G._perf['t'] += time.perf_counter() - _t0


def _update():
    dt = min(time.dt, .05)
    G.game['t'] += dt
    G.game['frame'] = G.game.get('frame', 0) + 1
    garde_curseur(dt)
    perf.chrono('interface', G.UI.maj, dt)
    maj_perf_aff(dt)
    G.sauvegarde.maj(dt)
    G.nuit.maj(dt)
    if G.game['paused']:
        G.maj_camera(dt)
        G.soiree.appliquer_ecran(0.0)
        return
    perf.chrono('joueur', maj_joueur, dt)
    G.joueur.maj(dt)
    if G.objets.ETAT['monte'] is not None:
        G.joueur.cibles(0.0)
    pos_j = (G.joueur.x, G.joueur.z)
    _t_pnj = perf._time.perf_counter()
    for p in G.NPCS:
        if not p.actif:
            continue
        loin_ = math.hypot(p.x - pos_j[0], p.z - pos_j[1]) > (38 if p.role == 'scene' else 55) and p.etat == 'ok' \
            and p.role not in ('gerant', 'flic')
        if loin_ and not p.retour:
            p.t += dt
            continue
        # les gens loin réfléchissent moins souvent (on ne voit pas la différence) : 1 image sur 2 au-delà de
        # 18 m, 1 sur 3 au-delà de 32 m (V14 : plus de monde dans les rues, même coût)
        dm_ = abs(p.x - pos_j[0]) + abs(p.z - pos_j[1])
        if p.role not in ('gerant', 'flic', 'videur') and dm_ > 13 and not G.combat.en_bagarre(p):
            p._lod_acc = getattr(p, '_lod_acc', 0.0) + dt
            if (G.game['frame'] + (id(p) >> 4)) % (2 if dm_ <= 32 else 3):
                continue
            dtp, p._lod_acc = min(.12, p._lod_acc), 0.0
            p.maj(dtp)
            continue
        p.maj(dt)
    perf.T['persos : cerveaux'] = perf.T.get('persos : cerveaux', 0.0) + perf._time.perf_counter() - _t_pnj
    _t = perf._time.perf_counter()
    jx_, jz_ = G.joueur.x, G.joueur.z
    for c in G.CARS:
        c.maj(dt)
    # moteurs : seulement les 2 voitures les plus proches
    if G.son.ETAT['ok']:
        proches = sorted(G.CARS, key=lambda c: abs(c.cx - jx_) + abs(c.lane_z - jz_))[:2]
        for c in proches:
            if c.speed > .5 and abs(c.cx - jx_) + abs(c.lane_z - jz_) < 45:
                G.son.boucle(('voiture', id(c)), 'boucle_voiture', (c.cx, .8, c.lane_z), .55,
                           rate=.7 + c.speed / 14.0, ref=6.0, maxd=45.0)
    G.chocs_voitures()
    perf._ajoute('voitures', _t)
    G.collisions.obstacles_gens()            # V29 : un corps qui tombe ne traverse pas les gens debout
    perf.chrono('physique', G.MONDE.pas, dt)
    chocs_dominos()
    perf.chrono('separation', G.collisions.separer, dt)     # V29 : plus personne l'un dans l'autre
    _t = perf._time.perf_counter()
    X_ = G.MONDE.X
    # on ne recalcule le squelette que des persos visibles (ou tout pres), et tous d'un coup (numpy)
    cp = camera.world_position
    cf = camera.forward
    PS.CAM_POS[0], PS.CAM_POS[1], PS.CAM_POS[2] = cp[0], cp[1], cp[2]
    offs = G.PERSO_OFFS[0]
    if offs is None or len(offs) != len(G.PERSOS):
        offs = G.PERSO_OFFS[0] = np.array([p.corps.o for p in G.PERSOS])
    Dv = X_[offs] - np.array([cp[0], cp[1], cp[2]])
    d2 = (Dv * Dv).sum(1)
    vis = (d2 <= 16.0) | (((Dv @ np.array([cf[0], cf[1], cf[2]])) / np.sqrt(np.maximum(d2, 1e-6)) >= .35) & (d2 <= 9000.0))
    lot, lot_o = [], []
    for k, p in enumerate(G.PERSOS):
        if not p.actif:
            continue
        o = offs[k]
        if p is not G.joueur and not vis[k]:
            p.rig_cache = True
            continue
        p.rig_cache = False
        # V15 : au-delà de 14 m, le squelette est recalculé une image sur deux (invisible à l'oeil, -40 % de calcul)
        if p is not G.joueur and d2[k] > 196.0 and (G.game['frame'] + k) & 1 and not p.bul:
            continue
        if isinstance(p.rig, PS.SkinRig):
            lot.append(p.rig)
            lot_o.append(o)
        else:
            p.rig.maj(X_[o:o + 15].tolist())
        if p.bul:
            pt = X_[o + Ph.TETE]
            p.bul.position = Vec3(pt[0], pt[1] + .34 * p.taille + .1, pt[2])
            G.taille_bulle(p.bul, 10)
    PS.maj_lot(lot, lot_o, X_)
    if PS.OMBRES_OBJ is not None:
        PS.OMBRES_OBJ.maj(G.render, (cp[0], cp[1], cp[2]))
    perf._ajoute('persos : squelettes', _t)
    perf.chrono('magasin', G.magasin.maj, dt)
    perf.chrono('soiree', G.soiree.maj, dt)
    perf.chrono('police', G.police.maj, dt)
    perf.chrono('vie', G.vie.maj, dt)
    perf.chrono('objets', G.objets.maj, dt)
    perf.chrono('gens', G.gens.maj, dt)
    perf.chrono('combat', G.combat.maj, dt)
    perf.chrono('boite', G.boite.maj, dt)
    perf.chrono('competences', G.competences.maj, dt)
    perf.chrono('substances', G.substances.maj, dt)
    perf.chrono('voix', G.voix.maj, dt)
    perf.chrono('parole', G.parole.maj, dt)
    perf.chrono('son', G.son.maj, dt)
    perf.chrono('mains 1re pers.', G.vue_fp.maj, dt)
    G.apparence.maj(dt)
    perf.chrono('expressions', G.expressions.maj, dt)
    G.roulage.maj(dt)
    G.trace_coke.maj(dt)
    G.cle_coke.maj(dt)
    G.taz_jeu.maj(dt)
    perf.chrono('taz', G.taz.maj, dt)
    perf.chrono('corps', G.corps.maj, dt)
    G.nicotine.maj(dt)
    G.toilettes.maj(dt)
    G.briquet.maj(dt)
    G.livraison.maj(dt)
    perf.chrono('activites', G.activites.maj, dt)
    G.pharmacie.maj(dt)
    G.papiers.maj(dt)
    G.telephone.maj(dt)
    G.programme.maj(dt)
    G.memoire.maj(dt)
    G.cannabis.maj_demandes(dt)
    perf.chrono('club', G.club.maj, dt)
    _t = perf._time.perf_counter()
    G.UI.tab = G.tient('afficher_hud') and G.game['started'] and not G.UI.ouvert
    G.UI.viseur.enabled = bool(G.CFG.get('premiere_personne')) and G.game['started'] and not G.UI.ouvert
    G.UI.set_pv(G.combat.PV['pv'], G.combat.PV['max'], G.combat.PV['flash'])
    prochain = G.combat.prochain_seuil()
    avant = max([s_ for s_, _n in G.combat.TITRES if s_ <= G.combat.MAD['score']])
    G.UI.set_madness(G.combat.MAD['score'], G.combat.titre_madness(), prochain, avant)
    perf._ajoute('interface', _t)
    G.maj_effets(dt)
    G.club_roof.enabled = not G.JS['in_club']
    G.club_plafond.enabled = G.JS['in_club']
    G.pak_roof.enabled = not G.JS['in_pak']
    perf.chrono('camera', G.maj_camera, dt)
    perf.chrono('camera', G.cacher_pres_camera)
    G.minijeu_bulle.maj(dt)
    G.sky_root.position = camera.world_position
    # lumieres : gyrophare + phares des voitures les plus proches + spots de la boite
    used = G.police.lumieres(G.CAR_LIGHT_SLOTS)
    cars = sorted(G.CARS, key=lambda c: abs(c.cx - G.joueur.x) + abs(c.lane_z - G.joueur.z))
    for slot, c in zip(G.CAR_LIGHT_SLOTS[used:], cars):
        RD.set_light(slot, (c.cx + c.dir * 4.0, .9, c.lane_z), (1.0, .93, .75), 10, 1.4)
    tt = G.game['t']
    kn = .04 if G.club.ETAT['noir'] > 0 else 1.0                 # coupure de courant
    if G.nuit.ferme():
        kn = 0.0                                                 # V19 : 5 h, lumières de fin de soirée
    techno = G.programme.soir()['cle'] == 'techno'
    for i, li in enumerate(D.DATA['club_lights']):
        h = (tt * 60 + i * 90) % 360
        col = color.hsv(h, .9, 1)
        if techno:                                               # V20 : rouge, avec des flashs blancs
            col = color.hsv(355 + 10 * math.sin(tt + i), .05 if int(tt * 5 + i * 1.3) % 6 == 0 else .95, 1)
        pos = ((-26, -26, -18, -18)[i], 6.5, (19, 31, 19, 31)[i])
        RD.set_light(li, pos, (col[0] * kn, col[1] * kn, col[2] * kn), 10, 1.3)
        G.beams[i].set_color_scale(col[0], col[1], col[2], .16 * kn)
        G.beams[i].rotation = (math.sin(tt * .9 + i) * 22, 0, math.cos(tt * .7 + i * 2) * 22)
    G.game['tile_t'] -= dt
    if G.game['tile_t'] <= 0 and G.JS['in_club']:
        G.game['tile_t'] = 1 / 30.0
        G.maj_piste()
    G.disco.rotation_y += dt * 60
    if G.CROIX:
        k_ = 1.0 if int(G.game['t'] * 2.2) % 4 else .25           # la croix de la pharmacie clignote
        if getattr(G.CROIX[0], '_k', None) != k_:
            for e_ in G.CROIX:
                e_.set_color_scale(k_, k_, k_, 1)
                e_._k = k_
    # interface
    if G.game['started'] and not G.UI.ouvert:
        inter = perf.chrono('interactions', G.nearest_interaction)
        G.UI.set_prompt(('[%s]  %s' % (G.nt('interagir'), inter[0])) if inter else '')
        G.UI.set_aides(G.aides_contexte())
        ob = G.objectif()
        if ob and G.joueur.etat == 'ok':
            ang = math.degrees(math.atan2(ob[1] - G.joueur.x, ob[2] - G.joueur.z)) - G.cam_state['yaw']
            d = math.hypot(ob[1] - G.joueur.x, ob[2] - G.joueur.z)
            # distance arrondie (moins de texte qui clignote, et moins de travail)
            dd = int(d // 5 * 5) if d >= 10 else int(d)
            G.UI.set_fleche(-ang, '%s  ·  %d m' % (ob[0], dd) if not G.police.P['actif'] else ob[0])
        else:
            G.UI.set_fleche(None, '')
    else:
        G.UI.set_prompt('')
        G.UI.set_aides(())
        G.UI.set_fleche(None, '')


def maj_perf_aff(dt):
    if not G.PERF_AFF.enabled:
        return
    G.PERF_AFF.t -= dt
    if G.PERF_AFF.t <= 0:
        G.PERF_AFF.t = .5
        G.PERF_AFF.text = '\n'.join(perf.resume())
        G.PERF_AFF.background = True


def input(key):
    if key == 'f3':
        G.PERF_AFF.enabled = not G.PERF_AFF.enabled
        G.PERF_AFF.t = 0.0
        return
    if key == 'f11':
        # plein ecran / fenetre, a tout moment
        G.CFG['plein_ecran'] = not G.CFG['plein_ecran']
        window.fullscreen = G.CFG['plein_ecran']
        RG.sauver(G.CFG)
        return
    if G.nuit.bloque():                     # V19 : la nuit est finie, l'écran du lendemain est là
        return
    if G.roulage.actif():
        G.roulage.entree(key)
        return
    if G.trace_coke.actif():
        G.trace_coke.entree(key)
        return
    if G.cle_coke.actif():
        G.cle_coke.entree(key)
        return
    if G.taz_jeu.actif():
        G.taz_jeu.entree(key)
        return
    if G.telephone.entree(key):
        return
    if G.UI.input(key):
        if G.magasin.ETAT['ouvert'] and not G.UI.ouvert:
            G.magasin.fermer_catalogue()
        return
    if key == 'escape':
        if G.game['started']:
            G.game['paused'] = True
            mouse.locked = False
            G.UI.pause()
        return
    if G.appart.actif():
        G.appart.entree(key)                # V28 : molette / flèches dans la cabine d'essayage
        return
    if not G.game['started']:
        return
    if key == 'left mouse down' and not mouse.locked and not G.TEST_MODE:
        mouse.locked = True
        return
    if G.relache('boire', key):
        G.soiree.relacher()
        return
    if G.JS['arrete'] or G.soiree.ETAT['coma']:
        return
    if G.delires.actif():                   # V14 : pendant un délire, E / N / Espace = on arrête
        if G.est('interagir', key) or G.est('delire', key) or G.est('sauter', key):
            if G.delires.ETAT['actif'] != 'salto':
                G.delires.arreter()
        elif G.est('vue', key):
            G.basculer_vue()
        return
    if G.est('delire', key):
        G.delires.menu()
        return
    if G.est('interagir', key):
        inter = G.nearest_interaction()
        if inter:
            inter[1]()
    if G.est('pousser', key) and G.objets.ETAT['monte'] is None:
        G.pousser()
    if G.est('lancer', key) and G.objets.ETAT['monte'] is None:
        G.lancer_objet()
    if G.est('frapper', key) and G.game['t'] - G.game.get('t_start', -9) > .3:
        G.combat.frapper()
    if G.est('danser', key) and G.joueur.etat == 'ok' and G.objets.ETAT['monte'] is None and not G.JS['sitting']:
        # G : on commence a danser, puis chaque appui passe a la danse suivante ; apres la derniere, on s'arrete
        noms = [d[0] for d in Ph.DANSES]
        if not G.JS['danse']:
            G.JS['danse'] = True
            G.JS['style'] = G.JS.get('style', noms[0]) if G.JS.get('style') in noms else noms[0]
        else:
            i = noms.index(G.JS.get('style', noms[0])) + 1
            if i >= len(noms):
                G.JS['danse'] = False
                G.JS['style'] = noms[0]
            else:
                G.JS['style'] = noms[i]
        if G.JS['danse']:
            nom = Ph.NOMS_DANSES[G.JS['style']]
            ivre = G.soiree.IV.etat >= 4
            G.UI.figure(nom.upper() + ('  (version bourrée)' if ivre else ''))
            G.joueur.dire(G.rng.choice(['Ouh ouh !', 'Regardez-moi !', 'Ça bouge !']) if not ivre else
                        G.rng.choice(['JE SUIS LE DANCEFLOOR !', 'Personne me comprend...', 'Woooh !']), 1.6, '#ffb3a0')
            G.combat.madness(6 if not ivre else 15, 'Danser : ' + nom)
    if G.est('pisser', key):
        G.soiree.pisser()
    if G.est('cacher', key) and G.game['started']:
        G.substances.cacher()
    if G.est('inventaire', key) and G.game['started'] and not G.UI.ouvert:
        G.telephone.fermer()
        G.game['paused'] = True
        mouse.locked = False
        G.inventaire.ouvrir()
    if G.est('competences', key):
        G.ouvrir_competences()
    if G.est('telephone', key):
        G.telephone.basculer()
    if G.est('rouler', key) and G.peut_rouler_ici():
        G.roulage.entrer()
    if G.est('mains_vides', key):
        G.magasin.mains_vides()
    if G.est('papiers', key) and not G.UI.ouvert:
        G.telephone.fermer()
        G.game['paused'] = True
        mouse.locked = False
        G.papiers.ouvrir_portefeuille()
    if G.est('vue', key):
        G.basculer_vue()
    if G.est('boire', key):
        G.soiree.appuyer()
        G.JS['drank'] = True
    if G.est('objet_suivant', key):
        G.magasin.suivant()
    if G.est('objet_precedent', key):
        G.magasin.suivant(-1)
    if key in ('1', '2', '3', '4', '5', '6', '7', '8', '9', '0'):
        G.magasin.selectionner((int(key) - 1) % 10, basculer=True)
    if G.est('crier', key):
        if G.objets.ETAT['monte'] is not None:
            G.objets.klaxonner()
        else:
            G.crier()
    if G.est('sauter', key):
        if G.JS['sitting']:
            G.stand_up()
        elif G.objets.ETAT['monte'] is not None:
            G.JS['saut_velo'] = True
        else:
            G.JS['jump_buf'] = .15
    if G.est('courir', key) and G.CFG['courir_bascule']:
        G.JS['run_toggle'] = not G.JS['run_toggle']
    # molette : zoom de la camera seulement si elle ne sert pas a changer d'objet
    if key == 'scroll up' and not G.est('objet_precedent', key) and not G.est('objet_suivant', key):
        G.cam_state['dist'] = max(3.0, G.cam_state['dist'] - 1.0)
    elif key == 'scroll down' and not G.est('objet_suivant', key) and not G.est('objet_precedent', key):
        G.cam_state['dist'] = min(16.0, G.cam_state['dist'] + 1.0)
